"""M5.18 offline calibrated swap and submission spacing decomposition."""

import hashlib
import json
from fractions import Fraction

import drift
import overhead
import power
import power_analysis as timing
import stability
from acceptance import check
from power_analysis import BIN, SECOND
from presentation import ranks

BASE = power.BASE.with_name("m518")
GROUPS = ("m515", "m516", "m517A", "m517B")
RENDER = ("lead", "execution", "residual", "swap")
REST = ("advance", "update", "sync", "toRender", "render", "unassigned")
GAP = ("previous", "intervening", "remaining", "spacing", *REST, "extra")


def split(e):
    s = e["at"]
    a, b = e["markers"]
    w = s + e["swap"]
    check(all(type(t) is int for t in (s, a, b, w)) and a < b and s <= w, "timestamps")
    e.update(lead=a - s, execution=b - a, residual=w - b)
    check(sum(e[k] for k in RENDER[:3]) == e["swap"], "swap identity")


def gap(events, startup, left, right):
    first, last = events[left], events[right]
    check(last["delta"] == right - left, "render count")
    parts = dict.fromkeys(REST, 0)
    origin = first["at"] - startup["renders"][left]["submissionNs"]
    u = startup["updates"][last["tick"] - 1]
    advance, request, updated = (
        startup["motionNs"] + u[k] for k in ("advanceNs", "requestNs", "updatedNs")
    )
    for i in range(left + 1, right + 1):
        prev = events[i - 1]
        w = prev["at"] + prev["swap"] - origin
        f = startup["renders"][i]
        a, b, c, s = (
            f[k] for k in ("syncStartNs", "syncEndNs", "renderStartNs", "submissionNs")
        )
        check(w <= a <= b <= c <= s and s + origin == events[i]["at"], "CPU order")
        # Only count the portion of the target tick's GUI work outside swaps and sync/render.
        x, y, z = (min(a, max(w, t)) for t in (advance, request, updated))
        parts["advance"] += y - x
        parts["update"] += z - y
        parts["unassigned"] += a - w - (z - x)
        parts["sync"] += b - a
        parts["toRender"] += c - b
        parts["render"] += s - c
    total = sum(parts.values())
    other = sum(e["swap"] for e in events[left + 1 : right])
    check(
        first["swap"] + other + total == last["spacing"] == last["at"] - first["at"],
        "gap identity",
    )
    return dict(
        **parts,
        previous=first["swap"],
        intervening=other,
        remaining=total,
        spacing=last["spacing"],
        extra=right - left - 1,
    )


def measurement(row, startup):
    events = row["events"]
    start = row["start"]
    measured = []
    previous = None
    for i, e in enumerate(events):
        inside = start <= e["at"] < start + SECOND
        check(inside == (e["phase"] == "measurement"), "phase")
        if inside:
            split(e)
            measured.append(e)
            if e["tick"]:
                check(previous is not None, "missing preceding submission")
                e["gap"] = gap(events, startup, previous, i)
        if e["tick"]:
            previous = i
    check(
        len(measured) == row["windows"]["measurement"]["renders"]
        and sum(bool(e["tick"]) for e in measured)
        == row["windows"]["measurement"]["frames"],
        "measurement totals",
    )
    return measured


def distribution(rows, keys):
    result = {"count": len(rows)}
    for k in keys:
        values = [e[k] for e in rows]
        if values:
            result[k] = dict(
                sum=sum(values),
                mean=sum(values) / len(values),
                **dict(zip(("median", "p95", "p99", "max"), ranks(values))),
            )
    return result


def window(events, a, b):
    rows = [e for e in events if a <= e["at"] < b]
    armed = [e for e in rows if e["tick"]]
    return {
        "start": a,
        "end": b,
        "all": distribution(rows, RENDER),
        "armed": distribution(armed, RENDER),
        "unarmed": distribution([e for e in rows if not e["tick"]], RENDER),
        "gaps": distribution([e["gap"] for e in armed], GAP),
        "cadence": overhead.gap_stats(armed),
    }


def changes(before, after):
    result = {}
    for key in ("all", "armed", "unarmed", "gaps"):
        x, y = before[key], after[key]
        result[key] = {"count": y["count"] - x["count"]}
        for k in (x.keys() & y.keys()) - {"count"}:
            result[key][k] = {
                stat: v - x[k][stat] for stat, v in y[k].items() if stat != "sum"
            }
    x, y = before["cadence"]["rate"], after["cadence"]["rate"]
    result["rate"] = y - x if None not in (x, y) else None
    # Price extra renders at the baseline cost, then reprice the final mix.
    base, final = before["gaps"], after["gaps"]
    result["extraCost"] = result["durationCost"] = None
    if base["count"] and final["count"] and base["extra"]["sum"]:
        price = base["intervening"]["sum"] / base["extra"]["sum"]
        result["extraCost"] = price * result["gaps"]["extra"]["mean"]
        result["durationCost"] = (
            result["gaps"]["intervening"]["mean"] - result["extraCost"]
        )
    return result


def dominance(before, after, error):
    if not before["count"] or not after["count"]:
        return None

    def change(k):
        return Fraction(after[k]["sum"], after["count"]) - Fraction(
            before[k]["sum"], before["count"]
        )

    swap, delay = change("swap"), change("residual")
    return {
        name: swap > 0 and 4 * (delay + shift) >= 3 * swap
        for name, shift in (("low", -2 * error), ("nominal", 0), ("high", 2 * error))
    } | {"share": float(delay / swap) if swap > 0 else None}


