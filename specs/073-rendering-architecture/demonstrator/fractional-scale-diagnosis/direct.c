#define _GNU_SOURCE
#include <wayland-client.h>
#include "xdg-shell.h"
#include "viewporter.h"
#include "fractional-scale-v1.h"
#include <stdbool.h>
#include <signal.h>
#include <string.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>

static struct wl_display *display;
static struct wl_compositor *compositor;
static struct wl_shm *shm;
static struct xdg_wm_base *shell;
static struct wp_viewporter *viewporter;
static struct wp_fractional_scale_manager_v1 *manager;
static struct wl_surface *surface;
static struct wp_viewport *viewport;
static bool configured;
static volatile sig_atomic_t running = 1;
static void stop(int signum) { (void)signum; running = 0; }
static uint32_t preference; // No desktop-setting input; wait for the protocol.
static unsigned outstanding;
struct buffer { struct wl_buffer *object; void *memory; size_t size; };
static long long ns(void) {
    struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t);
    return (long long)t.tv_sec * 1000000000 + t.tv_nsec;
}
static void released(void *data, struct wl_buffer *object) {
    struct buffer *b = data;
    wl_buffer_destroy(object); munmap(b->memory, b->size); free(b); --outstanding;
}
static const struct wl_buffer_listener buffer_listener = {released};
static void paint(void) {
    if (!configured || !preference) return;
    if (preference > 960 || outstanding >= 16) { running = false; return; }
    int w = (800 * preference + 119) / 120;
    int h = (600 * preference + 119) / 120;
    size_t size = (size_t)w * h * 4;
    int fd = memfd_create("fractional-control", MFD_CLOEXEC);
    if (fd < 0 || ftruncate(fd, size)) { perror("shm"); exit(2); }
    void *memory = mmap(NULL, size, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    if (memory == MAP_FAILED) { perror("mmap"); exit(2); }
    uint32_t *pixels = memory;
    for (size_t i = 0; i < size / 4; ++i) pixels[i] = 0xffeeeeee;
    struct wl_shm_pool *pool = wl_shm_create_pool(shm, fd, size);
    struct buffer *b = calloc(1, sizeof(*b));
    if (!b) exit(2);
    b->memory = memory; b->size = size;
    b->object = wl_shm_pool_create_buffer(pool, 0, w, h, w * 4, WL_SHM_FORMAT_XRGB8888);
    wl_buffer_add_listener(b->object, &buffer_listener, b); ++outstanding;
    wl_shm_pool_destroy(pool); close(fd);
    wp_viewport_set_destination(viewport, 800, 600);
    wl_surface_attach(surface, b->object, 0, 0);
    wl_surface_damage_buffer(surface, 0, 0, w, h);
    wl_surface_commit(surface);
    printf("{\"kind\":\"buffer\",\"monoNs\":%lld,\"surfaceId\":%u,\"logical\":[800,600],\"buffer\":[%d,%d],\"density\":%.8f}\n",
        ns(), wl_proxy_get_id((struct wl_proxy *)surface), w, h, preference / 120.0);
    fflush(stdout);
}
static void preferred(void *data, struct wp_fractional_scale_v1 *object, uint32_t scale) {
    (void)data;
    printf("{\"kind\":\"preference\",\"monoNs\":%lld,\"objectId\":%u,\"scale120\":%u}\n",
        ns(), wl_proxy_get_id((struct wl_proxy *)object), scale); fflush(stdout);
    preference = scale; paint();
}
static const struct wp_fractional_scale_v1_listener fractional_listener = {preferred};
static void configure(void *data, struct xdg_surface *object, uint32_t serial) {
    (void)data; xdg_surface_ack_configure(object, serial); configured = true; paint();
}
static const struct xdg_surface_listener surface_listener = {configure};
static void top_configure(void *data, struct xdg_toplevel *top, int32_t w, int32_t h, struct wl_array *states) {
    (void)data; (void)top; (void)w; (void)h; (void)states;
}
static void top_close(void *data, struct xdg_toplevel *top) { (void)data; (void)top; running = false; }
static const struct xdg_toplevel_listener top_listener = {.configure = top_configure, .close = top_close};
static void ping(void *data, struct xdg_wm_base *base, uint32_t serial) { (void)data; xdg_wm_base_pong(base, serial); }
static const struct xdg_wm_base_listener shell_listener = {ping};
static void global(void *data, struct wl_registry *r, uint32_t name, const char *interface, uint32_t version) {
    (void)data;
    if (!strcmp(interface, "wl_compositor") && version >= 4) compositor = wl_registry_bind(r, name, &wl_compositor_interface, 4);
    if (!strcmp(interface, "wl_shm")) shm = wl_registry_bind(r, name, &wl_shm_interface, 1);
    if (!strcmp(interface, "xdg_wm_base")) shell = wl_registry_bind(r, name, &xdg_wm_base_interface, 1);
    if (!strcmp(interface, "wp_viewporter")) viewporter = wl_registry_bind(r, name, &wp_viewporter_interface, 1);
    if (!strcmp(interface, "wp_fractional_scale_manager_v1")) manager = wl_registry_bind(r, name, &wp_fractional_scale_manager_v1_interface, 1);
}
static void removed(void *data, struct wl_registry *registry, uint32_t name) {
    (void)data; (void)registry; (void)name;
    // Conservative identity-drift stop; never silently continue after removal.
    running = false;
}
static const struct wl_registry_listener registry_listener = {global, removed};
int main(void) {
    struct sigaction action = {.sa_handler = stop};
    sigemptyset(&action.sa_mask);
    sigaction(SIGTERM, &action, NULL); sigaction(SIGINT, &action, NULL);
    display = wl_display_connect(NULL);
    if (!display) return 2;
    struct wl_registry *registry = wl_display_get_registry(display);
    wl_registry_add_listener(registry, &registry_listener, NULL);
    if (wl_display_roundtrip(display) < 0 || !compositor || !shm || !shell || !viewporter || !manager) return 3;
    xdg_wm_base_add_listener(shell, &shell_listener, NULL);
    surface = wl_compositor_create_surface(compositor);
    viewport = wp_viewporter_get_viewport(viewporter, surface);
    struct wp_fractional_scale_v1 *fractional = wp_fractional_scale_manager_v1_get_fractional_scale(manager, surface);
    wp_fractional_scale_v1_add_listener(fractional, &fractional_listener, NULL);
    struct xdg_surface *xdg = xdg_wm_base_get_xdg_surface(shell, surface);
    xdg_surface_add_listener(xdg, &surface_listener, NULL);
    struct xdg_toplevel *top = xdg_surface_get_toplevel(xdg);
    xdg_toplevel_add_listener(top, &top_listener, NULL);
    xdg_toplevel_set_title(top, "fractional-scale direct control");
    xdg_toplevel_set_app_id(top, "qmarkdown.fractional-diagnosis");
    printf("{\"kind\":\"start\",\"monoNs\":%lld,\"pid\":%d,\"surfaceId\":%u,\"objectId\":%u}\n", ns(), getpid(),
        wl_proxy_get_id((struct wl_proxy *)surface), wl_proxy_get_id((struct wl_proxy *)fractional)); fflush(stdout);
    wl_surface_commit(surface);
    while (running && wl_display_dispatch(display) >= 0) {}
    printf("{\"kind\":\"destroy\",\"monoNs\":%lld}\n", ns()); fflush(stdout);
    wp_fractional_scale_v1_destroy(fractional); wp_viewport_destroy(viewport);
    xdg_toplevel_destroy(top); xdg_surface_destroy(xdg); wl_surface_destroy(surface);
    wl_display_flush(display); wl_display_disconnect(display);
    return running ? 4 : 0;
}
