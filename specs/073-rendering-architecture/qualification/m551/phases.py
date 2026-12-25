"""Conservative CLOCK_MONOTONIC and cumulative user/system bounds in ns."""

import json
import time

from m527 import check
from m550.analysis import common, tree

MS = 1_000_000


def receive(stream):
    raw = stream.readline()
    stamp = time.clock_gettime_ns(time.CLOCK_MONOTONIC)
    check(raw.endswith(b"\n"), "incomplete traversal")
    return json.loads(raw)["reverse"]["elapsedNs"], stamp


def origin(view, elapsed, received):
    common(view)
    s = view["startup"]
    start = view["originNs"]
    offset = view["motionOffsetNs"]
    check(
        all(
            type(x) is int and x > 0
            for x in (elapsed, received, start, offset, s["motionNs"])
        )
        and type(s["documentNs"]) is int
        and s["documentNs"] >= 0,
        "timer fields",
    )
    delta = s["motionNs"] - s["documentNs"]
    check(elapsed <= offset <= delta <= offset + MS, "motion offset")
    lo, hi = start + delta, received - elapsed + delta
    check(
        0 <= hi - lo <= MS
        and all(hi + f["submissionNs"] <= f["presentedNs"] for f in view["frames"]),
        "motion origin",
    )
    return lo, hi


def bounds(view, pid, evidence):
    lo, hi = origin(view, evidence["elapsed"], evidence["received"])
    # Each sample spans collection of both counters over the entire tree.
    # Only samples wholly outside a possible boundary can bound it.
    samples = evidence["samples"]
    last = [0, 0, 0]
    for start, end, user, system in samples:
        check(
            all(type(x) is int for x in (start, end, user, system))
            and last[0] < start <= end
            and last[1] <= user
            and last[2] <= system,
            "cumulative CPU",
        )
        last = [end, user, system]
    owners = tree(pid)
    total = [0, 0]
    for role, p, parent, user, system in evidence["exclusive"]:
        check(
            owners.pop(role, None) == [p, parent]
            and all(type(v) is int and v >= 0 for v in (user, system)),
            "CPU ownership",
        )
        total[0] += user
        total[1] += system
    check(
        not owners
        and samples[0][2:] == [0, 0]
        and samples[-1][2:] == total == evidence["exitUsage"],
        "final CPU reconciliation",
    )
    points = [([0, 0], [0, 0])]
    intervals = []
    for offset in (0, 2000 * MS, 7000 * MS):
        left = next((r for r in reversed(samples) if r[1] <= lo + offset), None)
        right = next((r for r in samples if r[0] >= hi + offset), None)
        check(left and right and right[1] - left[0] <= 2 * MS, "sampling interval")
        points.append((left[2:], right[2:]))
        intervals.append(right[1] - left[0])
    points.append((total, total))
    report = {"motionOrigin": [lo, hi], "intervals": intervals}
    for name, i, j in (
        ("startup", 0, 1),
        ("motion", 1, 3),
        ("measured", 2, 3),
        ("drain", 3, 4),
        ("total", 0, 4),
    ):
        lower = [b - a for a, b in zip(points[i][1], points[j][0])]
        upper = [b - a for a, b in zip(points[i][0], points[j][1])]
        if name in ("motion", "measured"):
            check(
                0 < sum(lower) and 100 * (sum(upper) - sum(lower)) <= sum(lower),
                "CPU uncertainty",
            )
        report[name] = {"lower": lower, "upper": upper}
    return report


def synthetic(view, record):
    # M5.50's synthetic timer has a common zero. Invent a traversal receipt
    # and two distinct sample times on either side of every boundary.
    view["startup"]["documentNs"] = 0
    start = view["originNs"]
    times = record["cpu"][0]["motion"]
    sums = [
        [sum(p["samples"][i][j] for p in record["cpu"]) for j in range(2)]
        for i in range(5)
    ]
    samples = [[start - 1, start, 0, 0]]
    for t, pair in zip(times, sums[1:4]):
        samples.extend([[t - 1000, t - 1000, *pair], [t + 2000, t + 2000, *pair]])
    samples.append([times[-1] + MS, times[-1] + MS, *sums[-1]])
    return {
        "elapsed": 500 * MS,
        "received": start + 500 * MS + 1000,
        "samples": samples,
        "exclusive": [
            [p["role"], p["pid"], p["parent"], *p["samples"][-1]] for p in record["cpu"]
        ],
        "exitUsage": sums[-1],
    }
