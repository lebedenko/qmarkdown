"""Collect once, then verify without executing any measurement program."""

import json
import subprocess
import tempfile
from pathlib import Path

import m542
from m527 import check, digest, encode, read
from m536 import filehash
from m548.__main__ import retain

from . import OUT
from .capacity import LIMITS, budget, decode, envelope, pack, probes
from .instrument import HERE
from .workload import associate, lanes, reference, synthetic


def fixture(mode, path, data=b""):
    root = OUT / "I"
    return subprocess.check_output(
        [root / "fixture", mode, path], input=data, env=m542.environment(root)
    )


def stress():
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        path = Path(tmp) / "lane"
        for mode in (
            "thread",
            "pid",
            "contention",
            "hole",
            "incomplete",
            "dispatch",
            "worker",
            "concurrent",
        ):
            fixture(mode, path)
            check(not path.exists(), mode)
        sizes = list(map(int, fixture("listeners", path).split()))
        fixture("boundary", path)
        check(path.stat().st_size == 72 + sum(LIMITS) * 64, "exact boundary")
        full = b"".join(pack((op,)) * n for lane in budget() for op, n in lane.items())
        dest = Path(tmp) / "max"
        fixture("feed", dest, full)
        raw = read(dest)
        check(len(raw) == 72 + len(full), "maximum size")
        for w, rows in enumerate(decode(raw, digest(raw))):
            check(len(rows) == sum(budget()[w].values()), "maximum occupancy")
        return sizes


def inputs():
    files = [
        *HERE.glob("*.py"),
        HERE / "run",
        HERE / "fixture.cpp",
        HERE.parent / "test_m549.py",
    ]
    return {
        "builds": filehash(OUT / "builds.json"),
        "contracts": filehash(OUT / "contracts.json"),
        "tools": {p.name: filehash(p) for p in files},
    }


def collect():
    path = OUT / "evidence.json"
    metadata, listeners, ticket = stress()
    if path.exists():
        manifest = json.loads(read(path))
        check(
            [manifest[k] for k in ("metadata", "listeners", "ticket")]
            == [metadata, listeners, ticket],
            "allocation drift",
        )
        return
    hashes = {}
    for mode in ("sync", "queue"):
        viewer, rows = synthetic(mode == "queue")
        dest = OUT / (mode + ".bin")
        envelope(rows)
        fixture("feed", dest, b"".join(map(pack, rows)))
        client = OUT / (mode + ".json")
        retain(client, encode(viewer))
        hashes[mode] = [filehash(dest), filehash(client)]
    retain(
        path,
        encode(
            {
                "inputs": inputs(),
                "version": 1,
                "hashes": hashes,
                "metadata": metadata,
                "listeners": listeners,
                "ticket": ticket,
            }
        ),
    )


def report():
    probes(OUT / "I")
    data = read(OUT / "evidence.json")
    manifest = json.loads(data)
    check(
        manifest["version"] == 1 and manifest["inputs"] == inputs(),
        "conflicting manifests",
    )
    result = {}
    for mode in ("sync", "queue"):
        queued = mode == "queue"
        sha, client = manifest["hashes"][mode]
        rows = decode(read(OUT / (mode + ".bin")), sha)
        raw = read(OUT / (mode + ".json"))
        check(digest(raw) == client, "viewer digest")
        viewer = json.loads(raw)
        join = associate(viewer, rows, queued)
        expected, source = synthetic(queued)
        check(viewer == expected and rows == lanes(source), "fixture completeness")
        result[mode] = dict(**join, occupancy=envelope(source))

    return encode(
        {
            "evidence": digest(data),
            "cases": result,
            "reference": reference(),
            "limits": LIMITS,
            "budget": budget(),
            "nativeTraffic": "unverified",
            "nativeAcquisition": "requires separate approval",
            "qualification": "M5.1 failed",
        }
    )
