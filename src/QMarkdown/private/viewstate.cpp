#include "documentsurface.h"
#include "viewstate.h"
#include "selectionregistration.h"
#include "taskindicatoritem.h"
#include <QCoreApplication>
#include <QEvent>
#include "sourcewheelarea.h"
#include <QQmlComponent>
#include <QQmlEngine>
#include <QQmlContext>
#include <QMetaProperty>
#include <QGuiApplication>
#include <QQuickWindow>
#include <QStyleHints>
#include <QTextBoundaryFinder>
#include <QSet>
#include <algorithm>
#include <limits>
#include <tuple>
#include <QtQml/qqml.h>

namespace {
auto optionFlags(const QMarkdownPrivate::ParseOptions &options)
{
    return std::make_tuple(options.taskLists, options.strikethrough, options.extendedAutolinks,
                           options.tables, options.tagFilter, options.math, options.inlineMath, options.footnotes);
}

constexpr int selectionScrollInterval = 16;
constexpr qint64 selectionMaximumTick = 50;
constexpr qreal selectionEdgeDistance = 32;
constexpr qreal selectionMaximumSpeed = 600;
}

namespace {
bool retainsSemanticPrefix(const QMarkdownPrivate::PresentationBlock &before,
    const QMarkdownPrivate::PresentationBlock &after)
{
    if (!before.children.isEmpty() || !after.children.isEmpty()
        || before.text.isEmpty() || !after.text.startsWith(before.text)) return false;
    auto prefix = after;
    prefix.text = before.text;
    const int length = before.text.size();
    auto clip = [length](auto &spans) {
        for (int i = spans.size() - 1; i >= 0; --i) {
            if (spans[i].start >= length) spans.removeAt(i);
            else spans[i].length = qMin(spans[i].length, length - spans[i].start);
        }
    };
    clip(prefix.ranges); clip(prefix.links); clip(prefix.logicalLinks); clip(prefix.images);
    clip(prefix.codes); clip(prefix.formulas); clip(prefix.references);
    return before == prefix;
}
}

