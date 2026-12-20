#pragma once
#include "preparedtextlayout.h"
#include "presentation.h"
#include <QPainter>
#include <list>

class MarkdownStyle;
namespace QMarkdownPrivate
{
struct TilePaint {
    QColor body, link, code, literal, number, header;
    QColor inlineFill, codeFill, border, quote, rule, grid, headerFill, row, alternate;
    QColor headings[6], separators[6];
    qreal thickness[6]{}, borderWidth = 0, codeRadius = 0, inlineRadius = 0;
    int gridMode = 0;
    static TilePaint capture(const MarkdownStyle &);
    QByteArray key(bool foreground) const;
};
struct TileRequest {
    QRect pixels;
    qreal scale;
    bool foreground, visible;
    quint64 generation;
    QByteArray key;
    std::shared_ptr<const QImage> image;
    QPointF translation{};
    QRectF clip{};
    QRectF region() const;
};
struct TilePlanner {
    static constexpr int side = 512, guard = 2;
    static QVector<TileRequest> plan(QRectF viewport, QSizeF document, qreal scale, quint64 generation);
};
struct TileRasterizer {
    static QImage draw(const TileRequest &, const std::function<void(QPainter &)> &paint);
};

// External references pin visible resources. Only the cache holds prefetched entries.
template <class T> class TileCache
{
    struct Entry {
        QByteArray key;
        T value;
        qsizetype cost;
    };
    std::list<Entry> lru;
    QHash<QByteArray, typename std::list<Entry>::iterator> entries;
    qsizetype limit;

  public:
    explicit TileCache(qsizetype budget = 128 * 1024 * 1024) : limit(budget) {}
    qsizetype bytes = 0;
    T get(const QByteArray &key)
    {
        auto it = entries.constFind(key);
        if (it == entries.cend()) return {};
        lru.splice(lru.begin(), lru, *it);
        return lru.front().value;
    }
    void insert(const QByteArray &key, T value, qsizetype cost)
    {
        Q_ASSERT(!entries.contains(key));
        lru.push_front({key, std::move(value), cost});
        entries.insert(key, lru.begin());
        bytes += cost;
    }
    void trim()
    {
        auto it = lru.end();
        while (bytes > limit && it != lru.begin()) {
            --it;
            if (it->value.use_count() > 1) continue;
            bytes -= it->cost;
            entries.remove(it->key);
            it = lru.erase(it);
        }
    }
};
using RasterTileCache = TileCache<std::shared_ptr<const QImage>>;
} // namespace QMarkdownPrivate
