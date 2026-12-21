"""M5.14 isolated probe comparison. One fresh directory per capture."""

import argparse
import hashlib
import json
import os
from itertools import pairwise
from statistics import median

import gpu
import prepare_gpu
import publication
import publication_cd as cd
import reader
from acceptance import check
from deadlines import cadence
from presentation import ranks

BASE = prepare_gpu.BASE.with_name("m514")
VIEWER = BASE / gpu.VERSION / "pacing-driver/viewer"
BLOCKS = ("OBF", "FBO", "BFO", "OFB", "FOB", "BOF")
ORDER = "".join(BLOCKS)
HISTORY = prepare_gpu.BASE / "external"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def instrument(raw, mode):
    e = raw["experiment"]
    frames = raw["startup"]["renders"]
    check(
        mode in ("O", "B", "F") and e["mode"] == mode and gpu.uint(e["version"]) == 1,
        "probe mode",
    )
    pairs = [[gpu.uint(i), gpu.uint(t)] for i, t in e["boundaries"]]
    expected = [] if mode == "O" else [[i, f["tick"]] for i, f in enumerate(frames)]
    check(0 < len(frames) <= 8192 and pairs == expected, "external commands")
    data = gpu.instrumentation(raw, mode == "F")
    if mode == "F":
        check(data["gpu"]["outcome"] == "calibrated", "incomplete GPU timing")


def validate(path, mode, previous):
    raw = json.loads(path.read_text().splitlines()[2])
    check(gpu.uint(raw["originNs"]) > previous, "duplicate or reordered process")
    instrument(raw, mode)
    row = gpu.validate(path, 1.25, mode == "F")
    publication.reconstruct(raw, "every", checkpoint=True)
    s = raw["startup"]
    check(
        s["warmupNs"] == 250000000
        and s["endNs"] == 1250000000
        and sum(row["gaps"]["measurement"].values()) > 0,
        "measurement window",
    )
    return row


def session(root, capture):
    cd.build()
    viewer = digest(VIEWER)
    if capture:
        root.mkdir()
    rows = []
    previous = 0
    paths = [root / f"{i:02}-{mode}.jsonl" for i, mode in enumerate(ORDER, 1)]
    for path, mode in zip(paths, ORDER, strict=True):
        if capture:
            os.environ["M514_MODE"] = mode
            reader.launch(
                path, gpu.VERSION, "vulkan", 1.25, False, "every", "A", base=BASE
            )
        row = validate(path, mode, previous)
        previous = row["origin"]
        rows.append(row)
        check(digest(VIEWER) == viewer, "changed viewer")
        cd.build()
        print(path.name, row["frameCount"], row["gaps"]["measurement"], flush=True)
    check(set(root.glob("*.jsonl")) == set(paths), "unexpected evidence")
    manifest = {
        "viewer": viewer,
        "binaries": cd.BINARIES,
        "order": ORDER,
        "hashes": [r["sha256"] for r in rows],
    }
    file = root / "manifest.json"
    if capture:
        file.write_text(json.dumps(manifest, sort_keys=True) + "\n")
    else:
        check(json.loads(file.read_text()) == manifest, "altered evidence")
    if not capture:
        return [process(p, r, m) for p, r, m in zip(paths, rows, ORDER, strict=True)]


def phase(s, f):
    elapsed = f["submissionNs"] - s["motionNs"]
    if elapsed < 0:
        return "startup"
    if elapsed < s["warmupNs"]:
        return "warmup"
    return "measurement" if elapsed < s["endNs"] else "settlement"


def gap_stats(gaps):
    result = cadence(gaps)
    runs = result["runs"]
    extra = sum(g["delta"] - 1 for g in gaps)
    return {
        "gaps": len(gaps),
        "extra": extra,
        "rate": 100 * extra / len(gaps) if gaps else None,
        "cadence": result["classification"] if gaps else None,
        "transitions": max(0, len(runs) - 1),
        "uninterrupted": max((r["length"] for r in runs if r["delta"] == 1), default=0),
        "alternating": max((r["length"] for r in runs if r["delta"] == 2), default=0),
    }


