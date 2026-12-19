#include "private/tiles.h"
#include <QtTest>
using namespace QMarkdownPrivate;
class CacheTest : public QObject
{
    Q_OBJECT
  private slots:
    void eviction()
    {
        RasterTileCache cache(8);
        auto image = [] { return std::make_shared<const QImage>(1, 1, QImage::Format_ARGB32); };
        auto pinned = image();
        cache.insert("a", pinned, 4);
        cache.insert("b", image(), 4);
        cache.insert("c", image(), 4);
        cache.trim();
        QCOMPARE(cache.bytes, 8);
        QVERIFY(!cache.get("b"));
        QVERIFY(cache.get("a"));
        pinned = {};
        cache.insert("d", image(), 4);
        cache.trim();
        QVERIFY(!cache.get("c"));
        RasterTileCache tiny(1);
        tiny.insert("a", image(), 4);
        auto pin = tiny.get("a");
        tiny.trim();
        QCOMPARE(tiny.bytes, 4);
        pin = {};
        tiny.trim();
        QCOMPARE(tiny.bytes, 0);
    }
    void planning()
    {
        auto plan = TilePlanner::plan({0, 1024.5, 480, 640}, {480, 5000}, 1, 17);
        QCOMPARE(plan.size(), 10);
        for (int i = 0; i < plan.size(); ++i) {
            QCOMPARE(plan[i].generation, 17u);
            QCOMPARE(plan[i].visible, i < 4);
            QCOMPARE(plan[i].foreground, bool(i % 2));
        }
    }
};
QTEST_GUILESS_MAIN(CacheTest)
#include "tst_tilecache.moc"
