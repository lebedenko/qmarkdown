"""M5.15 supervised four-mode isolated diagnostic."""

import argparse
import csv
import json
import math
import os
import subprocess
import time
from contextlib import nullcontext
from pathlib import Path

import gpu
import overhead as o
import prepare_gpu
import publication
import publication_cd as cd
import reader
from acceptance import check

BASE = o.BASE.with_name("m515")
VIEWER = BASE / gpu.VERSION / "pacing-driver/viewer"
BLOCKS = ("OBFS", "BSOF", "SFBO", "FOSB")
SESSIONS = (BLOCKS, BLOCKS[::-1])
FIELDS = (
    "name",
    "uuid",
    "pstate",
    "clocks.gr",
    "clocks.mem",
    "utilization.gpu",
    "temperature.gpu",
    "power.draw",
)
TIMES = {"configureNs", "initializeNs", "beforeNs", "afterNs"}
IDLE = 120_000_000_000


def instrument(raw, mode):
    e = raw["experiment"]
    s = raw["startup"]
    frames = s["renders"]
    setup = mode in ("S", "F")
    check(
        mode in tuple("OBSF")
        and e["mode"] == mode
        and gpu.uint(e["version"]) == 2
        and e["setup"] is setup,
        "mode",
    )
    keys = {"mode", "version", "boundaries", "setup"}
    check(set(e) == (keys | TIMES | {"clocks"} if setup else keys), "experiment fields")
    pairs = [[gpu.uint(i), gpu.uint(t)] for i, t in e["boundaries"]]
    check(
        0 < len(frames) <= 8192
        and pairs
        == ([] if mode == "O" else [[i, f["tick"]] for i, f in enumerate(frames)]),
        "boundaries",
    )
    gpu.instrumentation(raw, mode == "F")
    if not setup:
        return {}
    g = e["clocks"]
    check(
        set(g) == {"version", "period", "bits", "extension", "before", "after"}
        and len(g["before"]) == len(g["after"]) == 8,
        "clock evidence",
    )
    if mode == "F":
        full = raw["gpuTiming"]
        check(full == dict(g, queries=full["queries"]), "clock mismatch")
    timing = gpu.convert(g, frames, setup_only=True)
    motion = raw["originNs"] + raw["motionOffsetNs"]
    check(
        timing["outcome"] == "calibrated"
        and g["before"][-1][1] <= motion
        and g["after"][0][1] >= motion + s["endNs"],
        "calibration",
    )
    check(all(gpu.uint(e[k]) for k in TIMES), "setup duration")
    return {
        **{k: e[k] for k in TIMES},
        "driftNs": timing["driftNs"],
        "deviationNs": [v[2] for v in timing["selected"]],
        "capabilities": {k: g[k] for k in ("period", "bits", "extension")},
    }


def parse_gpu(output):
    [line] = csv.reader(output.splitlines(), skipinitialspace=True)
    values = dict(zip(FIELDS, line, strict=True))
    check(
        values["name"] == "NVIDIA GeForce RTX 4080 Laptop GPU"
        and values["uuid"].startswith("GPU-"),
        "hardware",
    )
    for k in FIELDS[2:]:
        v = values[k]
        if v.startswith("[") or v == "N/A":
            values[k] = {"unavailable": v}
        else:
            values[k] = float(v.removeprefix("P"))
            check(math.isfinite(values[k]), "metric")
    return values


def snapshot():
    start = time.monotonic_ns()
    data = {}
    for key, path, parse in (
        ("load", "loadavg", lambda s: list(map(float, s.split()[:3]))),
        ("cpu", "stat", lambda s: list(map(int, s.splitlines()[0].split()[1:]))),
        (
            "pressure",
            "pressure/cpu",
            lambda s: {
                f"{line.split()[0]}_{k}": int(v) if k == "total" else float(v)
                for line in s.splitlines()
                for k, v in (item.split("=") for item in line.split()[1:])
            },
        ),
    ):
        try:
            data[key] = parse(Path("/proc", path).read_text())
        except OSError as err:
            data[key] = {"unavailable": str(err)}
    result = subprocess.run(
        [
            "nvidia-smi",
            "--query-gpu=" + ",".join(FIELDS),
            "--format=csv,noheader,nounits",
        ],
        capture_output=True,
        text=True,
        timeout=5,
        check=True,
    )
    data.update(parse_gpu(result.stdout))
    return dict(data, start=start, duration=time.monotonic_ns() - start)


def delta(a, b):
    result = {}
    if isinstance(a["cpu"], list) and isinstance(b["cpu"], list):
        counters = [y - x for x, y in zip(a["cpu"], b["cpu"], strict=True)]
        check(len(counters) >= 8 and min(counters) >= 0, "CPU regression")
        result["cpu"] = counters
        total = sum(counters[:8])
        if total:
            result["busyPercent"] = 100 * (total - sum(counters[3:5])) / total
    for k, v in a["pressure"].items():
        if k.endswith("_total") and k in b["pressure"]:
            result[k] = gpu.uint(b["pressure"][k] - v)
    return result


def startup(t, raw):
    a, b, c = [gpu.uint(t[k]["elapsedNs"]) for k in ("initial", "forward", "reverse")]
    motion = gpu.uint(raw["motionOffsetNs"])
    check(
        0
        < gpu.uint(t["compositionNs"])
        <= gpu.uint(t["swapNs"])
        <= a
        < b
        < c
        <= motion,
        "traversal",
    )
    return {
        "composition": t["compositionNs"],
        "swap": t["swapNs"],
        "forward": b - a,
        "reverse": c - b,
        "motion": motion,
        "measurement": motion + raw["startup"]["warmupNs"],
    }


