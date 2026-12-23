"""Offline preparation. No CLI command launches QEMU."""

import os
import subprocess
from pathlib import Path

import m536
from m527 import check, digest, encode, read
from m536 import filehash
from m536.checks import sanitizer_hashes

HERE = Path(__file__).resolve().parent
OUT = m536.BASE.parent / "m537"
KERNEL = Path("/usr/lib/modules/6.18.70-1-lts")
QEMU = "/usr/bin/qemu-system-x86_64"
CASES = {
    "reference": ("baseline", "baseline"),
    "fallback": ("modified", "baseline"),
    "sync": ("modified", "modified"),
    "queue": ("modified", "modified"),
}
AQ = "libaquamarine.so.15"
UNIT = "hl-out/CMakeFiles/hyprland_lib.dir/src/output/OutputCommitCoordinator.cpp"
LIMIT = 600
CAP = 512 * 1024
ENV = {"PATH": "/usr/bin", "LC_ALL": "C"}
REPORT = "fbd2c0fa862fa7e03f18ecb64d74bf888553907efabac700ca41996c6ab605f5"


def accepted():
    m536.verify()
    for root in (m536.OLD, m536.NEW):
        m536.built(root)
    check(
        digest(encode(sanitizer_hashes())) == filehash(m536.BASE / "sanitizers.json"),
        "sanitizers",
    )
    evidence = {
        name: digest(read(m536.BASE / name))
        for name in (
            "manifest.json",
            "baseline/build.json",
            "modified/build.json",
            "compatibility.json",
            "sanitizers.json",
        )
    }
    for run in ("one", "two"):
        check(
            digest(read(m536.BASE / f"replay/{run}/report.json")) == REPORT,
            "M5.36 report",
        )
    prior = m536.replay.history()
    native = m536.replay.run(m536.NEW / "native", prior)
    check(
        digest(encode({"evidence": evidence, **native})) == REPORT,
        "M5.36 reconstruction",
    )
    return {"replay": REPORT, **evidence}


def command(case, nonce):
    hl, aq = CASES[case]
    return [
        QEMU,
        "-no-user-config",
        "-nodefaults",
        "-machine",
        "q35,accel=tcg",
        "-cpu",
        "max",
        "-smp",
        "4",
        "-m",
        "8192",
        "-display",
        "none",
        "-monitor",
        "none",
        "-nic",
        "none",
        "-vga",
        "none",
        "-device",
        "virtio-gpu-pci,max_outputs=1",
        "-serial",
        "stdio",
        "-no-reboot",
        "-bios",
        "/usr/share/qemu/bios-256k.bin",
        "-kernel",
        str(KERNEL / "vmlinuz"),
        "-initrd",
        str(OUT / "guest.cpio"),
        "-append",
        f"console=null panic=-1 case={case} hl={hl} aq={aq} nonce={nonce}",
    ]


def supervise(argv, seconds=LIMIT, cap=CAP):
    """Bound a directly owned child. Never target an existing process or group."""
    import selectors
    import time

    check(os.geteuid() != 0, "root")
    deadline = time.monotonic() + seconds
    with (
        subprocess.Popen(
            argv,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=ENV,
            cwd=OUT,
            start_new_session=True,
        ) as child,
        selectors.DefaultSelector() as poll,
    ):
        try:
            data = bytearray()
            errors = bytearray()
            poll.register(child.stdout, selectors.EVENT_READ, data)
            poll.register(child.stderr, selectors.EVENT_READ, errors)
            while poll.get_map():
                ready = poll.select(max(0, deadline - time.monotonic()))
                if not ready or time.monotonic() >= deadline:
                    raise TimeoutError("guest deadline")
                for key, _ in ready:
                    chunk = os.read(key.fd, 8192)
                    if not chunk:
                        poll.unregister(key.fd)
                    key.data.extend(chunk)
                    check(len(data) + len(errors) <= cap, "output cap")
            check(
                child.wait(timeout=max(0, deadline - time.monotonic())) == 0,
                errors[:1024],
            )
            return bytes(data)
        finally:
            if child.poll() is None:
                child.kill()
