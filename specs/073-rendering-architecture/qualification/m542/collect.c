#define _GNU_SOURCE
#define COLLECT542
#include "trace.h"
_Static_assert(sizeof(struct Lane542) == 64 && sizeof(struct Slot542) == 64,
               "layout");
// Run only after wait(). Acquire each release-published slot before export.
int main(int argc, char **argv) {
  if (argc != 4)
    return 1;
  unsigned role = atoi(argv[2]), pid = atoi(argv[3]);
  if (role != Withdraw542 && role != Normal542 && role != Dispatch542)
    return 1;
  int fd = open(argv[1], O_RDONLY | O_NOFOLLOW);
  struct stat st;
  size_t bytes = (role + (role == Dispatch542 ? Worker542 : 0)) * 64;
  if (fd < 0 || fstat(fd, &st) || st.st_size != (off_t)bytes ||
      !S_ISREG(st.st_mode))
    return 1;
  void *data = mmap(NULL, bytes, PROT_READ | PROT_WRITE, MAP_PRIVATE, fd, 0);
  if (data == MAP_FAILED)
    return 1;
  for (unsigned off = 0; off < bytes / 64; off += role) {
    struct Lane542 *h = (struct Lane542 *)data + off;
    if (h->pid != pid || h->role != (off ? Worker542 : role) ||
        h->count >= h->role ||
        __atomic_load_n(&h->overflow, __ATOMIC_ACQUIRE) || h->sealed)
      return 1;
    for (unsigned i = 1; i <= h->count; i++)
      if (__atomic_load_n(&((struct Slot542 *)h)[i].published,
                          __ATOMIC_ACQUIRE) != i)
        return 1;
    h->sealed = 542;
  }
  return fwrite(data, bytes, 1, stdout) != 1;
}
