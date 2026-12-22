import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import m523
import scheduling as s
from vulkan_trace import Call


class Scheduling(unittest.TestCase):
    def test_sequence(self):
        self.assertIsNone(s.label(1, 255))
        sequences = {
            tuple(s.label(seed, i) for i in range(256, 300)) for seed in range(1, 33)
        }
        self.assertEqual(len(sequences), 32)
        self.assertEqual([s.label(1, i) for i in range(256, 261)], [0, 1, 1, 1, 0])

    def test_decode(self):
        calls = []
        rows = []
        events = []
        for i in range(258):
            t = 1000000 * (i + 1)
            calls.append(Call(i, "QueuePresentKHR", 2, t, t + 20, 0, []))
            events.append(
                {
                    "phase": "warmup",
                    "calls": {"present": i},
                    "at": t,
                    "swap": 12,
                    "tick": i % 2,
                }
            )
            rows.append([i, i, s.label(1, i) or 0, t + 20, t + 20, 0, t - 1, 0])

        def read(arm):
            return s.decode([258, *rows], calls, events, 1, arm)[-1]

        sham = read("A")
        self.assertEqual(sham["swapFromReturn"], -8)
        with self.assertRaises(ValueError):
            read("B")
        rows[-1][3] += 180000
        rows[-1][4] += 180005
        rows[-1][5] = 5
        active = read("B")
        self.assertEqual(active["label"], sham["label"])
        self.assertEqual(
            (active["vulkan"], active["hold"], active["wrapper"]), (20, 180005, 180026)
        )
        with self.assertRaises(ValueError):
            read("A")
        rows[-1][2] = 0
        with self.assertRaises(ValueError):
            read("B")

    def test_boundaries(self):
        self.assertEqual(
            [s.phase(t) for t in (-1, 0, s.LIMIT - 1, s.LIMIT, 10**9)],
            ["warmup", "primary", "primary", "margin", "tail"],
        )
        self.assertEqual(
            [s.ordering(x, 5) for x in (None, -1, 0, 1, 5, 6)],
            ["missing", "before", "returnTie", "during", "releaseTie", "after"],
        )
        self.assertEqual([s.overlap(x, 10, [(4, 9)]) for x in (2, 6, 11)], [5, 3, 0])

    def test_cadence(self):
        records = [
            {
                "label": i % 2,
                "hold": 1,
                "swapFromReturn": 2,
                "requested": 0,
                "vulkan": 3,
                "overshoot": 0,
                "wrapper": 4,
                "swapFromRelease": 1,
            }
            for i in range(6)
        ]
        frames = [
            {"submissionNs": i * 10, "advanceNs": i * 10 - 1, "swapNs": i * 10 + 5}
            for i in range(6)
        ]
        gaps = [
            {
                "renders": [1, 3],
                "timing": {"secondMinusSubmission": 1},
                "kind": "onset",
                "extra": 1,
                "eligible": True,
            },
            {"renders": [3, 4], "timing": {}, "kind": "recovery", "extra": 0},
            {
                "renders": [4, 5],
                "timing": {},
                "kind": "stable",
                "extra": 0,
                "eligible": False,
            },
        ]
        result = s.analyze(
            {"frames": frames, "gaps": gaps, "bounds": {"measurement": 10}}, records
        )["groups"]
        self.assertEqual(result["primary"]["cases"], [0, 1])
        self.assertEqual(result["temporal"]["counts"], [1, 0])
        for k in ("lag1", "lag2", "continuation"):
            self.assertEqual(result[k]["counts"], [0, 1])

    def test_decisions(self):
        def cohort(a, b):
            return [
                {
                    "arm": arm,
                    "separation": 160000,
                    "timing": [{}, {"hold": [190000, 210000]}],
                    "groups": {
                        k: {"pp": a if arm == "A" else b, "adequate": True}
                        for k in ("primary", "temporal", "lag1", "lag2", "continuation")
                    },
                }
                for arm in "AB" * 16
            ]

        self.assertFalse(s.contrast([(1, 1)] * 9 + [(0, 0)] * 10)["adequate"])
        self.assertIsNone(s.direction(dict.fromkeys(range(13), 30)))
        self.assertEqual(s.direction({i: 20 if i < 8 else -20 for i in range(16)}), 0)
        self.assertEqual(
            s.decide(cohort(11, 20))["recommendation"], "intervention integrity"
        )
        for b in (-11, 11):
            d = s.decide(cohort(0, b))["endpoints"]["primary"]
            self.assertEqual(d["effect"], b // 11)
            self.assertEqual(len(d["paired"]["omitted"]), 16)
        rows = cohort(0, 11)
        for p in rows[1::2]:
            p["groups"]["primary"]["pp"] = 0
        self.assertEqual(s.decide(rows)["recommendation"], "cadence history")
        for p in rows[1::2]:
            p["separation"] = 0
        self.assertEqual(s.decide(rows)["recommendation"], "intervention integrity")
        self.assertEqual(
            m523.onset.encode(s.decide(rows)), m523.onset.encode(s.decide(rows))
        )

    def test_calibrated_hold(self):
        event = {
            "serial": 0,
            "markers": [0, 7],
            "at": 0,
            "swap": 10,
            "components": {
                name: {"balance": v, "negative": min(0, v), "outside": max(0, v)}
                for name, v in zip(("early", "nominal", "late"), (7, 3, -1))
            },
        }
        detail = {"warmup": [], "tail": [], "events": [event], "error": 4}
        s.reconcile(
            detail,
            [],
            [{"seq": 0, "requested": 180000, "end": 5, "release": 9}],
            [],
            {},
        )
        self.assertEqual([p["hold"] for p in event["adjusted"].values()], [4, 2, 0])
        self.assertEqual(event["adjusted"]["late"]["balance"], -1)

    def test_no_measured_onsets(self):
        result = m523.historical_comparison(
            [{"phase": "measurement", "kind": "stable"}]
        )
        self.assertEqual(result["total"], 0)
        self.assertEqual(result["pairs"], [])
        self.assertEqual(result["ranks"], {})

    def test_failure(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(m523, "BASE", Path(folder)),
            patch.object(m523, "experiment", side_effect=ValueError("bad")),
        ):
            p = Path(folder) / "raw"
            p.write_text("test")
            seen = set()
            m523.sources.verify(p, m523.digest(p), seen)
            with self.assertRaises(ValueError):
                m523.sources.verify(p, m523.digest(p), seen)
            with self.assertRaises(ValueError):
                m523.capture(Mock(processes=[1]))
            data = json.loads((Path(folder) / "interrupted.json").read_bytes())
            self.assertEqual(data["position"], 2)
            self.assertEqual(data["hashes"]["raw"], m523.digest(p))
            with self.assertRaises(ValueError):
                m523.run("replay", "one")
            with self.assertRaises(ValueError):
                m523.run("capture")
