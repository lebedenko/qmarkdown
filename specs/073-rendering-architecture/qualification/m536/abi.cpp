#include <aquamarine/backend/DRM.hpp>
#include <aquamarine/backend/Headless.hpp>
#include <aquamarine/backend/Wayland.hpp>
#include <aquamarine/backend/drm/Atomic.hpp>
#include <aquamarine/backend/drm/Legacy.hpp>
#include <cassert>
#include <iostream>
#include <dlfcn.h>
#ifdef UPDATED
#include "PresentationAttempts.hpp"
#endif

using namespace Aquamarine;
using namespace Hyprutils::Memory;
// Keep the real output RTTI and vtable, without a Wayland client connection.
CWaylandOutput::CWaylandOutput(const std::string&, CWeakPointer<CWaylandBackend> b) : backend(b) {}

template <typename T>
void layout() {
    std::cout << sizeof(T) << " " << alignof(T) << " ";
}
int main(int argc, char** argv) {
    layout<IOutput>();
    layout<IOutput::SCommitOptions>();
    layout<IOutput::SCommitResult>();
    layout<IOutput::SCommitSubmission>();
    layout<IOutput::SPresentEvent>();
    layout<COutputState>();
    layout<COutputState::SInternalState>();
    layout<CDRMBackend>();
    layout<CDRMOutput>();
    layout<SDRMCRTC>();
    layout<SDRMConnector>();
    layout<SDRMConnectorCommitData>();
    layout<CDRMAtomicRequest>();
    layout<CDRMAtomicImpl>();
    layout<CDRMLegacyImpl>();
    using Event = IOutput::SPresentEvent;
    std::cout << offsetof(Event, when) << " " << offsetof(Event, seq) << " " << offsetof(Event, refresh) << " " << offsetof(Event, flags) << " " << offsetof(Event, commitID) << " "
              << offsetof(SDRMCRTC, pendingFlip) << " " << offsetof(CDRMOutput, pendingAsyncCommit) << " " << offsetof(CDRMBackend, m_lastPageFlipID) << "\n";
    auto            host = makeShared<CBackend>();
    auto            wl   = makeShared<CWaylandBackend>(host);
    CWaylandOutput  wayland("test", wl);
    CHeadlessOutput headless("test", nullptr);
    auto            symbol = dlsym(RTLD_DEFAULT, "aq_tracking_v1");
    assert(argc == 2 && bool(symbol) == (std::string(argv[1]) == "modified"));
#ifdef UPDATED
    using namespace Tracking;
    auto table = symbol ? reinterpret_cast<decltype(&aq_tracking_v1)>(symbol)() : nullptr;
    assert(!Monitor::negotiate(table, &wayland) && !Monitor::negotiate(table, &headless));
    if (table) {
        auto copy    = *table;
        copy.support = [](IOutput*) noexcept { return 1U; };
        assert(Monitor::negotiate(&copy, &headless));
        copy.version = 2;
        assert(!Monitor::negotiate(&copy, &headless));
        copy.version = 1;
        --copy.bytes;
        assert(!Monitor::negotiate(&copy, &headless));
        ++copy.bytes;
        copy.submit = nullptr;
        assert(!Monitor::negotiate(&copy, &headless));
    }
#endif
    int  order   = 0;
    auto commit  = headless.events.commit.listen([&] { assert(++order == 1); });
    auto present = headless.events.present.listen([&](const Event& event) { assert(++order == 2 && event.presented && !event.commitID && !event.seq && !event.when); });
    assert(headless.commit() && order == 2);
}
