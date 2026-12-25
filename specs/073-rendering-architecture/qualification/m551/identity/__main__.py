"""R2 diagnostic. Compare inherited events with independently stopped mappings."""

import hashlib
import json
import mmap
import os
import signal
import struct
from contextlib import ExitStack
from pathlib import Path

from m527 import check, read
from m551 import OUT
from m551.monitor import HELPER, records, ring, wait

FIXTURE = "/tmp/mapping-fixture"
PAGE = mmap.PAGESIZE


def verify(stream, expected):
    stream.seek(0)
    stat = os.fstat(stream.fileno())
    actual = [
        stream.name,
        stat.st_dev,
        stat.st_ino,
        hashlib.file_digest(stream, "sha256").hexdigest(),
    ]
    check(actual == expected and stat == os.stat(stream.name), "fixture identity drift")
    return stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns


def snapshot(pid, expected):
    root = Path("/proc") / str(pid)
    check(
        str((root / "exe").readlink()) == FIXTURE and root.stat().st_uid == os.getuid(),
        "fixture owner",
    )
    pages = {}
    for line in (root / "maps").read_text().splitlines():
        region, mode, offset, dev, inode, *path = line.split()
        if path != [HELPER]:
            continue
        check(str((root / "map_files" / region).readlink()) == HELPER, "mapping link")
        check(
            [os.makedev(*(int(x, 16) for x in dev.split(":"))), int(inode)]
            == expected[1:3],
            "mapped object",
        )
        start, end = (int(x, 16) for x in region.split("-"))
        for index, address in enumerate(range(start, end, PAGE)):
            key = int(offset, 16) // PAGE + index
            check(key not in pages and mode in ("r--p", "r-xp"), "unexpected page")
            pages[key] = (address, mode)
    return pages


def collect(expected):
    with ExitStack() as stack:
        stream = stack.enter_context(open(HELPER, "rb"))
        original = verify(stream, expected)
        pid = os.fork()
        if pid == 0:
            try:
                os.closerange(3, os.sysconf("SC_OPEN_MAX"))
                os.kill(os.getpid(), signal.SIGSTOP)
                os.execve(FIXTURE, [FIXTURE], {})
            finally:
                os._exit(125)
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
            phases = []
            seen = [0] * len(buffers)
            for _ in range(6):
                signal.pidfd_send_signal(fd, signal.SIGCONT)
                wait(pid, True)
                snapshots.append(snapshot(pid, expected))
                phase = []
                for i, buf in enumerate(buffers):
                    rows = list(records(buf))
                    phase.extend(rows[seen[i] :])
                    seen[i] = len(rows)
                phases.append(phase)
            signal.pidfd_send_signal(fd, signal.SIGCONT)
            wait(pid, False)
            reaped = True
            check(verify(stream, expected) == original, "changed during observation")
            events = [event for buf in buffers for event in records(buf)]
            return analyze(pid, expected, snapshots, phases, events)
        finally:
            if not reaped:
                try:
                    signal.pidfd_send_signal(fd, signal.SIGKILL)
                    wait(pid, False, True)
                except (ProcessLookupError, ChildProcessError):
                    pass


def analyze(pid, expected, snapshots, phases, events):
    modes = [{k: v[1] for k, v in snap.items()} for snap in snapshots]
    check(
        modes
        == [
            {},
            {0: "r-xp", 1: "r--p"},
            {0: "r-xp", 1: "r-xp"},
            {0: "r-xp", 1: "r--p"},
            {1: "r--p"},
            {},
        ],
        "fixture transitions",
    )
    forks = [struct.unpack_from("4I", data) for _, kind, _, data in events if kind == 7]
    exits = [
        struct.unpack_from("4I", data)[2] for _, kind, _, data in events if kind == 4
    ]
    check(len(forks) == 1, "missing worker")
    process, parent, worker, creator = forks[0]
    check(
        process == parent == creator == pid != worker
        and sorted(exits) == sorted([pid, worker]),
        "task coverage",
    )
    observed = []
    for phase in phases:
        changes = []
        for _, kind, _, data in phase:
            if kind != 10 or os.fsdecode(data[64:].split(b"\0")[0]) != HELPER:
                continue
            p, t, address, length, offset, major, minor, inode, _, prot, flags = (
                struct.unpack_from("=II3Q2I2Q2I", data)
            )
            check(
                (p, t) == (pid, worker)
                and [os.makedev(major, minor), inode] == expected[1:3],
                "event identity",
            )
            check(
                flags & 2 and offset % PAGE == length % PAGE == 0 and length,
                "event range",
            )
            for i in range(length // PAGE):
                key = offset // PAGE + i
                if key in (0, 1):
                    check(
                        snapshots[1][key][0] == address + i * PAGE, "address mismatch"
                    )
                changes.append([key, prot])
        observed.append(sorted(changes))
    check(
        [0, 5] in observed[1] and [3, 5] in observed[5],
        "direct or transient mapping absent",
    )
    return {
        "sha256": expected[3],
        "workerLifecycle": True,
        "snapshots": modes,
        "mmap2ByCheckpoint": observed,
        "recordsAtExecuteRemoval": [kind for _, kind, _, _ in phases[3]],
        "recordsAtUnmap": [kind for _, kind, _, _ in phases[4]],
    }


if __name__ == "__main__":
    pins = json.loads(read(OUT / "monitor.json"))["pins"]
    (expected,) = [p for p in pins if p[0] == HELPER]
    check(os.getuid() == os.geteuid() != 0, "owner only")
    print(json.dumps(collect(expected), sort_keys=True))
