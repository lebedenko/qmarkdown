"""M5.2 isolated smoke, authorized native comparison and offline replay."""

import argparse
import json
import resource
import signal
import time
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
from pacing import correlations, timing
from run import PAIRS, attempt, compatible, interrupt
from startup import capture, summary

OUTPUT = ROOT / "build/m52"
PILOT = ("6.12.0", "opengl")
CONFIGS = {"-".join(p): p for p in sorted(PAIRS, key=lambda p: p != PILOT)}
MODES = "ABCD"
TARGET = "6.12.0-vulkan"
GPU = "NVIDIA GeForce RTX 4080 Laptop GPU"
PAIRED = ("DABC", "BCDA", "ADCB", "DABC", "CBAD", "BCDA", "ADCB")


def configurations(native, pair):
    check(pair is None or (native and pair in CONFIGS), "invalid native pair")
    return CONFIGS if pair is None else {pair: CONFIGS[pair]}


def schedule(native, pair=None, paired=False, startup=False):
    if startup:
        check(pair == TARGET and not paired, "invalid startup schedule")
        indices = ["trace", "-2", "-1", *map(str, range(10))] if native else ["0"]
        for index in indices:
            yield *CONFIGS[TARGET], "A", index
        return
    check(not paired or (native and pair == TARGET), "invalid paired schedule")
    for v, api in configurations(native, pair).values():
        if native:
            for mode in MODES:
                yield v, api, mode, "trace"
        for i in range(-2 if native else 0, 5 if native else 1):
            shift = i % 4
            for mode in PAIRED[i + 2] if paired else MODES[shift:] + MODES[:shift]:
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


def analyze(path, native, v, api, mode, index, startup=False):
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
    check(("startup" in r) == startup, "startup selection")
    if startup:
        result["startup"] = capture(t, r, native)
    return result


def collect(root, native, launch=False, pair=None, paired=False, startup=False):
    result = {"native": native, "attempts": {}, "status": "running"}
    jobs = list(schedule(native, pair, paired, startup))
    if startup:
        result["schedule"] = "startup-v1"
    if paired:
        result["schedule"] = "paired-v1"
    if pair is not None:
        result.update(pair=pair, expectedAttempts=len(jobs))
    devices = {CONFIGS[TARGET]: GPU} if paired or (startup and native) else {}
    started = time.monotonic()

    def save():
        tmp = root / "report.tmp"
        tmp.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")
        tmp.replace(root / "report.json")

    try:
        for number, args in enumerate(jobs, 1):
            v, api, mode, index = args
            key = name(*args)
            path = root / key
            result["current"] = key
            if launch:
                save()
                elapsed = time.monotonic() - started
                eta = (
                    "pending"
                    if number == 1
                    else f"{elapsed * (len(jobs) - number + 1) / (number - 1):.0f}s"
                )
                print(
                    f"{number}/{len(jobs)} {key} elapsed {elapsed:.0f}s remaining {eta}",
                    flush=True,
                )
                attempt(
                    root, v, api, 102400, index, native, index == "trace", mode, startup
                )
            row = analyze(path, native, *args, startup=startup)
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


def replay(root):
    saved = json.loads((root / "report.json").read_text())
    check(type(saved["native"]) is bool, "invalid native flag")
    result = collect(
        root,
        saved["native"],
        pair=saved.get("pair"),
        paired=saved.get("schedule") == "paired-v1",
        startup=saved.get("schedule") == "startup-v1",
    )
    check(result == saved, "report changed")
    return result


