"""Frozen M5.23 presentation assignments and armed-gap analysis."""

from collections import Counter, defaultdict

import vulkan_analysis
from acceptance import check
from presentation import ranks
from vulkan_trace import CATEGORY

DELAY = 180_000
LIMIT = 980_000_000
MASK = (1 << 64) - 1


def label(seed, i):
    if i < 256:
        return None
    z = (seed * 65536 + i + 1) * 0x9E3779B97F4A7C15 & MASK
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9 & MASK
    z = (z ^ (z >> 27)) * 0x94D049BB133111EB & MASK
    return z >> 63


def decode(data, calls, events, seed, arm):
    count, *records = data
    check(
        count
        == len(records)
        == len(events)
        == sum(c.name == "QueuePresentKHR" for c in calls)
        and count > 256
        and events[256]["phase"] == "warmup",
        "presentation coverage or warmup",
    )
    result = []
    last = {}
    for i, (e, row) in enumerate(zip(events, records, strict=True)):
        ordinal, seq, bit, deadline, out, over, entry, error = row
        c = calls[e["calls"]["present"]]
        x = label(seed, i)
        requested = DELAY if arm == "B" and x else 0
        check(
            all(type(v) is int for v in row)
            and ordinal == i
            and seq == c.seq
            and bit == (x or 0)
            and not error
            and deadline == c.end + requested
            and out >= deadline
            and over == (out - deadline if requested else 0)
            and 0 < entry <= c.start,
            "assignment or deadline",
        )
        last[seq] = out
        swap = e["at"] + e["swap"]
        result.append(
            {
                "ordinal": i,
                "seq": seq,
                "tid": c.tid,
                "label": x,
                "entry": entry,
                "start": c.start,
                "end": c.end,
                "deadline": deadline,
                "release": out,
                "requested": requested,
                "hold": out - c.end,
                "overshoot": over,
                "vulkan": c.end - c.start,
                "wrapper": out - entry,
                "swapFromReturn": swap - c.end,
                "swapFromRelease": swap - out,
            }
        )
    free = {}
    for c in calls:
        check(free.get(c.tid, 0) <= c.start, "overlapping release")
        free[c.tid] = last.get(c.seq, c.end)
    return result


def overlap(start, end, holds):
    return sum(max(0, min(end, b) - max(start, a)) for a, b in holds)


def reconcile(detail, events, records, calls, startup):
    # Repeat the M5.20 partition with coverage through release. Differences
    # isolate holds even where the sampled Qt swap precedes release.
    ends = {r["seq"]: r["release"] for r in records if r["requested"]}
    timed = sorted(
        (c._replace(end=ends.get(c.seq, c.end)) for c in calls if c.name in CATEGORY),
        key=lambda c: c.start,
    )
    holds = [(r["end"], r["release"]) for r in records if r["requested"]]
    for e in detail["warmup"] + detail["events"] + detail["tail"]:
        i = e["serial"]
        for name, shift in (("early", -1), ("nominal", 0), ("late", 1)):
            parts = dict(e["components"][name])
            h = overlap(
                e["markers"][1] + shift * detail["error"], e["at"] + e["swap"], holds
            )
            parts["outside"] -= h
            parts["hold"] = h
            check(
                parts["outside"] >= 0 and sum(parts.values()) == 2 * parts["balance"],
                "hold identity",
            )
            e.setdefault("adjusted", {})[name] = parts
        if "refined" in e:
            left = i - e["delta"]
            span = [
                c for c in timed if c.end > events[left]["at"] and c.start < e["at"]
            ]
            parts = vulkan_analysis.cadence(
                events, left, i, startup, span, records[i]["tid"]
            )
            total = overlap(events[left]["at"], e["at"], holds)
            for role in ("previous", "extra"):
                key = role + "_present"
                parts[role + "Hold"] = parts[key] - e["refined"][key]
                parts[key] = e["refined"][key]
            check(
                parts["previousHold"] + parts["extraHold"] == total
                and sum(parts.values()) == e["gap"]["spacing"]
                and min(parts.values()) >= 0,
                "adjusted gap",
            )
            e["adjustedGap"] = parts


