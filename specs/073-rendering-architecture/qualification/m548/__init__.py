"""Offline M5.48 inputs and historical reconstruction."""

import json
import os
import tempfile
from pathlib import Path
from unittest.mock import patch

import m526
import m530
import m533
import m536
import m539
import m541.history
import m542
import m545
import m546.guest
import m546.history
import m547
from m527 import check, digest, encode, read, safe
from m536 import filehash
from m542.guest import profile
from m546 import NEW, OLD, OUT

from .pins import PINS

DEST = OUT.with_name("m548")


def history():
    pins = m533.history()  # Includes M5.31 native reconstruction and M5.30 pins.
    manifest, raw, original = m530.verified(m530.BASE)
    check(
        encode(
            {
                "manifest": digest(manifest),
                "original": original,
                "diagnostic": m530.diagnose(raw, raw["reads"]),
            }
        )
        == read(m530.BASE / "replay/one/report.json"),
        "timestamp policy",
    )
    with (
        tempfile.TemporaryDirectory(dir=DEST) as tmp,
        patch.object(m526, "BASE", Path(tmp)),
    ):
        m526.run("audit")
        folder = Path(tmp) / "audit"
        for name in ("final-one", "final-two"):
            prior = DEST.parent / "m526" / name
            check(
                sorted(p.name for p in folder.iterdir())
                == sorted(p.name for p in prior.iterdir()),
                "uncertainty inventory",
            )
            for p in folder.iterdir():
                check(read(p) == read(prior / p.name), "uncertainty replay")
    return pins


def inventory(manifest):
    for name, sha in manifest["inputs"].items():
        check(filehash(Path(name)) == sha, name)


def guest():
    manifest = json.loads(read(OUT / "guest.json"))
    check(
        filehash(OUT / "guest.json") == m547.PIN
        and filehash(OUT / "guest.cpio") == manifest["image"] == m547.IMAGE
        and manifest["predecessor"] == m545.PIN,
        "M5.46 pins",
    )
    inventory(manifest)
    prior = read(m539.OUT / "manifest.json")
    check(digest(prior) == m541.history.MANIFEST, "host inventory")
    inventory(json.loads(prior))
    m541.history.audit()
    m546.history.audit()
    root = m542.PREFIX.parent
    deps = {
        str(p.relative_to(root)): os.readlink(p) if p.is_symlink() else filehash(p)
        for p in root.rglob("*")
        if not p.is_dir()
    }
    check(deps == json.loads(read(OUT / "deps.json")), "private dependencies")
    sources = json.loads(read(OUT / "manifest.json"))["sources"]
    with m546.workspace(), m542.private():
        for tree in OLD, NEW:
            check(digest(encode(m536.tree(tree))) == sources[tree.name], "sources")
            m542.validate(tree)
            check(profile(tree) == manifest["profiles"][tree.name], "linked profile")
    return manifest


def authenticate(folder, pins):
    safe(folder)
    wire, side, first, second = (
        read(folder / name)
        for name in ("serial", "capture.json", "one.json", "two.json")
    )
    check(
        [digest(x) for x in (wire, side, first)] == pins and first == second,
        "capture pins",
    )
    return wire, json.loads(side)["nonce"], json.loads(first)


def prepare():
    here = Path(__file__).parent
    tools = {
        p.name: filehash(p)
        for p in [*here.glob("*.py"), here / "run", here.parent / "test_m548.py"]
    }
    previous = history()
    manifest = guest()
    for case, pins in PINS.items():
        authenticate(OUT / case, pins)
        m547.review(case, manifest)
    return encode(
        {
            "tools": tools,
            "m532": previous,
            "guest": m547.PIN,
            "image": m547.IMAGE,
            "captures": PINS,
        }
    ), manifest
