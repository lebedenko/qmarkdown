"""Offline replay of the unrestricted A/A and sampled D/D experiment."""

import json
import sys
from collections import defaultdict
from itertools import pairwise
from statistics import median
from typing import NamedTuple

from m527 import check

from .analysis import LIMITS, PERIOD, WINDOWS, arm, row
from .matched import HISTORICAL, ROLES, comparison, distribution, order
from .schedule import SECOND, schedule

CONTROLS = ("A/A", "D/D")
INTERVAL = SECOND // 4
MOTION = ("warmup", "measured")


class Update(NamedTuple):
    target: int
    lateness: int
    before: int
    after: int
    cpu: int
    elapsed: int
    between: bool
    recurrence: int | None = None


def switches(lines, phases):
    counts = [row(lines) for _ in range(5)]
    check(counts[0] == [0, 0], "switch origin")
    for name, (start, end) in zip(
        ("startup", *MOTION, "teardown"), pairwise(counts), strict=True
    ):
        voluntary, involuntary = [b - a for a, b in zip(start, end, strict=True)]
        check(min(voluntary, involuntary) >= 0, "switch regression")
        phases[name].update(voluntary=voluntary, involuntary=involuntary)
    phases["total"].update(voluntary=counts[-1][0], involuntary=counts[-1][1])


def samples(lines, targets, clocks, allowed, phases, *, split=False):
    ready = phases["startup"]["childUs"] * 1000
    warm = ready + phases["warmup"]["childUs"] * 1000
    end_cpu = warm + phases["measured"]["childUs"] * 1000
    previous = None
    last_end = last_cpu = 0
    for target, actual in zip(targets, clocks["actual"], strict=True):
        if split:
            before, start, cpu_start, midpoint, cpu_end, end, after = row(lines)
            check(cpu_start < midpoint < cpu_end, "thread midpoint")
        else:
            before, start, cpu_start, cpu_end, end, after = row(lines)
        phase = "warmup" if target < 2 * SECOND else "measured"
        check(before in allowed and after in allowed, "CPU outside affinity")
        check(last_end <= actual <= start < end <= clocks[phase], "work clock")
        low, high = (ready, warm) if phase == "warmup" else (warm, end_cpu)
        check(max(last_cpu, low) <= cpu_start < cpu_end <= high + 2000, "thread clock")
        check(cpu_end - cpu_start <= end - start, "CPU exceeds work duration")
        yield Update(
            target,
            actual - target,
            before,
            after,
            cpu_end - cpu_start,
            end - start,
            previous is not None and previous != before,
            midpoint - cpu_start if split else None,
        )
        previous, last_end, last_cpu = after, end, cpu_end


def interval(updates):
    cost = sum(u.cpu for u in updates)
    delays = [u.elapsed - u.cpu for u in updates]
    return {
        "startNs": updates[0].target // INTERVAL * INTERVAL,
        "updates": len(updates),
        "workNs": cost,
        "workNsPerUpdate": cost / len(updates),
        "cpuNs": distribution([u.cpu for u in updates]),
        "elapsedNs": distribution([u.elapsed for u in updates]),
        "lateNs": distribution([u.lateness for u in updates]),
        "delayNs": distribution(delays),
        "sumDelayNs": sum(delays),
        "cpus": sorted({cpu for u in updates for cpu in (u.before, u.after)}),
        "between": sum(u.between for u in updates),
        "during": sum(u.before != u.after for u in updates),
    }


def components(point, updates):
    check(len(updates) == point["updates"], "phase count")
    for name, values in (
        ("recurrence", [u.recurrence for u in updates]),
        ("syscallRegion", [u.cpu - u.recurrence for u in updates]),
    ):
        point[name + "Ns"] = sum(values)
        point[name + "NsPerUpdate"] = sum(values) / len(values)
        point[name + "DistributionNs"] = distribution(values)


def grouped_costs(groups):
    return {
        key: {"count": len(values), **distribution(values)}
        for key, values in groups.items()
    }


