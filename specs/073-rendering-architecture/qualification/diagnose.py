"""M5.2 isolated smoke, authorized native comparison and offline replay."""

import argparse
import hashlib
import json
import re
import resource
import signal
import time
from pathlib import Path

import publication_cd as cd
import reader_ac as ac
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
from alignment import POLICIES, TIMING, describe, indicators, validate_alignment
from pacing import correlations, timing
from prepare_updates import BASE as UPDATE_BASE
from run import (
    ALIGN_BASE,
    PAIRS,
    PHASE_BASE,
    TIMING_BASE,
    attempt,
    compatible,
    interrupt,
)
from startup import capture, summary
from updates import timeline, validate_trace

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


def schedule(
    native,
    pair=None,
    paired=False,
    startup=False,
    alignment=False,
    phase=False,
    timing_policy=False,
):
    check(sum((startup, alignment, phase, timing_policy)) <= 1, "conflicting schedules")
    if startup or alignment or phase or timing_policy:
        check(pair == TARGET and not paired, "invalid startup schedule")
        indices = ["trace", "-2", "-1", *map(str, range(10))] if native else ["0"]
        if timing_policy:
            orders = [
                "ABC",
                "BCA",
                "CAB",
                "ABC",
                "BCA",
                "CAB",
                "CBA",
                "ACB",
                "BAC",
                "ABC",
                "BCA",
                "CAB",
                "CBA",
            ]
            variants = dict(zip("ABC", TIMING, strict=True))
        elif phase:
            orders = [
                "ABCD",
                "DCBA",
                "BDAC",
                *(["ABDC", "BCAD", "CDBA", "DACB"] * 2),
                "ABCD",
                "DCBA",
            ]
            variants = dict(zip("ABCD", POLICIES, strict=True))
        if timing_policy or phase:
            for index, order in zip(
                indices, orders if native else orders[:1], strict=True
            ):
                for letter in order:
                    yield *CONFIGS[TARGET], "A", index + "-" + variants[letter]
            return
        for i, index in enumerate(indices):
            if alignment:
                variants = ("control", "treatment")
                for variant in variants[::-1] if i % 2 else variants:
                    yield *CONFIGS[TARGET], "A", index + "-" + variant
            else:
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


