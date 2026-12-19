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
    void reading()
    {
        qputenv("QMARKDOWN_EXPERIMENTAL_TILES", "1");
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
    void highlights()
    {
        qputenv("QMARKDOWN_EXPERIMENTAL_TILES", "1");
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
        state->setMarkdown("alpha and `alpha`\n\n![alpha](sample.png)");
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
        state->setSearchActive(false);
        QTRY_VERIFY(pixels(image, Qt::blue) > 100);
        QCOMPARE(pixels(text, Qt::green), 0);
        QCOMPARE(surface->uploads.load(), uploads);
        QCOMPARE(surface->snapshot()->paints, frame->paints);
        QCOMPARE(surface->snapshot()->generation, frame->generation);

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
        qputenv("QMARKDOWN_EXPERIMENTAL_TILES", "1");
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
        qputenv("QMARKDOWN_EXPERIMENTAL_TILES", "1");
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
    void sharedDocument()
    {
        qputenv("QMARKDOWN_EXPERIMENTAL_TILES", "1");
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
        a->parentItem()->setWidth(0);
        QTRY_VERIFY(!a->snapshot());
        a->parentItem()->setWidth(480);
        QTRY_VERIFY(a->complete() && a->exact());
    }
    void windows()
    {
        qputenv("QMARKDOWN_EXPERIMENTAL_TILES", "1");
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
