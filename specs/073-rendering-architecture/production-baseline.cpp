// Test-only viewer for the released library's normal QML entry point.
#include <QQuickPaintedItem>
#include <cmath>
#include <QElapsedTimer>
#include <QFontInfo>
#include <QGuiApplication>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QQmlComponent>
#include <QQmlEngine>
#include <QQuickItem>
#include <QQuickWindow>
#include <QTextStream>
#include <QTimer>
#include <memory>
#include <sys/resource.h>
#include <QCryptographicHash>
#include <QFile>
#include <QScreen>
#include <atomic>
#include "private/document.h"
#include "private/viewstate.h"
#include "desktop/observer.h"
using namespace QMarkdownPrivate;
static void require(bool ok, const char *why) {
    if (!ok)
        qFatal("%s", why);
}
#include "helpers.h"

static void report(QJsonObject row) {
    QTextStream(stdout) << QJsonDocument(row).toJson(QJsonDocument::Compact) << Qt::endl;
}
#ifdef PROBE
extern std::atomic<long long> paintCalls, paintNs, requests, requestedBytes;
static void snapshot(QString phase, QQuickItem *view) {
    report({{"phase", phase},
            {"items", items(view)},
            {"paintCalls", paintCalls.exchange(0)},
            {"paintNs", paintNs.exchange(0)},
            {"uploads", requests.exchange(0)},
            {"bytes", requestedBytes.exchange(0)}});
}
#endif

