"""M5.19 host-call intersections and process-level comparisons."""

import json
from fractions import Fraction
from statistics import median

import power_analysis as timing
import residual as r
from acceptance import check
from vulkan_trace import CATEGORIES, CATEGORY, decode

PARTS = (*CATEGORIES, "outside")
KINDS = ("all", "armed", "unarmed")
SHIFTS = {"early": -1, "nominal": 0, "late": 1}


def partition(start, end, tid, calls):
    # Calls are sorted by entry. Clip the union, giving earlier entries priority.
    cursor = start
    parts = dict.fromkeys(PARTS, 0)
    other = []
    for c in calls:
        a, b = max(start, c.start), min(end, c.end)
        if b <= a:
            continue
        if c.tid != tid:
            other.append([c.seq, b - a])
            continue
        parts[CATEGORY[c.name]] += max(0, b - max(a, cursor))
        cursor = max(cursor, b)
    parts["negative"] = min(0, end - start)
    parts["outside"] = end - start - sum(parts.values())
    check(
        parts["outside"] >= 0 and sum(parts.values()) == end - start,
        "interval identity",
    )
    return parts, other


def account(event, calls, tid, error):
    end = event["at"] + event["swap"]
    result = {}
    for label, shift in SHIFTS.items():
        start = event["markers"][1] + shift * error
        parts, others = partition(start, end, tid, calls)
        parts["balance"] = end - start
        result[label] = parts
        if not shift:
            event["otherThreads"] = others
            check(parts["balance"] == event["residual"], "signed residual")
    return result


def cadence(events, left, right, s, calls, tid):
    # Refine each M5.18 CPU interval by removing Vulkan coverage first.
    first, last = events[left], events[right]
    origin = first["at"] - s["renders"][left]["submissionNs"]
    u = s["updates"][last["tick"] - 1]
    gui = [
        origin + s["motionNs"] + u[k] for k in ("advanceNs", "requestNs", "updatedNs")
    ]
    roles = ("previous", "extra", "next")
    parts = dict.fromkeys((*r.REST, "previousOutside", "extraOutside"), 0)
    parts.update(
        dict.fromkeys((role + "_" + k for role in roles for k in CATEGORIES), 0)
    )
    for i in range(left + 1, right + 1):
        prev = events[i - 1]
        w = prev["at"] + prev["swap"]
        f = s["renders"][i]
        a, b, c, d = [
            origin + f[k]
            for k in ("syncStartNs", "syncEndNs", "renderStartNs", "submissionNs")
        ]
        x, y, z = [min(a, max(w, t)) for t in gui]
        points = [prev["at"], w, x, y, z, a, b, c, d]
        labels = [
            "previousOutside" if i == left + 1 else "extraOutside",
            "unassigned",
            "advance",
            "update",
            "unassigned",
            "sync",
            "toRender",
            "render",
        ]
        for key, start, end in zip(labels, points, points[1:]):
            coverage, _ = partition(start, end, tid, calls)
            parts[key] += coverage["outside"]
            for name in CATEGORIES:
                # Submit/present belong to the origin of this step. Acquisition
                # and fence reuse belong to its destination.
                if name in ("submit", "present"):
                    role = "previous" if i == left + 1 else "extra"
                else:
                    role = "next" if i == right else "extra"
                parts[role + "_" + name] += coverage[name]
    check(sum(parts.values()) == last["gap"]["spacing"], "refined gap")
    return parts


