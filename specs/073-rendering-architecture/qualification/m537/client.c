#define _GNU_SOURCE
#include "presentation-time.h"
#include "xdg-shell.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>
#include <wayland-client.h>

static struct wl_output *monitor;
static struct wl_display *display;
static struct wl_compositor *compositor;
static struct wl_shm *shm;
static struct xdg_wm_base *shell;
static struct wp_presentation *presentation;
static int configured, pending, frame_pending;
struct request {
  int id, done;
};
static struct request requests[16];

static void ping(void *data, struct xdg_wm_base *wm, uint32_t serial) {
  xdg_wm_base_pong(wm, serial);
}
static const struct xdg_wm_base_listener wm_listener = {ping};
static void global(void *data, struct wl_registry *r, uint32_t id,
                   const char *name, uint32_t version) {
#define BIND(variable, type)                                                   \
  if (!strcmp(name, #type))                                                    \
  variable = wl_registry_bind(r, id, &type##_interface, 1)
  if (monitor && !strcmp(name, "wl_output"))
    exit(77);
  BIND(monitor, wl_output);
  BIND(compositor, wl_compositor);
  BIND(shm, wl_shm);
  BIND(shell, xdg_wm_base);
  BIND(presentation, wp_presentation);
#undef BIND
}
static void removed(void *data, struct wl_registry *r, uint32_t id) {}
static const struct wl_registry_listener registry_listener = {global, removed};

static void configure(void *data, struct xdg_surface *surface,
                      uint32_t serial) {
  xdg_surface_ack_configure(surface, serial);
  configured = 1;
}
static const struct xdg_surface_listener surface_listener = {configure};
static void frame(void *data, struct wl_callback *callback, uint32_t time) {
  frame_pending = 0;
  wl_callback_destroy(callback);
}
static const struct wl_callback_listener frame_listener = {frame};
static void output(void *data, struct wp_presentation_feedback *fb,
                   struct wl_output *out) {
  struct request *req = data;
  if (out != monitor)
    exit(3);
  printf("O %d\n", req->id);
}
static void terminal(struct request *req, struct wp_presentation_feedback *fb) {
  if (req->done++)
    exit(3);
  --pending;
  wp_presentation_feedback_destroy(fb);
}
static void presented(void *data, struct wp_presentation_feedback *fb,
                      uint32_t hi, uint32_t lo, uint32_t ns, uint32_t refresh,
                      uint32_t sh, uint32_t sl, uint32_t flags) {
  struct request *req = data;
  printf("P %d %u %u %u %u %u %u %u\n", req->id, hi, lo, ns, refresh, sh, sl,
         flags);
  terminal(req, fb);
}
static void discarded(void *data, struct wp_presentation_feedback *fb) {
  struct request *req = data;
  printf("D %d\n", req->id);
  terminal(req, fb);
}
static const struct wp_presentation_feedback_listener feedback_listener = {
    output, presented, discarded};

static void dispatch(void) {
  if (wl_display_dispatch(display) < 0)
    exit(4);
}
static void exercise(int generation, int withdraw) {
  struct wl_surface *surface = wl_compositor_create_surface(compositor);
  struct xdg_surface *xdg = xdg_wm_base_get_xdg_surface(shell, surface);
  configured = 0;
  xdg_surface_add_listener(xdg, &surface_listener, NULL);
  struct xdg_toplevel *top = xdg_surface_get_toplevel(xdg);
  xdg_toplevel_set_title(top, "M5.37");
  wl_surface_commit(surface);
  while (!configured)
    dispatch();
  enum { side = 256, bytes = side * side * 4 };
  struct wl_buffer *buffers[4];
  for (int i = 0; i < 4; i++) {
    int commit = generation * 4 + i;
    int fd = memfd_create("m537", MFD_CLOEXEC);
    if (fd < 0 || ftruncate(fd, bytes))
      exit(5);
    void *map = mmap(NULL, bytes, PROT_WRITE, MAP_SHARED, fd, 0);
    if (map == MAP_FAILED)
      exit(5);
    memset(map, 32 + commit * 25, bytes);
    munmap(map, bytes);
    struct wl_shm_pool *pool = wl_shm_create_pool(shm, fd, bytes);
    close(fd);
    struct wl_buffer *buffer = wl_shm_pool_create_buffer(
        pool, 0, side, side, side * 4, WL_SHM_FORMAT_XRGB8888);
    wl_shm_pool_destroy(pool);
    buffers[i] = buffer;
    wl_surface_attach(surface, buffer, 0, 0);
    wl_surface_damage(surface, 0, 0, side, side);
    for (int j = 0; j < 2; j++) {
      int id = commit * 2 + j;
      requests[id] = (struct request){id, 0};
      wp_presentation_feedback_add_listener(
          wp_presentation_feedback(presentation, surface), &feedback_listener,
          &requests[id]);
      pending++;
      if (!withdraw)
        printf("R %d %d\n", id, commit);
    }
    // Replace commit 1 immediately. Pace the other submissions by frame
    // callback.
    if (i != 1) {
      frame_pending = 1;
      wl_callback_add_listener(wl_surface_frame(surface), &frame_listener,
                               NULL);
    }
    wl_surface_commit(surface);
    if (withdraw) {
      if (wl_display_flush(display) < 0)
        exit(6);
      wl_display_disconnect(display);
      puts("W");
      return;
    }
    if (i != 1)
      while (frame_pending || pending)
        dispatch();
  }
  for (int i = 0; i < 4; ++i)
    wl_buffer_destroy(buffers[i]);
  xdg_toplevel_destroy(top);
  xdg_surface_destroy(xdg);
  wl_surface_destroy(surface);
  if (wl_display_roundtrip(display) < 0)
    exit(7);
  puts("S");
}

int main(int argc, char **argv) {
  setbuf(stdout, NULL);
  display = wl_display_connect(NULL);
  if (!display)
    return 1;
  struct wl_registry *registry = wl_display_get_registry(display);
  wl_registry_add_listener(registry, &registry_listener, NULL);
  if (wl_display_roundtrip(display) < 0)
    return 1;
  if (!monitor || !compositor || !shm || !shell || !presentation)
    return 77;
  xdg_wm_base_add_listener(shell, &wm_listener, NULL);
  if (argc == 2) {
    exercise(0, 1);
    return 0;
  }
  exercise(0, 0);
  exercise(1, 0);
  wl_display_disconnect(display);
  puts("E");
  return 0;
}
