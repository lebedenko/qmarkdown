"""M5.6 motion intervention and retained scene graph alignment."""

import hashlib
import json
import math
import struct
from collections import Counter

from acceptance import check
from startup import stats
from updates import SURFACE, timeline


def matrix_point(point):
    # QMatrix4x4 stores single precision translations.
    return list(struct.unpack("ff", struct.pack("ff", *point)))


POLICIES = {
    "control": (False, False),
    "skipfirst": (True, False),
    "firstonly": (False, True),
    "suppress": (True, True),
}


TIMING = {
    "control": (False, False),
    "skipfirst": (True, False),
    "earlyfirst": (True, False),
}


def decisions(raw, treatment, phase=False, covered=None):
    initial, recurring = treatment, treatment
    if phase and covered is None:
        initial, recurring = (POLICIES | TIMING)[raw["alignment"]["variant"]]
    tick = 0
    s = raw["startup"]
    e = raw["updateTrace"]["events"]
    active = finished = False
    revision = layouts = motion = 0
    rows = []
    calculations = []
    for i, (ns, name, value, pending) in enumerate(e):
        prior = e[i - 1][1] if i else None
        if name == "setter" and phase:
            check(active and value == tick + 1, "tick outside motion")
            tick = value
        elif name == "beginMotion":
            check(
                not active
                and not finished
                and value == int(initial)
                and s["motionNs"] <= ns <= s["motionNs"] + s["updates"][0]["advanceNs"],
                "motion start",
            )
            active = True
        elif name == "endMotion":
            check(
                active
                and value == 0
                and ns >= s["motionNs"] + s["updates"][-1]["returnNs"],
                "motion end",
            )
            active = False
            finished = True
        elif name in ("layout", "reset"):
            layouts = value
        elif name == "animating":
            check(i + 1 < len(e) and e[i + 1][1] == "calculate", "missing calculation")
        elif name == "calculate":
            calculations.append(ns)
            check(prior == "animating" and value == revision, "calculation order")
        elif name == "assigned":
            revision += 1
            check(prior == "calculate" and value == revision, "assignment order")
            suppress = (
                revision in covered
                if covered is not None
                else active and (initial if tick == 1 else recurring)
            )
            check(
                i + 1 < len(e)
                and e[i + 1][1] == ("suppressed" if suppress else "alignment"),
                "alignment intervention",
            )
            if phase:
                check(not active or tick, "assignment before first tick")
                ticks = raw["alignment"]["ticks"]
                check(
                    revision <= len(ticks)
                    and type(ticks[revision - 1]) is int
                    and ticks[revision - 1] == (tick if active else 0),
                    "assignment tick",
                )
            motion += active
        elif name in ("alignment", "suppressed"):
            check(i + 1 < len(e), "missing decision return")
            after = e[i + 1]
            check(
                prior == "assigned"
                and value == layouts
                and after[1] == "surfaceReturn",
                "decision order",
            )
            check(
                name != "suppressed" or pending == after[3],
                "suppression changed pending",
            )
            check(
                revision <= len(raw["alignment"]["assignments"]), "missing assignment"
            )
            rows.append(
                {
                    "revision": revision,
                    "ns": ns,
                    "offset": raw["alignment"]["assignments"][revision - 1],
                    "motion": active,
                    **({"tick": tick if active else 0} if phase else {}),
                    "executed": name == "alignment",
                    "before": pending,
                    "after": after[3],
                }
            )
    check(
        finished and motion and revision == len(raw["alignment"]["assignments"]),
        "missing decisions",
    )
    if phase:
        check(
            tick == len(s["updates"]) and len(raw["alignment"]["ticks"]) == revision,
            "tick coverage",
        )
        if covered is None:
            check(sum(r["tick"] == 1 for r in rows) == 1, "ambiguous first tick")
    last = 0
    for render, stamp in zip(s["renders"], calculations):
        check(
            last < stamp <= render["syncStartNs"], "calculation outside sync interval"
        )
        last = render["syncStartNs"]
    check(len(calculations) >= len(s["renders"]), "missing sync calculation")
    return rows


