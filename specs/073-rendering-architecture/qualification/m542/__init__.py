"""Offline M5.42 inputs and private build environment."""

import json
import os
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch as override

import m536
import m537
import m539
from m527 import check, digest, encode, read, safe
from m536 import filehash, save
from m537 import image
from m541.corpus import corpus, replay
from m541.history import audit

HERE = Path(__file__).resolve().parent
OUT = m536.BASE.with_name("m542")
PREFIX = OUT / "deps/usr"
PACKAGE = Path("/var/cache/pacman/pkg/glib2-2.90.2-1-x86_64.pkg.tar.zst")
SHA = "b395f016a950c9f35a3bc149a2b0828d7c7584ca0d07478fe6fa29eb33a9eba5"
LIBS = [f"lib{x}-2.0.so.0" for x in ("gio", "glib", "gmodule", "gobject")]
OLD, NEW = OUT / "baseline", OUT / "modified"


def dependencies():
    safe(OUT)
    OUT.mkdir(exist_ok=True)
    check(filehash(PACKAGE) == SHA, "GLib package")
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        subprocess.run(
            ["bsdtar", "-xf", PACKAGE, "-C", tmp, "usr/lib", "usr/include"], check=True
        )
        for pc in Path(tmp).glob("usr/lib/pkgconfig/*.pc"):
            pc.write_text(pc.read_text().replace("=/usr", f"={PREFIX}"))

        def inventory(root):
            return {
                str(p.relative_to(root)): os.readlink(p)
                if p.is_symlink()
                else filehash(p)
                for p in root.rglob("*")
                if not p.is_dir()
            }

        expected = inventory(Path(tmp))
        if not PREFIX.parent.exists():
            Path(tmp).rename(PREFIX.parent)
        check(expected == inventory(PREFIX.parent), "dependency inventory")
        save(OUT / "deps.json", encode(expected))
    libs = json.loads(read(m536.OLD / "build.json"))["libraries"]
    for name in LIBS:
        check(filehash(PREFIX / "lib" / name) == libs[name], name)
    os.environ.update(
        LD_LIBRARY_PATH=str(PREFIX / "lib"),
        LIBRARY_PATH=str(PREFIX / "lib"),
        CMAKE_PREFIX_PATH=str(PREFIX),
    )
    for name in ("DISPLAY", "WAYLAND_DISPLAY", "HYPRLAND_INSTANCE_SIGNATURE"):
        os.environ.pop(name, None)


def environment(root):
    lib = root / "prefix/lib"
    return {
        **os.environ,
        "LD_LIBRARY_PATH": f"{lib}:{PREFIX}/lib",
        "PKG_CONFIG_PATH": f"{lib}/pkgconfig:{PREFIX}/lib/pkgconfig",
        "GCOV_PREFIX": str(OUT / "coverage"),
        "GCOV_PREFIX_STRIP": "0",
    }


def history():
    dependencies()
    historical = audit()
    check(
        all(v == LIBS for v in historical["host_library_drift"].values()),
        "unexpected drift",
    )
    manifest = json.loads(read(m539.OUT / "manifest.json"))
    with override.object(m536, "env", environment):
        check(m537.accepted() == manifest["accepted"], "historical acceptance")
    for path, sha in manifest["inputs"].items():
        check(filehash(Path(path)) == sha, path)
    cases = corpus(m536.replay.history())
    data = replay(cases)
    check(
        digest(data)
        == "2fb2364d2b3e10840e7801e10da9b9bf5249779b3d13c1ebbea0577a1297cfa1",
        "corpus",
    )
    for name, value in [
        ("history", encode(historical)),
        ("corpus", encode(cases)),
        ("one", data),
        ("two", replay(cases)),
    ]:
        check(read(OUT.with_name("m541") / (name + ".json")) == value, name)
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        files, _ = image.inputs(Path(tmp))
        files["init"] = m539.HERE / "init"
        for name in LIBS:
            files["usr/lib/" + name] = PREFIX / "lib" / name
        live = {
            "/" + k: digest(v) if isinstance(v, bytes) else filehash(v)
            for k, v in files.items()
        }
        frozen = manifest["files"]
        check(
            live == frozen,
            sorted(
                k for k in live.keys() | frozen.keys() if live.get(k) != frozen.get(k)
            ),
        )


def prepare():
    history()
    for root in OLD, NEW:
        if not root.exists():
            m536.extract(root)
            if root == NEW:
                m536.apply(root)
        if root == OLD:
            check(m536.tree(root) == m536.tree(m536.OLD), "pristine")
    reconstruct()


@contextmanager
def private():
    from m536 import checks

    original = m536.run

    def run(*args, **kwargs):
        if (
            args[:2] == ("cmake", "-G")
            and args[3:4] == ("-S",)
            and args[4].name == "hl"
        ):
            args = (
                *args,
                *[
                    f"-Dpkgcfg_lib_{group}_{lib}:FILEPATH={PREFIX}/lib/lib{lib}.so"
                    for group in ("deps", "hyprgraphics_dep")
                    for lib in ("glib-2.0", "gobject-2.0", "gio-2.0")
                ],
            )
        original(*args, **kwargs)

    settings = {"OLD": OLD, "NEW": NEW, "BASE": OUT, "env": environment, "run": run}
    with override.multiple(m536, **settings), override.multiple(checks, **settings):
        yield


def validate(root):
    m536.built(root)
    libs = json.loads(read(root / "build.json"))["libraries"]
    pinned = json.loads(read(OUT.with_name("m536") / root.name / "build.json"))[
        "libraries"
    ]
    for table in libs, pinned:
        table.pop(m537.AQ)
    check(libs == pinned, "dependency closure")
    ninja = (root / "hl-out/build.ninja").read_text()
    for name in (
        "include/glib-2.0",
        "lib/glib-2.0/include",
        *[f"lib/{x[:-2]}" for x in LIBS if "module" not in x],
    ):
        check(f"{PREFIX}/{name}" in ninja and f" /usr/{name}" not in ninja, name)
    loaded = subprocess.check_output(
        ["ldd", root / "hl-out/Hyprland"], env=environment(root), text=True
    )
    for lib in LIBS:
        check(f"{lib} => {PREFIX}/lib/{lib} " in loaded, lib)


def build(root):
    os.environ["LDFLAGS"] = f"-L{PREFIX}/lib -Wl,-rpath-link,{PREFIX}/lib"
    with private():
        if not (root / "build.json").exists():
            m536.build(root)
            m536.probes(root)
            save(root / "build.json", m536.artifacts(root))
        validate(root)


def reconstruct():
    from .patch import patch

    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        ref = Path(tmp) / "ref"
        m536.extract(ref)
        m536.apply(ref)
        patch(ref)
        if m536.tree(NEW) == m536.tree(m536.NEW):
            patch(NEW)
        check(
            m536.tree(ref) == m536.tree(NEW)
            and read(ref / "trace.h") == read(NEW / "trace.h"),
            "patch inventory",
        )
        save(
            OUT / "manifest.json",
            encode(
                {
                    "sources": {
                        r.name: digest(encode(m536.tree(r))) for r in (OLD, NEW)
                    },
                    "parent": filehash(m536.BASE / "manifest.json"),
                    "trace": filehash(NEW / "trace.h"),
                    "deps": filehash(OUT / "deps.json"),
                }
            ),
        )
