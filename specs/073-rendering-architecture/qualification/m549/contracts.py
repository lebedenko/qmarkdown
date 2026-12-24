"""Device-free consumers. Assertions stay enabled independently of the libraries."""

import json
import os
import shlex
import subprocess
import tempfile
from pathlib import Path
from unittest.mock import patch

import m536
import m542
from m527 import check, digest, encode, read
from m536 import checks, filehash, replay, run
from m541 import corpus

from . import OUT
from .audit import LIB, commands, link
from .capacity import decode, envelope
from .instrument import HERE


def surface(root):
    out = root / "hl-out"
    unit = next(u for u in commands(out) if u["file"].endswith("/src/main.cpp"))
    args = shlex.split(unit["command"])
    args = args[: args.index("-fmodules-ts")]
    source = read(root / "hl/tests/protocols/Compositor.cpp").decode()
    if root.name == "I":
        source = '#include "listeners.hpp"\n' + source.replace(
            "ASSERT_TRUE(m_display);",
            "ASSERT_TRUE(m_display); Withdrawal::watch(m_display.get());",
        )
        source += """
int main(int argc, char** argv) {
    ::testing::InitGoogleTest(&argc,argv);
    int result=RUN_ALL_TESTS();
    assert(Trace549::recorder549().finish(getenv("M549_TRACE")));
    return result;
}
"""
    fixture = root / "surface.cpp"
    fixture.write_text(source)
    libs = shlex.split(link(out, "Hyprland").split(" -o Hyprland ")[1].split(" &&")[0])
    run(
        *args,
        "-UNDEBUG",
        "-O0",
        "-I" + str(root / "hl"),
        fixture,
        "-fuse-ld=lld",
        "-Wl,-E",
        "-lgtest_main",
        "-lgtest",
        *libs,
        "-o",
        root / "surface",
        cwd=out,
        env=m542.environment(root),
    )


def diagnostics(root):
    flags = [
        "-fsanitize=address,undefined",
        "-fno-omit-frame-pointer",
        "-fno-sanitize-recover=all",
    ]
    out = root / "diagnostic"
    env = m542.environment(root)
    run(
        "cmake",
        "-G",
        "Ninja",
        "-S",
        root / "aq",
        "-B",
        out,
        "-DCMAKE_BUILD_TYPE=Debug",
        "-DBUILD_TESTING=OFF",
        "-DFETCHCONTENT_FULLY_DISCONNECTED=ON",
        f"-DCMAKE_INSTALL_PREFIX={out}/prefix",
        "-DCMAKE_CXX_FLAGS_DEBUG=-g0 " + " ".join(flags),
        env=env,
    )
    run("ninja", "-C", out, "-j10", "aquamarine", env=env)
    for src, name in (("drm.cpp", "drm"), ("replay.cpp", "native")):
        m536.native(root, src, name + "-asan", [*flags, "-UNDEBUG"], out)


def compile_tests(root):
    with m542.private():
        for name, src in (("abi", "abi"), ("drm", "drm"), ("native", "replay")):
            m536.native(root, src + ".cpp", name, ["-UNDEBUG", "-DUPDATED"])
        diagnostics(root)
    surface(root)
    if root.name == "I":
        lib = root / "prefix/lib"
        run(
            "g++",
            "-std=c++23",
            "-O3",
            "-UNDEBUG",
            "-I" + str(root),
            HERE / "fixture.cpp",
            "-L" + str(lib),
            "-Wl,-rpath," + str(lib),
            "-laquamarine",
            "-o",
            root / "fixture",
        )


def exercise(root, prior):
    env = m542.environment(root)
    layout = subprocess.check_output([root / "abi", "modified"], env=env)
    check(
        digest(layout) == json.loads(read(m536.BASE / "compatibility.json"))["layouts"],
        "ABI",
    )
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        dest = Path(tmp) / "disabled"
        log = subprocess.check_output(
            [root / "surface", "--gtest_filter=CSurfaceCommitTest.*"],
            env=dict(env, M549_TRACE=str(dest)),
            text=True,
        )
        check(
            "PresentationMembership" in log and "[  PASSED  ]" in log,
            "surface contracts",
        )
        if root.name == "U":
            check(not dest.exists(), "disabled evidence")
        else:
            raw = read(dest)
            dispatch, worker = decode(raw, digest(raw))
            envelope(dispatch)
            tags = [r[0] for r in dispatch]
            check(
                not worker
                and tags.count("MAKE") == tags.count("REAP") > 0
                and "MGRB" in tags
                and "FBRQ" in tags,
                "live listener accounting",
            )
    frozen = json.loads(read(m536.BASE / "replay/one/report.json"))
    frozen.pop("evidence")
    for suffix in ("", "-asan"):
        lib = root / ("diagnostic" if suffix else "prefix/lib")
        config = dict(env, LD_LIBRARY_PATH=f"{lib}:{m542.PREFIX}/lib")
        with patch.dict(os.environ, config):
            run(root / ("drm" + suffix))
            result = replay.run(root / ("native" + suffix), prior)
            check(
                len(result["results"]) == 489
                and not result["shortest"]
                and encode(result) == encode(frozen),
                "schedule divergence",
            )
    return {
        "layout": digest(layout),
        "schedules": digest(encode(result)),
        "groups": result["groups"],
        "surface": [
            line.split()[3] for line in log.splitlines() if line.startswith("[ RUN")
        ],
        "corpus": digest(corpus.replay(corpus.corpus(prior))),
    }


def verify():
    prior = replay.history()
    outcomes = {}
    binaries = {}
    for arm in "UI":
        root = OUT / arm
        outcomes[arm] = exercise(root, prior)
        names = [
            "abi",
            "surface",
            "drm",
            "native",
            "drm-asan",
            "native-asan",
            "diagnostic/" + LIB,
        ]
        if arm == "I":
            names.append("fixture")
        binaries[arm] = {name: filehash(root / name) for name in names}
    check(outcomes["U"] == outcomes["I"], "ownership divergence")
    u, i = (checks.symbols(OUT / a) for a in "UI")
    check("aq_tracking_v1" in u and u <= i, "ABI symbols")
    return encode({"outcomes": outcomes, "binaries": binaries, "added": sorted(i - u)})
