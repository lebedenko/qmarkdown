#pragma once
#include "startup.h"
#include <QQuickGraphicsConfiguration>
#include <QVulkanInstance>
#include <QScopeGuard>
#include <array>
#include <algorithm>

// Lifetime encloses the window. Only the render thread writes marker slots.
struct GpuTiming {
    using RI = QSGRendererInterface;
    VkDevice device{};
    VkQueryPool pool{};
    uint32_t bits = 0;
    float period = 0;
    PFN_vkGetCalibratedTimestampsKHR sample{};
    QString extension;
    QJsonArray before;
    qint64 configureNs{}, initializeNs{}, beforeNs{}, afterNs{};

    QJsonArray timedCalibration(qint64 &elapsed) const {
        QElapsedTimer timer;
        timer.start();
        auto data = calibrate();
        elapsed = timer.nsecsElapsed();
        return data;
    }

    QJsonObject diagnostic(const QByteArray &mode, size_t count, QJsonObject &result) {
        auto record = experiment(mode, count);
        record["version"] = 2;
        record["setup"] = bool(pool && sample);
        if (mode == "S" || mode == "F") {
            auto after = timedCalibration(afterNs);
            QJsonObject clocks{{"version", 1}, {"bits", int(bits)}, {"period", period},
                               {"extension", extension}, {"before", before}, {"after", after}};
            record["clocks"] = clocks;
            record["configureNs"] = configureNs;
            record["initializeNs"] = initializeNs;
            record["beforeNs"] = beforeNs;
            record["afterNs"] = afterNs;
            if (mode == "F")
                result["gpuTiming"] = finish(count, &clocks);
        }
        return record;
    }
    struct Slot {
        qint64 tick = -1;
        bool ended = false;
    };
    std::array<Slot, 8192> slotsBySerial{};
    std::atomic<size_t> recorded = 0;

    static VkCommandBuffer buffer(QQuickWindow &w) {
        auto p = w.rendererInterface()->getResource(&w, RI::CommandListResource);
        return p ? *static_cast<VkCommandBuffer *>(p) : VK_NULL_HANDLE;
    }

    void initialize(QQuickWindow &w) {
        auto resource = [&](RI::Resource r) { return w.rendererInterface()->getResource(&w, r); };
        auto d = static_cast<VkDevice *>(resource(RI::DeviceResource));
        auto p = static_cast<VkPhysicalDevice *>(resource(RI::PhysicalDeviceResource));
        auto family = static_cast<uint32_t *>(resource(RI::GraphicsQueueFamilyIndexResource));
        if (!d || !p || !family)
            return;
        device = *d;
        uint32_t count = 0;
        vkGetPhysicalDeviceQueueFamilyProperties(*p, &count, nullptr);
        std::vector<VkQueueFamilyProperties> props(count);
        vkGetPhysicalDeviceQueueFamilyProperties(*p, &count, props.data());
        if (*family >= count || !(props[*family].queueFlags & VK_QUEUE_GRAPHICS_BIT))
            return;
        bits = props[*family].timestampValidBits;
        VkPhysicalDeviceProperties info;
        vkGetPhysicalDeviceProperties(*p, &info);
        period = info.limits.timestampPeriod;
        if (!bits || period <= 0)
            return;
        VkQueryPoolCreateInfo ci{VK_STRUCTURE_TYPE_QUERY_POOL_CREATE_INFO};
        ci.queryType = VK_QUERY_TYPE_TIMESTAMP;
        ci.queryCount = 2 * slotsBySerial.size();
        if (vkCreateQueryPool(device, &ci, nullptr, &pool) != VK_SUCCESS) {
            pool = VK_NULL_HANDLE;
            return;
        }
        for (QByteArray suffix : {QByteArray("KHR"), QByteArray("EXT")}) {
            auto getDomains = reinterpret_cast<PFN_vkGetPhysicalDeviceCalibrateableTimeDomainsKHR>(
                w.vulkanInstance()->getInstanceProcAddr(
                    ("vkGetPhysicalDeviceCalibrateableTimeDomains" + suffix).constData()));
            auto getTimes = reinterpret_cast<PFN_vkGetCalibratedTimestampsKHR>(
                vkGetDeviceProcAddr(device, ("vkGetCalibratedTimestamps" + suffix).constData()));
            if (!getDomains || !getTimes || getDomains(*p, &count, nullptr) != VK_SUCCESS)
                continue;
            std::vector<VkTimeDomainKHR> domains(count);
            if (getDomains(*p, &count, domains.data()) != VK_SUCCESS)
                continue;
            auto has = [&](auto domain) {
                return std::find(domains.begin(), domains.end(), domain) != domains.end();
            };
            if (has(VK_TIME_DOMAIN_DEVICE_KHR) && has(VK_TIME_DOMAIN_CLOCK_MONOTONIC_KHR)) {
                extension = QString::fromLatin1(suffix);
                sample = getTimes;
                break;
            }
        }
    }

