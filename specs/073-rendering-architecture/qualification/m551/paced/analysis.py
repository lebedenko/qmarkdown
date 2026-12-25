"""Independently replay complete paced logs. No native acceptance decisions."""

import json
import sys
from itertools import pairwise
from statistics import median

from m527 import check
from m549.workload import PERIOD

from .schedule import SECOND, schedule

NAMES = ("control", "sparse", "moderate", "heavy", "burst")
RATES = (0, 1, 10, 100, 100)
WINDOWS = ("total", "measured")
LIMITS = {
    "cpuPercent": (5, 10),
    "p95Periods": (0.05, 0.10),
    "p99Periods": (0.25, 0.50),
    "missPoints": (0.5, 1),
}


def order():
    for block in range(11):
        for offset in range(5):
            for position in range(2):
                yield block, (block + offset) % 5, (block + position) % 2


def groups(case):
    frequency = RATES[case] // (10 if case == 4 else 1)
    return [i * SECOND // frequency for i in range(7 * frequency)]


def timing(delays):
    run = longest = misses = 0
    for delay in delays:
        missed = delay >= PERIOD
        misses += missed
        run = run + 1 if missed else 0
        longest = max(run, longest)
    ordered = sorted(delays)
    n = len(delays)
    return {
        "updates": n,
        "medianNs": median(delays),
        "p95Ns": ordered[(95 * n - 1) // 100],
        "p99Ns": ordered[(99 * n - 1) // 100],
        "maxNs": ordered[-1],
        "misses": misses,
        "longestMissRun": longest,
    }


def costs(start, end):
    elapsed, user, system, parent_user, parent_system, calls, failures, stops = [
        b - a for a, b in zip(start, end, strict=True)
    ]
    check(
        elapsed > 0 and min(user, system, parent_user, parent_system) >= 0,
        "phase regression",
    )
    total = user + system + parent_user + parent_system
    return {
        "elapsedNs": elapsed,
        "childUserUs": user,
        "childSystemUs": system,
        "observerUserUs": parent_user,
        "observerSystemUs": parent_system,
        "combinedUserUs": user + parent_user,
        "combinedSystemUs": system + parent_system,
        "combinedUs": total,
        "observedCalls": calls,
        "observedFailures": failures,
        "stops": stops,
    }


def row(lines):
    line = next(lines, None)
    check(line is not None, "interrupted arm")
    fields = line.split()
    check(all(x.isascii() and x.isdecimal() for x in fields), "non-integer evidence")
    return list(map(int, fields))


def arm(lines, expected, targets, previous, children, *, clocks=None):
    block, case, traced = expected
    index, scenario, mode, pid, origin, cycles, checksum = row(lines)
    check((index, scenario, mode) == expected, "arm order")
    check(pid > 1 and pid not in children, "child reuse")
    children.add(pid)
    rate = RATES[case]
    # LCG from seed 1 after 1649 * 100000 steps modulo 2**32.
    check(cycles == 7 * rate and checksum == 78960033, "workload")
    samples = [row(lines) for _ in range(5)]
    for sample, seconds in zip(samples, (0, 0, 2, 7, 7), strict=True):
        selected = seconds * rate * traced
        check(
            len(sample) == 8 and sample[5:] == [6 * selected, selected, 12 * selected],
            "mapping evidence",
        )
    start, ready, warm, end, reaped = samples
    check(
        start[0] > previous
        and start[1:3] == [0, 0]
        and ready[0] <= origin
        and warm[0] >= origin + 2 * SECOND
        and end[0] >= origin + 7 * SECOND,
        "phase clock",
    )
    phases = {
        name: costs(a, b)
        for name, (a, b) in zip(
            ("startup", "warmup", "measured", "teardown"),
            pairwise(samples),
            strict=True,
        )
    }
    phases["total"] = costs(start, reaped)
    actual, bursts = row(lines), row(lines)
    events = sorted(
        [(t, 1, a) for t, a in zip(targets, actual, strict=True)]
        + [(t, 0, a) for t, a in zip(groups(case), bursts, strict=True)]
    )
    last = -1
    for target, _, stamp in events:
        low, high = (ready, warm) if target < 2 * SECOND else (warm, end)
        check(
            stamp >= target and stamp > last and low[0] <= origin + stamp <= high[0],
            "event clock",
        )
        last = stamp
    if clocks is not None:
        clocks.update(actual=actual, warmup=warm[0] - origin, measured=end[0] - origin)
    delays = [a - t for a, t in zip(actual, targets, strict=True)]
    for name, seconds, values in (
        ("total", 7, delays),
        ("warmup", 2, delays[:480]),
        ("measured", 5, delays[480:]),
    ):
        phase = phases[name]
        check(phase["childUserUs"] + phase["childSystemUs"] > 0, "missing child CPU")
        phase.update(
            expectedCalls=6 * seconds * rate,
            expectedFailures=seconds * rate,
            **timing(values),
        )
    return {
        "round": block,
        "scenario": NAMES[case],
        "selective": bool(traced),
        "pid": pid,
        "phases": phases,
    }, reaped[0]


def difference(base, traced):
    delta = traced["combinedUs"] - base["combinedUs"]
    result = {
        "cpuUs": delta,
        "cpuPercent": 100 * delta / base["combinedUs"],
        "p95Periods": (traced["p95Ns"] - base["p95Ns"]) / PERIOD,
        "p99Periods": (traced["p99Ns"] - base["p99Ns"]) / PERIOD,
        "missPoints": 100 * (traced["misses"] - base["misses"]) / base["updates"],
    }
    if base["expectedCalls"]:
        result["cpuUsPerCall"] = delta / base["expectedCalls"]
    return result


def screen(pairs):
    stats = {}
    for name in pairs[0]:
        values = [pair[name] for pair in pairs]
        stats[name] = {"median": median(values), "worst": max(values)}
    failed = [
        name
        for name, (typical, individual) in LIMITS.items()
        if stats[name]["median"] > typical or stats[name]["worst"] > individual
    ]
    return {"stats": stats, "failed": failed, "pairs": pairs}


def summarize(lines, targets):
    lines = iter(lines)
    check(row(lines) == targets, "schedule mismatch")
    children = set()
    previous = 0
    arms = []
    for expected in order():
        record, previous = arm(lines, expected, targets, previous, children)
        arms.append(record)
    check(next(lines, None) is None, "extra evidence")
    results = {}
    for name in NAMES:
        included = [a for a in arms if a["scenario"] == name and a["round"]]
        pairs = [
            sorted(included[i : i + 2], key=lambda a: a["selective"])
            for i in range(0, 20, 2)
        ]
        result = {
            window: screen(
                [difference(b["phases"][window], t["phases"][window]) for b, t in pairs]
            )
            for window in WINDOWS
        }
        result["pass"] = all(not result[w]["failed"] for w in WINDOWS)
        results[name] = result
    passed = [RATES[i] for i, name in enumerate(NAMES[:-1]) if results[name]["pass"]]
    if not results["control"]["pass"]:
        decision = "investigate fixed interference"
    elif not results["sparse"]["pass"]:
        decision = "reject selective tracing for this design"
    elif all(r["pass"] for r in results.values()):
        decision = "qualify threads, exec and process lifetime offline"
    else:
        decision = "establish mapping rates and investigate thread coverage"
    return {
        "arms": arms,
        "scenarios": results,
        "highestEvenCyclesPerSecond": max(passed, default=None),
        "periodNs": PERIOD,
        "decision": decision,
    }


if __name__ == "__main__":
    try:
        report = summarize(sys.stdin, schedule())
    except (ValueError, OSError) as error:
        sys.exit(f"inconclusive: {error}")
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
