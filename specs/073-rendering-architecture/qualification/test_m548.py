"""Synthetic offline regression tests for M5.48."""

import tempfile
import unittest
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

import m530
import m548 as audit
import test_m532 as fixture
from m527 import digest
from m548 import analysis as a
from m548.lineage import clock, group
from test_m530 import synthetic


class Evidence(unittest.TestCase):
    def test_pins(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            files = {
                "serial": b"serial",
                "capture.json": b'{"nonce":"n"}',
                "one.json": b"{}",
                "two.json": b"{}",
            }
            pins = [digest(x) for x in files.values()][:3]
            for name, data in files.items():
                (path / name).write_bytes(data)
            self.assertEqual(audit.authenticate(path, pins), (b"serial", "n", {}))
            with self.assertRaises(ValueError):
                audit.authenticate(path, pins[::-1])
            for name, data in files.items():
                (path / name).write_bytes(data + b" ")
                with self.assertRaises(ValueError):
                    audit.authenticate(path, pins)
                (path / name).write_bytes(data)
            with self.assertRaises(ValueError):
                audit.authenticate(path / "missing", pins)

    def test_resource_identity(self):
        req = {
            k: {"surface": 3, "commit": 4, "wire": k, "received": [0] * 7}
            for k in (11, 12)
        }
        owners = {
            k: {
                "status": "presented",
                "surface": 3,
                "commit": 4,
                "attempt": 7,
                "flip": 9,
            }
            for k in req
        }
        self.assertEqual(group(req, owners), {(3, 4): [11, 12]})
        for key in ("surface", "commit", "attempt", "flip"):
            with self.assertRaises(ValueError):
                group(req, {11: owners[11], 12: {**owners[12], key: 42}})
        req[12]["wire"] = 11
        with self.assertRaises(ValueError):
            group(req, owners)

    def test_fallback_and_conversion(self):
        for sec in (2, 3):
            stamp = (sec << 32) + 123000
            after = stamp if sec == 3 else 9 << 32
            fields = [stamp, after, 13334400, 0, 13 if sec == 2 else 15]
            self.assertEqual(clock((sec, 123, 0), fields)["substituted"], sec == 2)
            for i in range(5):
                if sec == 2 and i == 1:
                    continue
                bad = fields.copy()
                bad[i] += 1
                with self.assertRaises(ValueError):
                    clock((sec, 123, 0), bad)

    def test_plausibility_independent_of_accuracy(self):
        raw = synthetic()
        row = raw["reads"][0]
        for lead, ok in ((462960, True), (462961, False)):
            r = m530.diagnose(raw, [dict(row, stamp=row["end"] + lead)])
            self.assertEqual(r["stop"] is None, ok)
            self.assertEqual(r["accuracy"], "unresolved")

    def test_bounds(self):
        for name, n in (("preferred", 100), ("both", 148), ("positive", 350)):
            self.assertEqual(
                [a.uncertainty(i)[name] for i in (n - 1, n, n + 1)], [True, True, False]
            )

    def test_epoch(self):
        f, s, p = fixture.F, fixture.S, replace(fixture.P, model="low32")
        rows = [f[0], replace(f[1], sequence=1)]

        def join(feedback=rows, samples=s, proof=p):
            return a.association([0, 2], feedback, samples, proof, fixture.CAL)

        self.assertEqual(join(), "demonstrated")
        for n in (0, fixture.N):
            self.assertEqual(join([rows[0], replace(rows[1], sequence=n)]), "failed")
        self.assertEqual(join(samples=s[::2]), "blocked")
        self.assertEqual(join(rows[:1]), "blocked")
        self.assertEqual(join(proof=replace(p, flips=p.flips * 2)), "failed")

    def test_attribution_is_insufficient(self):
        case = {
            "attribution": "exact",
            "payload": "matched",
            "frames": [{}] * 6,
            "counts": {"presented": 12, "withdrawn": 2, "replaced": 4},
            "completed": {i: {"clock": {"sequence": 0}} for i in range(23)},
        }
        m = a.matrix([case, case], a.projection())
        self.assertEqual(m["guest"]["ownership"]["status"], "demonstrated")
        self.assertEqual(m["guest"]["refresh"]["status"], "blocked")
        self.assertTrue(
            all(x["status"] != "demonstrated" for x in m["native"].values())
        )
        with self.assertRaises(ValueError):
            a.matrix([case, dict(case, frames=[{}] * 12)], a.projection())

    def test_lanes(self):
        self.assertEqual(a.capacity({320: 319}), "unproven")
        self.assertEqual(a.capacity({320: 320}), "blocked")
        self.assertEqual(a.capacity({320: 1}, True), "failed")
        self.assertEqual(a.projection()["rawBytes"], 2047936)
        self.assertGreater(a.projection()["base64Bytes"], 524288)


class Overhead(unittest.TestCase):
    def test_controls(self):
        u = {
            "source": "s",
            "optimization": "O2",
            "dependencies": "d",
            "ownership": "fixed",
            "renderer": "r",
            "workload": "C",
            "coverage": False,
            "probe": "compiled out",
        }
        i = dict(u, probe="bounded")
        self.assertEqual(a.controls(u, None), "blocked")
        self.assertEqual(a.controls(u, i), "demonstrated")
        self.assertEqual(a.controls(dict(u, probe="unmapped"), i), "failed")
        for k in u:
            self.assertEqual(a.controls(u, {**i, k: "changed"}), "failed")

    def setUp(self):
        self.runs = [
            {
                "arm": arm,
                "complete": True,
                "cadence": "uninterrupted",
                "correct": True,
                "equivalent": True,
                "overflow": False,
                "maxGapNs": 100000000,
                "cpu": 1000,
                "frames": 1000,
                "skip": 0,
                "within1.1T": 1,
                "within2T": 1,
                "median": 1,
                "p95": 2,
                "p99": 3,
            }
            for arm in "UI" + "UIIU" * 5
        ]

    def test_exclusion_and_medians(self):
        self.runs[1]["cpu"] = 5000
        for k, limit in a.PAIRED.items():
            base = self.runs[2][k]
            delta = limit * (
                base if k in ("frames", "cpu") else -1 if k.startswith("within") else 1
            )
            for factor, status in ((1, "demonstrated"), (Fraction(11, 10), "failed")):
                runs = [
                    {**r, k: base + factor * delta} if r["arm"] == "I" and j > 1 else r
                    for j, r in enumerate(self.runs)
                ]
                self.assertEqual(a.paired(runs), status, k)

    def test_single_excess(self):
        self.runs[4]["cpu"] = 900
        self.assertEqual(a.paired(self.runs), "demonstrated")
        self.runs[4]["cpu"] = 899
        self.assertEqual(a.paired(self.runs), "failed")

    def test_stops(self):
        self.assertEqual(a.paired(self.runs[:-1]), "blocked")
        for key, value in (
            ("arm", "I"),
            ("cadence", "mixed"),
            ("overflow", True),
            ("correct", False),
            ("equivalent", False),
            ("maxGapNs", 100000001),
        ):
            self.assertEqual(
                a.paired([{**self.runs[0], key: value}, *self.runs[1:]]), "failed"
            )
        self.runs[8].pop("p95")
        self.assertEqual(a.paired(self.runs), "blocked")
