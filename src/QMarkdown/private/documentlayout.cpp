#include "documentlayout.h"
#include "../markdowndocument.h"
#include "../markdownstyle.h"
#include "layoutscheduler.h"
#include "preparedtextlayout.h"
#include <QDataStream>
#include <QFontMetricsF>
#include <QPromise>
#include <QMutex>
#include <QElapsedTimer>
#include <algorithm>
#include <cmath>
#include <list>
#include <deque>

namespace QMarkdownPrivate
{
void BlockHeightIndex::reset(const QVector<qreal> &values)
{
    tree.fill(0, values.size() + 1);
    for (int i = 1; i < tree.size(); ++i) {
        tree[i] += values[i - 1];
        const int parent = i + (i & -i);
        if (parent < tree.size()) tree[parent] += tree[i];
    }
}
void BlockHeightIndex::add(int index, qreal delta)
{
    for (int i = index + 1; i < tree.size(); i += i & -i)
        tree[i] += delta;
}
qreal BlockHeightIndex::prefix(int count) const
{
    qreal sum = 0;
    for (int i = count; i > 0; i -= i & -i)
        sum += tree[i];
    return sum;
}
int BlockHeightIndex::at(qreal y) const
{
    int result = 0, step = 1;
    while (step < tree.size())
        step *= 2;
    for (; step; step /= 2) {
        const int next = result + step;
        if (next < tree.size() && tree[next] <= y) {
            y -= tree[next];
            result = next;
        }
    }
    return result;
}

LayoutStyle LayoutStyle::capture(const MarkdownStyle &s)
{
    LayoutStyle result;
    auto metric = [](qreal value, qreal fallback = 0.) {
        return qIsFinite(value) ? qMax(0., value) : fallback;
    };
    result.underline = s.linkUnderline();
    result.body = s.bodyFont();
    result.code = s.codeBlockFont();
    result.inlineCode = s.inlineCodeFont();
    const auto *h = s.headings();
    int i = 0;
    for (auto heading : {h->h1(), h->h2(), h->h3(), h->h4(), h->h5(), h->h6()}) {
        result.headings[i] = heading->font();
        if (heading->separatorVisible())
            result.separators[i] =
                metric(heading->separatorThickness()) + metric(heading->separatorSpacing());
        ++i;
    }
    result.spacing = metric(s.blockSpacing(), 8.);
    result.listIndent = metric(s.listIndent(), 24.);
    result.quoteIndent = metric(s.quoteIndent(), 16.);
    result.quoteRule = metric(s.quoteRuleThickness(), 2.);
    result.rule = metric(s.thematicBreakThickness(), 1.);
    result.inlineX = metric(s.inlineCode()->horizontalPadding());
    result.inlineY = metric(s.inlineCode()->verticalPadding());
    result.codeX = metric(s.codeBlock()->horizontalPadding());
    result.codeY = metric(s.codeBlock()->verticalPadding());
    result.cellX = metric(s.table()->horizontalPadding());
    result.cellY = metric(s.table()->verticalPadding());
    if (s.table()->borderMode() != MarkdownStyle::TableBorderNone)
        result.edge = metric(s.table()->borderWidth());
    return result;
}

namespace
{
using Kind = PresentationKind;
QFont scaled(QFont font, qreal zoom)
{
    if (zoom != 1) {
        // Preserve a host's explicit raster-coordinate font (including benchmark fixtures).
        if (font.pixelSize() > 0)
            font.setPixelSize(qMax(1, qRound(font.pixelSize() * zoom)));
        else if (font.pointSizeF() > 0)
            font.setPointSizeF(font.pointSizeF() * zoom);
    }
    return PreparedTextLayout::layoutFont(font);
}

QByteArray styleKey(const LayoutRequest &r)
{
    const auto &s = r.style;
    QByteArray key;
    QDataStream out(&key, QIODevice::WriteOnly);
    out << r.document->documentId << r.width << r.zoom << s.logicalDpi << s.body << s.code << s.inlineCode
        << s.inlineCode.resolveMask() << s.spacing << s.listIndent << s.quoteIndent << s.quoteRule << s.rule
        << s.inlineX << s.inlineY << s.codeX << s.codeY << s.cellX << s.cellY << s.edge << s.replaceBullet
        << s.underline << s.wrap << s.numbers << s.limit << s.minimumLines << s.maximumLines << s.codeViewport
        << s.ratio;
    for (int i = 0; i < 6; ++i)
        out << s.headings[i] << s.separators[i];
    return key;
}

struct Prepared {
    PreparedTextLayout text;
    QSizeF natural;
    qreal height = 0;
    qsizetype cost() const
    {
        // Conservative reservation for Qt's private shaping buffers, glyphs and string indexes.
        return sizeof(Prepared) + 2048 + text.m_text.size() * 192 +
               text.m_cursorCells.size() * sizeof(PreparedTextLayout::CursorCell) +
               text.m_paintedRuns.size() * 512 + text.m_cursorLines.size() * 256 +
               (text.m_ranges.size() + text.m_codes.size() + text.m_references.size() + text.m_links.size()) *
                   1024;
    }
};
class PreparedLayoutCache
{
    struct Entry {
        QByteArray key;
        Prepared value;
        qsizetype cost = 0;
        QVector<std::weak_ptr<int>> pins;
        bool visible()
        {
            pins.removeIf([](auto &pin) { return pin.expired(); });
            return !pins.isEmpty();
        }
    };
    std::list<Entry> lru;
    QHash<QByteArray, std::list<Entry>::iterator> entries;
    qsizetype bytes = 0;

