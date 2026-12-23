#include <unistd.h>
#include <climits>
#include <sys/eventfd.h>
#include <aquamarine/backend/DRM.hpp>
#include <aquamarine/backend/Session.hpp>
#include <aquamarine/backend/drm/Legacy.hpp>
#include <aquamarine/backend/drm/Atomic.hpp>
#include <aquamarine/output/Tracking.hpp>
#include <cassert>
#include <atomic>
#include <thread>
#include <chrono>
using namespace Aquamarine;
using namespace Hyprutils::Memory;
using namespace Tracking;

// Replace device entry points in this executable only. No session is opened.
CSessionDevice::CSessionDevice(CSharedPointer<CSession>, const std::string&) {}
CSessionDevice::~CSessionDevice() {}
void CDRMFB::import() {
    id = 14;
}
void             CDRMFB::drop() {}
drmModeModeInfo* SDRMConnector::getCurrentMode() {
    return static_cast<drmModeModeInfo*>(calloc(1, sizeof(drmModeModeInfo)));
}
CSharedPointer<IBuffer> CSwapchain::next(int*) {
    return buffers.at(0);
}
static std::function<void()> nested;
static std::atomic<int>      failures, calls;
static int                   ioctlResult(int fd) {
    assert(fd == -1 || fd == INT_MAX);
    ++calls;
    if (failures > 0) {
        --failures;
        errno = EINVAL;
        return -1;
    }
    return 0;
}
extern "C" int drmModePageFlip(int fd, uint32_t, uint32_t, uint32_t, void*) {
    return ioctlResult(fd);
}
extern "C" int drmModeAtomicCommit(int fd, drmModeAtomicReqPtr, uint32_t, void*) {
    return ioctlResult(fd);
}
extern "C" int drmModeSetCursor(int fd, uint32_t, uint32_t, uint32_t, uint32_t) {
    assert(fd == -1);
    return 0;
}
extern "C" int drmModeSetCrtc(int fd, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t*, int, drmModeModeInfoPtr) {
    assert(fd == -1);
    return 0;
}
extern "C" int drmModeConnectorSetProperty(int fd, uint32_t, uint32_t, uint64_t) {
    assert(fd == -1);
    return 0;
}
extern "C" int drmModeCreatePropertyBlob(int fd, const void*, size_t, uint32_t* blob) {
    assert(fd == -1);
    *blob = 4;
    return 0;
}
extern "C" int drmModeDestroyPropertyBlob(int fd, uint32_t) {
    assert(fd == -1);
    return 0;
}

class Buffer : public IBuffer {
  public:
    eBufferCapability caps() override {
        return BUFFER_CAPABILITY_NONE;
    }
    eBufferType type() override {
        return BUFFER_TYPE_MISC;
    }
    void update(const Hyprutils::Math::CRegion&) override {}
    bool isSynchronous() override {
        return true;
    }
    bool good() override {
        return true;
    }
};

static std::vector<std::pair<uintptr_t, Terminal>> events;
static auto                                        dispatch = std::this_thread::get_id();
static void                                        finish(uintptr_t key, const Terminal* event) noexcept {
    assert(std::this_thread::get_id() == dispatch);
    events.emplace_back(key, *event);
    if (nested)
        std::exchange(nested, {})();
}

