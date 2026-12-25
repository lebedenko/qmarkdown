// One disposable child per arm. Serialize only after reaping.
#include "../syscalls/mapping.h"
#include <sched.h>

enum { updates = 1649, second = 1000000000 };
static long long target[updates];
static const unsigned rate[] = {0, 1, 10, 100, 100};

struct work {
    long long start, cpu_start, midpoint, cpu_end, end;
    int before, after;
};

static struct work *diagnostics;
static cpu_set_t allowed;
static int decomposition, clock_check;

static long long thread_time(void) {
    struct timespec ts;
    REQUIRE(clock_gettime(CLOCK_THREAD_CPUTIME_ID, &ts) == 0);
    return ts.tv_sec * second + ts.tv_nsec;
}

static long long resolution(clockid_t clock) {
    struct timespec ts;
    REQUIRE(clock_getres(clock, &ts) == 0);
    long long ns = ts.tv_sec * second + ts.tv_nsec;
    REQUIRE(ns > 0);
    return ns;
}

static void calibrate(void) {
    enum { count = 100000 };
    struct readings {
        unsigned used;
        long long ns[count];
    };
    alarm(20);
    struct readings *r = mmap(NULL, sizeof(*r), PROT_READ | PROT_WRITE,
                              MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    REQUIRE(r != MAP_FAILED);
    memset(r, 0, sizeof(*r));
    long long cpu = resolution(CLOCK_THREAD_CPUTIME_ID);
    long long wall = resolution(CLOCK_MONOTONIC);
    pid_t owner = getpid(), child = fork();
    REQUIRE(child >= 0);
    if (!child) {
        REQUIRE(prctl(PR_SET_PDEATHSIG, SIGKILL) == 0 && getppid() == owner);
        for (unsigned i = 0; i < count; ++i) {
            r->ns[i] = thread_time();
            r->used = i + 1;
            if (i && r->ns[i] < r->ns[i - 1])
                _exit(2);
        }
        _exit(0);
    }
    int status;
    REQUIRE(waitpid(child, &status, 0) == child);
    printf("%d %lld %lld\n", child, cpu, wall);
    for (unsigned i = 0; i < r->used; ++i)
        printf("%lld ", r->ns[i]);
    puts("");
    if (WIFEXITED(status) && WEXITSTATUS(status) == 2)
        puts("calibration-regression");
    REQUIRE(!ferror(stdout) && fflush(stdout) == 0);
    REQUIRE(WIFEXITED(status) && !WEXITSTATUS(status) && r->used == count);
    REQUIRE(munmap(r, sizeof(*r)) == 0);
}

struct record {
    long long origin, actual[updates], groups[700];
    unsigned cycles, checksum, failed_sample;
};

static void until(long long ns) {
    struct timespec ts = {ns / second, ns % second};
    int error;
    do {
        error = clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &ts, NULL);
    } while (error == EINTR);
    REQUIRE(!error);
}

static void replay(struct record *r, unsigned groups, unsigned size) {
    int i = 0;
    unsigned g = 0, value = 1;
    r->origin = now();
    for (int end = 2; end <= 7; end += 5) {
        long long limit = (long long)end * second;
        while (1) {
            long long tick = i < updates ? target[i] : limit;
            long long next = groups ? (long long)g * second / groups : limit;
            if (tick >= limit && next >= limit)
                break;
            if (next <= tick) {
                until(r->origin + next);
                r->groups[g++] = now() - r->origin;
                for (unsigned j = 0; j < size; ++j) {
                    mapping_cycle();
                    ++r->cycles;
                }
            } else {
                until(r->origin + tick);
                r->actual[i] = now() - r->origin;
                struct work *w = diagnostics ? &diagnostics[i] : NULL;
                if (w) {
                    w->before = sched_getcpu();
                    w->start = now() - r->origin;
                    w->cpu_start = thread_time();
                    // Keep the recurrence inside the sampled region.
                    __asm__ volatile("" : "+r"(value) : : "memory");
                }
                for (int j = 0; j < 100000; ++j)
                    value = value * 1664525u + 1013904223u;
                if (w && decomposition) {
                    __asm__ volatile("" : "+r"(value) : : "memory");
                    w->midpoint = thread_time();
                }
                for (int j = 0; j < 24; ++j)
                    REQUIRE(syscall(SYS_getpid) > 0);
                if (w) {
                    __asm__ volatile("" : "+r"(value) : : "memory");
                    w->cpu_end = thread_time();
                    w->end = now() - r->origin;
                    w->after = sched_getcpu();
                    REQUIRE(CPU_ISSET(w->before, &allowed) && CPU_ISSET(w->after, &allowed));
                    if (decomposition && !(w->cpu_start < w->midpoint && w->midpoint < w->cpu_end)) {
                        r->failed_sample = i + 1;
                        _exit(1);
                    }
                    REQUIRE(w->cpu_end > w->cpu_start && w->end > w->start);
                }
                ++i;
            }
        }
        until(r->origin + limit);
        REQUIRE(raise(SIGSTOP) == 0);
    }
    REQUIRE(i == updates && g == 7 * groups);
    r->checksum = value;
}

