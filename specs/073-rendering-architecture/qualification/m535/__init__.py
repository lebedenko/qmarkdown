"""Private offline M5.35 replay and historical integrity checks."""

import json

import m533
import m534
from m527 import HERE, ROOT, check, digest, encode, read, safe

from .explore import compare, definitions

BASE = ROOT / "build/m535"
MANIFEST = "02fcc6c523022e11ffeb7084880c4d2aef32be15204a03d9a5f63c860e52c447"
REPORT = "a61129b55dc1f8d216ec4671e8d576f3c5411fdaecb0cb098dcf4486fec938e7"


def history():
    root = m534.BASE
    pins = {
        "manifest.json": MANIFEST,
        **{f"replay/{name}/report.json": REPORT for name in ("one", "two")},
    }
    for name, expected in pins.items():
        path = root / name
        safe(path.parent)
        check(digest(read(path)) == expected, "M5.34 pin")
    identity, inherited = m534.verified(root)
    check(identity == MANIFEST, "M5.34 manifest")
    reconstructed = m534.report(identity, inherited)
    check(digest(reconstructed) == REPORT, "M5.34 reconstruction")
    return pins, json.loads(reconstructed)


def audit():
    folder = HERE / "m535"
    safe(folder)
    files = [*folder.glob("*.py"), HERE / "test_m535.py"]
    pins, prior = history()
    manifest = encode(
        {
            "tools": {str(p.relative_to(HERE)): digest(read(p)) for p in files},
            "sources": m533.SOURCES,
            "contract": digest(read(HERE.parent / "m5.35.md")),
            "history": pins,
            "definitions": digest(encode(definitions())),
        }
    )
    return manifest, prior


def prepare(root):
    safe(root)
    manifest, _ = audit()
    m533.write(root / "manifest.json", manifest)


def verified(root):
    safe(root)
    saved = read(root / "manifest.json")
    manifest, prior = audit()
    check(saved == manifest, "prepared identity")
    return digest(saved), prior


def report(identity, prior):
    result = compare(prior)
    return encode({"manifest": identity, "history": REPORT, **result})


def replay(root, name):
    check(name in ("one", "two"), "replay name")
    dest = root / "replay" / name
    safe(dest)
    result = report(*verified(root))
    m533.write(dest / "report.json", result)
    return digest(result)
