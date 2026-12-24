#pragma once
#include "../trace.h"
#include <initializer_list>
#include <wayland-server-core.h>

namespace Withdrawal {
// Immutable callback tickets outlive slot reuse, including delayed callbacks.
struct Ticket {
  wl_listener hook;
  void *resource;
  uintptr_t object;
  unsigned peer, generation;
};
struct Pool {
  Ticket tickets[8192]{};
  unsigned active[1024]{}, count{};
  Ticket *acquire(void *resource, uintptr_t object, unsigned peer) {
    unsigned free = 1024;
    for (unsigned i = 0; i < 1024; ++i) {
      if (!active[i]) {
        if (free == 1024)
          free = i;
      } else if (tickets[active[i] - 1].resource == resource) {
        T542("FULL", 3);
        return nullptr;
      }
    }
    if (count == 8192 || free == 1024) {
      T542("FULL", 2);
      return nullptr;
    }
    auto &t = tickets[count];
    t = {{}, resource, object, peer, ++count};
    active[free] = count;
    return &t;
  }
  bool release(Ticket *t, void *data) {
    for (auto &id : active)
      if (id && id == t->generation && t->resource == data) {
        id = 0;
        T542("REAP", t->object, t->peer, t->generation);
        return true;
      }
    T542("FULL", 4);
    return false;
  }
};
inline Pool pool;
inline Ticket early[256], late[256];
inline void begin(wl_listener *hook, void *client) {
  T542("DOWN", PTR542(client), reinterpret_cast<Ticket *>(hook)->peer);
}
inline void end(wl_listener *hook, void *client) {
  T542("GONE", PTR542(client), reinterpret_cast<Ticket *>(hook)->peer);
}
inline void created(wl_listener *, void *data) {
  static unsigned count;
  if (count == 256) {
    T542("FULL", 1);
    return;
  }
  auto client = static_cast<wl_client *>(data);
  auto &first = early[count];
  auto &last = late[count];
  first.hook.notify = begin;
  last.hook.notify = end;
  first.peer = last.peer = ++count;
  pid_t pid = 0;
  wl_client_get_credentials(client, &pid, nullptr, nullptr);
  T542("PEER", PTR542(client), count, unsigned(pid));
  wl_client_add_destroy_listener(client, &first.hook);
  wl_client_add_destroy_late_listener(client, &last.hook);
}
inline void watch(wl_display *display) {
  for (size_t i = 0; i < sizeof pool; i += 4096)
    reinterpret_cast<volatile char *>(&pool)[i] = 0;
  for (auto tickets : {early, late})
    for (size_t i = 0; i < sizeof early; i += 4096)
      reinterpret_cast<volatile char *>(tickets)[i] = 0;
  static wl_listener listener{};
  listener.notify = created;
  wl_display_add_client_created_listener(display, &listener);
}
inline void retired(wl_listener *hook, void *data) {
  pool.release(reinterpret_cast<Ticket *>(hook), data);
}
inline void feedback(wl_resource *resource, void *object) {
  auto client = wl_resource_get_client(resource);
  auto hook = wl_client_get_destroy_late_listener(client, end);
  if (!hook) {
    T542("FULL", 5);
    return;
  }
  auto t = pool.acquire(resource, PTR542(object),
                        reinterpret_cast<Ticket *>(hook)->peer);
  if (!t)
    return;
  t->hook.notify = retired;
  T542("MAKE", t->object, t->peer, wl_resource_get_id(resource), t->generation);
  wl_resource_add_destroy_listener(resource, &t->hook);
}
} // namespace Withdrawal
