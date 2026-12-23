"""Reassemble from verified M5.37 inputs, replacing only guest init."""

import base64
import json
import os
import subprocess
import tempfile
from pathlib import Path

import m536
import m537
from m527 import check, digest, encode, read, safe
from m537 import evidence, filehash, image

from . import CASES, HERE, OUT, command

PRIOR = "78c09f4fe9399c2eda96a3b9568f993c1174d1fb2387104a4a202744dd72506a"


def history():
    safe(m537.OUT)
    data = read(m537.OUT / "manifest.json")
    check(digest(data) == PRIOR, "M5.37 manifest")
    prior = json.loads(data)
    check(filehash(m537.OUT / "guest.cpio") == prior["image"], "M5.37 image")
    root = m537.OUT / "reference"
    safe(root)
    sidecar = read(root / "capture.json")
    check(
        digest(sidecar)
        == "3423c4175fe4cafe3417eaa1f179e3c5fbd109f6e067f116269af6232ddf3f5f",
        "M5.38 sidecar",
    )
    frozen = json.loads(sidecar)
    wire = read(root / "serial")
    check(digest(wire) == frozen["serial"], "M5.38 serial")
    raw = base64.b64decode(wire.split(b"\nprofile ")[1].split()[1], validate=True)
    check(
        digest(raw)
        == "5345b60e81ad9c50508f8928313447f6f2857e45e25e6ed9f5e64ed6d245e1f9",
        "M5.38 profile",
    )
    result = evidence.report("reference", frozen["nonce"], wire, prior)
    check(
        digest(result)
        == "e97603481a9a9fce72e5518cbcf99111521b9ec1dd17d2374c2ce8248fa899cc"
        and result == read(root / "one.json") == read(root / "two.json"),
        "M5.38 replay",
    )
    return prior


def assemble(prepare=False):
    safe(OUT)
    OUT.mkdir(exist_ok=True)
    manifest = history()
    check(m537.accepted() == manifest["accepted"], "M5.36 evidence")
    for name, sha in manifest["inputs"].items():
        check(filehash(Path(name)) == sha, f"input drift {name}")
    check(image.profile_headers() == manifest["profiles"], "coverage headers")
    with tempfile.TemporaryDirectory(dir=OUT) as temp:
        tmp = Path(temp)
        files, metadata = image.inputs(tmp)
        check(all(str(p) in manifest["inputs"] for p in metadata), "unknown input")
        files["init"] = HERE / "init"
        subprocess.run(["bash", "-n", files["init"]], env=m537.ENV, check=True)
        archive, hashes = image.archive(tmp, files)
        manifest["files"]["/init"] = filehash(files["init"])
        check(hashes == manifest["files"], "guest inventory drift")
        manifest["inputs"].update(
            {
                str(p): filehash(p)
                for p in [*HERE.iterdir(), HERE.parent / "test_m539.py"]
                if p.is_file()
            }
        )
        manifest["image"] = filehash(archive)
        manifest["commands"] = {case: command(case, "NONCE") for case in CASES}
        manifest["evidence"].extend(
            [
                "compositor PID and executable",
                "PID-specific path",
                "up to 32 other coordinator writers",
            ]
        )
        manifest["predecessor"] = PRIOR
        check(m537.accepted() == manifest["accepted"], "M5.36 drift")
        dest = OUT / archive.name
        if prepare and not dest.exists():
            os.link(archive, dest)
        check(
            not dest.is_symlink() and filehash(dest) == manifest["image"], "image drift"
        )
        path = OUT / "manifest.json"
        if prepare:
            m536.save(path, encode(manifest))
        check(read(path) == encode(manifest), "manifest drift")
        print("manifest", digest(encode(manifest)))
        return manifest
