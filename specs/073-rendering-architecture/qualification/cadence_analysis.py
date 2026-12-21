"""M5.10 offline analysis of the four complete retained native sessions."""

import json
import sys
from collections import Counter, defaultdict
from itertools import pairwise

from acceptance import ROOT, check
from diagnose import OUTPUT, replay
from presentation import correlate_presentations, ranks, summary
from updates import timeline

SESSIONS = {
    "alignment-01": 20,
    "alignment-phase-01": 40,
    "alignment-timing-01": 30,
    "reader-01": 20,
}
ONSETS = {
    "alignment-phase-01/skipfirst": [1294],
    "alignment-phase-01/suppress": [1464],
    "alignment-phase-01/firstonly": [1467],
    "reader-01/every": [5, 1243],
    "reader-01/control": [1424],
}


def signals(events, frame):
    """Count only events visible before the next animation advance."""
    delivery = [i for i, e in enumerate(events) if e[1] == "delivery"]
    check(bool(delivery), "missing delivery")
    first = delivery[0]
    after = events[first + 1 :]
    publication = next((e for e in after if e[1] == "publication"), None)
    names = {e[1] for e in events}
    flags = {
        "setterPending": events[0][3],
        "early": "early" in names,
        "explicit": "explicit" in names,
        "assigned": "assigned" in names,
        "suppressed": "suppressed" in names,
        "alignment": "alignment" in names,
        "priorPublication": any(e[1] == "publication" for e in events[:first]),
        "secondDelivery": len(delivery) > 1,
    }
    if "opportunity" in names:
        flags["eligiblePublication"] = any(
            e[1] == "opportunity" and e[2] for e in after
        )
        flags["deferredPublication"] = any(e[1] == "defer" for e in after)
        flags["eligibleBeforeSecond"] = len(delivery) > 1 and any(
            e[1] == "opportunity" and e[2] for e in events[first + 1 : delivery[1]]
        )
    if publication:
        ns = publication[0]
        returned = next(
            (
                e
                for e in after[after.index(publication) + 1 :]
                if e[1] == "surfaceReturn"
            ),
            None,
        )
        if returned and not publication[3] and returned[3]:
            flags["publicationRaised"] = True
            flags["raisedBeforeSubmission"] = returned[0] < frame["submissionNs"]
            flags["raisedLead50us"] = frame["submissionNs"] - returned[0] >= 50_000
            flags["raisedSwapLead150us"] = frame["swapNs"] - returned[0] >= 150_000
        flags.update(
            publication=True,
            publicationPending=publication[3],
            publicationBeforeSubmission=ns < frame["submissionNs"],
            publicationBeforeSwap=ns < frame["swapNs"],
            publicationBeforeReturn=ns < frame["returnNs"],
        )
        if len(delivery) > 1:
            flags["publicationBeforeSecond"] = ns < events[delivery[1]][0]
    if len(delivery) > 1:
        flags["secondBeforeSwap"] = events[delivery[1]][0] < frame["swapNs"]
    return [k for k, v in flags.items() if v]


def transitions(trace):
    frames, events = trace["frames"], trace["events"]
    ticks = [f for f in frames if f["tick"]]
    setters = [i for i, e in enumerate(events) if e[1] == "setter"]
    check(len(setters) == len(ticks), "setter count")
    counts = defaultdict(Counter)
    window = None
    for i, (a, b) in enumerate(pairwise(ticks)):
        delta = b["serial"] - a["serial"]
        check(delta in (1, 2), "unexpected cadence")
        start, end = setters[i : i + 2]
        gui = [e for e in events[start:end] if e[0] < b["advanceNs"]]
        flags = signals(gui, a)
        if delta == 1:
            group = "ordinary"
        elif window is None:
            group = "mixedStart" if i else "persistentStart"
            lo = ticks[max(0, i - 10)]
            hi = ticks[min(len(ticks) - 1, i + 10)]
            renders = frames[lo["serial"] : hi["serial"] + 1]
            first = lo["eventRange"][0]
            window = {
                "tick": a["tick"],
                "signals": flags,
                "extra": a["serial"] + 1,
                "renders": renders,
                "eventOffset": first,
                "events": events[first : hi["eventRange"][1]],
            }
        else:
            group = "continuing"
        counts[group].update(["total", *flags])
    return {"counts": counts, "window": window}


