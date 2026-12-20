#include "private/documentsurface.h"
#include "layoutfixture.h"
#include <QQmlEngine>
#include <QQmlComponent>
#include <QQuickWindow>
#include <QtTest>
#ifdef QMARKDOWN_STATIC
#include <QtQml/QQmlExtensionPlugin>
Q_IMPORT_QML_PLUGIN(QMarkdownPlugin)
#endif
using namespace QMarkdownPrivate;
class SurfaceTest : public QObject
{
    Q_OBJECT
  private slots:
    void ownership()
    {
        ViewState state;
        auto local = state.document();
        QVERIFY(local);
        const QUrl base("file:///local/");
        state.setBaseUrl(base);
        QCOMPARE(local->baseUrl(), base);
        auto defaults = local->resourcePolicy();
        defaults->setAllowQrc(true);
        state.resetResourcePolicy();
        QVERIFY(!defaults->allowQrc());
        {
            MarkdownResourcePolicy policy;
            state.setResourcePolicy(&policy);
            QCOMPARE(local->resourcePolicy(), &policy);
        }
        QCOMPARE(state.resourcePolicy(), defaults);
        QSignalSpy changed(&state, &ViewState::markdownChanged);
        {
            MarkdownDocument shared;
            shared.setMarkdown("shared");
            shared.setStreamingEnabled(true);
            shared.setTablesEnabled(true);
            state.setDocument(&shared);
            QCOMPARE(state.markdown(), "shared");
            QCOMPARE(changed.size(), 1);
            QCOMPARE(state.streamingEnabled(), true);
            QCOMPARE(state.tablesEnabled(), true);
            QTest::ignoreMessage(QtWarningMsg, "QMarkdown: markdown is owned by the attached MarkdownDocument");
            QTest::ignoreMessage(QtWarningMsg, "QMarkdown: appendMarkdown is owned by the attached MarkdownDocument");
            QTest::ignoreMessage(QtWarningMsg, "QMarkdown: baseUrl is owned by the attached MarkdownDocument");
            QTest::ignoreMessage(QtWarningMsg, "QMarkdown: tablesEnabled is owned by the attached MarkdownDocument");
            state.setMarkdown("forbidden");
            state.appendMarkdown("!");
            state.setBaseUrl(base);
            state.setTablesEnabled(false);
            QCOMPARE(shared.markdown(), "shared");
            QCOMPARE(shared.baseUrl(), QUrl());
            QVERIFY(shared.tablesEnabled());
            shared.setMarkdown("replacement");
            QCOMPARE(changed.size(), 2);
        }
        QCOMPARE(state.document(), local);
        QCOMPARE(state.baseUrl(), base);
        QCOMPARE(changed.size(), 3);
        state.setMarkdown("local");
        QCOMPARE(changed.size(), 4);
        QTRY_VERIFY(!local->publicationPending());
    }

    void documentReplacement()
    {
        ViewState state;
        auto *local = state.document();
        state.setMarkdown("local");
        state.setFootnotesEnabled(true);
        MarkdownDocument first, second;
        first.setMarkdown("first");
        second.setMarkdown("second");
        first.setBaseUrl(QUrl("file:///first/"));
        second.setBaseUrl(QUrl("file:///second/"));
        QSignalSpy attachments(&state, &ViewState::documentChanged);
        QSignalSpy urls(&state, &ViewState::baseUrlChanged);
        QSignalSpy policies(&state, &ViewState::resourcePolicyChanged);
        QSignalSpy options(&state, &ViewState::footnotesEnabledChanged);
        state.setDocument(&first);
        state.setDocument(&second);
        state.setDocument(&second);
        first.setMarkdown("obsolete");
        first.setBaseUrl({});
        first.setFootnotesEnabled(true);
        QCOMPARE(state.markdown(), second.markdown());
        QCOMPARE(state.baseUrl(), second.baseUrl());
        QCOMPARE(state.resourcePolicy(), second.resourcePolicy());
        QCOMPARE(options.size(), 1);
        state.setDocument(nullptr);
        QCOMPARE(state.document(), local);
        QCOMPARE(state.markdown(), "local");
        QCOMPARE(state.resourcePolicy(), local->resourcePolicy());
        QVERIFY(state.footnotesEnabled());
        QCOMPARE(attachments.size(), 3);
        QCOMPARE(urls.size(), 3);
        QCOMPARE(policies.size(), 3);
        QCOMPARE(options.size(), 2);
        QTRY_VERIFY(!first.publicationPending() && !second.publicationPending() && !local->publicationPending());
        state.setSelectionEnabled(true);
        state.selectAll();
        QCOMPARE(state.selectedText(), "local");
    }

