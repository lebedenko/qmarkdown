// Adapted from demonstrator/performance-experiment/native.cpp.
#pragma once
#include <wayland-client.h>
#include "presentation.h"
#include <deque>
#include <qpa/qplatformwindow_p.h>
struct Frame {
    QJsonObject row{{"presentation", "missing"}};
    qint64 swap = 0, submission = 0;
    struct wp_presentation_feedback *feedback = nullptr;
    ~Frame() {
        if (feedback)
            wp_presentation_feedback_destroy(feedback);
    }
};
struct Presentation {
    wl_display *display = nullptr;
    wl_surface *surface = nullptr;
    wl_registry *registry = nullptr;
    wp_presentation *object = nullptr;
    uint32_t clock = 0;
    bool clockKnown = false;
    static void clockId(void *data, wp_presentation *, uint32_t id) {
        auto p = static_cast<Presentation *>(data);
        p->clock = id;
        p->clockKnown = true;
    }
    static void global(void *data, wl_registry *registry, uint32_t name, const char *interface,
                       uint32_t version) {
        auto p = static_cast<Presentation *>(data);
        if (std::string(interface) == "wp_presentation") {
            p->object = static_cast<wp_presentation *>(
                wl_registry_bind(registry, name, &wp_presentation_interface, std::min(version, 1u)));
            static const wp_presentation_listener listener = {clockId};
            wp_presentation_add_listener(p->object, &listener, p);
        }
    }
    static void removed(void *, wl_registry *, uint32_t) {}

    void init(QQuickWindow &window) {
        auto native = window.nativeInterface<QNativeInterface::Private::QWaylandWindow>();
        auto app = qGuiApp->nativeInterface<QNativeInterface::QWaylandApplication>();
        if (!native || !app)
            return;
        surface = native->surface();
        display = app->display();
        registry = wl_display_get_registry(display);
        static const wl_registry_listener listener = {global, removed};
        wl_registry_add_listener(registry, &listener, this);
        wl_display_roundtrip(display);
        wl_display_roundtrip(display);
    }
    static void syncOutput(void *data, struct wp_presentation_feedback *, wl_output *output) {
        static_cast<Frame *>(data)->row["syncOutputProxyId"] =
            qint64(wl_proxy_get_id(reinterpret_cast<wl_proxy *>(output)));
    }
    static void presented(void *data, struct wp_presentation_feedback *feedback, uint32_t hi, uint32_t lo,
                          uint32_t ns, uint32_t refresh, uint32_t seqHi, uint32_t seqLo, uint32_t flags) {
        auto f = static_cast<Frame *>(data);
        f->row["presentation"] = "presented";
        f->row["presentedNs"] = ((qint64(hi) << 32) | lo) * 1000000000 + ns;
        f->row["refreshNs"] = qint64(refresh);
        f->row["sequence"] = (qint64(seqHi) << 32) | seqLo;
        f->row["presentationFlags"] = qint64(flags);
        wp_presentation_feedback_destroy(feedback);
        f->feedback = nullptr;
    }
    static void discarded(void *data, struct wp_presentation_feedback *feedback) {
        auto f = static_cast<Frame *>(data);
        f->row["presentation"] = "discarded";
        wp_presentation_feedback_destroy(feedback);
        f->feedback = nullptr;
    }
    void request(Frame &f) {
        if (!object)
            return;
        f.feedback = wp_presentation_feedback(object, surface);
        static const wp_presentation_feedback_listener listener = {syncOutput, presented, discarded};
        wp_presentation_feedback_add_listener(f.feedback, &listener, &f);
    }
    ~Presentation() {
        if (object)
            wp_presentation_destroy(object);
        if (registry)
            wl_registry_destroy(registry);
    }
};
