#include "private/document.h"
#include "private/documentsurface.h"
#include "private/resourcecontroller.h"
#include "private/presentation.h"
#include "private/viewstate.h"
#include "private/selectionregistration.h"
#include "markdownstyle.h"
#include <QGuiApplication>
#include <QSignalSpy>
#include <QStyleHints>
#include <QQmlComponent>
#include <QQmlEngine>
#include <QQuickWindow>
#include <QTextBoundaryFinder>
#include <QTemporaryDir>
#include <QWheelEvent>
#include <QtTest/QTest>
#include <QtQml/QQmlExtensionPlugin>
#include <memory>
#ifdef QMARKDOWN_STATIC
Q_IMPORT_QML_PLUGIN(QMarkdownPlugin)
#endif

class SelectionTest : public QObject
{
    Q_OBJECT
    static bool ready(QQuickItem *view)
    {
        const auto document = view->property("document").value<MarkdownDocument *>();
        if (document && document->publicationPending()) return false;
        if (auto surface = view->findChild<QMarkdownPrivate::DocumentSurface *>())
            if (surface->coordinator() && (!surface->complete() || !surface->exact())) return false;
        return view->property("contentHeight").toReal() > 0 && !view->property("layoutPending").toBool()
            && view->property("contentHeightExact").toBool();
    }
    static QPoint cursorPoint(QQuickItem *view, int index, int offset)
    {
        auto root = view->window()->contentItem();
        auto surface = view->findChild<QMarkdownPrivate::DocumentSurface *>();
        if (auto frame = surface->snapshot()) {
            for (const auto &block : frame->blocks) {
                if (block.lines.isEmpty() || index-- != 0) continue;
                const auto target = block.start + offset;
                for (const auto &cell : block.cells) {
                    if (cell.start != target) continue;
                    const auto x = cell.reversed ? cell.rect.right() - 1 : cell.rect.left() + 1;
                    return surface->mapToItem(root, {x, cell.rect.center().y()}).toPoint();
                }
                for (const auto &line : block.lines)
                    if (line.start == target)
                        return surface->mapToItem(root, {block.textOrigin.x() + 1, (line.top + line.bottom) / 2}).toPoint();
            }
        }
        QTest::qFail("Missing cursor geometry", __FILE__, __LINE__);
        return {};
    }
    static QList<QQuickItem *> named(QQuickItem *item, const QString &name) {
        QList<QQuickItem *> result;
        for (auto *child : item->childItems()) {
            if (child->objectName() == name) result.append(child);
            result.append(named(child, name));
        }
        return result;
    }
private slots:
    void registrationLifecycle() {
        ViewState first, second;
        first.setMarkdown("abcdef"); first.setSelectionEnabled(true);
        second.setMarkdown("abcdef"); second.setSelectionEnabled(true);
        QTRY_VERIFY(!first.document() || (!first.document()->publicationPending() && !second.document()->publicationPending()));
        {
            // A tiled link is attached to the surface, independent of a delegate lifetime.
            QQuickWindow window;
            window.resize(240, 160);
            QMarkdownPrivate::DocumentSurface surface;
            surface.setParentItem(window.contentItem());
            surface.setSize({240, 160});
            first.setMarkdown("a[bcd](first)ef");
            second.setMarkdown("ab[cd](updated)ef");
            surface.setCoordinator(&first);
            window.show();
            auto settled = [&] {
                return surface.complete() && surface.exact() && !surface.snapshot()->fragments.value(0).isEmpty();
            };
            QTRY_VERIFY(settled());
            auto rect = surface.snapshot()->fragments.value(0).first();
            auto point = rect.center();
            QCOMPARE(first.selectionLink(&surface, point).toInt(), 0);
            QCOMPARE(first.linkController()->catalog.value(0).destination, "first");
            QVERIFY(first.beginSelection(&surface, {rect.left() + 1, point.y()}, false));
            first.extendSelection(&surface, {rect.right() - 1, point.y()});
            QCOMPARE(first.selectedText(), "bcd");
            surface.setCoordinator(&second);
            QTRY_VERIFY(settled());
            QVERIFY(!first.selectionLink(&surface, point).isValid());
            rect = surface.snapshot()->fragments.value(0).first();
            point = rect.center();
            QVERIFY(second.selectionLink(&surface, point).isValid());
            QCOMPARE(second.linkController()->catalog.value(0).destination, "updated");
            QVERIFY(second.beginSelection(&surface, {rect.left() + 1, point.y()}, false));
            second.extendSelection(&surface, {rect.right() - 1, point.y()});
            QCOMPARE(second.selectedText(), "cd");
            surface.setCoordinator(nullptr);
            QVERIFY(!second.selectionLink(&surface, point).isValid());
        }
    }
    void atomicMathGeometry() {
        ViewState state;
        state.setMathEnabled(true);
        state.setMarkdown("$$\nx+y\nz+1\n$$");
        QTRY_VERIFY(!state.document() || !state.document()->publicationPending());
        state.setSelectionEnabled(true);
        {
            QQuickWindow window;
            window.resize(240, 160);
            QMarkdownPrivate::DocumentSurface surface;
            surface.setParentItem(window.contentItem());
            surface.setSize({240, 160});
            surface.setCoordinator(&state);
            window.show();
            QTRY_VERIFY(surface.complete() && surface.exact() && !surface.snapshot()->blocks.isEmpty());
            if (!state.mathAvailable()) {
                QVERIFY(!surface.snapshot()->blocks.first().lines.isEmpty());
                state.selectAll();
                QCOMPARE(state.selectedText(), "x+y\nz+1\n");
                return;
            }
            const auto rect = surface.snapshot()->blocks.first().selectable;
            QTRY_VERIFY(surface.hitTest(&surface, rect.center()).atomic);
            QVERIFY(!state.selectionLink(&surface, rect.center()).isValid());
            QVERIFY(state.beginSelection(&surface, {rect.left() + 1, rect.center().y()}, false));
            QCOMPARE(state.selectionStart(), 0);
            state.extendSelection(&surface, {rect.right() - 1, rect.center().y()});
            QCOMPARE(state.selectedText(), "x+y\nz+1\n");
            state.cancelSelectionGesture();
            state.clearSelection();
            for (int click = 0; click < 3; ++click) {
                QVERIFY(state.beginSelection(&surface, rect.center(), false));
                if (click > 0) QCOMPARE(state.selectedText(), "x+y\nz+1\n");
            }
        }
    }

    void exclusionRegistrations() {
        ViewState state; state.setSelectionEnabled(true); state.setMarkdown("abcdef");
        QTRY_VERIFY(!state.document() || !state.document()->publicationPending());
        QQuickWindow window;
        window.resize(220, 80);
        QMarkdownPrivate::DocumentSurface surface;
        QQuickItem view, action(&view);
        action.setWidth(20); action.setHeight(20);
        SelectionRegistration actionRegistration;
        actionRegistration.setCoordinator(&state); actionRegistration.setItem(&action);
        actionRegistration.setKind(ViewState::ActionSelection); actionRegistration.componentComplete();
        {
            view.setParentItem(window.contentItem());
            view.setSize({220, 80});
            surface.setParentItem(&view);
            surface.setSize(view.size());
            surface.setCoordinator(&state);
            window.show();
            QTRY_VERIFY(surface.complete() && surface.exact());
            QVERIFY(!state.beginSelection(&view, {10, 10}, false));
            QVERIFY(state.beginSelection(&view, {50, 10}, false));
            actionRegistration.setItem(nullptr);
            QVERIFY(state.beginSelection(&view, {10, 10}, false));
        }
    }

