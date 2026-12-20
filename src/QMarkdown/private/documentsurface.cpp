#include "documentsurface.h"
#include <QQuickWindow>
#include <QScreen>
#include <QKeyEvent>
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
    if (picturesStale || !frame || frame->tiles.isEmpty() || visibleRect.isEmpty())
    {
        delete old;
        return nullptr;
    }
    auto root = old ? static_cast<Layers *>(old) : new Layers(window());
    QMatrix4x4 matrix;
    matrix.translate(snap.x(), snap.y());
    root->setMatrix(matrix);
    QVector<QByteArray> keys;
    for (auto &tile : frame->tiles)
        if (tile.clip.isEmpty()) keys.append(tile.key);
        else
        {
            auto key = tile.key;
            QDataStream stream(&key, QIODevice::Append);
            stream << tile.translation << tile.clip;
            keys.append(key);
        }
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
            QRectF dest(QPointF(tile.pixels.topLeft()) / tile.scale + tile.translation,
                        QSizeF(tile.pixels.size()) / tile.scale);
            auto clipped = tile.clip.isEmpty() ? dest : dest.intersected(tile.clip);
            node->setSourceRect(QRectF(QPointF(TilePlanner::guard, TilePlanner::guard) +
                                           (clipped.topLeft() - dest.topLeft()) * tile.scale,
                                       clipped.size() * tile.scale));
            node->setRect(clipped);
            (tile.foreground ? root->foreground : root->background)->appendChildNode(node);
        }
        root->keys = keys;
        // Reapply the inherited scene transform to replacement software nodes.
        root->markDirty(QSGNode::DirtyMatrix);
        root->cache->trim();
        textureBytes = root->cache->bytes;
    }
    for (auto layer : {root->overlay, root->images})
        while (auto child = layer->firstChild())
            delete child;
    for (const auto &h : std::as_const(highlights))
        (h.image ? root->images : root->overlay)->appendChildNode(
            new QSGSimpleRectNode(h.rect, h.selected ? selectionColor : h.current ? currentColor : matchColor));
    if (view && !dirty && frame->generation == serial) {
        const auto links = view->linkController();
        const auto color = links->color();
        for (const auto &r : frame->fragments.value(links->focusedId())) {
            if (!r.intersects(visibleRect.translated(-snap))) continue;
            auto edge = [&](QRectF rect) { root->images->appendChildNode(new QSGSimpleRectNode(rect, color)); };
            edge({r.left() - 2, r.top() - 2, r.width() + 4, 2});
            edge({r.left() - 2, r.bottom(), r.width() + 4, 2});
            edge({r.left() - 2, r.top(), 2, r.height()});
            edge({r.right(), r.top(), 2, r.height()});
        }
    }
    if (frame->tilesExact) composed = frame->generation;
    return root;
}
DocumentSurface::DocumentSurface()
{
    setFlag(ItemHasContents);
    connect(this, &DocumentSurface::colorsChanged, this, &QQuickItem::update);
    connect(this, &DocumentSurface::presentationChanged, this, &DocumentSurface::invalidate);
    connect(this, &QQuickItem::windowChanged, this, [this](QQuickWindow *w) {
        disconnect(tick);
        disconnect(screenConnection);
        disconnect(dpiConnection);
        if (w) {
            const auto watchScreen = [this](QScreen *screen) {
                disconnect(dpiConnection);
                if (screen)
                    dpiConnection = connect(screen, &QScreen::logicalDotsPerInchChanged,
                                            this, &DocumentSurface::invalidate);
                invalidate();
            };
            screenConnection = connect(w, &QWindow::screenChanged, this, watchScreen);
            watchScreen(w->screen());
        }
        disconnect(focusConnection);
        if (filteredControl) filteredControl->removeEventFilter(this);
        filteredControl = nullptr;
        if (w) focusConnection = connect(w, &QQuickWindow::activeFocusItemChanged, this, [this, w] {
            if (filteredControl) filteredControl->removeEventFilter(this);
            filteredControl = nullptr;
            auto item = w->activeFocusItem();
            if (!view || !item || item == this || !view->navigationView() ||
                !view->navigationView()->isAncestorOf(item)) return;
            filteredControl = item;
            item->installEventFilter(this);
        });
        if (w) tick = connect(w, &QQuickWindow::afterAnimating, this, &DocumentSurface::sync);
        invalidate();
    });
    connect(&layout, &DocumentLayout::updated, this, [this] {
        auto result = layout.snapshot();
        if (dirty || result->generation != serial) return;
        const auto host = view ? view->selectionViewport() : nullptr;
        const qreal before = host ? mapRectFromItem(host, host->boundingRect()).top() : visibleRect.top();
        frame = result;
        picturesStale = false;
        positions.insert(frame->revealed);
        for (const auto &g : frame->blocks)
            if (g.kind == PresentationKind::CodeBlock && g.exact && !g.custom)
                positions[g.identity] = g.position;
        refreshHighlights();
        if (hovering) refreshCursor();
        QPointer<DocumentSurface> guard(this);
        if (frame->viewportExact || visibleRect.isEmpty()) emit controlsChanged();
        if (!guard) return;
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
        if (guard) updateAccessibility();
        if (guard && view) view->refreshDrag();
        if (guard) navigate();
    });
}
void DocumentSurface::navigate()
{
    if (!view || dirty || !frame || frame->generation != serial || lastWidth != width() ||
        visibleRect.isEmpty()) return;
    const auto range = view->navigationRange();
    const int focused = view->linkController()->focusedId();
    if (pendingLink < 0 && focused >= 0 && !view->selectionViewport() && !focusedRect.isEmpty()) {
        QRectF geometry;
        for (const auto &fragment : frame->fragments.value(focused)) geometry |= fragment;
        if (!geometry.isEmpty() && geometry.translated(snap) != focusedRect) pendingLink = focused;
    }
    if (pendingLink >= 0 && focused == pendingLink) {
        QRectF target;
        for (const auto &rect : frame->fragments.value(pendingLink)) target |= rect;
        if (target.isEmpty() && frame->linkId == pendingLink) target = frame->linkTarget;
        if (!target.isEmpty() && view->document() &&
            view->document()->markdown().startsWith(view->document()->snapshot()->source)) {
            pendingLink = -1;
            target.translate(snap);
            // A reader scrolls to the top of every requested target. Leave an
            // already visible link in place so Tab only updates the overlay.
            focusedRect = target;
            if (!view->selectionViewport() || !visibleRect.contains(target))
                emit view->navigationRequested(mapRectToItem(view->navigationView(), target));
            return;
        }
    }
    layout.resolve(range, pendingLink);
    if (range.first >= 0 && frame->range == range) view->deliverNavigation(frame->target);
}
void DocumentSurface::revealLink(int id)
{
    focusedRect = {};
    pendingLink = id;
    navigate();
}
void DocumentSurface::focusInEvent(QFocusEvent *event)
{
    QQuickItem::focusInEvent(event);
    if (!view) return;
    const bool reverse = event->reason() == Qt::BacktabFocusReason;
    const int requested = std::exchange(enteringLink, -1);
    if (requested < 0 && (reverse || event->reason() == Qt::TabFocusReason)
        && advanceFocus(reverse, true)) return;
    view->linkController()->enter(reverse, requested);
}
void DocumentSurface::focusOutEvent(QFocusEvent *event)
{
    QQuickItem::focusOutEvent(event);
    if (view) view->linkController()->leave();
}
bool DocumentSurface::eventFilter(QObject *object, QEvent *event)
{
    if (object == filteredControl && event->type() == QEvent::KeyPress) {
        auto key = static_cast<QKeyEvent *>(event);
        if ((key->key() == Qt::Key_Tab || key->key() == Qt::Key_Backtab) &&
            !(key->modifiers() & ~Qt::ShiftModifier) &&
            advanceFocus(key->key() == Qt::Key_Backtab || key->modifiers().testFlag(Qt::ShiftModifier))) {
            key->accept();
            return true;
        }
    }
    return QQuickItem::eventFilter(object, event);
}
bool DocumentSurface::advanceFocus(bool reverse, bool entering)
{
    if (!view || !window()) return false;
    auto links = view->linkController();
    if (!links->enabled() || links->catalog.isEmpty()) return false;
    auto current = window()->activeFocusItem();
    auto root = view->navigationView();
    if (!current || !root) return false;

    // Native controls are siblings of the surface. Merge their Qt tab order
    // with logical links at each code block's document offset.
    auto offset = [root](QQuickItem *item) {
        for (; item && item != root; item = item->parentItem()) {
            const auto start = item->property("documentOffset");
            if (start.isValid()) return start;
        }
        return QVariant();
    };
    const auto position = entering ? QVariant(reverse ? INT_MAX : -1)
        : current == this ? QVariant(links->catalog.value(links->focusedId()).start) : offset(current);
    if (!position.isValid()) return false;
    auto candidate = links->catalog.cend();
    if (entering) {
        candidate = reverse ? std::prev(links->catalog.cend()) : links->catalog.cbegin();
    } else if (current == this) {
        auto it = links->catalog.constFind(links->focusedId());
        if (it == links->catalog.cend()) return false;
        if (!reverse) candidate = ++it;
        else if (it != links->catalog.cbegin()) candidate = --it;
    } else {
        for (auto it = links->catalog.cbegin(); it != links->catalog.cend(); ++it) {
            if (reverse ? it->start < position.toInt() : it->start > position.toInt()) {
                candidate = it;
                if (!reverse) break;
            }
        }
    }
    QQuickItem *control = nullptr;
    int best = 0;
    auto next = static_cast<QQuickItem *>(this);
    QSet<QQuickItem *> visited;
    bool passedCurrent = current == this;
    while ((next = next->nextItemInFocusChain(true)) && root->isAncestorOf(next)) {
        if (visited.contains(next) || next == this) break;
        visited.insert(next);
        if (next == current) {
            passedCurrent = true;
            continue;
        }
        if (next->property("documentTabBoundary").toBool()) continue;
        const auto start = offset(next);
        if (!start.isValid()) break;
        const int distance = (start.toInt() - position.toInt()) * (reverse ? -1 : 1);
        if (distance < 0 || (!distance && passedCurrent == reverse)) continue;
        if (!control || distance < best || (reverse && distance == best)) {
            best = distance;
            control = next;
        }
    }
    if (reverse) next = nextItemInFocusChain(false);
    const auto reason = reverse ? Qt::BacktabFocusReason : Qt::TabFocusReason;
    if (control && (candidate == links->catalog.cend() || best < qAbs(candidate->start - position.toInt())))
        control->forceActiveFocus(reason);
    else if (entering)
        return false;
    else if (current == this && candidate != links->catalog.cend())
        return links->advance(reverse);
    else if (candidate != links->catalog.cend()) {
        enteringLink = candidate.key();
        forceActiveFocus(reason);
    } else if (next && next != current && !visited.contains(next))
        next->forceActiveFocus(reason);
    else
        return false;
    return true;
}
void DocumentSurface::keyPressEvent(QKeyEvent *event)
{
    if (view && view->linkController()->hasLinkFocus()) {
        auto links = view->linkController();
        const auto key = event->key();
        const auto mods = event->modifiers();
        if ((key == Qt::Key_Tab || key == Qt::Key_Backtab) && !(mods & ~Qt::ShiftModifier)
            && advanceFocus(key == Qt::Key_Backtab || mods.testFlag(Qt::ShiftModifier))) {
            event->accept();
            return;
        }
        if ((key == Qt::Key_Return || key == Qt::Key_Enter) && !mods) {
            event->accept();
            if (!event->isAutoRepeat()) links->press(links->focusedId());
            return;
        }
    }
    QQuickItem::keyPressEvent(event);
}
void DocumentSurface::hoverMoveEvent(QHoverEvent *event)
{
    hovering = true;
    pointer = event->scenePosition();
    refreshCursor();
}
void DocumentSurface::refreshCursor()
{
    if (linkAt(this, mapFromScene(pointer)) >= 0) setCursor(Qt::PointingHandCursor);
    else unsetCursor();
}
void DocumentSurface::hoverLeaveEvent(QHoverEvent *)
{
    hovering = false;
    unsetCursor();
}
int DocumentSurface::linkAt(QQuickItem *source, QPointF point) const
{
    if (!validGeometry()) return -1;
    const auto local = mapFromItem(source, point);
    if (!visibleRect.contains(local)) return -1;
    for (auto it = frame->fragments.cbegin(); it != frame->fragments.cend(); ++it)
        for (const auto &rect : it.value())
            if (const auto p = local - snap; rect.contains(p) && p.x() < rect.right() && p.y() < rect.bottom())
                return it.key();
    return -1;
}
bool DocumentSurface::validGeometry() const
{
    if (!view || !frame || dirty || lastWidth != width() || frame->generation != serial ||
        !frame->viewportExact || visibleRect.isEmpty() || !isVisible() || !view->document() ||
        view->document()->snapshot()->revision != frame->revision)
        return false;

    if (auto host = view->selectionViewport()) {
        if (!host->isVisible() || host->window() != window()) return false;
        const auto current = mapRectFromItem(host, host->boundingRect());
        if (qMax(0., current.top()) != visibleRect.top()) return false;
    }
    return true;
}
DocumentSurface::Hit DocumentSurface::hitTest(QQuickItem *source, QPointF point) const
{
    if (!validGeometry()) return {};
    const QPointF p = mapFromItem(source, point) - snap;
    const BlockGeometry *block = nullptr;
    qreal best = std::numeric_limits<qreal>::max();
    auto viewport = visibleRect.translated(-snap);
    for (const auto &candidate : frame->blocks) {
        const auto bounds = candidate.selectable.intersected(viewport);
        if (bounds.isEmpty()) continue;
        const qreal dx = std::max({0., bounds.left() - p.x(), p.x() - bounds.right()});
        const qreal dy = std::max({0., bounds.top() - p.y(), p.y() - bounds.bottom()});
        const qreal distance = dx * dx + dy * dy;
        if (distance < best) {
            block = &candidate;
            best = distance;
        }
    }
    if (!block) return {};
    const auto bounds = block->selectable.intersected(viewport);
    const QPointF local(qBound(bounds.left(), p.x(), bounds.right()),
                        qBound(bounds.top(), p.y(), bounds.bottom()));
    const int start = block->start, end = start + block->length;
    if (block->kind == PresentationKind::Image || (block->lines.isEmpty() && block->length)) {
        const bool after = local.y() >= block->selectable.bottom() ||
                           local.x() >= block->selectable.center().x();
        return {after ? end : start, start, start, block->length, true, block->kind == PresentationKind::Image};
    }
    for (const auto &atom : block->atoms) {
        if (!atom.rect.contains(local)) continue;
        const bool before = (local.x() < atom.rect.center().x()) != atom.reversed;
        return {before ? atom.start : atom.end, atom.start, atom.start, atom.end - atom.start, true};
    }

    // Choose a visual line first, including blank code lines with no cells.
    const BlockGeometry::Line *line = nullptr;
    best = std::numeric_limits<qreal>::max();
    for (const auto &candidate : block->lines) {
        if (candidate.bottom <= bounds.top() || candidate.top >= bounds.bottom()) continue;
        const qreal distance = std::max({0., candidate.top - local.y(), local.y() - candidate.bottom});
        if (distance < best) {
            line = &candidate;
            best = distance;
        }
    }
    if (!line) return {start, start, start, block->length};
    int cursor = line->start, character = -1;
    best = std::numeric_limits<qreal>::max();
    for (const auto &cell : block->cells) {
        if (cell.rect.center().y() < line->top || cell.rect.center().y() >= line->bottom ||
            !cell.rect.intersects(bounds)) continue;
        const qreal left = qAbs(local.x() - cell.rect.left());
        const qreal right = qAbs(local.x() - cell.rect.right());
        if (qMin(left, right) < best || cell.rect.contains(local)) {
            best = qMin(left, right);
            cursor = (left <= right) != cell.reversed ? cell.start : cell.end;
            if (cell.rect.contains(local)) {
                character = cell.start;
                break;
            }
        }
    }
    if (local.y() >= block->textOrigin.y() + block->natural.height()) cursor = end;
    return {cursor, character < 0 ? cursor : character, start, block->length};
}
void DocumentSurface::refreshHighlights()
{
    highlights.clear();
    update();
    if (!frame || !view || dirty || frame->generation != serial) return;
    auto viewport = visibleRect.translated(-snap);
    viewport.moveTop(frame->top - snap.y());
    const int current = view->currentSearchResult();
    const int start = view->selectionStart(), end = view->selectionEnd();
    auto append = [&](bool selected) {
        if (selected ? start == end : !view->searchResultCount()) return;
        auto fragment = [&](int a, int b, QRectF rect, bool image) {
            if (rect.isEmpty() || a >= b) return;
            bool active = false;
            if (selected) {
                if (a >= end || b <= start) return;
            } else {
                const int match = view->searchMatchFor(a, b);
                if (match < 0) return;
                active = match == current;
            }
            if (!image && !highlights.isEmpty()) {
                auto &last = highlights.last();
                if (!last.image && last.selected == selected && last.current == active &&
                    last.rect.top() == rect.top() && last.rect.bottom() == rect.bottom() &&
                    rect.left() <= last.rect.right() + .01 && rect.right() >= last.rect.left() - .01) {
                    last.rect |= rect;
                    return;
                }
            }
            highlights.append({rect, active, image, selected});
        };
        for (const auto &block : frame->blocks) {
            const auto clip = viewport.intersected(block.selectable);
            if (clip.isEmpty()) continue;
            if (block.kind == PresentationKind::Image ||
                (block.kind == PresentationKind::CodeBlock && block.lines.isEmpty()))
                fragment(block.start, block.start + block.length, clip, true);
            else
                for (const auto &cell : block.cells)
                    fragment(cell.start, cell.end, cell.rect.intersected(clip), false);
        }
    };
    append(false);
    append(true);
}
QVariantList DocumentSurface::extensions() const
{
    QVariantList result;
    if (!frame || !view || visibleRect.isEmpty() || !view->document() ||
        !view->document()->markdown().startsWith(view->document()->snapshot()->source))
        return result;
    for (const auto &g : frame->blocks)
    {
        if (g.taskSize > 0 && g.taskRect.bottom() >= visibleRect.top() - 128 &&
            g.taskRect.top() <= visibleRect.bottom() + 128)
            result.append(QVariantMap{{"key", QString::number(g.identity)}, {"task", true},
                                      {"rect", g.taskRect.translated(snap)}, {"size", g.taskSize},
                                      {"checked", g.checked}});
        if (g.kind != PresentationKind::CodeBlock || !g.exact) continue;
        result.append(QVariantMap{{"key", QString::number(g.identity)},
                                  {"rect", g.rect.translated(snap)},
                                  {"start", g.start},
                                  {"custom", g.custom},
                                  {"viewport", g.selectable.translated(-g.rect.topLeft())},
                                  {"extent", g.natural},
                                  {"offset", g.position.offset},
                                  {"lineHeight", g.lineHeight},
                                  {"gutter", g.gutter},
                                  {"source", g.source},
                                  {"fenced", g.fenced},
                                  {"language", g.language},
                                  {"info", g.info},
                                  {"formula", g.lines.isEmpty() && g.length > 0},
                                  {"standalone", g.standalone},
                                  {"inset", g.inset},
                                  {"padding", g.padding}});
    }
    return result;
}
void DocumentSurface::syntax(QString id, QObject *request)
{
    const auto key = id.toULongLong();
    auto syntax = qobject_cast<SyntaxRequest *>(request);
    if (!syntax || syntax->spans().isEmpty())
    {
        if (!tokens.remove(key)) return;
    }
    else tokens[key] = syntax->spans();
    invalidate();
}
void DocumentSurface::measure(QString id, qreal height)
{
    if (!qIsFinite(height) || height < 0) return;
    auto key = id.toULongLong();
    if (headers.value(key, QSizeF(0, 0)).height() == height) return;
    headers[key] = QSizeF(0, height);
    invalidate();
}
void DocumentSurface::measureExtension(QString id, bool task, QSizeF size)
{
    const auto key = id.toULongLong();
    if (!qIsFinite(size.width()) || !qIsFinite(size.height())) return;
    if (task) {
        if (!size.isValid() || indicators.value(key) == size) return;
        indicators.insert(key, size);
    } else if (size.height() < 0) {
        if (!renderers.remove(key)) return;
    } else {
        if (renderers.value(key, -1) == size.height()) return;
        renderers.insert(key, size.height());
    }
    invalidate();
}
void DocumentSurface::resetExtensions(bool task)
{
    if (task) indicators.clear();
    else renderers.clear();
    invalidate();
}
void DocumentSurface::resetMeasurements()
{
    if (headers.isEmpty()) return;
    headers.clear();
    invalidate();
}
void DocumentSurface::pan(QString id, QPointF offset)
{
    if (!view || !view->document() || !frame || !qIsFinite(offset.x()) || !qIsFinite(offset.y())) return;
    for (const auto &g : frame->blocks)
    {
        if (g.custom || g.identity != id.toULongLong() || g.kind != PresentationKind::CodeBlock) continue;
        if (view->m_targetSearch && !view->m_revealSource && view->m_targetStart >= g.start &&
            view->m_targetStart < g.start + g.length)
            view->m_targetStart = -1;
        auto &pos = positions[g.identity];
        pos.anchor = -1;
        pos.offset = offset;
        // A wrap or resize can arrive before the pan frame is published.
        // Capture the source position from the geometry currently on screen.
        qreal distance = std::numeric_limits<qreal>::max();
        for (const auto &cell : g.cells) {
            const auto delta = offset - (cell.rect.topLeft() - g.textOrigin);
            const auto score = qAbs(delta.y()) * g.natural.width() + qAbs(delta.x());
            if (score >= distance) continue;
            distance = score;
            pos.anchor = cell.start - g.start;
            pos.residual = delta;
        }
        pos.bottom = offset.y() >= g.natural.height() - g.selectable.height() - 1;
        invalidate();
        return;
    }
}
void DocumentSurface::invalidate()
{
    const bool wasExact = exact();
    dirty = true;
    if (hovering) unsetCursor();
    update();
    if (wasExact) emit statusChanged();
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
    cancelMath();
    headers.clear();
    renderers.clear();
    indicators.clear();
    tokens.clear();
    positions.clear();
    if (view) {
        disconnect(view->linkController(), nullptr, this, nullptr);
        disconnect(view, nullptr, this, nullptr);
        view->m_surface = nullptr;
    }
    setAcceptHoverEvents(state != nullptr);
    view = state;
    if (view) {
        view->m_surface = this;
        auto links = view->linkController();
        connect(links, &LinkController::colorChanged, this, &QQuickItem::update);
        connect(links, &LinkController::focusChanged, this, [this] {
            if (!view || pendingLink != view->linkController()->focusedId()) pendingLink = -1;
            update();
            notifyFocus();
        });
        links->rebuildCatalog();
        connect(view, &ViewState::selectionEnabledChanged, this, [this] {
            if (!renderers.isEmpty()) invalidate();
        });
        connect(view, &ViewState::selectionChanged, this, &DocumentSurface::refreshHighlights);
        connect(view, &ViewState::rangeRequested, this, &DocumentSurface::navigate);
        connect(view, &ViewState::searchActiveChanged, this, [this] {
            if (!renderers.isEmpty() || !formulas.isEmpty()) invalidate();
        });
        connect(view, &ViewState::searchChanged, this, &DocumentSurface::refreshHighlights);
        connect(view, &ViewState::presentationReset, this, [this] {
            if (view->document() &&
                !view->document()->markdown().startsWith(view->document()->snapshot()->source))
                emit retireControls();
        });
        connect(view, &ViewState::publicationStarting, this, [this](bool retained) {
            if (!retained)
            {
                positions.clear();
                headers.clear();
                renderers.clear();
                indicators.clear();
                tokens.clear();
            }
            invalidate();
        });
        connect(view, &ViewState::selectionViewportChanged, this, &DocumentSurface::invalidate);
        connect(view, &ViewState::codeBlockSettingsChanged, this, &DocumentSurface::invalidate);
        connect(view, &ViewState::styleChanged, this, &DocumentSurface::watchStyle);
        connect(view, &ViewState::picturesChanged, this, [this] {
            // Revocation must retire visible pixels even if no new decode succeeds.
            picturesStale = view->m_resources.images().isEmpty();
            invalidate();
        });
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
            if (property.hasNotifySignal() &&
                property.notifySignal() != QMetaMethod::fromSignal(&MarkdownStyle::selectionBackgroundColorChanged))
                watches.append(connect(object, property.notifySignal(), this, slot, Qt::UniqueConnection));
        }
    };
    auto s = view->style();
    selectionColor = s->selectionBackgroundColor();
    watches.append(connect(s, &MarkdownStyle::selectionBackgroundColorChanged, this, [this, s] {
        selectionColor = s->selectionBackgroundColor();
        update();
    }));
    auto h = s->headings();
    watch(s);
    watch(s->math());
    watch(s->inlineCode());
    watch(s->codeBlock());
    watch(s->table());
    for (auto heading : {h->h1(), h->h2(), h->h3(), h->h4(), h->h5(), h->h6()})
        watch(heading);
    invalidate();
}
void DocumentSurface::cancelMath()
{
    for (const auto &job : std::as_const(formulas))
        if (job.cancellation) *job.cancellation = true;
    formulas.clear();
    formulaKey.clear();
}
void DocumentSurface::addMath(LayoutRequest &r)
{
    const bool display = view->mathEnabled(), inlines = view->inlineMathEnabled();
    if ((!display && !inlines) || !mathAvailable())
    {
        cancelMath();
        return;
    }
    const auto math = view->style()->math();
    const auto color = math->color();
    QByteArray key;
    QDataStream out(&key, QIODevice::WriteOnly);
    out << r.document->documentId << r.document->revision << registeredMath << color << math->scale()
        << r.style.body;
    for (const auto &font : r.style.headings)
        out << font;
    if (key != formulaKey)
    {
        cancelMath();
        formulaKey = key;
        auto schedule = [&](int offset, quint64 id, const QString &source, QFont font) {
            const qreal size = QFontInfo(font).pixelSize() * math->scale();
            FormulaRequest job;
            job.displayId = id;
            job.cancellation = requestMath(this, source, size, color, id ? MathMode::Display : MathMode::Text,
                                           [this, offset](auto recording) {
                                               if (!recording) return;
                                               formulas[offset].result = std::move(recording);
                                               invalidate();
                                           });
            if (job.cancellation) formulas.insert(offset, job);
        };
        auto visit = [&](auto &self, const auto &blocks) -> void {
            for (const auto &b : blocks)
            {
                if (display && b.kind == PresentationKind::CodeBlock &&
                    (b.displayMath || (!registeredMath && b.codeFenced && b.language == QStringLiteral("math"))))
                    schedule(b.selectionOffset, b.identity, b.text, r.style.body);
                if (inlines)
                {
                    auto font =
                        b.kind == PresentationKind::Heading ? r.style.headings[b.level - 1] : r.style.body;
                    for (const auto &span : b.formulas)
                        schedule(b.selectionOffset + span.start, 0, b.text.mid(span.start, span.length),
                                 font);
                }
                self(self, b.children);
            }
        };
        visit(visit, r.document->presentation.blocks);
    }
    if (view->searchActive()) return;
    for (auto it = formulas.cbegin(); it != formulas.cend(); ++it)
    {
        if (!it->result) continue;
        r.recordings.insert(it.key(), it->result);
        if (it->displayId) r.objects.insert(it->displayId, it->result->size);
        else r.formulas.insert(it.key(), it->result->size);
    }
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
    if (!dirty && scale == dpr && visibleRect == rect && lastWidth == width()) {
        if (frame && screenOrigin != mapToGlobal(snap)) updateAccessibility();
        return;
    }
    dirty = false;
    scale = dpr;
    visibleRect = rect;
    lastWidth = width();
    LayoutRequest r;
    r.generation = ++serial;
    r.document = view->document() ? view->document()->snapshot() : nullptr;
    if (width() <= 0 || !r.document) {
        cancelMath();
        frame.reset();
        updateAccessibility();
        layout.request({});
        emit controlsChanged();
        update();
        emit statusChanged();
        return;
    }
    r.range = view->navigationRange();
    r.linkId = pendingLink;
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
    if (auto screen = window()->screen()) s.logicalDpi = screen->logicalDotsPerInch();
    s.replaceBullet = replaceBullet;
    s.wrap = view->codeBlockWrapEnabled();
    s.numbers = view->codeBlockLineNumbersVisible();
    s.limit = view->codeBlockHeightLimitEnabled();
    s.codeViewport = view->codeBlockViewportHeight();
    s.ratio = view->codeBlockHeightRatio();
    s.minimumLines = view->codeBlockMinimumLines();
    s.maximumLines = view->codeBlockMaximumLines();
    r.tokens = tokens;
    if (!tokens.isEmpty())
        for (int i = 0; i < int(r.theme.size()); ++i)
            r.theme[i] = view->syntaxTheme()->color(i);
    r.actions = headers;
    r.indicators = indicators;
    if (!view->selectionEnabled() && !view->searchActive()) r.renderers = renderers;
    r.interactive = true;
    r.positions = positions;
    view->addPictures(r);
    addMath(r);
    layout.request(std::move(r));
    emit statusChanged();
}
} // namespace QMarkdownPrivate
