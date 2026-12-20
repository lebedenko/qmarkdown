#include "private/documentsurface.h"
#include "syntaxfixture.h"
#include "markdownstyle.h"
#include "private/inline.h"
#include "private/document.h"
#include <QGuiApplication>
#include <QQuickWindow>
#include <QQmlEngine>
#include <QQmlComponent>
#include <QQmlProperty>
#include <QSignalSpy>
#include <QPainter>
#include <QQuickPaintedItem>
#include <QQuickRenderTarget>
#include <QSGRendererInterface>
#include <QElapsedTimer>
#include <QDir>
#include <QTemporaryDir>
#include <QtTest/QTest>
#include <QtQml/QQmlExtensionPlugin>
#include <memory>
#include <limits>
#include <cmath>
#include <functional>
#ifdef QMARKDOWN_STATIC
Q_IMPORT_QML_PLUGIN(QMarkdownPlugin)
#endif

class StylingTest : public QObject
{
    Q_OBJECT
    static QMarkdownPrivate::DocumentSurface *tiles(QQuickItem *view)
    {
        auto surface = view->findChild<QMarkdownPrivate::DocumentSurface *>();
        return surface && surface->coordinator() ? surface : nullptr;
    }
    static bool settled(QQuickItem *view)
    {
        auto surface = tiles(view);
        if (!surface) return false;
        return surface->complete() && surface->exact() && !surface->coordinator()->document()->publicationPending();
    }
    static QList<int> bands(QQuickWindow &window, QColor color, int x)
    {
        const auto image = window.grabWindow();
        QList<int> rows;
        bool previous = false;
        for (int y = 0; y < image.height(); ++y) {
            const bool match = image.pixelColor(qRound(x * window.effectiveDevicePixelRatio()), y) == color;
            if (match && !previous) rows.append(y);
            previous = match;
        }
        return rows;
    }

