#include "layoutfixture.h"
#include "private/document.h"
#include "private/documentsurface.h"
#include <QGuiApplication>
#include <QFontInfo>
#include <QThread>
#include <QQmlComponent>
#include <QQmlEngine>
#include <QQuickWindow>
#include <QQuickItem>
#include <QElapsedTimer>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QSemaphore>
#include <QSysInfo>
#include <QTemporaryDir>
#include <QTextStream>
#include <algorithm>
#include <atomic>
#include <memory>
#include <stdexcept>
#ifdef QMARKDOWN_STATIC
#include <QtQml/QQmlExtensionPlugin>
Q_IMPORT_QML_PLUGIN(QMarkdownPlugin)
#endif
using namespace QMarkdownPrivate;

namespace {
constexpr int warmups = 2, runs = 10;
void require(bool condition, const char *message) {
    if (!condition) throw std::runtime_error(message);
}
int items(QQuickItem *item) {
    int count = 1;
    for (auto *child : item->childItems()) count += items(child);
    return count;
}
template<class Predicate> void until(Predicate predicate) {
    QElapsedTimer deadline; deadline.start();
    while (!predicate()) {
        require(deadline.elapsed() < 30000, "Publication or layout did not complete in 30 seconds");
        QCoreApplication::sendPostedEvents(nullptr, QEvent::DeferredDelete);
        QCoreApplication::processEvents();
        QThread::yieldCurrentThread();
    }
}

struct Result {
    double milliseconds;
    int itemCount = 0, publications = 0, visibleBlocks = 0, tiles = 0;
    qint64 uploads = 0;
    bool exact = false;
};
template<class Operation> QJsonObject measure(const QString &name, int bytes, int imageCount, Operation operation) {
    QVector<double> samples; QJsonArray counts, publications, visible, tiles, uploads, exact;
    for (int i = -warmups; i < runs; ++i) {
        const auto result = operation();
        if (i < 0) continue;
        samples.append(result.milliseconds);
        counts.append(result.itemCount);
        publications.append(result.publications);
        visible.append(result.visibleBlocks);
        tiles.append(result.tiles);
        uploads.append(result.uploads);
        exact.append(result.exact);
    }
    auto sorted = samples; std::sort(sorted.begin(), sorted.end());
    QJsonArray durations; for (auto value : samples) durations.append(value);
    return {{"operation", name}, {"sourceBytes", bytes}, {"images", imageCount},
            {"medianMs", (sorted[4] + sorted[5]) / 2}, {"maximumMs", sorted.last()},
            {"durationsMs", durations}, {"itemCounts", counts}, {"publications", publications},
            {"visibleBlocks", visible}, {"visibleTiles", tiles}, {"uploads", uploads}, {"layoutExact", exact}};
}
struct Gate {
    QSemaphore release;
    std::atomic<int> entered{0};
    std::atomic<bool> timedOut{false};
};
struct Release {
    std::shared_ptr<Gate> gate;
    ~Release() { gate->release.release(64); }
};
}
int main(int argc, char **argv) {
    QGuiApplication app(argc, argv);
    QFont font("Noto Sans"); font.setPixelSize(16); QGuiApplication::setFont(font);
    const bool smoke = app.arguments().contains("--smoke");
    try {
        require(QFontInfo(font).family() == font.family(), "Install Noto Sans for fixed benchmark typography");
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown\nMarkdownView { width: 480 }", {});
        require(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *view = qobject_cast<QQuickItem *>(object.get()); require(view, "Missing MarkdownView");
        auto *state = view->findChild<ViewState *>(); require(state, "Missing private state");
        state->style()->setBodyFont(font);
        QFont mono("Noto Sans Mono"); mono.setPixelSize(16);
        require(QFontInfo(mono).family() == mono.family(), "Install Noto Sans Mono for fixed benchmark typography");
        state->style()->setCodeBlockFont(mono); state->style()->setInlineCodeFont(mono);
        QQuickWindow window; window.resize(480, 640); view->setParentItem(window.contentItem());
        auto surface = view->findChild<DocumentSurface *>();
        auto document = state->document();
        auto controller = state->findChild<ResourceController *>();
        require(surface && document && controller, "Missing document renderer");
        window.show();
        auto publish = [&](const QString &source) {
            state->setMarkdown(source);
            until([&] { return !document->publicationPending(); });
        };
        auto settle = [&] {
            until([&] {
                return surface->exact() && surface->complete() && !surface->snapshot()->prefetch
                    && surface->snapshot()->revision == document->revision();
            });
        };
        int publications = 0;
        QObject::connect(state, &ViewState::publicationStarting, view, [&] { ++publications; });
        auto render = [&](const QString &source, int images = 0) {
            publish({});
            publications = 0;
            auto gate = std::make_shared<Gate>();
            Release cleanup{gate};
            if (images) {
                controller->setDecoder([gate](QByteArray bytes) {
                    ++gate->entered;
                    if (!gate->release.tryAcquire(1, 30000)) gate->timedOut = true;
                    return decodeImage(std::move(bytes));
                });
            }
            const auto uploads = surface->uploads.load();
            QElapsedTimer timer;
            timer.start();
            publish(source);
            if (!images) settle();
            for (int i = 1; i <= images; ++i) {
                until([&] { return gate->entered.load() == i; });
                gate->release.release();
                until([&] { return controller->images().size() == i; });
                settle();
            }
            require(!gate->timedOut && controller->idle(), "Invalid sequential image completion");
            const double elapsed = timer.nsecsElapsed() / 1e6;
            auto frame = surface->snapshot();
            int visible = 0, tiles = 0;
            for (const auto &block : frame->blocks)
                if (block.rect.intersects(QRectF(0, 0, window.width(), window.height()))) ++visible;
            for (const auto &tile : frame->tiles)
                if (tile.visible && tile.image) ++tiles;
            return Result{elapsed, items(view), publications, visible, tiles,
                          surface->uploads.load() - uploads, frame->exact()};
        };
        QJsonArray measurements;
        auto benchmark = [&](int size, bool dense) {
            const QString suffix = dense ? "-dense" : "-mixed";
            const auto source = workload(size, dense);
            measurements.append(measure("parse" + suffix, size, 0, [&] {
                QElapsedTimer timer;
                timer.start();
                const auto blocks = parse(source);
                require(!blocks.isEmpty(), "Empty parse");
                return Result{timer.nsecsElapsed()/1e6};
            }));
            measurements.append(measure("publish" + suffix, size, 0, [&] {
                MarkdownDocument isolated;
                QElapsedTimer timer;
                timer.start();
                isolated.setMarkdown(source);
                until([&] { return !isolated.publicationPending(); });
                return Result{timer.nsecsElapsed()/1e6, 0, int(isolated.revision())};
            }));
            measurements.append(measure("layout" + suffix, size, 0, [&] { return render(source); }));
        };
        benchmark(1024, false);
        if (!smoke) for (int size : {10240, 102400, 1048576}) benchmark(size, false);
        benchmark(smoke ? 1024 : 10240, true);
        QTemporaryDir directory; require(directory.isValid(), "Missing image directory");
        QImage image(20, 10, QImage::Format_ARGB32); image.fill(Qt::red);
        for (int i = 0; i < 32; ++i) require(image.save(directory.filePath(QString::number(i)+".png")), "Image fixture write failed");
        state->resourcePolicy()->setAllowedFileRoots({QUrl::fromLocalFile(directory.path())});
        for (int count : smoke ? QList<int>{1} : QList<int>{1, 8, 32}) {
            QString source;
            for (int i = 0; i < count; ++i) source += "![](" + QUrl::fromLocalFile(directory.filePath(QString::number(i)+".png")).toString() + ")\n\n";
            measurements.append(measure("sequential-local-images", source.toUtf8().size(), count,
                                        [&] { return render(source, count); }));
        }
        QJsonObject report{{"schema", 2}, {"advisory", true}, {"smoke", smoke},
            {"warmups", warmups}, {"runs", runs}, {"viewportWidth", 480},
            {"font", font.family()}, {"resolvedFont", QFontInfo(font).family()}, {"fontPixelSize", 16},
            {"codeFont", mono.family()}, {"resolvedCodeFont", QFontInfo(mono).family()}, {"qt", qVersion()}, {"cmark", "0.31.2"},
            {"platform", QGuiApplication::platformName()}, {"os", QSysInfo::prettyProductName()},
            {"architecture", QSysInfo::currentCpuArchitecture()}, {"compiler", QMARKDOWN_COMPILER},
            {"buildType", QMARKDOWN_BUILD_TYPE}, {"measurements", measurements}};
        QTextStream(stdout) << QJsonDocument(report).toJson();
    } catch (const std::exception &error) {
        QTextStream(stderr) << error.what() << '\n'; return 1;
    }
}