def matrices(raw, rows):
    a = raw["alignment"]
    offsets = [[0, 0], *a["assignments"]]
    for p in offsets:
        check(
            len(p) == 2
            and all(type(x) in (float, int) and math.isfinite(x) for x in p),
            "offset",
        )
    previous = None
    paints = revision = 0
    states = Counter()
    distances = []
    runs = []
    streak = 0
    details = []
    for f, g, row in zip(
        raw["startup"]["renders"],
        raw["updateTrace"]["generations"],
        a["sync"],
        strict=True,
    ):
        ns = f["syncStartNs"]
        while revision < len(rows) and rows[revision]["ns"] <= ns:
            revision += 1
        rev, x, y, count, node = row
        check(
            type(rev) is int and rev == revision and [x, y] == offsets[rev],
            "requested alignment",
        )
        check(type(count) is int and count in (paints, paints + 1), "paint sequence")
        check((node is None) == (g[2] == 0), "node presence")
        if node is not None:
            check(
                len(node) == 3
                and type(node[0]) is int
                and all(type(v) in (int, float) and math.isfinite(v) for v in node[1:]),
                "matrix values",
            )
        state = "absent"
        distance = 0
        if count > paints:
            check(
                node == [rev, *matrix_point([x, y])] and g[4] == g[3],
                "painted alignment",
            )
            state = "painted"
        elif node is not None:
            check((node, g[4]) == previous, "retained alignment")
            state = "retained"
        previous = (node, g[4])
        paints = count
        states[state] += 1
        if node is not None:
            distance = math.dist(matrix_point([x, y]), node[1:])
        details.append(
            {
                "state": state,
                "requested": [rev, x, y],
                "applied": node,
                "displacement": distance,
            }
        )
        if distance:
            if not streak:
                runs.append({"startNs": ns, "length": 0, "recoveryNs": None})
            streak += 1
            runs[-1]["length"] = streak
            distances.append(distance)
        elif streak:
            if node is not None:
                runs[-1]["recoveryNs"] = ns - runs[-1]["startNs"]
            streak = 0
    maximum = max(distances, default=0)
    return {
        "states": dict(states),
        "mismatches": len(distances),
        "longestRun": max((r["length"] for r in runs), default=0),
        "maxLogical": maximum,
        "maxPhysical": maximum * a["dpr"],
        "runs": runs,
        "recoveryMs": stats(
            [{"catchUp": r["recoveryNs"]} for r in runs if r["recoveryNs"] is not None]
        ),
        "sync": details,
    }


def validate_alignment(raw, variant, dpr, phase=False, timing=False):
    phase = phase or timing
    a = raw["alignment"]
    check(
        variant
        in (TIMING if timing else POLICIES if phase else ("control", "treatment"))
        and ("ticks" in a) == phase
        and a["variant"] == variant
        and a["dpr"] == dpr,
        "alignment identity",
    )
    rows = decisions(raw, variant == "treatment", phase)
    if timing:
        events = raw["updateTrace"]["events"]
        start = next(i for i, e in enumerate(events) if e[1] == "setter")
        first = next(f for f in raw["startup"]["renders"] if f["tick"] == 1)
        # A layout result may arrive while waiting for delivery.
        names = [
            name
            for ns, name, _, _ in events[start:]
            if ns <= first["syncStartNs"]
            and name not in ("published", "publication", "surfaceReturn")
        ]
        expected = [
            "setter",
            "set",
            *(["early", "earlyReturn"] if variant == "earlyfirst" else []),
            "explicit",
            "updated",
            "delivery",
            "animating",
            "calculate",
            "assigned",
            "alignment" if variant == "control" else "suppressed",
        ]
        check(names[: len(expected)] == expected, "first synchronization order")
    report = matrices(raw, rows)
    return {
        "variant": variant,
        "decisions": len(rows),
        "suppressed": sum(not r["executed"] for r in rows),
        "mismatches": report["mismatches"],
        "sha256": hashlib.sha256(json.dumps(a, sort_keys=True).encode()).hexdigest(),
    }


def describe(raw, row):
    result = timeline(raw, row["startup"]["boundariesNs"])
    result.update(
        startup=row["startup"],
        motion=row.get("motion"),
        status=row["status"],
        failures=row.get("failures", []),
    )
    if "alignment" in raw:
        rows = decisions(
            raw, raw["alignment"]["variant"] == "treatment", "ticks" in raw["alignment"]
        )
        result.update(
            variant=raw["alignment"]["variant"],
            decisions=rows,
            alignment=matrices(raw, rows),
        )
    return result


def indicators(result):
    """Comparable per-process measures, without pooling ticks across launches."""
    gaps = [g for g in result["gaps"] if g["phase"] == "measurement"]
    extra = [
        result["frames"][item["serial"]]["evidence"]
        for g in gaps
        for item in g["intervening"]
    ]
    return {
        "status": result["status"],
        "measuredGaps": len(gaps),
        "extraRenders": len(extra),
        "alternatingGaps": sum(g["delta"] == 2 for g in gaps),
        "raisedBy": dict(
            Counter(source for e in extra for source in e["pendingRaisedBy"])
        ),
        "withoutSurface": sum(not SURFACE.intersection(e["candidates"]) for e in extra),
        "serialDifferences": result["serialDifferences"],
        "startup": result["startup"]["first"],
        "submissionIntervalMs": result["startup"]["measured"]["all"].get("interval"),
        "motion": result["motion"],
        "mismatches": result.get("alignment", {}).get("mismatches"),
    }
