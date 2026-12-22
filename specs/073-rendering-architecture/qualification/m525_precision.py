"""Exact clock fits and shared-timestamp bounds, in integer nanoseconds."""

import math
from collections import Counter
from fractions import Fraction
from itertools import pairwise

from acceptance import check
from m524 import KINDS
from m525_protocol import flags

MODELS = {"exact": (0, 0), "nearest": (-500, 499), "truncated": (0, 999)}


def extremum(excess, lo, hi, maximize=False):
    """Minimize signed cost. At ties take the lowest predecessor index."""
    width = hi - lo + 1
    sign = -1 if maximize else 1
    costs = [0] * width
    parents = []
    best = 0
    for e in excess:
        if e >= width or e <= -width:
            # Every edge has the same cost. Collapse to a single parent.
            parents.append(best)
            costs = [costs[best] + sign * (e > 0)] * width
            best = 0
            continue
        prefix = []
        suffix = [0] * width
        left, right = 0, width - 1
        for i in range(width):
            j = width - 1 - i
            if costs[i] < costs[left]:
                left = i
            if costs[j] <= costs[right]:
                right = j
            prefix.append(left)
            suffix[j] = right
        row = []
        next_cost = []
        for dest in range(width):
            # Miss iff predecessor < dest + excess.
            split = dest + e
            a = prefix[min(width, split) - 1]
            b = suffix[max(0, split)] if split < width else None
            if b is None or (split > 0 and costs[a] + sign <= costs[b]):
                row.append(a)
                next_cost.append(costs[a] + sign)
            else:
                row.append(b)
                next_cost.append(costs[b])
        parents.append(row)
        costs = next_cost
        best = costs.index(min(costs))
    count = sign * costs[best]
    witness = [best + lo]
    for row in reversed(parents):
        best = row if isinstance(row, int) else row[best]
        witness.append(best + lo)
    return count, witness[::-1]


def radius(excess, budget):
    if budget < 0:
        return None
    low, high = 0, 501
    while low < high:
        mid = (low + high) // 2
        if extremum(excess, -mid, mid)[0] <= budget:
            high = mid
        else:
            low = mid + 1
    return low if low <= 500 else None


def bounds(rows, p, t, official):
    excess = [r["deadlineExcess"] for r in rows]
    n = len(rows)
    fast = sum(10 * r["gap"] <= 11 * t for r in rows)
    budget = n // 100 if 100 * fast >= 95 * n else -1
    results = {}
    for name, (lo, hi) in MODELS.items():
        changes = Counter()
        for r in rows:
            a, b = r["gap"] + lo - hi, r["gap"] + hi - lo
            state = (
                "within" if b <= 2 * t else "exceeding" if a > 2 * t else "ambiguous"
            )
            r[name] = [a, b, state]
            if state == "ambiguous":
                changes["couldPass" if r["gap"] > 2 * t else "couldFail"] += 1
        counts = []
        for key in ("min", "max"):
            count, w = extremum(excess, lo, hi, key == "max")
            corrected = [x + d for x, d in zip(p, w, strict=True)]
            gaps = [b - a for a, b in pairwise(corrected)]
            check(
                all(lo <= d <= hi for d in w)
                and min(gaps) > 0
                and sum(g > 2 * t for g in gaps) == count,
                "witness",
            )
            counts.append(count)
            for r, d in zip(rows, w[1:]):
                r.setdefault("corrections", {})[name + key] = d
            changes[key + "Initial"] = w[0]
        a, b = counts
        results[name] = dict(
            changes,
            minimum=a,
            maximum=b,
            verdict="fail" if a > budget else "pass" if b <= budget else "dependent",
        )
    check(
        (results["exact"]["verdict"] == "pass") == official
        and results["exact"]["minimum"] == sum(x > 0 for x in excess),
        "exact verdict",
    )
    return results, radius(excess, budget) if not official else 0