ViewState::ViewState(QObject *parent)
    : QObject(parent), m_linkController(new LinkController(this)), m_resources(this), m_default(this), m_style(&m_default)
{
    m_linkTimer.setSingleShot(true);
    connect(&m_linkTimer, &QTimer::timeout, this, [this] {
        const auto link = m_pressedLink;
        m_pressedLink = {};
        if (!m_selectionEnabled || !link.isValid()) return;
        m_linkController->press(link.toInt());
    });
    m_scrollTimer.setInterval(selectionScrollInterval);
    connect(&m_scrollTimer, &QTimer::timeout, this, &ViewState::scrollSelection);
    connect(&m_resources, &ResourceController::changed, this, [this] {
        emit picturesChanged();
        m_linkController->rebuildCatalog();
    });
    m_local = new MarkdownDocument(this);
    setDocument(m_local);
}
void ViewState::addPictures(QMarkdownPrivate::LayoutRequest &request) const
{
    const auto &images = m_resources.images();
    if (images.isEmpty()) return;
    auto collect = [&](auto &self, const auto &blocks) -> void {
        for (const auto &block : blocks) {
            for (const auto &span : block.images) {
                const auto url = m_baseUrl.resolved(QUrl(span.destination)).adjusted(QUrl::RemoveFragment);
                const auto image = images.value(url);
                if (image.isNull()) continue;
                const int offset = block.selectionOffset + span.start;
                request.images.insert(offset, image.size());
                request.pictures.insert(offset, image);
            }
            self(self, block.children);
        }
    };
    collect(collect, request.document->presentation.blocks);
}
void ViewState::setDocument(MarkdownDocument *document)
{
    if (!document) document = m_local;
    if (m_document == document) return;
    if (m_document) disconnect(m_document, nullptr, this, nullptr);
    m_document = document;
    m_documentSnapshot.reset();
    QPointer<ViewState> guard(this);
    if (document) {
        connect(document, &MarkdownDocument::publicationChanged, this, &ViewState::syncDocument);
        connect(document, &MarkdownDocument::baseUrlChanged, this, [this] { setBaseUrl(m_document->baseUrl()); });
        connect(document, &MarkdownDocument::resourcePolicyChanged, this, [this] { setResourcePolicy(m_document->resourcePolicy()); });
        connect(document, &QObject::destroyed, this, [this] { setDocument(nullptr); });
        connect(document, &MarkdownDocument::markdownChanged, this, &ViewState::syncInputs);
        connect(document, &MarkdownDocument::optionsChanged, this, [this] {
            // Invalidate actions immediately, even if the source string is unchanged.
            QPointer<ViewState> guard(this);
            if (optionFlags(m_document->effectiveOptions()) != optionFlags(m_parsedOptions))
                invalidateInput();
            if (guard) syncInputs();
        });
        connect(document, &MarkdownDocument::streamingEnabledChanged, this, &ViewState::syncInputs);
        // Adopt the URL and authorization together before starting any requests.
        const bool urlChanged = m_baseUrl != document->baseUrl();
        const bool policyChanged = m_policy != document->resourcePolicy();
        m_baseUrl = document->baseUrl();
        bindPolicy(document->resourcePolicy());
        syncInputs();
        if (!guard || m_document != document) return;
        if (urlChanged) emit baseUrlChanged();
        if (!guard || m_document != document) return;
        if (policyChanged) emit resourcePolicyChanged();
        if (!guard || m_document != document) return;
        syncDocument();
    }
    if (guard && m_document == document) emit documentChanged();
}
void ViewState::invalidateInput()
{
    // A finished decode may already be queued ahead of the replacement parse.
    // Retire its generation synchronously when accepting incompatible input.
    m_obsoleteInput = true;
    m_resources.cancel();
    cancelSelectionGesture();
    QPointer<ViewState> guard(this);
    m_linkController->invalidate();
    if (guard) emit presentationReset();
}
void ViewState::syncDocument()
{
    if (!m_document) return;
    const auto snapshot = m_document->snapshot();
    if (snapshot == m_documentSnapshot) {
        if (!m_document->markdown().startsWith(snapshot->source))
            invalidateInput();
        return;
    }
    m_reconcilePublication = !m_obsoleteInput && m_documentSnapshot && !m_documentSnapshot->source.isEmpty()
        && snapshot->source.startsWith(m_documentSnapshot->source);
    m_obsoleteInput = false;
    m_documentSnapshot = snapshot;
    m_sourceChanged = true;
    ++m_sourceRevision;
    publishDocument();
}
bool ViewState::rejectSharedWrite(const char *name) const
{
    if (!m_document || m_document == m_local) return false;
    qWarning("QMarkdown: %s is owned by the attached MarkdownDocument", name);
    return true;
}
void ViewState::syncInputs()
{
    QPointer<ViewState> guard(this);
    auto *document = m_document.data();
    auto update = [&](auto member, auto getter, auto notify) {
        if (!guard || !document || document != m_document) return;
        auto &field = this->*member;
        const auto value = (document->*getter)();
        if (field == value) return;
        field = value;
        emit (this->*notify)();
    };
    update(&ViewState::m_markdown, &MarkdownDocument::markdown, &ViewState::markdownChanged);
    update(&ViewState::m_streamingEnabled, &MarkdownDocument::streamingEnabled, &ViewState::streamingEnabledChanged);
    update(&ViewState::m_gfmEnabled, &MarkdownDocument::gfmEnabled, &ViewState::gfmEnabledChanged);
    update(&ViewState::m_taskListsEnabled, &MarkdownDocument::taskListsEnabled, &ViewState::taskListsEnabledChanged);
    update(&ViewState::m_strikethroughEnabled, &MarkdownDocument::strikethroughEnabled, &ViewState::strikethroughEnabledChanged);
    update(&ViewState::m_extendedAutolinksEnabled, &MarkdownDocument::extendedAutolinksEnabled, &ViewState::extendedAutolinksEnabledChanged);
    update(&ViewState::m_tablesEnabled, &MarkdownDocument::tablesEnabled, &ViewState::tablesEnabledChanged);
    update(&ViewState::m_tagFilterEnabled, &MarkdownDocument::tagFilterEnabled, &ViewState::tagFilterEnabledChanged);
    update(&ViewState::m_footnotesEnabled, &MarkdownDocument::footnotesEnabled, &ViewState::footnotesEnabledChanged);
    update(&ViewState::m_mathEnabled, &MarkdownDocument::mathEnabled, &ViewState::mathEnabledChanged);
    update(&ViewState::m_inlineMathEnabled, &MarkdownDocument::inlineMathEnabled, &ViewState::inlineMathEnabledChanged);
}
void ViewState::setBaseUrl(const QUrl &value) {
    if (m_document && value != m_document->baseUrl()) {
        if (!rejectSharedWrite("baseUrl")) m_local->setBaseUrl(value);
        return;
    }
    if (m_baseUrl == value) return;
    m_baseUrl = value; reloadResources(); emit baseUrlChanged();
}
void ViewState::setResourcePolicy(MarkdownResourcePolicy *value) {
    if (!value) { resetResourcePolicy(); return; }
    if (m_document && value != m_document->resourcePolicy()) {
        if (!rejectSharedWrite("resourcePolicy")) m_local->setResourcePolicy(value);
        return;
    }
    if (m_policy == value) return;
    bindPolicy(value);
    reloadResources(); emit resourcePolicyChanged();
}
void ViewState::bindPolicy(MarkdownResourcePolicy *value)
{
    disconnect(m_policyChanged);
    m_policy = value;
    m_policyChanged = connect(value, &MarkdownResourcePolicy::changed, this, &ViewState::reloadResources);
}
void ViewState::resetResourcePolicy() {
    if (rejectSharedWrite("resourcePolicy")) return;
    m_local->setResourcePolicy(nullptr);
}
void ViewState::reloadResources()
{
    if (m_obsoleteInput) return;
    m_linkTimer.stop();
    m_pressedLink = {};
    m_clickElapsed.invalidate();
    if (m_pendingPublication) { m_restartResources = true; return; }
    m_resources.restart(m_sourceBlocks, m_baseUrl, *m_policy);
    emit picturesChanged();
}
void ViewState::publishDocument()
{
    if (m_publishing) { m_pendingPublication = true; return; }
    m_pendingPublication = false;
    m_publishing = true;
    QPointer<ViewState> guard(this);
    const auto revision = m_sourceRevision;
    const bool reconcile = m_reconcilePublication;
    const bool restartResources = std::exchange(m_restartResources, false);
    m_reconcilePublication = false;
    const auto oldBlocks = m_presentationBlocks;
    const auto oldProjection = m_projection;
    const int oldAnchor = m_anchor, oldActive = m_active;
    const int oldMatch = m_currentMatch >= 0 && m_currentMatch < m_matches.size() ? m_matches[m_currentMatch].start : -1;
    const auto snapshot = m_documentSnapshot;
    const auto options = snapshot->options;
    const bool optionsChanged = optionFlags(options) != optionFlags(m_parsedOptions);
    const bool retaining = reconcile && !optionsChanged;
    const bool semanticChange = optionsChanged || m_sourceChanged;
    if (!retaining && semanticChange) clearSelection();
    if (!guard) return;
    m_sourceChanged = false;
    m_parsedOptions = options;
    m_sourceBlocks = snapshot->blocks;
    auto presentation = snapshot->presentation;
    m_selectionUnits.clear();
    auto collect = [this](auto &&self, const auto &blocks) -> void {
        using Kind = QMarkdownPrivate::PresentationKind;
        for (const auto &block : blocks) {
            if (block.kind == Kind::Paragraph || block.kind == Kind::Heading
                || block.kind == Kind::TableCell || block.kind == Kind::CodeBlock || block.kind == Kind::HtmlBlock)
                m_selectionUnits.append({block.selectionOffset, block.selectionOffset + block.selectionLength,
                    block.kind == Kind::CodeBlock || block.kind == Kind::HtmlBlock});
            self(self, block.children);
        }
    };
    collect(collect, presentation.blocks);
    // Only equal semantic blocks can anchor reading state. Match equal edges and
    // recurse through compatible changed containers, using their projected ranges.
    struct RetainedRange { int start, length, next; };
    QVector<RetainedRange> retained;
    QHash<int, int> retainedLinks;
    auto mapBlocks = [&](auto &&self, const auto &before, const auto &after) -> void {
        int prefix = 0;
        auto match = [&](const auto &a, const auto &b) {
            if ((a == b || retainsSemanticPrefix(a, b)) && a.selectionLength > 0)
                retained.append({a.selectionOffset, a.selectionLength, b.selectionOffset});
            if (a.kind == b.kind) {
                for (const auto &oldLink : a.logicalLinks)
                    for (const auto &newLink : b.logicalLinks)
                        if (oldLink == newLink || (oldLink.noteNumber &&
                            oldLink.noteNumber == newLink.noteNumber &&
                            oldLink.noteOccurrence == newLink.noteOccurrence && oldLink.backlink == newLink.backlink)) {
                            retainedLinks.insert(oldLink.logicalId, newLink.logicalId);
                            break;
                        }
                self(self, a.children, b.children);
            }
        };
        while (prefix < before.size() && prefix < after.size() && before[prefix] == after[prefix]) {
            match(before[prefix], after[prefix]); ++prefix;
        }
        int suffix = 0;
        while (suffix < before.size() - prefix && suffix < after.size() - prefix
            && before[before.size() - suffix - 1] == after[after.size() - suffix - 1]) {
            match(before[before.size() - suffix - 1], after[after.size() - suffix - 1]); ++suffix;
        }
        for (int i = prefix; i < qMin(before.size() - suffix, after.size() - suffix); ++i) match(before[i], after[i]);
    };
    if (retaining) mapBlocks(mapBlocks, oldBlocks, presentation.blocks);
    auto rebase = [&](int start, int end) {
        int delta = 0, covered = start;
        auto ranges = retained;
        std::sort(ranges.begin(), ranges.end(), [](auto a, auto b) { return a.start < b.start; });
        bool found = false;
        for (const auto &range : ranges) {
            if (range.start + range.length <= start || range.start >= end) continue;
            if (!found) { if (range.start > start) return -1; delta = range.next - range.start; found = true; }
            if (range.next - range.start != delta) return -1;
            if (range.start > covered && !oldProjection.mid(covered, range.start - covered).trimmed().isEmpty()) return -1;
            // Separators between retained blocks must also remain byte-for-byte equal.
            covered = qMax(covered, range.start + range.length);
        }
        if (!found || covered < end || presentation.text.mid(start + delta, end - start) != oldProjection.mid(start, end - start)) return -1;
        return start + delta;
    };
    const int selection = retaining && oldAnchor != oldActive ? rebase(qMin(oldAnchor, oldActive), qMax(oldAnchor, oldActive)) : -1;
    const int matchStart = retaining && oldMatch >= 0 ? rebase(oldMatch, oldMatch + m_searchQuery.size()) : -1;
    m_projection = std::move(presentation.text);
    m_presentationBlocks = std::move(presentation.blocks);
    if (semanticChange) {
        if (!retaining) m_linkController->invalidate();
        else m_linkController->reconcile(retainedLinks);
        if (!guard) return;
        m_targetStart = -1;
        rebuildHeadings();
        if (!guard) return;
        const bool pendingReveal = retaining && m_targetSearch && m_revealSource && matchStart >= 0;
        rebuildSearch(!retaining, matchStart);
        if (guard && pendingReveal && m_currentMatch >= 0) {
            m_targetStart = m_matches[m_currentMatch].start;
            m_targetLength = m_matches[m_currentMatch].length;
        }
    }
    if (!guard) return;
    if (retaining) {
        if (selection >= 0) {
            const int delta = selection - qMin(oldAnchor, oldActive);
            setSelection(oldAnchor + delta, oldActive + delta);
        } else clearSelection();
    }
    if (!guard) return;
    rebuildFootnoteFragments();
    emit publicationStarting(retaining);
    if (guard) {
        m_linkTimer.stop();
        m_pressedLink = {};
        m_clickElapsed.invalidate();
        emit presentationReset();
        if (guard) m_linkController->rebuildCatalog();
    }
    if (!guard) return;
    if (retaining) {
        if (restartResources || m_restartResources) m_resources.restart(m_sourceBlocks, m_baseUrl, *m_policy);
        else m_resources.reconcile(m_sourceBlocks, m_baseUrl);
    } else reloadResources();
    if (!guard) return;
    m_publishing = false;
    if (m_sourceRevision != revision || m_pendingPublication) {
        m_pendingPublication = true;
        publishDocument();
    }
}
void ViewState::setStreamingEnabled(bool value)
{
    if (m_streamingEnabled == value) return;
    if (rejectSharedWrite("streamingEnabled")) return;
    m_local->setStreamingEnabled(value);
}
void ViewState::appendMarkdown(const QString &chunk)
{
    if (chunk.isEmpty() || rejectSharedWrite("appendMarkdown")) return;
    m_local->appendMarkdown(chunk);
}
void ViewState::flushMarkdown()
{
    m_document->flushMarkdown();
}
void ViewState::setMarkdown(const QString &value)
{
    if (m_markdown == value) return;
    if (rejectSharedWrite("markdown")) return;
    m_local->setMarkdown(value);
}
void ViewState::setFootnotesEnabled(bool value)
{
    if (m_footnotesEnabled == value) return;
    if (rejectSharedWrite("footnotesEnabled")) return;
    m_local->setFootnotesEnabled(value);
}
void ViewState::setMathEnabled(bool value)
{
    if (m_mathEnabled == value) return;
    if (rejectSharedWrite("mathEnabled")) return;
    m_local->setMathEnabled(value);
}
void ViewState::setInlineMathEnabled(bool value)
{
    if (m_inlineMathEnabled == value) return;
    if (rejectSharedWrite("inlineMathEnabled")) return;
    m_local->setInlineMathEnabled(value);
}
void ViewState::setTaskListsEnabled(bool value)
{
    if (m_taskListsEnabled == value) return;
    if (rejectSharedWrite("taskListsEnabled")) return;
    m_local->setTaskListsEnabled(value);
}
void ViewState::setStrikethroughEnabled(bool value)
{
    if (m_strikethroughEnabled == value) return;
    if (rejectSharedWrite("strikethroughEnabled")) return;
    m_local->setStrikethroughEnabled(value);
}
void ViewState::setExtendedAutolinksEnabled(bool value)
{
    if (m_extendedAutolinksEnabled == value) return;
    if (rejectSharedWrite("extendedAutolinksEnabled")) return;
    m_local->setExtendedAutolinksEnabled(value);
}
void ViewState::setTablesEnabled(bool value)
{
    if (m_tablesEnabled == value) return;
    if (rejectSharedWrite("tablesEnabled")) return;
    m_local->setTablesEnabled(value);
}
void ViewState::setTagFilterEnabled(bool value)
{
    if (m_tagFilterEnabled == value) return;
    if (rejectSharedWrite("tagFilterEnabled")) return;
    m_local->setTagFilterEnabled(value);
}
void ViewState::setGfmEnabled(bool value)
{
    if (m_gfmEnabled == value) return;
    if (rejectSharedWrite("gfmEnabled")) return;
    m_local->setGfmEnabled(value);
}
void ViewState::setStyle(MarkdownStyle *value)
{
    if (!value) { resetStyle(); return; }
    if (m_style == value) return;
    disconnect(m_destroyed);
    m_style = value;
    if (value != &m_default)
        m_destroyed = connect(value, &QObject::destroyed, this, [this] { resetStyle(); });
    emit styleChanged();
}
void ViewState::resetStyle()
{
    m_default.restoreDefaults();
    setStyle(&m_default);
}

