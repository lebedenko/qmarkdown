"""Offline M5.26 replay of the pinned M5.25 evidence."""

import gzip
import hashlib
import json
import re
import sys
from collections import Counter
from itertools import pairwise

import m525
import m526_pairing
from acceptance import check
from m525 import encode, verify_identity
from m525_precision import extremum

BASE = m525.BASE.parent / "m526"
PIN = "0dfe38556a8ee1803ca90290152f6c42c97da2ea141405c261f1204caef146d2"
DETAIL = "cbdb99838e7e80470bd64f14553d5e7ef402f33152afcc7222573a7b2331e032"
RADII = (0, 25, 50, 100, 125, 149, 150, 200, 250, 350, 351, 500)


def history(root):
    blob = (root / "summary.json").read_bytes()
    verify_identity(blob, PIN, set())
    data = json.loads(blob)
    seen = set()
    for session, digest in m525.delays.REPORTS.items():
        folder = m525.delays.OUTPUT / session
        report = (folder / "report.json").read_bytes()
        verify_identity(report, digest, seen)
        for key, record in json.loads(report)["attempts"].items():
            verify_identity(
                (folder / key / "stdout").read_bytes(), record["sha256"], seen
            )
    for label, digest in m525.protocol.PINS.items():
        verify_identity(
            (m525.delays.OUTPUT / label / "stderr").read_bytes(), digest, seen
        )
    names = [p["id"] for p in data["processes"]] + [
        f"protocol-{i:02}" for i in range(1, 7)
    ]
    check(
        sorted(f.name for f in root.glob("*.json.gz"))
        == [n + ".json.gz" for n in names],
        "timeline inventory",
    )
    digest = hashlib.sha256()
    rows = []
    for name in names:
        raw = gzip.decompress((root / (name + ".json.gz")).read_bytes())
        digest.update(hashlib.sha256(raw).digest())
        if name.isdigit():
            rows.append(json.loads(raw)["intervals"])
    check(digest.hexdigest() == DETAIL, "timeline identity")
    return data, rows


def solve(errors, budget, radius):
    bounds = {}
    for key in ("min", "max"):
        count, w = extremum(errors, -radius, radius, key == "max")
        check(
            max(map(abs, w)) <= radius
            and sum(
                e + b - a > 0 for e, (a, b) in zip(errors, pairwise(w), strict=True)
            )
            == count,
            "joint witness",
        )
        bounds[key] = count
        bounds[key + "Witness"] = w
    bounds["verdict"] = (
        "fail"
        if bounds["min"] > budget
        else "pass"
        if bounds["max"] <= budget
        else "dependent"
    )
    return bounds


def first_change(verdict):
    if verdict(500) != "dependent":
        return None
    lo, hi = 1, 500
    while lo < hi:
        mid = (lo + hi) // 2
        if verdict(mid) == "dependent":
            hi = mid
        else:
            lo = mid + 1
    return lo


def analyze(p, rows):
    errors = [r["deadlineExcess"] for r in rows]
    n = len(rows)
    t = (rows[0]["gap"] - errors[0]) // 2
    check(
        n == p["intervals"]
        and all(abs(10 * r["gap"] - 11 * t) > 10000 and r["gap"] > 1000 for r in rows),
        "fixed fast gate",
    )
    budget = (
        n // 100 if 100 * sum(10 * r["gap"] <= 11 * t for r in rows) >= 95 * n else -1
    )
    results = {}
    witnesses = {}

    def verdict(radius):
        if radius not in results:
            result = solve(errors, budget, radius)
            witnesses[str(radius)] = [result.pop(k + "Witness") for k in ("min", "max")]
            result["ambiguous"] = dict(
                Counter(
                    r["category"]
                    for r in rows
                    if -2 * radius < r["deadlineExcess"] <= 2 * radius
                )
            )
            results[radius] = result
        return results[radius]["verdict"]

    for r in RADII:
        verdict(r)
    check(
        verdict(0) == p["bounds"]["exact"]["verdict"]
        and verdict(500) == p["bounds"]["nearest"]["verdict"],
        "historical verdict",
    )
    first = first_change(verdict)
    meta = {
        k: p[k]
        for k in ("id", "label", "session", "policy", "position", "launch", "mode")
    }
    rate = {}
    for ppm in (-12, -1, 0, 1, 12):
        misses = sum(1000000 * e + ppm * r["gap"] > 0 for e, r in zip(errors, rows))
        rate[str(ppm)] = {"misses": misses, "passed": misses <= budget}
    return dict(
        meta,
        budget=budget,
        rate=rate,
        first=first,
        reduction=501 - first if first else 0,
        radii=results,
    ), witnesses


def aggregate(ps):
    result = {}
    for radius in RADII:
        sample = [p["radii"][radius] for p in ps]
        counts = Counter(s["verdict"] for s in sample)
        ambiguous = Counter()
        for s in sample:
            ambiguous.update(s["ambiguous"])
        result[radius] = {"verdicts": dict(counts), "ambiguous": dict(ambiguous)}
    return result


def groups(ps):
    out = {"all": aggregate(ps)}
    for key in ("session", "policy", "position", "launch"):
        out[key] = {
            str(v): aggregate([p for p in ps if p[key] == v])
            for v in {p[key] for p in ps}
        }
    return out


def recommend(
    integrity=True, independent=False, shared=False, runtime=False, optical=False
):
    if not integrity:
        return "resolve measurement defect"
    if independent:
        return "independent timing pilot"
    if shared:
        return "timestamp provenance pilot"
    if runtime:
        return "bounded read-only capability preflight"
    if optical:
        return "document physical requirements and defer"
    return "robust failures and GPU timing feasibility"


def run(name):
    check(
        re.fullmatch("[a-zA-Z0-9][a-zA-Z0-9_-]*", name)
        and not BASE.is_symlink()
        and not BASE.parent.is_symlink(),
        "output name",
    )
    out = BASE / name
    out.mkdir(parents=True)
    data, rows = history(m525.BASE / "one")
    processes = []
    for p, intervals in zip(data["processes"], rows, strict=True):
        result, w = analyze(p, intervals)
        processes.append(result)
        m525.save(out, p["id"], w)
    native = [p for p in processes if p["mode"] == "uninterrupted"]
    mixed = [p for p in processes if p["mode"] == "mixed"]
    check(
        len(native) == 46
        and len(mixed) == 4
        and sum(map(len, rows)) == 56839
        and sum(
            p["intervals"] for p in data["processes"] if p["mode"] == "uninterrupted"
        )
        == 53775
        and len(data["traces"]) == 6
        and aggregate(native)[500]["verdicts"]
        == {"dependent": 41, "pass": 3, "fail": 2},
        "historical reconciliation",
    )
    timelines = m526_pairing.validate()
    m525.save(out, "synthetic", timelines)
    (out / "processes.json").write_bytes(encode(processes))
    summary = {
        "m525": PIN,
        "preflights": [x["label"] for x in data["traces"]],
        "historical": data["groups"]["uninterrupted"]["all"],
        "intervals": sum(map(len, rows)),
        "uninterruptedIntervals": sum(
            len(r) for r, p in zip(rows, processes) if p["mode"] == "uninterrupted"
        ),
        "uninterrupted": groups(native),
        "mixed": groups(mixed),
        "synthetic": sorted(timelines),
        "recommendation": recommend(runtime=True),
    }
    (out / "summary.json").write_bytes(encode(summary))


if __name__ == "__main__":
    check(len(sys.argv) == 3 and sys.argv[1] == "replay", "usage: replay NAME")
    run(sys.argv[2])
