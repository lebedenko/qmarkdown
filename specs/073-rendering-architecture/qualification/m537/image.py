"""Build a newc archive from an explicit guest file inventory."""

import mmap
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import m536
from m527 import check, digest, encode, read, safe

from . import (
    AQ,
    CAP,
    CASES,
    ENV,
    HERE,
    KERNEL,
    LIMIT,
    OUT,
    QEMU,
    UNIT,
    accepted,
    command,
    filehash,
)

PROGRAMS = """bash mount stty cat insmod sleep mkdir chmod chown seatd setpriv
sha256sum readlink awk sort grep base64 timeout"""
DRIVERS = (
    "libEGL_mesa.so.0",
    "libGLESv2.so.2",
    "gbm/dri_gbm.so",
    "dri/kms_swrast_dri.so",
    "dri/swrast_dri.so",
    "dri/virtio_gpu_dri.so",
    "libgallium-26.3.3-arch1.1.so",
)
HOST = [
    KERNEL / "vmlinuz",
    Path(QEMU),
    Path("/usr/share/qemu/bios-256k.bin"),
    Path("/usr/share/qemu/linuxboot_dma.bin"),
    *[Path("/usr/lib/qemu") / f"hw-display-virtio-gpu{s}.so" for s in ("", "-pci")],
    *[
        Path("/usr/bin") / name
        for name in (
            "gcc",
            "gcov",
            "ldd",
            "cpio",
            "wayland-scanner",
            "modinfo",
            "zstd",
            "luac",
        )
    ],
]


def client(tmp):
    sources = []
    xmls = []
    for name in ("xdg-shell", "presentation-time"):
        xml = Path(f"/usr/share/wayland-protocols/stable/{name}/{name}.xml")
        xmls.append(xml)
        for mode, suffix in (("client-header", "h"), ("private-code", "c")):
            subprocess.run(
                ["wayland-scanner", mode, xml, tmp / f"{name}.{suffix}"],
                check=True,
                env=ENV,
            )
        sources.append(tmp / f"{name}.c")
    exe = tmp / "client"
    subprocess.run(
        [
            "gcc",
            "-O2",
            "-Wall",
            "-Werror",
            "-I",
            tmp,
            HERE / "client.c",
            *sources,
            "-lwayland-client",
            "-o",
            exe,
        ],
        check=True,
        env=ENV,
    )
    return exe, xmls


def dependencies(exe, root=None):
    env = ENV if not root else {**ENV, "LD_LIBRARY_PATH": str(root / "prefix/lib")}
    lines = subprocess.check_output(["ldd", exe], env=env, text=True).splitlines()
    for line in lines:
        fields = line.split()
        if fields[0] == "linux-vdso.so.1":
            continue
        path = Path(fields[2] if "=>" in fields else fields[0])
        if fields[0] == AQ:
            check(root and path == root / "prefix/lib" / AQ, "private loader")
            continue
        check(
            path.is_absolute() and path.resolve(strict=True).is_relative_to("/usr/lib"),
            "non-system dependency",
        )
        yield (
            Path("/usr/lib") / path.name if path.parent == Path("/usr/lib64") else path
        )


def inputs(tmp):
    exe, xmls = client(tmp)
    files = {
        "init": HERE / "init",
        "client": exe,
        "etc/passwd": b"root:x:0:0:root:/root:/bin/bash\nguest:x:1000:1000:guest:/home/guest:/bin/bash\n",
        "etc/group": b"root:x:0:\nguest:x:1000:\n",
        "etc/fonts/fonts.conf": b"<fontconfig><dir>/usr/share/fonts</dir><cachedir>/tmp/fonts</cachedir></fontconfig>",
    }
    config = read(HERE / "guest.lua")
    for name, value in (("sync", b"false"), ("queue", b"true")):
        files[name + ".lua"] = config.replace(b"@QUEUE@", value)
        subprocess.run(
            ["luac", "-p", "-"], input=files[name + ".lua"], env=ENV, check=True
        )
    bins = [Path("/usr/bin") / name for name in PROGRAMS.split()]
    bins.extend(Path("/usr/lib") / name for name in DRIVERS)
    for binary in bins + [exe]:
        if binary != exe:
            files[str(binary)[1:]] = binary
        for dep in dependencies(binary):
            files[str(dep)[1:]] = dep
    metadata = [*HOST, *xmls]
    for root in (m536.OLD, m536.NEW):
        metadata.append(root / (UNIT + ".gcno"))
        for name, path in (
            ("Hyprland", root / "hl-out/Hyprland"),
            (AQ, root / "prefix/lib" / AQ),
        ):
            files[f"{root.name}/{name}"] = path
            for dep in dependencies(path, root):
                files[str(dep)[1:]] = dep
    check(
        KERNEL.name.encode() in (KERNEL / "vmlinuz").read_bytes()[:65536],
        "kernel release",
    )
    for rel in ("virtio/virtio_dma_buf", "gpu/drm/virtio/virtio-gpu"):
        module = KERNEL / f"kernel/drivers/{rel}.ko.zst"
        metadata.append(module)
        version = subprocess.check_output(
            ["modinfo", "-F", "vermagic", module], env=ENV, text=True
        )
        check(version.split()[0] == KERNEL.name, "module mismatch")
        files[module.name.removesuffix(".zst")] = subprocess.check_output(
            ["zstd", "-dc", module], env=ENV
        )
    xkb = Path("/usr/share/X11/xkb")
    for path in xkb.rglob("*"):
        if path.is_file():
            check(path.resolve().is_relative_to(xkb.resolve()), "xkb link")
            files[str(path)[1:]] = path
    for name in (
        "usr/share/glvnd/egl_vendor.d/50_mesa.json",
        "usr/share/fonts/TTF/DejaVuSans.ttf",
    ):
        files[name] = Path("/") / name
    return files, metadata


