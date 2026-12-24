#pragma once
#include "../trace.h"
#include <wayland-server-core.h>

// Dispatch thread only. Keep listener storage alive even if the protocol
// wrapper is erased before libwayland finishes destroying the resource.
namespace Withdrawal {
struct Observer {
    wl_listener hook;
    uintptr_t generation;
    uintptr_t object;
};

inline void begin(wl_listener* hook, void* client) {
    T542("DOWN", PTR542(client), reinterpret_cast<Observer*>(hook)->generation);
}

inline void end(wl_listener* hook, void* client) {
    T542("GONE", PTR542(client), reinterpret_cast<Observer*>(hook)->generation);
}

inline void created(wl_listener*, void* data) {
    static Observer early[64], late[64];
    static unsigned count;
    if (count == 64) {
        T542("FULL", 1);
        return;
    }
    auto client = static_cast<wl_client*>(data);
    auto& first = early[count];
    auto& last = late[count];
    first.hook.notify = begin;
    last.hook.notify = end;
    first.generation = last.generation = ++count;
    pid_t pid = 0;
    wl_client_get_credentials(client, &pid, nullptr, nullptr);
    T542("PEER", PTR542(client), count, unsigned(pid));
    wl_client_add_destroy_listener(client, &first.hook);
    wl_client_add_destroy_late_listener(client, &last.hook);
}

inline void watch(wl_display* display) {
    static wl_listener listener{};
    listener.notify = created;
    wl_display_add_client_created_listener(display, &listener);
}

inline void retired(wl_listener* hook, void*) {
    auto observer = reinterpret_cast<Observer*>(hook);
    T542("REAP", observer->object, observer->generation);
}

inline void feedback(wl_resource* resource, void* object) {
    static Observer observers[64];
    static unsigned count;
    auto client = wl_resource_get_client(resource);
    auto late = wl_client_get_destroy_late_listener(client, end);
    if (!late || count == 64) {
        T542("FULL", 2);
        return;
    }
    auto& observer = observers[count++];
    observer.hook.notify = retired;
    observer.generation = reinterpret_cast<Observer*>(late)->generation;
    observer.object = PTR542(object);
    T542("MAKE", observer.object, observer.generation, wl_resource_get_id(resource));
    wl_resource_add_destroy_listener(resource, &observer.hook);
}
}
