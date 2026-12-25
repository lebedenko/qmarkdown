"""Replay split thread clocks without changing the stability screens."""

import json
import sys

from m527 import check

from . import stability
from .matched import ROLES, distribution
from .schedule import schedule

REGIONS = ("recurrenceNs", "syscallRegionNs")
COMPONENTS = (*REGIONS, "residualNs", "observerNs")


def totals(phases):
    total = phases["total"]
    for key in (*REGIONS, "workNs", "sumDelayNs", "between", "during"):
        total[key] = sum(phases[w][key] for w in stability.MOTION)
    # Startup and teardown have no sampled work.
    total["residualNs"] = total["childUs"] * 1000 - total["workNs"]
    for w in (*stability.MOTION, "total"):
        p = phases[w]
        p["observerNs"] = p["observerUs"] * 1000
        check(p["residualNs"] >= -2000, "work exceeds child CPU")
        check(sum(p[k] for k in COMPONENTS) == p["combinedUs"] * 1000, "component sum")
        for key in REGIONS:
            p[key + "PerUpdate"] = p[key] / p["updates"]


def contributions(pair, phases):
    pair["combinedUs"] = {role: phases[role]["combinedUs"] for role in ROLES}
    if "recurrenceNs" not in phases["reference"]:
        return
    pair["componentsNs"] = {
        role: {k: phases[role][k] for k in COMPONENTS} for role in ROLES
    }
    delta = {k: phases["candidate"][k] - phases["reference"][k] for k in COMPONENTS}
    check(sum(delta.values()) == pair["cpuUs"] * 1000, "pair reconciliation")
    pair["differenceNs"] = delta
    largest = max(map(abs, delta.values()))
    pair["largestAbsoluteContributors"] = [
        k for k, v in delta.items() if largest and abs(v) == largest
    ]


def extremes(arms):
    points = [
        {"block": a["round"], "role": a["role"], **p}
        for a in arms
        for p in a["intervals"]
    ]
    return {
        key: {
            "fastest": min(points, key=lambda p: p[key]),
            "slowest": max(points, key=lambda p: p[key]),
        }
        for key in (
            "workNsPerUpdate",
            "recurrenceNsPerUpdate",
            "syscallRegionNsPerUpdate",
        )
    }


def summarize(lines, targets):
    report = stability.summarize(lines, targets, split=True)
    for a in report["arms"]:
        if "intervals" in a:
            totals(a["phases"])
    for control, result in report["comparisons"].items():
        records = [
            a for a in report["arms"] if a["round"] and a["comparison"] == control
        ]
        for window in stability.WINDOWS:
            stats = result[window]
            pairs = stats["pairs"]
            for pair, first, second in zip(
                pairs, records[::2], records[1::2], strict=True
            ):
                contributions(
                    pair, {a["role"]: a["phases"][window] for a in (first, second)}
                )
            for key in ("cpuPercent", "cpuUs"):
                stats[key + "Extremes"] = {
                    "increase": max(
                        (p for p in pairs if p[key] > 0),
                        key=lambda p: p[key],
                        default=None,
                    ),
                    "decrease": min(
                        (p for p in pairs if p[key] < 0),
                        key=lambda p: p[key],
                        default=None,
                    ),
                }
        if control == "D/D":
            result["intervalExtremes"] = extremes(records)
            result["componentsByPhase"] = {
                w: {
                    k: distribution([a["phases"][w][k] for a in records])
                    for k in (
                        *COMPONENTS,
                        "workNs",
                        "sumDelayNs",
                        "recurrenceNsPerUpdate",
                        "syscallRegionNsPerUpdate",
                    )
                }
                for w in (*stability.MOTION, "total")
            }
    return report


if __name__ == "__main__":
    try:
        print(
            json.dumps(
                summarize(sys.stdin, schedule()),
                indent=2,
                sort_keys=True,
                allow_nan=False,
            )
        )
    except (ValueError, OverflowError, OSError) as error:
        sys.exit(f"inconclusive: {error}")
