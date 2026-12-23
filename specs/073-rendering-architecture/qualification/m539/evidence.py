"""Verify PID provenance before applying the original qualification gates."""

import base64
import re
import subprocess

import m536
from m527 import check, digest, encode
from m537 import AQ, CAP, CASES, UNIT
from m537.evidence import Violation, coverage, protocol, submission


def valid_pid(value):
    return re.fullmatch("[1-9][0-9]{0,6}", value) and 1 < int(value) < 2**22


def assess(case, nonce, wire, manifest):
    check(
        len(wire) <= CAP
        and isinstance(nonce, str)
        and re.fullmatch("[0-9a-f]{32}", nonce),
        "serial bounds",
    )
    header, body = wire.split(b"\n", 1)
    check(
        header == f"{digest(body)}  /run/result".encode() and body.endswith(b"\n"),
        "serial integrity",
    )
    check(all(b == 10 or 32 <= b <= 126 for b in body), "serial encoding")
    lines = body[:-1].decode("ascii").split("\n")
    check(lines.pop(0) == f"M539 {nonce} {case}", "stale or unrelated guest")
    end = lines.pop()
    if end in ("end unsupported", "end drm", "end modules", "end protocol", "end seat"):
        return "blocked", end, {}
    if end in ("end shutdown", "end client", "end withdrawal"):
        raise Violation(end)
    check(end == "end ok" and lines.pop(0) == "fresh", "incomplete guest")
    tag, pid, executable = lines.pop(0).split(" ")
    hl, aq = CASES[case]
    check(
        tag == "compositor" and valid_pid(pid) and executable == f"/{hl}/Hyprland",
        "compositor identity",
    )
    check(
        lines[0] == f"{manifest['files'][executable]}  {executable}", "executable hash"
    )
    mapped = set()
    while lines and not lines[0].startswith("log "):
        sha, path = lines.pop(0).split("  ")
        check(
            path not in mapped and manifest["files"].get(path) == sha, "loaded identity"
        )
        mapped.add(path)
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
    tag, path, payload = lines.pop().split(" ")
    expected = f"/profiles/{nonce}/{pid}{m536.BASE}/{hl}/{UNIT}.gcda"
    check(tag == "profile" and path == expected, "profile origin")
    label, size, *writers = lines.pop().split(" ")
    check(
        label == "writers"
        and size == str(len(writers))
        and len(writers) <= 32
        and all(valid_pid(p) for p in writers)
        and len(set(writers + [pid])) == len(writers) + 1,
        "writer inventory",
    )
    events = protocol(lines)
    counts = coverage(case, base64.b64decode(payload, validate=True), manifest)
    status, reason = submission(case, counts)
    return (
        status,
        reason,
        {
            "events": events,
            "counts": counts,
            "pid": int(pid),
            "executable": executable,
            "profile": path,
            "other_writers": list(map(int, writers)),
        },
    )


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
