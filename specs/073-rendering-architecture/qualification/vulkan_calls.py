"""M5.19 and M5.20 private explicit layer and single-use isolated supervisor."""

import argparse
import json
import os
import shutil
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

import drift
import gpu
import power
import residual
from acceptance import check
from overhead import digest
from vulkan_trace import associate, decode

HERE = Path(__file__).resolve().parent
BASE = power.BASE.with_name("m519")
BALANCED = BASE.with_name("m520")
ROOT = BASE / "isolated"
LAYER = BASE / "layer"
LIB = LAYER / "calls.so"
NAME = "VK_LAYER_M519_calls"
MANIFEST = LAYER / "calls.json"
CONFIG = BASE / "identity.json"
HISTORY = "7943bbb8c24446cc37c957be266f5e57724d178d36e5b9fc2d086908041fe49e"
ENV = {"VK_LAYER_PATH": str(LAYER), "VK_INSTANCE_LAYERS": NAME}


def encode(data):
    return json.dumps(data, sort_keys=True, allow_nan=False) + "\n"


def identity():
    sdk = BASE.parent / f"qt-{gpu.VERSION}"
    paths = [
        LIB,
        MANIFEST,
        BASE / "mock",
        HERE / "vulkan_layer.cpp",
        HERE / "vulkan_mock.cpp",
        Path("/usr/lib/libvulkan.so.1"),
        sdk / "plugins/platforms/libqxcb.so",
        *(sdk / f"lib/libQt6{k}.so.6" for k in ("Core", "Gui", "Quick", "Qml")),
    ]
    check(set(LAYER.iterdir()) == {LIB, MANIFEST}, "layer directory")
    return {str(p): digest(p) for p in paths}


def prepare():
    check(not ROOT.exists(), "capture exists")
    LAYER.mkdir(parents=True, exist_ok=True)
    for src, out, extra in [
        ("vulkan_layer.cpp", LIB, ["-shared", "-fPIC", "-fvisibility=hidden"]),
        ("vulkan_mock.cpp", BASE / "mock", []),
    ]:
        subprocess.run(
            ["g++", "-std=c++20", "-O2", "-pthread", *extra, HERE / src, "-o", out],
            check=True,
        )
    MANIFEST.write_text(
        encode(
            {
                "file_format_version": "1.2.0",
                "layer": {
                    "name": NAME,
                    "type": "GLOBAL",
                    "library_path": str(LIB),
                    "api_version": "1.4.0",
                    "implementation_version": "1",
                    "description": "Feature 073 isolated timing",
                },
            }
        )
    )
    CONFIG.write_text(encode(identity()))


class Layer:
    suffix = ".calls.json"

    def __init__(self):
        self.CONFIG = json.loads(CONFIG.read_text())
        self.verify()

    def verify(self):
        check(identity() == self.CONFIG, "changed layer, loader or SDK")

    @contextmanager
    def observe(self, path, uuid):
        self.verify()
        with patch.dict(
            os.environ, dict(ENV, M519_TRACE=str(path.with_suffix(self.suffix)))
        ):
            yield

    def inspect(self, row, path):
        self.verify()
        # Reuse F detectors without invoking the M5.17 sampler.
        condition = row.pop("condition")
        power.inspect(row, path)
        row["condition"] = condition
        trace = path.with_suffix(self.suffix)
        if condition == "B":
            calls = decode(json.loads(trace.read_text()))
            associate(calls, row["events"])
            check(
                all(
                    row["pre"]["start"] < c.start <= c.end < row["post"]["start"]
                    for c in calls
                ),
                "trace clock",
            )
        else:
            check(not trace.exists(), "control trace")
        row["detail"] = residual.process(row, path, condition, int(path.stem[:2]))


class BalancedLayer(Layer):
    completed = 0

    def inspect(self, row, path):
        from vulkan_analysis import enrich

        super().inspect(row, path)
        if row["condition"] == "B":
            enrich(row, path)
            detail = row["detail"]
            events = detail["events"]
            offsets = [e["returnMinusSwap"] for e in events]
            detail["offsets"] = dict(
                residual.distribution(events, ["returnMinusSwap"]),
                minimum=min(offsets),
                positive=sum(x > 0 for x in offsets),
            )
        self.completed += 1


def preflight(balanced=False):
    check(
        not any(
            k in os.environ
            for k in (
                *ENV,
                "M519_TRACE",
                "VK_ADD_LAYER_PATH",
                "VK_LOADER_LAYERS_ENABLE",
            )
        ),
        "control environment",
    )
    check(
        all(shutil.which(p) for p in ("nvidia-smi", "xvfb-run", "Xvfb", "xauth")),
        "dependencies",
    )
    layer = BalancedLayer() if balanced else Layer()
    subprocess.run([BASE / "mock"], check=True)
    subprocess.run(
        [
            sys.executable,
            "-m",
            "unittest",
            "test_m519",
            *(["test_m520"] if balanced else []),
        ],
        cwd=HERE,
        check=True,
    )
    old = residual.BASE / "analysis.json"
    data = residual.replay()
    check(
        digest(old) == HISTORY and encode(data) == old.read_text(),
        "M5.18 replay",
    )
    if balanced:
        rows = data["rows"]
        check(
            (
                len(rows),
                sum(r["onset"]["gpu"] is not None for r in rows),
                sum(r["late"] for r in rows),
            )
            == (48, 9, 7),
            "historical detectors",
        )
    return layer


