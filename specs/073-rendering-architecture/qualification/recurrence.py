"""M5.22 paired presentation timing. All offsets in ns from left submission."""

from collections import Counter

import onset
from acceptance import check
from presentation import ranks


def annotate(trace, detail):
    links = {
        e["serial"]: e["linked"]["present"]
        for phase in ("warmup", "events", "tail")
        for e in detail[phase]
    }
    for g in trace["gaps"]:
        left, right = g["renders"]
        g["elapsed"] = (
            trace["frames"][right]["submissionNs"] - trace["bounds"]["measurement"]
        )
        call = links.get(left)
        g["present"] = call
        if call is None:
            continue
        a, b = call
        t = g["timing"]
        check(b - a == t["left.linked.present"] >= 0, "presentation duration")
        if "lead" in t:
            t.update(
                riseMinusSubmit=-t["lead"],
                riseMinusEntry=-t["lead"] - a,
                riseMinusReturn=-t["lead"] - b,
            )
        for i, d in enumerate(g["deliveries"][:2], 1):
            t[f"delivery{i}MinusEntry"] = d[2] - a
            t[f"delivery{i}MinusReturn"] = d[2] - b
        if len(g["deliveries"]) > 1:
            check(
                t["presentEndMinusSecond"] == -t["delivery2MinusReturn"],
                "delivery identity",
            )


def nearest(gaps, i, reference, tolerance, lead_first):
    g = gaps[i]
    lead = g["timing"].get("lead")
    if lead is None:
        return None
    choices = []
    for j, h in enumerate(gaps):
        if (
            h["kind"] != reference
            or h["phase"] != g["phase"]
            or h["eligible"] != g["eligible"]
        ):
            continue
        x = h["timing"].get("lead")
        if x is None or (x > 0) - (x < 0) != (lead > 0) - (lead < 0):
            continue
        diff = abs(x - lead)
        if diff <= tolerance:
            choices.append(
                (diff, abs(i - j), j) if lead_first else (abs(i - j), diff, j)
            )
    return min(choices)[2] if choices else None


def clipped(call, cut):
    a, b = call
    return max(0, min(b, cut) - a)


def pair(gaps, i, j):
    p = {"case": i, "control": j}
    if j is None:
        return p
    g, h = gaps[i], gaps[j]
    cut = g["timing"].get("secondMinusSubmission")
    if cut is None or not g["present"] or not h["present"]:
        return p
    a, b = g["present"]
    c, d = h["present"]
    x, y = clipped((a, b), cut), clipped((c, d), cut)
    return dict(
        p,
        cut=cut,
        caseFull=b - a,
        controlFull=d - c,
        caseClip=x,
        controlClip=y,
        primary=x - (d - c),
        symmetric=x - y,
        lead=g["timing"]["lead"] - h["timing"]["lead"],
        state="completed"
        if b < cut
        else "returnTie"
        if b == cut
        else "active"
        if a < cut
        else "entryTie"
        if a == cut
        else "later",
    )


def summary(pairs):
    rows = [p for p in pairs if "primary" in p]
    return {
        "total": len(pairs),
        "matched": len(rows),
        "controls": len({p["control"] for p in rows}),
        "states": Counter(p["state"] for p in rows),
        "nonpositive": [p["case"] for p in rows if p["primary"] <= 0],
        "ranks": {
            k: ranks([p[k] for p in rows])
            for k in (
                "primary",
                "symmetric",
                "lead",
                "caseFull",
                "controlFull",
                "caseClip",
                "controlClip",
            )
            if rows
        },
    }


def compare(gaps):
    out = {}
    for reference, kind in onset.STATES:
        for phase in sorted({g["phase"] for g in gaps}):
            indices = [
                i
                for i, g in enumerate(gaps)
                if g["phase"] == phase and g["kind"] == kind
            ]
            if not indices:
                continue
            key = phase + "/" + kind
            for tol, first in [
                (10000, False),
                (25000, False),
                (50000, False),
                (10000, True),
            ]:
                pairs = [
                    pair(gaps, i, nearest(gaps, i, reference, tol, first))
                    for i in indices
                ]
                name = key + ("/lead" if first else "/" + str(tol))
                out[name] = dict(summary(pairs), pairs=pairs)
                if first or tol != 10000:
                    continue
                out[key + "/local"] = summary(
                    [
                        p
                        for p in pairs
                        if p["control"] is not None
                        and abs(p["case"] - p["control"]) <= 10
                    ]
                )
                if phase == "measurement":
                    for label, start, end in (
                        ("first", 0, 500000000),
                        ("quarter", 750000000, 1000000000),
                        ("final100", 900000000, 1000000000),
                    ):
                        out[key + "/" + label] = summary(
                            [
                                p
                                for p in pairs
                                if start <= gaps[p["case"]]["elapsed"] < end
                            ]
                        )
    return out


PRIMARY = "measurement/onset/10000"


def aggregate(rows):
    return {
        k: ranks([r["ranks"][k][0] for r in rows])
        for k in ("primary", "symmetric")
        if rows
    }


def decide(processes, metrics):
    interference = [k for k in ("framesPercent", "rate") if metrics[k]["effect"]] + [
        k for k in ("gpu", "quarter") if metrics[k]["flag"]
    ]
    groups = {}
    for key in sorted(set().union(*(p["matches"] for p in processes))):
        rows = {
            p["position"]: p["matches"][key]
            for p in processes
            if p["matches"].get(key, {}).get("matched")
        }
        if key == PRIMARY:
            rows = {
                i: r
                for i, r in rows.items()
                if r["matched"] >= 5 and r["controls"] >= 3
            }
        sessions = [
            aggregate([r for i, r in rows.items() if (i - 1) // 16 == s])
            for s in range(2)
        ]
        orders = {
            order: aggregate(
                [
                    rows[p["position"]]
                    for p in processes
                    if p["order"] == order and p["position"] in rows
                ]
            )
            for order in ("AB", "BA")
        }
        groups[key] = {
            "combined": aggregate(list(rows.values())),
            "sessions": sessions,
            "orders": orders,
            "contributors": list(rows),
            "positive": sum(r["ranks"]["primary"][0] > 0 for r in rows.values()),
            "omissions": {
                str(i): aggregate([r for j, r in rows.items() if i != j]) for i in rows
            },
        }
    g = groups.get(PRIMARY, {})
    ids = g.get("contributors", [])
    passed = (
        len(ids) >= 14
        and 6 <= sum(i <= 16 for i in ids) <= len(ids) - 6
        and 100 * g["positive"] >= 85 * len(ids)
        and all(min(s["primary"][0], s["symmetric"][0]) > 0 for s in g["sessions"])
        and all(o["primary"][0] > 0 for o in g["omissions"].values())
    )
    return {"interference": interference, "recurrence": passed, "groups": groups}
