"""Replay the no-mapping A/A and A/S controls in their assigned order."""

import json
import sys
from statistics import median

from m527 import check

from .analysis import LIMITS, PERIOD, WINDOWS, arm, difference, row, screen
from .schedule import schedule

COMPARISONS = ("A/A", "A/S")
ROLES = ("reference", "candidate")
HISTORICAL = 12.98


def order():
    for block in range(25):
        comparisons = (0, 1) if block % 2 else (1, 0)
        roles = (1, 0) if block % 4 in (2, 3) else (0, 1)
        for comparison in comparisons:
            for candidate in roles:
                yield block, comparison, candidate


def read_arms(lines, targets):
    lines = iter(lines)
    check(row(lines) == targets, "schedule mismatch")
    children = set()
    previous = 0
    arms = []
    for block, comparison, candidate in order():
        check(row(lines) == [block, comparison, candidate], "assigned role")
        expected = (block, 0, comparison * candidate)
        record, previous = arm(lines, expected, targets, previous, children)
        record.update(comparison=COMPARISONS[comparison], role=ROLES[candidate])
        for phase in record["phases"].values():
            phase["childUs"] = phase["childUserUs"] + phase["childSystemUs"]
            phase["observerUs"] = phase["observerUserUs"] + phase["observerSystemUs"]
        arms.append(record)
    check(next(lines, None) is None, "extra evidence")
    return arms


def distribution(values):
    ordered = sorted(values)
    return {
        "min": ordered[0],
        "median": median(ordered),
        "p95": ordered[(95 * len(values) - 1) // 100],
        "max": ordered[-1],
    }


def describe(pairs, baseline):
    result = {
        "count": len(pairs),
        "stats": {name: distribution([p[name] for p in pairs]) for name in pairs[0]},
    }
    typical, individual = LIMITS["cpuPercent"]
    result["above5"] = sum(p["cpuPercent"] > typical for p in pairs)
    result["above10"] = sum(p["cpuPercent"] > individual for p in pairs)
    if baseline:
        result["atLeastHistorical"] = sum(
            p["absolutePercent"] >= HISTORICAL for p in pairs
        )
        result["absoluteAbove10"] = sum(
            p["absolutePercent"] > individual for p in pairs
        )
    return result


def paired(reference, candidate):
    delta = difference(reference, candidate)
    ms = delta["cpuUs"] / 1000
    delta.update(cpuMs=ms, absoluteMs=abs(ms), absolutePercent=abs(delta["cpuPercent"]))
    return delta


def analyze(records, window, baseline):
    pairs = []
    grouped = {role: [] for role in ROLES}
    for first, second in zip(records[::2], records[1::2], strict=True):
        phases = {a["role"]: a["phases"][window] for a in (first, second)}
        delta = paired(**phases)
        pairs.append(delta)
        grouped[first["role"]].append(delta)
    result = describe(pairs, baseline)
    result["failed"] = screen(pairs)["failed"]
    if baseline and result["absoluteAbove10"]:
        result["failed"].append("absolutePercent")
    result["pairs"] = [
        {"block": first["round"], "first": first["role"], **delta}
        for first, delta in zip(records[::2], pairs, strict=True)
    ]
    result["byFirstRole"] = {
        role: describe(group, baseline) for role, group in grouped.items()
    }
    result["byArrangement"] = {
        str(i + 1): describe(pairs[i::4], baseline) for i in range(4)
    }
    return result


def comparison(records, window, baseline=True):
    result = analyze(records, window, baseline)
    pairs = result["pairs"]
    # Drop identity fields before computing distributions for each group.
    values = [{key: pair[key] for key in result["stats"]} for pair in pairs]
    result["byEightBlocks"] = [
        describe(values[i : i + 8], baseline) for i in range(0, 24, 8)
    ]
    result["byPairPosition"] = {
        position: describe(values[offset::2], baseline)
        for offset, position in enumerate(
            ("first", "second")
            if records[0]["comparison"] == "A/A"
            else ("second", "first")
        )
    }
    for field in ("cpuPercent", "absolutePercent"):
        result[field + "BlocksAbove"] = {
            str(limit): [p["block"] for p in pairs if p[field] > limit]
            for limit in (*LIMITS["cpuPercent"], HISTORICAL)
        }
        result[field + "CountsAbove"] = {
            limit: len(blocks)
            for limit, blocks in result[field + "BlocksAbove"].items()
        }
    for p in pairs:
        p["outliers"] = [key for key, (_, limit) in LIMITS.items() if p[key] > limit]
        if baseline and p["absolutePercent"] > LIMITS["cpuPercent"][1]:
            p["outliers"].append("absolutePercent")
    return result


def repeat_comparison(records, window, baseline):
    result = comparison(records, window, baseline)
    for pair, first, second in zip(
        result["pairs"], records[::2], records[1::2], strict=True
    ):
        phases = {a["role"]: a["phases"][window] for a in (first, second)}
        pair["contributionsUs"] = {
            key: phases["candidate"][key] - phases["reference"][key]
            for key in ("childUserUs", "childSystemUs", "observerUs")
        }
    return result


def summarize(lines, targets, *, repeat=False):
    arms = read_arms(lines, targets)
    if repeat:
        for record in arms:
            for name in ("warmup", "measured"):
                phase = record["phases"][name]
                phase["childUsPerUpdate"] = phase["childUs"] / phase["updates"]
    compare = repeat_comparison if repeat else analyze
    results = {}
    for name in COMPARISONS:
        records = [a for a in arms if a["round"] and a["comparison"] == name]
        result = {w: compare(records, w, name == "A/A") for w in WINDOWS}
        result["pass"] = all(not result[w]["failed"] for w in WINDOWS)
        results[name] = result
    contrasts = {}
    for window in WINDOWS:
        aa, selective = (results[name][window]["pairs"] for name in COMPARISONS)
        points = [
            s["cpuPercent"] - a["cpuPercent"]
            for a, s in zip(aa, selective, strict=True)
        ]
        contrasts[window] = {
            **distribution(points),
            "positive": sum(v > 0 for v in points),
            "byBlock": points,
        }
    if not results["A/A"]["pass"]:
        decision = "investigate baseline stability and repeatability first"
        if not results["A/S"]["pass"]:
            decision += "; selective overhead unresolved"
    elif not results["A/S"]["pass"]:
        decision = "isolate ptrace attachment, seccomp and synchronization costs"
    else:
        decision = "repeat sparse and moderate qualification with matched controls"
    return {
        "arms": arms,
        "comparisons": results,
        "selectiveMinusBaselinePoints": contrasts,
        "periodNs": PERIOD,
        "historicalPercent": HISTORICAL,
        "decision": decision,
    }


if __name__ == "__main__":
    try:
        if sys.argv[1:] not in ([], ["--repeat"]):
            sys.exit("usage: matched.py [--repeat]")
        report = summarize(sys.stdin, schedule(), repeat=bool(sys.argv[1:]))
        print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
    except (ValueError, OverflowError, OSError) as error:
        sys.exit(f"inconclusive: {error}")
