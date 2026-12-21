"""M5.5 offline render timeline. Absolute capture ns and nearest-rank ms."""

import hashlib
import json
from collections import Counter
from itertools import pairwise

from acceptance import check
from startup import kind, stats


def render_stats(frames):
    return {
        "count": len(frames),
        "short": sum(kind(f) == "short" for f in frames),
        "long": sum(kind(f) == "long" for f in frames),
        "nominal240Hz": sum(not f.get("refreshNs") for f in frames),
        "durationsMs": stats(
            [
                {
                    "sync": f["syncEndNs"] - f["syncStartNs"],
                    "render": f["submissionNs"] - f["renderStartNs"],
                    "swap": f["swapNs"] - f["submissionNs"],
                }
                for f in frames
            ]
        ),
    }


def timeline(raw, boundaries):
    s = raw["startup"]
    refresh = {f["tick"]: f.get("refreshNs") for f in raw["frames"]}
    frames = [
        dict(r, serial=i, refreshNs=refresh.get(r["tick"]))
        for i, r in enumerate(s["renders"])
    ]
    ticks = [f for f in frames if f["tick"]]
    for f, u in zip(ticks, s["updates"], strict=True):
        f.update({k: v + s["motionNs"] for k, v in u.items()})
    if "updateTrace" in raw:
        correlate(frames, raw["updateTrace"])
    gaps = []
    for a, b in pairwise(ticks):
        extra = frames[a["serial"] + 1 : b["serial"]]
        gaps.append(
            {
                "tick": a["tick"],
                "delta": b["serial"] - a["serial"],
                "phase": "warmup"
                if b["submissionNs"] < boundaries["measurement"]
                else "measurement"
                if b["submissionNs"] < boundaries["end"]
                else "tail",
                "intervening": [
                    dict(
                        serial=f["serial"],
                        **{
                            k: f["syncStartNs"] - v
                            for k, v in {
                                "returnNs": a["returnNs"],
                                "advanceNs": b["advanceNs"],
                                "requestNs": b["requestNs"],
                                "updatedNs": b["updatedNs"],
                            }.items()
                        },
                    )
                    for f in extra
                ],
            }
        )
    intervening = [e for g in gaps for e in g["intervening"]]
    return {
        "events": raw.get("updateTrace", {}).get("events", []),
        "renders": len(frames),
        "ticks": len(ticks),
        "boundariesNs": boundaries,
        "serialDifferences": {
            phase: dict(Counter(str(g["delta"]) for g in gaps if g["phase"] == phase))
            for phase in ("warmup", "measurement", "tail")
        },
        "armed": render_stats(ticks),
        "unarmed": render_stats([f for f in frames if not f["tick"]]),
        "intervening": render_stats([frames[e["serial"]] for e in intervening]),
        "syncBeforeMs": stats(
            [
                {k: -v for k, v in e.items() if k != "serial"}
                for e in intervening
                if e["returnNs"] <= 0
            ]
        ),
        "reverseToTen": [
            f["serial"]
            for f in frames
            if boundaries["reverse"] <= f["swapNs"]
            and f["serial"] <= ticks[min(9, len(ticks) - 1)]["serial"]
        ],
        "frames": frames,
        "gaps": gaps,
    }


SURFACE = {
    "publication",
    "early",
    "alignment",
    "highlights",
    "invalidate",
    "selection",
    "focus",
    "clear",
    "color",
}
CALLS = {
    "traverse": "traversed",
    "setter": "set",
    "explicit": "updated",
    "delivery": "delivered",
    **dict.fromkeys(SURFACE, "surfaceReturn"),
    "early": "earlyReturn",
}
MOTION = ("setter", "set", "explicit", "updated")


