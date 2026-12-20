#include "documentsurface.h"
#include <QAccessibleObject>
#include <QCoreApplication>
#include <QQuickWindow>

using namespace QMarkdownPrivate;
namespace
{
class SurfaceAccessible : public QAccessibleObject, public QAccessibleActionInterface
{
  public:
    SurfaceAccessible(DocumentSurface *item, int row = -1)
        : QAccessibleObject(row < 0 ? item : new QObject(item)), surface(item), index(row)
    {
    }
    QPointer<DocumentSurface> surface;
    int index;
    bool isValid() const override
    {
        return surface && object() &&
               (index < 0 ||
                (index < surface->semantics.size() && surface->semantics.at(index).object == object()));
    }
    QWindow *window() const override
    {
        return surface ? surface->window() : nullptr;
    }
    QAccessibleInterface *parent() const override
    {
        if (!surface) return nullptr;
        if (index >= 0) return QAccessible::queryAccessibleInterface(surface);
        for (auto item = surface->parentItem(); item; item = item->parentItem())
        {
            auto parent = QAccessible::queryAccessibleInterface(item);
            if (parent && parent->indexOfChild(this) >= 0) return parent;
        }
        return QAccessible::queryAccessibleInterface(window());
    }
    int childCount() const override
    {
        return index < 0 && surface ? surface->semantics.size() : 0;
    }
    QAccessibleInterface *child(int row) const override
    {
        if (row < 0 || row >= childCount()) return nullptr;
        auto &entry = surface->semantics[row];
        if (entry.object) return QAccessible::queryAccessibleInterface(entry.object);
        auto node = new SurfaceAccessible(surface, row);
        entry.object = node->object();
        QAccessible::registerAccessibleInterface(node);
        QAccessibleEvent event(entry.object, QAccessible::ObjectCreated);
        QAccessible::updateAccessibility(&event);
        return node;
    }
    int indexOfChild(const QAccessibleInterface *other) const override
    {
        auto node = dynamic_cast<const SurfaceAccessible *>(other);
        return index < 0 && node && node->surface == surface && node->isValid() ? node->index : -1;
    }
    QAccessibleInterface *focusChild() const override
    {
        return surface ? child(surface->focusedRow) : nullptr;
    }
    QAccessibleInterface *childAt(int x, int y) const override
    {
        if (!surface || index >= 0 || !window()) return nullptr;
        const auto local = surface->mapFromGlobal(QPointF(x, y));
        const int id = surface->linkAt(surface, local);
        if (id >= 0) return child(surface->linkRows.value(id, -1));
        for (int row : std::as_const(surface->visibleRows))
            if (surface->semantics.at(row).id < 0 && surface->semantics.at(row).screen.contains(x, y))
                return child(row);
        return nullptr;
    }
    QRect rect() const override
    {
        if (!isValid() || !window() || !surface->isVisible()) return {};
        if (index >= 0) return surface->semantics.at(index).screen;
        return QRectF(surface->mapToGlobal(QPointF()), surface->size()).toAlignedRect();
    }
    QAccessible::Role role() const override
    {
        return index < 0   ? QAccessible::Document
               : isValid() ? surface->semantics.at(index).role
                           : QAccessible::NoRole;
    }
    QAccessible::State state() const override
    {
        QAccessible::State result;
        if (!isValid())
        {
            result.invalid = true;
            return result;
        }
        result.disabled = !surface->isEnabled();
        result.invisible = !surface->isVisible();
        result.offscreen = rect().isEmpty();
        if (role() == QAccessible::Link)
        {
            result.focusable = surface->activeFocusOnTab();
            result.focused = index == surface->focusedRow;
        }
        else if (role() == QAccessible::CheckBox)
        {
            result.checkable = result.readOnly = true;
            result.checked = surface->semantics.at(index).checked;
        }
        return result;
    }
    QString text(QAccessible::Text kind) const override
    {
        if (index < 0 || !isValid()) return {};
        const auto &entry = surface->semantics.at(index);
        if (kind == QAccessible::Name) return entry.name;
        if (kind == QAccessible::Value) return entry.value;
        if (kind == QAccessible::Description && role() == QAccessible::CheckBox)
            return QCoreApplication::translate("TaskIndicatorHost", "Read-only Markdown task");
        return {};
    }
    void *interface_cast(QAccessible::InterfaceType type) override
    {
        if (type == QAccessible::ActionInterface && role() == QAccessible::Link)
            return static_cast<QAccessibleActionInterface *>(this);
        return QAccessibleObject::interface_cast(type);
    }
    QStringList actionNames() const override
    {
        return {pressAction()};
    }
    void doAction(const QString &name) override
    {
        if (name == pressAction() && role() == QAccessible::Link && surface->coordinator())
            surface->coordinator()->linkController()->press(surface->semantics.at(index).id);
    }
    QStringList keyBindingsForAction(const QString &name) const override
    {
        return name == pressAction() && state().focusable ? QStringList{"Enter"} : QStringList{};
    }
};
} // namespace
void registerSurfaceAccessibility()
{
    QAccessible::installFactory([](const QString &, QObject *object) -> QAccessibleInterface * {
        if (auto item = qobject_cast<DocumentSurface *>(object)) return new SurfaceAccessible(item);
        return nullptr;
    });
}

