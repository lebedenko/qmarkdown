// Exercise the same entry points without creating a real instance.
#include "vulkan_layer.cpp"
#include <cassert>
#include <thread>

static void *instanceKey = &instances, *deviceKey = &devices;
static VkInstance instance = (VkInstance)&instanceKey;
static VkDevice device = (VkDevice)&deviceKey;
static VkResult makeInstance(const VkInstanceCreateInfo *, Alloc,
                             VkInstance *out) {
  *out = instance;
  return VK_SUCCESS;
}
static VkResult makeDevice(VkPhysicalDevice, const VkDeviceCreateInfo *, Alloc,
                           VkDevice *out) {
  *out = device;
  return VK_SUCCESS;
}
static VkResult waitIdle(VkDevice h) {
  assert(h == device);
  return VK_TIMEOUT;
}
static PFN_vkVoidFunction deviceProc(VkDevice h, const char *n) {
  assert(h == device);
  if (!strcmp(n, "vkDeviceWaitIdle"))
    return (PFN_vkVoidFunction)waitIdle;
  if (!strcmp(n, "vkQueueSubmit2KHR"))
    return (PFN_vkVoidFunction)waitIdle;
  return nullptr;
}
static PFN_vkVoidFunction instanceProc(VkInstance h, const char *n) {
  if (!strcmp(n, "vkCreateInstance"))
    return (PFN_vkVoidFunction)makeInstance;
  assert(h == instance);
  if (!strcmp(n, "vkCreateDevice"))
    return (PFN_vkVoidFunction)makeDevice;
  return deviceProc(device, n);
}
int main() {
  VkNegotiateLayerInterface v{};
  v.sType = LAYER_NEGOTIATE_INTERFACE_STRUCT;
  assert(vkNegotiateLoaderLayerInterfaceVersion(&v) ==
         VK_ERROR_INITIALIZATION_FAILED);
  v.loaderLayerInterfaceVersion = 3;
  assert(!vkNegotiateLoaderLayerInterfaceVersion(&v) &&
         v.loaderLayerInterfaceVersion == 2);
  VkLayerInstanceLink il{nullptr, instanceProc, nullptr};
  VkLayerInstanceCreateInfo ic{VK_STRUCTURE_TYPE_LOADER_INSTANCE_CREATE_INFO};
  ic.u.pLayerInfo = &il;
  VkInstanceCreateInfo i{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO, &ic};
  VkInstance x;
  assert(!((PFN_vkCreateInstance)v.pfnGetInstanceProcAddr(
      nullptr, "vkCreateInstance"))(&i, nullptr, &x));
  VkLayerDeviceLink dl{nullptr, instanceProc, deviceProc};
  VkLayerDeviceCreateInfo dc{VK_STRUCTURE_TYPE_LOADER_DEVICE_CREATE_INFO};
  dc.u.pLayerInfo = &dl;
  VkDeviceCreateInfo d{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO, &dc};
  VkDevice y;
  assert(!((PFN_vkCreateDevice)gipa(x, "vkCreateDevice"))((VkPhysicalDevice)x,
                                                          &d, nullptr, &y));
  assert(!ic.u.pLayerInfo && !dc.u.pLayerInfo);
  assert(!gdpa(y, "vkQueueSubmit2") &&
         gdpa(y, "vkQueueSubmit2KHR") == (PFN_vkVoidFunction)QueueSubmit2KHR);
  auto f = (PFN_vkDeviceWaitIdle)v.pfnGetDeviceProcAddr(y, "vkDeviceWaitIdle");
  assert(f == (PFN_vkDeviceWaitIdle)gipa(x, "vkDeviceWaitIdle"));
  auto run = [&] {
    for (unsigned i = 0; i < capacity / 2; i++)
      assert(f(y) == VK_TIMEOUT);
  };
  std::thread worker(run);
  run();
  worker.join();
  assert(used == capacity && !overflow);
  for (auto &r : records)
    assert(r.thread && r.start && r.end >= r.start && r.result == VK_TIMEOUT &&
           r.args[0] == U(device));
  assert(f(y) == VK_TIMEOUT && overflow);
}
