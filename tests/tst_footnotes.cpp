#include "private/document.h"
#include "private/presentation.h"
#include "private/viewstate.h"
#include "private/linkcontroller.h"
#include <QAccessible>
#include <QAccessibleActionInterface>
#include <QGuiApplication>
#include <QQuickWindow>
#include <QQmlComponent>
#include <QQmlEngine>
#include <QSignalSpy>
#include <QTemporaryDir>
#include "private/documentsurface.h"
#include "markdownresourcepolicy.h"
#include <QtTest/QTest>
#include <QtQml/QQmlExtensionPlugin>
#include <memory>
#ifdef QMARKDOWN_STATIC
Q_IMPORT_QML_PLUGIN(QMarkdownPlugin)
#endif
using namespace QMarkdownPrivate;
class FootnotesTest : public QObject {
    Q_OBJECT
    static QList<QQuickItem *> descendants(QQuickItem *root) {
        QList<QQuickItem *> result;
        for (auto child : root->childItems()) { result.append(child); result.append(descendants(child)); }
        return result;
    }
private slots:
    void richBodyPolicies();
    void projection();
    void nativeNavigationAndAccessibility();
};
void FootnotesTest::projection() {
        ViewState state; QVERIFY(!state.footnotesEnabled());
        state.setFootnotesEnabled(true); state.setSelectionEnabled(true);
        state.setMarkdown("A[^b] B[^a] C[^b]\n\n[^a]: Alpha\n\n    Second\n\n[^b]: Beta\n\n[^unused]: hidden\n");
        QTRY_VERIFY(!state.document() || !state.document()->publicationPending());
        state.selectAll(); QCOMPARE(state.selectedText(), "A[1] B[2] C[1]\n\n1. Beta\n\n2. Alpha\n\nSecond");
        state.setSearchActive(true); state.setSearchQuery("[1]"); QCOMPARE(state.searchResultCount(), 2);
        state.setSearchQuery("Back to"); QCOMPARE(state.searchResultCount(), 0);
        state.setSearchQuery("hidden"); QCOMPARE(state.searchResultCount(), 0);
        state.setSearchQuery("Second"); QCOMPARE(state.searchResultCount(), 1);
        state.setSearchActive(true); state.setSearchActive(false);
        QCOMPARE(state.selectedText(), "A[1] B[2] C[1]\n\n1. Beta\n\n2. Alpha\n\nSecond");
        state.setFootnotesEnabled(false);
        QTRY_VERIFY(!state.document() || !state.document()->publicationPending());
        state.selectAll(); QVERIFY(state.selectedText().contains("^a"));
    }
void FootnotesTest::nativeNavigationAndAccessibility() {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData(R"QML(
import QtQuick
import QMarkdown 1.16
MarkdownView {
    width: 360; height: 360; footnotesEnabled: true; inlineMathEnabled: true
    selectionEnabled: true; keyboardNavigationEnabled: true
    markdown: "# fn 1\n\n# fnref 1 1\n\nA[^n] B[^n]\n\n[^n]: # Note\n\n    Text [link](https://example.invalid) and $x^2$"
}
)QML", {});
        QQuickWindow window; window.setColor(Qt::white); window.resize(380, 360);
        std::unique_ptr<QQuickItem> view(qobject_cast<QQuickItem *>(component.create()));
        QVERIFY2(view, qPrintable(component.errorString())); view->setParentItem(window.contentItem()); window.show();
        QAccessible::setActive(true);
        auto *state = view->findChild<ViewState *>(); QVERIFY(state);
        auto surface = view->findChild<DocumentSurface *>();
        auto targets = [&] {
            QList<QAccessibleInterface *> result;
            {
                auto document = QAccessible::queryAccessibleInterface(surface);
                if (document)
                    for (int i = 0; i < document->childCount(); ++i) {
                        auto child = document->child(i);
                        if (child && child->role() == QAccessible::Link) result.append(child);
                    }
            }
            return result;
        };
        QTRY_COMPARE(targets().size(), 5);
        QTRY_VERIFY(!view->property("layoutPending").toBool());
        const auto nodes = targets();
        const QStringList values{"#fn-1-1", "#fn-1-1", "https://example.invalid", "#fnref-1-1-1", "#fnref-1-2"};
        for (int i = 0; i < nodes.size(); ++i) {
            auto node = nodes[i]; QVERIFY(node);
            QCOMPARE(node->role(), QAccessible::Link);
            QCOMPARE(node->text(QAccessible::Value), values[i]);
            QVERIFY(!node->text(QAccessible::Name).isEmpty());
            QTRY_VERIFY(!node->rect().isEmpty());
        }
        QCOMPARE(nodes[0]->text(QAccessible::Name), "Footnote 1");
        QCOMPARE(nodes[2]->text(QAccessible::Name), "link");
        QSignalSpy activated(view.get(), SIGNAL(linkActivated(QString)));
        surface->forceActiveFocus(Qt::TabFocusReason);
        QTest::keyClick(&window, Qt::Key_Return);
        QTRY_COMPARE(activated.size(), 1); QCOMPARE(activated[0][0].toString(), "#fn-1-1");
        QTest::keyClick(&window, Qt::Key_Tab); QTRY_VERIFY(nodes[1]->state().focused);
        QTest::keyClick(&window, Qt::Key_Backtab); QTRY_VERIFY(nodes[0]->state().focused);
        auto backlink = nodes[3];
        backlink->actionInterface()->doAction(QAccessibleActionInterface::pressAction());
        QTRY_COMPARE(activated.size(), 2); QCOMPARE(activated[1][0].toString(), "#fnref-1-1-1");
        QSignalSpy navigated(state, &ViewState::navigationRequested);
        QVERIFY(state->navigateToFragment("#fn-1-1")); QTRY_VERIFY(!navigated.isEmpty());
        QVERIFY(state->navigateToFragment("#fnref-1-2")); QVERIFY(!state->navigateToFragment("#missing"));
        QCOMPARE(state->headings().size(), 3);
        QCOMPARE(state->headings()[0].toMap().value("fragmentId").toString(), "fn-1");
        state->selectAll();
        const auto expected = QString("fn 1\n\nfnref 1 1\n\nA[1] B[1]\n\n1. Note\n\nText link and x^2");
        QCOMPARE(state->selectedText(), expected);
        const auto point = view->mapFromGlobal(nodes[0]->rect().center());
        {
            const auto hit = surface->hitTest(view.get(), point);
            QVERIFY(hit.atomic);
        }
        QVERIFY(state->beginSelection(view.get(), point, false));
        state->beginSelection(view.get(), point, false); QCOMPARE(state->selectedText(), "[1]");
        state->selectAll(); state->setSearchActive(true); state->setSearchQuery("[1]"); QCOMPARE(state->searchResultCount(), 2);
        state->setSearchActive(false); QCOMPARE(state->selectedText(), expected);
        const auto capture = qEnvironmentVariable("QMARKDOWN_FOOTNOTE_CAPTURE");
        if (!capture.isEmpty()) { QTest::qWait(30); QVERIFY(window.grabWindow().save(capture)); }
        state->setMarkdown("replacement"); QTRY_COMPARE(targets().size(), 0);
    }
