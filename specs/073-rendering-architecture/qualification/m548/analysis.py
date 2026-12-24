"""Readiness decisions confined to the authenticated guest and reference."""

from fractions import Fraction
from math import ceil
from statistics import median

import m532
from m527 import check, digest, encode

from . import OUT, PINS, authenticate
from .lineage import analyze

LIMITS = {"preferred": 100, "both": 148, "positive": 350}
PAIRED = {
    "cpu": Fraction(5, 100),
    "frames": Fraction(2, 100),
    "skip": Fraction(5, 1000),
    "within1.1T": Fraction(5, 1000),
    "within2T": Fraction(5, 1000),
    "median": Fraction(1, 20),
    "p95": Fraction(1, 20),
    "p99": Fraction(1, 4),
}
SCHEDULE = ["UI"] + ["UI", "IU"] * 5


def uncertainty(error):
    check(type(error) is int and error >= 0, "timestamp bound")
    return {k: error <= v for k, v in LIMITS.items()}


def association(*args):
    """Only complete single-epoch M5.32 joins are eligible for precision review."""
    try:
        joined = m532.associate(*args)
    except ValueError:
        return "failed"
    return "demonstrated" if joined["usable"] else "blocked"


def controls(u, i):
    if not u or not i:
        return "blocked"
    if u.keys() != i.keys() or not all(
        u.get(k)
        for k in (
            "source",
            "optimization",
            "dependencies",
            "ownership",
            "renderer",
            "workload",
        )
    ):
        return "failed"
    if u.get("probe") != "compiled out" or i.get("probe") != "bounded":
        return "failed"
    return (
        "demonstrated"
        if dict(u, probe=i["probe"]) == i and u.get("coverage") is False
        else "failed"
    )


def paired(runs):
    """Synthetic summaries only. Gaps in T, fractions in [0,1], CPU in ns."""
    if len(runs) != 22:
        return "blocked"
    deltas = {k: [] for k in PAIRED}
    for index, order in enumerate(SCHEDULE):
        pair = runs[index * 2 : index * 2 + 2]
        if "".join(r.get("arm", "") for r in pair) != order:
            return "failed"
        for r in pair:
            if not PAIRED.keys() <= r.keys() or r.get("complete") is not True:
                return "blocked"
            if (
                r.get("cadence") != "uninterrupted"
                or r.get("correct") is not True
                or r.get("equivalent") is not True
                or r.get("overflow") is not False
                or not 0 < r.get("maxGapNs", 0) <= 100_000_000
            ):
                return "failed"
            if (
                not all(type(r[k]) in (int, Fraction) and r[k] >= 0 for k in PAIRED)
                or any(r[k] > 1 for k in ("skip", "within1.1T", "within2T"))
                or not (0 < r["median"] <= r["p95"] <= r["p99"])
                or min(r["cpu"], r["frames"]) <= 0
            ):
                return "failed"
        if index:
            u, i = pair if order == "UI" else pair[::-1]
            for key, values in deltas.items():
                scale = u[key] if key in ("cpu", "frames") else 1
                values.append(Fraction(abs(i[key] - u[key]), scale))
    return (
        "demonstrated"
        if all(
            median(v) <= PAIRED[k] and max(v) <= 2 * PAIRED[k]
            for k, v in deltas.items()
        )
        else "failed"
    )


def capacity(counts, overflow=False):
    if overflow:
        return "failed"
    return "blocked" if any(n >= size for size, n in counts.items()) else "unproven"


def projection():
    rate = Fraction(240001, 1000)
    warm, measured = ceil(2 * rate), ceil(5 * rate)
    frames = warm + measured + 2
    # Illustrative subset of probes, one startup and one drain transaction.
    counts = {160: 5 * frames, 2560: 12 * frames, 320: 2 * frames}
    raw = 64 * (sum(counts.values()) + len(counts))
    return {
        "warmup": warm,
        "measured": measured,
        "transactions": frames,
        "records": counts,
        "rawBytes": raw,
        "base64Bytes": 4 * ceil(raw / 3),
        "status": capacity(counts),
        "safeBound": None,
    }


def matrix(tracked, storage):
    check(
        all(c["attribution"] == "exact" and c["payload"] == "matched" for c in tracked),
        "tracked evidence",
    )
    check(
        len(tracked) == 2
        and all(
            len(c["frames"]) == 6
            and c["counts"] == {"presented": 12, "replaced": 4, "withdrawn": 2}
            for c in tracked
        ),
        "frame totals",
    )
    clocks = [s["clock"] for c in tracked for s in c["completed"].values()]
    check(
        len(clocks) == 46 and all(c["sequence"] == 0 for c in clocks), "public sequence"
    )
    guest = {
        "ownership": (
            "demonstrated",
            "Two independently joined resources per commit, six commits per case",
        ),
        "payload": (
            "demonstrated",
            "24 seven-word sends equal receipts across both cases",
        ),
        "nativeFrame": (
            "unproven",
            "Synthetic clients have no Qt frame or swap identifiers",
        ),
        "refresh": (
            "blocked",
            "46 zero sequences despite distinct private flips within each capture",
        ),
        "provenance": (
            "demonstrated",
            "Raw DRM microseconds to monotonic protocol, no substitution observed",
        ),
        "accuracy": (
            "unproven",
            "No bound on source error or discarded sub-microsecond residue",
        ),
        "overhead": (
            controls(None, None),
            "Neither baseline nor fallback is matched corrected U",
        ),
        "capacity": (
            "demonstrated",
            "All sealed guest lanes within limits for the captured workload",
        ),
        "environment": (
            "blocked",
            "TCG virtio and llvmpipe at 74994 mHz differ from native",
        ),
    }
    native = {
        "ownership": ("unproven", "No corrected native compositor capture"),
        "payload": ("unproven", "No native raw-to-client trace"),
        "nativeFrame": (
            "blocked",
            "Missing same-run Qt frame to applied commit evidence",
        ),
        "refresh": (
            "blocked",
            "No same-epoch witnessed flip to cooked Intel sequence join",
        ),
        "provenance": (
            "unproven",
            "Separate Intel read brackets cannot establish native flip source or fallback",
        ),
        "accuracy": (
            "blocked",
            "Even microsecond truncation alone allows 999 ns loss before other errors",
        ),
        "overhead": (
            controls(None, None),
            "Missing matched builds and ten measured pairs",
        ),
        "capacity": (
            storage["status"],
            "Projected lane exhaustion and no bound on background traffic or retries",
        ),
        "environment": ("unproven", "Reference stack has no matched U/I session"),
    }
    return {
        name: {
            k: {"status": status, "reason": reason}
            for k, (status, reason) in values.items()
        }
        for name, values in (("guest", guest), ("native", native))
    }


def report(inputs, manifest):
    cases = {
        case: analyze(case, manifest, *authenticate(OUT / case, pins))
        for case, pins in PINS.items()
    }
    storage = projection()
    return encode(
        {
            "manifest": digest(inputs),
            "cases": cases,
            "projection": storage,
            "matrix": matrix([cases["sync"], cases["queue"]], storage),
            "historicalFailures": {
                "m543": "surface close at 214",
                "m545": "live terminal at 39",
            },
            "uncertaintyNs": LIMITS,
            "truncationWorstCase": uncertainty(999),
            "nativeTiming": "blocked",
            "qualification": "M5.1 failed",
            "reference": "C",
        }
    )
