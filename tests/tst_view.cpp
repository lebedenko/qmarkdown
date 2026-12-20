
#include "private/documentsurface.h"
#include "private/viewstate.h"
#include <QAccessible>
#include "markdownstyle.h"
#include "markdownresourcepolicy.h"
#include <QTemporaryDir>
#include <QImage>
#include <QScreen>
#include "private/inline.h"
#include "private/resourcecontroller.h"
#include <QSemaphore>
#include <atomic>
#include <QGuiApplication>
#include <QClipboard>
#include <QMimeData>
#include <QMouseEvent>
#include <QPointingDevice>
#include <QStyleHints>
#include <QFontMetricsF>
#include <QFontDatabase>
#include <QSignalSpy>
#include <QFile>
#include <QFileInfo>
#include <QJsonDocument>
#include <QJsonArray>
#include <QJsonObject>
#include <QQmlComponent>
#include <QQmlEngine>
#include <QQmlProperty>
#include <QJSValue>
#include <QQuickItem>
#include <QQuickWindow>
#include <QNetworkAccessManager>
#include <QQmlNetworkAccessManagerFactory>
#include <QtQml/QQmlExtensionPlugin>
#include <QtTest/QTest>
#include <memory>
#include <limits>
#include <cmath>
#ifdef QMARKDOWN_STATIC
Q_IMPORT_QML_PLUGIN(QMarkdownPlugin)
#endif

#ifdef QMARKDOWN_VIEWER_SOURCE
void qml_register_types_QMarkdownViewer_Tools();
#endif

class RequestManager : public QNetworkAccessManager
{
public:
    RequestManager(int *requests, QObject *parent) : QNetworkAccessManager(parent), m_requests(requests) {}
protected:
    QNetworkReply *createRequest(Operation operation, const QNetworkRequest &request, QIODevice *data) override
    {
        ++*m_requests;
        return QNetworkAccessManager::createRequest(operation, request, data);
    }
private:
    int *m_requests;
};
class RequestFactory : public QQmlNetworkAccessManagerFactory
{
public:
    int requests = 0;
    QNetworkAccessManager *create(QObject *parent) override { return new RequestManager(&requests, parent); }
};

