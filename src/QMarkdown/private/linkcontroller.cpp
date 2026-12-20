#include "linkcontroller.h"
#include "viewstate.h"
#include "documentsurface.h"

LinkController::LinkController(ViewState *state) : QObject(state), m_state(state) {}
int LinkController::focusedId() const
{
    return m_enabled ? m_current : -1;
}
void LinkController::setEnabled(bool value)
{
    if (m_enabled == value) return;
    m_enabled = value;
    if (auto surface = m_state->m_surface.data()) {
        if (!value) surface->setFocus(false);
        surface->setActiveFocusOnTab(value && !catalog.isEmpty());
    }
    emit focusChanged();
    emit enabledChanged();
}
void LinkController::setColor(const QColor &value)
{
    if (m_color == value) return;
    m_color = value;
    emit colorChanged();
}
void LinkController::invalidate()
{
    catalog.clear();
    leave();
    if (m_state->m_surface) m_state->m_surface->setFocus(false);
}
void LinkController::reconcile(const QHash<int, int> &identities)
{
    m_current = identities.value(m_current, -1);
    if (m_current < 0 && m_state->m_surface) m_state->m_surface->setFocus(false);
}
void LinkController::rebuildCatalog()
{
    catalog.clear();
    auto collect = [&](auto &&self, const auto &blocks) -> void {
        for (const auto &block : blocks) {
            for (const auto &link : block.logicalLinks) {
                if (!link.length && !link.backlink) {
                    bool loaded = false;
                    for (const auto &image : block.images)
                        if (image.logicalId == link.logicalId && image.linked &&
                            m_state->m_resources.images().contains(
                                m_state->m_baseUrl.resolved(QUrl(image.destination)).adjusted(QUrl::RemoveFragment)))
                            loaded = true;
                    if (!loaded) continue;
                }
                auto entry = catalog.insert(link.logicalId, link);
                entry->start += block.selectionOffset;
                if (link.noteNumber) entry->destination = m_state->m_footnoteDestinations.value(link.logicalId);
            }
            self(self, block.children);
        }
    };
    collect(collect, m_state->m_presentationBlocks);
    if (auto surface = m_state->m_surface.data()) {
        surface->setActiveFocusOnTab(m_enabled && !catalog.isEmpty());
        if (!catalog.contains(m_current)) surface->setFocus(false);
        surface->rebuildAccessibility(m_state->m_presentationBlocks);
    }
    emit focusChanged();
}
void LinkController::press(int id)
{
    auto surface = m_state->m_surface.data();
    const auto doc = m_state->document();
    if (surface && surface->isVisible() && surface->isEnabled() && catalog.contains(id) && doc &&
        doc->markdown().startsWith(doc->snapshot()->source))
        emit m_state->selectionLinkActivated(catalog.value(id).destination);
}
void LinkController::leave()
{
    m_current = -1;
    emit focusChanged();
}
void LinkController::enter(bool reverse, int id)
{
    if (!m_enabled || catalog.isEmpty()) return;
    m_current = catalog.contains(id) ? id : (reverse ? catalog.lastKey() : catalog.firstKey());
    emit focusChanged();
    if (m_state->m_surface) m_state->m_surface->revealLink(m_current);
}
bool LinkController::advance(bool reverse)
{
    auto it = catalog.constFind(focusedId());
    if (it == catalog.cend()) return false;
    if (reverse) {
        if (it == catalog.cbegin()) return false;
        --it;
    } else if (++it == catalog.cend()) return false;
    m_current = it.key();
    emit focusChanged();
    if (m_state->m_surface) m_state->m_surface->revealLink(m_current);
    return true;
}
