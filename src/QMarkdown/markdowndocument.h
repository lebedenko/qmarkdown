#pragma once
#include "markdownresourcepolicy.h"
#include "private/presentation.h"
#include <QFutureWatcher>
#include <QTimer>
#include <QPointer>
#include <memory>

namespace QMarkdownPrivate {
struct DocumentSnapshot {
    quint64 documentId = 0;
    quint64 revision = 0;
    QString source;
    ParseOptions options;
    quint64 nextIdentity = 1;
    QVector<Block> blocks;
    Presentation presentation;
};
}

class MarkdownDocument : public QObject {
    Q_OBJECT
    QML_ELEMENT
    Q_PROPERTY(QString markdown READ markdown WRITE setMarkdown NOTIFY markdownChanged FINAL)
    Q_PROPERTY(bool streamingEnabled READ streamingEnabled WRITE setStreamingEnabled NOTIFY streamingEnabledChanged FINAL)
    Q_PROPERTY(bool gfmEnabled READ gfmEnabled WRITE setGfmEnabled NOTIFY optionsChanged FINAL)
    Q_PROPERTY(bool taskListsEnabled READ taskListsEnabled WRITE setTaskListsEnabled NOTIFY optionsChanged FINAL)
    Q_PROPERTY(bool strikethroughEnabled READ strikethroughEnabled WRITE setStrikethroughEnabled NOTIFY optionsChanged FINAL)
    Q_PROPERTY(bool extendedAutolinksEnabled READ extendedAutolinksEnabled WRITE setExtendedAutolinksEnabled NOTIFY optionsChanged FINAL)
    Q_PROPERTY(bool tablesEnabled READ tablesEnabled WRITE setTablesEnabled NOTIFY optionsChanged FINAL)
    Q_PROPERTY(bool tagFilterEnabled READ tagFilterEnabled WRITE setTagFilterEnabled NOTIFY optionsChanged FINAL)
    Q_PROPERTY(bool mathEnabled READ mathEnabled WRITE setMathEnabled NOTIFY optionsChanged FINAL)
    Q_PROPERTY(bool inlineMathEnabled READ inlineMathEnabled WRITE setInlineMathEnabled NOTIFY optionsChanged FINAL)
    Q_PROPERTY(bool footnotesEnabled READ footnotesEnabled WRITE setFootnotesEnabled NOTIFY optionsChanged FINAL)
    Q_PROPERTY(QUrl baseUrl READ baseUrl WRITE setBaseUrl NOTIFY baseUrlChanged FINAL)
    Q_PROPERTY(MarkdownResourcePolicy *resourcePolicy READ resourcePolicy WRITE setResourcePolicy NOTIFY resourcePolicyChanged FINAL)
    Q_PROPERTY(quint64 revision READ revision NOTIFY publicationChanged FINAL)
    Q_PROPERTY(bool publicationPending READ publicationPending NOTIFY publicationChanged FINAL)
public:
    explicit MarkdownDocument(QObject *parent = nullptr);
    ~MarkdownDocument() override;
    QString markdown() const { return m_markdown; }
    void setMarkdown(const QString &value);
    bool streamingEnabled() const { return m_streaming; }
    void setStreamingEnabled(bool value);
    bool gfmEnabled() const { return m_gfm; }
    void setGfmEnabled(bool value) { setOption(m_gfm, value); }
    bool taskListsEnabled() const { return m_options.taskLists; }
    void setTaskListsEnabled(bool value) { setOption(m_options.taskLists, value); }
    bool strikethroughEnabled() const { return m_options.strikethrough; }
    void setStrikethroughEnabled(bool value) { setOption(m_options.strikethrough, value); }
    bool extendedAutolinksEnabled() const { return m_options.extendedAutolinks; }
    void setExtendedAutolinksEnabled(bool value) { setOption(m_options.extendedAutolinks, value); }
    bool tablesEnabled() const { return m_options.tables; }
    void setTablesEnabled(bool value) { setOption(m_options.tables, value); }
    bool tagFilterEnabled() const { return m_options.tagFilter; }
    void setTagFilterEnabled(bool value) { setOption(m_options.tagFilter, value); }
    bool mathEnabled() const { return m_options.math; }
    void setMathEnabled(bool value) { setOption(m_options.math, value); }
    bool inlineMathEnabled() const { return m_options.inlineMath; }
    void setInlineMathEnabled(bool value) { setOption(m_options.inlineMath, value); }
    bool footnotesEnabled() const { return m_options.footnotes; }
    void setFootnotesEnabled(bool value) { setOption(m_options.footnotes, value); }
    QUrl baseUrl() const { return m_baseUrl; }
    void setBaseUrl(const QUrl &value);
    MarkdownResourcePolicy *resourcePolicy() const { return m_policy; }
    void setResourcePolicy(MarkdownResourcePolicy *value);
    quint64 revision() const { return m_snapshot->revision; }
    bool publicationPending() const { return revision() != m_generation; }
    std::shared_ptr<const QMarkdownPrivate::DocumentSnapshot> snapshot() const { return m_snapshot; }
    Q_INVOKABLE void appendMarkdown(const QString &chunk);
    Q_INVOKABLE void flushMarkdown();
signals:
    void markdownChanged();
    void streamingEnabledChanged();
    void optionsChanged();
    void baseUrlChanged();
    void resourcePolicyChanged();
    void publicationChanged();
private:
    friend class ViewState;
    QMarkdownPrivate::ParseOptions effectiveOptions() const;
    void setOption(bool &option, bool value);
    void invalidate();
    void publish();
    using Snapshot = QMarkdownPrivate::DocumentSnapshot;
    std::shared_ptr<const Snapshot> m_snapshot;
    QFutureWatcher<std::shared_ptr<Snapshot>> m_watcher;
    QTimer m_timer;
    QString m_markdown;
    QMarkdownPrivate::ParseOptions m_options;
    QUrl m_baseUrl;
    MarkdownResourcePolicy m_defaultPolicy;
    QPointer<MarkdownResourcePolicy> m_policy;
    QMetaObject::Connection m_policyDestroyed;
    quint64 m_generation = 0;
    bool m_retainIdentity = true;
    bool m_streaming = false;
    bool m_gfm = false;
    bool m_active = false;
};
