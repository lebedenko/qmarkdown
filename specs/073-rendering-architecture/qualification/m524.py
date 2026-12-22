"""Offline native presentation deadline investigation, Feature 073."""

import gzip
import hashlib
import json
import math
import re
import sys
from bisect import bisect_right
from collections import Counter, defaultdict
from statistics import median

import delays
import presentation
import publication_cd
import reader_ac
from acceptance import check, pacing
from cadence_analysis import intervals

BASE = delays.OUTPUT.parent / "m524"
PIN = "814b715234a4c51d6fb740e67badb4548ad20f3aec7807d2ec5497c6f0006c1b"
GROUPS = {
    "reader-01/C": (8, 129),
    "publication-01/C": (9, 125),
    "publication-01/D": (10, 96),
    "publication-02/C": (9, 149),
    "publication-02/D": (10, 162),
}
CLOCKS = [
    "advanceNs",
    "requestNs",
    "updatedNs",
    "syncStartNs",
    "syncEndNs",
    "renderStartNs",
    "submissionNs",
    "swapNs",
]
TIMING = [
    "swapHeadroom",
    "submissionHeadroom",
    "advanceToSync",
    "sync",
    "render",
    "spacing",
    "submissionToSwap",
]
KINDS = ("one", "twoPass", "twoMiss", "threePlus")
OFFSETS = (-2000, -1000, -500, 0, 500, 1000, 2000)
VARIANTS = {
    "primary": (16, True, None),
    "wide": (8, True, None),
    "narrow": (32, True, None),
    "allSeconds": (16, False, None),
    "local": (16, True, 10),
}


def encode(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":")) + "\n").encode()


def project(stamps, i, t, period):
    """Only earlier frames can anchor the projection, even at swap."""
    j = bisect_right(stamps, t, 0, i)
    elapsed = t - stamps[j - 1] if j else None
    return {
        "anchor": j - 1 if j else None,
        "outstanding": i - j,
        "elapsed": elapsed,
        "headroom": period - elapsed if j else None,
    }


def reconstruct(raw, record, label, history):
    data = presentation.process(raw, record, label)
    check(data["cadence"]["classification"] == history["mode"], "cadence replay")
    rows = intervals(data)
    frames = data["frames"]
    stamps = [f["P"] for f in frames]
    check(len(frames) == len(raw["frames"]) == len(rows) + 1, "feedback count")
    grid = math.gcd(*(f["presentedNs"] for f in raw["frames"]))
    check(
        grid == 1000 and all(f["period"] == 4166649 for f in frames),
        "timestamp grid or period",
    )
    events = raw["updateTrace"]["events"]
    for i, f in enumerate(frames):
        times = [f[k] for k in CLOCKS]
        check(
            times == sorted(times)
            and (not i or times[0] >= frames[i - 1]["submissionNs"]),
            "temporal order",
        )
        f["history"] = h = {k: project(stamps, i, f[k], f["period"]) for k in CLOCKS}
        # updates.correlate calls the paint generation composed. Only the
        # publication extension records exact composition at the sync barrier.
        f["painted"] = f.pop("composed")
        if "publication" in raw:
            f["exact"] = raw["publication"]["sync"][f["serial"]][1]
            f["actions"] = [
                e
                for e in events[slice(*f["eventRange"])]
                if e[1]
                in (
                    "published",
                    "pubId",
                    "opportunity",
                    "defer",
                    "replace",
                    "superseded",
                    "take",
                    "stop",
                    "fallback",
                )
            ]
        if not i:
            continue
        a = frames[i - 1]
        r = rows[i - 1]
        old = history["intervals"][i - 1]
        check(
            r["step"] == old["step"]
            and r["metrics"]["gap"] == old["ns"]["gap"]
            and r["category"] == old["category"],
            "interval replay",
        )
        advance = h["advanceNs"]
        m = {
            "advanceToSync": f["syncStartNs"] - f["advanceNs"],
            "sync": f["syncEndNs"] - f["syncStartNs"],
            "render": f["submissionNs"] - f["renderStartNs"],
            "spacing": f["submissionNs"] - a["submissionNs"],
            "submissionToSwap": f["swap"],
            "submissionHeadroom": h["submissionNs"]["headroom"],
            "swapHeadroom": h["swapNs"]["headroom"],
        }
        for key in (
            "requested",
            "published",
            "painted",
            "exact",
            "publication",
            "paintedPublication",
        ):
            if key in f:
                m[key] = f[key] - a[key]
        if "actions" in f:
            for action in ("opportunity", "defer", "replace"):
                m[action] = sum(e[1] == action and bool(e[2]) for e in f["actions"])
        m["requests"] = len(f["evidence"]["requests"])
        rows[i - 1] = {
            "index": i - 1,
            "step": r["step"],
            "category": r["category"],
            "window": old["window"],
            "period": f["period"],
            "withinTwo": r["withinTwo"],
            "match": old["match"],
            "withinFast": r["withinFast"],
            "ns": dict(old["ns"], deadlineExcess=r["metrics"]["excess"]),
            "first": r["first"],
            "recovery": r["recovery"],
            "phase": advance["elapsed"],
            "outstanding": advance["outstanding"],
            "metrics": m,
            "retrospective": {k: f[k] - a["P"] for k in CLOCKS},
            "headroomChange": {
                k: h[k]["headroom"] - advance["headroom"]
                for k in CLOCKS
                if advance["elapsed"] is not None
            },
        }
    return frames, rows, grid


