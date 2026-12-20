#include "private/documentlayout.h"
#include "markdowndocument.h"
#include "markdownstyle.h"
#include <QtTest>
#ifdef QMARKDOWN_STATIC
#include <QtQml/QQmlExtensionPlugin>
Q_IMPORT_QML_PLUGIN(QMarkdownPlugin)
#endif
using namespace QMarkdownPrivate;
class RasterTest : public QObject
{
    Q_OBJECT
  private slots:
    void backgroundInputs()
    {
        MarkdownStyle style;
        auto key = [&] { return TilePaint::capture(style).key(false); };
        auto previous = key();
        style.codeBlock()->setCornerRadius(13);
        QVERIFY(previous != key());
        previous = key();
        style.inlineCode()->setCornerRadius(7);
        QVERIFY(previous != key());
    }
    void roundedBackgrounds()
    {
        MarkdownDocument doc;
        doc.setMarkdown("text `inline` end\n\n~~~\ncode\n~~~");
        QTRY_VERIFY(!doc.publicationPending());
        MarkdownStyle style;
        style.inlineCode()->setBackgroundColor(Qt::red);
        style.codeBlock()->setBackgroundColor(Qt::blue);
        style.codeBlock()->setBorderWidth(0);
        style.inlineCode()->setCornerRadius(0);
        style.codeBlock()->setCornerRadius(0);
        DocumentLayout layout;
        LayoutRequest request;
        request.document = doc.snapshot();
        request.style = LayoutStyle::capture(style);
        request.width = request.visibleWidth = 320;
        request.scale = 1.5;
        auto render = [&] {
            ++request.generation;
            request.paint = TilePaint::capture(style);
            layout.request(request);
            QTRY_VERIFY(layout.snapshot() && layout.snapshot()->generation == request.generation &&
                        layout.snapshot()->exact() && layout.snapshot()->tilesExact);
        };
        auto coverage = [&](QColor color) {
            int count = 0;
            for (const auto &tile : layout.snapshot()->tiles) {
                if (tile.foreground) continue;
                const auto &image = *tile.image;
                for (int y = 0; y < image.height(); ++y)
                    for (int x = 0; x < image.width(); ++x)
                        if (image.pixelColor(x, y) == color) ++count;
            }
            return count;
        };
        render();
        const auto inlineArea = coverage(Qt::red);
        const auto blockArea = coverage(Qt::blue);
        style.inlineCode()->setCornerRadius(6);
        render();
        QVERIFY(coverage(Qt::red) > 0 && coverage(Qt::red) < inlineArea);
        QCOMPARE(coverage(Qt::blue), blockArea);
        style.codeBlock()->setCornerRadius(8);
        render();
        QVERIFY(coverage(Qt::blue) > 0 && coverage(Qt::blue) < blockArea);
        QCOMPARE(layout.snapshot()->preparations, 0);
    }
    void tableModes()
    {
        MarkdownStyle style;
        QSet<QByteArray> keys;
        for (auto mode : {MarkdownStyle::TableBorderGrid, MarkdownStyle::TableBorderRows,
                          MarkdownStyle::TableBorderHeaderOnly, MarkdownStyle::TableBorderNone}) {
            style.table()->setBorderMode(mode);
            keys.insert(TilePaint::capture(style).key(false));
        }
        QCOMPARE(keys.size(), 4);
    }
    void superseded()
    {
        MarkdownStyle style;
        MarkdownDocument doc;
        doc.setMarkdown(QString("One paragraph\n\n").repeated(2000));
        QTRY_VERIFY(!doc.publicationPending());
        LayoutRequest r;
        r.document = doc.snapshot();
        r.width = r.visibleWidth = 480;
        r.height = 640;
        r.scale = 1.25;
        r.style = LayoutStyle::capture(style);
        r.paint = TilePaint::capture(style);
        DocumentLayout layout;
        int obsolete = 0;
        connect(&layout, &DocumentLayout::updated, this, [&] {
            auto frame = layout.snapshot();
            if (frame->generation != r.generation) ++obsolete;
            for (auto &tile : frame->tiles)
                if (tile.generation != r.generation) ++obsolete;
        });
        for (int i = 0; i < 100; ++i) {
            r.generation = i + 1;
            r.top = 101.25 * i;
            r.width = 480 + i;
            layout.request(r);
        }
        QTRY_VERIFY(layout.snapshot() && layout.snapshot()->exact() && layout.snapshot()->tilesExact);
        QCOMPARE(obsolete, 0);
        QVERIFY(!layout.snapshot()->tiles.isEmpty());
    }
    void stitching()
    {
        MarkdownStyle style;
        MarkdownDocument doc;
        doc.setGfmEnabled(true);
        doc.setFootnotesEnabled(true);
        doc.setInlineMathEnabled(true);
        doc.setMarkdown(
            "![image](image)\n\nMath $x$ end\n\n" +
            QString("# Title\n\n---\n\n> - [x] **Bold** [link](url) ~~strike~~ " +
                    QString("text `padded` ").repeated(12) +
                    "[^1]\n\n| a | b |\n|---|---|\n| stuff | code |\n\n~~~\ncode\n~~~\n\n<div>html</div>\n\n")
                .repeated(6) +
            "[^1]: Note");
        QTRY_VERIFY(!doc.publicationPending());
        LayoutRequest r;
        r.document = doc.snapshot();
        r.width = r.visibleWidth = 690;
        r.height = 10000;
        r.style = LayoutStyle::capture(style);
        r.paint = TilePaint::capture(style);
        QImage image(690, 480, QImage::Format_ARGB32_Premultiplied);
        image.fill(Qt::green);
        r.images[0] = image.size();
        r.pictures[0] = image;
        const auto &math = r.document->presentation.blocks.at(1);
        QVERIFY(!math.formulas.isEmpty());
        int offset = math.selectionOffset + math.formulas.first().start;
        auto recording = std::make_shared<MathRecording>();
        QPainter pen(&recording->picture);
        pen.fillRect(0, 0, 500, 60, Qt::magenta);
        pen.end();
        r.formulas[offset] = {500, 60};
        r.recordings[offset] = recording;
        DocumentLayout layout;
        for (double scale : {1., 1.25, 1.5, 2.}) {
            r.scale = scale;
            auto render = [&](bool reference) {
                r.referenceImage = reference;
                ++r.generation;
                layout.request(r);
                if (!QTest::qWaitFor([&] {
                        auto f = layout.snapshot();
                        return f && f->generation == r.generation && f->exact() && f->tilesExact;
                    }))
                    qFatal("render timeout");
                auto f = layout.snapshot();
                QImage image(qCeil(r.width * scale), qCeil(f->totalHeight * scale),
                             QImage::Format_ARGB32_Premultiplied);
                image.fill(Qt::transparent);
                QPainter painter(&image);
                for (auto &t : f->tiles)
                    painter.drawImage(t.pixels.topLeft(), *t.image, QRect(QPoint(2, 2), t.pixels.size()));
                painter.end();
                return image;
            };
            auto actual = render(false);
            QVERIFY(layout.snapshot()->tiles.size() > 4);
            auto expected = render(true);
            if (actual != expected) {
                int count = 0;
                QRect bounds;
                for (int y = 0; y < actual.height(); ++y)
                    for (int x = 0; x < actual.width(); ++x)
                        if (actual.pixel(x, y) != expected.pixel(x, y)) {
                            if (++count < 5)
                                qDebug() << x << y << actual.pixelColor(x, y) << expected.pixelColor(x, y);
                            bounds |= QRect(x, y, 1, 1);
                        }
                qDebug() << scale << count << bounds;
            }
            QCOMPARE(actual, expected);
            QCOMPARE(actual.pixelColor(50, 50), QColor(Qt::green));
            QCOMPARE(actual.pixelColor(qRound(250 * scale), qRound(520 * scale)), QColor(Qt::magenta));
        }
    }
};
QTEST_MAIN(RasterTest)
#include "tst_raster.moc"
