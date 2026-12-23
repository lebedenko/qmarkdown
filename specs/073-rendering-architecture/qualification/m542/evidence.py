"""Validate the outer seal before extracting the original M5.39 evidence."""

import base64
import subprocess
from unittest.mock import patch

import m536
import m537
from m527 import check, digest, encode
from m537 import evidence as original
from m539 import evidence

from . import OUT
from .decode import decode


def bundle(lines, case, manifest):
    check(
        lines.pop(0) == b"manifest " + digest(encode(manifest)).encode(),
        "trace manifest",
    )
    data = {}
    pids = {}
    for line in lines:
        tag, size, owner, binary, sha, encoded = line.split(b" ")
        role = int(size)
        path = "/client" if role in (32, 160) else "/modified/Hyprland"
        check(
            tag == b"trace"
            and role not in data
            and evidence.valid_pid(owner.decode())
            and binary.decode() == manifest["files"][path],
            "writer",
        )
        raw = base64.b64decode(encoded, validate=True)
        check(
            digest(raw).encode() == sha and base64.b64encode(raw) == encoded,
            "lane digest",
        )
        data[role] = raw
        pids[role] = int(owner)
    check(sum(map(len, data.values())) <= 192 * 1024, "trace budget")
    return data, pids


def report(case, nonce, wire, manifest):
    result = {
        "case": case,
        "serial": digest(wire),
        "manifest": digest(encode(manifest)),
    }
    try:
        check(len(wire) <= m537.CAP, "output cap")
        header, body = wire.split(b"\n", 1)
        check(header == f"{digest(body)}  /run/result".encode(), "outer seal")
        base, sep, rest = body.partition(b"\nmanifest ")
        if sep:
            check(rest.endswith(b"\nend ok\n"), "incomplete trailer")
            lines = (b"manifest " + rest.removesuffix(b"\nend ok\n")).split(b"\n")
            data, pids = bundle(lines, case, manifest)
            base += b"\nend ok\n"
            check(
                len(base) + len(header) + 1 <= 240 * 1024
                and len(body)
                - len(base)
                - sum(len(base64.b64encode(v)) for v in data.values())
                <= 16384,
                "framing budget",
            )
        original_wire = f"{digest(base)}  /run/result\n".encode() + base
        with patch.object(m536, "BASE", OUT), patch.object(original, "OUT", OUT):
            status, reason, details = evidence.assess(
                case, nonce, original_wire, manifest
            )
        result.update(details)
        if status == "passed":
            check(
                sep
                and pids.get(2560, details["pid"]) == details["pid"]
                and not {pids[32], pids[160]}
                & {details["pid"], *details["other_writers"]},
                "PID isolation",
            )
            transcript = (
                base.split(b"\nlog ", 1)[1]
                .split(b"\n", 1)[1]
                .split(b"\nwriters ", 1)[0]
                .decode()
                .splitlines()
            )
            verdict = decode(data, pids, case, nonce, transcript)
            result.update(verdict)
            if verdict["payload"] == "mismatch":
                status, reason = "failed", "protocol payload"
    except original.Violation as exc:
        status, reason = "failed", str(exc)
    except (
        ValueError,
        KeyError,
        IndexError,
        TypeError,
        StopIteration,
        subprocess.TimeoutExpired,
    ) as exc:
        status, reason = "insufficiently evidenced", str(exc)[:128]
    return encode(dict(result, status=status, reason=reason))
