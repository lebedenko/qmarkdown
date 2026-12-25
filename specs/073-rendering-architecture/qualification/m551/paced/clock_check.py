"""Replay one terminated thread-clock diagnostic, including a failed prefix."""

import json
import sys
from itertools import pairwise

from m527 import check

from . import analysis, decomposition, stability
from .matched import distribution
from .schedule import SECOND, schedule


def calibration(values):
    check(1 <= len(values) <= 100000, "reading count")
    positive = []
    equal = run = longest = regressions = 0
    for index, (a, b) in enumerate(pairwise(values), 2):
        if b < a:
            check(index == len(values), "continued after regression")
            regressions += 1
        if b == a:
            equal += 1
            run += 1
            longest = max(longest, run + 1)
        else:
            run = 0
        if b > a:
            positive.append(b - a)
    check(regressions or len(values) == 100000, "short calibration")
    return {
        "readings": len(values),
        "equalPairs": equal,
        "longestEqualReadings": longest,
        "regressions": regressions,
        "positiveCount": len(positive),
        "positiveIncrementNs": distribution(positive) if positive else None,
    }


def failure(lines, header, targets, allowed, child):
    pid, count, phase, origin = analysis.row(
        iter([header.removeprefix("invalid-midpoint ")])
    )
    check(pid > 1 and pid != child and 1 <= count <= len(targets), "failed child")
    check(phase == (2 if targets[count - 1] < 2 * SECOND else 3), "failure phase")
    bounds = [analysis.row(lines) for _ in range(phase)]
    check(all(len(b) == 2 for b in bounds), "phase bounds")
    check(0 < bounds[0][0] <= origin, "ready clock")
    for (start, low), (end, high) in pairwise(bounds):
        check(start < end and low <= high, "phase accounting")
    if phase == 3:
        check(bounds[1][0] >= origin + 2 * SECOND, "warmup boundary")

    previous_end = previous_cpu = 0
    work = [0, 0]
    for index, target in enumerate(targets[:count], 1):
        actual, before, start, cpu, mid, finish, end, after = analysis.row(lines)
        window = int(target >= 2 * SECOND)
        ready, low = bounds[window]
        stop, high = bounds[window + 1]
        check(before in allowed and after in allowed, "CPU outside affinity")
        check(target <= actual and previous_end <= actual <= start < end, "work clock")
        check(ready <= origin + actual and origin + end <= stop, "phase clock")
        check(max(previous_cpu, low) <= cpu <= high + 2000, "thread start")
        recurrence, calls = mid - cpu, finish - mid
        violations = [
            region + (" tie" if delta == 0 else " regression")
            for region, delta in (
                ("Recurrence-region", recurrence),
                ("System-call-region", calls),
            )
            if delta <= 0
        ]
        check(bool(violations) == (index == count), "failure index")
        if min(recurrence, calls) >= 0:
            work[window] += finish - cpu
            check(
                finish <= high + 2000 and work[window] <= high - low + 2000, "phase CPU"
            )
            check(finish - cpu <= end - start, "elapsed CPU")
        previous_end, previous_cpu = end, finish
    return {
        "classification": violations[0]
        if len(violations) == 1
        else "Combined clock failure",
        "violations": violations,
        "pid": pid,
        "update": count,
        "phase": stability.MOTION[window],
        "originNs": origin,
        "scheduledNs": target,
        "actualNs": actual,
        "startNs": start,
        "endNs": end,
        "elapsedNs": end - start,
        "threadNs": [cpu, mid, finish],
        "recurrenceNs": recurrence,
        "syscallRegionNs": calls,
        "cpus": [before, after],
    }


def summarize(lines, targets):
    lines = iter(lines)
    check(analysis.row(lines) == targets, "schedule mismatch")
    ids = analysis.row(lines)
    check(ids and ids == sorted(set(ids)) and ids[-1] < 1024, "affinity")
    child, cpu, wall = analysis.row(lines)
    check(child > 1 and min(cpu, wall) > 0, "calibration metadata")
    stats = calibration(analysis.row(lines))
    stats.update(pid=child, threadResolutionNs=cpu, monotonicResolutionNs=wall)
    report = {"calibration": stats, "affinity": ids}
    marker = next(lines, "")
    if stats["regressions"]:
        check(marker == "calibration-regression\n", "missing regression marker")
        report["status"] = "calibration-regression"
    elif marker.startswith("invalid-midpoint "):
        report["failure"] = failure(lines, marker, targets, set(ids), child)
        check(next(lines, "") == "failed\n", "unterminated failure")
        report["status"] = "failed"
    else:
        check(marker == "paced\n", "missing paced child")
        clocks = {}
        arm, _ = analysis.arm(lines, (0, 0, 0), targets, 0, {child}, clocks=clocks)
        phases = arm["phases"]
        for phase in phases.values():
            phase["childUs"] = phase["childUserUs"] + phase["childSystemUs"]
            phase["observerUs"] = phase["combinedUs"] - phase["childUs"]
        arm.update(
            stability.diagnostics(lines, targets, clocks, set(ids), phases, split=True)
        )
        decomposition.totals(phases)
        check(next(lines, "") == "complete\n", "unterminated arm")
        report.update(status="complete", arm=arm)
    check(next(lines, None) is None, "extra evidence")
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
        sys.exit(f"Inconclusive instrumentation: {error}")
