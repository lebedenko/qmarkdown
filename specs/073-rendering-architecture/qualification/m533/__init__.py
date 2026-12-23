"""M5.33 private offline qualification."""

import m532
from m527 import HERE, ROOT, check, digest, encode, read, safe

from . import association, explore

BASE = ROOT / "build/m533"
MANIFEST = "d191190df19d6c014e8226ff83b03532f5752f07005117068908cdafdcec89ae"
REPORT = "859ec20719f0e85d729380ab4cf8f737e7b9e7ddda6c4cd09f5337d6bd1fb039"
SOURCES = {
    "Hyprland 0.57.2": "11cbc6c577b84ffb1edf4df3fc5b6128c3ae6947",
    "Aquamarine 0.16.0": "b77d67648336223a6c8fb88844ae316e7b72b574",
}
REACHABILITY = {
    "demonstrated reachable": [
        "empty tag after submit",
        "failed submission surviving into recovery",
        "agreeing observers on wrong flip",
        "serial synchronous zero reuse",
    ],
    "conditionally reachable": [
        "late synchronous draw before preceding flip",
        "cancellation with surviving surface",
        "repeat or cursor without primary flip",
        "synchronous invalidation without negative event",
    ],
    "excluded by implementation constraints": [
        "populated tag overwrite from empty initial queue",
        "second ordinary render during pending async",
        "stale token dispatch",
    ],
    "unresolved": ["historical application ownership", "historical misdelivery"],
}


def history():
    root = m532.BASE
    files = {
        "manifest.json": MANIFEST,
        **{f"replay/{n}/report.json": REPORT for n in ("one", "two")},
    }
    for name, sha in files.items():
        m532.pinned(root / name, sha)
    check(digest(encode(m532.verified(root))) == REPORT, "M5.32 reconstruction")
    return files


def manifest():
    folder = HERE / "m533"
    safe(folder)
    files = [*folder.glob("*.py"), HERE / "test_m533.py"]
    return encode(
        {
            "sources": SOURCES,
            "tools": {str(p.relative_to(HERE)): digest(read(p)) for p in files},
            "scenarios": digest(encode(explore.definitions())),
            "history": history(),
        }
    )


def write(path, data):
    safe(path.parent)
    check(not path.is_symlink(), "unsafe file")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(data)


def prepare(root):
    safe(root)
    write(root / "manifest.json", manifest())


def verified(root):
    safe(root)
    data = read(root / "manifest.json")
    check(data == manifest(), "prepared identity")
    return digest(data)


def report(identity):
    return encode(
        {
            "manifest": identity,
            "reachability": REACHABILITY,
            "association": association.audit(),
            **explore.explore(),
        }
    )


def replay(root, name):
    check(name in ("one", "two"), "replay name")
    dest = root / "replay" / name
    safe(dest)
    result = report(verified(root))
    write(dest / "report.json", result)
    return digest(result)
