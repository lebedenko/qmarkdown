#include "layoutfixture.h"
#include "private/documentsurface.h"
#include "private/layoutscheduler.h"
#include <QFontInfo>
#include <QGuiApplication>
#include <QQmlComponent>
#include <QQmlEngine>
#include <QQuickWindow>
#include <QTextStream>
#include <cstdlib>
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
#include "startup.h"
#ifdef M55_UPDATES
#include "updates.h"
#endif
using namespace QMarkdownPrivate;

class AnimationTick : public QObject {
    Q_OBJECT
  signals:
    void advance();
};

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
    const auto mode = app.arguments().value(2);
    if (!mode.isEmpty() && (mode.size() != 1 || !QStringLiteral("ABCD").contains(mode)))
        return 2;
    const bool control = mode == "B" || mode == "C";
    const bool animated = mode == "C" || mode == "D";
    QQmlEngine engine;
    QQmlComponent component(&engine);
    component.setData(control ? "import QtQuick\nRectangle { width: 48; height: 64; color: 'blue' }"
                              : "import QMarkdown\nMarkdownReader { width:480; height:640 }",
                      QUrl());
    if (!component.isReady())
        qFatal("%s", qPrintable(component.errorString()));
    bool updates = false;
#ifdef M55_UPDATES
    updates = app.arguments().value(3) == "--updates";
#endif
#ifdef M56_ALIGNMENT
    const auto variant = app.arguments().value(3);
#ifdef M57_PHASE
#ifdef M59_READER
    constexpr bool skipFirst = false;
    updates = variant == "--control" || variant == "--settled" || variant == "--every";
#ifdef M511_PUBLICATION
    updates = updates || variant == "--coalesced";
#endif
#else
#ifdef M58_TIMING
    const bool earlyFirst = variant == "--earlyfirst";
    const bool skipFirst = variant == "--skipfirst" || earlyFirst;
    constexpr bool skipRecurring = false;
#else
    const bool skipFirst = variant == "--skipfirst" || variant == "--suppress";
    const bool skipRecurring = variant == "--firstonly" || variant == "--suppress";
#endif
    updates = variant == "--control" || skipFirst || skipRecurring;
#endif
#else
    updates = variant == "--control" || variant == "--treatment";
#endif
#endif
    const bool capture = updates || app.arguments().value(3) == "--startup";
    if (app.arguments().size() > 3 && (!capture || mode != "A" || app.arguments().size() != 4))
        return 2;
    std::unique_ptr<StartupCapture> probe;
#ifdef M55_UPDATES
    std::unique_ptr<UpdateCapture> trace;
    UpdateWindow window;
#else
    QQuickWindow window;
#endif
    if (capture)
        probe = std::make_unique<StartupCapture>(window);
#ifdef M55_UPDATES
    if (updates) {
        trace = std::make_unique<UpdateCapture>(*probe, window);
        window.trace = trace.get();
    }
#endif
    window.resize(480, 640);
    int bytes = app.arguments().at(1).toInt();
    auto source = workload(bytes, bytes == 10240);
    const bool native = app.platformName() == "wayland";
    std::unique_ptr<QQuickItem> reader(qobject_cast<QQuickItem *>(component.create()));
#ifdef M55_UPDATES
    if (trace)
        trace->attach(window, reader->findChild<DocumentSurface *>());
#endif
    reader->setParentItem(window.contentItem());
    auto surface = reader->findChild<DocumentSurface *>();
#ifdef M59_READER
    if (surface)
        surface->policy = variant == "--every" ? DocumentSurface::Every :
                          variant == "--settled" ? DocumentSurface::Settled : DocumentSurface::Control;
#ifdef M511_PUBLICATION
    if (surface && variant == "--coalesced") {
        surface->policy = DocumentSurface::Every;
        surface->coalesced = true;
    }
#endif
    const bool repeat = qEnvironmentVariableIsSet("M59_REPEAT");
