#include "layoutscheduler.h"
#include <QApplicationStatic>
#include <QThread>
#include <QCoreApplication>
#include <atomic>

namespace QMarkdownPrivate
{
namespace
{
// A permanent event loop per lane keeps all prepared resources on their
// creating thread even between isolated submissions.
struct Work : QEvent {
    explicit Work(std::function<void()> callback) : QEvent(User), run(std::move(callback)) {}
    std::function<void()> run;
};
struct Receiver : QObject {
    bool event(QEvent *event) override
    {
        if (event->type() != QEvent::User) return QObject::event(event);
        static_cast<Work *>(event)->run();
        return true;
    }
};
struct Lane {
    QThread thread;
    Receiver *receiver = new Receiver;
    Lane()
    {
        receiver->moveToThread(&thread);
        QObject::connect(&thread, &QThread::finished, receiver, &QObject::deleteLater);
        thread.start();
    }
    ~Lane()
    {
        thread.quit();
        thread.wait();
    }
};
struct Lanes {
    std::atomic_int queued{0}, peak{0};
    Lane lanes[LayoutScheduler::workers];
};
Q_APPLICATION_STATIC(Lanes, scheduler)
} // namespace
quint64 LayoutScheduler::nextDocument()
{
    static std::atomic<quint64> id{0};
    return ++id;
}
int LayoutScheduler::peakQueue()
{
    return scheduler->peak.load();
}
void LayoutScheduler::submit(quint64 document, std::function<void()> job, bool background)
{
    auto &state = *scheduler;
    const int depth = ++state.queued;
    int peak = state.peak;
    while (peak < depth && !state.peak.compare_exchange_weak(peak, depth)) {
    }
    auto work = new Work([&state, job = std::move(job)] {
        --state.queued;
        job();
    });
    QCoreApplication::postEvent(state.lanes[document % workers].receiver, work,
                                background ? Qt::LowEventPriority : Qt::NormalEventPriority);
}
} // namespace QMarkdownPrivate