def verdict(rows, offset):
    misses = sum(r["ns"]["deadlineExcess"] > offset for r in rows)
    changed = [
        r["index"]
        for r in rows
        if (r["ns"]["deadlineExcess"] > offset) != (r["ns"]["deadlineExcess"] > 0)
    ]
    return {
        "misses": misses,
        "affected": changed,
        "passed": 100 * misses <= len(rows)
        and 100 * sum(r["withinFast"] for r in rows) >= 95 * len(rows)
        and max(r["ns"]["gap"] for r in rows) <= 100_000_000,
    }


def match(rows, boundary, bins, same, radius):
    controls = defaultdict(list)
    cases = []
    for r in rows:
        phase = r["phase"]
        key = (
            None
            if phase is None
            else (
                r["window"] if same else None,
                r["outstanding"],
                bins * (phase % r["period"]) // r["period"],
            )
        )
        if r["category"] == ("twoPass" if boundary else "one"):
            if key is not None:
                controls[key].append(r)
        elif not boundary or r["category"] == "twoMiss":
            cases.append((key, r))
    pairs = []
    unmatched = []
    for key, r in cases:
        i = r["index"]
        candidates = [
            c for c in controls[key] if radius is None or abs(c["index"] - i) <= radius
        ]
        if not candidates:
            unmatched.append(i)
            continue
        c = min(
            candidates,
            key=lambda c: (
                abs(c["index"] - i),
                abs(c["phase"] - r["phase"]),
                c["index"],
            ),
        )
        delta = {k: v - c["metrics"][k] for k, v in r["metrics"].items()}
        pairs.append(
            {
                "case": i,
                "control": c["index"],
                "delta": delta,
                "remainingOutcome": r["ns"]["remaining"] - c["ns"]["remaining"],
            }
        )
    distinct = len({p["control"] for p in pairs})
    med = (
        {k: median(p["delta"][k] for p in pairs) for k in pairs[0]["delta"]}
        if pairs
        else {}
    )
    if pairs:
        med["remainingOutcome"] = median(p["remainingOutcome"] for p in pairs)
    return {
        "matched": len(pairs),
        "distinct": distinct,
        "unmatched": unmatched,
        "contributes": len(pairs) >= 5 and distinct >= 3,
        "medians": med,
    }, pairs


def recurrence(rows, kind=None):
    result = []
    for lag in range(1, 13):
        later = [
            b
            for a, b in zip(rows, rows[lag:])
            if (a["category"] == kind if kind else a["step"] > 1)
        ]
        result.append([sum(b["step"] > 1 for b in later), len(later)])
    return result


def neighborhoods(rows):
    skips = [r["index"] for r in rows if r["step"] > 1]
    for i in skips:
        near = list(range(max(0, i - 12), min(len(rows), i + 13)))
        rows[i].update(
            neighborhood=near,
            clustered=any(j != i and rows[j]["step"] > 1 for j in near),
        )
    return {
        k: [i for i in skips if rows[i]["clustered"] == v]
        for k, v in (("isolated", False), ("clustered", True))
    }


