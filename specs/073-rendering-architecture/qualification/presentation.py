"""M5.9 signed nanosecond presentation analysis."""

import json
import sys
from bisect import bisect_right
from collections import Counter, defaultdict
from itertools import pairwise

from acceptance import check
from deadlines import cadence, ordering
from diagnose import OUTPUT, replay
from prepare_reader import BASE
from startup import kind, phases
from updates import timeline


def interval(step, gap, period):
    if not period or step <= 0 or gap <= 0:
        return "ambiguous"
    if step == 2:
        return "twoPass" if gap <= 2 * period else "twoMiss"
    return "one" if step == 1 else "threePlus"


def ranks(values):
    a = sorted(values)
    return [(a[(len(a) * p + 99) // 100 - 1]) for p in (50, 95, 99, 100)]


def components(a, b):
    """Decompose excess over one period without rounding or clipping."""
    gap = b["P"] - a["P"]
    spacing = b["submissionNs"] - a["submissionNs"]
    latency = b["L"] - a["L"]
    check(gap == spacing + latency and gap > 0, "presentation identity")
    change = [
        spacing - b["period"],
        b["swap"] - a["swap"],
        b["remaining"] - a["remaining"],
    ]
    check(sum(change) == gap - b["period"], "component identity")
    return change


def summary(rows):
    return {
        "count": len(rows),
        "processes": len({r["process"] for r in rows}),
        "first": Counter(r["first"] for r in rows),
        "recovery": Counter(r["recovery"] for r in rows),
        "ns": {
            k: ranks([r["metrics"][k] for r in rows if k in r["metrics"]])
            for k in set().union(*(r["metrics"] for r in rows))
        },
        "outstanding": {
            k: Counter(r["outstanding"][k] for r in rows)
            for k in rows[0]["outstanding"]
        },
        "withinFast": sum(r["withinFast"] for r in rows),
        "withinTwo": sum(r["withinTwo"] for r in rows),
        "correlations": Counter(
            str(
                (
                    r["outstanding"]["submissionNs"],
                    r["alignment"],
                    r["publication"],
                    r["delta"],
                    r["swapClass"],
                    r["recovery"],
                )
            )
            for r in rows
        ),
    }


def process(raw, record, key):
    result = timeline(raw, record["startup"]["boundariesNs"])
    return correlate_presentations(raw, result, key)


def correlate_presentations(raw, result, key):
    result["cadence"] = cadence(result["gaps"])
    ticks = [f for f in result["frames"] if f["tick"]]
    offset = raw["originNs"] + raw["motionOffsetNs"]
    shown = []
    missing = []
    for index, f in enumerate(raw["frames"]):
        t = ticks[f["tick"] - 1]
        if f.get("presentation") != "presented":
            missing.append([index, f.get("presentation", "incomplete")])
            continue
        if not all(
            type(f.get(k)) is int for k in ("sequence", "presentedNs", "refreshNs")
        ):
            missing.append([index, "incomplete"])
            continue
        # Shift presentation stamps onto the startup clock, preserving integer ns.
        p = f["presentedNs"] - offset + raw["startup"]["motionNs"]
        check(
            t["submissionNs"] - raw["startup"]["motionNs"] == f["submissionNs"],
            "clock mapping",
        )
        t.update(
            index=index,
            P=p,
            L=p - t["submissionNs"],
            remaining=p - t["swapNs"],
            swap=t["swapNs"] - t["submissionNs"],
            seq=f["sequence"],
            period=f["refreshNs"],
        )
        shown.append(t)
    stamps = [f["P"] for f in shown]
    rows = []
    for i, (a, b) in enumerate(pairwise(shown), 1):
        gap = b["P"] - a["P"]
        step = b["seq"] - a["seq"]
        period = b["period"]
        latency = b["L"] - a["L"]
        change = components(a, b)
        category = (
            interval(step, gap, period)
            if b["index"] == a["index"] + 1
            else "missingFeedback"
        )
        parts = [phases(x, y) for x, y in pairwise(ticks[a["tick"] - 1 : b["tick"]])]
        metrics = {k: sum(p[k] for p in parts) for k in parts[0]}

        first = next(
            (
                n
                for n, d in zip(("submission", "swap", "remaining"), change)
                if 2 * d >= period
            ),
            "distributed",
        )
        metrics.update(
            gap=gap,
            excess=gap - 2 * period,
            latency=b["L"],
            latencyChange=latency,
            currentSwap=b["swap"],
            remaining=b["remaining"],
            swapChange=change[1],
            remainingChange=change[2],
        )
        outstanding = {}
        for k in (
            "advanceNs",
            "requestNs",
            "updatedNs",
            "syncStartNs",
            "syncEndNs",
            "renderStartNs",
            "submissionNs",
            "swapNs",
            "returnNs",
            "P",
        ):
            j = bisect_right(stamps, b[k], 0, i)
            outstanding[k] = i - j
            if k in ("submissionNs", "swapNs"):
                metrics[k + "FromPrevious"] = b[k] - a["P"]
                if j:
                    metrics[k + "Phase"] = b[k] - stamps[j - 1]
        start, end = b["eventRange"]
        names = [e[1] for e in result["events"][start:end]]
        sources = b["evidence"]["candidates"]
        publication = [
            "before" if r["beforeDelivery"] else "after"
            for r in b["evidence"]["requests"]
            if r["source"] == "publication"
        ]
        recovery = "edge"
        if i + 1 < len(shown) and shown[i + 1]["index"] == b["index"] + 1:
            next_gap = shown[i + 1]["submissionNs"] - b["submissionNs"]
            metrics["nextSpacing"] = next_gap
            recovery = ("rise" if 2 * latency >= period else "flat") + (
                "Long" if 2 * next_gap >= 3 * period else "Normal"
            )
        row = {
            "process": key,
            "index": i,
            "category": category,
            "step": step,
            "first": first,
            "metrics": metrics,
            "outstanding": outstanding,
            "recovery": recovery,
            "delta": b["serial"] - a["serial"],
            "withinFast": 10 * gap <= 11 * period,
            "withinTwo": gap <= 2 * period,
            "alignment": "alignment"
            if "alignment" in sources
            else "suppressed"
            if "suppressed" in names
            else "none",
            "publication": ",".join(publication) or "none",
            "swapClass": kind(b),
        }
        if step > 1 or 10 * gap > 11 * period:
            row["context"] = list(range(max(0, i - 5), min(len(shown), i + 6)))
        rows.append(row)
    return {
        "cadence": result["cadence"],
        "ordering": ordering(result, ticks),
        "feedback": missing,
        "frames": shown,
        "intervals": rows,
        "originNs": offset - raw["startup"]["motionNs"],
        "summary": {
            c: summary([r for r in rows if r["category"] == c])
            for c in sorted({r["category"] for r in rows})
        },
    }


def analyze(out):
    out.mkdir()
    groups = defaultdict(list)
    table = {}
    for name, count in zip(
        ("alignment-01", "alignment-phase-01", "alignment-timing-01"), (20, 40, 30)
    ):
        root = OUTPUT / name
        report = replay(root)
        runs = 0
        for key, record in report["attempts"].items():
            if not key.split("-A-")[1].split("-")[0].isdigit():
                continue
            runs += 1
            label = name + "-" + key.split("-A-")[1]
            raw = json.loads((root / key / "stdout").read_text().splitlines()[2])
            data = process(raw, record, label)
            (out / (label + ".json")).write_text(json.dumps(data, sort_keys=True))
            group = data["cadence"]["classification"]
            table[label] = [
                group,
                len(data["feedback"]),
                data["ordering"][0]["secondBeforeAdvanceAndPublication"],
                {k: v["count"] for k, v in data["summary"].items()},
            ]
            for row in data["intervals"]:
                groups[group + "/" + row["category"]].append(row)
        check(runs == count, "session size")
    (out / "summary.json").write_text(
        json.dumps(
            {"processes": table, "groups": {k: summary(v) for k, v in groups.items()}},
            sort_keys=True,
            indent=2,
        )
    )


def comparison_summary(rows):
    if not rows:
        return None
    stats = summary(rows)
    stats["compliance"] = [
        stats[key] / len(rows) for key in ("withinFast", "withinTwo")
    ]
    stats["stalls"] = sum(row["metrics"]["gap"] > 100_000_000 for row in rows)
    return stats


def reader_analysis(root, report):
    """Compare matching policies across sessions without pooling their samples."""
    check(
        report.get("schedule") == "reader-ac-v1" and report["status"] == "complete",
        "reader session",
    )
    native = report["native"]
    sessions = [(root, report, 20 if native else 4)]
    for name, count in (
        ("alignment-01", 20),
        ("alignment-phase-01", 40),
        ("alignment-timing-01", 30),
    ):
        path = OUTPUT / name
        sessions.append((path, replay(path), count))
    processes = {}
    groups = defaultdict(list)
    intervals = defaultdict(list)
    for path, session, expected in sessions:
        runs = 0
        for key, record in session["attempts"].items():
            stage, _, policy = key.split("-A-")[1].partition("-")
            if not stage.isdigit():
                continue
            runs += 1
            label = path.name + "/" + key
            group = path.name + "/" + policy
            if not session["native"]:
                group += "/" + stage
            meta, t, raw = map(
                json.loads, (path / key / "stdout").read_text().splitlines()
            )
            data = process(raw, record, label)
            rows = data["intervals"]
            for row in rows:
                metrics = row["metrics"]
                period = data["frames"][row["index"]]["period"]
                metrics["submissionExcess"] = metrics["interval"] - period
            events = Counter(
                e[1]
                for e in raw["updateTrace"]["events"]
                if e[0] >= raw["startup"]["motionNs"]
            )
            reader = record.get("reader")
            changed = reader["motion"]["changedTicks"] if reader else events["setter"]
            counts = {
                "changedTicks": changed,
                "layout": events["layout"],
                "early": events["early"],
                "assigned": events["assigned"],
                "suppressed": events["suppressed"],
                "stale": reader["matrix"]["mismatches"]
                if reader
                else record["alignment"]["mismatches"],
                "syncs": len(raw["alignment"]["sync"]),
                **{
                    k: raw["sustained"][k] - t["reverse"][k]
                    for k in ("preparations", "paints", "uploads")
                },
            }
            result = {
                "cadence": data["cadence"],
                "ordering": data["ordering"],
                "counts": counts,
                "layoutsPerChange": counts["layout"] / changed,
                "status": record["status"],
                "feedback": len(data["feedback"]) if session["native"] else None,
                "skippedRefreshes": sum(
                    max(0, r["step"] - 1)
                    for r in rows
                    if r["category"] != "missingFeedback"
                ),
                "presentation": comparison_summary(rows),
                "categories": data["summary"],
            }
            if reader:
                result.update(
                    reader=reader,
                    scale=meta["dpr"],
                    intervals=rows,
                    frames=data["frames"],
                    revisions=raw["alignment"]["ticks"],
                )
            processes[label] = result
            groups[group].append(result)
            intervals[group].extend(rows)
        check(runs == expected, "measurement count")
    aggregates = {}
    for group, runs in groups.items():
        rows = intervals[group]
        totals = Counter()
        for item in runs:
            totals.update(item["counts"])
        aggregates[group] = {
            "processes": len(runs),
            "cadence": Counter(r["cadence"]["classification"] for r in runs),
            "secondBeforeAdvanceAndPublication": sum(
                r["ordering"][0]["secondBeforeAdvanceAndPublication"] for r in runs
            ),
            "status": Counter(r["status"] for r in runs),
            "motionEvents": sum(
                (
                    Counter(r["reader"]["motion"]["events"])
                    for r in runs
                    if "reader" in r
                ),
                Counter(),
            ),
            "matrixStates": sum(
                (
                    Counter(r["reader"]["matrix"]["states"])
                    for r in runs
                    if "reader" in r
                ),
                Counter(),
            ),
            "counts": totals,
            "layoutsPerChange": totals["layout"] / totals["changedTicks"],
            "skippedRefreshes": sum(r["skippedRefreshes"] for r in runs),
            "presentation": comparison_summary(rows),
            "categories": {
                c: summary([r for r in rows if r["category"] == c])
                for c in {r["category"] for r in rows}
            },
        }
    return {"processes": processes, "groups": aggregates}


if __name__ == "__main__":
    check(sys.argv[1].isidentifier(), "output name")
    analyze(BASE / sys.argv[1])
