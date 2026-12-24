"""Replay M5.43 with its original decoder and pinned capture bytes."""

import json
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import m537.evidence
import m542
from m527 import check, digest, encode, read
from m536 import filehash
from m542.decode import lane
from m542.evidence import bundle, report

from . import OUT

MANIFEST = "d0d7993027360c4df8749bbda373612a4983ac065ff1389b1e14daeefc091711"
PINS = {
    "reference": [
        "b542c07214a9bae806cf0856cbd16588c3c385aadf138f9910649357c5e98b86",
        "b676475e5e463c1bfe0c443fa466914d805250a9e38672b7e7242ad4ca53dcb0",
        "414923c7743c97ac8ac5875ad440bd90209a95316ede1add58a1c206b0099605",
    ],
    "fallback": [
        "b0d9004662c92d11593e54b9443a39301e2ea805068ee6d624acdd254f2e2006",
        "aaf518c1ebeaaa1e7c0016ad28828f1cd342ea6544f12f8d00668f5acf1cd797",
        "558b8c9e79d4a82c9ce9625f205bb8c6e9b68808c1fd9138f4d1a4ceaa93c322",
    ],
    "sync": [
        "b93d5e253cd14e8d2587660c5a2baeaa372ea7d6ae1f5663f4b532283aa9cb8a",
        "b29746526cfa2c7afdeed0ce959a4279ae32d9442b9df6eae896ed1d925909e4",
        "db5cb943240c9f2bf193ca5cd925bc5eadbf698702a8858deb52abcbdf3f2815",
    ],
}


def audit():
    root = m542.OUT
    raw = read(root / "guest.json")
    check(digest(raw) == MANIFEST, "M5.42 manifest")
    manifest = json.loads(raw)
    check(filehash(root / "guest.cpio") == manifest["image"], "M5.42 image")
    for path, sha in manifest["inputs"].items():
        check(filehash(Path(path)) == sha, path)
    # The frozen coverage reader normally stages gcov under build/m542.
    scratch = SimpleNamespace(
        TemporaryDirectory=lambda **kw: tempfile.TemporaryDirectory(dir=OUT)
    )
    for case, pins in PINS.items():
        wire, side, one, two = (
            read(root / case / name)
            for name in ("serial", "capture.json", "one.json", "two.json")
        )
        check(
            [digest(x) for x in (wire, side, one)] == pins and one == two, "M5.43 pins"
        )
        nonce = json.loads(side)["nonce"]
        check(
            side
            == encode(
                {
                    "nonce": nonce,
                    "case": case,
                    "manifest": MANIFEST,
                    "serial": digest(wire),
                }
            ),
            "sidecar",
        )
        with patch.object(m537.evidence, "tempfile", scratch):
            check(report(case, nonce, wire, manifest) == one, "M5.43 replay")
        if case == "sync":
            trailer = b"manifest " + wire.split(b"\nmanifest ")[1].removesuffix(
                b"\nend ok\n"
            )
            data, pids = bundle(trailer.splitlines(), case, manifest)
            rows = lane(data[2560][: 2560 * 64], 2560, pids[2560], case, nonce)
            _, pid, wire_id, s, c = rows[146]
            check(
                pid == pids[32]
                and rows[213] == ("DEST", s)
                and not any(
                    r[0] in ("ATCH", "FBRQ", "FREE") or (r[0] == "CMIT" and r[2])
                    for r in rows[146:213]
                )
                and rows[307] == ("SURF", pids[160], wire_id, s, c)
                and [r[2] for r in rows[375:377]] == [13, 14]
                and json.loads(one)["reason"] == "surface close",
                "slot 214",
            )