  public:
    static constexpr qsizetype budget = 128 * 1024 * 1024 / LayoutScheduler::workers;
    int trim()
    {
        int count = 0;
        auto it = lru.end();
        while (bytes > budget && it != lru.begin()) {
            --it;
            if (it->visible()) continue;
            bytes -= it->cost;
            entries.remove(it->key);
            it = lru.erase(it);
            ++count;
        }
        return count;
    }
    template <typename F>
    const Prepared &get(const QByteArray &key, const std::shared_ptr<int> &pin, LayoutSnapshot &stats,
                        F prepare)
    {
        auto found = entries.constFind(key);
        if (found == entries.cend()) {
            auto &e = lru.emplace_front();
            e.key = key;
            prepare(e.value);
            e.cost = e.value.cost() + key.size() + 256;
            bytes += e.cost;
            entries.insert(key, lru.begin());
            ++stats.preparations;
        } else {
            lru.splice(lru.begin(), lru, *found);
            ++stats.hits;
        }
        auto &e = lru.front();
        if (pin) {
            e.visible();
            if (std::none_of(e.pins.begin(), e.pins.end(), [&](auto &p) { return p.lock() == pin; }))
                e.pins.append(pin);
        }
        return e.value;
    }
};
thread_local PreparedLayoutCache cache;

// A texture may retain a QImage copy. Only visible CPU snapshots should pin
// its cache entry, independently of the scene graph's texture lifetime.
struct RasterStore {
    QMutex mutex;
    RasterTileCache images;
    qsizetype trim()
    {
        QMutexLocker lock(&mutex);
        images.trim();
        return images.bytes;
    }
};
RasterStore &rasters()
{
    static RasterStore store;
    return store;
}

struct Node {
    const PresentationBlock *block = nullptr;
    Node *parent = nullptr;
    int index = 0, pending = 0;
    QVector<Node *> children;
    BlockHeightIndex heights;
    qreal x = 0, width = 0, height = 0, gap = 0, minimum = 0, before = 0, after = 0, inset = 0, gutter = 0;
    QSizeF natural, indicator;
    QByteArray key;
    QFont font;
    bool row() const { return block && block->kind == Kind::TableRow; }
    qreal y() const
    {
        if (!parent) return 0;
        return parent->y() + parent->before + (parent->row() ? 0 : parent->heights.prefix(index));
    }
    qreal combined() const
    {
        qreal body = 0;
        if (row()) {
            for (auto child : children)
                body = qMax(body, child->height);
        } else if (!children.isEmpty())
            body = heights.prefix(children.size()) - gap;
        return qMax(minimum, body + before) + after;
    }
    void measured(qreal value)
    {
        --pending;
        qreal delta = value - height;
        height = value;
        for (Node *p = this; p->parent; p = p->parent) {
            auto parent = p->parent;
            --parent->pending;
            if (!delta) continue;
            parent->heights.add(p->index, delta);
            const qreal next = parent->combined();
            delta = next - parent->height;
            parent->height = next;
        }
    }
    template <typename F> void visit(qreal start, qreal end, qreal top, F &f)
    {
        if (block) f(*this, top);
        if (children.isEmpty()) return;
        const qreal origin = top + before;
        int i = row() ? 0 : heights.at(start - origin);
        qreal pos = origin + (row() ? 0 : heights.prefix(i));
        for (; i < children.size() && pos < end; ++i) {
            auto child = children[i];
            if (row() || pos + child->height > start) child->visit(start, end, pos, f);
            if (!row()) pos += child->height + gap;
        }
    }
};
} // namespace

struct DocumentLayout::State {
    std::atomic<quint64> wanted{0};
    quint64 current = 0;
    LayoutRequest input;
    QByteArray style;
    std::shared_ptr<int> pin;
    std::deque<Node> nodes;
    std::deque<PresentationBlock> slices;
    QHash<int, QVector<Node *>> linkNodes;
    QVector<Node *> leaves, projected;
    QHash<quint64, Node *> byId;
    int cursor = 0;
    LayoutSnapshot stats;

    QByteArray contentKey(const Node &n) const
    {
        const auto &b = *n.block;
        QByteArray key;
        QDataStream out(&key, QIODevice::WriteOnly);
        out << int(b.kind) << b.text << b.infoString << b.level << b.tableAlignment << b.displayMath
            << n.width << n.inset << n.gutter << n.before << n.after << n.minimum << n.font
            << input.objects.value(b.identity) << input.actions.value(b.identity);
        out << b.ranges.size();
        for (auto r : b.ranges)
            out << r.start << r.length << r.flags;
        out << b.links.size();
        for (const auto &l : b.links)
            out << l.start << l.length << l.destination;
        out << b.references.size();
        for (auto r : b.references)
            out << r.start << r.length << r.number;
        out << b.codes.size();
        for (auto c : b.codes)
            out << c.start << c.length;
        for (auto f : b.formulas) {
            out << f.start << f.length << input.formulas.value(b.selectionOffset + f.start);
            if (auto rec = input.recordings.value(b.selectionOffset + f.start)) out << rec->picture;
        }
        return key;
    }

    void build(Node &n, const QVector<PresentationBlock> &blocks, const QHash<quint64, Node *> &previous)
    {
        const auto &s = input.style;
        const qreal z = input.zoom;
        const QFontMetricsF metrics(n.font);
        const bool list = n.block && n.block->kind == Kind::List;
        const qreal taskSize = list ? qMax(16., qreal(qRound(QFontMetricsF(s.body).height() * .85))) : 0;
        if (list) {
            qreal marker = 0;
            for (int i = 0; i < blocks.size(); ++i) {
                const QString label = n.block->ordered
                                          ? QString::number(qint64(n.block->start) + i) + n.block->delimiter
                                          : QStringLiteral("•");
                marker = qMax(marker, metrics.horizontalAdvance(label));
                if (s.replaceBullet && !n.block->ordered && blocks[i].taskState != TaskState::Ordinary)
                    marker = qMax(marker, input.indicators.value(blocks[i].identity,
                                                                 QSizeF(taskSize, taskSize)).width() * z);
            }
            n.gutter = qMin(qMax(0., n.width - z), qMax(s.listIndent * z, marker + 8 * z));
        }
        QVector<qreal> heights;
        n.children.reserve(blocks.size());
        for (const auto &b : blocks) {
            if (wanted != current) return;
            // A collapsed rule contributes no inter-block spacing.
            if (b.kind == Kind::ThematicBreak && !s.rule) continue;
            auto &child = nodes.emplace_back();
            child.block = &b;
            child.index = n.children.size();
            child.parent = &n;
            child.font = n.font;
            child.x = n.x + n.inset;
            child.width = qMax(1., n.width - 2 * n.inset);
            if (n.block && (n.block->kind == Kind::ListItem || n.block->kind == Kind::Quote))
                child.width = qMax(1., n.width - n.inset);
            child.gap = s.spacing * z;
            // ListBlock reserves indicator clearance both inside the first TextBlock
            // and below the complete row. Wrapped text can absorb the first allowance.
            if (n.block && n.block->kind == Kind::ListItem && !child.index &&
                (b.kind == Kind::Paragraph || b.kind == Kind::Heading))
                child.minimum = n.minimum - n.before + n.after;
            if (n.row()) {
                child.width = n.width / blocks.size();
                child.x = n.x + child.index * child.width;
                if (!n.index) child.font.setBold(true);
            }
            if (b.identity) byId.insert(b.identity, &child);
            n.children.append(&child);
            configure(child, previous, metrics, taskSize);
            if (child.children.isEmpty() && (b.selectionLength || b.kind == Kind::Heading))
                projected.append(&child);
            if (child.children.isEmpty()) {
                for (const auto &link : b.kind == Kind::Backlinks ? b.logicalLinks : b.links)
                    linkNodes[link.logicalId].append(&child);
                if (b.imageLinkId >= 0) linkNodes[b.imageLinkId].append(&child);
            }
            n.pending += child.pending;
            heights.append(child.height + n.gap);
        }
        n.heights.reset(heights);
        n.height = n.combined();
    }

