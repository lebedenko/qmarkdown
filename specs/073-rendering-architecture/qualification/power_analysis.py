"""M5.17 monotonic timelines and independent matched sampling comparisons."""

from itertools import combinations, pairwise
from statistics import median

import drift_analysis
import gpu
import overhead
import publication
import sampler
from acceptance import check
from presentation import ranks

MS = 1_000_000
SECOND = 1000 * MS
BIN = 100 * MS


def timeline(raw):
    s = raw["startup"]
    origin = raw["originNs"] - s["documentNs"]
    start = origin + s["motionNs"] + s["warmupNs"]
    timing = gpu.instrumentation(raw, "gpuTiming" in raw).get("gpu")
    if timing:
        check(timing["outcome"] == "calibrated", "GPU calibration")
    compositions = []
    publication.reconstruct(raw, "every", checkpoint=True, compositions=compositions)
    events = []
    previous = None
    for i, f in enumerate(s["renders"]):
        at = origin + f["submissionNs"]
        e = {
            "at": at,
            "tick": f["tick"],
            "swap": origin + f["swapNs"] - at,
            "render": f["submissionNs"] - f["renderStartNs"],
            "publication": [],
            "phase": overhead.phase(s, f),
        }
        if timing:
            e.update(gpu=timing["durationNs"][i], markers=timing["monotonicNs"][i])
        if f["tick"]:
            if previous is not None:
                e.update(spacing=at - events[previous]["at"], delta=i - previous)
            previous = i
        events.append(e)
    for i, d, _ in compositions:
        events[i]["publication"].append(d)
    return start, events


def window(events, a, b):
    rows = [e for e in events if a <= e["at"] < b]
    ticks = [e for e in rows if e["tick"]]
    gaps = [e for e in ticks if "delta" in e]
    values = {k: [e[k] for e in ticks if k in e] for k in ("spacing", "render", "swap")}
    values.update(
        gpu=[e["gpu"] for e in rows if "gpu" in e],
        publication=[d for e in rows for d in e["publication"]],
        allRender=[e["render"] for e in rows],
        allSwap=[e["swap"] for e in rows],
    )
    return dict(
        start=a,
        end=b,
        frames=len(ticks),
        renders=len(rows),
        **overhead.gap_stats(gaps),
        ns={k: ranks(v) if v else None for k, v in values.items()},
    )


def onsets(events, start):
    measured = [e for e in events if start <= e["at"] < start + SECOND]
    first = next(
        (
            e
            for i, e in enumerate(measured)
            if i + 5 <= len(measured)
            and all(r.get("gpu", 0) > 20000 for r in measured[i : i + 5])
        ),
        None,
    )
    result = {
        "gpu": first["markers"][0] if first else None,
        "gpuSubmission": first["at"] if first else None,
    }
    for key in ("swap", "spacing"):
        ticks = [e for e in measured if e["tick"] and key in e]
        baseline = [e[key] for e in ticks if e["at"] < start + 500 * MS]
        later = [e for e in ticks if e["at"] > start + 500 * MS]
        threshold = 105 * ranks(baseline)[0] if baseline else None
        result[key] = next(
            (
                later[i]["at"]
                for i in range(len(later) - 9)
                if threshold is not None
                and all(
                    100 * median(e[key] for e in later[j : j + 5]) >= threshold
                    for j in (i, i + 5)
                )
            ),
            None,
        )
    return result


def coverage(samples, start):
    period = sampler.PERIOD
    end = start + SECOND
    check(isinstance(samples, list) and samples, "missing samples")
    previous = 0
    deadline = samples[0]["deadline"]
    for s in samples:
        check(
            set(s) == {"deadline", "start", "end", "missed", "values", "errors"},
            "sample fields",
        )
        p, g, m = map(gpu.uint, s["values"])
        check(
            p <= 15
            and 0 < g < 100000
            and 0 < m < 100000
            and list(map(gpu.uint, s["errors"])) == [0] * 3,
            "readings",
        )
        check(
            previous < gpu.uint(s["start"]) <= gpu.uint(s["end"])
            and deadline + gpu.uint(s["missed"]) * period
            == gpu.uint(s["deadline"])
            <= s["start"]
            < s["deadline"] + period,
            "sample order",
        )
        previous = s["end"]
        deadline = s["deadline"] + period
    check(samples[0]["end"] < start and previous >= end, "span")
    times = [s["start"] for s in samples if start <= s["start"] < end]
    gap = max(b - a for a, b in pairwise([start, *times, end]))
    scheduled = sum(start <= s["deadline"] < end for s in samples)
    check(min(scheduled, len(times)) >= 45 and gap <= 60 * MS, "coverage")
    return {
        "samples": len(times),
        "scheduledCollected": scheduled,
        "maxGap": gap,
        "missed": sum(s["missed"] for s in samples),
    }