namespace {
void registerPrivateTypes()
{
    qmlRegisterType<QMarkdownPrivate::SyntaxRequest>("QMarkdown.Private", 1, 0, "SyntaxRequest");
    registerTaskIndicatorAccessibility();
    registerSurfaceAccessibility();
    qmlRegisterType<TaskIndicatorHostItem>("QMarkdown.Private", 1, 0, "TaskIndicatorHostItem");
    qmlRegisterType<SourceWheelArea>("QMarkdown.Private", 1, 0, "SourceWheelArea");
    qmlRegisterType<TaskIndicatorItem>("QMarkdown.Private", 1, 0, "TaskIndicatorItem");
    qmlRegisterType<SelectionRegistration>("QMarkdown.Private", 1, 0, "SelectionRegistration");
    qmlRegisterType<QMarkdownPrivate::DocumentSurface>("QMarkdown.Private", 1, 0, "DocumentSurface");
    qmlRegisterType<ViewState>("QMarkdown.Private", 1, 0, "ViewState");
}
}
Q_COREAPP_STARTUP_FUNCTION(registerPrivateTypes)

void ViewState::registerSourceViewport(QQuickItem *item)
{
    if (item) item->installEventFilter(this);
}
bool ViewState::eventFilter(QObject *watched, QEvent *event)
{
    // CodeSurface's SourceWheelArea owns source wheel movement. Native Flickable
    // otherwise consumes phased pixel events even at its boundary, preventing
    // the outer reader from receiving the unconsumed event.
    if (event->type() == QEvent::Wheel && watched->property("codeSourceViewport").toBool()) {
        event->ignore();
        return true;
    }
    return QObject::eventFilter(watched, event);
}