def validate(path, mode, pre, post):
    _, t, raw = map(json.loads, path.read_text().splitlines())
    setup = instrument(raw, mode)
    row = gpu.validate(path, 1.25, mode == "F")
    publication.reconstruct(raw, "every", checkpoint=True)
    s = raw["startup"]
    check(
        s["warmupNs"] == 250000000
        and s["endNs"] == 1250000000
        and sum(row["gaps"]["measurement"].values()) > 0,
        "window",
    )
    check(
        pre["start"] + gpu.uint(pre["duration"]) < row["origin"] < post["start"],
        "process order",
    )
    return dict(
        o.process(path, row, mode),
        startupNs=startup(t, raw),
        setup=setup,
        pre=pre,
        post=post,
        delta=delta(pre, post),
    )


def save(path, value):
    with path.open("x") as f:
        f.write(json.dumps(value, sort_keys=True) + "\n")


def run(
    capture, *, base=None, sessions=SESSIONS, pins=None, inspect=None, observer=None
):
    root = (base or BASE) / "isolated"
    intervals = []
    boundaries = []
    if capture:
        root.mkdir()
    viewer = o.digest(VIEWER)
    uuid = None
    if pins:
        check(
            viewer == pins["viewer"] and cd.BINARIES == pins["binaries"], "binary pins"
        )
        uuid = pins["uuid"]

    def verify():
        cd.build()
        check(o.digest(VIEWER) == viewer, "viewer changed")
        if pins:
            module = f"{gpu.VERSION}/src/QMarkdown/libQMarkdown.so"
            check(
                o.digest(BASE / module) == pins["binaries"]["m511/" + module], "module"
            )

    previous = 0
    rows = []
    hashes = {}
    for n, blocks in enumerate(sessions, 1):
        folder = root / str(n)
        if capture:
            folder.mkdir()
        if n > 1:
            idle = root / (f"idle-{n - 1}.json" if pins else "idle.json")
            if capture:
                start = time.monotonic_ns()
                time.sleep(IDLE / 1e9)
                save(idle, [start, time.monotonic_ns()])
            start, end = json.loads(idle.read_text())
            check(previous <= start and end - start >= IDLE, "session interval")
            previous = end
            intervals.append([start, end])
            hashes[idle.name] = o.digest(idle)
        launches = []
        first = len(rows)
        for i, mode in enumerate("".join(blocks), 1):
            condition = mode
            if observer:
                mode = "F"
            verify()
            path = folder / f"{i:02}-{condition}.jsonl"
            before = path.with_suffix(".pre.json")
            after = path.with_suffix(".post.json")
            observe = observer and (
                condition == "B" or getattr(observer, "both", False)
            )
            if capture:
                os.environ["M515_MODE"] = mode
                save(before, snapshot())
            pre = json.loads(before.read_text())
            uuid = uuid or pre["uuid"]
            check(pre["uuid"] == uuid and pre["start"] > previous, "identity or order")
            if capture:
                try:
                    with observer.observe(path, uuid) if observe else nullcontext():
                        reader.launch(
                            path,
                            gpu.VERSION,
                            "vulkan",
                            1.25,
                            False,
                            "every",
                            "A",
                            base=BASE,
                        )
                finally:
                    save(after, snapshot())
            post = json.loads(after.read_text())
            check(post["uuid"] == uuid, "changed GPU")
            previous = post["start"] + gpu.uint(post["duration"])
            verify()
            row = validate(path, mode, pre, post)
            if observer:
                row["condition"] = condition
                if observe:
                    for suffix in (
                        getattr(observer, "suffix", ".samples.json"),
                        *getattr(observer, "additional", ()),
                    ):
                        telemetry = path.with_suffix(suffix)
                        hashes[str(telemetry.relative_to(root))] = o.digest(telemetry)
            if inspect:
                inspect(row, path)
            launches.append(str(path.relative_to(root)))
            rows.append(row)
            for file in (before, path, after):
                hashes[str(file.relative_to(root))] = o.digest(file)
            print(n, path.name, row["windows"]["measurement"]["frames"], flush=True)
        if pins:
            boundaries.append(
                {
                    "start": rows[first]["pre"]["start"],
                    "end": previous,
                    "launches": launches,
                }
            )
    check(
        {
            str(p.relative_to(root))
            for p in root.rglob("*.json*")
            if p != root / "manifest.json"
        }
        == set(hashes),
        "unexpected evidence",
    )
    manifest = {
        "viewer": viewer,
        "binaries": cd.BINARIES,
        "uuid": uuid,
        "hashes": hashes,
    }
    if pins:
        manifest.update(sessions=boundaries, intervals=intervals)
    if observer:
        manifest.update(observer=observer.CONFIG, schedule=list(sessions), idleNs=IDLE)
    file = root / "manifest.json"
    if capture:
        save(file, manifest)
    else:
        check(json.loads(file.read_text()) == manifest, "altered evidence")
    return rows, intervals if pins else end - start


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["prepare", "capture"])
    if parser.parse_args().command == "prepare":
        prepare_gpu.prepare(diagnostic=True)
    else:
        run(True)
