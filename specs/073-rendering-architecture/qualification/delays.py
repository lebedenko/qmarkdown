"""M5.13 offline replay. Never join intervals across process boundaries."""

import hashlib
import json
from collections import Counter, defaultdict

from acceptance import check
from cadence_analysis import intervals
from diagnose import OUTPUT, replay
from presentation import process, ranks

REPORTS = {
    "reader-01": "c7797ba22f3f88b52544eb75680a50800962adbb1595ee3ad6ae60ec3c1ca40a",
    "publication-01": "a38c8ffd0d9c698f91b622ed842790ece487081f212aaa032d6db41debf32ffb",
    "publication-02": "8a0935b54a07c4fa02da8478b5dfac82407920b188def3cac1bd441e4883ffdd",
}
SECOND = 10**9


def describe(rows):
    return {
        "count": len(rows),
        "categories": Counter(r["category"] for r in rows),
        "skipped": sum(r["step"] - 1 for r in rows),
        "withinFast": sum(r["withinFast"] for r in rows),
        "withinTwo": sum(r["withinTwo"] for r in rows),
        "first": Counter(r["first"] for r in rows if r["step"] > 1),
        "misses": Counter(r["first"] for r in rows if not r["withinTwo"]),
        "recovery": Counter(r["recovery"] for r in rows if r["step"] > 1),
    }


def distribution(rows):
    return {
        **describe(rows),
        "occupancyPhase": Counter(str(r["match"]) for r in rows),
        "ns": {k: ranks([r["ns"][k] for r in rows]) for k in rows[0]["ns"]},
    }


def profile(rows):
    return {
        **describe(rows),
        "byCategory": {
            c: distribution([r for r in rows if r["category"] == c])
            for c in sorted({r["category"] for r in rows})
        },
    }


def recurrence(rows, skip):
    result = []
    for lag in range(1, 13):
        following = [b for a, b in zip(rows, rows[lag:]) if (a["step"] > 1) == skip]
        result.append([sum(b["step"] > 1 for b in following), len(following)])
    return result


def match(row, period):
    phase = row["metrics"].get("submissionNsPhase")
    return (
        None
        if phase is None
        else [row["outstanding"]["submissionNs"], 16 * (phase % period) // period]
    )


def investigate(data, start):
    rows = intervals(data)
    controls = defaultdict(list)
    windows = [[] for _ in range(5)]
    for i, (r, b) in enumerate(zip(rows, data["frames"][1:], strict=True)):
        m = r["metrics"]
        period = b["period"]
        window = (b["submissionNs"] - start) // SECOND
        check(
            0 <= window < 5 and r["category"] != "missingFeedback", "measurement window"
        )
        r.update(
            match=match(r, period),
            phaseNs=m.get("submissionNsPhase"),
            occupancy=r["outstanding"]["submissionNs"],
            deltaSerial=r["delta"],
            window=window,
            period=period,
            ns={
                k: m[k]
                for k in (
                    "gap",
                    "currentSwap",
                    "remaining",
                    "latency",
                    "swapChange",
                    "remainingChange",
                    "submissionNsFromPrevious",
                    "swapNsFromPrevious",
                )
            },
        )
        r["ns"].update(spacing=m["interval"], spacingExcess=m["submissionExcess"])
        if i >= 4 and rows[i - 4]["step"] > 1:
            r["conditions"].append("skipFourBack")
        if r["outstanding"]["submissionNs"] >= 2:
            r["conditions"].append("twoOutstanding")
        if r["step"] == 1 and r["match"] is not None:
            controls[tuple(r["match"])].append(i)
        windows[window].append(r)
    skips = [r for r in rows if r["step"] > 1]
    for r in skips:
        r["controls"] = controls.get(tuple(r["match"] or []), [])
    matched = sorted({i for r in skips for i in r["controls"]})
    warnings = {}
    for signal in sorted(
        {
            "skipFourBack",
            "twoOutstanding",
            "lateSubmission",
            "lateSwap",
            "longSpacing",
            "priorSkip",
            "priorLongRemaining",
        }
        | {s for r in rows for s in r["conditions"]}
    ):
        examples = [
            i
            for i, r in enumerate(rows)
            if r["step"] == 1 and signal in r["conditions"]
        ]
        absent = [
            i
            for i, r in enumerate(rows)
            if r["step"] > 1 and signal not in r["conditions"]
        ]
        warnings[signal] = {"ordinaryWith": examples, "skipsWithout": absent}
    return {
        "summary": profile(rows),
        "windows": list(map(describe, windows)),
        "recurrence": {
            "skip": recurrence(rows, True),
            "ordinary": recurrence(rows, False),
        },
        "matched": profile([rows[i] for i in matched]),
        "matchedSkips": profile([r for r in skips if r["controls"]]),
        "warnings": warnings,
        "ordinary": len(rows) - len(skips),
        "intervals": [
            {
                k: r[k]
                for k in (
                    "step",
                    "category",
                    "first",
                    "period",
                    "ns",
                    "match",
                    "phaseNs",
                    "occupancy",
                    "deltaSerial",
                    "window",
                    "recovery",
                    "withinFast",
                    "withinTwo",
                    "neighbors",
                    "conditions",
                    "controls",
                )
                if k in r
            }
            for r in rows
        ],
    }


def analyze():
    processes = {}
    groups = defaultdict(list)
    seen = set()
    for session, digest in REPORTS.items():
        root = OUTPUT / session
        check(
            hashlib.sha256((root / "report.json").read_bytes()).hexdigest() == digest,
            "session identity",
        )
        report = replay(root)
        check(report["native"] and report["status"] == "complete", "incomplete session")
        counts = Counter()
        for key, record in sorted(report["attempts"].items()):
            stage, _, variant = key.split("-A-")[1].partition("-")
            if not stage.isdigit() or variant == "control":
                continue
            check(record["sha256"] not in seen, "duplicate evidence")
            seen.add(record["sha256"])
            policy = {"every": "C", "coalesced": "D"}[variant]
            label = session + "/" + key
            raw = json.loads((root / key / "stdout").read_text().splitlines()[2])
            data = process(raw, record, label)
            mode = data["cadence"]["classification"]
            counts[mode] += 1
            startup = raw["startup"]
            item = investigate(data, startup["motionNs"] + startup["warmupNs"])
            summary = item["summary"]
            passed = (
                100 * summary["withinFast"] >= 95 * len(item["intervals"])
                and 100 * summary["withinTwo"] >= 99 * len(item["intervals"])
                and max(r["ns"]["gap"] for r in item["intervals"]) <= 100_000_000
            )
            processes[label] = dict(policy=policy, mode=mode, passed=passed, **item)
            for group in (session, session + "/" + policy):
                groups[group + "/" + mode].extend(item["intervals"])
        check(
            counts == {"uninterrupted": 8, "mixed": 2}
            if session == "reader-01"
            else counts == {"uninterrupted": 19, "mixed": 1},
            "cadence totals",
        )
    return {
        "reports": REPORTS,
        "processes": processes,
        "groups": {k: profile(v) for k, v in groups.items()},
    }


if __name__ == "__main__":
    print(json.dumps(analyze(), sort_keys=True, separators=(",", ":")))
