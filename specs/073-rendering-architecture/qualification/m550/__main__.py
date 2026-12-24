import json
import sys
import unittest

import m548
import m549
from m527 import check, digest, encode, read, safe
from m548.__main__ import retain
from m548.analysis import report as guest_report
from m549.capacity import HEADER
from m549.workload import reference

from . import HERE, OUT, prepare, verify
from .analysis import common
from .reader import sealed
from .session import rehearse, replay


def historical():
    previous = read(m548.DEST / "manifest.json")
    verify(
        "b5d7ec696ceccc6a3208fbf92b7c87ceb93982a98faaff2ac61a8c7a3839bda7",
        digest(previous),
    )
    guest = guest_report(previous, json.loads(read(m548.OUT / "guest.json")))
    verify(
        "db71984002db0021a1537fd69cc1a63b00e5c363a1a82e826a34f71d9ed621e7",
        digest(guest),
    )
    protocol = reference()
    raw = read(OUT.parent / "m52/publication-02/6.12.0-vulkan-A-trace-every/stdout")
    frames, classification, work, counts = common(json.loads(raw.splitlines()[2]))
    check(len(frames) + 1 == protocol["paired"], "historical primaries")
    result = {
        "correctedGuest": digest(guest),
        "protocol": protocol,
        "cadence": classification,
        "work": work,
        "publication": counts,
    }
    hashes = json.loads(read(m549.OUT / "evidence.json"))["hashes"]
    for case, (sha, viewer) in hashes.items():
        data = read(m549.OUT / (case + ".bin"))
        raw = read(m549.OUT / (case + ".json"))
        verify(viewer, digest(raw))
        result[case] = sealed(json.loads(raw), data, sha, HEADER.unpack_from(data)[2])
    return result


def main(args):
    check(
        args
        in (
            ["prepare"],
            ["selftest"],
            ["rehearse"],
            ["replay", "one"],
            ["replay", "two"],
        ),
        "offline commands only",
    )
    safe(OUT)
    OUT.mkdir(exist_ok=True, mode=0o700)
    data = prepare()
    path = OUT / "manifest.json"
    if args == ["prepare"]:
        return retain(path, data)
    verify(data, read(path))
    manifest = json.loads(data)
    if args == ["selftest"]:
        suite = unittest.defaultTestLoader.loadTestsFromName("test_m550")
        check(unittest.TextTestRunner().run(suite).wasSuccessful(), "focused suite")
        historical()
        return
    root = OUT / "session"
    if args == ["rehearse"]:
        retain(OUT / "inventory.json", encode(rehearse(root, manifest)))
        replay(root, manifest)
        return
    report = {
        "manifest": digest(data),
        "tools": {
            p.name: digest(read(p))
            for p in [
                *HERE.glob("*.py"),
                HERE / "run",
                HERE / "check.lua",
                HERE.parent / "test_m550.py",
            ]
        },
        "inventory": digest(read(OUT / "inventory.json")),
        "historical": historical(),
        "synthetic": replay(root, manifest),
        "pairs": 10,
        "warmup": "UI",
        "native": "blocked",
        "reference": "C",
        "qualification": "M5.1 failed",
    }
    retain(OUT / (args[1] + ".json"), encode(report))


if __name__ == "__main__":
    main(sys.argv[1:])
