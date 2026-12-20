
#include "private/documentsurface.h"
#include <QQmlComponent>
#include <QQmlEngine>
#include <QQuickItem>
#include <QQuickWindow>
#include <QSignalSpy>
#include <QFontMetricsF>
#include <QDir>
#include <QMetaProperty>
#include <QWheelEvent>
#include <QPointingDevice>
#include <QtTest/QTest>
#include <QtQml/QQmlExtensionPlugin>
#include <memory>
#ifdef QMARKDOWN_STATIC
Q_IMPORT_QML_PLUGIN(QMarkdownPlugin)
#endif
class CodeBlocksTest : public QObject {
    Q_OBJECT
    static QQuickItem *named(QQuickItem *root, const QString &name) {
        if (root->objectName() == name && root->isVisible()) return root;
        for (auto *child : root->childItems()) if (auto *found = named(child, name)) return found;
        return nullptr;
    }
    static std::unique_ptr<QQuickItem> create(QQmlEngine &engine, bool legacy = false) {
        QQmlComponent component(&engine);
        const QByteArray header = legacy ? "" : "required property string language; required property string languageId; required property string languageName; required property string infoString; required property bool fenced;";
        component.setData(R"QML(import QtQuick; import QMarkdown; MarkdownView { width: 240;
            property string growingSource: ""
            function bindSource() { markdown = Qt.binding(function() { return growingSource }) }
            property Component hostBar: Component { Item {
                required property int orientation; required property real position; required property real size;
                required property bool active; required property var requestPosition;
                objectName: orientation === Qt.Vertical ? 'verticalBar' : 'horizontalBar'
                function move(value: real) { requestPosition(value) }
            } }
            property Component invalidBar: Component { Rectangle { objectName: 'invalidBar' } }
            function useBars() { codeBlockScrollBar = hostBar }
            function invalidBars() { codeBlockScrollBar = invalidBar }
            codeBlockActions: Item { objectName: 'header'; required property string codeText; required property var requestCopy; )QML" + header + " implicitHeight: 24; function copy() { requestCopy() } } }", {});
        auto result = std::unique_ptr<QQuickItem>(qobject_cast<QQuickItem *>(component.create()));
        if (!result) qWarning().noquote() << component.errorString();
        return result;
    }
    static int sourceLines(QQuickItem *view) {
        auto surface = view->findChild<QMarkdownPrivate::DocumentSurface *>();
        if (!surface || !surface->complete() || !surface->exact() || surface->snapshot()->blocks.isEmpty())
            return 0;
        const auto &block = surface->snapshot()->blocks.first();
        int count = 0;
        for (const auto &line : block.lines) {
            const int offset = line.start - block.start;
            if (!offset || (offset < block.source.size() && block.source.at(offset - 1) == u'\n')) ++count;
        }
        return count;
    }
