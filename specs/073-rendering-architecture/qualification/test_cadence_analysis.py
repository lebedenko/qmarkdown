import unittest

import test_updates
from cadence_analysis import intervals, profiles, signals, transitions
from presentation import correlate_presentations
from updates import timeline


class Diagnostics(unittest.TestCase):
    def setUp(self):
        fixture = test_updates.Updates()
        fixture.setUp()
        self.raw = fixture.raw
        self.raw["originNs"] = 1
        for f, seq, p in zip(
            self.raw["frames"], [1, 3, 4], [260000000, 270000000, 1260000000]
        ):
            f.update(
                presentation="presented", sequence=seq, presentedNs=p, refreshNs=5000000
            )

    def trace(self):
        return timeline(
            self.raw, {"reverse": 50, "measurement": 250001000, "end": 1250001000}
        )

    def rows(self):
        return intervals(correlate_presentations(self.raw, self.trace(), "test"))

    def test_feedback(self):
        a, b = self.rows()
        self.assertEqual(a["category"], "twoPass")
        self.assertEqual(a["nextStep"], 1)
        self.assertEqual(a["neighbors"], {"1": 1})
        self.assertEqual(b["neighbors"], {"-1": 2})
        self.assertEqual(b["nextStep"], "edge")
        self.assertEqual(a["context"], [0, 1, 2])
        m = a["metrics"]
        self.assertEqual(m["submissionNsFromPrevious"], 906)
        self.assertEqual(m["swapNsFromPrevious"], 907)
        self.assertEqual(
            m["submissionExcess"] + m["swapChange"] + m["remainingChange"], 5000000
        )
        self.raw["frames"][1]["presentedNs"] += 1
        self.assertEqual(profiles(self.rows())["twoMiss"]["count"], 1)
        self.raw["frames"][1]["presentation"] = "discarded"
        with self.assertRaisesRegex(ValueError, "incomplete feedback"):
            self.rows()

    def test_extra(self):
        for generation, content in [(2, "newer"), (1, "repeat")]:
            self.raw["updateTrace"]["generations"][2] = [generation] * 5
            window = transitions(self.trace())["window"]
            self.assertEqual(window["tick"], 1)
            extra = window["renders"][1]
            self.assertNotIn("P", extra)
            self.assertEqual(extra["evidence"]["content"], content)
            self.assertIn("publication", extra["evidence"]["candidates"])

    def test_cadence(self):
        trace = self.trace()
        ticks = [f for f in trace["frames"] if f["tick"]]
        for start in (1, 4, 7):
            frames = []
            for f in ticks:
                frames.append(dict(f, serial=len(frames)))
                if f["tick"] >= start:
                    frames.append({"tick": 0, "serial": len(frames)})
            result = transitions(dict(trace, frames=frames))
            if start == 7:
                self.assertIsNone(result["window"])
            else:
                self.assertEqual(result["window"]["tick"], start)
                self.assertEqual(result["counts"]["continuing"]["total"], 6 - start)

    def test_ordering(self):
        events = [
            [1, "setter", 1, True],
            [2, "publication", 1, True],
            [3, "delivery", 0, False],
            [4, "publication", 2, False],
            [5, "surfaceReturn", 2, True],
            [6, "delivery", 0, False],
        ]
        flags = signals(events, {"submissionNs": 6, "swapNs": 7, "returnNs": 8})
        for key in (
            "priorPublication",
            "publicationBeforeSecond",
            "setterPending",
            "raisedBeforeSubmission",
        ):
            self.assertIn(key, flags)
        with self.assertRaisesRegex(ValueError, "missing delivery"):
            signals(events[:2], {})

    def test_competing_pending_requests(self):
        events = self.raw["updateTrace"]["events"]
        i = next(i for i, e in enumerate(events) if e[0] == 1010)
        events[i:i] = [[1009, "alignment", 1, True], [1009, "surfaceReturn", 1, True]]
        trace = self.trace()
        extra = transitions(trace)["window"]["renders"][1]["evidence"]
        self.assertEqual(extra["candidates"], ["alignment", "publication"])
        self.assertEqual(extra["attribution"], "inconclusive")
        self.assertEqual(extra["pendingRaisedBy"], ["publication"])