    void extensions_data()
    {
        QTest::addColumn<bool>("reader");
        QTest::addColumn<bool>("shared");
        QTest::newRow("embedded") << false << false;
        QTest::newRow("reader") << true << false;
        QTest::newRow("shared-view") << false << true;
        QTest::newRow("shared-reader") << true << true;
    }
    void extensions()
    {
        QFETCH(bool, reader);
        QFETCH(bool, shared);
        QQmlEngine engine;
        QQmlComponent component(&engine);
        component.setData(QByteArray("pragma ComponentBehavior: Bound\nimport QtQuick\nimport QMarkdown\n") +
                              (reader ? "MarkdownReader { id: fixture; readonly property var target: view; view {"
                                      : "MarkdownView { id: fixture; readonly property var target: fixture;") + R"(
                property Component diagram: Component {
                    Rectangle {
                        objectName: "diagram"
                        color: "magenta"
                        required property string codeText
                        required property string language
                        required property string infoString
                        required property var markdownStyle
                        implicitHeight: 45
                    }
                }
                property Component replacing: Component {
                    Item {
                        required property string codeText
                        required property string language
                        required property string infoString
                        required property var markdownStyle
                        implicitHeight: 999
                        Component.onCompleted: fixture.target.fencedBlockRenderers = ({ "math": diagram })
                    }
                }
                fencedBlockRenderers: ({ "Math": diagram, "math": replacing })
                codeBlockActions: Component {
                    Item {
                        objectName: "myHeader"
                        required property string codeText
                        required property var requestCopy
                        implicitHeight: 21
                    }
                }
                property Component bad: Component { QtObject {
                    required property string codeText
                    required property string language
                    required property string infoString
                    required property var markdownStyle
                    property real width
                } }
                mathEnabled: true
                codeBlockWrapEnabled: false
                codeBlockLineNumbersVisible: true
                taskListsEnabled: true
                taskIndicatorsReplaceBullets: true
                taskIndicator: Component {
                    Rectangle {
                        objectName: "art"
                        required property bool checked
                        required property var markdownStyle
                        implicitWidth: checked ? 40 : 20
                        implicitHeight: 32
                    }
                }
            })" + (reader ? "}" : ""), QUrl());
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        QQuickWindow window;
        window.resize(320, 360);
        std::unique_ptr<QQuickItem> root(qobject_cast<QQuickItem *>(component.create()));
        QVERIFY(root);
        root->setParentItem(window.contentItem());
        root->setSize({320, 360});
        auto host = reader ? root->property("view").value<QObject *>() : root.get();
        auto surface = root->findChild<DocumentSurface *>();
        SyntaxHighlightingProvider provider;
        int requests = 0;
        connect(&provider, &SyntaxHighlightingProvider::highlightRequested, &provider, [&](auto request) {
            ++requests;
            request->complete(engine.evaluate("[{start:0,length:2,role:0}]"));
        });
        auto state = surface->coordinator();
        state->setSyntaxHighlightingProvider(&provider);
        state->setSyntaxHighlightingEnabled(true);
        const QString sample = "~~~Math extra &amp;\nabc\n~~~\n\n- [x] first\n- [ ] second\n\n";
        host->setProperty("markdown", sample);
        window.show();
        auto settled = [&] {
            return surface->complete() && surface->exact() && !surface->snapshot()->blocks.isEmpty();
        };
        auto custom = [&] { return settled() && surface->snapshot()->blocks.first().custom; };
        QTRY_VERIFY(custom());
        auto diagram = root->findChild<QQuickItem *>("diagram");
        QVERIFY(diagram);
        QCOMPARE(diagram->property("codeText").toString(), "abc\n");
        QCOMPARE(diagram->property("infoString").toString(), "Math extra &");
        QCOMPARE(diagram->property("language").toString(), "Math");
        QCOMPARE(surface->snapshot()->blocks.first().gutter, 0);
        QCOMPARE(surface->snapshot()->blocks.first().selectable.height(), 45);
        QTRY_COMPARE(root->findChildren<QQuickItem *>("art").size(), 2);
        auto art = root->findChildren<QQuickItem *>("art");
        QVERIFY(!art.first()->parentItem()->parentItem()->contains(QPointF(5, 5)));
        auto rows = [&] {
            QList<BlockGeometry> result;
            for (auto &g : surface->snapshot()->blocks)
                if (g.taskSize > 0) result.append(g);
            return result;
        };
        QTRY_VERIFY(settled() && rows().size() == 2 && rows().first().taskRect.width() == 40);
        QCOMPARE(rows().first().textOrigin.x(), rows().last().textOrigin.x());
        QCOMPARE(rows().first().textOrigin.x() - rows().first().taskRect.right(), 8);
        root->setWidth(28);
        QTRY_VERIFY(settled() && rows().size() == 2 && rows().first().textOrigin.x() == 27);
        QCOMPARE(rows().first().taskRect.width(), 19);
        root->setWidth(320);
        QTRY_VERIFY(settled() && rows().first().taskRect.width() == 40);
        art.first()->setImplicitWidth(65);
        QTRY_VERIFY(settled() && rows().last().textOrigin.x() == 73);
        if (shared) {
            QCOMPARE(requests, 0);
            auto header = root->findChild<QQuickItem *>("myHeader");
            QVERIFY(header);
            auto callback = header->property("requestCopy").value<QJSValue>();
            QSignalSpy copied(host, SIGNAL(codeBlockCopyRequested(QString)));
            callback.call();
            QCOMPARE(copied.takeFirst().first().toString(), "abc\n");
            auto pixel = [&] {
                auto center = diagram->mapToScene(diagram->boundingRect().center()).toPoint();
                auto image = window.grabWindow();
                return image.pixelColor(center * image.devicePixelRatio());
            };
            QTRY_COMPARE(pixel(), QColor(Qt::magenta));
            MarkdownStyle replacement;
            state->setStyle(&replacement);
            QTRY_COMPARE(diagram->property("markdownStyle").value<QObject *>(), &replacement);
            QTRY_VERIFY(custom());
            QCOMPARE(art.first()->property("markdownStyle").value<QObject *>(), &replacement);
            std::unique_ptr<QQuickItem> second(qobject_cast<QQuickItem *>(component.create()));
            second->setParentItem(window.contentItem());
            second->setSize({180, 360});
            auto other = second->findChild<DocumentSurface *>();
            other->coordinator()->setDocument(state->document());
            QTRY_VERIFY(other->complete() && other->exact() && other->snapshot()->blocks.first().custom);
            auto twin = second->findChild<QQuickItem *>("diagram");
            QVERIFY(twin && twin != diagram);
            twin->setImplicitHeight(90);
            QTRY_VERIFY(other->complete() && other->snapshot()->blocks.first().selectable.height() == 90);
            QCOMPARE(surface->snapshot()->blocks.first().selectable.height(), 45);
            QVERIFY(host->setProperty("fencedBlockRenderers", QVariantMap{{"Math", root->property("bad")}}));
            QTRY_VERIFY(settled() && !surface->snapshot()->blocks.first().custom);
            QTRY_VERIFY(requests > 0);
            QVERIFY(other->snapshot()->blocks.first().custom);
            host->setProperty("markdown", "replacement");
            callback.call();
            QCOMPARE(copied.size(), 0);
            return;
        }
        host->setProperty("streamingEnabled", true);
        QVERIFY(QMetaObject::invokeMethod(host, "appendMarkdown", Q_ARG(QString, "tail")));
        QVERIFY(QMetaObject::invokeMethod(host, "flushMarkdown"));
        QTRY_VERIFY(custom());
        QCOMPARE(root->findChild<QQuickItem *>("diagram"), diagram);
        root->setWidth(295);
        QTRY_VERIFY(custom() && surface->snapshot()->blocks.first().rect.width() == 295);
        QCOMPARE(root->findChild<QQuickItem *>("diagram"), diagram);
        diagram->setImplicitHeight(68);
        for (qreal zoom : {0.5, 1.25, 2., 4., 1.}) {
            surface->setZoom(zoom);
            QTRY_VERIFY(custom() && surface->snapshot()->blocks.first().selectable.height() == 68 * zoom);
            QCOMPARE(root->findChild<QQuickItem *>("diagram"), diagram);
        }
        for (auto mode : {"selectionEnabled", "searchActive"}) {
            host->setProperty(mode, true);
            QTRY_VERIFY(settled() && surface->snapshot()->blocks.first().gutter > 0);
            QTRY_VERIFY(!root->findChild<QQuickItem *>("diagram"));
            host->setProperty(mode, false);
            QTRY_VERIFY(custom() && surface->snapshot()->blocks.first().selectable.height() == 45);
        }
        host->setProperty("markdown", "> ~~~Math\n> ~~~\n");
        QTRY_VERIFY(settled() && surface->snapshot()->blocks.last().custom);
        QCOMPARE(root->findChild<QQuickItem *>("diagram")->property("codeText").toString(), QString());
        host->setProperty("markdown", "~~~math\nx^2\n~~~");
        QTRY_VERIFY(custom() && surface->snapshot()->blocks.first().selectable.height() == 45);
        host->setProperty("selectionEnabled", true);
        QTRY_VERIFY(settled() && !surface->snapshot()->blocks.first().lines.isEmpty());
        host->setProperty("markdown", "~~~math\n" + QString("abc ").repeated(40) + "\n~~~");
        QTRY_VERIFY(settled() && surface->snapshot()->blocks.first().natural.width() > 400);
        surface->pan(QString::number(surface->snapshot()->blocks.first().identity), {32, 0});
        QTRY_VERIFY(settled() && surface->snapshot()->blocks.first().position.offset.x() == 32);
        host->setProperty("selectionEnabled", false);
        QTRY_VERIFY(custom());
        host->setProperty("selectionEnabled", true);
        QTRY_VERIFY(settled() && surface->snapshot()->blocks.first().position.offset.x() == 32);
        host->setProperty("selectionEnabled", false);
        host->setProperty("markdown", QString(sample).replace("Math", "math").repeated(500));
        QTRY_VERIFY(custom() && surface->contentHeight() > 10000);
        QVERIFY(root->findChildren<QQuickItem *>("diagram").size() < 20);
        QVERIFY(root->findChildren<QQuickItem *>("art").size() < 40);
        root->setVisible(false);
        QTRY_VERIFY(!root->findChild<QQuickItem *>("diagram"));
        QTRY_VERIFY(!root->findChild<QQuickItem *>("art"));
        root->setVisible(true);
        QTRY_VERIFY(root->findChild<QQuickItem *>("diagram"));
        host->setProperty("mathEnabled", false);
        host->setProperty("fencedBlockRenderers", QVariantMap{});
        QTRY_VERIFY(settled() && surface->snapshot()->blocks.first().gutter > 0);
        QCOMPARE(surface->coordinator()->metaObject()->indexOfProperty("blocks"), -1);
    }
    void code_data()
    {
        selection_data();
    }
    void code()
    {
        QFETCH(bool, reader);
        QQmlEngine engine;
        QQmlComponent component(&engine);
        component.setData(QByteArray("import QtQuick\nimport QMarkdown\n") +
                              (reader ? "MarkdownReader { view" : "MarkdownView ") + R"({
                codeBlockScrollBar: Component {
                    Item {
                        required property int orientation
                        required property real position
                        required property real size
                        required property bool active
                        required property var requestPosition
                        objectName: orientation === Qt.Vertical ? "verticalBar" : "horizontalBar"
                    }
                }
                codeBlockActions: Component {
                    Item {
                        objectName: "copyHeader"
                        required property string codeText
                        required property var requestCopy
                        implicitHeight: 26
                        function copy() { requestCopy() }
                    }
                }
                codeBlockWrapEnabled: false
                codeBlockLineNumbersVisible: true
                codeBlockHeightLimitEnabled: true
                codeBlockMinimumLines: 3
                codeBlockMaximumLines: 3
            })" + (reader ? "}" : ""),
                          QUrl());
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        QQuickWindow window;
        window.resize(240, 360);
        std::unique_ptr<QQuickItem> root(qobject_cast<QQuickItem *>(component.create()));
        QVERIFY(root);
        root->setParentItem(window.contentItem());
        auto surface = root->findChild<DocumentSurface *>();
        auto state = surface->coordinator();
        const QString source = QString("abcdefghijklmnopqrstuvwxyz0123456789\n").repeated(20) + "needle\n";
        root->setSize({240, 360});
        auto host = reader ? root->property("view").value<QObject *>() : root.get();
        host->setProperty("markdown", "~~~cpp\n" + source + "~~~\n");
        window.show();
        QTRY_VERIFY(surface->complete() && surface->exact() && !surface->snapshot()->prefetch);
        QVERIFY(!surface->snapshot()->blocks.isEmpty());
        auto first = surface->snapshot()->blocks.first();
        auto vertical = root->findChild<QQuickItem *>("verticalBar");
        auto horizontal = root->findChild<QQuickItem *>("horizontalBar");
        QVERIFY(vertical && horizontal);
        QVERIFY(vertical->property("size").toReal() < 1);
        auto header = root->findChild<QQuickItem *>("copyHeader");
        QVERIFY(header);
        QSignalSpy copied(host, SIGNAL(codeBlockCopyRequested(QString)));
        QVERIFY(QMetaObject::invokeMethod(header, "copy"));
        QCOMPARE(copied.takeFirst().first().toString(), source);
        QVERIFY(first.selectable.y() >= 26);
        QVERIFY(first.gutter > 0);
        QVERIFY(first.natural.height() > first.selectable.height());
        QVERIFY(first.natural.width() > first.selectable.width());
        const auto uploads = surface->uploads.load();
        auto viewport = root->findChild<QQuickItem *>("codeViewport");
        QVERIFY(viewport);
        viewport->setProperty("contentX", 10.);
        viewport->setProperty("contentY", 12.);
        QVERIFY(QMetaObject::invokeMethod(viewport, "sourceReaderMoved"));
        QTRY_VERIFY(surface->complete() &&
                    surface->snapshot()->blocks.first().position.offset == QPointF(10, 12));
        QCOMPARE(surface->uploads.load(), uploads);
        QCOMPARE(surface->snapshot()->paints, 0);
        QCOMPARE(surface->snapshot()->preparations, 0);
        auto point = first.selectable.center().toPoint();
        auto touch = QTest::createTouchDevice();
        QTest::touchEvent(&window, touch).press(0, point, &window);
        for (int i = 1; i < 7; ++i) {
            QTest::touchEvent(&window, touch).move(0, point - QPoint(0, i * 8), &window);
            QTest::qWait(10);
        }
        QTest::touchEvent(&window, touch).release(0, point - QPoint(0, 48), &window);
        QTRY_VERIFY(surface->complete() && surface->snapshot()->blocks.first().position.offset.y() > 12);
        state->setSelectionEnabled(true);
        QVERIFY(state->beginSelection(surface, point, false));
        auto offset = surface->snapshot()->blocks.first().position.offset.y();
        state->dragSelection(surface, {qreal(point.x()), first.selectable.bottom() - 1});
        QTRY_VERIFY(surface->snapshot()->blocks.first().position.offset.y() > offset);
        state->cancelSelectionGesture();
        QTRY_VERIFY(surface->complete());
        header->setImplicitHeight(51);
        QTRY_VERIFY(surface->complete() &&
                    surface->snapshot()->blocks.first().selectable.top() == first.selectable.top() + 25);
        header->setImplicitHeight(26);
        QTRY_VERIFY(surface->complete() &&
                    surface->snapshot()->blocks.first().selectable == first.selectable);
        const auto plainUploads = surface->uploads.load();
        SyntaxHighlightingProvider provider;
        int requests = 0;
        connect(&provider, &SyntaxHighlightingProvider::highlightRequested, &provider, [&](auto request) {
            ++requests;
            request->complete(engine.evaluate("[{start:0,length:20,role:0}]"));
        });
        state->setSyntaxHighlightingProvider(&provider);
        state->setSyntaxHighlightingEnabled(true);
        QTRY_COMPARE(requests, 1);
        QTRY_VERIFY(surface->complete() && surface->uploads.load() > plainUploads);
        const auto highlighted = surface->uploads.load();
        state->syntaxTheme()->setKeywordColor(Qt::magenta);
        QTRY_VERIFY(surface->complete() && surface->uploads.load() > highlighted);
        QCOMPARE(requests, 1);
        QCOMPARE(surface->snapshot()->preparations, 0);
        QCOMPARE(surface->snapshot()->blocks.first().selectable, first.selectable);
        state->setSearchActive(true);
        state->setSearchQuery("needle");
        QTRY_VERIFY(surface->snapshot()->blocks.first().position.offset.y() > 100);
        state->setSearchActive(false);
        auto stale = header->property("requestCopy").value<QJSValue>();
        QVERIFY(stale.isCallable());
        host->setProperty("markdown", QString("~~~\nabc\n~~~\n\n").repeated(500));
        stale.call();
        QCOMPARE(copied.size(), 0);
        QTRY_VERIFY(surface->exact() && surface->complete() && surface->snapshot()->totalHeight > 10000);
        const auto headers = root->findChildren<QQuickItem *>("copyHeader");
        QVERIFY(!headers.isEmpty() && headers.size() < 30);
        QCOMPARE(state->metaObject()->indexOfProperty("blocks"), -1);
    }
    void formulas_data()
    {
        selection_data();
    }
    void formulas()
    {
        QFETCH(bool, reader);
        QQmlEngine engine;
        QQmlComponent component(&engine);
        component.setData(reader ? "import QMarkdown\nMarkdownReader { width:320; height:400 }"
                                 : "import QMarkdown\nMarkdownView { width:320; height:400 }",
                          {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        QQuickWindow window;
        window.resize(320, 400);
        std::unique_ptr<QQuickItem> root(qobject_cast<QQuickItem *>(component.create()));
        root->setParentItem(window.contentItem());
        auto surface = root->findChild<DocumentSurface *>();
        auto state = surface->coordinator();
        state->setMathEnabled(true);
        state->setInlineMathEnabled(true);
        state->setSelectionEnabled(true);
        state->setMarkdown("inline $x^2$\n\n$$\ny^2\n$$\n\n~~~math\nz^2\n~~~");
        window.show();
        QTRY_VERIFY(surface->complete() && surface->snapshot()->blocks.size() == 3);
        if (mathAvailable())
        {
            QTRY_VERIFY(surface->complete() && !surface->snapshot()->blocks.first().atoms.isEmpty() &&
                        surface->snapshot()->blocks[1].lines.isEmpty() &&
                        surface->snapshot()->blocks[2].lines.isEmpty());
            auto atom = surface->snapshot()->blocks.first().atoms.first();
            auto hit = surface->hitTest(surface, atom.rect.center());
            QVERIFY(hit.atomic);
            QCOMPARE(hit.length, 3);
            QVERIFY(surface->hitTest(surface, surface->snapshot()->blocks[1].selectable.center()).atomic);
        }
        state->selectAll();
        auto source = state->selectedText();
        QVERIFY(source.contains("x^2"));
        state->setSearchActive(true);
        state->setSearchQuery("y^2");
        QTRY_VERIFY(surface->complete() && surface->snapshot()->blocks.first().atoms.isEmpty() &&
                    !surface->snapshot()->blocks[1].lines.isEmpty());
        QCOMPARE(state->selectedText(), source);
        state->setSearchActive(false);
        if (mathAvailable()) QTRY_VERIFY(surface->snapshot()->blocks[1].lines.isEmpty());
    }
    void links_data() { selection_data(); }
    void links()
    {
        QFETCH(bool, reader);
        QQmlEngine engine;
        QQmlComponent c(&engine);
        c.setData(reader ? "import QMarkdown\nMarkdownReader { width: 240; height: 360 }"
                         : "import QMarkdown\nMarkdownView { width: 240; height: 360 }", QUrl());
        QVERIFY2(c.isReady(), qPrintable(c.errorString()));
        QQuickWindow window;
        window.resize(240, 360);
        QQuickItem before(window.contentItem());
        before.setActiveFocusOnTab(true);
        std::unique_ptr<QQuickItem> root(qobject_cast<QQuickItem *>(c.create()));
        root->setParentItem(window.contentItem());
        QQuickItem after(window.contentItem());
        after.setActiveFocusOnTab(true);
        auto surface = root->findChild<DocumentSurface *>();
        auto state = surface->coordinator();
        auto links = state->linkController();
        MarkdownDocument doc;
        doc.setStreamingEnabled(true);
        doc.setTaskListsEnabled(true);
        doc.setFootnotesEnabled(true);
        doc.setMarkdown("# [one &amp; two](custom:a)\n\n- [x] [next](custom:a) [empty]()\n\n"
                        "> [wrapped link with `code` אבג and more words here](#x)[^a][^a]\n\n"
                        + QString("paragraph\n\n").repeated(500) + "[far](end)\n\n[^a]: note");
        doc.flushMarkdown();
        state->setDocument(&doc);
        window.show();
        window.requestActivate();
        QTRY_VERIFY(surface->complete() && surface->exact() && !surface->snapshot()->prefetch);
        QCOMPARE(state->metaObject()->indexOfProperty("blocks"), -1);
        QCOMPARE(links->catalog.size(), 9);
        QVERIFY(!surface->activeFocusOnTab());
        auto frame = surface->snapshot();
        QVERIFY(frame->fragments.value(3).size() > 1);
        for (auto it = frame->fragments.cbegin(); it != frame->fragments.cend(); ++it)
            for (const auto &rect : it.value())
                QCOMPARE(surface->linkAt(surface, rect.center()), it.key());
        QCOMPARE(surface->linkAt(surface, QPointF(239, 1)), -1);
        QSignalSpy activated(state, &ViewState::selectionLinkActivated);
        auto access = QAccessible::queryAccessibleInterface(surface);
        QVERIFY(access);
        QCOMPARE(access->role(), QAccessible::Document);
        auto first = access->child(surface->linkRows.value(0));
        QVERIFY(first);
        QCOMPARE(first->text(QAccessible::Name), "one & two");
        QCOMPARE(first->text(QAccessible::Value), "custom:a");
        QVERIFY(!first->rect().isEmpty());
        QVERIFY(access->child(surface->linkRows.value(6))->state().offscreen);
        auto task = access->child(surface->taskRows.cbegin().value());
        QVERIFY(task->state().checked && task->state().readOnly && !task->actionInterface());
        QCOMPARE(access->child(0)->role(), QAccessible::StaticText);
        first->actionInterface()->doAction(QAccessibleActionInterface::pressAction());
        QCOMPARE(activated.takeFirst().first().toString(), "custom:a");
        const auto point = frame->fragments.value(0).first().center().toPoint();
        state->setSelectionEnabled(false);
        QTest::mouseMove(&window, QPoint(230, 250));
        QTest::mouseMove(&window, point);
        QTRY_COMPARE(surface->cursor().shape(), Qt::PointingHandCursor);
        QTest::mouseClick(&window, Qt::LeftButton, {}, point);
        QCOMPARE(activated.size(), 1);
        state->setSelectionEnabled(true);
        QTest::mouseClick(&window, Qt::LeftButton, {}, point);
        QCOMPARE(activated.size(), 1);
        QTRY_COMPARE(activated.size(), 2);
        auto touch = QTest::createTouchDevice();
        QTest::touchEvent(&window, touch).press(0, point, &window);
        QTest::touchEvent(&window, touch).release(0, point, &window);
        QTRY_COMPARE(activated.size(), 3);
        activated.removeLast();
        before.forceActiveFocus();
        links->setEnabled(true);
        links->setColor(Qt::magenta);
        const auto uploads = surface->uploads.load();
        QTest::keyClick(&window, Qt::Key_Tab);
        QCOMPARE(links->focusedId(), 0);
        QVERIFY(first->state().focused);
        QTRY_VERIFY(window.grabWindow().convertToFormat(QImage::Format_RGB32).pixelColor(
            QPoint(qRound(point.x() * window.devicePixelRatio()),
                   qRound((frame->fragments.value(0).first().bottom() + .5) * window.devicePixelRatio()))) == QColor(Qt::magenta));
        QTest::keyClick(&window, Qt::Key_Tab);
        QCOMPARE(links->focusedId(), 1);
        QTest::keyClick(&window, Qt::Key_Tab);
        QTest::keyClick(&window, Qt::Key_Return);
        QCOMPARE(activated.size(), 3);
        QCOMPARE(activated.last().first().toString(), QString());
        QCOMPARE(surface->uploads.load(), uploads);
        QCOMPARE(surface->snapshot().get(), frame.get());
        QSignalSpy navigation(state, &ViewState::navigationRequested);
        doc.appendMarkdown("\n\nmore");
        doc.flushMarkdown();
        QTRY_VERIFY(surface->exact() && surface->snapshot()->revision != frame->revision &&
                    surface->snapshot()->revision == doc.snapshot()->revision);
        QCOMPARE(links->focusedId(), 2);
        QVERIFY(navigation.isEmpty());
        for (int i = 3; i <= 6; ++i) {
            QTest::keyClick(&window, Qt::Key_Tab);
            QCOMPARE(links->focusedId(), i);
        }
        QTRY_VERIFY(!navigation.isEmpty() && navigation.last().first().toRectF().top() > 5000);
        for (int i = 7; i <= 8; ++i) {
            QTest::keyClick(&window, Qt::Key_Tab);
            QCOMPARE(links->focusedId(), i);
        }
        QTest::keyClick(&window, Qt::Key_Tab);
        QVERIFY(after.hasActiveFocus());
        for (int i = 8; i >= 0; --i) {
            QTest::keyClick(&window, Qt::Key_Backtab, Qt::ShiftModifier);
            QCOMPARE(links->focusedId(), i);
        }
        QTest::keyClick(&window, Qt::Key_Backtab, Qt::ShiftModifier);
        QVERIFY(before.hasActiveFocus());
        auto oldNode = access->child(surface->linkRows.value(0));
        QPointer<QObject> oldObject = oldNode->object();
        QTest::keyClick(&window, Qt::Key_Tab);
        QKeyEvent repeat(QEvent::KeyPress, Qt::Key_Return, Qt::NoModifier, {}, true);
        QCoreApplication::sendEvent(&window, &repeat);
        QTest::keyClick(&window, Qt::Key_Return, Qt::ControlModifier);
        QCOMPARE(activated.size(), 3);
        before.forceActiveFocus();
        doc.setMarkdown("replacement");
        doc.flushMarkdown();
        QTRY_VERIFY(links->catalog.isEmpty());
        QTRY_VERIFY(!oldObject);
        QVERIFY(before.hasActiveFocus());
    }
    void sharedLinkNavigation()
    {
        QQmlEngine engine;
        QQmlComponent c(&engine);
        c.setData("import QMarkdown\nMarkdownView { width: 240; height: 200; keyboardNavigationEnabled: true }", {});
        QVERIFY2(c.isReady(), qPrintable(c.errorString()));
        QQuickWindow window;
        window.resize(480, 200);
        MarkdownDocument doc;
        doc.setTablesEnabled(true);
        doc.setMarkdown("| [first](#a) | <https://example.org> |\n|---|---|\n\n" +
                        QString("paragraph\n\n").repeated(1000) + "[end](#b)");
        std::unique_ptr<QQuickItem> left(qobject_cast<QQuickItem *>(c.create()));
        std::unique_ptr<QQuickItem> right(qobject_cast<QQuickItem *>(c.create()));
        right->setX(240);
        for (auto root : {left.get(), right.get()}) {
            root->setParentItem(window.contentItem());
            root->findChild<DocumentSurface *>()->coordinator()->setDocument(&doc);
        }
        window.show();
        window.requestActivate();
        auto surface = left->findChild<DocumentSurface *>();
        auto other = right->findChild<DocumentSurface *>();
        auto state = surface->coordinator();
        auto links = state->linkController();
        QTRY_VERIFY(surface->complete() && surface->exact() && other->complete() && other->exact()
                    && links->catalog.size() == 3);
        QCOMPARE(surface->snapshot()->fragments.size(), 2);
        QCOMPARE(surface->childItems().size(), 0);
        QSignalSpy requests(state, &ViewState::navigationRequested);
        surface->forceActiveFocus(Qt::BacktabFocusReason);
        QCOMPARE(links->focusedId(), 2);
        other->forceActiveFocus(Qt::TabFocusReason);
        QTest::qWait(50);
        QVERIFY(requests.isEmpty());
        QCOMPARE(other->coordinator()->linkController()->focusedId(), 0);
        QCOMPARE(links->focusedId(), -1);
        connect(state, &ViewState::navigationRequested, this, [&] {
            other->forceActiveFocus(Qt::TabFocusReason);
            doc.setMarkdown("new document");
        });
        surface->forceActiveFocus(Qt::BacktabFocusReason);
        QTRY_COMPARE(requests.size(), 1);
        QTRY_VERIFY(links->catalog.isEmpty() && other->coordinator()->linkController()->catalog.isEmpty());
        QVERIFY(!surface->hasActiveFocus());
        QCOMPARE(requests.size(), 1);
    }
    void reading()
    {
        QQmlEngine engine;
        QQmlComponent c(&engine);
        c.setData("import QMarkdown\nMarkdownView { width: 0; height: 200 }", QUrl());
        QVERIFY2(c.isReady(), qPrintable(c.errorString()));
        QQuickWindow window;
        window.resize(360, 200);
        std::unique_ptr<QQuickItem> root(qobject_cast<QQuickItem *>(c.create()));
        root->setParentItem(window.contentItem());
        auto surface = root->findChild<DocumentSurface *>();
        auto state = surface->coordinator();
        MarkdownDocument doc;
        doc.setStreamingEnabled(true);
        doc.setFootnotesEnabled(true);
        doc.setMarkdown("Word and word[^a]\n\n" + QString("paragraph\n\n").repeated(1200)
                        + "> - ## Distant\n\n[^a]: note");
        doc.flushMarkdown();
        state->setDocument(&doc);
        ViewState other;
        other.setDocument(&doc);
        window.show();
        QTRY_COMPARE(state->headings().size(), 1);
        QSignalSpy spy(state, &ViewState::navigationRequested);
        QVERIFY(state->navigateToFragment("#distant"));
        QTest::qWait(30);
        QVERIFY(spy.isEmpty());
        root->setWidth(360);
        QTRY_VERIFY(surface->exact() && !spy.isEmpty());
        const auto target = spy.last().first().toRectF();
        QVERIFY(target.x() > 0 && target.y() > 10000);
        QCOMPARE(root->y(), 0.);
        spy.clear();
        state->refreshNavigation();
        QTest::qWait(40);
        QVERIFY(spy.isEmpty());
        QVERIFY(state->navigateToFragment("#fn-1"));
        QTRY_VERIFY(!spy.isEmpty());
        QVERIFY(spy.last().first().toRectF().top() > target.top());
        state->setSearchActive(true);
        state->setSearchQuery("word");
        QCOMPARE(state->searchResultCount(), 2);
        QCOMPARE(other.searchResultCount(), 0);
        state->setSearchCaseSensitive(true);
        QCOMPARE(state->searchResultCount(), 1);
        state->setSearchCaseSensitive(false);
        QVERIFY(state->searchPrevious());
        QCOMPARE(state->currentSearchResult(), 1);
        QVERIFY(state->searchNext());
        QCOMPARE(state->currentSearchResult(), 0);
        QVERIFY(state->searchNext());
        QTRY_COMPARE(surface->snapshot()->range.first, 9);
        spy.clear();
        doc.appendMarkdown("\n\nword");
        doc.flushMarkdown();
        QTRY_COMPARE(state->searchResultCount(), 3);
        QTRY_VERIFY(surface->exact() && surface->snapshot()->revision == doc.snapshot()->revision);
        QCOMPARE(state->currentSearchResult(), 1);
        QVERIFY(spy.isEmpty());
    }
    void selection_data()
    {
        QTest::addColumn<bool>("reader");
        QTest::newRow("embedded") << false;
        QTest::newRow("reader") << true;
    }
    void selection()
    {
        QFETCH(bool, reader);
        QQmlEngine engine;
        QQmlComponent c(&engine);
        c.setData(reader ? "import QMarkdown\nMarkdownReader { width: 240; height: 360 }"
                         : "import QMarkdown\nMarkdownView { width: 240; height: 360 }", QUrl());
        QVERIFY2(c.isReady(), qPrintable(c.errorString()));
        QQuickWindow window;
        window.resize(240, 360);
        std::unique_ptr<QQuickItem> root(qobject_cast<QQuickItem *>(c.create()));
        root->setParentItem(window.contentItem());
        auto surface = root->findChild<DocumentSurface *>();
        auto state = surface->coordinator();
        MarkdownDocument doc;
        doc.setTablesEnabled(true);
        doc.setFootnotesEnabled(true);
        doc.setStreamingEnabled(true);
        doc.setMarkdown(QStringLiteral("alpha e\u0301 😀 `code` abc אבג[^1]\n\n"
                                       "> - nested\n\n|a|b|\n|---|---:|\n|left|right|\n\n"
                                       "```\n  one\n\nthree\n```\n\n[^1]: note\n\n") +
                        QString("more words\n\n").repeated(300));
        doc.flushMarkdown();
        state->setDocument(&doc);
        ViewState other;
        other.setDocument(&doc);
        state->setSelectionEnabled(true);
        QCOMPARE(state->metaObject()->indexOfProperty("blocks"), -1);
        if (!reader) state->setSelectionViewport(window.contentItem());
        window.show();
        QTRY_VERIFY(surface->complete() && surface->exact());
        auto frame = surface->snapshot();
        const auto first = frame->blocks.first();
        const auto origin = first.cells.first().rect.center();
        QTest::mouseClick(&window, Qt::LeftButton, {}, origin.toPoint());
        QTest::mouseClick(&window, Qt::LeftButton, Qt::ShiftModifier, QPoint(1, 10));
        QTest::keyClick(&window, Qt::Key_A, Qt::ControlModifier);
        QCOMPARE(state->selectedText(), doc.snapshot()->presentation.text);
        QTest::keyClick(&window, Qt::Key_Escape);
        QVERIFY(state->selectedText().isEmpty());
        const QPoint last(qRound(first.cells[4].rect.right() - 1), qRound(origin.y()));
        QTest::mousePress(&window, Qt::LeftButton, {}, last);
        QTest::mouseMove(&window, QPoint(15, last.y()));
        QTest::mouseMove(&window, QPoint(1, last.y()));
        QTest::mouseRelease(&window, Qt::LeftButton, {}, QPoint(1, last.y()));
        QCOMPARE(state->selectedText(), "alpha");
        bool rtl = false, emoji = false, combining = false, table = false, blank = false, atom = false;
        for (const auto &block : frame->blocks) {
            for (const auto &cell : block.cells) {
                if (cell.rect.width() < .1 || !block.selectable.contains(cell.rect.center())) continue;
                auto p = cell.rect.center();
                p.rx() -= cell.rect.width() * .3;
                QCOMPARE(surface->hitTest(surface, p).cursor, cell.reversed ? cell.end : cell.start);
                p.rx() += cell.rect.width() * .6;
                QCOMPARE(surface->hitTest(surface, p).cursor, cell.reversed ? cell.start : cell.end);
                rtl |= cell.reversed;
                emoji |= cell.start == 9 && cell.end == 11;
                combining |= cell.start == 6 && cell.end == 8;
            }
            if (!block.atoms.isEmpty()) {
                const auto a = block.atoms.first();
                const auto hit = surface->hitTest(surface, a.rect.center());
                QVERIFY(hit.atomic);
                QCOMPARE(hit.length, a.end - a.start);
                atom = true;
            }
            if (block.kind == PresentationKind::TableCell && block.length == 5) {
                state->clearSelection();
                for (int i = 0; i < 3; ++i)
                    QVERIFY(state->beginSelection(surface, block.rect.center(), false));
                QCOMPARE(state->selectedText(), "right");
                table = true;
            }
            if (block.kind == PresentationKind::CodeBlock && block.lines.size() >= 3) {
                const auto line = block.lines[1];
                QPointF p(30, (line.top + line.bottom) / 2);
                QCOMPARE(surface->hitTest(surface, p).cursor, line.start);
                state->clearSelection();
                for (int i = 0; i < 3; ++i) QVERIFY(state->beginSelection(surface, p, false));
                QCOMPARE(state->selectedText(), "\n");
                blank = true;
            }
        }
        QVERIFY(rtl && emoji && combining && table && blank && atom);
        state->clearSelection();
        QVERIFY(state->beginSelection(surface, origin, false));
        QVERIFY(state->beginSelection(surface, origin, false));
        QCOMPARE(state->selectedText(), "alpha");
        state->extendSelection(surface, first.cells[6].rect.center());
        QCOMPARE(state->selectedText(), QStringLiteral("alpha e\u0301"));
        QSignalSpy copies(state, &ViewState::copyRequested);
        state->requestCopy();
        QCOMPARE(copies.takeFirst().first().toString(), state->selectedText());
        QCOMPARE(other.selectedText(), QString());
        doc.appendMarkdown("\n\nnew");
        doc.flushMarkdown();
        QTRY_VERIFY(surface->exact() && surface->snapshot()->revision == doc.snapshot()->revision);
        QCOMPARE(state->selectedText(), QStringLiteral("alpha e\u0301"));
        root->setWidth(210);
        surface->setZoom(1.25);
        state->extendSelection(surface, {10, 200});
        QCOMPARE(state->selectedText(), QStringLiteral("alpha e\u0301"));
        QTRY_VERIFY(surface->exact() && surface->complete());
        state->selectAll();
        state->requestCopy();
        QCOMPARE(copies.takeFirst().first().toString(), doc.snapshot()->presentation.text);
        state->clearSelection();
        QVERIFY(state->beginSelection(surface, {0, 5}, false));
        QVERIFY(state->beginSelection(surface, {100, 50}, true));
        QVERIFY(state->selectionEnd() > 5);
        QSignalSpy scroll(state, &ViewState::selectionScrollRequested);
        state->dragSelection(surface, {100, 359});
        const int before = state->selectionEnd();
        QTRY_VERIFY(!scroll.isEmpty());
        QVERIFY(scroll.last().first().toReal() > 0);
        if (reader) {
            QTRY_VERIFY(root->property("contentY").toReal() > 40);
            QTRY_VERIFY(state->selectionEnd() > before);
        } else {
            QCOMPARE(root->y(), 0.);
        }
        state->dragSelection(surface, surface->mapFromScene({100, 0}));
        QTRY_VERIFY(scroll.last().first().toReal() < 0);
        state->cancelSelectionGesture();
        scroll.clear();
        QTest::qWait(60);
        QVERIFY(scroll.isEmpty());
        state->setSelectionEnabled(false);
        QCOMPARE(state->metaObject()->indexOfProperty("blocks"), -1);
    }
    void highlights()
    {
        QQmlEngine engine;
        QQmlComponent c(&engine);
        c.setData("import QMarkdown\nMarkdownView { width: 320; height: 200; "
                  "searchHighlightColor: 'lime'; currentSearchHighlightColor: 'magenta' }", QUrl());
        QVERIFY2(c.isReady(), qPrintable(c.errorString()));
        QQuickWindow window;
        window.resize(320, 200);
        std::unique_ptr<QQuickItem> root(qobject_cast<QQuickItem *>(c.create()));
        root->setParentItem(window.contentItem());
        auto surface = root->findChild<DocumentSurface *>();
        auto state = surface->coordinator();
        QTemporaryDir dir;
        QImage picture(60, 40, QImage::Format_RGB32);
        picture.fill(Qt::blue);
        QVERIFY(picture.save(dir.filePath("sample.png")));
        state->document()->setBaseUrl(QUrl::fromLocalFile(dir.filePath("test.md")));
        state->document()->resourcePolicy()->setAllowedFileRoots({QUrl::fromLocalFile(dir.path())});
        state->setMarkdown("alpha and `alpha`\n\n[![alpha](sample.png)](photo)");
        window.show();
        QTRY_VERIFY(surface->complete() && surface->exact() && !surface->snapshot()->prefetch &&
                    !surface->snapshot()->blocks.isEmpty() &&
                    surface->snapshot()->blocks.last().kind == PresentationKind::Image);
        const auto frame = surface->snapshot();
        const auto uploads = surface->uploads.load();
        auto pixels = [&](QRectF rect, QColor color) {
            const auto image = window.grabWindow();
            const auto scale = window.effectiveDevicePixelRatio();
            const auto area = QRectF(rect.topLeft() * scale, rect.size() * scale).toAlignedRect() & image.rect();
            int count = 0;
            for (int y = area.top(); y <= area.bottom(); ++y)
                for (int x = area.left(); x <= area.right(); ++x)
                    if (image.pixelColor(x, y) == color) ++count;
            return count;
        };
        const auto text = frame->blocks.first().rect;
        const auto image = frame->blocks.last().rect;
        QVERIFY(pixels(image, Qt::blue) > 100);
        state->setSearchActive(true);
        state->setSearchQuery("alpha");
        QCOMPARE(state->searchResultCount(), 3);
        QTRY_VERIFY(pixels(text, Qt::magenta) > 30);
        QVERIFY(pixels(text, Qt::green) > 30);
        QVERIFY(pixels(image, Qt::green) > 100);
        QVERIFY(state->searchPrevious());
        QTRY_VERIFY(pixels(image, Qt::magenta) > 100);
        state->setSelectionEnabled(true);
        const auto pictureBounds = frame->blocks.last().selectable;
        const auto hit = surface->hitTest(surface, pictureBounds.center());
        QVERIFY(hit.atomic);
        QCOMPARE(hit.length, 5);
        state->style()->setSelectionBackgroundColor(Qt::red);
        state->selectAll();
        QTRY_VERIFY(pixels(image, Qt::red) > 100);
        QVERIFY(pixels(text, Qt::red) > 30);
        QCOMPARE(surface->linkAt(surface, pictureBounds.center()), 0);
        root->setProperty("keyboardNavigationEnabled", true);
        root->setProperty("keyboardFocusColor", QColor(Qt::yellow));
        surface->forceActiveFocus(Qt::TabFocusReason);
        QTRY_VERIFY(pixels(pictureBounds.adjusted(-2, -2, 2, 2), Qt::yellow) > 100);
        surface->setFocus(false);
        state->style()->setSelectionBackgroundColor(Qt::cyan);
        QTRY_VERIFY(pixels(text, Qt::cyan) > 30);
        state->style()->resetSelectionBackgroundColor();
        QTRY_COMPARE(pixels(image, Qt::cyan), 0);
        state->clearSelection();
        QTRY_VERIFY(pixels(image, Qt::magenta) > 100);
        state->setSearchActive(false);
        QTRY_VERIFY(pixels(image, Qt::blue) > 100);
        QCOMPARE(pixels(text, Qt::green), 0);
        QCOMPARE(surface->uploads.load(), uploads);
        QCOMPARE(surface->snapshot()->preparations, frame->preparations);
        QCOMPARE(surface->snapshot()->paints, frame->paints);
        QCOMPARE(surface->snapshot()->generation, frame->generation);

        state->document()->resourcePolicy()->setAllowedFileRoots({});
        QTRY_VERIFY(surface->complete() &&
                    surface->snapshot()->blocks.last().kind != PresentationKind::Image);
        QTRY_COMPARE(pixels(image, Qt::blue), 0);
        picture.fill(Qt::red);
        QVERIFY(picture.save(dir.filePath("sample.png")));
        state->document()->resourcePolicy()->setAllowedFileRoots({QUrl::fromLocalFile(dir.path())});
        QTRY_VERIFY(pixels(image, Qt::red) > 100);
        QCOMPARE(surface->linkAt(surface, pictureBounds.center()), 0);

        state->setMarkdown("[before ![picture](sample.png) after](custom:photo)");
        QTRY_VERIFY(surface->complete() && surface->exact() &&
                    surface->snapshot()->fragments.value(0).size() == 3);
        QCOMPARE(state->linkController()->catalog.size(), 1);
        for (const auto &rect : surface->snapshot()->fragments.value(0))
            QCOMPARE(surface->linkAt(surface, rect.center()), 0);

        // A partial RTL run leaves unselected cells inside the match bounds.
        root->setWidth(105);
        state->setMarkdown(QStringLiteral("first second third abc \u05d0\u05d1\u05d2\u05d3"));
        state->setSearchQuery(QStringLiteral("first second third abc \u05d0\u05d1"));
        state->setSearchActive(true);
        QTRY_VERIFY(surface->exact() && surface->complete() && state->searchResultCount() == 1);
        const auto block = surface->snapshot()->blocks.first();
        QVERIFY(block.lines.size() > 1);
        QVERIFY(block.cells.last().reversed);
        QTRY_VERIFY(pixels(block.cells.first().rect, Qt::magenta) > 2);
        for (const auto &cell : block.cells) {
            if (!cell.reversed) continue;
            const auto interior = cell.rect.adjusted(1, 1, -1, -1);
            QCOMPARE(pixels(interior, Qt::magenta) > 0, cell.start < state->searchQuery().size());
        }
    }
    void independentDocuments()
    {
        QQmlEngine engine;
        QQmlComponent c(&engine);
        c.setData("import QMarkdown\nMarkdownView { width: 160; height: 80 }", QUrl());
        QVERIFY2(c.isReady(), qPrintable(c.errorString()));
        QQuickWindow window;
        window.resize(160, 800);
        QQuickItem clip(window.contentItem());
        clip.setClip(true);
        clip.setSize({160, 80});
        QVector<DocumentSurface *> surfaces;
        for (int i = 0; i < 200; ++i) {
            auto view = qobject_cast<QQuickItem *>(c.create());
            view->setParent(&clip);
            view->setParentItem(&clip);
            view->setY(i * 80);
            view->setProperty("markdown", QString("**Document** %1").arg(i));
            surfaces.append(view->findChild<DocumentSurface *>());
        }
        window.show();
        // Simulate a feed with ten active documents and clipped siblings.
        clip.setHeight(800);
        for (int start = 0; start < 200; start += 10) {
            for (int i = 0; i < 200; ++i)
                surfaces[i]->parentItem()->setY((i - start) * 80);
            auto ready = [&] {
                for (int i = 0; i < 200; ++i) {
                    auto surface = surfaces[i];
                    if (i >= start && i < start + 10) {
                        if (!surface->complete() || !surface->exact() || !surface->contentHeight())
                            return false;
                    } else if (surface->snapshot() && !surface->snapshot()->tiles.isEmpty())
                        return false;
                }
                return true;
            };
            QTRY_VERIFY(ready());
        }
    }
    void readingAnchor()
    {
        QQmlEngine engine;
        QQmlComponent c(&engine);
        c.setData("import QMarkdown\nMarkdownReader { width:480; height:640 }", QUrl());
        QVERIFY2(c.isReady(), qPrintable(c.errorString()));
        QQuickWindow window;
        window.resize(480, 640);
        std::unique_ptr<QQuickItem> reader(qobject_cast<QQuickItem *>(c.create()));
        reader->setParentItem(window.contentItem());
        auto surface = reader->findChild<DocumentSurface *>();
        surface->coordinator()->setMarkdown(
            QString("Paragraph with **bold** text and some additional words for wrapping.\n\n")
                .repeated(1500));
        window.show();
        QTRY_VERIFY(surface->complete() && surface->exact() && surface->contentHeight() > 3000);
        reader->setProperty("contentY", 2030.25);
        QTRY_VERIFY(surface->complete() && surface->snapshot()->top == 2030.25);
        auto initial = surface->snapshot();
        auto first = initial->blocks.first();
        auto offset = first.rect.y() - initial->top;
        surface->setZoom(1.5);
        QTRY_VERIFY(surface->complete() && surface->exact() &&
                    surface->snapshot()->generation > initial->generation);
        QTest::qWait(80); // Let Flickable process the final contentHeight change.
        auto after = surface->snapshot()->blocks.first();
        QCOMPARE(after.identity, first.identity);
        QCOMPARE(after.rect.y() - reader->property("contentY").toReal(), offset);
        auto state = surface->coordinator();
        state->setSearchActive(true);
        state->setSearchQuery("bold");
        QVERIFY(state->searchPrevious());
        QTRY_VERIFY(reader->property("contentY").toReal() > surface->contentHeight() - 700);
        reader->setWidth(240);
        surface->setZoom(2);
        QTRY_VERIFY(surface->exact() && surface->snapshot()->generation > initial->generation + 1 &&
                    reader->property("contentY").toReal() > surface->contentHeight() - 700);
    }
    void pairedHosts()
    {
        QQmlEngine engine;
        QQmlComponent component(&engine);
        QQuickWindow window;
        window.resize(800, 480);
        MarkdownDocument document;
        document.setGfmEnabled(true);
        document.setFootnotesEnabled(true);
        document.setStreamingEnabled(true);
        document.setMarkdown(QString::fromUtf8(
            "# Heading\n\nBody **office** *italic* \xF0\x9F\x99\x82 [link](target) [^1]\n\n"
            "> - [x] Task with `code`\n>   - Nested\n\n---\n\n"
            "| Left | Right |\n| :--- | ---: |\n| A | B |\n\n"
            "![fallback](denied.png)\n\n```cpp\nint value;\n```\n\n[^1]: Note"));
        document.flushMarkdown();
        QVector<DocumentSurface *> hosts;
        for (bool reader : {false, true}) {
            component.setData(reader ? "import QMarkdown\nMarkdownReader { width:400; height:480 }"
                                     : "import QMarkdown\nMarkdownView { width:400; height:480 }", {});
            QVERIFY2(component.isReady(), qPrintable(component.errorString()));
            auto item = qobject_cast<QQuickItem *>(component.create());
            QVERIFY(item);
            item->setParent(&window);
            item->setParentItem(window.contentItem());
            item->setX(reader ? 400 : 0);
            auto surface = item->findChild<DocumentSurface *>();
            QVERIFY(surface);
            surface->coordinator()->setDocument(&document);
            hosts.append(surface);
        }
        window.show();
        QTRY_VERIFY(!document.publicationPending());
        for (int i = 0; i < 5; ++i) {
            for (auto surface : hosts) {
                surface->coordinator()->style()->setPreset(static_cast<MarkdownStyle::Preset>(i));
                surface->setZoom(QList<qreal>{.5, 1., 1.25, 2., 4.}.at(i));
            }
            for (auto surface : hosts)
                QTRY_VERIFY(surface->exact() && surface->complete() && surface->contentHeight() > 0);
            const auto a = hosts.first()->snapshot(), b = hosts.last()->snapshot();
            QCOMPARE(a->revision, b->revision);
            QCOMPARE(a->totalHeight, b->totalHeight);
            QCOMPARE(a->blocks.size(), b->blocks.size());
            for (int j = 0; j < a->blocks.size(); ++j) {
                QCOMPARE(a->blocks[j].identity, b->blocks[j].identity);
                QCOMPARE(a->blocks[j].rect, b->blocks[j].rect);
                QCOMPARE(a->blocks[j].selectable, b->blocks[j].selectable);
            }
        }
        auto embedded = hosts.first()->coordinator(), reader = hosts.last()->coordinator();
        for (auto state : {embedded, reader}) {
            state->setSelectionEnabled(true);
            state->selectAll();
            QVERIFY(state->selectedText().contains("fallback"));
            state->setSearchActive(true);
            state->setSearchQuery("office");
            QCOMPARE(state->searchResultCount(), 1);
        }
        QCOMPARE(reader->selectedText(), embedded->selectedText());
        // The endnote moves below appended prose. Retain only the stable heading.
        reader->clearSelection();
        embedded->clearSelection();
        auto surface = hosts.first();
        QTRY_VERIFY(surface->exact() && surface->complete());
        const auto heading = surface->snapshot()->blocks.first();
        QVERIFY(!heading.cells.isEmpty());
        QVERIFY(embedded->beginSelection(surface, heading.cells.first().rect.topLeft(), false));
        embedded->extendSelection(surface, heading.cells.last().rect.bottomRight() - QPointF(.1, .1));
        embedded->endSelectionDrag();
        const QString retained = embedded->selectedText();
        QCOMPARE(retained, "Heading");
        document.appendMarkdown("\n\nMore office");
        document.flushMarkdown();
        QTRY_VERIFY(!document.publicationPending());
        QCOMPARE(embedded->selectedText(), retained);
        QVERIFY(reader->selectedText().isEmpty());
        for (auto state : {embedded, reader}) QCOMPARE(state->searchResultCount(), 2);
    }
    void sharedDocument()
    {
        QQmlEngine engine;
        QQmlComponent c(&engine);
        c.setData("import QMarkdown\nMarkdownView { width: 480; height: 640 }", QUrl());
        QVERIFY2(c.isReady(), qPrintable(c.errorString()));
        QQuickWindow window;
        window.resize(480, 640);
        MarkdownDocument document;
        document.setMarkdown(workload(10240, false));
        document.setStreamingEnabled(true);
        QTRY_VERIFY(!document.publicationPending());
        auto create = [&] {
            auto item = qobject_cast<QQuickItem *>(c.create());
            item->setParent(&window);
            item->setParentItem(window.contentItem());
            auto surface = item->findChild<DocumentSurface *>();
            surface->coordinator()->setDocument(&document);
            return surface;
        };
        auto a = create();
        window.show();
        QTRY_VERIFY(a->complete() && a->exact() && !a->snapshot()->prefetch);
        auto b = create();
        QTRY_VERIFY(b->complete() && b->exact() && !b->snapshot()->prefetch);
        QCOMPARE(b->snapshot()->paints, 0);
        QCOMPARE(b->uploads.load(), 0);
        auto first = a->snapshot();
        document.appendMarkdown("\n\nAnother paragraph");
        document.flushMarkdown();
        QTRY_VERIFY(a->complete() && a->exact() && a->snapshot()->revision > first->revision);
        QCOMPARE(a->snapshot()->paints, 0);
        QCOMPARE(a->snapshot()->tiles.first().key, first->tiles.first().key);
        auto old = a->snapshot();
        a->coordinator()->style()->setBodyColor(Qt::red);
        QTRY_VERIFY(a->complete() && a->snapshot()->generation > old->generation);
        QCOMPARE(a->snapshot()->preparations, 0);
        QCOMPARE(a->snapshot()->tiles.first().key, old->tiles.first().key);
        QVERIFY(a->snapshot()->tiles.at(1).key != old->tiles.at(1).key);
        // Public bindings must stop reporting the previous exact layout immediately.
        a->parentItem()->setProperty("zoom", 1.25);
        QVERIFY(!a->parentItem()->property("contentHeightExact").toBool());
        QVERIFY(a->parentItem()->property("layoutPending").toBool());
        QTRY_VERIFY(a->complete() && a->exact());
        QVERIFY(a->parentItem()->property("contentHeightExact").toBool());
        QVERIFY(!a->parentItem()->property("layoutPending").toBool());
        a->parentItem()->setWidth(0);
        QTRY_VERIFY(!a->snapshot());
        a->parentItem()->setWidth(480);
        QTRY_VERIFY(a->complete() && a->exact());
    }
    void windows()
    {
        QQmlEngine engine;
        for (int i = 0; i < 4; ++i) {
            QQuickWindow window;
            window.resize(480, 640);
            QQmlComponent c(&engine);
            c.setData(i % 2 ? "import QMarkdown\nMarkdownReader { width:480; height:640 }"
                            : "import QMarkdown\nMarkdownView { width:480; height:640 }",
                      QUrl());
            QVERIFY2(c.isReady(), qPrintable(c.errorString()));
            std::unique_ptr<QQuickItem> root(qobject_cast<QQuickItem *>(c.create()));
            QVERIFY(root);
            root->setParentItem(window.contentItem());
            auto surface = root->findChild<DocumentSurface *>();
            QVERIFY(surface);
            auto view = surface->parentItem();
            view->setProperty("markdown", workload(10240, false));
            window.show();
            QTRY_VERIFY(surface->complete() && surface->exact() && surface->contentHeight() > 640);
            for (auto item : view->findChildren<QQuickItem *>()) {
                QVERIFY(!QByteArray(item->metaObject()->className()).startsWith("BlockSequence"));
            }
            // At 2x the initial prefetch ends exactly on a tile boundary.
            // Prime the next row before measuring movement within the resident set.
            auto start = surface->snapshot()->generation;
            if (i % 2)
                root->setProperty("contentY", 10.25);
            else
                root->setY(-10.25);
            QTRY_VERIFY(surface->complete() && surface->snapshot()->generation > start &&
                        !surface->snapshot()->prefetch);
            auto uploads = surface->uploads.load();
            auto generation = surface->snapshot()->generation;
            if (i % 2)
                root->setProperty("contentY", 20.25);
            else
                root->setY(-20.25);
            QTRY_VERIFY(surface->complete() && surface->snapshot()->generation > generation);
            QCOMPARE(surface->uploads.load(), uploads);
            QCOMPARE(surface->snapshot()->paints, 0);
            QCOMPARE(surface->snapshot()->preparations, 0);
            for (int j = 0; j < 30; ++j) {
                root->setWidth(300 + j);
                view->setProperty("zoom", j / 5.);
                if (i % 2) root->setProperty("contentY", j * 7.);
            }
            QCOMPARE(surface->zoom(), 4.);
            view->setProperty("zoom", .1);
            QCOMPARE(surface->zoom(), .5);
            if (i % 2)
                root->setProperty("contentY", 0);
            else
                root->setY(0);
            view->setProperty("markdown", "Replacement");
            QTRY_VERIFY(surface->complete() && surface->exact() && surface->contentHeight() < 100);
            QVERIFY(!window.grabWindow().isNull());
        }
    }
};
QTEST_MAIN(SurfaceTest)
#include "tst_surface.moc"
