#include "preparedtextlayout.h"
#include "inline.h"
#include "formatintervals.h"
#include <QFontMetricsF>
#include <QPainter>
#include <algorithm>
#include <cmath>
#include <limits>

namespace QMarkdownPrivate {
QFont PreparedTextLayout::layoutFont(QFont font)
{
    // Match native Qt Quick Text's half-point layout resolution while keeping
    // the public font and its resolve mask untouched.
    if (font.pointSizeF() > 0)
        font.setPointSizeF(qRound(font.pointSizeF() * 2) / qreal(2));
    return font;
}

void PreparedTextLayout::prepare()
{
    m_paintedAtoms.clear();
    m_referenceRuns.clear();
    m_layout.reset();
    m_codeRects.clear();
    m_cursorCells.clear();
    m_cursorLines.clear();
    m_paintedRuns.clear();
    m_hitRegions.clear();
    m_padded = false;
    m_logicalHeight = 0;
    m_logicalWidth = 0;
    m_sourceLines.clear();
    if (m_layoutWidth > 0) {
        QVector<Formula> layoutRequests = m_mathRequests;
        int referenceEnd = 0;
        for (const auto &value : m_references) {
            const auto span = value.toMap();
            const int start = span.value("start").toInt(), length = span.value("length").toInt();
            const int number = span.value("number").toInt();
            if (number <= 0 || start < referenceEnd || length <= 0 || start > m_text.size() || length > m_text.size() - start) continue;
            referenceEnd = start + length;
            QFont labelFont = m_layoutFont;
            if (labelFont.pixelSize() > 0) labelFont.setPixelSize(qMax(1, qRound(labelFont.pixelSize() * .75)));
            else labelFont.setPointSizeF(qMax(qreal(.5), labelFont.pointSizeF() * .75));
            const QString label = QString::number(number);
            QTextLayout labelLayout(label, labelFont);
            labelLayout.beginLayout(); auto line = labelLayout.createLine(); line.setLineWidth(100000); labelLayout.endLayout();
            const qreal rise = QFontMetricsF(m_layoutFont).ascent() * .35;
            auto recording = std::make_shared<QMarkdownPrivate::MathRecording>();
            recording->ascent = line.ascent() + rise;
            recording->descent = qMax(qreal(0), line.descent() - rise);
            recording->size = {line.naturalTextWidth(), recording->ascent + recording->descent};
            if (m_deferReferenceColor) {
                m_referenceRuns.insert(start, labelLayout.glyphRuns());
            } else {
                QPainter painter(&recording->picture);
                painter.setPen(m_linkColor); labelLayout.draw(&painter, {});
            }
            layoutRequests.append({start, length, {}, recording, true});
        }
        std::sort(layoutRequests.begin(), layoutRequests.end(), [](const Formula &a, const Formula &b) { return a.start < b.start; });
        QString layoutText;
        m_layoutToProjection.clear();
        QVector<int> atoms;
        int source = 0;
        for (int i = 0; i < layoutRequests.size(); ++i) {
            const auto &formula = layoutRequests[i];
            if (!formula.recording || (!formula.reference && formula.recording->size.width() > m_layoutWidth) || formula.start < source) continue;
            while (source < formula.start) {
                m_layoutToProjection.append(source); atoms.append(-1); layoutText += m_text[source++];
            }
            m_layoutToProjection.append(source); atoms.append(i); layoutText += QChar::ObjectReplacementCharacter;
            source += formula.length;
        }
        while (source < m_text.size()) {
            m_layoutToProjection.append(source); atoms.append(-1); layoutText += m_text[source++];
        }
        m_layoutToProjection.append(source);
        const bool hasAtoms = std::any_of(atoms.cbegin(), atoms.cend(), [](int i) { return i >= 0; });
        auto remap = [&](const QVariantList &spans) {
            QVariantList result;
            for (const auto &v : spans) {
                auto span = v.toMap();
                const int start = span.value("start").toInt();
                const int length = span.value("length").toInt();
                if (start < 0 || length <= 0 || start > m_text.size() || length > m_text.size() - start) continue;
                const auto begin = std::lower_bound(m_layoutToProjection.cbegin(), m_layoutToProjection.cend(), start);
                const auto end = std::lower_bound(m_layoutToProjection.cbegin(), m_layoutToProjection.cend(), start + length);
                span["start"] = int(begin - m_layoutToProjection.cbegin()); span["length"] = int(end - begin);
                result.append(span);
            }
            return result;
        };
        const auto ranges = remap(m_ranges), linkSpans = remap(m_links), codeSpans = remap(m_codes);

        // QTextLayout is a paragraph layout: use its native line separator for
        // decoded LF characters, keeping every UTF-16 range offset unchanged.
        layoutText.replace(u'\n', QChar::LineSeparator);
        m_layout = std::make_unique<QTextLayout>(layoutText, m_layoutFont);
        m_layout->setCacheEnabled(true);
        QTextOption option;
        option.setWrapMode(m_wrapEnabled ? QTextOption::WrapAtWordBoundaryOrAnywhere : QTextOption::NoWrap);
        m_padded = hasAtoms || (m_codeHorizontalPadding > 0 || m_codeVerticalPadding > 0)
            && std::any_of(ranges.cbegin(), ranges.cend(), [](const QVariant &range) {
                return range.toMap().value("flags").toInt() & QMarkdownPrivate::Code;
            });
        option.setAlignment(m_padded ? Qt::AlignLeft : Qt::Alignment(m_alignment));
        m_layout->setTextOption(option);
        QList<QTextLayout::FormatRange> formats;
        const auto intervals = QMarkdownPrivate::prepareFormatIntervals(int(layoutText.size()), ranges, linkSpans);
        for (const auto &interval : intervals) {
            const int start = interval.start, length = interval.length, flags = interval.flags;
            const bool linked = interval.linked;
            QFont resolved = flags & QMarkdownPrivate::Code ? m_codeFont.resolve(m_layoutFont) : m_layoutFont;
            if ((flags & QMarkdownPrivate::Code) && (m_codeFont.resolveMask() & QFont::SizeResolved))
                resolved = layoutFont(resolved);
            if (flags & QMarkdownPrivate::Emphasis) resolved.setItalic(true);
            if (flags & QMarkdownPrivate::Strong) resolved.setWeight(qMax(resolved.weight(), QFont::Bold));
            if (flags & QMarkdownPrivate::Strikethrough) resolved.setStrikeOut(true);
            QTextCharFormat format;
            format.setFont(resolved);
            if ((flags & QMarkdownPrivate::Code) && m_codeForeground.isValid())
                format.setForeground(m_codeForeground);
            if (linked) {
                format.setForeground(m_linkColor);
                format.setFontUnderline(m_linkUnderline);
            }
            formats.append({start, length, format});
        }
        QVector<int> codes(layoutText.size(), -1), links(layoutText.size(), -1), formatIdentities(layoutText.size(), -1);
        int formatEnd = 0, formatIdentity = 0;
        for (const auto &interval : intervals) {
            for (int pos = formatEnd; pos < interval.start; ++pos)
                formatIdentities[pos] = formatIdentity;
            ++formatIdentity;
            formatEnd = interval.start + interval.length;
            for (int pos = interval.start; pos < formatEnd; ++pos)
                formatIdentities[pos] = formatIdentity;
            ++formatIdentity;
        }
        for (int pos = formatEnd; pos < layoutText.size(); ++pos)
            formatIdentities[pos] = formatIdentity;
        auto mapSpan = [&](const QVariantMap &span, QVector<int> &map, int identity) {
            const qint64 start = span.value("start").toLongLong();
            const qint64 length = span.value("length").toLongLong();
            if (start < 0 || length <= 0 || start > map.size() || length > map.size() - start) return;
            const qint64 end = start + length;
            for (qint64 pos = qMax(qint64(0), start); pos < qMin(qint64(map.size()), end); ++pos)
                map[int(pos)] = identity;
        };
        for (int i = 0; i < codeSpans.size(); ++i) mapSpan(codeSpans[i].toMap(), codes, i);
        // Direct private consumers may provide only effective ranges.
        if (codeSpans.isEmpty()) for (int i = 0; i < ranges.size(); ++i)
            if (ranges[i].toMap().value("flags").toInt() & QMarkdownPrivate::Code)
                mapSpan(ranges[i].toMap(), codes, i);
        for (int i = 0; i < linkSpans.size(); ++i) mapSpan(linkSpans[i].toMap(), links, i);
        // A custom format property preserves individual code shaping boundaries
        // even when their effective fonts and colors are identical.
        if (m_padded && !codeSpans.isEmpty()) {
            QList<QTextLayout::FormatRange> split;
            for (const auto &format : formats) {
                for (int start = format.start; start < format.start + format.length;) {
                    int end = start + 1;
                    while (end < format.start + format.length && codes[end] == codes[start]) ++end;
                    auto part = format.format;
                    if (codes[start] >= 0) part.setProperty(QTextFormat::UserProperty, codes[start]);
                    split.append({start, end - start, part});
                    start = end;
                }
            }
            formats = split;
        }
        QVector<QColor> tokenColors(m_foregroundRanges.isEmpty() ? 0 : layoutText.size());
        for (const auto &value : m_foregroundRanges) {
            const auto range = value.toMap();
            const qint64 start = range.value("start").toLongLong();
            const qint64 length = range.value("length").toLongLong();
            const QColor color = range.value("color").value<QColor>();
            if (start < 0 || length <= 0 || start >= layoutText.size() || !color.isValid()) continue;
            const int end = int(start + qMin(length, qint64(layoutText.size()) - start));
            QTextCharFormat format; format.setForeground(color);
            formats.append({int(start), end - int(start), format});
            for (int pos = int(start); pos < end; ++pos) tokenColors[pos] = color;
        }
        // The painter gives links precedence over syntax colors. Encode that
        // same precedence in the prepared layout consumed by the text node.
        if (!m_foregroundRanges.isEmpty()) for (const auto &value : linkSpans) {
            const auto link = value.toMap();
            QTextCharFormat format; format.setForeground(m_linkColor);
            formats.append({link.value("start").toInt(), link.value("length").toInt(), format});
        }
        m_layout->setFormats(formats);
        struct Cell { int source, code; QRectF rect; qreal shift = 0; bool reversed = false; };
        auto cellsFor = [&](QTextLine line) {
            // cursorToX clamps overflowing glyph cells to the assigned width.
            // Qt's natural width is the minimum preserving this break position.
            const qreal originalWidth = line.width();
            if (line.naturalTextWidth() > originalWidth) line.setLineWidth(line.naturalTextWidth());
            const qreal alignmentShift = m_padded ? 0 : (originalWidth - line.width())
                * (m_alignment == Qt::AlignRight ? 1 : m_alignment == Qt::AlignHCenter ? .5 : 0);
            QVector<Cell> cells;
            for (int pos = line.textStart(); pos < line.textStart() + line.textLength(); ++pos) {
                if (!m_layout->isValidCursorPosition(pos) || layoutText[pos] == QChar::LineSeparator) continue;
                const qreal a = line.cursorToX(pos, QTextLine::Leading), b = line.cursorToX(pos, QTextLine::Trailing);
                if (a != b || atoms[pos] >= 0) cells.append({pos, codes[pos], QRectF(qMin(a, b) + alignmentShift, line.y(), std::abs(a - b), line.height()), 0, a > b});
            }
            if (!m_padded && line.width() != originalWidth) line.setLineWidth(originalWidth);
            std::stable_sort(cells.begin(), cells.end(), [](const Cell &a, const Cell &b) { return a.rect.left() < b.rect.left(); });
            return cells;
        };
        auto startsFragment = [](const QVector<Cell> &cells, int i) {
            return cells[i].code >= 0 && (i == 0 || cells[i - 1].code != cells[i].code
                || cells[i].rect.left() > cells[i - 1].rect.right() + .01);
        };
        struct Gutter { int left, right; qreal boundary; };
        auto cacheLine = [&](QTextLine line, const QVector<qreal> &shifts, qreal align,
                             const QVector<Gutter> &gutters = {}) {
            struct Strike { int fragment = -1; QLineF line; qreal thickness = 0; };
            QHash<int, Strike> strikes;
            // Retrieve each shaped line once, then partition glyphs by paint
            // format, color and padding shift. Qt retains fallback fonts and decoration flags.
            const auto runs = line.glyphRuns(-1, -1, QTextLayout::RetrieveGlyphIndexes
                | QTextLayout::RetrieveGlyphPositions | QTextLayout::RetrieveStringIndexes);
            for (const auto &run : runs) {
                const auto positions = run.positions(); const auto indexes = run.stringIndexes();
                const auto glyphs = run.glyphIndexes();
                QList<quint32> paintedGlyphs;
                auto paintedIndexes = indexes; paintedIndexes.clear();
                QList<QPointF> paintedPositions;
                QColor color;
                qreal fragmentShift = 0;
                int paletteIndex = 0;
                int fragmentFormat = -1;
                auto flush = [&] {
                    if (paintedGlyphs.isEmpty()) return;
                    auto painted = run;
                    painted.setGlyphIndexes(paintedGlyphs);
                    // Keep the shaped glyph coordinates and painter transform;
                    // decorations use logical font metrics in the same space.
                    qreal left = paintedPositions.first().x();
                    for (const auto &position : paintedPositions) left = qMin(left, position.x());
                    const QPointF origin(left, 0);
                    for (auto &position : paintedPositions) position -= origin;
                    painted.setPositions(paintedPositions);
                    painted.setStringIndexes(paintedIndexes);
                    QRectF ink;
                    for (int i = 0; i < paintedGlyphs.size(); ++i)
                        ink = ink.united(run.rawFont().boundingRect(paintedGlyphs[i]).translated(paintedPositions[i]));
                    QVector<Decoration> decorations;
                    if (run.underline() || run.strikeOut() || run.overline()) {
                        const auto font = run.rawFont();
                        const auto advances = font.advancesForGlyphIndexes(paintedGlyphs);
                        qreal right = 0;
                        for (int i = 0; i < paintedGlyphs.size(); ++i)
                            right = qMax(right, paintedPositions[i].x() + advances[i].x());
                        const qreal baseline = paintedPositions.first().y();
                        const qreal thickness = font.lineThickness();
                        auto includeDecoration = [&](qreal y) {
                            decorations.append({QLineF(0, y, right, y), thickness});
                            ink = ink.united(QRectF(0, y - thickness / 2, right, thickness));
                        };
                        if (run.underline()) includeDecoration(baseline + font.underlinePosition());
                        if (run.strikeOut()) {
                            includeDecoration(baseline - font.ascent() / 3);
                            const Strike strike{int(m_paintedRuns.size()),
                                decorations.last().line.translated(origin), thickness};
                            for (auto source : paintedIndexes) {
                                while (source > quint32(line.textStart()) && !m_layout->isValidCursorPosition(source)) --source;
                                strikes.insert(int(source), strike);
                            }
                        }
                        if (run.overline()) includeDecoration(baseline - font.ascent());
                    }
                    painted.setBoundingRect(ink);
                    m_paintedRuns.append({painted, color, origin, decorations, paletteIndex});
                    paintedGlyphs.clear(); paintedPositions.clear(); paintedIndexes.clear();
                };
                for (int i = 0; i < positions.size(); ++i) {
                    int source = int(indexes[i]);
                    while (source > line.textStart() && !m_layout->isValidCursorPosition(source)) --source;
                    if (atoms[source] >= 0) { flush(); continue; }
                    const QColor foreground = links[source] >= 0 ? m_linkColor
                        : !tokenColors.isEmpty() && tokenColors[source].isValid() ? tokenColors[source]
                        : codes[source] >= 0 && m_codeForeground.isValid() ? m_codeForeground : m_color;
                    const int role = links[source] >= 0 ? 1 : codes[source] >= 0 ? 2 : 0;
                    const qreal glyphShift = shifts[source - line.textStart()];
                    if (foreground != color || role != paletteIndex || glyphShift != fragmentShift || formatIdentities[source] != fragmentFormat) {
                        flush(); paletteIndex = role; color = foreground; fragmentShift = glyphShift; fragmentFormat = formatIdentities[source];
                    }
                    auto position = positions[i];
                    position.rx() += shifts[source - line.textStart()] + align;
                    paintedGlyphs.append(glyphs[i]); paintedPositions.append(position); paintedIndexes.append(indexes[i]);
                }
                flush();
            }
            for (const auto &gutter : gutters) {
                if (!strikes.contains(gutter.left) || !strikes.contains(gutter.right)) continue;
                const auto left = strikes.value(gutter.left), right = strikes.value(gutter.right);
                const QLineF connector(left.line.p2(), right.line.p1());
                if (connector.dx() <= 0) continue;
                auto append = [&](const Strike &style, QPointF from, QPointF to) {
                    auto &fragment = m_paintedRuns[style.fragment];
                    const QLineF segment(from - fragment.origin, to - fragment.origin);
                    fragment.decorations.append({segment, style.thickness});
                    const qreal half = style.thickness / 2;
                    fragment.glyphs.setBoundingRect(fragment.glyphs.boundingRect().united(
                        QRectF(segment.p1(), segment.p2()).normalized().adjusted(-half, -half, half, half)));
                };
                if (codes[gutter.left] >= 0 && codes[gutter.right] >= 0) {
                    const QPointF boundary = connector.pointAt(qBound(qreal(0),
                        (gutter.boundary - connector.x1()) / connector.dx(), qreal(1)));
                    append(left, connector.p1(), boundary);
                    append(right, boundary, connector.p2());
                } else append(codes[gutter.left] >= 0 ? left : right, connector.p1(), connector.p2());
            }
        };
        m_layout->beginLayout();
        while (true) {
            auto line = m_layout->createLine();
            if (!line.isValid()) break;
            line.setLineWidth(m_layoutWidth);
            if (!m_padded) {
                line.setPosition(QPointF(0, m_logicalHeight));
                for (const auto &cell : cellsFor(line)) {
                    m_cursorCells.append({cell.source, m_layout->nextCursorPosition(cell.source), cell.rect, cell.reversed});
                }
                m_cursorLines.append({line.textStart(), line.y(), line.y() + line.height()});
                cacheLine(line, QVector<qreal>(line.textLength(), 0), 0);
                m_logicalHeight += line.height();
                continue;
            }
            qreal budget = 0;
            int count = 0;
            QVector<Cell> cells;
            while (true) {
                cells = cellsFor(line); count = 0;
                for (int i = 0; i < cells.size(); ++i) if (startsFragment(cells, i)) ++count;
                qreal reservation = 2 * m_codeHorizontalPadding * count;
                for (const auto &cell : cells) if (atoms[cell.source] >= 0)
                    reservation += layoutRequests[atoms[cell.source]].recording->size.width() - cell.rect.width();
                if (reservation <= budget + .01) break;
                budget = reservation;
                line.setLineWidth(qMax(qreal(.01), m_layoutWidth - budget));
            }
            // Zero-advance adjacent object placeholders can all survive even a
            // near-zero line width. Force an earlier logical boundary until the
            // measured advances fit; always retain at least one grapheme/atom.
            while (cells.size() > 1) {
                qreal measured = line.naturalTextWidth() + 2 * m_codeHorizontalPadding * count;
                for (const auto &cell : cells) if (atoms[cell.source] >= 0)
                    measured += layoutRequests[atoms[cell.source]].recording->size.width() - cell.rect.width();
                if (measured <= m_layoutWidth + .01) break;
                const int previousLength = line.textLength();
                const int columns = m_layout->previousCursorPosition(line.textStart() + previousLength) - line.textStart();
                line.setNumColumns(qMax(1, columns), m_layoutWidth);
                if (line.textLength() >= previousLength) break;
                cells = cellsFor(line); count = 0;
                for (int i = 0; i < cells.size(); ++i) if (startsFragment(cells, i)) ++count;
            }
            const qreal vertical = count ? m_codeVerticalPadding : 0;
            qreal ascent = line.ascent(), descent = line.descent();
            for (const auto &cell : cells) if (atoms[cell.source] >= 0) {
                const auto &recording = layoutRequests[atoms[cell.source]].recording;
                ascent = qMax(ascent, recording->ascent); descent = qMax(descent, recording->descent);
            }
            const qreal extraTop = ascent - line.ascent(), extraBottom = descent - line.descent();
            const qreal previousY = line.y();
            line.setPosition({0, m_logicalHeight + vertical + extraTop});
            // Moving the baseline does not change shaping or cursor advances.
            for (auto &cell : cells) cell.rect.translate(0, line.y() - previousY);
            qreal shift = 0;
            QVector<qreal> shifts(line.textLength(), 0);
            QVector<QRectF> fragments;
            for (int i = 0; i < cells.size(); ++i) {
                auto &cell = cells[i];
                const bool first = startsFragment(cells, i);
                const bool last = cell.code >= 0 && (i + 1 == cells.size() || cells[i + 1].code != cell.code
                    || cells[i + 1].rect.left() > cell.rect.right() + .01);
                // Decide boundaries before translating cells.
                if (first) shift += m_codeHorizontalPadding;
                cell.shift = shift;
                shifts[cell.source - line.textStart()] = shift;
                if (cell.code >= 0) {
                    const QRectF rect = cell.rect.translated(shift, 0).adjusted(
                        first ? -m_codeHorizontalPadding : 0, -vertical,
                        last ? m_codeHorizontalPadding : 0, vertical);
                    if (first) fragments.append(rect);
                    else fragments.last() = fragments.last().united(rect);
                    m_hitRegions.append({rect, links[cell.source]});
                } else {
                    auto rect = cell.rect.translated(shift, 0);
                    if (atoms[cell.source] >= 0) {
                        const auto &recording = layoutRequests[atoms[cell.source]].recording;
                        rect.setWidth(recording->size.width());
                        shift += rect.width() - cell.rect.width();
                    }
                    rect.setTop(m_logicalHeight); rect.setBottom(line.y() + line.height() + vertical + extraBottom);
                    m_hitRegions.append({rect, links[cell.source]});
                }
                if (last) shift += m_codeHorizontalPadding;
            }
            const qreal contentWidth = line.naturalTextWidth() + shift;
            m_logicalWidth = qMax(m_logicalWidth, contentWidth);
            const qreal align = m_alignment == Qt::AlignRight ? m_layoutWidth - contentWidth
                : m_alignment == Qt::AlignHCenter ? (m_layoutWidth - contentWidth) / 2 : 0;
            for (auto &rect : fragments) { rect.translate(align, 0); m_codeRects.append(rect); }
            for (int i = 0; i < cells.size(); ++i) {
                auto &region = m_hitRegions[m_hitRegions.size() - cells.size() + i];
                region.rect.translate(align, 0);
                const int pos = cells[i].source;
                if (atoms[pos] >= 0) {
                    const auto &formula = layoutRequests[atoms[pos]];
                    m_paintedAtoms.append({formula.start, formula.start + formula.length, region.rect,
                        QPointF(region.rect.left(), line.y() + line.ascent() - formula.recording->ascent), cells[i].reversed, formula.recording});
                }
                m_cursorCells.append({pos, m_layout->nextCursorPosition(pos), region.rect, cells[i].reversed});
            }
            QVector<Gutter> gutters;
            for (int i = 1; i < cells.size(); ++i) {
                const auto &left = cells[i - 1], &right = cells[i];
                if (right.shift > left.shift && qAbs(right.rect.left() - left.rect.right()) < .01)
                    gutters.append({left.source, right.source,
                        left.rect.right() + left.shift + align
                            + (left.code >= 0 ? m_codeHorizontalPadding : 0)});
            }
            cacheLine(line, shifts, align, gutters);
            m_cursorLines.append({line.textStart(), line.y() - vertical - extraTop, line.y() + line.height() + vertical + extraBottom});
            m_logicalHeight += line.height() + 2 * vertical + extraTop + extraBottom;
        }
        m_layout->endLayout();
        for (auto &cell : m_cursorCells) {
            cell.start = m_layoutToProjection[cell.start]; cell.end = m_layoutToProjection[cell.end];
        }
        for (auto &line : m_cursorLines) line.start = m_layoutToProjection[line.start];
        // Use the same visual character cells as link hit testing, including
        // disjoint bidi runs and complete grapheme cells. No layout padding.
        qsizetype intervalIndex = 0;
        const bool hasCode = std::any_of(intervals.cbegin(), intervals.cend(), [](const auto &interval) {
            return interval.flags & QMarkdownPrivate::Code;
        });
        for (int i = 0; !m_padded && hasCode && i < m_layout->lineCount(); ++i) {
            const auto line = m_layout->lineAt(i);
            QVector<QRectF> cells;
            for (int pos = line.textStart(); pos < line.textStart() + line.textLength(); ++pos) {
                if (!m_layout->isValidCursorPosition(pos) || layoutText[pos] == u'\n') continue;
                while (intervalIndex < intervals.size()
                       && pos >= intervals[intervalIndex].start + intervals[intervalIndex].length)
                    ++intervalIndex;
                if (intervalIndex == intervals.size() || pos < intervals[intervalIndex].start
                    || !(intervals[intervalIndex].flags & QMarkdownPrivate::Code)) continue;
                const qreal a = line.cursorToX(pos, QTextLine::Leading);
                const qreal b = line.cursorToX(pos, QTextLine::Trailing);
                if (a != b || atoms[pos] >= 0) cells.append(QRectF(qMin(a, b), line.y(), std::abs(b - a), line.height()));
            }
            std::sort(cells.begin(), cells.end(), [](const QRectF &a, const QRectF &b) { return a.left() < b.left(); });
            for (const auto &cell : cells) {
                if (!m_codeRects.isEmpty() && m_codeRects.last().top() == cell.top()
                    && cell.left() <= m_codeRects.last().right() + 0.01)
                    m_codeRects.last() = m_codeRects.last().united(cell);
                else m_codeRects.append(cell);
            }
        }
        int sourceStart = 0, number = 1;
        for (int i = 0; i < m_layout->lineCount(); ++i) {
            const auto line = m_layout->lineAt(i);
            m_logicalWidth = qMax(m_logicalWidth, line.naturalTextWidth());
            if (line.textStart() == sourceStart) {
                m_sourceLines.append(QVariantMap{{"number", number++}, {"start", m_layoutToProjection[sourceStart]},
                    {"baseline", line.y() + line.ascent()}, {"top", line.y()}, {"height", line.height()}});
                const int newline = layoutText.indexOf(QChar::LineSeparator, sourceStart);
                sourceStart = newline < 0 ? layoutText.size() + 1 : newline + 1;
            }
        }
        if (m_sourceLines.isEmpty()) m_sourceLines.append(QVariantMap{{"number", 1}, {"start", 0},
            {"baseline", QFontMetricsF(m_layoutFont).ascent()}, {"top", 0}, {"height", QFontMetricsF(m_layoutFont).height()}});
        if (layoutText.isEmpty()) m_logicalHeight = QFontMetricsF(m_layoutFont).height();
        // Logical ink bounds include glyph overhang. The raster child expands
        // these for texture allocation; interaction geometry stays logical.
        QRectF bounds(0, 0, qMax(m_layoutWidth, m_logicalWidth), m_logicalHeight);
        for (const auto &run : m_paintedRuns) bounds = bounds.united(run.glyphs.boundingRect().translated(run.origin));
        for (const auto &rect : m_codeRects) bounds = bounds.united(rect);
        m_inkBounds = bounds;
    } else {
        m_inkBounds = {};
    }
}

int PreparedTextLayout::linkAt(qreal x, qreal y) const
{
    if (!m_layout) return -1;
    const QPointF point = QPointF(x, y);
    if (m_padded) {
        for (const auto &region : m_hitRegions)
            if (point.x() >= region.rect.left() && point.x() < region.rect.right()
                && point.y() >= region.rect.top() && point.y() < region.rect.bottom()) return region.link;
        return -1;
    }
    for (int lineIndex = 0; lineIndex < m_layout->lineCount(); ++lineIndex) {
        const auto line = m_layout->lineAt(lineIndex);
        if (point.y() < line.y() || point.y() >= line.y() + line.height()) continue;
        // Character cells, rather than nearest-cursor rounding, exclude blank
        // line tails and retain disjoint visual runs in bidirectional labels.
        for (int pos = line.textStart(); pos < line.textStart() + line.textLength(); ++pos) {
            if (!m_layout->isValidCursorPosition(pos) || m_text[pos] == u'\n'
                || m_text[pos] == QChar::LineSeparator) continue;
            const qreal leading = line.cursorToX(pos, QTextLine::Leading);
            const qreal trailing = line.cursorToX(pos, QTextLine::Trailing);
            if (point.x() < qMin(leading, trailing) || point.x() >= qMax(leading, trailing)) continue;
            for (int identity = 0; identity < m_links.size(); ++identity) {
                const auto link = m_links[identity].toMap();
                const int start = link.value("start").toInt();
                if (pos >= start && pos < start + link.value("length").toInt()) return identity;
            }
            return -1;
        }
    }
    return -1;
}

QVector<QRectF> PreparedTextLayout::rangeRectangles(int start, int end) const
{
    QVector<QRectF> result;
    if (!m_layout || start >= end) return result;
    QVector<QRectF> cells;
    for (const auto &cell : m_cursorCells)
        if (cell.start < end && cell.end > start) cells.append(cell.rect);
    // Logical source order can run backwards or jump across other text in bidi
    // lines. Merge only adjacent visual cells, retaining disjoint link fragments.
    std::sort(cells.begin(), cells.end(), [](const auto &a, const auto &b) {
        return a.top() == b.top() ? a.left() < b.left() : a.top() < b.top();
    });
    for (const auto &rect : cells) {
        if (!result.isEmpty() && result.last().top() == rect.top()
            && rect.left() <= result.last().right() + .01)
            result.last() = result.last().united(rect);
        else result.append(rect);
    }
    return result;
}

int PreparedTextLayout::cursorAt(qreal x, qreal y) const
{
    if (!m_layout) return 0;
    const QPointF p = QPointF(x, y);
    for (const auto &atom : m_paintedAtoms)
        if (atom.rect.contains(p))
            return (p.x() < atom.rect.center().x()) != atom.reversed ? atom.start : atom.end;
    if (p.y() < 0) return 0;
    if (p.y() >= m_logicalHeight) return int(m_text.size());
    qreal nearest = std::numeric_limits<qreal>::max();
    int position = 0;
    // Prefer the nearest visual line, then its nearest cursor edge. Cursor
    // cells retain source direction after bidi shaping and padding translation.
    qreal lineDistance = std::numeric_limits<qreal>::max();
    const CursorLine *line = nullptr;
    for (const auto &candidate : m_cursorLines) {
        const qreal distance = qMax(qreal(0), qMax(candidate.top - p.y(), p.y() - candidate.bottom));
        if (distance < lineDistance) { lineDistance = distance; line = &candidate; }
    }
    if (!line) return 0;
    position = line->start;
    for (const auto &cell : m_cursorCells) {
        const qreal dy = qMax(qreal(0), qMax(cell.rect.top() - p.y(), p.y() - cell.rect.bottom()));
        if (dy > lineDistance || cell.rect.top() < line->top || cell.rect.bottom() > line->bottom) continue;
        const qreal left = std::abs(p.x() - cell.rect.left()), right = std::abs(p.x() - cell.rect.right());
        const qreal distance = qMin(left, right);
        if (distance < nearest) {
            nearest = distance;
            position = (left <= right) != cell.reversed ? cell.start : cell.end;
        }
    }
    return position;
}

int PreparedTextLayout::characterAt(qreal x, qreal y) const
{
    const QPointF point = QPointF(x, y);
    for (const auto &cell : m_cursorCells)
        if (cell.rect.contains(point)) return cell.start;
    return cursorAt(x, y);
}

QRectF PreparedTextLayout::sourceRectangleAt(int position) const
{
    if (!m_layout) return {};
    position = qBound(0, position, int(m_text.size()));
    if (m_paintedAtoms.isEmpty()) {
        auto line = m_layout->lineForTextPosition(position);
        if (!line.isValid() && m_layout->lineCount()) line = m_layout->lineAt(m_layout->lineCount() - 1);
        return line.isValid() ? QRectF(line.cursorToX(position), line.y(), 1, line.height()) : QRectF();
    }
    for (const auto &cell : m_cursorCells)
        if (position >= cell.start && position < cell.end) return cell.rect;
    if (!m_cursorCells.isEmpty()) {
        const auto &cell = m_cursorCells.last();
        return QRectF(cell.reversed ? cell.rect.left() : cell.rect.right(), cell.rect.top(), 1, cell.rect.height());
    }
    return {};
}

void PreparedTextLayout::paintForeground(QPainter *painter, const QColor *palette,
                                         const HighlightSpans &tokens, const QColor *theme) const
{
    painter->setPen(m_color);
    for (const auto &run : m_paintedRuns) {
        const QColor color = palette ? palette[run.paletteIndex] : run.color;
        painter->setPen(color);
        auto glyphs = run.glyphs;
        // Qt's raster glyph path derives decorations from pretransformed
        // positions. Paint them explicitly to avoid applying scale twice,
        // including independently rounded Qt Quick texture dimensions.
        glyphs.setUnderline(false);
        glyphs.setStrikeOut(false);
        glyphs.setOverline(false);
        if (tokens.isEmpty() || !theme)
        {
            painter->drawGlyphRun(run.origin, glyphs);
        }
        else
        {
            // String indexes survive shaping, including fallback runs and RTL.
            // Partition only the paint call so token changes never reshape text.
            const auto indexes = glyphs.stringIndexes();
            const auto ids = glyphs.glyphIndexes();
            const auto positions = glyphs.positions();
            auto roleAt = [&](int source) {
                auto it = std::lower_bound(
                    tokens.cbegin(), tokens.cend(), source,
                    [](const HighlightSpan &span, int i) { return span.start + span.length <= i; });
                return it != tokens.cend() && it->start <= source ? int(it->role) : -1;
            };
            for (int first = 0; first < indexes.size();)
            {
                const int role = roleAt(indexes[first]);
                int end = first + 1;
                while (end < indexes.size() && roleAt(indexes[end]) == role)
                    ++end;
                painter->setPen(role >= 0 && theme[role].isValid() ? theme[role] : color);
                glyphs.setRawData(ids.constData() + first, positions.constData() + first, end - first);
                painter->drawGlyphRun(run.origin, glyphs);
                first = end;
            }
        }
        for (const auto &decoration : run.decorations) {
            painter->setPen(QPen(color, decoration.thickness, Qt::SolidLine, Qt::FlatCap));
            painter->drawLine(decoration.line.translated(run.origin));
        }
    }
    for (const auto &atom : m_paintedAtoms) {
        const auto runs = m_referenceRuns.constFind(atom.start);
        if (runs == m_referenceRuns.cend()) {
            painter->drawPicture(atom.origin, atom.recording->picture);
        } else {
            painter->setPen(palette ? palette[1] : m_linkColor);
            for (const auto &run : *runs) painter->drawGlyphRun(atom.origin, run);
        }
    }
}
}