DocumentSurface::~DocumentSurface()
{
    cancelMath();
    retireAccessibility();
}

void DocumentSurface::retireAccessibility()
{
    for (auto &entry : semantics)
    {
        if (!entry.object) continue;
        QAccessibleEvent event(entry.object, QAccessible::ObjectDestroyed);
        QAccessible::updateAccessibility(&event);
        entry.object->deleteLater();
    }
    semantics.clear();
    visibleRows.clear();
    linkRows.clear();
    textRows.clear();
    taskRows.clear();
    focusedRow = -1;
}

void DocumentSurface::rebuildAccessibility(const QVector<PresentationBlock> &blocks)
{
    retireAccessibility();
    auto collect = [&](auto &&self, const auto &values) -> void {
        for (const auto &block : values)
        {
            if (block.taskState != TaskState::Ordinary)
            {
                const bool checked = block.taskState == TaskState::Checked;
                taskRows.insert(block.selectionOffset, semantics.size());
                semantics.append({QAccessible::CheckBox,
                                  QCoreApplication::translate("TaskIndicatorHost",
                                                              checked ? "Completed task" : "Incomplete task"),
                                  {},
                                  -1,
                                  block.selectionOffset,
                                  checked});
            }
            if (!block.text.isEmpty())
            {
                textRows.insert(block.selectionOffset, semantics.size());
                semantics.append({QAccessible::StaticText, block.text, {}, -1, block.selectionOffset});
            }
            for (const auto &link : block.logicalLinks)
            {
                const auto &catalog = view->linkController()->catalog;
                const auto entry = catalog.constFind(link.logicalId);
                if (entry == catalog.cend()) continue;
                linkRows.insert(link.logicalId, semantics.size());
                semantics.append({QAccessible::Link, entry->label.isEmpty() ? entry->destination : entry->label,
                                  entry->destination, link.logicalId});
            }
            self(self, block.children);
        }
    };
    collect(collect, blocks);
    QAccessibleEvent event(this, QAccessible::ObjectReorder);
    QAccessible::updateAccessibility(&event);
}
void DocumentSurface::notifyFocus()
{
    const int next = view ? linkRows.value(view->linkController()->focusedId(), -1) : -1;
    if (next == focusedRow) return;
    const int previous = std::exchange(focusedRow, next);
    auto parent = QAccessible::queryAccessibleInterface(this);
    if (!parent) return;
    for (int row : {previous, next})
    {
        if (row < 0) continue;
        auto node = parent->child(row);
        if (!node) continue;
        QAccessible::State change;
        change.focused = true;
        QAccessibleStateChangeEvent state(node->object(), change);
        QAccessible::updateAccessibility(&state);
        if (row == next)
        {
            QAccessibleEvent event(node->object(), QAccessible::Focus);
            QAccessible::updateAccessibility(&event);
        }
    }
}
void DocumentSurface::updateAccessibility()
{
    screenOrigin = mapToGlobal(snap);
    QHash<int, QRectF> bounds;
    if (frame && !visibleRect.isEmpty())
    {
        for (const auto &block : frame->blocks)
        {
            if (!block.taskRect.isEmpty()) bounds[taskRows.value(block.start, -1)] = block.taskRect;
            if (!block.selectable.isEmpty()) bounds[textRows.value(block.start, -1)] |= block.selectable;
        }
        for (auto it = frame->fragments.cbegin(); it != frame->fragments.cend(); ++it)
            for (const auto &rect : it.value())
                bounds[linkRows.value(it.key(), -1)] |= rect;
    }
    for (int row : std::as_const(visibleRows))
        if (!bounds.contains(row)) bounds.insert(row, {});
    visibleRows.clear();
    for (auto it = bounds.cbegin(); it != bounds.cend(); ++it)
    {
        if (it.key() < 0) continue;
        auto &entry = semantics[it.key()];
        auto rect = it.value().translated(snap);
        QRect screen;
        if (rect.intersects(visibleRect))
        {
            visibleRows.insert(it.key());
            screen = QRectF(mapToGlobal(rect.topLeft()), rect.size()).toAlignedRect();
        }
        if (screen == entry.screen) continue;
        entry.screen = screen;
        if (entry.object)
        {
            QAccessibleEvent event(entry.object, QAccessible::LocationChanged);
            QAccessible::updateAccessibility(&event);
        }
    }
}