    void configure(Node &n, const QHash<quint64, Node *> &previous, const QFontMetricsF &metrics,
                   qreal taskSize)
    {
        const auto &b = *n.block;
        const auto &s = input.style;
        const qreal z = input.zoom;
        if (b.level >= 1 && b.level <= 6 && b.kind == Kind::Heading) {
            n.font = scaled(s.headings[b.level - 1], z);
            n.after = s.separators[b.level - 1] * z;
        }
        switch (b.kind) {
        case Kind::List:
            if (b.tight) n.gap = 0;
            break;
        case Kind::ListItem: {
            const bool task = b.taskState != TaskState::Ordinary;
            n.gap = n.parent->gap;
            n.inset = n.parent->gutter;
            if (task) {
                n.indicator = input.indicators.value(b.identity, QSizeF(taskSize, taskSize)) * z;
                if (!s.replaceBullet || n.parent->block->ordered) n.inset += n.indicator.width() + 8 * z;
            }
            n.inset = qMin(qMax(0., n.width - z), n.inset);
            n.minimum = qMax(metrics.height(), task ? n.indicator.height() : 0.);
            n.before = (n.minimum - metrics.height()) / 2;
            if (task) n.after = 2 * z;
            break;
        }
        case Kind::Quote:
            n.inset = qMin(qMax(0., n.width - 1), qMax(s.quoteRule + 8, s.quoteIndent) * z);
            n.minimum = metrics.height();
            break;
        case Kind::Table:
        case Kind::TableRow:
            n.gap = 0;
            break;
        case Kind::TableCell: {
            const qreal edge = qMin(s.edge * z, n.width / 2);
            n.inset = edge + qMin(s.cellX * z, qMax(0., (n.width - 1) / 2 - edge));
            n.before = n.after = s.cellY * z + edge;
            n.minimum = n.before + QFontMetricsF(n.font).height();
            break;
        }
        case Kind::ThematicBreak:
            n.height = s.rule * z;
            return;
        case Kind::Backlinks: {
            qreal x = 0;
            for (const auto &link : b.logicalLinks) {
                qreal w =
                    metrics.horizontalAdvance(QStringLiteral("↩") + QString::number(link.noteOccurrence));
                if (x && x + w > n.width) {
                    n.height += 8 * z;
                    x = 0;
                }
                if (!x) n.height += std::ceil(metrics.height());
                x += w + 8 * z;
            }
            return;
        }
        case Kind::Image: {
            auto size = input.images.value(b.selectionOffset, b.image.size());
            n.natural = size * z;
            n.height = n.natural.height() * qMin(1., n.width / qMax(1., n.natural.width()));
            return;
        }
        case Kind::CodeBlock: {
            n.font = scaled(s.code, z);
            if (!b.displayMath) {
                n.inset = qMin(s.codeX * z, qMax(0., (n.width - 1) / 2));
                n.before = n.after = s.codeY * z;
                n.before += qMax(0., input.actions.value(b.identity).height()) * z;
            }
            if (input.renderers.contains(b.identity)) {
                n.natural = QSizeF(qMax(1., n.width - 2 * n.inset), input.renderers.value(b.identity) * z);
                n.height = n.before + n.natural.height() + n.after;
                return;
            }
            if (input.objects.contains(b.identity)) {
                n.natural = input.objects.value(b.identity) * z;
                n.height = n.before + n.natural.height() + n.after;
                if (n.natural.width() > qMax(1., n.width - 2 * n.inset)) n.height += 10 * z;
                return;
            }
            if (s.numbers && !b.displayMath)
            {
                const QFontMetricsF code(n.font);
                const int count = b.text.count(u'\n') + 1 - b.text.endsWith(u'\n');
                for (int i = 1; i <= qMax(1, count); ++i)
                    n.gutter = qMax(n.gutter, std::ceil(code.horizontalAdvance(QString::number(i))) + 16 * z);
            }
            break;
        }
        default:
            break;
        }
        if (!b.children.isEmpty() || b.kind == Kind::ListItem || b.kind == Kind::Quote) {
            build(n, b.children, previous);
            return;
        }
        if (!b.images.isEmpty() && !input.images.isEmpty()) {
            QVector<PresentationBlock> parts;
            int start = 0;
            auto slice = [&](int end) {
                if (end <= start) return;
                auto part = textSlice(b, start, end);
                part.kind = Kind::Paragraph;
                parts.append(part);
            };
            for (const auto &image : b.images) {
                if (!input.images.contains(b.selectionOffset + image.start)) continue;
                slice(image.start);
                PresentationBlock part{Kind::Image};
                part.selectionOffset = b.selectionOffset + image.start;
                part.selectionLength = image.length;
                if (image.linked) part.imageLinkId = image.logicalId;
                parts.append(part);
                start = image.start + image.length;
            }
            if (!parts.isEmpty()) {
                slice(b.text.size());
                auto &container = slices.emplace_back();
                container.children = std::move(parts);
                // Image rows inherit the surrounding sequence spacing, including tight lists.
                n.gap = n.parent->gap;
                build(n, container.children, previous);
                return;
            }
        }
        n.key = contentKey(n);
        if (auto old = previous.value(b.identity); old && !old->pending && old->key == n.key) {
            n.height = old->height;
            n.natural = old->natural;
            return;
        }
        const QFontMetricsF font(n.font);
        const qreal available = qMax(1., n.width - 2 * n.inset - n.gutter);
        const auto lines = qMax(1., std::ceil(b.text.size() * font.averageCharWidth() / available));
        n.height = n.before + n.after + lines * std::ceil(font.height());
        n.pending = 1;
        leaves.append(&n);
    }

