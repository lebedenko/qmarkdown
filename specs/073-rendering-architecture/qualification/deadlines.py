"""Offline M5.7 correlations. Serial numbers index the complete render timeline."""

import json
import math
from collections import Counter, defaultdict
from itertools import groupby, pairwise

from acceptance import check
from alignment import describe
from startup import kind, phases, stats


def cadence(gaps):
    transitions = []
    for g in gaps:
        delta = g["delta"]
        if not transitions or transitions[-1]["delta"] != delta:
            transitions.append({"tick": g["tick"], "delta": delta, "length": 0})
        transitions[-1]["length"] += 1
    deltas = {r["delta"] for r in transitions}
    return {
        "classification": "uninterrupted"
        if deltas == {1}
        else "persistently alternating"
        if deltas == {2}
        else "mixed",
        "runs": transitions,
    }


def limits(gap, refresh):
    period = refresh or 1e9 / 240
    return {
        "withinFast": gap <= 1.1 * period,
        "withinTwo": gap <= 2 * period,
        "excessNs": gap - 2 * period,
    }


def sequence_counts(rows):
    counts = defaultdict(Counter)
    for row in rows:
        counts[row["sequenceDelta"]][
            "withinTwo" if row["withinTwo"] else "overTwo"
        ] += 1
    return counts


def deadlines(raw, ticks):
    origin = raw["originNs"] + raw["motionOffsetNs"]
    shown = []
    for f in raw["frames"]:
        t = ticks[f["tick"] - 1]
        t["feedback"] = f["presentation"]
        if f["presentation"] == "presented":
            t.update(
                presentedNs=f["presentedNs"],
                sequence=f["sequence"],
                latencyNs=f["presentedNs"] - origin - f["submissionNs"],
            )
            shown.append(t)
    rows = []
    groups = defaultdict(list)
    for a, b in pairwise(shown):
        gap = b["presentedNs"] - a["presentedNs"]
        step = b["sequence"] - a["sequence"]
        check(step > 0 and gap > 0, "presentation order")
        # With discarded feedback, retain the whole span and each adjacent phase breakdown.
        parts = [phases(x, y) for x, y in pairwise(ticks[a["tick"] - 1 : b["tick"]])]
        durations = {k: sum(p[k] for p in parts) for k in parts[0]}
        durations.update(
            presentation=gap, latency=b["latencyNs"], priorLatency=a["latencyNs"]
        )
        delta = b["serial"] - a["serial"]
        mode = (
            "discarded"
            if len(parts) > 1
            else {1: "uninterrupted", 2: "alternating"}.get(delta, "other")
        )
        row = dict(
            start=a["serial"],
            end=b["serial"],
            sequenceDelta=step,
            cadence=mode,
            durationsNs=durations,
            **limits(gap, b["refreshNs"]),
        )
        rows.append(row)
        for threshold in ("withinFast", "withinTwo"):
            category = threshold + ("Pass" if row[threshold] else "Miss")
            for key in (category, mode + "-" + category):
                groups[key].append(durations)
        if not row["withinFast"]:
            row["context"] = [
                t["serial"] for t in ticks[max(0, b["tick"] - 3) : b["tick"] + 2]
            ]
            row["renderRange"] = [
                max(0, b["serial"] - 2),
                min(len(raw["startup"]["renders"]), b["serial"] + 3),
            ]
            if len(parts) > 1:
                row["partsNs"] = parts
    return {
        "intervals": rows,
        "timestampGridNs": math.gcd(*(f["presentedNs"] for f in shown)),
        "sequenceCounts": {str(k): dict(v) for k, v in sequence_counts(rows).items()},
        "distributionsMs": {k: stats(v) for k, v in groups.items()},
        "missRuns": {
            k: [
                len(list(g))
                for passed, g in groupby(rows, lambda r, key=k: r[key])
                if not passed
            ]
            for k in ("withinFast", "withinTwo")
        },
    }