int main(int argc, char **argv) {
    QGuiApplication app(argc, argv);
    const int bytes = app.arguments().value(1, "102400").toInt();
    if (bytes < 1024)
        return 1;
    // Fixed raster-coordinate font sizes match the released layout benchmark.
    QFont body("DejaVu Sans");
    body.setPixelSize(16);
    QFont code("DejaVu Sans Mono");
    code.setPixelSize(16);
    if (QFontInfo(body).family() != body.family() || QFontInfo(code).family() != code.family())
        return 2;
    QGuiApplication::setFont(body);
    const QString source = workload(bytes, bytes == 10240);
    const QString mode = app.arguments().value(2);

    QQmlEngine engine;
    QQmlComponent component(&engine);
    component.setData("import QtQuick\nimport QMarkdown\n"
                      "Flickable { clip: true; width: 480; height: 640; contentWidth: width; "
                      "contentHeight: view.contentHeight; "
                      "MarkdownView { id: view; objectName: 'view'; width: 480 } }",
                      {});
    if (!component.isReady()) {
        QTextStream(stderr) << component.errorString();
        return 3;
    }
    std::unique_ptr<QObject> root(component.create());
    auto *viewport = qobject_cast<QQuickItem *>(root.get());
    auto *view = root ? root->findChild<QQuickItem *>("view") : nullptr;
    if (!viewport || !view)
        return 4;
    auto *style = view->property("style").value<QObject *>();
    if (!style)
        return 5;
    style->setProperty("bodyFont", body);
    style->setProperty("codeBlockFont", code);
    style->setProperty("inlineCodeFont", code);

    QQuickWindow window;
    window.resize(480, 640);
    viewport->setParentItem(window.contentItem());
    window.setMinimumSize(window.size());
    window.setMaximumSize(window.size());
    window.show();
    while (!window.isExposed())
        QCoreApplication::processEvents();
    // Wait for Wayland fractional scale after the initial integer buffer scale.
    QEventLoop startup;
    QTimer::singleShot(250, &startup, &QEventLoop::quit);
    startup.exec();
    QFile maps("/proc/self/maps");
    maps.open(QFile::ReadOnly);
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
         {"mode", mode},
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
    QElapsedTimer timer;
    if (mode == "model") {
        timer.start();
        auto parsed = parse(source);
        require(!parsed.isEmpty(), "Empty parse");
        report({{"parseNs", timer.nsecsElapsed()}});
        auto projected = projectDocument(parsed);
        BlockModel model;
        int resets = 0;
        QObject::connect(&model, &QAbstractItemModel::modelReset, &app, [&] { ++resets; });
        timer.start();
        model.replace(projected.blocks);
        report({{"replaceNs", timer.nsecsElapsed()}, {"resets", resets}});
    } else if (mode == "layout") {
        window.hide();
        QCoreApplication::processEvents();
        timer.start();
        view->setProperty("markdown", source);
        settle(view);
        report({{"layoutNs", timer.nsecsElapsed()},
                {"items", items(view)},
                {"height", view->property("contentHeight").toDouble()}});
    } else {
        ::Presentation observer;
        std::deque<Frame> frames;
        const bool sustained = mode == "motion";
        if (sustained) {
            observer.init(window);
            require(observer.object && observer.surface && observer.clockKnown,
                    "Missing presentation protocol");
        }
        QEventLoop loop;
        std::atomic<bool> pending = false;
        bool armed = false, tracking = false;
        qint64 render = 0, swap = 0;
        // Synchronization runs while the GUI thread is blocked. Ignore unsolicited frames.
        auto sync = QObject::connect(
            &window, &QQuickWindow::beforeSynchronizing, &window,
            [&] { armed = pending.exchange(false) && view->property("contentHeight").toDouble() > 0; },
            Qt::DirectConnection);
        auto rendered = QObject::connect(
            &window, &QQuickWindow::afterRendering, &window,
            [&] {
                if (!armed)
                    return;
                render = timer.nsecsElapsed();
                if (tracking && render >= 2000000000LL && render < 7000000000LL) {
                    auto &frame = frames.emplace_back();
                    frame.submission = render;
                    observer.request(frame);
                }
            },
            Qt::DirectConnection);
        auto swapped = QObject::connect(
            &window, &QQuickWindow::frameSwapped, &window,
            [&] {
                if (!armed)
                    return;
                armed = false;
                swap = timer.nsecsElapsed();
                if (!frames.empty() && frames.back().submission == render)
                    frames.back().swap = swap;
                QMetaObject::invokeMethod(&loop, "quit", Qt::QueuedConnection);
            },
            Qt::DirectConnection);
        auto draw = [&] {
            pending = true;
            window.update();
            loop.exec();
        };
        timer.start();
        view->setProperty("markdown", source);
        draw();
        report({{"renderNs", render}, {"swapNs", swap}});
        settle(view);
        const double travel = qMin(720., view->property("contentHeight").toDouble() - 640.);
        require(travel > 0, "No scroll range");
        if (sustained) {
            timer.restart();
            tracking = true;
            while (timer.elapsed() < 7000) {
                double pos = std::fmod(timer.nsecsElapsed() * 720e-9, 2 * travel);
                viewport->setProperty("contentY", qMin(pos, 2 * travel - pos));
                draw();
            }
            tracking = false;
            QTimer::singleShot(500, &loop, &QEventLoop::quit);
            loop.exec();
            QJsonArray rows;
            for (auto &frame : frames) {
                frame.row["serial"] = rows.size();
                frame.row["submissionNs"] = frame.submission;
                frame.row["swapNs"] = frame.swap;
                rows.append(frame.row);
            }
            report({{"frames", rows}, {"clock", qint64(observer.clock)}});
        } else {
#ifdef PROBE
            snapshot("initial", view);
            if (mode == "control") {
                window.grabWindow().save("content.png");
                for (auto *item : view->findChildren<QQuickPaintedItem *>())
                    item->update();
                draw();
                snapshot("redraw", view);
            }
#endif
            draw();
            for (int dir : {1, -1}) {
                QJsonArray intervals;
                for (int step = 1; step <= 60; ++step) {
                    double y = travel * step / 60;
                    viewport->setProperty("contentY", dir == 1 ? y : travel - y);
                    auto previous = swap;
                    draw();
                    intervals.append(swap - previous);
                }
                QString phase = dir == 1 ? "forward" : "reverse";
#ifdef PROBE
                snapshot(phase, view);
#else
                report({{phase, intervals}});
#endif
            }
        }
        QObject::disconnect(sync);
        QObject::disconnect(rendered);
        QObject::disconnect(swapped);
    }
    struct rusage memory{};
    getrusage(RUSAGE_SELF, &memory);
    report({{"rssKiB", qint64(memory.ru_maxrss)}});
    viewport->setParentItem(nullptr);
}
