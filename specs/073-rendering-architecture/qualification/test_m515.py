import json
import subprocess
import unittest
from itertools import pairwise, permutations
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import drift as d
import drift_analysis as a
import test_m513


class Evidence(unittest.TestCase):
    def fixture(self, mode):
        fixture = test_m513.Gpu()
        fixture.setUp()
        e = {
            "mode": mode,
            "version": 2,
            "setup": mode in "SF",
            "boundaries": [] if mode == "O" else [[0, 0], [1, 1]],
        }
        raw = {
            "experiment": e,
            "originNs": 1000,
            "motionOffsetNs": 1,
            "startup": {
                "documentNs": 5,
                "endNs": 100,
                "overflow": False,
                "renders": [{"tick": i, "renderStartNs": 5} for i in range(2)],
            },
        }
        if e["setup"]:
            g = fixture.g
            g["before"] = g["before"][1:] * 8
            g["after"] *= 8
            e.update(
                clocks={k: v for k, v in g.items() if k != "queries"},
                **dict.fromkeys(d.TIMES, 1),
            )
            if mode == "F":
                raw["gpuTiming"] = g
        return raw

    def test_modes(self):
        for m in "OBSF":
            r = self.fixture(m)
            d.instrument(r, m)
            with self.assertRaises(ValueError):
                d.instrument(r, "B" if m == "O" else "O")
            with (
                patch.dict(r["experiment"], setup=m not in "SF"),
                self.assertRaises(ValueError),
            ):
                d.instrument(r, m)
            with patch.dict(r["startup"], overflow=True), self.assertRaises(ValueError):
                d.instrument(r, m)
            if m == "F":
                del r["gpuTiming"]
            else:
                r["gpuTiming"] = {}
            with self.assertRaises(ValueError):
                d.instrument(r, m)

    def test_unarmed(self):
        for m in "BSF":
            r = self.fixture(m)
            r["experiment"]["boundaries"].pop(0)
            with self.assertRaises(ValueError):
                d.instrument(r, m)

    def test_clock(self):
        r = self.fixture("S")
        self.assertEqual(d.instrument(r, "S")["driftNs"], 10)
        g = r["experiment"]["clocks"]
        for bad in (
            {"queries": []},
            {"before": []},
            {"after": [["90", 1210, 300000]] * 8},
        ):
            with patch.dict(g, bad), self.assertRaises(ValueError):
                d.instrument(r, "S")

    def test_durations(self):
        t = {
            "compositionNs": 1,
            "swapNs": 2,
            "initial": {"elapsedNs": 3},
            "forward": {"elapsedNs": 8},
            "reverse": {"elapsedNs": 15},
        }
        raw = {"motionOffsetNs": 17, "startup": {"warmupNs": 10}}
        self.assertEqual(
            d.startup(t, raw),
            {
                "composition": 1,
                "swap": 2,
                "forward": 5,
                "reverse": 7,
                "motion": 17,
                "measurement": 27,
            },
        )
        with self.assertRaises(ValueError):
            d.startup(t, dict(raw, motionOffsetNs=14))

    def test_schedule(self):
        self.assertEqual(
            a.BLOCKS, ("OBFS", "BSOF", "SFBO", "FOSB", "FOSB", "SFBO", "BSOF", "OBFS")
        )
        pairs = sorted(permutations("OBSF", 2))
        for blocks in d.SESSIONS:
            self.assertEqual(
                sorted(pair for block in blocks for pair in pairwise(block)), pairs
            )
            for position in zip(*blocks):
                self.assertEqual(set(position), set("OBSF"))
            for x, y in pairs:
                self.assertEqual(sum(b.index(x) < b.index(y) for b in blocks), 2)

    def test_sessions_and_tamper(self):
        with (
            TemporaryDirectory() as root,
            patch.object(d, "BASE", Path(root)),
            patch.object(d.cd, "build"),
            patch.object(
                d, "validate", return_value={"windows": {"measurement": {"frames": 1}}}
            ),
        ):
            viewer = Path(root) / "viewer"
            viewer.write_text("fixture")
            folder = Path(root) / "isolated"
            folder.mkdir()
            scale = d.IDLE
            for n, blocks in enumerate(d.SESSIONS, 1):
                session = folder / str(n)
                session.mkdir()
                for i, m in enumerate("".join(blocks), 1):
                    p = session / f"{i:02}-{m}.jsonl"
                    p.write_text(m)
                    for phase, offset in (("pre", 0), ("post", 5)):
                        d.save(
                            p.with_suffix(f".{phase}.json"),
                            {
                                "uuid": "GPU",
                                "duration": 1,
                                "start": n * 10 * scale + i * 10 + offset,
                            },
                        )
            idle = folder / "idle.json"
            d.save(idle, [11 * scale, 12 * scale])
            with patch.object(d, "VIEWER", viewer), patch("builtins.print"):
                manifest = folder / "manifest.json"
                d.save(
                    manifest,
                    {
                        "viewer": d.o.digest(viewer),
                        "binaries": d.cd.BINARIES,
                        "uuid": "GPU",
                        "hashes": {
                            str(f.relative_to(folder)): d.o.digest(f)
                            for f in folder.rglob("*.json*")
                        },
                    },
                )
                self.assertEqual(d.run(False)[1], scale)
                p.write_text("altered")
                with self.assertRaisesRegex(ValueError, "altered"):
                    d.run(False)
                idle.write_text(json.dumps([11 * scale, 12 * scale - 1]))
                with self.assertRaisesRegex(ValueError, "interval"):
                    d.run(False)