struct sample {
    long long time;
    struct rusage child, parent;
    unsigned calls, failures, stops;
};

static void print_work(const struct work *w) {
    printf("%d %lld %lld ", w->before, w->start, w->cpu_start);
    if (decomposition)
        printf("%lld ", w->midpoint);
    printf("%lld %lld %d\n", w->cpu_end, w->end, w->after);
}

// Validate after serialization so a bad arm is retained and stops collection.
static long long child_ns(const struct sample *s) {
    return 1000 * (micros(s->child.ru_utime) + micros(s->child.ru_stime));
}

static void validate_work(const struct record *r, const struct sample *samples) {
    long long last_cpu = 0, last_end = 0, work[2] = {0};
    for (int i = 0; i < updates; ++i) {
        const struct work *w = &diagnostics[i];
        int phase = target[i] >= 2LL * second;
        REQUIRE(last_end <= r->actual[i] && r->actual[i] <= w->start);
        REQUIRE(w->end <= samples[phase + 2].time - r->origin);
        REQUIRE(last_cpu <= w->cpu_start && child_ns(&samples[phase + 1]) <= w->cpu_start);
        REQUIRE(w->cpu_end <= child_ns(&samples[phase + 2]) + 2000);
        REQUIRE(w->cpu_end - w->cpu_start <= w->end - w->start);
        work[phase] += w->cpu_end - w->cpu_start;
        last_cpu = w->cpu_end;
        last_end = w->end;
    }
    for (int i = 0; i < 2; ++i)
        REQUIRE(work[i] <= child_ns(&samples[i + 2]) - child_ns(&samples[i + 1]) + 2000);
    REQUIRE(work[0] + work[1] <= child_ns(&samples[4]) + 2000);
}