def stats(values, scale=1):
    v = sorted(values)
    if not v:
        return {"n": 0}

    def quantiles(xs):
        return [
            str(Fraction(xs[(len(xs) * k - 1) // 100], scale))
            for k in (50, 95, 99, 100)
        ]

    return {
        "n": len(v),
        "signed": quantiles(v),
        "absolute": quantiles(sorted(map(abs, v))),
    }


def fits(p, q, t):
    n = len(p)
    sx, sy = sum(q), sum(p)
    slope = Fraction(
        n * sum(x * y for x, y in zip(q, p)) - sx * sy,
        n * sum(x * x for x in q) - sx * sx,
    )
    end = Fraction(p[-1] - p[0], q[-1] - q[0])
    return {
        "recorded": (Fraction(t), p[0] - q[0] * Fraction(t)),
        "endpoint": (end, p[0] - q[0] * end),
        "affine": (slope, (sy - slope * sx) / n),
    }


def clocks(p, q, t, rows, frames):
    models = {}
    for name, (period, origin) in fits(p, q, t).items():
        # Common denominator lets us sort integer residuals exactly.
        scale = origin.denominator * period.denominator
        base = int(origin * scale)
        step = int(period * scale)
        phase = [y * scale - base - x * step for x, y in zip(q, p)]
        lookup = dict(zip(q, phase))
        local = [b - a for a, b in pairwise(phase)]
        for frame, v in zip(frames, phase):
            frame.setdefault("phase", {})[name] = v
        for r, v in zip(rows, local):
            r.setdefault("local", {})[name] = v
        windows = {}
        for key in (0, 1, 2, 3, 4, "remaining"):
            indices = [
                i
                for i, r in enumerate(rows)
                if (r["window"] > 0 if key == "remaining" else r["window"] == key)
            ]
            windows[str(key)] = {
                "phase": stats([phase[i + 1] for i in indices], scale),
                "local": stats([local[i] for i in indices], scale),
            }
        models[name] = {
            "period": str(period),
            "intercept": str(origin),
            "frequency": str(10**9 / period),
            "deviation": str(period - t),
            "ppm": str((period - t) * 10**6 / t),
            "scale": scale,
            "phase": stats(phase, scale),
            "windows": windows,
            "spans": {
                str(s): stats(
                    [v - lookup[x - s] for x, v in lookup.items() if x - s in lookup],
                    scale,
                )
                for s in (1, 2, 4, 8, 16, 32, 64, 128, 256)
            },
            "categories": {
                k: stats([v for v, r in zip(local, rows) if r["category"] == k], scale)
                for k in KINDS
            },
        }
    return models


def comparisons(rows, t):
    windows = []
    difference = Fraction()
    matched = 0
    for second in range(5):
        sample = [r for r in rows if r["window"] == second]
        pairs = []
        for a, b in pairwise(sample):
            if a["step"] == b["step"] == 1:
                b["combined"] = a["gap"] + b["gap"]
                pairs.append(b["combined"])
        actual = [r["gap"] for r in sample if r["step"] == 2]

        def describe(xs):
            return dict(stats(xs), misses=sum(x > 2 * t for x in xs))

        w = {"pairs": describe(pairs), "actual": describe(actual)}
        if pairs and actual:
            delta = Fraction(w["actual"]["misses"], len(actual)) - Fraction(
                w["pairs"]["misses"], len(pairs)
            )
            w["difference"] = str(delta)
            difference += delta * len(actual)
            matched += len(actual)
        windows.append(w)
    return {
        "windows": windows,
        "matched": matched,
        "difference": str(difference / matched) if matched else None,
    }


def analyze(raw, timeline, official):
    frames = raw["frames"]
    p = [f["presentedNs"] for f in frames]
    q = [f["sequence"] for f in frames]
    t = frames[0]["refreshNs"]
    offset = raw["originNs"] + raw["motionOffsetNs"]
    origin = offset - raw["startup"]["motionNs"]
    check(
        raw["monotonic"]
        and origin > 0
        and p[0] + 999 <= offset + 2100000000
        and p[-1] - 500 >= offset + 6900000000,
        "clock or edge stall",
    )
    check(
        raw["first"]["sequence"] < q[0] and raw["first"]["presentedNs"] < p[0],
        "first feedback",
    )
    output = raw["first"]["syncOutputProxyId"]
    for f in [raw["first"], *frames]:
        check(
            f["presentation"] == "presented"
            and f["syncOutputProxyId"] == output > 0
            and f["refreshNs"] == t
            and f["presentedNs"] % 1000 == 0,
            "feedback provenance",
        )
        f["flags"] = flags(f["presentationFlags"], 1)
    for f, h in zip(frames, timeline["frames"], strict=True):
        check(
            h["P"] + origin == f["presentedNs"]
            and h["seq"] == f["sequence"]
            and h["L"] >= 500
            and f["presentedNs"] + 999
            <= raw["originNs"] + raw["sustained"]["elapsedNs"],
            "clock mapping",
        )
        f["startupNs"] = h["P"]
    rows = []
    for i, h in enumerate(timeline["intervals"]):
        gap = p[i + 1] - p[i]
        step = q[i + 1] - q[i]
        check(
            step == h["step"] > 0
            and gap - 2 * t == h["ns"]["deadlineExcess"]
            and 1000 < gap <= 100000000 - 1000
            and abs(10 * gap - 11 * t) > 10000,
            "interval gates",
        )
        rows.append(
            {
                "step": step,
                "gap": gap,
                "window": h["window"],
                "category": h["category"],
                "deadlineExcess": gap - 2 * t,
                "residual": gap - step * t,
            }
        )
    models = clocks(p, q, t, rows, frames)
    limits, minimum = bounds(rows, p, t, official)

    grid = math.gcd(*(r["gap"] for r in rows))
    check(grid == 1000, "interval grid")
    return {
        "intervals": len(rows),
        "skips": sum(r["step"] > 1 for r in rows),
        "lost": sum(r["step"] - 1 for r in rows),
        "grid": grid,
        "residues": Counter(x % 1000 for x in p),
        "output": output,
        "models": models,
        "bounds": limits,
        "radius": minimum,
        "comparison": comparisons(rows, t),
    }, {
        "startupOrigin": origin,
        "monotonic": raw["monotonic"],
        "motionOffsetNs": raw["motionOffsetNs"],
        "motionNs": raw["startup"]["motionNs"],
        "originNs": raw["originNs"],
        "observerId": raw["observerId"],
        "surfaceId": raw["surfaceId"],
        "first": raw["first"],
        "requests": raw["requests"],
        "frames": frames,
        "intervals": rows,
    }