def diagnostics(lines, targets, clocks, allowed, phases, pooled=None, *, split=False):
    switches(lines, phases)
    buckets = [[] for _ in range(28)]
    by_cpu = defaultdict(list)
    for u in samples(lines, targets, clocks, allowed, phases, split=split):
        buckets[u.target // INTERVAL].append(u)
        # Keep work with different endpoints out of single-CPU estimates.
        key = str(u.before) if u.before == u.after else "changed"
        by_cpu[key].append(u.cpu)
    if pooled is not None:
        for key, values in by_cpu.items():
            pooled[key].extend(values)
    check(all(buckets), "empty scheduled interval")
    intervals = [interval(group) for group in buckets]
    if split:
        for point, group in zip(intervals, buckets, strict=True):
            components(point, group)
    for name, points, groups in zip(
        MOTION, (intervals[:8], intervals[8:]), (buckets[:8], buckets[8:]), strict=True
    ):
        phase = phases[name]
        if split:
            components(phase, [u for group in groups for u in group])
        work = sum(p["workNs"] for p in points)
        residual = phase["childUs"] * 1000 - work
        # wait4 truncates user and system to separate microseconds.
        check(residual >= -2000, "work exceeds phase CPU")
        phase.update(
            workNs=work,
            workNsPerUpdate=work / phase["updates"],
            residualNs=residual,
            sumDelayNs=sum(p["sumDelayNs"] for p in points),
            between=sum(p["between"] for p in points),
            during=sum(p["during"] for p in points),
        )
    return {
        "intervals": intervals,
        "workNsByCPU": grouped_costs(by_cpu),
        "intervalWorkNsPerUpdateByChange": placement(intervals),
    }


def placement(intervals):
    by_change = defaultdict(list)
    for point in intervals:
        changed = point["between"] + point["during"] > 0
        by_change["changed" if changed else "unchanged"].append(
            point["workNsPerUpdate"]
        )
    return grouped_costs(by_change)


def read_arms(lines, targets, pooled=None, *, split=False):
    lines = iter(lines)
    check(row(lines) == targets, "schedule mismatch")
    ids = row(lines)
    check(ids and ids == sorted(set(ids)) and ids[-1] < 1024, "affinity")
    allowed = set(ids)
    children = set()
    records = []
    previous = 0
    for block, control, candidate in order():
        check(row(lines) == [block, control, candidate], "assigned role")
        clocks = {}
        record, previous = arm(
            lines, (block, 0, 0), targets, previous, children, clocks=clocks
        )
        record.update(comparison=CONTROLS[control], role=ROLES[candidate])
        phases = record["phases"]
        for name, phase in phases.items():
            phase["childUs"] = phase["childUserUs"] + phase["childSystemUs"]
            phase["observerUs"] = phase["combinedUs"] - phase["childUs"]
            if name in MOTION:
                phase["childNsPerUpdate"] = phase["childUs"] * 1000 / phase["updates"]
        if control:
            record.update(
                diagnostics(
                    lines,
                    targets,
                    clocks,
                    allowed,
                    phases,
                    pooled if block else None,
                    split=split,
                )
            )
        records.append(record)
    check(next(lines, None) is None, "extra evidence")
    return ids, records


def interference(arms, window):
    sums = defaultdict(int)
    for a in arms:
        sums[a["round"], a["comparison"]] += a["phases"][window]["combinedUs"]
    changes = []
    for block in range(1, 25):
        # Both means have the same divisor.
        aa, dd = (sums[block, name] for name in CONTROLS)
        changes.append(100 * (dd - aa) / aa)
    typical, individual = LIMITS["cpuPercent"]
    high = [i for i, change in enumerate(changes, 1) if change > individual]
    return {
        "byBlock": changes,
        "stats": distribution(changes),
        "aboveIndividual": high,
        "potentiallyIntrusive": median(changes) > typical or bool(high),
    }


def summarize(lines, targets, *, split=False):
    pooled = defaultdict(list)
    ids, arms = read_arms(lines, targets, pooled, split=split)
    included = [a for a in arms if a["round"]]
    results = {}
    for name in CONTROLS:
        records = [a for a in included if a["comparison"] == name]
        result = {w: comparison(records, w) for w in WINDOWS}
        result["pass"] = all(not result[w]["failed"] for w in WINDOWS)
        result["childNsPerUpdate"] = {
            phase: distribution(
                [a["phases"][phase]["childNsPerUpdate"] for a in records]
            )
            for phase in MOTION
        }
        results[name] = result
    sampling = {w: interference(included, w) for w in WINDOWS}
    intervals = [p for a in included for p in a.get("intervals", [])]
    return {
        "arms": arms,
        "workNsByCPU": grouped_costs(pooled),
        "intervalWorkNsPerUpdateByChange": placement(intervals),
        "comparisons": results,
        "samplingPercent": sampling,
        "allowedCPUs": ids,
        "periodNs": PERIOD,
        "historicalPercent": HISTORICAL,
    }


if __name__ == "__main__":
    try:
        report = summarize(sys.stdin, schedule())
        print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
    except (ValueError, OverflowError, OSError) as error:
        sys.exit(f"inconclusive: {error}")