    void prepare(const Node &n, Prepared &p) const
    {
        const auto &b = *n.block;
        const auto &s = input.style;
        const qreal z = input.zoom;
        const bool code = b.kind == Kind::CodeBlock;
        auto &t = p.text;
        t.m_linkUnderline = s.underline;
        t.m_deferReferenceColor = true;

        t.m_text = b.text;
        if ((code || b.kind == Kind::HtmlBlock) && t.m_text.endsWith(u'\n')) t.m_text.chop(1);
        t.m_layoutWidth = qMax(1., n.width - 2 * n.inset - n.gutter);
        t.m_layoutFont = n.font;
        // Rounding an inherited point size marks it explicit and breaks heading inheritance.
        t.m_codeFont = s.inlineCode.resolveMask() & QFont::SizeResolved
            ? scaled(s.inlineCode, z) : s.inlineCode;
        t.m_wrapEnabled = !code || s.wrap;
        t.m_alignment = b.tableAlignment == 2   ? Qt::AlignHCenter
                        : b.tableAlignment == 3 ? Qt::AlignRight
                                                : Qt::AlignLeft;
        t.m_codeHorizontalPadding = s.inlineX * z;
        t.m_codeVerticalPadding = s.inlineY * z;
        for (auto r : b.ranges)
            t.m_ranges.append(QVariantMap{{"start", r.start}, {"length", r.length}, {"flags", r.flags}});
        for (auto r : b.codes)
            t.m_codes.append(QVariantMap{{"start", r.start}, {"length", r.length}});
        for (auto r : b.references)
            t.m_references.append(
                QVariantMap{{"start", r.start}, {"length", r.length}, {"number", r.number}});
        for (const auto &l : b.links)
            t.m_links.append(
                QVariantMap{{"start", l.start}, {"length", l.length}, {"destination", l.destination}});
        for (auto f : b.formulas) {
            auto size = input.formulas.value(b.selectionOffset + f.start);
            if (size.isEmpty()) continue;
            auto recording = std::make_shared<MathRecording>();
            auto supplied = input.recordings.value(b.selectionOffset + f.start);
            if (supplied)
            {
                QPainter painter(&recording->picture);
                painter.scale(z, z);
                painter.drawPicture(QPointF(), supplied->picture);
            }
            recording->size = size * z;
            const bool measured = supplied && supplied->ascent + supplied->descent > 0;
            recording->ascent = measured ? supplied->ascent * z : size.height() * z * .8;
            recording->descent = measured ? supplied->descent * z : size.height() * z * .2;
            t.m_mathRequests.append({f.start, f.length, {}, recording});
        }
        t.prepare();
        auto natural = [&] {
            return QSizeF(t.m_logicalWidth,
                          t.m_text.isEmpty() ? QFontMetricsF(n.font).height() : t.m_logicalHeight);
        };
        p.natural = natural();
        qreal h = p.natural.height();
        if (code && s.limit) {
            const qreal line = h / qMax(1, t.m_cursorLines.size());
            const int minimum = qMax(1, s.minimumLines), maximum = qMax(minimum, s.maximumLines);
            const qreal limit =
                qBound(minimum * line,
                       s.codeViewport > 0 ? s.codeViewport * (s.ratio > 0 ? s.ratio : .5) : maximum * line,
                       maximum * line);
            if (h > limit) {
                t.m_layoutWidth = qMax(1., t.m_layoutWidth - 10 * z);
                t.prepare();
                p.natural = natural();
                h = limit;
            }
        }
        if (!t.m_wrapEnabled && p.natural.width() > t.m_layoutWidth) h += 10 * z;
        p.height = qMax(n.minimum, n.before + h) + n.after;
    }

