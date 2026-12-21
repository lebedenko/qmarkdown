"""M5.2 isolated smoke, authorized native comparison and offline replay."""

import argparse
import json
import resource
import signal
from pathlib import Path

from acceptance import (
    BASE,
    ROOT,
    association,
    check,
    identity,
    native_motion,
    pacing,
    reference_screen,
    sample,
    verdict,
)
from pacing import timing
from run import PAIRS, attempt, compatible, interrupt

OUTPUT = ROOT / "build/m52"
PILOT = ("6.12.0", "opengl")
MODES = "ABCD"


def schedule(native):
    for v, api in [PILOT] + [pair for pair in PAIRS if pair != PILOT]:
        if native:
            for mode in MODES:
                yield v, api, mode, "trace"
        for i in range(-2 if native else 0, 5 if native else 1):
            shift = i % 4
            for mode in MODES[shift:] + MODES[:shift]:
                yield v, api, mode, str(i)


def name(v, api, mode, index):
    return f"{v}-{api}-{mode}-{index}"


def clean(path):
    status = json.loads((path / "exit.json").read_text())
    if status != {"status": "clean", "code": 0}:
        for line in (path / "stderr").read_text(errors="replace").splitlines():
            if "desktop interrupted:" in line or "swap timeout" in line:
                raise ValueError(line)
        raise ValueError(str(status))


def analyze(path, native, v, api, mode, index):
    clean(path)
    meta, t, r = map(json.loads, (path / "stdout").read_text().splitlines())
    check(meta["mode"] == mode, "mode")
    kind = identity(meta, v, api, 102400, native)
    result = {"device": meta["device"], "kind": kind, "status": "SMOKE"}
    if not native:
        check(not r["requests"] and not r["monotonic"], "isolated feedback")
    if mode in "AD":
        reader = sample(t, r, native)
        check(not reader["stale"] and not reader["obsolete"], "reader revision")
        result["resident"] = {
            k: reader[k] for k in ("preparations", "paints", "uploads")
        }
    else:
        check(
            0 < t["compositionNs"] <= t["swapNs"] <= t["reverse"]["elapsedNs"],
            "control startup",
        )
    result.update(timing(r["frames"], mode, native))
    if native:
        check(
            kind == "hardware" and meta["screen"] == reference_screen(path.parent),
            "hardware/display",
        )
        if index == "trace":
            result["commits"] = association(path)
        else:
            check(
                "wp_presentation" not in (path / "stderr").read_text(errors="replace"),
                "timed protocol trace",
            )
        m = reader["motion"] if mode in "AD" else native_motion(r, t)
        failed, missing = set(), set()
        pacing(m, failed, missing)
        result.update(
            motion=m, status=verdict(failed, missing), failures=sorted(failed | missing)
        )
    return result


def collect(root, native, launch=False):
    result = {"native": native, "attempts": {}, "status": "running"}
    devices = {}

    def save():
        tmp = root / "report.tmp"
        tmp.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")
        tmp.replace(root / "report.json")

    try:
        for args in schedule(native):
            v, api, mode, index = args
            key = name(*args)
            path = root / key
            result["current"] = key
            if launch:
                save()
                attempt(root, v, api, 102400, index, native, index == "trace", mode)
            row = analyze(path, native, *args)
            result["attempts"][key] = row
            check(
                devices.setdefault((v, api), row["device"]) == row["device"],
                "device changed",
            )
            check(
                row["status"] != "INCOMPLETE"
                and "stall >100 ms" not in row.get("failures", []),
                "missing feedback or stall",
            )
            del result["current"]
        result["status"] = "complete"
    except (Exception, KeyboardInterrupt) as error:
        result.update(status="interrupted", reason=str(error) or type(error).__name__)
        if launch:
            raise
    finally:
        if launch:
            save()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--authorized-idle-wayland", action="store_true")
    group.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    if Path(args.name).name != args.name or args.name in ("", ".."):
        parser.error("expected a directory name under build/m52")
    root = OUTPUT / args.name
    if args.replay:
        saved = json.loads((root / "report.json").read_text())
        check(collect(root, saved["native"]) == saved, "report changed")
        return
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    signal.signal(signal.SIGTERM, interrupt)
    native = args.authorized_idle_wayland
    if native:
        compatible()
    for v in {v for v, _ in PAIRS}:
        cache = (BASE / v / "pacing-driver/CMakeCache.txt").read_text().splitlines()
        check(
            "CMAKE_BUILD_TYPE:STRING=Release" in cache
            and f"CMAKE_PREFIX_PATH:UNINITIALIZED={ROOT}/build/qt-{v}" in cache,
            "Release SDK",
        )
    root.mkdir(parents=True)
    collect(root, native, True)


if __name__ == "__main__":
    main()
