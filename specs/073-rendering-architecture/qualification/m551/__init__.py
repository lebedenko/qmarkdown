"""Offline only. No compositor, viewer, seat or desktop operations."""

import hashlib
import os
import subprocess
from pathlib import Path

import m550
from m527 import check
from m550.session import viewer_environment

OUT = m550.OUT.with_name("m551")
HERE = Path(__file__).resolve().parent


def pin(path):
    path = Path(path).resolve(strict=True)
    with path.open("rb") as stream:
        stat = os.fstat(stream.fileno())
        sha = hashlib.file_digest(stream, "sha256").hexdigest()
        check(stat == path.stat(), "changed mapping")
        return [str(path), stat.st_dev, stat.st_ino, sha]


def candidates(manifest):
    sdk = OUT.parent / "qt-6.12.0"
    viewer = OUT.parent / "m511/6.12.0/pacing-driver/viewer"
    search = viewer_environment(0, "U", manifest)["LD_LIBRARY_PATH"]
    result = subprocess.check_output(
        ["/lib64/ld-linux-x86-64.so.2", "--library-path", search, "--list", viewer],
        env={},
        text=True,
    )
    libs = [viewer]
    for line in result.splitlines():
        if line.strip().startswith("linux-vdso"):
            continue
        path = line.split(" => ")[-1].split()[0]
        check(path.startswith("/"), "viewer loader")
        libs.append(path)
    groups = {
        "viewer": libs,
        "plugins": [*(sdk / "plugins").rglob("*.so"), *(sdk / "qml").rglob("*.so")],
        "icds": list(Path("/usr/share/vulkan/icd.d").glob("*.json")),
        "drivers": [
            p
            for pattern in (
                "libvulkan*.so*",
                "libGL*.so*",
                "libEGL*.so*",
                "libdrm*.so*",
                "libnvidia*.so*",
                "dri/*.so",
                "gbm/*.so*",
            )
            for p in Path("/usr/lib").glob(pattern)
        ],
        "shell": ["/bin/sh", "/bin/true"],
    }
    for arm, entry in manifest["arms"].items():
        check(len(entry["libraries"]) == 176, "closure size")
        groups[arm] = [
            entry["executable"],
            *(p for p, _ in entry["libraries"].values()),
        ]
    check(all(groups.values()), "empty candidate group")
    return {
        k: [pin(p) for p in sorted({Path(p).resolve() for p in v})]
        for k, v in groups.items()
    }