    const Prepared &lookup(Node &n, bool visible)
    {
        return cache.get(style + n.key, visible ? pin : nullptr, stats, [&](Prepared &p) { prepare(n, p); });
    }
    Node *readingAnchor = nullptr;
    qreal overflow = 0;
    bool prefetched = false;
    QRectF codeViewport(Node &n, qreal y)
    {
        qreal width = qMax(1., n.width - 2 * n.inset - n.gutter);
        if (!n.key.isEmpty()) width = lookup(n, false).text.m_layoutWidth;
        const bool horizontal = (n.key.isEmpty() || !input.style.wrap) && n.natural.width() > width;
        return {n.x + n.inset + n.gutter, y + n.before, width,
                n.height - n.before - n.after - (horizontal ? 10 * input.zoom : 0)};
    }
    bool separate(Node &n)
    {
        if (!input.interactive || n.block->kind != Kind::CodeBlock || n.pending) return false;
        auto size = codeViewport(n, 0).size();
        return n.natural.height() > size.height() + .001 || n.natural.width() > size.width() + .001;
    }
    CodePosition position(Node &n, QRectF viewport, QRectF reveal = {})
    {
        auto &b = *n.block;
        auto pos = input.positions.value(b.identity);
        auto &offset = pos.offset;
        if (pos.anchor >= 0 && !n.key.isEmpty())
        {
            for (const auto &cell : lookup(n, false).text.m_cursorCells)
                if (cell.start == pos.anchor)
                {
                    offset = cell.rect.topLeft() + pos.residual;
                    break;
                }
        }
        auto max = n.natural - viewport.size();
        if (pos.bottom && b.codeFenced && b.text.size() > pos.length && pos.length > 0)
            offset.setY(max.height());
        if (!reveal.isEmpty())
        {
            auto local = reveal.translated(-viewport.topLeft());
            offset.setX(qMin(local.left(), qMax(offset.x(), local.right() - viewport.width())));
            offset.setY(qMin(local.top(), qMax(offset.y(), local.bottom() - viewport.height())));
        }
        offset.setX(qBound(0., offset.x(), qMax(0., max.width())));
        offset.setY(qBound(0., offset.y(), qMax(0., max.height())));
        pos.bottom = offset.y() >= max.height() - 1;
        pos.length = b.text.size();
        pos.anchor = -1;
        return pos;
    }
    void syntaxKey(QDataStream &stream, quint64 identity) const
    {
        const auto spans = input.tokens.value(identity);
        stream << spans.size();
        for (auto span : spans)
            stream << span.start << span.length << int(span.role) << input.theme[int(span.role)];
    }
    void paintNode(QPainter &p, Node &n, qreal y, bool fg)
    {
        const auto &b = *n.block;
        auto &c = input.paint;
        auto &s = input.style;
        const qreal z = input.zoom;
        QRectF rect(n.x, y, n.width, n.parent->row() ? n.parent->height : n.height);
        QPointF origin(n.x + n.inset + n.gutter, y + n.before);
        QColor color = c.body;
        // Snap paint edges in document coordinates so adjacent tiles agree.
        auto snap = [&](qreal value) { return qRound64(value * input.scale) / input.scale; };
        auto thickness = [&](qreal value) {
            return value > 0 ? qMax(1. / input.scale, snap(value)) : 0.;
        };
        auto background = [&](QRectF area, QColor fill, qreal radius) {
            if (!fill.isValid()) return;
            if (radius <= 0) {
                p.fillRect(area, fill);
                return;
            }
            p.setRenderHint(QPainter::Antialiasing);
            p.setPen(Qt::NoPen);
            p.setBrush(fill);
            p.drawRoundedRect(area, radius, radius);
        };
        p.save();
        p.setFont(n.font);
        p.setPen(c.body);
        const QFontMetricsF metrics(n.font);
        switch (b.kind) {
        case Kind::Heading: {
            int i = qBound(1, b.level, 6) - 1;
            color = c.headings[i];
            qreal h = thickness(c.thickness[i] * z);
            if (!fg && n.after > 0) p.fillRect(QRectF(n.x, snap(rect.bottom()) - h, n.width, h), c.separators[i]);
            break;
        }
        case Kind::Quote:
            if (!fg) p.fillRect(QRectF(n.x, y, qMin(s.quoteRule * z, n.inset), n.height), c.quote);
            break;
        case Kind::ThematicBreak:
            if (!fg) p.fillRect(QRectF(n.x, snap(y), n.width, thickness(rect.height())), c.rule);
            break;
        case Kind::TableCell: {
            int row = n.parent->index;
            if (!row) color = c.header;
            if (fg) break;
            const QColor fill = !row ? c.headerFill : row % 2 == 0 && c.alternate.isValid() ? c.alternate : c.row;
            rect.setCoords(snap(rect.left()), snap(rect.top()), snap(rect.right()), snap(rect.bottom()));
            background(rect, fill, 0);
            const qreal edge = qMin(thickness(s.edge * z), rect.width() / 2);
            if (edge <= 0) break;
            // Each shared edge belongs to the cell below or to its right.
            const bool grid = c.gridMode == MarkdownStyle::TableBorderGrid;
            if (grid || (row && c.gridMode == MarkdownStyle::TableBorderRows))
                p.fillRect(QRectF(rect.left(), rect.top(), rect.width(), edge), c.grid);
            const bool last = row + 1 == n.parent->parent->children.size();
            if ((grid && last) || (!row && c.gridMode == MarkdownStyle::TableBorderHeaderOnly))
                p.fillRect(QRectF(rect.left(), rect.bottom() - edge, rect.width(), edge), c.grid);
            if (grid) {
                const qreal height = rect.height() - edge * (last ? 2 : 1);
                p.fillRect(QRectF(rect.left(), rect.top() + edge, edge, height), c.grid);
                if (n.index + 1 == n.parent->children.size())
                    p.fillRect(QRectF(rect.right() - edge, rect.top() + edge, edge, height), c.grid);
            }
            break;
        }
        case Kind::CodeBlock:
            color = c.code;
            if (!fg && !b.displayMath) {
                background(rect, c.codeFill, c.codeRadius * z);
                const qreal width = qMin(c.borderWidth * z, qMin(rect.width(), rect.height()));
                if (width > 0) {
                    p.setPen(QPen(c.border, width));
                    p.setBrush(Qt::NoBrush);
                    const qreal d = width / 2;
                    const qreal radius = qMax(0., c.codeRadius * z - d);
                    p.drawRoundedRect(rect.adjusted(d, d, -d, -d), radius, radius);
                }
            }
            if (separate(n))
            {
                p.restore();
                return;
            }
            if (fg && input.recordings.contains(b.selectionOffset) && input.objects.contains(b.identity)) {
                auto area = codeViewport(n, y);
                p.setClipRect(area);
                p.translate(origin + QPointF(qMax(0., (area.width() - n.natural.width()) / 2), 0));
                p.scale(z, z);
                p.drawPicture(QPointF(), input.recordings[b.selectionOffset]->picture);
            }
            p.setClipRect(rect);
            break;
        case Kind::ListItem:
            if (fg) {
                auto &list = *n.parent->block;
                bool task = b.taskState != TaskState::Ordinary;
                qreal gutter = n.parent->gutter;
                if (list.ordered || !task || !s.replaceBullet) {
                    QString label = list.ordered
                                        ? QString::number(qint64(list.start) + n.index) + list.delimiter
                                        : QStringLiteral("•");
                    p.drawText(QPointF(n.x + gutter - 8 * z - metrics.horizontalAdvance(label),
                                       origin.y() + metrics.ascent()),
                               label);
                }
            }
            break;
        case Kind::Backlinks:
            if (fg) {
                p.setPen(c.link);
                qreal x = 0;
                for (auto &link : b.logicalLinks) {
                    auto label = QStringLiteral("↩") + QString::number(link.noteOccurrence);
                    auto w = metrics.horizontalAdvance(label);
                    if (x && x + w > n.width) {
                        x = 0;
                        y += std::ceil(metrics.height()) + 8 * z;
                    }
                    p.drawText(QPointF(n.x + x, y + metrics.ascent()), label);
                    x += w + 8 * z;
                }
            }
            break;
        case Kind::Image:
            if (fg)
                p.drawImage(QRectF(n.x, y, qMin(n.width, n.natural.width()), n.height),
                            input.pictures.value(b.selectionOffset, b.image));
            break;
        default:
            break;
        }
        if (!n.key.isEmpty()) {
            const auto &t = lookup(n, false).text;
            if (fg && n.gutter > 0 && b.kind == Kind::CodeBlock) {
                p.setPen(c.number);
                int number = 1;
                for (auto line : t.m_cursorLines) {
                    if (line.start && t.m_text.at(line.start - 1) != u'\n') continue;
                    p.drawText(QPointF(n.x + n.inset, origin.y() + line.top + metrics.ascent()),
                               QString::number(number++));
                }
            }
            p.translate(origin);
            if (fg) {
                QColor palette[] = {color.isValid() ? color : c.body, c.link,
                                    c.literal.isValid() ? c.literal : color};
                t.paintForeground(&p, palette, input.tokens.value(b.identity), input.theme.data());
            } else
                for (auto r : t.m_codeRects)
                    background(r, c.inlineFill, c.inlineRadius * z);
        }
        p.restore();
    }