// The test host observes rendered Text items rather than private model identities.
class ViewTest : public QObject
{
    Q_OBJECT
    static QList<QQuickItem *> texts(QQuickItem *item)
    {
        QList<QQuickItem *> result;
        for (auto *child : item->childItems()) {
            if (child->metaObject()->indexOfProperty("textFormat") >= 0) result.append(child);
            result.append(texts(child));
        }
        return result;
    }
    static QList<QQuickItem *> named(QQuickItem *item, const QString &name)
    {
        QList<QQuickItem *> result;
        for (auto *child : item->childItems()) {
            if (child->objectName() == name) result.append(child);
            result.append(named(child, name));
        }
        return result;
    }
    static double content(QQuickItem *view) { return view->property("contentHeight").toDouble(); }
    static QMarkdownPrivate::DocumentSurface *surfaceFor(QQuickItem *view)
    {
        auto surface = view->findChild<QMarkdownPrivate::DocumentSurface *>();
        return surface && surface->coordinator() ? surface : nullptr;
    }
    static bool settled(QQuickItem *view)
    {
        auto surface = surfaceFor(view);
        return surface && published(*surface->coordinator()) && surface->complete() && surface->exact();
    }
    static QRectF colorBounds(QQuickItem *view, QColor color)
    {
        auto window = view->window();
        const auto frame = window->grabWindow();
        const auto scale = window->effectiveDevicePixelRatio();
        const auto origin = view->mapToScene({});
        const auto area = QRectF(origin * scale, view->size() * scale).toAlignedRect().intersected(frame.rect());
        QRect pixels;
        for (int y = area.top(); y <= area.bottom(); ++y)
            for (int x = area.left(); x <= area.right(); ++x)
                if (frame.pixelColor(x, y) == color) pixels |= QRect(x, y, 1, 1);
        return QRectF(QPointF(pixels.topLeft()) / scale, QSizeF(pixels.size()) / scale);
    }
    static QVector<QMarkdownPrivate::PresentationBlock> blocksFor(QQuickItem *view)
    {
        auto state = view->findChild<ViewState *>();
        if (!state || !state->document() || !published(*state)) return {};
        return state->document()->snapshot()->presentation.blocks;
    }
    static QVector<QMarkdownPrivate::PresentationBlock> descendants(QQuickItem *view)
    {
        QVector<QMarkdownPrivate::PresentationBlock> result;
        auto visit = [&](auto &&self, const auto &blocks) -> void {
            for (const auto &block : blocks) {
                result.append(block);
                self(self, block.children);
            }
        };
        visit(visit, blocksFor(view));
        return result;
    }
    static QList<QAccessibleInterface *> checkboxes(QQuickItem *view)
    {
        QList<QAccessibleInterface *> result;
        auto root = QAccessible::queryAccessibleInterface(surfaceFor(view));
        for (int i = 0; root && i < root->childCount(); ++i) {
            auto child = root->child(i);
            if (child && child->role() == QAccessible::CheckBox) result.append(child);
        }
        return result;
    }
    static QVector<QRectF> indicators(QQuickItem *view)
    {
        QVector<QRectF> result;
        auto surface = surfaceFor(view);
        if (!surface || !surface->snapshot()) return result;
        for (const auto &block : surface->snapshot()->blocks)
            if (!block.taskRect.isEmpty()) result.append(block.taskRect);
        return result;
    }
    static QPoint cursorPoint(QQuickItem *view, int index, int offset)
    {
        {
            auto surface = surfaceFor(view);
            auto frame = surface->snapshot();
            if (!frame || frame->blocks.size() <= index) return {};
            const auto &block = frame->blocks.at(index);
            for (const auto &cell : block.cells)
                if (cell.start == block.start + offset)
                    return surface->mapToScene({cell.rect.left() + .5, cell.rect.center().y()}).toPoint();
            if (!block.cells.isEmpty() && block.cells.last().end == block.start + offset) {
                const auto rect = block.cells.last().rect;
                return surface->mapToScene({rect.right() - .5, rect.center().y()}).toPoint();
            }
            return {};
        }
    }
    static bool published(ViewState &state)
    {
        return !state.document() || !state.document()->publicationPending();
    }
    static QString projection(ViewState &state)
    {
        return state.document()->snapshot()->presentation.text;
    }
    QFont savedApplicationFont;
private slots:
    void streamingPublicationContext() {
        ViewState state;
        QSignalSpy publications(&state, &ViewState::publicationStarting);
        state.setMarkdown("```cpp\nfirst\n");
        QTRY_COMPARE(publications.size(), 1);
        QCOMPARE(publications.takeLast()[0].toBool(), false);
        state.setStreamingEnabled(true);
        state.appendMarkdown("second\n"); state.flushMarkdown();
        QTRY_COMPARE(publications.size(), 1);
        QCOMPARE(publications.takeLast()[0].toBool(), true);
        state.appendMarkdown("third\n"); state.setStreamingEnabled(false);
        QTRY_COMPARE(publications.size(), 1);
        QCOMPARE(publications.takeLast()[0].toBool(), true);
        state.setMarkdown("```cpp\nnew\n");
        QTRY_COMPARE(publications.size(), 1);
        QCOMPARE(publications.takeLast()[0].toBool(), false);
        state.setStreamingEnabled(true);
        state.setMarkdown("```cpp\nnew\nlast\n"); state.flushMarkdown();
        QTRY_COMPARE(publications.size(), 1);
        QCOMPARE(publications.takeLast()[0].toBool(), true);
        state.setMarkdown("");
        QTRY_COMPARE(publications.size(), 1);
        QCOMPARE(publications.takeLast()[0].toBool(), false);
    }
    void streamingBatchingAndReentrancy()
    {
        ViewState state;
        QVERIFY(!state.streamingEnabled());
        state.setMarkdown("old");
        QTRY_VERIFY(published(state));
        state.setStreamingEnabled(true);
        QSignalSpy source(&state, &ViewState::markdownChanged);
        QSignalSpy publications(&state, &ViewState::searchChanged);
        QSignalSpy batches(&state, &ViewState::publicationStarting);
        state.appendMarkdown(" one"); state.appendMarkdown(" two");
        QCOMPARE(state.markdown(), "old one two");
        QCOMPARE(source.size(), 2); QCOMPARE(publications.size(), 0);
        QCOMPARE(projection(state), "old");
        QTRY_COMPARE(publications.size(), 1);
        QCOMPARE(batches.last().first().toBool(), true);
        state.appendMarkdown(" three"); state.flushMarkdown();
        QTRY_COMPARE(publications.size(), 2);
        QTest::qWait(35); QCOMPARE(publications.size(), 2);
        state.appendMarkdown(""); state.setMarkdown(state.markdown());
        QCOMPARE(source.size(), 3);
        state.appendMarkdown(" four"); state.setStreamingEnabled(false);
        QTRY_COMPARE(publications.size(), 3);
        state.setStreamingEnabled(true);
        state.appendMarkdown(" pending"); state.setMarkdown("replacement");
        QTRY_COMPARE(publications.size(), 4);
        QCOMPARE(batches.last().first().toBool(), false);
        QTest::qWait(35); QCOMPARE(publications.size(), 4);
        state.appendMarkdown(" **bold**"); state.setGfmEnabled(true);
        QTRY_COMPARE(publications.size(), 5);
        QTest::qWait(35); QCOMPARE(publications.size(), 5);
        connect(&state, &ViewState::markdownChanged, &state, [&] {
            if (state.markdown() == "replacement **bold**!") state.appendMarkdown("nested");
        });
        state.appendMarkdown("!"); state.flushMarkdown();
        QCOMPARE(state.markdown(), "replacement **bold**!nested");
        auto *doomed = new ViewState;
        doomed->setStreamingEnabled(true);
        connect(doomed, &ViewState::markdownChanged, doomed, [doomed] { delete doomed; });
        doomed->appendMarkdown("destroy during notification");
        auto *publishing = new ViewState;
        publishing->setStreamingEnabled(true);
        publishing->appendMarkdown("destroy during publication");
        connect(publishing, &ViewState::searchChanged, publishing, [publishing] { delete publishing; });
        QPointer<ViewState> lifetime(publishing);
        publishing->flushMarkdown();
        QTRY_VERIFY(!lifetime);
        QTRY_VERIFY(published(state));
        bool nested = false;
        connect(&state, &ViewState::searchChanged, &state, [&] {
            if (!nested) { nested = true; state.setMarkdown("reentrant replacement"); }
        });
        state.appendMarkdown(" next"); state.flushMarkdown();
        QTRY_COMPARE(state.markdown(), "reentrant replacement");
        QTRY_VERIFY(published(state));
        QCOMPARE(projection(state), "reentrant replacement");
        connect(&state, &ViewState::markdownChanged, &state, [&] {
            if (state.markdown() == "nested replacement") state.appendMarkdown(" suffix");
        });
        const auto beforeReplacement = batches.size();
        state.setMarkdown("nested replacement");
        QTRY_COMPARE(batches.size(), beforeReplacement + 1);
        QVERIFY(!batches.last().first().toBool());
        QCOMPARE(projection(state), "nested replacement suffix");
        const auto afterReplacement = publications.size();
        QTest::qWait(35); QCOMPARE(publications.size(), afterReplacement);
    }
    void streamingStaticEquivalence()
    {
        auto comparePublished = [&](ViewState &streamed, ViewState &fresh) {
            for (auto state : {&streamed, &fresh}) {
                QSignalSpy progress(state->document(), &MarkdownDocument::publicationChanged);
                while (!published(*state)) QVERIFY(progress.wait());
            }
            auto a = streamed.document()->snapshot();
            auto b = fresh.document()->snapshot();
            QCOMPARE(a->presentation.text, b->presentation.text);
            QCOMPARE(a->presentation.blocks, b->presentation.blocks);
        };
        const QStringList fixtures = {
            "one *emphasis* and [link](https://example.org)\r\n\r\nlast",
            "# head\n\n```cpp\nint x;\n```\n\nlast",
            "- one\n  - nested\n- two\n\nquote\n=====\n",
            "a | b\n--|--\nx | y\n\n[ref][later]\n\n[later]: https://example.org\n",
            "$$\nx^2\n$$\n\ninline $x$ and note[^a]\n\n[^a]: definition\n",
            QString::fromUtf8("emoji 😀 split\n\n> quote\n\nlast")
        };
        for (const auto &fixture : fixtures) {
            ViewState streamed, fresh;
            streamed.setGfmEnabled(true); fresh.setGfmEnabled(true);
            streamed.setMathEnabled(true); fresh.setMathEnabled(true);
            streamed.setInlineMathEnabled(true); fresh.setInlineMathEnabled(true);
            streamed.setFootnotesEnabled(true); fresh.setFootnotesEnabled(true);
            streamed.setStreamingEnabled(true);
            for (const auto character : fixture) {
                streamed.appendMarkdown(QString(character)); streamed.flushMarkdown();
                fresh.setMarkdown(streamed.markdown());
                comparePublished(streamed, fresh);
                QCOMPARE(streamed.headings(), fresh.headings());
                streamed.setSelectionEnabled(true); fresh.setSelectionEnabled(true);
                streamed.selectAll(); fresh.selectAll(); QCOMPARE(streamed.selectedText(), fresh.selectedText());
                streamed.clearSelection(); fresh.clearSelection();
            }
        }
        QFile file(QStringLiteral(QMARKDOWN_COMMONMARK_FIXTURE)); QVERIFY(file.open(QIODevice::ReadOnly));
        auto examples = QJsonDocument::fromJson(file.readAll()).array();
        QCOMPARE(examples.size(), 652);
        for (const auto name : {"task-lists", "tables", "strikethrough", "extended-autolinks", "tag-filter"}) {
            QFile extension(QFileInfo(file.fileName()).absolutePath() + "/../gfm/" + name + ".json");
            QVERIFY(extension.open(QIODevice::ReadOnly));
            for (const auto &entry : QJsonDocument::fromJson(extension.readAll()).array()) {
                auto example = entry.toObject(); example["streamingGfm"] = true; examples.append(example);
            }
        }
        for (const auto &value : examples) {
            const auto markdown = value.toObject()["markdown"].toString();
            for (const bool mixed : {false, true}) {
                ViewState streamed, fresh; streamed.setStreamingEnabled(true);
                streamed.setGfmEnabled(value.toObject()["streamingGfm"].toBool());
                fresh.setGfmEnabled(value.toObject()["streamingGfm"].toBool());
                for (int offset = 0; offset < markdown.size();) {
                    const int length = mixed ? 1 + (offset * 7 % 13) : 1;
                    streamed.appendMarkdown(markdown.mid(offset, length));
                    offset += length;
                    streamed.flushMarkdown();
                }
                fresh.setMarkdown(markdown); comparePublished(streamed, fresh);
            }
        }
    }
    void streamingRetainsModelsAndReading()
    {
        ViewState state; state.setSelectionEnabled(true);
        state.setMarkdown("- retained\n  - child\n\n```cpp\ncode\n```\n\nneedle needle\n\n");
        QTRY_VERIFY(published(state));
        QSignalSpy batches(&state, &ViewState::publicationStarting);
        const auto initial = state.document() ? state.document()->snapshot() : nullptr;
        state.setSearchActive(true); state.setSearchQuery("needle"); state.searchNext();
        QCOMPARE(state.currentSearchResult(), 1);
        state.selectAll(); const auto selected = state.selectedText();
        QSignalSpy navigation(&state, &ViewState::navigationRequested);
        state.setStreamingEnabled(true); state.appendMarkdown("new tail"); state.flushMarkdown();
        QTRY_VERIFY(published(state));
        QVERIFY(batches.last().first().toBool());
        if (initial) {
            const auto retained = state.document()->snapshot();
            QCOMPARE(retained->blocks.first().identity, initial->blocks.first().identity);
            QCOMPARE(retained->blocks.first().children.first().identity, initial->blocks.first().children.first().identity);
        }
        QCOMPARE(state.selectedText(), selected); QCOMPARE(state.currentSearchResult(), 1);
        QTest::qWait(35); QCOMPARE(navigation.size(), 0);
        state.setMarkdown("[label][ref]\n\n"); QTRY_VERIFY(published(state)); state.selectAll();
        state.appendMarkdown("[ref]: https://example.org\n"); state.flushMarkdown();
        QTRY_VERIFY(published(state));
        QVERIFY(state.selectedText().isEmpty());
        state.setMarkdown("retained words"); QTRY_VERIFY(published(state)); state.selectAll();
        state.appendMarkdown(" and more"); state.flushMarkdown();
        QTRY_VERIFY(published(state));
        QCOMPARE(state.selectedText(), "retained words");
        state.setMarkdown("unfinished *bold"); QTRY_VERIFY(published(state)); state.selectAll();
        state.appendMarkdown("*"); state.flushMarkdown();
        QTRY_VERIFY(published(state));
        QVERIFY(state.selectedText().isEmpty());
        state.setMarkdown("[label][later]\n\n"); QTRY_VERIFY(published(state)); state.selectAll();
        state.appendMarkdown("[later]: destination\n");
        state.setBaseUrl(QUrl("https://example.invalid/"));
        QTRY_VERIFY(published(state));
        QVERIFY(state.selectedText().isEmpty());
        QCOMPARE(projection(state), "label");
        QVERIFY(batches.last().first().toBool());
    }
    void replacementTaskGeometry_data()
    {
        QTest::addColumn<bool>("loose");
        QTest::newRow("tight") << false;
        QTest::newRow("loose") << true;
    }
    void replacementTaskGeometry()
    {
        QFETCH(bool, loose);
        QTest::failOnWarning();
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData(R"(
import QtQuick
import QMarkdown
MarkdownView {
    id: fixture
    property real artworkWidth: 45
    property real artworkHeight: 60
    width: 220; taskListsEnabled: true; selectionEnabled: true
    taskIndicator: Component { Item {
        required property bool checked; required property MarkdownStyle markdownStyle
        implicitWidth: fixture.artworkWidth; implicitHeight: fixture.artworkHeight
    } }
    markdown: "- [x] First [link](/target) wrapped label here\n- [ ]\n- ordinary\n- [x] Parent\n  - [ ] Nested\n\n1. [x] Ordered\n2. ordinary"
}
)", {});
        std::unique_ptr<QQuickItem> view(qobject_cast<QQuickItem *>(component.create()));
        QVERIFY2(view, qPrintable(component.errorString()));
        if (loose) view->setProperty("markdown", view->property("markdown").toString().replace("\n-", "\n\n-").replace("\n2.", "\n\n2."));
        QQuickWindow window; view->setParentItem(window.contentItem()); window.resize(240, 700); window.show();
        QVERIFY(QTest::qWaitForWindowExposed(&window));
        {
            auto surface = surfaceFor(view.get());
            QTRY_VERIFY(settled(view.get()));
            auto geometry = [&] { return indicators(view.get()); };
            QTRY_COMPARE(geometry().size(), 5);
            const auto source = view->property("markdown");
            QVERIFY(QMetaObject::invokeMethod(view.get(), "selectAll"));
            const auto selected = view->property("selectedText");
            const auto start = view->property("selectionStart"), end = view->property("selectionEnd");
            const auto original = geometry();
            for (bool replace : {true, false, true}) {
                view->setProperty("taskIndicatorsReplaceBullets", replace);
                QTRY_COMPARE(geometry().value(0).left() < original.first().left(), replace);
                QTRY_VERIFY(settled(view.get()));
                QCOMPARE(view->property("markdown"), source);
                QCOMPARE(view->property("selectedText"), selected);
                QCOMPARE(view->property("selectionStart"), start);
                QCOMPARE(view->property("selectionEnd"), end);
                const auto boxes = geometry();
                QCOMPARE(boxes.size(), 5);
                QCOMPARE(boxes.last().x(), original.last().x());
                for (int i = 0; i < boxes.size(); ++i) {
                    QCOMPARE(boxes[i].size(), QSizeF(45, 60));
                    if (i) QVERIFY(boxes[i].top() >= boxes[i - 1].bottom() + 2);
                }
                const auto tasks = checkboxes(view.get());
                QCOMPARE(tasks.size(), 5);
                for (auto task : tasks) {
                    QVERIFY(task->state().readOnly);
                    QVERIFY(!task->actionInterface());
                }
            }
            view->setProperty("artworkWidth", 73);
            view->setProperty("artworkHeight", 85);
            QTRY_COMPARE(geometry().value(0).size(), QSizeF(73, 85));
            const auto resized = geometry();
            for (int i = 1; i < resized.size(); ++i)
                QVERIFY(resized[i].top() >= resized[i - 1].bottom() + 2);
            view->setProperty("artworkWidth", 45);
            view->setProperty("artworkHeight", 60);
            auto state = view->findChild<ViewState *>();
            QSignalSpy navigation(view.get(), SIGNAL(navigationRequested(QRectF)));
            QSignalSpy links(view.get(), SIGNAL(linkActivated(QString)));
            view->setProperty("selectionEnabled", false);
            view->setProperty("searchActive", true);
            view->setProperty("searchQuery", "link");
            QTRY_COMPARE(view->property("searchResultCount").toInt(), 1);
            for (bool replace : {false, true}) {
                view->setProperty("taskIndicatorsReplaceBullets", replace);
                QTRY_COMPARE(geometry().value(0).left() < original.first().left(), replace);
                QTRY_VERIFY(settled(view.get()));
                const auto rect = surface->snapshot()->fragments.value(0).value(0);
                QVERIFY(!rect.isEmpty());
                navigation.clear();
                QVERIFY(state->searchNext());
                QTRY_VERIFY(!navigation.isEmpty());
                QVERIFY(navigation.last()[0].toRectF().intersects(rect));
                QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, rect.center().toPoint());
                QCOMPARE(links.size(), replace ? 2 : 1);
                QCOMPARE(links.last()[0].toString(), "/target");
            }
            auto font = state->style()->bodyFont();
            font.setPointSizeF(24);
            state->style()->setBodyFont(font);
            view->setWidth(15);
            QTRY_VERIFY(geometry().value(0).width() <= 14);
            view->setWidth(320);
            QTRY_COMPARE(geometry().value(0).width(), 45.);
        }
    }
    void gfmSwitchCombinations()
    {
        const char *properties[]{"taskListsEnabled", "strikethroughEnabled", "extendedAutolinksEnabled", "tablesEnabled", "tagFilterEnabled", "gfmEnabled"};
        const QString source = "- [x] task\n\n~~strike~~ www.a.b\n\n| head |\n| - |\nbody\n\ntext <script>";
        for (int mask = 0; mask < 64; ++mask) {
            ViewState state;
            for (const char *property : properties) QVERIFY(!state.property(property).toBool());
            for (int bit=0; bit<6; ++bit) QVERIFY(state.setProperty(properties[bit], bool(mask & (1 << bit))));
            state.setMarkdown(source);
            QTRY_VERIFY(published(state));
            const bool aggregate = mask & 32;
            auto hasTable = [&] {
                                    return state.document()->snapshot()->presentation.blocks.value(2).kind
                        == QMarkdownPrivate::PresentationKind::Table;
            };
            {
                const auto snapshot = state.document()->snapshot();
                const auto &blocks = snapshot->presentation.blocks;
                QVERIFY(blocks.size() >= 3);
                QVERIFY(!blocks[0].children.isEmpty());
                QCOMPARE(int(blocks[0].children.first().taskState), (aggregate || (mask & 1)) ? 2 : 0);
                QCOMPARE(!blocks[1].ranges.isEmpty(), aggregate || bool(mask & 2));
                QCOMPARE(!blocks[1].links.isEmpty(), aggregate || bool(mask & 4));
            }
            QCOMPARE(hasTable(), aggregate || bool(mask & 8));
            // Property names and signals are checked independently of parser flags.
            QSignalSpy markdownChanges(&state,&ViewState::markdownChanged);
            QSignalSpy tasks(&state,&ViewState::taskListsEnabledChanged), strike(&state,&ViewState::strikethroughEnabledChanged);
            QSignalSpy autolinks(&state,&ViewState::extendedAutolinksEnabledChanged), tables(&state,&ViewState::tablesEnabledChanged);
            QSignalSpy tags(&state,&ViewState::tagFilterEnabledChanged), gfm(&state,&ViewState::gfmEnabledChanged);
            QSignalSpy publications(&state, &ViewState::publicationStarting);
            for (int bit=0; bit<6; ++bit) state.setProperty(properties[bit], bool(mask & (1 << bit)));
            QCOMPARE(publications.size(),0); QCOMPARE(gfm.size(),0);
            state.setGfmEnabled(!aggregate); QCOMPARE(gfm.size(),1); QTRY_COMPARE(publications.size(),1);
            for(int bit=0;bit<5;++bit) QCOMPARE(state.property(properties[bit]).toBool(),bool(mask & (1 << bit)));
            state.setGfmEnabled(aggregate); QCOMPARE(gfm.size(),2); QTRY_COMPARE(publications.size(),2);
            QCOMPARE(hasTable(), aggregate || bool(mask & 8));
            QCOMPARE(tasks.size()+strike.size()+autolinks.size()+tables.size()+tags.size(),0);
            QCOMPARE(state.markdown(),source); QCOMPARE(markdownChanges.size(),0);
            // Changing a masked individual property still follows the rebuild contract.
            state.setGfmEnabled(true); QTRY_VERIFY(published(state)); publications.clear(); gfm.clear();
            state.setTablesEnabled(!(mask & 8)); QCOMPARE(tables.size(),1); QTRY_COMPARE(publications.size(),1); QCOMPARE(gfm.size(),0);
            state.setTagFilterEnabled(!(mask & 16)); QCOMPARE(tags.size(),1); QTRY_COMPARE(publications.size(),2);
            state.setMarkdown("replacement"); QCOMPARE(markdownChanges.size(),1); QTRY_VERIFY(published(state));
            QCOMPARE(state.document()->snapshot()->presentation.blocks.size(), 1);
            QCOMPARE(projection(state),"replacement");
        }
    }
    void playgroundReadingControls()
    {
#ifdef QMARKDOWN_VIEWER_SOURCE
        QQmlEngine engine; QQmlComponent component(&engine, QUrl::fromLocalFile(QStringLiteral(QMARKDOWN_VIEWER_SOURCE)));
        QVERIFY2(component.isReady(), qPrintable(component.errorString())); std::unique_ptr<QObject> object(component.create());
        auto *window = qobject_cast<QQuickWindow *>(object.get()); QVERIFY(window); window->show();
        QVERIFY(QTest::qWaitForWindowExposed(window)); window->requestActivate(); QTRY_VERIFY(window->isActive());
        auto *preview = window->findChild<QQuickItem *>("preview"); QVERIFY(preview);
        auto *query = window->findChild<QQuickItem *>("findQuery"); QVERIFY(query);
        auto *scroll = window->findChild<QQuickItem *>("previewScroll"); QVERIFY(scroll);
        auto *editor = window->findChild<QQuickItem *>("editor"); QVERIFY(editor);
        auto *outline = window->findChild<QQuickItem *>("outlineToggle"); QVERIFY(outline);
        editor->setProperty("text", "# Top\n\n" + QString("long paragraph needle ").repeated(120) + "\n\n## Bottom\n\nneedle");
        QTRY_VERIFY(content(preview) > scroll->height());
        editor->forceActiveFocus();
        QTest::keyClick(window, Qt::Key_F, Qt::ControlModifier);
        QTRY_VERIFY(preview->property("searchActive").toBool()); QTRY_VERIFY(query->hasActiveFocus());
        query->setProperty("text", "needle");
        QTRY_COMPARE(preview->property("searchResultCount").toInt(), 121);
        QTest::keyClick(window, Qt::Key_Return); QCOMPARE(preview->property("currentSearchResult").toInt(), 1);
        QTest::keyClick(window, Qt::Key_Return, Qt::ShiftModifier); QCOMPARE(preview->property("currentSearchResult").toInt(), 0);
        outline->setProperty("checked", true); QTRY_VERIFY(outline->property("checked").toBool());
        QVERIFY(QMetaObject::invokeMethod(preview, "linkActivated", Q_ARG(QString, "#bottom")));
        QTRY_VERIFY(scroll->property("contentY").toDouble() > 0);
        QVERIFY(scroll->property("contentY").toDouble() <= qMax(0.0, scroll->property("contentHeight").toDouble() - scroll->height()));
        auto *destination = window->findChild<QObject *>("lastDestination"); QVERIFY(destination);
        QCOMPARE(destination->property("text").toString(), "Local heading: #bottom");
        QVERIFY(QMetaObject::invokeMethod(preview, "linkActivated", Q_ARG(QString, "https://example.invalid")));
        QCOMPARE(destination->property("text").toString(), "Last activated: https://example.invalid");
        QTest::keyClick(window, Qt::Key_Escape); QTRY_VERIFY(!preview->property("searchActive").toBool());
        outline->setProperty("checked", false);
#endif
    }
    void playgroundRendererControls()
    {
#ifdef QMARKDOWN_VIEWER_SOURCE
        QQmlEngine engine; QQmlComponent component(&engine, QUrl::fromLocalFile(QStringLiteral(QMARKDOWN_VIEWER_SOURCE)));
        QVERIFY2(component.isReady(), qPrintable(component.errorString())); std::unique_ptr<QObject> object(component.create());
        auto *window = qobject_cast<QQuickWindow *>(object.get()); QVERIFY(window); window->show();
        auto *preview = window->findChild<QQuickItem *>("preview"); QVERIFY(preview);
        auto *renderers = window->findChild<QQuickItem *>("rendererToggle"); QVERIFY(renderers);
        auto *selection = window->findChild<QQuickItem *>("selectionToggle"); QVERIFY(selection);
        window->setProperty("sampleKey", "renderers");
        renderers->setProperty("checked", true);
        QTRY_VERIFY(content(preview) > 0); QVERIFY(named(preview, "nativeFencePreview").isEmpty());
        selection->setProperty("checked", false);
        QTRY_COMPARE(named(preview, "nativeFencePreview").size(), 2);
        QTRY_COMPARE(named(preview, "codeViewport").size(), 3);
        selection->setProperty("checked", true);
        QTRY_VERIFY(named(preview, "nativeFencePreview").isEmpty());
        selection->setProperty("checked", false); QTRY_COMPARE(named(preview, "nativeFencePreview").size(), 2);
        renderers->setProperty("checked", false); QTRY_VERIFY(named(preview, "nativeFencePreview").isEmpty());
#endif
    }
    void playgroundSelectionShortcuts_data()
    {
        QTest::addColumn<bool>("touchpad");
        QTest::newRow("mouse") << false;
        QTest::newRow("wayland-touchpad-mouse") << true;
    }
    void playgroundSelectionShortcuts()
    {
#ifdef QMARKDOWN_VIEWER_SOURCE
        QFETCH(bool, touchpad);
        QPointingDevice device("playground pointer", 101,
            touchpad ? QInputDevice::DeviceType::TouchPad : QInputDevice::DeviceType::Mouse,
            touchpad ? QPointingDevice::PointerType::Finger : QPointingDevice::PointerType::Generic,
            QInputDevice::Capability::Position, 1, 3);
        QQmlEngine engine; QQmlComponent component(&engine, QUrl::fromLocalFile(QStringLiteral(QMARKDOWN_VIEWER_SOURCE)));
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *window = qobject_cast<QQuickWindow *>(object.get()); QVERIFY(window);
        auto *preview = window->findChild<QQuickItem *>("preview"); QVERIFY(preview);
        auto *editor = window->findChild<QQuickItem *>("editor"); QVERIFY(editor);
        editor->setProperty("text", "one two three\n\nfour five");
        window->show(); QVERIFY(QTest::qWaitForWindowExposed(window));
        window->requestActivate(); QVERIFY(QTest::qWaitForWindowActive(window));
        QTRY_VERIFY(settled(preview));
        QTRY_COMPARE(blocksFor(preview).size(), 2);
        QTRY_VERIFY(!cursorPoint(preview, 0, 2).isNull());
        Qt::MouseButtons buttons;
        ulong timestamp = 1000;
        auto mouse = [&](QEvent::Type type, QPoint point, Qt::KeyboardModifiers modifiers = Qt::NoModifier) {
            const auto button = type == QEvent::MouseMove ? Qt::NoButton : Qt::LeftButton;
            if (type == QEvent::MouseButtonPress) buttons = Qt::LeftButton;
            if (type == QEvent::MouseButtonRelease) buttons = Qt::NoButton;
            QMouseEvent event(type, point, point, window->mapToGlobal(point), button, buttons, modifiers, &device);
            event.setTimestamp(timestamp += 20);
            timestamp += 16;
            event.setTimestamp(timestamp);
            QCoreApplication::sendEvent(window, &event);
        };
        auto click = [&](QPoint point, Qt::KeyboardModifiers modifiers = Qt::NoModifier) {
            mouse(QEvent::MouseButtonPress, point, modifiers);
            mouse(QEvent::MouseButtonRelease, point, modifiers);
        };
        const auto start = cursorPoint(preview, 0, 4), end = cursorPoint(preview, 1, 4);
        editor->forceActiveFocus(); QVERIFY(editor->hasActiveFocus());
        mouse(QEvent::MouseButtonPress, start);
        QTRY_VERIFY(preview->hasActiveFocus());
        mouse(QEvent::MouseMove, end);
        mouse(QEvent::MouseButtonRelease, end);
        QCOMPARE(preview->property("selectedText").toString(), "two three\n\nfour");
        QSignalSpy copies(preview, SIGNAL(copyRequested(QString)));
        QTest::keyClick(window, Qt::Key_C, Qt::ControlModifier);
        QCOMPARE(copies.size(), 1);
        QCOMPARE(QGuiApplication::clipboard()->text(), "two three\n\nfour");
        QTest::keyClick(window, Qt::Key_A, Qt::ControlModifier);
        QCOMPARE(preview->property("selectedText").toString(), "one two three\n\nfour five");
        QTest::keyClick(window, Qt::Key_Escape);
        QVERIFY(preview->property("selectedText").toString().isEmpty());
        // Blank space below the final block is still part of the preview pane.
        QTest::keyClick(window, Qt::Key_A, Qt::ControlModifier);
        auto *scroll = window->findChild<QQuickItem *>("previewScroll"); QVERIFY(scroll);
        const auto blank = scroll->mapToScene(QPointF(40, scroll->height() - 20)).toPoint();
        QVERIFY(blank.y() > cursorPoint(preview, 1, 4).y());
        click(blank);
        QVERIFY(preview->property("selectedText").toString().isEmpty());
        QCOMPARE(preview->property("selectionStart").toInt(), 24);
        // A reverse drag retains the same ordered document range.
        mouse(QEvent::MouseButtonPress, end);
        mouse(QEvent::MouseMove, start);
        mouse(QEvent::MouseButtonRelease, start);
        QCOMPARE(preview->property("selectedText").toString(), "two three\n\nfour");
        click(cursorPoint(preview, 0, 0));
        QVERIFY(preview->property("selectedText").toString().isEmpty());
        click(end, Qt::ShiftModifier);
        QCOMPARE(preview->property("selectedText").toString(), "one two three\n\nfour");
        // Copy remains available after transferring focus to a host control.
        auto *copy = window->findChild<QQuickItem *>("selectionCopyButton"); QVERIFY(copy);
        copy->forceActiveFocus(); QVERIFY(copy->hasActiveFocus());
        const auto selected = preview->property("selectedText").toString();
        click(copy->mapToScene(QPointF(copy->width() / 2, copy->height() / 2)).toPoint());
        QCOMPARE(copies.size(), 2); QCOMPARE(copies.last()[0].toString(), selected);
        QCOMPARE(QGuiApplication::clipboard()->text(), selected);
        QCOMPARE(preview->property("selectedText").toString(), selected);
        // Editor shortcuts must stay with the editor.
        editor->forceActiveFocus();
        QTest::keyClick(window, Qt::Key_A, Qt::ControlModifier);
        QCOMPARE(editor->property("selectedText").toString(), editor->property("text").toString());
        QTest::keyClick(window, Qt::Key_C, Qt::ControlModifier);
        QCOMPARE(copies.size(), 2);
        QCOMPARE(QGuiApplication::clipboard()->text(), editor->property("text").toString());
        // Returning by mouse reacquires preview focus, including repeated clicks.
        click(start); QTRY_VERIFY(preview->hasActiveFocus());
        click(start); QCOMPARE(preview->property("selectedText").toString(), "two");
        QTest::keyClick(window, Qt::Key_C, Qt::ControlModifier);
        QCOMPARE(copies.size(), 3); QCOMPARE(copies.last()[0].toString(), "two");
        QCOMPARE(QGuiApplication::clipboard()->text(), "two");
        click(start); QCOMPARE(preview->property("selectedText").toString(), "one two three");
        // Reset click history through Escape, then drag whole words and paragraphs.
        QTest::keyClick(window, Qt::Key_Escape);
        click(start); mouse(QEvent::MouseButtonPress, start);
        QCOMPARE(preview->property("selectedText").toString(), "two");
        mouse(QEvent::MouseMove, cursorPoint(preview, 0, 11));
        QCOMPARE(preview->property("selectedText").toString(), "two three");
        mouse(QEvent::MouseMove, cursorPoint(preview, 0, 1));
        QCOMPARE(preview->property("selectedText").toString(), "one two");
        mouse(QEvent::MouseButtonRelease, cursorPoint(preview, 0, 1));
        QTest::keyClick(window, Qt::Key_Escape);
        click(start); click(start); mouse(QEvent::MouseButtonPress, start);
        QCOMPARE(preview->property("selectedText").toString(), "one two three");
        mouse(QEvent::MouseMove, end);
        QCOMPARE(preview->property("selectedText").toString(), "one two three\n\nfour five");
        mouse(QEvent::MouseButtonRelease, end);
#else
        QSKIP("Playground is not built in this configuration");
#endif
    }
    void playgroundSelectionExclusionsAndScrolling()
    {
#ifdef QMARKDOWN_VIEWER_SOURCE
        QPointingDevice device("Wayland pointer", 102, QInputDevice::DeviceType::TouchPad,
            QPointingDevice::PointerType::Finger, QInputDevice::Capability::Position, 1, 3);
        QQmlEngine engine; QQmlComponent component(&engine, QUrl::fromLocalFile(QStringLiteral(QMARKDOWN_VIEWER_SOURCE)));
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *window = qobject_cast<QQuickWindow *>(object.get()); QVERIFY(window);
        auto *preview = window->findChild<QQuickItem *>("preview"); QVERIFY(preview);
        auto *editor = window->findChild<QQuickItem *>("editor"); QVERIFY(editor);
        auto *scroll = window->findChild<QQuickItem *>("previewScroll"); QVERIFY(scroll);
        editor->setProperty("text", "[label](host:link) text\n\n```\ncode text\n```");
        window->show(); QVERIFY(QTest::qWaitForWindowExposed(window));
        window->requestActivate(); QVERIFY(QTest::qWaitForWindowActive(window));
        QTRY_VERIFY(settled(preview));
        QTRY_COMPARE(blocksFor(preview).size(), 2);
        QTRY_VERIFY(!cursorPoint(preview, 0, 2).isNull());
        ulong timestamp = 2000;
        auto mouse = [&](QEvent::Type type, QPoint point) {
            QMouseEvent event(type, point, point, window->mapToGlobal(point),
                type == QEvent::MouseMove ? Qt::NoButton : Qt::LeftButton,
                type == QEvent::MouseButtonRelease ? Qt::NoButton : Qt::LeftButton,
                Qt::NoModifier, &device);
            event.setTimestamp(timestamp += 20);
            QCoreApplication::sendEvent(window, &event);
        };
        auto click = [&](QPoint point) {
            mouse(QEvent::MouseButtonPress, point); mouse(QEvent::MouseButtonRelease, point);
        };
        const auto linkPoint = cursorPoint(preview, 0, 2);
        QSignalSpy links(preview, SIGNAL(linkActivated(QString)));
        click(linkPoint); QCOMPARE(links.size(), 0);
        QTRY_COMPARE(links.size(), 1); QCOMPARE(links[0][0].toString(), "host:link");
        QVERIFY(QMetaObject::invokeMethod(preview, "clearSelection")); links.clear();
        click(linkPoint); click(linkPoint);
        QCOMPARE(preview->property("selectedText").toString(), "label");
        QTest::qWait(QGuiApplication::styleHints()->mouseDoubleClickInterval() + 30);
        QCOMPARE(links.size(), 0);
        QVERIFY(QMetaObject::invokeMethod(preview, "clearSelection"));
        mouse(QEvent::MouseButtonPress, linkPoint);
        const auto end = cursorPoint(preview, 0, 10);
        mouse(QEvent::MouseMove, end); mouse(QEvent::MouseButtonRelease, end);
        const auto selected = preview->property("selectedText").toString(); QVERIFY(!selected.isEmpty());
        QTest::qWait(QGuiApplication::styleHints()->mouseDoubleClickInterval() + 30);
        QCOMPARE(links.size(), 0);
        auto actions = named(preview, "copyButton"); QCOMPARE(actions.size(), 1);
        QSignalSpy codeCopies(preview, SIGNAL(codeBlockCopyRequested(QString)));
        click(actions[0]->mapToScene(QPointF(actions[0]->width() / 2, actions[0]->height() / 2)).toPoint());
        QCOMPARE(codeCopies.size(), 1); QCOMPARE(codeCopies[0][0].toString(), "code text\n");
        QCOMPARE(QGuiApplication::clipboard()->text(), "code text\n");
        QCOMPARE(preview->property("selectedText").toString(), selected);
        QVERIFY(!preview->hasActiveFocus());
        QTRY_VERIFY(settled(preview));
        const auto resume = cursorPoint(preview, 0, 8);
        QVERIFY(!resume.isNull());
        click(resume); QTRY_VERIFY(preview->hasActiveFocus());
        QTest::keyClick(window, Qt::Key_A, Qt::ControlModifier);
        QVERIFY(!preview->property("selectedText").toString().isEmpty());
        // A stationary pointer at the host edge scrolls; Escape cancels it while held.
        editor->setProperty("text", QString("paragraph words\n\n").repeated(150));
        QTRY_COMPARE(blocksFor(preview).size(), 150);
        QTRY_VERIFY(content(preview) > scroll->height());
        QTRY_VERIFY(!cursorPoint(preview, 0, 2).isNull());
        mouse(QEvent::MouseButtonPress, cursorPoint(preview, 0, 2));
        const auto edge = scroll->mapToScene(QPointF(40, scroll->height() - 2)).toPoint();
        QSignalSpy requests(preview, SIGNAL(selectionScrollRequested(double)));
        mouse(QEvent::MouseMove, edge);
        QTRY_VERIFY(scroll->property("contentY").toDouble() > 0);
        QVERIFY(requests.size() > 0);
        QTest::keyClick(window, Qt::Key_Escape);
        QVERIFY(preview->property("selectedText").toString().isEmpty());
        const auto stopped = scroll->property("contentY").toDouble();
        requests.clear(); QTest::qWait(100);
        QCOMPARE(requests.size(), 0); QCOMPARE(scroll->property("contentY").toDouble(), stopped);
        mouse(QEvent::MouseButtonRelease, edge);
#else
        QSKIP("Playground is not built in this configuration");
#endif
    }
    void playgroundGfmControls()
    {
#ifdef QMARKDOWN_VIEWER_SOURCE
        QQmlEngine engine; QQmlComponent component(&engine,QUrl::fromLocalFile(QStringLiteral(QMARKDOWN_VIEWER_SOURCE)));
        QVERIFY2(component.isReady(),qPrintable(component.errorString())); std::unique_ptr<QObject> object(component.create());
        auto *window=qobject_cast<QQuickWindow *>(object.get()); QVERIFY(window);
        auto *preview=window->findChild<QQuickItem *>("preview"); QVERIFY(preview);
        auto *tables=window->findChild<QQuickItem *>("tablesToggle"); auto *tags=window->findChild<QQuickItem *>("tagFilterToggle");
        auto *gfm=window->findChild<QQuickItem *>("gfmToggle"); QVERIFY(tables); QVERIFY(tags); QVERIFY(gfm);
        window->findChild<QObject *>("gfmToggle")->setProperty("checked", false);
        window->setProperty("sampleKey", "tables"); QTRY_VERIFY(content(preview)>0); const auto source=preview->property("markdown");
        auto tablesVisible = [&]() -> int {
            if (!settled(preview)) return -1;
            int count = 0;
            for (const auto &block : descendants(preview))
                count += block.kind == QMarkdownPrivate::PresentationKind::Table;
            return count;
        };
        QTRY_COMPARE(tablesVisible(), 0); gfm->setProperty("checked",true);
        QTRY_COMPARE(tablesVisible(),2); QVERIFY(!tables->property("checked").toBool());
        tables->setProperty("checked",true); tags->setProperty("checked",true); gfm->setProperty("checked",false);
        QTRY_COMPARE(tablesVisible(),2); QVERIFY(preview->property("tagFilterEnabled").toBool());
        tables->setProperty("checked",false); QTRY_COMPARE(tablesVisible(), 0);
        QCOMPARE(preview->property("markdown"),source);
#else
        QSKIP("Playground is not built in this configuration");
#endif
    }
    void nativeTables()
    {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.6\nMarkdownView { width: 240; gfmEnabled: true }",{});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create()); auto *view=qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        auto *state=view->findChild<ViewState *>(); QVERIFY(state);
        state->setMarkdown("| left | center | right |\n| :- | :-: | -: |\n| wrapping words wrapping words | [**link**](host:table) | ~~strike~~ |\n\n> | quote |\n> | - |\n> | `code` |\n\n- | list |\n  | - |\n  | body |");
        QQuickWindow window; view->setParentItem(window.contentItem()); window.resize(360,640); window.show();
        {
            auto surface = surfaceFor(view);
            QTRY_VERIFY(settled(view));
            const auto frame = surface->snapshot();
            auto cells = [&] {
                QList<QMarkdownPrivate::BlockGeometry> result;
                for (const auto &block : surface->snapshot()->blocks)
                    if (block.kind == QMarkdownPrivate::PresentationKind::TableCell) result.append(block);
                return result;
            };
            const auto rows = cells();
            QCOMPARE(rows.size(), 10);
            for (int i = 0; i < 3; ++i) {
                QCOMPARE(rows[i].rect.width(), 80.);
                QCOMPARE(rows[i].rect.x(), i * 80.);
                QCOMPARE(rows[i + 3].rect.height(), rows[3].rect.height());
            }
            QVERIFY(rows[3].rect.height() > rows[0].rect.height());
            const auto table = blocksFor(view).value(0);
            QCOMPARE(table.children.value(0).children.value(1).tableAlignment, 2);
            QCOMPARE(table.children.value(0).children.value(2).tableAlignment, 3);
            QVERIFY(table.children.value(1).children.value(1).ranges.value(0).flags & QMarkdownPrivate::Strong);
            const auto rect = frame->fragments.value(0).value(0);
            QVERIFY(!rect.isEmpty());
            QVERIFY(qAbs(rect.center().x() - rows[4].rect.center().x()) < 1);
            QSignalSpy activated(view, SIGNAL(linkActivated(QString)));
            QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, rect.center().toPoint());
            QCOMPARE(activated.size(), 1);
            QCOMPARE(activated.first().first().toString(), "host:table");
            auto style = state->style()->table();
            style->setHeaderForeground(Qt::red);
            style->setHeaderBackground(Qt::yellow);
            style->setBodyBackground(Qt::cyan);
            style->setBorderColor(Qt::blue);
            style->setBorderWidth(1);
            style->setHorizontalPadding(8);
            for (auto color : {Qt::red, Qt::yellow, Qt::cyan, Qt::blue})
                QTRY_VERIFY(!colorBounds(view, color).isEmpty());
            style->resetHeaderForeground();
            state->style()->setBodyColor(Qt::green);
            QTRY_VERIFY(!colorBounds(view, Qt::green).isEmpty());
            style->setHorizontalPadding(std::numeric_limits<qreal>::infinity());
            style->setVerticalPadding(std::numeric_limits<qreal>::quiet_NaN());
            style->setBorderWidth(-2);
            QTRY_COMPARE(cells().value(0).textOrigin, QPointF());
            style->resetHorizontalPadding();
            style->resetVerticalPadding();
            style->resetBorderWidth();
            view->setWidth(60);
            QTRY_COMPARE(cells().value(0).rect.width(), 20.);
            QVERIFY(cells().value(3).rect.height() > 0.);
            view->setWidth(1);
            QTRY_VERIFY(content(view) > 0);
            state->setTablesEnabled(true);
            state->setGfmEnabled(false);
            QTRY_VERIFY(settled(view));
            auto tables = [&] {
                int count = 0;
                for (const auto &block : descendants(view))
                    count += block.kind == QMarkdownPrivate::PresentationKind::Table;
                return count;
            };
            QCOMPARE(tables(), 3);
            state->setTablesEnabled(false);
            QTRY_VERIFY(settled(view));
            QCOMPARE(tables(), 0);
        }
    }
    void tableImagesAndCancellation_data()
    {
        QTest::addColumn<QString>("property");
        for (const auto &name : {"tablesEnabled","tagFilterEnabled","gfmEnabled"}) QTest::newRow(name) << QString(name);
    }
    void tableImagesAndCancellation()
    {
        QFETCH(QString,property);
        QTemporaryDir temp; QImage image(20,10,QImage::Format_RGB32); image.fill(Qt::green); QVERIFY(image.save(temp.filePath("image.png")));
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.6\nMarkdownView { width: 200; tablesEnabled: true }",{});
        QVERIFY2(component.isReady(),qPrintable(component.errorString())); std::unique_ptr<QObject> object(component.create());
        auto *view=qobject_cast<QQuickItem *>(object.get()); QVERIFY(view); auto *controller=view->findChild<ResourceController *>(); QVERIFY(controller);
        QQuickWindow window; view->setParentItem(window.contentItem()); window.resize(300,300); window.show();
        view->setProperty("baseUrl",QUrl::fromLocalFile(temp.filePath("document.md")));
        const QString source="| image |\n| - |\n| [![alt](image.png)](host:image) |";
        view->setProperty("markdown",source);
        QTRY_VERIFY(settled(view));
        QTRY_VERIFY(content(view) > 0);
        QVERIFY(colorBounds(view, Qt::green).isEmpty());
        {
            const auto snapshot = view->findChild<ViewState *>()->document()->snapshot();
            const auto table = snapshot->presentation.blocks.value(0);
            QCOMPARE(table.children.size(), 2);
            QCOMPARE(table.children.last().children.value(0).text, "alt");
        }
        auto *policy=view->property("resourcePolicy").value<MarkdownResourcePolicy *>(); QVERIFY(policy);
        policy->setAllowedFileRoots({QUrl::fromLocalFile(temp.path())});
        QTRY_VERIFY(!colorBounds(view, Qt::green).isEmpty());
        const auto bounds = colorBounds(view, Qt::green);
        QVERIFY(bounds.top() > 0 && bounds.bottom() <= content(view) + 1);
        QSignalSpy activated(view,SIGNAL(linkActivated(QString)));
        QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, bounds.center().toPoint());
        QCOMPARE(activated.size(),1); QCOMPARE(activated[0][0].toString(),"host:image");
        struct Gate { QSemaphore entered, release, completed; std::atomic<bool> timedOut{false}; };
        auto gate=std::make_shared<Gate>(); struct Release { std::shared_ptr<Gate> gate; ~Release(){ gate->release.release(2); } } cleanup{gate};
        controller->setDecoder([gate](QByteArray bytes){ gate->entered.release(); if(!gate->release.tryAcquire(1,5000))gate->timedOut=true; auto result=QMarkdownPrivate::decodeImage(std::move(bytes)); gate->completed.release(); return result; });
        // A retained append can reuse the decoded image. Replace the table to force a new request.
        view->setProperty("markdown", "new table\n\n" + source + "\n| again |"); QTRY_VERIFY_WITH_TIMEOUT(gate->entered.available(), 2000); gate->entered.acquire();
        const auto key=property.toUtf8(); view->setProperty(key.constData(),!view->property(key.constData()).toBool());
        QTRY_VERIFY_WITH_TIMEOUT(gate->entered.available(), 2000); gate->entered.acquire(); QSignalSpy published(controller,&ResourceController::changed);
        view->setProperty("markdown","replacement");
        QVERIFY(controller->idle());
        gate->release.release(2); QVERIFY(gate->completed.tryAcquire(2,2000));
        QTRY_VERIFY(settled(view));
        QTRY_VERIFY(colorBounds(view, Qt::green).isEmpty());
        QCOMPARE(published.size(),0); QVERIFY(!gate->timedOut);
    }
    void extendedAutolinksToggleAndRendering()
    {
        QQmlEngine engine; RequestFactory factory; engine.setNetworkAccessManagerFactory(&factory);
        QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.5\nMarkdownView { width: 150; taskListsEnabled: true; strikethroughEnabled: true }", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create()); auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        auto *state = view->findChild<ViewState *>(); QVERIFY(state);
        state->setMarkdown("# www.a.b\n\n~~**http://a.b/wrapping-path**~~ *foo@a.b*\n\n- [x] www.task.test\n  - xmpp:foo@a.b/res\n\n![www.inert.test](missing.png)");
        const auto source = state->markdown();
        QSignalSpy markdownChanges(view, SIGNAL(markdownChanged())); QSignalSpy changes(view, SIGNAL(extendedAutolinksEnabledChanged()));
        QSignalSpy taskChanges(view, SIGNAL(taskListsEnabledChanged())); QSignalSpy strikeChanges(view, SIGNAL(strikethroughEnabledChanged()));
        QSignalSpy resets(state, &ViewState::publicationStarting); QSignalSpy links(view, SIGNAL(linkActivated(QString)));
        QQuickWindow window; view->setParentItem(window.contentItem()); window.resize(320, 650); window.show();
        QTRY_VERIFY(content(view) > 0); QVERIFY(!view->property("extendedAutolinksEnabled").toBool());
        {
            auto surface = surfaceFor(view);
            QTRY_VERIFY(settled(view));
            QVERIFY(surface->snapshot()->fragments.isEmpty());
            view->setProperty("extendedAutolinksEnabled", true);
            QTRY_VERIFY(settled(view));
            const auto frame = surface->snapshot();
            const QStringList expected{"http://www.a.b", "http://a.b/wrapping-path", "mailto:foo@a.b",
                                       "http://www.task.test", "xmpp:foo@a.b/res"};
            QCOMPARE(frame->fragments.size(), expected.size());
            int clicks = 0;
            for (int id : {0, 1, 3, 4}) {
                const auto rect = frame->fragments.value(id).value(0);
                QVERIFY(!rect.isEmpty());
                QCOMPARE(surface->linkAt(view, rect.center()), id);
                QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, rect.center().toPoint());
                QCOMPARE(links.size(), ++clicks);
                QCOMPARE(links.last()[0].toString(), expected[id]);
            }
            const auto body = blocksFor(view).value(1);
            QVERIFY(frame->fragments.value(1).size() > 1);
            QCOMPARE(body.links.value(1).destination, expected[2]);
            QVERIFY(body.ranges.value(0).flags & QMarkdownPrivate::Strikethrough);
            QVERIFY(body.ranges.value(0).flags & QMarkdownPrivate::Strong);
            QVERIFY(body.ranges.last().flags & QMarkdownPrivate::Emphasis);
            QVERIFY(projection(*state).contains("www.inert.test"));
            const auto hit = frame->fragments.value(1).first().center().toPoint();
            QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, hit);
            QTest::mouseMove(&window, hit + QPoint(40, 30));
            QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, hit + QPoint(40, 30));
            QCOMPARE(links.size(), 4);
            auto font = state->style()->bodyFont();
            font.setPointSizeF(17);
            state->style()->setBodyFont(font);
            state->style()->setBodyColor(Qt::red);
            state->style()->setLinkColor(Qt::green);
            QTRY_VERIFY(!colorBounds(view, Qt::green).isEmpty());
            QTRY_VERIFY(content(view) > frame->totalHeight);
            const auto revision = state->document()->revision();
            view->setProperty("extendedAutolinksEnabled", true);
            QCOMPARE(state->document()->revision(), revision);
            QCOMPARE(changes.size(), 1);
            view->setProperty("extendedAutolinksEnabled", false);
            QTRY_VERIFY(settled(view));
            QVERIFY(surface->snapshot()->fragments.isEmpty());
            QCOMPARE(changes.size(), 2);
            QCOMPARE(state->markdown(), source);
            QCOMPARE(markdownChanges.size() + taskChanges.size() + strikeChanges.size(), 0);
            view->setProperty("extendedAutolinksEnabled", true);
            view->setProperty("markdown", "mailto:new@a.b");
            QTRY_VERIFY(settled(view));
            QCOMPARE(blocksFor(view).value(0).links.value(0).destination, "mailto:new@a.b");
        }
    }
    void extendedAutolinksResourceCancellation()
    {
        QTemporaryDir temp; QImage image(20,10,QImage::Format_RGB32); image.fill(Qt::green); QVERIFY(image.save(temp.filePath("image.png")));
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.5\nMarkdownView { width: 200 }", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString())); std::unique_ptr<QObject> object(component.create());
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        auto *controller = view->findChild<ResourceController *>(); QVERIFY(controller);
        struct Gate { QSemaphore entered, release, completed; std::atomic<bool> timedOut{false}; };
        auto gate = std::make_shared<Gate>();
        struct Release { std::shared_ptr<Gate> gate; ~Release() { gate->release.release(2); } } cleanup{gate};
        controller->setDecoder([gate](QByteArray bytes) {
            gate->entered.release(); if (!gate->release.tryAcquire(1, 5000)) gate->timedOut = true;
            auto result = QMarkdownPrivate::decodeImage(std::move(bytes)); gate->completed.release(); return result;
        });
        QQuickWindow window; view->setParentItem(window.contentItem()); window.resize(300,300); window.show();
        view->setProperty("baseUrl", QUrl::fromLocalFile(temp.filePath("document.md")));
        auto *policy = view->property("resourcePolicy").value<MarkdownResourcePolicy *>(); QVERIFY(policy);
        policy->setAllowedFileRoots({QUrl::fromLocalFile(temp.path())});
        view->setProperty("markdown", "![www.a.b](image.png)"); QTRY_VERIFY_WITH_TIMEOUT(gate->entered.available(), 2000); gate->entered.acquire();
        view->setProperty("extendedAutolinksEnabled", true); QTRY_VERIFY_WITH_TIMEOUT(gate->entered.available(), 2000); gate->entered.acquire();
        QSignalSpy published(controller, &ResourceController::changed);
        view->setProperty("markdown", "www.replacement.test");
        QVERIFY(controller->idle());
        gate->release.release(2);
        QVERIFY(gate->completed.tryAcquire(2, 2000)); QCoreApplication::processEvents();
        QTRY_VERIFY(settled(view));
        {
            const auto snapshot = view->findChild<ViewState *>()->document()->snapshot();
            QCOMPARE(snapshot->presentation.blocks.value(0).links.value(0).destination, "http://www.replacement.test");
        }
        QVERIFY(colorBounds(view, Qt::green).isEmpty()); QCOMPARE(published.size(), 0); QVERIFY(!gate->timedOut);
        controller->setDecoder(QMarkdownPrivate::decodeImage);
        view->setProperty("markdown", "![www.a.b](image.png)"); QTRY_VERIFY(settled(view)); QTRY_VERIFY(!colorBounds(view, Qt::green).isEmpty());
        view->setProperty("extendedAutolinksEnabled", false); QTRY_VERIFY(settled(view)); QTRY_VERIFY(!colorBounds(view, Qt::green).isEmpty());
    }
    void playgroundExtendedAutolinks()
    {
#ifdef QMARKDOWN_VIEWER_SOURCE
        QQmlEngine engine; QQmlComponent component(&engine, QUrl::fromLocalFile(QStringLiteral(QMARKDOWN_VIEWER_SOURCE)));
        QVERIFY2(component.isReady(), qPrintable(component.errorString())); std::unique_ptr<QObject> object(component.create());
        auto *window = qobject_cast<QQuickWindow *>(object.get()); QVERIFY(window);
        auto *preview = window->findChild<QQuickItem *>("preview"); auto *toggle = window->findChild<QQuickItem *>("autolinkToggle"); QVERIFY(preview); QVERIFY(toggle);
        window->findChild<QObject *>("gfmToggle")->setProperty("checked", false);
        window->setProperty("sampleKey", "autolinks"); QTRY_VERIFY(content(preview) > 0);
        QVERIFY(!preview->property("extendedAutolinksEnabled").toBool()); const auto source = preview->property("markdown");
        toggle->setProperty("checked", true); QTRY_VERIFY(preview->property("extendedAutolinksEnabled").toBool());
        {
            QTRY_VERIFY(settled(preview));
            QStringList links;
            for (const auto &block : blocksFor(preview))
                for (const auto &link : block.links) links.append(link.destination);
            QCOMPARE(links.value(0), "http://www.commonmark.org");
        }
        const auto screenshot = qEnvironmentVariable("QMARKDOWN_AUTOLINK_SCREENSHOT");
        if (!screenshot.isEmpty()) { QImage image; QTRY_VERIFY(!(image = window->grabWindow()).isNull()); QVERIFY(image.save(screenshot)); }
        toggle->setProperty("checked", false); QTRY_VERIFY(!preview->property("extendedAutolinksEnabled").toBool()); QCOMPARE(preview->property("markdown"), source);
#else
        QSKIP("Playground is not built in this configuration");
#endif
    }

    void strikethroughToggleAndRendering()
    {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.4\nMarkdownView { width: 150; markdown: '# ~~Heading~~\\n\\n~~**bold** *italic* `code` [link](strike:target) wrapping words wrapping words~~\\n\\n- [x] ~~Task~~\\n  - ~~Nested~~\\n\\n![~~fallback~~](missing.png)' }", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create()); auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        auto *state = view->findChild<ViewState *>(); QVERIFY(state);
        const auto source = state->markdown();
        QSignalSpy markdownChanges(view, SIGNAL(markdownChanged()));
        QSignalSpy optionChanges(view, SIGNAL(strikethroughEnabledChanged()));
        QSignalSpy resets(state, &ViewState::publicationStarting);
        QQuickWindow window; view->setParentItem(window.contentItem()); window.resize(300, 600); window.show();
        QTRY_VERIFY(content(view) > 0); QVERIFY(!view->property("strikethroughEnabled").toBool());
        QVERIFY(view->setProperty("strikethroughEnabled", true));
        {
            auto surface = surfaceFor(view);
            QTRY_VERIFY(settled(view));
            auto struck = [&] {
                QStringList labels;
                for (const auto &block : descendants(view))
                    for (const auto &range : block.ranges)
                        if (range.flags & QMarkdownPrivate::Strikethrough) {
                            labels.append(block.text);
                            break;
                        }
                return labels;
            };
            auto labels = struck();
            QCOMPARE(labels.size(), 5);
            QCOMPARE(labels[0], "Heading");
            QCOMPARE(labels[2], "[x] Task");
            QCOMPARE(labels[3], "Nested");
            QCOMPARE(labels[4], "fallback");
            const auto body = blocksFor(view).value(1);
            int flags = 0;
            for (const auto &range : body.ranges) {
                QVERIFY(range.flags & QMarkdownPrivate::Strikethrough);
                flags |= range.flags;
            }
            QVERIFY(flags & QMarkdownPrivate::Strong);
            QVERIFY(flags & QMarkdownPrivate::Emphasis);
            QVERIFY(flags & QMarkdownPrivate::Code);
            QVERIFY(surface->snapshot()->blocks.at(1).lines.size() > 1);
            QSignalSpy links(view, SIGNAL(linkActivated(QString)));
            const auto rect = surface->snapshot()->fragments.value(0).value(0);
            QVERIFY(!rect.isEmpty());
            QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, rect.center().toPoint());
            QCOMPARE(links.size(), 1);
            QCOMPARE(links.first().first().toString(), "strike:target");
            auto font = state->style()->bodyFont();
            font.setPointSizeF(17);
            state->style()->setBodyFont(font);
            state->style()->setBodyColor(Qt::red);
            state->style()->setLinkColor(Qt::green);
            QTRY_VERIFY(!colorBounds(view, Qt::green).isEmpty());
            QTRY_VERIFY(!colorBounds(view, Qt::red).isEmpty());
            const auto revision = state->document()->revision();
            view->setProperty("strikethroughEnabled", true);
            QCOMPARE(state->document()->revision(), revision);
            QCOMPARE(optionChanges.size(), 1);
            view->setProperty("taskListsEnabled", true);
            QTRY_COMPARE(struck().value(2), "Task");
            view->setProperty("strikethroughEnabled", false);
            QTRY_VERIFY(settled(view));
            QVERIFY(struck().isEmpty());
            QVERIFY(projection(*state).contains("~~Heading~~"));
            QCOMPARE(optionChanges.size(), 2);
            QCOMPARE(state->markdown(), source);
            QCOMPARE(markdownChanges.size(), 0);
            view->setProperty("strikethroughEnabled", true);
            view->setProperty("markdown", "~~Replacement~~");
            QTRY_COMPARE(struck(), QStringList{"Replacement"});
            QCOMPARE(markdownChanges.size(), 1);
        }
    }
    void playgroundStrikethrough()
    {
#ifdef QMARKDOWN_VIEWER_SOURCE
        QQmlEngine engine; QQmlComponent component(&engine, QUrl::fromLocalFile(QStringLiteral(QMARKDOWN_VIEWER_SOURCE)));
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create()); auto *window = qobject_cast<QQuickWindow *>(object.get()); QVERIFY(window);
        auto *preview = window->findChild<QQuickItem *>("preview"); QVERIFY(preview);
        auto *toggle = window->findChild<QQuickItem *>("strikeToggle"); QVERIFY(toggle);
        window->findChild<QObject *>("gfmToggle")->setProperty("checked", false);
        window->setProperty("sampleKey", "strike"); QTRY_VERIFY(content(preview) > 0);
        QVERIFY(!preview->property("strikethroughEnabled").toBool());
        const auto source = preview->property("markdown"); toggle->setProperty("checked", true);
        QTRY_VERIFY(preview->property("strikethroughEnabled").toBool());
        {
            QTRY_VERIFY(settled(preview));
            bool struck = false;
            for (const auto &block : blocksFor(preview))
                for (const auto &range : block.ranges) struck |= bool(range.flags & QMarkdownPrivate::Strikethrough);
            QVERIFY(struck);
        }
        const auto screenshot = qEnvironmentVariable("QMARKDOWN_STRIKE_SCREENSHOT");
        if (!screenshot.isEmpty()) {
            QImage initial; QTRY_VERIFY(!(initial = window->grabWindow()).isNull()); QVERIFY(initial.save(screenshot));
            // Exercise the actual editable playground at both wrapping widths
            // and with the all-GFM switch off/on. Captures are opt-in evidence.
            auto *editor = window->findChild<QQuickItem *>("editor"); QVERIFY(editor);
            auto *gfm = window->findChild<QQuickItem *>("gfmToggle"); QVERIFY(gfm);
            editor->setProperty("text", source.toString()
                + "\n\nInline `code` followed by [linked text](target)."
                  "\n\n~~first~~ intervening ~~second~~ after `code`.");
            window->setHeight(1000);
            toggle->setProperty("checked", false);
            for (bool enabled : {false, true}) for (int width : {900, 1500}) {
                gfm->setProperty("checked", enabled); window->setWidth(width);
                QTRY_COMPARE(preview->property("gfmEnabled").toBool(), enabled);
                QTest::qWait(100);
                QImage image; QTRY_VERIFY(!(image = window->grabWindow()).isNull());
                QVERIFY(image.save(screenshot + QString("-%1-%2.png").arg(enabled).arg(width)));
            }
            gfm->setProperty("checked", false);
            editor->setProperty("text", source);
        }
        toggle->setProperty("checked", false); QTRY_VERIFY(!preview->property("strikethroughEnabled").toBool());
        QCOMPARE(preview->property("markdown"), source);
