#pragma once
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

// Pinned little-endian x86-64. One header slot per lane is part of its budget.
struct Slot542 {
  uint32_t published;
  char op[4];
  uint64_t fields[7];
};
struct Lane542 {
  uint32_t pid, role, count, overflow, tid, sealed;
  char nonce[32], scenario[8];
};
enum { Withdraw542 = 32, Normal542 = 160, Dispatch542 = 2560, Worker542 = 320 };

#ifndef COLLECT542
#ifdef __cplusplus
#define LOCAL542 inline __attribute__((visibility("hidden")))
#else
#define LOCAL542 static
#endif
LOCAL542 struct Lane542 *lane542;
LOCAL542 void open542(void) {
  const char *dir = getenv("TRACE542");
  if (!dir || lane542)
    return;
  const char *role = getenv("ROLE542");
  const char *nonce = getenv("nonce");
  const char *scenario = getenv("case");
  if (!role || !nonce || !scenario || strlen(nonce) != 32 ||
      strlen(scenario) > 8)
    return;
  unsigned size = !strcmp(role, "withdraw") ? Withdraw542
                  : !strcmp(role, "client") ? Normal542
                                            : Dispatch542;
  char path[512];
  snprintf(path, sizeof(path), "%s/%u.%d", dir, size, getpid());
  int fd = open(path, O_RDWR | O_CREAT | O_NOFOLLOW | O_CLOEXEC, 0600);
  if (fd < 0)
    return;
  size_t bytes = (size + (size == Dispatch542 ? Worker542 : 0)) * 64;
  if (ftruncate(fd, bytes)) {
    close(fd);
    return;
  }
  void *mem = mmap(NULL, bytes, PROT_READ | PROT_WRITE,
                   MAP_SHARED | MAP_POPULATE, fd, 0);
  close(fd);
  if (mem == MAP_FAILED)
    return;
  lane542 = (struct Lane542 *)mem;
  // Both DSOs join the dispatch lane before main. No mapping on the hot path.
  for (unsigned offset = 0; offset < bytes / 64; offset += size) {
    struct Lane542 *h = lane542 + offset;
    if (h->pid)
      continue;
    h->pid = getpid();
    h->role = offset ? (unsigned)Worker542 : size;
    memcpy(h->nonce, nonce, 32);
    memcpy(h->scenario, scenario, strlen(scenario));
  }
}
__attribute__((constructor)) static void init542(void) { open542(); }
LOCAL542 void put542(int worker, const char *op, const uint64_t *args,
                     unsigned n) {
  if (!lane542 || lane542->pid != (unsigned)getpid())
    return;
  struct Lane542 *h = lane542 + (worker ? Dispatch542 : 0);
  unsigned tid = gettid(), empty = 0;
  __atomic_compare_exchange_n(&h->tid, &empty, tid, 0, __ATOMIC_RELAXED,
                              __ATOMIC_RELAXED);
  if (__atomic_load_n(&h->tid, __ATOMIC_RELAXED) != tid ||
      h->count >= h->role - 1 || n > 7) {
    __atomic_store_n(&h->overflow, 1, __ATOMIC_RELEASE);
    return;
  }
  unsigned index = ++h->count;
  struct Slot542 *slot = ((struct Slot542 *)h) + index;
  memcpy(slot->op, op, 4);
  memcpy(slot->fields, args, n * 8);
  __atomic_store_n(&slot->published, index, __ATOMIC_RELEASE);
}
#define PTR542(x) ((uintptr_t)(x))
#define PAIR542(a, b) (((uint64_t)(uint32_t)(a) << 32) | (uint32_t)(b))
#define RECORD542(w, op, ...)                                                  \
  do {                                                                         \
    const uint64_t values542[] = {__VA_ARGS__};                                \
    put542(w, op, values542, sizeof(values542) / 8);                           \
  } while (0)
#define T542(...) RECORD542(0, __VA_ARGS__)
#define W542(...) RECORD542(1, __VA_ARGS__)
#endif