static void arm(int round, int scenario, int traced, struct record *r) {
    alarm(20);
    memset(r, 0, sizeof(*r));
    unsigned size = scenario == 4 ? 10 : 1;
    unsigned groups = rate[scenario] / size;
    struct observer o = {.expected = 42 * rate[scenario]};
    struct sample samples[5] = {0};
    REQUIRE(getrusage(RUSAGE_SELF, &samples[0].parent) == 0);
    samples[0].time = now();
    pid_t owner = getpid();
    pid_t child = fork();
    REQUIRE(child >= 0);
    if (!child) {
        REQUIRE(prctl(PR_SET_PDEATHSIG, SIGKILL) == 0 && getppid() == owner);
        if (traced) {
            REQUIRE(ptrace(PTRACE_TRACEME, 0, NULL, NULL) == 0);
            select_mappings();
        }
        REQUIRE(raise(SIGSTOP) == 0);
        if (round < 0) {
            mapping_cycle();
            REQUIRE(raise(SIGSTOP) == 0);
            _exit(1);
        }
        replay(r, groups, size);
        _exit(0);
    }
    for (int phase = 1; phase <= 4; ++phase) {
        struct sample *s = &samples[phase];
        int status;
        for (;;) {
            REQUIRE(wait4(child, &status, WUNTRACED, &s->child) == child);
            if (WIFEXITED(status) || (WIFSTOPPED(status) && WSTOPSIG(status) == SIGSTOP))
                break;
            REQUIRE(traced && WIFSTOPPED(status));
            int entry = !o.pending.op;
            if (entry)
                REQUIRE(WSTOPSIG(status) == SIGTRAP && status >> 16 == PTRACE_EVENT_SECCOMP);
            else
                REQUIRE(WSTOPSIG(status) == (SIGTRAP | 0x80));
            observe(child, &o, entry);
            REQUIRE(ptrace(entry ? PTRACE_SYSCALL : PTRACE_CONT, child, NULL, NULL) == 0);
        }
        if (WIFEXITED(status) && r->failed_sample) {
            // Preserve the failed clock triplet and its prefix only after reap.
            if (clock_check) {
                REQUIRE(WEXITSTATUS(status) == 1 && (phase == 2 || phase == 3));
                printf("invalid-midpoint %d %u %d %lld\n", child, r->failed_sample,
                       phase, r->origin);
                for (int i = 1; i <= phase; ++i)
                    printf("%lld %lld\n", i == phase ? now() : samples[i].time,
                           child_ns(&samples[i]));
                for (unsigned i = 0; i < r->failed_sample; ++i) {
                    printf("%lld ", r->actual[i]);
                    print_work(&diagnostics[i]);
                }
                puts("failed");
                REQUIRE(!ferror(stdout) && fflush(stdout) == 0);
                _exit(1);
            }
            printf("invalid-midpoint %d %u\n", child, r->failed_sample);
            for (unsigned i = 0; i < r->failed_sample; ++i)
                print_work(&diagnostics[i]);
            REQUIRE(fflush(stdout) == 0);
            fprintf(stderr, "invalid midpoint at update %u\n", r->failed_sample);
            _exit(1);
        }
        REQUIRE(!o.pending.op && !o.address && !o.unrelated);
        if (phase == 1 && traced)
            REQUIRE(ptrace(PTRACE_SETOPTIONS, child, NULL, PTRACE_O_EXITKILL |
                           PTRACE_O_TRACESYSGOOD | PTRACE_O_TRACESECCOMP) == 0);
        // A test owner exits after one mapping cycle with its child still stopped.
        if (round < 0 && phase == 2) {
            REQUIRE(o.completed == 6u * traced && o.failures == (unsigned)traced);
            REQUIRE(o.stops == 12u * traced);
            REQUIRE(WIFSTOPPED(status));
            _exit(0);
        }
        s->time = now();
        REQUIRE(getrusage(RUSAGE_SELF, &s->parent) == 0);
        s->calls = o.completed;
        s->failures = o.failures;
        s->stops = o.stops;
        if (phase == 4)
            REQUIRE(WIFEXITED(status) && !WEXITSTATUS(status));
        else {
            REQUIRE(WIFSTOPPED(status));
            if (traced)
                REQUIRE(ptrace(PTRACE_CONT, child, NULL, NULL) == 0);
            else
                REQUIRE(kill(child, SIGCONT) == 0);
        }
    }
    REQUIRE(r->cycles * 6 == o.expected && o.completed == traced * o.expected);
    if (clock_check)
        puts("paced");
    printf("%d %d %d %d %lld %u %u\n", round, scenario, traced, child,
           r->origin, r->cycles, r->checksum);
    for (int i = 0; i < 5; ++i) {
        struct sample *s = &samples[i];
        printf("%lld %lld %lld %lld %lld %u %u %u\n", s->time,
               micros(s->child.ru_utime), micros(s->child.ru_stime),
               micros(s->parent.ru_utime), micros(s->parent.ru_stime),
               s->calls, s->failures, s->stops);
    }
    for (int i = 0; i < updates; ++i)
        printf("%lld ", r->actual[i]);
    puts("");
    for (unsigned i = 0; i < groups * 7; ++i)
        printf("%lld ", r->groups[i]);
    puts("");
    if (diagnostics) {
        for (int i = 0; i < 5; ++i)
            printf("%ld %ld\n", samples[i].child.ru_nvcsw, samples[i].child.ru_nivcsw);
        for (int i = 0; i < updates; ++i)
            print_work(&diagnostics[i]);
    }
    REQUIRE(!ferror(stdout) && fflush(stdout) == 0);
    if (decomposition) {
        REQUIRE(r->checksum == 78960033 && !traced && !groups);
        if (diagnostics)
            validate_work(r, samples);
    }
}

