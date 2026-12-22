#include "scheduled.cpp"
#include <cassert>

static VkPresentInfoKHR info{};
static void *key = &devices;
static VkQueue queue = (VkQueue)&key;
static VkResult result;
static unsigned calls;
static VkResult present(VkQueue h, const VkPresentInfoKHR *p) {
  assert(h == queue && p == &info);
  calls++;
  return result;
}
int main() {
  setenv("M523_SEED", "1", 1);
  setenv("M523_ARM", "B", 1);
  devices[0].key = key;
  devices[0].QueuePresentKHR = present;
  Release r{};
  unsigned attempts = 0;
  auto sleep = [&](int id, int flags, const timespec *t, timespec *) {
    assert(id == CLOCK_MONOTONIC && flags == TIMER_ABSTIME && t->tv_sec == 1 &&
           t->tv_nsec == 80000);
    return ++attempts == 1 ? EINTR : 0;
  };
  release(r, 999900000, true, sleep, [] { return 1000080033ULL; });
  assert(attempts == 2 && !r.error && r.overshoot == 33);
  release(r, 42, false, sleep, [] { return 42; });
  assert(attempts == 2 && r.deadline == 42 && !r.overshoot);
  for (unsigned i = 0; i < 300; i++) {
    result = i % 2 ? VK_ERROR_DEVICE_LOST : VK_SUCCESS;
    assert(QueuePresentKHR(queue, &info) == result);
    auto &a = releases[i];
    assert(a.seq == i && !a.error && a.released >= a.deadline);
    assert(a.deadline - records[i].end ==
           (selected(1, i) && !result ? 180000 : 0));
    putchar('0' + a.selected);
  }
  used = capacity;
  assert(QueuePresentKHR(queue, &info) == result && overflow && calls == 301);
}
