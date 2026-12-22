import hashlib
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import m524 as m
import test_cadence_analysis
from deadlines import cadence
from presentation import components, interval


def row(i, kind="one", phase=10):
    return {
        "index": i,
        "phase": phase,
        "category": kind,
        "step": 1 if kind == "one" else 2,
        "period": 160,
        "window": 0,
        "outstanding": 1,
        "ns": {"remaining": i},
        "metrics": {"spacing": i},
    }


class NativeDeadlines(unittest.TestCase):
    def test_grid(self):
        rows = []
        for i, gap in enumerate((8333000, 8333298, 8333299, 8334000)):
            r = row(i, interval(2, gap, 4166649))
            r["withinFast"] = True
            r["ns"].update(gap=gap, deadlineExcess=gap - 8333298)
            rows.append(r)
        self.assertEqual(
            [r["category"] for r in rows], ["twoPass"] * 2 + ["twoMiss"] * 2
        )
        self.assertEqual(
            [m.verdict(rows, o)["misses"] for o in m.OFFSETS], [4, 4, 4, 2, 1, 0, 0]
        )
        self.assertEqual(m.verdict(rows, 1000)["affected"], [2, 3])

    def test_signed(self):
        fixture = test_cadence_analysis.Diagnostics()
        fixture.setUp()
        data = m.presentation.correlate_presentations(
            fixture.raw, fixture.trace(), "fixture"
        )
        a, b = data["frames"][:2]
        self.assertEqual(sum(components(a, b)), b["P"] - a["P"] - b["period"])
        b["remaining"] += 1
        with self.assertRaisesRegex(ValueError, "component identity"):
            components(a, b)
        fixture.raw["frames"][1]["presentation"] = "missing"
        with self.assertRaisesRegex(ValueError, "feedback"):
            fixture.rows()

    def test_order_and_cadence(self):
        gaps = [{"tick": 1, "delta": 1}]
        self.assertEqual(cadence(gaps)["classification"], "uninterrupted")
        self.assertEqual(
            cadence(gaps + [{"tick": 2, "delta": 2}])["classification"], "mixed"
        )
        fixture = test_cadence_analysis.Diagnostics()
        fixture.setUp()
        trace = fixture.trace()
        next(
            f for f in trace["frames"] if f["tick"] == fixture.raw["frames"][1]["tick"]
        )["updatedNs"] = 0
        with self.assertRaisesRegex(ValueError, "order"):
            m.presentation.correlate_presentations(fixture.raw, trace, "test")

    def test_history(self):
        stamps = [100, 200, 300]
        self.assertIsNone(m.project(stamps, 2, 99, 50)["elapsed"])
        self.assertEqual(m.project(stamps, 2, 200, 50)["headroom"], 50)
        self.assertEqual(m.project(stamps, 1, 201, 50)["headroom"], -51)
        self.assertEqual(m.project(stamps, 2, 199, 50)["outstanding"], 1)
        self.assertEqual(
            m.project(stamps, 2, 199, 50), m.project([100, 500, 600], 2, 199, 50)
        )

    def test_match(self):
        rows = [
            row(0),
            row(1, "twoMiss"),
            row(2),
            row(3, "twoPass"),
            row(4, "twoMiss", None),
        ]
        info, pairs = m.match(rows, False, 16, True, None)
        self.assertEqual([p["control"] for p in pairs], [0, 2])
        self.assertEqual(info["unmatched"], [4])
        rows[0]["phase"] = 12
        info, pairs = m.match(rows, False, 16, True, None)
        self.assertEqual(info["distinct"], 1)
        self.assertFalse(info["contributes"])
        self.assertEqual([p["delta"]["spacing"] for p in pairs], [-1, 1])
        self.assertEqual(m.match(rows, True, 16, True, None)[1][0]["control"], 3)

    def test_strata(self):
        rows = [row(0, phase=9), row(11, "twoMiss")]
        self.assertFalse(m.match(rows, False, 16, True, None)[1])
        self.assertTrue(m.match(rows, False, 8, True, None)[1])
        rows[0]["window"] = 1
        self.assertFalse(m.match(rows, False, 8, True, None)[1])
        self.assertFalse(m.match(rows, False, 8, False, 10)[1])
        self.assertTrue(m.match(rows, False, 8, False, None)[1])

    def test_edges(self):
        rows = [row(i, "twoPass" if i in (0, 4, 17) else "one") for i in range(18)]
        self.assertEqual(m.neighborhoods(rows), {"isolated": [17], "clustered": [0, 4]})
        self.assertEqual(m.recurrence(rows, "twoPass")[3], [1, 2])
        self.assertEqual(rows[0]["neighborhood"], list(range(13)))

    def test_rules(self):
        for sign in (1, -1):
            v = sign * 100000
            p = m.stats([v] * 30)
            p.update(strata={g: m.stats([v] * 6) for g in m.GROUPS}, omit={"01": v})
            variants = {"primary": p, "wide": {"median": v}, "narrow": {"median": v}}
            self.assertEqual(m.consistent(variants), sign)
            for target, key, bad in (
                (variants["wide"], "median", -v),
                (p["omit"], "01", 0),
                (p["strata"]["reader-01/C"], "count", 5),
                (p["strata"]["reader-01/C"], "median", -v),
                (p, "median", v - sign),
                (p, "positive" if sign == 1 else "negative", 25),
            ):
                with patch.dict(target, {key: bad}):
                    self.assertEqual(m.consistent(variants), 0)

    def test_identity(self):
        blob = m.encode({"b": 2, "a": 1})
        self.assertEqual(blob, m.encode({"a": 1, "b": 2}))
        seen = set()
        digest = hashlib.sha256(blob).hexdigest()
        with self.assertRaisesRegex(ValueError, "identity"):
            m.verify_identity(blob + b"x", digest, seen)
        m.verify_identity(blob, digest, seen)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            m.verify_identity(blob, digest, seen)
        with TemporaryDirectory() as tmp, patch.object(m, "BASE", Path(tmp)):
            (Path(tmp) / "existing").mkdir()
            with self.assertRaises(FileExistsError):
                m.run("existing")
            with self.assertRaises(ValueError):
                m.run("../escape")