def around(events, start, t):
    before = window(events, t - BIN, t) if t - BIN >= start else None
    after = window(events, t, t + BIN) if t + BIN <= start + SECOND else None
    return {
        "before": before,
        "after": after,
        "change": changes(before, after) if before and after else None,
    }


def residual_onset(events, start):
    # Apply the unchanged armed swap detector to the signed residuals.
    return timing.onsets([dict(e, swap=e["residual"]) for e in events], start)["swap"]


def process(row, path, group, index):
    data = path.read_bytes()
    check(hashlib.sha256(data).hexdigest() == row["sha256"], "changed render evidence")
    startup = json.loads(data.splitlines()[2])["startup"]
    events = measurement(row, startup)
    start = row["start"]
    error = max(row["deviationNs"]) + abs(row["driftNs"])
    onset = dict(row["onset"])
    onset["residual"] = residual_onset(events, start)
    baseline = window(events, start, start + 5 * BIN)

    def compare(a, b):
        w = window(events, a, b)
        w["change"] = changes(baseline, w)
        w["support"] = {
            k: dominance(baseline[k], w[k], error) for k in ("all", "armed", "unarmed")
        }
        return w

    bins = [compare(t, t + BIN) for t in range(start, start + SECOND, BIN)]
    brackets = []
    for c in row.get("observer", {}).get("changes", []):
        a, b = c["bracket"]
        brackets.append(
            {
                "bracket": [a, b],
                "old": c["old"],
                "new": c["new"],
                "phase": c["phase"],
                "relation": {
                    **c["relation"],
                    "residual": timing.relation(a, b, onset["residual"], 0),
                },
            }
        )
    check(
        sum(w["gaps"]["count"] for w in bins) == row["windows"]["measurement"]["gaps"]
        and sum(w["cadence"]["extra"] for w in bins)
        == row["windows"]["measurement"]["extra"],
        "cadence totals",
    )
    return {
        "group": group,
        "index": index,
        "start": start,
        "error": error,
        "drift": row["driftNs"],
        "deviations": row["deviationNs"],
        "late": row["late"],
        "onset": onset,
        "differences": timing.differences(onset),
        "brackets": brackets,
        "around": {
            k: around(events, start, t) for k, t in onset.items() if t is not None
        },
        "baseline": baseline,
        "bins": bins,
        "quarter": compare(start + 750_000_000, start + SECOND),
        "events": events,
    }


def decision(votes):
    n = len(votes)
    total = sum(votes.values())
    omitted = {name: total - v for name, v in votes.items()}
    return {
        "count": n,
        "support": total,
        "omitted": omitted,
        "passes": total * 100 >= 85 * n
        and all(v * 100 >= 85 * (n - 1) for v in omitted.values()),
    }


def summarize(rows, gpu):
    selected = [
        r for r in rows if (r["onset"]["gpu"] is not None if gpu else r["late"])
    ]
    check(
        [sum(r["group"] == g for r in selected) for g in GROUPS]
        == ([1, 1, 3, 4] if gpu else [1, 1, 3, 2]),
        "detector replay",
    )

    def vote(r, kind, level):
        w = r["bins"][-1] if gpu else r["quarter"]
        d = w["support"][kind]
        return bool(d and d[level])

    result = {}
    for kind in ("all", "armed", "unarmed"):
        result[kind] = {}
        for level in ("low", "nominal", "high"):
            votes = {
                r["group"] + "-" + str(r["index"]): vote(r, kind, level)
                for r in selected
            }
            d = decision(votes)
            d["groups"] = {
                g: sum(v for k, v in votes.items() if k.startswith(g)) for g in GROUPS
            }
            d["passes"] &= all(d["groups"].values())
            result[kind][level] = d
    return result


def replay():
    pins, history = power.historical()
    check(
        overhead.digest(power.BASE / "isolated/manifest.json")
        == "858f039b0c78560c1a3ce44cae4b0c0487273743601a02e9398639411449d116"
        and overhead.digest(power.BASE / "analysis.json")
        == "44f895b7c14ed8622d66975fcd8e52f75f78390c8c2ae934439f853bf55e4210",
        "M5.17 pins",
    )
    current, idles = drift.run(
        False,
        base=power.BASE,
        sessions=power.SESSIONS,
        pins=pins,
        inspect=power.inspect,
        observer=power.sampler,
    )
    rebuilt = {
        "rows": current,
        "idles": idles,
        "comparison": timing.compare(current),
        "history": history,
    }
    check(
        json.dumps(rebuilt, sort_keys=True, allow_nan=False) + "\n"
        == (power.BASE / "analysis.json").read_text(),
        "M5.17 replay",
    )
    rows = []
    for base, data, size in (
        (drift.BASE, history["m515"]["rows"], 16),
        (stability.BASE, history["m516"]["rows"], 8),
        (power.BASE, current, 16),
    ):
        for i, r in enumerate(data):
            if r["mode"] == "F":
                condition = r.get("condition", "")
                path = (
                    base
                    / "isolated"
                    / str(i // size + 1)
                    / f"{i % size + 1:02}-{condition or 'F'}.jsonl"
                )
                rows.append(process(r, path, base.name + condition, i + 1))
    check(
        [sum(r["group"] == g for r in rows) for g in GROUPS] == [8, 8, 16, 16],
        "F counts",
    )
    return {"rows": rows, "gpu": summarize(rows, True), "late": summarize(rows, False)}


if __name__ == "__main__":
    output = replay()
    BASE.mkdir(exist_ok=True)
    (BASE / "analysis.json").write_text(
        json.dumps(output, sort_keys=True, allow_nan=False) + "\n"
    )