def relation(a, b, t, error):
    if t is None:
        return "undetected"
    return "before" if b < t - error else "after" if a > t + error else "overlap"


def correlate(data, row):
    samples = data["samples"]
    start = row["start"]
    check(
        set(data) == {"uuid", "samples", "stop"}
        and data["uuid"] == row["pre"]["uuid"]
        and samples
        and row["pre"]["start"] + row["pre"]["duration"]
        <= samples[0]["start"]
        < row["origin"]
        and samples[-1]["end"] <= gpu.uint(data["stop"]) < row["post"]["start"],
        "observer bounds",
    )
    quality = coverage(samples, start)
    events = row["events"]
    bounds = [row["origin"], start - 250 * MS, start, start + SECOND, start + 1150 * MS]
    phases = ["startup", "traversal", "warmup", "measurement", "settlement", "exit"]
    changes = []
    uncertainty = max(row["deviationNs"]) + abs(row["driftNs"])
    for s in samples:
        s["phase"] = phases[sum(s["start"] >= t for t in bounds)]
    for left, right in pairwise(samples):
        if left["values"] == right["values"]:
            continue
        a, b = left["start"], right["end"]
        changes.append(
            {
                "bracket": [a, b],
                "old": left["values"],
                "new": right["values"],
                "phase": [left["phase"], right["phase"]],
                "relation": {
                    k: relation(a, b, t, uncertainty if k == "gpu" else 0)
                    for k, t in row["onset"].items()
                },
                "before": window(events, a - BIN, a)
                if a - BIN >= events[0]["at"]
                else None,
                "after": window(events, b, b + BIN)
                if b + BIN <= events[-1]["at"] + events[-1]["swap"]
                else None,
            }
        )
    return {
        "quality": quality,
        "errorNs": uncertainty,
        "samples": samples,
        "changes": changes,
    }


def summarize(values):
    check(len(values) == 16, "pairs")
    center = median(values)
    sessions = [median(values[:8]), median(values[8:])]
    omitted = [median(values[:i] + values[i + 1 :]) for i in range(16)]
    support = sum(x * center > 0 for x in values)
    return {
        "median": center,
        "sessions": sessions,
        "omitted": omitted,
        "support": support,
        "effect": support >= 14
        and all(x * center > 0 and abs(x) >= 5 for x in sessions)
        and all(x * center > 0 for x in omitted),
    }


def compare(rows):
    check(len(rows) == 32, "incomplete pairs")
    orders = []
    pairs = []
    for i in range(0, 32, 2):
        pair = rows[i : i + 2]
        orders.append("".join(r["condition"] for r in pair))
        check(orders[-1] in ("AB", "BA"), "order")
        a, b = sorted(pair, key=lambda r: r["condition"])
        x, y = map(drift_analysis.metrics, (a, b))
        change = {
            k: y[k] - x[k]
            for k in (
                "frames",
                "rate",
                "render50",
                "gpu50",
                "swap50",
                "composition",
                "swap",
                "forward",
                "reverse",
                "motion",
                "publication50",
            )
        }
        change.update(
            framesPercent=100 * change["frames"] / x["frames"],
            late=int(b["late"]) - int(a["late"]),
        )
        pairs.append(change)
    check(orders.count("AB") == orders.count("BA") == 8, "pair balance")
    metrics = {}
    for k in pairs[0]:
        values = [p[k] for p in pairs]
        summary = summarize(values)
        if k not in ("framesPercent", "rate"):
            del summary["effect"]
        metrics[k] = dict(
            summary,
            orders={
                order: median(v for v, o in zip(values, orders) if o == order)
                for order in ("AB", "BA")
            },
        )
    late = [pair["late"] for pair in pairs]
    return {
        "latePercentagePoints": {
            "combined": 100 * sum(late) / 16,
            "sessions": [100 * sum(part) / 8 for part in (late[:8], late[8:])],
            "orders": {
                order: 100
                * sum(x for x, o in zip(late, orders, strict=True) if order == o)
                / 8
                for order in ("AB", "BA")
            },
            "omitted": [100 * (sum(late) - x) / 15 for x in late],
        },
        "pairs": pairs,
        "orders": orders,
        "metrics": metrics,
        "discordant": [i for i, p in enumerate(pairs, 1) if p["late"]],
        "conditions": {
            c: {
                key: sum(r[key] for r in rows if r["condition"] == c)
                for key in ("late", "postP5")
            }
            for c in "AB"
        },
    }


def differences(onset):
    return {
        a + "Minus" + b: x - y
        for (a, x), (b, y) in combinations(onset.items(), 2)
        if x is not None and y is not None
    }
