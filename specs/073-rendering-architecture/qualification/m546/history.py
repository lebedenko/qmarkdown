"""Replay each negative case with its own pinned reader and inputs."""

import json
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import m537.evidence
import m544
import m545
from m527 import check, digest, encode, read
from m536 import filehash
from m542.decode import client
from m544 import evidence, history
from m544.decode import acknowledged, lane, lifecycle

from . import OUT

PINS = {
    "reference": (
        "bc523f28d2d41d7a8733a1000e1241b00166bd1aedbbd761bc4e50487aba8f19",
        "e1f6dd90226aa335f56b168130bebe669cc92ec84293f67f8d4ce18b6baa028b",
        "518b1874fc3eed324a82d3cedcbd443e9587bdcd1fe87085cf7353e0b2334282",
    ),
    "fallback": (
        "b5e192e6d58b18ac57246b14c407f5a484871a05c2a5b42f818ed025d6f199fa",
        "30df04eabadf88948cece1f938ac19e9b20cb408aa765a48f5130597fd994afb",
        "7e9d6143ff84777206b575233b0d552b95e83063ba955bafb0d3cde471ce5936",
    ),
}


def rejection(wire, nonce, manifest):
    trailer = b"manifest " + wire.split(b"\nmanifest ")[1].removesuffix(b"\nend ok\n")
    data, pids = evidence.bundle(trailer.splitlines(), "fallback", manifest)
    pid = pids[32]
    rows = lane(data[2560][: 2560 * 64], 2560, pids[2560], "fallback", nonce)
    events = acknowledged(lane(data[32], 32, pid, "fallback", nonce))
    (surface,) = client(events, pid, True, [])
    for count, reason in [(38, "incomplete teardown"), (39, "live terminal")]:
        try:
            lifecycle(rows[:count], pid, surface)
        except ValueError as exc:
            check(str(exc) == reason, "first rejection")
        else:
            raise ValueError("accepted prefix")
    _, c, g, owner = rows[2]
    first, second = rows[21][1], rows[23][1]
    check(
        owner == pid
        and rows[38][:2] == ("SYNC", first)
        and rows[40][:2] == ("SEND", first)
        and rows[43][:2] == ("SEND", second)
        and rows[44:46] == [("REAP", first, g), ("REAP", second, g)]
        and rows[48] == ("DOWN", c, g),
        "M5.45 dispatch",
    )


def audit():
    with patch.object(history, "OUT", OUT):
        history.audit()
    root = m544.OUT
    raw = read(root / "guest.json")
    manifest = json.loads(raw)
    check(
        digest(raw) == m545.PIN
        and filehash(root / "guest.cpio") == manifest["image"] == m545.IMAGE,
        "M5.44 pins",
    )
    for path, sha in manifest["inputs"].items():
        check(filehash(Path(path)) == sha, path)
    for case, pins in PINS.items():
        wire, side, one, two = (
            read(root / case / name)
            for name in ("serial", "capture.json", "one.json", "two.json")
        )
        check(
            tuple(map(digest, (wire, side, one))) == pins and one == two, "M5.45 pins"
        )
        nonce = json.loads(side)["nonce"]
        check(
            side
            == encode(
                {
                    "nonce": nonce,
                    "case": case,
                    "manifest": m545.PIN,
                    "serial": digest(wire),
                }
            ),
            "sidecar",
        )
        scratch = SimpleNamespace(
            TemporaryDirectory=lambda **kw: tempfile.TemporaryDirectory(dir=OUT)
        )
        with patch.object(m537.evidence, "tempfile", scratch):
            check(evidence.report(case, nonce, wire, manifest) == one, "M5.45 replay")
        if case == "fallback":
            check(json.loads(one)["reason"] == "live terminal", "fallback verdict")
            rejection(wire, nonce, manifest)
        else:
            check(json.loads(one)["status"] == "passed", "reference verdict")
