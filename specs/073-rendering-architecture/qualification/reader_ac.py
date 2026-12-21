"""M5.9 reference trajectory, pinned disposable build and reader evidence."""

import hashlib
import json
from collections import Counter

from acceptance import ROOT, check, reference_screen
from prepare_reader import BASE
from reader import motion_counts, verify_trace

VERSION = "6.12.0"
BINARIES = {
    "m59/6.12.0/pacing-driver/viewer": "2ab7fe9ee5becf7ec82cfcd9d1680d7b6b1996a1a4bb16c9fcfead00eb1049aa",
    "m59/6.12.0/src/QMarkdown/libQMarkdown.so": "2d748c39e8243ade08ac7b3fdf71d44e6254c0078e2aecb19a81cdb85bb2f701",
    "qt-6.12.0/lib/libQt6Core.so": "26341368e3f2017ab9e33a3faa8806ae87fd59f2f8491f4c5aa7e8c1053b8a05",
}
POLICY = {"A": "control", "C": "every"}
WORK = ("preparations", "paints", "uploads")


def build(base=BASE, binaries=BINARIES, extra=frozenset()):
    driver = base / VERSION / "pacing-driver"
    for path in (driver.parent, driver):
        lines = (path / "CMakeCache.txt").read_text().splitlines()
        check(
            "CMAKE_BUILD_TYPE:STRING=Release" in lines
            and f"CMAKE_PREFIX_PATH:UNINITIALIZED={ROOT}/build/qt-{VERSION}" in lines,
            "reader Release SDK",
        )
    enabled = {
        line.split(":")[0]
        for line in lines
        if line.startswith("M5") and line.endswith("=ON")
    }
    check(
        enabled == {"M55_UPDATES", "M56_ALIGNMENT", "M57_PHASE", "M59_READER"} | extra,
        "reader instrumentation",
    )
    for name, digest in binaries.items():
        check(
            hashlib.sha256((ROOT / "build" / name).read_bytes()).hexdigest() == digest,
            "checksum " + name,
        )


def screen(root):
    reference_screen(root)
    info = json.loads((root / "display.json").read_text())
    workspace = info["activeWorkspace"]
    special = info["specialWorkspace"]
    check(
        round(info["refreshRate"], 3) == 240.001
        and workspace["id"] == 6
        and workspace["name"] == "6"
        and workspace["type"] == "normal"
        and all(special.get(k) == "" for k in ("name", "address", "type"))
        and not special.get("id"),
        "reader desktop",
    )


def jobs(native, policies=POLICY):
    a, b = policies
    forward, reverse = a + b, b + a
    stages = ["trace", "-2", "-1", *map(str, range(10))] if native else ["100", "125"]
    orders = (
        [forward, reverse, forward, *([forward, reverse] * 5)]
        if native
        else [forward] * 2
    )
    for stage, order in zip(stages, orders, strict=True):
        for letter in order:
            yield VERSION, "vulkan", "A", stage + "-" + policies[letter]


def evidence(t, raw, variant, scale, *, publications=None):
    reader = raw["reader"]
    check(
        type(reader["version"]) is int
        and reader == {"version": 1, "repeat": False}
        and reader["repeat"] is False
        and variant
        in (("every", "coalesced") if publications is not None else POLICY.values())
        and raw["alignment"]["variant"] == variant
        and raw["alignment"]["dpr"] == scale,
        "reader identity",
    )
    matrix = (
        verify_trace(raw, variant)
        if publications is None
        else verify_trace(
            raw, "every", deferred=publications["defer"] + publications["replace"]
        )
    )
    motion = motion_counts(raw, False)
    counts = motion["events"]
    check(counts["layout"] == motion["changedTicks"], "layout accounting")
    check(not matrix["mismatches"], "stale reader matrix")
    events = raw["updateTrace"]["events"]
    check(
        all(
            ns > 0 and (name != "flags" or value <= 31) for ns, name, value, _ in events
        ),
        "reader fields",
    )
    work = {k: raw["sustained"][k] - t["reverse"][k] for k in WORK}
    check(
        all(t["reverse"][k] == t["forward"][k] > 0 for k in WORK)
        and not any(work.values()),
        "resident motion work",
    )
    for i, (_, name, value, _) in enumerate(events):
        if name == "composed":
            check(value <= events[i - 1][2], "invalid composed generation")
    return {
        "variant": variant,
        "events": Counter(e[1] for e in events),
        "motion": motion,
        "work": work,
        "traversal": {k: t["reverse"][k] for k in WORK},
        "matrix": {k: v for k, v in matrix.items() if k != "sync"},
        "syncs": len(matrix["sync"]),
    }