def contrast(rows):
    counts = [sum(x == k for x, y in rows) for k in (0, 1)]
    cases = [sum(bool(y) for x, y in rows if x == k) for k in (0, 1)]
    p = [n / d if d else None for n, d in zip(cases, counts)]
    return {
        "counts": counts,
        "cases": cases,
        "p": p,
        "pp": 100 * (p[1] - p[0]) if min(counts) else None,
        "adequate": min(counts) >= 10,
    }


def ordering(second, hold):
    if second is None:
        return "missing"
    if second < 0:
        return "before"
    if second == 0:
        return "returnTie"
    if second < hold:
        return "during"
    return "releaseTie" if second == hold else "after"


def phase(t):
    return (
        "warmup"
        if t < 0
        else "primary"
        if t < LIMIT
        else "margin"
        if t < 1_000_000_000
        else "tail"
    )


def analyze(trace, records):
    groups = defaultdict(list)
    gaps = trace["gaps"]
    frames = trace["frames"]
    for j, g in enumerate(gaps):
        left, right = g["renders"]
        a, b = frames[left], frames[right]
        r = records[left]
        x = r["label"]
        if x is None:
            continue
        t = a["submissionNs"] - trace["bounds"]["measurement"]
        advance = b["advanceNs"] - a["swapNs"] + r["swapFromReturn"]
        second = g["timing"].get("secondMinusSubmission")
        if second is not None:
            second += r["swapFromReturn"] - a["swapNs"] + a["submissionNs"]
        # Link intervening unarmed presentations to the same GUI interval.
        for index in range(left, right):
            item = records[index]
            offset = (
                a["swapNs"]
                - frames[index]["swapNs"]
                + item["swapFromReturn"]
                - r["swapFromReturn"]
            )
            item.update(
                gap=j,
                advanceFromReturn=advance + offset,
                advanceFromRelease=advance + offset - item["hold"],
                secondFromReturn=None if second is None else second + offset,
                secondFromRelease=None
                if second is None
                else second + offset - item["hold"],
            )
        when = ordering(second, r["hold"])
        g.update(
            leftElapsed=t,
            ordering=when,
            advanceFromReturn=advance,
            advanceFromRelease=advance - r["hold"],
            secondFromReturn=second,
            secondFromRelease=None if second is None else second - r["hold"],
        )
        y = bool(g["extra"])
        ordinary = g["kind"] in ("onset", "stable")
        if ordinary:
            groups[phase(t)].append((x, y))
            if 0 <= t < 1_000_000_000:
                for k, ok in (
                    ("firstHalf", t < 500_000_000),
                    ("quarter", t >= 750_000_000),
                    ("last100", t >= 900_000_000),
                ):
                    if ok:
                        groups[k].append((x, y))
        if phase(t) != "primary":
            continue
        if not ordinary:
            groups["continuation"].append((x, y))
            continue
        groups[when + "Delivery"].append((x, y))
        if when != "before":
            groups["temporal"].append((x, y))
        if records[left - 1]["label"] == 0:
            groups["previousControl"].append((x, y))
        lead = g["timing"].get("lead")
        bucket = "missing"
        if (
            lead is not None
            and lead + a["swapNs"] - a["submissionNs"] - r["swapFromReturn"] > 0
        ):
            bucket = str(lead // 10000)
        groups[f"lead/{t // 100000000}/{g['eligible']}/{bucket}"].append((x, y))
        for lag in (1, 2):
            if j + lag < len(gaps):
                groups[f"lag{lag}"].append((x, gaps[j + lag]["extra"]))
    stats = []
    for k in (0, 1):
        rows = [r for r in records if r["label"] == k]
        check(rows, "missing assignment")
        stats.append(
            dict(
                count=len(rows),
                **{
                    key: ranks([r[key] for r in rows])
                    for key in (
                        "requested",
                        "hold",
                        "overshoot",
                        "vulkan",
                        "wrapper",
                        "swapFromReturn",
                        "swapFromRelease",
                    )
                },
            )
        )
    return {
        "timing": stats,
        "separation": stats[1]["swapFromReturn"][0] - stats[0]["swapFromReturn"][0],
        "ordering": dict(Counter(g["ordering"] for g in gaps if "ordering" in g)),
        "groups": {
            k: contrast(groups[k])
            for k in sorted(
                set(groups)
                | {
                    "primary",
                    "temporal",
                    "continuation",
                    "lag1",
                    "lag2",
                    "tail",
                    "beforeDelivery",
                }
            )
        },
    }


def sensitivity(values):
    def med(v):
        return ranks(v)[0] if v else None

    return {
        "n": len(values),
        "median": med(list(values.values())),
        "sessions": [
            med([v for i, v in values.items() if i // 8 == s]) for s in range(2)
        ],
        "omitted": {
            str(i): med([v for j, v in values.items() if j != i]) for i in values
        },
        "positive": sum(v > 0 for v in values.values()),
        "negative": sum(v < 0 for v in values.values()),
    }


def direction(values):
    s = sensitivity(values)
    if len(values) < 14 or min(sum(i // 8 == j for i in values) for j in range(2)) < 6:
        return None
    for d in (1, -1):
        if (
            sum(d * v > 0 for v in values.values()) >= 0.85 * len(values)
            and all(d * v >= 10 for v in s["sessions"])
            and all(d * v > 0 for v in s["omitted"].values())
        ):
            return d
    return 0


def endpoint(processes, key):
    arms = {}
    for arm in "AB":
        arms[arm] = {
            i // 2: p["groups"][key]["pp"]
            for i, p in enumerate(processes)
            if p["arm"] == arm and p["groups"][key]["adequate"]
        }
    a, b = arms.values()
    paired = {i: b[i] - a[i] for i in a.keys() & b.keys()}
    pair = sensitivity(paired)
    sham, d = direction(a), direction(b)
    temporal = sensitivity(
        {
            i // 2: p["groups"]["temporal"]["pp"]
            for i, p in enumerate(processes)
            if i // 2 in b
            and p["arm"] == "B"
            and p["groups"]["temporal"]["pp"] is not None
        }
    )
    checks = [*pair["sessions"], *pair["omitted"].values()]
    if key == "primary":
        checks.extend(temporal["sessions"])
    passed = bool(d and sham == 0 and all(v is not None and d * v > 0 for v in checks))
    order = {
        arm: {
            o: sensitivity(
                {i: v for i, v in vals.items() if processes[2 * i]["arm"] == o}
            )
            for o in "AB"
        }
        for arm, vals in {**arms, "paired": paired}.items()
    }
    return {
        "A": sensitivity(a),
        "B": sensitivity(b),
        "order": order,
        "paired": pair,
        "temporal": temporal,
        "sham": sham,
        "direction": d,
        "effect": d if passed else 0,
    }


def decide(processes):
    endpoints = {
        k: endpoint(processes, k) for k in ("primary", "continuation", "lag1", "lag2")
    }
    primary = endpoints["primary"]
    b = {
        i // 2: p
        for i, p in enumerate(processes)
        if p["arm"] == "B" and p["groups"]["primary"]["adequate"]
    }
    separation = sensitivity({i: p["separation"] for i, p in b.items()})
    holds = [p["timing"][1]["hold"] for p in b.values()]
    fidelity = (
        all(h[0] >= DELAY for h in holds)
        and sum(h[0] <= 300000 and h[1] <= 500000 for h in holds) >= 14
        and all(v >= 150000 for v in separation["sessions"])
    )
    if primary["direction"] is None or primary["sham"] is None:
        recommendation = "native uninterrupted deadlines"
    elif not fidelity or primary["sham"]:
        recommendation = "intervention integrity"
    elif primary["effect"]:
        recommendation = (
            "render-thread availability"
            if primary["effect"] > 0
            else "pacing and coalescence"
        )
    elif any(v["effect"] for v in endpoints.values()):
        recommendation = "cadence history"
    else:
        recommendation = "native uninterrupted deadlines"
    return {
        "endpoints": endpoints,
        "separation": separation,
        "fidelity": fidelity,
        "recommendation": recommendation,
    }
