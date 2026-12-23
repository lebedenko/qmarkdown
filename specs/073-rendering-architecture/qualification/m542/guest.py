"""Offline-only reproducible image preparation."""

import json
import mmap
import os
import subprocess
import tempfile
from pathlib import Path
from unittest.mock import patch

import m536
import m537
import m539
from m527 import check, digest, encode, read
from m536 import filehash, save
from m537 import UNIT, image
from m541.history import MANIFEST

from . import HERE, LIBS, NEW, OLD, OUT, PREFIX, private, validate
from .client import source


def init():
    script = (m539.HERE / "init").read_text()
    script = script.replace(
        "config=/sync.lua",
        """export TRACE542=/run/user/evidence ROLE542=dispatch
# Reference is the only scenario name longer than the eight-byte lane field.
[[ $case == reference ]] && export case=ref
"${user[@]}" mkdir "$TRACE542" || finish trace
config=/sync.lua""",
    )
    script = script.replace(
        "timeout 45 ", "ROLE542=withdraw timeout 45 2>/run/withdraw.pid "
    )
    script = script.replace(
        "timeout 180 ", "ROLE542=client timeout 180 2>/run/client.pid "
    )
    return script.replace(
        "finish ok", (HERE / "export.sh").read_text() + "finish ok"
    ).encode()


def profile(root):
    note = root / (UNIT + ".gcno")
    data = read(note)
    exe = root / "hl-out/Hyprland"
    with (
        exe.open("rb") as stream,
        mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as binary,
    ):
        # Pinned LLD layout. The filename lives in the first LOAD, while
        # gcov_info lives in the writable LOAD with a 0x3000 bias.
        address = binary.find(os.fsencode(note.with_suffix(".gcda")) + b"\0")
        check(address > 0, "gcov filename")
        with subprocess.Popen(["readelf", "-rW", exe], stdout=subprocess.PIPE) as proc:
            matches = [
                int(line.split()[0], 16)
                for line in proc.stdout
                if b"R_X86_64_RELATIVE" in line
                and line.endswith(f" {address:x}\n".encode())
            ]
            check(proc.wait() == 0 and len(matches) == 1, "gcov relocation")
        start = matches[0] - 0x3000 - 24
        check(
            binary[start : start + 20] == data[4:8] + bytes(12) + data[8:12],
            "gcov unit",
        )
        return (b"adcg" + data[4:12] + binary[start + 20 : start + 24]).hex()


def command(case, nonce, manifest):
    args = m539.command(case, nonce)
    args[args.index("-initrd") + 1] = str(OUT / "guest.cpio")
    args[-1] += f" manifest={manifest}"
    return args


def gates():
    with private():
        for root in OLD, NEW:
            validate(root)
        check(
            encode(m536.checks.sanitizer_hashes()) == read(OUT / "sanitizers.json"),
            "sanitizers",
        )
    check(
        read(OUT / "compatibility.json") == read(m536.BASE / "compatibility.json"),
        "compatibility",
    )
    native = json.loads(read(m536.BASE / "replay/one/report.json"))
    native.pop("evidence")
    check(
        encode(native)
        == read(OUT / "replay/one.json")
        == read(OUT / "replay/two.json"),
        "replay",
    )
    check(read(OUT / "one.json") == read(OUT / "two.json"), "decodes")
    paths = [
        OUT / k
        for k in (
            "manifest.json",
            "deps.json",
            "baseline.gcda",
            "modified.gcda",
            "collector",
            "modified/fixture",
            "sync.json",
            "queue.json",
            "baseline/build.json",
            "modified/build.json",
            "compatibility.json",
            "sanitizers.json",
            "replay/one.json",
            "replay/two.json",
            "one.json",
            "two.json",
        )
    ]
    paths.extend(p for p in HERE.iterdir() if p.is_file())
    paths.extend(
        [HERE.parent / "test_m542.py", OLD / (UNIT + ".gcno"), NEW / (UNIT + ".gcno")]
    )
    return {str(p): filehash(p) for p in paths}


def assemble():
    inputs = gates()
    with tempfile.TemporaryDirectory(dir=OUT) as temp:
        tmp = Path(temp)
        files, _ = image.inputs(tmp)
        prior = json.loads(read(m539.OUT / "manifest.json"))
        for name in LIBS:
            files["usr/lib/" + name] = PREFIX / "lib" / name
        for root in OLD, NEW:
            files[root.name + "/Hyprland"] = root / "hl-out/Hyprland"
            files[root.name + "/" + m537.AQ] = root / "prefix/lib" / m537.AQ
        (tmp / "trace.h").write_bytes(read(HERE / "trace.h"))
        (tmp / "client.c").write_text(source())
        with patch.object(image, "HERE", tmp):
            files["client"], _ = image.client(tmp)
        files["usr/bin/collect542"] = OUT / "collector"
        files["init"] = init()
        subprocess.run(["bash", "-n"], input=files["init"], check=True)
        archive, hashes = image.archive(tmp, files)
        changed = {
            k
            for k in hashes.keys() | prior["files"].keys()
            if hashes.get(k) != prior["files"].get(k)
        }
        check(
            changed
            <= {
                "/client",
                "/init",
                "/usr/bin/collect542",
                "/modified/Hyprland",
                "/baseline/Hyprland",
                "/modified/" + m537.AQ,
                "/baseline/" + m537.AQ,
            },
            "guest drift",
        )
        manifest = {
            "predecessor": MANIFEST,
            "inputs": inputs,
            "files": hashes,
            "image": filehash(archive),
            "profiles": {r.name: profile(r) for r in (OLD, NEW)},
            "seconds": m537.LIMIT,
            "bytes": m537.CAP,
            "commands": {
                case: command(case, "NONCE", "MANIFEST") for case in m537.CASES
            },
        }
        check(gates() == inputs, "build inputs changed")
        dest = OUT / "guest.cpio"
        if not dest.exists():
            os.link(archive, dest)
        check(not dest.is_symlink() and filehash(dest) == manifest["image"], "image")
        save(OUT / "guest.json", encode(manifest))
        print("image", manifest["image"], "manifest", digest(encode(manifest)))
        return manifest