QObject *ViewState::createHostComponent(QQmlComponent *component, QQuickItem *parent, const QVariantMap &properties) const
{
    if (!component || !component->isReady() || !parent) return nullptr;
    QObject *object = component->beginCreate(component->creationContext() ? component->creationContext() : qmlContext(parent));
    if (!object) return nullptr;
    QQmlEngine::setObjectOwnership(object, QQmlEngine::JavaScriptOwnership);
    object->setParent(parent);
    if (auto *item = qobject_cast<QQuickItem *>(object)) item->setParentItem(parent);
    QVariantMap initial;
    for (auto it = properties.cbegin(); it != properties.cend(); ++it) {
        const int index = object->metaObject()->indexOfProperty(it.key().toUtf8());
        if (index >= 0 && object->metaObject()->property(index).isWritable()) initial.insert(it.key(), it.value());
    }
    component->setInitialProperties(object, initial);
    QPointer<QObject> guard(object);
    component->completeCreate();
    if (!guard) return nullptr;
    if (component->isError()) {
        for (const auto &error : component->errors()) qWarning().noquote() << error.toString();
        delete object; return nullptr;
    }
    return object;
}

QVariantMap ViewState::codeLanguageMetadata(const QString &language) const
{
    struct Language { const char *id; const char *name; };
    static const QHash<QString, Language> aliases = {
        {"c", {"c", "C"}}, {"h", {"c", "C"}},
        {"cpp", {"cpp", "C++"}}, {"c++", {"cpp", "C++"}}, {"cc", {"cpp", "C++"}},
        {"cxx", {"cpp", "C++"}}, {"hpp", {"cpp", "C++"}}, {"hxx", {"cpp", "C++"}},
        {"js", {"javascript", "JavaScript"}}, {"javascript", {"javascript", "JavaScript"}},
        {"jsx", {"jsx", "JavaScript React (JSX)"}},
        {"ts", {"typescript", "TypeScript"}}, {"typescript", {"typescript", "TypeScript"}},
        {"tsx", {"tsx", "TypeScript React (TSX)"}},
        {"py", {"python", "Python"}}, {"python", {"python", "Python"}},
        {"qml", {"qml", "QML"}}, {"sh", {"bash", "Bash"}}, {"bash", {"bash", "Bash"}},
        {"shell", {"bash", "Bash"}}, {"json", {"json", "JSON"}}
    };
    const auto it = aliases.constFind(language.toLower());
    return {{"languageId", it == aliases.cend() ? language : QString::fromLatin1(it->id)},
            {"languageName", it == aliases.cend() ? language : QString::fromLatin1(it->name)}};
}

