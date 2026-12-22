"""Single-use M5.23 isolated scheduling experiment."""

import argparse
import gzip
import hashlib
import json
import os
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

import drift
import m522
import onset
import onset_sources as sources
import power
import recurrence
import scheduling as s
import vulkan_analysis
import vulkan_calls as vk
from acceptance import check
from overhead import digest

BASE = vk.BASE.with_name("m523")
TOOLS = BASE / "tools"
LAYER = TOOLS / "layer"
LIB = LAYER / "schedule.so"
MOCK = TOOLS / "mock"
NAME = "VK_LAYER_M523_schedule"
CONFIG = TOOLS / "identity.json"
SUMMARY = "f40f21e49063821aabadf5fa8cf52f0d4fc6173c031707355654f2cd142d3776"


def identity():
    check(set(LAYER.iterdir()) == {LIB, LAYER / "schedule.json"}, "layer files")
    return {
        str(p): digest(p)
        for p in (
            LIB,
            MOCK,
            LAYER / "schedule.json",
            vk.HERE / "schedule.h",
            vk.HERE / "schedule_mock.cpp",
            vk.HERE / "vulkan_layer.cpp",
        )
    }


def prepare():
    vk.Layer()
    LAYER.mkdir(parents=True, exist_ok=True)
    source = (vk.HERE / "vulkan_layer.cpp").read_text()
    # Insert only the presentation hook into a private build copy.
    for old, new in [
        (
            "VkResult QueuePresentKHR(",
            '#include "schedule.h"\nVkResult QueuePresentKHR(',
        ),
        (
            'Call c("QueuePresentKHR", h);',
            'U entry = now(); Call c("QueuePresentKHR", h);',
        ),
        ("FORWARD(QueuePresentKHR, p);", "return schedule(c, entry, h, p);"),
    ]:
        check(source.count(old) == 1, "layer anchor")
        source = source.replace(old, new)
    unit = TOOLS / "scheduled.cpp"
    unit.write_text("#include <cerrno>\n" + source)
    for src, out, extra in [
        (unit, LIB, ["-shared", "-fPIC", "-fvisibility=hidden"]),
        (vk.HERE / "schedule_mock.cpp", MOCK, []),
    ]:
        subprocess.run(
            [
                "g++",
                "-std=c++20",
                "-O2",
                "-pthread",
                "-I",
                TOOLS,
                "-I",
                vk.HERE,
                *extra,
                src,
                "-o",
                out,
            ],
            check=True,
        )
    manifest = json.loads(vk.MANIFEST.read_text())
    manifest["layer"].update(name=NAME, library_path=str(LIB))
    (LAYER / "schedule.json").write_bytes(onset.encode(manifest))
    CONFIG.write_bytes(onset.encode(identity()))


def history():
    seen = m522.history()
    check(
        len(seen) == 130
        and digest(m522.BASE / "isolated/manifest.json")
        == "cdeb13879ea9fe0ae2771a9aad96d6d03f525ee5c9b23bcb68c51bcd38bccd3b",
        "historical cohort",
    )
    data = m522.experiment(m522.Supervisor(seen), False)
    matches = [
        p["matches"][recurrence.PRIMARY] for p in data["processes"] if p["matches"]
    ]
    check(
        hashlib.sha256(onset.encode(data)).hexdigest() == SUMMARY
        and sum(m["matched"] for m in matches) == 354
        and sum(m["total"] for m in matches) == 419,
        "M5.22 replay",
    )
    return seen


class Supervisor(vk.BalancedLayer):
    both = True
    additional = (".schedule.json",)

    def __init__(self, seen):
        self.seen = seen
        self.CONFIG = json.loads(CONFIG.read_bytes())
        self.verify()
        self.processes = []
        self.traces = []

    def verify(self):
        vk.Layer()
        check(identity() == self.CONFIG, "schedule layer identity")

    @contextmanager
    def observe(self, path, uuid):
        self.verify()
        with patch.dict(
            os.environ,
            VK_LAYER_PATH=str(LAYER),
            VK_INSTANCE_LAYERS=NAME,
            M519_TRACE=str(path.with_suffix(self.suffix)),
            M523_TRACE=str(path.with_suffix(self.additional[0])),
            M523_SEED=str(len(self.processes) + 1),
            M523_ARM=path.stem[-1],
        ):
            yield

    def inspect(self, row, path):
        sha = digest(path)
        sources.verify(path, sha, self.seen)
        arm = row["condition"]
        # Both arms use the full M5.20 instrumented pipeline.
        row["condition"] = "B"
        super().inspect(row, path)
        _, traversal, raw = map(json.loads, path.read_bytes().splitlines())
        bounds = sources.startup.capture(traversal, raw, False)["boundariesNs"]
        detail = row["detail"]
        sources.extend(raw, path, detail)
        detail["group"] = row["condition"] = arm
        seed = len(self.processes) + 1
        calls = vk.decode(json.loads(path.with_suffix(self.suffix).read_bytes()))
        records = s.decode(
            json.loads(path.with_suffix(self.additional[0]).read_bytes()),
            calls,
            row["events"],
            seed,
            arm,
        )
        check(records[-1]["release"] < row["post"]["start"], "release clock")
        s.reconcile(detail, row["events"], records, calls, raw["startup"])
        trace = onset.reconstruct(
            raw, sources.timeline(raw, bounds), "every", detail, False
        )
        trace["presentations"] = records
        result = s.analyze(trace, records)
        if arm == "A":
            recurrence.annotate(trace, detail)
            result["historicalComparison"] = historical_comparison(trace["gaps"])
        self.traces.append(trace)
        self.processes.append(dict(result, arm=arm, seed=seed, sha256=sha))