def analyze_process(raw, record, label, old):
    frames, rows, grid = reconstruct(raw, record, label, old)
    sensitivity = {str(o): verdict(rows, o) for o in OFFSETS}
    failed, missing = set(), set()
    pacing(record["motion"], failed, missing)
    check(
        not missing and (not failed) == old["passed"] == sensitivity["0"]["passed"],
        "official pacing",
    )
    groups = neighborhoods(rows)
    matches = {}
    pairs = {}
    for contrast in ("loss", "boundary"):
        matches[contrast] = {}
        pairs[contrast] = {}
        for name, args in VARIANTS.items():
            matches[contrast][name], pairs[contrast][name] = match(
                rows, contrast == "boundary", *args
            )
    lags = {k: recurrence(rows, k) for k in (*KINDS, None)}
    skip = lags.pop(None)
    rates = [a / b if b else None for a, b in skip]
    recovery = {}
    for group, indices in {
        "all": [r["index"] for r in rows if r["step"] > 1],
        **groups,
    }.items():
        recovery[group] = {}
        for lag in range(-12, 13):
            sample = [rows[i + lag] for i in indices if 0 <= i + lag < len(rows)]
            if sample:
                recovery[group][lag] = dict(
                    **delays.describe(sample),
                    ns={
                        k: presentation.ranks(
                            [
                                r["metrics"][k]
                                for r in sample
                                if r["metrics"][k] is not None
                            ]
                        )
                        for k in TIMING
                    },
                    gap=presentation.ranks([r["ns"]["gap"] for r in sample]),
                )
    result = {
        "near": sum(
            r["category"] == "twoMiss" and r["ns"]["deadlineExcess"] <= 1000
            for r in rows
        ),
        "recovery": recovery,
        "grid": grid,
        "official": old["passed"],
        "sensitivity": sensitivity,
        "summary": delays.profile(rows),
        "unknown": [r["index"] for r in rows if r["phase"] is None],
        "threePlus": [r["index"] for r in rows if r["category"] == "threePlus"],
        "matches": matches,
        "seconds": [
            delays.describe([r for r in rows if r["window"] == w]) for w in range(5)
        ],
        "remainingSeconds": delays.describe([r for r in rows if r["window"]]),
        "lags": lags,
        "skipLags": skip,
        "lagFourMinusOther": [
            rates[3] - v if v is not None and rates[3] is not None else None
            for v in rates
        ],
        "clusters": groups,
    }
    return result, {"frames": frames, "intervals": rows, "pairs": pairs}


def stats(values):
    return {
        "count": len(values),
        "median": median(values) if values else None,
        "positive": sum(v > 0 for v in values),
        "negative": sum(v < 0 for v in values),
    }


def compare(processes, contrast, variant, metric):
    values = {}
    strata = defaultdict(list)
    for p in processes:
        item = p["matches"][contrast][variant]
        if not item["contributes"] or metric not in item["medians"]:
            continue
        v = item["medians"][metric]
        values[p["id"]] = v
        for key in (p["group"], p["session"], p["policy"], p["position"], p["half"]):
            strata[key].append(v)
    return dict(
        **stats(list(values.values())),
        strata={k: stats(v) for k, v in strata.items()},
        values=values,
        omit={
            i: median(v for j, v in values.items() if i != j)
            if len(values) > 1
            else None
            for i in values
        },
    )


def consistent(variants):
    p = variants["primary"]
    for sign, key in ((1, "positive"), (-1, "negative")):
        if (
            all(
                p["strata"].get(g, {}).get("count", 0) >= 6
                and sign * p["strata"][g]["median"] > 0
                for g in GROUPS
            )
            and 100 * p[key] >= 85 * p["count"]
            and sign * p["median"] >= 100000
            and all(sign * v > 0 for v in p["omit"].values())
            and all(sign * (variants[k]["median"] or 0) > 0 for k in ("wide", "narrow"))
        ):
            return sign
    return 0


def sensitivity(processes, o):
    items = [p["sensitivity"][str(o)] for p in processes]
    return {
        "count": len(items),
        "passes": sum(i["passed"] for i in items),
        "changed": [
            p["id"] for p, i in zip(processes, items) if i["passed"] != p["official"]
        ],
        "affected": sum(len(i["affected"]) for i in items),
        "misses": sum(i["misses"] for i in items),
    }


