"""M5.12 paired publication evidence. All differences are D minus C."""

import hashlib
from collections import Counter
from statistics import median

import publication_cd as cd
from acceptance import check
from presentation import ranks

LIMITS = ("withinFast", "withinTwo")


def process(path, record):
    run = cd.measurement(path, record)
    stats = cd.summarize([run])
    presentation = stats.pop("presentation")
    stats.pop("status")
    stats.pop("cadence")
    window = run["transitions"]["window"]
    return {
        **stats,
        "passed": run["status"] == "PASS",
        "intervals": len(run["intervals"]),
        "compliance": presentation["compliance"],
        "cadence": run["cadence"],
        "onset": {k: window[k] for k in ("tick", "signals")} if window else None,
        "transitionCounts": run["transitions"]["counts"],
        "work": run["work"],
        "traversal": run["traversal"],
        "syncs": record["reader"]["syncs"],
        "matrix": record["reader"]["matrix"],
        "samplesNs": run["delayNs"],
    }


def difference(c, d):
    return [b - a for a, b in zip(c, d, strict=True)]


def paired(c, d, order):
    return {
        "C": c,
        "D": d,
        "order": order,
        "difference": difference(c["compliance"], d["compliance"]),
        "skipDifference": d["skippedRefreshes"] - c["skippedRefreshes"],
        "extraDifference": d["counts"]["extraRenders"] - c["counts"]["extraRenders"],
    }


def policy_summary(runs):
    counts = Counter()
    delays = []
    for run in runs:
        counts.update(run["counts"])
        delays.extend(run["samplesNs"])
    for key in (
        "defer",
        "replace",
        "take",
        "stop",
        "fallback",
        "secondDelivery",
        "extraRenders",
    ):
        counts.setdefault(key, 0)
    intervals = sum(r["intervals"] for r in runs)
    misses = {k: sum(r["misses"][k] for r in runs) for k in LIMITS}
    return {
        "passes": sum(r["passed"] for r in runs),
        "intervals": intervals,
        "misses": misses,
        "compliance": [(intervals - misses[k]) / intervals for k in LIMITS],
        "skippedRefreshes": sum(r["skippedRefreshes"] for r in runs),
        "counts": counts,
        "cadence": Counter(r["cadence"]["classification"] for r in runs),
        "delaySamples": len(delays),
        "delayNs": dict(zip(("median", "p95", "p99", "max"), ranks(delays)))
        if delays
        else None,
    }


def summary(pairs):
    if not pairs:
        return None
    c, d = [policy_summary([p[k] for p in pairs]) for k in "CD"]
    return {
        "C": c,
        "D": d,
        "pairs": len(pairs),
        "passDifference": d["passes"] - c["passes"],
        "aggregateDifference": difference(c["compliance"], d["compliance"]),
        "medianDifference": [
            median(p["difference"][i] for p in pairs) for i in range(2)
        ],
        "missingIntervention": sum(not p["D"]["counts"].get("defer") for p in pairs),
        "missingDelaySamples": {
            k: sum(not p[k]["samplesNs"] for p in pairs) for k in "CD"
        },
    }


def sensitivity(pairs):
    rows = list(pairs.values())
    by_order = {
        order: summary([p for p in rows if p["order"] == order])
        for order in ("CD", "DC")
    }
    omitted = {key: summary([v for k, v in pairs.items() if k != key]) for key in pairs}
    cadence = max(pairs, key=lambda k: abs(pairs[k]["extraDifference"]))
    skips = max(pairs, key=lambda k: abs(pairs[k]["skipDifference"]))
    return {
        "all": summary(rows),
        "unexercisedPairs": [
            k for k, p in pairs.items() if not p["D"]["counts"].get("defer")
        ],
        "moreExtraRendersWithD": [
            k for k, p in pairs.items() if p["extraDifference"] > 0
        ],
        "moreExtraRendersWithC": [
            k for k, p in pairs.items() if p["extraDifference"] < 0
        ],
        "byOrder": by_order,
        "orderReversals": [
            k
            for i, k in enumerate(LIMITS)
            if all(by_order.values())
            and by_order["CD"]["medianDifference"][i]
            * by_order["DC"]["medianDifference"][i]
            < 0
        ],
        "uninterrupted": summary(
            [
                p
                for p in rows
                if all(
                    p[k]["cadence"]["classification"] == "uninterrupted" for k in "CD"
                )
            ]
        ),
        "leaveOneOut": omitted,
        "largestCadenceDifference": cadence,
        "largestSkipDifference": skips,
        "aggregateSurvivesEveryOmission": all(
            min(s["aggregateDifference"]) > 0 for s in omitted.values() if s
        ),
    }


def session(root, report, reverse):
    from diagnose import name

    check(
        report["native"] is True
        and report["status"] == "complete"
        and report["schedule"] == (cd.DC_SCHEDULE if reverse else cd.SCHEDULE)
        and report["binaries"] == cd.BINARIES,
        "incompatible publication session",
    )
    keys = [name(*job) for job in cd.jobs(True, reverse)]
    check(set(report["attempts"]) == set(keys), "publication attempts")
    previous = 0
    origins = {}
    for key in keys:
        previous = cd.origin(root / key, previous)
        origins[key] = previous
    pairs = {}
    for i in range(10):
        first, second = keys[6 + i * 2 : 8 + i * 2]
        order = "CD" if first.endswith("-every") else "DC"
        runs = {
            k: process(root / key, report["attempts"][key])
            for k, key in zip(order, (first, second))
        }
        pairs[f"{root.name}/{i}"] = paired(runs["C"], runs["D"], order)
    return {
        "reportSha256": hashlib.sha256((root / "report.json").read_bytes()).hexdigest(),
        "originsNs": origins,
        "pairs": pairs,
        **sensitivity(pairs),
    }


def compare_sessions(output):
    from diagnose import replay

    sessions = {}
    pairs = {}
    seen = set()
    for label, reverse in (("publication-01", False), ("publication-02", True)):
        root = output / label
        report = replay(root)
        sessions[label] = session(root, report, reverse)
        for record in report["attempts"].values():
            check(record["sha256"] not in seen, "duplicate publication capture")
            seen.add(record["sha256"])
        pairs.update(sessions[label]["pairs"])
    traversal = next(iter(pairs.values()))["C"]["traversal"]
    check(
        all(p[k]["traversal"] == traversal for p in pairs.values() for k in "CD"),
        "incompatible traversal",
    )
    combined = sensitivity(pairs)
    return {
        "sessions": sessions,
        "combined": combined,
        "positiveMediansBothSessions": all(
            min(s["all"]["medianDifference"]) > 0 for s in sessions.values()
        ),
        "morePasses": combined["all"]["passDifference"] > 0,
        "interventionExercised": not combined["all"]["missingIntervention"],
    }
