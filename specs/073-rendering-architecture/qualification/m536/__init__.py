"""Reconstruct and verify the two private M5.36 build trees."""

import hashlib
import io
import os
import subprocess
import tarfile
import tempfile
from pathlib import Path

from m527 import check, digest, encode, read, safe

from . import replay

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[3] / "build/m536"
LOCAL = Path(os.getenv("M536_LOCAL", HERE.parents[4] / "holonight/build"))
ARCH = Path(os.getenv("M536_ARCH", BASE))
HL = "11cbc6c577b84ffb1edf4df3fc5b6128c3ae6947"
AQ = "b77d67648336223a6c8fb88844ae316e7b72b574"
archives = {
    "aq": (AQ, "adc68636dab8af07c7ea30171f4a48ab3cdfcf82b53264cc52fa0bc4455bf382"),
    "hl": (HL, "645d6def782975b8d99c3400e3b72576e084dcc33d0458a4a17f3fe536340d9e"),
}
deps = {
    "hl/subprojects/udis86": (
        "hyprland-v0.57.2/subprojects/udis86",
        "5336633af70f3917760a6d441ff02d93477b0c86",
    ),
    "glaze": (
        "hyprland-v0.57.2/out/_deps/glaze-src",
        "b518eec7a22e56ffa238b072c07f47efa7cea97f",
    ),
    "hp": ("hyprland-protocols", "32a0b11b6fb1bbca4391e2f764f013394d4ff5a8"),
}


def run(*args, **kw):
    subprocess.run(args, check=True, **kw)


def extract(root):
    root.mkdir(parents=True)
    for name, (rev, sha) in archives.items():
        raw = read(BASE / (name + ".tar.gz"))
        if hashlib.sha256(raw).hexdigest() != sha:
            raise ValueError(name)
        with tarfile.open(fileobj=io.BytesIO(raw)) as f:
            if f.pax_headers["comment"] != rev:
                raise ValueError(rev)
            f.extractall(root, filter="data")
            (root / f.getmembers()[0].name).rename(root / name)
    for name, (src, rev) in deps.items():
        raw = subprocess.check_output(["git", "-C", LOCAL / src, "archive", rev])
        with tarfile.open(fileobj=io.BytesIO(raw)) as f:
            if f.pax_headers["comment"] != rev:
                raise ValueError(rev)
            f.extractall(root / name, filter="data")


def build(root):
    prefix = root / "prefix"
    pc = prefix / "lib/pkgconfig"
    pc.mkdir(parents=True, exist_ok=True)
    (pc / "hyprland-protocols.pc").write_text(
        f"pkgdatadir={root}/hp\nName: hyprland-protocols\nDescription: local\nVersion: 0.8.0\n"
    )
    environment = dict(env(root), GIT_COMMIT_HASH=HL, CC="gcc", CXX="g++")
    for name in ["aq", "hl"]:
        out = root / (name + "-out")
        run(
            "cmake",
            "-G",
            "Ninja",
            "-S",
            root / name,
            "-B",
            out,
            "-DCMAKE_BUILD_TYPE=Debug",
            "-DCMAKE_CXX_FLAGS_DEBUG=-g0",
            "-DCMAKE_EXE_LINKER_FLAGS=-fuse-ld=lld",
            f"-DCMAKE_INSTALL_PREFIX={prefix}",
            f"-DCMAKE_BUILD_RPATH={prefix}/lib",
            "-DCMAKE_DISABLE_FIND_PACKAGE_Git=ON",
            "-DFETCHCONTENT_FULLY_DISCONNECTED=ON",
            f"-DFETCHCONTENT_SOURCE_DIR_GLAZE={root}/glaze",
            env=environment,
        )
        run(
            "ninja",
            "-C",
            out,
            "-j16",
            *(
                ["aquamarine", "commitThread", "output", "attachments"]
                if name == "aq"
                else ["Hyprland", "hyprland_gtests"]
            ),
            env=environment,
        )
        if name == "aq":
            run("cmake", "--install", out, env=environment)


OLD = BASE / "baseline"
NEW = BASE / "modified"


def apply(root):
    for name in archives:
        patch = HERE / f"{name}.patch"
        for args in [["--check"], []]:
            run(
                "git",
                "apply",
                "--whitespace=error",
                *args,
                patch,
                cwd=root / name,
                env={**os.environ, "GIT_CEILING_DIRECTORIES": str(root)},
            )


def generated(name):
    return (
        name
        in {
            "hl/example/hyprland.desktop",
            "hl/meta/hl.meta.lua",
            "hl/src/version.h",
            "hl/hyprtester/src/tests/clients/build.hpp",
            "hl/src/render/shaders/Shaders.hpp",
            "hl/subprojects/udis86/libudis86/itab.h",
            "hl/subprojects/udis86/libudis86/itab.c",
        }
        or (
            name.startswith(("hl/protocols/", "aq/protocols/"))
            and name.endswith((".cpp", ".hpp"))
        )
        or (name.startswith("hl/src/render/shaders/") and name.endswith(".inc"))
    )