    void repeatedSelection_data() {
        QTest::addColumn<QString>("source");
        QTest::addColumn<int>("leaf"); QTest::addColumn<int>("offset");
        QTest::addColumn<int>("clicks"); QTest::addColumn<QString>("expected");
        QTest::newRow("word") << "alpha beta" << 0 << 2 << 2 << "alpha";
        QTest::newRow("combining") << QString::fromUtf8("café next") << 0 << 3 << 2 << QString::fromUtf8("café");
        QTest::newRow("bidi") << QString::fromUtf8("abc שלום xyz") << 0 << 5 << 2 << QString::fromUtf8("שלום");
        QTest::newRow("punctuation") << "one!? next" << 0 << 3 << 2 << "!";
        QTest::newRow("emoji") << QString::fromUtf8("a 🙂 next") << 0 << 2 << 2 << QString::fromUtf8("🙂");
        QTest::newRow("whitespace") << "```\na   b\n```" << 0 << 2 << 2 << "   ";
        QTest::newRow("paragraph") << "long paragraph wraps over several visual lines\n\nsibling" << 0 << 7 << 3 << "long paragraph wraps over several visual lines";
        QTest::newRow("heading") << "# heading words\n\nsibling" << 0 << 3 << 3 << "heading words";
        QTest::newRow("nested") << "> - parent\n>   - child words\n>   - next" << 1 << 3 << 3 << "child words";
        QTest::newRow("cell") << "| left | right |\n|-|-|\n|body||" << 1 << 2 << 3 << "right";
        QTest::newRow("empty-cell") << "| left | right |\n|-|-|\n|body||" << 3 << 0 << 3 << "";
        QTest::newRow("code-line") << "```\nfirst\nsecond line\n```" << 0 << 9 << 3 << "second line\n";
        QTest::newRow("empty-code-line") << "```\nfirst\n\nlast\n```" << 0 << 6 << 3 << "\n";
        QTest::newRow("final-html-line") << "<div>\nraw text\n</div>" << 0 << 17 << 3 << "</div>\n";
        QTest::newRow("html-line") << "<div>\nraw text\n</div>" << 0 << 8 << 3 << "raw text\n";
    }
    void repeatedSelection() {
        QFETCH(QString, source); QFETCH(int, leaf); QFETCH(int, offset);
        QFETCH(int, clicks); QFETCH(QString, expected);
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.7\nMarkdownView { width: 140; selectionEnabled: true; tablesEnabled: true }", {});
        std::unique_ptr<QObject> object(component.create()); QVERIFY2(object, qPrintable(component.errorString()));
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        view->setProperty("markdown", source);
        QQuickWindow window; window.resize(200, 500); view->setParentItem(window.contentItem()); window.show();
        QVERIFY(QTest::qWaitForWindowExposed(&window)); QTRY_VERIFY(ready(view));
        const auto point = cursorPoint(view, leaf, offset);
        for (int i = 0; i < clicks; ++i) QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, point);
        QCOMPARE(view->property("selectedText").toString(), expected);
    }
    void repeatedClickThresholds() {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.8\nMarkdownView { width: 300; selectionEnabled: true; markdown: 'first word next' }", {});
        std::unique_ptr<QObject> object(component.create()); QVERIFY2(object, qPrintable(component.errorString()));
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        QQuickWindow window; window.resize(300, 140); view->setParentItem(window.contentItem()); window.show();
        QVERIFY(QTest::qWaitForWindowExposed(&window)); QTRY_VERIFY(ready(view));
        const auto first = cursorPoint(view, 0, 2);
        const auto distant = cursorPoint(view, 0, 12);
        QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, first);
        QTest::qWait(QGuiApplication::styleHints()->mouseDoubleClickInterval() + 30);
        QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, first);
        QVERIFY(view->property("selectedText").toString().isEmpty());
        QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, distant);
        QVERIFY(view->property("selectedText").toString().isEmpty());
        QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, distant);
        QCOMPARE(view->property("selectedText").toString(), "next");
    }
    void wholeUnitDragging() {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.7\nMarkdownView { width: 300; selectionEnabled: true; markdown: 'one two three\\n\\nfour five' }", {});
        std::unique_ptr<QObject> object(component.create()); QVERIFY2(object, qPrintable(component.errorString()));
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        QQuickWindow window; window.resize(300, 200); view->setParentItem(window.contentItem()); window.show();
        QVERIFY(QTest::qWaitForWindowExposed(&window)); QTRY_VERIFY(ready(view));
        const auto start = cursorPoint(view, 0, 5);
        QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, start);
        QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, start);
        QCOMPARE(view->property("selectedText").toString(), "two");
        QTest::mouseMove(&window, cursorPoint(view, 0, 11));
        QTRY_COMPARE(view->property("selectedText").toString(), "two three");
        QTest::mouseMove(&window, cursorPoint(view, 0, 1));
        QTRY_COMPARE(view->property("selectedText").toString(), "one two");
        QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, cursorPoint(view, 0, 1));
        QVERIFY(QMetaObject::invokeMethod(view, "clearSelection"));
        QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, start);
        QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, start);
        QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, start);
        QCOMPARE(view->property("selectedText").toString(), "one two three");
        const auto end = cursorPoint(view, 1, 2);
        QTest::mouseMove(&window, end);
        QTRY_COMPARE(view->property("selectedText").toString(), "one two three\n\nfour five");
        QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, end);
    }
    void edgeScrollSpeed_data() {
        QTest::addColumn<int>("y"); QTest::addColumn<qreal>("expectedSpeed");
        QTest::newRow("upper-half") << 16 << qreal(-300);
        QTest::newRow("lower-half") << 144 << qreal(300);
        QTest::newRow("above") << -10 << qreal(-600);
        QTest::newRow("below") << 170 << qreal(600);
    }
    void edgeScrollSpeed() {
        QFETCH(int, y); QFETCH(qreal, expectedSpeed);
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData(R"(import QtQuick
import QMarkdown 1.8
Item {
    id: viewport; width: 240; height: 160
    property alias document: document
    MarkdownView {
        id: document; width: 240; selectionEnabled: true; selectionViewport: viewport
        markdown: "paragraph words\n\n".repeat(20)
    }
})", {});
        std::unique_ptr<QObject> object(component.create()); QVERIFY2(object, qPrintable(component.errorString()));
        auto *viewport = qobject_cast<QQuickItem *>(object.get()); QVERIFY(viewport);
        auto *view = viewport->property("document").value<QQuickItem *>(); QVERIFY(view);
        QQuickWindow window; window.resize(240, 160); viewport->setParentItem(window.contentItem()); window.show();
        QVERIFY(QTest::qWaitForWindowExposed(&window)); QTRY_VERIFY(ready(view));
        QSignalSpy requests(view, SIGNAL(selectionScrollRequested(double)));
        QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, QPoint(40, 80));
        QElapsedTimer elapsed; elapsed.start();
        QTest::mouseMove(&window, QPoint(40, y));
        QTRY_VERIFY(requests.size() >= 8);
        qreal displacement = 0;
        for (const auto &request : requests) { displacement += request[0].toDouble(); QVERIFY(qAbs(request[0].toDouble()) <= 30); }
        const qreal measuredSpeed = displacement * 1000 / elapsed.elapsed();
        QVERIFY2(qAbs(measuredSpeed - expectedSpeed) < qAbs(expectedSpeed) * .2,
            qPrintable(QString::number(measuredSpeed)));
        QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, QPoint(40, y));
    }
    void partialCodeCopy_data() {
        QTest::addColumn<bool>("wrap");
        QTest::addColumn<bool>("numbers");
        QTest::addColumn<bool>("scrolled");
        for (bool wrap : {false, true})
            for (bool numbers : {false, true})
                for (bool scrolled : {false, true})
                    QTest::newRow(qPrintable(QString("wrap%1-numbers%2-scrolled%3").arg(wrap).arg(numbers).arg(scrolled)))
                        << wrap << numbers << scrolled;
    }
    void partialCodeCopy() {
        QFETCH(bool, wrap); QFETCH(bool, numbers); QFETCH(bool, scrolled);
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData(R"(import QtQuick
import QMarkdown 1.18
MarkdownView {
    width: 520; selectionEnabled: true
    syntaxHighlightingEnabled: true
    codeBlockMinimumLines: 8; codeBlockMaximumLines: 8
    codeBlockHeightLimitEnabled: true
})", {});
        std::unique_ptr<QObject> object(component.create()); QVERIFY2(object, qPrintable(component.errorString()));
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        view->setProperty("codeBlockWrapEnabled", wrap);
        view->setProperty("codeBlockLineNumbersVisible", numbers);
        const QString source = QString::fromUtf8("    while\tbeta\n\n  中文 😀 é tail\nnext line end\n")
            + QString("long_identifier ").repeated(15) + "\n" + QString("padding line\n").repeated(15);
        view->setProperty("markdown", "Before prose\n\n```cpp\n" + source + "```\n\nAfter prose");
        QQuickWindow window; window.resize(540, 900); view->setParentItem(window.contentItem()); window.show();
        QVERIFY(QTest::qWaitForWindowExposed(&window));
        QTRY_VERIFY(ready(view));
        {
            auto surface = view->findChild<QMarkdownPrivate::DocumentSurface *>();
            QVERIFY(surface);
            QCOMPARE(surface->snapshot()->blocks.at(1).source, source);
        }
        auto *viewport = named(view, "codeViewport").value(0); QVERIFY(viewport);
        QVERIFY(!window.grabWindow().isNull());
        QSignalSpy copies(view, SIGNAL(copyRequested(QString)));
        struct Range { QString start; int skip; QString expected; };
        QList<Range> ranges = scrolled
            ? QList<Range>{{QString::fromUtf8("中文"), 0, QString::fromUtf8("中文 😀 é")},
                           {"next", 2, "xt line"}}
            : QList<Range>{{"while", 1, "hile\tbe"}, {"    while", 1, "   while\tbeta\n\n  "},
                           {QString::fromUtf8("中文"), 0, QString::fromUtf8("中文 😀 é tail\nnext li")}};
        if (wrap && !scrolled)
            ranges.append({"long_identifier", 32,
                "long_identifier long_identifier long_identifier long_identifier "});
        for (const auto &range : ranges) {
            const int start = source.indexOf(range.start) + range.skip;
            const int end = start + range.expected.size();
            for (bool reverse : {false, true}) {
                // Separate gestures so repeated-click granularity cannot affect the test.
                QTest::qWait(QGuiApplication::styleHints()->mouseDoubleClickInterval() + 1);
                if (scrolled) {
                    const auto y =  view->findChild<QMarkdownPrivate::DocumentSurface *>()->snapshot()->blocks.at(1).lineHeight * 2;
                    viewport->setProperty("contentY", y);
                    if (!wrap) viewport->setProperty("contentX", 12.0);
                    QCoreApplication::processEvents();
                    QVERIFY(viewport->property("contentY").toDouble() > 0);
                    if (!wrap) QVERIFY(viewport->property("contentX").toDouble() > 0);
                    {
                        auto surface = view->findChild<QMarkdownPrivate::DocumentSurface *>();
                        QTRY_VERIFY(surface->complete() && surface->snapshot()->blocks.at(1).position.offset.y() > 0);
                    }
                }
                QTRY_VERIFY(ready(view));
                const auto a = cursorPoint(view, 1, reverse ? end : start);
                const auto b = cursorPoint(view, 1, reverse ? start : end);
                QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, a);
                QTest::mouseMove(&window, b);
                QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, b);
                QCOMPARE(view->property("selectionStart").toInt(), 14 + start);
                QCOMPARE(view->property("selectionEnd").toInt(), 14 + end);
                QCOMPARE(view->property("selectedText").toString(), range.expected);
                view->forceActiveFocus(); QTest::keyClick(&window, Qt::Key_C, Qt::ControlModifier);
                QCOMPARE(copies.size(), 1);
                QCOMPARE(copies.takeFirst()[0].toString(), range.expected);
            }
        }
    }
    void nestedCodeSelectionScrolling_data() {
        QTest::addColumn<bool>("overflow");
        QTest::newRow("natural-height") << false;
        QTest::newRow("bounded-height") << true;
    }
    void nestedCodeSelectionScrolling() {
        QFETCH(bool, overflow);
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData(R"(import QtQuick
import QMarkdown 1.18
Item {
    width: 400; height: 700
    property alias document: document
    MarkdownView {
        id: document; y: 180; width: 400; selectionEnabled: true
        selectionViewport: parent
        codeBlockMinimumLines: 3; codeBlockMaximumLines: 3
        codeBlockWrapEnabled: false
    }
})", {});
        std::unique_ptr<QObject> object(component.create()); QVERIFY2(object, qPrintable(component.errorString()));
        auto *host = qobject_cast<QQuickItem *>(object.get()); QVERIFY(host);
        auto *view = host->property("document").value<QQuickItem *>(); QVERIFY(view);
        view->setProperty("codeBlockHeightLimitEnabled", overflow);
        view->setProperty("markdown", "```\n" + (QString("line with words ").repeated(8) + "\n").repeated(overflow ? 20 : 3) + "```");
        QQuickWindow window; window.resize(400, 700); host->setParentItem(window.contentItem()); window.show();
        QVERIFY(QTest::qWaitForWindowExposed(&window));
        QTRY_COMPARE(named(view, "codeViewport").size(), 1);
        auto *viewport = named(view, "codeViewport")[0];
        QTRY_VERIFY(viewport->height() > 0 && !view->property("layoutPending").toBool());
        const auto center = viewport->mapToScene({80, viewport->height() / 2}).toPoint();
        const auto bottom = viewport->mapToScene({viewport->width() - 1, viewport->height() - 1}).toPoint();
        QSignalSpy requests(view, SIGNAL(selectionScrollRequested(double)));
        QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, center);
        QTest::mouseMove(&window, bottom);
        if (overflow) {
            QTRY_VERIFY(viewport->property("contentY").toDouble() > 0);
            const int end = view->property("selectionEnd").toInt();
            QTRY_VERIFY(view->property("selectionEnd").toInt() > end);
            QCOMPARE(requests.size(), 0);
            viewport->setProperty("contentY", viewport->property("contentHeight").toDouble() - viewport->height());
        }
        QTRY_VERIFY(viewport->property("contentX").toDouble() > 0);
        QTest::qWait(90); QCOMPARE(requests.size(), 0);
        QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, bottom);
        viewport->setProperty("contentY", 0);
        const auto top = viewport->mapToScene({100, 1}).toPoint();
        QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, center);
        QTest::mouseMove(&window, top);
        QTest::qWait(90); QCOMPARE(requests.size(), 0);
        QCOMPARE(viewport->property("contentY").toDouble(), 0.0);
        QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, top);
        // The same exhausted source now overlaps the outer bottom edge.
        view->setY(700 - viewport->y() - viewport->height());
        const auto outerBottom = viewport->mapToScene({100, viewport->height() - 1}).toPoint();
        QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, QPoint(80, 660));
        QTest::mouseMove(&window, outerBottom);
        if (overflow) {
            QTRY_VERIFY(viewport->property("contentY").toDouble() > 0);
            QCOMPARE(requests.size(), 0);
            viewport->setProperty("contentY", viewport->property("contentHeight").toDouble() - viewport->height());
        }
        QTRY_VERIFY(!requests.isEmpty());
        QVERIFY(requests.last()[0].toDouble() > 0);
        QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, outerBottom);
        const int count = requests.size(); QTest::qWait(70); QCOMPARE(requests.size(), count);
    }
    void edgeAutoscrolling() {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData(R"(import QtQuick
import QMarkdown 1.7
Flickable {
    id: host
    width: 240; height: 160; clip: true; contentHeight: document.contentHeight
    property alias document: document
    MarkdownView {
        id: document; width: host.width; selectionEnabled: true; selectionViewport: host
        markdown: "paragraph words\n\n".repeat(40)
        onSelectionScrollRequested: function(deltaY) {
            host.contentY = Math.max(0, Math.min(host.contentHeight - host.height, host.contentY + deltaY))
        }
    }
})", {});
        std::unique_ptr<QObject> object(component.create()); QVERIFY2(object, qPrintable(component.errorString()));
        auto *host = qobject_cast<QQuickItem *>(object.get()); QVERIFY(host);
        auto *view = host->property("document").value<QQuickItem *>(); QVERIFY(view);
        QQuickWindow window; window.resize(240, 160); host->setParentItem(window.contentItem()); window.show();
        QVERIFY(QTest::qWaitForWindowExposed(&window)); QTRY_VERIFY(ready(view));
        QSignalSpy requests(view, SIGNAL(selectionScrollRequested(double)));
        const QPoint start = cursorPoint(view, 0, 1);
        const QPoint bottom(100, 159);
        QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, start);
        QTest::mouseMove(&window, bottom);
        QTRY_VERIFY(host->property("contentY").toDouble() > 40);
        const int initialEnd = view->property("selectionEnd").toInt();
        QTRY_VERIFY(view->property("selectionEnd").toInt() > initialEnd);
        QVERIFY(!requests.isEmpty());
        for (const auto &request : requests) { QVERIFY(request[0].toDouble() > 0); QVERIFY(request[0].toDouble() <= 30); }
        QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, bottom);
        const int stopped = requests.size(); QTest::qWait(70); QCOMPARE(requests.size(), stopped);
        // A stationary pointer above the top edge scrolls upward, then clamps at zero.
        host->setProperty("contentY", 120);
        QVERIFY(!window.grabWindow().isNull()); QTRY_VERIFY(ready(view));
        QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, QPoint(100, 80));
        QTest::mouseMove(&window, QPoint(100, -10));
        QTRY_VERIFY(host->property("contentY").toDouble() < 80);
        QTRY_COMPARE(host->property("contentY").toDouble(), 0.0);
        QVERIFY(requests.last()[0].toDouble() < 0);
        QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, QPoint(100, -10));
        requests.clear();
        // Requests at the lower document boundary leave the host clamped.
        const qreal maximum = host->property("contentHeight").toDouble() - host->height();
        host->setProperty("contentY", maximum - 5);
        QVERIFY(!window.grabWindow().isNull()); QTRY_VERIFY(ready(view));
        QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, QPoint(100, 80));
        QTest::mouseMove(&window, bottom);
        QTRY_COMPARE(host->property("contentY").toDouble(), maximum);
        const int boundEnd = view->property("selectionEnd").toInt();
        QTest::qWait(70); QCOMPARE(host->property("contentY").toDouble(), maximum);
        QCOMPARE(view->property("selectionEnd").toInt(), boundEnd);
        QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, bottom);
        host->setProperty("contentY", 0);
        // Source reset and disabling selection stop an existing drag immediately.
        QVERIFY(!window.grabWindow().isNull()); QTRY_VERIFY(ready(view));
        QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, start); QTest::mouseMove(&window, bottom);
        QTRY_VERIFY(!requests.isEmpty());
        view->setProperty("markdown", "replacement");
        const int resetCount = requests.size(); QTest::qWait(70); QCOMPARE(requests.size(), resetCount);
        QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, bottom);
        view->setProperty("markdown", QString("paragraph words\n\n").repeated(40));
        host->setProperty("contentY", 0); QTRY_VERIFY(ready(view));
        QVERIFY(!window.grabWindow().isNull()); QTRY_VERIFY(ready(view));
        QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, start); QTest::mouseMove(&window, bottom);
        QTRY_VERIFY(requests.size() > resetCount);
        view->setProperty("selectionEnabled", false);
        const int disabledCount = requests.size(); QTest::qWait(70); QCOMPARE(requests.size(), disabledCount);
        QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, bottom);
        view->setProperty("selectionEnabled", true); host->setProperty("contentY", 0);
        QTRY_VERIFY(ready(view));
        auto viewport = std::make_unique<QQuickItem>(window.contentItem()); viewport->setSize({240, 160});
        view->setProperty("selectionViewport", QVariant::fromValue(viewport.get()));
        QVERIFY(!window.grabWindow().isNull()); QTRY_VERIFY(ready(view));
        QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, start); QTest::mouseMove(&window, bottom);
        QTRY_VERIFY(requests.size() > disabledCount);
        viewport.reset();
        QVERIFY(!view->property("selectionViewport").value<QQuickItem *>());
        const int destroyedCount = requests.size(); QTest::qWait(70); QCOMPARE(requests.size(), destroyedCount);
        QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, bottom);
        // Explicit viewport removal stops requests during the current drag.
        host->setProperty("contentY", 0);
        view->setProperty("selectionViewport", QVariant::fromValue(host));
        QVERIFY(!window.grabWindow().isNull()); QTRY_VERIFY(ready(view));
        QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, start); QTest::mouseMove(&window, bottom);
        QTRY_VERIFY(requests.size() > destroyedCount);
        view->setProperty("selectionViewport", QVariant::fromValue<QQuickItem *>(nullptr));
        const int removedCount = requests.size(); QTest::qWait(70); QCOMPARE(requests.size(), removedCount);
        QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, bottom);
        // Null viewport permits selection without requesting scrolling.
        QVERIFY(!window.grabWindow().isNull()); QTRY_VERIFY(ready(view));
        QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, start); QTest::mouseMove(&window, bottom);
        QTest::qWait(70); QCOMPARE(requests.size(), removedCount);
        QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, bottom);
        view->setProperty("selectionViewport", QVariant::fromValue(host));
        host->setProperty("contentY", 0);
        QVERIFY(!window.grabWindow().isNull()); QTRY_VERIFY(ready(view));
        QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, start); QTest::mouseMove(&window, bottom);
        QTRY_VERIFY(requests.size() > removedCount);
        view->forceActiveFocus(); QTest::keyClick(&window, Qt::Key_Escape);
        const int escapedCount = requests.size(); QTest::qWait(70); QCOMPARE(requests.size(), escapedCount);
        QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, bottom);
        host->setProperty("contentY", 0);
        QVERIFY(!window.grabWindow().isNull()); QTRY_VERIFY(ready(view));
        QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, start); QTest::mouseMove(&window, bottom);
        QTRY_VERIFY(requests.size() > escapedCount);
        QQuickWindow other; other.resize(100, 100); other.show(); other.requestActivate();
        QTRY_VERIFY(!window.isActive());
        const QString retained = view->property("selectedText").toString();
        const int inactiveCount = requests.size(); QTest::qWait(70); QCOMPARE(requests.size(), inactiveCount);
        QCOMPARE(view->property("selectedText").toString(), retained);
        QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, bottom);
    }
    void delayedLinks() {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.7\nMarkdownView { width: 200; selectionEnabled: true; markdown: '[label](host:x)' }", {});
        std::unique_ptr<QObject> object(component.create()); QVERIFY2(object, qPrintable(component.errorString()));
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        QQuickWindow window; window.resize(200, 120); view->setParentItem(window.contentItem()); window.show();
        QVERIFY(QTest::qWaitForWindowExposed(&window)); QTRY_VERIFY(ready(view));
        const auto point = cursorPoint(view, 0, 2);
        QSignalSpy links(view, SIGNAL(linkActivated(QString)));
        QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, point);
        QCOMPARE(links.size(), 0); QTRY_COMPARE(links.size(), 1);
        QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, point);
        QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, point);
        QCOMPARE(view->property("selectedText").toString(), "label");
        QTest::qWait(QGuiApplication::styleHints()->mouseDoubleClickInterval() + 30);
        QCOMPARE(links.size(), 1);
        QVERIFY(QMetaObject::invokeMethod(view, "clearSelection"));
        QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, point);
        view->setProperty("markdown", "replacement");
        QTest::qWait(QGuiApplication::styleHints()->mouseDoubleClickInterval() + 30);
        QCOMPARE(links.size(), 1);
        view->setProperty("markdown", "[label](host:x)"); QTRY_VERIFY(ready(view));
        QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, point);
        view->setProperty("selectionEnabled", false);
        QTest::qWait(QGuiApplication::styleHints()->mouseDoubleClickInterval() + 30);
        QCOMPARE(links.size(), 1);
        view->setProperty("selectionEnabled", true); QTRY_VERIFY(ready(view));
        QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, point);
        QQuickWindow other; other.resize(100, 100); other.show(); other.requestActivate();
        QTRY_VERIFY(!window.isActive());
        QTest::qWait(QGuiApplication::styleHints()->mouseDoubleClickInterval() + 30);
        QCOMPARE(links.size(), 1);
    }
    void projection_data() {
        QTest::addColumn<QString>("source"); QTest::addColumn<QString>("expected");
        QTest::newRow("empty") << "" << "";
        QTest::newRow("decoded") << "# A &amp; B\n\n**strong** [label](host:x) ![alt *text*](missing.png)" << "A & B\n\nstrong label alt text";
        QTest::newRow("nested") << "> 3) [x] first\n>    - child\n> 4) [ ] next" << "3) [x] first\n  • child\n4) [ ] next";
        QTest::newRow("quotes") << "> one\n>\n> > two\n\nlast" << "one\n\ntwo\n\nlast";
        QTest::newRow("code-html") << "```\n a  \n\n```\n\n<div>\n raw  \n</div>\n\nlast" << " a  \n\n<div>\n raw  \n</div>\n\nlast";
        QTest::newRow("tables") << "| a | b |\n| - | - |\n| c | |\n| | d |" << "a\tb\nc\t\n\td";
        QTest::newRow("break") << "before\n\n---\n\nafter" << "before\n\nafter";
        QTest::newRow("mixed") << "- [ ] ~~word~~ www.a.b `a  b`\n- ![🙂](missing.png)" << "• [ ] word www.a.b a  b\n• 🙂";
        QTest::newRow("empty-cells") << "| | |\n|-|-|\n|||" << "\t\n\t";
        QTest::newRow("terminal-code") << "```\nline\n```" << "line\n";
    }
    void projection() {
        QFETCH(QString, source); QFETCH(QString, expected);
        auto blocks = QMarkdownPrivate::parse(source, {true, true, true, true, true});
        QCOMPARE(QMarkdownPrivate::projectDocument(blocks).text, expected);
        auto check = [&](auto &&self, const QVector<QMarkdownPrivate::PresentationBlock> &values) -> void {
            for (const auto &block : values) {
                QVERIFY(block.selectionOffset >= 0);
                QVERIFY(block.selectionOffset + block.selectionLength <= expected.size());
                if (block.children.isEmpty()) QCOMPARE(expected.mid(block.selectionOffset, block.selectionLength), block.text);
                self(self, block.children);
            }
        };
        check(check, QMarkdownPrivate::projectDocument(blocks).blocks);
    }
    void resourceRanges() {
        auto blocks = QMarkdownPrivate::parse("before ![alt](shape.png) after");
        QCOMPARE(QMarkdownPrivate::projectDocument(blocks).text, "before alt after");
        QImage image(10, 10, QImage::Format_ARGB32); image.fill(Qt::red);
        const auto projected = QMarkdownPrivate::projectImages(QMarkdownPrivate::projectDocument(blocks).blocks, {{QUrl("file:///shape.png"), image}}, QUrl("file:///"));
        QCOMPARE(projected[0].children.size(), 3);
        QCOMPARE(projected[0].children[0].selectionOffset, 0);
        QCOMPARE(projected[0].children[0].selectionLength, 7);
        QCOMPARE(projected[0].children[1].selectionOffset, 7);
        QCOMPARE(projected[0].children[1].selectionLength, 3);
        QCOMPARE(projected[0].children[2].selectionOffset, 10);
        QCOMPARE(projected[0].children[2].selectionLength, 6);
    }
    void stateLifecycle() {
        ViewState state; state.setMarkdown("one\n\ntwo");
        QTRY_VERIFY(!state.document() || !state.document()->publicationPending());
        QSignalSpy copy(&state, &ViewState::copyRequested);
        state.selectAll(); state.requestCopy(); QCOMPARE(copy.size(), 0);
        QVERIFY(state.selectedText().isEmpty());
        state.setSelectionEnabled(true); state.selectAll(); state.requestCopy();
        QCOMPARE(state.selectedText(), "one\n\ntwo"); QCOMPARE(state.selectionStart(), 0); QCOMPARE(state.selectionEnd(), 8);
        QCOMPARE(copy.takeFirst()[0].toString(), state.selectedText());
        state.setBaseUrl(QUrl("file:///tmp/"));
        state.resourcePolicy()->setAllowQrc(true);
        QCOMPARE(state.selectedText(), "one\n\ntwo");
        state.setGfmEnabled(true); QTRY_VERIFY(state.selectedText().isEmpty());
        state.selectAll(); state.setTablesEnabled(true); QCOMPARE(state.selectedText(), "one\n\ntwo");
        state.setSelectionEnabled(false); QVERIFY(state.selectedText().isEmpty());
        state.requestCopy(); QCOMPARE(copy.size(), 0);
        state.setSelectionEnabled(true); state.selectAll(); state.setMarkdown("new");
        QTRY_VERIFY(!state.document() || !state.document()->publicationPending());
        QVERIFY(state.selectedText().isEmpty());
        state.requestCopy(); QCOMPARE(copy.size(), 0);
        state.selectAll(); state.clearSelection(); QCOMPARE(state.selectionStart(), state.selectionEnd());
        state.setMarkdown(""); QTRY_VERIFY(!state.document() || !state.document()->publicationPending()); state.selectAll(); state.requestCopy(); QCOMPARE(copy.size(), 0);
    }
    void geometry_data() {
        QTest::addColumn<QString>("text"); QTest::addColumn<bool>("padded"); QTest::addColumn<int>("alignment");
        for (const auto &text : {QString::fromUtf8("a🙂é z"), QString::fromUtf8("abc שלום مرحبا xyz"), QString("long code words wrap here")})
            for (bool padded : {false, true}) for (int alignment : {int(Qt::AlignLeft), int(Qt::AlignHCenter), int(Qt::AlignRight)})
                QTest::newRow(qPrintable(text + QString::number(padded) + QString::number(alignment))) << text << padded << alignment;
    }
    void geometry() {
        QFETCH(QString, text); QFETCH(bool, padded); QFETCH(int, alignment);
        QMarkdownPrivate::PreparedTextLayout item;
        QFont font; font.setPixelSize(18); item.m_layoutFont = item.layoutFont(font); item.m_codeFont = font;
        item.m_text = text; item.m_layoutWidth = 100; item.m_alignment = alignment;
        if (padded) {
            item.m_ranges = {QVariantMap{{"start", 0}, {"length", text.size()}, {"flags", 4}}};
            item.m_codes = {QVariantMap{{"start", 0}, {"length", text.size()}}};
        }
        item.prepare(); QVERIFY(item.m_layout);
        const auto height = item.m_logicalHeight;
        const auto rects = item.rangeRectangles(0, text.size()); QVERIFY(!rects.isEmpty());
        QCOMPARE(item.m_logicalHeight, height);
        QTextBoundaryFinder boundaries(QTextBoundaryFinder::Grapheme, text);
        for (int y = 1; y < height; y += 3) for (int x = -5; x < 110; x += 3) {
            const int cursor = item.cursorAt(x, y);
            boundaries.setPosition(cursor); QVERIFY2(boundaries.isAtBoundary(), qPrintable(QString::number(cursor)));
        }
        for (const auto &rect : rects) { QVERIFY(rect.width() > 0); QVERIFY(rect.height() > 0); }
        QVERIFY(item.rangeRectangles(0, 0).isEmpty());
    }

    void emptyLinesAndPaddedHits() {
        QMarkdownPrivate::PreparedTextLayout item; QFont font; font.setPixelSize(18); item.m_layoutFont = item.layoutFont(font); item.m_codeFont = font;
        item.m_text = "a\n\nb"; item.m_layoutWidth = 200; item.prepare();
        const auto empty = item.m_layout->lineAt(1);
        QCOMPARE(item.cursorAt(20, empty.y() + empty.height() / 2 + 1), 2);
        item.m_text = "before code after";
        item.m_ranges = {QVariantMap{{"start", 7}, {"length", 4}, {"flags", 4}}};
        item.m_codes = {QVariantMap{{"start", 7}, {"length", 4}}}; item.prepare();
        QCOMPARE(item.m_codeRects.size(), 1);
        const auto code = item.m_codeRects[0];
        QCOMPARE(item.cursorAt(code.left() + 1.1, code.center().y() + 1), 7);
        QCOMPARE(item.cursorAt(code.right() + .9, code.center().y() + 1), 11);
        const auto selected = item.rangeRectangles(7, 11);
        QCOMPARE(selected.size(), 1);
        QCOMPARE(selected[0], code);
        QVERIFY(item.rangeRectangles(8, 9)[0].width() < code.width());
    }

    void indivisibleGlyphAtNarrowWidth() {
        for (int alignment : {int(Qt::AlignLeft), int(Qt::AlignHCenter), int(Qt::AlignRight)}) {
            QMarkdownPrivate::PreparedTextLayout item; QFont font; font.setPixelSize(18); item.m_layoutFont = item.layoutFont(font);
            item.m_text = "W"; item.m_layoutWidth = 1; item.m_alignment = alignment; item.prepare();
            const qreal width = item.m_layout->lineAt(0).width();
            const auto cells = item.rangeRectangles(0, 1); QCOMPARE(cells.size(), 1);
            QVERIFY(cells[0].width() > 10);
            QCOMPARE(item.m_layout->lineAt(0).width(), width);
            QCOMPARE(item.cursorAt(cells[0].left() + 1,
                cells[0].center().y()), 0);
            QCOMPARE(item.cursorAt(cells[0].right() - 1,
                cells[0].center().y()), 1);
        }
    }
    void enabledRenderingParity() {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.7\nMarkdownView { width: 160; markdown: '# \\n\\nplain body wraps over several lines\\n\\n```\\n code  \\n\\n```\\n\\n<div>\\n html\\n</div>'; style.bodyFont.pixelSize: 18; style.codeBlockFont.pixelSize: 18 }", {});
        std::unique_ptr<QObject> object(component.create()); QVERIFY2(object, qPrintable(component.errorString()));
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        QQuickWindow window; view->setParentItem(window.contentItem()); window.resize(200, 400); window.show();
        QVERIFY(QTest::qWaitForWindowExposed(&window)); QTRY_VERIFY(view->property("contentHeight").toDouble() > 100);
        QTRY_VERIFY(ready(view));
        const auto height = view->property("contentHeight").toDouble();
        view->setProperty("selectionEnabled", true); QTRY_VERIFY(ready(view));
        QTRY_COMPARE(view->property("contentHeight").toDouble(), height);
    }
    void style() {
        MarkdownStyle style;
        const auto light = style.selectionBackgroundColor(); QVERIFY(light.alpha() > 0 && light.alpha() < 255);
        style.setPreset(MarkdownStyle::PolishedDark); const auto dark = style.selectionBackgroundColor(); QVERIFY(dark != light);
        style.setSelectionBackgroundColor(Qt::red); style.setPreset(MarkdownStyle::Legacy);
        QCOMPARE(style.selectionBackgroundColor(), QColor(Qt::red));
        style.resetSelectionBackgroundColor(); QCOMPARE(style.selectionBackgroundColor(), light);
        style.setSelectionBackgroundColor(Qt::green); style.resetOverrides(); QCOMPARE(style.selectionBackgroundColor(), light);
    }

    void tableAndImageLifecycle() {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.7\nMarkdownView { width: 260; selectionEnabled: true; tablesEnabled: true; markdown: '| left | right |\\n| :- | -: |\\n| body | |' }", {});
        std::unique_ptr<QObject> object(component.create()); QVERIFY2(object, qPrintable(component.errorString()));
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        QQuickWindow window; window.resize(300, 250); view->setParentItem(window.contentItem()); window.show();
        QVERIFY(QTest::qWaitForWindowExposed(&window));
        QTRY_VERIFY(ready(view));
        // Each of the two rows has one line and the two columns are equally wide.
        const QPoint end = view->mapToScene({view->width() - 1, view->height() / 4}).toPoint();
        QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, end);
        QCOMPARE(view->property("selectionStart").toInt(), 10);
        const QPoint empty = view->mapToScene({view->width() * .75, view->height() * .75}).toPoint();
        QTest::mouseClick(&window, Qt::LeftButton, Qt::ShiftModifier, empty);
        QCOMPARE(view->property("selectedText").toString(), "\nbody\t");
        QVERIFY(QMetaObject::invokeMethod(view, "selectAll"));
        QCOMPARE(view->property("selectedText").toString(), "left\tright\nbody\t");
        auto *style = view->property("style").value<QObject *>(); QVERIFY(style);
        auto *table = style->property("table").value<QObject *>(); QVERIFY(table);
        QSignalSpy copies(view, SIGNAL(copyRequested(QString)));
        for (int mode : {0, 1, 2, 3}) {
            table->setProperty("borderMode", mode);
            table->setProperty("borderWidth", 2);
            table->setProperty("alternateRowBackground", QColor(Qt::yellow));
            view->setWidth(100 + mode * 30);
            QCoreApplication::processEvents();
            QCOMPARE(view->property("selectedText").toString(), "left\tright\nbody\t");
            QVERIFY(QMetaObject::invokeMethod(view, "requestCopy"));
            QCOMPARE(copies.takeFirst()[0].toString(), QString("left\tright\nbody\t"));
        }

        QTemporaryDir dir; QVERIFY(dir.isValid());
        QImage image(40, 30, QImage::Format_ARGB32); image.fill(Qt::red);
        QVERIFY(image.save(dir.filePath("shape.png")));
        view->setProperty("baseUrl", QUrl::fromLocalFile(dir.path() + "/"));
        view->setProperty("markdown", "before ![alt](shape.png) after");
        QTRY_VERIFY(ready(view));
        QVERIFY(QMetaObject::invokeMethod(view, "selectAll"));
        auto *policy = view->property("resourcePolicy").value<MarkdownResourcePolicy *>(); QVERIFY(policy);
        policy->setAllowedFileRoots({QUrl::fromLocalFile(dir.path() + "/")});
        auto picture = [&](bool selected) {
            const auto frame = window.grabWindow();
            // Only scan the document. A fractional window grab can include a
            // partially painted final device row outside the content.
            const auto dpr = window.effectiveDevicePixelRatio();
            const int height = qMin(frame.height(), qCeil(view->height() * dpr));
            const int width = qMin(frame.width(), qCeil(view->width() * dpr));
            QRect bounds;
            for (int y = 0; y < height; ++y)
                for (int x = 0; x < width; ++x) {
                    const auto color = frame.pixelColor(x, y);
                    if (color.red() > color.green() + 50 && (color != QColor(Qt::red)) == selected)
                        bounds |= QRect(x, y, 1, 1);
                }
            return QRectF(QPointF(bounds.topLeft()) / dpr, QSizeF(bounds.size()) / dpr);
        };
        QTRY_VERIFY(picture(true).width() >= 39);
        QTRY_VERIFY(picture(true).top() > 0 && picture(true).height() >= 29);
        QCOMPARE(view->property("selectedText").toString(), "before alt after");
        // The containing layout may still be positioning the image on the first frame.
        QTRY_VERIFY(ready(view));
        QVERIFY(!window.grabWindow().isNull());
        const auto paint = picture(true);
        const auto center = paint.center().toPoint();
        QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, center);
        QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, center);
        QCOMPARE(view->property("selectedText").toString(), "alt");
        QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, center);
        QCOMPARE(view->property("selectedText").toString(), "before alt after");
        QVERIFY(QMetaObject::invokeMethod(view, "clearSelection"));
        const auto left = QPointF(paint.left() + 1, paint.center().y()).toPoint();
        const auto right = QPointF(paint.right() - 1, paint.center().y()).toPoint();
        QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, left);
        QTest::mouseMove(&window, right); QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, right);
        QCOMPARE(view->property("selectedText").toString(), "alt");
        policy->setAllowedFileRoots({}); QTRY_VERIFY(picture(true).isEmpty() && picture(false).isEmpty());
        QCOMPARE(view->property("selectedText").toString(), "alt");
        QTRY_VERIFY(ready(view));
        QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, cursorPoint(view, 0, 8));
        QCOMPARE(view->property("selectionStart").toInt(), 8);
        QCOMPARE(view->property("selectionEnd").toInt(), 8);
        policy->setAllowedFileRoots({QUrl::fromLocalFile(dir.path() + "/")});
        QTRY_VERIFY(picture(false).width() >= 39);
        QVERIFY(view->property("selectedText").toString().isEmpty());
        // Fractional scaling can blend the image perimeter with the page.
        const auto interior = picture(false).adjusted(2, 2, -2, -2);
        const auto frame = window.grabWindow();
        for (int y = qCeil(interior.top()); y < interior.bottom(); ++y)
            for (int x = qCeil(interior.left()); x < interior.right(); ++x)
                QCOMPARE(frame.pixelColor(QPoint(x, y) * window.effectiveDevicePixelRatio()), QColor(Qt::red));
    }
    void actionsAndScrolling() {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData(R"(import QtQuick
import QMarkdown 1.7
Flickable {
    id: scrollHost
    WheelHandler {
        target: null
        onWheel: function(event) { scrollHost.contentY = Math.max(0, scrollHost.contentY - event.angleDelta.y / 2) }
    }
    width: 260; height: 160; contentHeight: view.contentHeight; clip: true
    property int actions: 0
    property alias document: view
    MarkdownView {
        id: view; width: 260; selectionEnabled: true
        markdown: "```\nline\n```\n\n" + "paragraph words\n\n".repeat(30)
        codeBlockActions: Rectangle {
            required property string codeText
            required property var requestCopy
            objectName: "actionControl"; implicitHeight: 30
            TapHandler { onTapped: { parent.requestCopy(); } }
        }
    }
})", {});
        std::unique_ptr<QObject> object(component.create()); QVERIFY2(object, qPrintable(component.errorString()));
        auto *scroll = qobject_cast<QQuickItem *>(object.get()); QVERIFY(scroll);
        auto *view = scroll->property("document").value<QQuickItem *>(); QVERIFY(view);
        QQuickWindow window; window.resize(260, 160); scroll->setParentItem(window.contentItem()); window.show();
        QVERIFY(QTest::qWaitForWindowExposed(&window)); QTRY_VERIFY(ready(view));
        QTRY_VERIFY(scroll->property("contentHeight").toDouble() > 300);
        QSignalSpy codeCopy(view, SIGNAL(codeBlockCopyRequested(QString)));
        QMetaObject::invokeMethod(view, "selectAll"); const auto all = view->property("selectedText").toString();
        const auto controls = named(view, "actionControl"); QCOMPARE(controls.size(), 1);
        const auto point = controls[0]->mapToScene({20, 15}).toPoint();
        QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, point);
        QCOMPARE(codeCopy.size(), 1); QCOMPARE(codeCopy[0][0].toString(), "line\n");
        QCOMPARE(view->property("selectedText").toString(), all);
        QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, point);
        QTest::mouseMove(&window, QPoint(100, 80)); QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, QPoint(100, 80));
        QCOMPARE(view->property("selectedText").toString(), all);
        scroll->setProperty("contentY", 0);
        QTRY_VERIFY(!scroll->property("moving").toBool());
        QTRY_COMPARE(scroll->property("contentY").toDouble(), 0.0);
        QTRY_VERIFY(ready(view));
        const auto from = cursorPoint(view, 1, 0), to = cursorPoint(view, 2, 14);
        QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, from);
        QTest::mouseMove(&window, to);
        QTRY_COMPARE(view->property("selectedText").toString(), "paragraph words\n\nparagraph word");
        QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, to);
        QCOMPARE(view->property("selectedText").toString(), "paragraph words\n\nparagraph word");
        QCOMPARE(scroll->property("contentY").toDouble(), 0.0);
        QMetaObject::invokeMethod(view, "selectAll");
        scroll->setProperty("contentY", 0);
        QWheelEvent wheel(QPointF(100, 100), window.mapToGlobal(QPoint(100, 100)), QPoint(0, -60), QPoint(0, -120),
            Qt::NoButton, Qt::NoModifier, Qt::ScrollUpdate, false);
        QCoreApplication::sendEvent(&window, &wheel);
        QTRY_VERIFY(scroll->property("contentY").toDouble() > 0);
        QCOMPARE(view->property("selectedText").toString(), all);
        scroll->setProperty("contentY", 0);
        auto *device = QTest::createTouchDevice();
        QTest::touchEvent(&window, device).press(0, QPoint(100, 140), &window);
        QTest::touchEvent(&window, device).move(0, QPoint(100, 100), &window);
        QTest::touchEvent(&window, device).move(0, QPoint(100, 40), &window);
        QTest::touchEvent(&window, device).release(0, QPoint(100, 40), &window);
        QTRY_VERIFY(scroll->property("contentY").toDouble() > 0);
        QCOMPARE(view->property("selectedText").toString(), all);
    }


    void resourceResetCancelsPendingLinkTap() {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.7\nMarkdownView { width: 200; selectionEnabled: true; markdown: '[label](host:x)' }", {});
        std::unique_ptr<QObject> object(component.create()); QVERIFY2(object, qPrintable(component.errorString()));
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        QQuickWindow window; window.resize(200, 120); view->setParentItem(window.contentItem()); window.show();
        QVERIFY(QTest::qWaitForWindowExposed(&window)); QTRY_VERIFY(ready(view));
        const auto point = cursorPoint(view, 0, 2);
        QSignalSpy link(view, SIGNAL(linkActivated(QString)));
        QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, point);
        auto *policy = view->property("resourcePolicy").value<MarkdownResourcePolicy *>(); QVERIFY(policy);
        policy->setAllowQrc(true);
        QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, point);
        QCOMPARE(link.size(), 0); QCOMPARE(view->property("selectionStart").toInt(), 2);
        QCOMPARE(view->property("selectionEnd").toInt(), 2);
        QTRY_VERIFY(ready(view));
        QVERIFY(!window.grabWindow().isNull());
        QTRY_VERIFY(view->findChild<ViewState *>()->selectionLink(view, point).isValid());
        QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, point); QTRY_COMPARE(link.size(), 1);
    }
    void emptyDestinationLink() {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.7\nMarkdownView { width: 200; selectionEnabled: true; markdown: '[empty]()' }", {});
        std::unique_ptr<QObject> object(component.create()); QVERIFY2(object, qPrintable(component.errorString()));
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        QQuickWindow window; window.resize(200, 120); view->setParentItem(window.contentItem()); window.show();
        QVERIFY(QTest::qWaitForWindowExposed(&window)); QTRY_VERIFY(ready(view));

        QSignalSpy link(view, SIGNAL(linkActivated(QString)));
        QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, cursorPoint(view, 0, 2));
        QTRY_COMPARE(link.size(), 1); QCOMPARE(link[0][0].toString(), QString());
    }
    void mouseAndKeyboard() {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.7\nMarkdownView { width: 300; selectionEnabled: true; markdown: '[first](host:first) block\\n\\nsecond block' }", {});
        std::unique_ptr<QObject> object(component.create()); QVERIFY2(object, qPrintable(component.errorString()));
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        QQuickWindow window; window.resize(300, 220); view->setParentItem(window.contentItem()); window.show();
        QVERIFY(QTest::qWaitForWindowExposed(&window));
        QTRY_VERIFY(ready(view));
        QSignalSpy link(view, SIGNAL(linkActivated(QString))); QSignalSpy copy(view, SIGNAL(copyRequested(QString)));
        const auto a = cursorPoint(view, 0, 1), b = cursorPoint(view, 1, 6);
        QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, a); QTRY_COMPARE(link.size(), 1);
        QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, a);
        QTest::mouseMove(&window, b); QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, b);
        QTRY_COMPARE(link.size(), 1); QCOMPARE(view->property("selectedText").toString(), "irst block\n\nsecond");
        QTest::keyClick(&window, Qt::Key_C, Qt::ControlModifier);
        QCOMPARE(copy.size(), 1); QCOMPARE(copy[0][0].toString(), view->property("selectedText").toString());
        QTest::mouseClick(&window, Qt::LeftButton, Qt::ShiftModifier, cursorPoint(view, 0, 4));
        QCOMPARE(view->property("selectedText").toString(), "irs"); QTRY_COMPARE(link.size(), 1);
        QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, b);
        QTest::mouseMove(&window, a); QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, a);
        QCOMPARE(view->property("selectedText").toString(), "irst block\n\nsecond");
        QTest::keyClick(&window, Qt::Key_A, Qt::ControlModifier);
        QCOMPARE(view->property("selectedText").toString(), "first block\n\nsecond block");
        QQuickItem hostCopy(window.contentItem()); hostCopy.setFlag(QQuickItem::ItemIsFocusScope); hostCopy.forceActiveFocus();
        QCOMPARE(view->property("selectedText").toString(), "first block\n\nsecond block");
        QVERIFY(QMetaObject::invokeMethod(view, "requestCopy")); QCOMPARE(copy.size(), 2);
        const auto initial = view->height();
        view->setWidth(20); QTRY_VERIFY(view->height() > initial);
        QCOMPARE(view->property("selectedText").toString(), "first block\n\nsecond block");
        view->setWidth(0); QTRY_VERIFY(view->property("contentHeight").toReal() == 0); view->setWidth(300); QTRY_VERIFY(ready(view));
        QCOMPARE(view->property("selectedText").toString(), "first block\n\nsecond block");
        view->forceActiveFocus(); QTest::keyClick(&window, Qt::Key_Escape); QVERIFY(view->property("selectedText").toString().isEmpty());
    }
};
QTEST_MAIN(SelectionTest)
#include "tst_selection.moc"
