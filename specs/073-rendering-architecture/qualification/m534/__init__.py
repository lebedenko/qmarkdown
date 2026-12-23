"""Private offline M5.34 replay and historical integrity checks."""

import json

import m533
from m527 import HERE, ROOT, check, digest, encode, read, safe

from .explore import compare, definitions

BASE = ROOT / "build/m534"
MANIFEST = "8a1eb772897850768f85929fd447433a043554334befd61f6f05108edb925f3e"
REPORT = "ae843ec9114bdbc087f542ca32dc79c3a87b9ddeaf472857199e23cfebfc9918"


def history():
    root = m533.BASE
    pins = {
        "manifest.json": MANIFEST,
        **{f"replay/{name}/report.json": REPORT for name in ("one", "two")},
    }
    for name, expected in pins.items():
        path = root / name
        safe(path.parent)
        check(digest(read(path)) == expected, "M5.33 pin")
    identity = m533.verified(root)
    check(identity == MANIFEST, "M5.33 manifest")
    reconstructed = m533.report(identity)
    check(digest(reconstructed) == REPORT, "M5.33 reconstruction")
    return pins, json.loads(reconstructed)


def audit():
    folder = HERE / "m534"
    safe(folder)
    files = [*folder.glob("*.py"), HERE / "test_m534.py"]
    pins, prior = history()
    manifest = encode(
        {
            "tools": {str(p.relative_to(HERE)): digest(read(p)) for p in files},
            "sources": m533.SOURCES,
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
