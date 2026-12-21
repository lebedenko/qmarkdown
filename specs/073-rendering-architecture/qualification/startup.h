#pragma once

#include <QElapsedTimer>
#include <QJsonArray>
#include <QJsonObject>
#include <QQuickWindow>
#include <atomic>
#include <vector>

// One writer per buffer. Read only after the final armed swap.
// Render serials include unarmed frames, GUI ticks start at one.
struct StartupCapture {
    struct Render {
        qint64 sync = 0, synced = 0, render = 0, submission = 0, swap = 0, tick = 0;
    };
    struct Update {
        qint64 advance = 0, request = 0, updated = 0, returned = 0;
    };
    QElapsedTimer clock;
    qint64 document = 0, motion = 0;
    std::vector<Render> renders;
    std::vector<Update> updates;
    Render unmatched;
    Render *current = &unmatched;
    std::atomic<bool> overflow = false;
    std::atomic<size_t> completed = 0;
    size_t count = 0;

    explicit StartupCapture(QQuickWindow &window) {
        renders.resize(8192);
        updates.reserve(8192);
        clock.start();
        // Include exposure and settling before the document probes are installed.
        QObject::connect(
            &window, &QQuickWindow::beforeSynchronizing, &window,
            [this] {
                if (count == renders.size()) {
                    overflow = true;
                    current = &unmatched;
                    return;
                }
                current = &renders[count++];
                current->sync = clock.nsecsElapsed();
            },
            Qt::DirectConnection);
        auto mark = [&](auto signal, qint64 Render::*field) {
            QObject::connect(
                &window, signal, &window, [this, field] { current->*field = clock.nsecsElapsed(); },
                Qt::DirectConnection);
        };
        mark(&QQuickWindow::afterSynchronizing, &Render::synced);
        mark(&QQuickWindow::beforeRendering, &Render::render);
        mark(&QQuickWindow::afterRendering, &Render::submission);
        QObject::connect(
            &window, &QQuickWindow::frameSwapped, &window,
            [this] {
                current->swap = clock.nsecsElapsed();
                if (!current->tick)
                    completed = count;
            },
            Qt::DirectConnection);
    }

    QJsonObject record(qint64 warmup, qint64 end) const {
        QJsonArray gui, frames;
        for (auto &u : updates)
            gui.append(QJsonObject{{"advanceNs", u.advance},
                                   {"requestNs", u.request},
                                   {"updatedNs", u.updated},
                                   {"returnNs", u.returned}});
        const auto limit = completed.load();
        for (size_t i = 0; i < limit; ++i) {
            const auto &f = renders[i];
            frames.append(QJsonObject{{"tick", f.tick},
                                      {"syncStartNs", f.sync},
                                      {"syncEndNs", f.synced},
                                      {"renderStartNs", f.render},
                                      {"submissionNs", f.submission},
                                      {"swapNs", f.swap}});
        }
        return {{"version", 1},           {"overflow", overflow.load()},
                {"documentNs", document}, {"motionNs", motion},
                {"warmupNs", warmup},     {"endNs", end},
                {"updates", gui},         {"renders", frames}};
    }
};
