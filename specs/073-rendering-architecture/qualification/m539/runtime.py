"""Future handoff only. The offline CLI has no capture command."""

import json
import secrets

import m536
from m527 import check, digest, encode, read, safe
from m537 import CAP, CASES, supervise

from . import OUT, command
from .evidence import report
from .image import assemble


def capture(case, approved_digest):
    """Requires separate owner approval of this exact manifest and case."""
    check(case in CASES, "case")
    manifest = assemble()
    check(digest(encode(manifest)) == approved_digest, "approval digest")
    dest = OUT / case
    safe(dest)
    dest.mkdir()
    nonce = secrets.token_hex(16)
    wire = supervise(command(case, nonce))
    m536.save(dest / "serial", wire)
    m536.save(
        dest / "capture.json",
        encode(
            {
                "nonce": nonce,
                "case": case,
                "manifest": approved_digest,
                "serial": digest(wire),
            }
        ),
    )


def replay(case, run, manifest):
    check(case in CASES and run in ("one", "two"), "replay arguments")
    dest = OUT / case
    safe(dest)
    sidecar = read(dest / "capture.json")
    frozen = json.loads(sidecar)
    check(encode(frozen) == sidecar, "noncanonical capture")
    path = dest / "serial"
    check(path.stat().st_size <= CAP, "serial cap")
    data = read(path)
    check(
        frozen
        == {
            "case": case,
            "nonce": frozen["nonce"],
            "manifest": digest(encode(manifest)),
            "serial": digest(data),
        },
        "capture drift",
    )
    result = report(case, frozen["nonce"], data, manifest)
    m536.save(dest / f"{run}.json", result)
    if run == "two":
        check(result == read(dest / "one.json"), "non-deterministic replay")
    print(result.decode().strip())