    static QList<QQuickItem *> named(QQuickItem *item, const QString &name)
    {
        QList<QQuickItem *> result;
        if (item->objectName() == name) result.append(item);
        for (auto *child : item->childItems()) result.append(named(child, name));
        return result;
    }
    static QQuickItem *textItem(QQuickItem *item, const QString &text)
    {
        if (item->property("text").toString() == text) return item;
        for (auto *child : item->childItems()) if (auto *found = textItem(child, text)) return found;
        return nullptr;
    }
    struct DocumentFixture {
        QQmlEngine engine;
        QQuickWindow window;
        std::unique_ptr<QQuickItem> reader;
        QMarkdownPrivate::DocumentSurface *surface = nullptr;
        QQuickItem *view = nullptr;
        DocumentFixture(const QString &source, qreal width = 520)
        {
            QQmlComponent component(&engine);
            component.setData("import QMarkdown\nMarkdownReader { height:240; view.gfmEnabled:true }", {});
            reader.reset(qobject_cast<QQuickItem *>(component.create()));
            if (!reader) return;
            window.resize(640, 300);
            reader->setParentItem(window.contentItem());
            reader->setWidth(width);
            reader->setPosition({24, 24});
            surface = reader->findChild<QMarkdownPrivate::DocumentSurface *>();
            view = surface->parentItem();
            view->setProperty("markdown", source);
            window.show();
        }
        bool ready() const
        {
            return view && settled(view) && !surface->snapshot()->prefetch
                && !surface->snapshot()->tiles.isEmpty() && !surface->snapshot()->blocks.first().cells.isEmpty();
        }
        QRectF cursor() const { return surface->snapshot()->blocks.first().cells.first().rect; }
        QImage capture() { return window.grabWindow(); }
    };
    static void compareTranslations(DocumentFixture &doc)
    {
        QTRY_VERIFY(doc.ready());
        const auto cursor = doc.cursor();
        const auto snapshot = doc.surface->snapshot();
        const auto original = doc.capture();
        QVERIFY(!original.isNull());
        const auto dpr = doc.window.effectiveDevicePixelRatio();
        const auto origin = doc.reader->position();
        for (qreal shift : {.15, .49, .51, 1.25, 2.75, 0.}) {
            doc.reader->setPosition(origin + QPointF(0, shift));
            QTest::qWait(25);
            const auto image = doc.capture();
            const int delta = qRound(shift * dpr);
            // The reader clip edge can cover one additional physical pixel.
            const QRect area(0, qRound(origin.y() * dpr) + 1, image.width(), qRound(doc.reader->height() * dpr) - 2);
            QCOMPARE(image.copy(area.translated(0, delta)), original.copy(area));
            QCOMPARE(doc.cursor(), cursor);
            QCOMPARE(doc.surface->snapshot()->generation, snapshot->generation);
            QCOMPARE(doc.surface->snapshot()->tiles.first().image, snapshot->tiles.first().image);
        }
        QSignalSpy idle(&doc.window, &QQuickWindow::frameSwapped);
        QTest::qWait(150);
        QVERIFY(idle.size() <= 1);
    }
private slots:
    void sceneGraphLifecycleAndStock()
    {
        DocumentFixture doc(QString::fromUtf8("office affine é العربية שלום text wraps across several lines. ").repeated(4));
        QTRY_VERIFY(doc.ready());
        const auto plain = doc.capture();
        auto state = doc.surface->coordinator();
        const auto content = state->markdown();
        state->setMarkdown("[**link**](target) " + content);
        QTRY_VERIFY(doc.ready() && doc.surface->snapshot()->blocks.first().links.size() == 1);
        QVERIFY(doc.capture() != plain);
        state->setMarkdown(content);
        QTRY_VERIFY(doc.ready() && doc.surface->snapshot()->blocks.first().links.isEmpty());
        QCOMPARE(doc.capture(), plain);
        QVERIFY(doc.surface->childItems().isEmpty());
    }
    void overlayUpdatesRetainLayout()
    {
        DocumentFixture doc("office combining é العربية [link](test) and search text");
        QTRY_VERIFY(doc.ready());
        const auto original = doc.capture();
        const auto snapshot = doc.surface->snapshot();
        auto state = doc.surface->coordinator();
        state->setSelectionEnabled(true);
        QTRY_VERIFY(doc.ready());
        state->selectAll();
        QTRY_VERIFY(doc.capture() != original);
        state->clearSelection();
        QTRY_COMPARE(doc.capture(), original);
        state->setSearchActive(true);
        state->setSearchQuery("office");
        QTRY_VERIFY(doc.ready() && doc.capture() != original);
        state->setSearchActive(false);
        QTRY_VERIFY(doc.ready());
        QCOMPARE(doc.capture(), original);
        QCOMPARE(doc.surface->snapshot()->tiles.first().image, snapshot->tiles.first().image);
        QCOMPARE(doc.surface->snapshot()->generation, snapshot->generation);
    }
    void scrollingRetainsRaster_data()
    {
        QTest::addColumn<QString>("content"); QTest::addColumn<qreal>("width");
        QTest::addColumn<int>("alignment"); QTest::addColumn<bool>("clipped");
        for (bool clipped : {false, true}) {
            QTest::newRow(clipped ? "mixed-decorated-clipped" : "mixed-decorated") << QString::fromUtf8("office é العربية שלום code text") << qreal(400) << int(Qt::AlignLeft) << clipped;
            QTest::newRow(clipped ? "wrapped-adjacent-linked-clipped" : "wrapped-adjacent-linked") << QString("adjacentcode office linked strikeout wraps") << qreal(120) << int(Qt::AlignHCenter) << clipped;
            QTest::newRow(clipped ? "tiny-right-clipped" : "tiny-right") << QString("fX code") << qreal(1) << int(Qt::AlignRight) << clipped;
        }
    }
    void scrollingRetainsRaster()
    {
        QFETCH(bool, clipped);
        QFETCH(QString, content); QFETCH(qreal, width); QFETCH(int, alignment);
        // Table cells exercise alignment through the public Markdown input.
        const QString marker = alignment == Qt::AlignRight ? "---:" :
                               alignment == Qt::AlignHCenter ? ":---:" : ":---";
        const auto link = "~~[`" + content + "`](target)~~";
        DocumentFixture doc(link + "\n\n| Title |\n| " + marker + " |\n| " + link + " |", width);
        QVERIFY(doc.reader);
        doc.reader->setClip(clipped);
        compareTranslations(doc);
        const auto previous = doc.surface->snapshot()->tiles.last().key;
        doc.surface->coordinator()->style()->setLinkColor(Qt::red);
        QTRY_VERIFY(doc.ready() && doc.surface->snapshot()->tiles.last().key != previous);
    }
    void scrollingWorkload_data()
    {
        QTest::addColumn<bool>("dense");
        QTest::newRow("sparse") << false;
        QTest::newRow("code-dense") << true;
    }
    void scrollingWorkload()
    {
        QFETCH(bool, dense);
        DocumentFixture doc(QString(dense ? "office `code` [link](url) ~~decorated~~ text\n\n"
                                          : "office code example with links and decorated text.\n\n").repeated(100));
        QTRY_VERIFY(doc.ready());
        int steps = 0;
        for (qreal y : {32.25, 0., 32.25, 24.5, 0., 32.25}) {
            const auto uploads = doc.surface->uploads.load();
            const auto generation = doc.surface->snapshot()->generation;
            doc.reader->setProperty("contentY", y);
            QTRY_VERIFY(doc.ready() && doc.surface->snapshot()->generation > generation);
            if (++steps <= 2) continue;
            QCOMPARE(doc.surface->snapshot()->preparations, 0);
            QCOMPARE(doc.surface->snapshot()->paints, 0);
            QCOMPARE(doc.surface->uploads.load(), uploads);
        }
    }
    void retainedDprChange()
    {
        QImage device(1280, 600, QImage::Format_ARGB32_Premultiplied);
        DocumentFixture doc("`code` DPR transition");
        QTRY_VERIFY(doc.ready());
        if (doc.window.rendererInterface()->graphicsApi() != QSGRendererInterface::Software)
            QSKIP("Paint-device target requires software rendering");
        const auto cursor = doc.cursor();
        for (qreal dpr : {1., 1.25, 1.5, 2., 1.}) {
            auto target = QQuickRenderTarget::fromPaintDevice(&device);
            target.setDevicePixelRatio(dpr);
            doc.window.setRenderTarget(target);
            doc.window.update();
            QTRY_VERIFY(doc.ready() && doc.surface->snapshot()->tiles.first().scale == dpr);
            QCOMPARE(doc.window.effectiveDevicePixelRatio(), dpr);
            QCOMPARE(doc.cursor(), cursor);
        }
        doc.window.setRenderTarget({});
    }
    void atomAndUnsupportedScaleFallback()
    {
        DocumentFixture doc("`code` reference[^id]\n\n[^id]: Note");
        doc.surface->coordinator()->setFootnotesEnabled(true);
        QTRY_VERIFY(doc.ready());
        const auto cursor = doc.cursor();
        const auto original = doc.capture();
        doc.reader->setTransformOrigin(QQuickItem::TopLeft);
        doc.reader->setScale(1.37);
        QTRY_VERIFY(doc.capture() != original);
        QCOMPARE(doc.cursor(), cursor);
        doc.reader->setScale(1);
        QTRY_COMPARE(doc.capture(), original);
    }
    void rasterWindowLifecycle()
    {
        DocumentFixture doc("Window attachment preserves `logical` geometry.");
        QTRY_VERIFY(doc.ready());
        const auto cursor = doc.cursor();
        const auto original = doc.capture();
        for (int i = 0; i < 3; ++i) {
            QQuickWindow recreated;
            recreated.resize(doc.window.size());
            doc.reader->setParentItem(nullptr);
            doc.reader->setParentItem(recreated.contentItem());
            recreated.show();
            QVERIFY(QTest::qWaitForWindowExposed(&recreated));
            QTRY_VERIFY(doc.ready());
            QTRY_COMPARE(recreated.grabWindow(), original);
            QCOMPARE(doc.cursor(), cursor);
            doc.reader->setParentItem(doc.window.contentItem());
            QTRY_VERIFY(doc.ready());
        }
    }
    void strokesSurviveActualFlickable()
    {
        DocumentFixture doc(QString("The reading window displays ~~several~~ **paragraphs** with `code`.\n\n").repeated(100));
        QTRY_VERIFY(doc.ready());
        const auto original = doc.capture();
        const auto cursor = doc.cursor();
        for (qreal velocity : {-450., 300.}) {
            const auto y = doc.reader->property("contentY");
            QVERIFY(QMetaObject::invokeMethod(doc.reader.get(), "flick", Q_ARG(qreal, 0), Q_ARG(qreal, velocity)));
            QTRY_VERIFY(doc.reader->property("contentY") != y);
            QTRY_VERIFY(!doc.reader->property("moving").toBool());
        }
        doc.reader->setProperty("contentY", 0);
        QTRY_VERIFY(doc.ready() && doc.capture() == original);
        QCOMPARE(doc.cursor(), cursor);
        QCOMPARE(doc.surface->snapshot()->preparations, 0);
    }
    void presentedStrokesSurviveFractionalTranslations()
    {
        DocumentFixture doc("The reading window displays ~~several~~ **paragraphs** and [links](target).");
        compareTranslations(doc);
    }
    void rasterPlacementTracksTranslations()
    {
        DocumentFixture doc("[Reading window](target) text with a link and selection geometry.");
        compareTranslations(doc);
        const auto point = doc.cursor().center();
        QVERIFY(doc.surface->linkAt(doc.view, point) >= 0);
        QVERIFY(doc.surface->hitTest(doc.view, point).cursor <= 1);
    }
    void selectableTextRetainsEdgeContrast()
    {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData(R"(
            import QtQuick
            import QMarkdown
            MarkdownView {
                width: 600
                selectionEnabled: false
                markdown: "Ordinary text should stay crisp when selection is enabled."
                style: MarkdownStyle {
                    bodyFont.family: "DejaVu Sans"
                    bodyFont.pixelSize: 20
                    bodyColor: "black"
                }
            }
        )", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        QQuickWindow window; window.resize(640, 140); window.setColor(Qt::white);
        view->setParentItem(window.contentItem());
        // Both paths occupy the same physical pixels, including at 125% DPR.
        view->setPosition(QPointF(16, 16)); window.show();
        QVERIFY(QTest::qWaitForWindowExposed(&window));
        QTRY_VERIFY(settled(view));
        const auto font = view->property("style").value<MarkdownStyle *>()->bodyFont();
        const auto reference = window.grabWindow(); QVERIFY(!reference.isNull());
        view->setProperty("selectionEnabled", true);
        QTRY_VERIFY(settled(view));
        QCOMPARE(view->property("style").value<MarkdownStyle *>()->bodyFont(), font);
        const auto selected = window.grabWindow(); QVERIFY(!selected.isNull());
        QCOMPARE(selected.size(), reference.size());
        // Sum squared luminance gradients: additional texture filtering lowers
        // glyph-edge contrast even when glyph geometry and ink remain similar.
        const auto contrast = [](const QImage &image) {
            double sum = 0;
            for (int y = 1; y < image.height(); ++y)
                for (int x = 1; x < image.width(); ++x) {
                    const int value = qGray(image.pixel(x, y));
                    const int dx = value - qGray(image.pixel(x - 1, y));
                    const int dy = value - qGray(image.pixel(x, y - 1));
                    sum += dx * dx + dy * dy;
                }
            return sum;
        };
        const double referenceContrast = contrast(reference);
        QVERIFY(referenceContrast > 0);
        const double ratio = contrast(selected) / referenceContrast;
        qInfo("Selectable/reference edge contrast: %.3f", ratio);
        QVERIFY2(ratio >= .8, qPrintable(QString("Edge contrast ratio %1 is below 0.8").arg(ratio)));
    }
    void decorationPlacement_data()
    {
        QTest::addColumn<bool>("strike");
        QTest::addColumn<bool>("gfm");
        QTest::addColumn<int>("alignment");
        QTest::addColumn<int>("width");
        QTest::addColumn<qreal>("padding");
        QTest::addColumn<bool>("bidi");
        QTest::addColumn<qreal>("scale");
        QTest::addColumn<qreal>("scaleX");
        QTest::addColumn<bool>("pointSize");
        for (bool strike : {false, true}) {
            for (bool gfm : {false, true}) {
                if (strike && !gfm) continue;
                for (int alignment : {int(Qt::AlignLeft), int(Qt::AlignHCenter), int(Qt::AlignRight)})
                    for (int width : {180, 800})
                        for (qreal padding : {0., 4.})
                            for (bool bidi : {false, true})
                                for (bool pointSize : {false, true})
                                for (const auto scales : {QPointF(1, 1), QPointF(1.25, 1.25), QPointF(1.5, 1.5), QPointF(2, 2),
                                                         QPointF(1.250814, 1.25), QPointF(1001. / 800, 376. / 300)})
                                    QTest::newRow(qPrintable(QString("%1-%2-%3-%4-%5-%6-%7-%8")
                                        .arg(strike).arg(alignment).arg(width).arg(padding).arg(bidi).arg(gfm).arg(scales.x()).arg(pointSize)))
                                        << strike << gfm << alignment << width << padding << bidi << scales.y() << scales.x() << pointSize;
            }
        }
    }
    void decorationPlacement()
    {
        QFETCH(bool, strike); QFETCH(bool, gfm); QFETCH(int, alignment); QFETCH(int, width);
        QFETCH(qreal, padding); QFETCH(bool, bidi); QFETCH(qreal, scale); QFETCH(qreal, scaleX); QFETCH(bool, pointSize);
        QMarkdownPrivate::PreparedTextLayout item;
        QFont font("DejaVu Sans"), codeFont("DejaVu Sans Mono");
        if (pointSize) { font.setPointSizeF(17.5); codeFont.setPointSizeF(15.5); }
        else { font.setPixelSize(24); codeFont.setPixelSize(20); }
        item.m_layoutFont = item.layoutFont(font); item.m_codeFont = codeFont;
        QString source = bidi ? QString::fromUtf8("prefix `code` אבגד **bold** *italic* `code` [link](target) remaining")
                              : QString("prefix `code` text **bold** *italic* `code` [link](target) remaining");
        if (strike) source = "~~" + source + "~~";
        const auto blocks = QMarkdownPrivate::parse(source, QMarkdownPrivate::ParseOptions{gfm, gfm, gfm, gfm, gfm});
        QCOMPARE(blocks.size(), 1);
        const auto &block = blocks.first();
        const QString text = block.text;
        item.m_text = text; item.m_layoutWidth = width; item.m_alignment = alignment;
        item.m_codeHorizontalPadding = padding; item.m_codeVerticalPadding = padding ? 2 : 0;
        QVariantList ranges, codes, links;
        for (const auto &range : block.ranges)
            ranges.append(QVariantMap{{"start", range.start}, {"length", range.length},
                {"flags", range.flags & ~QMarkdownPrivate::Strikethrough}});
        for (const auto &code : block.codes)
            codes.append(QVariantMap{{"start", code.start}, {"length", code.length}});
        for (const auto &link : block.links)
            links.append(QVariantMap{{"start", link.start}, {"length", link.length}, {"destination", link.destination}});
        QCOMPARE(links.size(), 1);
        const int link = block.links.first().start;
        const int linkLength = block.links.first().length;
        item.m_codes = codes; item.m_links = links;
        item.m_linkUnderline = false;
        item.m_ranges = ranges; item.prepare();
        auto raster = [&] {
            QImage image(qCeil(850 * scale), qCeil(300 * scale), QImage::Format_ARGB32_Premultiplied);
            image.setDevicePixelRatio(scale); image.fill(Qt::transparent);
            QPainter painter(&image);
            painter.scale(scaleX / scale, 1);
            item.paintForeground(&painter);
            return image;
        };
        const QImage plain = raster();
        if (strike) {
            ranges.append(QVariantMap{{"start", 0}, {"length", text.size()}, {"flags", QMarkdownPrivate::Strikethrough}});
            item.m_ranges = ranges;
        } else item.m_linkUnderline = true;
        item.prepare();
        const QImage decorated = raster();
        const int start = strike ? 0 : link, end = strike ? text.size() : link + linkLength;
        QVector<QRectF> expected = item.rangeRectangles(start, end);
        if (padding == 0) {
            // Wrapped bidi trailing spaces can have native glyph advances past
            // the cursor cells clamped to the assigned line width.
            expected.clear();
            for (int i = 0; i < item.m_layout->lineCount(); ++i) {
                const auto line = item.m_layout->lineAt(i);
                const int from = qMax(start, line.textStart());
                const int length = qMin(end, line.textStart() + line.textLength()) - from;
                if (length <= 0) continue;
                for (const auto &run : line.glyphRuns(from, length)) {
                    const auto positions = run.positions();
                    const auto advances = run.rawFont().advancesForGlyphIndexes(run.glyphIndexes());
                    for (int glyph = 0; glyph < positions.size(); ++glyph)
                        expected.append(QRectF(positions[glyph].x(), line.y(), advances[glyph].x(), line.height()));
                }
            }
        }
        if (strike) {
            // Cursor rectangles can be disjoint at bidi boundaries. Strikeout
            // also crosses the intervening visual advance on the same line.
            QVector<QRectF> lines;
            for (const auto &rect : expected) {
                bool merged = false;
                for (auto &line : lines) if (qAbs(line.center().y() - rect.center().y()) < 2) {
                    line = line.united(rect); merged = true; break;
                }
                if (!merged) lines.append(rect);
            }
            expected = lines;
        }
        // Bands come from the shaped fallback font metrics and baseline, not
        // the renderer's cached decoration geometry or whole character cells.
        QVector<QRectF> bands;
        for (int i = 0; i < item.m_layout->lineCount(); ++i) {
            const auto line = item.m_layout->lineAt(i);
            for (const auto &run : line.glyphRuns()) {
                if (run.positions().isEmpty()) continue;
                const auto raw = run.rawFont();
                const qreal y = run.positions().first().y()
                    + (strike ? -raw.ascent() / 3 : raw.underlinePosition());
                const qreal half = raw.lineThickness() / 2 + 1 / scale;
                bands.append(QRectF(0, y - half, 2000, 2 * half));
            }
        }
        QVector<QPair<QLineF, qreal>> gutterPaths;
        if (strike && padding > 0) {
            QHash<int, QPointF> metrics; // native strikeout y and pen thickness
            for (int i = 0; i < item.m_layout->lineCount(); ++i)
                for (const auto &run : item.m_layout->lineAt(i).glyphRuns(-1, -1,
                         QTextLayout::RetrieveGlyphPositions | QTextLayout::RetrieveStringIndexes)) {
                    for (int glyph = 0; glyph < run.stringIndexes().size(); ++glyph)
                        metrics.insert(int(run.stringIndexes()[glyph]),
                            QPointF(run.positions()[glyph].y() - run.rawFont().ascent() / 3, run.rawFont().lineThickness()));
                }
            for (const auto &code : block.codes)
                for (const auto &rect : item.rangeRectangles(code.start, code.start + code.length))
                    for (bool left : {true, false}) {
                        const qreal edge = left ? rect.left() : rect.right();
                        int codeSource = -1, neighbor = -1;
                        for (int pos = 0; pos < text.size(); ++pos) {
                            if (!metrics.contains(pos)) continue;
                            for (const auto &cell : item.rangeRectangles(pos, pos + 1)) {
                                if (qAbs(cell.center().y() - rect.center().y()) >= .01) continue;
                                const bool inCode = pos >= code.start && pos < code.start + code.length;
                                if (inCode && qAbs((left ? cell.left() : cell.right()) - edge) < .01) codeSource = pos;
                                if (!inCode && qAbs((left ? cell.right() : cell.left()) - edge) < .01) neighbor = pos;
                            }
                        }
                        if (codeSource < 0 || neighbor < 0) continue;
                        gutterPaths.append({QLineF(edge, metrics[neighbor].x(),
                            edge + (left ? padding : -padding), metrics[codeSource].x()), metrics[codeSource].y()});
                    }
        }
        int differences = 0;
        for (int y = 0; y < plain.height(); ++y) for (int x = 0; x < plain.width(); ++x) {
            if (qAbs(plain.pixelColor(x, y).alpha() - decorated.pixelColor(x, y).alpha()) < 20) continue;
            ++differences;
            bool inside = false;
            for (const auto &rect : expected)
                if (rect.adjusted(-2, -2, 2, 2).contains(QPointF((x + .5) / scaleX, (y + .5) / scale))) inside = true;
            bool inBand = false;
            for (const auto &band : bands)
                if (band.contains(QPointF((x + .5) / scaleX, (y + .5) / scale))) inBand = true;
            const QPointF point = QPointF((x + .5) / scaleX, (y + .5) / scale);
            for (const auto &path : gutterPaths) {
                const auto line = path.first;
                const qreal t = (point.x() - line.x1()) / line.dx();
                if (t >= 0 && t <= 1 && qAbs(point.y() - line.pointAt(t).y()) <= path.second / 2 + 1 / scale)
                    inBand = true;
            }
            QVERIFY2(inBand, qPrintable(QString("Decoration outside metric band at pixel %1,%2").arg(x).arg(y)));
            QVERIFY2(inside, qPrintable(QString("Decoration outside range at pixel %1,%2").arg(x).arg(y)));
        }
        QVERIFY(differences > 20);
        // Each non-space character must receive decoration, including every
        // styled portion and wrapped/bidirectional continuation.
        for (int pos = start; pos < end; ++pos) {
            if (text[pos].isSpace()) continue;
            const auto cells = item.rangeRectangles(pos, pos + 1);
            if (cells.isEmpty()) continue; // Qt may expose no cell at a bidi boundary.
            int changed = 0;
            for (const auto &rect : cells) {
                const auto logical = rect;
                const QRect pixels = QRectF(QPointF(logical.left() * scaleX, logical.top() * scale),
                    QSizeF(logical.width() * scaleX, logical.height() * scale))
                    .toAlignedRect().intersected(plain.rect());
                for (int y = pixels.top(); y <= pixels.bottom(); ++y)
                    for (int x = pixels.left(); x <= pixels.right(); ++x)
                        if (qAbs(plain.pixelColor(x, y).alpha() - decorated.pixelColor(x, y).alpha()) >= 20) ++changed;
            }
            QVERIFY2(changed > 0, qPrintable(QString("Missing decoration at character %1").arg(pos)));
        }
        if (strike && padding > 0) {
            QSet<int> shapedSources;
            for (int i = 0; i < item.m_layout->lineCount(); ++i)
                for (const auto &run : item.m_layout->lineAt(i).glyphRuns(-1, -1, QTextLayout::RetrieveStringIndexes))
                    for (auto source : run.stringIndexes()) shapedSources.insert(int(source));
            for (const auto &code : block.codes) {
                for (const auto &rect : item.rangeRectangles(code.start, code.start + code.length)) {
                    for (bool left : {true, false}) {
                        const qreal edge = left ? rect.left() : rect.right();
                        bool neighbor = false;
                        for (int pos = 0; pos < text.size(); ++pos) {
                            // Qt omits trailing whitespace glyphs at some wraps;
                            // those cells have no existing strikeout endpoint.
                            if (!shapedSources.contains(pos) || (pos >= code.start && pos < code.start + code.length)) continue;
                            for (const auto &cell : item.rangeRectangles(pos, pos + 1))
                                if (qAbs(cell.center().y() - rect.center().y()) < .01
                                    && qAbs((left ? cell.right() : cell.left()) - edge) < .01) neighbor = true;
                        }
                        if (!neighbor) continue; // Outer line padding has no adjacent struck text.
                        const qreal inner = edge + (left ? padding : -padding);
                        for (int x = qCeil((qMin(edge, inner)) * scaleX + 1);
                             x < (qMax(edge, inner)) * scaleX - 1; ++x) {
                            int covered = 0;
                            for (int y = qMax(0, qFloor((rect.top()) * scale));
                                 y < qMin(plain.height(), qCeil((rect.bottom()) * scale)); ++y)
                                if (qAbs(plain.pixelColor(x, y).alpha() - decorated.pixelColor(x, y).alpha()) >= 20) ++covered;
                            QVERIFY2(covered > 0, left ? "Missing wrapped/bidi left gutter" : "Missing wrapped/bidi right gutter");
                        }
                    }
                }
            }
        }
        item.m_linkUnderline = false;
        if (strike) { ranges.removeLast(); item.m_ranges = ranges; }
        item.prepare();
        QCOMPARE(raster(), plain);
    }
    void strikeoutGutters_data()
    {
        QTest::addColumn<qreal>("padding");
        QTest::addColumn<QPointF>("scale");
        QTest::addColumn<int>("mode");
        for (qreal padding : {0., 4., 12.})
            for (auto scale : {QPointF(1, 1), QPointF(1.25, 1.25), QPointF(1.5, 1.5),
                               QPointF(2, 2), QPointF(1.250814, 1.25)})
                for (int mode = 0; mode < 7; ++mode)
                    QTest::newRow(qPrintable(QString("%1-%2-%3").arg(padding).arg(scale.x()).arg(mode)))
                        << padding << scale << mode;
    }
    void strikeoutGutters()
    {
        QFETCH(qreal, padding); QFETCH(QPointF, scale); QFETCH(int, mode);
        QMarkdownPrivate::PreparedTextLayout item;
        QFont body("DejaVu Sans"), code("DejaVu Sans Mono");
        body.setPixelSize(28); code.setPixelSize(18);
        item.m_layoutFont = item.layoutFont(body); item.m_codeFont = code;
        item.m_text = "body CODE tail"; item.m_layoutWidth = 600;
        item.m_codeHorizontalPadding = padding; item.m_codeVerticalPadding = 2;
        item.m_codes = {QVariantMap{{"start", 5}, {"length", 4}}};
        QVariantList ranges{QVariantMap{{"start", 5}, {"length", 4}, {"flags", QMarkdownPrivate::Code}}};
        item.m_ranges = ranges; item.prepare();
        auto raster = [&] {
            QImage image(qCeil(650 * scale.x()), qCeil(100 * scale.y()), QImage::Format_ARGB32_Premultiplied);
            image.fill(Qt::transparent);
            QPainter painter(&image); painter.scale(scale.x(), scale.y()); item.paintForeground(&painter);
            return image;
        };
        const auto plain = raster();
        // Continuous, isolated, beginning/ending on code, separated spans,
        // inherited strikeout, and linked code with its own decoration color.
        const int start = mode == 1 || mode == 2 ? 5 : 0;
        const int end = mode == 1 || mode == 3 ? 9 : 14;
        if (mode == 5) { body.setStrikeOut(true); item.m_layoutFont = item.layoutFont(body); }
        else {
            ranges.append(QVariantMap{{"start", start}, {"length", end - start}, {"flags", QMarkdownPrivate::Strikethrough}});
            if (mode == 4) ranges = {ranges.first(),
                QVariantMap{{"start", 0}, {"length", 4}, {"flags", QMarkdownPrivate::Strikethrough}},
                QVariantMap{{"start", 5}, {"length", 4}, {"flags", QMarkdownPrivate::Code | QMarkdownPrivate::Strikethrough}},
                QVariantMap{{"start", 10}, {"length", 4}, {"flags", QMarkdownPrivate::Strikethrough}}};
            item.m_ranges = ranges;
        }
        if (mode == 6) {
            item.m_links = {QVariantMap{{"start", 5}, {"length", 4}, {"destination", "target"}}};
            item.m_linkUnderline = false;
        }
        item.prepare();
        const auto decorated = raster();
        const auto rects = item.rangeRectangles(5, 9); QCOMPARE(rects.size(), 1);
        const QRectF rect = rects.first();
        const auto line = item.m_layout->lineAt(0);
        const qreal baseline = line.y() + line.ascent();
        const qreal bodyY = baseline - QRawFont::fromFont(body).ascent() / 3;
        const qreal codeY = baseline - QRawFont::fromFont(code).ascent() / 3;
        for (bool left : {true, false}) {
            const bool connected = mode == 0 || mode == 5 || mode == 6
                || (left ? mode == 3 : mode == 2);
            const qreal outer = left ? rect.left() : rect.right();
            const qreal inner = outer + (left ? padding : -padding);
            // Inspect every physical column strictly inside each padding gutter.
            for (int x = qCeil((qMin(inner, outer)) * scale.x() + 1);
                 x < (qMax(inner, outer)) * scale.x() - 1; ++x) {
                const qreal logicalX = (x + .5) / scale.x();
                const qreal t = (logicalX - outer) / (inner - outer);
                const qreal expectedY = bodyY + t * (codeY - bodyY);
                int coverage = 0;
                for (int y = 0; y < decorated.height(); ++y) {
                    if (qAbs(decorated.pixelColor(x, y).alpha() - plain.pixelColor(x, y).alpha()) < 20) continue;
                    const qreal logicalY = (y + .5) / scale.y();
                    QVERIFY2(connected, "Strikeout extended into an unconnected outer gutter");
                    QVERIFY2(qAbs(logicalY - expectedY) < 1.5 / scale.y() + 1,
                             "Gutter strikeout left its interpolated native-metric path");
                    if (mode == 6) QVERIFY(decorated.pixelColor(x, y).blue() > decorated.pixelColor(x, y).red());
                    ++coverage;
                }
                if (connected) QVERIFY2(coverage > 0, left ? "Missing left gutter strikeout" : "Missing right gutter strikeout");
            }
        }
    }
    void adjacentCodeStrikeout()
    {
        for (auto scale : {QPointF(1, 1), QPointF(1.25, 1.25), QPointF(1.5, 1.5),
                           QPointF(2, 2), QPointF(1.250814, 1.25)}) {
            QMarkdownPrivate::PreparedTextLayout item;
            QFont font("DejaVu Sans Mono"); font.setPixelSize(24);
            item.m_layoutFont = item.layoutFont(font); item.m_codeFont = font;
            item.m_text = "CODECODE"; item.m_layoutWidth = 400;
            item.m_codeHorizontalPadding = 12; item.m_codeForeground = Qt::red;
            item.m_codes = {QVariantMap{{"start", 0}, {"length", 4}},
                               QVariantMap{{"start", 4}, {"length", 4}}};
            item.m_links = {QVariantMap{{"start", 4}, {"length", 4}, {"destination", "target"}}};
            item.m_linkUnderline = false; item.m_linkColor = Qt::blue;
            item.m_ranges = {QVariantMap{{"start", 0}, {"length", 8},
                {"flags", QMarkdownPrivate::Code | QMarkdownPrivate::Strikethrough}}};
            item.prepare();
            QImage image(qCeil(450 * scale.x()), qCeil(80 * scale.y()), QImage::Format_ARGB32_Premultiplied);
            image.fill(Qt::transparent);
            { QPainter painter(&image); painter.scale(scale.x(), scale.y()); item.paintForeground(&painter); }
            const auto left = item.rangeRectangles(0, 4).first();
            const auto right = item.rangeRectangles(4, 8).first();
            const qreal boundary = left.right();
            QVERIFY(qAbs(boundary - right.left()) < .01);
            const auto line = item.m_layout->lineAt(0);
            const qreal y = line.y() + line.ascent() - QRawFont::fromFont(font).ascent() / 3;
            for (int px = qCeil((boundary - 12) * scale.x() + 1);
                 px < (boundary + 12) * scale.x() - 1; ++px) {
                int covered = 0;
                for (int py = qFloor((y - 2) * scale.y());
                     py <= qCeil((y + 2) * scale.y()); ++py) {
                    const auto color = image.pixelColor(px, py);
                    if (color.alpha() < 20) continue;
                    const qreal x = (px + .5) / scale.x();
                    if (x < boundary - 1 / scale.x()) QVERIFY(color.red() > color.blue());
                    if (x > boundary + 1 / scale.x()) QVERIFY(color.blue() > color.red());
                    ++covered;
                }
                QVERIFY2(covered > 0, "Missing strikeout between adjacent code fragments");
            }
        }
    }
    void separatedDecorationEndpoints_data()
    {
        QTest::addColumn<int>("decoration");
        for (int decoration = 0; decoration < 4; ++decoration)
            QTest::newRow(qPrintable(QString::number(decoration))) << decoration;
    }
    void separatedDecorationEndpoints()
    {
        QFETCH(int, decoration);
        QMarkdownPrivate::PreparedTextLayout item;
        QFont font("DejaVu Sans"); font.setPixelSize(24);
        item.m_layoutFont = item.layoutFont(font); item.m_codeFont = font;
        item.m_text = "code first intervening second tail";
        item.m_layoutWidth = 800;
        const QVariantList plainRanges{QVariantMap{{"start", 0}, {"length", 4}, {"flags", QMarkdownPrivate::Code}}};
        item.m_ranges = plainRanges; item.prepare();
        const qreal sx = 1.250814, sy = 1.25;
        auto raster = [&] {
            QImage image(1100, 100, QImage::Format_ARGB32_Premultiplied);
            image.fill(Qt::transparent);
            QPainter painter(&image); painter.scale(sx, sy); item.paintForeground(&painter);
            return image;
        };
        const auto plain = raster();
        // Identical font/color/shift can be merged by Qt into one glyph run.
        // Effective interval boundaries must still keep the two lines apart.
        const int first = 5, second = 23;
        if (decoration == 0) {
            auto ranges = plainRanges;
            for (int start : {first, second})
                ranges.append(QVariantMap{{"start", start}, {"length", start == first ? 5 : 6},
                    {"flags", QMarkdownPrivate::Strikethrough}});
            item.m_ranges = ranges;
        } else {
            // Underline and overline inherited from a body font also cross the
            // code boundary. Test their native endpoints over the whole line.
            font.setUnderline(decoration == 1 || decoration == 3); font.setOverline(decoration == 2);
            item.m_layoutFont = item.layoutFont(font); item.m_codeFont = font;
            if (decoration == 3) {
                item.m_links = {QVariantMap{{"start", 10}, {"length", 13}, {"destination", "target"}}};
                item.m_linkColor = Qt::black; item.m_linkUnderline = false;
            }
        }
        item.prepare();
        const auto decorated = raster();
        const auto line = item.m_layout->lineAt(0);
        const auto raw = line.glyphRuns().first().rawFont();
        const qreal baseline = line.position().y() + line.ascent();
        const qreal y = baseline + (decoration == 0 ? -raw.ascent() / 3
            : decoration == 1 || decoration == 3 ? raw.underlinePosition() : -raw.ascent());
        QVector<QRectF> bands;
        const auto positions = decoration == 0 ? QList<int>{first, second}
            : decoration == 3 ? QList<int>{0, second} : QList<int>{0};
        for (int start : positions) {
            const int length = decoration == 0 ? (start == first ? 5 : 6)
                : decoration == 3 ? (start == 0 ? 10 : item.m_text.size() - second) : item.m_text.size();
            // Native shaped cursor advances plus the known two code gutters
            // provide an oracle independent of the renderer's cached fragments.
            const qreal left = line.cursorToX(start) + item.m_codeHorizontalPadding * (start == 0 ? 1 : 2);
            const qreal right = line.cursorToX(start + length) + 2 * item.m_codeHorizontalPadding;
            bands.append(QRectF(left, y - raw.lineThickness() / 2,
                right - left, raw.lineThickness()));
        }
        int differences = 0;
        for (int py = 0; py < plain.height(); ++py) for (int px = 0; px < plain.width(); ++px) {
            if (qAbs(plain.pixelColor(px, py).alpha() - decorated.pixelColor(px, py).alpha()) < 20) continue;
            ++differences;
            bool inside = false;
            for (const auto &band : bands)
                if (band.adjusted(-1 / sx, -1 / sy, 1 / sx, 1 / sy)
                    .contains(QPointF((px + .5) / sx, (py + .5) / sy))) inside = true;
            QVERIFY2(inside, qPrintable(QString("Decoration outside advance/metric bounds at %1,%2").arg(px).arg(py)));
        }
        QVERIFY(differences > 20);
    }
    void paddingPreparationMeasurements()
    {
        QString text; QVariantList codes, ranges;
        for (int i=0; i<1000; ++i) {
            const int start=text.size(); text += "word code more ";
            codes.append(QVariantMap{{"start",start+5},{"length",4}});
            ranges.append(QVariantMap{{"start",start+5},{"length",4},{"flags",QMarkdownPrivate::Code}});
        }
        QMarkdownPrivate::PreparedTextLayout item; QFont font("DejaVu Sans"); font.setPixelSize(16);
        item.m_layoutFont = item.layoutFont(font); item.m_codeFont = font; item.m_text = text; item.m_layoutWidth = 240;
        item.m_ranges = ranges; item.m_codes = codes;
        for (qreal padding : {0.,4.}) {
            item.m_codeHorizontalPadding = padding; item.m_codeVerticalPadding = padding ? 2 : 0;
            QElapsedTimer timer; timer.start();
            for (int run=0; run<5; ++run) { item.m_color = run%2 ? Qt::black : Qt::darkGray; item.prepare(); }
            QVERIFY(item.m_layout);
            qInfo() << "production padding preparation" << padding << "mean_ms" << timer.nsecsElapsed()/5.e6
                    << "characters" << text.size() << "spans" << codes.size() << "lines" << item.m_layout->lineCount();
        }
    }
    void inlinePaddingDefaultsAndReset()
    {
        MarkdownStyle style;
        for (auto preset : {MarkdownStyle::Legacy, MarkdownStyle::PolishedLight, MarkdownStyle::PolishedDark,
                             MarkdownStyle::MinimalLight, MarkdownStyle::MinimalDark}) {
            style.setPreset(preset);
            QCOMPARE(style.inlineCode()->horizontalPadding(), 4.0);
            QCOMPARE(style.inlineCode()->verticalPadding(), 2.0);
        }
        auto *code = style.inlineCode();
        QSignalSpy horizontal(code, &InlineCodeStyle::horizontalPaddingChanged);
        QSignalSpy vertical(code, &InlineCodeStyle::verticalPaddingChanged);
        code->setHorizontalPadding(8); code->setHorizontalPadding(8);
        QCOMPARE(horizontal.size(), 1);
        style.setPreset(MarkdownStyle::Legacy); QCOMPARE(code->horizontalPadding(), 8.0);
        code->resetHorizontalPadding(); QCOMPARE(code->horizontalPadding(), 4.0);
        code->setVerticalPadding(-1); QCOMPARE(code->verticalPadding(), -1.0);
        code->setVerticalPadding(std::numeric_limits<qreal>::infinity()); QCOMPARE(vertical.size(), 2);
        code->resetVerticalPadding(); QCOMPARE(code->verticalPadding(), 2.0);
        code->setHorizontalPadding(12); style.resetOverrides(); QCOMPARE(code->horizontalPadding(), 4.0);
    }
    void inlinePaddingGeometry_data()
    {
        QTest::addColumn<QString>("text");
        QTest::addColumn<int>("width");
        for (const QString &text : {QString(" "), QString("abc "), QString("firstsecond"), QString::fromUtf8("אבג abc אבג"),
                                   QString::fromUtf8("é🙂👩‍💻 words")})
            for (int width : {1, 32, 80, 220})
                QTest::newRow(qPrintable(text + QString::number(width))) << text << width;
    }
    void inlinePaddingGeometry()
    {
        QFETCH(QString, text); QFETCH(int, width);
        QMarkdownPrivate::PreparedTextLayout item;
        QFont font("DejaVu Sans"); font.setPixelSize(16);
        item.m_layoutFont = item.layoutFont(font); item.m_codeFont = font; item.m_text = text; item.m_layoutWidth = width;
        item.m_ranges = {QVariantMap{{"start", 0}, {"length", text.size()}, {"flags", QMarkdownPrivate::Code}}};
        item.m_codes = {QVariantMap{{"start", 0}, {"length", text.size()}}};
        item.m_links = {QVariantMap{{"start", 0}, {"length", text.size()}, {"destination", "target"}}};
        item.prepare();
        QVERIFY(item.m_layout && !item.m_codeRects.isEmpty());
        QCOMPARE(item.m_text, text);
        QCOMPARE(item.m_layout->text(), text);
        const qreal paddedHeight = item.m_logicalHeight;
        for (const auto &rect : item.m_codeRects) {
            QCOMPARE(item.linkAt(rect.left() + .1, rect.center().y()), 0);
            QCOMPARE(item.linkAt(rect.right() - .1, rect.center().y()), 0);
            QCOMPARE(item.linkAt(rect.center().x(), rect.top() + .1), 0);
            QVERIFY(rect.bottom() <= paddedHeight + .01);
        }
        item.m_codeHorizontalPadding = 0; item.m_codeVerticalPadding = 0;
        item.prepare();
        QVERIFY(item.m_logicalHeight < paddedHeight);
        QTextLayout baseline(text, font);
        baseline.setFormats(item.m_layout->formats());
        QTextOption option; option.setWrapMode(QTextOption::WrapAtWordBoundaryOrAnywhere); baseline.setTextOption(option);
        baseline.beginLayout(); qreal height = 0; int count = 0;
        while (true) { auto line = baseline.createLine(); if (!line.isValid()) break; line.setLineWidth(width); height += line.height(); ++count; }
        baseline.endLayout(); QCOMPARE(item.m_logicalHeight, height); QCOMPARE(item.m_layout->lineCount(), count);
        item.m_codeHorizontalPadding = 4; item.m_codeVerticalPadding = 2;
        item.prepare();
        QCOMPARE(item.m_logicalHeight, paddedHeight);
        item.m_layoutFont = item.layoutFont(QFont("DejaVu Sans", 24)); item.m_codeFont = QFont("DejaVu Sans", 24);
        item.prepare();
        QVERIFY(item.m_logicalHeight != paddedHeight);
    }
    void codeFragmentWithPartialLink()
    {
        QMarkdownPrivate::PreparedTextLayout item; QFont font("DejaVu Sans"); font.setPixelSize(20);
        item.m_layoutFont = item.layoutFont(font); item.m_codeFont = font; item.m_text = "abcDEF"; item.m_layoutWidth = 200;
        item.m_ranges = {QVariantMap{{"start",0},{"length",6},{"flags",QMarkdownPrivate::Code}}};
        item.m_codes = {QVariantMap{{"start",0},{"length",6}}};
        item.m_links = {QVariantMap{{"start",3},{"length",3},{"destination","target"}}};
        item.m_codeForeground = Qt::red; item.m_linkColor = Qt::blue; item.prepare();
        QCOMPARE(item.m_codeRects.size(),1); const auto rect=item.m_codeRects[0];
        QCOMPARE(item.linkAt(rect.left()+1,rect.center().y()),-1);
        QCOMPARE(item.linkAt(rect.right()-1,rect.center().y()),0);
        QImage image(qCeil(item.m_layoutWidth),qCeil(item.m_logicalHeight),QImage::Format_ARGB32_Premultiplied); image.fill(Qt::transparent);
        { QPainter painter(&image); item.paintForeground(&painter); }
        int red=0,blue=0;
        for(int y=0;y<image.height();++y) for(int x=0;x<image.width();++x) {
            const auto color=image.pixelColor(x,y);
            if(color.alpha()>100 && color.red()>200 && color.blue()<20) ++red;
            if(color.alpha()>100 && color.blue()>200 && color.red()<20) ++blue;
        }
        QVERIFY(red>10); QVERIFY(blue>10);

    }
    void adjacentCodePaddingAndLinkBoundaries()
    {
        QMarkdownPrivate::PreparedTextLayout item;
        QFont font("DejaVu Sans"); font.setPixelSize(20); item.m_layoutFont = item.layoutFont(font); item.m_codeFont = font;
        item.m_text = "firstsecond"; item.m_layoutWidth = 400;
        item.m_ranges = {QVariantMap{{"start", 0}, {"length", 11}, {"flags", QMarkdownPrivate::Code}}};
        item.m_codes = {QVariantMap{{"start", 0}, {"length", 5}}, QVariantMap{{"start", 5}, {"length", 6}}};
        item.m_links = {QVariantMap{{"start", 0}, {"length", 5}, {"destination", "first"}},
                           QVariantMap{{"start", 5}, {"length", 6}, {"destination", "second"}}};
        item.prepare();
        QVERIFY(item.m_layout && item.m_codeRects.size() == 2);
        const auto rects = item.m_codeRects; QVERIFY(rects[0].right() <= rects[1].left() + .01);
        for (int i = 0; i < 2; ++i) {
            QCOMPARE(item.linkAt(rects[i].left() + .1, rects[i].center().y()), i);
            QCOMPARE(item.linkAt(rects[i].right() - .1, rects[i].center().y()), i);
        }
        item.m_alignment = Qt::AlignRight;
        item.prepare();
        QVERIFY(item.m_codeRects.last().right() > 399);
        item.m_alignment = Qt::AlignHCenter;
        item.prepare();
        QVERIFY(std::abs((item.m_codeRects.first().left() + item.m_codeRects.last().right()) / 2 - 200) < .1);
    }

