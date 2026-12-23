// Offline only. Serve a single inherited socket without a public display name.
#include "lease-server.h"
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static const char *scenario;
static void release(struct wl_client *client, struct wl_resource *resource)
{
    (void)client;
    wp_drm_lease_device_v1_send_released(resource);
    wl_resource_destroy(resource);
}
static const struct wp_drm_lease_device_v1_interface impl = { .release = release };

static void bind_device(struct wl_client *client, void *data, uint32_t version, uint32_t id)
{
    struct wl_resource *r
        = wl_resource_create(client, &wp_drm_lease_device_v1_interface, version, id);
    wl_resource_set_implementation(r, &impl, NULL, NULL);
    if (!strcmp(scenario, "stall"))
        return;
    if (!strcmp(scenario, "delay"))
        usleep(20000);
    if (strcmp(scenario, "missing")) {
        int fd = open(data, O_RDONLY | O_CLOEXEC);
        wp_drm_lease_device_v1_send_drm_fd(r, fd);
        if (!strcmp(scenario, "twice"))
            wp_drm_lease_device_v1_send_drm_fd(r, fd);
        close(fd);
    }
    wp_drm_lease_device_v1_send_done(r);
}
static void finish(struct wl_listener *listener, void *data)
{
    (void)listener;
    wl_display_terminate(wl_client_get_display(data));
}
int main(int argc, char **argv)
{
    if (argc != 3)
        return 2;
    scenario = argv[2];
    struct wl_display *display = wl_display_create();
    if (!display) {
        perror("display");
        return 1;
    }
    struct wl_client *client = wl_client_create(display, atoi(argv[1]));
    if (!client) {
        perror("client");
        return 1;
    }
    struct wl_listener listener = { .notify = finish };
    wl_client_add_destroy_listener(client, &listener);
    if (strcmp(scenario, "absent"))
        wl_global_create(display, &wp_drm_lease_device_v1_interface, 1,
            !strcmp(scenario, "wrong") ? "/dev/full" : "/dev/null", bind_device);
    if (!strcmp(scenario, "hybrid") || !strcmp(scenario, "duplicate"))
        wl_global_create(display, &wp_drm_lease_device_v1_interface, 1,
            !strcmp(scenario, "hybrid") ? "/dev/zero" : "/dev/null", bind_device);
    wl_display_run(display);
    wl_display_destroy(display);
}
