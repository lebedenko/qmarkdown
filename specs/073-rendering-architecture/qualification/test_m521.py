import tempfile
import unittest
from pathlib import Path

import onset
import onset_sources
import publication
import vulkan_analysis
from test_publication import evidence
from updates import classify


class Onset(unittest.TestCase):
    def test_runs(self):
        gaps = [
            {"delta": d, "phase": "warmup" if i < 2 else "measurement"}
            for i, d in enumerate([2, 2, 1, 1, 3, 2, 1])
        ]
        onset.classify(gaps)
        self.assertEqual(
            [g["kind"] for g in gaps],
            [
                "initial",
                "continuation",
                "recovery",
                "stable",
                "onset",
                "continuation",
                "recovery",
            ],
        )
        self.assertEqual(gaps[4]["extra"], 2)
        self.assertEqual(gaps[5]["runLengthSoFar"], 2)
        self.assertEqual(gaps[2]["phase"], "measurement")
        self.assertEqual(gaps[0]["window"], [0, 7])
        self.assertEqual(gaps[-1]["window"], [0, 7])
        with self.assertRaises(ValueError):
            onset.classify([{"delta": 0}])

    def test_pending_and_cutoff(self):
        gui = [
            [1, "setter", 1, True],
            [2, "early", 1, True],
            [3, "delivery", 0, False],
            [4, "opportunity", 1, False],
            [5, "publication", 2, False],
            [6, "surfaceReturn", 2, True],
            [7, "delivery", 0, False],
            [7, "publication", 3, False],
            [8, "surfaceReturn", 3, True],
        ]
        a = {"syncStartNs": 4, "syncEndNs": 5, "submissionNs": 6, "swapNs": 8}
        b = {"advanceNs": 9}
        row = onset.delivery(gui, a, b, True)
        self.assertTrue(row["signals"]["pending"] and row["eligible"])
        self.assertFalse(row["signals"]["beforeSubmit"] or row["signals"]["multiple"])
        self.assertEqual(row["deliveries"][1], [3, 2, 1, -1, -2])
        self.assertEqual(classify(gui, 1, 2)["attribution"], "inconclusive")
        self.assertIsNone(onset.delivery(gui, a, b, False)["eligible"])
        for bad in [gui[:2], gui[::-1]]:
            with self.assertRaises(ValueError):
                onset.delivery(bad, a, b, True)

    def test_publication(self):
        failures = {}
        _, counts, _ = publication.reconstruct(
            evidence(), "coalesced", failures=failures
        )
        self.assertEqual(
            [counts[k] for k in ("defer", "replace", "fallback")], [1, 1, 1]
        )
        first, second, third = failures.values()
        self.assertIn("continuity", first)
        self.assertEqual(second + third, [])
        self.assertEqual(
            [onset.content(2, n) for n in (None, 1, 2, 3)],
            ["ambiguous", "ambiguous", "repeat", "advance"],
        )

    def test_timing(self):
        event = {
            "at": 10,
            "swap": 4,
            "markers": [11, 14],
            "residual": 0,
            "lead": 1,
            "execution": 3,
            "linked": {"present": [1, 5]},
        }
        event["components"] = vulkan_analysis.account(event, [], 1, 1)
        g = {
            "spacing": 10,
            "phase": "measurement",
            "extra": 0,
            "deliveries": [[0] * 5, [0, 0, 3, 0, 0]],
            "timing": {},
        }
        end = dict(event, gap={"spacing": 10, "extra": 0})
        onset.join(g, {0: event, 1: end}, 0, 1, None)
        self.assertEqual(g["timing"]["presentEndMinusSecond"], 2)
        self.assertEqual(g["timing"]["left.late.negative"], -1)
        self.assertEqual(g["timing"]["left.early.outside"], 1)
        g["spacing"] += 1
        with self.assertRaises(ValueError):
            onset.join(g, {1: end}, 0, 1, None)

    def test_matching(self):
        def gap(kind, eligible, x):
            return {
                "phase": "warmup",
                "kind": kind,
                "eligible": eligible,
                "signals": {"early": True},
                "outcomes": {},
                "timing": {"x": x},
                "intervening": [],
            }

        result = onset.summarize(
            [
                gap("onset", True, 9),
                gap("stable", False, 100),
                gap("stable", True, 5),
                gap("continuation", True, 6),
            ]
        )
        self.assertEqual(result["warmup/onset/True"]["delta"]["x"], 4)
        self.assertEqual(result["warmup/continuation/True"]["controls"], 0)
        self.assertEqual(
            onset.encode(result), onset.encode(dict(reversed(result.items())))
        )

    def test_observer_difference_and_omission(self):
        processes = []
        for arm, x in (("A", 1), ("A", 2), ("A", 9), ("B", 7)):
            item = {"hits": {}, "count": 1, "ranks": {"lead": [x] * 4}}
            processes.append(
                {"group": "m520/1/" + arm, "strata": {"warmup/onset/True": item}}
            )
        sessions = onset.aggregate(processes)
        a = sessions["m520/1/A/warmup/onset/True"]["lead"]
        self.assertEqual(a["omissionRange"], [1, 2])
        self.assertEqual(
            onset.differences(sessions)["m520/1/B/warmup/onset/True"]["lead"], 5
        )

    def test_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "trace"
            path.write_bytes(b"data")
            digest = onset_sources.overhead.digest(path)
            seen = set()
            onset_sources.verify(path, digest, seen)
            with self.assertRaises(ValueError):
                onset_sources.verify(path, digest, seen)
            path.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                onset_sources.verify(path, digest, set())
