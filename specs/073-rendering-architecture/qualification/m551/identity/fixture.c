// Only map pages of the fixture file. Never execute their contents.
#include <fcntl.h>
#include <pthread.h>
#include <signal.h>
#include <sys/mman.h>
#include <unistd.h>

static int file;
static long page;

static void require(int ok) {
    if (!ok)
        _exit(1);
}

static void checkpoint(void) {
    require(raise(SIGSTOP) == 0);
}

static void *sample(void *unused) {
    (void)unused;
    const int rx = PROT_READ | PROT_EXEC;
    void *direct = mmap(NULL, page, rx, MAP_PRIVATE, file, 0);
    void *changed = mmap(NULL, page, PROT_READ, MAP_PRIVATE, file, page);
    require(direct != MAP_FAILED && changed != MAP_FAILED);
    checkpoint();
    require(mprotect(changed, page, rx) == 0);
    checkpoint();
    require(mprotect(changed, page, PROT_READ) == 0);
    checkpoint();
    require(munmap(direct, page) == 0);
    checkpoint();
    require(munmap(changed, page) == 0);
    // A complete temporary mapping between two checkpoints.
    void *brief = mmap(NULL, page, rx, MAP_PRIVATE, file, 3 * page);
    require(brief != MAP_FAILED && munmap(brief, page) == 0);
    return NULL;
}

int main(void) {
    file = open("/usr/bin/true", O_RDONLY | O_CLOEXEC);
    page = sysconf(_SC_PAGESIZE);
    require(file >= 0 && page > 0);
    checkpoint();
    pthread_t worker;
    require(pthread_create(&worker, NULL, sample, NULL) == 0);
    require(pthread_join(worker, NULL) == 0);
    checkpoint();
    return 0;
}