bool ViewState::validCodeScrollBar(QObject *object) const
{
    if (!qobject_cast<QQuickItem *>(object)) return false;
    for (const char *name : {"orientation", "position", "size", "active", "requestPosition"}) {
        const int index = object->metaObject()->indexOfProperty(name);
        if (index < 0 || !object->metaObject()->property(index).isWritable()) return false;
    }
    return true;
}

bool ViewState::validFencedRenderer(QObject *object) const
{
    if (!qobject_cast<QQuickItem *>(object)) return false;
    const auto *meta = object->metaObject();
    for (const char *name : {"codeText", "infoString", "language", "markdownStyle"}) {
        const int index = meta->indexOfProperty(name);
        if (index < 0) return false;
        const auto property = meta->property(index);
        if (!property.isWritable()) return false;
        if (QByteArray(name) != "markdownStyle" && property.metaType() != QMetaType::fromType<QString>()) return false;
    }
    return object->property("markdownStyle").value<QObject *>() == m_style;
}

void ViewState::setSelectionEnabled(bool value)
{
    if (m_selectionEnabled == value) return;
    if (!value) clearSelection();
    m_selectionEnabled = value;
    emit selectionEnabledChanged();
}
void ViewState::setSelection(int anchor, int active)
{
    anchor = qBound(0, anchor, int(m_projection.size()));
    active = qBound(0, active, int(m_projection.size()));
    if (m_anchor == anchor && m_active == active) return;
    m_anchor = anchor; m_active = active;
    emit selectionChanged();
}
void ViewState::selectAll()
{
    if (!m_selectionEnabled) return;
    m_hasAnchor = true;
    setSelection(0, int(m_projection.size()));
}
void ViewState::clearSelection()
{
    cancelSelectionGesture();
    m_hasAnchor = false;
    setSelection(0, 0);
}
void ViewState::requestCopy()
{
    if (m_selectionEnabled && selectionStart() != selectionEnd()) emit copyRequested(selectedText());
}
void ViewState::registerSelectionItem(SelectionRegistration *registration)
{
    unregisterSelectionItem(registration);
    auto *item = registration->item();
    if (!item) return;
    m_selectionItems.append({registration, item, registration->kind()});
}
void ViewState::unregisterSelectionItem(SelectionRegistration *registration)
{
    m_selectionItems.removeIf([registration](const auto &entry) { return entry.registration == registration || !entry.item; });
}
bool ViewState::selectionExcluded(QQuickItem *view, QPointF point) const
{
    for (const auto &entry : m_selectionItems)
        if (entry.item && entry.kind == ActionSelection && entry.item->isVisible()
            && entry.item->contains(entry.item->mapFromItem(view, point))) return true;
    return false;
}
QQuickItem *ViewState::selectionItemAt(QQuickItem *view, QPointF point) const
{
    QQuickItem *nearest = nullptr;
    qreal distance = std::numeric_limits<qreal>::max();
    for (const auto &entry : m_selectionItems) {
        auto *item = entry.item.data();
        if (!item || entry.kind != TextSelection || !item->isVisible() || item->width() <= 0) continue;
        QRectF visible = item->mapRectToItem(view, item->boundingRect());
        for (auto *parent = item->parentItem(); parent; parent = parent->parentItem())
            if (parent->clip()) visible = visible.intersected(parent->mapRectToItem(view, parent->boundingRect()));
        if (visible.isEmpty()) continue;
        const auto p = point - visible.topLeft();
        const qreal dx = qMax(qreal(0), qMax(-p.x(), p.x() - visible.width()));
        const qreal dy = qMax(qreal(0), qMax(-p.y(), p.y() - visible.height()));
        const qreal d = dx * dx + dy * dy;
        if (d < distance) {
            nearest = item; distance = d;
        }
    }
    return nearest;
}
int ViewState::selectionPosition(QQuickItem *view, QPointF point) const
{
    return m_surface ? m_surface->hitTest(view, point).cursor : -1;
}
bool ViewState::beginSelection(QQuickItem *view, QPointF point, bool extend)
{
    if (!m_selectionEnabled || !view || selectionExcluded(view, point)) {
        cancelSelectionGesture();
        return false;
    }
    const int cursor = selectionPosition(view, point);
    if (cursor < 0) return false;
    observeSelectionWindow(view);
    m_gestureActive = true;
    m_linkTimer.stop();
    m_shiftClick = extend;
    m_dragging = false;
    const auto scene = view->mapToScene(point);
    const auto *hints = QGuiApplication::styleHints();
    const auto distance = scene - m_lastClickScene;
    const bool repeated = !extend && m_clickElapsed.isValid()
        && m_clickElapsed.elapsed() <= hints->mouseDoubleClickInterval()
        && qAbs(distance.x()) <= hints->mouseDoubleClickDistance()
        && qAbs(distance.y()) <= hints->mouseDoubleClickDistance();
    m_clickCount = repeated ? m_clickCount % 3 + 1 : 1;
    m_clickElapsed.start();
    m_lastClickScene = scene;
    m_granularity = extend ? 1 : m_clickCount;
    m_pressedLink = !extend && m_clickCount == 1 ? selectionLink(view, point) : QVariant();
    if (m_granularity > 1) {
        const auto unit = selectionUnitAt(view, point, m_granularity);
        m_unitStart = unit.first; m_unitEnd = unit.second;
        setSelection(m_unitStart, m_unitEnd);
    } else {
        setSelection(extend && m_hasAnchor ? m_anchor : cursor, cursor);
    }
    m_hasAnchor = true;
    return true;
}
void ViewState::extendSelection(QQuickItem *view, QPointF point)
{
    if (!m_selectionEnabled || !m_hasAnchor || !view) return;
    if (m_granularity == 1) {
        const int position = selectionPosition(view, point);
        if (position >= 0) setSelection(m_anchor, position);
    } else {
        const auto unit = selectionUnitAt(view, point, m_granularity);
        if (unit.first < 0) return;
        if (unit.first < m_unitStart) setSelection(m_unitEnd, unit.first);
        else setSelection(m_unitStart, qMax(m_unitEnd, unit.second));
    }
}
QPair<int, int> ViewState::selectionUnitAt(QQuickItem *view, QPointF point, int granularity) const
{
    if (!m_surface) return {-1, -1};
    const auto hit = m_surface->hitTest(view, point);
    if (hit.cursor < 0) return {-1, -1};
    if (hit.atomic && (!hit.image || granularity == 2)) return {hit.start, hit.start + hit.length};
    const int offset = hit.start, length = hit.length;
    int position = hit.character;
    // Empty image/cell ranges can share an offset with a preceding terminal
    // newline. Prefer the later semantic unit at such boundaries.
    for (auto it = m_selectionUnits.crbegin(); it != m_selectionUnits.crend(); ++it) {
        const auto &unit = *it;
        if (offset < unit.start || offset + length > unit.end) continue;
        position = qBound(unit.start, position, qMax(unit.start, unit.end - 1));
        if (granularity == 3) {
            if (!unit.lines) return {unit.start, unit.end};
            int start = position, end = position;
            while (start > unit.start && m_projection[start - 1] != u'\n') --start;
            while (end < unit.end && m_projection[end] != u'\n') ++end;
            if (end < unit.end) ++end;
            return {start, end};
        }
        if (unit.start == unit.end) return {unit.start, unit.end};
        const auto text = m_projection.mid(unit.start, unit.end - unit.start);
        const int local = position - unit.start;
        if (text[local].isSpace()) {
            int start = local, end = local + 1;
            while (start > 0 && text[start - 1].isSpace()) --start;
            while (end < text.size() && text[end].isSpace()) ++end;
            return {unit.start + start, unit.start + end};
        }
        QTextBoundaryFinder words(QTextBoundaryFinder::Word, text);
        words.toStart();
        int start = -1;
        do {
            const auto reasons = words.boundaryReasons();
            if (reasons & QTextBoundaryFinder::StartOfItem) start = words.position();
            if ((reasons & QTextBoundaryFinder::EndOfItem) && start >= 0
                && local >= start && local < words.position())
                return {unit.start + start, unit.start + words.position()};
        } while (words.toNextBoundary() >= 0);
        QTextBoundaryFinder graphemes(QTextBoundaryFinder::Grapheme, text);
        graphemes.setPosition(local);
        const int startGrapheme = graphemes.isAtBoundary() ? local : graphemes.toPreviousBoundary();
        graphemes.setPosition(local);
        const int endGrapheme = graphemes.toNextBoundary();
        return {unit.start + startGrapheme, unit.start + endGrapheme};
    }
    return {offset, offset + length};
}
void ViewState::observeSelectionWindow(QQuickItem *view)
{
    disconnect(m_windowActive); disconnect(m_windowChanged);
    m_windowChanged = connect(view, &QQuickItem::windowChanged, this, &ViewState::cancelSelectionGesture);
    if (auto *window = view->window())
        m_windowActive = connect(window, &QWindow::activeChanged, this, [this, window] {
            if (!window->isActive()) cancelSelectionGesture();
        });
}
void ViewState::finishSelectionTap(QQuickItem *view, QPointF point)
{
    if (!m_selectionEnabled || m_dragging || m_shiftClick || m_clickCount != 1) return;
    if (m_pressedLink.isValid() && selectionLink(view, point) == m_pressedLink)
        m_linkTimer.start(QGuiApplication::styleHints()->mouseDoubleClickInterval());
}
void ViewState::dragSelection(QQuickItem *view, QPointF point)
{
    if (!m_selectionEnabled || !m_hasAnchor || !m_gestureActive || !view) return;
    m_dragging = true;
    m_linkTimer.stop(); m_pressedLink = {};
    m_clickElapsed.invalidate();
    m_dragView = view;
    m_pointerScene = view->mapToScene(point);
    extendSelection(view, point);
    if (!m_scrollTimer.isActive()) {
        m_scrollElapsed.start(); m_scrollTimer.start();
    }
}
void ViewState::endSelectionDrag()
{
    m_scrollTimer.stop(); m_dragView = nullptr;
    m_gestureActive = false;
}
void ViewState::cancelSelectionGesture()
{
    endSelectionDrag();
    m_linkTimer.stop(); m_pressedLink = {};
    m_clickElapsed.invalidate(); m_clickCount = 0;
    m_granularity = 1; m_dragging = false;
}
void ViewState::setSelectionViewport(QQuickItem *item)
{
    if (m_selectionViewport == item) return;
    endSelectionDrag();
    disconnect(m_viewportDestroyed);
    m_selectionViewport = item;
    if (item) m_viewportDestroyed = connect(item, &QObject::destroyed, this, [this] {
        endSelectionDrag(); emit selectionViewportChanged();
    });
    emit selectionViewportChanged();
}
void ViewState::scrollSelection()
{
    if (!m_selectionEnabled || !m_dragView || !m_dragView->window()
        || (m_selectionViewport && m_selectionViewport->window() != m_dragView->window())) {
        endSelectionDrag(); return;
    }
    const qreal elapsed = qMin(selectionMaximumTick, m_scrollElapsed.restart()) / 1000.0;
    // A source viewport consumes edge movement before the outer reader.
    bool internalVertical = false;
    if (auto *item = selectionItemAt(m_dragView, m_dragView->mapFromScene(m_pointerScene))) {
        for (auto *parent = item; parent; parent = parent->parentItem()) {
            if (!parent->property("codeSourceViewport").toBool()) continue;
            const auto point = parent->mapFromScene(m_pointerScene);
            if (!parent->boundingRect().adjusted(-selectionEdgeDistance, -selectionEdgeDistance,
                    selectionEdgeDistance, selectionEdgeDistance).contains(point)) break;
            auto scrollAxis = [&](const char *offset, const char *extent, qreal coordinate, qreal span) {
                const qreal before = parent->property(offset).toReal();
                const qreal near = coordinate, far = span - coordinate;
                if (span <= 0 || qMin(near, far) >= selectionEdgeDistance || near == far) return false;
                const qreal speed = (near < far ? -1 : 1) * selectionMaximumSpeed * qBound(qreal(0),
                    (selectionEdgeDistance - qMin(near, far)) / selectionEdgeDistance, qreal(1));
                const qreal after = qBound(qreal(0), before + speed * elapsed,
                    qMax(qreal(0), parent->property(extent).toReal() - span));
                parent->setProperty(offset, after);
                return after != before;
            };
            const bool horizontal = scrollAxis("contentX", "contentWidth", point.x(), parent->width());
            internalVertical = scrollAxis("contentY", "contentHeight", point.y(), parent->height());
            if (horizontal || internalVertical) QMetaObject::invokeMethod(parent, "sourceReaderMoved");
            break;
        }
    }
    const qreal y = m_selectionViewport ? m_selectionViewport->mapFromScene(m_pointerScene).y() : 0;
    const qreal height = m_selectionViewport ? m_selectionViewport->height() : 0;
    const qreal top = y, bottom = height - y;
    qreal speed = 0;
    if (height > 0 && qMin(top, bottom) < selectionEdgeDistance && top != bottom)
        speed = (top < bottom ? -1 : 1) * selectionMaximumSpeed * qBound(qreal(0),
            (selectionEdgeDistance - qMin(top, bottom)) / selectionEdgeDistance, qreal(1));
    // Exhausting a source viewport does not make its edge an outer-reader edge.
    const qreal delta = speed * elapsed;
    if (!internalVertical && m_selectionViewport && delta != 0)
        emit selectionScrollRequested(delta);
    refreshDrag();
}
void ViewState::refreshDrag()
{
    // Hosts may synchronously remove the viewport or replace the source.
    if (m_dragView)
        extendSelection(m_dragView, m_dragView->mapFromScene(m_pointerScene));
}
QVariant ViewState::selectionLink(QQuickItem *view, QPointF point) const
{
    if (!view || selectionExcluded(view, point)) return {};
    const int id = m_surface ? m_surface->linkAt(view, point) : -1;
    return id < 0 ? QVariant() : QVariant(id);
}

