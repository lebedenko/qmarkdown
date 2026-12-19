#include "layoutfixture.h"
#include "markdowndocument.h"
#include "markdownstyle.h"
#include "private/documentlayout.h"
#include "private/layoutscheduler.h"
#include <QElapsedTimer>
#include <QFontInfo>
#include <QGuiApplication>
#include <QTextStream>
#include <QTimer>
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
    QGuiApplication app(argc, argv);
    const bool dejavu = app.arguments().contains("--dejavu");
    QFont body(dejavu ? "DejaVu Sans" : "Noto Sans"), code(dejavu ? "DejaVu Sans Mono" : "Noto Sans Mono");
    // Fixed raster-coordinate sizes match the production benchmark.
    body.setPixelSize(16);
    code.setPixelSize(16);
    if (QFontInfo(body).family() != body.family() || QFontInfo(code).family() != code.family()) {
        qCritical() << "Missing fixed fonts" << body.family() << code.family();
        return 2;
    }
    QGuiApplication::setFont(body);
    MarkdownStyle style;
    style.setBodyFont(body);
    style.setInlineCodeFont(code);
    style.setCodeBlockFont(code);
    QTextStream out(stdout);
    out << qVersion() << " " << body.family() << " / " << code.family() << Qt::endl;
    out << "bytes run parse_ms estimate_ms viewport_ms complete_ms hits evictions peak_queue peak_rss_kib "
           "warm_preparations"
        << Qt::endl;
    bool pass = true;
    for (int bytes : {102400, 1048576, 10240}) {
        const auto source = workload(bytes, bytes == 10240);
        double worst = 0;
        for (int run = -2; run < 10; ++run) {
            MarkdownDocument document;
            DocumentLayout layout;
            LayoutRequest request;
            request.style = LayoutStyle::capture(style);
            request.width = 480;
            QEventLoop loop;
            QTimer deadline;
            deadline.setSingleShot(true);
            QObject::connect(&deadline, &QTimer::timeout, &loop, &QEventLoop::quit);
            deadline.start(60000);
            QElapsedTimer timer;
            auto ms = [&] { return timer.nsecsElapsed() / 1e6; };
            double parse = 0, estimate = -1, viewport = -1, complete = -1;
            int hits = 0, evictions = 0, warm = 0;
            QObject::connect(&document, &MarkdownDocument::publicationChanged, &loop, [&] {
                if (document.publicationPending()) return;
                parse = ms();
                request.document = document.snapshot();
                timer.restart();
                layout.request(request);
            });
            QObject::connect(&layout, &DocumentLayout::updated, &loop, [&] {
                auto current = layout.snapshot();
                if (current->generation != request.generation) qFatal("Obsolete publication");
                if (estimate < 0) estimate = ms();
                if (viewport < 0 && current->viewportExact) viewport = ms();
                if (!current->exact()) return;
                if (!request.generation) {
                    complete = ms();
                    hits = current->hits;
                    evictions = current->evictions;
                } else
                    warm += current->preparations;
                if (++request.generation > 10) {
                    loop.quit();
                    return;
                }
                request.top = request.generation * 60;
                layout.request(request);
            });
            timer.start();
            document.setMarkdown(source);
            loop.exec();
            if (!deadline.isActive() || viewport < 0 || complete < 0) return 3;
            qint64 peak = -1;
#ifdef Q_OS_UNIX
            rusage usage{};
            if (!getrusage(RUSAGE_SELF, &usage)) peak = usage.ru_maxrss;
#ifdef Q_OS_MACOS
            peak /= 1024;
#endif
#endif
            out << bytes << " " << run << " " << parse << " " << estimate << " " << viewport << " " << complete
                << " " << hits << " " << evictions << " " << LayoutScheduler::peakQueue() << " " << peak << " "
                << warm << Qt::endl;
            if (run >= 0) {
                worst = qMax(worst, complete);
                pass &= warm == 0;
            }
        }
        out << "p95_ms " << bytes << " " << worst << Qt::endl;
        pass &= worst <= (bytes == 102400 ? 500 : bytes == 1048576 ? 2500 : 1000);
    }
    return pass ? 0 : 1;
}
