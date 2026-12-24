"""One manually selected M5.47 case inside the M5.46 namespace."""

import json
import os
import socket
from contextlib import contextmanager
from shutil import disk_usage
from unittest.mock import patch

import m545
from m527 import check, read
from m539 import runtime
from m542.guest import profile
from m546 import NEW, OLD, OUT
from m546.evidence import report
from m546.guest import command

PIN = "3f4436040476f2a7b867c6f1aa9fd1e2980745959681fea2d4cbf7930cc20b36"
IMAGE = "dba87c1bb51ecba6573a0676a43f2401117eaaf68679c673186545d7dd8f1d64"


@contextmanager
def configured():
    with patch.multiple(
        m545, OUT=OUT, PIN=PIN, IMAGE=IMAGE, command=command, report=report
    ):
        yield


def review(case, manifest):
    with configured():
        m545.review(case, manifest)
    if case == "queue":
        result = json.loads(read(OUT / case / "one.json"))
        check(
            any(
                r["status"] == "presented"
                and r.get("path") == "queued"
                and r.get("flip")
                for r in result["requests"].values()
            ),
            "missing worker completion",
        )


def preflight(case):
    check(
        not any(
            k in os.environ
            for k in ("DISPLAY", "WAYLAND_DISPLAY", "HYPRLAND_INSTANCE_SIGNATURE")
        )
        and socket.if_nameindex() == [(1, "lo")],
        "isolation",
    )
    check(disk_usage(OUT).free >= 8 * 1024**2, "capture space")
    with configured():
        manifest = m545.preflight(case)
    for root in OLD, NEW:
        check(profile(root) == manifest["profiles"][root.name], "linked profile")
    return manifest


def validate(case):
    manifest = preflight(case)
    with patch.multiple(
        runtime,
        OUT=OUT,
        assemble=lambda: manifest,
        command=lambda c, n: command(c, n, PIN),
        report=report,
    ):
        runtime.capture(case, PIN)
        for name in ("one", "two"):
            runtime.replay(case, name, manifest)
    review(case, manifest)
