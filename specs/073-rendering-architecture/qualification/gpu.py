"""M5.13 isolated capture and deterministic GPU timing replay."""

import argparse
import hashlib
import json
import math
import os
from fractions import Fraction
from itertools import pairwise

import publication
import publication_cd as cd
import reader
from acceptance import check
from prepare_gpu import BASE, DRIVER, VERSION
from presentation import ranks

SCHEDULE = [
    (scale, on)
    for scale, order in [(1, "0110"), (1.25, "1001")]
    for on in map(int, order)
]
REFRESH = 4166650


def uint(value):
    check(type(value) is int and 0 <= value < 2**64, "unsigned integer")
    return value


def ticks(value):
    check(isinstance(value, str) and value == str(int(value)), "timestamp encoding")
    return uint(int(value))


def convert(g, renders, *, setup_only=False):
    check(uint(g["version"]) == 1 and 0 < len(renders) <= 8192, "version or capacity")
    bits = uint(g["bits"])
    period = g["period"]
    check(
        type(period) in (float, int)
        and math.isfinite(period)
        and period >= 0
        and (bits == 0 or 36 <= bits <= 64),
        "queue properties",
    )
    check(g["extension"] in ("", "KHR", "EXT"), "extension")
    samples = []
    for boundary in ("before", "after"):
        group = g[boundary]
        check(
            isinstance(group, list)
            and len(group) <= 8
            and (g["extension"] or not group),
            "sample group",
        )
        parsed = [(ticks(t), uint(ns), uint(err)) for t, ns, err in group]
        check(all(a[1] <= b[1] for a, b in pairwise(parsed)), "sample order")
        if parsed:
            samples.append(min(parsed, key=lambda x: x[2]))
    if "unsupported" in g:
        check(
            "queries" not in g
            and g["unsupported"] in ("queue or pool", "command buffer"),
            "unsupported evidence",
        )
        return {"outcome": "unsupported", "reason": g["unsupported"]}
    if setup_only:
        check(bits and period and "queries" not in g, "setup evidence")
        renders = []
    else:
        check(bits and period and len(g["queries"]) == len(renders), "query capacity")
    modulus = 1 << bits
    period = Fraction(str(period))
    pairs = []
    available = True
    for i, (row, render) in enumerate(zip(g.get("queries", []), renders, strict=True)):
        serial, tick, a, x, b, y = row
        check(uint(serial) == i and uint(tick) == render["tick"], "GPU association")
        check(type(x) is type(y) is bool, "availability")
        available &= x and y
        pairs.append((ticks(a) % modulus, ticks(b) % modulus))
    if not available:
        return {"outcome": "unsupported", "reason": "unavailable query"}
    durations = [(b - a) % modulus for a, b in pairs]
    check(all(0 < d < modulus // 2 for d in durations), "invalid GPU duration")
    result = {
        "outcome": "relative only",
        "durationNs": [round(d * period) for d in durations],
        "selected": samples,
    }
    if len(samples) != 2 or max(s[2] for s in samples) * 20 > REFRESH:
        return result
    (a, start, _), (b, end, _) = samples
    span = (b - a) % modulus
    check(end > start, "calibration order")
    if not span or end - start >= modulus * period / 2:
        return result
    drift = end - start - span * period
    result["driftNs"] = round(drift)
    if abs(drift) * 20 > REFRESH:
        return result

    # Anchor each start on the nearest wrap. Clamp offset outside the
    # calibration interval for exposure and traversal before motion.
    def stamp(delta):
        return start + round(delta * period + drift * min(span, max(0, delta)) / span)

    mapped = []
    for (t, _), duration in zip(pairs, durations):
        delta = (t - a + modulus // 2) % modulus - modulus // 2
        mapped.append([stamp(delta), stamp(delta + duration)])
    check(all(a[0] < b[0] for a, b in pairwise(mapped)), "GPU marker order")
    result.update(outcome="calibrated", monotonicNs=mapped)
    return result


def instrumentation(raw, on):
    check(("gpuTiming" in raw) == bool(on), "instrumentation state")
    s = raw["startup"]
    check(s["overflow"] is False, "render overflow")
    if not on:
        return {}
    g = raw["gpuTiming"]
    result = convert(g, s["renders"])
    if result["outcome"] == "calibrated":
        before, after = result["selected"]
        motion = raw["originNs"] + raw["motionOffsetNs"]
        check(
            before[1] <= motion and after[1] >= motion + s["endNs"],
            "calibration boundaries",
        )
        origin = raw["originNs"] - s["documentNs"]
        for (start, end), frame in zip(
            result["monotonicNs"], s["renders"], strict=True
        ):
            check(
                origin + frame["renderStartNs"] - REFRESH // 20
                <= start
                < end
                <= after[1] + REFRESH // 20,
                "marker outside capture",
            )
    return {
        "gpu": result,
        "capabilities": {k: g[k] for k in ("bits", "period", "extension")},
    }


def validate(path, scale, on):
    meta, _, raw = map(json.loads, path.read_text().splitlines())
    check(
        meta["device"] == "NVIDIA GeForce RTX 4080 Laptop GPU"
        and meta["deviceType"] == 2,
        "RTX hardware",
    )
    args = (VERSION, "vulkan", scale, False, "every", "A")
    row = publication.analyze(path, args)
    row.update(instrumentation(raw, on))
    row["origin"] = raw["originNs"]
    row["frameCount"] = len(raw["frames"])
    row["renderNs"] = ranks(
        [f["submissionNs"] - f["renderStartNs"] for f in raw["frames"]]
    )
    row["resident"] = {k: raw[k] for k in ("cpu", "gpu", "prepared")}
    return row


def run(root, capture):
    cd.build()
    viewer = DRIVER / "viewer"
    digest = hashlib.sha256(viewer.read_bytes()).hexdigest()
    if capture:
        root.mkdir()
    rows = []
    previous = 0
    for i, (scale, on) in enumerate(SCHEDULE):
        path = root / f"{i}-{scale}-{on}.jsonl"
        if capture:
            os.environ.pop("M513_GPU", None)
            if on:
                os.environ["M513_GPU"] = "1"
            reader.launch(
                path, VERSION, "vulkan", scale, False, "every", "A", base=BASE
            )
        row = validate(path, scale, on)
        check(row["origin"] > previous, "duplicate or reordered process")
        previous = row["origin"]
        rows.append(row)
        print(
            path.name,
            row.get("gpu", {}).get("outcome", "off"),
            row["frameCount"],
            flush=True,
        )
    check(hashlib.sha256(viewer.read_bytes()).hexdigest() == digest, "viewer changed")
    check(
        set(root.glob("*.jsonl"))
        == {root / f"{i}-{scale}-{on}.jsonl" for i, (scale, on) in enumerate(SCHEDULE)},
        "unexpected evidence",
    )
    report = {
        "viewer": digest,
        "binaries": cd.BINARIES,
        "rows": rows,
    }
    output = json.dumps(report, sort_keys=True) + "\n"
    file = root / "report.json"
    if capture:
        file.write_text(output)
    else:
        check(output == file.read_text(), "altered evidence")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["capture", "replay"])
    parser.add_argument("name")
    args = parser.parse_args()
    check(args.name.isidentifier(), "capture directory")
    run(BASE / args.name, args.command == "capture")