static void test_interrupt(struct record *r) {
    REQUIRE(prctl(PR_SET_CHILD_SUBREAPER, 1) == 0);
    alarm(5);
    for (int traced = 0; traced <= 1; ++traced) {
        pid_t owner = fork();
        REQUIRE(owner >= 0);
        if (!owner) {
            arm(-1, 1, traced, r);
            _exit(1);
        }
        int status;
        REQUIRE(waitpid(owner, &status, 0) == owner);
        REQUIRE(WIFEXITED(status) && WEXITSTATUS(status) == 0);
        REQUIRE(waitpid(-1, &status, 0) > 0);
        REQUIRE(WIFSIGNALED(status) && WTERMSIG(status) == SIGKILL);
        REQUIRE(waitpid(-1, &status, WNOHANG) == -1 && errno == ECHILD);
    }
}

int main(int argc, char **argv) {
    REQUIRE(getuid() && getuid() == geteuid());
    file = open("/usr/bin/true", O_RDONLY | O_CLOEXEC);
    REQUIRE(file >= 0 && sysconf(_SC_PAGESIZE) == 4096);
    page = 4096;
    struct record *r = mmap(NULL, sizeof(*r), PROT_READ | PROT_WRITE,
                            MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    REQUIRE(r != MAP_FAILED);
    if (argc == 2 && !strcmp(argv[1], "interrupt")) {
        test_interrupt(r);
        return 0;
    }
    int matched = argc == 2 && !strcmp(argv[1], "matched");
    clock_check = argc == 2 && !strcmp(argv[1], "clock-check");
    decomposition = clock_check || (argc == 2 && !strcmp(argv[1], "decomposition"));
    int stability = decomposition || (argc == 2 && !strcmp(argv[1], "stability"));
    REQUIRE(argc == 1 || matched || stability);
    for (int i = 0; i < updates; ++i) {
        REQUIRE(scanf("%lld", &target[i]) == 1);
        printf("%lld ", target[i]);
    }
    puts("");
    REQUIRE(fflush(stdout) == 0);
    struct work *storage = NULL;
    if (stability) {
        REQUIRE(sched_getaffinity(0, sizeof(allowed), &allowed) == 0);
        for (int cpu = 0; cpu < CPU_SETSIZE; ++cpu)
            if (CPU_ISSET(cpu, &allowed))
                printf("%d ", cpu);
        puts("");
        size_t bytes = updates * sizeof(*storage);
        storage = mmap(NULL, bytes, PROT_READ | PROT_WRITE,
                       MAP_SHARED | MAP_ANONYMOUS, -1, 0);
        REQUIRE(storage != MAP_FAILED);
        memset(storage, 0, bytes);
    }
    if (clock_check) {
        calibrate();
        REQUIRE(fflush(stdout) == 0);
        diagnostics = storage;
        arm(0, 0, 0, r);
        puts("complete");
        REQUIRE(!ferror(stdout) && fflush(stdout) == 0);
        return 0;
    }
    if (matched || stability) {
        // Rows give the first comparison (0 A/A, 1 A/S or D/D) and first role
        // (0 reference, 1 candidate). Block zero rehearses arrangement 4.
        static const int orders[4][2] = {{0, 0}, {1, 1}, {0, 1}, {1, 0}};
        for (int block = 0; block <= 24; ++block) {
            const int *order = orders[(block + 3) % 4];
            for (int pair = 0; pair < 2; ++pair) {
                for (int position = 0; position < 2; ++position) {
                    int comparison = order[0] ^ pair;
                    int candidate = order[1] ^ position;
                    printf("%d %d %d\n", block, comparison, candidate);
                    REQUIRE(fflush(stdout) == 0);
                    diagnostics = comparison ? storage : NULL;
                    arm(block, 0, matched && comparison && candidate, r);
                }
            }
        }
        return 0;
    }
    for (int round = 0; round <= 10; ++round)
        for (int j = 0; j < 5; ++j)
            for (int k = 0; k < 2; ++k)
                arm(round, (round + j) % 5, (round + k) % 2, r);
    return 0;
}
