#include "markdowndocument.h"
#include "markdownstyle.h"
#include "private/documentlayout.h"
#include "private/preparedtextlayout.h"
#include "private/layoutscheduler.h"
#include <QFontMetricsF>
#include <QtTest>
#ifdef QMARKDOWN_STATIC
#include <QtQml/QQmlExtensionPlugin>
Q_IMPORT_QML_PLUGIN(QMarkdownPlugin)
#endif
using namespace QMarkdownPrivate;
using Kind = PresentationKind;

class LayoutTest : public QObject
{
    Q_OBJECT
    MarkdownStyle style;
    static std::shared_ptr<const DocumentSnapshot> read(QString text)
    {
        MarkdownDocument doc;
        doc.setGfmEnabled(true);
        doc.setFootnotesEnabled(true);
        doc.setInlineMathEnabled(true);
        doc.setMathEnabled(true);
        doc.setMarkdown(text);
        if (!QTest::qWaitFor([&] { return !doc.publicationPending(); })) qFatal("parse timeout");
        return doc.snapshot();
    }
    LayoutRequest request(QString text, qreal width = 180)
    {
        LayoutRequest r;
        r.document = read(text);
        r.width = width;
        r.height = 5000;
        r.style = LayoutStyle::capture(style);
        return r;
    }
    static LayoutSnapshot finish(DocumentLayout &layout, LayoutRequest r)
    {
        QSignalSpy spy(&layout, &DocumentLayout::updated);
        layout.request(r);
        if (!QTest::qWaitFor([&] { return !spy.isEmpty() && !layout.snapshot()->pending; }))
            qFatal("layout timeout");
        return *layout.snapshot();
    }
  private slots:
    void offscreenRange()
    {
        DocumentLayout layout;
        auto r = request(QString("plain paragraph\n\n").repeated(1500) +
                         "> - ## Distant\n\n| a | b |\n|---|---|\n| x | cell |\n\n~~~\ncode\n~~~");
        r.height = 80;
        const auto text = r.document->presentation.text;
        r.range = {int(text.indexOf("Distant")), 7};
        bool early = false;
        connect(&layout, &DocumentLayout::updated, this, [&] {
            const auto frame = layout.snapshot();
            if (frame->pending && frame->target.y() > 10000) early = true;
        });
        const auto result = finish(layout, r);
        QVERIFY(early);
        QVERIFY(result.target.x() > 0);
        QVERIFY(result.target.y() > 10000);
        QSignalSpy spy(&layout, &DocumentLayout::updated);
        layout.resolve({0, 5});
        layout.resolve({int(text.indexOf("cell")), 4});
        QTRY_COMPARE(spy.size(), 1);
        const auto cell = layout.snapshot()->target;
        QVERIFY(cell.x() >= r.width / 2 && cell.y() > result.target.y());
        layout.resolve({int(text.indexOf("code")), 4});
        QTRY_VERIFY(layout.snapshot()->target.top() > cell.top());
        layout.resolve({int(text.indexOf(u'\t')), 1});
        QTRY_COMPARE(layout.snapshot()->range.second, 1);
        QVERIFY(!layout.snapshot()->target.isEmpty());
    }
    void index()
    {
        BlockHeightIndex index;
        QVector<qreal> values(133, 4);
        index.reset(values);
        for (int i = 0; i < 300; ++i) {
            int pos = (i * 31) % values.size();
            qreal value = (i * 17 % 47) * .25;
            index.add(pos, value - values[pos]);
            values[pos] = value;
            qreal sum = 0;
            for (int j = 0; j < values.size(); ++j) {
                QCOMPARE(index.prefix(j), sum);
                if (values[j]) QCOMPARE(index.at(sum), j);
                sum += values[j];
            }
            QCOMPARE(index.at(sum), values.size());
        }
    }
    void geometry()
    {
        DocumentLayout layout;
        QVERIFY(finish(layout, request("", 0)).exact());
        auto task = request("- [x] item", 480);
        QFontMetricsF metrics(task.style.body);
        auto row = finish(layout, task);
        const qreal marker = qMax(metrics.height(), qMax(16., qreal(qRound(metrics.height() * .85))));
        QCOMPARE(row.totalHeight, qMax(marker + 2, row.blocks.last().natural.height() +
                                      (marker - metrics.height()) / 2) + 2);
        auto r = request("> - [x] item\n>   - nested\n\n| left | right |\n|---|---:|\n| a | several words wrap "
                         "here |\n\n---\n\n<div>literal</div>");
        auto a = finish(layout, r);
        QVector<BlockGeometry> cells;
        bool nested = false, html = false, rule = false;
        for (auto b : a.blocks) {
            if (b.kind == Kind::TableCell) cells.append(b);
            if (b.kind == Kind::Paragraph && b.rect.x() >= 64) nested = true;
            if (b.kind == Kind::HtmlBlock) html = true;
            if (b.kind == Kind::ThematicBreak) rule = true;
        }
        QVERIFY(nested && html && rule);
        QCOMPARE(cells.size(), 4);
        QCOMPARE(cells[2].rect.width(), 90.);
        QCOMPARE(cells[2].rect.height(), cells[3].rect.height());
        QVERIFY(cells[3].lines.size() > 1);
        QVERIFY(cells[3].rect.height() > cells[1].rect.height());
        r.width = 0;
        QVERIFY(finish(layout, r).suspended);
        r.width = 1;
        QVERIFY(finish(layout, r).totalHeight > a.totalHeight);
    }
    void objects()
    {
        DocumentLayout layout;
        auto r = request("> ![alt](image)\n\n```cpp\nlong long long long long long line\nb\nc\n```", 110);
        r.style.numbers = true;
        r.style.wrap = false;
        r.style.limit = true;
        r.style.minimumLines = r.style.maximumLines = 1;
        auto a = finish(layout, r);
        auto code = a.blocks.last();
        QVERIFY(code.gutter > 16);
        QVERIFY(code.natural.height() > code.rect.height());
        QVERIFY(code.natural.width() > 110);
        r.images.insert(0, {40, 70});
        r.objects.insert(code.identity, {50, 75});
        r.actions.insert(code.identity, {50, 20});
        auto b = finish(layout, r);
        QCOMPARE(b.blocks.first().rect.height(), 70.);
        QCOMPARE(b.blocks.last().rect.height(), 95.);
        r.images[0] = {40, 100};
        auto c = finish(layout, r);
        QCOMPARE(c.totalHeight, b.totalHeight + 30);
        QCOMPARE(c.blocks.last().rect.top(), b.blocks.last().rect.top() + 30);
    }
    void mathAndNotes()
    {
        auto r = request("Equation $x^2$ here[^a]\n\n$$\ny\n$$\n\n[^a]: Note");
        DocumentLayout layout;
        auto a = finish(layout, r);
        const auto &blocks = r.document->presentation.blocks;
        QVERIFY(!blocks.first().formulas.isEmpty());
        QVERIFY(blocks[1].displayMath);
        QVERIFY(!blocks.first().references.isEmpty());
        QCOMPARE(a.blocks.last().kind, Kind::Backlinks);
        QCOMPARE(a.blocks.last().length, 0);
        QVERIFY(a.blocks.last().rect.height() > 0);
        r.formulas.insert(blocks.first().formulas.first().start, {45, 65});
        r.objects.insert(blocks[1].identity, {40, 81});
        auto b = finish(layout, r);
        QVERIFY(b.blocks.first().rect.height() >= 65);
        QCOMPARE(b.blocks[1].rect.height(), 81.);
        QVERIFY(b.totalHeight > a.totalHeight);
    }
    void projection()
    {
        auto r = request("# Title\n\noffice **strong** *é* שלום 😀 [link](url) `code`", 125);
        DocumentLayout layout;
        auto a = finish(layout, r);
        auto g = a.blocks.last();
        const auto &b = r.document->presentation.blocks.last();
        QCOMPARE(g.start, b.selectionOffset);
        QCOMPARE(g.links.size(), 1);
        QVERIFY(g.lines.size() > 1);
        bool reversed = false;
        for (auto c : g.cells) {
            QVERIFY(c.start >= g.start && c.end <= g.start + g.length);
            QVERIFY(!r.document->presentation.text.at(c.start).isLowSurrogate());
            reversed |= c.reversed;
        }
        QVERIFY(reversed);
        QMarkdownPrivate::PreparedTextLayout reference;
        reference.m_layoutFont = reference.layoutFont(r.style.body);
        reference.m_codeFont = r.style.inlineCode;
        reference.m_text = b.text;
        reference.m_layoutWidth = r.width;
        QVariantList ranges, codes, links;
        for (auto span : b.ranges)
            ranges.append(QVariantMap{{"start", span.start}, {"length", span.length}, {"flags", span.flags}});
        for (auto span : b.codes)
            codes.append(QVariantMap{{"start", span.start}, {"length", span.length}});
        for (auto span : b.links)
            links.append(QVariantMap{{"start", span.start}, {"length", span.length}});
        reference.m_ranges = ranges;
        reference.m_codes = codes;
        reference.m_links = links;
        reference.prepare();
        QCOMPARE(g.rect.height(), reference.m_logicalHeight);
        QCOMPARE(g.natural.width(), reference.m_logicalWidth);
        r.style.separators[0] = 8;
        QCOMPARE(finish(layout, r).totalHeight, a.totalHeight + 8);
        r.zoom = 1.5;
        QVERIFY(finish(layout, r).totalHeight > a.totalHeight + 8);
    }
    void progressive()
    {
        DocumentLayout layout;
        auto r = request(QString("- long `formatted` words that wrap here\n").repeated(1500), 130);
        r.top = 21000;
        r.height = 200;
        QVector<LayoutSnapshot> frames;
        connect(&layout, &DocumentLayout::updated, this, [&] { frames.append(*layout.snapshot()); });
        auto result = finish(layout, r);
        QVERIFY(frames.size() > 3);
        QVERIFY(!frames.first().viewportExact);
        QVERIFY(std::any_of(frames.begin(), frames.end(), [](auto &f) { return f.pending && f.viewportExact; }));
        const auto first = frames.first().blocks[1];
        QVERIFY(first.start > 0);
        qreal sum = 0;
        for (auto &frame : frames) {
            sum += frame.correction;
            QCOMPARE(frame.blocks[1].identity, first.identity);
            QCOMPARE(frame.blocks[1].rect.top() - frame.top, first.rect.top() - r.top);
        }
        QCOMPARE(result.top, r.top + sum);
        QVERIFY(sum != 0);
        r.top = result.top + 100;
        QCOMPARE(finish(layout, r).preparations, 0);
        DocumentLayout shared;
        QCOMPARE(finish(shared, r).preparations, 0);
    }
    void invalidation()
    {
        MarkdownDocument doc;
        doc.setMarkdown("unchanged\n\n[a][id]");
        QTRY_VERIFY(!doc.publicationPending());
        auto r = request("");
        r.document = doc.snapshot();
        DocumentLayout layout;
        auto before = finish(layout, r);
        QVERIFY(before.blocks.last().links.isEmpty());
        doc.appendMarkdown("\n\n[id]: /url");
        QTRY_VERIFY(!doc.publicationPending());
        r.document = doc.snapshot();
        auto after = finish(layout, r);
        QCOMPARE(after.blocks.last().links.size(), 1);
        QCOMPARE(after.blocks.first().identity, before.blocks.first().identity);
        QCOMPARE(after.preparations, 1);
        auto replacement = request("replacement");
        for (int i = 0; i < 100; ++i) {
            r.width = i + 1;
            layout.request(r);
        }
        replacement.generation = 101;
        QSignalSpy spy(&layout, &DocumentLayout::updated);
        QCOMPARE(finish(layout, replacement).generation, 101u);
        QCOMPARE(spy.size(), 2);
    }
    void eviction()
    {
        QString source;
        const auto unit = QString("word ").repeated(120);
        for (int i = 0; i < 550; ++i)
            source += unit + QString::number(i) + "\n\n";
        auto r = request(source, 480);
        r.height = 200;
        DocumentLayout layout;
        auto first = finish(layout, r);
        QVERIFY(first.evictions > 0);
        auto resident = finish(layout, r);
        QCOMPARE(resident.preparations, 0);
        r.top = first.totalHeight * .1;
        auto cold = finish(layout, r);
        QCOMPARE(cold.totalHeight, first.totalHeight);
        QVERIFY(cold.preparations > 0);
    }
    void manyDocuments()
    {
        std::vector<std::unique_ptr<DocumentLayout>> views;
        std::vector<std::unique_ptr<MarkdownDocument>> docs;
        int complete = 0;
        for (int i = 0; i < 200; ++i) {
            auto doc = docs.emplace_back(std::make_unique<MarkdownDocument>()).get();
            auto view = views.emplace_back(std::make_unique<DocumentLayout>()).get();
            connect(doc, &MarkdownDocument::publicationChanged, view, [=] {
                if (doc->publicationPending()) return;
                LayoutRequest r;
                r.document = doc->snapshot();
                r.width = 100;
                view->request(r);
            });
            connect(view, &DocumentLayout::updated, view, [&, view] {
                if (view->snapshot()->exact()) ++complete;
            });
            doc->setMarkdown(QString::number(i));
        }
        QTRY_COMPARE_WITH_TIMEOUT(complete, 200, 15000);
        auto r = request(QString("sample\n\n").repeated(2000));
        for (auto &view : views)
            view->request(r);
        views.clear();
        DocumentLayout last;
        QVERIFY(finish(last, r).exact());
        QCOMPARE(LayoutScheduler::workers, 2);
    }
};
QTEST_MAIN(LayoutTest)
#include "tst_layout.moc"
