"""Interpret frozen guest bytes. No host profile directories are searched."""

import base64
import json
import re
import struct
import subprocess
import tempfile
from pathlib import Path

import m536
from m527 import check, digest, encode, read

from . import AQ, CAP, CASES, ENV, OUT, UNIT, filehash


class Violation(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Violation(reason)


def protocol(lines):
    check(lines[:1] == ["W"] and lines[-1:] == ["E"], "client lifecycle")
    requested = surfaces = 0
    terminals = {}
    outputs = set()
    for line in lines[1:-1]:
        if line == "S":
            surfaces += 1
            require(
                requested == 8 * surfaces == len(terminals),
                "missing terminal or request",
            )
            continue
        kind, *args = line.split()
        check(
            all(re.fullmatch("[0-9]{1,10}", v) and int(v) < 2**32 for v in args),
            "wire fields",
        )
        key, *values = map(int, args)
        if kind == "R":
            require(
                key == requested and key // 8 == surfaces and values == [key // 2],
                "request association",
            )
            requested += 1
            continue
        if kind == "O":
            require(
                not values
                and key < requested
                and key not in outputs
                and key not in terminals,
                "unrelated output",
            )
            outputs.add(key)
            continue
        check(
            (kind == "D" and not values)
            or (kind == "P" and len(values) == 7 and values[2] < 10**9),
            "terminal format",
        )
        require(
            key < requested and key not in terminals, "duplicate or unrelated delivery"
        )
        require((key in outputs) == (kind == "P"), "output association")
        terminals[key] = (kind, values)
    require(
        requested == 16 and surfaces == 2 and len(terminals) == 16, "missing lifecycle"
    )
    for i in range(0, 16, 2):
        require(terminals[i] == terminals[i + 1], "inconsistent shared commit")
    presented = sum(kind == "P" for kind, _ in terminals.values())
    check(
        all(
            any(terminals[i][0] == "P" for i in range(start, start + 8))
            for start in (0, 8)
        ),
        "no presentation",
    )
    return {"presented": presented, "discarded": 16 - presented}


def profile_name(case, nonce):
    root = m536.BASE / CASES[case][0]
    return f"/profiles/{nonce}{root}/{UNIT}.gcda"


def coverage(case, raw, manifest):
    root = m536.BASE / CASES[case][0]
    note = root / (UNIT + ".gcno")
    check(filehash(note) == manifest["inputs"][str(note)], "coverage notes")
    check(
        raw[:16].hex() == manifest["profiles"][root.name],
        "coverage version, stamp or checksum",
    )
    check(
        raw[16:28] == struct.pack("<III", 0xA1000000, 8, 1), "merged or missing profile"
    )
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        work = Path(tmp)
        (work / "unit.gcno").write_bytes(read(note))
        (work / "unit.gcda").write_bytes(raw)
        result = subprocess.run(
            ["gcov", "-j", "-b", "-t", "unit.gcno"],
            cwd=work,
            check=False,
            env=ENV,
            capture_output=True,
            timeout=30,
        )
        check(not result.returncode and not result.stderr, "invalid coverage")
        data = json.loads(result.stdout)
    sources = {
        f["file"]: {line["line_number"]: line for line in f["lines"]}
        for f in data["files"]
    }
    src = root / "hl/src/output"
    lines = sources[str(src / "OutputCommitCoordinator.cpp")]
    counts = {str(n): line["count"] for n, line in lines.items()}
    if case != "reference":
        attempts = sources[str(src / "PresentationAttempts.hpp")]
        counts["accepted"] = attempts[33]["count"]
        counts["completed"] = attempts[52]["count"]
        # Pinned GCC CFG. Block 54 calls tracked(), 56 calls commitAsync().
        calls = {c["source_block_id"]: c["returned"] for c in lines[163]["calls"]}
        counts["tracked_queue"] = calls[54]
        counts["plain_queue"] = calls[56]
    return counts


def submission(case, c):
    check(all(type(n) is int and n >= 0 for n in c.values()), "invalid coverage counts")
    if case == "reference":
        check(c["127"] and c["141"] and not c["113"], "reference path")
    elif case == "fallback":
        require(not (c["70"] or c["163"]), "unexpected tracking or queue")
        check(c["191"] and c["212"], "compatibility path")
    else:
        require(
            not (c["191"] or c["182"] or c["plain_queue"]), "compatibility fallback"
        )
        check(c["70"] or c["163"], "no submission evidence")
        if case == "queue" and not c["175"]:
            return "blocked", "no accepted queue"
        check(
            c["70"] and c["accepted"] and c["completed"] and c["64"],
            "tracked receipt and completion",
        )
        if case == "sync":
            require(not c["163"], "unexpected async path")
            check(c["196"] and c["212"], "tracked synchronous success")
        else:
            check(c["tracked_queue"] and c["237"], "queued success")
    return "passed", case


def assess(case, nonce, wire, manifest):
    check(len(wire) <= CAP and re.fullmatch("[0-9a-f]{32}", nonce), "serial bounds")
    header, body = wire.split(b"\n", 1)
    check(
        header == f"{digest(body)}  /run/result".encode() and body.endswith(b"\n"),
        "serial integrity",
    )
    lines = body.decode("ascii").splitlines()
    check(lines.pop(0) == f"M537 {nonce} {case}", "stale or unrelated guest")
    end = lines.pop()
    if end in ("end unsupported", "end drm", "end modules", "end protocol", "end seat"):
        return "blocked", end, {}
    if end in ("end shutdown", "end client", "end withdrawal"):
        raise Violation(end)
    check(end == "end ok" and lines.pop(0) == "fresh", "incomplete guest")
    mapped = set()
    while lines and not lines[0].startswith("log "):
        sha, path = lines.pop(0).split("  ")
        check(
            path not in mapped and manifest["files"].get(path) == sha, "loaded identity"
        )
        mapped.add(path)
    hl, aq = CASES[case]
    check(
        {p for p in mapped if p.endswith(("/Hyprland", "/" + AQ))}
        == {f"/{hl}/Hyprland", f"/{aq}/{AQ}"},
        "loaded pair",
    )
    check(
        any("/libgallium-" in p for p in mapped)
        and "/usr/lib/libEGL_mesa.so.0" in mapped,
        "Mesa maps",
    )
    log = base64.b64decode(lines.pop(0)[4:], validate=True).decode()
    if "Renderer: " in log and "Renderer: llvmpipe" not in log:
        return "blocked", "software renderer unavailable", {}
    if "falling back to legacy" in log:
        return "blocked", "legacy DRM", {}
    check(
        "drm: Atomic supported, using atomic for modesetting" in log
        and "DRM driver information: virtio_gpu" in log
        and "Renderer: llvmpipe" in log,
        "backend evidence",
    )
    tag, path, payload = lines.pop().split()
    check(tag == "profile" and path == profile_name(case, nonce), "profile origin")
    events = protocol(lines)
    counts = coverage(case, base64.b64decode(payload, validate=True), manifest)
    status, reason = submission(case, counts)
    return status, reason, {"events": events, "counts": counts}


def report(case, nonce, wire, manifest):
    try:
        status, reason, details = assess(case, nonce, wire, manifest)
    except Violation as exc:
        status, reason, details = "failed", str(exc), {}
    except (ValueError, KeyError, IndexError, subprocess.TimeoutExpired) as exc:
        status, reason, details = "insufficiently evidenced", str(exc)[:128], {}
    return encode(
        {
            "case": case,
            "manifest": digest(encode(manifest)),
            "serial": digest(wire),
            "status": status,
            "reason": reason,
            **details,
        }
    )
