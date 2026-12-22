// Private M5.27 observer. The synthetic build has no DRM or Vulkan entry
// points.
#include <cerrno>
#include <cstdint>
#include <ctime>
#include <iostream>
#include <nlohmann/json.hpp>
#include <stdexcept>
#include <xf86drm.h>
using Json = nlohmann::json;
using Ns = int64_t;

static Json request()
{
    std::string line;
    if (!std::getline(std::cin, line))
        throw std::runtime_error("cancelled");
    return Json::parse(line);
}
static void emit(const Json &value) { std::cout << value.dump() << std::endl; }

#ifdef M527_MOCK

static Json inventory() { return request(); }

static Ns now() { return 10000000000LL; }
#else
#include <filesystem>
#include <map>
#include <memory>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <system_error>
#include <unistd.h>
#include <vulkan/vulkan.h>
#include <xf86drmMode.h>

static std::map<int, int> descriptors;
static void require(bool ok, const char *what)
{
    if (!ok)
        throw std::system_error(errno, std::generic_category(), what);
}

static void observer(int fd)
{
    // drmIsMaster can obscure unexpected errors. Accept only the non-master
    // EACCES response to the same invalid (zero) magic check.
    drm_auth auth{};
    if (ioctl(fd, DRM_IOCTL_AUTH_MAGIC, &auth) != -1 || errno != EACCES)
        throw std::runtime_error("non-master status unconfirmed");
}

static void vkCheck(VkResult result)
{
    if (result != VK_SUCCESS)
        throw std::runtime_error("Vulkan result " + std::to_string(result));
}

static Json vulkan()
{
    VkApplicationInfo app{};
    app.sType = VK_STRUCTURE_TYPE_APPLICATION_INFO;
    app.apiVersion = VK_API_VERSION_1_1;
    VkInstanceCreateInfo info{};
    info.sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO;
    info.pApplicationInfo = &app;
    VkInstance instance{};
    vkCheck(vkCreateInstance(&info, nullptr, &instance));
    uint32_t count = 0;
    vkCheck(vkEnumeratePhysicalDevices(instance, &count, nullptr));
    std::vector<VkPhysicalDevice> devices(count);
    vkCheck(vkEnumeratePhysicalDevices(instance, &count, devices.data()));
    Json result = Json::array();
    for (uint32_t i = 0; i < count; ++i) {
        auto d = devices[i];
        uint32_t n = 0;
        vkCheck(vkEnumerateDeviceExtensionProperties(d, nullptr, &n, nullptr));
        std::vector<VkExtensionProperties> extensions(n);
        vkCheck(vkEnumerateDeviceExtensionProperties(d, nullptr, &n, extensions.data()));
        Json names = Json::object();
        for (uint32_t j = 0; j < n; ++j)
            names[extensions[j].extensionName] = extensions[j].specVersion;
        VkPhysicalDeviceDrmPropertiesEXT drm{};
        drm.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_DRM_PROPERTIES_EXT;
        VkPhysicalDeviceProperties2 p{};
        p.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2;
        if (names.contains("VK_EXT_physical_device_drm"))
            p.pNext = &drm;
        vkGetPhysicalDeviceProperties2(d, &p);
        Json gpu = {{"name", p.properties.deviceName},
                    {"vendor", p.properties.vendorID},
                    {"device", p.properties.deviceID},
                    {"extensions", names}};
        if (drm.hasPrimary)
            gpu["primary"] = {drm.primaryMajor, drm.primaryMinor};
        if (drm.hasRender)
            gpu["render"] = {drm.renderMajor, drm.renderMinor};
        result.push_back(gpu);
    }
    vkDestroyInstance(instance, nullptr);
    return result;
}

static Json card(int fd)
{
    observer(fd);
    std::unique_ptr<drmVersion, decltype(&drmFreeVersion)> version(drmGetVersion(fd),
                                                                   drmFreeVersion);
    require(bool(version), "driver");
    uint64_t mono = 0;
    require(drmGetCap(fd, DRM_CAP_TIMESTAMP_MONOTONIC, &mono) == 0, "clock");
    std::unique_ptr<drmModeRes, decltype(&drmModeFreeResources)> res(drmModeGetResources(fd),
                                                                     drmModeFreeResources);
    require(bool(res), "resources");
    Json connectors = Json::array();
    for (int i = 0; i < res->count_connectors; ++i) {
        std::unique_ptr<drmModeConnector, decltype(&drmModeFreeConnector)> c(
            drmModeGetConnectorCurrent(fd, res->connectors[i]), drmModeFreeConnector);
        require(bool(c), "cached connector");
        Json row = {{"id", c->connector_id},
                    {"type", c->connector_type},
                    {"index", c->connector_type_id},
                    {"state", c->connection},
                    {"encoder", c->encoder_id}};
        if (c->encoder_id) {
            std::unique_ptr<drmModeEncoder, decltype(&drmModeFreeEncoder)> e(
                drmModeGetEncoder(fd, c->encoder_id), drmModeFreeEncoder);
            require(bool(e), "encoder");
            row["crtc"] = e->crtc_id;
            if (e->crtc_id) {
                std::unique_ptr<drmModeCrtc, decltype(&drmModeFreeCrtc)> crtc(
                    drmModeGetCrtc(fd, e->crtc_id), drmModeFreeCrtc);
                require(bool(crtc), "crtc");
                row["active"] = bool(crtc->mode_valid);
                auto &m = crtc->mode;
                row["mode"] = {m.hdisplay, m.vdisplay, m.clock, m.htotal,
                               m.vtotal,   m.flags,    m.vscan};
            }
        }
        connectors.push_back(row);
    }
    return {{"driver", version->name}, {"monotonic", mono}, {"connectors", connectors}};
}

