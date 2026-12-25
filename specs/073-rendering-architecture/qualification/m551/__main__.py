import json
import sys
import unittest

import m550
from m527 import check, digest, encode, read, safe
from m548.__main__ import retain
from m550.__main__ import historical
from m550.session import ORDER, rehearse, replay
from m550.synthetic import binary

from . import HERE, OUT, candidates
from .fixtures import extended
from .isolation import fixture
from .monitor import dependencies, probe
from .phases import bounds, synthetic
from .reader import guests, native


def accounting(root):
    reports = []
    for index in range(len(ORDER)):
        path = root / str(index)
        view = json.loads(read(path / "viewer.json"))
        record = json.loads(read(path / "record.json"))
        reports.append(bounds(view, record["pid"], synthetic(view, record)))
    return reports


def expanded():
    view, rows, worker = extended(1200)
    data = binary(100, rows, worker)
    return native(view, data, digest(data), 100, 101)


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
        "offline only",
    )
    safe(OUT)
    manifest = json.loads(m550.prepare())
    manifest["containment"] = fixture()
    manifest["candidates"] = candidates(manifest)
    data = encode(manifest)
    path = OUT / "manifest.json"
    if args == ["prepare"]:
        return retain(path, data)
    m550.verify(data, read(path))
    pins = dependencies()
    monitoring = {"pins": pins, "probe": probe({p[0]: p for p in pins})}
    root = OUT / "session"
    if args == ["selftest"]:
        suite = unittest.defaultTestLoader.loadTestsFromNames(
            ["test_m550", "test_m551"]
        )
        check(unittest.TextTestRunner().run(suite).wasSuccessful(), "focused suite")
        return
    if args == ["rehearse"]:
        retain(OUT / "monitor.json", encode(monitoring))
        retain(OUT / "inventory.json", encode(rehearse(root, manifest)))
        accounting(root)
        return
    m550.verify(encode(monitoring), read(OUT / "monitor.json"))
    result = {
        "native": "blocked",
        "monitor": monitoring,
        "physical": guests(),
        "bounds": accounting(root),
        "expanded": expanded(),
        "manifest": digest(data),
        "historical": historical(),
        "synthetic": replay(root, manifest),
        "inventory": digest(read(OUT / "inventory.json")),
        "tools": {
            p.name: digest(read(p))
            for p in [*HERE.glob("*.py"), HERE / "run", HERE.parent / "test_m551.py"]
        },
    }
    retain(OUT / (args[1] + ".json"), encode(result))


if __name__ == "__main__":
    main(sys.argv[1:])
