// Private descriptor courier. Never create a lease request.
#include "lease-client.h"
#include <cerrno>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
#include <poll.h>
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

static bool cleaning;
static std::chrono::steady_clock::time_point synchronizedAt;

static void reject(const char *reason)
{
    if (!failure) {
        failure = reason;
        fprintf(stderr, "%s\n", reason);
    }
}

static void descriptor(void *data, wp_drm_lease_device_v1 *, int fd)
{
    auto &device = *static_cast<Device *>(data);
    struct stat st { };
    if (cleaning) {
        close(fd);
        printf("global %u discarded cleanup drm_fd\n", device.global);
        return;
    }
    if (device.fd >= 0) {
        close(fd);
        reject("duplicate drm_fd");
        return;
    }
    device.fd = fd;
    if (fstat(fd, &st) || !S_ISCHR(st.st_mode)) {
        reject("invalid descriptor");
        return;
    }
    auto id = st.st_rdev;
    printf("global %u drm_fd %u:%u\n", device.global, major(id), minor(id));
#ifdef M529_MOCK
    bool primary = id == makedev(1, 3) || id == makedev(1, 5);

#else
    char path[64];
    snprintf(path, sizeof(path), "/dev/dri/card%u", minor(id));
    struct stat node { };
    bool primary = major(id) == 226 && minor(id) < 64 && !stat(path, &node) && S_ISCHR(node.st_mode)
        && node.st_rdev == id;
#endif
    if (!primary) {
        reject("wrong primary identity");
        return;
    }
#ifdef M529_MOCK
    int rc = -1;
    errno = getenv("MOCK_MASTER") ? EINVAL : EACCES;
#else
    drm_auth auth { };
    int rc = ioctl(fd, DRM_IOCTL_AUTH_MAGIC, &auth);
#endif
    if (rc != -1 || errno != EACCES)
        reject("non-master status unconfirmed");
    else if (!seen.insert(id).second)
        reject("duplicate primary");
    else
        printf("global %u non-master confirmed\n", device.global);
}

static const wp_drm_lease_device_v1_listener listener = { descriptor,
    [](void *, auto *, wp_drm_lease_connector_v1 *c) { wp_drm_lease_connector_v1_destroy(c); },
    [](void *data, auto *) { static_cast<Device *>(data)->done = true; },
    [](void *data, auto *proxy) {
        if (!cleaning)
            reject("premature release");
        bool delayed = synchronizedAt != std::chrono::steady_clock::time_point { };
        if (delayed)
            printf("global %u delay_us %lld\n", static_cast<Device *>(data)->global,
                static_cast<long long>(std::chrono::duration_cast<std::chrono::microseconds>(
                    std::chrono::steady_clock::now() - synchronizedAt)
                        .count()));
        printf("global %u acknowledgement %s\n", static_cast<Device *>(data)->global,
            delayed ? "delayed" : "immediate");
        wp_drm_lease_device_v1_destroy(proxy);
        static_cast<Device *>(data)->proxy = nullptr;
    } };
static const wl_registry_listener registryListener
    = { [](void *, wl_registry *registry, unsigned name, const char *interface, unsigned) {
           if (strcmp(interface, wp_drm_lease_device_v1_interface.name))
               return;
           if (devices.contains(name)) {
               reject("duplicate global");
               return;
           }
           printf("wp_drm_lease_device_v1 %u\n", name);
           auto proxy = static_cast<wp_drm_lease_device_v1 *>(
               wl_registry_bind(registry, name, &wp_drm_lease_device_v1_interface, 1));
           auto &device = devices[name];
           device = { name, proxy };
           if (!proxy || wp_drm_lease_device_v1_add_listener(proxy, &listener, &device))
               reject("device bind failed");
       },
          [](void *, wl_registry *, unsigned name) {
              if (devices.contains(name))
                  reject("device withdrawn");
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

// This single-threaded client owns the default queue. Drain queued events
// before polling so an already buffered acknowledgement cannot be missed.
static void drain(wl_display *display)
{
    using namespace std::chrono;
    if (wl_display_roundtrip(display) < 0)
        return reject("Wayland release failed");
    synchronizedAt = steady_clock::now();
    const auto deadline = synchronizedAt + milliseconds(100);
    pollfd socket { wl_display_get_fd(display), POLLIN, 0 };
    for (auto &[name, device] : devices) {
        while (device.proxy) {
            if (wl_display_dispatch_pending(display) < 0)
                return reject("Wayland cleanup failed");
            auto remaining = ceil<milliseconds>(deadline - steady_clock::now());
            if (remaining.count() <= 0)
                return;
            if (!device.proxy)
                break;
            int ready = poll(&socket, 1, remaining.count());
            if (!ready)
                return;
            if (ready < 0 && errno == EINTR)
                continue;
            if (ready < 0 || (socket.revents & (POLLERR | POLLHUP | POLLNVAL))
                || wl_display_dispatch(display) < 0)
                return reject("Wayland cleanup failed");
        }
    }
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
        reject("Wayland discovery failed");
    if (!failure && devices.empty())
        reject("missing wp_drm_lease_device_v1");
    // drm_fd may arrive after registry synchronization. The parent owns the
    // deadline.
    for (auto &[name, d] : devices) {
        while (!failure && !d.done && d.fd < 0)
            if (wl_display_dispatch(display) < 0)
                reject("Wayland dispatch failed");
        if (!failure && d.fd < 0)
            reject("missing drm_fd");
    }
    if (registry)
        wl_registry_destroy(registry);
    if (seen.size() != devices.size())
        reject("incomplete validation");
    for (auto &[name, d] : devices) {
        if (failure)
            break;
        if (!transfer(atoi(argv[1]), d)) {
            reject("SCM_RIGHTS failed");
            break;
        }
        printf("global %u transferred\n", name);
    }
    cleaning = true;
    for (auto &[name, d] : devices) {
        if (d.fd >= 0)
            close(d.fd);
        if (d.proxy) {
            wp_drm_lease_device_v1_release(d.proxy);
            printf("global %u release requested\n", name);
        }
    }
    drain(display);
    for (auto &[name, d] : devices) {
        if (d.proxy) {
            printf("global %u acknowledgement missing\n", name);
            fprintf(stderr, "warning: global %u missing released event\n", name);
            wp_drm_lease_device_v1_destroy(d.proxy);
        }
    }
    wl_display_disconnect(display);
    return failure ? 1 : 0;
}