def enrich(row, path):
    calls = decode(json.loads(path.with_suffix(".calls.json").read_text()))
    startup = json.loads(path.read_text().splitlines()[2])["startup"]
    timed = sorted([c for c in calls if c.name in CATEGORY], key=lambda c: c.start)
    events = row["events"]
    detail = row["detail"]
    used = set()
    for e in detail["events"]:
        i = e["serial"]
        link = e["calls"]
        tid = calls[link["submit"]].tid
        prev = events[i - 1]
        a = prev["at"] + prev["swap"]
        b = e["at"] + e["swap"]
        # Include calls preceding W if the calibrated start lies before the frame.
        lower = min(a, e["markers"][1] - detail["error"])
        near = [c for c in timed if c.end > lower and c.start < b]
        e["components"] = account(e, near, tid, detail["error"])
        full = dict.fromkeys(CATEGORIES, 0)
        e["host"] = []
        for c in near:
            if c.tid != tid or not a <= c.start < b:
                continue
            duration = c.end - c.start
            full[CATEGORY[c.name]] += duration
            overlap = max(0, min(b, c.end) - max(c.start, e["markers"][1]))
            e["host"].append([c.seq, duration, overlap])
            used.add(c.seq)
        e["full"] = full
        if e["tick"]:
            left = i - e["delta"]
            span = [
                c for c in timed if c.end > events[left]["at"] and c.start < e["at"]
            ]
            e["refined"] = cadence(events, left, i, startup, span, tid)
    detail["outsideMeasuredFrames"] = [c.seq for c in timed if c.seq not in used]
    detail["callCounts"] = {
        name: sum(c.name == name for c in timed) for name in CATEGORY
    }
    for w in [
        detail["baseline"],
        *detail["bins"],
        detail["quarter"],
        *(item[k] for item in detail["around"].values() for k in ("before", "after")),
    ]:
        if w is None:
            continue
        rows = [e for e in detail["events"] if w["start"] <= e["at"] < w["end"]]
        for kind in KINDS:
            group = [
                e for e in rows if kind == "all" or bool(e["tick"]) == (kind == "armed")
            ]
            for label in SHIFTS:
                stats = r.distribution(
                    [e["components"][label] for e in group],
                    (*PARTS, "negative", "balance"),
                )
                w[kind].update(
                    {label + "_" + k: v for k, v in stats.items() if k != "count"}
                )
            stats = r.distribution([e["full"] for e in group], CATEGORIES)
            w[kind].update({"full_" + k: v for k, v in stats.items() if k != "count"})
        gaps = [e["refined"] for e in rows if e["tick"]]
        if gaps:
            w["byExtraCount"] = {
                str(n): r.distribution(
                    [e["refined"] for e in rows if e["tick"] and e["delta"] == n + 1],
                    gaps[0],
                )
                for n in sorted({e["delta"] - 1 for e in rows if e["tick"]})
            }
            stats = r.distribution(gaps, gaps[0])
            w["gaps"].update({"net_" + k: v for k, v in stats.items() if k != "count"})
    for w in [*detail["bins"], detail["quarter"]]:
        w["change"] = r.changes(detail["baseline"], w)
    for item in detail["around"].values():
        if item["change"] is not None:
            item["change"] = r.changes(item["before"], item["after"])


def share(base, final, component, x, y):
    if not base["count"] or not final["count"]:
        return None

    def delta(k):
        return Fraction(final[y + "_" + k]["sum"], final["count"]) - Fraction(
            base[x + "_" + k]["sum"], base["count"]
        )

    increase = delta("balance")
    if increase <= 0:
        return None
    return delta(component) / increase


def attribution(details, detector):
    selected = [d for d in details if d["group"] == "B" and detected(d, detector)]
    eligible = len(selected) >= 3 and len({d["session"] for d in selected}) == 2
    results = {}
    for kind in KINDS:
        results[kind] = {}
        for component in PARTS:
            shares = {}
            votes = {}
            for d in selected:
                key = str(d["position"])
                w = d["quarter"] if detector == "quarter" else d["bins"][-1]
                values = {
                    x + "_" + y: share(d["baseline"][kind], w[kind], component, x, y)
                    for x in SHIFTS
                    for y in SHIFTS
                }
                shares[key] = {
                    k: float(v) if v is not None else None for k, v in values.items()
                }
                votes[key] = all(v is not None and 4 * v >= 3 for v in values.values())
            decision = r.decision(votes)
            decision["passes"] &= eligible
            results[kind][component] = dict(decision, shares=shares, votes=votes)
    return results


def detected(d, detector):
    return d["late"] if detector == "quarter" else d["onset"]["gpu"] is not None


def incidence(values):
    return dict(
        timing.summarize(values),
        discordant=[i for i, v in enumerate(values, 1) if v],
        flag="amplification"
        if sum(values) >= 3
        else "suppression"
        if sum(values) <= -3
        else None,
    )


def analyze(rows, idles, root):
    comparison = timing.compare(rows)
    details = []
    for i, row in enumerate(rows):
        d = row["detail"]
        d.update(position=i + 1, session=i // 16 + 1)
        details.append(d)
        d["medianResidual"] = r.distribution(d["events"], ["residual"])["residual"][
            "median"
        ]
    for key in ("medianResidual", "gpu", "quarter"):
        changes = []
        for i in range(0, 32, 2):
            a, b = sorted(details[i : i + 2], key=lambda d: d["group"])
            changes.append(
                b[key] - a[key]
                if key == "medianResidual"
                else int(detected(b, key)) - int(detected(a, key))
            )
            comparison["pairs"][i // 2][key] = changes[-1]
        stats = (
            timing.summarize(changes) if key == "medianResidual" else incidence(changes)
        )
        if key != "medianResidual":
            stats["incidence"] = {
                c: sum(detected(d, key) for d in details if d["group"] == c)
                for c in "AB"
            }
        stats.pop("effect")
        stats["orders"] = {
            order: median(
                v for v, o in zip(changes, comparison["orders"]) if o == order
            )
            for order in ("AB", "BA")
        }
        comparison["metrics"][key] = stats
    for row in rows:
        d = row["detail"]
        if d["group"] == "B" and "callCounts" not in d:
            enrich(row, root / str(d["session"]) / f"{d['index']:02}-B.jsonl")
    return {
        "comparison": comparison,
        "idles": idles,
        "details": details,
        "attribution": {k: attribution(details, k) for k in ("gpu", "quarter")},
    }