INTERRUPTED = "4aa3e85c2ac28239b4a17061d6a9dbd68e2c9e73dac2ff4af2b79b5c0c8596c1"


def partial(layer, pins):
    """Replay only the checksum-pinned stopped prefix. Never form a cohort."""
    from vulkan_analysis import enrich

    manifest = BASE / "interrupted.json"
    check(digest(manifest) == INTERRUPTED, "interrupted manifest")
    files = {
        str(p.relative_to(BASE)): digest(p) for p in ROOT.rglob("*") if p.is_file()
    }
    files["identity.json"] = digest(CONFIG)
    check(files == json.loads(manifest.read_text()), "altered interrupted evidence")
    check(
        digest(drift.VIEWER) == pins["viewer"]
        and pins["binaries"] == drift.cd.BINARIES,
        "viewer identity",
    )
    drift.cd.build()
    details = []
    renders = 0
    previous = 0
    for i, condition in enumerate(power.SESSIONS[0][:3], 1):
        path = ROOT / "1" / f"{i:02}-{condition}.jsonl"
        pre, post = [
            json.loads(path.with_suffix("." + k + ".json").read_text())
            for k in ("pre", "post")
        ]
        check(
            pre["uuid"] == post["uuid"] == pins["uuid"] and pre["start"] > previous,
            "GPU or order",
        )
        previous = post["start"] + post["duration"]
        row = drift.validate(path, "F", pre, post)
        row["condition"] = condition
        layer.inspect(row, path)
        d = row["detail"]
        d.update(position=i, session=1)
        if condition == "B":
            renders += len(row["events"])
            enrich(row, path)
        details.append(d)
    check(renders == 919, "historical renders")
    return {
        "status": "interrupted",
        "details": details,
        "comparison": None,
        "attribution": None,
    }


def historical(layer, pins):
    path = BASE / "partial-analysis.json"
    data = partial(layer, pins)
    check(
        digest(path)
        == "7061cc23fe757c3cc36e945be8ec6a0ce0f1cc040430975dd793141645939165"
        and encode(data).encode() == path.read_bytes(),
        "M5.19 replay",
    )
    events = [e for d in data["details"] if d["group"] == "B" for e in d["events"]]
    check(
        len(data["details"]) == 3
        and len(events) == 340
        and sum(bool(e["tick"]) for e in events) == 244
        and sorted(e["returnMinusSwap"] for e in events if e["returnMinusSwap"] > 0)
        == [3, 37],
        "historical offsets",
    )


def capture(layer, pins):
    BALANCED.mkdir()
    try:
        drift.run(
            True,
            base=BALANCED,
            sessions=power.SESSIONS,
            pins=pins,
            inspect=layer.inspect,
            observer=layer,
        )
    except BaseException as exc:
        hashes = {
            str(p.relative_to(BALANCED)): digest(p)
            for p in BALANCED.rglob("*")
            if p.is_file()
        }
        (BALANCED / "interrupted.json").write_text(
            encode(
                {
                    "completed": layer.completed,
                    "position": min(32, layer.completed + 1),
                    "reason": repr(exc),
                    "hashes": hashes,
                }
            )
        )
        raise


def run(command, balanced=False):
    if balanced:
        check(command != "prepare", "reuse pinned binaries")
        if command == "capture":
            check(not BALANCED.exists(), "no retries")
            check(Path("/dev/nvidia0").exists(), "GPU unavailable")
    if command == "prepare":
        prepare()
        return
    if command != "replay":
        if command == "capture" and not balanced:
            check(not ROOT.exists(), "no retries")
        layer = preflight(balanced)
        if command == "preflight" and not balanced:
            return
    else:
        layer = BalancedLayer() if balanced else Layer()
    history = drift.BASE / "isolated/manifest.json"
    check(
        digest(history)
        == "c52e52909bc5b1d4add21cb925f9e58bcc6d1b957eadfef40c709a7d8535ac57",
        "M5.15 manifest",
    )
    pins = json.loads(history.read_text())
    module = f"{gpu.VERSION}/src/QMarkdown/libQMarkdown.so"
    check(
        digest(drift.BASE / module) == pins["binaries"]["m511/" + module],
        "module identity",
    )
    base = BASE
    if balanced:
        base = BALANCED
        historical(Layer(), pins)
        if command == "preflight":
            return
        if command == "capture":
            return capture(layer, pins)
        check(not (base / "interrupted.json").exists(), "interrupted capture")
    elif command == "replay" and (BASE / "interrupted.json").exists():
        (BASE / "partial-analysis.json").write_text(encode(partial(layer, pins)))
        print("Interrupted after 3/32 launches. Descriptive replay only.")
        return
    rows, idles = drift.run(
        command == "capture",
        base=base,
        sessions=power.SESSIONS,
        pins=pins,
        inspect=layer.inspect,
        observer=layer,
    )
    if command == "replay":
        from vulkan_analysis import analyze

        (base / "analysis.json").write_text(
            encode(analyze(rows, idles, base / "isolated"))
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command", choices=["prepare", "preflight", "capture", "replay"]
    )
    parser.add_argument("--run", choices=["m519", "m520"], default="m519")
    args = parser.parse_args()
    run(args.command, args.run == "m520")