void ViewState::setSearchActive(bool value)
{
    if (m_searchActive == value) return;
    m_searchActive = value;
    emit searchActiveChanged();
    rebuildSearch();
}
void ViewState::setSearchQuery(const QString &value)
{
    if (m_searchQuery == value) return;
    m_searchQuery = value;
    emit searchQueryChanged();
    rebuildSearch();
}
void ViewState::setSearchCaseSensitive(bool value)
{
    if (m_searchCaseSensitive == value) return;
    m_searchCaseSensitive = value;
    emit searchCaseSensitiveChanged();
    rebuildSearch();
}
int ViewState::searchMatchFor(int start, int end) const
{
    auto overlaps = [&](const ReaderRange &r) { return r.start < end && r.start + r.length > start; };
    if (m_currentMatch >= 0 && overlaps(m_matches[m_currentMatch])) return m_currentMatch;
    const auto it = std::lower_bound(m_matches.cbegin(), m_matches.cend(), start,
        [](const ReaderRange &r, int pos) { return r.start + r.length <= pos; });
    return it != m_matches.cend() && overlaps(*it) ? int(it - m_matches.cbegin()) : -1;
}
QVariantList ViewState::searchRangesFor(int offset, int length) const
{
    QVariantList result;
    if (length <= 0) return result;
    const qint64 end = qint64(offset) + length;
    auto it = std::lower_bound(m_matches.cbegin(), m_matches.cend(), qint64(offset),
        [](const ReaderRange &range, qint64 start) { return qint64(range.start) + range.length <= start; });
    for (; it != m_matches.cend() && it->start < end; ++it) {
        const qint64 start = qMax(qint64(offset), qint64(it->start));
        const qint64 clippedEnd = qMin(end, qint64(it->start) + it->length);
        result.append(QVariantMap{{"start", int(start - offset)}, {"length", int(clippedEnd - start)},
            {"current", it - m_matches.cbegin() == m_currentMatch}});
    }
    return result;
}
void ViewState::rebuildSearch(bool navigate, int retainedStart)
{
    if (m_targetSearch) m_targetStart = -1;
    m_matches.clear();
    if (m_searchActive && !m_searchQuery.isEmpty()) {
        const auto mode = m_searchCaseSensitive ? Qt::CaseSensitive : Qt::CaseInsensitive;
        int start = 0;
        while ((start = m_projection.indexOf(m_searchQuery, start, mode)) >= 0) {
            m_matches.append({start, int(m_searchQuery.size())});
            start += int(m_searchQuery.size());
        }
    }
    m_currentMatch = m_matches.isEmpty() ? -1 : 0;
    if (retainedStart >= 0)
        for (int i = 0; i < m_matches.size(); ++i)
            if (m_matches[i].start == retainedStart) { m_currentMatch = i; break; }
    if (++m_searchRevision == 0) ++m_searchRevision;
    QPointer<ViewState> guard(this);
    emit searchChanged();
    if (!guard) return;
    if (navigate && m_currentMatch >= 0) {
        m_targetSearch = true;
        m_revealSource = true;
        m_targetStart = m_matches[0].start;
        m_targetLength = m_matches[0].length;
        m_lastTarget = {};
        refreshNavigation();
    }
}
bool ViewState::advanceSearch(int direction)
{
    if (m_matches.isEmpty()) return false;
    m_currentMatch = (m_currentMatch + direction + m_matches.size()) % m_matches.size();
    m_revealSource = true;
    m_targetStart = m_matches[m_currentMatch].start;
    m_targetLength = m_matches[m_currentMatch].length;
    m_targetSearch = true;
    m_lastTarget = {};
    if (++m_searchRevision == 0) ++m_searchRevision;
    emit searchChanged();
    refreshNavigation();
    return true;
}
bool ViewState::searchNext() { return advanceSearch(1); }
bool ViewState::searchPrevious() { return advanceSearch(-1); }

