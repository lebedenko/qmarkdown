import unittest
from unittest.mock import patch

import delays
import gpu
import test_cadence_analysis
from presentation import correlate_presentations, interval


class Delays(unittest.TestCase):
    def setUp(self):
        self.fixture = test_cadence_analysis.Diagnostics()
        self.fixture.setUp()

    def data(self):
        return correlate_presentations(
            self.fixture.raw, self.fixture.trace(), "fixture"
        )

    def test_signed_identity_and_edges(self):
        self.assertEqual(interval(2, 8333000, 4166650), "twoPass")
        self.assertEqual(interval(2, 8334000, 4166650), "twoMiss")
        self.assertEqual(interval(3, 12500000, 4166650), "threePlus")
        self.fixture.raw["frames"][1]["refreshNs"] = 11000000
        data = self.data()
        start = data["frames"][1]["submissionNs"] - 1
        result = delays.investigate(data, start)
        a, b = result["intervals"]
        self.assertEqual(a["neighbors"], {"1": 1})
        self.assertEqual(b["neighbors"], {"-1": 2})
        self.assertEqual([w["count"] for w in result["windows"]], [2, 0, 0, 0, 0])
        for r in (a, b):
            n = r["ns"]
            self.assertEqual(
                sum(n[k] for k in ("spacingExcess", "swapChange", "remainingChange")),
                n["gap"] - r["period"],
            )
        self.assertLess(a["ns"]["spacingExcess"], 0)
        self.assertEqual(
            delays.investigate(self.data(), start - 10**9)["windows"][1]["count"], 2
        )
        with self.assertRaises(ValueError):
            delays.investigate(self.data(), start - 5 * 10**9)

    def test_missing(self):
        self.fixture.raw["frames"][1]["presentation"] = "missing"
        with self.assertRaisesRegex(ValueError, "feedback"):
            delays.investigate(self.data(), 0)

    def test_identity(self):
        with (
            patch("pathlib.Path.read_bytes", return_value=b"changed"),
            self.assertRaisesRegex(ValueError, "session identity"),
        ):
            delays.analyze()

    def test_offsets(self):
        rows = [{"step": x} for x in [2, 1, 1, 1, 2, 2]]
        self.assertEqual(
            delays.recurrence(rows, True)[:5], [[1, 2], [0, 1], [0, 1], [1, 1], [1, 1]]
        )
        self.assertEqual(delays.recurrence(rows, False)[3:6], [[1, 1], [0, 0], [0, 0]])

    def test_phase(self):
        r = {"metrics": {}, "outstanding": {"submissionNs": 2}}
        self.assertIsNone(delays.match(r, 160))
        for ns, bin_number in [(9, 0), (10, 1), (159, 15), (160, 0)]:
            r["metrics"]["submissionNsPhase"] = ns
            self.assertEqual(delays.match(r, 160), [2, bin_number])


class Gpu(unittest.TestCase):
    def setUp(self):
        self.frames = [{"tick": 0}, {"tick": 1}]
        wrap = 1 << 36
        self.g = {
            "version": 1,
            "bits": 36,
            "period": 2,
            "extension": "EXT",
            "before": [[str(wrap - 12), 990, 8], [str(wrap - 10), 1000, 2]],
            "after": [["90", 1210, 3]],
            "queries": [
                [0, 0, str(wrap - 5), True, "5", True],
                [1, 1, "40", True, "60", True],
            ],
        }

    def result(self):
        return gpu.convert(self.g, self.frames)

    def test_wrap_and_interpolation(self):
        r = self.result()
        self.assertEqual(r["outcome"], "calibrated")
        self.assertEqual(r["durationNs"], [20, 40])
        self.assertEqual(r["driftNs"], 10)
        self.assertEqual(r["monotonicNs"][1], [1105, 1147])

    def test_relative(self):
        self.g["after"][0][2] = 208333
        self.assertEqual(self.result()["outcome"], "relative only")
        self.g.update(extension="", before=[], after=[])
        self.assertNotIn("monotonicNs", self.result())
        self.assertEqual(self.result()["durationNs"], [20, 40])

    def test_unsupported(self):
        self.g["queries"][1][-1] = False
        self.assertEqual(self.result()["outcome"], "unsupported")
        del self.g["queries"]
        self.g.update(
            extension="", before=[], after=[], bits=0, unsupported="queue or pool"
        )
        self.assertEqual(self.result()["outcome"], "unsupported")

    def test_invalid(self):
        for field, value in [
            ("bits", 0),
            ("bits", 35),
            ("bits", 65),
            ("version", True),
            ("period", 0),
            ("queries", []),
            ("queries", self.g["queries"][:1] * 2),
        ]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                gpu.convert({**self.g, field: value}, self.frames)
        with self.assertRaises(ValueError):
            gpu.convert(self.g, self.frames * 4097)
        self.g["queries"][0][1] = 1
        with self.assertRaisesRegex(ValueError, "association"):
            self.result()

    def test_schedule(self):
        self.assertEqual(
            gpu.SCHEDULE,
            [
                (1, 0),
                (1, 1),
                (1, 1),
                (1, 0),
                (1.25, 1),
                (1.25, 0),
                (1.25, 0),
                (1.25, 1),
            ],
        )

    def test_legacy_and_overflow(self):
        raw = {"startup": {"overflow": False}}
        self.assertEqual(gpu.instrumentation(raw, False), {})
        with self.assertRaisesRegex(ValueError, "state"):
            gpu.instrumentation(raw, True)
        raw["gpuTiming"] = self.g
        with self.assertRaisesRegex(ValueError, "state"):
            gpu.instrumentation(raw, False)
        raw["startup"]["overflow"] = True
        with self.assertRaisesRegex(ValueError, "overflow"):
            gpu.instrumentation(raw, True)

    def test_altered(self):
        self.g["queries"][1][2] = "1"
        self.g["queries"][1][4] = "0"
        with self.assertRaisesRegex(ValueError, "duration"):
            self.result()