void FootnotesTest::richBodyPolicies() {
    QTemporaryDir directory; QVERIFY(directory.isValid());
    QImage image(20, 12, QImage::Format_RGB32); image.fill(Qt::red);
    QVERIFY(image.save(directory.filePath("note.png")));
    QQmlEngine engine; QQmlComponent component(&engine);
    component.setData(R"QML(
import QtQuick
import QMarkdown 1.16
MarkdownView {
    width: 360; height: 360; footnotesEnabled: true; syntaxHighlightingEnabled: true
    markdown: "A[^n]\n\n[^n]: Before ![alt](note.png) after\n\n    ```demo\n    source\n    ```\n\n    ```cpp\n    int x;\n    ```"
    fencedBlockRenderers: ({demo: custom})
    property Component custom: Component { Item {
        objectName: "noteCustom"
        required property string codeText; required property string infoString
        required property string language; required property var markdownStyle
        implicitHeight: 23
    } }
}
)QML", {});
    QQuickWindow window; window.resize(400, 360);
    std::unique_ptr<QQuickItem> view(qobject_cast<QQuickItem *>(component.create()));
    QVERIFY2(view, qPrintable(component.errorString())); view->setParentItem(window.contentItem()); window.show();
    view->setProperty("baseUrl", QUrl::fromLocalFile(directory.filePath("doc.md")));
    const auto hasCustom = [&] { for (auto item : descendants(view.get())) if (item->objectName() == "noteCustom") return true; return false; };
    const auto imageVisible = [&] {
        const auto frame = window.grabWindow();
        for (int y = 0; y < frame.height(); ++y)
            for (int x = 0; x < frame.width(); ++x)
                if (frame.pixelColor(x, y) == QColor(Qt::red)) return true;
        return false;
    };
    QTRY_VERIFY(hasCustom());
    QVERIFY(!imageVisible());
    auto policy = qobject_cast<MarkdownResourcePolicy *>(view->property("resourcePolicy").value<QObject *>()); QVERIFY(policy);
    policy->setAllowedFileRoots({QUrl::fromLocalFile(directory.path() + '/')});
    QTRY_VERIFY(imageVisible());
    view->setProperty("selectionEnabled", true);
    QMetaObject::invokeMethod(view.get(), "selectAll");
    const auto copied = view->property("selectedText").toString();
    QCOMPARE(copied, "A[1]\n\n1. Before alt after\n\nsource\n\nint x;\n");
    policy->setAllowedFileRoots({}); QTRY_VERIFY(!imageVisible());
    QCOMPARE(view->property("selectedText").toString(), copied);
}
QTEST_MAIN(FootnotesTest)
#include "tst_footnotes.moc"
