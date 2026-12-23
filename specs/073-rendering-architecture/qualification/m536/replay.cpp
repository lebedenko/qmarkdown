#include "Ownership.hpp"
#include "PresentationAttempts.hpp"
#include <aquamarine/backend/Headless.hpp>
#include <cassert>
#include <iostream>
#include <set>
#include <algorithm>
#include <memory>
using namespace Aquamarine;
using namespace Tracking;

namespace {
struct Frame {
    int                        number;
    std::string                output, crtc;
    uintptr_t                  token;
    uint64_t                   id;
    uint32_t                   seq;
    bool                       queued;
    std::set<std::string>      surfaces;
    std::map<int, std::string> requests;
};
struct Slot {
    int  frame   = 0;
    bool waiting = false, early = false;
};
struct Member {
    std::string surface;
    int         commit;
    int         batch = 0;
};

struct Replay {
    Registry                                                registry;
    Monitor::CPresentationAttempts                          client;
    std::map<int, Frame>                                    frames;
    std::map<std::string, std::unique_ptr<CHeadlessOutput>> outputs;
    std::map<std::string, Slot>                             slots;
    std::map<std::string, int>                              draws;
    std::map<int, Member>                                   live;
    std::map<int, uintptr_t>                                handles;
    std::map<int, uintptr_t>                                trials;
    std::set<int>                                           closed;
    int                                                     accepted = 0, notices = 0, callback = 0;
    static inline Replay*                                   active;