int main() {
    auto host             = makeShared<CBackend>();
    host->session         = makeShared<CSession>();
    host->session->active = true;
    auto backend          = makeShared<CDRMBackend>(host);
    backend->self         = backend;
    backend->gpu          = makeShared<CSessionDevice>(host->session, "");
    backend->impl         = makeShared<CDRMLegacyImpl>(backend);
    auto c                = makeShared<SDRMConnector>();
    auto slot             = makeShared<SDRMCRTC>();
    slot->id              = 7;
    slot->backend         = backend;
    slot->primary         = makeShared<SDRMPlane>();
    backend->crtcs.push_back(slot);
    backend->connectors.push_back(c);
    c->backend      = backend;
    c->self         = c;
    c->status       = DRM_MODE_CONNECTED;
    c->crtc         = slot;
    c->refresh      = 60000;
    auto output     = makeShared<CDRMOutput>("mock", backend, c);
    c->output       = output;
    output->self    = output;
    auto mode       = makeShared<SOutputMode>();
    mode->modeInfo  = drmModeModeInfo{};
    auto& state     = output->state->internalState;
    state.enabled   = true;
    state.mode      = mode;
    state.drmFormat = DRM_FORMAT_XRGB8888;
    auto buf        = makeShared<Buffer>();
    auto api        = aq_tracking_v1();
    assert(api->support(output.get()) == 1);
    auto submit = [&](uintptr_t handle, const IOutput::SCommitOptions* opts = nullptr) {
        output->state->setBuffer(buf);
        return api->submit(output.get(), opts, handle, finish);
    };
    auto                    flip = [&](uintptr_t token) { backend->handlePageFlip(token, 123, 45, 67, 7); };
    IOutput::SCommitOptions opts{};
    assert(submit(1, &opts).error == ENOTSUP);
    assert(!submit(2).error);
    auto first = slot->pendingFlip.id.value();
    assert(output->commit());
    assert(events.empty());
    backend->handlePageFlip(first, 99, 44, 11, 8);
    assert(events.empty());
    flip(first);
    flip(first);
    assert(events.size() == 1 && events.back().first == 2 && events.back().second.seq == 123 && events.back().second.when.tv_nsec == 67000);
    failures = 1;
    assert(!submit(3).error);
    flip(first);
    assert(events.size() == 1);
    flip(slot->pendingFlip.id.value());
    assert(events.size() == 2 && events.back().first == 3);
    backend->drmProps.supportsAsyncCommit = true;
    state.presentationMode                = AQ_OUTPUT_PRESENTATION_IMMEDIATE;
    assert(!submit(4).error);
    assert(events.size() == 3 && events.back().second.seq == 0 && events.back().second.end == End::Presented);
    flip(slot->pendingFlip.id.value());
    assert(events.size() == 3);
    state.presentationMode = AQ_OUTPUT_PRESENTATION_VSYNC;
    assert(!submit(5).error);
    c->invalidateFrame();
    assert(events.size() == 4 && events.back().second.end != End::Presented);
    failures = 2;
    assert(submit(6).error && events.size() == 4);
    c->commitTainted        = false;
    backend->atomic         = true;
    backend->impl           = makeShared<CDRMAtomicImpl>(backend);
    c->props.values.max_bpc = 12;
    c->maxBpcBounds         = {8, 10};
    failures                = 1;
    assert(!submit(7).error);
    assert(c->maxBpcFailed);
    flip(slot->pendingFlip.id.value());
    assert(events.size() == 5 && events.back().first == 7);
    backend->gpu->fd = INT_MAX;
    assert(backend->initCommitThread());
    assert(api->support(output.get()) == 3);
    std::vector<int> order;
    auto             committed = output->events.commit.listen([&] { order.push_back(1); });
    auto             result    = output->events.commitResult.listen([&](const auto&) { order.push_back(2); });
    auto             presented = output->events.present.listen([&](const auto&) { order.push_back(3); });
    auto             drain     = [&] {
        backend->flushAsyncCommitEvents();
        for (int i = 0; i < 2000 && output->pendingAsyncCommit; ++i) {
            backend->dispatchCommitResults();
            std::this_thread::sleep_for(std::chrono::milliseconds(1));
        }
        assert(!output->pendingAsyncCommit);
    };
    const auto receipt = submit(8, &opts);
    assert(!receipt.error && receipt.publicID);
    flip(slot->pendingFlip.id.value());
    backend->handlePageFlip(slot->pendingFlip.id.value(), 555, 11, 33, 7);
    assert(events.size() == 5 && order.empty());
    drain();
    assert((order == std::vector<int>{1, 2, 3}));
    assert(events.size() == 6 && events.back().second.publicID == receipt.publicID && events.back().second.seq == 123);
    failures = 1;
    assert(submit(9, &opts).publicID);
    drain();
    assert(events.size() == 7 && events.back().second.end != End::Presented);
    // Cancel after the ioctl began, with an early flip waiting for result dispatch.
    auto previousCalls = calls.load();
    assert(submit(23, &opts).publicID);
    auto early = slot->pendingFlip.id.value();
    flip(early);
    for (int i = 0; i < 2000 && calls == previousCalls; ++i)
        std::this_thread::sleep_for(std::chrono::milliseconds(1));
    assert(calls > previousCalls);
    backend->cancelAsyncOutput(output.get(), true);
    flip(early);
    assert(events.size() == 8 && events.back().first == 23 && events.back().second.end == End::Cancelled);
    opts.targetPresentation = std::chrono::steady_clock::now() + std::chrono::hours(1);
    assert(submit(10, &opts).publicID);
    backend->cancelAsyncOutput(output.get(), true);
    assert(events.size() == 9 && events.back().second.end != End::Presented);
    assert(submit(11, &opts).publicID);
    backend->stopCommitThread();
    assert(events.size() == 10 && events.back().second.end != End::Presented);
    backend->gpu->fd = -1;
    assert(!submit(12).error);
    nested = [&] { assert(!submit(13).error); };
    flip(slot->pendingFlip.id.value());
    flip(slot->pendingFlip.id.value());
    assert(events.size() == 12 && events.back().first == 13);

    assert(!submit(14).error);
    auto                    displaced = slot->pendingFlip.id.value();
    SDRMConnectorCommitData replacement{};
    replacement.enabled     = true;
    replacement.mainFB      = slot->primary->front;
    replacement.flags       = DRM_MODE_PAGE_FLIP_EVENT;
    replacement.outputState = state;
    failures                = 1;
    assert(!c->commitState(replacement));
    flip(displaced);
    assert(events.size() == 13 && events.back().first == 14 && events.back().second.end != End::Presented);
    c->invalidateFrame();
    assert(!api->submit(output.get(), nullptr, 15, finish).error);
    assert(events.size() == 14 && events.back().second.end == End::Discarded);

    auto sibling                          = makeShared<SDRMConnector>();
    sibling->backend                      = backend;
    sibling->self                         = sibling;
    sibling->status                       = DRM_MODE_CONNECTED;
    sibling->crtc                         = makeShared<SDRMCRTC>();
    sibling->crtc->backend                = backend;
    sibling->crtc->id                     = 8;
    sibling->crtc->primary                = makeShared<SDRMPlane>();
    sibling->output                       = makeShared<CDRMOutput>("sibling", backend, sibling);
    sibling->output->self                 = sibling->output;
    sibling->output->state->internalState = state;
    sibling->output->state->setBuffer(buf);
    backend->connectors.push_back(sibling);
    backend->crtcs.push_back(sibling->crtc);
    assert(!api->submit(sibling->output.get(), nullptr, 16, finish).error);
    auto siblingToken = sibling->crtc->pendingFlip.id.value();
    output->state->setEnabled(true);
    failures = 1;
    assert(!submit(17).error);
    auto token = slot->pendingFlip.id.value();
    backend->handlePageFlip(token, 1, 8, 0, 8);
    assert(events.size() == 14);
    backend->handlePageFlip(siblingToken, 2, 8, 0, 8);
    assert(events.back().first == 16);
    flip(token);
    assert(events.size() == 16 && events.back().first == 17);
    sibling->disconnect();

    mode->pixelSize                 = {20, 20};
    output->swapchain               = makeShared<CSwapchain>(nullptr, backend);
    output->swapchain->options.size = mode->pixelSize;
    auto fresh                      = makeShared<Buffer>();
    fresh->size                     = mode->pixelSize;
    output->swapchain->buffers.push_back(fresh);
    output->state->setEnabled(true);
    assert(!submit(18).error);
    assert(events.size() == 17 && events.back().second.end == End::Discarded);
    flip(slot->pendingFlip.id.value());
    assert(events.size() == 17);
    assert(!submit(19).error);
    c->setCRTC(nullptr);
    assert(events.size() == 18 && events.back().second.end != End::Presented);
    c->setCRTC(slot);
    const int fence = eventfd(1, EFD_CLOEXEC);
    assert(fence >= 0);
    output->state->setExplicitInFence(fence);
    failures = 2;
    assert(submit(21).error && events.size() == 18);
    output->state->resetExplicitFences();
    close(fence);
    assert(!submit(22).error);
    flip(slot->pendingFlip.id.value());
    assert(events.size() == 19 && events.back().first == 22);
    backend->m_lastPageFlipID = UINTPTR_MAX;
    assert(submit(20).error && !slot->pendingFlip.id);
    c->disconnect();
}
