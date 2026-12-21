"""M5.16 short sessions with pinned M5.15 inputs."""

import argparse
import json
from statistics import median

import drift
import drift_analysis as analysis
import gpu
import overhead
from acceptance import check

BASE = drift.BASE.with_name("m516")
SESSIONS = tuple(analysis.BLOCKS[i : i + 2] for i in range(0, 8, 2))
EXPECTED = [15, 29, 30, 31, 32]


def slowdown(windows):
    check(len(windows) == 4, "quarters")
    if any(not w["frames"] for w in windows):
        return None
    frames = [w["frames"] for w in windows]
    swaps = [w["ns"]["swap"][0] for w in windows]
    lost_frames = 100 * frames[-1] <= 85 * median(frames[:3])
    slower_swaps = 100 * swaps[-1] >= 105 * median(swaps[:3])
    return lost_frames and slower_swaps


def inspect(row, path):
    raw = json.loads(path.read_text().splitlines()[2])
    timing = gpu.instrumentation(raw, row["mode"] == "F").get("gpu", {})
    quarters = overhead.windows(raw, timing.get("durationNs"), quarters=True)
    for key in ("frames", "gaps", "extra"):
        check(
            sum(w[key] for w in quarters) == row["windows"]["measurement"][key],
            "quarter totals",
        )
    row.update(quarters=quarters, late=slowdown(quarters))


def historical():
    manifest = drift.BASE / "isolated/manifest.json"
    retained = drift.BASE / "analysis.json"
    check(
        overhead.digest(manifest)
        == "c52e52909bc5b1d4add21cb925f9e58bcc6d1b957eadfef40c709a7d8535ac57",
        "M5.15 manifest",
    )
    check(
        overhead.digest(retained)
        == "3a221835034d9c7508aff38a93c873c3b9a220b38c2fd95c61e3c3f6c71fc609",
        "M5.15 analysis",
    )
    cache = (drift.VIEWER.parent / "CMakeCache.txt").read_text().splitlines()
    check(
        "CMAKE_BUILD_TYPE:STRING=Release" in cache
        and f"CMAKE_PREFIX_PATH:UNINITIALIZED={BASE.parent}/qt-{gpu.VERSION}" in cache,
        "viewer Release SDK",
    )
    rows, idle = drift.run(False, inspect=inspect)
    old = json.loads(retained.read_text())
    check(
        old["idleNs"] == idle
        and [
            {k: v for k, v in r.items() if k not in ("quarters", "late")} for r in rows
        ]
        == old["rows"],
        "M5.15 replay",
    )
    found = [i for i, r in enumerate(rows, 1) if r["late"]]
    print("Historical flags", found, flush=True)
    check(
        found == EXPECTED and all(r["late"] is not None for r in rows),
        "historical flags",
    )
    rebuilt = dict(
        analysis.summarize(old["rows"]), history=analysis.history(), idleNs=idle
    )
    check(
        json.dumps(rebuilt, sort_keys=True, allow_nan=False) + "\n"
        == retained.read_text(),
        "M5.13–15 replay",
    )
    return json.loads(manifest.read_text()), rows


def ranges(rows):
    values = list(map(analysis.observations, rows))
    result = {}
    for key in set.union(*(set(v) for v in values)):
        samples = [v[key] for v in values if v.get(key) is not None]
        if samples:
            result[key] = [min(samples), median(samples), max(samples)]
    return result


def states(rows, side):
    groups = {}
    for row in rows:
        value = row[side]["pstate"]
        state = "unavailable" if isinstance(value, dict) else f"P{value:g}"
        counts = groups.setdefault(state, {"total": 0, "late": 0, "unknown": 0})
        counts["total"] += 1
        counts["late"] += int(row["late"] is True)
        counts["unknown"] += int(row["late"] is None)
    return groups


def session(rows):
    changes = analysis.halves(rows)
    f = changes["frames"]
    return {
        "metrics": ranges(rows),
        "modes": {m: ranges([r for r in rows if r["mode"] == m]) for m in "OBSF"},
        "blocks": changes,
        "frameChangePercent": 100 * f["change"] / f["first"],
        "associations": analysis.describe(rows)["associations"],
    }


def environment(rows, sessions):
    check(len(rows) == 32 and len(sessions) == 4, "incomplete experiment")
    frames = [s["metrics"]["frames"][1] for s in sessions]
    rates = [s["metrics"]["rate"][1] for s in sessions]
    overall = median(r["windows"]["measurement"]["frames"] for r in rows)
    spread = 100 * (max(frames) - min(frames)) / overall
    rate = max(rates) - min(rates)
    losses = sum(s["frameChangePercent"] <= -5 for s in sessions)
    increases = sum(s["blocks"]["rate"]["change"] >= 5 for s in sessions)
    late = [i for i, r in enumerate(rows, 1) if r["late"]]
    unknown = [i for i, r in enumerate(rows, 1) if r["late"] is None]
    return {
        "stable": not (late or unknown)
        and spread < 5
        and rate < 5
        and losses < 3
        and increases < 3,
        "overallFrames": overall,
        "frameSpreadPercent": spread,
        "rateSpread": rate,
        "frameLossSessions": losses,
        "rateIncreaseSessions": increases,
        "late": late,
        "unknown": unknown,
        "pre": states(rows, "pre"),
        "post": states(rows, "post"),
    }


def reversals(comparisons):
    # Flag opposite replicate medians whose magnitudes both reach the diagnostic margin.
    return {
        pair: [
            key
            for key in ("percent", "rate")
            if min(c["stats"][key]["sessions"]) <= -5
            and max(c["stats"][key]["sessions"]) >= 5
        ]
        for pair, c in comparisons.items()
    }


def replay(rows, intervals, old):
    result = analysis.summarize(rows)
    result["replicates"] = result.pop("sessions")
    sessions = [session(rows[i : i + 8]) for i in range(0, 32, 8)]
    positions = []
    for i, (a, b) in enumerate(zip(old, rows, strict=True)):
        check(a["mode"] == b["mode"], "position")
        x, y = map(analysis.observations, (a, b))
        positions.append(
            {
                "mode": a["mode"],
                "historical": f"{1 + i // 16}.{1 + i % 16}",
                "current": f"{1 + i // 8}.{1 + i % 8}",
                "change": {
                    k: y[k] - x[k]
                    for k in x.keys() & y.keys()
                    if x[k] is not None and y[k] is not None
                },
            }
        )
    result.update(
        idleNs=[end - start for start, end in intervals],
        sessions=sessions,
        environment=environment(rows, sessions),
        reversals=reversals(result["comparisons"]),
        positions=positions,
        history={
            "M5.15": {
                "rows": old,
                "pre": states(old, "pre"),
                "post": states(old, "post"),
            }
        },
    )
    (BASE / "analysis.json").write_text(
        json.dumps(result, sort_keys=True, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["preflight", "capture", "replay"])
    args = parser.parse_args()
    pins, old = historical()
    if args.command == "capture":
        BASE.mkdir(exist_ok=True)
    if args.command != "preflight":
        rows, intervals = drift.run(
            args.command == "capture",
            base=BASE,
            sessions=SESSIONS,
            pins=pins,
            inspect=inspect,
        )
        if args.command == "replay":
            replay(rows, intervals, old)
