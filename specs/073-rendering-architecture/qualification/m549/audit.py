"""Reconstruct the source, tool, compiler, link and loader manifests."""

import json
import re
import shlex
import shutil
import subprocess
from pathlib import Path

import m536
import m542
from m527 import check, digest, encode, read
from m536 import filehash
from m542.patch import POINTS

from . import OUT, prepare_arm
from .instrument import HERE

LIB = "libaquamarine.so.15"
MARKERS = (
    b"Trace549",
    b"Withdrawal",
    b"recorder549",
    b"values542",
    b"peer542",
    b"f542 :",
    b"M549_TRACE",
    b"TRACE542",
)
BAD = re.compile(
    r"--coverage|gcov|-f(?:profile|test-coverage|sanitize|instrument-functions)|(?:^| )-p(?:g)?(?: |$)|__asan|__ubsan|__tsan"
)


def commands(out):
    return json.loads(read(out / "compile_commands.json"))


def link(out, target):
    lines = subprocess.check_output(
        ["ninja", "-t", "commands", target], cwd=out, text=True
    ).splitlines()
    return next(
        line
        for line in reversed(lines)
        if " -fuse-ld=lld " in line and " -Wl,-Map=" in line
    )


def validate_flags(line):
    check(
        not BAD.search(line)
        and re.findall(r" -O(\w+)", line)
        and set(re.findall(r" -O(\w+)", line)) == {"3"}
        and "-DNDEBUG" in line,
        "Release flags",
    )


def loader(root):
    text = subprocess.check_output(
        ["ldd", "-r", root / "hl-out/Hyprland"],
        env=m542.environment(root),
        stderr=subprocess.STDOUT,
        text=True,
    )
    check("undefined symbol" not in text and "not found" not in text, "runtime closure")
    paths = dict(re.findall(r"^\s*(\S+) => (/\S+) ", text, re.MULTILINE))
    check(paths[LIB] == str(root / "prefix/lib" / LIB), "private Aquamarine")
    for name in m542.LIBS:
        check(paths[name] == str(m542.PREFIX / "lib" / name), "private GLib")
    return {k: [v, filehash(Path(v))] for k, v in paths.items()}


def inspect(root):
    prepare_arm(root)
    on = root.name == "I"
    sources = m536.tree(root)
    if on:
        sources["trace.h"] = [0, filehash(root / "trace.h")]
    else:
        check(not (root / "trace.h").exists(), "unexpected recorder")
    built = {}
    for name, target, binary, mapfile in [
        ("hl", "Hyprland", "hl-out/Hyprland", "exe.map"),
        ("aq", "aquamarine", "prefix/lib/" + LIB, "shared.map"),
    ]:
        out = root / (name + "-out")
        exe = root / binary
        cache = read(out / "CMakeCache.txt")
        check(
            b"CMAKE_BUILD_TYPE:STRING=Release" in cache
            and re.search(rb"FETCHCONTENT_FULLY_DISCONNECTED:\w+=ON", cache),
            "Release configuration",
        )
        flags = []
        pre = {}
        for unit in commands(out):
            line = unit["command"]
            validate_flags(line)
            flags.append(line.replace(str(root), "@ARM@"))
            path = Path(unit["file"])
            if not path.is_relative_to(root):
                continue
            key = str(path.relative_to(root))
            if key not in POINTS and key != "hl/src/main.cpp":
                continue
            args = shlex.split(line)
            args = [
                x
                for x in args[: args.index("-o")]
                if x != "-MD" and not x.startswith("-fdeps-")
            ]
            raw = subprocess.check_output([*args, "-E", "-P", path], cwd=out)
            check((b"recorder549" in raw) == on, "preprocessed " + key)
            if not on:
                check(not any(tag in raw for tag in MARKERS), "disabled work")
            pre[key] = digest(raw)
        linker = link(out, target)
        validate_flags(linker)
        check(" -fuse-ld=lld " in linker, "linker")
        artifacts = {
            "map": read(out / mapfile),
            "symbols": subprocess.check_output(["nm", "-C", exe]),
            "assembly": subprocess.check_output(["objdump", "-d", exe]),
        }
        for kind, raw in artifacts.items():
            check(not re.search(rb"__gcov|__asan|__ubsan|__tsan|mcount@", raw), kind)
            check((b"Trace549" in raw) == on, kind)
            if not on:
                check(not any(x in raw for x in MARKERS), kind)
        generated = {
            str(p.relative_to(root)): digest(read(p).replace(bytes(root), b"@ARM@"))
            for p in (root / name).rglob("*")
            if p.is_file() and m536.generated(str(p.relative_to(root)))
        }
        built[name] = dict(
            flags=sorted(flags),
            link=linker.replace(str(root), "@ARM@"),
            generated=generated,
            preprocessed=pre,
            cache=digest(cache),
            binary=filehash(exe),
            **{k: digest(v) for k, v in artifacts.items()},
        )
    check(
        set().union(*(x["preprocessed"] for x in built.values()))
        == {p for p in POINTS if p.endswith(".cpp")} | {"hl/src/main.cpp"},
        "probe coverage",
    )
    return dict(sources=sources, libraries=loader(root), **built)


def matched(u, i):
    for key in "hl", "aq":
        for name in "flags", "link", "generated":
            check(u[key][name] == i[key][name], key + " " + name)
    for arm, manifest in zip("UI", (u, i)):
        check(
            manifest["libraries"][LIB]
            == [str(OUT / arm / "prefix/lib" / LIB), manifest["aq"]["binary"]],
            "arm substitution",
        )
    check(
        {**u["libraries"], LIB: None} == {**i["libraries"], LIB: None},
        "library mismatch",
    )


def inventory():
    builds = {a: inspect(OUT / a) for a in "UI"}
    matched(builds["U"], builds["I"])
    tools = {
        name: [
            filehash(Path(shutil.which(name))),
            subprocess.check_output([name, "--version"], text=True).splitlines()[0],
        ]
        for name in (
            "gcc",
            "g++",
            "ld.lld",
            "ninja",
            "cmake",
            "pkg-config",
            "hyprwayland-scanner",
        )
    }
    return encode(
        {
            "builds": builds,
            "tools": tools,
            "inputs": filehash(OUT / "manifest.json"),
            "private": filehash(OUT.parent / "m546/deps.json"),
            "instrumentation": {
                p.name: filehash(p)
                for p in (
                    HERE / "instrument.py",
                    HERE / "trace.h",
                    HERE / "listeners.hpp",
                )
            },
        }
    )
