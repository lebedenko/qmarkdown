// Included after the pinned M5.19 Call definition inside its anonymous
// namespace.
struct Release {
  U seq, selected, deadline, released, overshoot, entry;
  int error;
};
Release releases[capacity];
std::atomic<unsigned> presentations{};

bool selected(U seed, U ordinal) {
  // SplitMix64, with a disjoint capacity-sized counter range per process.
  U z = (seed * capacity + ordinal + 1) * 0x9e3779b97f4a7c15ULL;
  z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
  z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
  return ordinal >= 256 && ((z ^ (z >> 31)) >> 63);
}

template <class Sleep, class Clock>
void release(Release &r, U end, bool delay, Sleep sleep, Clock clock) {
  r.deadline = end + (delay ? 180000 : 0);
  if (delay) {
    timespec t{long(r.deadline / 1000000000), long(r.deadline % 1000000000)};
    do {
      r.error = sleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &t, nullptr);
    } while (r.error == EINTR);
  }
  r.released = clock();
  r.overshoot = delay ? r.released - r.deadline : 0;
}

VkResult schedule(Call &c, U entry, VkQueue h, const VkPresentInfoKHR *p) {
  static const U seed = strtoull(getenv("M523_SEED"), nullptr, 10);
  static const bool active = !strcmp(getenv("M523_ARM"), "B");
  unsigned i = presentations.fetch_add(1, std::memory_order_relaxed);
  bool label = selected(seed, i);
  auto result = c.invoke(lookup(devices, h).QueuePresentKHR, h, p);
  if (c.r && i < capacity) {
    auto &r = releases[i];
    r.seq = c.r - records;
    r.entry = entry;
    r.selected = label;
    release(r, c.r->end,
            active && label &&
                (result == VK_SUCCESS || result == VK_SUBOPTIMAL_KHR),
            clock_nanosleep, now);
  }
  return result;
}

__attribute__((destructor)) void flushSchedule() {
  auto path = getenv("M523_TRACE");
  if (!path || !presentations)
    return;
  auto f = fopen(path, "wx");
  if (!f)
    return;
  fprintf(f, "[%u", presentations.load());
  for (unsigned i = 0; i < presentations && i < capacity; i++) {
    auto &r = releases[i];
    fprintf(f, ",\n[%u,%lu,%lu,%lu,%lu,%lu,%lu,%d]", i, r.seq, r.selected,
            r.deadline, r.released, r.overshoot, r.entry, r.error);
  }
  fprintf(f, "]\n");
  fclose(f);
}