def summarize(processes):
    native = [p for p in processes if p["mode"] == "uninterrupted"]
    counts = sum((p["summary"]["categories"] for p in native), Counter())
    check(
        len(processes) == 50
        and len(native) == 46
        and all(p["policy"] == "C" for p in processes if p["mode"] != "uninterrupted"),
        "cohort",
    )
    check([counts[k] for k in KINDS] == [52419, 695, 634, 27], "skip totals")
    groups = {"all": native}
    for key in (*GROUPS, *delays.REPORTS, "C", "D"):
        group = [p for p in native if key in (p["group"], p["session"], p["policy"])]
        groups[key] = group
        if key in GROUPS:
            check(
                (len(group), sum(p["sensitivity"]["0"]["misses"] for p in group))
                == GROUPS[key],
                "group misses",
            )
    offsets = {
        key: {str(o): sensitivity(group, o) for o in OFFSETS}
        for key, group in groups.items()
    }
    comparisons = {}
    for contrast in ("loss", "boundary"):
        comparisons[contrast] = {}
        for metric in (
            *TIMING,
            "requested",
            "published",
            "painted",
            "exact",
            "publication",
            "paintedPublication",
            "requests",
            "opportunity",
            "defer",
            "replace",
            "remainingOutcome",
        ):
            variants = {
                name: compare(native, contrast, name, metric) for name in VARIANTS
            }
            comparisons[contrast][metric] = {
                "variants": variants,
                "direction": consistent(variants) if metric in TIMING else None,
            }
    near = sum(p["near"] for p in native)
    sensitive = 2 * near >= counts["twoMiss"] and 4 * len(
        offsets["all"]["1000"]["changed"]
    ) >= len(native)
    post = sum(p["summary"]["first"]["remaining"] for p in native)
    check(post == 1316, "post-swap reconciliation")
    supported = [k for k in TIMING if comparisons["loss"][k]["direction"]]
    if supported:
        recommendation = "targeted application scheduling"
    elif sensitive:
        recommendation = "native presentation timing and measurement precision"
    elif post * 2 > 1356:
        recommendation = "native GPU and presentation timing feasibility"
    else:
        recommendation = "resolve evidence limitations"
    return {
        "m513": PIN,
        "reports": delays.REPORTS,
        "processes": processes,
        "categories": counts,
        "offsets": offsets,
        "comparisons": comparisons,
        "near": near,
        "sensitive": sensitive,
        "postSwap": post,
        "supported": supported,
        "recommendation": recommendation,
    }


def verify_identity(blob, digest, seen):
    check(digest not in seen, "duplicate evidence")
    check(hashlib.sha256(blob).hexdigest() == digest, "raw identity")
    seen.add(digest)


def run(name):
    check(
        re.fullmatch("[a-zA-Z0-9][a-zA-Z0-9_-]*", name) and not BASE.is_symlink(),
        "output name",
    )
    out = BASE / name
    out.mkdir(parents=True)
    history = delays.analyze()
    check(hashlib.sha256(encode(history)).hexdigest() == PIN, "M5.13 identity")
    processes = []
    seen = set()
    for session, digest in delays.REPORTS.items():
        root = delays.OUTPUT / session
        blob = (root / "report.json").read_bytes()
        check(hashlib.sha256(blob).hexdigest() == digest, "report identity")
        report = json.loads(blob)
        jobs = (
            reader_ac.jobs(True)
            if session == "reader-01"
            else publication_cd.jobs(
                True, report["schedule"] == publication_cd.DC_SCHEDULE
            )
        )
        previous = 0
        for launch, job in enumerate(jobs):
            key = "-".join(job)
            label = session + "/" + key
            record = report["attempts"][key]
            blob = (root / key / "stdout").read_bytes()
            verify_identity(blob, record["sha256"], seen)
            raw = json.loads(blob.splitlines()[2])
            check(raw["originNs"] > previous, "launch order")
            previous = raw["originNs"]
            if label not in history["processes"]:
                continue
            old = history["processes"][label]
            result, timeline = analyze_process(raw, record, label, old)
            number = f"{len(processes) + 1:02}"
            policy = old["policy"]
            result.update(
                id=number,
                label=label,
                session=session,
                policy=policy,
                group=session + "/" + policy,
                mode=old["mode"],
                launch=launch,
                origin=previous,
                sha256=record["sha256"],
                position="second" if launch % 2 else "first",
                half="early" if int(job[-1][0]) < 5 else "late",
            )
            processes.append(result)
            (out / (number + ".json.gz")).write_bytes(
                gzip.compress(encode(timeline), compresslevel=3, mtime=0)
            )
    (out / "summary.json").write_bytes(encode(summarize(processes)))


if __name__ == "__main__":
    run(sys.argv[1])
