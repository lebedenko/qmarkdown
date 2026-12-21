#pragma once

#include "private/documentsurface.h"
#include "startup.h"
#include <private/qwindow_p.h>

// Only the GUI thread writes events or inspects QWindowPrivate. The render
// thread writes generation and publication IDs indexed by StartupCapture's render serial.
struct UpdateCapture {
    struct Event {
        qint64 ns;
        const char *name;
        quint64 value;
        bool pending;
    };
    struct Generation {
        quint64 requested, published, composed, publication, painted;
    };
    StartupCapture &startup;
    QWindowPrivate *state;
    std::vector<Event> events;
    std::vector<Generation> generations;

    UpdateCapture(StartupCapture &s, QQuickWindow &window)
        : startup(s), state(QWindowPrivate::get(&window)), generations(s.renders.size()) {
        events.reserve(131072);
        QObject::connect(&window, &QQuickWindow::afterAnimating, &window, [this] { mark("animating"); });
    }

    void mark(const char *name, quint64 value = 0) {
        if (events.size() == 131072) {
            startup.overflow = true;
            return;
        }
        events.push_back({startup.clock.nsecsElapsed(), name, value, state->updateRequestPending});
    }

    void attach(QQuickWindow &window, QMarkdownPrivate::DocumentSurface *surface) {
        surface->trace = [this](const char *name, quint64 value) { mark(name, value); };
        QObject::connect(
            &window, &QQuickWindow::afterSynchronizing, surface,
            [this, surface] {
                if (startup.current == &startup.unmatched)
                    return;
                const auto frame = surface->snapshot();
                generations[startup.count - 1] = {
                    surface->requestedGeneration(), frame ? frame->generation : 0,
                    surface->paintedGeneration, surface->publication, surface->paintedPublication};
            },
            Qt::DirectConnection);
    }

    QJsonObject record(qsizetype count) const {
        QJsonArray gui, sync;
        for (const auto &e : events)
            gui.append(QJsonArray{e.ns, e.name, qint64(e.value), e.pending});
        for (qsizetype i = 0; i < count; ++i) {
            const auto &g = generations[i];
            sync.append(QJsonArray{qint64(g.requested), qint64(g.published), qint64(g.composed),
                                   qint64(g.publication), qint64(g.painted)});
        }
        return {
            {"version", 1}, {"count", qint64(events.size())}, {"events", gui}, {"generations", sync}};
    }
};

class UpdateWindow : public QQuickWindow {
  public:
    UpdateCapture *trace = nullptr;
    bool event(QEvent *event) override {
        if (!trace || event->type() != QEvent::UpdateRequest)
            return QQuickWindow::event(event);
        trace->mark("delivery");
        const bool result = QQuickWindow::event(event);
        trace->mark("delivered");
        return result;
    }
};