def experiment(layer, capture):
    rows, idles = drift.run(
        capture,
        base=BASE,
        sessions=power.SESSIONS,
        pins=m522.pins(),
        inspect=layer.inspect,
        observer=layer,
    )
    data = vulkan_analysis.analyze(rows, idles, BASE / "isolated")
    return dict(data, processes=layer.processes, decision=s.decide(layer.processes))


def capture(layer):
    (BASE / "reserved").mkdir()
    try:
        experiment(layer, True)
        (BASE / "reserved/manifest.sha256").write_text(
            digest(BASE / "isolated/manifest.json")
        )
    except BaseException as exc:
        n = len(layer.processes)
        hashes = {
            str(p.relative_to(BASE)): digest(p) for p in BASE.rglob("*") if p.is_file()
        }
        (BASE / "interrupted.json").write_bytes(
            onset.encode(
                {
                    "completed": n,
                    "position": min(n + 1, 32),
                    "reason": repr(exc),
                    "hashes": hashes,
                }
            )
        )
        raise


def historical_comparison(gaps):
    return recurrence.compare(gaps).get(
        recurrence.PRIMARY, dict(recurrence.summary([]), pairs=[])
    )


INTERRUPTED = "a19ec6c3bcd80a345c522df19cbcbae0a25583fdf36a97e9fea1a6235481eec7"


def prefix(layer):
    """The interrupted sample cannot enter the balanced decision pipeline."""
    manifest = BASE / "interrupted.json"
    check(digest(manifest) == INTERRUPTED, "unknown interruption")
    stopped = json.loads(manifest.read_bytes())
    files = {
        str(p.relative_to(BASE)): digest(p)
        for d in (TOOLS, BASE / "isolated")
        for p in d.rglob("*")
        if p.is_file()
    }
    check(files == stopped["hashes"], "altered prefix")
    pins = m522.pins()
    drift.cd.build()
    check(
        digest(drift.VIEWER) == pins["viewer"]
        and drift.cd.BINARIES == pins["binaries"],
        "binary pins",
    )
    previous = 0
    details = []
    root = BASE / "isolated"
    idle = json.loads((root / "idle-1.json").read_bytes())
    for index in range(stopped["position"]):
        session, i = divmod(index, 16)
        if index == 16:
            check(previous <= idle[0] and idle[1] - idle[0] >= drift.IDLE, "idle")
            previous = idle[1]
        arm = power.SESSIONS[session][i]
        path = root / str(session + 1) / f"{i + 1:02}-{arm}.jsonl"
        pre, post = [
            json.loads(path.with_suffix(f".{name}.json").read_bytes())
            for name in ("pre", "post")
        ]
        check(
            pre["uuid"] == post["uuid"] == pins["uuid"] and pre["start"] > previous,
            "GPU or order",
        )
        previous = post["start"] + post["duration"]
        row = drift.validate(path, "F", pre, post)
        row["condition"] = arm
        layer.inspect(row, path)
        layer.processes[-1]["measurement"] = row["windows"]["measurement"]
        details.append(row["detail"])
    return {
        "status": "interrupted",
        "interruption": stopped,
        "idle": idle,
        "processes": layer.processes,
        "details": details,
        "decision": None,
    }


def run(command, output=None):
    if command in ("replay", "prefix"):
        if command == "replay":
            check(
                not (BASE / "interrupted.json").exists()
                and digest(BASE / "isolated/manifest.json")
                == (BASE / "reserved/manifest.sha256").read_text(),
                "interrupted or changed",
            )
        check(output and output.isalnum(), "output name")
        layer = Supervisor(set())
        data = prefix(layer) if command == "prefix" else experiment(layer, False)
        dest = BASE / output
        dest.mkdir()
        (dest / "summary.json").write_bytes(onset.encode(data))
        for i, t in enumerate(layer.traces, 1):
            (dest / f"{i:02}.json.gz").write_bytes(
                gzip.compress(onset.encode(t), compresslevel=1, mtime=0)
            )
        return
    check(
        not any(
            (BASE / k).exists() for k in ("reserved", "isolated", "interrupted.json")
        ),
        "no retries",
    )
    if command == "prepare":
        prepare()
        return
    check(not any(k.startswith("M523_") for k in os.environ), "schedule environment")
    check(
        subprocess.check_output([MOCK]).decode()
        == "".join(str(s.label(1, i) or 0) for i in range(300)),
        "mock labels",
    )
    subprocess.run(
        [sys.executable, "-m", "unittest", "test_m523"], cwd=vk.HERE, check=True
    )
    layer = Supervisor(history())
    if command == "capture":
        check(Path("/dev/nvidia0").exists(), "GPU unavailable")
        capture(layer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command", choices=["prepare", "preflight", "capture", "replay", "prefix"]
    )
    parser.add_argument("output", nargs="?")
    args = parser.parse_args()
    run(args.command, args.output)
