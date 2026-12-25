"""Linux x86-64 owner permission and short-lived child coverage experiment."""

import ctypes
import errno
import mmap
import os
import resource
import signal
import struct
import time
from contextlib import ExitStack
from pathlib import Path

from m527 import check

from . import pin

LIBC = ctypes.CDLL(None, use_errno=True)
SHELL = str(Path("/bin/sh").resolve())
HELPER = str(Path("/bin/true").resolve())


def ring(pid, cpu):
    # perf_event_attr v0, PERF_TYPE_SOFTWARE / PERF_COUNT_SW_DUMMY.
    # disabled, inherit, exclude_kernel/hv, mmap, comm, enable_on_exec,
    # task, mmap2 and comm_exec. Never observe a CPU or unrelated process.
    check(os.uname().machine == "x86_64" and pid > 0, "monitor ABI")
    flags = sum(1 << n for n in (0, 1, 5, 6, 8, 9, 12, 13, 18, 23, 24))
    attr = ctypes.create_string_buffer(
        struct.pack("II6Q", 1, 64, 9, 0, 4, 0, flags, 0), 64
    )
    fd = LIBC.syscall(298, ctypes.byref(attr), pid, cpu, -1, 8)
    if fd < 0:
        raise OSError(ctypes.get_errno(), "perf_event_open")
    try:
        return mmap.mmap(fd, 17 * mmap.PAGESIZE)
    finally:
        os.close(fd)


def records(buf):
    # Read once after reaping. No producer can wrap an acknowledged tail.
    head, tail, base, size = struct.unpack_from("4Q", buf, 1024)
    check(tail == 0 and 0 <= head <= size and base + size == len(buf), "ring coverage")
    while tail < head:
        kind, misc, n = struct.unpack_from("IHH", buf, base + tail)
        check(
            8 < n <= head - tail and n % 8 == 0 and kind in (3, 4, 7, 10),
            "lost or unknown event",
        )
        yield (
            struct.unpack_from("Q", buf, base + tail + n - 8)[0],
            kind,
            misc,
            buf[base + tail + 8 : base + tail + n - 8],
        )
        tail += n


def snapshot(pid, pins):
    root = Path("/proc") / str(pid)
    check(
        str((root / "exe").readlink()) == SHELL and root.stat().st_uid == os.getuid(),
        "child ownership",
    )
    result = set()
    denied = False
    for line in (root / "maps").read_text().splitlines():
        region, prot, offset, dev, ino, *paths = line.split()
        if "x" not in prot or paths == ["[vsyscall]"]:
            continue
        check(prot == "r-xp" and len(paths) == 1, "unsafe mapping")
        path = paths[0]
        if path != "[vdso]":
            link = root / "map_files" / region
            check(
                str(link.readlink()) == path and pin(path) == pins[path],
                "mapping drift",
            )
            check(
                [os.makedev(*(int(x, 16) for x in dev.split(":"))), int(ino)]
                == pins[path][1:3],
                "stale mapping",
            )
            try:
                with link.open("rb") as f:
                    check(os.fstat(f.fileno()).st_ino == int(ino), "mapping inode")
            except PermissionError as e:
                check(e.errno in (errno.EPERM, errno.EACCES), "mapping access")
                denied = True
        start, end = [int(x, 16) for x in region.split("-")]
        result.add((start, end - start, int(offset, 16), path))
    return result, denied