def correctness(result, dpr):
    report = result["alignment"]
    groups = defaultdict(list)
    runs = defaultdict(list)
    starts = {r["startNs"]: r for r in report["runs"]}
    bounds = result["boundariesNs"]
    tick = 0
    for f, m in zip(result["frames"], report["sync"], strict=True):
        tick = f["tick"] or tick
        ns = f["submissionNs"]
        phase = (
            "startup"
            if not tick
            else "tail"
            if ns >= bounds["end"]
            else "measurement"
            if ns >= bounds["measurement"]
            else "first"
            if tick == 1
            else "warmup"
        )
        groups[phase].append(m)
        if f["syncStartNs"] in starts:
            runs[phase].append(starts[f["syncStartNs"]])
    for phase in ("startup", "first", "warmup", "measurement", "tail"):
        rows = groups[phase]
        distances = [m["displacement"] for m in rows if m["displacement"]]
        maximum = max(distances, default=0)
        report[phase] = {
            "syncs": len(rows),
            "states": dict(Counter(m["state"] for m in rows)),
            "mismatches": len(distances),
            "rate": len(distances) / len(rows) if rows else None,
            "maxLogical": maximum,
            "maxPhysical": maximum * dpr,
            "runLengths": [r["length"] for r in runs[phase]],
            "unresolved": sum(r["recoveryNs"] is None for r in runs[phase]),
            "recoveryMs": stats(
                [
                    {"recovery": r["recoveryNs"]}
                    for r in runs[phase]
                    if r["recoveryNs"] is not None
                ]
            ),
        }


def ordering(result, ticks):
    """Join both clocks on the capture timeline, preserving GUI order on ties."""
    events = result["events"]
    setters = [i for i, e in enumerate(events) if e[1] == "setter"]
    windows = []
    for run in result["cadence"]["runs"]:
        tick = run["tick"]
        a, b = ticks[tick - 1 : tick + 1]
        start = setters[tick - 1]
        stop = setters[tick + 1] if tick + 1 < len(setters) else len(events)
        gui = events[start:stop]
        deliveries = [i for i, e in enumerate(gui) if e[1] == "delivery"]
        published = next((i for i, e in enumerate(gui) if e[1] == "published"), None)
        second = deliveries[1] if len(deliveries) > 1 else None
        order = [[ns, name, value, pending] for ns, name, value, pending in gui]
        for f in result["frames"][a["serial"] : b["serial"] + 1]:
            for field in (
                "advanceNs",
                "requestNs",
                "syncStartNs",
                "syncEndNs",
                "renderStartNs",
                "submissionNs",
                "swapNs",
                "returnNs",
            ):
                if field in f:
                    order.append([f[field], field, f["serial"]])
        windows.append(
            {
                "tick": tick,
                "delta": run["delta"],
                "firstSerial": a["serial"],
                "nextSerial": b["serial"],
                "secondBeforeAdvanceAndPublication": second is not None
                and gui[second][0] < b["advanceNs"]
                and (published is None or second < published),
                "order": sorted(order, key=lambda x: x[0]),
            }
        )
    return windows


def analysis(root, report, phase=False, timing=False):
    schedule = report.get("schedule")
    if timing:
        schedules = ("alignment-v1", "alignment-phase-v1", "alignment-timing-v1")
        phase = schedule != "alignment-v1"
    else:
        schedules = ("alignment-phase-v1",) if phase else ("alignment-v1", "updates-v1")
    check(
        report["status"] == "complete"
        and report.get("schedule") in schedules
        and (phase or report["native"]),
        "expected complete diagnostic session",
    )
    runs = {}
    for key, row in report["attempts"].items():
        index = key.split("-A-")[1].split("-")[0]
        if (not phase or timing) and not index.isdigit():
            continue
        raw = json.loads((root / key / "stdout").read_text().splitlines()[2])
        result = describe(raw, row)
        frames = result["frames"]
        ticks = [f for f in frames if f["tick"]]
        for f in frames:
            f["swapClass"] = kind(f)
            start, end = f["eventRange"]
            f["deliveryNs"] = [
                ns
                for ns, name, _, _ in result["events"][start:end]
                if name == "delivery"
            ]
            for request in f["evidence"]["requests"]:
                if request["source"] == "publication":
                    request["toSyncNs"] = f["syncStartNs"] - request["ns"]
                    request["toDeliveryNs"] = (
                        f["deliveryNs"][-1] - request["ns"] if f["deliveryNs"] else None
                    )
        result.update(
            cadence=cadence(result["gaps"]), firstTen=[f["serial"] for f in ticks[:10]]
        )
        if "alignment" in result:
            correctness(result, raw["alignment"]["dpr"])
        if phase:
            counts = Counter(r["tick"] for r in result["decisions"])
            result["assignmentExceptions"] = {
                str(t["tick"]): counts[t["tick"]]
                for t in ticks
                if counts[t["tick"]] != 1
            }
        if report["native"]:
            result["deadlines"] = deadlines(raw, ticks)
        if timing:
            result["ordering"] = ordering(result, ticks)
        runs[key] = result
    return runs
