// Single-surface, device-free protocol peer for the generated guest client.
#include "listeners.hpp"
#include "presentation-time-server.h"
#include "xdg-shell-server.h"
#include <cassert>
#include <wayland-server.h>

static wl_display *display;
static wl_resource *surface, *xdg, *buffer, *feedbacks[2];
static unsigned count;

static void attach(wl_client *, wl_resource *s, wl_resource *b, int32_t,
                   int32_t) {
  assert(s == surface && wl_shm_buffer_get(b));
  buffer = b;
  T542("ATCH", PTR542(s), wl_resource_get_id(b));
}

static void commit(wl_client *, wl_resource *s) {
  T542("CMIT", PTR542(s), PTR542(buffer), count);
  if (!buffer) {
    xdg_surface_send_configure(xdg, 1);
    return;
  }
  assert(count == 2);
  for (auto f : feedbacks) {
    T542("LINK", PTR542(s), PTR542(f));
  }
  T542("APLY", PTR542(s), PTR542(s), PTR542(buffer), PTR542(buffer));
  for (auto f : feedbacks) {
    T542("LIVE", PTR542(s), PTR542(f), PTR542(buffer));
  }
  if (getenv("DELIVER"))
    wp_presentation_feedback_send_discarded(feedbacks[0]);
  if (getenv("FAIL_ACK"))
    wl_client_post_implementation_error(wl_resource_get_client(s), "no ack");
}

static void create(wl_client *client, wl_resource *, uint32_t id) {
  static const struct wl_surface_interface ops = {
      .attach = attach,
      .damage = [](wl_client *, wl_resource *, int32_t, int32_t, int32_t,
                   int32_t) {},
      .frame =
          [](wl_client *c, wl_resource *, uint32_t id) {
            wl_resource_create(c, &wl_callback_interface, 1, id);
          },
      .commit = commit,
  };
  surface = wl_resource_create(client, &wl_surface_interface, 1, id);
  wl_resource_set_implementation(
      surface, &ops, nullptr, [](wl_resource *s) { T542("DEST", PTR542(s)); });
  pid_t pid;
  wl_client_get_credentials(client, &pid, nullptr, nullptr);
  T542("SURF", unsigned(pid), id, PTR542(surface), PTR542(client));
}

static void shell(wl_client *client, wl_resource *, uint32_t id,
                  wl_resource *s) {
  assert(s == surface);
  static const struct xdg_surface_interface ops = {
      .get_toplevel =
          [](wl_client *c, wl_resource *, uint32_t top) {
            static const struct xdg_toplevel_interface ops = {
                .set_title = [](wl_client *, wl_resource *, const char *) {}};
            wl_resource_set_implementation(
                wl_resource_create(c, &xdg_toplevel_interface, 1, top), &ops,
                nullptr, nullptr);
          },
      .ack_configure = [](wl_client *, wl_resource *,
                          uint32_t serial) { assert(serial == 1); }};
  xdg = wl_resource_create(client, &xdg_surface_interface, 1, id);
  wl_resource_set_implementation(xdg, &ops, nullptr, nullptr);
}

static void request(wl_client *client, wl_resource *, wl_resource *s,
                    uint32_t id) {
  assert(s == surface && buffer && count < 2);
  auto f =
      wl_resource_create(client, &wp_presentation_feedback_interface, 1, id);
  feedbacks[count++] = f;
  Withdrawal::feedback(f, f);
  T542("FBRQ", PTR542(s), id, PTR542(f), PTR542(client));
}

template <const wl_interface *iface, auto ops>
static void bind(wl_client *client, void *, uint32_t version, uint32_t id) {
  wl_resource_set_implementation(wl_resource_create(client, iface, version, id),
                                 ops, nullptr, nullptr);
}

int main(int argc, char **argv) {
  assert(argc == 2);
  display = wl_display_create();
  Withdrawal::watch(display);
  static wl_listener stop{};
  stop.notify = [](wl_listener *, void *data) {
    static wl_listener late{};
    late.notify = [](wl_listener *, void *) { wl_display_terminate(display); };
    wl_client_add_destroy_late_listener(static_cast<wl_client *>(data), &late);
  };
  wl_display_add_client_created_listener(display, &stop);
  assert(wl_display_init_shm(display) == 0);
  static const struct wl_compositor_interface comp = {.create_surface = create};
  static const struct xdg_wm_base_interface wm = {.get_xdg_surface = shell};
  static const struct wp_presentation_interface pres = {.feedback = request};
  wl_global_create(display, &wl_compositor_interface, 1, nullptr,
                   bind<&wl_compositor_interface, &comp>);
  wl_global_create(display, &wl_output_interface, 1, nullptr,
                   bind<&wl_output_interface, nullptr>);
  wl_global_create(display, &xdg_wm_base_interface, 1, nullptr,
                   bind<&xdg_wm_base_interface, &wm>);
  wl_global_create(display, &wp_presentation_interface, 1, nullptr,
                   bind<&wp_presentation_interface, &pres>);
  assert(wl_display_add_socket_fd(display, atoi(argv[1])) == 0);
  wl_display_run(display);
  wl_display_destroy(display);
}
