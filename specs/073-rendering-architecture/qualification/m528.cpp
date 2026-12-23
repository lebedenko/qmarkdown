// Private descriptor courier. Never create a lease request.
#include "lease-client.h"
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
#include <set>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <unistd.h>
#include <xf86drm.h>

struct Device {
    unsigned global;
    wp_drm_lease_device_v1 *proxy;
    int fd = -1;
    bool done = false;
};
static std::map<unsigned, Device> devices;
static std::set<dev_t> seen;
static const char *failure;

static void descriptor(void *data, wp_drm_lease_device_v1 *, int fd)
{
    auto &device = *static_cast<Device *>(data);
    struct stat st { };
    if (device.fd >= 0) {
        close(fd);
        failure = "duplicate drm_fd";
        return;
    }
    device.fd = fd;
    if (fstat(fd, &st) || !S_ISCHR(st.st_mode)) {
        failure = "invalid descriptor";
        return;
    }
    auto id = st.st_rdev;
    printf("global %u drm_fd %u:%u\n", device.global, major(id), minor(id));
#ifdef M528_MOCK
    bool primary = id == makedev(1, 3) || id == makedev(1, 5);

#else
    char path[64];
    snprintf(path, sizeof(path), "/dev/dri/card%u", minor(id));
    struct stat node { };
    bool primary = major(id) == 226 && minor(id) < 64 && !stat(path, &node) && S_ISCHR(node.st_mode)
        && node.st_rdev == id;
#endif
    if (!primary) {
        failure = "wrong primary identity";
        return;
    }
#ifdef M528_MOCK
    int rc = -1;
    errno = getenv("MOCK_MASTER") ? EINVAL : EACCES;
#else
    drm_auth auth { };
    int rc = ioctl(fd, DRM_IOCTL_AUTH_MAGIC, &auth);
#endif
    if (rc != -1 || errno != EACCES)
        failure = "non-master status unconfirmed";
    else if (!seen.insert(id).second)
        failure = "duplicate primary";
    else
        printf("global %u non-master confirmed\n", device.global);
}

static const wp_drm_lease_device_v1_listener listener = { descriptor,
    [](void *, auto *, wp_drm_lease_connector_v1 *c) { wp_drm_lease_connector_v1_destroy(c); },
    [](void *data, auto *) { static_cast<Device *>(data)->done = true; },
    [](void *data, auto *proxy) {
        wp_drm_lease_device_v1_destroy(proxy);
        static_cast<Device *>(data)->proxy = nullptr;
    } };
static const wl_registry_listener registryListener
    = { [](void *, wl_registry *registry, unsigned name, const char *interface, unsigned) {
           if (strcmp(interface, wp_drm_lease_device_v1_interface.name))
               return;
           printf("wp_drm_lease_device_v1 %u\n", name);
           auto proxy = static_cast<wp_drm_lease_device_v1 *>(
               wl_registry_bind(registry, name, &wp_drm_lease_device_v1_interface, 1));
           auto &device = devices[name];
           device = { name, proxy };
           if (!proxy || wp_drm_lease_device_v1_add_listener(proxy, &listener, &device))
               failure = "device bind failed";
       },
          [](void *, wl_registry *, unsigned name) {
              if (devices.contains(name))
                  failure = "device withdrawn";
          } };

static bool transfer(int channel, const Device &device)
{
    alignas(cmsghdr) char control[CMSG_SPACE(sizeof(int))] { };
    char payload[32];
    int length = snprintf(payload, sizeof(payload), "%u", device.global);
    iovec io { payload, static_cast<size_t>(length) };
    msghdr msg { };
    msg.msg_iov = &io;
    msg.msg_iovlen = 1;
    msg.msg_control = control;
    msg.msg_controllen = sizeof(control);
    auto *header = CMSG_FIRSTHDR(&msg);
    header->cmsg_level = SOL_SOCKET;
    header->cmsg_type = SCM_RIGHTS;
    header->cmsg_len = CMSG_LEN(sizeof(int));
    memcpy(CMSG_DATA(header), &device.fd, sizeof(int));
    return sendmsg(channel, &msg, MSG_NOSIGNAL) == length;
}

int main(int argc, char **argv)
{
    if (argc != 2)
        return 2;
    setbuf(stdout, nullptr);
    auto display = wl_display_connect(nullptr);
    if (!display) {
        perror("Wayland connect");
        return 1;
    }
    auto registry = wl_display_get_registry(display);
    if (!registry || wl_registry_add_listener(registry, &registryListener, nullptr)
        || wl_display_roundtrip(display) < 0 || wl_display_roundtrip(display) < 0)
        failure = "Wayland discovery failed";
    if (!failure && devices.empty())
        failure = "missing wp_drm_lease_device_v1";
    // drm_fd may arrive after registry synchronization. The parent owns the
    // deadline.
    for (auto &[name, d] : devices) {
        while (!failure && !d.done && d.fd < 0)
            if (wl_display_dispatch(display) < 0)
                failure = "Wayland dispatch failed";
        if (!failure && d.fd < 0)
            failure = "missing drm_fd";
    }
    if (registry)
        wl_registry_destroy(registry);
    for (auto &[name, d] : devices) {
        if (d.proxy)
            wp_drm_lease_device_v1_release(d.proxy);
    }
    // Drain events queued before release, including possible extra descriptors.
    if (wl_display_roundtrip(display) < 0 && !failure)
        failure = "Wayland release failed";
    for (auto &[name, d] : devices) {
        if (d.proxy) {
            wp_drm_lease_device_v1_destroy(d.proxy);
            if (!failure)
                failure = "missing released event";
        }
        if (!failure && !transfer(atoi(argv[1]), d))
            failure = "SCM_RIGHTS failed";
        if (d.fd >= 0)
            close(d.fd);
    }
    wl_display_disconnect(display);
    if (failure)
        fprintf(stderr, "%s\n", failure);
    return failure ? 1 : 0;
}
