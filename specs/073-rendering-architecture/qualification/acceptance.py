"""Validate raw attempts and write a report even after an interrupted session."""

import argparse
import json
import math
import re
from itertools import pairwise
from pathlib import Path

from prepare import BASE, ROOT, VERSIONS

# The prepare module adds the shared desktop helpers to the import path.
# isort: split
from runner import HASHES, PAIRS, SIZES
from validate import check, distribution, intervals, motion

LAYOUT = {102400: 500, 1048576: 2500, 10240: 1000}
FIRST = {102400: 200, 1048576: 500}
BUDGET = 128 * 1024**2
INVALID = (ValueError, KeyError, IndexError, TypeError, OverflowError, OSError)


def verdict(failures, missing):
    return "FAIL" if failures else "INCOMPLETE" if missing else "PASS"


def evidence_dir(name):
    if Path(name).name != name or name in ("", ".."):
        raise argparse.ArgumentTypeError("expected a run name under build/m51")
    return BASE / name


def hardware(row):
    check(
        isinstance(row["device"], str) and type(row["deviceType"]) is int,
        "device identity",
    )
    name = row["device"].lower()
    check(name.strip(), "missing device")
    if row["deviceType"] == 5 or any(
        s in name
        for s in ("llvmpipe", "lavapipe", "softpipe", "swiftshader", "software")
    ):
        return "software"
    # OpenGL can report UnknownDevice even with an identifiable GPU.
    if (
        row["deviceType"] in (1, 2, 3)
        or row["deviceType"] == 0
        and any(s in name for s in ("nvidia", "radeon", "intel", "geforce"))
    ):
        return "hardware"
    return "unknown"


def identity(row, v, api, size, native, base=BASE, isolated_scale=1):
    for key, expected in {
        "qt": v,
        "api": api,
        "size": size,
        "hash": HASHES[size],
        "width": 480,
        "height": 640,
        "platform": "wayland" if native else "xcb",
        "dpr": 1.25 if native else isolated_scale,
        "body": "DejaVu Sans",
        "mono": "DejaVu Sans Mono",
        "bodyPx": 16,
        "monoPx": 16,
    }.items():
        check(row[key] == expected, key)
    for path in (
        base / v / "src/QMarkdown/libQMarkdown.so",
        ROOT / f"build/qt-{v}/lib/libQt6Core.so",
    ):
        mapped = [p for p in row["paths"] if Path(p).name.startswith(path.name)]
        check(mapped == [str(path.resolve())], str(path))
    return hardware(row)


def association(path):
    data = json.loads((path / "stdout").read_text().splitlines()[2])
    surface = data["surfaceId"]
    observer = data["observerId"]
    request = re.compile(
        rf"wp_presentation[#@]{observer}\.feedback\(wl_surface[#@](\d+), new id wp_presentation_feedback[#@](\d+)\)"
    )
    operation = re.compile(rf"wl_surface[#@]{surface}\.(attach|commit)\((.*)\)")
    ids = []
    pending = attached = False
    for line in (path / "stderr").read_text(errors="replace").splitlines():
        match = request.search(line)
        if match:
            check(
                int(match[1]) == surface and not pending and not attached,
                "feedback surface/order",
            )
            ids.append(int(match[2]))
            pending = True
        elif event := operation.search(line):
            if event[1] == "attach":
                check(not pending or not attached, "duplicate attachment")
                attached = event[2].startswith("wl_buffer")
                check(not pending or attached, "empty attachment")
            else:
                check(not pending or attached, "unrelated commit")
                pending = attached = False
    check(
        not pending and ids == data["requests"] and len(ids) == len(data["frames"]) + 1,
        "feedback association",
    )
    return len(ids)


