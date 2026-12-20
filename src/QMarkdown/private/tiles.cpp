#include "tiles.h"
#include "../markdownstyle.h"
#include <QDataStream>
#include <QIODevice>
namespace QMarkdownPrivate
{
TilePaint TilePaint::capture(const MarkdownStyle &s)
{
    auto c = s.codeBlock();
    auto t = s.table();
    TilePaint p;
    p.body = s.bodyColor();
    p.link = s.linkColor();
    p.code = c->color();
    p.literal = s.inlineCode()->foreground();
    p.number = c->lineNumberColor();
    p.header = t->headerForeground();
    p.inlineFill = s.inlineCode()->backgroundColor();
    auto radius = [](qreal value) { return qIsFinite(value) ? qMax(0., value) : 0.; };
    p.inlineRadius = radius(s.inlineCode()->cornerRadius());
    p.codeRadius = radius(c->cornerRadius());
    p.gridMode = t->borderMode();
    p.codeFill = c->backgroundColor();
    p.border = c->borderColor();
    p.borderWidth = c->borderWidth();
    p.quote = s.quoteRuleColor();
    p.rule = s.thematicBreakColor();
    p.grid = t->borderColor();
    p.headerFill = t->headerBackground();
    p.row = t->bodyBackground();
    p.alternate = t->alternateRowBackground();
    auto h = s.headings();
    int i = 0;
    for (auto v : {h->h1(), h->h2(), h->h3(), h->h4(), h->h5(), h->h6()}) {
        p.headings[i] = v->color();
        p.separators[i] = v->separatorColor();
        p.thickness[i++] = v->separatorThickness();
    }
    return p;
}
QByteArray TilePaint::key(bool fg) const
{
    QByteArray key;
    QDataStream out(&key, QIODevice::WriteOnly);
    if (fg)
        out << body << link << code << literal << number << header;
    else
        out << inlineFill << codeFill << border << borderWidth << quote << rule << grid << headerFill << row
            << alternate << codeRadius << inlineRadius << gridMode;
    for (int i = 0; i < 6; ++i)
        if (fg)
            out << headings[i];
        else
            out << separators[i] << thickness[i];
    return key;
}
QRectF TileRequest::region() const
{
    auto r = pixels.marginsAdded(QMargins(2, 2, 2, 2));
    return {QPointF(r.topLeft()) / scale, QSizeF(r.size()) / scale};
}
QVector<TileRequest> TilePlanner::plan(QRectF viewport, QSizeF document, qreal scale, quint64 generation)
{
    QVector<TileRequest> result;
    if (scale <= 0 || viewport.isEmpty()) return result;
    auto physical = [&](QRectF rect) {
        auto r = rect.intersected(QRectF({}, document));
        return QRectF(r.topLeft() * scale, r.size() * scale).toAlignedRect();
    };
    auto visible = physical(viewport);
    if (visible.isEmpty()) return result;
    auto all = physical(viewport.adjusted(0, -viewport.height(), 0, viewport.height()));
    for (bool onScreen : {true, false})
        for (int y = all.top() / side * side; y <= all.bottom(); y += side)
            for (int x = all.left() / side * side; x <= all.right(); x += side) {
                QRect pixels(x, y, side, side);
                if (visible.intersects(pixels) != onScreen) continue;
                for (bool foreground : {false, true})
                    result.append(TileRequest{pixels, scale, foreground, onScreen, generation, {}, {}});
            }
    return result;
}
QImage TileRasterizer::draw(const TileRequest &tile, const std::function<void(QPainter &)> &paint)
{
    // Qt quantizes glyphs differently at negative device origins. Keep
    // crossing glyphs inside a scratch margin, retaining only the two-pixel guard.
    constexpr int scratch = 32;
    constexpr int g = TilePlanner::guard + scratch;
    QImage image(tile.pixels.size() + QSize(2 * g, 2 * g), QImage::Format_ARGB32_Premultiplied);
    image.fill(Qt::transparent);
    QPainter p(&image);
    p.translate(g - tile.pixels.x(), g - tile.pixels.y());
    p.scale(tile.scale, tile.scale);
    paint(p);
    p.end();
    return image.copy(scratch, scratch, image.width() - 2 * scratch, image.height() - 2 * scratch);
}
} // namespace QMarkdownPrivate
