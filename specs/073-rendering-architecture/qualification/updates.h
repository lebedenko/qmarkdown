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
#ifdef M511_PUBLICATION
        quint64 epoch, exactGeneration;
#endif
    };
    StartupCapture &startup;
    QWindowPrivate *state;
    std::vector<Event> events;
    std::vector<Generation> generations;

#ifdef M56_ALIGNMENT
#ifdef M57_PHASE
    qint64 motionTick = 0;
    std::vector<qint64> assignmentTicks;
#endif
    struct Matrix {
        quint64 revision, applied, paints;
        QPointF requested, offset;
        bool present;
    };
    std::vector<Matrix> matrices;
    std::vector<QPointF> assignments;

    QJsonObject alignment(const QString &variant, double dpr, qsizetype count) const {
        QJsonArray sync, offsets;
        for (const auto &p : assignments)
            offsets.append(QJsonArray{p.x(), p.y()});
        for (qsizetype i = 0; i < count; ++i) {
            const auto &m = matrices[i];
            QJsonArray row{qint64(m.revision), m.requested.x(), m.requested.y(), qint64(m.paints)};
            if (m.present)
                row.append(QJsonArray{qint64(m.applied), m.offset.x(), m.offset.y()});
            else
                row.append(QJsonValue::Null);
            sync.append(row);
        }
        QJsonObject result{{"variant", variant}, {"dpr", dpr}, {"assignments", offsets}, {"sync", sync}};
#ifdef M57_PHASE
        result["ticks"] = QJsonArray::fromVariantList(QVariantList(assignmentTicks.begin(), assignmentTicks.end()));
#endif
        return result;
    }
#endif

    UpdateCapture(StartupCapture &s, QQuickWindow &window)
        : startup(s), state(QWindowPrivate::get(&window)), generations(s.renders.size()) {
#ifdef M56_ALIGNMENT
        matrices.resize(s.renders.size());
#ifdef M57_PHASE
        assignmentTicks.reserve(131072);
#endif
        assignments.reserve(131072);
#endif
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
#ifdef M56_ALIGNMENT
        surface->trace = [this, surface](const char *name, quint64 value) {
            mark(name, value);
            if (qstrcmp(name, "assigned") == 0 && assignments.size() < 131072) {
                assignments.push_back(surface->requestedSnap());
#ifdef M57_PHASE
                assignmentTicks.push_back(motionTick);
#endif
            }
        };
#else
        surface->trace = [this](const char *name, quint64 value) { mark(name, value); };
#endif
        QObject::connect(
            &window, &QQuickWindow::afterSynchronizing, surface,
            [this, surface] {
                if (startup.current == &startup.unmatched)
                    return;
#ifdef M56_ALIGNMENT
                matrices[startup.count - 1] = {
                    surface->revisionSnap, surface->matrixRevision, surface->matrices,
                    surface->requestedSnap(), surface->appliedSnap, surface->hasMatrix};
#endif
                const auto frame = surface->snapshot();
                generations[startup.count - 1] = {
                    surface->requestedGeneration(), frame ? frame->generation : 0,
                    surface->paintedGeneration, surface->publication, surface->paintedPublication};
#ifdef M511_PUBLICATION
                auto &g = generations[startup.count - 1];
                g.epoch = surface->epoch.load();
                g.exactGeneration = surface->composed.load();
#endif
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