static Json inventory()
{
    if (!getuid() || getuid() != geteuid())
        throw std::runtime_error("desktop user required");
    auto fds = request().get<std::vector<int>>();

    for (const auto &entry : std::filesystem::directory_iterator("/dev/dri")) {
        if (!entry.path().filename().string().starts_with("card"))
            continue;
        struct stat st{};
        require(stat(entry.path().c_str(), &st) == 0, "primary");
        auto id = minor(st.st_rdev);
        Json device = {{"path", entry.path().string()}, {"primary", {major(st.st_rdev), id}}};
        auto sys =
            std::filesystem::canonical("/sys/class/drm" / entry.path().filename() / "device");
        device["bus"] = sys.string();
        for (auto &node : std::filesystem::directory_iterator(sys / "drm")) {
            if (node.path().filename().string().starts_with("renderD")) {
                struct stat r{};
                require(stat(("/dev/dri" / node.path().filename()).c_str(), &r) == 0, "render");
                device["render"] = {major(r.st_rdev), minor(r.st_rdev)};
            }
        }
        emit({{"node", device}});
        for (int fd : fds) {
            struct stat f{};
            require(fstat(fd, &f) == 0, "descriptor");
            if (S_ISCHR(f.st_mode) && f.st_rdev == st.st_rdev)
                descriptors.emplace(id, fd);
        }
        if (!descriptors.contains(id))
            throw std::runtime_error("missing inherited non-master descriptor");
        device.update(card(descriptors.at(id)));
        emit({{"card", device}});
    }
    return {{"complete", true}};
}

static Ns now()
{
    timespec t{};
    require(clock_gettime(CLOCK_MONOTONIC, &t) == 0, "monotonic");
    return Ns(t.tv_sec) * 1000000000 + t.tv_nsec;
}
#endif

static Json sample(int id, int crtc, Ns deadline)
{
    drm_crtc_get_sequence s{};
    s.crtc_id = crtc;
#ifdef M527_MOCK
    auto r = request();
    if (r.at("minor") != id || r.at("crtc") != crtc)
        throw std::runtime_error("unexpected mock controller");
    Ns start = r.at("start");
    int rc = r.at("rc");
    int error = r.at("errno");
    s.active = r.at("active");
    s.sequence = r.at("sequence");
    s.sequence_ns = r.at("stamp");
    Ns end = r.at("end");
#else
    int fd = descriptors.at(id);
    timespec ts{deadline / 1000000000, deadline % 1000000000};
    int err = clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &ts, nullptr);
    if (err)
        throw std::system_error(err, std::generic_category(), "absolute sleep");
    observer(fd);
    Ns start = now();
    if (start >= deadline + 5000000)
        throw std::runtime_error("missed sampling slot");
    int rc = ioctl(fd, DRM_IOCTL_CRTC_GET_SEQUENCE, &s);
    int error = rc ? errno : 0;
    Ns end = now();
#endif
    return {{"deadline", deadline},
            {"start", start},
            {"end", end},
            {"duration", end - start},
            {"rc", rc},
            {"errno", error},
            {"active", s.active},
            {"sequence", s.sequence},
            {"stamp", s.sequence_ns}};
}

int main()
{
    try {
        emit(inventory());
        auto selection = request();
#ifdef M527_MOCK
        emit(selection.at("gpus"));
#else
        emit(vulkan());
#endif
        Ns deadline = now();
        for (int i = 0; i < 32; ++i) {
            if (request() != i)
                throw std::runtime_error("sample index");
            deadline += 5000000;
            emit(sample(selection.at("minor"), selection.at("crtc"), deadline));
        }
    } catch (const std::exception &e) {
        emit({{"error", e.what()}});
        return 1;
    }
}
