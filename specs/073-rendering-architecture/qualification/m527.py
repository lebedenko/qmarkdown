"""Private M5.27 supervisor. Only preflight may contact the desktop."""

import hashlib
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

import m527_analysis as a
from acceptance import ROOT, check

HERE = Path(__file__).resolve().parent
BASE = ROOT / "build/m527"
LIMIT = 30


def encode(value):
    return (
        json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"
    ).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    check(path.is_file() and not path.is_symlink(), "unsafe file")
    return path.read_bytes()


def safe(root):
    check(root.resolve() == root, "unsafe directory")


def identity(root):
    sources = [
        HERE / n for n in ("m527.py", "m527_analysis.py", "m527.cpp", "test_m527.py")
    ]
    sources.append(HERE.parent / "m5.26.md")
    return {p.name: digest(read(p)) for p in [*sources, root / "probe", root / "mock"]}


def prepare(root):
    safe(root)
    root.mkdir(parents=True, exist_ok=True)
    check(not (root / "capture").exists(), "reserved capture")
    libs = subprocess.check_output(
        ["pkg-config", "--cflags", "--libs", "libdrm", "vulkan"], text=True
    ).split()
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        stage = Path(tmp)
        for name, args in (
            ("probe", libs),
            ("mock", ["-DM527_MOCK", *[arg for arg in libs if arg.startswith("-I")]]),
        ):
            subprocess.run(
                [
                    "c++",
                    "-std=c++20",
                    "-Wall",
                    "-Wextra",
                    "-Werror",
                    str(HERE / "m527.cpp"),
                    *args,
                    "-o",
                    stage / name,
                ],
                check=True,
            )
        (stage / "manifest.json").write_bytes(encode(identity(stage)))
        for name in ("probe", "mock", "manifest.json"):
            (stage / name).replace(root / name)


def verified(root):
    safe(root)
    tools = identity(root)
    check(read(root / "manifest.json") == encode(tools), "tool identity")
    return tools


def acquire(root, raw, fixture):
    synthetic = fixture is not None
    fds = ()
    if synthetic:
        raw["monitors"] = fixture["monitors"]
    else:
        check(os.getuid() == os.geteuid() != 0, "desktop user required")
        raw["monitors"] = json.loads(
            subprocess.check_output(["hyprctl", "monitors", "-j"], timeout=2)
        )
        fds = tuple(map(int, os.environ.get("M527_DRM_FDS", "").split()))
        check(all(fd > 2 for fd in fds), "invalid descriptor")
    a.display(raw["monitors"])
    with subprocess.Popen(
        [root / ("mock" if synthetic else "probe")],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        pass_fds=fds,
    ) as proc:

        def send(value):
            proc.stdin.write(encode(value))
            proc.stdin.flush()

        def receive():
            line = proc.stdout.readline()
            check(line, "unexpected helper exit")
            result = json.loads(line)
            if isinstance(result, dict) and "error" in result:
                raise ValueError(result["error"])
            return result

        try:
            send(
                fixture.get("inventory", {"cards": fixture["cards"]})
                if synthetic
                else fds
            )
            inventory = receive()
            while "node" in inventory or "card" in inventory:
                if "node" in inventory:
                    raw["nodes"].append(inventory["node"])
                else:
                    raw["cards"].append(inventory["card"])
                inventory = receive()
            if synthetic:
                raw["cards"] = inventory["cards"]
            else:
                check(inventory == {"complete": True}, "incomplete inventory")
            cards = raw["cards"]
            target = a.controller(cards)
            send({**target, "gpus": fixture["gpus"]} if synthetic else target)
            gpus = raw["gpus"] = receive()
            a.association(gpus, cards, target)
            prev = None
            for i in range(a.COUNT):
                send(i)
                if synthetic:
                    send({**fixture["expected"], **fixture["reads"][i]})
                row = receive()
                raw["reads"].append(row)
                problem = a.inspect_read(row, prev, target["period"])
                check(not problem, problem)
                prev = row
            check(proc.wait() == 0, "helper failed")
        finally:
            if proc.poll() is None:
                proc.kill()


def stop(signum, frame):
    raise InterruptedError("timeout" if signum == signal.SIGALRM else "cancelled")


def capture(root, fixture=None):
    tools = verified(root)
    folder = root / "capture"
    folder.mkdir()
    raw = {"nodes": [], "cards": [], "reads": [], "failure": None}
    start = time.monotonic_ns()
    handlers = {
        s: signal.signal(s, stop)
        for s in (signal.SIGALRM, signal.SIGINT, signal.SIGTERM)
    }
    try:
        signal.setitimer(signal.ITIMER_REAL, LIMIT)
        acquire(root, raw, fixture)
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        IndexError,
        subprocess.SubprocessError,
    ) as exc:
        raw["failure"] = str(exc) or type(exc).__name__
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        for s, h in handlers.items():
            signal.signal(s, h)
        raw["elapsed"] = time.monotonic_ns() - start
        if raw["elapsed"] >= LIMIT * 10**9:
            raw["failure"] = "timeout"
        blob = encode(raw)
        manifest = {
            "kind": "native" if fixture is None else "synthetic",
            "schema": 1,
            "tools": tools,
            "sha256": digest(blob),
        }
        (folder / "observations.json").write_bytes(blob)
        (folder / "manifest.json").write_bytes(encode(manifest))
    return raw


def replay(root, name):
    check(re.fullmatch("[a-z][a-z0-9_-]{0,31}", name), "unsafe replay name")
    tools = verified(root)
    folder = root / "capture"
    safe(folder)
    blob = read(folder / "observations.json")
    metadata = read(folder / "manifest.json")
    manifest = json.loads(metadata)
    kind = manifest["kind"]
    check(
        kind in ("synthetic", "native")
        and metadata
        == encode({"kind": kind, "schema": 1, "tools": tools, "sha256": digest(blob)}),
        "capture identity",
    )
    raw = json.loads(blob)
    check(
        blob == encode(raw)
        and {"nodes", "reads", "failure", "elapsed", "cards"}
        <= raw.keys()
        <= {"monitors", "cards", "gpus", "nodes", "reads", "failure", "elapsed"},
        "observation schema",
    )
    check(
        0 <= raw["elapsed"] < LIMIT * 10**9 or raw["failure"] == "timeout",
        "elapsed time",
    )
    if kind == "native":
        nodes = raw["nodes"]
        check(
            len({tuple(n["primary"]) for n in nodes}) == len(nodes),
            "duplicate inventory",
        )
        check(
            len(nodes) == len(raw["cards"]) or raw["failure"] and not raw["reads"],
            "node count",
        )
        for node, card in zip(nodes, raw["cards"], strict=False):
            check(node.items() <= card.items(), "node identity")
    result = encode({"capture": manifest, "analysis": a.analyze(raw)})
    dest = root / "replay" / name
    safe(dest)
    dest.mkdir(parents=True)
    (dest / "report.json").write_bytes(result)
    return result


def main(args):
    if args == ["prepare"]:
        prepare(BASE)
    elif args == ["selftest"]:
        verified(BASE)
        unittest.main(module="test_m527", argv=[sys.argv[0]])
    elif args == ["preflight"]:
        raw = capture(BASE)
        if raw["failure"]:
            raise SystemExit(raw["failure"])
    elif len(args) == 2 and args[0] == "replay":
        replay(BASE, args[1])
    else:
        raise SystemExit("prepare | selftest | preflight | replay NAME")


if __name__ == "__main__":
    main(sys.argv[1:])
