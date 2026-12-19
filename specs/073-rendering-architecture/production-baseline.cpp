// Test-only viewer for the released library's normal QML entry point.
// Compile with: c++ -std=c++17 -O2 -fPIC -no-pie production-baseline.cpp $(pkg-config --cflags --libs Qt6Quick) -o production-baseline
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

int main(int argc, char **argv)
{
    QGuiApplication app(argc, argv);
    const int bytes = app.arguments().value(1, "102400").toInt();
    if (bytes < 1024) return 1;
    // Fixed raster-coordinate font sizes match the released layout benchmark.
    QFont body("DejaVu Sans"); body.setPixelSize(16);
    QFont code("DejaVu Sans Mono"); code.setPixelSize(16);
    if (QFontInfo(body).family() != body.family() || QFontInfo(code).family() != code.family()) return 2;
    QGuiApplication::setFont(body);
    const QString unit = "Plain text with several words to wrap at the fixed viewport width.\n\n"
        "A **strong** and *emphasized* paragraph with `code`.\n\n"
        "``` cpp\nint value = 42;\n```\n\n"
        "> - Outer\n>   - Inner **value**\n\n";
    QString source;
    while (source.size() + unit.size() <= bytes - 2) source += unit;
    source += QString(bytes - 2 - source.size(), u'x') + "\n\n";

    QQmlEngine engine;
    QQmlComponent component(&engine);
    component.setData("import QtQuick\nimport QMarkdown\n"
        "Flickable { clip: true; width: 480; height: 640; contentWidth: width; contentHeight: view.contentHeight; "
        "MarkdownView { id: view; objectName: 'view'; width: 480 } }", {});
    if (!component.isReady()) { QTextStream(stderr) << component.errorString(); return 3; }
    std::unique_ptr<QObject> root(component.create());
    auto *viewport = qobject_cast<QQuickItem *>(root.get());
    auto *view = root ? root->findChild<QQuickItem *>("view") : nullptr;
    if (!viewport || !view) return 4;
    auto *style = view->property("style").value<QObject *>();
    if (!style) return 5;
    style->setProperty("bodyFont", body);
    style->setProperty("codeBlockFont", code);
    style->setProperty("inlineCodeFont", code);

    QQuickWindow window;
    window.resize(480, 640);
    viewport->setParentItem(window.contentItem());
    QElapsedTimer timer;
    QJsonArray scrollIntervals;
    double firstFrame = -1, previousFrame = 0;
    int frames = 0;
    QTimer deadline;
    deadline.setSingleShot(true);
    QObject::connect(&deadline, &QTimer::timeout, &app, [&] { app.exit(6); });
    QObject::connect(&window, &QQuickWindow::frameSwapped, &app, [&] {
        const double now = timer.nsecsElapsed() / 1e6;
        if (firstFrame < 0) {
            if (view->property("contentHeight").toDouble() <= 0) { window.update(); return; }
            firstFrame = now;
        } else scrollIntervals.append(now - previousFrame);
        previousFrame = now;
        if (++frames > 60) { app.quit(); return; }
        viewport->setProperty("contentY", frames * 12.0);
        window.update();
    }, Qt::QueuedConnection);
    timer.start();
    view->setProperty("markdown", source);
    window.show();
    deadline.start(60000);
    const int result = app.exec();
    viewport->setParentItem(nullptr);
    if (result) return result;
    struct rusage memory{};
    getrusage(RUSAGE_SELF, &memory);
    QJsonObject report{
        {"qt", qVersion()}, {"platform", QGuiApplication::platformName()},
        {"graphicsApi", int(window.rendererInterface()->graphicsApi())},
        {"devicePixelRatio", window.effectiveDevicePixelRatio()}, {"sourceBytes", bytes},
        {"firstSwapMs", firstFrame}, {"scrollSwapIntervalsMs", scrollIntervals},
        {"peakRssKiB", qint64(memory.ru_maxrss)}
    };
    QTextStream(stdout) << QJsonDocument(report).toJson();
}
