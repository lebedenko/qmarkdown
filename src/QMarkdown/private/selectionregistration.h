#pragma once
#include "viewstate.h"
#include <QQmlParserStatus>

// Declarative lifetime and metadata contract for selection and navigation geometry.
class SelectionRegistration : public QObject, public QQmlParserStatus
{
    Q_OBJECT
    Q_INTERFACES(QQmlParserStatus)
    QML_ANONYMOUS
    Q_PROPERTY(ViewState *coordinator READ coordinator WRITE setCoordinator NOTIFY coordinatorChanged FINAL)
    Q_PROPERTY(QQuickItem *item READ item WRITE setItem NOTIFY itemChanged FINAL)
    Q_PROPERTY(ViewState::SelectionItemKind kind READ kind WRITE setKind NOTIFY metadataChanged FINAL)
public:
    explicit SelectionRegistration(QObject *parent = nullptr) : QObject(parent) {}
    ~SelectionRegistration() override;
    void classBegin() override {}
    void componentComplete() override;
    ViewState *coordinator() const { return m_coordinator; }
    QQuickItem *item() const { return m_item; }
    ViewState::SelectionItemKind kind() const { return m_kind; }
    void setCoordinator(ViewState *value);
    void setItem(QQuickItem *value);
    void setKind(ViewState::SelectionItemKind value);
signals:
    void coordinatorChanged();
    void itemChanged();
    void metadataChanged();
private:
    void detach();
    void update();
    QPointer<ViewState> m_coordinator;
    QPointer<QQuickItem> m_item;
    QMetaObject::Connection m_coordinatorDestroyed, m_itemDestroyed;
    ViewState::SelectionItemKind m_kind = ViewState::TextSelection;
    bool m_complete = false;
};
