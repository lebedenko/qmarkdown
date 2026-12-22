import unittest
from dataclasses import replace
from fractions import Fraction
from itertools import pairwise, product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import m526 as m
import m526_pairing as p


class Precision(unittest.TestCase):
    def test_equality(self):
        for e, first in ((0, 1), (-298, 150), (702, 351), (1001, None)):

            def verdict(r, e=e):
                return m.solve([e], 0, r)["verdict"]

            self.assertEqual(verdict(0), "fail" if e > 0 else "pass")
            self.assertEqual(m.first_change(verdict), first)

    def test_joint(self):
        for errors in product(range(-2, 3), repeat=3):
            possible = [
                sum(e + b - a > 0 for e, (a, b) in zip(errors, pairwise(w)))
                for w in product(range(-1, 2), repeat=4)
            ]
            result = m.solve(errors, 1, 1)
            self.assertEqual(
                (result["min"], result["max"]), (min(possible), max(possible))
            )
            self.assertEqual(result, m.solve(errors, 1, 1))

    def test_precedence(self):
        for i, expected in enumerate(
            (
                "resolve measurement defect",
                "independent timing pilot",
                "timestamp provenance pilot",
                "bounded read-only capability preflight",
                "document physical requirements and defer",
                "robust failures and GPU timing feasibility",
            )
        ):
            self.assertEqual(
                m.recommend(i > 0, i <= 1, i <= 2, i <= 3, i <= 4), expected
            )

    def test_output(self):
        with TemporaryDirectory() as tmp, patch.object(m, "BASE", Path(tmp)):
            for name in ("../bad", "a/b", "", "."):
                with self.assertRaises(ValueError):
                    m.run(name)
            (m.BASE / "taken").mkdir()
            with self.assertRaises(FileExistsError):
                m.run("taken")
            with self.assertRaises(FileNotFoundError):
                m.history(m.BASE)
            (m.BASE / "summary.json").write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "raw identity"):
                m.history(m.BASE)
            with self.assertRaisesRegex(ValueError, "duplicate"):
                m.verify_identity(b"", m.PIN, {m.PIN})


class Pairing(unittest.TestCase):
    def setUp(self):
        self.a = p.Observation(0, "mono", "panel", 0, 7, 1, "kms")
        self.b = p.Observation(2, "other", "panel", 9, 7, 2, "sensor")
        self.cal = p.Calibration("other", 1, 100, Fraction(3, 2), 4, Fraction(1, 3), 5)

    def test_clock(self):
        match = p.pair([self.a], [self.b], self.cal, 16, True)["pairs"][0]
        self.assertEqual((match["residual"], match["error"]), ("203/2", 14))
        with self.assertRaises(ValueError):
            replace(self.cal, rate_error=2).convert(self.b)

    def test_conflicts(self):
        for obs in (
            [self.b, self.b],
            [replace(self.b, frame=None)],
            [replace(self.b, output="x")],
            [replace(self.b, clock="mono")],
            [replace(self.b, source="kms")],
            [self.b, replace(self.b, sequence=10)],
        ):
            with self.assertRaises(ValueError):
                p.pair([self.a], obs, self.cal, 16, True)
        with self.assertRaisesRegex(ValueError, "ambiguous mapping"):
            p.pair(
                [self.a, replace(self.a, frame=8, sequence=1)],
                [self.b, replace(self.b, frame=8, sequence=11)],
                self.cal,
                16,
            )

    def test_wrap(self):
        self.assertEqual(p.extend([self.a], 15, 17, 16)[0].sequence, 16)
        for start, stop in ((0, 16), (2, 5)):
            with self.assertRaises(ValueError):
                p.extend([self.a], start, stop, 16)

    def test_quantization(self):
        self.assertEqual(
            [p.quantize(n, True) for n in (499, 500, 999)], [0, 1000, 1000]
        )
        self.assertEqual(p.quantize(999, False), 0)
        self.assertEqual(p.quantize(p.quantize(999, False) + 501, True), 1000)

    def test_synthetic(self):
        data = p.validate()
        self.assertEqual(m.encode(data), m.encode(p.validate()))
        self.assertEqual(data["missing"]["result"]["missing"][0]["frame"], 13)
        self.assertEqual(len(data["round"]["result"]["extra"]), 2)
        self.assertTrue(data["truncate"]["result"]["shared"])
        self.assertFalse(data["independent"]["result"]["shared"])
