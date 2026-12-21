import json
import unittest
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import overhead as o
import test_m513


class Evidence(unittest.TestCase):
    def setUp(self):
        self.e = {"version": 1, "mode": "B", "boundaries": [[0, 0], [1, 1]]}
        self.raw = {
            "experiment": self.e,
            "startup": {"overflow": False, "renders": [{"tick": 0}, {"tick": 1}]},
        }

    def test_associations(self):
        o.instrument(self.raw, "B")
        for pairs in (
            [[1, 1]],
            [[0, 1], [1, 1]],
            [[0, 0], [0, 0]],
            [[False, 0], [1, 1]],
        ):
            self.e["boundaries"] = pairs
            with self.assertRaises(ValueError):
                o.instrument(self.raw, "B")

    def test_mode(self):
        with self.assertRaises(ValueError):
            o.instrument(self.raw, "O")
        self.e.update(mode="O", boundaries=[])
        o.instrument(self.raw, "O")
        self.raw["gpuTiming"] = {}
        for mode in ("O", "B"):
            if mode == "B":
                self.e.update(mode=mode, boundaries=[[0, 0], [1, 1]])
            with self.assertRaisesRegex(ValueError, "state"):
                o.instrument(self.raw, mode)

    def test_full(self):
        self.e["mode"] = "F"
        with self.assertRaisesRegex(ValueError, "state"):
            o.instrument(self.raw, "F")
        fixture = test_m513.Gpu()
        fixture.setUp()
        self.raw.update(gpuTiming=fixture.g, originNs=1000, motionOffsetNs=1)
        s = self.raw["startup"]
        s.update(endNs=100, documentNs=5)
        for f in s["renders"]:
            f["renderStartNs"] = 5
        o.instrument(self.raw, "F")
        for field, value in (
            ("before", []),
            ("queries", []),
            ("after", [["90", 1210, 300000]]),
        ):
            with patch.dict(fixture.g, {field: value}), self.assertRaises(ValueError):
                o.instrument(self.raw, "F")
        s["overflow"] = True
        with self.assertRaisesRegex(ValueError, "overflow"):
            o.instrument(self.raw, "F")

    def test_duplicate(self):
        with TemporaryDirectory() as d:
            p = Path(d) / "capture"
            p.write_text("a\nb\n" + json.dumps({"originNs": 3}))
            for previous in (3, 4):
                with self.assertRaisesRegex(ValueError, "reordered"):
                    o.validate(p, "O", previous)

    def test_manifest(self):
        with (
            TemporaryDirectory() as d,
            patch.object(o.cd, "build"),
            patch.object(o, "digest", return_value="viewer"),
            patch.object(
                o,
                "validate",
                return_value={
                    "origin": 1,
                    "frameCount": 2,
                    "gaps": {"measurement": {}},
                    "sha256": "changed",
                },
            ),
            patch("builtins.print"),
        ):
            root = Path(d)
            for i, m in enumerate(o.ORDER, 1):
                (root / f"{i:02}-{m}.jsonl").touch()
            (root / "manifest.json").write_text(
                json.dumps(
                    {
                        "viewer": "viewer",
                        "binaries": o.cd.BINARIES,
                        "order": o.ORDER,
                        "hashes": ["original"] * 18,
                    }
                )
            )
            with self.assertRaisesRegex(ValueError, "altered"):
                o.session(root, False)

    def test_legacy(self):
        del self.raw["experiment"]
        self.assertEqual(o.gpu.instrumentation(self.raw, False), {})

    @patch.object(o.publication, "reconstruct")
    def test_later_submission(self, _):
        renders = [
            {
                "tick": t,
                "submissionNs": n,
                "syncEndNs": n,
                "renderStartNs": n,
                "swapNs": n,
                "syncStartNs": n,
            }
            for n, t in enumerate([1, 0, 0, 2, 3, 0, 4])
        ]
        s = {"motionNs": 0, "warmupNs": 3, "endNs": 6, "renders": renders}
        windows = o.windows({"startup": s, "frames": [{}, {}]}, None)
        w = windows["measurement"]
        self.assertEqual(
            (w["frames"], w["gaps"], w["extra"], w["rate"]), (2, 2, 2, 100)
        )
        self.assertEqual(w["ns"]["spacing"], [1, 3, 3, 3])
        self.assertIsNone(windows["warmup"]["rate"])
        self.assertEqual(windows["settlement"]["extra"], 1)


class Comparison(unittest.TestCase):
    def test_balance(self):
        self.assertCountEqual(o.BLOCKS, map("".join, permutations("OBF")))
        with self.assertRaises(ValueError):
            o.compare([], "B", "O")

    def test_signed(self):
        rows = []
        for i, m in enumerate(o.ORDER):
            w = {
                "frames": 100 + i,
                "rate": i,
                "transitions": 1,
                "uninterrupted": 1,
                "alternating": 1,
                "ns": {},
            }
            rows.append({"mode": m, "windows": {"measurement": w}})
        s = o.compare(rows, "B", "O")["stats"]["frames"]
        self.assertEqual(s["blocks"], [1, -1, -2, 2, 1, -1])
        self.assertEqual((s["leftFirst"], s["rightFirst"]), (-1, 1))
        self.assertEqual(s["omit"], [-1, 1, 1, -1, -1, 1])
        with self.assertRaises(ValueError):
            o.compare(rows[::-1], "B", "O")

    def test_decisions(self):
        def stats(values):
            return o.sensitivity(values, [True, False] * 3)

        pos = stats([5] * 5 + [0])
        neg = stats([-5] * 5 + [10])
        for v in ([5] * 4 + [0, 0], [4.99] * 6, [0] * 6):
            self.assertEqual(o.direction(stats(v)), 0)
        self.assertEqual(o.verdict(pos, pos), "conflict")
        self.assertEqual(o.verdict(neg, pos), "worse")
        self.assertEqual(o.verdict(pos, neg), "better")
        self.assertEqual(o.direction(dict(pos, omit=[0] * 6)), 0)
        with self.assertRaises(ValueError):
            stats([5] * 5)
