#include "documentsurface.h"
#include "viewstate.h"
#include "selectionregistration.h"
#include "formattedtext.h"
#include "imageitem.h"
#include "taskindicatoritem.h"
#include "pixellineitem.h"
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
constexpr int selectionScrollInterval = 16;
constexpr qint64 selectionMaximumTick = 50;
constexpr qreal selectionEdgeDistance = 32;
constexpr qreal selectionMaximumSpeed = 600;
}

int BlockModel::rowCount(const QModelIndex &parent) const
{
    return parent.isValid() ? 0 : m_blocks.size();
}
QVariant BlockModel::data(const QModelIndex &index, int role) const
{
    if (!index.isValid() || index.row() < 0 || index.row() >= m_blocks.size()) return {};
    const auto &block = m_blocks[index.row()];
    if (role == SelectionKindRole) {
        const int kind = data(index, RenderKindRole).toInt();
        return kind == ViewState::PlainText ? ViewState::SelectedText
            : kind == ViewState::CodeBlock ? ViewState::SelectedCode
            : kind == ViewState::HtmlBlock ? ViewState::SelectedHtml : kind;
    }
    if (role == ImageLinkIdRole) return block.imageLinkId;
    if (role == DisplayMathRole) return block.displayMath;
    if (role == CodeInfoRole) return block.infoString;
    if (role == CodeFencedRole) return block.codeFenced;
    if (role == CodeLanguageRole) return block.language;
    if (role == SelectionOffsetRole) return block.selectionOffset;
    if (role == SelectionLengthRole) return block.selectionLength;
    if (role == BacklinksRole) {
        QVariantList links;
        for (const auto &link : block.logicalLinks)
            links.append(QVariantMap{{"logicalId", link.logicalId}, {"destination", link.destination},
                {"label", link.label}, {"occurrence", link.noteOccurrence}});
        return links;
    }
    if (role == ReferenceSpansRole) {
        QVariantList spans;
        for (const auto &reference : block.references)
            spans.append(QVariantMap{{"start", reference.start}, {"length", reference.length}, {"number", reference.number}});
        return spans;
    }
    if (role == FormulaSpansRole) {
        QVariantList formulas;
        for (const auto &formula : block.formulas)
            formulas.append(QVariantMap{{"start", formula.start}, {"length", formula.length}});
        return formulas;
    }
    if (role == CodeSpansRole) {
        QVariantList codes;
        for (const auto &code : block.codes)
            codes.append(QVariantMap{{"start", code.start}, {"length", code.length}});
        return codes;
    }
    if (role == TableAlignmentRole) return block.tableAlignment;
    if (role == TaskStateRole) return static_cast<int>(block.taskState);
    if (role == ImageDataRole) return block.image;
    if (role == ImageLinkRole) return block.imageLink;
    if (role == ImageLinkedRole) return block.imageLinked;
    if (role == BlockTextRole) return block.text;
    if (role == HeadingLevelRole) return block.level;
    if (role == FormattedRole) return (!block.ranges.isEmpty() || !block.links.isEmpty() || !block.formulas.isEmpty() || !block.references.isEmpty());
    if (role == FormatRangesRole) {
        QVariantList ranges;
        for (const auto &range : block.ranges)
            ranges.append(QVariantMap{{"start", range.start}, {"length", range.length}, {"flags", range.flags}});
        return ranges;
    }
    if (role == LinkSpansRole) {
        QVariantList links;
        for (const auto &link : block.links)
            links.append(QVariantMap{{"start", link.start}, {"length", link.length}, {"destination", link.destination}, {"logicalId", link.logicalId}});
        return links;
    }
    if (role == ChildBlocksRole) return QVariant::fromValue(static_cast<QAbstractItemModel *>(m_children[index.row()]));
    if (role == OrderedListRole) return block.ordered;
    if (role == TightListRole) return block.tight;
    if (role == MarkersRole) {
        QStringList markers;
        for (qsizetype i = 0; i < block.children.size(); ++i)
            markers.append(block.ordered ? QString::number(qint64(block.start) + i) + block.delimiter : QString::fromUtf8("•"));
        return markers;
    }
    if (role == RenderKindRole && block.kind == QMarkdownPrivate::PresentationKind::Backlinks) return ViewState::Backlinks;
    if (role == RenderKindRole && block.kind == QMarkdownPrivate::PresentationKind::Table) return ViewState::Table;
    if (role == RenderKindRole && block.kind == QMarkdownPrivate::PresentationKind::Image) return ViewState::Image;
    if (role == RenderKindRole && block.kind == QMarkdownPrivate::PresentationKind::Segments) return ViewState::Segments;
    if (role == RenderKindRole && block.kind == QMarkdownPrivate::PresentationKind::List) return ViewState::List;
    if (role == RenderKindRole && block.kind == QMarkdownPrivate::PresentationKind::Quote) return ViewState::Quote;
    if (role == RenderKindRole && block.kind == QMarkdownPrivate::PresentationKind::ListItem) return ViewState::ListItem;
    if (role == RenderKindRole && block.kind == QMarkdownPrivate::PresentationKind::HtmlBlock) return ViewState::HtmlBlock;
    if (role == RenderKindRole && block.kind == QMarkdownPrivate::PresentationKind::ThematicBreak) return ViewState::ThematicBreak;
    if (role == RenderKindRole) return block.kind == QMarkdownPrivate::PresentationKind::CodeBlock ? ViewState::CodeBlock : (block.ranges.isEmpty() && block.links.isEmpty() && block.formulas.isEmpty() && block.references.isEmpty() ? ViewState::PlainText : ViewState::FormattedText);
    return {};
}
QHash<int, QByteArray> BlockModel::roleNames() const
{
    return {{BlockTextRole, "blockText"}, {HeadingLevelRole, "headingLevel"},
            {FormattedRole, "formatted"}, {FormatRangesRole, "formatRanges"}, {RenderKindRole, "renderKind"}, {ChildBlocksRole, "childBlocks"},
            {OrderedListRole, "orderedList"}, {TightListRole, "tightList"}, {MarkersRole, "markers"}, {LinkSpansRole, "linkSpans"}, {ImageDataRole, "imageData"},
            {ImageLinkRole, "imageLink"}, {ImageLinkedRole, "imageLinked"},
            {TaskStateRole, "taskState"}, {TableAlignmentRole, "tableAlignment"}, {CodeSpansRole, "codeSpans"}, {SelectionOffsetRole, "selectionOffset"}, {SelectionLengthRole, "selectionLength"}, {SelectionKindRole, "selectionKind"}, {CodeInfoRole, "codeInfo"}, {CodeFencedRole, "codeFenced"}, {CodeLanguageRole, "codeLanguage"}, {ImageLinkIdRole, "imageLinkId"}, {DisplayMathRole, "displayMath"}, {FormulaSpansRole, "formulaSpans"}, {ReferenceSpansRole, "referenceSpans"}, {BacklinksRole, "backlinks"}};
}
void BlockModel::replace(QVector<QMarkdownPrivate::PresentationBlock> blocks)
{
    beginResetModel();
    qDeleteAll(m_children);
    m_children.clear();
    m_blocks = std::move(blocks);
    for (const auto &block : m_blocks) {
        BlockModel *child = nullptr;
        if (block.kind == QMarkdownPrivate::PresentationKind::Segments
            || block.kind == QMarkdownPrivate::PresentationKind::List
            || block.kind == QMarkdownPrivate::PresentationKind::ListItem
            || block.kind == QMarkdownPrivate::PresentationKind::Quote
            || block.kind == QMarkdownPrivate::PresentationKind::Table
            || block.kind == QMarkdownPrivate::PresentationKind::TableRow
            || block.kind == QMarkdownPrivate::PresentationKind::TableCell) {
            child = new BlockModel(this);
            if (block.kind == QMarkdownPrivate::PresentationKind::TableCell && block.children.isEmpty()) {
                auto content = block;
                content.kind = QMarkdownPrivate::PresentationKind::Paragraph;
                child->replace({std::move(content)});
            } else child->replace(block.children);
        }
        m_children.append(child);
    }
    endResetModel();
}
namespace {
QVector<QMarkdownPrivate::PresentationBlock> childContent(const QMarkdownPrivate::PresentationBlock &block)
{
    using Kind = QMarkdownPrivate::PresentationKind;
    if (block.kind == Kind::TableCell && block.children.isEmpty()) {
        auto content = block;
        content.kind = Kind::Paragraph;
        return {content};
    }
    return block.children;
}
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
bool hasChildModel(const QMarkdownPrivate::PresentationBlock &block)
{
    using Kind = QMarkdownPrivate::PresentationKind;
    return block.kind == Kind::Segments || block.kind == Kind::List || block.kind == Kind::ListItem
        || block.kind == Kind::Quote || block.kind == Kind::Table || block.kind == Kind::TableRow
        || block.kind == Kind::TableCell;
}
}
void BlockModel::reconcile(const QVector<QMarkdownPrivate::PresentationBlock> &blocks)
{
    int prefix = 0;
    while (prefix < m_blocks.size() && prefix < blocks.size() && m_blocks[prefix] == blocks[prefix]) ++prefix;
    int suffix = 0;
    while (suffix < m_blocks.size() - prefix && suffix < blocks.size() - prefix
        && m_blocks[m_blocks.size() - suffix - 1] == blocks[blocks.size() - suffix - 1]) ++suffix;
    const int common = qMin(m_blocks.size() - suffix, blocks.size() - suffix);
    auto update = [&](int row, const auto &block) {
        const auto roles = roleNames();
        QHash<int, QVariant> old;
        for (auto it = roles.begin(); it != roles.end(); ++it) old.insert(it.key(), data(index(row), it.key()));
        m_blocks[row] = block;
        if (m_children[row]) m_children[row]->reconcile(childContent(block));
        QList<int> changed;
        for (auto it = roles.begin(); it != roles.end(); ++it)
            if (old.value(it.key()) != data(index(row), it.key())) changed.append(it.key());
        if (!changed.isEmpty()) emit dataChanged(index(row), index(row), changed);
    };
    // Equal rows may still have rebased selection offsets, including descendants.
    for (int row = 0; row < prefix; ++row) update(row, blocks[row]);
    for (int row = prefix; row < common; ++row) {
        const auto oldKind = data(index(row), RenderKindRole);
        const auto oldBlock = m_blocks[row];
        m_blocks[row] = blocks[row];
        const auto newKind = data(index(row), RenderKindRole);
        m_blocks[row] = oldBlock;
        if (oldKind == newKind && oldBlock.kind == blocks[row].kind) update(row, blocks[row]);
        else {
            beginRemoveRows({}, row, row);
            delete m_children.takeAt(row); m_blocks.removeAt(row);
            endRemoveRows();
            beginInsertRows({}, row, row);
            m_blocks.insert(row, blocks[row]);
            auto *child = hasChildModel(blocks[row]) ? new BlockModel(this) : nullptr;
            if (child) child->replace(childContent(blocks[row]));
            m_children.insert(row, child);
            endInsertRows();
        }
    }
    const int oldEnd = m_blocks.size() - suffix;
    const int newEnd = blocks.size() - suffix;
    if (oldEnd > common) {
        beginRemoveRows({}, common, oldEnd - 1);
        for (int row = oldEnd - 1; row >= common; --row) {
            delete m_children.takeAt(row); m_blocks.removeAt(row);
        }
        endRemoveRows();
    }
    if (newEnd > common) {
        beginInsertRows({}, common, newEnd - 1);
        for (int row = common; row < newEnd; ++row) {
            m_blocks.insert(row, blocks[row]);
            auto *child = hasChildModel(blocks[row]) ? new BlockModel(this) : nullptr;
            if (child) child->replace(childContent(blocks[row]));
            m_children.insert(row, child);
        }
        endInsertRows();
    }
    for (int row = newEnd; row < blocks.size(); ++row) update(row, blocks[row]);
}
ViewState::ViewState(QObject *parent)
    : QObject(parent), m_linkController(new LinkController(this)), m_defaultPolicy(this), m_policy(&m_defaultPolicy), m_resources(this), m_blocks(this), m_default(this), m_style(&m_default)
{
    m_publishTimer.setSingleShot(true);
    m_publishTimer.setInterval(16);
    connect(&m_publishTimer, &QTimer::timeout, this, &ViewState::flushMarkdown);
    m_linkTimer.setSingleShot(true);
    connect(&m_linkTimer, &QTimer::timeout, this, [this] {
        const auto link = m_pressedLink;
        m_pressedLink = {};
        if (!m_selectionEnabled || !link.isValid()) return;
        if (tiled()) m_linkController->press(link.toInt());
        else emit selectionLinkActivated(link.toString());
    });
    m_scrollTimer.setInterval(selectionScrollInterval);
    connect(&m_scrollTimer, &QTimer::timeout, this, &ViewState::scrollSelection);
    connect(&m_blocks, &QAbstractItemModel::modelAboutToBeReset, this, [this] {
        m_linkTimer.stop(); m_pressedLink = {}; m_clickElapsed.invalidate();
        m_linkController->detach();
        emit presentationReset();
    });
    m_policyChanged = connect(m_policy, &MarkdownResourcePolicy::changed, this, &ViewState::reloadResources);
    connect(&m_resources, &ResourceController::changed, this, [this] {
        if (tiled()) { emit picturesChanged(); m_linkController->rebuildCatalog(); return; }
        m_blocks.reconcile(QMarkdownPrivate::projectImages(m_presentationBlocks, m_resources.images(), m_baseUrl));
    });
    if (qEnvironmentVariableIntValue("QMARKDOWN_EXPERIMENTAL_TILES") == 1) {
        m_local = new MarkdownDocument(this);
        connect(m_local, &MarkdownDocument::markdownChanged, this, [this] {
            if (m_document == m_local) emit markdownChanged();
        });
        setDocument(m_local);
    }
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
    if (!document && m_local) document = m_local;
    if (m_document == document && (document || !m_documentSnapshot)) return;
    if (m_document) disconnect(m_document, nullptr, this, nullptr);
    m_document = document;
    m_documentSnapshot.reset();
    QPointer<ViewState> guard(this);
    if (document) {
        connect(document, &MarkdownDocument::publicationChanged, this, &ViewState::syncDocument);
        connect(document, &MarkdownDocument::baseUrlChanged, this, [this] { setBaseUrl(m_document->baseUrl()); });
        connect(document, &MarkdownDocument::resourcePolicyChanged, this, [this] { setResourcePolicy(m_document->resourcePolicy()); });
        connect(document, &QObject::destroyed, this, [this] { setDocument(nullptr); });
        setBaseUrl(document->baseUrl());
        if (!guard || m_document != document) return;
        setResourcePolicy(document->resourcePolicy());
        if (!guard || m_document != document) return;
        syncDocument();
    } else {
        resetResourcePolicy();
        if (!guard || m_document) return;
        setBaseUrl({});
        if (!guard || m_document) return;
        m_sourceChanged = true;
        reparse();
    }
    if (guard && m_document == document) emit documentChanged();
}
void ViewState::syncDocument()
{
    if (!m_document) return;
    const auto snapshot = m_document->snapshot();
    if (snapshot == m_documentSnapshot) {
        if (tiled() && !m_document->markdown().startsWith(snapshot->source)) {
            cancelSelectionGesture();
            emit presentationReset();
        }
        return;
    }
    m_reconcilePublication = m_documentSnapshot && (!tiled() || !m_documentSnapshot->source.isEmpty())
        && snapshot->source.startsWith(m_documentSnapshot->source);
    m_documentSnapshot = snapshot;
    m_sourceChanged = true;
    ++m_sourceRevision;
    QPointer<ViewState> guard(this);
    publishDocument();
    if (!guard) return;
    emit mathEnabledChanged();
    if (!guard) return;
    emit inlineMathEnabledChanged();
    if (guard) emit footnotesEnabledChanged();
}
void ViewState::setBaseUrl(const QUrl &value) {
    if (m_document && value != m_document->baseUrl()) return;
    if (m_baseUrl == value) return;
    m_baseUrl = value; reloadResources(); emit baseUrlChanged();
}
void ViewState::setResourcePolicy(MarkdownResourcePolicy *value) {
    if (m_document && value != m_document->resourcePolicy()) return;
    if (!value) { resetResourcePolicy(); return; }
    if (m_policy == value) return;
    disconnect(m_policyDestroyed); disconnect(m_policyChanged);
    m_policy = value;
    if (value != &m_defaultPolicy)
        m_policyDestroyed = connect(value, &QObject::destroyed, this, &ViewState::resetResourcePolicy);
    m_policyChanged = connect(value, &MarkdownResourcePolicy::changed, this, &ViewState::reloadResources);
    reloadResources(); emit resourcePolicyChanged();
}
void ViewState::resetResourcePolicy() {
    if (m_document) return;
    m_defaultPolicy.restoreDefaults(); setResourcePolicy(&m_defaultPolicy);
}
void ViewState::reloadResources() {
    if (m_pendingPublication) { m_restartResources = true; reparse(); return; }
    m_resources.restart(m_sourceBlocks, m_baseUrl, *m_policy);
    if (tiled()) emit picturesChanged();
    else m_blocks.replace(m_presentationBlocks);
}
void ViewState::reparse()
{
    if (tiled()) {
        if (m_document == m_local) {
            m_local->setGfmEnabled(m_gfmEnabled);
            m_local->setTaskListsEnabled(m_taskListsEnabled);
            m_local->setStrikethroughEnabled(m_strikethroughEnabled);
            m_local->setExtendedAutolinksEnabled(m_extendedAutolinksEnabled);
            m_local->setTablesEnabled(m_tablesEnabled);
            m_local->setTagFilterEnabled(m_tagFilterEnabled);
            m_local->setMathEnabled(m_mathEnabled);
            m_local->setInlineMathEnabled(m_inlineMathEnabled);
            m_local->setFootnotesEnabled(m_footnotesEnabled);
        }
        return;
    }
    publishDocument();
}
void ViewState::publishDocument()
{
    if (m_publishing) { m_pendingPublication = true; return; }
    m_publishTimer.stop();
    m_pendingPublication = false;
    m_publishing = true;
    QPointer<ViewState> guard(this);
    const auto revision = m_sourceRevision;
    const bool retaining = m_reconcilePublication;
    const bool restartResources = std::exchange(m_restartResources, false);
    m_reconcilePublication = false;
    const auto oldBlocks = m_presentationBlocks;
    const auto oldProjection = m_projection;
    const int oldAnchor = m_anchor, oldActive = m_active;
    const int oldMatch = m_currentMatch >= 0 && m_currentMatch < m_matches.size() ? m_matches[m_currentMatch].start : -1;
    const auto snapshot = m_documentSnapshot;
    const QMarkdownPrivate::ParseOptions legacyOptions{
        m_gfmEnabled || m_taskListsEnabled, m_gfmEnabled || m_strikethroughEnabled,
        m_gfmEnabled || m_extendedAutolinksEnabled, m_gfmEnabled || m_tablesEnabled,
        m_gfmEnabled || m_tagFilterEnabled, m_mathEnabled, m_inlineMathEnabled, m_footnotesEnabled};
    const auto options = snapshot ? snapshot->options : legacyOptions;
    auto flags = [](const auto &o) { return std::make_tuple(o.taskLists, o.strikethrough, o.extendedAutolinks, o.tables, o.tagFilter, o.math, o.inlineMath, o.footnotes); };
    const bool semanticChange = flags(options) != flags(m_parsedOptions) || m_sourceChanged;
    if (flags(options) != flags(m_parsedOptions) || (!retaining && semanticChange)) clearSelection();
    if (!guard) return;
    m_sourceChanged = false;
    m_parsedOptions = options;
    m_sourceBlocks = snapshot ? snapshot->blocks : QMarkdownPrivate::parse(m_markdown, options);
    auto presentation = snapshot ? snapshot->presentation : QMarkdownPrivate::projectDocument(m_sourceBlocks);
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
    // recurse through compatible changed containers, just as the model does.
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
                        if (oldLink == newLink || (tiled() && oldLink.noteNumber &&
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
        const bool pendingReveal = tiled() && retaining && m_targetSearch && m_revealSource && matchStart >= 0;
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
    if (guard && tiled()) {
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
        if (!tiled()) m_blocks.reconcile(QMarkdownPrivate::projectImages(m_presentationBlocks, m_resources.images(), m_baseUrl));
    } else reloadResources();
    if (!guard) return;
    m_publishing = false;
    if (m_sourceRevision != revision || m_pendingPublication) {
        m_pendingPublication = true;
        if (tiled()) publishDocument();
        else if (m_streamingEnabled && m_reconcilePublication) {
            if (!m_publishTimer.isActive()) m_publishTimer.start();
        } else reparse();
    }
}
void ViewState::setStreamingEnabled(bool value)
{
    if (m_streamingEnabled == value) return;
    m_streamingEnabled = value;
    if (tiled()) m_local->setStreamingEnabled(value);
    QPointer<ViewState> guard(this);
    if (!value) flushMarkdown();
    if (guard) emit streamingEnabledChanged();
}
void ViewState::appendMarkdown(const QString &chunk)
{
    if (m_document) { m_document->appendMarkdown(chunk); return; }
    if (!chunk.isEmpty()) setMarkdown(m_markdown + chunk);
}
void ViewState::flushMarkdown()
{
    if (m_document) { m_document->flushMarkdown(); return; }
    m_publishTimer.stop();
    if (m_pendingPublication) reparse();
}
void ViewState::setMarkdown(const QString &value)
{
    if (m_document) { m_document->setMarkdown(value); return; }
    if (m_markdown == value) return;
    // A pending replacement dominates nested suffix appends until it has been
    // published; reentrant notifications must not turn replacement into a batch.
    const bool growth = m_streamingEnabled && value.size() > m_markdown.size()
        && value.startsWith(m_markdown) && (!m_pendingPublication || m_reconcilePublication);
    m_markdown = value;
    const auto revision = ++m_sourceRevision;
    m_sourceChanged = true;
    m_pendingPublication = true;
    m_reconcilePublication = growth;
    QPointer<ViewState> guard(this);
    // Source notifications describe accepted input, before any derived publication.
    emit markdownChanged();
    if (!guard || revision != m_sourceRevision || !m_pendingPublication) return;
    if (growth) {
        if (!m_publishTimer.isActive()) m_publishTimer.start();
    } else {
        m_publishTimer.stop();
        clearSelection();
        if (!guard) return;
        m_plainCodeLayout.reset(); m_plainCodeInput.clear();
        reparse();
    }
}
void ViewState::setTaskListsEnabled(bool value)
{
    if (m_taskListsEnabled == value) return;
    m_taskListsEnabled = value;
    reparse();
    emit taskListsEnabledChanged();
}
void ViewState::setStrikethroughEnabled(bool value)
{
    if (m_strikethroughEnabled == value) return;
    m_strikethroughEnabled = value;
    reparse();
    emit strikethroughEnabledChanged();
}
void ViewState::setExtendedAutolinksEnabled(bool value)
{
    if (m_extendedAutolinksEnabled == value) return;
    m_extendedAutolinksEnabled = value;
    reparse();
    emit extendedAutolinksEnabledChanged();
}
void ViewState::setTablesEnabled(bool value)
{
    if (m_tablesEnabled == value) return;
    m_tablesEnabled = value;
    reparse();
    emit tablesEnabledChanged();
}
void ViewState::setTagFilterEnabled(bool value)
{
    if (m_tagFilterEnabled == value) return;
    m_tagFilterEnabled = value;
    reparse();
    emit tagFilterEnabledChanged();
}
void ViewState::setGfmEnabled(bool value)
{
    if (m_gfmEnabled == value) return;
    m_gfmEnabled = value;
    reparse();
    emit gfmEnabledChanged();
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
    qmlRegisterType<QMarkdownPrivate::MathItem>("QMarkdown.Private", 1, 0, "MathItem");
    qmlRegisterType<QMarkdownPrivate::SyntaxRequest>("QMarkdown.Private", 1, 0, "SyntaxRequest");
    qmlRegisterType<::FormattedText>("QMarkdown.Private", 1, 0, "FormattedText");
    registerTaskIndicatorAccessibility();
    registerLinkAccessibility();
    registerSurfaceAccessibility();
    qmlRegisterType<LinkTargetItem>("QMarkdown.Private", 1, 0, "LinkTargetItem");
    qmlRegisterType<TaskIndicatorHostItem>("QMarkdown.Private", 1, 0, "TaskIndicatorHostItem");
    qmlRegisterType<SourceWheelArea>("QMarkdown.Private", 1, 0, "SourceWheelArea");
    qmlRegisterType<TaskIndicatorItem>("QMarkdown.Private", 1, 0, "TaskIndicatorItem");
    qmlRegisterType<PixelLineItem>("QMarkdown.Private", 1, 0, "PixelLineItem");
    qmlRegisterType<ImageItem>("QMarkdown.Private", 1, 0, "ImageItem");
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

QVariantMap ViewState::plainCodeGeometry(const QVariantMap &input)
{
    QVariantMap key = input;
    key.remove("point"); key.remove("position");
    if (!m_plainCodeLayout || key != m_plainCodeInput) {
        m_plainCodeInput = key;
        QString source = key.value("text").toString();
        source.replace(u'\n', QChar::LineSeparator);
        auto font = key.value("font").value<QFont>();
        if (font.pointSizeF() > 0) font.setPointSizeF(qRound(font.pointSizeF() * 2) / qreal(2));
        m_plainCodeLayout = std::make_unique<QTextLayout>(source, font.resolve(QGuiApplication::font()));
        QTextOption option;
        option.setWrapMode(key.value("wrap").toBool() ? QTextOption::WrapAtWordBoundaryOrAnywhere : QTextOption::NoWrap);
        option.setAlignment(Qt::Alignment(key.value("alignment").toInt()));
        m_plainCodeLayout->setTextOption(option);
        m_plainCodeLayout->beginLayout();
        qreal y = 0;
        while (true) {
            auto line = m_plainCodeLayout->createLine();
            if (!line.isValid()) break;
            line.setLineWidth(qMax(qreal(1), key.value("width").toReal()));
            line.setPosition({0, y}); y += line.height();
        }
        m_plainCodeLayout->endLayout();
    }
    int position = input.value("position").toInt();
    if (input.contains("point")) {
        const auto point = input.value("point").toPointF();
        for (int i = 0; i < m_plainCodeLayout->lineCount(); ++i) {
            const auto line = m_plainCodeLayout->lineAt(i);
            if (point.y() < line.y() + line.height() || i + 1 == m_plainCodeLayout->lineCount()) {
                position = line.xToCursor(point.x()); break;
            }
        }
    }
    auto line = m_plainCodeLayout->lineForTextPosition(position);
    const QRectF rect = line.isValid() ? QRectF(line.cursorToX(position), line.y(), 1, line.height()) : QRectF();
    return {{"position", position}, {"rect", rect}};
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
    if (!tiled()) m_blocks.reconcile(QMarkdownPrivate::projectImages(m_presentationBlocks, m_resources.images(), m_baseUrl));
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
    m_selectionItems.append({registration, item, registration->kind(), registration->offset(),
        registration->length(), registration->imageLink(), registration->imageLinked()});
    connect(item, &QQuickItem::xChanged, this, &ViewState::refreshNavigation);
    connect(item, &QQuickItem::yChanged, this, &ViewState::refreshNavigation);
    connect(item, &QQuickItem::widthChanged, this, &ViewState::refreshNavigation);
    connect(item, &QQuickItem::heightChanged, this, &ViewState::refreshNavigation);
    if (auto *text = qobject_cast<::FormattedText *>(item))
        connect(text, &::FormattedText::layoutChanged, this, &ViewState::refreshNavigation);
    for (auto *parent = item->parentItem(); parent && parent != m_navigationView; parent = parent->parentItem()) {
        if (parent->parentItem() && parent->parentItem()->property("codeSourceViewport").toBool()) continue;
        connect(parent, &QQuickItem::xChanged, this, &ViewState::refreshNavigation, Qt::UniqueConnection);
        connect(parent, &QQuickItem::yChanged, this, &ViewState::refreshNavigation, Qt::UniqueConnection);
    }
    refreshNavigation();
}
void ViewState::unregisterSelectionItem(SelectionRegistration *registration)
{
    for (const auto &entry : m_selectionItems)
        if (entry.registration == registration && entry.item) disconnect(entry.item, nullptr, this, nullptr);
    m_selectionItems.removeIf([registration](const auto &entry) { return entry.registration == registration || !entry.item; });
    refreshNavigation();
}
const ViewState::SelectionItem *ViewState::selectionMetadata(QQuickItem *item) const
{
    for (const auto &entry : m_selectionItems) if (entry.item == item) return &entry;
    return nullptr;
}
bool ViewState::selectionExcluded(QQuickItem *view, QPointF point) const
{
    for (const auto &entry : m_selectionItems)
        if (entry.item && (entry.kind == ActionSelection || entry.kind == DecorativeLinkSelection) && entry.item->isVisible()
            && entry.item->contains(entry.item->mapFromItem(view, point))) return true;
    return false;
}
QQuickItem *ViewState::selectionItemAt(QQuickItem *view, QPointF point) const
{
    QQuickItem *cell = nullptr;
    for (const auto &entry : m_selectionItems)
        if (entry.item && entry.kind == TableCellSelection && entry.item->isVisible()
            && entry.item->contains(entry.item->mapFromItem(view, point))) { cell = entry.item; break; }
    QQuickItem *nearest = nullptr;
    qreal distance = std::numeric_limits<qreal>::max();
    int offset = std::numeric_limits<int>::max();
    for (const auto &entry : m_selectionItems) {
        auto *item = entry.item.data();
        if (!item || (entry.kind != TextSelection && entry.kind != ImageSelection && entry.kind != MathSelection) || !item->isVisible() || item->width() <= 0) continue;
        if (cell && item != cell && !cell->isAncestorOf(item)) continue;
        QRectF visible = item->mapRectToItem(view, item->boundingRect());
        for (auto *parent = item->parentItem(); parent; parent = parent->parentItem())
            if (parent->clip()) visible = visible.intersected(parent->mapRectToItem(view, parent->boundingRect()));
        if (visible.isEmpty()) continue;
        const auto p = point - visible.topLeft();
        const qreal dx = qMax(qreal(0), qMax(-p.x(), p.x() - visible.width()));
        const qreal dy = qMax(qreal(0), qMax(-p.y(), p.y() - visible.height()));
        const qreal d = dx * dx + dy * dy;
        const int start = entry.offset;
        if (d < distance || (d == distance && start < offset)) {
            nearest = item; distance = d; offset = start;
        }
    }
    return nearest;
}
int ViewState::selectionPosition(QQuickItem *view, QPointF point) const
{
    if (tiled()) return m_surface ? m_surface->hitTest(view, point).cursor : -1;
    auto *item = selectionItemAt(view, point);
    if (!item) return 0;
    auto p = item->mapFromItem(view, point);
    QRectF visible = item->boundingRect();
    for (auto *parent = item->parentItem(); parent; parent = parent->parentItem())
        if (parent->clip()) visible = visible.intersected(parent->mapRectToItem(item, parent->boundingRect()));
    if (!visible.isEmpty()) {
        p.setX(qBound(visible.left(), p.x(), visible.right()));
        p.setY(qBound(visible.top(), p.y(), visible.bottom()));
    }
    const int offset = selectionMetadata(item)->offset;
    if (auto *text = qobject_cast<::FormattedText *>(item)) {
        if (p.y() >= item->height()) return offset + selectionMetadata(item)->length;
        return offset + text->cursorAt(p.x(), p.y());
    }
    return offset + ((p.y() >= item->height() || (p.y() >= 0 && p.x() >= item->width() / 2))
        ? selectionMetadata(item)->length : 0);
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
    int offset, length, position;
    if (tiled()) {
        if (!m_surface) return {-1, -1};
        const auto hit = m_surface->hitTest(view, point);
        if (hit.cursor < 0) return {-1, -1};
        if (hit.atomic) return {hit.start, hit.start + hit.length};
        offset = hit.start;
        length = hit.length;
        position = hit.character;
    } else {
        auto *item = selectionItemAt(view, point);
        if (!item) return {0, 0};
        offset = selectionMetadata(item)->offset;
        length = selectionMetadata(item)->length;
        if (selectionMetadata(item)->kind == MathSelection) return {offset, offset + length};
        position = offset;
        if (auto *text = qobject_cast<::FormattedText *>(item)) {
            const auto local = item->mapFromItem(view, point);
            const auto atom = text->atomAt(local.x(), local.y());
            if (atom.first >= 0) return {offset + atom.first, offset + atom.second};
            position += text->characterAt(local.x(), local.y());
        } else if (granularity == 2) return {offset, offset + length};
    }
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
        // Tile controls register the viewport itself. Legacy text is a descendant.
        for (auto *parent = tiled() ? item : item->parentItem(); parent; parent = parent->parentItem()) {
            if (!parent->property("codeSourceViewport").toBool()) continue;
            const auto point = parent->mapFromScene(m_pointerScene);
            if (tiled() && !parent->boundingRect().adjusted(-selectionEdgeDistance, -selectionEdgeDistance,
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
    if (tiled()) {
        const int id = m_surface ? m_surface->linkAt(view, point) : -1;
        return id < 0 ? QVariant() : QVariant(id);
    }
    auto *item = selectionItemAt(view, point);
    if (!item) return {};
    const auto p = item->mapFromItem(view, point);
    if (!item->contains(p)) return {};
    if (auto *text = qobject_cast<::FormattedText *>(item)) {
        const int link = text->linkAt(p.x(), p.y());
        return link >= 0 ? QVariant(text->linkDestination(link)) : QVariant();
    }
    return selectionMetadata(item)->imageLinked ? QVariant(selectionMetadata(item)->imageLink) : QVariant();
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
    auto destinations = [&](auto &&self, auto &blocks) -> void {
        for (auto &block : blocks) {
            for (auto *links : {&block.links, &block.logicalLinks}) for (auto &link : *links)
                if (link.noteNumber) link.destination = u'#' + (link.backlink
                    ? references.value(key(link.noteNumber, link.noteOccurrence)) : notes.value(link.noteNumber));
            self(self, block.children);
        }
    };
    if (!tiled()) destinations(destinations, m_presentationBlocks);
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
    m_linkController->refresh();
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
    if (tiled()) { emit rangeRequested(); return; }
    // Resolve pending native text and positioner polish before mapping geometry.
    auto polish = [](auto &&self, QQuickItem *item) -> void {
        item->ensurePolished();
        const auto children = item->childItems();
        for (auto *child : children) self(self, child);
        item->ensurePolished();
    };
    polish(polish, m_navigationView);
    const bool reveal = m_revealSource;

    QRectF target, nearest;
    int distance = std::numeric_limits<int>::max();
    for (const auto &entry : m_selectionItems) {
        auto *item = entry.item.data();
        if (!item || !item->isVisible() || item->width() <= 0
            || (entry.kind != TextSelection && entry.kind != ImageSelection && entry.kind != MathSelection && entry.kind != DecorativeLinkSelection)) continue;
        const int offset = entry.offset;
        const int length = entry.length;
        const auto bounds = item->mapRectToItem(m_navigationView, item->boundingRect());
        const int d = qMax(0, qMax(offset - m_targetStart, m_targetStart - offset - length));
        if (d < distance) { distance = d; nearest = bounds; }
        if (offset > m_targetStart + m_targetLength || offset + length < m_targetStart) continue;
        if (m_targetLength > 0 && (offset >= m_targetStart + m_targetLength || offset + length <= m_targetStart)) continue;
        if (auto *text = qobject_cast<::FormattedText *>(item)) {
            for (const auto &rect : text->rangeRectangles(m_targetStart - offset, m_targetStart + m_targetLength - offset)) {
                const auto painted = rect.translated(text->paintOffset());
                if (reveal) for (auto *parent = item->parentItem(); parent; parent = parent->parentItem()) {
                    if (!parent->property("codeSourceViewport").toBool()) continue;
                    const auto local = item->mapRectToItem(parent, painted);
                    const QRectF source(local.translated(parent->property("contentX").toReal(), parent->property("contentY").toReal()));
                    QMetaObject::invokeMethod(parent, "revealSource", Q_ARG(QRectF, source));
                    break;
                }
                const auto mapped = item->mapRectToItem(m_navigationView, painted);
                target = target.isNull() ? mapped : target.united(mapped);
            }
        } else target = target.isNull() ? bounds : target.united(bounds);
    }
    if (target.isNull()) target = nearest;
    deliverNavigation(target);
}
void ViewState::deliverNavigation(const QRectF &target)
{
    if (!target.isEmpty() && target != m_lastTarget) {
        m_revealSource = false;
        m_lastTarget = target;
        emit navigationRequested(target);
    }
}