def tree(root):
    files = {}
    for component in ("aq", "hl", "hp", "glaze"):
        for path in (root / component).rglob("*"):
            name = str(path.relative_to(root))
            if ".git" in path.parts or "__pycache__" in path.parts or generated(name):
                continue
            if path.is_symlink():
                files[name] = ["link", os.readlink(path)]
            elif path.is_file():
                files[name] = [path.stat().st_mode & 0o111, digest(read(path))]
    return files


def sources():
    with tempfile.TemporaryDirectory(dir=BASE) as tmp:
        clean = Path(tmp) / "reference"
        extract(clean)
        result = {}
        for root in [OLD, NEW]:
            if root == NEW:
                apply(clean)
            reference = tree(clean)
            actual = tree(root)
            if actual != reference:
                raise ValueError(
                    [
                        k
                        for k in reference.keys() | actual.keys()
                        if reference.get(k) != actual.get(k)
                    ][:10]
                )
            result[root.name] = digest(encode(reference))
    return result


def identity():
    files = [
        *HERE.glob("*.py"),
        *HERE.glob("*.cpp"),
        *HERE.glob("*.patch"),
        HERE.parent / "test_m536.py",
    ]
    return {
        "archives": archives,
        "dependencies": deps,
        "sources": sources(),
        "tools": {p.name: digest(read(p)) for p in files},
        "prior": [replay.MANIFEST, replay.REPORT],
        "environment": {
            name: digest(subprocess.check_output([name, "--version"]))
            for name in ("gcc", "g++", "ld.lld", "ninja", "cmake", "pkg-config")
        },
    }


def prepare():
    safe(BASE)
    BASE.mkdir(exist_ok=True)
    replay.history()
    for name, (_, sha) in archives.items():
        dest = BASE / f"{name}.tar.gz"
        if not dest.exists():
            data = read(ARCH / dest.name)
            check(digest(data) == sha, "archive")
            save(dest, data)
    for root in (OLD, NEW):
        safe(root)
        if not root.exists():
            extract(root)
            if root == NEW:
                apply(root)
    save(BASE / "manifest.json", encode(identity()))


def save(path, data):
    safe(path.parent)
    path.parent.mkdir(exist_ok=True, parents=True)
    if path.exists():
        check(read(path) == data, f"identity drift: {path}")
        return
    with path.open("xb") as out:
        out.write(data)


def verify():
    for root in (BASE, OLD, NEW):
        safe(root)
    check(read(BASE / "manifest.json") == encode(identity()), "prepared inputs changed")


def filehash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def env(root):
    return {
        **os.environ,
        "LD_LIBRARY_PATH": str(root / "prefix/lib"),
        "PKG_CONFIG_PATH": str(root / "prefix/lib/pkgconfig"),
        "GCOV_PREFIX": str(BASE / "coverage"),
        "GCOV_PREFIX_STRIP": "0",
    }


def native(root, src, target, flags=(), lib=None):
    libs = subprocess.check_output(
        [
            "pkg-config",
            "--cflags",
            "--libs",
            "aquamarine",
            "libdrm",
            "hyprutils",
            "pixman-1",
        ],
        env=env(root),
        text=True,
    ).split()
    lib = lib or root / "prefix/lib"
    run(
        "g++",
        "-std=c++23",
        "-fno-access-control",
        "-Wno-invalid-offsetof",
        "-Wl,-E",
        f"-I{root}/aq/protocols",
        f"-I{root}/aq/src/backend/drm",
        f"-I{root}/hl/src/output",
        f"-L{lib}",
        f"-Wl,-rpath,{lib}",
        *flags,
        HERE / src,
        *libs,
        "-o",
        root / target,
    )


def probes(root):
    native(root, "abi.cpp", "abi", ["-DUPDATED"] if root == NEW else [])
    if root == NEW:
        native(root, "drm.cpp", "drm")
        native(root, "replay.cpp", "native")


def artifacts(root):
    names = [
        "aq-out/commitThread",
        "aq-out/output",
        "aq-out/attachments",
        "hl-out/Hyprland",
        "hl-out/hyprland_gtests",
        "prefix/lib/libaquamarine.so.15",
        "abi",
    ]
    if root == NEW:
        names += ["native", "drm"]
    depset = {}
    for exe in names:
        for line in subprocess.check_output(
            ["ldd", root / exe], env=env(root), text=True
        ).splitlines():
            parts = line.split()
            if len(parts) > 2 and parts[1] == "=>":
                path = Path(parts[2])
                check(path.is_absolute(), "unresolved dependency")
                depset[parts[0]] = path
    check(
        depset["libaquamarine.so.15"] == root / "prefix/lib/libaquamarine.so.15",
        "loader path",
    )
    names += [
        f"{component}-out/{file}"
        for component in archives
        for file in ("CMakeCache.txt", "build.ninja")
    ]
    return encode(
        {
            "prepared": filehash(BASE / "manifest.json"),
            "libraries": {k: filehash(p) for k, p in depset.items()},
            "files": {name: filehash(root / name) for name in names},
        }
    )


def built(root):
    check(read(root / "build.json") == artifacts(root), "build drift")


def compile_pair(root):
    verify()
    if (root / "build.json").exists():
        built(root)
        return
    if root == NEW:
        built(OLD)
    build(root)
    probes(root)
    verify()
    save(root / "build.json", artifacts(root))
