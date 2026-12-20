#pragma once
#include "documentlayout.h"
#include "viewstate.h"
#include <QAccessible>

namespace QMarkdownPrivate
{
class DocumentSurface : public QQuickItem
{
    Q_OBJECT
    Q_PROPERTY(ViewState *coordinator READ coordinator WRITE setCoordinator NOTIFY coordinatorChanged)
    Q_PROPERTY(QColor matchColor MEMBER matchColor NOTIFY colorsChanged)
    Q_PROPERTY(QColor currentColor MEMBER currentColor NOTIFY colorsChanged)
    Q_PROPERTY(qreal zoom READ zoom WRITE setZoom NOTIFY zoomChanged)
    Q_PROPERTY(bool registeredMath MEMBER registeredMath NOTIFY presentationChanged)
    Q_PROPERTY(bool replaceBullet MEMBER replaceBullet NOTIFY presentationChanged)
    Q_PROPERTY(qreal contentHeight READ contentHeight NOTIFY statusChanged)
    Q_PROPERTY(bool exact READ exact NOTIFY statusChanged)
    Q_PROPERTY(bool pending READ pending NOTIFY statusChanged)
  public:
    DocumentSurface();
    Q_INVOKABLE QVariantList extensions() const;
    Q_INVOKABLE void pan(QString id, QPointF offset);
    Q_INVOKABLE void syntax(QString id, QObject *request);
    Q_INVOKABLE void measure(QString id, qreal height);
    Q_INVOKABLE void measureExtension(QString id, bool task, QSizeF size);
    Q_INVOKABLE void resetExtensions(bool task);
    Q_INVOKABLE void resetMeasurements();
    ~DocumentSurface() override;
    int linkAt(QQuickItem *source, QPointF point) const;
    void revealLink(int id);
    struct Semantic {
        QAccessible::Role role;
        QString name, value;
        int id = -1, offset = -1;
        bool checked = false;
        QRect screen;
        QPointer<QObject> object;
    };
    QVector<Semantic> semantics;
    QHash<int, int> linkRows, textRows, taskRows;
    QSet<int> visibleRows;
    int focusedRow = -1;
    void rebuildAccessibility(const QVector<PresentationBlock> &blocks);
    void updateAccessibility();
    void notifyFocus();
    void focusInEvent(QFocusEvent *) override;
    void focusOutEvent(QFocusEvent *) override;
    void keyPressEvent(QKeyEvent *) override;
    void hoverEnterEvent(QHoverEvent *event) override { hoverMoveEvent(event); }
    void hoverMoveEvent(QHoverEvent *) override;
    void hoverLeaveEvent(QHoverEvent *) override;
    struct Hit {
        int cursor = -1, character = -1, start = -1, length = 0;
        bool atomic = false, image = false;
    };
    Hit hitTest(QQuickItem *source, QPointF point) const;
    ViewState *coordinator() const { return view; }
    void setCoordinator(ViewState *);
    qreal zoom() const { return factor; }
    void setZoom(qreal);
    qreal contentHeight() const { return frame ? frame->totalHeight : 0; }
    bool exact() const { return !dirty && frame && frame->generation == serial && frame->exact(); }
    bool pending() const { return !visibleRect.isEmpty() && !exact(); }
    bool complete() const
    {
        return frame && frame->generation == serial && frame->tilesExact && composed.load() == serial;
    }
    std::shared_ptr<const LayoutSnapshot> snapshot() const { return frame; }
    std::atomic<quint64> composed{0};
    std::atomic<qint64> uploads{0}, creationNs{0}, textureBytes{0};
  signals:
    void coordinatorChanged();
    void retireControls();
    void controlsChanged();
    void statusChanged();
    void zoomChanged();
    void presentationChanged();
    void colorsChanged();
    void correction(qreal delta);
  private slots:
    void invalidate();

  private:
    struct FormulaRequest
    {
        quint64 displayId = 0;
        MathCancellation cancellation;
        std::shared_ptr<const MathRecording> result;
    };
    QHash<int, FormulaRequest> formulas;
    QByteArray formulaKey;
    void addMath(LayoutRequest &request);
    void cancelMath();
    QHash<quint64, HighlightSpans> tokens;
    QHash<quint64, QSizeF> headers, indicators;
    QHash<quint64, qreal> renderers;
    QHash<quint64, CodePosition> positions;
    void refreshCursor();
    void retireAccessibility();
    bool hovering = false;
    QPointF pointer, screenOrigin;
    int pendingLink = -1;
    int enteringLink = -1;
    QMetaObject::Connection focusConnection;
    QPointer<QQuickItem> filteredControl;
    bool eventFilter(QObject *object, QEvent *event) override;
    bool advanceFocus(bool reverse, bool entering = false);
    QRectF focusedRect;
    bool validGeometry() const;
    QColor matchColor, currentColor, selectionColor;
    struct Highlight { QRectF rect; bool current, image, selected; };
    QVector<Highlight> highlights;
    void refreshHighlights();
    void navigate();
    void watchStyle();
    void sync();
    QSGNode *updatePaintNode(QSGNode *, UpdatePaintNodeData *) override;
    QPointer<ViewState> view;
    DocumentLayout layout;
    std::shared_ptr<const LayoutSnapshot> frame;
    QMetaObject::Connection tick, screenConnection, dpiConnection;
    QList<QMetaObject::Connection> watches;
    QRectF visibleRect;
    QPointF snap;
    qreal factor = 1, scale = 0, lastWidth = 0;
    quint64 serial = 0;
    bool picturesStale = false;
    bool registeredMath = false, dirty = true, replaceBullet = false;
};
} // namespace QMarkdownPrivate