    void attach(QQuickWindow &w, StartupCapture &cpu, bool full = true, bool setupOnly = false) {
        const bool setup = full || setupOnly;
        if (setup) {
            QElapsedTimer timer;
            timer.start();
            auto config = w.graphicsConfiguration();
            config.setDeviceExtensions({"VK_KHR_calibrated_timestamps", "VK_EXT_calibrated_timestamps"});
            w.setGraphicsConfiguration(config);
            configureNs = timer.nsecsElapsed();
        }
        QObject::connect(
            &w, &QQuickWindow::beforeRendering, &w,
            [this, &w, &cpu, full, setup] {
                if (setup && cpu.count == 1) {
                    QElapsedTimer timer;
                    timer.start();
                    initialize(w);
                    initializeNs = timer.nsecsElapsed();
                }
                if ((setup && !pool) || cpu.overflow)
                    return;
                // Flush deferred QRhi commands before acquiring the native buffer.
                w.beginExternalCommands();
                auto finishExternal = qScopeGuard([&w] { w.endExternalCommands(); });
                auto cmd = buffer(w);
                if (!cmd)
                    return;
                auto index = cpu.count - 1;
                slotsBySerial[index].tick = cpu.current->tick;
                if (!full)
                    return;
                vkCmdResetQueryPool(cmd, pool, 2 * index, 2);
                vkCmdWriteTimestamp(cmd, VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT, pool, 2 * index);
            },
            Qt::DirectConnection);
        QObject::connect(
            &w, &QQuickWindow::afterRendering, &w,
            [this, &w, &cpu, full, setup] {
                if ((setup && !pool) || cpu.overflow)
                    return;
                // Flush deferred QRhi commands before acquiring the native buffer.
                w.beginExternalCommands();
                auto finishExternal = qScopeGuard([&w] { w.endExternalCommands(); });
                auto cmd = buffer(w);
                if (!cmd || slotsBySerial[cpu.count - 1].tick < 0)
                    return;
                if (full)
                    vkCmdWriteTimestamp(cmd, VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT, pool, 2 * cpu.count - 1);
                slotsBySerial[cpu.count - 1].ended = true;
                recorded = cpu.count;
            },
            Qt::DirectConnection);
        QObject::connect(
            &w, &QQuickWindow::sceneGraphInvalidated, &w,
            [this] {
                if (pool)
                    vkDestroyQueryPool(device, pool, nullptr);
                pool = VK_NULL_HANDLE;
            },
            Qt::DirectConnection);
    }

    QJsonObject experiment(const QByteArray &mode, size_t count) const {
        if (recorded != (mode == "O" ? 0 : count) || count > slotsBySerial.size())
            qFatal("External command count mismatch");
        QJsonArray pairs;
        for (size_t i = 0; i < recorded; ++i) {
            if (!slotsBySerial[i].ended)
                qFatal("Incomplete external commands");
            pairs.append(QJsonArray{qint64(i), slotsBySerial[i].tick});
        }
        return {{"version", 1}, {"mode", QString::fromLatin1(mode)}, {"boundaries", pairs}};
    }

    QJsonArray calibrate() const {
        QJsonArray samples;
        if (!sample)
            return samples;
        VkCalibratedTimestampInfoKHR domains[] = {
            {VK_STRUCTURE_TYPE_CALIBRATED_TIMESTAMP_INFO_KHR, nullptr, VK_TIME_DOMAIN_DEVICE_KHR},
            {VK_STRUCTURE_TYPE_CALIBRATED_TIMESTAMP_INFO_KHR, nullptr, VK_TIME_DOMAIN_CLOCK_MONOTONIC_KHR}};
        for (int i = 0; i < 8; ++i) {
            uint64_t times[2], deviation;
            if (sample(device, 2, domains, times, &deviation) != VK_SUCCESS)
                break;
            samples.append(QJsonArray{QString::number(times[0]), qint64(times[1]), qint64(deviation)});
        }
        return samples;
    }

    QJsonObject finish(size_t count, const QJsonObject *clocks = nullptr) const {
        QJsonObject result = clocks ? *clocks : QJsonObject{{"version", 1},           {"bits", int(bits)}, {"period", period},
                           {"extension", extension}, {"before", before},  {"after", calibrate()}};
        if (!pool || !recorded)
            result["unsupported"] = !pool ? "queue or pool" : "command buffer";
        if (!pool || !recorded)
            return result;
        if (recorded != count)
            qFatal("GPU render count mismatch");
        struct Query {
            uint64_t value, available;
        };
        std::vector<Query> queries(2 * count);
        auto status = vkGetQueryPoolResults(device, pool, 0, queries.size(), queries.size() * sizeof(Query),
                                            queries.data(), sizeof(Query),
                                            VK_QUERY_RESULT_64_BIT | VK_QUERY_RESULT_WITH_AVAILABILITY_BIT);
        if (status != VK_SUCCESS && status != VK_NOT_READY)
            qFatal("GPU query read failed");
        QJsonArray rows;
        for (size_t i = 0; i < count; ++i) {
            if (!slotsBySerial[i].ended)
                qFatal("GPU marker missing");
            QJsonArray row{qint64(i), slotsBySerial[i].tick};
            for (auto q : {queries[2 * i], queries[2 * i + 1]}) {
                row.append(QString::number(q.value));
                row.append(bool(q.available));
            }
            rows.append(row);
        }
        result["queries"] = rows;
        return result;
    }
};
