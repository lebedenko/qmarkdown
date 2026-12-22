import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import m522
import onset
import recurrence as r
import vulkan_analysis


def gap(lead, kind="stable"):
    return {
        "kind": kind,
        "phase": "measurement",
        "eligible": True,
        "elapsed": 0,
        "present": [2, 12],
        "timing": {"lead": lead, "secondMinusSubmission": 9},
    }


class Recurrence(unittest.TestCase):
    def test_matching(self):
        gaps = [gap(1), gap(10001), gap(1, "onset"), gap(10001)]

        def find(first=False):
            return r.nearest(gaps, 2, "stable", 10000, first)

        self.assertEqual(find(), 1)
        self.assertEqual(find(True), 0)
        gaps[1] = gap(10002)
        self.assertEqual(find(), 3)
        gaps[3] = gap(10000)
        gaps[3]["eligible"] = False
        gaps[0] = gap(-1)
        self.assertIsNone(find())
        gaps[0] = gap(0)
        self.assertIsNone(find())
        gaps[0] = gap(2)
        gaps[3] = gap(1, "onset")
        result = r.compare(gaps)[r.PRIMARY]
        self.assertEqual((result["matched"], result["controls"]), (2, 1))
        self.assertEqual(result["nonpositive"], [2, 3])
        self.assertEqual(onset.encode(result), onset.encode(r.compare(gaps)[r.PRIMARY]))

    def test_cutoffs(self):
        a, b = gap(-3, "onset"), gap(-1)
        for cut, state, x in [
            (1, "later", 0),
            (2, "entryTie", 0),
            (9, "active", 7),
            (12, "returnTie", 10),
            (14, "completed", 10),
        ]:
            a["timing"]["secondMinusSubmission"] = cut
            p = r.pair([a, b], 0, 1)
            self.assertEqual(
                (p["state"], p["primary"], p["symmetric"]), (state, x - 10, 0)
            )
        a["present"] = None
        self.assertNotIn("primary", r.pair([a, b], 0, 1))

    def test_offsets(self):
        g = gap(-3)
        g.update(renders=[0, 1], deliveries=[[0, 0, -2], [0, 0, 9]])
        g["timing"].update({"left.linked.present": 10, "presentEndMinusSecond": 3})
        trace = {
            "gaps": [g],
            "frames": [{}, {"submissionNs": 20}],
            "bounds": {"measurement": 10},
        }
        event = {
            "serial": 0,
            "linked": {"present": [2, 12]},
            "at": 10,
            "swap": 4,
            "residual": 0,
            "markers": [11, 14],
        }
        detail = {"events": [event], "warmup": [], "tail": []}
        r.annotate(trace, detail)
        t = g["timing"]
        self.assertEqual((t["riseMinusEntry"], t["delivery1MinusReturn"]), (1, -14))
        parts = vulkan_analysis.account(event, [], 1, 1)
        self.assertEqual(
            [parts[k]["balance"] for k in ("early", "nominal", "late")], [1, 0, -1]
        )
        t["presentEndMinusSecond"] = 2
        with self.assertRaises(ValueError):
            r.annotate(trace, detail)

    def test_decision(self):
        rows = [
            {
                "position": i,
                "order": "AB",
                "matches": {
                    r.PRIMARY: {
                        "matched": 5,
                        "controls": 3,
                        "ranks": {"primary": [1], "symmetric": [1]},
                    }
                },
            }
            for i in range(2, 33, 2)
        ]
        metrics = {
            "rate": {"effect": False},
            "framesPercent": {"effect": False},
            "gpu": {"flag": None},
            "quarter": {"flag": None},
        }

        def decide():
            return r.decide(rows, metrics)

        self.assertTrue(decide()["recurrence"])
        metrics["gpu"]["flag"] = "suppression"
        self.assertEqual(decide()["interference"], ["gpu"])
        for i in [0, 1]:
            rows[i]["matches"][r.PRIMARY]["ranks"]["primary"] = [0]
        self.assertTrue(decide()["recurrence"])
        self.assertEqual(len(decide()["groups"][r.PRIMARY]["omissions"]), 16)
        rows[2]["matches"][r.PRIMARY]["ranks"]["primary"] = [-1]
        self.assertFalse(decide()["recurrence"])
        for row in rows[:3]:
            row["matches"][r.PRIMARY]["controls"] = 2
        self.assertFalse(decide()["recurrence"])

    def test_stop(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(m522, "BASE", Path(tmp) / "run"),
            patch.object(m522, "experiment", side_effect=KeyboardInterrupt),
        ):
            with self.assertRaises(KeyboardInterrupt):
                m522.capture(type("Layer", (), {"processes": [{}]}))
            self.assertIn(
                b'"position":2', (m522.BASE / "interrupted.json").read_bytes()
            )
            with self.assertRaises(FileExistsError):
                m522.capture(None)
            with self.assertRaises(ValueError):
                m522.run("replay", "one")
