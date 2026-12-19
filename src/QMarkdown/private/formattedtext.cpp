#include "formattedtext.h"
#include <QFontMetricsF>
#include <QDataStream>
#include <QFontInfo>
#include <QGlyphRun>
#include <QPainter>
#include <QGuiApplication>
#include <QQuickWindow>
#include <QQuickPaintedItem>
#include <QSGTextNode>
#include <QSGRectangleNode>
#include <QScreen>
#include <cmath>

// Surfaces own only drawing. The parent retains layout and interaction coordinates.
// Nodes belong to the scene graph, so Qt destroys them on window invalidation.
class RasterTextSurface final : public QQuickPaintedItem
{
public:
    explicit RasterTextSurface(FormattedText *owner) : QQuickPaintedItem(owner), m_owner(owner)
    {
        setAntialiasing(true);
        setSmooth(false);
    }
    void place();
    void paint(QPainter *painter) override
    {
        ++m_owner->m_rasterPaintCount;
        painter->save();
        painter->translate(-position());
        m_owner->paint(painter);
        painter->restore();
    }
private:
    FormattedText *m_owner;
};
class SceneGraphTextSurface final : public QQuickItem
{
public:
    explicit SceneGraphTextSurface(FormattedText *owner) : QQuickItem(owner), m_owner(owner)
    { setFlag(ItemHasContents); }
protected:
    QSGNode *updatePaintNode(QSGNode *old, UpdatePaintNodeData *) override
    {
        struct Root final : QSGNode {
            QSGNode *layers[FormattedText::LayerCount];
            quint64 revisions[FormattedText::LayerCount] = {};
            Root() {
                for (auto &layer : layers) { layer = new QSGNode; appendChildNode(layer); }
            }
        };
        auto *root = static_cast<Root *>(old);
        const bool fresh = !root;
        if (!root) root = new Root;
        auto &text = *m_owner;
        if (!text.sceneGraphEligible() || !window()) return root;
        for (int layer = 0; layer < FormattedText::LayerCount; ++layer) {
            if (!fresh && root->revisions[layer] == text.m_revisions[layer]) continue;
            auto *branch = root->layers[layer];
            while (auto *child = branch->firstChild()) { branch->removeChildNode(child); delete child; }
            root->revisions[layer] = text.m_revisions[layer];
            const auto rectangle = [&](QRectF rect, QColor color) {
                if (rect.isEmpty() || !color.isValid() || color.alpha() == 0) return;
                auto *node = window()->createRectangleNode();
                node->setRect(rect); node->setColor(color); branch->appendChildNode(node);
            };
            switch (layer) {
            case FormattedText::Code:
                for (const auto &rect : text.m_codeRects) rectangle(rect, text.m_codeBackground);
                break;
            case FormattedText::Search:
                for (bool current : {false, true}) for (const auto &value : text.m_searchRanges) {
                    const auto range = value.toMap();
                    if (range.value("current").toBool() != current) continue;
                    const int start = range.value("start").toInt();
                    for (const auto &rect : text.rangeRectangles(start, start + range.value("length").toInt()))
                        rectangle(rect, current ? text.m_currentSearchColor : text.m_searchColor);
                }
                break;
            case FormattedText::Selection:
                for (const auto &rect : text.selectionRectangles()) rectangle(rect, text.m_selectionColor);
                break;
            case FormattedText::Glyphs: {
                auto *glyphs = window()->createTextNode();
                glyphs->setRenderType(QSGTextNode::QtRendering);
                glyphs->setColor(text.m_color);
                glyphs->setLinkColor(text.m_linkColor);
                // Background-only selection preserves original syntax/link foregrounds.
                glyphs->addTextLayout({}, text.m_layout.get());
                branch->appendChildNode(glyphs);
                break;
            }
            case FormattedText::Focus:
                if (text.m_focusedLink >= 0) for (const auto &value : text.m_links) {
                    const auto link = value.toMap();
                    if (link.value("logicalId", -1).toInt() != text.m_focusedLink) continue;
                    const int start = link.value("start").toInt();
                    for (const auto &rect : text.rangeRectangles(start, start + link.value("length").toInt())) {
                        rectangle({rect.left(), rect.top(), rect.width(), 2}, text.m_focusColor);
                        rectangle({rect.left(), rect.bottom() - 2, rect.width(), 2}, text.m_focusColor);
                        rectangle({rect.left(), rect.top() + 2, 2, rect.height() - 4}, text.m_focusColor);
                        rectangle({rect.right() - 2, rect.top() + 2, 2, rect.height() - 4}, text.m_focusColor);
                    }
                }
                break;
            }
        }
        return root;
    }
private:
    FormattedText *m_owner;
};
bool FormattedText::sceneGraphEligible() const
{
    return m_layout && !m_padded && m_paintedAtoms.isEmpty()
        && (m_codeRects.isEmpty() || m_codeCornerRadius <= 0);
}
void FormattedText::update(int layer)
{
    if (layer < 0) for (auto &revision : m_revisions) ++revision;
    else ++m_revisions[layer];
    if (sceneGraphEligible()) {
        delete m_rasterSurface;
        m_rasterSurface = nullptr;
        if (!m_sceneGraphSurface) m_sceneGraphSurface = new SceneGraphTextSurface(this);
        m_sceneGraphSurface->setSize(size());
        m_sceneGraphSurface->update();
    } else {
        delete m_sceneGraphSurface;
        m_sceneGraphSurface = nullptr;
        if (!m_rasterSurface) m_rasterSurface = new RasterTextSurface(this);
        m_rasterSurface->place();
        m_rasterSurface->update();
    }
}
FormattedText::FormattedText(QQuickItem *parent) : QQuickItem(parent)
{
    connect(this, &QQuickItem::windowChanged, this, &FormattedText::observeWindow);
    observeWindow(window());
    connect(this, &QQuickItem::parentChanged, this, &FormattedText::observeAncestors);
    observeAncestors();
    connect(this, &QQuickItem::xChanged, this, &FormattedText::placeRaster);
    connect(this, &QQuickItem::yChanged, this, &FormattedText::placeRaster);
}
FormattedText::~FormattedText()
{
    // QQuickItem detaches from its window in its base destructor, after the
    // derived slot is no longer callable (and before QObject disconnects it).
    disconnect(this, &QQuickItem::windowChanged, this, &FormattedText::observeWindow);
    disconnect(this, &QQuickItem::parentChanged, this, &FormattedText::observeAncestors);
    for (const auto &connection : m_ancestorConnections) disconnect(connection);
    disconnect(m_windowScreenConnection);
    disconnect(m_screenDpiConnection);
    for (const auto &request : m_mathRequests) if (request.cancellation) *request.cancellation = true;
}
void FormattedText::observeWindow(QQuickWindow *window)
{
    disconnect(m_windowScreenConnection);
    if (window)
        m_windowScreenConnection = connect(window, &QWindow::screenChanged, this,
                                           [this, window] { observeScreen(window); });
    observeScreen(window);
    placeRaster();
}
void FormattedText::observeScreen(QQuickWindow *window)
{
    disconnect(m_screenDpiConnection);
    auto *screen = window ? window->screen() : QGuiApplication::primaryScreen();
    if (screen)
        m_screenDpiConnection = connect(screen, &QScreen::logicalDotsPerInchChanged,
                                       this, [this] { polish(); });
    polish();
}
void FormattedText::itemChange(ItemChange change, const ItemChangeData &data)
{
    QQuickItem::itemChange(change, data);
    if (change == ItemDevicePixelRatioHasChanged) {
        placeRaster();
        // A new pixel ratio can preserve local bounds but still needs new pixels.
        if (m_rasterSurface) m_rasterSurface->update();
    }
}
void FormattedText::setCodeSpans(const QVariantList &value)
{
    if (m_codes == value) return;
    m_codes = value; m_layout.reset(); emit codeSpansChanged(); polish();
}
void FormattedText::setCodeHorizontalPadding(qreal value)
{
    value = std::isfinite(value) ? qMax(qreal(0), value) : 0;
    if (m_codeHorizontalPadding == value) return;
    m_codeHorizontalPadding = value; emit codeHorizontalPaddingChanged(); polish();
}
void FormattedText::setCodeVerticalPadding(qreal value)
{
    value = std::isfinite(value) ? qMax(qreal(0), value) : 0;
    if (m_codeVerticalPadding == value) return;
    m_codeVerticalPadding = value; emit codeVerticalPaddingChanged(); polish();
}
void FormattedText::setText(const QString &value)
{
    if (m_text == value) return;
    m_text = value; m_layout.reset(); emit textChanged(); polish();
}
void FormattedText::setFormatRanges(const QVariantList &value)
{
    if (m_ranges == value) return;
    m_ranges = value; emit formatRangesChanged(); polish();
}
void FormattedText::setFont(const QFont &value)
{
    if (m_font == value && m_font.resolveMask() == value.resolveMask()) return;
    // Native Text ignores resolve-mask-only changes and keeps its initial
    // application font unrounded until a different font is assigned.
    if (m_font != value) m_layoutFont = layoutFont(value);
    m_font = value; emit fontChanged(); polish();
}
void FormattedText::setCodeFont(const QFont &value)
{
    if (m_codeFont == value && m_codeFont.resolveMask() == value.resolveMask()) return;
    m_codeFont = value; emit codeFontChanged(); polish();
}
void FormattedText::setColor(const QColor &value)
{
    if (m_color == value) return;
    m_color = value; emit colorChanged(); polish();
}
void FormattedText::setCodeForeground(const QColor &value)
{
    if (m_codeForeground == value) return;
    m_codeForeground = value; emit codeForegroundChanged(); polish();
}
void FormattedText::setCodeBackground(const QColor &value)
{
    if (m_codeBackground == value) return;
    m_codeBackground = value; emit codeBackgroundChanged(); update(Code);
}
void FormattedText::setCodeCornerRadius(qreal value)
{
    value = std::isfinite(value) ? qMax(qreal(0), value) : 0;
    if (m_codeCornerRadius == value) return;
    m_codeCornerRadius = value; emit codeCornerRadiusChanged(); update(Code);
}
void FormattedText::setHorizontalAlignment(int value)
{
    if (value != Qt::AlignLeft && value != Qt::AlignHCenter && value != Qt::AlignRight) value = Qt::AlignLeft;
    if (m_alignment == value) return;
    m_alignment = value; emit horizontalAlignmentChanged(); polish();
}
void FormattedText::setLayoutWidth(qreal value)
{
    value = std::isfinite(value) ? qMax(qreal(0), value) : 0;
    if (m_layoutWidth == value) return;
    m_layoutWidth = value; emit layoutWidthChanged(); polish();
}
void FormattedText::setFormulaSpans(const QVariantList &v) {
    if (m_formulas == v) return;
    m_formulas = v; emit mathInputsChanged(); polish();
}
void FormattedText::setMathRenderingEnabled(bool v) {
    if (m_mathEnabled == v) return;
    m_mathEnabled = v; refreshMath(); emit mathInputsChanged(); polish();
}
void FormattedText::setMathColor(const QColor &v) {
    if (m_mathColor == v) return;
    m_mathColor = v; emit mathInputsChanged(); polish();
}
void FormattedText::setMathScale(qreal v) {
    v = std::isfinite(v) && v > 0 ? v : 1;
    if (m_mathScale == v) return;
    m_mathScale = v; emit mathInputsChanged(); polish();
}
void FormattedText::refreshMath() {
    const qreal size = QFontMetricsF(m_layoutFont).height() > 0
        ? (m_layoutFont.pixelSize() > 0 ? m_layoutFont.pixelSize()
           : QFontInfo(m_layoutFont).pixelSize()) * m_mathScale : 0;
    QByteArray key;
    QDataStream stream(&key, QIODevice::WriteOnly);
    stream << m_text << m_formulas << size << m_mathColor << m_mathEnabled;
    if (key == m_mathKey) return;
    m_mathKey = key;
    const auto generation = ++m_mathGeneration;
    for (const auto &request : m_mathRequests) if (request.cancellation) *request.cancellation = true;
    m_mathRequests.clear();
    if (!m_mathEnabled) return;
    int end = 0;
    for (const auto &v : m_formulas) {
        const auto span = v.toMap();
        const int start = span.value("start").toInt(), length = span.value("length").toInt();
        if (start < end || length <= 0 || start > m_text.size() || length > m_text.size() - start) continue;
        end = start + length;
        const int index = m_mathRequests.size();
        m_mathRequests.append({start, length, {}, {}});
        m_mathRequests[index].cancellation = QMarkdownPrivate::requestMath(this, m_text.mid(start, length),
            size, m_mathColor, QMarkdownPrivate::MathMode::Text,
            [this, generation, index](auto recording) {
                if (generation != m_mathGeneration) return;
                m_mathRequests[index].recording = recording;
                polish();
            });
    }
}
QPair<int, int> FormattedText::atomAt(qreal x, qreal y) const {
    const QPointF point = QPointF(x, y);
    for (const auto &atom : m_paintedAtoms)
        if (atom.rect.contains(point)) return {atom.start, atom.end};
    return {-1, -1};
}
void FormattedText::updatePolish()
{
    refreshMath();
    prepare();
    setSize(m_layoutWidth > 0 ? QSizeF(qMax(m_layoutWidth, m_logicalWidth), m_logicalHeight) : QSizeF());
    emit layoutChanged();
    update();
}
void FormattedText::observeAncestors()
{
    for (const auto &connection : m_ancestorConnections) disconnect(connection);
    m_ancestorConnections.clear();
    for (auto *ancestor = parentItem(); ancestor; ancestor = ancestor->parentItem()) {
        m_ancestorConnections.append(connect(ancestor, &QQuickItem::xChanged, this, &FormattedText::placeRaster));
        m_ancestorConnections.append(connect(ancestor, &QQuickItem::yChanged, this, &FormattedText::placeRaster));
        m_ancestorConnections.append(connect(ancestor, &QQuickItem::parentChanged, this, &FormattedText::observeAncestors));
    }
    placeRaster();
}
void FormattedText::placeRaster()
{
    if (m_rasterSurface) m_rasterSurface->place();
}
void RasterTextSurface::place()
{
    if (m_owner->m_inkBounds.isEmpty()) { setSize({}); return; }
    const auto bounds = m_owner->m_inkBounds.adjusted(-1, -1, 1, 1);
    const qreal dpr = window() ? window()->effectiveDevicePixelRatio() : 1;
    // Only the approved padded, atom-free path retains its original raster
    // phase. Ancestor translations then move the texture without dirtying it.
    int grid = 1;
    for (; grid <= 120; ++grid)
        if (std::abs(grid * dpr - std::round(grid * dpr)) < 1e-7) break;
    const bool retained = m_owner->m_padded && m_owner->m_paintedAtoms.isEmpty() && grid <= 120;
    setSmooth(retained);
    const QPointF origin = retained ? QPointF() : m_owner->mapToScene(QPointF());
    const QRectF scene = bounds.translated(origin);
    const QPointF topLeft(std::floor(scene.left() * dpr) / dpr,
                          std::floor(scene.top() * dpr) / dpr);
    const QPointF bottomRight(std::ceil(scene.right() * dpr) / dpr,
                              std::ceil(scene.bottom() * dpr) / dpr);
    const QPointF local = topLeft - origin;
    // QQuickPaintedItem quantizes its scene-graph extent to whole logical pixels
    // before independently rounding the image allocation. Expand to the common
    // logical/physical grid, so both operations preserve an exact DPR transform.
    if (grid > 120) {
        // Keep the previous renderer at exotic scales outside this prototype's
        // qualification range. Never leave a newly created item without bounds.
        const QPointF legacy(std::floor(bounds.left()), std::floor(bounds.top()));
        setPosition(legacy);
        setSize(QSizeF(std::ceil(bounds.right()) - legacy.x(),
                       std::ceil(bounds.bottom()) - legacy.y()));
        update();
        return;
    }
    const QSizeF size(std::ceil((bottomRight.x() - topLeft.x()) / grid - 1e-9) * grid,
                      std::ceil((bottomRight.y() - topLeft.y()) / grid - 1e-9) * grid);
    const bool changed = position() != local || QSizeF(width(), height()) != size;
    setPosition(local);
    setSize(size);
    if (changed) update();
}
void FormattedText::paint(QPainter *painter)
{
    if (!m_layout) return;
    painter->save();
    painter->setPen(Qt::NoPen);
    painter->setBrush(m_codeBackground);
    for (const auto &rect : m_codeRects)
        painter->drawRoundedRect(rect, m_codeCornerRadius, m_codeCornerRadius);
    for (bool current : {false, true}) {
        painter->setBrush(current ? m_currentSearchColor : m_searchColor);
        for (const auto &value : m_searchRanges) {
            const auto range = value.toMap();
            if (range.value("current").toBool() != current) continue;
            const int start = range.value("start").toInt();
            for (const auto &rect : rangeRectangles(start, start + range.value("length").toInt())) painter->drawRect(rect);
        }
    }
    painter->setBrush(m_selectionColor);
    for (const auto &rect : selectionRectangles()) painter->drawRect(rect);
    paintForeground(painter);
    if (m_focusedLink >= 0) {
        painter->setPen(QPen(m_focusColor, 2));
        painter->setBrush(Qt::NoBrush);
        for (const auto &value : m_links) {
            const auto link = value.toMap();
            if (link.value("logicalId", -1).toInt() != m_focusedLink) continue;
            const int start = link.value("start").toInt();
            for (const auto &rect : rangeRectangles(start, start + link.value("length").toInt()))
                painter->drawRect(rect.adjusted(1, 1, -1, -1));
        }
    }
    painter->restore();
}

