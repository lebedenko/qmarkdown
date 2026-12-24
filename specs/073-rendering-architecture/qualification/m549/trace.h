#pragma once
#include <atomic>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <fcntl.h>
#include <unistd.h>

namespace Trace549 {
struct Slot {
  uint32_t published;
  char op[4];
  uint64_t fields[7];
};
static_assert(sizeof(Slot) == 64);

struct alignas(64) Lane {
  std::atomic<unsigned> tid{}, attempted{}, published{}, failed{};
  unsigned terminal{};
};

struct Recorder {
  static constexpr unsigned dispatch = 524288, worker = 65536,
                            stopped = 1u << 31;
  unsigned pid = getpid();
  Lane lanes[2];
  std::atomic<unsigned> gate{};
  alignas(4096) Slot slots[dispatch + worker];

  Recorder() {
    lanes[0].tid = gettid();
    // Force private writable pages before the first probe.
    for (size_t i = 0; i < sizeof slots; i += 4096)
      reinterpret_cast<volatile char *>(slots)[i] = 0;
  }

  void put(bool w, const char *op, const uint64_t *fields, unsigned n) {
    if (gate.fetch_add(1) & stopped) {
      gate.fetch_sub(1);
      return;
    }
    auto &l = lanes[w];
    unsigned tid = gettid(), empty = 0;
    auto index = ++l.attempted;
    if (w && unsigned(getpid()) == pid && tid != lanes[0].tid)
      l.tid.compare_exchange_strong(empty, tid);
    if (unsigned(getpid()) != pid || tid != l.tid || n > 7 ||
        index > (w ? worker : dispatch) || index != l.published + 1)
      l.failed = 1;
    else {
      auto &slot = slots[(w ? dispatch : 0) + index - 1];
      memcpy(slot.op, op, 4);
      memcpy(slot.fields, fields, n * 8);
      slot.published = index;
      l.published.store(index, std::memory_order_release);
    }
    gate.fetch_sub(1);
  }

  bool finish(const char *path) {
    if (unsigned(getpid()) != pid || unsigned(gettid()) != lanes[0].tid ||
        (gate.fetch_or(stopped) & stopped))
      return false;
    while (gate.load() != stopped) {
    }
    uint32_t header[16] = {549, 1, pid, sizeof(Slot)};
    for (unsigned w = 0; w < 2; ++w) {
      auto &l = lanes[w];
      auto *h = header + 4 + 6 * w;
      h[0] = l.tid;
      h[1] = l.attempted;
      h[2] = l.published;
      h[3] = l.failed;
      h[4] = w ? worker : dispatch;
      for (unsigned i = 0; i < h[2]; ++i) {
        if (slots[(w ? dispatch : 0) + i].published != i + 1)
          return false;
        ++l.terminal;
      }
      h[5] = l.terminal;
      if (h[3] || h[1] != h[2] || h[2] != h[5])
        return false;
    }
    int fd =
        open(path, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, 0600);
    if (fd < 0)
      return false;
    uint64_t hash = 14695981039346656037ULL;
    auto emit = [&](const void *p, size_t bytes) {
      for (size_t i = 0; i < bytes; ++i)
        hash = (hash ^ static_cast<const unsigned char *>(p)[i]) *
               1099511628211ULL;
      return write(fd, p, bytes) == ssize_t(bytes);
    };
    bool ok = emit(header, sizeof header) && emit(slots, header[6] * 64) &&
              emit(slots + dispatch, header[12] * 64) &&
              write(fd, &hash, 8) == 8;
    return close(fd) == 0 && ok;
  }
};
// One instance in Aquamarine, shared with the executable.
Recorder &recorder549();
} // namespace Trace549
#define PTR542(x) ((uintptr_t)(x))
#define PAIR542(a, b) (((uint64_t)(uint32_t)(a) << 32) | (uint32_t)(b))
#define RECORD542(w, op, ...)                                                  \
  do {                                                                         \
    const uint64_t values542[] = {__VA_ARGS__};                                \
    Trace549::recorder549().put(w, op, values542, sizeof(values542) / 8);      \
  } while (0)
#define T542(...) RECORD542(false, __VA_ARGS__)
#define W542(...) RECORD542(true, __VA_ARGS__)
