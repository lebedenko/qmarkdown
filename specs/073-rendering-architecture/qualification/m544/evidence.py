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

RAW, ENCODED, FRAMING, EXISTING = (n * 1024 for n in (192, 256, 16, 240))


def budgets(raw, encoded, framing, existing, combined):
    for name, size, limit in (
        ("raw", raw, RAW),
        ("encoded", encoded, ENCODED),
        ("framing", framing, FRAMING),
        ("existing", existing, EXISTING),
        ("combined", combined, m537.CAP),
    ):
        check(0 <= size <= limit, name + " budget")


def bundle(lines, case, manifest):
    roles = (32, 160) if case == "reference" else (32, 160, 2560)
    check(
        len(lines) == len(roles) + 2
        and lines[0] == b"manifest " + digest(encode(manifest)).encode(),
        "trace manifest",
    )
    label, encoded = lines[-1].split(b" ")
    check(label == b"payload544" and len(encoded) <= ENCODED, "encoded budget")
    raw = base64.b64decode(encoded, validate=True)
    check(len(raw) <= RAW and base64.b64encode(raw) == encoded, "canonical payload")
    data, pids = {}, {}
    for role, line in zip(roles, lines[1:-1], strict=True):
        tag, size, owner, length, binary, sha = line.split(b" ")
        path = "/modified/Hyprland" if role == 2560 else "/client"
        n = (role + (320 if role == 2560 else 0)) * 64
        check(
            tag == b"writer544"
            and size == str(role).encode()
            and length == str(n).encode()
            and evidence.valid_pid(owner.decode())
            and int(owner) not in pids.values()
            and binary.decode() == manifest["files"][path],
            "writer",
        )
        chunk, raw = raw[:n], raw[n:]
        check(len(chunk) == n and digest(chunk).encode() == sha, "writer digest")
        data[role], pids[role] = chunk, int(owner)
    check(not raw, "extra payload")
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
            encoded = len(lines[-1]) - len(b"payload544 ")
            budgets(
                sum(map(len, data.values())),
                encoded,
                len(body) - len(base) - encoded,
                len(base) + len(header) + 1,
                len(wire),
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
