#pragma once
#include "presentation.h"
#include "tiles.h"
#include <QFont>
#include <QFutureWatcher>
#include <array>
#include <memory>

class MarkdownStyle;
namespace QMarkdownPrivate
{
struct DocumentSnapshot;
class BlockHeightIndex
{
  public:
    void reset(const QVector<qreal> &values);
    void add(int index, qreal delta);
    qreal prefix(int count) const;
    int at(qreal y) const; // size for positions at or beyond the end
  private:
    QVector<qreal> tree;
};

struct LayoutStyle {
    static LayoutStyle capture(const MarkdownStyle &style);
    QFont body, code, inlineCode;
    std::array<QFont, 6> headings;
    std::array<qreal, 6> separators{};
    qreal logicalDpi = 0;
    qreal spacing = 8, listIndent = 24, quoteIndent = 16, quoteRule = 2, rule = 1;
    qreal inlineX = 4, inlineY = 2, codeX = 0, codeY = 0;
    qreal cellX = 4, cellY = 2, edge = 0;
    bool underline = true;
    bool replaceBullet = false, wrap = true, numbers = false, limit = false;
    int minimumLines = 8, maximumLines = 30;
    qreal codeViewport = 0, ratio = .5;
};
using LayoutRange = QPair<int, int>; // projection offset and length
struct CodePosition
{
    QPointF offset, residual;
    int anchor = -1, length = 0;
    bool bottom = true;
};
struct LayoutRequest {
    QHash<quint64, CodePosition> positions;
    bool interactive = false;
    QHash<quint64, HighlightSpans> tokens;
    std::array<QColor, 12> theme;
    int linkId = -1;
    LayoutRange range{-1, 0};
    std::shared_ptr<const DocumentSnapshot> document;
    LayoutStyle style;
    qreal width = 0, zoom = 1, top = 0, height = 640;
    quint64 generation = 0;
    // Block identities for display objects and actions, projection offsets for inline objects.
    QHash<quint64, QSizeF> objects, actions, indicators;
    QHash<quint64, qreal> renderers;
    QHash<int, QSizeF> images, formulas;
    QHash<int, QImage> pictures;
    QHash<int, std::shared_ptr<const MathRecording>> recordings;
    TilePaint paint;
    bool referenceImage = false; // Single-image reference for raster verification.
    qreal scale = 0, left = 0, visibleWidth = 0;
};
struct BlockGeometry {
    quint64 identity = 0;
    PresentationKind kind{};
    QRectF rect;
    QPointF textOrigin;
    QSizeF natural;
    qreal gutter = 0;
    int start = 0, length = 0;
    bool exact = false;
    QString source, language, info;
    bool fenced = false, standalone = false, custom = false, checked = false;
    qreal taskSize = 0;
    qreal inset = 0, padding = 0, lineHeight = 0;
    CodePosition position;
    QRectF selectable, taskRect;
    struct Line { int start; qreal top, bottom; };
    QVector<Line> lines;
    struct Cell {
        int start, end;
        QRectF rect;
        bool reversed;
    };
    QVector<Cell> cells, atoms;
    QVector<LinkSpan> links;
};
struct LayoutSnapshot {
    int linkId = -1;
    LayoutRange range{-1, 0};
    QHash<quint64, CodePosition> revealed;
    QRectF target, linkTarget;
    QHash<int, QVector<QRectF>> fragments;
    quint64 generation = 0, revision = 0;
    qreal totalHeight = 0, correction = 0, top = 0;
    int pending = 0, hits = 0, evictions = 0, preparations = 0;
    bool suspended = false, viewportExact = false;
    bool exact() const { return !suspended && !pending; }
    QVector<BlockGeometry> blocks;
    QVector<TileRequest> tiles;
    bool tilesExact = false, prefetch = false;
    int paints = 0, tileHits = 0;
    qint64 rasterNs = 0, layoutNs = 0, resident = 0;
};

class DocumentLayout : public QObject
{
    Q_OBJECT
  public:
    explicit DocumentLayout(QObject *parent = nullptr);
    ~DocumentLayout() override;
    void request(LayoutRequest request);
    void resolve(LayoutRange range, int linkId = -1);
    std::shared_ptr<const LayoutSnapshot> snapshot() const { return published; }
  signals:
    void updated();

  private:
    struct State;
    std::shared_ptr<State> state;
    LayoutRequest latest;
    QFutureWatcher<LayoutSnapshot> watcher;
    std::shared_ptr<const LayoutSnapshot> published;
    quint64 serial = 0, running = 0;
    bool active = false;
    void dispatch();
};
} // namespace QMarkdownPrivate