    void render(Node &root)
    {
        // Requests for a given document always execute serially on its lane.
        auto &store = rasters();
        QElapsedTimer timer;
        timer.start();
        stats.tiles.clear();
        stats.tilesExact = true;
        stats.prefetch = false;
        auto plan = TilePlanner::plan({input.left, input.top, input.visibleWidth, input.height},
                                      {input.width, root.height}, input.scale, input.generation);
        if (input.referenceImage) {
            plan.clear();
            for (bool fg : {false, true})
                plan.append(
                    TileRequest{{0, 0, qCeil(input.width * input.scale), qCeil(root.height * input.scale)},
                                input.scale,
                                fg,
                                true,
                                input.generation,
                                {},
                                {}});
        }
        for (auto &tile : plan) {
            if (wanted != current) return;
            if (!tile.visible && !prefetched) {
                stats.prefetch = stats.tilesExact;
                break;
            }
            auto region = tile.region();
            QDataStream out(&tile.key, QIODevice::WriteOnly);
            out << style << tile.pixels << tile.scale << tile.foreground << input.paint.key(tile.foreground);
            QVector<std::pair<Node *, qreal>> nodesToDraw;
            bool ready = true;
            auto gather = [&](Node &n, qreal y) {
                if (n.pending && n.children.isEmpty()) {
                    ready = false;
                    return;
                }
                auto &b = *n.block;
                out << int(b.kind) << n.key << n.x << y << n.width << n.height << n.inset << n.gutter
                    << n.before << int(b.taskState) << n.index << b.start << b.ordered << b.delimiter
                    << n.parent->index << n.parent->gutter;
                if (n.parent->row()) out << n.parent->height;
                if (tile.foreground && b.kind == Kind::CodeBlock && !separate(n)) syntaxKey(out, b.identity);
                if (b.kind == Kind::Image) out << input.pictures.value(b.selectionOffset, b.image).cacheKey();
                if (b.kind == Kind::Backlinks)
                    for (auto &l : b.logicalLinks)
                        out << l.noteOccurrence;
                if (b.kind == Kind::CodeBlock && input.recordings.contains(b.selectionOffset))
                    out << input.recordings[b.selectionOffset]->picture;
                nodesToDraw.append({&n, y});
            };
            root.visit(region.top() - overflow, region.bottom() + overflow, 0, gather);
            if (!ready) {
                if (tile.visible)
                    stats.tilesExact = false;
                else
                    stats.prefetch = true;
                continue;
            }
            {
                QMutexLocker lock(&store.mutex);
                tile.image = store.images.get(tile.key);
            }
            if (!tile.image) {
                tile.image = std::make_shared<const QImage>(TileRasterizer::draw(tile, [&](QPainter &p) {
                    for (auto [node, y] : nodesToDraw)
                        paintNode(p, *node, y, tile.foreground);
                }));
                ++stats.paints;
                if (wanted != current) return;
                QMutexLocker lock(&store.mutex);
                store.images.insert(tile.key, tile.image, tile.image->sizeInBytes());
                store.images.trim();
            } else
                ++stats.tileHits;
            if (tile.visible) stats.tiles.append(tile);
            tile.image = {};
        }
        // Source tiles live in block-local coordinates. Only placement changes during a pan.
        for (const auto &g : std::as_const(stats.blocks))
        {
            if (g.kind != Kind::CodeBlock || !g.exact) continue;
            auto node = byId.value(g.identity);
            if (!node || !separate(*node)) continue;
            for (bool gutter : {false, true})
            {
                auto clip = g.selectable;
                auto size = g.natural;
                auto offset = g.position.offset;
                if (gutter)
                {
                    if (!g.gutter) continue;
                    clip.setLeft(clip.left() - g.gutter);
                    clip.setWidth(g.gutter);
                    size.setWidth(g.gutter);
                    offset.setX(0);
                }
                auto origin = clip.topLeft() - offset;
                auto visible = clip.intersected({input.left, input.top, input.visibleWidth, input.height});
                for (auto tile :
                     TilePlanner::plan(visible.translated(-origin), size, input.scale, input.generation))
                {
                    if (!tile.foreground || !tile.visible) continue;
                    tile.translation = origin;
                    tile.clip = clip;
                    QDataStream out(&tile.key, QIODevice::WriteOnly);
                    out << QByteArray("source") << style << node->key << gutter << tile.pixels << tile.scale
                        << (gutter ? input.paint.number : input.paint.code);
                    if (node->key.isEmpty())
                    {
                        out << g.natural;
                        if (auto rec = input.recordings.value(g.start)) out << rec->picture;
                    }
                    else if (!gutter) syntaxKey(out, g.identity);
                    tile.image = store.images.get(tile.key);
                    if (!tile.image)
                    {
                        tile.image =
                            std::make_shared<const QImage>(TileRasterizer::draw(tile, [&](QPainter &p) {
                                if (node->key.isEmpty())
                                {
                                    p.scale(input.zoom, input.zoom);
                                    if (auto rec = input.recordings.value(g.start))
                                        p.drawPicture(QPointF(), rec->picture);
                                    return;
                                }
                                const auto &t = lookup(*node, true).text;
                                if (gutter)
                                {
                                    p.setFont(node->font);
                                    p.setPen(input.paint.number);
                                    int number = 1;
                                    for (auto line : t.m_cursorLines)
                                    {
                                        if (line.start && t.m_text.at(line.start - 1) != u'\n') continue;
                                        p.drawText(QPointF(0, line.top + QFontMetricsF(node->font).ascent()),
                                                   QString::number(number++));
                                    }
                                }
                                else
                                {
                                    QColor palette[]{input.paint.code, input.paint.link, input.paint.literal};
                                    t.paintForeground(&p, palette, input.tokens.value(g.identity),
                                                      input.theme.data());
                                }
                            }));
                        store.images.insert(tile.key, tile.image, tile.image->sizeInBytes());
                        ++stats.paints;
                    }
                    else ++stats.tileHits;
                    stats.tiles.append(tile);
                }
            }
        }
        prefetched = stats.tilesExact;
        stats.resident = store.trim();
        stats.rasterNs += timer.nsecsElapsed();
    }
    Node *anchor(qreal y)
    {
        Node *result = nullptr;
        auto first = [&](Node &n, qreal) {
            if (!result && n.children.isEmpty()) {
                // Image and text slices share their enclosing semantic block.
                Node *candidate = &n;
                while (candidate->block && !candidate->block->identity)
                    candidate = candidate->parent;
                if (candidate->block) result = candidate;
            }
        };
        if (!nodes.empty()) nodes.front().visit(y, y + qMax(1., input.height), 0, first);
        return result;
    }
    void reset(const LayoutRequest &r, quint64 serial)
    {
        current = serial;
        prefetched = false;
        readingAnchor = nullptr;
        const bool releasing = !stats.tiles.isEmpty();
        stats = {};
        if (releasing) rasters().trim();
        stats.generation = r.generation;
        stats.revision = r.document->revision;
        pin = std::make_shared<int>();
        const auto next = styleKey(r);
        const bool reuse = style == next;
        const bool scroll = reuse && input.document == r.document && input.objects == r.objects &&
                            input.indicators == r.indicators && input.renderers == r.renderers &&
                            input.actions == r.actions && input.formulas == r.formulas &&
                            input.images == r.images && input.recordings == r.recordings;
        auto old = scroll ? nullptr : anchor(r.top);
        const auto id = old ? old->block->identity : 0;
        const qreal y = old ? old->y() : 0;
        const bool same = input.document && r.document->documentId == input.document->documentId;
        input = r;
        if (scroll) {
            stats.suspended = r.width <= 0 && !r.document->presentation.blocks.isEmpty();
            cursor = 0;
            return;
        }
        style = next;
        auto previous = std::move(byId);
        auto retired = std::move(nodes);
        nodes.clear();
        byId.clear();
        slices.clear();
        leaves.clear();
        projected.clear();
        linkNodes.clear();
        cursor = 0;
        auto &root = nodes.emplace_back();
        root.width = r.width;
        root.font = scaled(r.style.body, r.zoom);
        root.gap = r.style.spacing * r.zoom;
        if (r.width <= 0 && !r.document->presentation.blocks.isEmpty()) {
            stats.suspended = true;
            return;
        }
        if (!reuse) previous.clear();
        build(root, r.document->presentation.blocks, previous);
        if (wanted != serial) {
            style.clear();
            nodes.clear();
            byId.clear();
            return;
        }
        if (same && id && byId.contains(id)) {
            readingAnchor = byId[id];
            input.top += readingAnchor->y() - y;
        }
    }
    template<typename Add>
    void fragments(Node &n, qreal y, Add add)
    {
        const auto &b = *n.block;
        if (b.kind == Kind::Backlinks) {
            const QFontMetricsF metrics(n.font);
            qreal x = 0;
            for (const auto &link : b.logicalLinks) {
                const qreal w = metrics.horizontalAdvance(QStringLiteral("↩") + QString::number(link.noteOccurrence));
                if (x && x + w > n.width) {
                    x = 0;
                    y += std::ceil(metrics.height()) + 8 * input.zoom;
                }
                add(link.logicalId, QRectF(n.x + x, y, w, std::ceil(metrics.height())));
                x += w + 8 * input.zoom;
            }
        } else if (b.imageLinkId >= 0) {
            add(b.imageLinkId, QRectF(n.x, y, qMin(n.width, n.natural.width()), n.height));
        } else if (!b.links.isEmpty() && !n.key.isEmpty()) {
            const auto &text = lookup(n, false).text;
            for (const auto &link : b.links)
                for (const auto &rect : text.rangeRectangles(link.start, link.start + link.length))
                    add(link.logicalId, rect.translated(n.x + n.inset + n.gutter, y + n.before));
        }
    }
    LayoutSnapshot batch(const LayoutRequest &r, quint64 serial)
    {
        if (wanted != serial) return {};
        QElapsedTimer timer;
        timer.start();
        const bool initial = current != serial;
        const qreal oldTop = initial ? r.top : input.top;
        if (initial) reset(r, serial);
        if (wanted != serial) return {};
        auto &root = nodes.front();
        const auto [start, length] = r.range;
        const int end = start + qMax(1, length);
        auto firstTarget = projected.cend();
        if (start >= 0)
            firstTarget = std::lower_bound(projected.cbegin(), projected.cend(), start,
                [](const Node *n, int pos) {
                    return n->block->selectionOffset + qMax(1, n->block->selectionLength) <= pos;
                });
        // List markers and inter-block separators have projection offsets but
        // no shaped cells. Follow the legacy nearest-item fallback for them.
        const bool gap = start >= 0 && start < input.document->presentation.text.size() &&
            !projected.isEmpty() &&
            (firstTarget == projected.cend() || (*firstTarget)->block->selectionOffset >= end);
        if (gap && firstTarget != projected.cbegin()) {
            const auto previous = (*(firstTarget - 1))->block;
            if (firstTarget == projected.cend() ||
                start - previous->selectionOffset - previous->selectionLength <=
                    (*firstTarget)->block->selectionOffset - start)
                --firstTarget;
        }
        auto visitRange = [&](auto visit) {
            if (gap) {
                visit(**firstTarget);
                return;
            }
            for (auto it = firstTarget; it != projected.cend() && (*it)->block->selectionOffset < end; ++it)
                visit(**it);
        };
        if (!initial && root.pending) {
            if (!readingAnchor) readingAnchor = anchor(input.top);
            auto first = readingAnchor;
            const qreal y = first ? first->y() : 0;
            QVector<Node *> targets;
            auto collect = [&](Node &n, qreal) {
                if (n.pending && n.children.isEmpty() && targets.size() < 256) targets.append(&n);
            };
            const qreal margin =
                input.scale > 0 ? (TilePlanner::side + TilePlanner::guard) / input.scale + overflow : 0;
            root.visit(input.top - margin, input.top + input.height + margin, 0, collect);
            if (targets.isEmpty())
                for (auto node : linkNodes.value(r.linkId)) collect(*node, 0);
            if (targets.isEmpty()) visitRange([&](Node &n) { collect(n, 0); });
            if (targets.isEmpty()) {
                root.visit(input.top - input.height - margin, input.top, 0, collect);
                root.visit(input.top + input.height, input.top + 2 * input.height + margin, 0, collect);
            }
            if (targets.isEmpty()) {
                while (cursor < leaves.size() && targets.size() < 256) {
                    auto leaf = leaves[cursor++];
                    if (leaf->pending) targets.append(leaf);
                }
            }
            for (auto n : targets) {
                if (wanted != serial) return {};
                if (!n->pending) continue;
                const auto &p =
                    lookup(*n, n->y() + n->height > input.top && n->y() < input.top + input.height);
                n->natural = p.natural;
                auto ink = p.text.m_inkBounds.translated(0, n->before);
                if (n->block->kind != Kind::CodeBlock)
                    overflow = qMax(overflow, qMax(-ink.top(), ink.bottom() - p.height));
                n->measured(p.height);
                stats.evictions += cache.trim();
            }
            if (first) input.top += first->y() - y;
        }
        stats.top = input.top;
        stats.correction = input.top - oldTop;
        stats.totalHeight = root.height;
        stats.pending = root.pending;
        stats.viewportExact = !stats.suspended;
        // Expire previous pins after this publication acquires its visible entries.
        auto previousPin = std::exchange(pin, std::make_shared<int>());
        stats.blocks.clear();
        stats.fragments.clear();
        auto publish = [&](Node &n, qreal y) {
            const auto &b = *n.block;
            auto &g = stats.blocks.emplaceBack();
            g.identity = b.identity;
            g.kind = b.kind;
            g.rect = {n.x, y, n.width, n.parent->row() ? n.parent->height : n.height};
            g.textOrigin = {n.x + n.inset + n.gutter, y + n.before};
            g.start = b.selectionOffset;
            g.length = b.selectionLength;
            g.exact = !n.pending;
            g.natural = n.natural;
            g.gutter = n.gutter;
            g.links = b.links;
            if (b.taskState != TaskState::Ordinary) {
                const qreal right = n.inset - 8 * input.zoom;
                const bool replace = input.style.replaceBullet && !n.parent->block->ordered;
                const qreal left = replace ? qMax(0., right - n.indicator.width()) : n.parent->gutter;
                g.checked = b.taskState == TaskState::Checked;
                g.taskSize = qMax(16., qreal(qRound(QFontMetricsF(input.style.body).height() * .85)));
                g.taskRect = {n.x + left, y + (n.minimum - n.indicator.height()) / 2,
                              qMax(0., right - left), n.indicator.height()};
            }
            if (!n.children.isEmpty()) return;
            if (n.pending) {
                stats.viewportExact = false;
                return;
            }
            fragments(n, y, [&](int id, QRectF rect) {
                if (!rect.isEmpty()) stats.fragments[id].append(rect);
            });
            if (b.kind == Kind::Image) {
                g.selectable = g.rect;
                g.selectable.setWidth(qMin(n.width, n.natural.width()));
                return;
            }
            if (b.kind == Kind::CodeBlock)
            {
                g.source = b.text;
                g.info = b.infoString;
                g.language = b.language;
                g.fenced = b.codeFenced;
                g.standalone = b.displayMath;
                g.inset = n.inset;
                g.padding = n.after;
                g.lineHeight = QFontMetricsF(n.font).height();
                g.selectable = codeViewport(n, y);
                if (n.key.isEmpty() && g.natural.width() < g.selectable.width())
                {
                    g.selectable.setLeft(g.selectable.left() +
                                         (g.selectable.width() - g.natural.width()) / 2);
                    g.selectable.setWidth(g.natural.width());
                }
                g.custom = input.renderers.contains(b.identity);
                if (g.custom) return;
                g.position = position(n, g.selectable);
                g.textOrigin -= g.position.offset;
                if (!g.position.offset.isNull() && !n.key.isEmpty())
                {
                    qreal distance = std::numeric_limits<qreal>::max();
                    for (const auto &cell : lookup(n, true).text.m_cursorCells)
                    {
                        auto delta = g.position.offset - cell.rect.topLeft();
                        auto score = qAbs(delta.y()) * n.natural.width() + qAbs(delta.x());
                        if (score >= distance) continue;
                        distance = score;
                        g.position.anchor = cell.start;
                        g.position.residual = delta;
                    }
                }
            }
            else g.selectable = g.rect;
            if (n.key.isEmpty()) {
                return;
            }
            const auto &t = lookup(n, true).text;

            for (const auto &l : t.m_cursorLines)
                g.lines.append({l.start + g.start, l.top + g.textOrigin.y(), l.bottom + g.textOrigin.y()});
            for (const auto &a : t.m_paintedAtoms)
                g.atoms.append({a.start + g.start, a.end + g.start, a.rect.translated(g.textOrigin), a.reversed});
            for (const auto &c : t.m_cursorCells)
                g.cells.append(
                    {c.start + g.start, c.end + g.start, c.rect.translated(g.textOrigin), c.reversed});
        };
        stats.revealed.clear();
        stats.linkId = r.linkId;
        stats.linkTarget = {};
        for (auto node : linkNodes.value(r.linkId)) {
            if (node->pending) {
                stats.linkTarget = {};
                break;
            }
            fragments(*node, node->y(), [&](int id, QRectF rect) {
                if (id == r.linkId) stats.linkTarget |= rect;
            });
        }
        stats.range = r.range;
        stats.target = {};
        bool ready = true;
        visitRange([&](Node &n) {
            if (n.pending) {
                ready = false;
                return;
            }
            const int offset = n.block->selectionOffset;
            const qreal y = n.y();
            QRectF bounds;
            if (!n.key.isEmpty()) {
                const auto &text = lookup(n, false).text;
                for (const auto &rect : text.rangeRectangles(start - offset, end - offset))
                    bounds |= rect.translated(n.x + n.inset + n.gutter, y + n.before);
            }
            if (bounds.isEmpty()) {
                const auto width = n.block->kind == Kind::Image ? qMin(n.width, n.natural.width()) : n.width;
                bounds = {n.x, y, width, n.height};
            }
            if (n.block->kind == Kind::CodeBlock && input.interactive)
            {
                auto viewport = codeViewport(n, y);
                auto pos = position(n, viewport, bounds);
                input.positions[n.block->identity] = pos;
                stats.revealed[n.block->identity] = pos;
                bounds = bounds.translated(-pos.offset).intersected(viewport);
                stats.tilesExact = false;
            }
            stats.target |= bounds;
        });
        root.visit(input.top, input.top + input.height, 0, publish);
        if (!ready) stats.target = {};
        stats.layoutNs += timer.nsecsElapsed();
        if (input.scale > 0 && stats.viewportExact &&
            (!stats.tilesExact || stats.prefetch || stats.correction))
            render(root);
        previousPin.reset();
        stats.evictions += cache.trim();
        return stats;
    }
};

DocumentLayout::DocumentLayout(QObject *parent) : QObject(parent), state(std::make_shared<State>())
{
    connect(&watcher, &QFutureWatcherBase::finished, this, [this] {
        active = false;
        if (running != serial) {
            dispatch();
            return;
        }
        if (watcher.result().range != latest.range || watcher.result().linkId != latest.linkId) {
            dispatch();
            return;
        }
        published = std::make_shared<const LayoutSnapshot>(watcher.result());
        if ((published->pending && latest.height > 0) || published->prefetch) dispatch();
        emit updated();
    });
}
DocumentLayout::~DocumentLayout()
{
    ++state->wanted;
    if (latest.document)
        LayoutScheduler::submit(latest.document->documentId, [retired = std::move(state)]() mutable {
            retired.reset();
            cache.trim();
            rasters().trim();
        });
}
void DocumentLayout::request(LayoutRequest request)
{
    if (!request.document) request.document = std::make_shared<DocumentSnapshot>();
    if (!(request.zoom > 0)) request.zoom = 1;
    latest = std::move(request);
    state->wanted = ++serial;
    if (!active) dispatch();
}
void DocumentLayout::resolve(LayoutRange range, int linkId)
{
    if ((latest.range == range && latest.linkId == linkId) || !latest.document) return;
    latest.linkId = linkId;
    latest.range = range;
    if (!active) dispatch();
}
void DocumentLayout::dispatch()
{
    active = true;
    running = serial;
    auto promise = std::make_shared<QPromise<LayoutSnapshot>>();
    promise->start();
    watcher.setFuture(promise->future());
    const bool background =
        published && published->range == latest.range && published->generation == latest.generation &&
        latest.scale > 0 && published->tilesExact && (latest.range.first < 0 || !published->target.isEmpty());
    LayoutScheduler::submit(
        latest.document->documentId,
        [promise, state = state, r = latest, serial = serial] {
            promise->addResult(state->batch(r, serial));
            promise->finish();
        },
        background);
}
} // namespace QMarkdownPrivate