    static void                                             deliver(uintptr_t handle, const Terminal* event) noexcept {
        ++active->notices;
        active->client.receive(handle, event);
    }
    void finish(int id, const char* status, const Terminal* event = nullptr) {
        auto member = live.extract(id);
        assert(member);
        std::cout << "R " << id << ' ' << status << ' ' << member.mapped().surface << ' ' << member.mapped().commit << ' ' << (event ? event->when.tv_sec : 0) << ' '
                  << (event ? event->seq : 0) << '\n';
    }
    void closeBatch(int batch, const Terminal* event = nullptr) {
        for (auto it = live.begin(); it != live.end();) {
            auto [id, member] = *it++;
            if (member.batch == batch)
                finish(id, event ? "presented" : "discarded", event);
        }
    }
    uintptr_t begin(const Frame& f) {
        auto output       = outputs.at(f.output).get();
        auto batch        = draws.at(f.output);
        auto handle       = client.begin(output, output, [this, batch, n = f.number](const Terminal& event) {
            assert(closed.insert(n).second);
            std::cout << "T " << n << ' ' << int(event.end) << '\n';
            closeBatch(batch, event.end == End::Presented ? &event : nullptr);
            if (callback == n) {
                callback = 0;
                for (auto op : {"commit", "queue", "sync"})
                    step(op, frames.at(2));
            }
        });
        handles[f.number] = handle;
        return registry.reserve(output, handle, deliver);
    }
    void retire(Slot& slot, End reason) {
        if (!slot.frame)
            return;
        auto& f   = frames.at(slot.frame);
        auto  key = registry.lookup(&slot, f.token);
        slot      = {};
        // The fake clock carries the physical event index solely for post-run scoring.
        timespec               stamp{f.number, 1234};
        IOutput::SPresentEvent event{.presented = true, .when = &stamp, .seq = f.seq, .commitID = f.id};
        registry.retire(key, reason == End::Presented ? &event : nullptr, reason);
        registry.flush();
    }
    void step(std::string op, const Frame& f) {
        auto  n    = f.number;
        auto& slot = slots[f.crtc];
        auto& out  = f.output;
        if (op == "commit" || op == "skip" || op == "unmap") {
            for (auto it = live.begin(); it != live.end();) {
                auto [id, member] = *it++;
                if ((!member.batch || op == "unmap") && f.surfaces.contains(member.surface))
                    finish(id, "discarded");
            }
        }
        if (op == "commit" || op == "append" || op == "request") {
            for (auto& [id, s] : f.requests)
                live.emplace(id, Member{s, n});
        } else if (op == "destroy" || op == "withdraw") {
            for (auto& [id, s] : f.requests)
                if (live.contains(id))
                    finish(id, "destroyed");
        } else if (op == "queue" || op == "stage") {
            assert(!draws.contains(out));
            draws[out] = n;
            for (auto& [id, m] : live)
                if (!m.batch && f.surfaces.contains(m.surface))
                    m.batch = n;
        } else if (op == "repeat" || op == "cursor" || op == "abandon") {
            closeBatch(draws.at(out));
            draws.erase(out);
        } else if (op == "reject" || op == "unsupported" || op == "directFail" || op == "syncFail" || op == "fenceRetry" || op == "atomicRetry") {
            auto key = begin(f);
            if (op == "atomicRetry") {
                trials[n] = key;
                return;
            }
            registry.reject(key);
            client.resolve(handles[n], {0, op == "unsupported" ? ENOTSUP : EIO});
            if (op == "syncFail" || op == "reject") {
                closeBatch(draws.at(out));
                draws.erase(out);
            }
        } else if (op == "sync" || op == "async" || op == "cursorPrimary" || op == "noFlip" || op == "substitute" || op == "reentrant") {
            auto key = trials.contains(n) ? trials.extract(n).mapped() : begin(f);
            ++accepted;
            draws.erase(out);
            if (op != "noFlip") {
                retire(slot, End::Cancelled);
                slot = {n, f.queued};
            }
            if (op == "noFlip" || op == "substitute")
                registry.retire(key, nullptr, End::Discarded);
            else
                registry.bind(key, &slot, f.token, f.id);
            if (op == "reentrant")
                retire(slot, End::Presented);
            client.resolve(handles[n], {f.id, 0});
            registry.flush();
        } else if (op == "failedRearm" || op == "rearm") {
            retire(slot, End::Cancelled);
            if (op == "rearm")
                slot = {n};
        } else if (op == "inject" || op == "missing" || op == "badOutput" || op == "badID" || op == "badPayload") {
            Terminal event{End::Presented, f.id + (op == "badID"), {n, 1}, f.seq, 0, 1, op != "badPayload", op == "badOutput" ? nullptr : outputs.at(out).get()};
            client.receive(op == "missing" ? 0 : handles[n], &event);
        } else if (op == "shutdown" || op == "remove") {
            for (auto& [name, output] : outputs) {
                if (op != "shutdown" && name != out)
                    continue;
                registry.cancel(output.get());
                registry.flush();
                client.detach(output.get());
                for (auto& [id, s] : slots)
                    if (s.frame && frames.at(s.frame).output == name)
                        s = {};
                if (draws.contains(name))
                    closeBatch(draws.extract(name).mapped());
            }
        } else if (op == "flip" || op == "callback" || op == "ready" || op == "invalidate" || op == "fail" || op == "cancel") {
            if (!slot.frame || frames.at(slot.frame).token != f.token || frames.at(slot.frame).output != out)
                return;
            if (op == "callback")
                callback = n;
            if (op == "ready") {
                slot.waiting = false;
                if (slot.early)
                    retire(slot, End::Presented);
            } else if (op == "flip" || op == "callback") {
                if (slot.waiting)
                    slot.early = true;
                else
                    retire(slot, End::Presented);
            } else
                retire(slot, op == "cancel" ? End::Cancelled : End::Discarded);
        } else
            assert(op == "retain" || op == "idle" || op == "compose" || op == "skip" || op == "unmap" || op == "seed" || op == "retag" || op == "blocked");
    }
    void run(int count) {
        active = this;
        for (int i = 1; i <= count; ++i) {
            auto& f = frames[i];
            int   surfaces, observers;
            std::cin >> f.number >> f.output >> f.crtc >> f.token >> f.id >> f.seq >> f.queued >> surfaces >> observers;
            if (!outputs.contains(f.output))
                outputs[f.output] = std::make_unique<CHeadlessOutput>(f.output, nullptr);
            for (int j = 0; j < surfaces; ++j) {
                std::string surface;
                std::cin >> surface;
                f.surfaces.insert(surface);
                for (int k = 0; k < observers; ++k) {
                    int id;
                    std::cin >> id;
                    f.requests.emplace(id, surface);
                }
            }
        }
        std::string op;
        int         n;
        while (std::cin >> op && op != "end") {
            std::cin >> n;
            step(op, frames.at(n));
        }
        auto armed = std::count_if(slots.begin(), slots.end(), [](const auto& pair) { return pair.second.frame != 0; });
        std::cout << "E " << accepted << ' ' << notices << ' ' << closed.size() << ' '
                  << live.size() + draws.size() + trials.size() + armed + registry.live.size() + client.attempts.size() << '\n';
    }
};

} // namespace

int main() {
    uint8_t counter = 254;
    assert(next(counter) == 255 && !next(counter) && !next(counter));
    Monitor::CPresentationAttempts attempts;
    int                            generation = 1, delivered = 0;
    auto                           output     = std::make_unique<CHeadlessOutput>("test", nullptr);
    auto                           completion = [&](const Terminal& t) {
        assert(t.seq == 101);
        ++delivered;
    };
    auto     first = attempts.begin(&generation, output.get(), completion);
    Terminal payload{End::Presented, 0, {3, 17}, 101, 0, 1, true, output.get()};
    attempts.receive(first, &payload);
    attempts.resolve(first, {0, EIO});
    auto second = attempts.begin(&generation, output.get(), completion);
    attempts.receive(first, &payload);
    attempts.receive(second, &payload);
    payload.seq = 102;
    attempts.receive(second, &payload);
    assert(!delivered);
    attempts.resolve(second, {0, 0});
    attempts.receive(second, &payload);
    assert(delivered == 1);
    auto detached = attempts.begin(&generation, output.get(), completion);
    attempts.resolve(detached, {0, 0});
    attempts.detach(&generation);
    attempts.receive(detached, &payload);
    assert(delivered == 1);
    attempts.serial = UINTPTR_MAX;
    assert(!attempts.begin(&generation, output.get(), completion));
    int count;
    while (std::cin >> count)
        Replay{}.run(count);
}
