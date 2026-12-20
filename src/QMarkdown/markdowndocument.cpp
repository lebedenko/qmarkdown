#include "markdowndocument.h"
#include <QPromise>
#include "private/layoutscheduler.h"
#include <map>
#include <tuple>

using namespace QMarkdownPrivate;

ParseOptions MarkdownDocument::effectiveOptions() const
{
    auto options = m_options;
    if (m_gfm) options.taskLists = options.strikethrough = options.extendedAutolinks = options.tables = options.tagFilter = true;
    return options;
}

namespace {
using BlockPosition = std::tuple<quint64, int, int, BlockKind>;
using BlockIdentities = std::multimap<BlockPosition, quint64>;
void indexBlocks(const QVector<Block> &blocks, BlockIdentities &identities, quint64 parent = 0)
{
    for (const auto &block : blocks) {
        identities.emplace(BlockPosition{parent, block.sourceLine, block.sourceColumn, block.kind}, block.identity);
        indexBlocks(block.children, identities, block.identity);
    }
}
void assignIdentities(QVector<Block> &blocks, BlockIdentities &identities, quint64 &next, quint64 parent = 0)
{
    for (auto &block : blocks) {
        const auto previous = identities.find({parent, block.sourceLine, block.sourceColumn, block.kind});
        if (previous == identities.end()) block.identity = next++;
        else {
            block.identity = previous->second;
            identities.erase(previous);
        }
        assignIdentities(block.children, identities, next, block.identity);
    }
}
}

MarkdownDocument::MarkdownDocument(QObject *parent)
    : QObject(parent), m_defaultPolicy(this), m_policy(&m_defaultPolicy)
{
    auto initial = std::make_shared<Snapshot>();
    initial->documentId = LayoutScheduler::nextDocument();
    m_snapshot = initial;
    m_timer.setSingleShot(true);
    m_timer.setInterval(16);
    connect(&m_timer, &QTimer::timeout, this, &MarkdownDocument::flushMarkdown);
    connect(&m_watcher, &QFutureWatcherBase::finished, this, &MarkdownDocument::publish);
}

MarkdownDocument::~MarkdownDocument()
{
    m_watcher.cancel();
}

void MarkdownDocument::setMarkdown(const QString &value)
{
    if (m_markdown == value) return;
    m_retainIdentity = m_retainIdentity && value.startsWith(m_markdown);
    m_markdown = value;
    QPointer<MarkdownDocument> guard(this);
    invalidate();
    if (guard) emit markdownChanged();
}

void MarkdownDocument::setStreamingEnabled(bool value)
{
    if (m_streaming == value) return;
    m_streaming = value;
    if (!value) flushMarkdown();
    emit streamingEnabledChanged();
}

void MarkdownDocument::setOption(bool &option, bool value)
{
    if (option == value) return;
    option = value;
    QPointer<MarkdownDocument> guard(this);
    invalidate();
    if (guard) emit optionsChanged();
}

void MarkdownDocument::setBaseUrl(const QUrl &value)
{
    if (m_baseUrl == value) return;
    m_baseUrl = value;
    emit baseUrlChanged();
}

void MarkdownDocument::setResourcePolicy(MarkdownResourcePolicy *value)
{
    if (!value) {
        m_defaultPolicy.restoreDefaults();
        value = &m_defaultPolicy;
    }
    if (m_policy == value) return;
    disconnect(m_policyDestroyed);
    m_policy = value;
    if (value != &m_defaultPolicy)
        m_policyDestroyed = connect(value, &QObject::destroyed, this, [this] { setResourcePolicy(nullptr); });
    emit resourcePolicyChanged();
}

void MarkdownDocument::appendMarkdown(const QString &chunk)
{
    if (!chunk.isEmpty()) setMarkdown(m_markdown + chunk);
}

void MarkdownDocument::invalidate()
{
    ++m_generation;
    if (m_streaming) {
        if (!m_timer.isActive()) m_timer.start();
    } else flushMarkdown();
    emit publicationChanged();
}

void MarkdownDocument::flushMarkdown()
{
    m_timer.stop();
    if (m_active || !publicationPending()) return;
    const auto options = effectiveOptions();
    auto promise = std::make_shared<QPromise<std::shared_ptr<Snapshot>>>();
    promise->start();
    m_active = true;
    m_watcher.setFuture(promise->future());
    LayoutScheduler::submit(m_snapshot->documentId, [promise, source = m_markdown, generation = m_generation, options,
                          previous = m_snapshot, retainIdentity = m_retainIdentity] {
        if (promise->isCanceled()) { promise->finish(); return; }
        auto snapshot = std::make_shared<Snapshot>();
        snapshot->documentId = previous->documentId;
        snapshot->revision = generation;
        snapshot->source = source;
        snapshot->options = options;
        snapshot->blocks = parse(source, options);
        snapshot->nextIdentity = previous->nextIdentity;
        BlockIdentities identities;
        if (retainIdentity) indexBlocks(previous->blocks, identities);
        assignIdentities(snapshot->blocks, identities, snapshot->nextIdentity);
        snapshot->presentation = projectDocument(snapshot->blocks);
        promise->addResult(std::move(snapshot));
        promise->finish();
    });
}

void MarkdownDocument::publish()
{
    m_active = false;
    auto snapshot = m_watcher.result();
    QPointer<MarkdownDocument> guard(this);
    if (snapshot->revision == m_generation) {
        m_retainIdentity = true;
        m_snapshot = std::move(snapshot);
        emit publicationChanged();
    }
    if (guard && !m_timer.isActive()) flushMarkdown();
}
