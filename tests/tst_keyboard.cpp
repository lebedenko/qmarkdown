#include "private/linkcontroller.h"
#include "private/documentsurface.h"
#include "private/viewstate.h"
#include "markdownresourcepolicy.h"
#include <QAccessible>
#include <QGuiApplication>
#include <QQmlComponent>
#include <QQmlEngine>
#include <QQuickWindow>
#include <QSignalSpy>
#include <QTemporaryDir>
#include <QImage>
#include <QPainter>
#include <QtTest/QTest>
#include <QtQml/QQmlExtensionPlugin>
#include <memory>
#ifdef QMARKDOWN_STATIC
Q_IMPORT_QML_PLUGIN(QMarkdownPlugin)
#endif

namespace {
struct AccessibleNotice { QPointer<QObject> object; QAccessible::Event type; };
QList<AccessibleNotice> notices;
void accessibleUpdate(QAccessibleEvent *event) { notices.append({event->object(), event->type()}); }
}

class KeyboardTest : public QObject
{
    Q_OBJECT
    static std::unique_ptr<QQuickItem> create(QQmlEngine &engine, QQuickWindow &window) {
        QQmlComponent component(&engine);
        component.setData(R"(
import QtQuick
import QMarkdown
Item {
    width: 420; height: 700
    Rectangle { objectName: "before"; width: 20; height: 20; activeFocusOnTab: true }
    MarkdownView {
        objectName: "view"; y: 30; width: 240
        codeBlockActions: Component {
            Item {
                required property string codeText
                required property var requestCopy
                implicitHeight: 24
                Rectangle { objectName: "action"; width: 20; height: 20; activeFocusOnTab: true }
            }
        }
    }
    Rectangle { objectName: "after"; y: 650; width: 20; height: 20; activeFocusOnTab: true }
}
)", {});
        std::unique_ptr<QQuickItem> result(qobject_cast<QQuickItem *>(component.create()));
        if (!result) qWarning() << component.errorString();
        if (result) { result->setParentItem(window.contentItem()); window.resize(420, 700); window.show(); window.requestActivate(); }
        return result;
    }
    static QQuickItem *findItem(QQuickItem *root, const QString &name) {
        for (auto *item : root->childItems()) {
            if (item->objectName() == name) return item;
            if (auto *found = findItem(item, name)) return found;
        }
        return nullptr;
    }
    static QMarkdownPrivate::DocumentSurface *surfaceFor(QQuickItem *view)
    {
        auto surface = view->findChild<QMarkdownPrivate::DocumentSurface *>();
        return surface && surface->coordinator() ? surface : nullptr;
    }
    static QList<QAccessibleInterface *> accessibleLinks(QQuickItem *view)
    {
        QList<QAccessibleInterface *> result;
        {
            auto surface = surfaceFor(view);
            if (surface->coordinator()->document()->publicationPending() || !surface->complete()
                || !surface->exact()) return {};
            auto root = QAccessible::queryAccessibleInterface(surface);
            if (!root) return {};
            for (int i = 0; i < root->childCount(); ++i) {
                auto child = root->child(i);
                if (child && child->role() == QAccessible::Link) result.append(child);
            }
        }
        return result;
    }
    static void focusFirst(QQuickItem *view)
    {
        surfaceFor(view)->forceActiveFocus(Qt::TabFocusReason);
    }
    static bool focused(QQuickItem *view, int index)
    {
        auto target = accessibleLinks(view).value(index);
        return target && target->state().focused;
    }
    static bool containsColor(QQuickWindow &window, QColor color)
    {
        const auto image = window.grabWindow();
        for (int y = 0; y < image.height(); ++y)
            for (int x = 0; x < image.width(); ++x)
                if (image.pixelColor(x, y) == color) return true;
        return false;
    }
private slots:
    void initTestCase() {
        QAccessible::setActive(true);
        QAccessible::installUpdateHandler(accessibleUpdate);
    }
    void cleanupTestCase() { QAccessible::installUpdateHandler(nullptr); }
    void streamingFocusSurvivesAndRejectsChangedDestination() {
        QQmlEngine engine; QQuickWindow window; auto root = create(engine, window); QVERIFY(root);
        auto *view = root->findChild<QQuickItem *>("view"); QVERIFY(view);
        view->setProperty("keyboardNavigationEnabled", true);
        view->setProperty("markdown", "[later][ref]\n\n[kept](same)\n\n");
        QTRY_COMPARE(accessibleLinks(view).size(), 1);
        focusFirst(view);
        QTRY_VERIFY(focused(view, 0));
        QSignalSpy navigation(view, SIGNAL(navigationRequested(QRectF)));
        view->setProperty("streamingEnabled", true);
        QVERIFY(QMetaObject::invokeMethod(view, "appendMarkdown", Q_ARG(QString, "[ref]: other\n")));
        QVERIFY(QMetaObject::invokeMethod(view, "flushMarkdown"));
        QTRY_COMPARE(accessibleLinks(view).size(), 2);
        QVERIFY(focused(view, 1));
        QCOMPARE(accessibleLinks(view)[1]->text(QAccessible::Value), "same");
        QTest::qWait(30); QCOMPARE(navigation.size(), 0);
        view->setProperty("markdown", "[kept][ref]\n\n");
        QTRY_VERIFY(!view->findChild<ViewState *>()->document() || !view->findChild<ViewState *>()->document()->publicationPending());
        QTRY_COMPARE(accessibleLinks(view).size(), 0);
        QVERIFY(QMetaObject::invokeMethod(view, "appendMarkdown", Q_ARG(QString, "[ref]: changed\n")));
        QVERIFY(QMetaObject::invokeMethod(view, "flushMarkdown"));
        QTRY_COMPARE(accessibleLinks(view).size(), 1);
        QVERIFY(!focused(view, 0));
    }
    void traversalActivationAndSelection() {
        QQmlEngine engine; QQuickWindow window; auto root = create(engine, window); QVERIFY(root);
        auto *view = root->findChild<QQuickItem *>("view");
        auto *before = root->findChild<QQuickItem *>("before");
        auto *after = root->findChild<QQuickItem *>("after");
        QCOMPARE(view->property("keyboardNavigationEnabled").toBool(), false);
        view->setProperty("markdown", "[first](same) [second](same)");
        QTRY_COMPARE(accessibleLinks(view).size(), 2);
        QVERIFY(!accessibleLinks(view)[0]->state().focusable);
        before->forceActiveFocus(); QTest::keyClick(&window, Qt::Key_Tab); QTRY_VERIFY(after->hasActiveFocus());
        view->setProperty("keyboardNavigationEnabled", true);
        view->setProperty("selectionEnabled", true);
        QTRY_COMPARE(accessibleLinks(view).size(), 2);
        QMetaObject::invokeMethod(view, "selectAll");
        const auto selection = view->property("selectedText").toString();
        QSignalSpy activated(view, SIGNAL(linkActivated(QString)));
        QSignalSpy navigation(view, SIGNAL(navigationRequested(QRectF)));
        before->forceActiveFocus(); QTest::keyClick(&window, Qt::Key_Tab);
        QTRY_VERIFY(focused(view, 0));
        QVERIFY(!navigation.isEmpty());
        QSignalSpy copied(view, SIGNAL(copyRequested(QString)));
        QTest::keyClick(&window, Qt::Key_C, Qt::ControlModifier);
        QCOMPARE(copied.size(), 1);
        QCOMPARE(copied.first().first().toString(), selection);
        QTest::keyClick(&window, Qt::Key_Tab, Qt::ControlModifier);
        QVERIFY(focused(view, 0));
        QTest::keyClick(&window, Qt::Key_Tab); QTRY_VERIFY(focused(view, 1));
        QCOMPARE(view->property("selectedText").toString(), selection);
        QCOMPARE(activated.size(), 0);
        QTest::keyClick(&window, Qt::Key_Return); QCOMPARE(activated.size(), 1);
        QCOMPARE(activated.first().first().toString(), QString("same"));
        QKeyEvent repeat(QEvent::KeyPress, Qt::Key_Return, Qt::NoModifier, {}, true);
        QGuiApplication::sendEvent(&window, &repeat); QCOMPARE(activated.size(), 1);
        QTest::keyClick(&window, Qt::Key_Enter, Qt::ControlModifier); QCOMPARE(activated.size(), 1);
        QTest::keyClick(&window, Qt::Key_Tab); QTRY_VERIFY(after->hasActiveFocus());
        QTest::keyClick(&window, Qt::Key_Tab, Qt::ShiftModifier); QTRY_VERIFY(focused(view, 1));
        QTest::keyClick(&window, Qt::Key_Tab, Qt::ShiftModifier); QTRY_VERIFY(focused(view, 0));
        QTest::keyClick(&window, Qt::Key_Tab, Qt::ShiftModifier); QTRY_VERIFY(before->hasActiveFocus());
        view->setProperty("markdown", "no links");
        QTRY_VERIFY(!surfaceFor(view) || !surfaceFor(view)->coordinator()->document()->publicationPending());
        QTRY_COMPARE(accessibleLinks(view).size(), 0);
        before->forceActiveFocus(); QTest::keyClick(&window, Qt::Key_Tab); QTRY_VERIFY(after->hasActiveFocus());
    }
    void accessibleLinksAndInvalidation() {
        QQmlEngine engine; QQuickWindow window; auto root = create(engine, window); QVERIFY(root);
        auto *view = root->findChild<QQuickItem *>("view");
        view->setProperty("markdown", "# [A &amp; B](one)\n\n> - [nested](two)\n\n| a | b |\n| - | - |\n| [cell](three) | <https://example.com> |\n");
        view->setProperty("tablesEnabled", true);
        QTRY_COMPARE(accessibleLinks(view).size(), 4);
        auto targets = accessibleLinks(view);
        QSignalSpy activated(view, SIGNAL(linkActivated(QString)));
        for (auto *accessible : targets) {
            QVERIFY(accessible); QCOMPARE(accessible->role(), QAccessible::Link);
            const auto destination = accessible->text(QAccessible::Value);
            QVERIFY(!accessible->rect().isEmpty());
            QVERIFY(accessible->parent());
            QVERIFY(accessible->parent()->indexOfChild(accessible) >= 0);
            QVERIFY(!accessible->state().focusable);
            QVERIFY(accessible->actionInterface());
            accessible->actionInterface()->doAction(QAccessibleActionInterface::pressAction());
            QVERIFY(!activated.isEmpty());
            QCOMPARE(activated.last().first().toString(), destination);
        }
        QCOMPARE(activated.size(), 4);
        QCOMPARE(targets[0]->text(QAccessible::Name), QString("A & B"));
        view->setProperty("keyboardNavigationEnabled", true);
        focusFirst(view);
        QVERIFY(targets[0]->state().focused);
        view->setProperty("keyboardNavigationEnabled", false);
        QVERIFY(!focused(view, 0));
        QVERIFY(!targets[0]->state().focusable);
        auto old = QAccessible::uniqueId(targets[0]);
        view->setProperty("markdown", "[replacement](new)");
        if (auto stale = QAccessible::accessibleInterface(old); stale && stale->isValid())
            stale->actionInterface()->doAction(QAccessibleActionInterface::pressAction());
        QCOMPARE(activated.size(), 4);
        QTRY_COMPARE(accessibleLinks(view).size(), 1);
        QCOMPARE(accessibleLinks(view)[0]->text(QAccessible::Value), QString("new"));
        old = QAccessible::uniqueId(accessibleLinks(view)[0]);
        view->setProperty("strikethroughEnabled", true);
        if (auto stale = QAccessible::accessibleInterface(old); stale && stale->isValid())
            stale->actionInterface()->doAction(QAccessibleActionInterface::pressAction());
        QCOMPARE(activated.size(), 4);
        QTRY_COMPARE(accessibleLinks(view).size(), 1);
    }
    void imagesWrappingAndFocusPersistence() {
        QTemporaryDir directory; QVERIFY(directory.isValid());
        QImage image(32, 24, QImage::Format_ARGB32); image.fill(Qt::green);
        QVERIFY(image.save(directory.filePath("image.png")));
        QQmlEngine engine; QQuickWindow window; auto root = create(engine, window); QVERIFY(root);
        auto *view = root->findChild<QQuickItem *>("view");
        view->setProperty("keyboardNavigationEnabled", true);
        view->setProperty("markdown", "[long wrapped link with עברית text ![image description](image.png) and tail](dest) [duplicate](dest) [![](image.png)](empty)[![](image.png)](empty)\n");
        QTRY_COMPARE(accessibleLinks(view).size(), 2);
        auto fragments = [&] {
            return surfaceFor(view)->snapshot()->fragments.value(0).size();
        };
        QVERIFY(fragments() > 1);
        focusFirst(view);
        auto *state = view->findChild<ViewState *>(); QVERIFY(state);
        state->setBaseUrl(QUrl::fromLocalFile(directory.path() + "/"));
        state->resourcePolicy()->setAllowedFileRoots({QUrl::fromLocalFile(directory.path() + "/")});
        QTRY_COMPARE(accessibleLinks(view).size(), 4);
        QTRY_VERIFY(focused(view, 0));
        auto targets = accessibleLinks(view);
        QCOMPARE(targets[2]->text(QAccessible::Name), QString("empty"));
        QCOMPARE(targets[3]->text(QAccessible::Value), QString("empty"));
        QVERIFY(targets[2] != targets[3]);
        view->setWidth(130);
        QTRY_VERIFY(fragments() >= 3);
        QTRY_VERIFY(focused(view, 0));
        view->setProperty("searchQuery", "wrapped"); view->setProperty("searchActive", true);
        QTRY_COMPARE(view->property("searchResultCount").toInt(), 1);
        QTRY_VERIFY(focused(view, 0));
        view->setProperty("keyboardFocusColor", QColor(Qt::magenta));
        QTRY_VERIFY(containsColor(window, Qt::magenta));
    }
    void focusedGeometryAndColorFollowStyle() {
        QQmlEngine engine; QQuickWindow window; auto root = create(engine, window); QVERIFY(root);
        auto *view = root->findChild<QQuickItem *>("view");
        view->setProperty("keyboardNavigationEnabled", true);
        view->setProperty("markdown", "# Heading\n\n[first](one)\n\n[focused](two)");
        QTRY_COMPARE(accessibleLinks(view).size(), 2);
        focusFirst(view);
        QTest::keyClick(&window, Qt::Key_Tab);
        QTRY_VERIFY(focused(view, 1));
        auto geometry = [&]() -> QRectF {
            {
                auto surface = surfaceFor(view);
                QRectF rect;
                for (const auto &fragment : surface->snapshot()->fragments.value(1)) rect |= fragment;
                return surface->mapRectToItem(view, rect);
            }
        };
        auto *state = view->findChild<ViewState *>(); QVERIFY(state);
        QSignalSpy navigation(view, SIGNAL(navigationRequested(QRectF)));
        const auto previous = geometry();
        state->style()->setBlockSpacing(70);
        QTRY_VERIFY(geometry().top() > previous.top());
        QTRY_VERIFY(!navigation.isEmpty());
        QCOMPARE(navigation.last().first().toRectF(), geometry());
        state->style()->setLinkColor(QColor(Qt::cyan));
        QTRY_COMPARE(view->property("keyboardFocusColor").value<QColor>(), QColor(Qt::cyan));
        MarkdownStyle replacement;
        replacement.setLinkColor(QColor(Qt::darkGreen));
        replacement.setBlockSpacing(40);
        state->setStyle(&replacement);
        QTRY_COMPARE(view->property("keyboardFocusColor").value<QColor>(), QColor(Qt::darkGreen));
        QTRY_VERIFY(focused(view, 1));
    }
    void nativeFocusPresentation() {
        QTemporaryDir directory; QVERIFY(directory.isValid());
        QImage image(80, 48, QImage::Format_ARGB32); image.fill(Qt::green);
        QVERIFY(image.save(directory.filePath("image.png")));
        QQmlEngine engine; QQuickWindow window; auto root = create(engine, window); QVERIFY(root);
        auto *view = root->findChild<QQuickItem *>("view");
        view->setProperty("keyboardNavigationEnabled", true);
        view->setProperty("keyboardFocusColor", QColor(Qt::magenta));
        view->setProperty("markdown", "[Wrapped link with עברית text and an image ![image description](image.png) followed by text](dest) [another link](dest)");
        auto *state = view->findChild<ViewState *>(); QVERIFY(state);
        state->setBaseUrl(QUrl::fromLocalFile(directory.path() + "/"));
        state->resourcePolicy()->setAllowedFileRoots({QUrl::fromLocalFile(directory.path() + "/")});
        QTRY_VERIFY(containsColor(window, Qt::green));
        QTRY_COMPARE(accessibleLinks(view).size(), 2);
        focusFirst(view);
        QVERIFY(QTest::qWaitForWindowExposed(&window));
        QImage frame;
        auto border = [&] {
            frame = window.grabWindow();
            for (int y = 1; y < frame.height(); ++y)
                for (int x = 0; x < frame.width(); ++x)
                    if (frame.pixelColor(x, y) == QColor(Qt::green)
                        && frame.pixelColor(x, y - 1) == QColor(Qt::magenta)) return true;
            return false;
        };
        QTRY_VERIFY(border());
        QVERIFY(frame.save(QStringLiteral(QMARKDOWN_KEYBOARD_CAPTURE)));
        const auto height = view->property("contentHeight").toDouble();
        root->findChild<QQuickItem *>("after")->forceActiveFocus();
        QTRY_VERIFY(!containsColor(window, Qt::magenta));
        QCOMPARE(view->property("contentHeight").toDouble(), height);
    }
    void focusNotificationsAndHostFocusDuringDecode() {
        QTemporaryDir directory; QVERIFY(directory.isValid());
        QImage image(32, 24, QImage::Format_ARGB32); image.fill(Qt::green);
        QVERIFY(image.save(directory.filePath("image.png")));
        QQmlEngine engine; QQuickWindow window; auto root = create(engine, window); QVERIFY(root);
        auto *view = root->findChild<QQuickItem *>("view");
        view->setProperty("keyboardNavigationEnabled", true);
        view->setProperty("markdown", "[text ![description](image.png)](destination)");
        QTRY_COMPARE(accessibleLinks(view).size(), 1);
        auto *target = accessibleLinks(view)[0];
        notices.clear();
        focusFirst(view);
        QVERIFY(target->state().focused);
        bool notified = false;
        for (const auto &notice : notices)
            if (notice.object == target->object() && notice.type == QAccessible::Focus) notified = true;
        QVERIFY(notified);
        auto *state = view->findChild<ViewState *>(); QVERIFY(state);
        state->setBaseUrl(QUrl::fromLocalFile(directory.path() + "/"));
        state->resourcePolicy()->setAllowedFileRoots({QUrl::fromLocalFile(directory.path() + "/")});
        auto *after = root->findChild<QQuickItem *>("after"); after->forceActiveFocus();
        QTRY_VERIFY(containsColor(window, Qt::green));
        QTRY_VERIFY(after->hasActiveFocus());
        QSignalSpy activated(view, SIGNAL(linkActivated(QString)));
        QTRY_COMPARE(accessibleLinks(view).size(), 1);
        const auto old = QAccessible::uniqueId(accessibleLinks(view).first());
        view->setProperty("markdown", "[replacement](new)");
        if (auto stale = QAccessible::accessibleInterface(old); stale && stale->isValid())
            stale->actionInterface()->doAction(QAccessibleActionInterface::pressAction());
        QCOMPARE(activated.size(), 0);
        QTRY_COMPARE(accessibleLinks(view).size(), 1);
        focusFirst(view);
        root.reset();
        QCoreApplication::processEvents();
    }
    void navigationHandlerCanReplaceSource() {
        QQmlEngine engine; QQuickWindow window; auto root = create(engine, window); QVERIFY(root);
        auto *view = root->findChild<QQuickItem *>("view");
        view->setProperty("keyboardNavigationEnabled", true);
        view->setProperty("markdown", "[old](old) [other](other)");
        QTRY_COMPARE(accessibleLinks(view).size(), 2);
        auto *state = view->findChild<ViewState *>(); QVERIFY(state);
        QSignalSpy activated(view, SIGNAL(linkActivated(QString)));
        bool replaced = false;
        connect(state, &ViewState::navigationRequested, view, [view, &replaced] {
            if (replaced) return;
            replaced = true;
            view->setProperty("markdown", "[replacement](new)");
        });
        auto old = QAccessible::uniqueId(accessibleLinks(view).first());
        focusFirst(view);
        QTRY_VERIFY(replaced);
        if (auto stale = QAccessible::accessibleInterface(old); stale && stale->isValid())
            stale->actionInterface()->doAction(QAccessibleActionInterface::pressAction());
        QCOMPARE(activated.size(), 0);
        QTRY_COMPARE(accessibleLinks(view).size(), 1);
        QCOMPARE(accessibleLinks(view)[0]->text(QAccessible::Value), QString("new"));
    }
    void navigationHandlerCanRebuildLayout() {
        QQmlEngine engine; QQuickWindow window; auto root = create(engine, window); QVERIFY(root);
        auto *view = root->findChild<QQuickItem *>("view");
        view->setProperty("keyboardNavigationEnabled", true);
        view->setProperty("markdown", "# Heading\n\n[first](one)\n\n[second](two)");
        QTRY_COMPARE(accessibleLinks(view).size(), 2);
        focusFirst(view);
        auto *state = view->findChild<ViewState *>(); QVERIFY(state);
        bool rebuilt = false;
        connect(state, &ViewState::navigationRequested, view, [&] {
            if (rebuilt) return;
            rebuilt = true;
            state->setSelectionEnabled(true);
        });
        state->style()->setBlockSpacing(70);
        QTRY_VERIFY(rebuilt);
        QTRY_COMPARE(accessibleLinks(view).size(), 2);
        QTRY_VERIFY(focused(view, 0));
    }
    void actionAtDocumentBoundary_data() {
        QTest::addColumn<bool>("reverse");
        QTest::newRow("first") << false;
        QTest::newRow("last") << true;
    }
    void actionAtDocumentBoundary() {
        QFETCH(bool, reverse);
        QQmlEngine engine; QQuickWindow window; auto root = create(engine, window); QVERIFY(root);
        auto *view = root->findChild<QQuickItem *>("view");
        view->setProperty("keyboardNavigationEnabled", true);
        const QString block = QStringLiteral("```\ncode\n```");
        const QString link = QStringLiteral("[link](one)");
        view->setProperty("markdown", reverse ? link + "\n\n" + block : block + "\n\n" + link);
        QTRY_COMPARE(accessibleLinks(view).size(), 1);
        QTRY_VERIFY(findItem(root.get(), "action"));
        findItem(root.get(), reverse ? "after" : "before")->forceActiveFocus();
        const auto step = [&] {
            QTest::keyClick(&window, reverse ? Qt::Key_Backtab : Qt::Key_Tab,
                            reverse ? Qt::ShiftModifier : Qt::NoModifier);
        };
        step();
        QTRY_VERIFY(findItem(root.get(), "action")->hasActiveFocus());
        step();
        QTRY_VERIFY(focused(view, 0));
        step();
        QTRY_VERIFY(findItem(root.get(), reverse ? "before" : "after")->hasActiveFocus());
    }
    void actionControlsStayInChain() {
        QQmlEngine engine; QQuickWindow window; auto root = create(engine, window); QVERIFY(root);
        auto *view = root->findChild<QQuickItem *>("view");
        view->setProperty("keyboardNavigationEnabled", true);
        view->setProperty("markdown", "[before code](one)\n\n```\ncode\n```\n\n[after code](two)");
        QTRY_COMPARE(accessibleLinks(view).size(), 2);
        QTRY_VERIFY(findItem(root.get(), "action"));
        findItem(root.get(), "before")->forceActiveFocus();
        QTest::keyClick(&window, Qt::Key_Tab);
        QTRY_VERIFY(focused(view, 0));
        QTest::keyClick(&window, Qt::Key_Tab);
        QTRY_VERIFY(findItem(root.get(), "action")->hasActiveFocus());
        QTest::keyClick(&window, Qt::Key_Tab); QTRY_VERIFY(focused(view, 1));
        QTest::keyClick(&window, Qt::Key_Tab);
        QTRY_VERIFY(findItem(root.get(), "after")->hasActiveFocus());
        QTest::keyClick(&window, Qt::Key_Backtab, Qt::ShiftModifier);
        QTRY_VERIFY(focused(view, 1));
        QTest::keyClick(&window, Qt::Key_Backtab, Qt::ShiftModifier);
        QTRY_VERIFY(findItem(root.get(), "action")->hasActiveFocus());
        QTest::keyClick(&window, Qt::Key_Backtab, Qt::ShiftModifier);
        QTRY_VERIFY(focused(view, 0));
    }
};
QTEST_MAIN(KeyboardTest)
#include "tst_keyboard.moc"