def native_motion(r, t):
    frames = r["frames"]
    check(r["monotonic"] is True and r["originNs"] > 0, "presentation clock")
    check(
        len(r["requests"]) == len(frames) + 1
        and all(type(i) is int and i > 0 for i in r["requests"]),
        "feedback requests",
    )
    first = r["first"]
    check(first["presentation"] == "presented", "first presentation")
    for key in ("presentedNs", "refreshNs", "sequence"):
        check(type(first[key]) is int and first[key] >= 0, key)
    offset = r["motionOffsetNs"]
    check(
        t["reverse"]["elapsedNs"] <= offset
        and r["sustained"]["elapsedNs"] >= offset + 7e9,
        "motion duration",
    )
    origin = r["originNs"] + offset
    check(
        r["originNs"] + t["compositionNs"] <= first["presentedNs"] <= origin,
        "first presentation clock",
    )
    m = motion(frames)
    shown = [f for f in frames if f["presentation"] == "presented"]
    for f in shown:
        check(
            origin + f["submissionNs"]
            <= f["presentedNs"]
            <= r["originNs"] + r["sustained"]["elapsedNs"],
            "motion clock",
        )
    m["edgeStall"] = bool(shown) and (
        frames[0]["submissionNs"] > 2100000000
        or frames[-1]["swapNs"] < 6900000000
        or shown[0]["presentedNs"] - origin > 2100000000
        or shown[-1]["presentedNs"] - origin < 6900000000
    )
    return m


def sample(t, r, native):
    for k in (
        "submissionNs",
        "publicationNs",
        "layoutNs",
        "compositionNs",
        "swapNs",
        "revision",
        "generation",
        "document",
    ):
        check(type(t[k]) is int and t[k] > 0, k)
    check(
        t["publicationNs"] <= t["compositionNs"] <= t["swapNs"]
        and t["publicationNs"] <= t["layoutNs"],
        "clock order",
    )
    phases = [t["initial"], t["forward"], t["reverse"], r["sustained"]]
    for a, b in pairwise(phases):
        check(0 < a["elapsedNs"] < b["elapsedNs"], "traversal")
        for k in (
            "preparations",
            "paints",
            "uploads",
            "evictions",
            "cpuEvictions",
            "gpuEvictions",
        ):
            check(type(a[k]) is int and type(b[k]) is int and 0 <= a[k] <= b[k], k)
    counters = (
        "cpu",
        "gpu",
        "prepared",
        "rssKiB",
        "items",
        "queue",
        "delegates",
        "obsolete",
    )
    for k in counters:
        check(type(r[k]) is int and r[k] >= int(k not in ("delegates", "obsolete")), k)
    for k in ("rasterNs", "creationNs"):
        check(type(t[k]) is int and t[k] >= 0, k)
    frames = r["frames"]
    swaps = distribution(intervals(frames, "swapNs"))
    row = {k: r[k] for k in counters}
    row.update(
        {
            k: t["reverse"][k] - t["forward"][k]
            for k in ("preparations", "paints", "uploads")
        }
    )
    row.update(
        stale=t["revision"] != t["document"],
        submittedMs=t["submissionNs"] / 1e6,
        publishedMs=t["publicationNs"] / 1e6,
        forwardMs=(t["forward"]["elapsedNs"] - t["initial"]["elapsedNs"]) / 1e6,
        reverseMs=(t["reverse"]["elapsedNs"] - t["forward"]["elapsedNs"]) / 1e6,
        firstMs=t["compositionNs"] / 1e6,
        swapMs=t["swapNs"] / 1e6,
        layoutMs=(t["layoutNs"] - t["publicationNs"]) / 1e6,
        swaps=len(frames),
        swapP95Ms=swaps["95"] / 1e6,
    )
    if native:
        row["motion"] = native_motion(r, t)
        row["firstFeedback"] = r["first"]["presentation"]
        row["presentMs"] = (r["first"]["presentedNs"] - r["originNs"]) / 1e6
        row["phases"] = dict(
            zip(("initial", "forward", "reverse", "sustained"), phases)
        )
    else:
        for i, f in enumerate(frames):
            check(
                f["serial"] == i
                and 250000000 <= f["submissionNs"] < 1250000000
                and f["submissionNs"] <= f["swapNs"],
                "isolated swaps",
            )
    return row


def read(path, v, api, size, native):
    meta, t, r = map(json.loads, (path / "stdout").read_text().splitlines())
    kind = identity(meta, v, api, size, native)
    return dict(
        sample(t, r, native), device=meta["device"], kind=kind, screen=meta["screen"]
    )


def pacing(m, failed, missing):
    if m["missing"] or not m["compliance"]:
        missing.add("presentation feedback")
        return
    if m["stalls"] or m["edgeStall"] or m["swaps"]["100"] > 1e8:
        failed.add("stall >100 ms")
    if m["compliance"]:
        for value, limit, period in zip(m["compliance"], (0.95, 0.99), (1.1, 2)):
            if value < limit:
                failed.add(f"within {period} refresh periods")