def archive(tmp, files):
    tree = tmp / "root"
    tree.mkdir()
    for name in ("dev", "proc", "sys", "run", "tmp", "home/guest", "profiles"):
        (tree / name).mkdir(parents=True)
    for name, target in (("bin", "usr/bin"), ("lib", "usr/lib"), ("lib64", "usr/lib")):
        (tree / name).symlink_to(target)
    hashes = {}
    for name, source in files.items():
        dest = tree / name
        check(dest.resolve().is_relative_to(tree) and not dest.exists(), "archive path")
        dest.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(source, bytes):
            dest.write_bytes(source)
        else:
            shutil.copyfile(source, dest)
        dest.chmod(
            0o755
            if name in ("init", "client")
            or name.startswith("usr/bin/")
            or name.endswith(("/Hyprland", "ld-linux-x86-64.so.2"))
            else 0o644
        )
        hashes["/" + name] = filehash(dest)
    names = []
    for path in sorted(tree.rglob("*")):
        if path.is_dir() and not path.is_symlink():
            path.chmod(0o755)
        os.utime(path, (0, 0), follow_symlinks=False)
        names.append(str(path.relative_to(tree)))
    image = tmp / "guest.cpio"
    with image.open("xb") as stream:
        subprocess.run(
            ["cpio", "--quiet", "--reproducible", "--owner=0:0", "-o", "-H", "newc"],
            cwd=tree,
            env=ENV,
            input="".join(n + "\n" for n in names).encode(),
            stdout=stream,
            check=True,
        )
    with image.open("rb") as stream:
        members = subprocess.check_output(
            ["cpio", "--quiet", "-it"], stdin=stream, env=ENV, text=True
        )
    check(members.splitlines() == names, "image inventory")
    return image, hashes


def profile_headers():
    # The pinned GCC 16 x86-64 gcov_info contains version, padding, next,
    # stamp and object checksum. Bind the notes to the linked executable.
    headers = {}
    for root in (m536.OLD, m536.NEW):
        note = root / (UNIT + ".gcno")
        data = read(note)
        marker = data[4:8] + bytes(12) + data[8:12]
        with (
            (root / "hl-out/Hyprland").open("rb") as stream,
            mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as binary,
        ):
            # readelf -rW relocation of the gcda filename pointer minus
            # the writable LOAD bias (0x3000) and offsetof(filename) (24).
            location = {"baseline": 0x4E40598, "modified": 0x4E60BB8}[root.name]
            start = location - 0x3000 - 24
            check(
                binary[start : start + 20] == marker
                and binary.find(os.fsencode(note.with_suffix(".gcda"))) >= 0,
                "gcov unit",
            )
            headers[root.name] = (
                b"adcg" + data[4:12] + binary[start + 20 : start + 24]
            ).hex()
    return headers


def assemble(prepare=False):
    safe(OUT)
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT) as temp:
        tmp = Path(temp)
        before = accepted()
        files, metadata = inputs(tmp)
        image, hashes = archive(tmp, files)
        paths = [
            *metadata,
            *[p for p in HERE.iterdir() if p.is_file()],
            HERE.parent / "test_m537.py",
        ]
        manifest = {
            "profiles": profile_headers(),
            "accepted": before,
            "files": hashes,
            "image": filehash(image),
            "inputs": {str(p): filehash(p) for p in paths},
            "commands": {case: command(case, "NONCE") for case in CASES},
            "environment": ENV,
            "seconds": LIMIT,
            "bytes": CAP,
            "evidence": [
                "nonce",
                "sha256",
                "maps",
                "atomic DRM",
                "llvmpipe",
                "client transcript",
                "fresh coordinator gcda",
                "clean exit",
            ],
        }
        check(accepted() == before, "M5.36 drift")
        dest = OUT / image.name
        if prepare and not dest.exists():
            os.link(image, dest)
        check(
            not dest.is_symlink() and filehash(dest) == manifest["image"], "image drift"
        )
        path = OUT / "manifest.json"
        if prepare:
            m536.save(path, encode(manifest))
        check(read(path) == encode(manifest), "manifest drift")
        print("manifest", digest(encode(manifest)))
        return manifest