private slots:
    void streamedViewport_data() {
        QTest::addColumn<bool>("binding");
        QTest::addColumn<bool>("rich");
        QTest::newRow("append") << false << true;
        QTest::newRow("growing-source") << true << true;
        QTest::newRow("append-plain") << false << false;
        QTest::newRow("growing-source-plain") << true << false;
    }
    void streamedViewport() {
        QFETCH(bool, binding); QFETCH(bool, rich);
        QQmlEngine engine; auto view = create(engine); QVERIFY(view);
        QQuickWindow window; window.resize(240, 320);
        view->setParentItem(window.contentItem()); window.show();
        QSignalSpy navigation(view.get(), SIGNAL(navigationRequested(QRectF)));
        view->setProperty("streamingEnabled", true);
        view->setProperty("codeBlockHeightLimitEnabled", true);
        view->setProperty("codeBlockMinimumLines", 2);
        view->setProperty("codeBlockMaximumLines", 3);
        view->setProperty("codeBlockWrapEnabled", false);
        view->setProperty("codeBlockLineNumbersVisible", rich);
        QString source = "```cpp\nshort\n";
        if (binding) {
            view->setProperty("growingSource", source);
            QVERIFY(QMetaObject::invokeMethod(view.get(), "bindSource"));
        } else view->setProperty("markdown", source);
        QVERIFY(QMetaObject::invokeMethod(view.get(), "flushMarkdown"));
        QTRY_VERIFY(named(view.get(), "codeViewport"));
        auto *viewport = named(view.get(), "codeViewport");
        auto append = [&](const QString &chunk) {
            source += chunk;
            if (binding) view->setProperty("growingSource", source);
            else QVERIFY(QMetaObject::invokeMethod(view.get(), "appendMarkdown", Q_ARG(QString, chunk)));
            QVERIFY(QMetaObject::invokeMethod(view.get(), "flushMarkdown"));
        };
        auto bottom = [&] { return qMax(0.0, viewport->property("contentHeight").toReal() - viewport->height()); };
        auto capture = [&](const QString &name) {
            const auto directory = qEnvironmentVariable("QMARKDOWN_STREAM_CAPTURE");
            if (directory.isEmpty() || binding || !rich) return;
            QDir().mkpath(directory);
            QTest::qWait(30);
            QVERIFY(window.grabWindow().save(directory + "/" + name + ".png"));
        };
        capture("01-before-overflow");
        append(QString("long line " + QString(100, 'x') + "\n").repeated(8));
        QTRY_VERIFY(bottom() > 0);
        QTRY_COMPARE(viewport->property("contentY").toReal(), bottom());
        QCOMPARE(named(view.get(), "codeViewport"), viewport);
        capture("02-following");
        viewport->setProperty("contentY", 20.0);
        viewport->setProperty("contentX", 30.0);
        append("another\n");
        QTRY_COMPARE(viewport->property("contentY").toReal(), 20.0);
        QTRY_COMPARE(viewport->property("contentX").toReal(), 30.0);
        capture("03-paused");
        view->setProperty("selectionEnabled", true);
        append("selection enabled\n");
        QTRY_COMPARE(viewport->property("contentY").toReal(), 20.0);
        view->setProperty("codeBlockWrapEnabled", true);
        QTRY_COMPARE(viewport->property("contentX").toReal(), 0.0);
        view->setProperty("codeBlockWrapEnabled", false);
        view->setProperty("codeBlockMaximumLines", 4);
        QTest::qWait(20);
        QTRY_COMPARE(viewport->property("contentY").toReal(), 20.0);
        viewport->setProperty("contentY", bottom());
        append("following again\n");
        QTRY_VERIFY(named(view.get(), "header")->property("codeText").toString().endsWith("following again\n"));
        QTRY_COMPARE(viewport->property("contentY").toReal(), bottom());
        view->setProperty("searchActive", true);
        view->setProperty("searchQuery", "short");
        QTRY_COMPARE(view->property("searchResultCount").toInt(), 1);
        QVERIFY(QMetaObject::invokeMethod(view.get(), "searchNext"));
        QTRY_COMPARE(viewport->property("contentY").toReal(), 0.0);
        QTRY_VERIFY(!navigation.isEmpty());
        navigation.clear();
        append("after Find\n");
        QTest::qWait(20);
        QTRY_COMPARE(viewport->property("contentY").toReal(), 0.0);
        view->setProperty("searchActive", false);
        viewport->setProperty("contentY", bottom());
        source += "pending before disable\n";
        if (binding) view->setProperty("growingSource", source);
        else QVERIFY(QMetaObject::invokeMethod(view.get(), "appendMarkdown", Q_ARG(QString, QString("pending before disable\n"))));
        view->setProperty("streamingEnabled", false);
        QTRY_VERIFY(named(view.get(), "header")->property("codeText").toString().contains("pending before disable"));
        QTRY_COMPARE(viewport->property("contentY").toReal(), bottom());
        view->setProperty("streamingEnabled", true);
        append("```\n");
        QTest::qWait(30);
        const auto closedY = viewport->property("contentY").toReal();
        append("\nOutside the fence\n");
        QTest::qWait(30);
        QCOMPARE(viewport->property("contentY").toReal(), closedY);
        QCOMPARE(navigation.size(), 0);
        view->setProperty("markdown", "```cpp\nreplacement\n```");
        QTRY_VERIFY((viewport = named(view.get(), "codeViewport")) && viewport->property("contentY").toReal() == 0);
    }
    void initialLongStreamStartsAtTop() {
        QQmlEngine engine; auto view = create(engine); QVERIFY(view);
        QQuickWindow window; window.resize(240, 320);
        view->setParentItem(window.contentItem()); window.show();
        view->setProperty("streamingEnabled", true);
        view->setProperty("codeBlockHeightLimitEnabled", true);
        view->setProperty("codeBlockMinimumLines", 2);
        view->setProperty("codeBlockMaximumLines", 3);
        view->setProperty("markdown", "```cpp\n" + QString("line\n").repeated(20));
        QVERIFY(QMetaObject::invokeMethod(view.get(), "flushMarkdown"));
        QTRY_VERIFY(named(view.get(), "codeViewport"));
        auto *viewport = named(view.get(), "codeViewport");
        QTRY_VERIFY(viewport->property("contentHeight").toReal() > viewport->height());
        QTest::qWait(30);
        QCOMPARE(viewport->property("contentY").toReal(), 0.0);
    }
    void defaultsAndLegacyHeader() {
        QQmlEngine engine; auto view = create(engine, true); QVERIFY(view);
        QQuickWindow window; window.resize(240, 320);
        view->setParentItem(window.contentItem()); window.show();
        QCOMPARE(view->property("codeBlockWrapEnabled").toBool(), true);
        QCOMPARE(view->property("codeBlockLineNumbersVisible").toBool(), false);
        QCOMPARE(view->property("codeBlockHeightLimitEnabled").toBool(), false);
        QCOMPARE(view->property("codeBlockViewportHeight").toReal(), 0.0);
        QCOMPARE(view->property("codeBlockHeightRatio").toReal(), 0.5);
        QCOMPARE(view->property("codeBlockMinimumLines").toInt(), 8);
        QCOMPARE(view->property("codeBlockMaximumLines").toInt(), 30);
        view->setProperty("markdown", "```CPP extra\nx\n```");
        QTRY_VERIFY(named(view.get(), "header"));
        QCOMPARE(named(view.get(), "header")->property("codeText").toString(), "x\n");
    }
    void metadataAndCopy_data() {
        QTest::addColumn<QString>("token"); QTest::addColumn<QString>("id"); QTest::addColumn<QString>("name");
        QTest::newRow("cpp") << "CPP" << "cpp" << "C++";
        QTest::newRow("python") << "Py" << "python" << "Python";
        QTest::newRow("shell") << "shell" << "bash" << "Bash";
        QTest::newRow("unknown") << "OddLang" << "OddLang" << "OddLang";
        QTest::newRow("empty") << "" << "" << "";
    }
    void metadataAndCopy() {
        QFETCH(QString, token); QFETCH(QString, id); QFETCH(QString, name);
        QQmlEngine engine; auto view = create(engine); QVERIFY(view);
        QQuickWindow window; window.resize(240, 320);
        view->setParentItem(window.contentItem()); window.show();
        const QString source = "\t😀é  \n\nlast\n";
        view->setProperty("markdown", "```" + token + "\n" + source + "```");
        QTRY_VERIFY(named(view.get(), "header"));
        auto *header = named(view.get(), "header");
        QCOMPARE(header->property("language").toString(), token);
        QCOMPARE(header->property("languageId").toString(), id);
        QCOMPARE(header->property("languageName").toString(), name);
        QCOMPARE(header->property("fenced").toBool(), true);
        QSignalSpy copy(view.get(), SIGNAL(codeBlockCopyRequested(QString)));
        QVERIFY(QMetaObject::invokeMethod(header, "copy"));
        QCOMPARE(copy.size(), 1); QCOMPARE(copy[0][0].toString(), source);
    }
    void lineGeometry_data() {
        QTest::addColumn<int>("count"); QTest::addColumn<bool>("wrap"); QTest::addColumn<bool>("highlight");
        for (int count : {1, 9, 10, 99, 100}) for (bool wrap : {false, true}) for (bool highlight : {false, true})
            QTest::newRow(qPrintable(QString::number(count) + (wrap ? "-wrap" : "-nowrap") + (highlight ? "-highlight" : "-plain"))) << count << wrap << highlight;
    }
    void lineGeometry() {
        QFETCH(int, count); QFETCH(bool, wrap); QFETCH(bool, highlight);
        QQmlEngine engine; auto view = create(engine); QVERIFY(view);
        QQuickWindow window; window.resize(240, 600); view->setParentItem(window.contentItem()); window.show();
        view->setProperty("codeBlockLineNumbersVisible", true);
        view->setProperty("codeBlockWrapEnabled", wrap);
        view->setProperty("syntaxHighlightingEnabled", highlight);
        QString source;
        for (int i = 0; i < count; ++i) source += (i % 2 ? QString() : QString(60, 'x')) + "\n";
        view->setProperty("markdown", "```cpp\n" + source + "```");
        QTRY_COMPARE(sourceLines(view.get()), count);
        {
            auto surface = view->findChild<QMarkdownPrivate::DocumentSurface *>();
            const auto &block = surface->snapshot()->blocks.first();
            QVERIFY(block.gutter > 0);
            QCOMPARE(block.source, source);
            QVERIFY(block.lines.first().top >= block.textOrigin.y());
            for (int line = 1; line < block.lines.size(); ++line)
                QVERIFY(block.lines[line].top > block.lines[line - 1].top);
        }
        auto *style = view->property("style").value<QObject *>();
        auto *codeStyle = style->property("codeBlock").value<QObject *>(); QVERIFY(codeStyle);
        style->setProperty("codeBlockColor", QColor(20, 30, 40, 100));
        QCOMPARE(codeStyle->property("lineNumberColor").value<QColor>(), QColor(20, 30, 40, 60));
        QVERIFY(codeStyle->setProperty("lineNumberColor", QColor(Qt::red)));
        QCOMPARE(codeStyle->property("lineNumberColor").value<QColor>(), QColor(Qt::red));
        const auto property = codeStyle->metaObject()->property(codeStyle->metaObject()->indexOfProperty("lineNumberColor"));
        QVERIFY(property.reset(codeStyle));
        QCOMPARE(codeStyle->property("lineNumberColor").value<QColor>(), QColor(20, 30, 40, 60));
    }
    void gutterTracksFontChanges() {
        QQmlEngine engine; auto view = create(engine); QVERIFY(view);
        QQuickWindow window; window.resize(240, 600); view->setParentItem(window.contentItem()); window.show();
        view->setProperty("codeBlockLineNumbersVisible", true);
        view->setProperty("markdown", "```\n" + QString("x\n").repeated(10) + "```");
        auto *style = view->property("style").value<QObject *>(); QVERIFY(style);
        auto font = style->property("codeBlockFont").value<QFont>();
        font.setPointSizeF(9); style->setProperty("codeBlockFont", font);
        QTRY_VERIFY(named(view.get(), "codeViewport"));
        auto gutterEnd = [&] { return named(view.get(), "codeViewport")->mapToItem(view.get(), QPointF()).x(); };
        QTRY_VERIFY(gutterEnd() > 16);
        const auto before = gutterEnd();
        font.setPointSizeF(21); style->setProperty("codeBlockFont", font);
        QTRY_VERIFY(gutterEnd() > before);
    }
    void wheelBoundaryHandoff_data() {
        QTest::addColumn<bool>("pixel");
        QTest::addColumn<bool>("parentHandler");
        QTest::newRow("wheel") << false << false;
        QTest::newRow("wheel-parent-handler") << false << true;
        QTest::newRow("trackpad") << true << false;
        QTest::newRow("trackpad-parent-handler") << true << true;
    }
    void wheelBoundaryHandoff() {
        QFETCH(bool, pixel);
        QFETCH(bool, parentHandler);
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData(R"(
import QtQuick
import QMarkdown
Flickable {
    id: outer
    property bool parentHandler: false
    property int observedWheels: 0
    WheelHandler {
        enabled: outer.parentHandler
        blocking: false
        onWheel: function(event) { outer.observedWheels++; event.accepted = false }
    }
    width: 240; height: 300; contentWidth: width; contentHeight: 1500
    MarkdownView {
        objectName: "reader"; width: 240; y: 100
        codeBlockWrapEnabled: false
        codeBlockHeightLimitEnabled: true; codeBlockMinimumLines: 1; codeBlockMaximumLines: 2
        markdown: "```\n" + ("long source line ".repeat(20) + "\n").repeat(40) + "```"
    }
}
)", {});
        std::unique_ptr<QQuickItem> outer(qobject_cast<QQuickItem *>(component.create()));
        QVERIFY2(outer, qPrintable(component.errorString()));
        outer->setProperty("parentHandler", parentHandler);
        QQuickWindow window; window.resize(240, 300); outer->setParentItem(window.contentItem()); window.show();
        QVERIFY(QTest::qWaitForWindowExposed(&window));
        QTRY_VERIFY(named(outer.get(), "codeViewport"));
        auto *viewport = named(outer.get(), "codeViewport");
        QTRY_VERIFY(viewport->height() > 0); QCoreApplication::processEvents();
        auto point = viewport->mapToScene(QPointF(20, viewport->height() / 2));
        QPointingDevice trackpad("test touchpad", 42, QInputDevice::DeviceType::TouchPad,
            QPointingDevice::PointerType::Finger, QInputDevice::Capability::Position | QInputDevice::Capability::Scroll, 1, 0);
        if (pixel) {
            QWheelEvent begin(point, window.mapToGlobal(point.toPoint()), QPoint(0,-40), QPoint(0,-120),
                Qt::NoButton, Qt::NoModifier, Qt::ScrollBegin, false, Qt::MouseEventSynthesizedBySystem, &trackpad);
            begin.setTimestamp(100);
            QCoreApplication::sendEvent(&window, &begin);
        }
        ulong timestamp = 100;
        auto wheel = [&](int direction = -1, bool horizontal = false, bool shift = false) {
            point = viewport->mapToScene(QPointF(20, viewport->height() / 2));
            // High-resolution Qt wheel events carry both pixel and angle deltas.
            QWheelEvent event(point, window.mapToGlobal(point.toPoint()), pixel ? (horizontal ? QPoint(direction * 40, 0) : QPoint(0, direction * 40)) : QPoint(),
                horizontal ? QPoint(direction * 120, 0) : QPoint(0, direction * 120),
                Qt::NoButton, shift ? Qt::ShiftModifier : Qt::NoModifier, pixel ? Qt::ScrollUpdate : Qt::NoScrollPhase, false,
                pixel ? Qt::MouseEventSynthesizedBySystem : Qt::MouseEventNotSynthesized,
                pixel ? &trackpad : QPointingDevice::primaryPointingDevice());
            timestamp += 16;
            event.setTimestamp(timestamp);
            QCoreApplication::sendEvent(&window, &event);
        };
        wheel();
        QTRY_VERIFY(viewport->property("contentY").toReal() > 0);
        QCOMPARE(outer->property("contentY").toReal(), 0.0);
        QCOMPARE(outer->property("observedWheels").toInt(), 0);
        const auto internalY = viewport->property("contentY");
        wheel(-1, true);
        QVERIFY(viewport->property("contentX").toReal() > 0);
        QCOMPARE(viewport->property("contentY"), internalY);
        const auto internalX = viewport->property("contentX").toReal();
        wheel(-1, false, true);
        QVERIFY(viewport->property("contentX").toReal() > internalX);
        QCOMPARE(viewport->property("contentY"), internalY);
        const auto edge = viewport->property("contentHeight").toReal() - viewport->height();
        viewport->setProperty("contentY", edge - 5);
        wheel();
        QCOMPARE(viewport->property("contentY").toReal(), edge);
        QCOMPARE(outer->property("contentY").toReal(), 0.0);
        wheel();
        wheel(); wheel();
        QTRY_VERIFY(outer->property("contentY").toReal() > 0);
        QMetaObject::invokeMethod(outer.get(), "cancelFlick");
        outer->setProperty("contentY", 0);
        const auto bottom = viewport->property("contentY").toReal();
        wheel(1);
        QVERIFY(viewport->property("contentY").toReal() < bottom);
        QCOMPARE(outer->property("contentY").toReal(), 0.0);
        viewport->setProperty("contentY", 5);
        wheel(1);
        QCOMPARE(viewport->property("contentY").toReal(), 0.0);
        QCOMPARE(outer->property("contentY").toReal(), 0.0);
        QMetaObject::invokeMethod(outer.get(), "cancelFlick");
        QTest::qWait(300); timestamp += 1000;
        outer->setProperty("contentY", 20);
        QCoreApplication::processEvents();
        wheel(1); wheel(1); wheel(1);
        QTRY_VERIFY(outer->property("contentY").toReal() < 20);
        QMetaObject::invokeMethod(outer.get(), "cancelFlick");
        outer->setProperty("contentY", 0);
        auto *reader = named(outer.get(), "reader"); QVERIFY(reader);
        reader->setProperty("markdown", "```\nshort\n```");
        QTRY_VERIFY((viewport = named(outer.get(), "codeViewport")) &&
                    viewport->property("contentHeight").toReal() <= viewport->height());
        wheel(); wheel(); wheel();
        QTRY_VERIFY(outer->property("contentY").toReal() > 0);
    }
    void wheelObserverAcceptance_data()
    {
        QTest::addColumn<bool>("blocking");
        QTest::addColumn<bool>("accepts");
        QTest::newRow("rejecting-blocker") << true << false;
        QTest::newRow("accepting-blocker") << true << true;
        QTest::newRow("passive-observer") << false << false;
    }
    void wheelObserverAcceptance()
    {
        // Assert delivery as well as scrolling, so a filtered device cannot
        // silently turn this into a test of Flickable alone.
        QFETCH(bool, blocking);
        QFETCH(bool, accepts);
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData(R"(
import QtQuick
Flickable {
    width: 240; height: 300; contentHeight: 1500
    id: outer
    property bool blocks: true
    property bool accepts: false
    property int observed: 0
    WheelHandler {
        blocking: outer.blocks
        onWheel: function(event) { outer.observed++; event.accepted = outer.accepts }
    }
}
)", {});
        std::unique_ptr<QQuickItem> outer(qobject_cast<QQuickItem *>(component.create()));
        QVERIFY2(outer, qPrintable(component.errorString()));
        outer->setProperty("blocks", blocking);
        outer->setProperty("accepts", accepts);
        QQuickWindow window; window.resize(240,300); outer->setParentItem(window.contentItem()); window.show();
        QVERIFY(QTest::qWaitForWindowExposed(&window));
        // Wayland's primary device need not be a mouse. WheelHandler accepts
        // Mouse by default; name the synthetic event device explicitly.
        QPointingDevice mouse("test wheel mouse", 43, QInputDevice::DeviceType::Mouse,
            QPointingDevice::PointerType::Generic,
            QInputDevice::Capability::Position | QInputDevice::Capability::Scroll, 1, 3);
        QWheelEvent event(QPointF(40,40), window.mapToGlobal(QPoint(40,40)), {}, QPoint(0,-120),
            Qt::NoButton, Qt::NoModifier, Qt::NoScrollPhase, false, Qt::MouseEventNotSynthesized, &mouse);
        event.setTimestamp(1000);
        QCoreApplication::sendEvent(&window, &event);
        QTest::qWait(150);
        QCOMPARE(outer->property("observed").toInt(), 1);
        if (blocking) QCOMPARE(outer->property("contentY").toReal(), 0.0);
        else QTRY_VERIFY(outer->property("contentY").toReal() > 0);
    }
    void plainSourceScrolling() {
        QQmlEngine engine; auto view = create(engine); QVERIFY(view);
        QQuickWindow window; view->setParentItem(window.contentItem()); window.resize(240, 600); window.show();
        QString source; for (int i = 0; i < 20; ++i) source += QString(80, 'x') + "\n";
        view->setProperty("codeBlockWrapEnabled", false);
        view->setProperty("codeBlockHeightLimitEnabled", true);
        view->setProperty("codeBlockMinimumLines", 1);
        view->setProperty("codeBlockMaximumLines", 3);
        view->setProperty("markdown", "```\n" + source + "```");
        QTRY_VERIFY(named(view.get(), "codeViewport"));
        auto *viewport = named(view.get(), "codeViewport");
        QTRY_VERIFY(viewport->property("contentWidth").toReal() > viewport->width());
        QTRY_VERIFY(viewport->height() > 0);
        QTRY_COMPARE(sourceLines(view.get()), 20);
        viewport->setProperty("contentY", viewport->height() * 2);
        QTRY_COMPARE(sourceLines(view.get()), 20);
        const auto before = viewport->property("contentY").toReal(); QVERIFY(before > 0);
        view->setProperty("codeBlockWrapEnabled", true);
        QTRY_VERIFY(viewport->property("contentY").toReal() > before);
        QCOMPARE(viewport->property("contentX").toReal(), 0.0);
        view->setProperty("codeBlockWrapEnabled", false);
        QTRY_VERIFY(qAbs(viewport->property("contentY").toReal() - before) < 1);
    }
    void scrollbarsAndShortBlocks() {
        QQmlEngine engine; auto view = create(engine); QVERIFY(view);
        QQuickWindow window; view->setParentItem(window.contentItem()); window.resize(240, 600); window.show();
        view->setProperty("codeBlockWrapEnabled", false);
        view->setProperty("codeBlockLineNumbersVisible", true);
        view->setProperty("codeBlockHeightLimitEnabled", true);
        view->setProperty("codeBlockMinimumLines", 2);
        view->setProperty("codeBlockMaximumLines", 4);
        QString source; for (int i = 0; i < 20; ++i) source += QString(80, 'x') + "\n";
        view->setProperty("markdown", "```\n" + source + "```");
        QVERIFY(QMetaObject::invokeMethod(view.get(), "useBars"));
        QTRY_VERIFY(named(view.get(), "verticalBar")); QTRY_VERIFY(named(view.get(), "horizontalBar"));
        QTRY_VERIFY(named(view.get(), "codeViewport"));
        auto *viewport = named(view.get(), "codeViewport");
        const auto bar = named(view.get(), "verticalBar");
        QVERIFY(bar->property("size").toReal() < 1);
        QVERIFY(QMetaObject::invokeMethod(bar, "move", Q_ARG(double, 1.0)));
        QTRY_VERIFY(viewport->property("contentY").toReal() > 0);
        QTRY_COMPARE(viewport->property("contentY").toReal(), viewport->property("contentHeight").toReal() - viewport->height());
        view->setProperty("codeBlockWrapEnabled", true);
        QTRY_COMPARE(viewport->property("contentX").toReal(), 0.0);
        QVERIFY(QMetaObject::invokeMethod(view.get(), "invalidBars"));
        QCoreApplication::sendPostedEvents(nullptr, QEvent::DeferredDelete);
        QVERIFY(!named(view.get(), "invalidBar"));
        view->setProperty("markdown", "```\nshort\n```");
        QTRY_COMPARE(sourceLines(view.get()), 1);
        QTRY_VERIFY(named(view.get(), "codeViewport"));
        viewport = named(view.get(), "codeViewport");
        QTRY_VERIFY(viewport->height() > 0);
        QTRY_COMPARE(viewport->height(), viewport->property("contentHeight").toReal());
    }
    void wrappingHeightGutterAndFind() {
        QQmlEngine engine; auto view = create(engine); QVERIFY(view);
        QQuickWindow window; view->setParentItem(window.contentItem()); window.resize(240, 600); window.show();
        QString source;
        for (int i = 0; i < 100; ++i) source += QString::number(i) + "\t" + QString(80, 'x') + (i == 90 ? " needle" : "") + "\n";
        view->setProperty("markdown", "```cpp\n" + source + "```");
        view->setProperty("codeBlockWrapEnabled", false);
        view->setProperty("codeBlockLineNumbersVisible", true);
        view->setProperty("codeBlockHeightLimitEnabled", true);
        view->setProperty("codeBlockViewportHeight", 500);
        view->setProperty("codeBlockMinimumLines", 1);
        QTRY_COMPARE(sourceLines(view.get()), 100);
        QTRY_VERIFY(named(view.get(), "codeViewport"));
        auto *viewport = named(view.get(), "codeViewport");
        QTRY_VERIFY(viewport->property("contentWidth").toReal() > 240);
        QTRY_COMPARE(viewport->height(), 250.0);
        QCOMPARE(viewport->property("contentY").toReal(), 0.0);
        view->setProperty("codeBlockViewportHeight", 1);
        const auto effectiveLineHeight = viewport->property("contentHeight").toReal() / 100;
        QTRY_COMPARE(viewport->height(), effectiveLineHeight);
        view->setProperty("codeBlockViewportHeight", 500);
        QTRY_COMPARE(viewport->height(), 250.0);
        const auto natural = viewport->property("contentHeight").toReal();
        view->setProperty("codeBlockWrapEnabled", true);
        QTRY_VERIFY(viewport->property("contentHeight").toReal() > natural);
        QTRY_COMPARE(sourceLines(view.get()), 100);
        QCOMPARE(viewport->property("contentX").toReal(), 0.0);
        view->setProperty("searchActive", true); view->setProperty("searchQuery", "needle");
        QTRY_COMPARE(view->property("searchResultCount").toInt(), 1);
        QTRY_VERIFY(viewport->property("contentY").toReal() > 0);
        viewport->setProperty("contentY", 0.0);
        QCoreApplication::processEvents();
        QCOMPARE(viewport->property("contentY").toReal(), 0.0);
        view->setProperty("selectionEnabled", true); QMetaObject::invokeMethod(view.get(), "selectAll");
        QCOMPARE(view->property("selectedText").toString(), source);
        view->setProperty("markdown", "```\n\n```");
        QTRY_COMPARE(sourceLines(view.get()), 1);
        QCOMPARE(named(view.get(), "codeViewport")->property("contentY").toReal(), 0.0);
    }
};
QTEST_MAIN(CodeBlocksTest)
#include "tst_codeblocks.moc"
