// Private Linux explicit layer for the pinned M5.15 viewer.
#include <atomic>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <type_traits>
#include <unistd.h>
#include <vulkan/vk_layer.h>

namespace {
using U = uint64_t;
constexpr unsigned capacity = 65536;
struct Record {
  const char *name;
  U thread, start, end;
  int result;
  unsigned count;
  U args[24];
};
Record records[capacity];
std::atomic<unsigned> used{};
std::atomic<bool> overflow{};

U now() {
  timespec t;
  clock_gettime(CLOCK_MONOTONIC, &t);
  return U(t.tv_sec) * 1000000000 + t.tv_nsec;
}

// Flush only on unload, after the viewer has finished recording.
__attribute__((destructor)) void flush() {
  auto path = getenv("M519_TRACE");
  if (!path || !used)
    return;
  auto f = fopen(path, "wx");
  if (!f)
    return;
  fprintf(f, "[%u,%d", used.load(), int(overflow.load()));
  for (unsigned i = 0; i < used && i < capacity; i++) {
    auto &r = records[i];
    fprintf(f, ",\n[%u,\"%s\",%lu,%lu,%lu,%d", i, r.name, r.thread, r.start,
            r.end, r.result);
    for (unsigned j = 0; j < r.count; j++)
      fprintf(f, ",%lu", r.args[j]);
    fputc(']', f);
  }
  fprintf(f, "]\n");
  fclose(f);
}

struct Call {
  Record *r = nullptr;
  template <class... A> Call(const char *name, A... args) {
    unsigned i = used.fetch_add(1, std::memory_order_relaxed);
    if (i >= capacity) {
      overflow = true;
      return;
    }
    r = &records[i];
    r->name = name;
    static thread_local auto tid = gettid();
    r->thread = tid;
    add(args...);
  }
  template <class... A> void add(A... args) {
    if (!r)
      return;
    if (r->count + sizeof...(args) > 24) {
      overflow = true;
      return;
    }
    ((r->args[r->count++] = U(args)), ...);
  }
  template <class T> void list(unsigned n, const T *p) {
    add(n);
    for (unsigned i = 0; i < n; i++)
      add(p[i]);
  }
  template <class F, class... A> auto invoke(F f, A... args) {
    if (r)
      r->start = now();
    if constexpr (std::is_void_v<std::invoke_result_t<F, A...>>) {
      f(args...);
      if (r)
        r->end = now();
    } else {
      auto result = f(args...);
      if (r) {
        r->end = now();
        r->result = result;
      }
      return result;
    }
  }
};

#define COMMANDS(X)                                                            \
  X(QueueSubmit)                                                               \
  X(QueueSubmit2) X(QueueSubmit2KHR) X(QueuePresentKHR) X(AcquireNextImageKHR) \
      X(AcquireNextImage2KHR) X(WaitForFences) X(GetFenceStatus)               \
          X(ResetFences) X(WaitSemaphores) X(WaitSemaphoresKHR)                \
              X(QueueWaitIdle) X(DeviceWaitIdle) X(EndCommandBuffer)           \
                  X(BeginCommandBuffer) X(ResetCommandBuffer)                  \
                      X(FreeCommandBuffers) X(CmdWriteTimestamp)               \
                          X(CreateQueryPool) X(DestroyQueryPool)               \
                              X(CreateSwapchainKHR) X(DestroySwapchainKHR)     \
                                  X(DestroyDevice)

struct Instance {
  void *key;
  VkInstance handle;
  PFN_vkGetInstanceProcAddr get;
  PFN_GetPhysicalDeviceProcAddr physical;
};
struct Device {
  void *key;
  PFN_vkGetDeviceProcAddr get;
#define FIELD(n) PFN_vk##n n;
  COMMANDS(FIELD)
#undef FIELD
};
// Fixed dispatch slots, never recycle a live entry. Creation is serialized by
// the viewer.
Instance instances[16];
Device devices[16];
template <class T, class H> T &lookup(T (&table)[16], H handle) {
  void *key = *reinterpret_cast<void **>(handle);
  for (auto &t : table)
    if (t.key == key)
      return t;
  abort();
}
template <class T, class Info>
auto link(const Info *info, VkStructureType type) {
  auto p = (T *)info->pNext;
  while (p && (p->sType != type || p->function != VK_LAYER_LINK_INFO))
    p = (T *)p->pNext;
  if (!p || !p->u.pLayerInfo)
    abort();
  auto next = p->u.pLayerInfo;
  p->u.pLayerInfo = next->pNext;
  return next;
}
using Alloc = const VkAllocationCallbacks *;
VkResult createInstance(const VkInstanceCreateInfo *info, Alloc a,
                        VkInstance *out) {
  auto l = link<VkLayerInstanceCreateInfo>(
      info, VK_STRUCTURE_TYPE_LOADER_INSTANCE_CREATE_INFO);
  auto get = l->pfnNextGetInstanceProcAddr;
  auto physical = l->pfnNextGetPhysicalDeviceProcAddr;
  auto f = (PFN_vkCreateInstance)get(nullptr, "vkCreateInstance");
  auto result = f(info, a, out);
  if (result == VK_SUCCESS) {
    for (auto &t : instances)
      if (!t.key) {
        t = {*(void **)*out, *out, get, physical};
        return result;
      }
    abort();
  }
  return result;
}
void destroyInstance(VkInstance h, Alloc a) {
  auto &t = lookup(instances, h);
  auto f = (PFN_vkDestroyInstance)t.get(h, "vkDestroyInstance");
  f(h, a);
  t = {};
}
VkResult createDevice(VkPhysicalDevice h, const VkDeviceCreateInfo *info,
                      Alloc a, VkDevice *out) {
  auto l = link<VkLayerDeviceCreateInfo>(
      info, VK_STRUCTURE_TYPE_LOADER_DEVICE_CREATE_INFO);
  auto get = l->pfnNextGetDeviceProcAddr;
  auto f = (PFN_vkCreateDevice)l->pfnNextGetInstanceProcAddr(
      lookup(instances, h).handle, "vkCreateDevice");
  auto result = f(h, info, a, out);
  if (result == VK_SUCCESS) {
    for (auto &t : devices)
      if (!t.key) {
        t.key = *(void **)*out;
        t.get = get;
#define LOAD(n) t.n = (PFN_vk##n)get(*out, "vk" #n);
        COMMANDS(LOAD)
#undef LOAD
        return result;
      }
    abort();
  }
  return result;
}
void DestroyDevice(VkDevice h, Alloc a) {
  auto &t = lookup(devices, h);
  t.DestroyDevice(h, a);
  t = {};
}
#define FORWARD(n, ...)                                                        \
  return c.invoke(lookup(devices, h).n, h __VA_OPT__(, ) __VA_ARGS__)
#define SIMPLE(n, T)                                                           \
  VkResult n(T h) {                                                            \
    Call c(#n, h);                                                             \
    FORWARD(n);                                                                \
  }
SIMPLE(QueueWaitIdle, VkQueue)
SIMPLE(DeviceWaitIdle, VkDevice)
SIMPLE(EndCommandBuffer, VkCommandBuffer)
VkResult BeginCommandBuffer(VkCommandBuffer h,
                            const VkCommandBufferBeginInfo *p) {
  Call c("BeginCommandBuffer", h);
  FORWARD(BeginCommandBuffer, p);
}
VkResult ResetCommandBuffer(VkCommandBuffer h,
                            VkCommandBufferResetFlags flags) {
  Call c("ResetCommandBuffer", h);
  FORWARD(ResetCommandBuffer, flags);
}
void FreeCommandBuffers(VkDevice h, VkCommandPool p, unsigned n,
                        const VkCommandBuffer *b) {
  Call c("FreeCommandBuffers", p);
  c.list(n, b);
  FORWARD(FreeCommandBuffers, p, n, b);
}
void CmdWriteTimestamp(VkCommandBuffer h, VkPipelineStageFlagBits s,
                       VkQueryPool p, unsigned i) {
  Call c("CmdWriteTimestamp", h, p, i, s);
  FORWARD(CmdWriteTimestamp, s, p, i);
}
#define RESOURCE(n, ...)                                                       \
  VkResult Create##n(VkDevice h, const Vk##n##CreateInfo *p, Alloc a,          \
                     Vk##n *out) {                                             \
    Call c("Create" #n, __VA_ARGS__);                                          \
    auto v = c.invoke(lookup(devices, h).Create##n, h, p, a, out);             \
    if (v == VK_SUCCESS)                                                       \
      c.add(*out);                                                             \
    return v;                                                                  \
  }                                                                            \
  void Destroy##n(VkDevice h, Vk##n p, Alloc a) {                              \
    Call c("Destroy" #n, p);                                                   \
    FORWARD(Destroy##n, p, a);                                                 \
  }
RESOURCE(QueryPool, p->queryType, p->queryCount)
VkResult CreateSwapchainKHR(VkDevice h, const VkSwapchainCreateInfoKHR *p,
                            Alloc a, VkSwapchainKHR *out) {
  Call c("CreateSwapchainKHR", p->oldSwapchain);
  auto v = c.invoke(lookup(devices, h).CreateSwapchainKHR, h, p, a, out);
  if (v == VK_SUCCESS)
    c.add(*out);
  return v;
}
void DestroySwapchainKHR(VkDevice h, VkSwapchainKHR p, Alloc a) {
  Call c("DestroySwapchainKHR", p);
  FORWARD(DestroySwapchainKHR, p, a);
}
VkResult WaitForFences(VkDevice h, unsigned n, const VkFence *p, VkBool32 all,
                       U timeout) {
  Call c("WaitForFences", h);
  c.list(n, p);
  FORWARD(WaitForFences, n, p, all, timeout);
}
VkResult ResetFences(VkDevice h, unsigned n, const VkFence *p) {
  Call c("ResetFences", h);
  c.list(n, p);
  FORWARD(ResetFences, n, p);
}
VkResult GetFenceStatus(VkDevice h, VkFence f) {
  Call c("GetFenceStatus", h, f);
  FORWARD(GetFenceStatus, f);
}
#define WAIT(name)                                                             \
  VkResult name(VkDevice h, const VkSemaphoreWaitInfo *p, U timeout) {         \
    Call c(#name, h);                                                          \
    c.list(p->semaphoreCount, p->pSemaphores);                                 \
    FORWARD(name, p, timeout);                                                 \
  }
WAIT(WaitSemaphores)
WAIT(WaitSemaphoresKHR)
VkResult AcquireNextImageKHR(VkDevice h, VkSwapchainKHR s, U timeout,
                             VkSemaphore sem, VkFence f, unsigned *image) {
  Call c("AcquireNextImageKHR", s, sem, f);
  auto v = c.invoke(lookup(devices, h).AcquireNextImageKHR, h, s, timeout, sem,
                    f, image);
  if (v == VK_SUCCESS || v == VK_SUBOPTIMAL_KHR)
    c.add(*image);
  return v;
}
VkResult AcquireNextImage2KHR(VkDevice h, const VkAcquireNextImageInfoKHR *p,
                              unsigned *image) {
  Call c("AcquireNextImage2KHR", p->swapchain, p->semaphore, p->fence);
  auto v = c.invoke(lookup(devices, h).AcquireNextImage2KHR, h, p, image);
  if (v == VK_SUCCESS || v == VK_SUBOPTIMAL_KHR)
    c.add(*image);
  return v;
}
VkResult QueuePresentKHR(VkQueue h, const VkPresentInfoKHR *p) {
  Call c("QueuePresentKHR", h);
  c.list(p->waitSemaphoreCount, p->pWaitSemaphores);
  c.add(p->swapchainCount);
  for (unsigned i = 0; i < p->swapchainCount; i++)
    c.add(p->pSwapchains[i], p->pImageIndices[i]);
  FORWARD(QueuePresentKHR, p);
}
void batch(Call &c, const VkSubmitInfo &p) {
  c.list(p.commandBufferCount, p.pCommandBuffers);
  c.list(p.waitSemaphoreCount, p.pWaitSemaphores);
  c.list(p.signalSemaphoreCount, p.pSignalSemaphores);
}
void batch(Call &c, const VkSubmitInfo2 &p) {
  c.add(p.commandBufferInfoCount);
  for (unsigned i = 0; i < p.commandBufferInfoCount; i++)
    c.add(p.pCommandBufferInfos[i].commandBuffer);
  c.add(p.waitSemaphoreInfoCount);
  for (unsigned i = 0; i < p.waitSemaphoreInfoCount; i++)
    c.add(p.pWaitSemaphoreInfos[i].semaphore);
  c.add(p.signalSemaphoreInfoCount);
  for (unsigned i = 0; i < p.signalSemaphoreInfoCount; i++)
    c.add(p.pSignalSemaphoreInfos[i].semaphore);
}
#define SUBMIT(name, T)                                                        \
  VkResult name(VkQueue h, unsigned n, const T *p, VkFence f) {                \
    Call c(#name, h, f, n);                                                    \
    for (unsigned i = 0; i < n; i++)                                           \
      batch(c, p[i]);                                                          \
    FORWARD(name, n, p, f);                                                    \
  }
SUBMIT(QueueSubmit, VkSubmitInfo)
SUBMIT(QueueSubmit2, VkSubmitInfo2)
SUBMIT(QueueSubmit2KHR, VkSubmitInfo2)

PFN_vkVoidFunction intercept(const char *name, PFN_vkVoidFunction next) {
  if (!next)
    return nullptr;
#define MATCH(n)                                                               \
  if (!strcmp(name, "vk" #n))                                                  \
    return (PFN_vkVoidFunction)n;
  COMMANDS(MATCH)
#undef MATCH
  return next;
}
PFN_vkVoidFunction gdpa(VkDevice h, const char *name) {
  if (!strcmp(name, "vkGetDeviceProcAddr"))
    return (PFN_vkVoidFunction)gdpa;
  return intercept(name, lookup(devices, h).get(h, name));
}
PFN_vkVoidFunction gipa(VkInstance h, const char *name) {
  if (!strcmp(name, "vkGetInstanceProcAddr"))
    return (PFN_vkVoidFunction)gipa;
  if (!strcmp(name, "vkCreateInstance"))
    return (PFN_vkVoidFunction)createInstance;
  if (!h)
    return nullptr;
  if (!strcmp(name, "vkGetDeviceProcAddr"))
    return (PFN_vkVoidFunction)gdpa;
  if (!strcmp(name, "vkCreateDevice"))
    return (PFN_vkVoidFunction)createDevice;
  if (!strcmp(name, "vkDestroyInstance"))
    return (PFN_vkVoidFunction)destroyInstance;
  return intercept(name, lookup(instances, h).get(h, name));
}
PFN_vkVoidFunction physical(VkInstance h, const char *name) {
  auto f = lookup(instances, h).physical;
  return f ? f(h, name) : nullptr;
}
} // namespace
extern "C" __attribute__((visibility("default"))) VkResult
vkNegotiateLoaderLayerInterfaceVersion(VkNegotiateLayerInterface *v) {
  if (!v || v->sType != LAYER_NEGOTIATE_INTERFACE_STRUCT ||
      v->loaderLayerInterfaceVersion < 2)
    return VK_ERROR_INITIALIZATION_FAILED;
  v->loaderLayerInterfaceVersion = 2;
  v->pfnGetInstanceProcAddr = gipa;
  v->pfnGetDeviceProcAddr = gdpa;
  v->pfnGetPhysicalDeviceProcAddr = physical;
  return VK_SUCCESS;
}
