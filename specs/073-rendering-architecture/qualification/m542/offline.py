"""Replay immutable, independently recorded fixture lanes."""

import base64
import json
import subprocess
import tempfile
from pathlib import Path
from unittest.mock import patch

import m536
import m537
from m527 import check, digest, encode, read
from m536 import filehash, save
from m537 import evidence

from . import NEW, OLD, OUT, environment
from .decode import HEADER, decode
from .fixture import compile_fixture, record
from .guest import profile


def coverage():
    for root, case in ((OLD, "reference"), (NEW, "queue")):
        note = root / (m537.UNIT + ".gcno")
        raw = read(OUT / "coverage" / str(note.with_suffix(".gcda"))[1:])
        manifest = {
            "inputs": {str(note): filehash(note)},
            "profiles": {root.name: profile(root)},
        }
        check(raw[:16].hex() == manifest["profiles"][root.name], "linked profile")
        # Produce a genuine one-run profile from a private, filtered unit test.

        with tempfile.TemporaryDirectory(dir=OUT) as tmp:
            subprocess.run(
                [root / "hl-out/hyprland_gtests", "--gtest_filter=NoSuchTest542"],
                env=dict(environment(root), GCOV_PREFIX=tmp),
                stdout=subprocess.DEVNULL,
                check=True,
            )
            single = read(Path(tmp) / str(note.with_suffix(".gcda"))[1:])
            with patch.object(m536, "BASE", OUT), patch.object(evidence, "OUT", OUT):
                counts = evidence.coverage(case, single, manifest)
            keys = (
                ["127", "141", "113"]
                if root == OLD
                else [
                    "70",
                    "163",
                    "191",
                    "212",
                    "182",
                    "175",
                    "64",
                    "196",
                    "237",
                    "accepted",
                    "completed",
                    "plain_queue",
                    "tracked_queue",
                ]
            )
            check(all(counts[k] == 0 for k in keys), "idle coverage")
            save(OUT / (root.name + ".gcda"), single)


def fixtures():
    compile_fixture()
    for case in ("sync", "queue"):
        path = OUT / (case + ".json")
        data = record(case)
        pids = {s: HEADER.unpack_from(v)[0] for s, v in data.items()}
        result = decode(data, pids, case, "a" * 32)
        check(result["payload"] == "matched", "fresh fixture")
        if not path.exists():
            save(
                path, encode({s: base64.b64encode(v).decode() for s, v in data.items()})
            )
    replay()


def replay():
    for run in ("one", "two"):
        reports = {}
        for case in ("sync", "queue"):
            raw = read(OUT / (case + ".json"))
            data = {
                int(s): base64.b64decode(v, validate=True)
                for s, v in json.loads(raw).items()
            }
            pids = {s: HEADER.unpack_from(v)[0] for s, v in data.items()}
            result = decode(data, pids, case, "a" * 32)
            check(
                result["payload"] == "matched"
                and result["attribution"] == "exact"
                and sorted(v["status"] for v in result["requests"].values())
                == ["presented"] * 12 + ["replaced"] * 4 + ["withdrawn"] * 2,
                "fixture verdict",
            )
            reports[case] = dict(result, input=digest(raw))
        save(OUT / (run + ".json"), encode(reports))
    check(read(OUT / "one.json") == read(OUT / "two.json"), "independent replay")
