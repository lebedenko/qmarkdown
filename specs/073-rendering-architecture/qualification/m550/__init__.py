"""Offline M5.50 controls. Never run a target or contact a session."""

import json
import re
import subprocess
from pathlib import Path

import m549
from m527 import check, digest, encode, read, safe
from m536 import filehash
from m549 import evidence

OUT = m549.OUT.with_name("m550")
HERE = Path(__file__).resolve().parent
PINS = {
    "manifest": "e5693590c8fa3bfdde1bafd37d4d07ed6a303ae92b2a82fb9e639413edc253a6",
    "builds": "83b39df5edfbaa6ba43e62b29e4595b4c4336e26628de779f2203ab83a149dde",
    "contracts": "876bd9c5ff32204f9f579d6170a86d1d50f578f68e7262b918436a3c8cbbb846",
    "evidence": "4a54a369d9c0cad9cde5a56099b20974c789b80622f03e090cd1f67b00b7d2b3",
}
REPORT = "344c3b7a4c684cf9e8c9ac6bcee96e67675ee33d9e8ea368e23348040cc624c6"
RECOVERED = {"libsystemd.so.0", "libudev.so.1"}


def verify(expected, actual):
    check(actual == expected and bool(expected), "runtime identity or mapping drift")


def closure(arm, build):
    root = m549.OUT / arm
    safe(root)
    exe = root / "hl-out/Hyprland"
    safe(exe)
    verify(build["hl"]["binary"], filehash(exe))
    expected = {k: list(v) for k, v in build["libraries"].items()}
    for lib in RECOVERED:
        expected[lib][0] = str(OUT.parent / "m546" / lib)
    aq = root / "prefix/lib"
    verify(
        [str(aq / "libaquamarine.so.15"), build["aq"]["binary"]],
        expected["libaquamarine.so.15"],
    )
    dirs = [aq, OUT.parent / "m542/deps/usr/lib", OUT.parent / "m546"]
    check((aq / "libaquamarine.so.15").resolve().parent == aq, "private library escape")
    for d in dirs:
        safe(d)
    loader = Path(expected["/lib64/ld-linux-x86-64.so.2"][0])
    for path, sha in expected.values():
        verify(sha, filehash(Path(path)))
    search = ":".join(map(str, dirs))
    # The loader lists DT_NEEDED without transferring control to the target.
    output = subprocess.check_output(
        [loader, "--library-path", search, "--list", exe], env={}, text=True
    )
    actual = {}
    for line in output.splitlines():
        if line.strip().startswith("linux-vdso.so.1 "):
            continue
        match = re.fullmatch(r"\s*(\S+) => (/\S+) \(0x[\da-f]+\)", line)
        check(match and match[1] not in actual, "unresolved or duplicate dependency")
        actual[match[1]] = [match[2], filehash(Path(match[2]))]
    verify(expected, actual)
    return {
        "executable": str(exe),
        "sha": build["hl"]["binary"],
        "libraries": actual,
        "search": search,
    }


def prepare():
    subprocess.run(
        ["/usr/bin/lua", "-E", HERE / "check.lua", HERE / "hyprland.lua"],
        env={},
        check=True,
    )
    inputs = {}
    for key, sha in PINS.items():
        data = read(m549.OUT / (key + ".json"))
        verify(sha, digest(data))
        inputs[key] = json.loads(data)
    for path, sha in inputs["manifest"]["reference"].items():
        verify(sha, filehash(OUT.parent / path))
    for arm, files in inputs["contracts"]["binaries"].items():
        for path, sha in files.items():
            verify(sha, filehash(m549.OUT / arm / path))
    prior = evidence.report()
    verify(REPORT, digest(prior))
    for name in ("one", "two"):
        verify(prior, read(m549.OUT / (name + ".json")))
    return encode(
        {
            "pins": PINS,
            "replay": REPORT,
            "reference": inputs["manifest"]["reference"],
            "arms": {
                arm: closure(arm, inputs["builds"]["builds"][arm]) for arm in "UI"
            },
            "config": digest(read(HERE / "hyprland.lua")),
        }
    )