def compare(roots):
    sessions = {}
    devices = {}
    for root in roots:
        report = replay(root)
        check(
            report["native"] and report["status"] == "complete",
            "expected complete native session",
        )
        check(report.get("schedule") != "startup-v1", "startup is mode A only")
        attempts = report["attempts"]
        for pair, (v, api) in configurations(True, report.get("pair")).items():
            check(pair not in sessions, "duplicate configuration")
            device = attempts[name(v, api, "A", "trace")]["device"]
            check(devices.setdefault(api, device) == device, "incompatible devices")
            sessions[pair] = attempts

    check("-".join(PILOT) in sessions, "pilot required")
    missing = [pair for pair in CONFIGS if pair not in sessions]
    if missing:
        print("Preliminary. Outstanding confirmations:", ", ".join(missing))
    print("Mode  Runs 0–4 (verdict, % within 1.1 / 2 refresh periods)")
    for pair, (v, api) in CONFIGS.items():
        if pair not in sessions:
            continue
        print(pair, devices[api])
        for mode in MODES:
            runs = []
            for i in range(5):
                row = sessions[pair][name(v, api, mode, i)]
                first, second = row["motion"]["compliance"]
                runs.append(f"{row['status']} {first:.2%}/{second:.2%}")
            print(mode, *runs, sep="  ")


def frame_analysis(root, phases=False):
    report = replay(root)
    check(
        (report["native"] or phases) and report["status"] == "complete",
        "expected complete native session",
    )
    runs = {}
    for job in schedule(
        report["native"],
        report.get("pair"),
        report.get("schedule") == "paired-v1",
        report.get("schedule") == "startup-v1",
    ):
        if phases and job[:3] != (*CONFIGS[TARGET], "A"):
            continue
        if not job[-1].isdigit():
            continue
        key = name(*job)
        row = report["attempts"][key]
        raw = json.loads((root / key / "stdout").read_text().splitlines()[2])
        if phases:
            runs[key] = {
                "status": row["status"],
                "motion": row.get("motion"),
                "frames": row["frames"],
                "analysis": row["startup"]
                if "startup" in row
                else summary(raw["frames"]),
            }
            continue
        runs[key] = dict(
            device=row["device"],
            status=row["status"],
            motion=row["motion"],
            coalescedTicks=row["coalescedTicks"],
            **correlations(raw),
        )
    check(runs, "no matching measurements")
    return runs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="+")
    parser.add_argument("--pair", choices=CONFIGS)
    parser.add_argument("--paired", action="store_true")
    parser.add_argument("--startup", action="store_true")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--authorized-idle-wayland", action="store_true")
    group.add_argument("--replay", action="store_true")
    group.add_argument("--compare", action="store_true")
    group.add_argument("--frames", action="store_true")
    group.add_argument("--phases", action="store_true")
    args = parser.parse_args()
    if args.startup and (
        args.pair
        or args.paired
        or args.replay
        or args.compare
        or args.frames
        or args.phases
    ):
        parser.error("--startup selects its own launch schedule")
    if args.paired and args.pair != TARGET:
        parser.error("--paired requires --pair " + TARGET)
    if args.pair and not args.authorized_idle_wayland:
        parser.error("--pair requires --authorized-idle-wayland")
    if any(Path(n).name != n or n in ("", "..") for n in args.names):
        parser.error("expected directory names under build/m52")
    if args.startup:
        args.pair = TARGET
    if args.frames or args.phases:
        print(
            json.dumps(
                {n: frame_analysis(OUTPUT / n, args.phases) for n in args.names},
                sort_keys=True,
                indent=2,
            )
        )
        return
    if args.compare:
        compare([OUTPUT / n for n in args.names])
        return
    if len(args.names) != 1:
        parser.error("expected one session name")
    root = OUTPUT / args.names[0]
    if args.replay:
        replay(root)
        return
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    signal.signal(signal.SIGTERM, interrupt)
    native = args.authorized_idle_wayland
    if native:
        compatible()
    for v in {job[0] for job in schedule(native, args.pair, args.paired, args.startup)}:
        cache = (BASE / v / "pacing-driver/CMakeCache.txt").read_text().splitlines()
        check(
            "CMAKE_BUILD_TYPE:STRING=Release" in cache
            and f"CMAKE_PREFIX_PATH:UNINITIALIZED={ROOT}/build/qt-{v}" in cache,
            "Release SDK",
        )
    root.mkdir(parents=True)
    collect(root, native, True, args.pair, args.paired, args.startup)


if __name__ == "__main__":
    main()
