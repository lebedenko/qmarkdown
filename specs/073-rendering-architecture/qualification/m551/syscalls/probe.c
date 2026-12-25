#include "mapping.h"

enum { cycles = 256, pairs = 10 };

static void workload(int unrelated) {
    for (int i = 0; i < cycles; ++i) {
        for (int j = 0; j < unrelated; ++j)
            REQUIRE(syscall(SYS_getpid) > 0);
        mapping_cycle();
    }
}

static void run(enum mode traced, int unrelated, int comparison) {
    struct rusage before, after, usage;
    REQUIRE(getrusage(RUSAGE_SELF, &before) == 0);
    long long start = now();
    pid_t child = fork();
    REQUIRE(child >= 0);
    if (child == 0) {
        if (traced)
            REQUIRE(ptrace(PTRACE_TRACEME, 0, NULL, NULL) == 0);
        if (traced == SELECTIVE)
            select_mappings();
        REQUIRE(raise(SIGSTOP) == 0);
        workload(unrelated);
        _exit(0);
    }
    int status;
    REQUIRE(waitpid(child, &status, WUNTRACED) == child);
    REQUIRE(WIFSTOPPED(status) && WSTOPSIG(status) == SIGSTOP);
    struct observer o = {.expected = cycles * 6};
    if (traced) {
        unsigned options = PTRACE_O_EXITKILL | PTRACE_O_TRACESYSGOOD;
        if (traced == SELECTIVE)
            options |= PTRACE_O_TRACESECCOMP;
        REQUIRE(ptrace(PTRACE_SETOPTIONS, child, NULL, options) == 0);
        REQUIRE(ptrace(traced == SELECTIVE ? PTRACE_CONT : PTRACE_SYSCALL, child, NULL, NULL) == 0);
    } else {
        REQUIRE(kill(child, SIGCONT) == 0);
    }
    for (;;) {
        REQUIRE(wait4(child, &status, WUNTRACED, &usage) == child);
        if (WIFEXITED(status))
            break;
        REQUIRE(traced && WIFSTOPPED(status));
        int selected_entry = traced == SELECTIVE && !o.pending.op;
        if (selected_entry)
            REQUIRE(WSTOPSIG(status) == SIGTRAP && status >> 16 == PTRACE_EVENT_SECCOMP);
        else
            REQUIRE(WSTOPSIG(status) == (SIGTRAP | 0x80));
        observe(child, &o, selected_entry);
        // Only the selected call's exit needs a single syscall stop.
        int resume = traced == SELECTIVE && !o.pending.op ? PTRACE_CONT : PTRACE_SYSCALL;
        REQUIRE(ptrace(resume, child, NULL, NULL) == 0);
    }
    REQUIRE(WEXITSTATUS(status) == 0);
    if (traced) {
        REQUIRE(o.completed == 6 * cycles && !o.address);
        if (traced == FULL) {
            REQUIRE(o.pending.op == PTRACE_SYSCALL_INFO_ENTRY && o.pending.entry.nr == SYS_exit_group);
            REQUIRE(o.unrelated == (unsigned)unrelated * cycles);
        } else {
            REQUIRE(!o.pending.op && !o.unrelated);
        }
        REQUIRE(o.stops == 2 * (o.completed + o.unrelated) + (traced == FULL));
    }
    long long elapsed = now() - start;
    REQUIRE(getrusage(RUSAGE_SELF, &after) == 0);
    if (comparison)
        printf("%d %u %u ", unrelated, o.unrelated, o.stops);
    printf("%d %u %lld %lld %lld %lld %lld\n", traced, o.completed, elapsed,
           micros(usage.ru_utime), micros(usage.ru_stime),
           micros(after.ru_utime) - micros(before.ru_utime),
           micros(after.ru_stime) - micros(before.ru_stime));
}

int main(int argc, char **argv) {
    REQUIRE(getuid() != 0 && getuid() == geteuid());
    alarm(30);
    file = open("/usr/bin/true", O_RDONLY | O_CLOEXEC);
    REQUIRE(file >= 0 && sysconf(_SC_PAGESIZE) == 4096);
    page = 4096;
    if (argc == 2 && !strcmp(argv[1], "compare")) {
        // Each mode occupies each position equally, in both workloads.
        const enum mode order[6][3] = {{0,1,2},{1,2,0},{2,0,1},{2,1,0},{0,2,1},{1,0,2}};
        for (int i = 0; i < 12; ++i)
            for (int j = 0; j < 2; ++j)
                for (int k = 0; k < 3; ++k)
                    run(order[i % 6][k], (i + j) % 2 * 24, 1);
        return 0;
    }
    REQUIRE(argc == 1);
    for (int i = 0; i < pairs; ++i) {
        run(i % 2, 0, 0);
        run(1 - i % 2, 0, 0);
    }
    return 0;
}