#endif
    auto state = control ? nullptr : surface->coordinator();
    if (state) {
        state->style()->setBodyFont(body);
        state->style()->setInlineCodeFont(code);
        state->style()->setCodeBlockFont(code);
    }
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
#ifndef M59_READER
    if (updates && (QString::fromLatin1(qVersion()) != "6.12.0" || api != QSGRendererInterface::Vulkan))
        return 2;
#endif
    report(
        {{"qt", qVersion()},
         {"mode", mode},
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
    auto proxyId = [](auto *proxy) { return qint64(wl_proxy_get_id(reinterpret_cast<wl_proxy *>(proxy))); };
    QJsonArray requests;
    if (native) {
        observer.init(window);
        if (!observer.surface || !observer.object || !observer.clockKnown ||
            observer.clock != CLOCK_MONOTONIC)
            return 3;
        auto interrupted = [](const char *reason) {
            qWarning("desktop interrupted: %s", reason);
            std::_Exit(75);
        };
        auto focus = [&window, interrupted] {
            if (!window.isActive())
                interrupted("activeChanged (focus loss)");
        };
        focus();
        QObject::connect(&window, &QWindow::activeChanged, &app, focus);
        QObject::connect(&window, &QWindow::screenChanged, &app, [=] { interrupted("screenChanged"); });
        QObject::connect(&window, &QWindow::widthChanged, &app, [=] { interrupted("widthChanged"); });
        QObject::connect(&window, &QWindow::heightChanged, &app, [=] { interrupted("heightChanged"); });
        QObject::connect(window.screen(), &QScreen::geometryChanged, &app,
                         [=] { interrupted("geometryChanged"); });
        QObject::connect(window.screen(), &QScreen::refreshRateChanged, &app,
                         [=] { interrupted("refreshRateChanged"); });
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
    if (state) {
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
    }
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
    // The GUI thread is blocked during synchronization. Copy the latest
    // advancement before it can race ahead of this frame's rendering.
    struct Stamps {
        qint64 advance = 0, request = 0, syncStart = 0, syncEnd = 0, renderStart = 0;
        qint64 tick = 0;
    } gui, frame;
    std::deque<Stamps> stamps;
    auto beforeSync = QObject::connect(
        &window, &QQuickWindow::beforeSynchronizing, &window,
        [&] {
            if (tracking) {
                frame = gui;
                frame.syncStart = motion.nsecsElapsed();
            }
        },
        Qt::DirectConnection);
    auto beforeRender = QObject::connect(
        &window, &QQuickWindow::beforeRendering, &window,
        [&] {
            if (tracking)
                frame.renderStart = motion.nsecsElapsed();
        },
        Qt::DirectConnection);
    auto sync = QObject::connect(
        &window, &QQuickWindow::afterSynchronizing, &window,
        [&] {
            if (tracking)
                frame.syncEnd = motion.nsecsElapsed();
            armed = pending.exchange(false);
            if (probe && armed)
                probe->current->tick = frame.tick;
            if (native && window.effectiveDevicePixelRatio() != 1.25) {
                qWarning("desktop interrupted: effectiveDevicePixelRatio changed");
                std::_Exit(75);
            }
            if (control) {
                exact = 1;
                first = !composition;
                return;
            }
            exact = 0;
            auto f = surface->snapshot();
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
            } else if (armed && tracking && ns >= warmup && ns < end) {
                feedback = &frames.emplace_back();
                if (!mode.isEmpty())
                    stamps.push_back(frame);
            }
            if (probe && armed) {
                // Use the same signal timestamps as the authoritative measurement.
                const auto offset = probe->motion;
                auto &r = *probe->current;
                r.sync = offset + frame.syncStart;
                r.synced = offset + frame.syncEnd;
                r.render = offset + frame.renderStart;
                r.submission = offset + ns;
            }
            if (feedback) {
                feedback->submission = ns;
                if (native) {
                    observer.request(*feedback);
                    requests.append(proxyId(feedback->feedback));
                }
            }
        },
        Qt::DirectConnection);
    std::atomic<qint64> lastSwap = 0;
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
            if (armed && tracking) {
                if (probe) {
                    probe->current->swap = probe->motion + ns;
                    probe->completed = probe->count;
                }
                lastSwap = ns;
                if (!animated || ns >= end) {
                    if (animated)
                        tracking = false;
                    QMetaObject::invokeMethod(&loop, "quit", Qt::QueuedConnection);
                }
            }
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
    if (probe)
        probe->document = probe->clock.durationTo(timer).count();
    if (control)
        window.update();
    else
        state->setMarkdown(source);
    auto submitted = timer.nsecsElapsed();
    wait([&] { return control ? swapped.load() != 0 : settled(); });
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
        if (control)
            return QJsonObject{{"elapsedNs", timer.nsecsElapsed()}};
        return QJsonObject{{"paints", paints},
                           {"preparations", preparations},
                           {"evictions", evictions},
                           {"uploads", surface->uploads.load()},
                           {"cpuEvictions", surface->snapshot()->cpuEvictions},
                           {"gpuEvictions", surface->gpuEvictions.load()},
                           {"elapsedNs", timer.nsecsElapsed()}};
    };
    auto markUpdate = [&](const char *name, qint64 tick) {
#ifdef M55_UPDATES
        if (trace)
            trace->mark(name, tick);
#else
        Q_UNUSED(name);
        Q_UNUSED(tick);
#endif
    };
    double travel = 720;
    if (control) {
        report({{"compositionNs", composition}, {"swapNs", firstSwap}, {"reverse", snapshot()}});
    } else {
        auto start = snapshot();
        auto raster = surface->snapshot()->rasterNs;
        travel = qMin(720., reader->property("contentHeight").toDouble() - 640.);
        if (travel <= 0)
            return 4;
        auto traverse = [&](int from, int dir) {
            for (int i = 1; i <= 60; i++) {
                auto prior = surface->snapshot()->generation;
                markUpdate("traverse", i);
                reader->setProperty("contentY", travel * (from + i * dir) / 60.);
                markUpdate("traversed", i);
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
    }
    AnimationTick tick;
    QQmlComponent animation(&engine);
    if (animated) {
        animation.setData("import QtQuick\nFrameAnimation { required property QtObject target; "
                          "running: true; onTriggered: target.advance() }",
                          QUrl());
    }
    auto advance = [&] {
#ifdef M57_PHASE
        if (trace) {
            trace->motionTick = gui.tick + 1;
#ifndef M59_READER
            surface->suppressAlignment = gui.tick == 0 ? skipFirst : skipRecurring;
#endif
            if (!gui.tick)
                trace->mark("beginMotion", skipFirst);
        }
#endif
        gui.advance = motion.nsecsElapsed();
        ++gui.tick;
        auto pos = std::fmod(gui.advance * 720e-9, 2 * travel);
        auto y = qMin(pos, 2 * travel - pos);
        if (control)
            reader->setPosition({0.6 * y, 0.8 * y});
        else {
            markUpdate("setter", gui.tick);
#ifdef M59_READER
            if (repeat) {
                // Multiple setters, reversal, stationary intervals and fresh starts.
                auto phase = gui.tick % 32;
                y = phase < 8 ? 0.25 : phase < 20 ? phase * 2.125 : (32 - phase) * 2.125;
                if (phase >= 8) {
                    reader->setProperty("contentY", y + 0.625);
                    reader->setProperty("contentY", y - 0.125);
                }
            }
#endif
            reader->setProperty("contentY", y);
            markUpdate("set", gui.tick);
#ifdef M58_TIMING
            if (earlyFirst && gui.tick == 1) {
                markUpdate("early", gui.tick);
                surface->update();
                markUpdate("earlyReturn", gui.tick);
            }
#endif
        }
        pending = true;
        gui.request = motion.nsecsElapsed();
        markUpdate("explicit", gui.tick);
        window.update();
        markUpdate("updated", gui.tick);
        if (probe) {
            auto updated = motion.nsecsElapsed();
            if (probe->updates.size() == probe->updates.capacity())
                qFatal("startup update overflow");
            probe->updates.push_back({gui.advance, gui.request, updated});
        }
    };
    const auto motionOffset = timer.nsecsElapsed();
    motion.start();
    if (probe)
        probe->motion = probe->clock.durationTo(motion).count();
#if defined(M56_ALIGNMENT) && !defined(M57_PHASE)
    if (trace) {
        surface->suppressAlignment = variant == "--treatment";
        trace->mark("beginMotion", surface->suppressAlignment);
    }
#endif
    tracking = true;
    if (animated) {
        QObject::connect(&tick, &AnimationTick::advance, &app, advance);
        std::unique_ptr<QObject> driver(
            animation.createWithInitialProperties({{"target", QVariant::fromValue(&tick)}}));
        if (!driver)
            qFatal("%s", qPrintable(animation.errorString()));
        // End on a completed swap so an in-flight measured frame is never truncated.
        QTimer watchdog;
        QObject::connect(&watchdog, &QTimer::timeout, &app, [&] {
            auto ns = motion.nsecsElapsed();
            if (ns - lastSwap > (native && ns >= warmup ? 100000000LL
                                 : native               ? 2000000000LL
                                                        : 15000000000LL))
                qFatal("animation swap timeout");
        });
        watchdog.start(50);
        window.update();
        loop.exec();
    } else {
        while (motion.nsecsElapsed() < end) {
            advance();
            deadline.start(native && motion.nsecsElapsed() >= warmup ? 100 : native ? 2000 : 15000);
            loop.exec();
            if (probe)
                probe->updates.back().returned = motion.nsecsElapsed();
            deadline.stop();
        }
    }
#ifdef M56_ALIGNMENT
    if (trace) {
#ifdef M57_PHASE
        trace->motionTick = 0;
#endif
        surface->suppressAlignment = false;
        trace->mark("endMotion");
    }
#endif
    tracking = false;
#ifdef M511_PUBLICATION
    if (trace) {
        QEventLoop settle;
        QTimer::singleShot(150, &settle, &QEventLoop::quit);
        settle.exec();
        trace->mark("settled", surface->pendingId);
    }
#endif
    if (native) {
        QTimer::singleShot(500, &loop, &QEventLoop::quit);
        loop.exec();
    }
    for (auto c : {beforeSync, beforeRender, sync, render, swap})
        QObject::disconnect(c);
    QJsonArray rows;
    for (auto &f : frames) {
        if (!mode.isEmpty()) {
            const auto &stamp = stamps.at(rows.size());
            f.row["tick"] = stamp.tick;
            f.row["advanceNs"] = stamp.advance;
            f.row["requestNs"] = stamp.request;
            f.row["syncStartNs"] = stamp.syncStart;
            f.row["syncEndNs"] = stamp.syncEnd;
            f.row["renderStartNs"] = stamp.renderStart;
        }
        f.row["serial"] = rows.size();
        f.row["submissionNs"] = f.submission;
        f.row["swapNs"] = f.swap;
        rows.append(f.row);
    }
    rusage usage{};
    getrusage(RUSAGE_SELF, &usage);
    QJsonObject result{{"frames", rows},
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
                       {"rssKiB", qint64(usage.ru_maxrss)}};
    if (probe)
        result["startup"] = probe->record(warmup, end);
#ifdef M55_UPDATES
#ifdef M56_ALIGNMENT
    if (trace)
        result["alignment"] = trace->alignment(variant.mid(2), window.effectiveDevicePixelRatio(),
                                               result["startup"].toObject()["renders"].toArray().size());
#endif
#ifdef M59_READER
    if (trace)
        result["reader"] = QJsonObject{{"version", 1}, {"repeat", repeat}};
#ifdef M511_PUBLICATION
    if (trace) {
        QJsonArray syncs;
        for (size_t i = 0; i < probe->completed.load(); ++i) {
            const auto &g = trace->generations[i];
            syncs.append(QJsonArray{qint64(g.epoch), qint64(g.exactGeneration)});
        }
        result["publication"] = QJsonObject{{"version", 1}, {"sync", syncs},
                                             {"complete", settled()}};
    }
#endif
#endif
    if (trace)
        result["updateTrace"] = trace->record(result["startup"].toObject()["renders"].toArray().size());
#endif
    report(result);
    return 0;
}

#include "viewer.moc"