def analyze(
    path,
    native,
    v,
    api,
    mode,
    index,
    startup=False,
    updates=False,
    variant=None,
    phase=False,
    timing_policy=False,
    reader_scale=None,
    publication_cd=False,
):
    clean(path)
    if variant:
        index = index.rsplit("-", 1)[0]
    meta, t, r = map(json.loads, (path / "stdout").read_text().splitlines())
    check(meta["mode"] == mode, "mode")
    kind = identity(
        meta,
        v,
        api,
        102400,
        native,
        cd.BASE
        if publication_cd
        else ac.BASE
        if reader_scale
        else TIMING_BASE
        if timing_policy
        else PHASE_BASE
        if phase
        else ALIGN_BASE
        if variant
        else UPDATE_BASE
        if updates
        else BASE,
        reader_scale or 1,
    )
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
        if variant:
            lines = (path / "stderr").read_text(errors="replace").splitlines()
            check(
                all(
                    index == "trace" and re.match(r"^\[[0-9:.]+\] ", line)
                    for line in lines
                ),
                "unexpected native diagnostic output",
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
    check(("updateTrace" in r) == updates, "update selection")
    check(("alignment" in r) == bool(variant), "alignment selection")
    if reader_scale:
        check(kind == "hardware" and meta["device"] == GPU, "reader GPU")
        if native:
            ac.screen(path.parent)
            check(
                not m["fallback"]
                and not m["discarded"]
                and r["frames"][0].get("refreshNs", 0) > 0,
                "invalid feedback",
            )
        else:
            check(not (path / "stderr").stat().st_size, "unexpected smoke output")
        if publication_cd:
            cd.evidence(t, r, variant, reader_scale, result, native)
        else:
            result["reader"] = ac.evidence(t, r, variant, reader_scale)
        result["sha256"] = hashlib.sha256((path / "stdout").read_bytes()).hexdigest()
        return result
    if updates:
        result["updates"] = validate_trace(
            r, bool(variant), timing_policy and variant == "earlyfirst"
        )
    if variant:
        result["alignment"] = validate_alignment(
            r, variant, meta["dpr"], phase, timing_policy
        )
    return result


def collect(
    root,
    native,
    launch=False,
    pair=None,
    paired=False,
    startup=False,
    updates=False,
    alignment=False,
    phase=False,
    timing_policy=False,
    reader_ac=False,
    publication_cd=False,
    publication_dc=False,
):
    check(
        sum(
            (
                publication_cd,
                publication_dc,
                reader_ac,
                updates,
                startup,
                alignment,
                phase,
                timing_policy,
            )
        )
        <= 1,
        "conflicting schedules",
    )
    publication = publication_cd or publication_dc
    comparison = cd if publication else ac
    reader_schedule = reader_ac or publication
    if reader_schedule:
        check(pair == TARGET and not paired, "invalid reader schedule")
    jobs = list(
        cd.jobs(native, publication_dc)
        if publication
        else ac.jobs(native)
        if reader_schedule
        else schedule(
            native, pair, paired, startup or updates, alignment, phase, timing_policy
        )
    )
    updates = reader_schedule or updates or alignment or phase or timing_policy
    options = {"updates": True} if updates else {}
    startup = startup or updates
    result = {"native": native, "attempts": {}, "status": "running"}
    if publication:
        result.update(
            schedule=cd.DC_SCHEDULE if publication_dc else cd.SCHEDULE,
            binaries=cd.BINARIES,
        )
        options["publication_cd"] = True
    elif reader_schedule:
        result.update(schedule="reader-ac-v1", binaries=ac.BINARIES)
    elif timing_policy:
        options["timing_policy"] = True
        result["schedule"] = "alignment-timing-v1"
    elif phase:
        options["phase"] = True
        result["schedule"] = "alignment-phase-v1"
    elif alignment:
        result["schedule"] = "alignment-v1"
    elif startup:
        result["schedule"] = "updates-v1" if updates else "startup-v1"
    if paired:
        result["schedule"] = "paired-v1"
    if pair is not None:
        result.update(pair=pair, expectedAttempts=len(jobs))
    devices = {CONFIGS[TARGET]: GPU} if paired or (startup and native) else {}
    previous_origin = 0
    traversal = {}
    started = time.monotonic()

    def save():
        tmp = root / "report.tmp"
        tmp.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")
        tmp.replace(root / "report.json")

    try:
        for number, args in enumerate(jobs, 1):
            v, api, mode, index = args
            if reader_schedule:
                options["reader_scale"] = (
                    1.25 if native or index.startswith("125-") else 1
                )
            if reader_schedule or alignment or phase or timing_policy:
                options["variant"] = index.rsplit("-", 1)[1]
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
                if reader_schedule:
                    comparison.build()
                attempt(
                    root,
                    v,
                    api,
                    102400,
                    index,
                    native,
                    index == "trace" or index.startswith("trace-"),
                    mode,
                    startup,
                    **options,
                )
            row = analyze(path, native, *args, startup=startup, **options)
            if publication_dc:
                previous_origin = cd.origin(path, previous_origin)
            result["attempts"][key] = row
            if reader_schedule:
                work = row["reader"]["traversal"]
                check(
                    traversal.setdefault(options["reader_scale"], work) == work,
                    "traversal work changed",
                )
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
        publication_dc=saved.get("schedule") == cd.DC_SCHEDULE,
        publication_cd=saved.get("schedule") == cd.SCHEDULE,
        reader_ac=saved.get("schedule") == "reader-ac-v1",
        paired=saved.get("schedule") == "paired-v1",
        startup=saved.get("schedule") == "startup-v1",
        timing_policy=saved.get("schedule") == "alignment-timing-v1",
        phase=saved.get("schedule") == "alignment-phase-v1",
        alignment=saved.get("schedule") == "alignment-v1",
        updates=saved.get("schedule") == "updates-v1",
    )
    if saved.get("schedule") in (
        cd.SCHEDULE,
        cd.DC_SCHEDULE,
        "reader-ac-v1",
        "alignment-v1",
        "alignment-phase-v1",
        "alignment-timing-v1",
    ):
        check(
            result["status"] == "complete"
            and {p.name for p in root.iterdir() if p.is_dir()}
            == set(result["attempts"]),
            "incomplete or mixed alignment capture",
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
        check(
            report.get("schedule")
            not in (
                "startup-v1",
                "updates-v1",
                "alignment-v1",
                "alignment-phase-v1",
                "alignment-timing-v1",
                cd.SCHEDULE,
                cd.DC_SCHEDULE,
                "reader-ac-v1",
            ),
            "startup is mode A only",
        )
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
    check(
        report.get("schedule")
        not in (
            "alignment-v1",
            "alignment-phase-v1",
            "alignment-timing-v1",
            cd.SCHEDULE,
            cd.DC_SCHEDULE,
            "reader-ac-v1",
        ),
        "use --alignment-analysis",
    )
    runs = {}
    for job in schedule(
        report["native"],
        report.get("pair"),
        report.get("schedule") == "paired-v1",
        report.get("schedule") in ("startup-v1", "updates-v1"),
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


def update_analysis(root):
    report = replay(root)
    check(
        report.get("schedule") in ("startup-v1", "updates-v1")
        and report["status"] == "complete",
        "expected complete startup or updates session",
    )
    runs = {}
    for job in schedule(report["native"], TARGET, startup=True):
        if job[-1].isdigit():
            key = name(*job)
            raw = json.loads((root / key / "stdout").read_text().splitlines()[2])
            runs[key] = timeline(
                raw, report["attempts"][key]["startup"]["boundariesNs"]
            )
    return runs


def alignment_analysis(root):
    report = replay(root)
    check(
        report.get("schedule") == "alignment-v1" and report["status"] == "complete",
        "expected complete alignment session",
    )
    comparison = {"control": {}, "treatment": {}}
    runs = {}
    for job in schedule(report["native"], TARGET, alignment=True):
        key = name(*job)
        row = report["attempts"][key]
        raw = json.loads((root / key / "stdout").read_text().splitlines()[2])
        result = describe(raw, row)
        runs[key] = result
        if job[-1].rsplit("-", 1)[0].isdigit():
            comparison[result["variant"]][key] = indicators(result)
    if report["native"]:
        baseline = root.parent / "updates-01"
        saved = replay(baseline)
        check(
            saved["native"]
            and saved.get("schedule") == "updates-v1"
            and saved["status"] == "complete",
            "M5.5 baseline",
        )
        comparison["updates-01"] = {}
        for i in range(10):
            key = name(*CONFIGS[TARGET], "A", i)
            raw = json.loads((baseline / key / "stdout").read_text().splitlines()[2])
            comparison["updates-01"][key] = indicators(
                describe(raw, saved["attempts"][key])
            )
    return {"native": report["native"], "comparison": comparison, "runs": runs}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="+")
    parser.add_argument("--pair", choices=CONFIGS)
    parser.add_argument("--paired", action="store_true")
    capture_group = parser.add_mutually_exclusive_group()
    capture_group.add_argument("--startup", action="store_true")
    capture_group.add_argument("--updates", action="store_true")
    capture_group.add_argument("--alignment", action="store_true")
    capture_group.add_argument("--alignment-phase", action="store_true")
    capture_group.add_argument("--alignment-timing", action="store_true")
    capture_group.add_argument("--publication-dc", action="store_true")
    capture_group.add_argument("--publication-cd", action="store_true")
    capture_group.add_argument("--reader-ac", action="store_true")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--authorized-idle-wayland", action="store_true")
    group.add_argument("--replay", action="store_true")
    group.add_argument("--compare", action="store_true")
    group.add_argument("--frames", action="store_true")
    group.add_argument("--phases", action="store_true")
    group.add_argument("--update-analysis", action="store_true")
    group.add_argument("--alignment-analysis", action="store_true")
    group.add_argument("--deadline-analysis", action="store_true")
    group.add_argument("--alignment-phase-analysis", action="store_true")
    group.add_argument("--alignment-timing-analysis", action="store_true")
    group.add_argument("--reader-ac-analysis", action="store_true")
    group.add_argument("--publication-cd-analysis", action="store_true")
    group.add_argument("--publication-reproducibility-analysis", action="store_true")
    args = parser.parse_args()
    probes = (
        args.publication_dc
        or args.publication_cd
        or args.reader_ac
        or args.updates
        or args.alignment
        or args.alignment_phase
        or args.alignment_timing
    )
    if (args.startup or probes) and (
        args.publication_reproducibility_analysis
        or args.publication_cd_analysis
        or args.reader_ac_analysis
        or args.alignment_analysis
        or args.deadline_analysis
        or args.alignment_phase_analysis
        or args.alignment_timing_analysis
        or args.update_analysis
        or args.pair
        or args.paired
        or args.replay
        or args.compare
        or args.frames
        or args.phases
    ):
        parser.error("capture options select their own launch schedule")
    if args.paired and args.pair != TARGET:
        parser.error("--paired requires --pair " + TARGET)
    if args.pair and not args.authorized_idle_wayland:
        parser.error("--pair requires --authorized-idle-wayland")
    if any(Path(n).name != n or n in ("", "..") for n in args.names):
        parser.error("expected directory names under build/m52")
    if args.startup or probes:
        args.pair = TARGET
    if (
        args.deadline_analysis
        or args.alignment_phase_analysis
        or args.alignment_timing_analysis
    ):
        if (
            args.pair
            or args.paired
            or (args.alignment_phase_analysis and len(args.names) != 1)
        ):
            parser.error("expected diagnostic session names")
        from deadlines import analysis

        print(
            json.dumps(
                {
                    n: analysis(
                        OUTPUT / n,
                        replay(OUTPUT / n),
                        args.alignment_phase_analysis,
                        args.alignment_timing_analysis,
                    )
                    for n in args.names
                },
                sort_keys=True,
            )
        )
        return
    if args.publication_reproducibility_analysis:
        from publication_reproducibility import compare_sessions

        if args.names != ["publication-01", "publication-02"]:
            parser.error("expected publication-01 publication-02")
        print(json.dumps(compare_sessions(OUTPUT), sort_keys=True))
        return
    if args.publication_cd_analysis:
        if len(args.names) != 1:
            parser.error("expected one publication session")
        root = OUTPUT / args.names[0]
        print(json.dumps(cd.analysis(root, replay(root)), sort_keys=True))
        return
    if args.reader_ac_analysis:
        if len(args.names) != 1:
            parser.error("expected one reader session")
        from presentation import reader_analysis

        root = OUTPUT / args.names[0]
        print(json.dumps(reader_analysis(root, replay(root)), sort_keys=True))
        return
    if args.alignment_analysis:
        if args.pair or args.paired or len(args.names) != 1:
            parser.error("expected one alignment session")
        print(json.dumps(alignment_analysis(OUTPUT / args.names[0]), sort_keys=True))
        return
    if args.update_analysis:
        print(
            json.dumps(
                {n: update_analysis(OUTPUT / n) for n in args.names},
                sort_keys=True,
                indent=2,
            )
        )
        return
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
    if root.name == "reader-01" and not (native and args.reader_ac):
        parser.error("reader-01 reserved for authorized native A/C")
    if (root.name == "publication-01") != (native and args.publication_cd):
        parser.error("publication-01 reserved and required for authorized native C/D")
    if (root.name == "publication-02") != (native and args.publication_dc):
        parser.error("publication-02 reserved and required for authorized native D/C")
    if args.publication_dc or args.publication_cd:
        root.mkdir(parents=True)
        collect(
            root,
            native,
            True,
            TARGET,
            publication_cd=args.publication_cd,
            publication_dc=args.publication_dc,
        )
        return
    if args.reader_ac:
        root.mkdir(parents=True)
        collect(root, native, True, TARGET, reader_ac=True)
        return
    if native:
        compatible()
    base = (
        TIMING_BASE
        if args.alignment_timing
        else PHASE_BASE
        if args.alignment_phase
        else ALIGN_BASE
        if args.alignment
        else UPDATE_BASE
        if args.updates
        else BASE
    )
    jobs = schedule(
        native,
        args.pair,
        args.paired,
        args.startup or args.updates,
        args.alignment,
        args.alignment_phase,
        args.alignment_timing,
    )
    for v in {job[0] for job in jobs}:
        driver = base / v / "pacing-driver"
        for path in (driver, driver.parent) if probes else (driver,):
            cache = (path / "CMakeCache.txt").read_text().splitlines()
            check(
                "CMAKE_BUILD_TYPE:STRING=Release" in cache
                and f"CMAKE_PREFIX_PATH:UNINITIALIZED={ROOT}/build/qt-{v}" in cache,
                "Release SDK",
            )
            if probes and path == driver:
                check(
                    any(
                        line.startswith(
                            "M58_TIMING:"
                            if args.alignment_timing
                            else "M57_PHASE:"
                            if args.alignment_phase
                            else "M56_ALIGNMENT:"
                            if args.alignment
                            else "M55_UPDATES:"
                        )
                        and line.endswith("=ON")
                        for line in cache
                    ),
                    "missing update probes",
                )
    root.mkdir(parents=True)
    collect(
        root,
        native,
        True,
        args.pair,
        args.paired,
        args.startup,
        args.updates,
        args.alignment,
        args.alignment_phase,
        args.alignment_timing,
    )


if __name__ == "__main__":
    main()
