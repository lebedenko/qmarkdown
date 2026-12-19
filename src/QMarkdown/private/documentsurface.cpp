#include "documentsurface.h"
#include <QQuickWindow>
#include <QSGImageNode>
#include <QSGTexture>
#include <QSGSimpleRectNode>
#include <QSGTransformNode>
#include <QMetaProperty>

namespace QMarkdownPrivate
{
namespace
{
using Texture = std::shared_ptr<QSGTexture>;
using TileTextureCache = TileCache<Texture>;
// Nodes are owned and torn down by Qt on the rendering thread, including on
// scene graph invalidation. No texture references escape the node tree.
struct Layers : QSGTransformNode {
    std::shared_ptr<TileTextureCache> cache;
    QVector<Texture> pins;
    QSGNode *background = new QSGNode, *overlay = new QSGNode, *foreground = new QSGNode;
    QSGNode *images = new QSGNode;
    QVector<QByteArray> keys;
    explicit Layers(QQuickWindow *window)
    {
        static thread_local QHash<QQuickWindow *, std::weak_ptr<TileTextureCache>> windows;
        windows.removeIf([](auto it) { return it.value().expired(); });
        cache = windows.value(window).lock();
        if (!cache) windows[window] = cache = std::make_shared<TileTextureCache>();
        appendChildNode(background);
        appendChildNode(overlay);
        appendChildNode(foreground);
        appendChildNode(images);
    }
    void clear()
    {
        for (auto layer : {background, foreground})
            while (auto child = layer->firstChild())
                delete child;
        pins.clear();
        keys.clear();
        cache->trim();
    }
    ~Layers() override { clear(); }
};
} // namespace
QSGNode *DocumentSurface::updatePaintNode(QSGNode *old, UpdatePaintNodeData *)
{
    if (!frame || frame->tiles.isEmpty() || visibleRect.isEmpty()) {
        delete old;
        return nullptr;
    }
    auto root = old ? static_cast<Layers *>(old) : new Layers(window());
    QMatrix4x4 matrix;
    matrix.translate(snap.x(), snap.y());
    root->setMatrix(matrix);
    QVector<QByteArray> keys;
    for (auto &tile : frame->tiles)
        keys.append(tile.key);
    if (root->keys != keys) {
        root->clear();
        for (auto &tile : frame->tiles) {
            auto texture = root->cache->get(tile.key);
            if (!texture) {
                QElapsedTimer timer;
                timer.start();
                texture.reset(window()->createTextureFromImage(*tile.image));
                creationNs += timer.nsecsElapsed();
                if (!texture) return root;
                ++uploads;
                root->cache->insert(tile.key, texture, tile.image->sizeInBytes());
            }
            root->pins.append(texture);
            auto node = window()->createImageNode();
            node->setTexture(texture.get());
            node->setFiltering(QSGTexture::Nearest);
            node->setSourceRect(QRectF(QPointF(TilePlanner::guard, TilePlanner::guard), tile.pixels.size()));
            node->setRect(
                QRectF(QPointF(tile.pixels.topLeft()) / tile.scale, QSizeF(tile.pixels.size()) / tile.scale));
            (tile.foreground ? root->foreground : root->background)->appendChildNode(node);
        }
        root->keys = keys;
        root->cache->trim();
        textureBytes = root->cache->bytes;
    }
    for (auto layer : {root->overlay, root->images})
        while (auto child = layer->firstChild())
            delete child;
    for (const auto &h : std::as_const(highlights))
        (h.image ? root->images : root->overlay)->appendChildNode(
            new QSGSimpleRectNode(h.rect, h.current ? currentColor : matchColor));
    if (frame->tilesExact) composed = frame->generation;
    return root;
}
DocumentSurface::DocumentSurface()
{
    setFlag(ItemHasContents);
    connect(this, &DocumentSurface::colorsChanged, this, &QQuickItem::update);
    connect(this, &DocumentSurface::bulletChanged, this, &DocumentSurface::invalidate);
    connect(this, &QQuickItem::windowChanged, this, [this](QQuickWindow *w) {
        disconnect(tick);
        if (w) tick = connect(w, &QQuickWindow::afterAnimating, this, &DocumentSurface::sync);
        invalidate();
    });
    connect(&layout, &DocumentLayout::updated, this, [this] {
        auto result = layout.snapshot();
        if (dirty || result->generation != serial) return;
        const auto host = view ? view->selectionViewport() : nullptr;
        const qreal before = host ? mapRectFromItem(host, host->boundingRect()).top() : visibleRect.top();
        frame = result;
        refreshHighlights();
        QPointer<DocumentSurface> guard(this);
        emit statusChanged();
        if (!guard || !view || visibleRect.isEmpty() || host != view->selectionViewport() ||
            before != visibleRect.top())
            return;
        // Changing contentHeight can itself move a Flickable. Correct from
        // its current position and acknowledge the resulting viewport so it
        // cannot cancel refinement that is already using the corrected top.
        const qreal top = host ? mapRectFromItem(host, host->boundingRect()).top() : visibleRect.top();
        visibleRect.moveTop(result->top);
        if (top != result->top) emit correction(result->top - top);
        if (guard) navigate();
    });
}
void DocumentSurface::navigate()
{
    if (!view || dirty || !frame || frame->generation != serial || lastWidth != width() ||
        visibleRect.isEmpty()) return;
    const auto range = view->navigationRange();
    layout.resolve(range);
    if (range.first >= 0 && frame->range == range) view->deliverNavigation(frame->target);
}
void DocumentSurface::refreshHighlights()
{
    highlights.clear();
    update();
    if (!frame || !view || !view->searchResultCount() || dirty) return;
    auto viewport = visibleRect;
    viewport.moveTop(frame->top);
    const int current = view->currentSearchResult();
    for (const auto &block : frame->blocks) {
        if (block.kind == PresentationKind::Image) {
            const int match = view->searchMatchFor(block.start, block.start + block.length);
            if (match < 0) continue;
            auto rect = block.rect;
            rect.setWidth(qMin(rect.width(), block.natural.width()));
            highlights.append({rect, match == current, true});
            continue;
        }
        // Visual order may differ from source order. Only join touching cells.
        const auto clip = viewport.intersected(block.rect);
        for (const auto &cell : block.cells) {
            const auto rect = cell.rect.intersected(clip);
            if (rect.isEmpty()) continue;
            const int match = view->searchMatchFor(cell.start, cell.end);
            if (match < 0) continue;
            if (!highlights.isEmpty()) {
                auto &last = highlights.last();
                if (!last.image && last.current == (match == current) && last.rect.top() == rect.top() &&
                    last.rect.bottom() == rect.bottom() && rect.left() <= last.rect.right() + .01 &&
                    rect.right() >= last.rect.left() - .01) {
                    last.rect |= rect;
                    continue;
                }
            }
            highlights.append({rect, match == current, false});
        }
    }
}
void DocumentSurface::invalidate()
{
    dirty = true;
    update();
}
void DocumentSurface::setZoom(qreal value)
{
    value = qBound(.5, qIsFinite(value) ? value : 1., 4.);
    if (value == factor) return;
    factor = value;
    invalidate();
    emit zoomChanged();
}
void DocumentSurface::setCoordinator(ViewState *state)
{
    if (view == state) return;
    if (view) disconnect(view, nullptr, this, nullptr);
    view = state;
    if (view) {
        connect(view, &ViewState::rangeRequested, this, &DocumentSurface::navigate);
        connect(view, &ViewState::searchChanged, this, &DocumentSurface::refreshHighlights);
        connect(view, &ViewState::publicationStarting, this, &DocumentSurface::invalidate);
        connect(view, &ViewState::selectionViewportChanged, this, &DocumentSurface::invalidate);
        connect(view, &ViewState::codeBlockSettingsChanged, this, &DocumentSurface::invalidate);
        connect(view, &ViewState::styleChanged, this, &DocumentSurface::watchStyle);
        connect(view, &ViewState::picturesChanged, this, &DocumentSurface::invalidate);
    }
    watchStyle();
    emit coordinatorChanged();
}
void DocumentSurface::watchStyle()
{
    for (auto connection : watches)
        disconnect(connection);
    watches.clear();
    if (!view) return;
    auto watch = [this](QObject *object) {
        auto meta = object->metaObject();
        auto slot = metaObject()->method(metaObject()->indexOfSlot("invalidate()"));
        for (int i = meta->propertyOffset(); i < meta->propertyCount(); ++i) {
            auto property = meta->property(i);
            if (property.hasNotifySignal())
                watches.append(connect(object, property.notifySignal(), this, slot, Qt::UniqueConnection));
        }
    };
    auto s = view->style();
    auto h = s->headings();
    watch(s);
    watch(s->inlineCode());
    watch(s->codeBlock());
    watch(s->table());
    for (auto heading : {h->h1(), h->h2(), h->h3(), h->h4(), h->h5(), h->h6()})
        watch(heading);
    invalidate();
}
void DocumentSurface::sync()
{
    if (!view || !window()) return;
    qreal dpr = window()->effectiveDevicePixelRatio();
    auto origin = mapToScene({});
    QPointF delta = mapFromScene(QPointF(qRound64(origin.x() * dpr), qRound64(origin.y() * dpr)) / dpr);
    if (snap != delta) {
        snap = delta;
        update();
    }
    auto host = view->selectionViewport();
    QRectF rect =
        host ? mapRectFromItem(host, host->boundingRect()) : mapRectFromScene(QRectF({}, window()->size()));
    if (!host)
        for (auto p = parentItem(); p; p = p->parentItem())
            if (p->clip()) rect &= mapRectFromItem(p, p->boundingRect());
    rect &= QRectF(0, 0, width(), qMax(0., rect.bottom()));
    // An item above the window can still have a positive mapped viewport.
    // Preserve its measured height for the surrounding feed while dropping tiles.
    if (!isVisible() || (host && !host->isVisible()) ||
        (!dirty && frame && frame->exact() && rect.top() >= frame->totalHeight && rect.top() > 0))
        rect = {};
    if (!dirty && scale == dpr && visibleRect == rect && lastWidth == width()) return;
    dirty = false;
    scale = dpr;
    visibleRect = rect;
    lastWidth = width();
    LayoutRequest r;
    r.generation = ++serial;
    r.document = view->document() ? view->document()->snapshot() : nullptr;
    if (width() <= 0 || !r.document) {
        frame.reset();
        layout.request({});
        update();
        emit statusChanged();
        return;
    }
    r.range = view->navigationRange();
    r.width = width();
    r.zoom = factor;
    r.top = rect.top();
    r.height = rect.height();
    r.left = rect.left();
    r.visibleWidth = rect.width();
    r.scale = rect.isEmpty() ? 0 : scale;
    r.paint = TilePaint::capture(*view->style());
    auto &s = r.style;
    s = LayoutStyle::capture(*view->style());
    s.replaceBullet = replaceBullet;
    s.wrap = view->codeBlockWrapEnabled();
    s.numbers = view->codeBlockLineNumbersVisible();
    s.limit = view->codeBlockHeightLimitEnabled();
    s.codeViewport = view->codeBlockViewportHeight();
    s.ratio = view->codeBlockHeightRatio();
    s.minimumLines = view->codeBlockMinimumLines();
    s.maximumLines = view->codeBlockMaximumLines();
    view->addPictures(r);
    layout.request(std::move(r));
    emit statusChanged();
}
} // namespace QMarkdownPrivate