def intervals(data):
    shown = data["frames"]
    rows = data["intervals"]
    check(not data["feedback"] and bool(rows), "incomplete feedback")
    for i, row in enumerate(rows, 1):
        a, b = shown[i - 1 : i + 1]
        check(
            row["category"] != "ambiguous" and b["period"] > 0, "invalid presentation"
        )
        metrics = row["metrics"]
        metrics.update(
            gui=b["syncStartNs"] - b["advanceNs"],
            submissionExcess=metrics["interval"] - b["period"],
        )
        row["generation"] = {
            k: b[k] - a[k]
            for k in ("requested", "published", "composed", "paintedPublication")
        }
        row["context"] = list(range(max(0, i - 5), min(len(shown), i + 6)))
        row["nextStep"] = rows[i]["step"] if i < len(rows) else "edge"
        row["conditions"] = []
        for label, key, half_periods in (
            ("lateSubmission", "submissionNsFromPrevious", -1),
            ("lateSwap", "swapNsFromPrevious", -1),
            ("longSpacing", "submissionExcess", 1),
        ):
            if 2 * metrics[key] >= half_periods * b["period"]:
                row["conditions"].append(label)
        if i > 1:
            prior = rows[i - 2]
            if prior["step"] > 1:
                row["conditions"].append("priorSkip")
            if prior["metrics"]["remaining"] >= a["period"]:
                row["conditions"].append("priorLongRemaining")
    # Interval j ends at presentation j+1. Never wrap at the process edges.
    for index, row in enumerate(rows):
        row["neighbors"] = {
            str(j - index): rows[j]["step"]
            for j in range(max(0, index - 5), min(len(rows), index + 6))
            if j != index
        }
    ordinary = [r for r in rows if r["step"] == 1]
    if ordinary:
        for key in (
            "submissionNsFromPrevious",
            "swapNsFromPrevious",
            "currentSwap",
            "gui",
            "sync",
            "render",
            "submissionExcess",
        ):
            threshold = ranks([r["metrics"][key] for r in ordinary])[1]
            for i, row in enumerate(rows):
                if row["metrics"][key] > threshold:
                    row["conditions"].append(key + "AboveP95")
                    if i + 1 < len(rows):
                        rows[i + 1]["conditions"].append("prior-" + key + "AboveP95")
    return rows


def profiles(rows):
    categories = defaultdict(list)
    for row in rows:
        categories[row["category"]].append(row)
    result = {}
    for category, items in categories.items():
        stats = summary(items)
        stats.update(
            conditions=Counter(c for r in items for c in r["conditions"]),
            neighbors={
                str(offset): Counter(
                    str(r["neighbors"].get(str(offset), "edge")) for r in items
                )
                for offset in range(-5, 6)
                if offset
            },
            nextStep=Counter(str(r["nextStep"]) for r in items),
            activity=Counter((r["publication"] + "/" + r["alignment"]) for r in items),
            generation={
                k: Counter(r["generation"][k] for r in items)
                for k in items[0]["generation"]
            },
        )
        result[category] = stats
    return result


def analyze():
    totals = Counter()
    starts = defaultdict(list)
    processes = {}
    pools = defaultdict(list)
    comparisons = defaultdict(Counter)
    for session, expected in SESSIONS.items():
        root = OUTPUT / session
        report = replay(root)
        check(report["native"] and report["status"] == "complete", "session")
        runs = 0
        for key, record in sorted(report["attempts"].items()):
            stage, _, policy = key.split("-A-")[1].partition("-")
            if not stage.isdigit():
                continue
            runs += 1
            label = session + "/" + key
            group = session + "/" + policy
            raw = json.loads((root / key / "stdout").read_text().splitlines()[2])
            trace = timeline(raw, record["startup"]["boundariesNs"])
            data = correlate_presentations(raw, trace, label)
            mode = data["cadence"]["classification"]
            totals[mode] += 1
            rows = intervals(data)
            item = transitions(trace)
            item.update(cadence=data["cadence"], status=record["status"])
            processes[label] = item
            for kind, counts in item["counts"].items():
                comparisons[kind].update(counts)
                comparisons[group + "/" + mode + "/" + kind].update(counts)
            if mode == "mixed":
                starts[group].append(item["window"]["tick"])
            if group == "reader-01/every":
                misses = sum(not r["withinTwo"] for r in rows)
                totals["C misses"] += misses
                if mode == "uninterrupted":
                    totals["C uninterrupted misses"] += misses
            if mode == "uninterrupted":
                item.update(
                    categories=profiles(rows),
                    intervals=rows,
                    presentations=[
                        {
                            k: f[k]
                            for k in (
                                "tick",
                                "seq",
                                "P",
                                "period",
                                "submissionNs",
                                "swapNs",
                                "composed",
                            )
                        }
                        for f in data["frames"]
                    ],
                )
                for pool in ("all", group, record["status"]):
                    pools[pool].extend(rows)
        check(runs == expected, "session size")
    check({k: sorted(v) for k, v in starts.items()} == ONSETS, "mixed transitions")
    check(
        totals
        == {
            "uninterrupted": 76,
            "persistently alternating": 28,
            "mixed": 6,
            "C misses": 500,
            "C uninterrupted misses": 129,
        },
        "retained baseline",
    )
    return {
        "totals": totals,
        "comparisons": comparisons,
        "processes": processes,
        "profiles": {k: profiles(v) for k, v in pools.items()},
    }


if __name__ == "__main__":
    check(len(sys.argv) == 2 and sys.argv[1].isidentifier(), "expected output name")
    out = ROOT / "build/m510"
    out.mkdir(exist_ok=True)
    result = analyze()
    with (out / (sys.argv[1] + ".json")).open("x") as stream:
        json.dump(result, stream, sort_keys=True, separators=(",", ":"))
