"""Original viewer fields and process-exclusive cumulative CPU snapshots."""

from fractions import Fraction
from itertools import pairwise

from deadlines import cadence
from m527 import check
from m549.workload import PERIOD
from presentation import ranks
from publication import reconstruct

from .reader import receipts


def common(view):
    received = receipts(view)
    s = view["startup"]
    check(
        view["monotonic"] is True
        and not s["overflow"]
        and (s["warmupNs"], s["endNs"]) == (2000000000, 7000000000),
        "clock or window",
    )
    _, counts, _ = reconstruct(view, "every", checkpoint=True, native=True)
    ticks = [(i, f) for i, f in enumerate(s["renders"]) if f["tick"]]
    check(len(ticks) == len(s["updates"]), "tick inventory")
    gaps = [{"tick": a["tick"], "delta": j - i} for (i, a), (j, b) in pairwise(ticks)]
    measured = []
    for tick, ((_, r), u) in enumerate(zip(ticks, s["updates"]), 1):
        check(tick == r["tick"], "tick order")
        if s["warmupNs"] <= r["submissionNs"] - s["motionNs"] < s["endNs"]:
            measured.append((r, u))
    check(len(measured) == len(view["frames"]), "measurement coverage")
    for f, (r, u) in zip(view["frames"], measured):
        times = [
            f[k]
            for k in (
                "advanceNs",
                "requestNs",
                "syncStartNs",
                "syncEndNs",
                "renderStartNs",
                "submissionNs",
                "swapNs",
            )
        ]
        check(
            f["tick"] == r["tick"]
            and times == sorted(times)
            and times[:2] == [u["advanceNs"], u["requestNs"]]
            and times[2:]
            == [
                r[k] - s["motionNs"]
                for k in (
                    "syncStartNs",
                    "syncEndNs",
                    "renderStartNs",
                    "submissionNs",
                    "swapNs",
                )
            ],
            "viewer timestamps",
        )
    work = {k: view[k] for k in ("items", "delegates", "obsolete", "prepared")}
    work.update(
        {
            k: view["sustained"][k]
            for k in (
                "uploads",
                "paints",
                "preparations",
                "evictions",
                "cpuEvictions",
                "gpuEvictions",
            )
        }
    )
    check(
        all(type(x) is int and x >= 0 for x in work.values()) and not work["obsolete"],
        "rendering work",
    )
    return received[1:], cadence(gaps)["classification"], work, counts


def metrics(view):
    shown, classification, work, counts = common(view)
    check(classification == "uninterrupted", "cadence")
    gaps = []
    skipped = 0
    for (a, x, _), (b, y, _) in pairwise(shown):
        check(0 < x < y, "unknown refresh sequence")
        skipped += y - x > 1
        gaps.append(b - a)
    p50, p95, p99, peak = ranks(gaps)
    check(
        peak <= 100000000
        and all(
            b["swapNs"] - a["swapNs"] <= 100000000 for a, b in pairwise(view["frames"])
        ),
        "stall",
    )
    n = len(gaps)
    return (
        dict(
            frames=n + 1,
            skip=Fraction(skipped, n),
            cadence=classification,
            maxGapNs=peak,
            median=Fraction(p50, PERIOD),
            p95=Fraction(p95, PERIOD),
            p99=Fraction(p99, PERIOD),
            **{
                "within1.1T": Fraction(sum(10 * g <= 11 * PERIOD for g in gaps), n),
                "within2T": Fraction(sum(g <= 2 * PERIOD for g in gaps), n),
            },
        ),
        work,
        counts,
    )


# Worker threads accrue to the compositor. Only separately owned processes
# appear here. No parent's waited-for child totals are included.
def tree(pid):
    return {
        "observer": [pid - 1, 0],
        "compositor": [pid, pid - 1],
        "viewer": [pid + 2, pid - 1],
        "helper": [pid + 3, pid],
    }


def accounting(records, pid, view):
    expected = tree(pid)
    totals = [[0, 0] for _ in range(5)]
    start = view["originNs"] + view["motionOffsetNs"]
    for r in records:
        check(
            expected.pop(r["role"], None) == [r["pid"], r["parent"]]
            and r["exclusive"] is True
            and r["reaped"] is True,
            "CPU ownership",
        )
        check(
            r["clock"] == "synthetic-exact"
            and r["motion"] == [start, start + 2000000000, start + 7000000000],
            "unsupported boundary",
        )
        samples = r["samples"]
        check(
            len(samples) == 5 and samples[0] == [0, 0] and sum(samples[-1]) > 0,
            "CPU coverage",
        )
        for i, sample in enumerate(samples):
            check(
                len(sample) == 2
                and all(
                    type(x) is int and x >= (samples[i - 1][j] if i else 0)
                    for j, x in enumerate(sample)
                ),
                "CPU regression",
            )
            for j, x in enumerate(sample):
                totals[i][j] += x
    check(not expected, "missing process")
    return {
        name: [b - a for a, b in zip(totals[left], totals[right])]
        for name, left, right in (
            ("startup", 0, 1),
            ("motion", 1, 3),
            ("measured", 2, 3),
            ("drain", 3, 4),
            ("total", 0, 4),
        )
    }
