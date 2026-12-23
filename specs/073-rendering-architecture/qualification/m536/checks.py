"""Native regression and loader probes. Never start a compositor."""

import re
import subprocess

from m527 import check, digest, encode

from . import BASE, NEW, OLD, env, filehash, native, replay, run, save


def sanitizers(prior):
    flags = [
        "-fsanitize=address,undefined",
        "-fno-omit-frame-pointer",
        "-fno-sanitize-recover=all",
    ]
    out = NEW / "sanitized"
    run(
        "cmake",
        "-G",
        "Ninja",
        "-S",
        NEW / "aq",
        "-B",
        out,
        "-DCMAKE_BUILD_TYPE=Debug",
        f"-DCMAKE_INSTALL_PREFIX={out}/prefix",
        "-DCMAKE_CXX_FLAGS_DEBUG=-g0 " + " ".join(flags),
        env=env(NEW),
    )
    run("ninja", "-C", out, "-j12", "aquamarine")
    for src, target in [("drm.cpp", "drm-asan"), ("replay.cpp", "native-asan")]:
        native(NEW, src, target, flags, out)
    run(NEW / "drm-asan", env={**env(NEW), "LD_LIBRARY_PATH": str(out)})
    check(not replay.run(NEW / "native-asan", prior)["shortest"], "sanitized replay")
    drm = NEW / "aq/src/backend/drm"
    run(
        "g++",
        "-std=c++23",
        "-fsanitize=thread",
        "-fno-omit-frame-pointer",
        f"-I{drm}",
        NEW / "aq/tests/CommitThread.cpp",
        drm / "CommitThread.cpp",
        "-lhyprutils",
        "-o",
        NEW / "tsan",
    )
    run(NEW / "tsan", stdout=subprocess.DEVNULL)
    return sanitizer_hashes()


def sanitizer_hashes():
    return {
        p: filehash(NEW / p)
        for p in ["drm-asan", "native-asan", "sanitized/libaquamarine.so.15", "tsan"]
    }


def symbols(root):
    library = root / "prefix/lib/libaquamarine.so.15"
    dynamic = subprocess.check_output(["readelf", "-d", library], text=True)
    check("(SONAME)" in dynamic and "[libaquamarine.so.15]" in dynamic, "SONAME")
    rows = subprocess.check_output(["nm", "-D", "--defined-only", library], text=True)
    return {line.split()[-1] for line in rows.splitlines()}


def compatibility():
    prev, now = symbols(OLD), symbols(NEW)
    check(prev <= now and "aq_tracking_v1" in now - prev, "symbol drift")
    layouts = set()
    matrix = {}
    for consumer in [OLD, NEW]:
        exe = consumer / "hl-out/Hyprland"
        check(
            "aq_tracking_v1"
            not in subprocess.check_output(["readelf", "-rW", exe], text=True),
            "mandatory relocation",
        )
        for library in [OLD, NEW]:
            environment = env(library)
            load = subprocess.check_output(
                ["ldd", "-r", exe], env=environment, stderr=subprocess.STDOUT, text=True
            )
            check(
                "undefined symbol" not in load
                and "not found" not in load
                and str(library / "prefix/lib/libaquamarine.so.15") in load,
                "loader",
            )
            layouts.add(
                subprocess.check_output(
                    [consumer / "abi", library.name], env=environment
                )
            )
            for test in ["attachments", "output", "commitThread"]:
                run(
                    consumer / "aq-out" / test,
                    env=environment,
                    stdout=subprocess.DEVNULL,
                )
            log = subprocess.check_output(
                [consumer / "hl-out/hyprland_gtests", "--gtest_brief=1"],
                env=environment,
                text=True,
                stderr=subprocess.STDOUT,
            )
            counts = re.findall(r"\[  PASSED  \] (\d+) tests", log)
            check(counts == ["854" if consumer == NEW else "853"], "GoogleTest count")
            matrix[f"{consumer.name}/{library.name}"] = int(counts[0])
    check(len(layouts) == 1, "ABI drift")
    result = {
        "gtests": matrix,
        "layouts": digest(layouts.pop()),
        "symbols": len(prev),
        "new": len(now - prev),
    }
    save(BASE / "compatibility.json", encode(result))
    print(result)