class Telemetry(unittest.TestCase):
    def test_metrics(self):
        line = "NVIDIA GeForce RTX 4080 Laptop GPU, GPU-abc, P0, 1500, 9001, 1, 40, [Not Supported]"
        r = d.parse_gpu(line)
        self.assertEqual(r["clocks.gr"], 1500)
        self.assertIn("unavailable", r["power.draw"])
        with self.assertRaises(ValueError):
            d.parse_gpu(line.replace("4080", "4090"))

    def test_timeout(self):
        with (
            patch(
                "subprocess.run", side_effect=subprocess.TimeoutExpired("nvidia-smi", 5)
            ) as run,
            self.assertRaises(subprocess.TimeoutExpired),
        ):
            d.snapshot()
        self.assertEqual(run.call_args.kwargs["timeout"], 5)

    def test_regression(self):
        r = {"cpu": [2] * 8, "pressure": {"some_total": 10}}
        self.assertEqual(d.delta(r, dict(r, cpu=[3] * 8))["busyPercent"], 75)
        for b in (dict(r, cpu=[1] * 8), dict(r, pressure={"some_total": 9})):
            with self.assertRaises(ValueError):
                d.delta(r, b)


class Analysis(unittest.TestCase):
    def summary(self, v):
        return a.sensitivity(v, [True, False] * 4)

    def test_thresholds(self):
        yes = self.summary([5] * 7 + [0])
        self.assertEqual(yes["omit"], [5] * 8)
        self.assertEqual(a.direction(yes), 1)
        self.assertEqual(a.verdict(yes, yes), "conflict")
        for values in ([6] * 4 + [-6] * 4, [6] * 4 + [4] * 4, [6] * 6 + [0, 0]):
            self.assertEqual(a.direction(self.summary(values)), 0)
        self.assertTrue(self.summary([6, -2] * 4)["orderReversal"])
        self.assertTrue(self.summary([6] * 4 + [-2] * 4)["sessionReversal"])
        self.assertEqual(a.verdict(yes, self.summary([0] * 8)), "better")
        yes["omit"][1] = 0
        self.assertEqual(a.direction(yes), 0)

    def test_matching_and_order(self):
        rows = []
        for i, block in enumerate(a.BLOCKS, 1):
            for mode in block:
                window = {
                    "frames": i * (95 if mode == "B" else 100),
                    "rate": 0,
                    "extra": 0,
                    "transitions": 0,
                    "uninterrupted": 0,
                    "alternating": 0,
                    "ns": {"render": [i] * 4},
                }
                rows.append(
                    {"mode": mode, "windows": {"measurement": window}, "startupNs": {}}
                )
        result = a.compare(rows, "B", "O")
        self.assertEqual(result["stats"]["percent"]["blocks"], [-5] * 8)
        self.assertEqual(result["stats"]["frames"]["median"], -22.5)
        self.assertEqual(result["outcome"], "worse")
        rows[0], rows[1] = rows[1], rows[0]
        with self.assertRaisesRegex(ValueError, "schedule"):
            a.compare(rows, "B", "O")

    def test_ties(self):
        rows = [{"x": 1, "y": 1}, {"x": 2, "y": 1}, {}, {"x": 3, "y": 2}]
        result = a.spearman(rows, "x", "y")
        self.assertEqual(result["n"], 3)
        self.assertAlmostEqual(result["rho"], 0.75**0.5)
        self.assertEqual(a.spearman(rows[:2], "x", "y")["reason"], "constant")
        self.assertIsNone(a.spearman(rows, "x", "missing")["rho"])
