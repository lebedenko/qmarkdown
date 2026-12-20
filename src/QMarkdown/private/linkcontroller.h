#pragma once
#include "inline.h"
#include <QObject>
#include <QPointer>
#include <QQuickItem>

class ViewState;

// Logical links outlive presentation delegates, but never their source generation.
class LinkController : public QObject
{
    Q_OBJECT
    Q_PROPERTY(int focusedId READ focusedId NOTIFY focusChanged FINAL)
    Q_PROPERTY(bool enabled READ enabled WRITE setEnabled NOTIFY enabledChanged FINAL)
    Q_PROPERTY(QColor color READ color WRITE setColor NOTIFY colorChanged FINAL)
public:
    explicit LinkController(ViewState *state);
    int focusedId() const;
    Q_INVOKABLE bool hasLinkFocus() const { return focusedId() >= 0; }
    bool enabled() const { return m_enabled; }
    void setEnabled(bool value);
    QColor color() const { return m_color; }
    void setColor(const QColor &value);
    void invalidate();
    void rebuildCatalog();
    void enter(bool reverse, int id = -1);
    bool advance(bool reverse);
    void leave();
    Q_INVOKABLE void press(int id);
    QMap<int, QMarkdownPrivate::LinkSpan> catalog;
    void reconcile(const QHash<int, int> &identities);
signals:
    void focusChanged();
    void enabledChanged();
    void colorChanged();
private:
    int m_current = -1;
    ViewState *m_state;
    bool m_enabled = false;
    QColor m_color;
};

void registerSurfaceAccessibility();