void ViewState::rebuildHeadings()
{
    m_headings.clear(); m_headingRanges.clear();
    QSet<QString> used;
    auto collect = [this, &used](auto &&self, const auto &blocks) -> void {
        for (const auto &block : blocks) {
            if (block.kind == QMarkdownPrivate::PresentationKind::Heading) {
                QString base;
                bool space = false;
                for (char32_t ch : block.text.toLower().toUcs4()) {
                    const auto category = QChar::category(ch);
                    if (category >= QChar::Punctuation_Connector && category <= QChar::Punctuation_Other) continue;
                    if (QChar::isSpace(ch)) { space = !base.isEmpty(); continue; }
                    if (space) base += u'-';
                    space = false;
                    base += QString::fromUcs4(&ch, 1);
                }
                if (base.isEmpty()) base = QStringLiteral("section");
                QString id = base;
                for (int suffix = 1; used.contains(id); ++suffix) id = base + u'-' + QString::number(suffix);
                used.insert(id);
                m_headings.append(QVariantMap{{"level", block.level}, {"title", block.text}, {"fragmentId", id}});
                m_headingRanges.append({block.selectionOffset, block.selectionLength});
            }
            self(self, block.children);
        }
    };
    collect(collect, m_presentationBlocks);
    emit headingsChanged();
}
void ViewState::rebuildFootnoteFragments()
{
    m_footnoteFragments.clear();
    m_footnoteDestinations.clear();
    QSet<QString> used;
    for (const auto &heading : m_headings) used.insert(heading.toMap().value("fragmentId").toString());
    auto allocate = [&used](QString base) {
        QString id = base;
        for (int suffix = 1; used.contains(id); ++suffix) id = base + u'-' + QString::number(suffix);
        used.insert(id); return id;
    };
    QHash<int, QString> notes;
    QHash<QString, QString> references;
    auto key = [](int number, int occurrence) { return QString::number(number) + u':' + QString::number(occurrence); };
    auto collect = [&](auto &&self, const auto &blocks) -> void {
        for (const auto &block : blocks) {
            if (block.noteNumber) {
                const auto id = allocate(QStringLiteral("fn-%1").arg(block.noteNumber));
                notes[block.noteNumber] = id;
                const auto &body = block.children.first().children;
                const int start = body.isEmpty() ? block.selectionOffset : body.first().selectionOffset;
                const int length = body.isEmpty() ? 0 : qMin(1, body.first().selectionLength);
                m_footnoteFragments.insert(id, {start, length});
            }
            for (const auto &reference : block.references) {
                const auto id = allocate(QStringLiteral("fnref-%1-%2").arg(reference.number).arg(reference.occurrence));
                references[key(reference.number, reference.occurrence)] = id;
                m_footnoteFragments.insert(id, {block.selectionOffset + reference.start, reference.length});
            }
            self(self, block.children);
        }
    };
    collect(collect, m_presentationBlocks);
    if (notes.isEmpty()) return;
    // Keep the snapshot projection unchanged for retained-block comparisons.
    auto catalog = [&](auto &&self, const auto &blocks) -> void {
        for (const auto &block : blocks) {
            for (const auto &link : block.logicalLinks)
                if (link.noteNumber) m_footnoteDestinations.insert(link.logicalId, u'#' + (link.backlink
                    ? references.value(key(link.noteNumber, link.noteOccurrence)) : notes.value(link.noteNumber)));
            self(self, block.children);
        }
    };
    catalog(catalog, m_presentationBlocks);
}
bool ViewState::navigateToHeading(int index)
{
    m_targetStart = -1;
    if (index < 0 || index >= m_headingRanges.size()) return false;
    m_targetSearch = false;
    m_targetStart = m_headingRanges[index].start;
    m_targetLength = m_headingRanges[index].length;
    m_lastTarget = {};
    refreshNavigation();
    return true;
}
bool ViewState::navigateToFragment(const QString &fragment)
{
    m_targetStart = -1;
    if (!fragment.startsWith(u'#')) return false;
    const auto id = QUrl::fromPercentEncoding(fragment.mid(1).toUtf8());
    if (id.isEmpty()) return false;
    for (int i = 0; i < m_headings.size(); ++i)
        if (m_headings[i].toMap().value("fragmentId").toString() == id) return navigateToHeading(i);
    const auto target = m_footnoteFragments.constFind(id);
    if (target == m_footnoteFragments.cend()) return false;
    m_targetSearch = false; m_targetStart = target->first; m_targetLength = target->second;
    m_lastTarget = {}; refreshNavigation(); return true;
}
void ViewState::setNavigationView(QQuickItem *view)
{
    if (m_navigationView == view) return;
    m_navigationView = view;
    emit navigationViewChanged();
    refreshNavigation();
}
void ViewState::refreshNavigation()
{
    if (m_navigationQueued || m_targetStart < 0) return;
    m_navigationQueued = true;
    QTimer::singleShot(0, this, [this] {
        m_navigationQueued = false;
        emitNavigation();
    });
}
void ViewState::emitNavigation()
{
    if (!m_navigationView || m_navigationView->width() <= 0 || m_targetStart < 0) return;
    emit rangeRequested();
}
void ViewState::deliverNavigation(const QRectF &target)
{
    if (!target.isEmpty() && target != m_lastTarget) {
        m_revealSource = false;
        m_lastTarget = target;
        emit navigationRequested(target);
    }
}