def reconcile(events, pid, snapshots, pins):
    live = {pid}
    images = {}
    maps = {}
    for kind, misc, data in events:
        p, t = struct.unpack_from("II", data)
        if kind in (7, 4):
            p, parent, t, pt = struct.unpack_from("4I", data)
            check(p == t and parent == pt, "unexpected threads")
            if kind == 7:
                check(
                    parent == pid and parent in live and p not in live | images.keys(),
                    "escaped child",
                )
                live.add(p)
            else:
                check(
                    p in live
                    and p in images
                    and any(m[-1] == images[p] for m in maps[p]),
                    "exit coverage",
                )
                live.remove(p)
        elif kind == 3:
            check(
                p == t and p in live and misc & (1 << 13) and p not in images,
                "unexpected exec",
            )
            images[p] = SHELL if p == pid else HELPER
            maps[p] = set()
        else:
            check(
                kind == 10 and p == t and p in images and p in live, "unowned mapping"
            )
            addr, length, offset, major, minor, inode, _, prot, flags = (
                struct.unpack_from("=3Q2I2Q2I", data, 8)
            )
            path = os.fsdecode(data[64:].split(b"\0")[0])
            check(
                prot == 5
                and flags & 2
                and (
                    path == "[vdso]"
                    or (
                        path in pins
                        and pins[path][1:3] == [os.makedev(major, minor), inode]
                        and pin(path) == pins[path]
                    )
                ),
                "unexpected executable mapping",
            )
            maps[p].add((addr, length, offset, path))
    check(
        not live
        and len(images) == 2
        and len(snapshots) == 2
        and all(maps[pid] == s for s in snapshots),
        "incomplete lifecycle",
    )
    return sorted({m[-1] for group in maps.values() for m in group})


def wait(pid, stopped, killed=False):
    deadline = time.monotonic() + 2
    while time.monotonic() < deadline:
        child, status, usage = os.wait4(pid, os.WNOHANG | os.WUNTRACED)
        if child:
            check(
                (os.WIFSTOPPED(status) and os.WSTOPSIG(status) == signal.SIGSTOP)
                if stopped
                else status == (signal.SIGKILL if killed else 0),
                "fixture status",
            )
            return usage
        time.sleep(0.001)
    raise TimeoutError("fixture deadline")


def totals(r):
    return [round(v * 1e6) for v in (r.ru_utime, r.ru_stime)]


def probe(pins):
    check(
        os.geteuid() == os.getuid() != 0 and LIBC.prctl(36, 1, 0, 0, 0) == 0,
        "owner subreaper",
    )
    before = totals(resource.getrusage(resource.RUSAGE_CHILDREN))
    pid = os.fork()
    if not pid:
        try:
            os.closerange(3, os.sysconf("SC_OPEN_MAX"))
            os.kill(os.getpid(), signal.SIGSTOP)
            os.execve(
                SHELL,
                ["sh", "-c", "kill -STOP $$; /bin/true || exit 1; kill -STOP $$"],
                {"PATH": "/empty"},
            )
        finally:
            os._exit(125)
    with ExitStack() as stack:
        fd = os.pidfd_open(pid)
        stack.callback(os.close, fd)
        reaped = False
        try:
            wait(pid, True)
            buffers = [
                stack.enter_context(ring(pid, cpu))
                for cpu in sorted(os.sched_getaffinity(pid))
            ]
            snapshots = []
            denied = False
            for _ in range(2):
                signal.pidfd_send_signal(fd, signal.SIGCONT)
                wait(pid, True)
                current, blocked = snapshot(pid, pins)
                denied |= blocked
                snapshots.append(current)
            signal.pidfd_send_signal(fd, signal.SIGCONT)
            usage = totals(wait(pid, False))
            reaped = True
            after = totals(resource.getrusage(resource.RUSAGE_CHILDREN))
            check(
                all(abs(a - b - u) <= 1 for a, b, u in zip(after, before, usage)),
                "exit CPU",
            )
            events = sorted(
                (row for buf in buffers for row in records(buf)), key=lambda row: row[0]
            )
            files = reconcile((row[1:] for row in events), pid, snapshots, pins)
            return {
                "objects": files,
                "mapFilesOpen": not denied,
                "wait4Reconciled": True,
            }
        finally:
            if not reaped:
                try:
                    signal.pidfd_send_signal(fd, signal.SIGKILL)
                    wait(pid, False, True)
                except (ProcessLookupError, ChildProcessError):
                    pass


def dependencies():
    return [
        pin(p)
        for p in [
            SHELL,
            HELPER,
            "/lib64/ld-linux-x86-64.so.2",
            "/usr/lib/libc.so.6",
            "/usr/lib/libreadline.so.8",
            "/usr/lib/libncursesw.so.6",
        ]
    ]
