"""Future M5.43 handoff only. Never called by the offline CLI."""

import json
from unittest.mock import patch

import m537
from m527 import check, digest, encode, read
from m539 import runtime

from . import OUT, prepare
from .evidence import report
from .guest import assemble, command


def validate(case, approved_digest):
    prepare()
    manifest = assemble()
    check(digest(encode(manifest)) == approved_digest, "approval digest")
    for previous in m537.CASES:
        if previous == case:
            break
        path = OUT / previous
        one = read(path / "one.json")
        check(
            one == read(path / "two.json")
            and json.loads(one)["status"] == "passed"
            and json.loads(one)["manifest"] == approved_digest,
            "progression",
        )
    with patch.multiple(
        runtime,
        OUT=OUT,
        assemble=lambda: manifest,
        command=lambda c, n: command(c, n, approved_digest),
        report=report,
    ):
        runtime.capture(case, approved_digest)
        for name in ("one", "two"):
            runtime.replay(case, name, manifest)
        check(
            json.loads(read(OUT / case / "two.json"))["status"] == "passed",
            "stop progression",
        )