def limits(row, failed, missing, native):
    for k in ("stale", "obsolete", "delegates", "preparations", "paints", "uploads"):
        if row[k]:
            failed.add(k)
    if row["items"] > 512:
        failed.add("items")
    for key in ("cpu", "gpu", "prepared"):
        if row[key] > BUDGET:
            # The post-trim snapshot can include pinned data. A peak alone
            # cannot prove that the excess was visible and temporary.
            missing.add(
                key + " over budget: verify visible pins and subsequent release"
            )
    if native:
        pacing(row["motion"], failed, missing)
        if "presentMs" not in row:
            missing.add("first presentation")


def validate_native(path, status, v, api, size):
    check(status == "clean", f"stop: {status}")
    row = read(path, v, api, size, True)
    check(
        row["kind"] == "hardware" and not row["obsolete"] and not row["stale"],
        "invalid native frame",
    )
    check(not row["motion"]["missing"], "missing feedback")
    check(
        row["motion"]["presentation"]
        and not row["motion"]["stalls"]
        and not row["motion"]["edgeStall"]
        and row["motion"]["swaps"]["100"] <= 1e8,
        "native responsiveness",
    )
    check(row["screen"] == reference_screen(path.parent), "display changed")
    return row["device"]


def reference_screen(path):
    info = json.loads((path / "display.json").read_text())
    check(
        info["name"] == "eDP-1"
        and info["width"] == 2560
        and info["height"] == 1600
        and info["scale"] == 1.25
        and abs(info["refreshRate"] - 240) < 0.1,
        "reference display",
    )
    return info["name"]


def outcome(path, failed, missing):
    result = json.loads((path / "exit.json").read_text())
    if result["status"] == "exit" and result["code"] in (2, 3, 4, 5, 75):
        missing.add(f"invalid or interrupted viewer ({result['code']})")
    elif result["status"] in ("timeout", "signal", "exit"):
        failed.add(f"{result['status']} ({result['code']})")
    elif result["status"] != "clean" or result["code"] != 0:
        missing.add("interrupted")
    return result["status"] == "clean"


def summarize(rows, failed, missing):
    return {
        "status": verdict(failed, missing),
        "failed": sorted(failed),
        "missing": sorted(missing),
        "samples": rows,
    }


def layout(root, v, size):
    path = root / f"{v}-layout"
    failed, missing = set(), set()
    rows = []
    try:
        outcome(path, failed, missing)
        lines = (path / "stdout").read_text().splitlines()
        check(lines[0] == v + " DejaVu Sans / DejaVu Sans Mono", "layout runtime")
        data = [line.split() for line in lines if line.startswith(str(size) + " ")]
        check(len(data) == 12, "layout attempts")
        for i, line in enumerate(data, -2):
            check(len(line) == 11 and int(line[1]) == i, "layout run")
            values = list(map(float, line[2:]))
            check(
                all(math.isfinite(x) and x >= 0 for x in values)
                and min(values[:4]) > 0
                and values[-2] > 0,
                "layout metrics",
            )
            if i >= 0:
                rows.append(values[3])
                if values[-1]:
                    failed.add("warm preparations")
        if distribution(rows)["95"] > LAYOUT[size]:
            failed.add("layout p95")
    except INVALID as error:
        missing.add(str(error))
    return dict(
        summarize(rows, failed, missing),
        p95={"layoutMs": max(rows)} if len(rows) == 10 else {},
    )