#else
        QSKIP("Playground is not built in this configuration");
#endif
    }

    void customTaskIndicators()
    {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData(R"(
import QtQuick
import QMarkdown 1.10
MarkdownView {
    id: view
    width: 300
    taskListsEnabled: true
    selectionEnabled: true
    markdown: "- [x] Done\n- Ordinary\n- [ ] Pending\n  - [x] Nested"
    property int mode: 0
    property real preferredWidth: 40
    property real preferredHeight: 60
    taskIndicator: mode === 0 ? custom : mode === 1 ? invalid : mode === 2 ? missing : mode === 3 ? replacement : null
    Component {
        id: custom
        Rectangle {
            objectName: "customTask"
            required property bool checked
            required property MarkdownStyle markdownStyle
            implicitWidth: view.preferredWidth
            implicitHeight: view.preferredHeight
            color: markdownStyle.bodyColor
            Accessible.ignored: true
        }
    }
    Component {
        id: invalid
        QtObject { required property bool checked; required property MarkdownStyle markdownStyle }
    }
    Component {
        id: missing
        Item { required property bool checked; required property MarkdownStyle markdownStyle; required property int missingValue }
    }
    Component {
        id: replacement
        Item {
            required property bool checked
            required property MarkdownStyle markdownStyle
            Component.onCompleted: view.taskIndicator = custom
        }
    }
}
)", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        auto *state = view->findChild<ViewState *>(); QVERIFY(state);
        QQuickWindow window; window.resize(400, 500); view->setParentItem(window.contentItem()); window.show();
        QTRY_COMPARE(named(view, "customTask").size(), 3);
        QSignalSpy resets(state, &ViewState::publicationStarting);
        const auto source = state->markdown();
        QVERIFY(QMetaObject::invokeMethod(view, "selectAll"));
        const auto selected = view->property("selectedText");
        QVERIFY(!selected.toString().isEmpty());
        auto items = named(view, "customTask");
        QCOMPARE(items[0]->width(), 40); QCOMPARE(items[0]->height(), 60);
        QVERIFY(items[0]->property("checked").toBool()); QVERIFY(!items[1]->property("checked").toBool());
        const auto hosts = named(view, "taskIndicator"); QCOMPARE(hosts.size(), 3);
        auto *row = hosts[0]->parentItem()->parentItem();
        QVERIFY(row->height() >= 60);
        auto *access = QAccessible::queryAccessibleInterface(hosts[0]); QVERIFY(access);
        QVERIFY(access->state().readOnly); QVERIFY(access->state().checked);
        QVERIFY(!access->actionInterface());
        auto *touch = QTest::createTouchDevice();
        const auto point = hosts[0]->mapToScene(QPointF(10, 10)).toPoint();
        QTest::touchEvent(&window, touch).press(0, point, &window);
        QTest::touchEvent(&window, touch).release(0, point, &window);
        QCOMPARE(state->markdown(), source); QVERIFY(items[0]->property("checked").toBool());
        state->style()->setBodyColor(Qt::green);
        QTRY_COMPARE(items[0]->property("color").value<QColor>(), QColor(Qt::green));
        view->setProperty("preferredWidth", -1); view->setProperty("preferredHeight", 0);
        QTRY_COMPARE(items[0]->width(), qMax(16.0, qRound(QFontMetricsF(state->style()->bodyFont()).height() * .85) * 1.0));
        QTRY_COMPARE(items[0]->height(), items[0]->width());
        view->setProperty("preferredWidth", std::numeric_limits<double>::quiet_NaN());
        view->setProperty("preferredHeight", std::numeric_limits<double>::infinity());
        QTRY_COMPARE(items[0]->height(), items[0]->width());
        QQmlComponent newStyleComponent(&engine);
        newStyleComponent.setData("import QMarkdown 1.10\nMarkdownStyle { bodyColor: 'blue' }", {});
        std::unique_ptr<QObject> newStyle(newStyleComponent.create()); QVERIFY(newStyle);
        QVERIFY(view->setProperty("style", QVariant::fromValue(newStyle.get())));
        QTRY_COMPARE(items[0]->property("color").value<QColor>(), QColor(Qt::blue));
        QPointer<QQuickItem> old = items[0];
        for (int i = 0; i < 3; ++i)
            QTest::ignoreMessage(QtWarningMsg, "QMarkdown: taskIndicator must create an Item with checked and markdownStyle properties");
        view->setProperty("mode", 1);
        QTRY_VERIFY(old.isNull());
        QTRY_COMPARE(named(view, "customTask").size(), 0);
        for (auto *box : named(view, "taskBox")) QVERIFY(box->isVisible());
        for (int i = 0; i < 3; ++i) {
            QTest::ignoreMessage(QtWarningMsg, QRegularExpression(".*Required property missingValue was not initialized"));
            QTest::ignoreMessage(QtWarningMsg, "QMarkdown: taskIndicator must create an Item with checked and markdownStyle properties");
        }
        view->setProperty("mode", 2);
        QTRY_COMPARE(named(view, "taskBox").size(), 3);
        QCoreApplication::processEvents();
        for (auto *box : named(view, "taskBox")) QVERIFY(box->isVisible());
        view->setProperty("mode", 3);
        QTRY_COMPARE(named(view, "customTask").size(), 3);
        QVERIFY(view->setProperty("taskIndicator", QVariant::fromValue<QQmlComponent *>(nullptr)));
        QTRY_COMPARE(named(view, "customTask").size(), 0);
        QCOMPARE(resets.size(), 0); QCOMPARE(state->markdown(), source);
        QCOMPARE(view->property("selectedText"), selected);
    }

    void taskListsToggleAndLayout()
    {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.3\nMarkdownView {\n    width: 240\n    markdown: \"9) [x] **Done** [link](task:link)\\n10) Plain item\\n11) [ ] Pending\\n    - [X] Nested\\n\\n    Second paragraph\\n\\n12) [ ] \"\n}", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        auto *state = view->findChild<ViewState *>(); QVERIFY(state);
        const auto source = state->markdown();
        QSignalSpy markdownChanges(view, SIGNAL(markdownChanged()));
        QSignalSpy optionChanges(view, SIGNAL(taskListsEnabledChanged()));
        QSignalSpy resets(state, &ViewState::publicationStarting);
        QQuickWindow window; view->setParentItem(window.contentItem()); window.resize(300, 600); window.show();
        QTRY_VERIFY(content(view) > 0);
        QVERIFY(!view->property("taskListsEnabled").toBool());
        for (auto *indicator : named(view, "taskIndicator")) QVERIFY(!indicator->isVisible());
        QVERIFY(view->setProperty("taskListsEnabled", true));
        QTRY_COMPARE(optionChanges.size(), 1);
        QCOMPARE(state->markdown(), source); QCOMPARE(markdownChanges.size(), 0);
        {
            auto surface = surfaceFor(view);
            QTRY_VERIFY(settled(view));
            auto tasks = checkboxes(view);
            QCOMPARE(tasks.size(), 4);
            for (int i = 0; i < tasks.size(); ++i) {
                QCOMPARE(tasks[i]->state().checked, i % 2 == 0);
                QVERIFY(tasks[i]->state().readOnly && !tasks[i]->state().focusable);
                QCOMPARE(tasks[i]->text(QAccessible::Description), "Read-only Markdown task");
            }
            const auto list = blocksFor(view).value(0);
            QCOMPARE(list.start, 9);
            QCOMPARE(list.delimiter, u')');
            QCOMPARE(list.children.size(), 4);
            QVERIFY(projection(*state).contains("Done link"));
            const auto markers = indicators(view);
            QCOMPARE(markers.size(), 4);
            QSignalSpy links(view, SIGNAL(linkActivated(QString)));
            const auto point = markers.first().center().toPoint();
            QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, point);
            auto device = QTest::createTouchDevice();
            QTest::touchEvent(&window, device).press(0, point, &window);
            QTest::touchEvent(&window, device).release(0, point, &window);
            QVERIFY(checkboxes(view).first()->state().checked);
            QCOMPARE(links.size(), 0);
            const auto label = surface->snapshot()->fragments.value(0);
            QVERIFY(!label.isEmpty());
            QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, label.first().center().toPoint());
            QCOMPARE(links.size(), 1);
            QCOMPARE(links.first().first().toString(), "task:link");
            auto font = state->style()->bodyFont();
            font.setPointSizeF(20);
            state->style()->setBodyFont(font);
            state->style()->setBodyColor(Qt::red);
            QTRY_VERIFY(indicators(view).value(0).height() > markers.first().height());
            QTRY_VERIFY(!colorBounds(view, Qt::red).isEmpty());
            const auto revision = state->document()->revision();
            view->setProperty("taskListsEnabled", true);
            QCOMPARE(state->document()->revision(), revision);
            QCOMPARE(optionChanges.size(), 1);
            view->setWidth(1);
            QTRY_VERIFY(indicators(view).isEmpty());
            QTRY_VERIFY(content(view) > 0);
            for (auto width : {0, -1}) {
                view->setWidth(width);
                QTRY_COMPARE(content(view), 0.);
            }
            view->setWidth(240);
            view->setProperty("taskListsEnabled", false);
            QTRY_VERIFY(settled(view));
            QCOMPARE(optionChanges.size(), 2);
            QVERIFY(checkboxes(view).isEmpty());
            QCOMPARE(state->markdown(), source);
            QCOMPARE(markdownChanges.size(), 0);
            view->setProperty("taskListsEnabled", true);
            view->setProperty("markdown", "- [ ] Replacement");
            QTRY_VERIFY(settled(view));
            QCOMPARE(checkboxes(view).size(), 1);
            QVERIFY(!checkboxes(view).first()->state().checked);
            QVERIFY(projection(*state).contains("Replacement"));
        }
    }
    void taskListsImageProjection()
    {
        QTemporaryDir temp; QVERIFY(temp.isValid());
        QImage image(30, 20, QImage::Format_ARGB32); image.fill(Qt::green);
        QVERIFY(image.save(temp.filePath("image.png")));
        QQmlEngine engine; RequestFactory factory; engine.setNetworkAccessManagerFactory(&factory);
        QQmlComponent component(&engine);
        component.setData(R"(import QtQuick
import QMarkdown 1.3
MarkdownView {
    width: 200
    taskListsEnabled: true
    markdown: "- [x] Before ![*alt*](image.png) after"
})", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        auto *state = view->findChild<ViewState *>(); QVERIFY(state);
        view->setProperty("baseUrl", QUrl::fromLocalFile(temp.filePath("document.md")));
        QQuickWindow window; view->setParentItem(window.contentItem()); window.resize(300,300); window.show();
        {
            QTRY_VERIFY(settled(view));
            QCOMPARE(checkboxes(view).size(), 1);
            QVERIFY(colorBounds(view, Qt::green).isEmpty());
            QCOMPARE(factory.requests, 0);
            const auto source = state->markdown();
            state->resourcePolicy()->setAllowedFileRoots({QUrl::fromLocalFile(temp.path())});
            QTRY_COMPARE(colorBounds(view, Qt::green).height(), 20.);
            const auto revision = state->document()->revision();
            for (bool enabled : {true, false, true}) {
                view->setProperty("taskListsEnabled", enabled);
                QTRY_VERIFY(settled(view));
                QTRY_COMPARE(colorBounds(view, Qt::green).height(), 20.);
                QCOMPARE(checkboxes(view).size(), enabled ? 1 : 0);
                if (enabled) QVERIFY(checkboxes(view).first()->state().checked);
                QCOMPARE(state->markdown(), source);
            }
            QCOMPARE(state->document()->revision(), revision + 2);
        }
    }
    void playgroundTaskLists()
    {
#ifdef QMARKDOWN_VIEWER_SOURCE
        QQmlEngine engine;
        QQmlComponent component(&engine, QUrl::fromLocalFile(QStringLiteral(QMARKDOWN_VIEWER_SOURCE)));
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *window = qobject_cast<QQuickWindow *>(object.get()); QVERIFY(window);
        auto *preview = window->findChild<QQuickItem *>("preview"); QVERIFY(preview);
        auto *toggle = window->findChild<QQuickItem *>("taskToggle"); QVERIFY(toggle);
        window->findChild<QObject *>("gfmToggle")->setProperty("checked", false);
        window->setProperty("sampleKey", "tasks");
        QTRY_VERIFY(content(preview) > 0);
        QVERIFY(!preview->property("taskListsEnabled").toBool());
        const auto source = preview->property("markdown");
        toggle->setProperty("checked", true);
        QTRY_VERIFY(preview->property("taskListsEnabled").toBool());
        auto states = [&] {
            QList<bool> result;
            {
                for (auto task : checkboxes(preview)) result.append(task->state().checked);
            }
            return result;
        };
        QTRY_COMPARE(states().size(), 14);
        auto *large = window->findChild<QObject *>("largeTaskToggle"); QVERIFY(large);
        QTRY_VERIFY(!named(preview, "viewerTaskControl").isEmpty());
        auto controls = named(preview, "viewerTaskControl");
        auto *adapter = controls.first()->parentItem(); QVERIFY(adapter);
        const auto normalWidth = adapter->implicitWidth();
        const auto normalHeight = adapter->implicitHeight();
        large->setProperty("checked", true);
        QTRY_COMPARE(adapter->implicitWidth(), normalWidth * 2);
        QTRY_COMPARE(adapter->implicitHeight(), normalHeight * 2);
        auto *artwork = controls.first()->property("indicator").value<QQuickItem *>(); QVERIFY(artwork);
        QTRY_COMPARE(artwork->mapRectToItem(adapter, artwork->boundingRect()), adapter->boundingRect());
        large->setProperty("checked", false);
        QTRY_COMPARE(adapter->implicitWidth(), normalWidth);
        QVERIFY(QMetaObject::invokeMethod(preview, "selectAll"));
        const auto copied = preview->property("selectedText");
        large->setProperty("checked", true);
        QCOMPARE(preview->property("selectedText"), copied);
        window->findChild<QObject *>("hostTaskToggle")->setProperty("checked", false);
        QTRY_VERIFY(named(preview, "viewerTaskControl").isEmpty());
        QCOMPARE(preview->property("selectedText"), copied);
        QTRY_VERIFY(states().value(0));
        QCOMPARE(preview->property("markdown"), source);
        const auto screenshot = qEnvironmentVariable("QMARKDOWN_TASKS_SCREENSHOT");
        if (!screenshot.isEmpty()) {
            QImage image;
            QTRY_VERIFY(!(image = window->grabWindow()).isNull());
            QVERIFY(image.save(screenshot));
        }
        toggle->setProperty("checked", false);
        QTRY_VERIFY(!preview->property("taskListsEnabled").toBool());
        QTRY_VERIFY(states().isEmpty());
        QCOMPARE(preview->property("markdown"), source);
#else
        QSKIP("Playground is not built in this configuration");
#endif
    }
    void codeActionsText_data()
    {
        QTest::addColumn<QString>("source");
        QTest::addColumn<QString>("expected");
        QTest::newRow("fence") << "```cpp ignored\n \t<literal>  \n\n```" << " \t<literal>  \n\n";
        QTest::newRow("indented") << "    one  \n    \ttwo\n" << "one  \n\ttwo\n";
        QTest::newRow("nested-fence") << "> - ```\n>   nested\n>   ```" << "nested\n";
        QTest::newRow("nested-indented") << ">     nested  \n" << "nested  \n";
        QTest::newRow("empty") << "```\n```" << "";
        QTest::newRow("unicode") << QString::fromUtf8("~~~\nλ 😀 é\n~~~") << QString::fromUtf8("λ 😀 é\n");
    }
    void codeActionsText()
    {
        QFETCH(QString, source); QFETCH(QString, expected);
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData(R"(import QtQuick
import QMarkdown 1.2
MarkdownView {
    width: 300
    codeBlockActions: Item {
        required property string codeText
        required property var requestCopy
        objectName: "actions"
        implicitHeight: 24
        function activate() { requestCopy() }
    }
})", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        QQuickWindow window;
        window.resize(320, 300);
        view->setParentItem(window.contentItem());
        window.show();
        QSignalSpy requests(view, SIGNAL(codeBlockCopyRequested(QString)));
        view->setProperty("markdown", source);
        QTRY_COMPARE(named(view, "actions").size(), 1);
        auto *action = named(view, "actions")[0];
        QCOMPARE(action->property("codeText").toString(), expected);
        QVERIFY(QMetaObject::invokeMethod(action, "activate"));
        QCOMPARE(requests.size(), 1);
        QCOMPARE(requests[0][0].toString(), expected);
    }
    void codeActionsLifecycleAndGeometry()
    {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData(R"(import QtQuick
import QMarkdown 1.2
Item {
    property Component first: Component {
        Item {
            required property string codeText
            required property var requestCopy
            objectName: "actions"
            implicitHeight: width < 100 ? 40 : 20
            function activate() { requestCopy() }
        }
    }
    property Component second: Component {
        Item {
            required property string codeText
            required property var requestCopy
            objectName: "actions"
            implicitHeight: 30
        }
    }
    MarkdownView {
        objectName: "view"; width: 300
        markdown: "```\none\n```\n\n```\ntwo\n```"
        style: MarkdownStyle { codeBlock.horizontalPadding: 10; codeBlock.verticalPadding: 7 }
    }
    MarkdownView { objectName: "other"; width: 200; markdown: "```\nother\n```" }
})", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create()); QVERIFY(object);
        auto *view = object->findChild<QQuickItem *>("view"); QVERIFY(view);
        auto *other = object->findChild<QQuickItem *>("other"); QVERIFY(other);
        QQuickWindow window; window.resize(400, 600);
        view->setParentItem(window.contentItem()); other->setParentItem(window.contentItem()); window.show();
        QSignalSpy requests(view, SIGNAL(codeBlockCopyRequested(QString)));
        QSignalSpy otherRequests(other, SIGNAL(codeBlockCopyRequested(QString)));
        QTRY_COMPARE(named(view, "codeViewport").size(), 2);
        QTRY_VERIFY(settled(view));
        QTRY_VERIFY(content(view) > 0);
        const auto baseline = content(view);
        const auto first = object->property("first");
        view->setProperty("codeBlockActions", first);
        other->setProperty("codeBlockActions", first);
        QTRY_COMPARE(named(view, "actions").size(), 2);
        QTRY_COMPARE(content(view), baseline + 40);
        const auto actions = named(view, "actions");
        for (int i = 0; i < actions.size(); ++i) {
            auto *action = actions[i];
            QCOMPARE(action->width(), 280.0); QCOMPARE(action->height(), 20.0);
            QCOMPARE(action->parentItem()->y(), 7.0);
            auto *surface = action->parentItem()->parentItem();
            {
                auto viewport = named(surface, "codeViewport");
                QCOMPARE(viewport.size(), 1);
                QCOMPARE(viewport.first()->mapToItem(surface, QPointF()).y(), 27.0);
                QCOMPARE(surface->height(), viewport.first()->height() + 34);
            }
            QVERIFY(QMetaObject::invokeMethod(action, "activate"));
            QCOMPARE(requests.size(), i + 1);
            QCOMPARE(requests[i][0], action->property("codeText"));
        }
        QTRY_COMPARE(named(other, "actions").size(), 1);
        QVERIFY(QMetaObject::invokeMethod(named(other, "actions")[0], "activate"));
        QCOMPARE(otherRequests.size(), 1); QCOMPARE(requests.size(), 2);
        auto stale = actions[0]->property("requestCopy").value<QJSValue>();
        QPointer<QQuickItem> removed = actions[0];
        view->setProperty("codeBlockActions", object->property("second"));
        stale.call(); QCOMPARE(requests.size(), 2);
        QTRY_VERIFY(removed.isNull());
        QTRY_COMPARE(content(view), baseline + 60);
        view->setProperty("codeBlockActions", first);
        QTRY_COMPARE(named(view, "actions").size(), 2);
        view->setWidth(60);
        QTRY_COMPARE(named(view, "actions")[0]->width(), 40.0);
        QTRY_COMPARE(named(view, "actions")[0]->height(), 40.0);
        auto *action = named(view, "actions")[0];
        for (double invalid : {-10.0, std::numeric_limits<double>::infinity(),
                               std::numeric_limits<double>::quiet_NaN()}) {
            action->setImplicitHeight(invalid);
            QTRY_COMPARE(action->height(), 0.0);
            auto *surface = action->parentItem()->parentItem();
            {
                QTRY_COMPARE(named(surface, "codeViewport").first()->mapToItem(surface, QPointF()).y(), 7.0);
            }
        }
        stale = action->property("requestCopy").value<QJSValue>();
        view->setWidth(0); QTRY_COMPARE(content(view), 0);
        QTRY_VERIFY(named(view, "actions").isEmpty());
        stale.call(); QCOMPARE(requests.size(), 2);
        view->setWidth(1); QTRY_COMPARE(named(view, "actions").size(), 2);
        QCOMPARE(named(view, "actions")[0]->width(), 1.0);
        stale = named(view, "actions")[0]->property("requestCopy").value<QJSValue>();
        view->setProperty("markdown", "```\nreplacement\n```");
        QTRY_COMPARE(named(view, "actions").size(), 1);
        QTRY_COMPARE(named(view, "actions")[0]->property("codeText").toString(), QString("replacement\n"));
        stale.call(); QCOMPARE(requests.size(), 2);
        view->setProperty("markdown", "```\none\n```\n\n```\ntwo\n```");
        view->setWidth(300); QTRY_COMPARE(named(view, "actions").size(), 2);
        QTRY_COMPARE(named(view, "actions")[0]->property("codeText").toString(), QString("one\n"));
        stale = named(view, "actions")[0]->property("requestCopy").value<QJSValue>();
        QVERIFY(view->setProperty("codeBlockActions", QVariant::fromValue<QQmlComponent *>(nullptr)));
        QVERIFY(!view->property("codeBlockActions").value<QQmlComponent *>());
        stale.call(); QCOMPARE(requests.size(), 2);
        QTRY_COMPARE(content(view), baseline);
        view->setProperty("codeBlockActions", first);
        QTRY_COMPARE(named(view, "actions").size(), 2);
        stale = named(view, "actions")[0]->property("requestCopy").value<QJSValue>();
        delete view;
        QVERIFY(!stale.call().isError());
    }
    void codeActionsCreationFailure()
    {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData(R"(import QtQuick
import QMarkdown 1.2
MarkdownView {
    width: 200; markdown: "```\nstill rendered\n```"
    codeBlockActions: QtObject {
        required property string codeText
        required property var requestCopy
    }
})", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        QTest::ignoreMessage(QtWarningMsg, "QMarkdown: codeBlockActions must create an Item with codeText and requestCopy properties");
        std::unique_ptr<QObject> object(component.create());
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        QQuickWindow window; view->setParentItem(window.contentItem()); window.resize(300, 300); window.show();
        {
            auto surface = surfaceFor(view);
            QTRY_VERIFY(settled(view));
            QCOMPARE(surface->snapshot()->blocks.size(), 1);
            QCOMPARE(surface->snapshot()->blocks.first().source, QString("still rendered\n"));
            QVERIFY(!surface->snapshot()->blocks.first().lines.isEmpty());
        }
        QTRY_VERIFY(content(view) > 0);
    }
    void codeActionsMissingRequiredProperty()
    {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData(R"(import QtQuick
import QMarkdown 1.2
MarkdownView {
    width: 200; markdown: "```\nstill rendered\n```"
    codeBlockActions: Item {
        required property string codeText
        required property var requestCopy
        required property int extra
    }
})", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        QTest::ignoreMessage(QtWarningMsg, QRegularExpression(".*Required property extra was not initialized.*"));
        QTest::ignoreMessage(QtWarningMsg, "QMarkdown: codeBlockActions must create an Item with codeText and requestCopy properties");
        std::unique_ptr<QObject> object(component.create());
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        QQuickWindow window; view->setParentItem(window.contentItem()); window.resize(300, 300); window.show();
        {
            auto surface = surfaceFor(view);
            QTRY_VERIFY(settled(view));
            QCOMPARE(surface->snapshot()->blocks.size(), 1);
            QCOMPARE(surface->snapshot()->blocks.first().source, QString("still rendered\n"));
            QVERIFY(!surface->snapshot()->blocks.first().lines.isEmpty());
        }
        QTRY_VERIFY(content(view) > 0);
    }
    void retainedSemanticsPresentation_data()
    {
        QTest::addColumn<QString>("source");
        QTest::addColumn<QString>("display");
        QTest::addColumn<bool>("formatted");
        QTest::addColumn<int>("lines");
        QTest::newRow("soft-break") << "*one\ntwo*" << "one two" << true << 1;
        QTest::newRow("hard-break") << "*one  \ntwo*" << "one\ntwo" << true << 2;
        QTest::newRow("escaped-entity") << "\\*literal\\* &amp; &#65;" << "*literal* & A" << false << 1;
        QTest::newRow("nested-emphasis") << "***nested***" << "nested" << true << 1;
        QTest::newRow("link-title") << "[label](custom:target \"private title\")" << "label" << true << 1;
        QTest::newRow("empty-link") << "before [](custom:target) after" << "before  after" << false << 1;
        QTest::newRow("inline-html") << "*before* <b>&amp;</b> after" << "before <b>&</b> after" << true << 1;
        QTest::newRow("html-block") << "<div>\n*literal* &amp;\n</div>" << "<div>\n*literal* &amp;\n</div>" << false << 3;
    }
    void retainedSemanticsPresentation()
    {
        QFETCH(QString, source); QFETCH(QString, display); QFETCH(bool, formatted); QFETCH(int, lines);
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.0\nMarkdownView { width: 480 }", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        QQuickWindow window; view->setParentItem(window.contentItem()); window.resize(500, 300); window.show();
        view->setProperty("markdown", source);
        QTRY_VERIFY(content(view) > 0);
        QTRY_VERIFY(settled(view));
        {
            auto surface = surfaceFor(view);
            auto snapshot = view->findChild<ViewState *>()->document()->snapshot();
            QCOMPARE(snapshot->presentation.blocks.size(), 1);
            const auto &block = snapshot->presentation.blocks.first();
            // The parser preserves the final HTML block newline for source projection.
            QCOMPARE(block.text, block.kind == QMarkdownPrivate::PresentationKind::HtmlBlock
                         ? display + u'\n' : display);
            QCOMPARE(!block.ranges.isEmpty() || !block.links.isEmpty(), formatted);
            QCOMPARE(surface->snapshot()->blocks.size(), 1);
            QCOMPARE(surface->snapshot()->blocks.first().lines.size(), lines);
            if (source == "***nested***") {
                QCOMPARE(block.ranges.size(), 1);
                QCOMPARE(block.ranges.first().flags, QMarkdownPrivate::Emphasis | QMarkdownPrivate::Strong);
            }
        }
        QCOMPARE(view->implicitHeight(), content(view));
    }
    void mixedDocumentHiddenTransitions()
    {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.0\nMarkdownView { width: 300 }", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        auto *style = view->property("style").value<MarkdownStyle *>(); QVERIFY(style);
        QQuickWindow window; view->setParentItem(window.contentItem()); window.resize(400, 600); window.show();
        view->setProperty("markdown", "> - **old**\n\n# old heading");
        QTRY_VERIFY(content(view) > 0);
        view->setWidth(0); QTRY_COMPARE(content(view), 0); QTRY_COMPARE(view->implicitHeight(), 0);
        QTRY_VERIFY(!surfaceFor(view)->snapshot());
        auto font = style->bodyFont(); font.setPixelSize(23); style->setBodyFont(font);
        style->setBlockSpacing(13);
        view->setProperty("markdown", "> - **new words that wrap at narrow widths**\n>\n>   tail\n\n# new heading\n\n```\nnew code\n```");
        view->setWidth(300);
        {
            auto surface = surfaceFor(view);
            QTRY_VERIFY(settled(view));
            const auto text = projection(*view->findChild<ViewState *>());
            QVERIFY(text.contains("new words that wrap at narrow widths"));
            QVERIFY(text.contains("tail"));
            QVERIFY(text.contains("new heading"));
            QVERIFY(text.contains("new code"));
            QVERIFY(!text.contains("old"));
            QCOMPARE(blocksFor(view).value(0).kind, QMarkdownPrivate::PresentationKind::Quote);
            QCOMPARE(style->bodyFont(), font);
            QVERIFY(!surface->snapshot()->blocks.isEmpty());
            QCOMPARE(surface->snapshot()->blocks.last().rect.bottom(), content(view));
            QCOMPARE(view->implicitHeight(), content(view));
        }
        const auto wide = content(view);
        view->setWidth(50); QTRY_VERIFY(content(view) > wide); QTRY_COMPARE(view->implicitHeight(), content(view));
        view->setWidth(300); QTRY_COMPARE(content(view), wide);
        view->setProperty("markdown", "replacement");
        {
            auto surface = surfaceFor(view);
            QTRY_VERIFY(settled(view));
            QCOMPARE(surface->snapshot()->blocks.size(), 1);
            QCOMPARE(blocksFor(view).value(0).text, "replacement");
            QCOMPARE(style->bodyFont(), font);
        }
        view->setProperty("markdown", ""); QTRY_COMPARE(content(view), 0); QTRY_COMPARE(view->implicitHeight(), 0);
    }
    void activeDecodeTeardown_data()
    {
        QTest::addColumn<bool>("destroyEngine");
        QTest::newRow("view") << false;
        QTest::newRow("engine") << true;
    }
    void activeDecodeTeardown()
    {
        QFETCH(bool, destroyEngine);
        QTemporaryDir temp; QVERIFY(temp.isValid());
        QImage image(20, 10, QImage::Format_ARGB32); image.fill(Qt::green);
        QVERIFY(image.save(temp.filePath("image.png")));
        auto engine = std::make_unique<QQmlEngine>();
        auto component = std::make_unique<QQmlComponent>(engine.get());
        component->setData("import QtQuick\nimport QMarkdown 1.0\nMarkdownView { width: 240 }", {});
        QVERIFY2(component->isReady(), qPrintable(component->errorString()));
        std::unique_ptr<QObject> object(component->create()); QVERIFY(object);
        QPointer<ResourceController> controller = object->findChild<ResourceController *>(); QVERIFY(controller);
        struct Gate { QSemaphore entered, release, completed; std::atomic<bool> timedOut{false}; };
        auto gate = std::make_shared<Gate>();
        struct Cleanup { std::shared_ptr<Gate> gate; ~Cleanup() { gate->release.release(); } } cleanup{gate};
        controller->setDecoder([gate](QByteArray bytes) {
            gate->entered.release();
            if (!gate->release.tryAcquire(1, 5000)) gate->timedOut = true;
            auto result = QMarkdownPrivate::decodeImage(std::move(bytes));
            gate->completed.release(); return result;
        });
        object->setProperty("baseUrl", QUrl::fromLocalFile(temp.filePath("document.md")));
        auto *policy = object->property("resourcePolicy").value<MarkdownResourcePolicy *>(); QVERIFY(policy);
        policy->setAllowedFileRoots({QUrl::fromLocalFile(temp.path())});
        int publications = 0;
        connect(controller, &ResourceController::changed, this, [&] { ++publications; });
        object->setProperty("markdown", "![alt](image.png)");
        QTRY_VERIFY_WITH_TIMEOUT(gate->entered.available(), 2000); gate->entered.acquire();
        component.reset();
        QElapsedTimer elapsed; elapsed.start();
        if (destroyEngine) {
            object->setParent(engine.get()); // The engine owns this host-created root explicitly.
            object.release();
            engine.reset();
        } else object.reset();
        QVERIFY2(elapsed.elapsed() < 1000, "Native teardown waited for the held decoder");
        QVERIFY(controller.isNull()); QCOMPARE(gate->completed.available(), 0);
        gate->release.release(); QVERIFY(gate->completed.tryAcquire(1, 2000));
        QCoreApplication::processEvents(); QCOMPARE(publications, 0); QVERIFY(!gate->timedOut);
    }
    void staleImageCompletionPresentation_data()
    {
        QTest::addColumn<bool>("revoke");
        QTest::newRow("replacement") << false;
        QTest::newRow("policy-revocation") << true;
    }
    void staleImageCompletionPresentation()
    {
        QFETCH(bool, revoke);
        QTemporaryDir temp; QVERIFY(temp.isValid());
        QImage image(20, 10, QImage::Format_ARGB32); image.fill(Qt::green);
        QVERIFY(image.save(temp.filePath("image.png")));
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.0\nMarkdownView { width: 240 }", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        auto *controller = object->findChild<ResourceController *>(); QVERIFY(controller);
        struct Gate { QSemaphore entered, release, completed; std::atomic<bool> timedOut{false}; };
        auto gate = std::make_shared<Gate>();
        // Release before view destruction even when an assertion returns early.
        struct Release { std::shared_ptr<Gate> gate; ~Release() { gate->release.release(); } } cleanup{gate};
        controller->setDecoder([gate](QByteArray bytes) {
            gate->entered.release();
            if (!gate->release.tryAcquire(1, 5000)) gate->timedOut = true;
            auto result = QMarkdownPrivate::decodeImage(std::move(bytes));
            gate->completed.release(); return result;
        });
        QQuickWindow window; view->setParentItem(window.contentItem()); window.resize(300, 300); window.show();
        view->setProperty("baseUrl", QUrl::fromLocalFile(temp.filePath("document.md")));
        auto *policy = view->property("resourcePolicy").value<MarkdownResourcePolicy *>(); QVERIFY(policy);
        policy->setAllowedFileRoots({QUrl::fromLocalFile(temp.path())});
        view->setProperty("markdown", "![*alt*](image.png)");
        QTRY_VERIFY_WITH_TIMEOUT(gate->entered.available(), 2000); gate->entered.acquire();
        auto display = [&]() -> QString {
            return projection(*view->findChild<ViewState *>());
        };
        QTRY_COMPARE(display(), "alt");
        if (revoke) policy->setAllowedFileRoots({});
        else view->setProperty("markdown", "**replacement**");
        QTRY_VERIFY(settled(view));
        QSignalSpy published(controller, &ResourceController::changed);
        gate->release.release();
        // Drain the worker before settling the view, so stale completion was exercised.
        QVERIFY(gate->completed.tryAcquire(1, 2000));
        QTRY_COMPARE(display(), revoke ? "alt" : "replacement");
        QVERIFY(controller->images().isEmpty());
        QCoreApplication::processEvents();
        QVERIFY(colorBounds(view, Qt::green).isEmpty()); QCOMPARE(published.size(), 0);
        QVERIFY(!gate->timedOut);
        controller->setDecoder(QMarkdownPrivate::decodeImage);
        view->setProperty("markdown", "![new](image.png)");
        QTRY_VERIFY(settled(view));
        if (revoke) policy->setAllowedFileRoots({QUrl::fromLocalFile(temp.path())});
        QTRY_COMPARE(controller->images().size(), 1);
        QTRY_VERIFY(settled(view));
        QTRY_COMPARE(window.grabWindow().pixelColor(5, 5), QColor(Qt::green));
        QCOMPARE(published.size(), 1);
    }
    void imageRowsAndPolicyLifecycle() {
        QTemporaryDir temp; QVERIFY(temp.isValid());
        QImage image(120, 60, QImage::Format_ARGB32); image.fill(Qt::green);
        QVERIFY(image.save(temp.filePath("image.png")));
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.0\nMarkdownView { width: 240 }", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create()); auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        QQuickWindow window; window.resize(300, 500); view->setParentItem(window.contentItem()); window.show();
        QSignalSpy links(view, SIGNAL(linkActivated(QString)));
        view->setProperty("markdown", "before **![*alt*](image.png)** after");
        {
            auto surface = surfaceFor(view);
            QTRY_VERIFY(settled(view));
            auto images = [&] {
                QList<QRectF> result;
                for (const auto &block : surface->snapshot()->blocks)
                    if (block.kind == QMarkdownPrivate::PresentationKind::Image)
                        result.append(block.selectable);
                return result;
            };
            const auto fallback = blocksFor(view).value(0);
            QCOMPARE(fallback.text, "before alt after");
            int flags = 0;
            for (auto range : fallback.ranges)
                if (range.start <= 7 && range.start + range.length >= 10) flags |= range.flags;
            QVERIFY(flags & QMarkdownPrivate::Strong);
            QVERIFY(flags & QMarkdownPrivate::Emphasis);
            view->setProperty("baseUrl", QUrl::fromLocalFile(temp.filePath("document.md")));
            auto policy = std::make_unique<MarkdownResourcePolicy>();
            view->setProperty("resourcePolicy", QVariant::fromValue(policy.get()));
            QVERIFY(images().isEmpty());
            const QList<QUrl> roots{QUrl::fromLocalFile(temp.path())};
            policy->setAllowedFileRoots(roots);
            QTRY_COMPARE(images().value(0).size(), QSizeF(120, 60));
            QTRY_VERIFY(!colorBounds(view, Qt::green).isEmpty());
            const auto original = surface->snapshot();
            QCOMPARE(original->blocks.size(), 4);
            QCOMPARE(content(view), original->blocks.at(1).rect.height()
                     + original->blocks.last().rect.height() + 60 + 16);
            view->setWidth(40);
            QTRY_COMPARE(images().value(0).size(), QSizeF(40, 20));
            QVERIFY(content(view) > 20);
            view->setWidth(0);
            QTRY_COMPARE(content(view), 0.);
            view->setWidth(240);
            QTRY_COMPARE(content(view), original->totalHeight);
            policy->setAllowedFileRoots({});
            QTRY_VERIFY(images().isEmpty());
            QCOMPARE(blocksFor(view).value(0).ranges, fallback.ranges);
            policy->setAllowedFileRoots(roots);
            QTRY_COMPARE(images().size(), 1);
            view->setProperty("markdown", "[![](image.png)](outer:link)");
            QTRY_COMPARE(content(view), 60.);
            QTRY_VERIFY(settled(view));
            const QPoint hit(20, 20);
            QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, hit);
            QTRY_COMPARE(links.size(), 1);
            QCOMPARE(links.first().first().toString(), "outer:link");
            QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, QPoint(200, 20));
            QCOMPARE(links.size(), 1);
            QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, hit);
            view->setWidth(10);
            QTRY_COMPARE(images().value(0).width(), 10.);
            QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, hit);
            QCOMPARE(links.size(), 1);
            view->setWidth(240);
            QTRY_COMPARE(images().value(0).width(), 120.);
            QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, hit);
            QTest::mouseMove(&window, hit + QPoint(30, 30));
            QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, hit + QPoint(30, 30));
            QCOMPARE(links.size(), 1);
            view->setProperty("markdown", "# before ![alt](image.png) after\n\n> - ![alt](image.png)![](image.png)");
            QTRY_COMPARE(images().size(), 3);
            QCOMPARE(images()[1].bottom(), images()[2].top());
            policy->setAllowedFileRoots({});
            QTRY_VERIFY(images().isEmpty());
            QCOMPARE(blocksFor(view).first().text, "before alt after");
            QVERIFY(projection(*view->findChild<ViewState *>()).endsWith("alt"));
            policy->setAllowedFileRoots(roots);
            QTRY_COMPARE(images().size(), 3);
            policy.reset();
            QTRY_VERIFY(images().isEmpty());
            auto defaults = view->property("resourcePolicy").value<MarkdownResourcePolicy *>();
            QVERIFY(defaults && defaults->allowedFileRoots().isEmpty() && !defaults->allowQrc());
            defaults->setAllowedFileRoots(roots);
            QTRY_COMPARE(images().size(), 3);
            QVERIFY(QQmlProperty(view, "resourcePolicy", &engine).reset());
            QTRY_VERIFY(images().isEmpty());
            defaults->setAllowedFileRoots(roots);
            view->setProperty("resourcePolicy", QVariant::fromValue<MarkdownResourcePolicy *>(nullptr));
            QTRY_VERIFY(images().isEmpty());
            view->setProperty("markdown", "");
            QTRY_COMPARE(content(view), 0.);
        }
    }
    void linkedImageTouchAndScrolling() {
        QTemporaryDir temp; QImage image(120,300,QImage::Format_RGB32); image.fill(Qt::blue); QVERIFY(image.save(temp.filePath("image.png")));
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.0\nFlickable { width: 180; height: 100; contentHeight: view.contentHeight; clip: true; MarkdownView { id: view; objectName: 'view'; width: 180; markdown: '[![alt](image.png)](image:link)' } }", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString())); std::unique_ptr<QObject> object(component.create());
        auto *host = qobject_cast<QQuickItem *>(object.get()); auto *view = object->findChild<QQuickItem *>("view"); QVERIFY(host); QVERIFY(view);
        QQuickWindow window; window.resize(200,120); host->setParentItem(window.contentItem()); window.show();
        view->setProperty("baseUrl", QUrl::fromLocalFile(temp.filePath("document.md")));
        auto *policy = view->property("resourcePolicy").value<MarkdownResourcePolicy *>(); QVERIFY(policy);
        policy->setAllowedFileRoots({QUrl::fromLocalFile(temp.path())}); QTRY_COMPARE(content(view), 300);
        QSignalSpy activation(view, SIGNAL(linkActivated(QString)));
        auto *device = QTest::createTouchDevice();
        QTest::touchEvent(&window, device).press(0, QPoint(20,20), &window);
        QTest::touchEvent(&window, device).release(0, QPoint(20,20), &window);
        QTRY_COMPARE(activation.size(), 1); QCOMPARE(activation.takeFirst()[0].toString(), "image:link");
        QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, QPoint(20,80));
        QTest::mouseMove(&window, QPoint(20,55), 20); QTest::mouseMove(&window, QPoint(20,20), 20);
        QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, QPoint(20,20));
        QTRY_VERIFY(host->property("contentY").toDouble() > 0); QCOMPARE(activation.size(), 0);
        QVERIFY(QMetaObject::invokeMethod(host, "cancelFlick")); host->setProperty("contentY", 0);
        QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, QPoint(20,20));
        policy->setAllowedFileRoots({}); QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, QPoint(20,20));
        QCOMPARE(activation.size(), 0); QTRY_VERIFY(view->findChild<ResourceController *>()->images().isEmpty());
    }
    void sharedImagePolicy() {
        QTemporaryDir temp; QImage image(80,40,QImage::Format_RGB32); image.fill(Qt::red); QVERIFY(image.save(temp.filePath("image.png")));
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.0\nItem { width: 300; height: 300; MarkdownResourcePolicy { id: p; objectName: \"policy\" } MarkdownView { objectName: \"a\"; width: 150; resourcePolicy: p; markdown: \"![alt](image.png)\" } MarkdownView { objectName: \"b\"; width: 30; resourcePolicy: p; markdown: \"![alt](image.png)\" } }", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString())); std::unique_ptr<QObject> object(component.create());
        QQuickWindow window; window.resize(300,300); qobject_cast<QQuickItem *>(object.get())->setParentItem(window.contentItem()); window.show();
        auto *policy = object->findChild<MarkdownResourcePolicy *>("policy"); QVERIFY(policy);
        auto *a = object->findChild<QQuickItem *>("a"), *b = object->findChild<QQuickItem *>("b"); QVERIFY(a); QVERIFY(b);
        b->setX(160);
        const auto base = QUrl::fromLocalFile(temp.filePath("document.md")); a->setProperty("baseUrl", base); b->setProperty("baseUrl", base);
        policy->setAllowedFileRoots({QUrl::fromLocalFile(temp.path())});
        QTRY_VERIFY(!colorBounds(a, Qt::red).isEmpty()); QTRY_VERIFY(!colorBounds(b, Qt::red).isEmpty());
        QTRY_COMPARE(content(a), 40); QTRY_COMPARE(content(b), 15);
        a->setProperty("baseUrl", QUrl()); QTRY_VERIFY(colorBounds(a, Qt::red).isEmpty()); QVERIFY(!colorBounds(b, Qt::red).isEmpty());
        policy->setAllowedFileRoots({}); QTRY_VERIFY(colorBounds(b, Qt::red).isEmpty());
    }
    void initTestCase() {
#ifdef QMARKDOWN_VIEWER_SOURCE
        qml_register_types_QMarkdownViewer_Tools();
#endif
    }
    void init() {
        QTest::failOnWarning();
        savedApplicationFont = QGuiApplication::font();
        QFont font = savedApplicationFont; font.setPixelSize(16);
        QGuiApplication::setFont(font);
    }
    void cleanup() { QGuiApplication::setFont(savedApplicationFont); }
    void linkInteraction_data()
    {
        QTest::addColumn<QString>("source");
        QTest::addColumn<QString>("destination");
        QTest::newRow("paragraph") << "[**link** `code`](custom:x&amp;y)" << "custom:x&y";
        QTest::newRow("heading") << "# [link](#part)" << "#part";
        QTest::newRow("nested") << "> - [link](../relative)" << "../relative";
        QTest::newRow("empty") << "[link]()" << "";
        QTest::newRow("autolink") << "<https://example.invalid/path>" << "https://example.invalid/path";
        QTest::newRow("image-in-link") << "[![link](https://example.invalid/img)](outer)" << "outer";
    }
    void linkInteraction()
    {
        QFETCH(QString, source); QFETCH(QString, destination);
        QQmlEngine engine;
        RequestFactory factory; engine.setNetworkAccessManagerFactory(&factory);
        QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.0\nMarkdownView { width: 250 }", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        QQuickWindow window; window.resize(300, 300); view->setParentItem(window.contentItem()); window.show();
        QVERIFY(QTest::qWaitForWindowExposed(&window));
        view->setProperty("markdown", source);
        QTRY_VERIFY(settled(view));
        QSignalSpy activation(view, SIGNAL(linkActivated(QString))); QVERIFY(activation.isValid());
        QPoint point;
        auto surface = surfaceFor(view);
        {
            const auto fragments = surface->snapshot()->fragments.value(0);
            QVERIFY(!fragments.isEmpty());
            point = surface->mapToScene(fragments.first().center()).toPoint();
            QCOMPARE(surface->linkAt(view, view->mapFromScene(point)), 0);
        }
        QTest::mouseMove(&window, QPoint(240, 250));
        QTest::mouseMove(&window, point);

        QTRY_COMPARE(window.cursor().shape(), Qt::PointingHandCursor);
        QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, point);
        QCOMPARE(activation.size(), 1); QCOMPARE(activation.takeFirst()[0].toString(), destination);
        QTest::mouseClick(&window, Qt::RightButton, Qt::NoModifier, point);
        QCOMPARE(activation.size(), 0);
        QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, point);
        QTest::mouseMove(&window, point + QPoint(80, 50));
        QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, point);
        QCOMPARE(activation.size(), 0);
        QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, QPoint(240, 10));
        QCOMPARE(activation.size(), 0);
        QTest::mouseMove(&window, QPoint(240, 10));

        QTRY_COMPARE(window.cursor().shape(), Qt::ArrowCursor);
        auto *device = QTest::createTouchDevice();
        QTest::touchEvent(&window, device).press(0, point, &window);
        QTest::touchEvent(&window, device).release(0, point, &window);
        QTRY_COMPARE(activation.size(), 1); QCOMPARE(activation.takeFirst()[0].toString(), destination);
        QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, point);
        view->setProperty("markdown", "[replacement](other)");
        QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, point);
        QCOMPARE(activation.size(), 0);
        QTRY_VERIFY(settled(view));

        QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, point);
        view->setProperty("markdown", "");
        QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, point);
        QCOMPARE(activation.size(), 0);
        QCOMPARE(factory.requests, 0);
    }
    void inactiveLinksAndScrolling()
    {
        QQmlEngine engine; RequestFactory factory; engine.setNetworkAccessManagerFactory(&factory);
        QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.0\n"
                          "Flickable { width: 240; height: 100; contentHeight: view.contentHeight; clip: true; "
                          "MarkdownView { id: view; objectName: 'view'; width: 240 } }", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *host = qobject_cast<QQuickItem *>(object.get()); QVERIFY(host);
        auto *view = host->findChild<QQuickItem *>("view"); QVERIFY(view);
        QQuickWindow window; window.resize(300, 200); host->setParentItem(window.contentItem()); window.show();
        QSignalSpy activation(view, SIGNAL(linkActivated(QString)));
        const QStringList inertSources = {"ordinary text", "![**image** [inner](inert)](https://example.invalid/image)",
                                         "`[code](inert)`", "    [code](inert)", "<a href='inert'>HTML</a>"};
        for (const auto &source : inertSources) {
            view->setProperty("markdown", source);
            QTRY_VERIFY(settled(view));
            QTRY_VERIFY(content(view) > 0);
            QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, QPoint(10, 10));
            QCOMPARE(activation.size(), 0);
        }
        view->setProperty("markdown", "[" + QString("scrolling link words ").repeated(80) + "](scroll:link)");
        QTRY_VERIFY(settled(view));
         QTRY_VERIFY(content(view) > 100);
        QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, QPoint(20, 80));
        QTest::mouseMove(&window, QPoint(20, 55), 20);
        QTest::mouseMove(&window, QPoint(20, 20), 20);
        QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, QPoint(20, 20));
        QTRY_VERIFY(host->property("contentY").toDouble() > 0);
        QCOMPARE(activation.size(), 0);
        QCOMPARE(factory.requests, 0);
    }
    void linkHitBoundariesAndLiveHover()
    {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.0\nMarkdownView { width: 240 }", {});
        std::unique_ptr<QObject> object(component.create());
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        QQuickWindow window; window.resize(300, 200); view->setParentItem(window.contentItem()); window.show();
        view->setProperty("markdown", "[abc  \ndef](one)[ghi](one)");
        {
            auto surface = surfaceFor(view);
            QTRY_VERIFY(settled(view));
            auto frame = surface->snapshot();
            const auto fragments = frame->fragments.value(0);
            QCOMPARE(fragments.size(), 2);
            const auto first = fragments.first();
            const auto second = fragments.last();
            const auto boundary = second.right();
            auto hit = [&](qreal x, qreal y) { return surface->linkAt(view, {x, y}); };
            QCOMPARE(hit(-.1, first.center().y()), -1);
            QCOMPARE(hit(.1, first.center().y()), 0);
            QCOMPARE(hit(first.right() + .1, first.center().y()), -1);
            QCOMPARE(hit(1, -.1), -1);
            QCOMPARE(hit(boundary - .1, second.center().y()), 0);
            QCOMPARE(hit(boundary + .1, second.center().y()), 1);
            QSignalSpy activation(view, SIGNAL(linkActivated(QString)));
            QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier,
                              QPointF(boundary + 2, second.center().y()).toPoint());
            QCOMPARE(activation.size(), 1);
            QCOMPARE(activation.first().first().toString(), "one");
            view->setProperty("markdown", "[abc](one) plain");
            QTRY_VERIFY(settled(view));
            QTest::mouseMove(&window, QPoint(70, 8));
            QTRY_COMPARE(window.cursor().shape(), Qt::ArrowCursor);
            auto style = view->property("style").value<MarkdownStyle *>();
            const auto original = style->bodyFont();
            auto large = original;
            large.setPointSizeF(45);
            style->setBodyFont(large);
            QTRY_COMPARE(window.cursor().shape(), Qt::PointingHandCursor);
            style->setBodyFont(original);
            QTRY_COMPARE(window.cursor().shape(), Qt::ArrowCursor);
        }
    }
    void linkStyleLifecycle()
    {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.0\n"
                          "Item { MarkdownStyle { id: shared; objectName: 'shared' } "
                          "MarkdownStyle { id: other; objectName: 'other'; linkColor: '#112233'; linkUnderline: false } "
                          "MarkdownView { objectName: 'a'; width: 200; markdown: '[alpha](x)'; style: shared } "
                          "MarkdownView { objectName: 'b'; width: 200; markdown: '[beta](x)'; style: shared } }", {});
        std::unique_ptr<QObject> object(component.create());
        auto *host = qobject_cast<QQuickItem *>(object.get()); QVERIFY(host);
        auto *a = host->findChild<QQuickItem *>("a"), *b = host->findChild<QQuickItem *>("b");
        auto *shared = host->findChild<MarkdownStyle *>("shared"), *other = host->findChild<MarkdownStyle *>("other");
        QVERIFY(a && b && shared && other);
        QQuickWindow window; host->setParentItem(window.contentItem()); window.show();
        b->setY(60);
        window.resize(300, 160);
        {
            QTRY_VERIFY(settled(a) && settled(b));
            shared->setLinkColor(QColor("#998877"));
            shared->setLinkUnderline(false);
            for (auto *view : {a, b}) {
                QTRY_VERIFY(!colorBounds(view, QColor("#998877")).isEmpty());
                QVERIFY(!view->property("style").value<MarkdownStyle *>()->linkUnderline());
            }
            a->setProperty("style", QVariant::fromValue(other));
            QTRY_VERIFY(!colorBounds(a, QColor("#112233")).isEmpty());
            delete other;
            QTRY_VERIFY(!colorBounds(a, QColor("#0066cc")).isEmpty());
            QVERIFY(a->property("style").value<MarkdownStyle *>()->linkUnderline());
            delete shared;
            QTRY_VERIFY(!colorBounds(b, QColor("#0066cc")).isEmpty());
            QVERIFY(b->property("style").value<MarkdownStyle *>()->linkUnderline());
        }
    }
    void paddedCodePointerInteraction()
    {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.6\nMarkdownView { width: 180; markdown: 'before [`long code words`](host:code) after' }", {});
        std::unique_ptr<QObject> object(component.create());
        auto *view=qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        QQuickWindow window; window.resize(300,300); view->setParentItem(window.contentItem()); window.show();
        {
            auto surface = surfaceFor(view);
            QTRY_VERIFY(settled(view));
            auto style = view->property("style").value<MarkdownStyle *>();
            QCOMPARE(style->inlineCode()->horizontalPadding(), 4.);
            QCOMPARE(style->inlineCode()->verticalPadding(), 2.);
            const auto fragments = surface->snapshot()->fragments.value(0);
            QVERIFY(!fragments.isEmpty());
            QSignalSpy activated(view, SIGNAL(linkActivated(QString)));
            for (const auto &rect : fragments) {
                for (qreal x : {rect.left() + 1, rect.right() - 1}) {
                    auto point = surface->mapToScene({x, rect.center().y()}).toPoint();
                    QTest::mouseMove(&window, point);
                    QTRY_COMPARE(window.cursor().shape(), Qt::PointingHandCursor);
                    QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, point);
                    QCOMPARE(activated.size(), 1);
                    QCOMPARE(activated.takeFirst()[0].toString(), "host:code");
                }
            }
            const auto point = surface->mapToScene(fragments.first().center()).toPoint();
            QTest::mousePress(&window, Qt::LeftButton, Qt::NoModifier, point);
            QTest::mouseMove(&window, point + QPoint(60, 50));
            QTest::mouseRelease(&window, Qt::LeftButton, Qt::NoModifier, point + QPoint(60, 50));
            QCOMPARE(activated.size(), 0);
            style->inlineCode()->setHorizontalPadding(12);
            QTRY_VERIFY(surface->snapshot()->fragments.value(0) != fragments);
            style->inlineCode()->resetHorizontalPadding();
            QTRY_COMPARE(surface->snapshot()->fragments.value(0), fragments);
        }
    }
    void linkLayout_data()
    {
        QTest::addColumn<bool>("points");
        QTest::newRow("pixels") << false;
        QTest::newRow("points") << true;
    }
    void linkLayout()
    {
        QFETCH(bool, points);
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.0\nMarkdownView { width: 110 }", {});
        std::unique_ptr<QObject> object(component.create());
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        QQuickWindow window; view->setParentItem(window.contentItem()); window.show();
        auto *style = view->property("style").value<MarkdownStyle *>(); QVERIFY(style);
        // This test deliberately verifies the historical zero-padding cursor geometry.
        style->inlineCode()->setHorizontalPadding(0); style->inlineCode()->setVerticalPadding(0);
        auto font = style->bodyFont();
        if (points) font.setPointSizeF(13.25); else font.setPixelSize(18);
        style->setBodyFont(font);
        view->setProperty("markdown", QString::fromUtf8("plain [**long** *link* `code` אבג 😀 more words](one)[next](one)"));
        window.resize(300, 500);
        {
            auto surface = surfaceFor(view);
            QTRY_VERIFY(settled(view));
            const auto block = blocksFor(view).value(0);
            QCOMPARE(block.links.size(), 2);
            auto check = [&] {
                const auto frame = surface->snapshot();
                QCOMPARE(frame->blocks.size(), 1);
                const auto &geometry = frame->blocks.first();
                QVERIFY(geometry.lines.size() > 1);
                QVERIFY(!geometry.cells.isEmpty());
                for (const auto &cell : geometry.cells) {
                    if (cell.rect.width() < .1) continue;
                    int expected = -1;
                    for (const auto &link : block.links)
                        if (link.start <= cell.start && cell.start < link.start + link.length)
                            expected = link.logicalId;
                    QCOMPARE(surface->linkAt(view, cell.rect.center()), expected);
                }
                for (const auto &line : geometry.lines)
                    QCOMPARE(surface->linkAt(view, {view->width() + 10, (line.top + line.bottom) / 2}), -1);
            };
            check();
            int flags = 0;
            for (const auto &range : block.ranges) flags |= range.flags;
            QVERIFY(flags & QMarkdownPrivate::Emphasis);
            QVERIFY(flags & QMarkdownPrivate::Strong);
            QVERIFY(flags & QMarkdownPrivate::Code);
            QTRY_VERIFY(!colorBounds(view, style->linkColor()).isEmpty());
            style->setLinkColor(QColor("#cc3322"));
            style->setLinkUnderline(false);
            QTRY_VERIFY(!colorBounds(view, QColor("#cc3322")).isEmpty());
            view->setWidth(240);
            QTRY_COMPARE(surface->snapshot()->blocks.value(0).rect.width(), 240.);
            QTRY_VERIFY(settled(view));
            check();
            QSignalSpy colorSpy(style, &MarkdownStyle::linkColorChanged);
            QSignalSpy underlineSpy(style, &MarkdownStyle::linkUnderlineChanged);
            style->setLinkColor(style->linkColor());
            style->setLinkUnderline(false);
            QCOMPARE(colorSpy.size(), 0);
            QCOMPARE(underlineSpy.size(), 0);
            style->restoreDefaults();
            QCOMPARE(style->linkColor(), QColor("#0066cc"));
            QVERIFY(style->linkUnderline());
            QCOMPARE(colorSpy.size(), 1);
            QCOMPARE(underlineSpy.size(), 1);
        }
    }
    void applicationTypography_data()
    {
        QTest::addColumn<bool>("pixels");
        QTest::newRow("pixels") << true;
        QTest::newRow("fractional-points") << false;
    }
    void applicationTypography()
    {
        QFETCH(bool, pixels);
        QFont application = QGuiApplication::font();
        if (pixels) application.setPixelSize(13);
        else application.setPointSizeF(10.25);
        application.setWeight(QFont::Black);
        QGuiApplication::setFont(application);
        MarkdownStyle style;
        QCOMPARE(style.bodyFont().weight(), QFont::Normal);
        QCOMPARE(style.bodyFont().pixelSize(), application.pixelSize());
        QCOMPARE(style.bodyFont().pointSizeF(), application.pointSizeF());
        const qreal ratios[] = {2, 1.75, 1.5, 1.25, 1.125, 1};
        const QFont headings[] = {style.h1Font(), style.h2Font(), style.h3Font(),
                                  style.h4Font(), style.h5Font(), style.h6Font()};
        for (int i = 0; i < 6; ++i) {
            QCOMPARE(headings[i].weight(), QFont::Bold);
            if (pixels) QCOMPARE(headings[i].pixelSize(), qRound(13 * ratios[i]));
            else QCOMPARE(headings[i].pointSizeF(), 10.25 * ratios[i]);
        }
        QCOMPARE(style.codeBlockFont().pixelSize(), application.pixelSize());
        QCOMPARE(style.codeBlockFont().pointSizeF(), application.pointSizeF());
        QCOMPARE(style.codeBlockFont().weight(), QFont::Normal);
        QCOMPARE(style.codeBlockFont().family(), QFontDatabase::systemFont(QFontDatabase::FixedFont).family());
        for (const auto &block : {style.bodyFont(), style.h1Font()}) {
            const auto code = style.inlineCodeFont().resolve(block);
            QCOMPARE(code.pixelSize(), block.pixelSize());
            QCOMPARE(code.pointSizeF(), block.pointSizeF());
        }
        const auto snapshot = style.bodyFont();
        QSignalSpy changes(&style, &MarkdownStyle::bodyFontChanged);
        QFont edited = snapshot; edited.setPointSizeF(23.75);
        style.setBodyFont(edited); style.setBodyFont(edited);
        QCOMPARE(changes.count(), 1);
        QCOMPARE(style.h1Font(), headings[0]);
        QCOMPARE(style.codeBlockFont().pointSizeF(), application.pointSizeF());
        QCOMPARE(style.codeBlockFont().pixelSize(), application.pixelSize());
        edited.setPixelSize(27); style.setBodyFont(edited);
        QCOMPARE(changes.count(), 2);
        application.setPointSizeF(41); QGuiApplication::setFont(application);
        style.restoreDefaults();
        QCOMPARE(style.bodyFont(), snapshot);
        QCOMPARE(changes.count(), 3);
        MarkdownStyle fresh;
        QCOMPARE(fresh.bodyFont().pointSizeF(), 41.0);
    }
    void nativePointLayout_data()
    {
        QTest::addColumn<qreal>("points");
        QTest::newRow("eighth") << qreal(13.125);
        QTest::newRow("quarter") << qreal(13.25);
        QTest::newRow("near-half") << qreal(13.49);
    }
    void nativePointLayout()
    {
        QFETCH(qreal, points);
        QFont application = QGuiApplication::font(); application.setPointSizeF(points);
        QGuiApplication::setFont(application);
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown\nMarkdownView { width: 150; markdown: 'same words wrap over several lines here\\n\\n*same words wrap over several lines here*' }", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        QQuickWindow window; view->setParentItem(window.contentItem()); window.show();
        window.resize(200, 600);
        {
            auto surface = surfaceFor(view);
            // Use the same glyphs without emphasis to isolate point-size rounding.
            view->setProperty("markdown", "same words wrap over several lines here\n\nsame words wrap over several lines here");
            QTRY_VERIFY(settled(view));
            auto original = surface->snapshot();
            QCOMPARE(original->blocks.size(), 2);
            const auto &first = original->blocks.first();
            const auto &last = original->blocks.last();
            QCOMPARE(first.rect.height(), last.rect.height());
            QCOMPARE(first.natural.width(), last.natural.width());
            auto style = view->property("style").value<MarkdownStyle *>();
            auto edited = style->bodyFont();
            edited.setPointSizeF(24.75);
            style->setBodyFont(edited);
            QTRY_VERIFY(settled(view));
            const auto enlarged = surface->snapshot();
            QVERIFY(enlarged->totalHeight > original->totalHeight);
            edited.setPointSizeF(25);
            style->setBodyFont(edited);
            QTRY_VERIFY(settled(view));
            QCOMPARE(surface->snapshot()->totalHeight, enlarged->totalHeight);
            edited.setPointSizeF(points);
            style->setBodyFont(edited);
            QTRY_VERIFY(settled(view));
            QCOMPARE(style->bodyFont().pointSizeF(), points);
            QCOMPARE(surface->snapshot()->totalHeight, original->totalHeight);
        }
    }
    void pointRenderingAndRuntimeUnits()
    {
        QFont application = QGuiApplication::font(); application.setPointSizeF(13.25);
        QGuiApplication::setFont(application);
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData(
            "import QtQuick\nimport QMarkdown\n"
            "Item { width: 250; height: 600\n"
            " MarkdownStyle { id: shared; objectName: 'shared'; bodyFont.pointSize: 13.25; h1Font.pointSize: 19.5 }\n"
            " MarkdownView { id: a; objectName: 'a'; width: 180; style: shared; markdown: 'same words wrap over several lines here\\n\\n*same words wrap over several lines here*\\n\\n# `heading`\\n\\n`body`' }\n"
            " MarkdownView { objectName: 'b'; width: 180; style: shared; markdown: a.markdown }\n"
            " function points() { shared.bodyFont.pointSize = 24.75 }\n"
            " function pixels() { shared.bodyFont.pixelSize = 12 }\n"
            " MarkdownStyle { id: other; objectName: 'pointReplacement'; bodyFont.pointSize: 17.5 }\n"
            " function replace() { a.style = other }\n"
            " function reset() { a.style = null }\n"
            "}", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *host = qobject_cast<QQuickItem *>(object.get()); QVERIFY(host);
        auto *a = host->findChild<QQuickItem *>("a");
        auto *b = host->findChild<QQuickItem *>("b");
        auto *style = host->findChild<MarkdownStyle *>("shared"); QVERIFY(a && b && style);
        QQuickWindow window; host->setParentItem(window.contentItem()); window.show();
        window.resize(460, 660);
        b->setX(220);
        auto surface = surfaceFor(a);
        {
            QTRY_VERIFY(settled(a) && settled(b));
            const auto layout = surface->snapshot();
            QCOMPARE(layout->blocks.size(), 4);
            QCOMPARE(content(a), content(b));
            QCOMPARE(style->h1Font().pointSizeF(), 19.5);
            QCOMPARE(style->bodyFont().pointSizeF(), 13.25);
            QVERIFY(layout->blocks.at(2).rect.height() > layout->blocks.at(3).rect.height());
        }
        const auto initial = content(a);
        QSignalSpy notifications(style, &MarkdownStyle::bodyFontChanged);
        QVERIFY(QMetaObject::invokeMethod(host, "points"));
        QTRY_VERIFY(content(a) > initial); QTRY_COMPARE(content(a), content(b));
        QCOMPARE(style->bodyFont().pointSizeF(), 24.75);
        QCOMPARE(style->bodyFont().pixelSize(), -1);
        QCOMPARE(notifications.count(), 1);
        QTest::ignoreMessage(QtWarningMsg, "Both point size and pixel size set. Using pixel size.");
        QVERIFY(QMetaObject::invokeMethod(host, "pixels"));
        QTRY_VERIFY(content(a) < initial); QTRY_COMPARE(content(a), content(b));
        QCOMPARE(style->bodyFont().pixelSize(), 12);
        QCOMPARE(style->bodyFont().pointSizeF(), -1.0);
        QCOMPARE(notifications.count(), 2);
        QTest::ignoreMessage(QtWarningMsg, "Both point size and pixel size set. Using pixel size.");
        QVERIFY(QMetaObject::invokeMethod(host, "points"));
        QCOMPARE(style->bodyFont().pixelSize(), 12);
        QCOMPARE(notifications.count(), 2);
        QFont whole = style->bodyFont(); whole.setPointSizeF(31.5);
        style->setBodyFont(whole);
        QTRY_VERIFY(content(a) > initial);
        // Screen/DPI notifications must invalidate cached private layouts.
        QTRY_VERIFY(settled(a));
        QSignalSpy layoutChanges(surface, &QMarkdownPrivate::DocumentSurface::statusChanged);
        QVERIFY(QMetaObject::invokeMethod(window.screen(), "logicalDotsPerInchChanged", Q_ARG(qreal, window.screen()->logicalDotsPerInch())));
        QTRY_VERIFY(layoutChanges.count() > 0);
        QVERIFY(QMetaObject::invokeMethod(host, "reset"));
        QTRY_COMPARE(a->property("style").value<QObject *>()->property("bodyFont").value<QFont>().pointSizeF(), 13.25);
        QTRY_VERIFY(content(a) < content(b));
        QVERIFY(QMetaObject::invokeMethod(host, "replace"));
        QTRY_COMPARE(a->property("style").value<QObject *>()->property("bodyFont").value<QFont>().pointSizeF(), 17.5);
        delete host->findChild<MarkdownStyle *>("pointReplacement");
        QTRY_COMPARE(a->property("style").value<QObject *>()->property("bodyFont").value<QFont>().pointSizeF(), 13.25);
        const auto beforeScreenChange = layoutChanges.count();
        QVERIFY(QMetaObject::invokeMethod(&window, "screenChanged", Q_ARG(QScreen *, window.screen())));
        QTRY_VERIFY(layoutChanges.count() > beforeScreenChange);

    }
    void containerLayoutAndStyle()
    {
        RequestFactory factory;
        QQmlEngine engine; engine.setNetworkAccessManagerFactory(&factory);
        QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.0\nMarkdownView { width: 280 }", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        auto *style = view->property("style").value<QObject *>(); QVERIFY(style);
        QQuickWindow window; view->setParentItem(window.contentItem()); window.resize(400, 600); window.show();
        {
            auto surface = surfaceFor(view);
            auto paragraphs = [&] {
                QList<QRectF> rows;
                if (surface->snapshot())
                    for (const auto &g : surface->snapshot()->blocks)
                        if (g.kind == QMarkdownPrivate::PresentationKind::Paragraph) rows.append(g.rect);
                return rows;
            };
            const auto body = style->property("bodyFont").value<QFont>();
            view->setProperty("markdown", "9) first\n10) second");
            QTRY_VERIFY(settled(view));
            auto rows = paragraphs();
            QCOMPARE(rows.size(), 2);
            QCOMPARE(rows[1].top(), rows[0].bottom());
            const auto list = blocksFor(view).value(0);
            QCOMPARE(list.start, 9);
            QCOMPARE(list.delimiter, u')');
            QCOMPARE(rows[0].x(), qMax(24., QFontMetricsF(body).horizontalAdvance("10)") + 8));
            auto larger = body;
            larger.setPointSizeF(30);
            style->setProperty("bodyFont", larger);
            QTRY_COMPARE(paragraphs().value(0).x(), QFontMetricsF(larger).horizontalAdvance("10)") + 8);
            style->setProperty("bodyFont", body);
            view->setProperty("markdown", "- first\n\n- second");
            QTRY_VERIFY(settled(view));
            rows = paragraphs();
            QCOMPARE(rows.size(), 2);
            QCOMPARE(rows[1].top(), rows[0].bottom() + 8);
            view->setProperty("markdown", "- outer\n  - nestedA\n\n  - nestedB\n- end");
            QTRY_VERIFY(settled(view));
            rows = paragraphs();
            QCOMPARE(rows.size(), 4);
            QCOMPARE(rows[2].top(), rows[1].bottom() + 8);
            QVERIFY(rows[1].x() > rows[0].x());
            view->setProperty("markdown", "> quoted\n>\n> another");
            QTRY_VERIFY(settled(view));
            rows = paragraphs();
            QCOMPARE(rows.size(), 2);
            QCOMPARE(rows[1].top(), rows[0].bottom() + 8);
            QCOMPARE(rows[0].x(), 16.);
            QSignalSpy indent(style, SIGNAL(quoteIndentChanged()));
            QSignalSpy thickness(style, SIGNAL(quoteRuleThicknessChanged()));
            QSignalSpy listIndent(style, SIGNAL(listIndentChanged()));
            QSignalSpy color(style, SIGNAL(quoteRuleColorChanged()));
            style->setProperty("quoteIndent", 32);
            style->setProperty("quoteIndent", 32);
            QCOMPARE(indent.count(), 1);
            QTRY_COMPARE(paragraphs().value(0).x(), 32.);
            const QColor ink("#abcdef");
            style->setProperty("quoteRuleThickness", 4);
            style->setProperty("quoteRuleColor", ink);
            QCOMPARE(thickness.count(), 1);
            QCOMPARE(color.count(), 1);
            QTRY_COMPARE(colorBounds(view, ink).width(), 4.);
            QVERIFY(qAbs(colorBounds(view, ink).height() - content(view)) < 1.);
            style->setProperty("quoteIndent", qQNaN());
            style->setProperty("quoteIndent", qQNaN());
            QCOMPARE(indent.count(), 2);
            QTRY_COMPARE(paragraphs().value(0).x(), 16.);
            style->setProperty("quoteRuleThickness", -2);
            QTRY_VERIFY(colorBounds(view, ink).isEmpty());
            style->setProperty("quoteRuleThickness", qInf());
            QTRY_COMPARE(colorBounds(view, ink).width(), 2.);
            view->setWidth(1);
            QTRY_COMPARE(paragraphs().value(0).width(), 1.);
            QTRY_VERIFY(colorBounds(view, ink).isEmpty());
            view->setWidth(0);
            QTRY_COMPARE(content(view), 0.);
            view->setWidth(280);
            view->setProperty("markdown", ">");
            QTRY_COMPARE(content(view), QFontMetricsF(body).height());
            view->setProperty("markdown", "-\n-");
            QTRY_COMPARE(content(view), 2 * QFontMetricsF(body).height());
            view->setProperty("markdown", ">\n\n-\n- > nested\n  > - item");
            QTRY_VERIFY(settled(view));
            QVERIFY(projection(*view->findChild<ViewState *>()).contains("nested"));
            style->setProperty("listIndent", 50);
            style->setProperty("listIndent", 50);
            QCOMPARE(listIndent.count(), 1);
            view->setWidth(2);
            QTRY_VERIFY(content(view) > 0);
            view->setWidth(280);
            view->setProperty("markdown", "- **one**  \n  two\n- ![*image*](https://example.invalid/x)\n\n> [link](https://example.invalid)");
            QTRY_VERIFY(settled(view));
            QCOMPARE(paragraphs().size(), 3);
            QVERIFY(paragraphs().first().height() > QFontMetricsF(body).height());
            QVERIFY(!surface->snapshot()->fragments.isEmpty());
            QCOMPARE(factory.requests, 0);
            view->setProperty("markdown", "replacement");
            QTRY_VERIFY(settled(view));
            QCOMPARE(paragraphs().size(), 1);
            QTRY_VERIFY(colorBounds(view, ink).isEmpty());
            view->setProperty("markdown", "");
            QTRY_COMPARE(content(view), 0.);
            view->setProperty("markdown", "> first\n>\n> second");
            auto shared = std::make_unique<MarkdownStyle>();
            shared->setQuoteIndent(48);
            shared->setQuoteRuleThickness(5);
            shared->setQuoteRuleColor(ink);
            std::unique_ptr<QQuickItem> other(qobject_cast<QQuickItem *>(component.create()));
            QVERIFY(other);
            window.resize(600, 600);
            other->setParentItem(window.contentItem());
            other->setX(300);
            other->setProperty("markdown", "> other");
            view->setProperty("style", QVariant::fromValue(shared.get()));
            other->setProperty("style", QVariant::fromValue(shared.get()));
            QTRY_COMPARE(paragraphs().value(0).x(), 48.);
            QTRY_COMPARE(colorBounds(other.get(), ink).width(), 5.);
            shared->setQuoteRuleThickness(7);
            QTRY_COMPARE(colorBounds(view, ink).width(), 7.);
            QTRY_COMPARE(colorBounds(other.get(), ink).width(), 7.);
            QVERIFY(QQmlProperty(view, "style", &engine).reset());
            QTRY_COMPARE(paragraphs().value(0).x(), 16.);
            QTRY_VERIFY(colorBounds(view, ink).isEmpty());
            shared.reset();
            QTRY_VERIFY(colorBounds(other.get(), ink).isEmpty());
            QCOMPARE(other->property("style").value<MarkdownStyle *>()->listIndent(), 24.);
        }
    }
    void leafLayoutAndStyle()
    {
        RequestFactory factory;
        QQmlEngine engine; engine.setNetworkAccessManagerFactory(&factory);
        QQmlComponent component(&engine);
        component.setData(
            "import QtQuick\nimport QMarkdown 1.0\n"
            "Item { MarkdownStyle { id: shared; objectName: 'shared' }"
            " MarkdownStyle { id: other; objectName: 'other'; thematicBreakThickness: 9 }"
            " MarkdownView { objectName: 'a'; width: 240; style: shared }"
            " MarkdownView { objectName: 'b'; width: 240; style: shared } }", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *host = qobject_cast<QQuickItem *>(object.get()); QVERIFY(host);
        auto *a = host->findChild<QQuickItem *>("a"); auto *b = host->findChild<QQuickItem *>("b");
        auto *shared = host->findChild<QObject *>("shared"); auto *other = host->findChild<QObject *>("other");
        QVERIFY(a && b && shared && other);
        const QString source = "Title\n===\n*Second*\n---\n***\n    <b> &amp; [x](https://example.invalid) ![x](https://example.invalid/x)  \n\n      residual\n\n___\nafter";
        a->setProperty("markdown", source); b->setProperty("markdown", source);
        QQuickWindow window; host->setParentItem(window.contentItem()); window.resize(600, 600); window.show();
        {
            auto surface = surfaceFor(a);
            b->setX(300);
            QTRY_VERIFY(settled(a) && settled(b));
            const auto layout = surface->snapshot();
            QCOMPARE(layout->blocks.size(), 6);
            const auto blocks = blocksFor(a);
            QCOMPARE(blocks.value(0).text, "Title");
            QCOMPARE(blocks.value(0).level, 1);
            QCOMPARE(blocks.value(1).text, "Second");
            QCOMPARE(blocks.value(1).level, 2);
            QCOMPARE(layout->blocks[3].source, "<b> &amp; [x](https://example.invalid) ![x](https://example.invalid/x)  \n\n  residual\n");
            for (int i : {2, 4}) {
                QCOMPARE(layout->blocks[i].kind, QMarkdownPrivate::PresentationKind::ThematicBreak);
                QCOMPARE(layout->blocks[i].rect.size(), QSizeF(240, 1));
            }
            for (int i = 1; i < layout->blocks.size(); ++i)
                QCOMPARE(layout->blocks[i].rect.top(), layout->blocks[i - 1].rect.bottom() + 8);
            QCOMPARE(content(a), layout->blocks.last().rect.bottom());
            const auto initial = content(a);
            a->setWidth(90);
            QTRY_VERIFY(content(a) > initial);
            QTRY_COMPARE(surface->snapshot()->blocks.value(2).rect.width(), 90.);
            a->setWidth(240);
            QTRY_COMPARE(content(a), initial);
            QSignalSpy thickness(shared, SIGNAL(thematicBreakThicknessChanged()));
            QSignalSpy colors(shared, SIGNAL(thematicBreakColorChanged()));
            for (int i = 0; i < 2; ++i) {
                shared->setProperty("thematicBreakThickness", 4.5);
                shared->setProperty("thematicBreakColor", QColor("#123456"));
            }
            QTRY_COMPARE(content(a), initial + 7);
            QTRY_COMPARE(content(b), content(a));
            QTRY_COMPARE(colorBounds(a, QColor("#123456")).width(), 240.);
            QCOMPARE(thickness.size(), 1);
            QCOMPARE(colors.size(), 1);
            for (const auto value : {-1., 0., qInf(), -qInf(), qQNaN()}) {
                shared->setProperty("thematicBreakThickness", value);
                QTRY_COMPARE(content(a), std::isfinite(value) ? initial - 18 : initial);
            }
            const auto notifications = thickness.size();
            shared->setProperty("thematicBreakThickness", qQNaN());
            QCOMPARE(thickness.size(), notifications);
            a->setProperty("style", QVariant::fromValue(other));
            QTRY_COMPARE(content(a), initial + 16);
            shared->setProperty("thematicBreakThickness", 2);
            QTRY_COMPARE(content(b), initial + 2);
            QCOMPARE(content(a), initial + 16);
            delete other;
            QTRY_COMPARE(content(a), initial);
            auto defaults = a->property("style").value<MarkdownStyle *>();
            defaults->setThematicBreakThickness(7);
            defaults->setThematicBreakColor(Qt::red);
            QTRY_COMPARE(content(a), initial + 12);
            QTRY_VERIFY(!colorBounds(a, Qt::red).isEmpty());
            QVERIFY(QQmlProperty(a, "style", &engine).reset());
            QTRY_COMPARE(content(a), initial);
            QCOMPARE(defaults->thematicBreakColor(), QColor("#202020"));
            QSignalSpy activation(a, SIGNAL(linkActivated(QString)));
            QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, layout->blocks[3].rect.center().toPoint());
            QCOMPARE(activation.size(), 0);
            QCOMPARE(factory.requests, 0);
            for (int width : {0, -1}) {
                a->setWidth(width);
                QTRY_COMPARE(content(a), 0.);
                a->setWidth(240);
                QTRY_COMPARE(content(a), initial);
            }
            a->setWidth(0);
            QTRY_COMPARE(content(a), 0.);
            a->setProperty("markdown", "---");
            a->setWidth(240);
            QTRY_COMPARE(content(a), 1.);
            a->setProperty("markdown", "replacement");
            QTRY_COMPARE(blocksFor(a).value(0).text, "replacement");
            a->setProperty("markdown", "");
            QTRY_COMPARE(content(a), 0.);
        }
    }
    void fencedLayoutAndStyle()
    {
        RequestFactory factory;
        QQmlEngine engine; engine.setNetworkAccessManagerFactory(&factory);
        QQmlComponent component(&engine);
        component.setData(
            "import QtQuick\nimport QMarkdown 1.0\n"
            "Item { MarkdownStyle { id: shared; objectName: 'shared' }"
            " MarkdownStyle { id: other; objectName: 'other'; codeBlockFont.pixelSize: 40 }"
            " MarkdownView { objectName: 'a'; width: 240; style: shared }"
            " MarkdownView { objectName: 'b'; width: 240; style: shared }"
            " function editCode() { shared.codeBlockFont.pixelSize = 30; shared.codeBlockColor = '#123456' } }", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *host = qobject_cast<QQuickItem *>(object.get()); QVERIFY(host);
        auto *a = host->findChild<QQuickItem *>("a"); auto *b = host->findChild<QQuickItem *>("b");
        auto *shared = host->findChild<QObject *>("shared"); auto *other = host->findChild<QObject *>("other");
        QVERIFY(a && b && shared && other);
        const QString source = "before\n``` metadata\n<b>*literal* &amp; [x](https://example.invalid) ![x](https://example.invalid/x)\n```\n~~~\n~~~\n```\n\n\n```\n# after";
        a->setProperty("markdown", source); b->setProperty("markdown", source);
        QQuickWindow window; host->setParentItem(window.contentItem()); window.resize(600,600); window.show();
        {
            auto surface = surfaceFor(a);
            b->setX(300);
            QTRY_VERIFY(settled(a) && settled(b));
            const auto layout = surface->snapshot();
            QCOMPARE(layout->blocks.size(), 5);
            QCOMPARE(layout->blocks[1].source, "<b>*literal* &amp; [x](https://example.invalid) ![x](https://example.invalid/x)\n");
            QVERIFY(layout->fragments.isEmpty());
            const auto font = shared->property("codeBlockFont").value<QFont>();
            QCOMPARE(font.pixelSize(), 16);
            QCOMPARE(font.weight(), QFont::Normal);
            QCOMPARE(font.family(), QFontDatabase::systemFont(QFontDatabase::FixedFont).family());
            QCOMPARE(layout->blocks[2].rect.height(), QFontMetricsF(font).height());
            QVERIFY(qAbs(layout->blocks[3].rect.height() - 2 * layout->blocks[2].rect.height()) < 2);
            for (int i = 1; i < layout->blocks.size(); ++i)
                QCOMPARE(layout->blocks[i].rect.top(), layout->blocks[i - 1].rect.bottom() + 8);
            auto body = shared->property("bodyFont").value<QFont>();
            const auto inlineFont = shared->property("inlineCodeFont").value<QFont>();
            auto independent = body;
            independent.setPointSizeF(32);
            shared->setProperty("bodyFont", independent);
            shared->setProperty("inlineCodeFont", independent);
            QTRY_VERIFY(surface->snapshot()->blocks.value(0).rect.height() > layout->blocks[0].rect.height());
            QCOMPARE(surface->snapshot()->blocks.value(1).rect.height(), layout->blocks[1].rect.height());
            shared->setProperty("bodyFont", body);
            shared->setProperty("inlineCodeFont", inlineFont);
            const auto initial = layout->totalHeight;
            QTRY_COMPARE(content(a), initial);
            QSignalSpy activation(a, SIGNAL(linkActivated(QString)));
            QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, QPoint(30, 40));
            QCOMPARE(activation.size(), 0);
            a->setWidth(90);
            QTRY_VERIFY(content(a) > initial);
            a->setWidth(240);
            QTRY_COMPARE(content(a), initial);
            QSignalSpy fonts(shared, SIGNAL(codeBlockFontChanged()));
            QSignalSpy colors(shared, SIGNAL(codeBlockColorChanged()));
            QVERIFY(QMetaObject::invokeMethod(host, "editCode"));
            QTRY_VERIFY(content(a) > initial);
            QTRY_COMPARE(content(a), content(b));
            QCOMPARE(fonts.count(), 1);
            QCOMPARE(colors.count(), 1);
            QCOMPARE(shared->property("bodyFont").value<QFont>(), body);
            QCOMPARE(shared->property("inlineCodeFont").value<QFont>().resolveMask(), inlineFont.resolveMask());
            QTRY_VERIFY(!colorBounds(a, QColor("#123456")).isEmpty());
            a->setProperty("style", QVariant::fromValue(other));
            QTRY_VERIFY(content(a) > content(b));
            const auto replacement = content(a);
            auto changed = font;
            changed.setPointSizeF(16);
            shared->setProperty("codeBlockFont", changed);
            shared->setProperty("codeBlockFont", changed);
            QCOMPARE(fonts.count(), 2);
            QTRY_VERIFY(content(b) < replacement);
            QCOMPARE(content(a), replacement);
            delete other;
            QTRY_COMPARE(content(a), initial);
            delete shared;
            QTRY_COMPARE(content(b), initial);
            auto defaults = a->property("style").value<MarkdownStyle *>();
            defaults->setCodeBlockFont(changed);
            defaults->setCodeBlockColor(Qt::red);
            QTRY_VERIFY(content(a) > initial);
            QVERIFY(QQmlProperty(a, "style", &engine).reset());
            QTRY_COMPARE(content(a), initial);
            QCOMPARE(defaults->codeBlockColor(), QColor("#202020"));
            for (int width : {0, -1}) {
                a->setWidth(width);
                QTRY_COMPARE(content(a), 0.);
            }
            a->setWidth(240);
            QTRY_COMPARE(content(a), initial);
            a->setProperty("markdown", "~~~\nreplacement\n~~~");
            QTRY_COMPARE(surface->snapshot()->blocks.value(0).source, "replacement\n");
            a->setProperty("markdown", "");
            QTRY_COMPARE(content(a), 0.);
            QCOMPARE(factory.requests, 0);
        }
    }
    void inlineCodeFontOverlay()
    {
        QQmlEngine engine;
        QQmlComponent component(&engine);
        component.setData(
            "import QtQuick\nimport QMarkdown\n"
            "MarkdownView { width: 200; function editCode() { style.inlineCodeFont.pixelSize = 23 } function resetCode() { style = null } }", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> view(component.create());
        QVERIFY(view);
        auto *style = view->property("style").value<QObject *>();
        QVERIFY(style);
        const auto initial = style->property("inlineCodeFont").value<QFont>();
        QCOMPARE(initial.family(), QFontDatabase::systemFont(QFontDatabase::FixedFont).family());
        QFont heading;
        heading.setPixelSize(37);
        heading.setWeight(QFont::Black);
        heading.setItalic(true);
        const auto resolved = initial.resolve(heading);
        QCOMPARE(resolved.pixelSize(), 37);
        QCOMPARE(resolved.weight(), QFont::Black);
        QVERIFY(resolved.italic());
        QSignalSpy changes(style, SIGNAL(inlineCodeFontChanged()));
        QVERIFY(changes.isValid());
        QVERIFY(QMetaObject::invokeMethod(view.get(), "editCode"));
        QCOMPARE(style->property("inlineCodeFont").value<QFont>().pixelSize(), 23);
        QCOMPARE(changes.count(), 1);
        QFont custom;
        custom.setFamily("serif");
        custom.setPointSizeF(19);
        QVERIFY(style->setProperty("inlineCodeFont", custom));
        QCOMPARE(style->property("inlineCodeFont").value<QFont>(), custom);
        QCOMPARE(changes.count(), 2);
        QVERIFY(QMetaObject::invokeMethod(view.get(), "resetCode"));
        QCOMPARE(style->property("inlineCodeFont").value<QFont>(), initial);
        QCOMPARE(style->property("inlineCodeFont").value<QFont>().resolveMask(), initial.resolveMask());
        QCOMPARE(changes.count(), 3);
        QFont explicitWeight = initial;
        explicitWeight.setWeight(initial.weight());
        QVERIFY(explicitWeight.resolveMask() != initial.resolveMask());
        QVERIFY(style->setProperty("inlineCodeFont", explicitWeight));
        QCOMPARE(changes.count(), 4);
        QCOMPARE(style->property("inlineCodeFont").value<QFont>().resolve(heading).weight(), initial.weight());
    }
    void combinedFormatsAndLiveRanges()
    {
        QMarkdownPrivate::PreparedTextLayout item;

        QFont body("Noto Sans"); body.setPixelSize(18); item.m_layoutFont = item.layoutFont(body);
        QFont code("Noto Sans Mono"); code.setPixelSize(20); item.m_codeFont = code;
        item.m_text = QString::fromUtf8("a😀b code"); item.m_layoutWidth = 100;
        const auto span = [](int start, int length, int flags = 0) {
            return QVariantMap{{"start", start}, {"length", length}, {"flags", flags}};
        };
        item.m_ranges = {span(1, 2, 1), span(1, 2, 2), span(1, 2, 4)};
        item.m_links = {span(0, 4)}; item.m_linkColor = QColor("#123456");
        item.prepare();
        QVERIFY(item.m_layout); QCOMPARE(item.m_layout->formats().size(), 3);
        const auto combined = item.m_layout->formats()[1];
        QCOMPARE(combined.start, 1); QCOMPARE(combined.length, 2);
        QCOMPARE(combined.format.font().family(), code.family());
        QCOMPARE(combined.format.font().pixelSize(), 20);
        QVERIFY(combined.format.font().italic());
        QCOMPARE(combined.format.font().weight(), QFont::Bold);
        QCOMPARE(combined.format.foreground().color(), QColor("#123456"));
        QVERIFY(combined.format.fontUnderline());
        item.m_ranges = {span(5, 4, 2)}; item.m_links = {span(5, 4)};
        item.m_linkUnderline = false; item.prepare();
        QCOMPARE(item.m_layout->formats().size(), 1);
        const auto replacement = item.m_layout->formats()[0];
        QCOMPARE(replacement.start, 5); QCOMPARE(replacement.length, 4);
        QCOMPARE(replacement.format.font().family(), body.family());
        QVERIFY(!replacement.format.font().italic());
        QCOMPARE(replacement.format.font().weight(), QFont::Bold);
        QVERIFY(!replacement.format.fontUnderline());
        QCOMPARE(replacement.format.foreground().color(), QColor("#123456"));
        item.m_ranges = {}; item.m_links = {}; item.prepare();
        QVERIFY(item.m_layout->formats().isEmpty());
        QVERIFY(item.m_logicalHeight > 0);
    }

    void formattedFontAndLayout()
    {
        QQmlEngine engine;
        QQmlComponent component(&engine);
        component.setData(
            "\n"
            "            import QtQuick\n"
            "            import QMarkdown 1.0\n"
            "            MarkdownView {\n"
            "                width: 260\n"
            "                markdown: \"# ***`Heading`***\\n\\n*Italic* **bold** `code with spaces` שלום é 日本語 😀 longunbrokenword\\n\\n##\"\n"
            "                function editCode() { style.inlineCodeFont.pixelSize = 45 }\n"
            "            }\n"
            "        "
            , {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        QQuickWindow window;
        window.resize(400, 500); view->setParentItem(window.contentItem()); window.show();
        {
            auto surface = surfaceFor(view);
            QTRY_VERIFY(settled(view));
            const auto frame = surface->snapshot();
            QCOMPARE(frame->blocks.size(), 3);
            const auto blocks = blocksFor(view);
            QCOMPARE(blocks.size(), 3);
            const auto headingFlags = blocks[0].ranges.value(0).flags;
            QVERIFY(headingFlags & QMarkdownPrivate::Strong);
            QVERIFY(headingFlags & QMarkdownPrivate::Emphasis);
            QVERIFY(headingFlags & QMarkdownPrivate::Code);
            QCOMPARE(blocks[1].ranges.size(), 3);
            QVERIFY(blocks[1].ranges[0].flags & QMarkdownPrivate::Emphasis);
            QVERIFY(blocks[1].ranges[1].flags & QMarkdownPrivate::Strong);
            QVERIFY(blocks[1].ranges[2].flags & QMarkdownPrivate::Code);
            const auto &body = frame->blocks[1];
            const int combining = blocks[1].text.indexOf(QChar(0x301));
            QVERIFY(combining > 0);
            bool rtl = false;
            for (const auto &cell : body.cells) {
                rtl |= cell.reversed;
                QVERIFY(cell.start != body.start + combining);
            }
            QVERIFY(rtl);
            QCOMPARE(body.rect.top(), frame->blocks[0].rect.bottom() + 8);
            QCOMPARE(frame->blocks[2].rect.top(), body.rect.bottom() + 8);
            QCOMPARE(content(view), frame->blocks[2].rect.bottom());
            auto style = view->property("style").value<MarkdownStyle *>();
            QCOMPARE(frame->blocks[2].rect.height(), QFontMetricsF(style->h2Font()).height());
            const auto wide = content(view);
            const auto normal = window.grabWindow();
            auto heavy = style->bodyFont();
            heavy.setWeight(QFont::Black);
            style->setBodyFont(heavy);
            QTRY_VERIFY(settled(view) && window.grabWindow() != normal);
            QVERIFY(QQmlProperty(view, "style", &engine).reset());
            QTRY_COMPARE(window.grabWindow(), normal);
            view->setWidth(90);
            QTRY_VERIFY(content(view) > wide);
            view->setWidth(260);
            QTRY_COMPARE(content(view), wide);
            QVERIFY(QMetaObject::invokeMethod(view, "editCode"));
            QTRY_VERIFY(content(view) > wide);
            auto code = style->inlineCodeFont();
            code.setWeight(QFont::Light);
            code.setItalic(false);
            style->setInlineCodeFont(code);
            style->setBodyColor(Qt::transparent);
            style->setBlockSpacing(-1);
            QTRY_VERIFY(settled(view));
            const auto changed = surface->snapshot();
            QCOMPARE(changed->blocks.value(1).rect.top(), changed->blocks.value(0).rect.bottom());
            QVERIFY(QQmlProperty(view, "style", &engine).reset());
            QTRY_COMPARE(content(view), wide);
            view->setWidth(1);
            QTRY_COMPARE(surface->snapshot()->blocks.value(1).rect.width(), 1.);
            QVERIFY(surface->snapshot()->blocks.value(1).rect.height() > 0);
            for (int width : {0, -1}) {
                view->setWidth(width);
                QTRY_COMPARE(content(view), 0.);
            }
            view->setProperty("markdown", "**replacement**");
            view->setWidth(260);
            QTRY_COMPARE(blocksFor(view).value(0).text, "replacement");
            QTRY_VERIFY(settled(view));
            const auto height = content(view);
            view->setProperty("markdown", "**replacement**");
            QCOMPARE(content(view), height);
            view->setProperty("markdown", "plain");
            QTRY_COMPARE(blocksFor(view).value(0).text, "plain");
            QVERIFY(blocksFor(view).value(0).ranges.isEmpty());
            view->setProperty("markdown", "");
            QTRY_COMPARE(content(view), 0.);
        }
    }
    void codeInEveryHeading()
    {
        QQmlEngine engine;
        QQmlComponent component(&engine);
        component.setData(
            "import QtQuick\nimport QMarkdown\n"
            "MarkdownView { width: 300; markdown: '# `one`\\n## `two`\\n### `three`\\n#### `four`\\n##### `five`\\n###### `six`'; "
            "function editHeading() { style.h3Font.pixelSize = 39 } }", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        QQuickWindow window; view->setParentItem(window.contentItem()); window.resize(400,400); window.show();
        {
            auto surface = surfaceFor(view);
            QTRY_VERIFY(settled(view));
            const auto original = surface->snapshot();
            QCOMPARE(original->blocks.size(), 6);
            auto style = view->property("style").value<MarkdownStyle *>();
            const auto headings = style->headings();
            const int sizes[] = {32, 28, 24, 20, 18, 16};
            int index = 0;
            for (auto h : {headings->h1(), headings->h2(), headings->h3(),
                           headings->h4(), headings->h5(), headings->h6()}) {
                const auto &geometry = original->blocks[index];
                QCOMPARE(geometry.kind, QMarkdownPrivate::PresentationKind::Heading);
                QVERIFY(!blocksFor(view).value(index).codes.isEmpty());
                // A code-only line uses the monospace face, inheriting heading size and weight.
                const auto font = style->inlineCodeFont().resolve(h->font());
                QCOMPARE(font.pixelSize(), sizes[index]);
                QCOMPARE(font.weight(), QFont::Bold);
                QVERIFY(geometry.rect.height() >= QFontMetricsF(font).height());
                ++index;
            }
            QVERIFY(QMetaObject::invokeMethod(view, "editHeading"));
            QTRY_VERIFY(settled(view));
            const auto edited = surface->snapshot();
            QCOMPARE(style->inlineCodeFont().resolve(headings->h3()->font()).pixelSize(), 39);
            QVERIFY(edited->blocks[2].rect.height() > original->blocks[2].rect.height());
            QCOMPARE(edited->blocks[1].rect.height(), original->blocks[1].rect.height());
        }
    }
    void decodedLineSeparators()
    {
        QQmlEngine engine;
        QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown\nMarkdownView { width: 300; markdown: '*one&NewLine;two*\\n\\none&NewLine;two' }", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        QQuickWindow window; view->setParentItem(window.contentItem()); window.resize(400,400); window.show();
        QTRY_VERIFY(content(view) > 0);
        {
            auto surface = surfaceFor(view);
            QTRY_VERIFY(settled(view));
            const auto layout = surface->snapshot();
            QCOMPARE(layout->blocks.size(), 2);
            QCOMPARE(blocksFor(view).value(0).text, "one\ntwo");
            QCOMPARE(blocksFor(view).value(1).text, "one\ntwo");
            QCOMPARE(layout->blocks[0].lines.size(), 2);
            QCOMPARE(layout->blocks[1].lines.size(), 2);
            QCOMPARE(layout->blocks[0].rect.height(), layout->blocks[1].rect.height());
        }
    }
    void formattedStyleLifecycle()
    {
        QQmlEngine engine;
        QQmlComponent component(&engine);
        component.setData(
            "\n"
            "            import QtQuick\n"
            "            import QMarkdown\n"
            "            Item {\n"
            "                MarkdownStyle { id: shared; objectName: \"shared\" }\n"
            "                MarkdownStyle { id: other; objectName: \"other\"; inlineCodeFont.pixelSize: 40 }\n"
            "                MarkdownView { objectName: \"a\"; width: 180; markdown: \"`code`\"; style: shared }\n"
            "                MarkdownView { objectName: \"b\"; width: 180; markdown: \"`code`\"; style: shared }\n"
            "                function editShared() { shared.inlineCodeFont.pixelSize = 30 }\n"
            "            }\n"
            "        "
            , {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *host = qobject_cast<QQuickItem *>(object.get()); QVERIFY(host);
        auto *a = host->findChild<QQuickItem *>("a"); auto *b = host->findChild<QQuickItem *>("b");
        auto *shared = host->findChild<QObject *>("shared"); auto *other = host->findChild<QObject *>("other");
        QVERIFY(a && b && shared && other);
        QQuickWindow window; host->setParentItem(window.contentItem()); window.resize(400,400); window.show();
        QTRY_VERIFY(content(a) > 0 && content(b) > 0);
        QTRY_VERIFY(settled(a) && settled(b));
        const auto initial = content(a);
        QVERIFY(QMetaObject::invokeMethod(host, "editShared"));
        QTRY_VERIFY(content(a) > initial); QTRY_COMPARE(content(a), content(b));
        a->setProperty("style", QVariant::fromValue(other));
        QTRY_VERIFY(content(a) > content(b));
        QCOMPARE(a->property("style").value<QObject *>()->property("inlineCodeFont").value<QFont>().pixelSize(), 40);
        const auto replacementHeight = content(a);
        QFont code = shared->property("inlineCodeFont").value<QFont>(); code.setPixelSize(20);
        shared->setProperty("inlineCodeFont", code);
        QTRY_VERIFY(content(b) < replacementHeight && content(b) > initial);
        QCOMPARE(b->property("style").value<QObject *>()->property("inlineCodeFont").value<QFont>().pixelSize(), 20);
        QCOMPARE(content(a), replacementHeight);
        delete other; QTRY_COMPARE(content(a), initial);
        delete shared; QTRY_COMPARE(content(b), initial);
        auto *defaults = a->property("style").value<QObject *>();
        code.setPixelSize(50); defaults->setProperty("inlineCodeFont", code);
        QTRY_VERIFY(content(a) > initial);
        QVERIFY(QQmlProperty(a, "style", &engine).reset()); QTRY_COMPARE(content(a), initial);
    }
    void nativeLayoutAndReplacement()
    {
        QQmlEngine engine;
        QQmlComponent component(&engine);
        component.setData(
            "import QtQuick\n"
            "import QMarkdown\n"
            "MarkdownView { width: 300; markdown: '# Title\\n\\nlong long long long long long long long long long\\n\\n##' }", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        QQuickWindow window; window.resize(400, 400); view->setParentItem(window.contentItem()); window.show();
        QTRY_VERIFY(content(view) > 0);
        {
            auto surface = surfaceFor(view);
            QTRY_VERIFY(settled(view));
            const auto layout = surface->snapshot();
            QCOMPARE(layout->blocks.size(), 3);
            auto style = view->property("style").value<MarkdownStyle *>();
            QCOMPARE(layout->blocks[2].rect.height(), QFontMetricsF(style->headings()->h2()->font()).height());
            for (int i = 1; i <= 2; ++i)
                QCOMPARE(layout->blocks[i].rect.top(), layout->blocks[i - 1].rect.bottom() + 8);
            QCOMPARE(content(view), layout->blocks.last().rect.bottom());
        }
        QCOMPARE(view->implicitWidth(), 0.0);
        QCOMPARE(view->implicitHeight(), content(view));
        const double wide = content(view);
        view->setWidth(70);
        QTRY_VERIFY(content(view) > wide);
        view->setWidth(300); QTRY_COMPARE(content(view), wide);
        view->setHeight(1); QCOMPARE(content(view), wide);
        view->setWidth(0); QTRY_COMPARE(content(view), 0.0);
        view->setWidth(-1); QTRY_COMPARE(content(view), 0.0);
        view->setProperty("markdown", "replacement");
        view->setWidth(300);
        {
            QTRY_VERIFY(settled(view));
            QCOMPARE(blocksFor(view).size(), 1);
            QCOMPARE(blocksFor(view).value(0).text, "replacement");
        }
        const double shortHeight = content(view);
        view->setProperty("markdown", "replacement"); QTRY_COMPARE(content(view), shortHeight);
        view->setProperty("markdown", " \t\r\n\r\t "); QTRY_COMPARE(content(view), 0.0);
        QTRY_COMPARE(texts(view).size(), 0);
        view->setProperty("markdown", QString(QChar(0xa0))); QTRY_VERIFY(content(view) > 0);
        view->setProperty("markdown", "ABCDEFGHIJKLMNOPQRSTUVWXYZABCDEFGHIJKLMNOPQRSTUVWXYZ");
        view->setWidth(40); QTRY_VERIFY(content(view) > shortHeight);
        {
            auto surface = surfaceFor(view);
            QTRY_VERIFY(settled(view));
            QCOMPARE(surface->snapshot()->blocks.size(), 1);
            for (const auto &cell : surface->snapshot()->blocks.first().cells) QVERIFY(cell.rect.right() <= 40);
        }
        view->setWidth(1); QTRY_VERIFY(content(view) > 0);
    }
    void styleLifecycle()
    {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData(
            "import QtQuick\n"
            "import QMarkdown\n"
            "Item {\n"
            "    width: 400\n"
            "    MarkdownStyle { id: shared; objectName: \"shared\" }\n"
            "    MarkdownStyle { id: other; objectName: \"other\" }\n"
            "    MarkdownView { id: first; objectName: \"a\"; width: 250; markdown: \"# title\\n\\nbody\"; style: shared }\n"
            "    MarkdownView { objectName: \"b\"; width: 250; markdown: \"# title\\n\\nbody\"; style: shared }\n"
            "    function editFont() { shared.bodyFont.pixelSize = 40 }\n"
            "    function resetNull() { first.style = null }\n"
            "    function resetUndefined() { first.style = undefined }\n"
            "}", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *host = qobject_cast<QQuickItem *>(object.get()); QVERIFY(host);
        auto *a = host->findChild<QQuickItem *>("a"); auto *b = host->findChild<QQuickItem *>("b");
        auto *shared = host->findChild<QObject *>("shared"); auto *other = host->findChild<QObject *>("other");
        QVERIFY(a && b && shared && other);
        QQuickWindow window; host->setParentItem(window.contentItem()); window.resize(400,400); window.show();
        QTRY_VERIFY(content(a) > 0);
        QCOMPARE(shared->parent(), host);
        QCOMPARE(shared->property("bodyFont").value<QFont>().pixelSize(), 16);
        QCOMPARE(shared->property("bodyFont").value<QFont>().weight(), QFont::Normal);
        const int sizes[] = {32,28,24,20,18,16};
        for (int i=1; i<=6; ++i) {
            const auto prefix = QString("h%1").arg(i);
            QCOMPARE(shared->property(qPrintable(prefix+"Font")).value<QFont>().pixelSize(), sizes[i-1]);
            QCOMPARE(shared->property(qPrintable(prefix+"Font")).value<QFont>().weight(), QFont::Bold);
            QCOMPARE(shared->property(qPrintable(prefix+"Color")).value<QColor>(), QColor("#202020"));
        }
        const double initial = content(a);
        QVERIFY(QMetaObject::invokeMethod(host, "editFont"));
        QTRY_VERIFY(content(a) > initial); QTRY_COMPARE(content(b), content(a));
        QCOMPARE(shared->property("h1Font").value<QFont>().pixelSize(), 32);
        const auto edited = content(a);
        auto ink = [&] {
            const auto image = window.grabWindow();
            int count = 0;
            for (int y = 0; y < image.height(); ++y)
                for (int x = 0; x < image.width(); ++x)
                    if (image.pixelColor(x, y).lightness() < 128) ++count;
            return count;
        };
        QTRY_VERIFY(ink() > 0);
        const int before = ink();
        shared->setProperty("bodyColor", QColor(Qt::transparent));
        QTRY_VERIFY(ink() < before && ink() > 0);
        shared->setProperty("blockSpacing", -5);
        QTRY_COMPARE(content(a), edited - 8);
        shared->setProperty("blockSpacing", std::numeric_limits<double>::infinity());
        QTRY_COMPARE(content(a), edited);
        a->setProperty("style", QVariant::fromValue(other)); QTRY_COMPARE(content(a), initial);
        shared->setProperty("blockSpacing", 90); QTRY_COMPARE(content(a), initial);
        delete other; QTRY_COMPARE(content(a), initial);
        auto *defaults = a->property("style").value<QObject *>(); QVERIFY(defaults);
        QFont font = defaults->property("bodyFont").value<QFont>(); font.setPixelSize(48);
        defaults->setProperty("bodyFont", font); QTRY_VERIFY(content(a) > initial);
        QVERIFY(QQmlProperty(a, "style", &engine).reset()); QTRY_COMPARE(content(a), initial);
        defaults->setProperty("blockSpacing", 70); QTRY_VERIFY(content(a) > initial);
        QVERIFY(QMetaObject::invokeMethod(host, "resetNull")); QTRY_COMPARE(content(a), initial);
        defaults->setProperty("blockSpacing", 70); QTRY_VERIFY(content(a) > initial);
        QVERIFY(QMetaObject::invokeMethod(host, "resetUndefined")); QTRY_COMPARE(content(a), initial);
        shared->setProperty("blockSpacing", std::numeric_limits<double>::quiet_NaN());
        QTRY_COMPARE(content(b), edited);
        QCOMPARE(a->findChild<ViewState *>()->headings().first().toMap().value("title").toString(), "title");
    }
#ifdef QMARKDOWN_VIEWER_SOURCE
    void viewerTheme()
    {
        QQmlEngine engine;
        QQmlComponent component(&engine, QUrl::fromLocalFile(QStringLiteral(QMARKDOWN_VIEWER_SOURCE)));
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *window = qobject_cast<QQuickWindow *>(object.get()); QVERIFY(window);
        QVERIFY(QMetaObject::invokeMethod(window, "resetStyle"));
        auto *preview = window->findChild<QQuickItem *>("preview"); QVERIFY(preview);
        auto *editor = window->findChild<QObject *>("editor"); QVERIFY(editor);
        auto *panel = window->findChild<QObject *>("stylePanel"); QVERIFY(panel);
        auto *style = preview->property("style").value<QObject *>(); QVERIFY(style);
        auto *table = style->property("table").value<QObject *>(); QVERIFY(table);
        QCOMPARE(table->property("borderWidth").toDouble(), 0.0);
        auto *borderMode = panel->findChild<QObject *>("tableBorderModeField"); QVERIFY(borderMode);
        auto *alternate = panel->findChild<QObject *>("tableAlternateField"); QVERIFY(alternate);
        QCOMPARE(alternate->property("checked").toBool(), false);
        borderMode->setProperty("currentIndex", 2);
        QVERIFY(QMetaObject::invokeMethod(borderMode, "activated", Q_ARG(int, 2)));
        QCOMPARE(table->property("borderMode").toInt(), 2);
        QCOMPARE(table->property("borderWidth").toDouble(), 1.0);
        QVERIFY(table->property("borderColor").value<QColor>().alpha() > 0);
        alternate->setProperty("checked", true);
        QVERIFY(QMetaObject::invokeMethod(alternate, "toggled"));
        QCOMPARE(table->property("alternateRowBackground").value<QColor>(), QQmlProperty(alternate, "palette.alternateBase", &engine).read().value<QColor>());
        QVERIFY(QMetaObject::invokeMethod(style, "resetOverrides"));
        QCOMPARE(table->property("alternateRowBackground").value<QColor>(), table->property("bodyBackground").value<QColor>());
        QCOMPARE(table->property("borderWidth").toDouble(), 0.0);
        const auto bodyFont = style->property("bodyFont").value<QFont>();
        const auto inlineFont = style->property("inlineCodeFont").value<QFont>();
        const auto spacing = style->property("blockSpacing");
        const QStringList roles = {"body", "h1", "h2", "h3", "h4", "h5", "h6", "codeBlock", "thematicBreak"};
        const auto color = [style](const QString &role) {
            return style->property((role + "Color").toUtf8().constData()).value<QColor>();
        };
        const auto setPalette = [window](bool dark) {
            const QColor surface(dark ? "#18212b" : "#ffffff");
            const QColor text(dark ? "#eeeeee" : "#202020");
            bool ok = true;
            for (const auto &role : {"base", "window", "button"})
                ok = QQmlProperty::write(window, QString("palette.") + role, surface) && ok;
            for (const auto &role : {"text", "windowText", "buttonText"})
                ok = QQmlProperty::write(window, QString("palette.") + role, text) && ok;
            return ok;
        };
        QVERIFY(setPalette(true));
        QTRY_COMPARE(color("body"), QColor("#eeeeee"));
        auto *surface = window->findChild<QObject *>("previewBackground"); QVERIFY(surface);
        auto *label = window->findChild<QObject *>("previewLabel"); QVERIFY(label);
        editor->setProperty("text", "# H1\n## H2\n### H3\n#### H4\n##### H5\n###### H6\n\nBody\n\n*Emphasis* and `code`\n\n```\nfenced\n```\n");
        QTRY_COMPARE(blocksFor(preview).size(), 9);
        for (const bool dark : {false, true}) {
            QVERIFY(setPalette(dark));
            const QColor expected(dark ? "#eeeeee" : "#202020");
            QTRY_COMPARE(surface->property("color").value<QColor>(), QColor(dark ? "#18212b" : "#ffffff"));
            QTRY_COMPARE(label->property("color").value<QColor>(), expected);
            for (const auto &role : roles) QTRY_COMPARE(color(role), expected);
            {
                QTRY_VERIFY(settled(preview));
                QTRY_VERIFY(!colorBounds(preview, expected).isEmpty());
            }
        }
        panel->setProperty("selectedRole", 0);
        QVariant accepted;
        QVERIFY(QMetaObject::invokeMethod(panel, "applyColor", Q_RETURN_ARG(QVariant, accepted), Q_ARG(QVariant, "invalid-color")));
        QVERIFY(!accepted.toBool());
        QVERIFY(setPalette(false));
        QTRY_COMPARE(color("body"), QColor("#202020"));
        QVERIFY(QMetaObject::invokeMethod(panel, "applyColor", Q_RETURN_ARG(QVariant, accepted), Q_ARG(QVariant, "#123456")));
        QVERIFY(accepted.toBool());
        QVERIFY(setPalette(true));
        QTRY_COMPARE(color("body"), QColor("#123456"));
        for (const auto &role : roles.mid(1)) QTRY_COMPARE(color(role), QColor("#eeeeee"));
        QTRY_VERIFY(!colorBounds(preview, QColor("#123456")).isEmpty());
        panel->setProperty("selectedRole", 7);
        QVERIFY(QMetaObject::invokeMethod(panel, "editFont", Q_ARG(QVariant, "pixelSize"), Q_ARG(QVariant, 25)));
        style->setProperty("blockSpacing", 30);
        QVERIFY(QMetaObject::invokeMethod(window, "resetStyle"));
        QCOMPARE(preview->property("style").value<QObject *>(), style);
        QCOMPARE(style->property("bodyFont").value<QFont>(), bodyFont);
        QCOMPARE(style->property("inlineCodeFont").value<QFont>().resolveMask(), inlineFont.resolveMask());
        QCOMPARE(style->property("blockSpacing"), spacing);
        QVERIFY(setPalette(false));
        for (const auto &role : roles) QTRY_COMPARE(color(role), QColor("#202020"));
        QVERIFY(QMetaObject::invokeMethod(window, "switchStyle"));
        QTRY_COMPARE(color("body"), QColor("#194c39"));
        QTRY_COMPARE(color("h1"), QColor("#743a86"));
        QTRY_COMPARE(color("codeBlock"), QColor("#305b9c"));
        QTRY_COMPARE(color("thematicBreak"), QColor("#743a86"));
        QCOMPARE(style->property("thematicBreakThickness").toDouble(), 3.0);
        QVERIFY(setPalette(true));
        QTRY_COMPARE(color("body"), QColor("#82cba7"));
        for (int i = 1; i <= 6; ++i) QTRY_COMPARE(color("h" + QString::number(i)), QColor("#d8a0e5"));
        QTRY_COMPARE(color("codeBlock"), QColor("#8db9f2"));
        QTRY_COMPARE(color("thematicBreak"), QColor("#d8a0e5"));
        panel->setProperty("selectedRole", 1);
        QVERIFY(QMetaObject::invokeMethod(panel, "applyColor", Q_RETURN_ARG(QVariant, accepted), Q_ARG(QVariant, "#abcdef")));
        QVERIFY(accepted.toBool());
        QVERIFY(setPalette(false));
        QTRY_COMPARE(color("h1"), QColor("#abcdef"));
        QTRY_COMPARE(color("h2"), QColor("#743a86"));
        QVERIFY(QMetaObject::invokeMethod(panel, "applyPreset", Q_ARG(QVariant, false)));
        QVERIFY(setPalette(true));
        for (const auto &role : roles) QTRY_COMPARE(color(role), QColor("#eeeeee"));
        QCOMPARE(style->property("bodyFont").value<QFont>(), bodyFont);
        QCOMPARE(style->property("blockSpacing"), spacing);
        QVERIFY(QMetaObject::invokeMethod(panel, "applyRuleColor", Q_RETURN_ARG(QVariant, accepted), Q_ARG(QVariant, "invalid-color")));
        QVERIFY(!accepted.toBool());
        QVERIFY(QMetaObject::invokeMethod(panel, "applyRuleColor", Q_RETURN_ARG(QVariant, accepted), Q_ARG(QVariant, "#456789")));
        QVERIFY(accepted.toBool());
        style->setProperty("thematicBreakThickness", 6);
        QVERIFY(setPalette(false)); QTRY_COMPARE(color("thematicBreak"), QColor("#456789"));
        QVERIFY(setPalette(true)); QTRY_COMPARE(color("thematicBreak"), QColor("#456789"));
        QCOMPARE(style->property("thematicBreakThickness").toDouble(), 6.0);
        QVERIFY(QMetaObject::invokeMethod(window, "resetStyle"));
        QTRY_COMPARE(color("thematicBreak"), QColor("#eeeeee"));
        QCOMPARE(style->property("thematicBreakThickness").toDouble(), 1.0);
        QVERIFY(QMetaObject::invokeMethod(panel, "applyQuoteColor", Q_RETURN_ARG(QVariant, accepted), Q_ARG(QVariant, "invalid-color")));
        QVERIFY(!accepted.toBool());
        QVERIFY(QMetaObject::invokeMethod(panel, "applyQuoteColor", Q_RETURN_ARG(QVariant, accepted), Q_ARG(QVariant, "#345678")));
        QVERIFY(accepted.toBool());
        QVERIFY(setPalette(false)); QTRY_COMPARE(color("quoteRule"), QColor("#345678"));
        style->setProperty("listIndent", 60); style->setProperty("quoteIndent", 40); style->setProperty("quoteRuleThickness", 6);
        QVERIFY(QMetaObject::invokeMethod(window, "resetStyle"));
        QCOMPARE(style->property("listIndent").toDouble(), 24.0);
        QCOMPARE(style->property("quoteIndent").toDouble(), 16.0);
        QCOMPARE(style->property("quoteRuleThickness").toDouble(), 2.0);
        QTRY_COMPARE(color("quoteRule"), QColor("#707070"));
        QVERIFY(setPalette(true)); QTRY_COMPARE(color("quoteRule"), QColor("#a0a0a0"));
        QVERIFY(QMetaObject::invokeMethod(window, "switchStyle"));
        QTRY_COMPARE(color("quoteRule"), QColor("#d8a0e5"));
        QCOMPARE(style->property("listIndent").toDouble(), 32.0);
        QCOMPARE(style->property("quoteIndent").toDouble(), 24.0);
        QCOMPARE(style->property("quoteRuleThickness").toDouble(), 3.0);
        QVERIFY(QMetaObject::invokeMethod(window, "resetStyle"));
        window->setProperty("sampleKey", "links");
        QTRY_VERIFY(settled(preview));
        QTRY_VERIFY(!cursorPoint(preview, 0, 1).isNull());
        auto *destinationLabel = window->findChild<QObject *>("lastDestination"); QVERIFY(destinationLabel);
        QTest::mouseClick(window, Qt::LeftButton, Qt::NoModifier, cursorPoint(preview, 0, 1));
        QTRY_COMPARE(destinationLabel->property("text").toString(), "Missing heading: #heading");
        QCOMPARE(destinationLabel->property("textFormat").toInt(), 0);
        QVERIFY(QQmlProperty::write(window, "palette.link", QColor("#2299bb")));
        QTRY_COMPARE(color("link"), QColor("#2299bb"));
        auto *linkField = window->findChild<QObject *>("linkColorField"); QVERIFY(linkField);
        linkField->setProperty("text", "invalid-color");
        QVERIFY(QMetaObject::invokeMethod(linkField, "editingFinished"));
        QCOMPARE(color("link"), QColor("#2299bb"));
        linkField->setProperty("text", "#334455");
        QVERIFY(QMetaObject::invokeMethod(linkField, "editingFinished"));
        QCOMPARE(color("link"), QColor("#334455"));
        QVERIFY(QMetaObject::invokeMethod(window, "switchStyle"));
        QVERIFY(!style->property("linkUnderline").toBool());
        QVERIFY(setPalette(false)); QTRY_COMPARE(color("link"), QColor("#305b9c"));
        QVERIFY(setPalette(true)); QTRY_COMPARE(color("link"), QColor("#8db9f2"));
        QVERIFY(QMetaObject::invokeMethod(window, "resetStyle"));
        QTRY_COMPARE(color("link"), QColor("#2299bb")); QVERIFY(style->property("linkUnderline").toBool());
        if (qEnvironmentVariableIsSet("QMARKDOWN_CAPTURE_THEME")) {
            window->resize(1000, 1250);
            window->setProperty("sampleKey", "images");
            window->findChild<QObject *>("styleToggle")->setProperty("checked", true);
            QVERIFY(QMetaObject::invokeMethod(window, "loadSample"));
            QTRY_COMPARE(preview->findChild<ResourceController *>()->images().size(), 2);
            QTRY_VERIFY(settled(preview));
            for (const bool dark : {false, true}) {
                QVERIFY(setPalette(dark));
                for (const bool alternate : {false, true}) {
                    QVERIFY(QMetaObject::invokeMethod(panel, "applyPreset", Q_ARG(QVariant, alternate)));
                    QSignalSpy frames(window, &QQuickWindow::frameSwapped);
                    window->update();
                    QTRY_VERIFY(!frames.isEmpty());
                    const auto path = qEnvironmentVariable("QMARKDOWN_CAPTURE_THEME")
                        + (dark ? ".dark" : ".light") + (alternate ? ".alternate.png" : ".neutral.png");
                    QVERIFY(window->grabWindow().save(path));
                }
            }
        }
    }
    void viewerFontUnits()
    {
        QFont application = QGuiApplication::font(); application.setPointSizeF(11.25);
        QGuiApplication::setFont(application);
        QQmlEngine engine;
        QQmlComponent component(&engine, QUrl::fromLocalFile(QStringLiteral(QMARKDOWN_VIEWER_SOURCE)));
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *window = qobject_cast<QQuickWindow *>(object.get()); QVERIFY(window);
        auto *panel = window->findChild<QObject *>("stylePanel"); QVERIFY(panel);
        QVERIFY(QMetaObject::invokeMethod(window, "resetStyle"));
        auto *preview = window->findChild<QQuickItem *>("preview"); QVERIFY(preview);
        auto *style = preview->property("style").value<MarkdownStyle *>(); QVERIFY(style);
        auto *units = window->findChild<QObject *>("unitSelector"); QVERIFY(units);
        auto *size = window->findChild<QObject *>("sizeField"); QVERIFY(size);
        QTRY_COMPARE(units->property("currentIndex").toInt(), 1);
        QCOMPARE(size->property("value").toInt(), 1125);
        const auto initialHeight = content(preview);
        QFont decorated = style->bodyFont();
        decorated.setUnderline(true); decorated.setLetterSpacing(QFont::AbsoluteSpacing, 1.25);
        style->setBodyFont(decorated);
        const auto mask = decorated.resolveMask();
        const auto dpi = panel->property("logicalDpi").toDouble(); QVERIFY(dpi > 0);
        QVERIFY(QMetaObject::invokeMethod(panel, "changeUnit", Q_ARG(QVariant, false)));
        QTRY_COMPARE(units->property("currentIndex").toInt(), 0);
        QCOMPARE(style->bodyFont().pixelSize(), qRound(11.25 * dpi / 72));
        QVERIFY(style->bodyFont().underline());
        QCOMPARE(style->bodyFont().letterSpacing(), 1.25);
        QCOMPARE(style->bodyFont().resolveMask(), mask);
        QVERIFY(QMetaObject::invokeMethod(panel, "changeUnit", Q_ARG(QVariant, true)));
        QCOMPARE(style->bodyFont().pointSizeF(), qRound(11.25 * dpi / 72) * 72.0 / dpi);
        QCOMPARE(style->bodyFont().resolveMask(), mask);
        QTRY_COMPARE(units->property("currentIndex").toInt(), 1);
        // Exercise the SpinBox's fractional conversion and actual user input.
        const auto parser = engine.newQObject(size).property("valueFromText");
        const auto parsed = parser.call({QJSValue("23.75"), engine.evaluate("Qt.locale('en_US')")});
        QVERIFY2(!parsed.isError(), qPrintable(parsed.toString()));
        QCOMPARE(parsed.toInt(), 2375);
        auto *sizeInput = size->property("contentItem").value<QQuickItem *>(); QVERIFY(sizeInput);
        sizeInput->forceActiveFocus();
        QVERIFY(QMetaObject::invokeMethod(sizeInput, "selectAll"));
        for (const QChar ch : QString("23.75")) QTest::keyClick(window, ch.toLatin1());
        QTest::keyClick(window, Qt::Key_Return);
        QTRY_COMPARE(size->property("value").toInt(), 2375);
        QTRY_COMPARE(style->bodyFont().pointSizeF(), 23.75);
        QTRY_VERIFY(content(preview) > initialHeight);
        const auto inherited = style->inlineCodeFont();
        panel->setProperty("selectedRole", 7);
        QTRY_COMPARE(units->property("currentIndex").toInt(), 1);
        QCOMPARE(panel->property("fontSize").toDouble(), 23.75);
        QVERIFY(QMetaObject::invokeMethod(panel, "changeUnit", Q_ARG(QVariant, true)));
        QCOMPARE(style->inlineCodeFont().resolveMask(), inherited.resolveMask());
        QVERIFY(QMetaObject::invokeMethod(panel, "editFont", Q_ARG(QVariant, "family"), Q_ARG(QVariant, "serif")));
        QCOMPARE(style->inlineCodeFont().resolveMask(), inherited.resolveMask());
        QVERIFY(QMetaObject::invokeMethod(panel, "changeUnit", Q_ARG(QVariant, false)));
        QCOMPARE(style->inlineCodeFont().pixelSize(), qRound(23.75 * dpi / 72));
        QCOMPARE(style->inlineCodeFont().resolveMask(), inherited.resolveMask() | QFont::SizeResolved);
        QCOMPARE(style->inlineCodeFont().family(), QString("serif"));
        QVERIFY(QMetaObject::invokeMethod(panel, "applyPreset", Q_ARG(QVariant, true)));
        QCOMPARE(style->bodyFont().pixelSize(), 20);
        QCOMPARE(style->h1Font().pixelSize(), 40);
        QCOMPARE(style->codeBlockFont().pixelSize(), 22);
        QGuiApplication::setFont(decorated);
        QVERIFY(QMetaObject::invokeMethod(panel, "resetStyle"));
        QCOMPARE(style->bodyFont().pointSizeF(), 11.25);
        QCOMPARE(style->inlineCodeFont().resolveMask(), inherited.resolveMask());
        QVERIFY(QMetaObject::invokeMethod(panel, "applyPreset", Q_ARG(QVariant, false)));
        QCOMPARE(style->bodyFont().pointSizeF(), 11.25);
    }
    void viewerCopy()
    {
        QQmlEngine engine;
        QQmlComponent component(&engine, QUrl::fromLocalFile(QStringLiteral(QMARKDOWN_VIEWER_SOURCE)));
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *window = qobject_cast<QQuickWindow *>(object.get()); QVERIFY(window);
        if (QGuiApplication::platformName() == "wayland") {
            window->requestActivate();
            QVERIFY(QTest::qWaitForWindowActive(window));
        }
        auto *editor = window->findChild<QObject *>("editor"); QVERIFY(editor);
        auto *preview = window->findChild<QQuickItem *>("preview"); QVERIFY(preview);
        editor->setProperty("text", "```\n  literal 😀\n\n```");
        QTRY_COMPARE(named(preview, "copyButton").size(), 1);
        auto *button = named(preview, "copyButton")[0];
        QSignalSpy requests(preview, SIGNAL(codeBlockCopyRequested(QString)));
        button->forceActiveFocus(); QTRY_VERIFY(button->hasActiveFocus());
        QTest::keyClick(window, Qt::Key_Space);
        QTRY_COMPARE(requests.size(), 1);
        QCOMPARE(QGuiApplication::clipboard()->text(), QString::fromUtf8("  literal 😀\n\n"));
        QVERIFY(!QGuiApplication::clipboard()->mimeData()->hasHtml());
        QCOMPARE(button->property("text").toString(), QString("Copied"));
        QTRY_COMPARE(button->property("text").toString(), QString());
        const QPoint point = button->mapToScene(QPointF(button->width() / 2, button->height() / 2)).toPoint();
        QTest::mouseClick(window, Qt::LeftButton, Qt::NoModifier, point);
        QTRY_COMPARE(requests.size(), 2);
        auto *device = QTest::createTouchDevice();
        QTest::touchEvent(window, device).press(0, point, window);
        QTest::touchEvent(window, device).release(0, point, window);
        QTRY_COMPARE(requests.size(), 3);
        const QString evidence = qEnvironmentVariable("QMARKDOWN_COPY_EVIDENCE");
        if (!evidence.isEmpty()) QVERIFY(window->grabWindow().save(evidence));
        auto *editorItem = qobject_cast<QQuickItem *>(editor); QVERIFY(editorItem);
        editorItem->forceActiveFocus(); QTRY_VERIFY(editorItem->hasActiveFocus());
        QTest::keyClick(window, Qt::Key_A, Qt::ControlModifier);
        QTest::keyClick(window, Qt::Key_V, Qt::ControlModifier);
        QTRY_COMPARE(editor->property("text").toString(), QString::fromUtf8("  literal 😀\n\n"));
    }
    void viewer()
    {
        QQmlEngine engine;
        QQmlComponent component(&engine, QUrl::fromLocalFile(QStringLiteral(QMARKDOWN_VIEWER_SOURCE)));
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *window = qobject_cast<QQuickWindow *>(object.get()); QVERIFY(window);
        QVERIFY(QMetaObject::invokeMethod(window, "resetStyle"));
        auto *preview = window->findChild<QQuickItem *>("preview"); QVERIFY(preview);
        auto *editor = window->findChild<QObject *>("editor"); QVERIFY(editor);
        QTRY_VERIFY(content(preview) > 0);
        auto *syntaxToggle = window->findChild<QObject *>("syntaxToggle"); QVERIFY(syntaxToggle);
        auto *availability = window->findChild<QObject *>("syntaxAvailability"); QVERIFY(availability);
        QCOMPARE(syntaxToggle->property("enabled").toBool(), preview->property("syntaxHighlightingAvailable").toBool());
        QVERIFY(availability->property("text").toString().contains(
            preview->property("syntaxHighlightingAvailable").toBool() ? "backend available" : "backend unavailable"));
        auto *selector = window->findChild<QObject *>("sampleSelector"); QVERIFY(selector);
        QCOMPARE(selector->property("count").toInt(), 22);
        auto *largeTasks = window->findChild<QObject *>("largeTaskToggle"); QVERIFY(largeTasks);
        QVERIFY(!largeTasks->property("checked").toBool());
        window->setHeight(600);
        QTRY_VERIFY(content(preview) > 0);
        window->setHeight(700);
        QTRY_VERIFY(settled(preview));
        const double initial = content(preview);
        QVERIFY(QMetaObject::invokeMethod(window, "switchStyle"));
        QTRY_VERIFY(content(preview) > initial);
        QVERIFY(QMetaObject::invokeMethod(window, "resetStyle"));
        QTRY_COMPARE(content(preview), initial);
        QVERIFY(QMetaObject::invokeMethod(window, "clearSource"));
        QTRY_COMPARE(content(preview), 0.0);
        QVERIFY(QMetaObject::invokeMethod(window, "loadSample"));
        QTRY_COMPARE(content(preview), initial);
        editor->setProperty("text", "# Edited\n\nLive preview");
        {
            QTRY_COMPARE(blocksFor(preview).size(), 2);
            QCOMPARE(blocksFor(preview).at(1).text, "Live preview");
        }
        QVERIFY(QMetaObject::invokeMethod(window, "loadSample"));
        QTRY_COMPARE(content(preview), initial);
        window->setWidth(800);
        QTRY_VERIFY(content(preview) > initial);
        window->setWidth(1000);
        QTRY_COMPARE(content(preview), initial);
        auto *panel = window->findChild<QObject *>("stylePanel"); QVERIFY(panel);
        panel->setProperty("taskIndicatorsReplaceBullets", true);
        QCOMPARE(preview->property("taskIndicatorsReplaceBullets").toBool(), true);
        panel->setProperty("taskIndicatorsReplaceBullets", false);
        QCOMPARE(preview->property("taskIndicatorsReplaceBullets").toBool(), false);
        auto *style = preview->property("style").value<QObject *>(); QVERIFY(style);
        auto *sourceScroll = window->findChild<QQuickItem *>("sourceScroll"); QVERIFY(sourceScroll);
        auto *previewScroll = window->findChild<QQuickItem *>("previewScroll"); QVERIFY(previewScroll);
        for (const auto *sample : {"overview", "headings", "inline", "code", "unicode", "leaf", "containers", "links", "images", "tasks", "strike", "autolinks", "tables", "renderers", "reading", "keyboard", "syntax", "math", "inline-math", "footnotes", "scrolling"}) {
            window->setProperty("sampleKey", sample);
            QTRY_COMPARE(editor->property("text"), window->property("sample"));
            QVERIFY(!editor->property("text").toString().isEmpty());
            QTRY_COMPARE(sourceScroll->property("contentY").toDouble(), 0.0);
            QTRY_COMPARE(previewScroll->property("contentY").toDouble(), 0.0);
        }
        window->setProperty("sampleKey", "unicode");
        QTRY_VERIFY(content(preview) > previewScroll->height());
        const auto wideHeight = content(preview);
        window->setProperty("previewWidth", 240);
        QTRY_COMPARE(preview->width(), 240.0);
        QTRY_VERIFY(content(preview) > wideHeight);
        window->setProperty("previewWidth", 720);
        QTRY_COMPARE(preview->width(), previewScroll->width());
        window->setProperty("previewWidth", 0);
        sourceScroll->setProperty("contentY", 30);
        previewScroll->setProperty("contentY", 30);
        QVERIFY(QMetaObject::invokeMethod(window, "loadSample"));
        QTRY_COMPARE(sourceScroll->property("contentY").toDouble(), 0.0);
        QTRY_COMPARE(previewScroll->property("contentY").toDouble(), 0.0);
        panel->setProperty("selectedRole", 7);
        const auto inlineFont = style->property("inlineCodeFont").value<QFont>();
        QVERIFY(QMetaObject::invokeMethod(panel, "editFont", Q_ARG(QVariant, "family"), Q_ARG(QVariant, "monospace")));
        QCOMPARE(style->property("inlineCodeFont").value<QFont>().pixelSize(), inlineFont.pixelSize());
        QVERIFY(QMetaObject::invokeMethod(panel, "editFont", Q_ARG(QVariant, "pixelSize"), Q_ARG(QVariant, 25)));
        QCOMPARE(style->property("inlineCodeFont").value<QFont>().pixelSize(), 25);
        panel->setProperty("selectedRole", 0);
        const auto oldColor = style->property("bodyColor");
        QVariant accepted;
        QVERIFY(QMetaObject::invokeMethod(panel, "applyColor", Q_RETURN_ARG(QVariant, accepted), Q_ARG(QVariant, "invalid-color")));
        QVERIFY(!accepted.toBool());
        QCOMPARE(style->property("bodyColor"), oldColor);
        QVERIFY(QMetaObject::invokeMethod(panel, "applyColor", Q_RETURN_ARG(QVariant, accepted), Q_ARG(QVariant, "#123456")));
        QVERIFY(accepted.toBool());
        QCOMPARE(style->property("bodyColor").value<QColor>(), QColor("#123456"));
        panel->setProperty("selectedRole", 1);
        QCOMPARE(style->property("bodyColor").value<QColor>(), QColor("#123456"));
        QVERIFY(QMetaObject::invokeMethod(window, "resetStyle"));
        QCOMPARE(style->property("inlineCodeFont").value<QFont>().resolveMask(), inlineFont.resolveMask());
        QCOMPARE(preview->property("style").value<QObject *>(), style);
        window->setProperty("sampleKey", "overview");
        window->resize(800, 600);
        auto *toggle = window->findChild<QObject *>("styleToggle"); QVERIFY(toggle);
        toggle->setProperty("checked", true);
        QTRY_VERIFY(previewScroll->height() > 150);
        auto *clear = window->findChild<QQuickItem *>("clearButton"); QVERIFY(clear);
        QTest::mouseClick(window, Qt::LeftButton, Qt::NoModifier, clear->mapToScene(QPointF(clear->width()/2, clear->height()/2)).toPoint());
        QTRY_COMPARE(content(preview), 0.0);
        auto *editItem = qobject_cast<QQuickItem *>(editor); QVERIFY(editItem);
        editItem->forceActiveFocus();
        for (const QChar ch : QString("Live keyboard edit")) QTest::keyClick(window, ch.toLatin1());
        QTRY_COMPARE(preview->property("markdown").toString(), QString("Live keyboard edit"));
        auto *reload = window->findChild<QQuickItem *>("reloadButton"); QVERIFY(reload);
        QTest::mouseClick(window, Qt::LeftButton, Qt::NoModifier, reload->mapToScene(QPointF(reload->width()/2, reload->height()/2)).toPoint());
        QTRY_COMPARE(editor->property("text"), window->property("sample"));
        auto *alternateButton = window->findChild<QQuickItem *>("alternateButton"); QVERIFY(alternateButton);
        alternateButton->forceActiveFocus();
        QTest::keyClick(window, Qt::Key_Space);
        QTRY_COMPARE(style->property("blockSpacing").toDouble(), 16.0);
        QVERIFY(QMetaObject::invokeMethod(window, "resetStyle"));
        if (qEnvironmentVariableIsSet("QMARKDOWN_CAPTURE_VIEWER")) {
            QTest::qWait(100);
            QVERIFY(window->grabWindow().save(qEnvironmentVariable("QMARKDOWN_CAPTURE_VIEWER") + ".minimum.png"));
        }
        const auto paneWidth = sourceScroll->width();
        // The native handle width varies with the Qt version and control style.
        const auto sourceEdge = sourceScroll->mapToScene(QPointF(sourceScroll->width(), sourceScroll->height()/2));
        const auto previewEdge = previewScroll->mapToScene(QPointF(0, previewScroll->height()/2));
        const QPoint divider = ((sourceEdge + previewEdge) / 2).toPoint();
        QTest::mousePress(window, Qt::LeftButton, Qt::NoModifier, divider);
        QTest::mouseMove(window, divider + QPoint(60, 0), 30);
        QTest::mouseRelease(window, Qt::LeftButton, Qt::NoModifier, divider + QPoint(60, 0));
        QTRY_VERIFY(sourceScroll->width() != paneWidth);
        toggle->setProperty("checked", false);
        window->resize(1000, 700);
        QVERIFY(QMetaObject::invokeMethod(window, "loadSample"));
        if (qEnvironmentVariableIsSet("QMARKDOWN_CAPTURE_VIEWER")) {
            QSignalSpy firstFrames(window, &QQuickWindow::frameSwapped);
            window->update();
            QTRY_VERIFY(!firstFrames.isEmpty());
            const auto image = window->grabWindow();
            QVERIFY(!image.isNull());
            const auto path = qEnvironmentVariable("QMARKDOWN_CAPTURE_VIEWER");
            QVERIFY(image.save(path));
            QVERIFY(QMetaObject::invokeMethod(window, "switchStyle"));
            QTRY_VERIFY(content(preview) > 0);
            // The glyph draw follows polish; wait for a frame before grabbing.
            QSignalSpy frames(window, &QQuickWindow::frameSwapped);
            window->update();
            QTRY_VERIFY(!frames.isEmpty());
            QVERIFY(window->grabWindow().save(path + ".alternate.png"));
            window->setProperty("sampleKey", "code");
            for (int preset = 0; preset < 2; ++preset) {
                QVERIFY(QMetaObject::invokeMethod(panel, "applyPreset", Q_ARG(QVariant, bool(preset))));
                QTest::qWait(100);
                QVERIFY(window->grabWindow().save(path + QString(".fenced.%1.png").arg(preset)));
            }
        }
    }
#endif
    void tableRejectsIncompatibleSequence() {
        // The private sequence API is retired. No recursive component can be instantiated.
        QVERIFY(!QFile::exists(":/qt/qml/QMarkdown/TableBlock.qml"));
        QVERIFY(!QFile::exists(":/qt/qml/QMarkdown/BlockSequence.qml"));
    }
    void plainTextAndPrivateApi()
    {
        RequestFactory factory;
        QQmlEngine engine; engine.setNetworkAccessManagerFactory(&factory);
        QQmlComponent component(&engine);
        component.setData(
            "import QtQuick\n"
            "import QMarkdown\n"
            "MarkdownView { width: 300; markdown: \"a <img src='https://example.invalid/x'> ![x](https://example.invalid/x) [link](https://example.invalid) &amp; *literal*\" }\n", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        QQuickWindow window; view->setParentItem(window.contentItem()); window.resize(400, 400); window.show();
        QTRY_VERIFY(content(view) > 0);
        QTRY_VERIFY(settled(view));
        auto state = view->findChild<ViewState *>();
        const auto display = projection(*state);
        QVERIFY(display.contains("<img"));
        QVERIFY(display.contains("x link"));
        QVERIFY(!display.contains("&amp;"));
        QCOMPARE(factory.requests, 0);
        view->setProperty("markdown", "<a href='https://example.invalid'>link</a> ![image](https://example.invalid/x)");
        QTRY_VERIFY(settled(view));
        QTRY_VERIFY(content(view) > 0);
        QVERIFY(projection(*state).contains("<a href="));
        QSignalSpy activation(view, SIGNAL(linkActivated(QString)));
        QVERIFY(activation.isValid());
        QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, QPoint(30, 10));
        QCOMPARE(activation.count(), 0);
        QCOMPARE(factory.requests, 0);
        for (const char *type : {"ViewState", "BlockModel", "ModuleAnchor", "FormattedText", "CodeSurface", "CodeActionHost", "TableBlock", "BlockSequence", "TextBlock", "SelectableText", "ImageBlock", "ListBlock", "HeadingSeparator", "SelectionRegistration"}) {
            QQmlComponent hidden(&engine);
            hidden.setData(QByteArray("import QMarkdown\n") + type + " {}", {});
            QVERIFY(hidden.isError());
        }
    }
};
QTEST_MAIN(ViewTest)
#include "tst_view.moc"
