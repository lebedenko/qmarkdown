"""M5.32 offline presentation provenance. No acquisition entry point."""

import json
import sys
import unittest
from collections import Counter
from dataclasses import asdict, dataclass, replace
from fractions import Fraction
from itertools import pairwise
from math import gcd

import m525
import m526
import m526_pairing as pairing
import m529
import m530
import m531
from m527 import HERE, ROOT, check, digest, encode, read, safe

BASE = ROOT / "build/m532"
WORD = 1 << 32
LIMIT = 1 << 64
REPORT = "469dd9241498317d08d25ca66f486a7d7da9050a27190f5a3ad6bda88036b45a"
PINS = {
    "manifest.json": "059da75351e84fc27fb71b945e61a518738e066b26bf104896b9bcbbde17f5b6",
    "capture/manifest.json": "6d399f9a89545fad29a9925e6cd3fb0abde64077c25abd66e3452458e855dbe7",
    "capture/observations.json": "2151d7e10d13162d4a378e73a64ba56a88032d3580a38df1ab22eb4889209e92",
    "replay/one/report.json": REPORT,
    "replay/two/report.json": REPORT,
}


def project(ns):
    floor = pairing.quantize(ns, False)
    return {
        "direct": ns,
        "floor": floor,
        "nearest": pairing.quantize(ns, True),
        "floorThenNearest": pairing.quantize(floor, True),
        "nearest100ThenNearest": pairing.quantize((ns + 50) // 100 * 100, True),
    }


def compare(rows):
    """Rows contain frame, calibrated DRM ns, protocol ns and flags."""
    results = {}
    unexplained = []
    fallback = []
    signatures = {}
    for frame, ns, stamp, flags in rows:
        if flags & 7 != 7:
            fallback.append(frame)
            continue
        predictions = project(ns)
        if stamp not in predictions.values():
            unexplained.append(frame)
        for name, value in predictions.items():
            signatures.setdefault(name, []).append(value)
            r = results.setdefault(
                name, {"matches": 0, "exceptions": [], "residualNs": Counter()}
            )
            r["residualNs"][str(stamp - value)] += 1
            if stamp == value:
                r["matches"] += 1
            else:
                r["exceptions"].append(frame)
    groups = {}
    for name, values in signatures.items():
        groups.setdefault(tuple(values), []).append(name)
    return {
        "models": results,
        "equivalent": list(groups.values()),
        "unexplained": unexplained,
        "fallbackCandidates": fallback,
    }


@dataclass(frozen=True)
class Epoch:
    capture: str
    output: str
    controller: str
    mode: str
    surface: str  # connection, object and generation


@dataclass(frozen=True)
class Feedback:
    epoch: Epoch
    frame: int
    commit: int  # surface commit ordinal
    request: int  # feedback lifetime, not reusable proxy number
    sequence: int | None
    ns: int
    flags: int
    error: int
    status: str = "presented"
    clock: str = "mono"


@dataclass(frozen=True)
class Sample:
    epoch: Epoch
    sequence: int
    ns: int
    start: int
    end: int
    error: int
    clock: str = "mono"


@dataclass(frozen=True)
class Evidence:
    epoch: Epoch
    model: str
    window: tuple[int, int]  # independent inclusive DRM bounds
    # Independently witnessed (frame, surface commit, feedback lifetime, flip sequence).
    flips: tuple[tuple[int, int, int, int], ...]
    # Independently identified (Wayland, DRM) counter pairs.
    anchors: tuple[tuple[int, int], ...] = ()


def counter(value):
    return type(value) is int and 0 < value < LIMIT


def associate(expected, feedback, samples, proof, cal, independent=False):
    """One process. Explicit proof is external evidence, never fitted here."""
    epoch = proof.epoch
    check(all(asdict(epoch).values()) and not independent, "epoch or shared source")
    lo, hi = proof.window
    check(counter(lo) and lo <= hi and counter(hi), "window")
    check(proof.model in ("direct64", "low32", "translation"), "counter model")
    offset = 0
    if proof.model == "low32":
        check(hi - lo < WORD, "unknown epoch")
    check(all(counter(w) and counter(d) for w, d in proof.anchors), "anchor identity")
    if proof.model == "translation":
        check(len(set(proof.anchors)) >= 2, "independent anchors")
        offset = proof.anchors[0][1] - proof.anchors[0][0]
    for w, d in proof.anchors:
        check(
            lo <= d <= hi
            and (w == d % WORD if proof.model == "low32" else w + offset == d),
            "anchor conflict",
        )

    check(
        cal.clock
        and all(
            type(x) in (int, Fraction) for k, x in asdict(cal).items() if k != "clock"
        )
        and cal.rate > cal.rate_error >= 0
        and min(cal.error, cal.mapping) >= 0,
        "clock bounds",
    )
    # Acquisition brackets determine read order even if delivery was reordered.
    observed = {}
    prev = None
    for s in sorted(samples, key=lambda s: s.start):
        check(
            s.epoch == epoch
            and counter(s.sequence)
            and lo <= s.sequence <= hi
            and all(type(x) is int for x in (s.start, s.end, s.ns, s.error))
            and 0 <= s.start <= s.end
            and s.ns > 0
            and s.error >= 0
            and s.clock
            and s.clock == cal.clock,
            "sample",
        )
        if prev:
            check(
                prev.end <= s.start
                and (
                    (prev.sequence < s.sequence and prev.ns < s.ns)
                    or (prev.sequence == s.sequence and prev.ns == s.ns)
                ),
                "reset or conflicting repeat",
            )
        prev = s
        old = observed.get(s.sequence)
        observed[s.sequence] = pairing.Observation(
            s.ns,
            s.clock,
            epoch.output,
            s.sequence,
            None,
            max(s.error, old.error if old else 0),
            "kms",
            s.end,
        )
    check(observed, "no samples")
    gaps = [
        [a + 1, b - 1] for a, b in pairwise([lo - 1, *observed, hi + 1]) if b > a + 1
    ]
    check(
        len({i for i, c, r, d in proof.flips})
        == len({c for i, c, r, d in proof.flips})
        == len({r for i, c, r, d in proof.flips})
        == len({d for i, c, r, d in proof.flips})
        == len(proof.flips)
        and all(counter(d) and lo <= d <= hi for i, c, r, d in proof.flips),
        "ambiguous flips",
    )
    flips = set(proof.flips)
    wanted = set(expected)
    check(wanted and len(wanted) == len(expected), "frame inventory")
    check(
        len({f.frame for f in feedback})
        == len({f.commit for f in feedback})
        == len({f.request for f in feedback})
        == len(feedback),
        "duplicate identity",
    )
    measured = []
    unavailable = []
    for f in sorted(feedback, key=lambda f: f.commit):
        check(
            f.epoch == epoch
            and f.clock == "mono"
            and f.frame in wanted
            and counter(f.commit)
            and counter(f.request)
            and f.error >= 0,
            "feedback identity",
        )
        if f.status != "presented":
            check(f.status in ("discarded", "pending", "unread"), "feedback status")
            unavailable.append(asdict(f))
            continue
        check(
            counter(f.sequence)
            and type(f.ns) is int
            and f.ns > 0
            and 0 <= f.flags <= 15,
            "unavailable counter or timestamp",
        )
        row = pairing.Observation(
            f.ns, f.clock, epoch.output, f.sequence, f.frame, f.error, "kms"
        )
        if proof.model == "low32":
            (row,) = pairing.extend([row], lo, hi, WORD)
        seq = row.sequence + offset
        check((f.frame, f.commit, f.request, seq) in flips, "unproven commit")
        check(
            not measured
            or (measured[-1].sequence < row.sequence and measured[-1].ns < row.ns),
            "feedback reset",
        )
        measured.append(row)
    # M5.26 needs a common tag. Supply only an independently verified flip.
    tag = next((r for r in measured if r.sequence + offset in observed), None)
    if tag:
        key = tag.sequence + offset
        observed[key] = replace(observed[key], frame=tag.frame)
        result = pairing.pair(measured, list(observed.values()), cal, LIMIT)
        check(result["offset"] == offset, "model conflict")
    else:
        result = {
            "offset": offset,
            "shared": True,
            "pairs": [],
            "missing": list(map(asdict, measured)),
            "extra": list(map(asdict, observed.values())),
            "complete": False,
        }
    by_frame = {f.frame: f for f in feedback}
    comparisons = []
    for p in result["pairs"]:
        f = by_frame[p["frame"]]
        central, error = cal.convert(observed[p["sequence"]])
        p.update(
            candidateError=error,
            preferred=error <= 100,
            both=error <= 148,
            positive=error <= 350,
        )
        comparisons.append((f.frame, central, f.ns, f.flags))
    missing = sorted(wanted - {p["frame"] for p in result["pairs"]})
    result.update(
        missingFrames=missing,
        unavailable=unavailable,
        complete=not missing,
        gaps=gaps,
        usable=not missing and not gaps and all(f.flags & 7 == 7 for f in feedback),
        calibration={k: str(v) for k, v in asdict(cal).items()},
        conversion=compare(comparisons),
        evidence=asdict(proof),
        samples=list(map(asdict, samples)),
        feedback=list(map(asdict, feedback)),
    )
    return result


def pinned(path, sha):
    safe(path.parent)
    blob = read(path)
    check(digest(blob) == sha, "historical identity")
    return blob


def native():
    for name, sha in PINS.items():
        pinned(m531.BASE / name, sha)
    tools, baseline, parent = m531.verified(m531.BASE)
    raw, manifest = m529.evidence(m531.BASE, "capture", tools, "native", parent)
    analysis = m531.analyze(raw, baseline, False)
    check(
        digest(encode({"analysis": analysis, "capture": manifest, "observations": raw}))
        == REPORT,
        "native reconstruction",
    )
    for name in ("final-one", "final-two"):
        pinned(
            m526.BASE / name / "summary.json", analysis["history"]["m526SummarySha256"]
        )
    rows = raw["reads"]
    stamps = [s["stamp"] for s in rows]
    stats = {
        "reads": len(rows),
        "distinct": len({s["sequence"] for s in rows}),
        "nonzero": sum(t % 1000 != 0 for t in stamps),
        "future": sum(s["stamp"] > s["end"] for s in rows),
        "stampGcd": gcd(*stamps),
        "intervalGcd": gcd(*(b - a for a, b in pairwise(stamps))),
    }
    check(tuple(stats.values()) == (32, 32, 32, 6, 1, 1), "native baseline")
    return {
        "stats": stats,
        "projections": [
            dict(sequence=s["sequence"], **project(s["stamp"])) for s in rows
        ],
    }


def sequence_stats(rows):
    seq = [r["sequence"] for r in rows]
    low = [s % WORD for s in seq]
    return {
        "count": len(rows),
        "high": sorted({s >> 32 for s in seq}),
        "low": [min(low), max(low)],
        "repeats": len(seq) - len(set(seq)),
        "steps": Counter(str(b - a) for a, b in pairwise(seq)),
        "flags": sorted({r["presentationFlags"] for r in rows}),
        "outputs": sorted({r["syncOutputProxyId"] for r in rows}),
    }


def wayland():
    root = m525.BASE / "one"
    safe(root)
    for path in root.iterdir():
        check(not path.is_symlink(), "timeline link")
    data, intervals = m526.history(root)
    processes = {}
    traces = {}
    for p, timeline in zip(data["processes"], intervals, strict=True):
        raw = json.loads(
            pinned(
                m525.delays.OUTPUT / p["label"] / "stdout", p["sha256"]
            ).splitlines()[2]
        )
        rows = raw["frames"]
        check(
            raw["monotonic"]
            and len(timeline) == len(rows) - 1
            and len(raw["requests"]) == len(rows) + 1
            and all(
                r["presentation"] == "presented" and r["presentedNs"] % 1000 == 0
                for r in rows
            ),
            "motion grid",
        )
        processes[p["label"]] = dict(
            sequence_stats(rows),
            startup=raw["first"],
            surface=raw["surfaceId"],
            observer=raw["observerId"],
            requests=digest(encode(raw["requests"])),
        )
    for label, sha in m525.protocol.PINS.items():
        folder = m525.delays.OUTPUT / label
        report = json.loads(
            pinned(
                folder.parent / "report.json", m525.delays.REPORTS[folder.parent.name]
            )
        )
        raw = json.loads(
            pinned(
                folder / "stdout", report["attempts"][folder.name]["sha256"]
            ).splitlines()[2]
        )
        commits = m525.protocol.parse(
            pinned(folder / "stderr", sha).decode().splitlines(), raw["surfaceId"]
        )
        summary = m525.protocol.reconcile(commits, raw)
        primary = []
        intervening = []
        other = []
        for c in commits:
            main = next(
                (f for f in c["feedback"] if f["observer"] == raw["observerId"]), None
            )
            if main:
                primary.append(
                    [c["commit"], main["request"], main["proxy"], main["sequence"]]
                )
            else:
                intervening.append(c)
            other.extend(f for f in c["feedback"] if f["status"] != "presented")
        traces[label] = dict(
            summary=summary,
            surface=raw["surfaceId"],
            startup=primary[0],
            motion=primary[1:],
            beforePrimary=[c for c in intervening if c["commit"] < primary[0][0]],
            intervening=[
                c for c in intervening if primary[0][0] < c["commit"] < primary[-1][0]
            ],
            afterPrimary=[c for c in intervening if c["commit"] > primary[-1][0]],
            outputSets=sorted(
                {
                    tuple(f["outputs"])
                    for c in commits
                    for f in c["feedback"]
                    if f["status"] == "presented"
                }
            ),
            allPresented=sequence_stats(
                [
                    next(f for f in c["feedback"] if f["status"] == "presented")
                    for c in commits
                    if any(f["status"] == "presented" for f in c["feedback"])
                ]
            ),
            nonpresented=other,
            **sequence_stats(raw["frames"]),
        )
    totals = {
        "processes": len(processes),
        "motion": sum(p["count"] for p in processes.values()),
        "intervals": sum(map(len, intervals)),
        "preflights": len(traces),
        "requests": sum(t["summary"]["paired"] for t in traces.values()),
        "agreements": sum(t["summary"]["compared"] for t in traces.values()),
    }
    check(
        tuple(totals.values()) == (50, 56889, 56839, 6, 5896, 5894), "Wayland baseline"
    )
    return {"totals": totals, "measured": processes, "protocol": traces}


def synthetic():
    # Known low-word projection crossing a wrap with one intervening refresh.
    epoch = Epoch("synthetic", "panel", "controller", "fixed", "surface/1")
    lo = WORD - 1
    ticks = [1000000 + 4000000 * i + n for i, n in enumerate((449, 0, 450, 500, 981))]
    samples = [
        Sample(epoch, lo + i, t, t + 100, t + 200, 100) for i, t in enumerate(ticks)
    ]
    frames = (0, 2, 3, 4)
    proof = Evidence(
        epoch, "low32", (lo, lo + 4), tuple((i, i + 1, i + 10, lo + i) for i in frames)
    )
    cal = pairing.Calibration("mono", 0, 0, Fraction(1), 0, Fraction(0), 0)
    results = {}
    for model in project(0):
        rows = [
            Feedback(
                epoch,
                i,
                i + 1,
                i + 10,
                (lo + i) % WORD,
                project(ticks[i])[model],
                7,
                1000,
            )
            for i in frames
        ]
        results[model] = associate(frames, rows, samples, proof, cal)
    return results


def audit():
    for path in (m529.BASE, m530.BASE, m531.BASE, m525.delays.OUTPUT):
        safe(path)
    for name in ("one", "two"):
        safe(m530.BASE / "replay" / name)
    safe(m529.BASE / "replay/one")
    safe(m529.BASE / "replay/two")
    for phase in ("readiness", "capture"):
        safe(m529.BASE / phase)
    for line in read(m529.BASE / "history.sha256").decode().splitlines():
        safe((ROOT / line.split("  ", 1)[1]).parent)
    for session, sha in m525.delays.REPORTS.items():
        folder = m525.delays.OUTPUT / session
        for name in json.loads(pinned(folder / "report.json", sha))["attempts"]:
            safe(folder / name)
            check(not (folder / name / "stdout").is_symlink(), "stdout link")
    for label in m525.protocol.PINS:
        check(not (m525.delays.OUTPUT / label / "stderr").is_symlink(), "protocol link")
    intel = native()
    client = wayland()
    files = [
        p
        for p in HERE.glob("*.py")
        if not p.name.startswith("test_") or p.name == "test_m532.py"
    ]
    files.extend([HERE / "viewer.cpp", HERE.parent / "desktop/observer.h"])
    manifest = encode(
        {
            "tools": {str(p.relative_to(ROOT)): digest(read(p)) for p in files},
            "timelines": {
                p.name: digest(read(p)) for p in (m525.BASE / "one").glob("*.json.gz")
            },
            "m531": PINS,
            "m525": [m526.PIN, m526.DETAIL],
            "reports": m525.delays.REPORTS,
            "protocol": m525.protocol.PINS,
        }
    )
    return manifest, {
        "manifest": digest(manifest),
        "intel": intel,
        "wayland": client,
        "synthetic": synthetic(),
    }


def prepare(root):
    safe(root)
    manifest, _ = audit()
    root.mkdir(parents=True, exist_ok=True)
    check(not (root / "manifest.json").is_symlink(), "manifest link")
    with (root / "manifest.json").open("xb") as f:
        f.write(manifest)


def verified(root):
    safe(root)
    manifest, report = audit()
    check(read(root / "manifest.json") == manifest, "prepared identity")
    return report


def replay(root, name):
    check(name in ("one", "two"), "replay name")
    dest = root / "replay" / name
    safe(dest)
    report = encode(verified(root))
    dest.mkdir(parents=True)
    with (dest / "report.json").open("xb") as f:
        f.write(report)
    return report


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["prepare"]:
        prepare(BASE)
    elif args == ["selftest"]:
        verified(BASE)
        unittest.main(module="test_m532", argv=[sys.argv[0]])
    elif len(args) == 2 and args[0] == "replay":
        replay(BASE, args[1])
    else:
        raise SystemExit("prepare | selftest | replay one|two")