def graphics(root, v, api, size, native):
    failed, missing = set(), set()
    rows = []
    devices = set()
    if native:
        try:
            trace = root / f"{v}-{api}-102400-trace"
            outcome(trace, failed, missing)
            device = validate_native(
                trace,
                json.loads((trace / "exit.json").read_text())["status"],
                v,
                api,
                102400,
            )
            association(trace)
            devices.add(device)
        except INVALID as error:
            missing.add(f"association: {error}")
    for i in range(-2, 10):
        path = root / f"{v}-{api}-{size}-{i}"
        try:
            if not outcome(path, failed, missing):
                continue
            row = read(path, v, api, size, native)
            devices.add(row["device"])
            if native:
                check(row["screen"] == reference_screen(root), "display changed")
            if native:
                check(row["kind"] == "hardware", "hardware renderer")
            if row["kind"] != "hardware":
                missing.add(row["kind"] + " renderer")
            if native and i < 0:
                pacing_failures = set()
                pacing(row["motion"], pacing_failures, missing)
                if "stall >100 ms" in pacing_failures:
                    failed.add("warmup stall")
            if i >= 0:
                rows.append(row)
                limits(row, failed, missing, native)
            elif row["obsolete"] or row["stale"]:
                failed.add("obsolete warmup")
        except INVALID as error:
            missing.add(f"{i}: {error}")
    if len(devices) != 1:
        missing.add("device identity")
    metrics = {}
    if len(rows) == 10:
        for k in (
            "submittedMs",
            "publishedMs",
            "firstMs",
            "swapMs",
            "layoutMs",
            "presentMs",
            "forwardMs",
            "reverseMs",
        ):
            if all(k in r for r in rows):
                metrics[k] = distribution([r[k] for r in rows])["95"]
        if (
            size in FIRST
            and metrics["firstMs"] > FIRST[size]
            and all(r["kind"] == "hardware" for r in rows)
        ):
            failed.add("first frame p95")
    else:
        missing.add("ten measurements")
    return dict(summarize(rows, failed, missing), p95=metrics)


def report(isolated, native=None):
    cases = {}
    for v in VERSIONS:
        for size in SIZES:
            cases[f"{v} layout {size}"] = layout(isolated, v, size)
    for phase, root in (("isolated", isolated), ("native", native)):
        if not root:
            cases[phase] = summarize([], set(), {"authorized session pending"})
            continue
        for v, api in PAIRS:
            for size in SIZES:
                cases[f"{phase} {v} {api} {size}"] = graphics(
                    root, v, api, size, phase == "native"
                )
    if native:
        try:
            session = json.loads((native / "session.json").read_text())
            expected = [f"{v}-{api}-102400-trace" for v, api in PAIRS]
            expected.extend(
                f"{v}-{api}-{size}-{i}"
                for v, api in PAIRS
                for size in SIZES
                for i in range(-2, 10)
            )
            check(
                session["status"] == "complete" and session["completed"] == expected,
                "interrupted or invalid session order",
            )
        except INVALID as error:
            cases["session"] = summarize([], set(), {str(error)})
    # Xvfb software timings remain diagnostic. Equivalent native hardware
    # evidence can supply the missing performance qualification.
    statuses = set()
    for name, c in cases.items():
        if (
            name.startswith("isolated ")
            and c["missing"] == ["software renderer"]
            and not c["failed"]
            and cases.get(name.replace("isolated ", "native "), {}).get("status")
            == "PASS"
        ):
            continue
        statuses.add(c["status"])
    return {
        "status": verdict("FAIL" in statuses, "INCOMPLETE" in statuses),
        "cases": cases,
    }


def write_report(output, result):
    (output / "report.json").write_text(json.dumps(result, indent=2))
    lines = [
        "| Qt | API | 100 KiB | Dense 10 KiB | 1 MiB |",
        "| --- | --- | --- | --- | --- |",
    ]
    for v, api in PAIRS:
        statuses = [
            result["cases"][f"native {v} {api} {size}"]["status"] for size in SIZES
        ]
        lines.append("| " + " | ".join([v, api, *statuses]) + " |")
    (output / "matrix.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("isolated", type=evidence_dir)
    parser.add_argument("--native", type=evidence_dir)
    args = parser.parse_args()
    result = report(args.isolated, args.native)
    if args.native:
        write_report(args.native, result)
    else:
        (args.isolated / "report.json").write_text(json.dumps(result, indent=2))
    for name, c in result["cases"].items():
        times = " ".join(
            f"{k}={v:.2f}"
            for k, v in c.get("p95", {}).items()
            if k in ("firstMs", "swapMs", "layoutMs", "presentMs")
        )
        print(c["status"], name, times, *c["failed"], *c["missing"][:2])
    print("M5.1", result["status"])
    raise SystemExit({"PASS": 0, "FAIL": 1, "INCOMPLETE": 2}[result["status"]])
