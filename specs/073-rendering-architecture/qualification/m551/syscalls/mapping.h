#pragma once
// Linux x86-64. The only tracee is our own disposable, single-threaded child.
// No mapped bytes are executed. MAP_FIXED replaces only the child's own page.
#include <errno.h>
#include <fcntl.h>
#include <linux/audit.h>
#include <linux/filter.h>
#include <linux/seccomp.h>
#include <signal.h>
#include <string.h>
#include <sys/prctl.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/ptrace.h>
#include <sys/resource.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

static size_t page;
static int file;

#define REQUIRE(test) do { if (!(test)) { \
    fprintf(stderr, "fixture check failed at %d: %s (errno %d)\n", __LINE__, #test, errno); \
    _exit(1); \
} } while (0)

enum mode { BASELINE, FULL, SELECTIVE };

// Installed in the disposable child only. Include non-executable mappings
// and permission removals so address replacement cannot go unnoticed.
static void select_mappings(void) {
    struct sock_filter code[] = {
        BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, nr)),
        BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, SYS_mmap, 0, 1),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_TRACE),
        BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, SYS_mprotect, 0, 1),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_TRACE),
        BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, SYS_munmap, 0, 1),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_TRACE),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ALLOW),
    };
    struct sock_fprog program = {.len = sizeof(code) / sizeof(code[0]), .filter = code};
    REQUIRE(prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) == 0);
    REQUIRE(prctl(PR_SET_SECCOMP, SECCOMP_MODE_FILTER, &program) == 0);
}

static void mapping_cycle(void) {
    const int rx = PROT_READ | PROT_EXEC;
    char *p = mmap(NULL, page, PROT_READ, MAP_PRIVATE, file, 0);
    REQUIRE(p != MAP_FAILED);
    REQUIRE(mprotect(p, page, rx) == 0);
    REQUIRE(mprotect(p + 1, page - 1, PROT_READ) == -1 && errno == EINVAL);
    REQUIRE(mprotect(p, page, PROT_READ) == 0);
    REQUIRE(mmap(p, page, rx, MAP_FIXED | MAP_PRIVATE, file, page) == p);
    REQUIRE(munmap(p, page) == 0);
}

struct observer {
    struct __ptrace_syscall_info pending;
    uint64_t address;
    unsigned completed, unrelated, stops, failures, expected;
};

static void validate(struct observer *o, int64_t result, int failed) {
    const uint64_t *a = o->pending.entry.args;
    const uint64_t nr = o->pending.entry.nr;
    const unsigned step = o->completed % 6;
    REQUIRE(o->completed < o->expected && failed == (step == 2));
    REQUIRE(a[1] == (step == 2 ? page - 1 : page));
    if (step == 0) {
        REQUIRE(nr == SYS_mmap && a[0] == 0 && a[2] == PROT_READ);
        REQUIRE(a[3] == MAP_PRIVATE && a[4] == (unsigned)file && a[5] == 0);
        REQUIRE(result > 0 && (uint64_t)result % page == 0);
        o->address = result;
    } else {
        REQUIRE(a[0] == o->address + (step == 2));
        if (step == 4) {
            REQUIRE(nr == SYS_mmap && a[2] == (PROT_READ | PROT_EXEC));
            REQUIRE(a[3] == (MAP_FIXED | MAP_PRIVATE) && a[4] == (unsigned)file);
            REQUIRE(a[5] == page && (uint64_t)result == o->address);
        } else if (step == 5) {
            REQUIRE(nr == SYS_munmap && result == 0);
            o->address = 0;
        } else {
            REQUIRE(nr == SYS_mprotect);
            REQUIRE(a[2] == (unsigned)(step == 1 ? PROT_READ | PROT_EXEC : PROT_READ));
            REQUIRE(result == (step == 2 ? -EINVAL : 0));
        }
    }
    o->failures += failed;
    ++o->completed;
}

static void observe(pid_t child, struct observer *o, int selected_entry) {
    ++o->stops;
    struct __ptrace_syscall_info info = {0};
    long bytes = ptrace(PTRACE_GET_SYSCALL_INFO, child, sizeof(info), &info);
    REQUIRE(bytes > 0 && info.arch == AUDIT_ARCH_X86_64);
    if (selected_entry) {
        REQUIRE(info.op == PTRACE_SYSCALL_INFO_SECCOMP && !o->pending.op);
        REQUIRE((size_t)bytes >= offsetof(struct __ptrace_syscall_info, seccomp.ret_data));
        REQUIRE(info.seccomp.nr == SYS_mmap || info.seccomp.nr == SYS_mprotect ||
                info.seccomp.nr == SYS_munmap);
        o->pending.op = PTRACE_SYSCALL_INFO_ENTRY;
        o->pending.entry.nr = info.seccomp.nr;
        memcpy(o->pending.entry.args, info.seccomp.args, sizeof(info.seccomp.args));
    } else if (info.op == PTRACE_SYSCALL_INFO_ENTRY) {
        REQUIRE((size_t)bytes >= offsetof(struct __ptrace_syscall_info, entry) + sizeof(info.entry));
        REQUIRE(!o->pending.op);
        o->pending = info;
    } else {
        REQUIRE(info.op == PTRACE_SYSCALL_INFO_EXIT);
        REQUIRE((size_t)bytes > offsetof(struct __ptrace_syscall_info, exit.is_error));
        REQUIRE(o->pending.op == PTRACE_SYSCALL_INFO_ENTRY);
        if (o->pending.entry.nr == SYS_getpid) {
            REQUIRE(!info.exit.is_error && info.exit.rval == child);
            ++o->unrelated;
        } else {
            validate(o, info.exit.rval, info.exit.is_error);
        }
        o->pending.op = 0;
    }
}

static long long now(void) {
    struct timespec ts;
    REQUIRE(clock_gettime(CLOCK_MONOTONIC, &ts) == 0);
    return ts.tv_sec * 1000000000LL + ts.tv_nsec;
}

static long long micros(struct timeval t) {
    return t.tv_sec * 1000000LL + t.tv_usec;
}
