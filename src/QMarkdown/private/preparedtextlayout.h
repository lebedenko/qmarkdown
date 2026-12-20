#pragma once
#include "mathitem.h"
#include "syntaxhighlighter.h"
#include <QTextLayout>
#include <QGlyphRun>
#include <QLineF>
#include <QVariantList>
#include <memory>

namespace QMarkdownPrivate {
// Prepared shaping and interaction coordinates. All font-dependent members
// belong to the thread that prepares and consumes this layout.
struct PreparedTextLayout {
    static QFont layoutFont(QFont font);
    void prepare();
    QVector<QRectF> rangeRectangles(int start, int end) const;
    int cursorAt(qreal x, qreal y) const;
    int characterAt(qreal x, qreal y) const;
    QRectF sourceRectangleAt(int position) const;
    int linkAt(qreal x, qreal y) const;
    void paintForeground(QPainter *painter, const QColor *palette = nullptr,
                         const HighlightSpans &tokens = {}, const QColor *theme = nullptr) const;
    QRectF m_inkBounds;
    QVariantList m_references;
    bool m_deferReferenceColor = false;
    QHash<int, QList<QGlyphRun>> m_referenceRuns;
    struct Formula {
        int start, length;
        QMarkdownPrivate::MathCancellation cancellation;
        std::shared_ptr<const QMarkdownPrivate::MathRecording> recording;
        bool reference = false;
    };
    QVector<Formula> m_mathRequests;
    struct PaintedAtom {
        int start, end;
        QRectF rect;
        QPointF origin;
        bool reversed;
        std::shared_ptr<const QMarkdownPrivate::MathRecording> recording;
    };
    QVector<PaintedAtom> m_paintedAtoms;
    QVector<int> m_layoutToProjection;
    bool m_wrapEnabled = true;
    qreal m_logicalWidth = 0;
    QVariantList m_sourceLines;
    QVariantList m_foregroundRanges;
    struct CursorCell { int start, end; QRectF rect; bool reversed; };
    QVector<CursorCell> m_cursorCells;
    struct CursorLine { int start; qreal top, bottom; };
    QVector<CursorLine> m_cursorLines;
    QString m_text;
    QVariantList m_ranges, m_links, m_codes;
    qreal m_codeHorizontalPadding = 4, m_codeVerticalPadding = 2;
    struct Decoration { QLineF line; qreal thickness; };
    struct PaintedRun { QGlyphRun glyphs; QColor color; QPointF origin; QVector<Decoration> decorations; int paletteIndex = 0; };
    struct HitRegion { QRectF rect; int link; };
    QVector<PaintedRun> m_paintedRuns;
    QVector<HitRegion> m_hitRegions;
    bool m_padded = false;
    QColor m_linkColor = QColor("#0066cc");
    bool m_linkUnderline = true;
    QFont m_codeFont, m_layoutFont;
    QColor m_codeForeground;
    QVector<QRectF> m_codeRects;
    QColor m_color = Qt::black;
    int m_alignment = Qt::AlignLeft;
    qreal m_layoutWidth = 0, m_logicalHeight = 0;
    std::unique_ptr<QTextLayout> m_layout;
};
}
