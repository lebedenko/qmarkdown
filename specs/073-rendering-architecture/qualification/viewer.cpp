#include "layoutfixture.h"
#include "private/documentsurface.h"
#include "private/layoutscheduler.h"
#include <cstdlib>
#include <QFontInfo>
#include <QGuiApplication>
#include <QQmlComponent>
#include <QQmlEngine>
#include <QQuickWindow>
#include <QTextStream>
#ifdef Q_OS_UNIX
#include <sys/resource.h>
#endif
#include <QCryptographicHash>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QScreen>
#include <QTimer>
#include <rhi/qrhi.h>
#include "observer.h"
using namespace QMarkdownPrivate;

static void report(QJsonObject row) {
    QTextStream(stdout) << QJsonDocument(row).toJson(QJsonDocument::Compact) << Qt::endl;
}

static int items(QQuickItem *item, int &delegates) {
    int count = 1;
    if (QByteArray(item->metaObject()->className()).startsWith("BlockSequence"))
        ++delegates;
    for (auto child : item->childItems())
        count += items(child, delegates);
    return count;
}

static bool covered(const LayoutSnapshot &s, qreal scale) {
    if (!s.viewportExact || !s.tilesExact || s.tiles.isEmpty())
        return false;
    for (auto &t : s.tiles)
        if (!t.image || t.image->isNull() || t.generation != s.generation)
            return false;
    for (auto &p : TilePlanner::plan({0, s.top, 480, 640}, {480, s.totalHeight}, scale, s.generation)) {
        if (p.visible && std::none_of(s.tiles.begin(), s.tiles.end(), [&](auto &t) {
                return t.pixels == p.pixels && t.foreground == p.foreground && t.scale == scale &&
                       t.clip.isEmpty();
            }))
            return false;
    }
    return true;
}
int main(int argc, char **argv) {
    QGuiApplication app(argc, argv);
    QFont body("DejaVu Sans"), code("DejaVu Sans Mono");
    // Match fixed raster sizes in the independent layout benchmark.
    body.setPixelSize(16);
    code.setPixelSize(16);
    if (QFontInfo(body).family() != body.family() || QFontInfo(code).family() != code.family())
        return 2;
    app.setFont(body);
    QQmlEngine engine;
    QQmlComponent component(&engine);
    component.setData("import QMarkdown\nMarkdownReader { width:480; height:640 }", QUrl());
    if (!component.isReady())
        qFatal("%s", qPrintable(component.errorString()));
    QQuickWindow window;
    window.resize(480, 640);
    int bytes = app.arguments().at(1).toInt();
    auto source = workload(bytes, bytes == 10240);
    const bool native = app.platformName() == "wayland";
    std::unique_ptr<QQuickItem> reader(qobject_cast<QQuickItem *>(component.create()));
    reader->setParentItem(window.contentItem());
    auto surface = reader->findChild<DocumentSurface *>();
    auto state = surface->coordinator();
    state->style()->setBodyFont(body);
    state->style()->setInlineCodeFont(code);
    state->style()->setCodeBlockFont(code);
    QRhiDriverInfo device;
    auto init = QObject::connect(
        &window, &QQuickWindow::sceneGraphInitialized, &window,
        [&] {
            if (auto rhi = window.rhi())
                device = rhi->driverInfo();
        },
        Qt::DirectConnection);
    window.setMinimumSize(window.size());
    window.setMaximumSize(window.size());
    window.show();
    while (!window.isExposed())
        QCoreApplication::processEvents();
    // Wait for Wayland fractional scale after the initial integer buffer scale.
    QEventLoop startup;
    QTimer::singleShot(native ? 250 : 80, &startup, &QEventLoop::quit);
    startup.exec();
    QFile maps("/proc/self/maps");
    if (!maps.open(QFile::ReadOnly))
        return 2;
    QJsonArray paths;
    for (auto line : maps.readAll().split('\n')) {
        if (line.contains("/libQMarkdown") || line.contains("/libQt6Core.so")) {
            QString path = line.mid(line.indexOf('/'));
            if (!paths.contains(path))
                paths.append(path);
        }
    }
    auto api = window.rendererInterface()->graphicsApi();
    report(
        {{"qt", qVersion()},
         {"api", api == QSGRendererInterface::Vulkan   ? "vulkan"
                 : api == QSGRendererInterface::OpenGL ? "opengl"
                                                       : "other"},
         {"device", QString::fromUtf8(device.deviceName)},
         {"deviceType", int(device.deviceType)},
         {"platform", app.platformName()},
         {"screen", window.screen()->name()},
         {"dpr", window.effectiveDevicePixelRatio()},
         {"width", window.width()},
         {"height", window.height()},
         {"body", QFontInfo(body).family()},
         {"mono", QFontInfo(code).family()},
         {"bodyPx", QFontInfo(body).pixelSize()},
         {"monoPx", QFontInfo(code).pixelSize()},
         {"paths", paths},
         {"size", bytes},
         {"hash", QString(QCryptographicHash::hash(source.toUtf8(), QCryptographicHash::Sha256).toHex())}});
    QObject::disconnect(init);
    ::Presentation observer;
    auto proxyId = [](auto *proxy) {
        return qint64(wl_proxy_get_id(reinterpret_cast<wl_proxy *>(proxy)));
    };
    QJsonArray requests;
    if (native) {
        observer.init(window);
        if (!observer.surface || !observer.object || !observer.clockKnown || observer.clock != CLOCK_MONOTONIC ||
            !window.isActive())
            return 3;
        auto interrupted = [] {
            qWarning("desktop interrupted");
            std::_Exit(75);
        };
        QObject::connect(&window, &QWindow::screenChanged, &app, interrupted);
        QObject::connect(&window, &QWindow::widthChanged, &app, interrupted);
        QObject::connect(&window, &QWindow::heightChanged, &app, interrupted);
        QObject::connect(window.screen(), &QScreen::geometryChanged, &app, interrupted);
        QObject::connect(window.screen(), &QScreen::refreshRateChanged, &app, interrupted);
        QObject::connect(&window, &QWindow::activeChanged, &app, [&window, interrupted] {
            if (!window.isActive())
                interrupted();
        });
    }
    std::deque<Frame> frames;
    Frame initial;
    QElapsedTimer timer;
    qint64 publication = 0, layout = 0, composition = 0, firstSwap = 0;
    quint64 revision = 0, generation = 0, last = 0;
    int obsolete = 0, visual = 0, delegates = 0;
    qint64 cpu = 0, gpu = 0, prepared = 0;
    int paints = 0, preparations = 0, evictions = 0;
    int prevPaint = 0, prevPrep = 0, prevEvict = 0;
    QObject::connect(state->document(), &MarkdownDocument::publicationChanged, reader.get(), [&] {
        if (!state->document()->publicationPending()) {
            publication = timer.nsecsElapsed();
            revision = state->document()->revision();
        }
    });
    QObject::connect(surface, &DocumentSurface::statusChanged, reader.get(), [&] {
        auto f = surface->snapshot();
        if (!revision || !f || f->revision != revision)
            return;
        if (!layout && surface->exact())
            layout = timer.nsecsElapsed();
        if (last != f->generation) {
            last = f->generation;
            prevPaint = prevPrep = prevEvict = 0;
        }
        paints += f->paints - prevPaint;
        preparations += f->preparations - prevPrep;
        evictions += f->evictions - prevEvict;
        prevPaint = f->paints;
        prevPrep = f->preparations;
        prevEvict = f->evictions;
        cpu = qMax(cpu, f->resident);
        prepared = qMax(prepared, f->prepared);
    });
    QEventLoop loop;
    QTimer deadline;
    deadline.setSingleShot(true);
    deadline.setTimerType(Qt::PreciseTimer);
    QObject::connect(&deadline, &QTimer::timeout, &app, [] { qFatal("swap timeout"); });
    std::atomic<bool> pending = false;
    std::atomic<quint64> swapped = 0;
    bool armed = false, first = false;
    std::atomic<bool> tracking = false;
    QElapsedTimer motion;
    const qint64 warmup = native ? 2000000000LL : 250000000LL;
    const qint64 end = native ? 7000000000LL : 1250000000LL;
    quint64 exact = 0;
    Frame *feedback = nullptr;
    auto sync = QObject::connect(
        &window, &QQuickWindow::afterSynchronizing, &window,
        [&] {
            armed = pending.exchange(false);
            exact = 0;
            auto f = surface->snapshot();
            if (native && window.effectiveDevicePixelRatio() != 1.25)
                std::_Exit(75);
            if (!revision || !f)
                return;
            if (!f->tiles.isEmpty() && (f->revision != revision ||
                                        std::any_of(f->tiles.begin(), f->tiles.end(),
                                                    [&](auto &t) { return t.generation != f->generation; })))
                ++obsolete;
            gpu = qMax(gpu, surface->textureBytes.load());
            int blocks = 0;
            visual = qMax(visual, items(reader.get(), blocks));
            delegates = qMax(delegates, blocks);
            if (surface->complete() && f->revision == revision &&
                covered(*f, window.effectiveDevicePixelRatio()))
                exact = f->generation;
            first = exact && !composition;
        },
        Qt::DirectConnection);
    auto render = QObject::connect(
        &window, &QQuickWindow::afterRendering, &window,
        [&] {
            auto ns = tracking ? motion.nsecsElapsed() : timer.nsecsElapsed();
            feedback = nullptr;
            if (first) {
                composition = ns;
                generation = exact;
                feedback = &initial;
            } else if (armed && tracking && ns >= warmup && ns < end)
                feedback = &frames.emplace_back();
            if (feedback) {
                feedback->submission = ns;
                if (native) {
                    observer.request(*feedback);
                    requests.append(proxyId(feedback->feedback));
                }
            }
        },
        Qt::DirectConnection);
    auto swap = QObject::connect(
        &window, &QQuickWindow::frameSwapped, &window,
        [&] {
            auto ns = tracking ? motion.nsecsElapsed() : timer.nsecsElapsed();
            if (feedback)
                feedback->swap = ns;
            if (first)
                firstSwap = ns;
            if (exact)
                swapped = exact;
            if (armed)
                QMetaObject::invokeMethod(&loop, "quit", Qt::QueuedConnection);
        },
        Qt::DirectConnection);
    auto wait = [&](auto ready) {
        QElapsedTimer watchdog;
        watchdog.start();
        while (!ready()) {
            if (watchdog.elapsed() > (native ? 2000 : 15000))
                qFatal("render timeout");
            app.processEvents(QEventLoop::AllEvents, 5);
        }
    };
    auto settled = [&] {
        return swapped && surface->exact() && surface->complete() &&
               swapped == surface->snapshot()->generation && !surface->snapshot()->prefetch;
    };
    timespec now{};
    clock_gettime(CLOCK_MONOTONIC, &now);
    timer.start();
    state->setMarkdown(source);
    auto submitted = timer.nsecsElapsed();
    wait(settled);
    if (native) {
        QElapsedTimer response;
        response.start();
        while (initial.feedback && response.elapsed() < 500)
            app.processEvents(QEventLoop::AllEvents, 5);
        if (initial.row["presentation"] != "presented") {
            report(initial.row);
            return 5;
        }
    }
    auto snapshot = [&] {
        return QJsonObject{{"paints", paints},
                           {"preparations", preparations},
                           {"evictions", evictions},
                           {"uploads", surface->uploads.load()},
                           {"cpuEvictions", surface->snapshot()->cpuEvictions},
                           {"gpuEvictions", surface->gpuEvictions.load()},
                           {"elapsedNs", timer.nsecsElapsed()}};
    };
    auto start = snapshot();
    auto raster = surface->snapshot()->rasterNs;
    auto travel = qMin(720., reader->property("contentHeight").toDouble() - 640.);
    if (travel <= 0)
        return 4;
    auto traverse = [&](int from, int dir) {
        for (int i = 1; i <= 60; i++) {
            auto prior = surface->snapshot()->generation;
            reader->setProperty("contentY", travel * (from + i * dir) / 60.);
            wait([&] { return settled() && surface->snapshot()->generation > prior; });
        }
        return snapshot();
    };
    auto forward = traverse(0, 1);
    auto reverse = traverse(60, -1);
    report({{"submissionNs", submitted},
            {"publicationNs", publication},
            {"layoutNs", layout},
            {"compositionNs", composition},
            {"swapNs", firstSwap},
            {"revision", qint64(revision)},
            {"generation", qint64(generation)},
            {"document", qint64(state->document()->revision())},
            {"rasterNs", raster},
            {"creationNs", surface->creationNs.load()},
            {"initial", start},
            {"forward", forward},
            {"reverse", reverse}});
    const auto motionOffset = timer.nsecsElapsed();
    motion.start();
    tracking = true;
    while (motion.nsecsElapsed() < end) {
        auto pos = std::fmod(motion.nsecsElapsed() * 720e-9, 2 * travel);
        reader->setProperty("contentY", qMin(pos, 2 * travel - pos));
        pending = true;
        window.update();
        deadline.start(native && motion.nsecsElapsed() >= warmup ? 100 : native ? 2000 : 15000);
        loop.exec();
        deadline.stop();
    }
    tracking = false;
    if (native) {
        QTimer::singleShot(500, &loop, &QEventLoop::quit);
        loop.exec();
    }
    for (auto c : {sync, render, swap})
        QObject::disconnect(c);
    QJsonArray rows;
    for (auto &f : frames) {
        f.row["serial"] = rows.size();
        f.row["submissionNs"] = f.submission;
        f.row["swapNs"] = f.swap;
        rows.append(f.row);
    }
    rusage usage{};
    getrusage(RUSAGE_SELF, &usage);
    report({{"frames", rows},
            {"sustained", snapshot()},
            {"first", initial.row},
            {"motionOffsetNs", motionOffset},
            {"requests", requests},
            {"surfaceId", native ? proxyId(observer.surface) : 0},
            {"observerId", native ? proxyId(observer.object) : 0},
            {"monotonic", observer.clockKnown && observer.clock == CLOCK_MONOTONIC},
            {"originNs", qint64(now.tv_sec) * 1000000000 + now.tv_nsec},
            {"items", visual},
            {"delegates", delegates},
            {"obsolete", obsolete},
            {"cpu", cpu},
            {"gpu", gpu},
            {"prepared", prepared},
            {"queue", LayoutScheduler::peakQueue()},
            {"rssKiB", qint64(usage.ru_maxrss)}});
    return 0;
}