    void tablePresentationContracts()
    {
        MarkdownStyle style;
        auto *table = style.table();
        for (auto preset : {MarkdownStyle::Legacy, MarkdownStyle::PolishedLight, MarkdownStyle::PolishedDark,
                            MarkdownStyle::MinimalLight, MarkdownStyle::MinimalDark}) {
            style.setPreset(preset);
            QCOMPARE(table->borderMode(), int(MarkdownStyle::TableBorderGrid));
            QCOMPARE(table->alternateRowBackground(), table->bodyBackground());
        }
        QSignalSpy mode(table, &TableStyle::borderModeChanged);
        QSignalSpy alternate(table, &TableStyle::alternateRowBackgroundChanged);
        table->setBorderMode(MarkdownStyle::TableBorderRows);
        table->setBorderMode(MarkdownStyle::TableBorderRows);
        QCOMPARE(mode.size(), 1);
        table->setBodyBackground(Qt::red);
        QCOMPARE(table->alternateRowBackground(), QColor(Qt::red));
        QCOMPARE(alternate.size(), 1);
        table->setAlternateRowBackground(Qt::transparent);
        table->setAlternateRowBackground(Qt::transparent);
        QCOMPARE(alternate.size(), 2);
        table->setBodyBackground(Qt::blue);
        QCOMPARE(table->alternateRowBackground(), QColor(Qt::transparent));
        style.setPreset(MarkdownStyle::Legacy);
        QCOMPARE(table->borderMode(), int(MarkdownStyle::TableBorderRows));
        table->resetAlternateRowBackground();
        QCOMPARE(table->alternateRowBackground(), QColor(Qt::blue));
        table->resetBorderMode();
        QCOMPARE(table->borderMode(), int(MarkdownStyle::TableBorderGrid));
        table->setAlternateRowBackground(Qt::green);
        style.resetOverrides();
        QCOMPARE(table->alternateRowBackground(), QColor(Qt::transparent));
    }
    void tablePresentationGeometry();
    void tableDefaultsOverridesAndReset()
    {
        MarkdownStyle style;
        for (const auto preset : {MarkdownStyle::Legacy, MarkdownStyle::PolishedLight, MarkdownStyle::PolishedDark,
                                  MarkdownStyle::MinimalLight, MarkdownStyle::MinimalDark}) {
            style.setPreset(preset); auto *table=style.table();
            QCOMPARE(table->headerForeground(),style.bodyColor());
            QCOMPARE(table->headerBackground(),QColor(Qt::transparent)); QCOMPARE(table->bodyBackground(),QColor(Qt::transparent));
            QCOMPARE(table->borderColor(),QColor(Qt::transparent)); QCOMPARE(table->borderWidth(),0.0);
            QCOMPARE(table->horizontalPadding(),4.0); QCOMPARE(table->verticalPadding(),2.0);
        }
        auto *table=style.table(); QSignalSpy changed(table,&TableStyle::horizontalPaddingChanged);
        table->setHorizontalPadding(12); table->setHorizontalPadding(12); QCOMPARE(changed.size(),1);
        style.setPreset(MarkdownStyle::Legacy); QCOMPARE(table->horizontalPadding(),12.0);
        table->resetHorizontalPadding(); QCOMPARE(table->horizontalPadding(),4.0); QCOMPARE(changed.size(),2);
        table->setHeaderForeground(Qt::red); style.setBodyColor(Qt::green); QCOMPARE(table->headerForeground(),QColor(Qt::red));
        table->resetHeaderForeground(); QCOMPARE(table->headerForeground(),QColor(Qt::green));
        table->setBodyBackground(Qt::blue); table->setBorderWidth(2); style.resetOverrides();
        QCOMPARE(table->bodyBackground(),QColor(Qt::transparent)); QCOMPARE(table->borderWidth(),0.0);
    }
    void defaultsAliasesAndNotifications()
    {
        MarkdownStyle style;
        QCOMPARE(style.preset(), MarkdownStyle::Legacy);
        auto *heading = style.headings()->h1();
        QCOMPARE(heading->font(), style.h1Font());
        QCOMPARE(heading->color(), style.h1Color());
        QVERIFY(!heading->separatorVisible());
        QCOMPARE(heading->separatorThickness(), 0.0);
        QCOMPARE(style.codeBlock()->backgroundColor(), QColor(Qt::transparent));
        QSignalSpy flat(&style, &MarkdownStyle::h1ColorChanged), grouped(heading, &HeadingStyle::colorChanged);
        heading->setColor(Qt::red);
        QCOMPARE(style.h1Color(), QColor(Qt::red));
        QCOMPARE(flat.count(), 1); QCOMPARE(grouped.count(), 1);
        style.setH1Color(Qt::blue);
        QCOMPARE(heading->color(), QColor(Qt::blue));
        QCOMPARE(flat.count(), 2); QCOMPARE(grouped.count(), 2);
        style.setH1Color(Qt::blue);
        QCOMPARE(flat.count(), 2); QCOMPARE(grouped.count(), 2);
        QFont font = style.inlineCodeFont(); font.setPixelSize(23);
        style.inlineCode()->setFont(font);
        QCOMPARE(style.inlineCodeFont(), font);
        QCOMPARE(style.inlineCodeFont().resolveMask(), font.resolveMask());
        style.setCodeBlockColor(Qt::cyan);
        QCOMPARE(style.codeBlock()->color(), QColor(Qt::cyan));
        style.codeBlock()->setColor(Qt::magenta);
        QCOMPARE(style.codeBlockColor(), QColor(Qt::magenta));
    }
    void allGroupedFontAliases()
    {
        MarkdownStyle style;
        for (int i = 1; i <= 6; ++i) {
            auto *group = style.headings()->property(qPrintable(QString("h%1").arg(i))).value<QObject *>();
            QVERIFY(group);
            const QByteArray flatName = QString("h%1Font").arg(i).toUtf8();
            QSignalSpy flat(&style, ("2h" + QByteArray::number(i) + "FontChanged()").constData());
            QSignalSpy grouped(group, SIGNAL(fontChanged()));
            QFont font = group->property("font").value<QFont>(); font.setPixelSize(30 + i);
            QVERIFY(group->setProperty("font", font));
            QCOMPARE(style.property(flatName).value<QFont>(), font);
            QCOMPARE(flat.count(), 1); QCOMPARE(grouped.count(), 1);
            font.setItalic(true); QVERIFY(style.setProperty(flatName, font));
            QCOMPARE(group->property("font").value<QFont>().resolveMask(), font.resolveMask());
            QCOMPARE(flat.count(), 2); QCOMPARE(grouped.count(), 2);
        }
        QSignalSpy flat(&style, &MarkdownStyle::inlineCodeFontChanged);
        QSignalSpy grouped(style.inlineCode(), &InlineCodeStyle::fontChanged);
        QFont overlay; overlay.setFamily("QMarkdown alias test");
        style.setInlineCodeFont(overlay);
        QCOMPARE(style.inlineCode()->font().resolveMask(), overlay.resolveMask());
        QCOMPARE(flat.count(), 1); QCOMPARE(grouped.count(), 1);
    }
    void sharedStyleDestruction()
    {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.1\nItem { MarkdownStyle { id: shared; objectName: 'shared'; preset: MarkdownStyle.PolishedDark }"
            "MarkdownView { objectName: 'a'; width: 180; style: shared; markdown: '```\\ncode\\n```' }"
            "MarkdownView { objectName: 'b'; width: 180; style: shared; markdown: '```\\ncode\\n```' } }", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *host = qobject_cast<QQuickItem *>(object.get()); QVERIFY(host);
        auto *style = host->findChild<MarkdownStyle *>("shared"); QVERIFY(style);
        auto *a = host->findChild<QQuickItem *>("a"), *b = host->findChild<QQuickItem *>("b"); QVERIFY(a && b);
        QQuickWindow window; host->setParentItem(window.contentItem()); window.resize(500, 500); window.show();
        b->setX(200);
        QTRY_VERIFY(settled(a) && settled(b));
        auto radius = [](QQuickItem *view) {
            return view->property("style").value<MarkdownStyle *>()->codeBlock()->cornerRadius();
        };
        style->codeBlock()->setCornerRadius(10);
        QTRY_COMPARE(radius(a), 10.);
        QTRY_COMPARE(radius(b), 10.);
        QPointer<CodeBlockStyle> group(style->codeBlock());
        delete style; QVERIFY(group.isNull());
        QTRY_COMPARE(radius(a), 0.0);
        QTRY_COMPARE(radius(b), 0.0);
    }
    void presetsAndExplicitDefaults()
    {
        MarkdownStyle style;
        const auto font = style.bodyFont();
        style.setBodyColor(style.bodyColor());
        style.headings()->h1()->setSeparatorVisible(false);
        style.codeBlock()->setBorderWidth(0);
        style.inlineCode()->setBackgroundColor(Qt::transparent);
        style.setPreset(MarkdownStyle::PolishedDark);
        QCOMPARE(style.bodyColor(), QColor("#202020"));
        QVERIFY(!style.headings()->h1()->separatorVisible());
        QCOMPARE(style.codeBlock()->borderWidth(), 0.0);
        QCOMPARE(style.inlineCode()->backgroundColor(), QColor(Qt::transparent));
        QCOMPARE(style.h2Color(), QColor("#e6e6e6"));
        QCOMPARE(style.linkColor(), QColor("#8db9f2"));
        QCOMPARE(style.bodyFont(), font);
        style.resetOverrides();
        QCOMPARE(style.bodyColor(), QColor("#e6e6e6"));
        QVERIFY(style.headings()->h1()->separatorVisible());
        QCOMPARE(style.headings()->h2()->separatorSpacing(), 8.0);
        QCOMPARE(style.codeBlock()->borderWidth(), 1.0);
        QCOMPARE(style.inlineCode()->backgroundColor(), QColor("#30343b"));
        style.headings()->h1()->setSeparatorSpacing(22);
        style.headings()->h1()->resetSeparatorSpacing();
        QCOMPARE(style.headings()->h1()->separatorSpacing(), 8.0);
        style.setPreset(MarkdownStyle::MinimalLight);
        QCOMPARE(style.blockSpacing(), 8.0);
        QCOMPARE(style.thematicBreakColor(), QColor("#d0d7de"));
        QCOMPARE(style.bodyFont(), font);
        QVERIFY(!style.headings()->h1()->separatorVisible());
        QCOMPARE(style.codeBlock()->borderWidth(), 0.0);
        style.restoreDefaults();
        QCOMPARE(style.preset(), MarkdownStyle::Legacy);
        QCOMPARE(style.thematicBreakColor(), QColor("#202020"));
    }
    void declarationOrderAndFontEdits_data()
    {
        QTest::addColumn<QByteArray>("properties");
        QTest::newRow("preset-first") << QByteArray("preset: MarkdownStyle.PolishedDark; bodyColor: '#202020'; headings.h1.separatorVisible: false; codeBlock.borderWidth: 0; inlineCode.backgroundColor: 'transparent'");
        QTest::newRow("preset-last") << QByteArray("bodyColor: '#202020'; headings.h1.separatorVisible: false; codeBlock.borderWidth: 0; inlineCode.backgroundColor: 'transparent'; preset: MarkdownStyle.PolishedDark");
    }
    void declarationOrderAndFontEdits()
    {
        QFETCH(QByteArray, properties);
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.1\nMarkdownStyle { " + properties +
            "; headings.h1.font.pixelSize: 29; inlineCode.font.italic: true; function edit() { codeBlock.font.pixelSize = 31 } }", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *style = qobject_cast<MarkdownStyle *>(object.get()); QVERIFY(style);
        QCOMPARE(style->bodyColor(), QColor("#202020"));
        QVERIFY(!style->headings()->h1()->separatorVisible());
        QCOMPARE(style->codeBlock()->borderWidth(), 0.0);
        QCOMPARE(style->inlineCode()->backgroundColor(), QColor(Qt::transparent));
        QCOMPARE(style->h1Font().pixelSize(), 29);
        QVERIFY(style->inlineCodeFont().italic());
        QVERIFY(QMetaObject::invokeMethod(style, "edit"));
        QCOMPARE(style->codeBlockFont().pixelSize(), 31);
        style->setPreset(MarkdownStyle::MinimalLight);
        QCOMPARE(style->h1Font().pixelSize(), 29);
        QCOMPARE(style->codeBlockFont().pixelSize(), 31);
        QVERIFY(QQmlProperty(style, "codeBlock.font", &engine).reset());
        QVERIFY(style->codeBlockFont().pixelSize() != 31);
    }
    void resetPreservesBindingsAndOwnedGroups()
    {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.1\nItem { id: host; property color ink: 'red'; property real pad: 33; MarkdownStyle { id: s; objectName: 'style'; headings.h1.color: host.ink; codeBlock.horizontalPadding: host.pad; preset: MarkdownStyle.PolishedDark } }", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *style = object->findChild<MarkdownStyle *>("style"); QVERIFY(style);
        QPointer<HeadingStyle> group(style->headings()->h1());
        QCOMPARE(style->h1Color(), QColor(Qt::red));
        style->resetOverrides();
        QCOMPARE(style->h1Color(), QColor("#e6e6e6"));
        QCOMPARE(style->codeBlock()->horizontalPadding(), 12.0);
        object->setProperty("ink", QColor(Qt::blue)); object->setProperty("pad", 7);
        QCOMPARE(style->h1Color(), QColor(Qt::blue));
        QCOMPARE(style->codeBlock()->horizontalPadding(), 7.0);
        style->setPreset(MarkdownStyle::MinimalLight);
        QCOMPARE(style->h1Color(), QColor(Qt::blue));
        QVERIFY(group == style->headings()->h1());
        object.reset(); QVERIFY(group.isNull());
    }
    void revisionedApi()
    {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QMarkdown 1.0\nMarkdownStyle { preset: 1 }", {});
        QVERIFY(component.isError());
        QQmlComponent legacyComponent(&engine);
        legacyComponent.setData("import QMarkdown 1.0\nMarkdownStyle { bodyColor: 'red' }", {});
        QVERIFY2(legacyComponent.isReady(), qPrintable(legacyComponent.errorString()));
        std::unique_ptr<QObject> legacy(legacyComponent.create()); QVERIFY(legacy);
        QQmlComponent styledComponent(&engine);
        styledComponent.setData("import QMarkdown 1.1\nMarkdownStyle { preset: MarkdownStyle.PolishedLight }", {});
        QVERIFY2(styledComponent.isReady(), qPrintable(styledComponent.errorString()));
        std::unique_ptr<QObject> styled(styledComponent.create()); QVERIFY(styled);
        QQmlComponent padding(&engine);
        padding.setData("import QMarkdown 1.6\nMarkdownStyle { inlineCode.horizontalPadding: 8; inlineCode.verticalPadding: 3 }", {});
        QVERIFY2(padding.isReady(),qPrintable(padding.errorString()));
        std::unique_ptr<QObject> padded(padding.create()); QVERIFY(padded);
        auto *style=qobject_cast<MarkdownStyle *>(padded.get()); QVERIFY(style);
        QCOMPARE(style->inlineCode()->horizontalPadding(),8.0); QCOMPARE(style->inlineCode()->verticalPadding(),3.0);
    }
    void surfacesAndInvalidMetrics()
    {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.1\nMarkdownView { width: 120; style: MarkdownStyle { preset: MarkdownStyle.PolishedLight } }", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        QQuickWindow window; view->setParentItem(window.contentItem()); window.resize(400, 800); window.show();
        view->setProperty("markdown", "# one\n\n## *two*\n\n### three\n\n#\n\n> ## quoted\n\n- # listed\n\n```\n  literal *x*  \n```\n\n```\n```\n\n    longlonglonglonglonglonglonglong\n\n> ~~~\n> nested quote\n> ~~~\n\n- item\n\n      nested list");
        {
            auto surface = tiles(view);
            auto style = surface->coordinator()->style();
            auto codes = [&] {
                QList<QMarkdownPrivate::BlockGeometry> result;
                if (settled(view))
                    for (const auto &block : surface->snapshot()->blocks)
                        if (block.kind == QMarkdownPrivate::PresentationKind::CodeBlock) result.append(block);
                return result;
            };
            QTRY_COMPARE(codes().size(), 5);
            const auto literal = codes().first();
            QCOMPARE(literal.source, "  literal *x*  \n");
            QCOMPARE(literal.textOrigin - literal.rect.topLeft(), QPointF(12, 12));
            QCOMPARE(literal.selectable.width(), 96.);
            QCOMPARE(literal.rect.height(), literal.selectable.height() + 24);
            QCOMPARE(style->codeBlock()->backgroundColor(), QColor("#eff1f3"));
            QCOMPARE(style->codeBlock()->cornerRadius(), 6.);
            style->codeBlock()->setHorizontalPadding(std::numeric_limits<qreal>::infinity());
            style->codeBlock()->setVerticalPadding(-10);
            style->codeBlock()->setCornerRadius(std::numeric_limits<qreal>::quiet_NaN());
            style->headings()->h1()->setSeparatorThickness(std::numeric_limits<qreal>::infinity());
            style->headings()->h1()->setSeparatorSpacing(-4);
            QTRY_VERIFY(!codes().isEmpty() && codes().first().textOrigin == codes().first().rect.topLeft());
            view->setWidth(.5);
            style->codeBlock()->setHorizontalPadding(100);
            QTRY_VERIFY(settled(view));
            QVERIFY(qIsFinite(surface->contentHeight()));
        }
    }
    void separatorAtEveryLevel_data()
    {
        QTest::addColumn<int>("level");
        for (int i = 1; i <= 6; ++i) QTest::newRow(qPrintable(QString("h%1").arg(i))) << i;
    }
    void separatorAtEveryLevel()
    {
        QFETCH(int, level);
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.1\nMarkdownView { width: 180 }", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        QQuickWindow window; view->setParentItem(window.contentItem()); window.resize(300, 500); window.show();
        auto *style = view->property("style").value<MarkdownStyle *>(); QVERIFY(style);
        auto *group = style->headings()->property(qPrintable(QString("h%1").arg(level))).value<QObject *>(); QVERIFY(group);
        group->setProperty("separatorVisible", true); group->setProperty("separatorThickness", 3);
        group->setProperty("separatorSpacing", 4); group->setProperty("separatorColor", QColor(Qt::red));
        const QString prefix(level, '#');
        view->setProperty("markdown", prefix + " plain\n\n" + prefix + " *formatted*");
        QTRY_COMPARE(bands(window, Qt::red, 1).size(), 2);
        const auto rows = bands(window, Qt::red, 1);
        QVERIFY(rows.first() > 4);
        QCOMPARE(bands(window, Qt::red, 178), rows);
        const auto frame = window.grabWindow();
        const auto thickness = qRound(3 * window.effectiveDevicePixelRatio());
        for (int row : rows) {
            for (int y = row; y < row + thickness; ++y) QCOMPARE(frame.pixelColor(1, y), QColor(Qt::red));
            QVERIFY(frame.pixelColor(1, row + thickness) != QColor(Qt::red));
        }
        QVERIFY(QQmlProperty(group, "separatorVisible", &engine).reset());
        QTRY_VERIFY(bands(window, Qt::red, 1).isEmpty());
    }
    void headingImageTransitions()
    {
        QTemporaryDir directory; QVERIFY(directory.isValid());
        QImage image(40, 20, QImage::Format_RGB32); image.fill(Qt::red);
        QVERIFY(image.save(directory.filePath("image.png")));
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.1\nMarkdownView { width: 180; style: MarkdownStyle { preset: MarkdownStyle.PolishedLight } }", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        QQuickWindow window; view->setParentItem(window.contentItem()); window.resize(400, 500); window.show();
        view->setProperty("baseUrl", QUrl::fromLocalFile(directory.filePath("doc.md")));
        view->setProperty("markdown", "# before ![image](image.png) *after*\n\n## ![only](image.png)");
        auto headings = view->property("style").value<MarkdownStyle *>()->headings();
        headings->h1()->setSeparatorColor(Qt::magenta);
        headings->h2()->setSeparatorColor(Qt::magenta);
        QTRY_COMPARE(bands(window, Qt::magenta, 1).size(), 2);
        auto *policy = view->property("resourcePolicy").value<QObject *>(); QVERIFY(policy);
        policy->setProperty("allowedFileRoots", QVariant::fromValue(QList<QUrl>{QUrl::fromLocalFile(directory.path())}));
        QTRY_COMPARE(bands(window, Qt::red, 5).size(), 2);
        QCOMPARE(bands(window, Qt::magenta, 1).size(), 2);
        for (auto y : bands(window, Qt::magenta, 1)) QVERIFY(y >= 20);
        policy->setProperty("allowedFileRoots", QVariant::fromValue(QList<QUrl>{}));
        QTRY_VERIFY(bands(window, Qt::red, 5).isEmpty() && settled(view));
        QCOMPARE(bands(window, Qt::magenta, 1).size(), 2);
    }
    void inlineGeometryAndPaint_data()
    {
        QTest::addColumn<QString>("text");
        QTest::newRow("wrap") << QString("code words wrap words words words");
        QTest::newRow("bidi") << QString::fromUtf8("abc אבג xyz مرحبا");
        QTest::newRow("graphemes") << QString::fromUtf8("á é 👩‍💻 🙂 code words");
        QTest::newRow("newlines") << QString("first\nsecond\nthird");
    }
    void inlineGeometryAndPaint()
    {
        QFETCH(QString, text);
        QMarkdownPrivate::PreparedTextLayout item;
        QFont font = QGuiApplication::font(); font.setPixelSize(20);
        item.m_layoutFont = item.layoutFont(font); item.m_codeFont = font; item.m_layoutWidth = 130; item.m_text = text;
        item.m_ranges = {QVariantMap{{"start", 0}, {"length", text.size()},
            {"flags", QMarkdownPrivate::Code | QMarkdownPrivate::Strong | QMarkdownPrivate::Emphasis}}};
        item.m_links = {QVariantMap{{"start", 0}, {"length", text.size() / 2}, {"destination", "target"}}};

        item.prepare();
        QVERIFY(item.m_layout && item.m_logicalHeight > 0);
        const QRectF geometry(0, 0, item.m_layoutWidth, item.m_logicalHeight);
        const qreal height = item.m_logicalHeight;
        QList<int> hits;
        for (int y = 0; y < item.m_logicalHeight; y += 3)
            for (int x = 0; x < item.m_layoutWidth; x += 3) hits.append(item.linkAt(x, y));

        item.m_codeForeground = Qt::red;

        item.prepare();
        QVERIFY(item.m_layout && !item.m_layout->formats().isEmpty());

        item.prepare();
        QCOMPARE(item.m_layout->formats().last().format.foreground().color(), QColor(Qt::red));
        QCOMPARE(QRectF(0, 0, item.m_layoutWidth, item.m_logicalHeight), geometry);
        QCOMPARE(item.m_logicalHeight, height);
        int index = 0;
        for (int y = 0; y < item.m_logicalHeight; y += 3)
            for (int x = 0; x < item.m_layoutWidth; x += 3) QCOMPARE(item.linkAt(x, y), hits[index++]);
        for (const auto &range : item.m_layout->formats())
            QCOMPARE(range.format.foreground().color(), range.start < text.size() / 2 ? item.m_linkColor : QColor(Qt::red));
        QVERIFY(!item.m_codeRects.isEmpty());
        MarkdownStyle style;
        style.inlineCode()->setCornerRadius(std::numeric_limits<qreal>::infinity());
        style.inlineCode()->setHorizontalPadding(-1);
        style.inlineCode()->setVerticalPadding(std::numeric_limits<qreal>::quiet_NaN());
        QCOMPARE(QMarkdownPrivate::TilePaint::capture(style).inlineRadius, 0.);
        const auto layout = QMarkdownPrivate::LayoutStyle::capture(style);
        QCOMPARE(layout.inlineX, 0.);
        QCOMPARE(layout.inlineY, 0.);
    }
    void sharpnessPresentationFixtures()
    {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData(R"(
            import QtQuick
            import QMarkdown
            Flickable {
                width: 600; height: 440; clip: true
                contentHeight: document.height + 32
                MarkdownView {
                    id: document
                    objectName: "sharpnessDocument"
                    x: 16.3; y: 16.3; width: 560
                    selectionEnabled: true
                    tablesEnabled: true
                    syntaxHighlightingEnabled: true
                    style: MarkdownStyle {
                        preset: MarkdownStyle.PolishedLight
                        // Keep the scrolling fixture independent of desktop defaults.
                        bodyFont.family: "Inter"
                        bodyFont.pointSize: 10
                        codeBlockFont.pointSize: 10
                        inlineCodeFont.pointSize: 10
                    }
                }
            }
        )", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *flick = qobject_cast<QQuickItem *>(object.get()); QVERIFY(flick);
        auto *view = flick->findChild<QQuickItem *>("sharpnessDocument"); QVERIFY(view);
        view->setProperty("markdown", "# Heading **bold** and *italic*\n\n"
            "## Second heading with `code`\n\n"
            "Body with **strong**, *emphasis*, `inline code` and [linked text](target).\n\n"
            "| Column | Details |\n| --- | --- |\n| **Bold** | *Italic* and `code` |\n"
            "| Link | [destination](target) |\n\n"
            "```cpp\n// Highlighted code\nint main() {\n    const auto text = \"crisp edges\";\n    return 42;\n}\n```\n\n"
            "### After scrolling\n\nMore **formatted** text and `inline code`.\n\n"
            "Trailing paragraph.\n\nTrailing paragraph.\n\nTrailing paragraph.");
        QQuickWindow window; window.resize(600, 440); window.setColor(Qt::white);
        flick->setParentItem(window.contentItem()); window.show();
        QVERIFY(QTest::qWaitForWindowExposed(&window));
        QTRY_VERIFY(view->height() > flick->height());
        if (view->property("syntaxHighlightingAvailable").toBool()) {
            const QString code = "// Highlighted code\nint main() {\n    const auto text = \"crisp edges\";\n    return 42;\n}";
            {
                QTRY_COMPARE(syntaxRequests(view).size(), 1);
                QCOMPARE(syntaxRequests(view).first()->source(), code + "\n");
                QTRY_VERIFY(!syntaxColors(view).isEmpty());
            }
        }
        const QString directory = QString(QMARKDOWN_PRESENTATION_DIR) + "/sharpness/"
            + QGuiApplication::platformName() + "/" + qEnvironmentVariable("QT_SCALE_FACTOR", "native");
        QVERIFY(QDir().mkpath(directory));
        for (qreal offset : {0., 80.3, 160.6}) {
            flick->setProperty("contentY", offset);
            QTRY_VERIFY(settled(view));
            const auto image = window.grabWindow(); QVERIFY(!image.isNull());
            QVERIFY(image.save(directory + QString("/scroll-%1.png").arg(offset)));
        }
    }
    void presentationFixtures()
    {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown 1.1\nMarkdownView { width: 420 }", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        QQuickWindow window; window.resize(440, 640); view->setParentItem(window.contentItem());
        view->setX(10); view->setY(10); window.show();
        view->setProperty("markdown", "# Heading `code`\n\n## Second heading\n\nBody with **strong**, *emphasis*, `inline code` and [linked `code`](target).\n\n> A quote with `code`.\n\n- A list item\n\n```\n  literal <tag>\n  long words that wrap onto another line\n```\n\n---");
        auto *style = view->property("style").value<MarkdownStyle *>(); QVERIFY(style);
        const QStringList names = {"legacy", "polished-light", "polished-dark", "minimal-light", "minimal-dark"};
        const QString directory = QString(QMARKDOWN_PRESENTATION_DIR) + "/" + qEnvironmentVariable("QT_SCALE_FACTOR", "1");
        QVERIFY(QDir().mkpath(directory));
        for (int i = 0; i < names.size(); ++i) {
            const auto preset = static_cast<MarkdownStyle::Preset>(i);
            style->setPreset(preset);
            window.setColor(i == 2 || i == 4 ? QColor("#181a1f") : QColor(Qt::white));
            QTRY_VERIFY(view->property("contentHeight").toDouble() > 0);
            QTRY_VERIFY(settled(view));
            const bool polished = i == 1 || i == 2;
            QCOMPARE(style->codeBlock()->cornerRadius(), polished ? 6. : 0.);
            QCOMPARE(style->codeBlock()->borderWidth(), polished ? 1. : 0.);
            QCOMPARE(style->codeBlock()->borderColor(),
                     i > 0 ? QColor(i == 2 || i == 4 ? "#454b54" : "#d0d7de") : QColor(Qt::transparent));
            const auto image = window.grabWindow(); QVERIFY(!image.isNull());
            const qreal scale = qreal(image.width()) / window.width();
            QTRY_COMPARE(named(view, "codeViewport").size(), 1);
            auto viewport = named(view, "codeViewport").first();
            auto point = viewport->mapToScene(QPointF(viewport->width() / 2, viewport->height() + 6));
            {
                auto surface = tiles(view);
                for (const auto &block : surface->snapshot()->blocks)
                    if (block.kind == QMarkdownPrivate::PresentationKind::CodeBlock)
                        point = surface->mapToScene({block.rect.center().x(), block.rect.bottom() - 6});
            }
            if (polished)
                QCOMPARE(image.pixelColor(qRound(point.x() * scale), qRound(point.y() * scale)),
                         QColor(i == 2 ? "#30343b" : "#eff1f3"));
            QCOMPARE(image.pixelColor(0, 0), window.color());
            QVERIFY(image.save(directory + "/" + names[i] + ".png"));
        }
    }
};
void StylingTest::tablePresentationGeometry()
    {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData(R"(
            import QtQuick
            import QMarkdown 1.14
            MarkdownView {
                width: 300
                tablesEnabled: true
                markdown: "| a | b |\n| --- | --- |\n| first | row |\n| second | row |\n| third | row |"
                style: MarkdownStyle {
                    table.borderWidth: 2
                    table.borderColor: "#80800000"
                    table.alternateRowBackground: "red"
                }
            }
        )", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *view = qobject_cast<QQuickItem *>(object.get()); QVERIFY(view);
        QQuickWindow window; view->setParentItem(window.contentItem()); window.show();
        const QStringList fixtures = {
            "| header only |\n| --- |",
            "| one column |\n| --- |\n| long wrapped cell content long wrapped cell content |\n| second body |",
            "| outer |\n| --- |\n| first |\n| second |\n\n> | nested |\n> | --- |\n> | first |\n> | second |"
        };
        {
            auto surface = tiles(view);
            window.resize(400, 300);
            QTRY_VERIFY(settled(view));
            auto table = surface->coordinator()->style()->table();
            const auto frame = window.grabWindow();
            const auto pixel = [&](int x, int y) {
                return frame.pixelColor(QPoint(x, y) * window.effectiveDevicePixelRatio());
            };
            QCOMPARE(pixel(150, 1), pixel(30, 1));
            QCOMPARE(pixel(1, 10), pixel(150, 10));
            QCOMPARE(bands(window, Qt::red, 120).size(), 1);
            const auto height = surface->contentHeight();
            for (auto mode : {MarkdownStyle::TableBorderRows, MarkdownStyle::TableBorderHeaderOnly}) {
                table->setBorderMode(mode);
                QTRY_VERIFY(settled(view));
                QCOMPARE(surface->contentHeight(), height);
            }
            table->setBorderMode(MarkdownStyle::TableBorderGrid);
            view->setWidth(1);
            for (qreal width : {1000., 0., -1., std::numeric_limits<double>::infinity(),
                                std::numeric_limits<double>::quiet_NaN()}) {
                table->setBorderWidth(width);
                QTRY_VERIFY(settled(view));
                QVERIFY(qIsFinite(surface->contentHeight()) && surface->contentHeight() < 2000);
            }
            view->setWidth(180);
            window.resize(400, 600);
            table->setBorderWidth(2);
            table->setBorderColor(Qt::blue);
            for (const auto &source : fixtures) {
                view->setProperty("markdown", source);
                const int tables = source.contains("nested") ? 2 : 1;
                const int rows = source.contains("header only") ? 1 : 3;
                for (auto mode : {MarkdownStyle::TableBorderGrid, MarkdownStyle::TableBorderRows,
                                  MarkdownStyle::TableBorderHeaderOnly, MarkdownStyle::TableBorderNone}) {
                    table->setBorderMode(mode);
                    const int lines = mode == MarkdownStyle::TableBorderGrid ? rows + 1
                        : mode == MarkdownStyle::TableBorderRows ? rows - 1
                        : mode == MarkdownStyle::TableBorderHeaderOnly ? 1 : 0;
                    for (QColor color : {QColor(Qt::transparent), QColor(Qt::red)}) {
                        table->setAlternateRowBackground(color);
                        QTRY_VERIFY(settled(view));
                        QCOMPARE(bands(window, Qt::blue, 160).size(), lines * tables);
                        QCOMPARE(bands(window, Qt::red, 160).size(),
                                 rows > 2 && color == Qt::red ? tables : 0);
                    }
                }
            }
        }
    }

QTEST_MAIN(StylingTest)
#include "tst_styling.moc"