def windows(raw, durations, *, quarters=False):
    s = raw["startup"]
    renders = s["renders"]
    ticks = [(i, f) for i, f in enumerate(renders) if f["tick"]]
    compositions = []
    publication.reconstruct(raw, "every", checkpoint=True, compositions=compositions)
    output = {}
    keys = ("startup", "warmup", "measurement", "settlement")

    def bucket(f):
        if quarters:
            return (f["submissionNs"] - s["motionNs"] - s["warmupNs"]) // 250_000_000
        return phase(s, f)

    for key in range(4) if quarters else keys:
        indices = [i for i, f in enumerate(renders) if bucket(f) == key]
        armed = [f for i, f in ticks if bucket(f) == key]
        gaps = [
            {
                "tick": a["tick"],
                "delta": j - i,
                "spacing": b["submissionNs"] - a["submissionNs"],
            }
            for (i, a), (j, b) in pairwise(ticks)
            if bucket(b) == key
        ]
        times = {
            "spacing": [g["spacing"] for g in gaps],
            "publication": [d for i, d, _ in compositions if bucket(renders[i]) == key],
            "eligible": [
                d
                for i, d, eligible in compositions
                if eligible and bucket(renders[i]) == key
            ],
        }
        if durations:
            times["gpu"] = [durations[i] for i in indices]
        for name, start, end in (
            ("syncEnd", "syncEndNs", "submissionNs"),
            ("render", "renderStartNs", "submissionNs"),
            ("swap", "submissionNs", "swapNs"),
            ("total", "syncStartNs", "swapNs"),
        ):
            times[name] = [f[end] - f[start] for f in armed]
            times["all_" + name] = [
                renders[i][end] - renders[i][start] for i in indices
            ]
        output[key] = dict(
            **gap_stats(gaps),
            frames=len(armed),
            renders=len(indices),
            samples={k: len(v) for k, v in times.items()},
            ns={k: ranks(v) for k, v in times.items() if v},
        )
        if quarters:
            output[key]["runs"] = cadence(gaps)["runs"]
    if quarters:
        check(
            sum(w["frames"] for w in output.values()) == len(raw["frames"]),
            "quarter attribution",
        )
        return list(output.values())
    check(output["measurement"]["frames"] == len(raw["frames"]), "window attribution")
    return output


def process(path, row, mode):
    raw = json.loads(path.read_text().splitlines()[2])
    timing = row.get("gpu", {})
    data = {
        k: row[k]
        for k in (
            "sha256",
            "origin",
            "traversal",
            "work",
            "resident",
            "stale",
            "publications",
            "extra",
            "cadence",
        )
    }
    if timing:
        data.update(
            capabilities=row["capabilities"],
            driftNs=timing["driftNs"],
            deviationNs=[s[2] for s in timing["selected"]],
        )
    return dict(data, mode=mode, windows=windows(raw, timing.get("durationNs")))


def sensitivity(values, orders):
    check(len(values) == len(orders) == 6 and sum(orders) == 3, "incomplete comparison")
    return {
        "blocks": values,
        "median": median(values),
        "omit": [median(values[:i] + values[i + 1 :]) for i in range(6)],
        "leftFirst": median(v for v, b in zip(values, orders) if b),
        "rightFirst": median(v for v, b in zip(values, orders) if not b),
    }


def direction(summary):
    values = summary["blocks"]
    for sign in (1, -1):
        if (
            sum(sign * v > 0 for v in values) >= 5
            and sign * summary["median"] >= 5
            and all(sign * v > 0 for v in summary["omit"])
        ):
            return sign
    return 0


def verdict(frames, rate):
    # Positive means worse cadence for the left mode.
    signs = {-direction(frames), direction(rate)} - {0}
    if len(signs) > 1:
        return "conflict"
    return "worse" if 1 in signs else "better" if signs else "inconclusive"


def compare(rows, left, right):
    check("".join(r["mode"] for r in rows) == ORDER, "process order")
    orders = [block.index(left) < block.index(right) for block in BLOCKS]
    pairs = []
    for i, block in enumerate(BLOCKS):
        group = {
            m: rows[3 * i + j]["windows"]["measurement"] for j, m in enumerate(block)
        }
        a, b = group[left], group[right]
        diff = {
            k: a[k] - b[k]
            for k in ("frames", "rate", "transitions", "uninterrupted", "alternating")
        }
        diff["percent"] = 100 * diff["frames"] / b["frames"]
        for k in a["ns"].keys() & b["ns"].keys():
            for p, x, y in zip(
                ("50", "95", "99", "Max"), a["ns"][k], b["ns"][k], strict=True
            ):
                diff[k + p] = x - y
        pairs.append(diff)
    stats = {
        k: sensitivity([p[k] for p in pairs], orders)
        for k in set.intersection(*(set(p) for p in pairs))
    }
    return {
        "leftFirst": orders,
        "stats": stats,
        "outcome": verdict(stats["percent"], stats["rate"]),
    }


def replay():
    check(
        digest(HISTORY / "report.json")
        == "e46a929c619ffb05e238c40d9114c6c7eeff42e9d17d2cd7421053750e552f13",
        "history changed",
    )
    gpu.run(HISTORY, False)
    old = json.loads((HISTORY / "report.json").read_text())["rows"]
    history = [
        process(HISTORY / f"{i}-1.25-{on}.jsonl", old[i], "F" if on else "O")
        for i, (scale, on) in enumerate(gpu.SCHEDULE)
        if scale == 1.25
    ]
    rows = session(BASE / "isolated", False)
    comparisons = {key: compare(rows, *key) for key in ("BO", "FB", "FO")}
    result = {
        "history": history,
        "blocks": BLOCKS,
        "rows": rows,
        "comparisons": comparisons,
    }
    (BASE / "analysis.json").write_text(json.dumps(result, sort_keys=True) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["prepare", "capture", "replay"])
    args = parser.parse_args()
    if args.command == "prepare":
        prepare_gpu.prepare(experiment=True)
    elif args.command == "capture":
        session(BASE / "isolated", True)
    else:
        replay()
