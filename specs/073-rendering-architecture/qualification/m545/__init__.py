"""One manually selected M5.45 case. Never launch from the offline CLI."""

import json
import os
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import m537
import m539
from m527 import check, digest, encode, read, safe
from m536 import filehash
from m539 import runtime
from m541.history import MANIFEST as HISTORICAL
from m544 import OUT
from m544.evidence import report
from m544.guest import command

PIN = "8cdf5f5c6f623ce1e79faea265196d4e779e5c875a7ae18727ec37f170153eeb"
IMAGE = "58504e7aa9eb32fda9cf20c62ad5853993818e174a34fcb564393c8774f5a8d2"


def preflight(case):
    safe(OUT)
    check(case in m537.CASES and os.geteuid() != 0, "case or privilege")
    check(not any(Path(p).exists() for p in ("/dev/kvm", "/dev/dri")), "devices")
    check(len(os.sched_getaffinity(0)) >= 4, "CPU availability")
    available = Path("/proc/meminfo").read_text().split("MemAvailable:")[1].split()[0]
    check(int(available) > 8 * 1024**2, "guest memory")
    raw = read(OUT / "guest.json")
    manifest = json.loads(raw)
    check(digest(raw) == PIN and raw == encode(manifest), "manifest")
    archive = OUT / "guest.cpio"
    check(
        not archive.is_symlink() and filehash(archive) == manifest["image"] == IMAGE,
        "image",
    )
    historical = read(m539.OUT / "manifest.json")
    check(digest(historical) == HISTORICAL, "host inventory")
    for inventory in (json.loads(historical), manifest):
        for path, expected in inventory["inputs"].items():
            check(filehash(Path(path)) == expected, path)
    check(
        command(case, "NONCE", "MANIFEST") == manifest["commands"][case]
        and (m537.LIMIT, m537.CAP) == (manifest["seconds"], manifest["bytes"]),
        "command or limits",
    )
    cases = list(m537.CASES)
    for later in cases[cases.index(case) :]:
        check(not os.path.lexists(OUT / later), "existing capture")
    for previous in cases[: cases.index(case)]:
        review(previous, manifest)
    return manifest


def review(case, manifest):
    folder = OUT / case
    safe(folder)
    first = read(folder / "one.json")
    check(first == read(folder / "two.json"), "replay disagreement")
    wire = read(folder / "serial")
    side = read(folder / "capture.json")
    nonce = json.loads(side)["nonce"]
    check(
        side
        == encode(
            {"case": case, "manifest": PIN, "nonce": nonce, "serial": digest(wire)}
        ),
        "sidecar",
    )
    check(report(case, nonce, wire, manifest) == first, "report drift")
    result = json.loads(first)
    check(result["status"] == "passed", result["reason"])
    tracked = case in ("sync", "queue")
    expected = ("exact", "matched") if tracked else ("unproven", "unproven")
    check(
        (result["attribution"], result["payload"]) == expected
        and result["timestamp_accuracy"] == "unproven",
        "verdict",
    )
    if tracked:
        requests = result["requests"].values()
        check(
            Counter(r["status"] for r in requests)
            == {"presented": 12, "replaced": 4, "withdrawn": 2},
            "workload",
        )
        check(
            any(r.get("path") == "queued" for r in requests) == (case == "queue"),
            "worker path",
        )


def validate(case):
    manifest = preflight(case)
    with patch.multiple(
        runtime,
        OUT=OUT,
        assemble=lambda: manifest,
        command=lambda c, n: command(c, n, PIN),
        report=report,
    ):
        runtime.capture(case, PIN)
        for name in ("one", "two"):
            runtime.replay(case, name, manifest)
    review(case, manifest)