void FormattedText::setLinkSpans(const QVariantList &value)
{
    if (m_links == value) return;
    m_links = value; m_layout.reset(); emit linkSpansChanged(); polish();
}
void FormattedText::setLinkColor(const QColor &value)
{
    if (m_linkColor == value) return;
    m_linkColor = value; emit linkColorChanged(); polish();
}
void FormattedText::setLinkUnderline(bool value)
{
    if (m_linkUnderline == value) return;
    m_linkUnderline = value; emit linkUnderlineChanged(); polish();
}
int FormattedText::linkAt(qreal x, qreal y) const
{
    return PreparedTextLayout::linkAt(x, y);
}
QString FormattedText::linkDestination(int identity) const
{
    return identity >= 0 && identity < m_links.size()
        ? m_links[identity].toMap().value("destination").toString() : QString();
}

void FormattedText::setSelectionStart(int value)
{
    if (m_selectionStart == value) return;
    m_selectionStart = value; emit selectionChanged(); update(Selection);
}
void FormattedText::setSelectionEnd(int value)
{
    if (m_selectionEnd == value) return;
    m_selectionEnd = value; emit selectionChanged(); update(Selection);
}
void FormattedText::setSelectionColor(const QColor &value)
{
    if (m_selectionColor == value) return;
    m_selectionColor = value; emit selectionChanged(); update(Selection);
}
QVector<QRectF> FormattedText::selectionRectangles() const
{
    return rangeRectangles(m_selectionStart, m_selectionEnd);
}
QVector<QRectF> FormattedText::rangeRectangles(int start, int end) const
{
    return PreparedTextLayout::rangeRectangles(start, end);
}
int FormattedText::cursorAt(qreal x, qreal y) const
{
    return PreparedTextLayout::cursorAt(x, y);
}

int FormattedText::characterAt(qreal x, qreal y) const
{
    return PreparedTextLayout::characterAt(x, y);
}

void FormattedText::setSearchRanges(const QVariantList &value)
{
    if (m_searchRanges == value) return;
    m_searchRanges = value; emit searchPaintingChanged(); update(Search);
}
void FormattedText::setSearchHighlightColor(const QColor &value)
{
    if (m_searchColor == value) return;
    m_searchColor = value; emit searchPaintingChanged(); update(Search);
}
void FormattedText::setCurrentSearchHighlightColor(const QColor &value)
{
    if (m_currentSearchColor == value) return;
    m_currentSearchColor = value; emit searchPaintingChanged(); update(Search);
}

QRectF FormattedText::sourceRectangleAt(int position) const
{
    return PreparedTextLayout::sourceRectangleAt(position);
}