def validate_trace(raw, alignment=False, early=False, *, deferred=0):
    """Called after startup.capture has matched all authoritative rows."""
    trace, s = raw["updateTrace"], raw["startup"]
    events, generations = trace["events"], trace["generations"]
    check(type(trace["version"]) is int and trace["version"] == 1, "updates schema")
    check(
        type(trace["count"]) is int and 0 < len(events) == trace["count"] <= 131072,
        "event count",
    )
    check(len(generations) == len(s["renders"]), "generation count")
    calls = {**CALLS, "suppressed": "surfaceReturn"} if alignment else CALLS
    previous = 0
    stack = []
    motion = []
    traversal = []
    counts = Counter()
    for ns, name, value, pending in events:
        check(
            type(ns) is int
            and 0 < ns
            and previous <= ns
            and type(value) is int
            and value >= 0
            and type(pending) is bool,
            "event stamps",
        )
        previous = ns
        counts[name] += 1
        if name in calls:
            stack.append((calls[name], value))
        elif alignment and name in (
            "beginMotion",
            "endMotion",
            "calculate",
            "assigned",
        ):
            continue
        elif name in calls.values():
            check(stack and stack.pop() == (name, value), "unpaired event")
        else:
            check(
                name in ("layout", "reset", "published", "animating"), "unknown event"
            )
        if name in ("animating", "delivery", "delivered"):
            check(value == 0, "unexpected event value")
        if name == "traverse":
            check(ns < s["motionNs"], "late traversal")
            traversal.append(value)
        if name in MOTION:
            motion.append((ns, name, value))
    check(
        not stack
        and all(
            counts[k]
            for k in ("delivery", "animating", "layout", "published", "publication")
        ),
        "missing events",
    )
    check(counts["early"] == counts["earlyReturn"] == int(early), "early request count")
    if early:
        i = next(i for i, e in enumerate(events) if e[1] == "early")
        check(
            i > 0
            and [e[1:3] for e in events[i - 1 : i + 3]]
            == [[name, 1] for name in ("set", "early", "earlyReturn", "explicit")]
            and events[i + 1][0] <= s["motionNs"] + s["updates"][0]["requestNs"],
            "early request order",
        )
    check(traversal == list(range(1, 61)) * 2, "traversal count")
    check(counts["publication"] + deferred == counts["published"], "publication count")
    check(len(motion) == 4 * len(s["updates"]), "motion events")
    for i, u in enumerate(s["updates"]):
        group = motion[4 * i : 4 * i + 4]
        check(
            [(name, v) for _, name, v in group] == [(name, i + 1) for name in MOTION],
            "setter order",
        )
        a, b, c, d = [ns - s["motionNs"] for ns, _, _ in group]
        check(
            u["advanceNs"] <= a <= b <= u["requestNs"] <= c <= d <= u["updatedNs"],
            "motion stamps",
        )
    requested = published = pos = painted = 0
    publications = [0]
    for render, g in zip([*s["renders"], None], [*generations, None], strict=True):
        start = pos
        while pos < len(events) and (
            render is None or events[pos][0] <= render["syncStartNs"]
        ):
            _, name, v, _ = events[pos]
            if name in ("layout", "reset"):
                check(v == requested + 1, "layout sequence")
                requested = v
                if name == "reset":
                    published = 0
            elif name == "published":
                check(v == requested > 0, "publication sequence")
                published = v
                publications.append(v)
            elif name == "publication":
                check(
                    v == published > 0 and pos and events[pos - 1][1] == "published",
                    "publication update",
                )
            pos += 1
        if render is None:
            break
        if render["tick"]:
            check(
                any(e[1] == "animating" for e in events[start:pos]),
                "missing motion animation",
            )
        check(
            len(g) == 5
            and all(type(v) is int for v in g)
            and g[:2] == [requested, published]
            and g[3] == len(publications) - 1
            and g[4] in (0, painted, g[3])
            and g[2] == publications[g[4]]
            and g[2] <= published,
            "generation mismatch",
        )
        painted = g[4]
    check(any(g[2] for g in generations), "missing composition")
    return {
        "events": dict(counts),
        "renders": len(generations),
        "sha256": hashlib.sha256(
            json.dumps(trace, sort_keys=True).encode()
        ).hexdigest(),
    }


def classify(events, previous, current, armed=False):
    """Retain competing calls, including pending work from the preceding sync."""
    delivery = next((e[0] for e in reversed(events) if e[1] == "delivery"), None)
    requests = []
    for i, (ns, name, value, pending) in enumerate(events):
        if name not in SURFACE | {"setter", "explicit", "traverse"}:
            continue
        after = next(
            (e[3] for e in events[i + 1 :] if e[1] == CALLS[name] and e[2] == value),
            None,
        )
        requests.append(
            {
                "ns": ns,
                "source": name,
                "value": value,
                "before": pending,
                "beforeDelivery": delivery is not None and ns < delivery,
                "after": after,
            }
        )
    candidates = sorted({r["source"] for r in requests})
    newer = current > previous
    targets = []
    if newer and any(
        r["source"] == "publication" and r["value"] == current for r in requests
    ):
        targets.append("layout publication")
    if (SURFACE - {"publication"}).intersection(candidates):
        targets.append("surface invalidation")
    if len(requests) > 1:
        targets.append("update coalescing")
    if not armed and current == previous and not SURFACE.intersection(candidates):
        targets.append("render loop")
    raised = [r for r in requests if not r["before"] and r["after"]]
    return {
        "content": "newer" if newer else "repeat" if current == previous else "cleared",
        "requests": requests,
        "candidates": candidates,
        "investigate": targets,
        "pendingRaisedBy": [r["source"] for r in raised],
        "alreadyPending": sum(r["before"] for r in requests),
        "attribution": raised[0]["source"]
        if len(candidates) == len(raised) == 1
        and targets
        and raised[0]["beforeDelivery"]
        and (raised[0]["source"] != "publication" or "layout publication" in targets)
        else "inconclusive",
    }


def correlate(frames, trace):
    events = trace["events"]
    pos = carry = previous = painted = 0
    for f, g in zip(frames, trace["generations"], strict=True):
        start = pos
        while pos < len(events) and events[pos][0] <= f["syncStartNs"]:
            pos += 1
        f.update(
            requested=g[0],
            published=g[1],
            composed=g[2],
            publication=g[3],
            paintedPublication=g[4],
            samePublication=painted == g[4],
            eventRange=[start, pos],
        )
        f["evidence"] = classify(events[carry:pos], previous, g[2], bool(f["tick"]))
        previous, painted = g[2], g[4]
        # An update made during delivery can queue work for the following render.
        carry = next(
            (
                i + 1
                for i in range(pos - 1, start - 1, -1)
                if events[i][1] == "delivery"
            ),
            pos,
        )
