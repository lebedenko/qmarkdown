#include "layoutfixture.h"
#include "private/documentsurface.h"
#include "private/layoutscheduler.h"
#include <QGuiApplication>
#include <QQmlComponent>
#include <QQmlEngine>
#include <QQuickWindow>
#include <QFontInfo>
#include <QTextStream>
#ifdef Q_OS_UNIX
#include <sys/resource.h>
#endif
#ifdef QMARKDOWN_STATIC
#include <QtQml/QQmlExtensionPlugin>
Q_IMPORT_QML_PLUGIN(QMarkdownPlugin)
#endif
using namespace QMarkdownPrivate;

int main(int argc, char **argv)
{
    qputenv("QMARKDOWN_EXPERIMENTAL_TILES", "1");
    QGuiApplication app(argc, argv);
    QFont body("DejaVu Sans"), code("DejaVu Sans Mono");
    // Match fixed raster sizes in the independent layout benchmark.
    body.setPixelSize(16);
    code.setPixelSize(16);
    if (QFontInfo(body).family() != body.family() || QFontInfo(code).family() != code.family()) return 2;
    app.setFont(body);
    QQmlEngine engine;
    QQmlComponent component(&engine);
    component.setData("import QMarkdown\nMarkdownReader { width:480; height:640 }", QUrl());
    if (!component.isReady()) qFatal("%s", qPrintable(component.errorString()));
    QQuickWindow window;
    window.resize(480, 640);
    window.show();
    QTextStream out(stdout);
    out << qVersion() << " " << body.family() << " / " << code.family() << Qt::endl;
    out << "bytes run parse_ms layout_ms raster_ms texture_create_ms swap_ms first_ms hits paints creates "
           "upload_requests cpu_bytes gpu_bytes queue rss_kib warm_layout warm_paints warm_uploads delegates "
           "obsolete"
        << Qt::endl;
    bool pass = true;
    for (int bytes : {102400, 1048576, 10240}) {
        QString source = workload(bytes, bytes == 10240);
        double worst = 0;
        for (int run = -2; run < 10; ++run) {
            std::unique_ptr<QQuickItem> reader(qobject_cast<QQuickItem *>(component.create()));
            reader->setParentItem(window.contentItem());
            auto surface = reader->findChild<DocumentSurface *>();
            auto state = surface->coordinator();
            state->style()->setBodyFont(body);
            state->style()->setInlineCodeFont(code);
            state->style()->setCodeBlockFont(code);
            QElapsedTimer timer;
            qint64 parsed = 0, ready = 0;
            std::atomic<qint64> swapped = 0;
            int obsolete = 0;
            std::shared_ptr<const LayoutSnapshot> first;
            QObject::connect(state->document(), &MarkdownDocument::publicationChanged, reader.get(), [&] {
                if (!state->document()->publicationPending()) parsed = timer.nsecsElapsed();
            });
            QObject::connect(surface, &DocumentSurface::statusChanged, reader.get(), [&] {
                auto f = surface->snapshot();
                if (!f || !f->tilesExact || f->tiles.isEmpty()) return;
                if (!ready) {
                    ready = timer.nsecsElapsed();
                    first = f;
                }
                for (auto &t : f->tiles)
                    if (t.generation != f->generation) ++obsolete;
            });
            auto connection = QObject::connect(
                &window, &QQuickWindow::frameSwapped, &window,
                [&] {
                    if (!swapped && surface->composed.load()) swapped = timer.nsecsElapsed();
                },
                Qt::DirectConnection);
            timer.start();
            state->setMarkdown(source);
            auto wait = [&](auto predicate) {
                while (!predicate()) {
                    if (timer.elapsed() > 15000) qFatal("render timeout");
                    app.processEvents(QEventLoop::AllEvents, 5);
                }
            };
            wait([&] { return swapped.load() != 0; });
            QObject::disconnect(connection);
            const auto creates = surface->uploads.load();
            const bool software = window.rendererInterface()->graphicsApi() == QSGRendererInterface::Software;
            const auto requests = software ? 0 : creates;

            wait([&] { return surface->exact() && !surface->snapshot()->prefetch; });
            const auto initial = surface->snapshot()->generation;
            reader->setProperty("contentY", 10.25);
            wait([&] {
                return surface->complete() && surface->snapshot()->generation > initial &&
                       !surface->snapshot()->prefetch;
            });
            const auto uploads = surface->uploads.load();
            auto previous = surface->snapshot()->generation;
            reader->setProperty("contentY", 20.25);
            wait([&] {
                return surface->complete() && surface->snapshot()->generation > previous &&
                       !surface->snapshot()->prefetch;
            });
            auto warm = surface->snapshot();
            int delegates = 0;
            for (auto item : reader->findChildren<QQuickItem *>())
                if (QByteArray(item->metaObject()->className()).startsWith("BlockSequence")) ++delegates;
            long rss = 0;
#ifdef Q_OS_UNIX
            rusage usage{};
            getrusage(RUSAGE_SELF, &usage);
            rss = usage.ru_maxrss;
#ifdef Q_OS_MACOS
            rss /= 1024;
#endif
#endif
            auto extra = surface->uploads.load() - uploads;
            pass &= !delegates && !obsolete && !warm->preparations && !warm->paints && !extra;
            if (run >= 0) {
                worst = qMax(worst, swapped.load() / 1e6);
                out << bytes << " " << run << " " << parsed / 1e6 << " " << first->layoutNs / 1e6 << " "
                    << first->rasterNs / 1e6 << " " << surface->creationNs.load() / 1e6 << " "
                    << (swapped - ready) / 1e6 << " " << swapped / 1e6 << " " << first->tileHits << " "
                    << first->paints << " " << creates << " " << requests << " " << first->resident << " "
                    << surface->textureBytes.load() << " " << LayoutScheduler::peakQueue() << " " << rss
                    << " " << warm->preparations << " " << warm->paints << " " << extra << " " << delegates
                    << " " << obsolete << Qt::endl;
            }
        }
        out << "p95_ms " << bytes << " " << worst << Qt::endl;
        if (bytes != 10240) pass &= worst <= (bytes == 102400 ? 200 : 500);
    }
    return pass ? 0 : 1;
}
