import hashlib
import unittest
from fractions import Fraction
from itertools import pairwise, product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import m525 as m
import m525_precision as p
import m525_protocol as w


class Precision(unittest.TestCase):
    def test_exhaustive(self):
        for errors in product(range(-3, 4), repeat=3):

            def misses(xs, errors=errors):
                return sum(e + b - a > 0 for e, (a, b) in zip(errors, pairwise(xs)))

            outcomes = [misses(xs) for xs in product(range(-1, 2), repeat=4)]
            for maximize, expected in enumerate((min(outcomes), max(outcomes))):
                n, xs = p.extremum(errors, -1, 1, maximize)
                self.assertEqual((n, misses(xs)), (expected, expected))
                self.assertEqual((n, xs), p.extremum(errors, -1, 1, maximize))
                self.assertTrue(all(-1 <= x <= 1 for x in xs))

    def test_shared(self):
        self.assertEqual(p.extremum([2, 2], -1, 1)[0], 1)
        self.assertEqual(p.extremum([0, 0], 0, 1), (0, [0, 0, 0]))
        self.assertEqual(p.radius([702], 0), 351)
        self.assertEqual(p.radius([702, 702], 0), None)
        self.assertEqual(p.radius([1000], 0), 500)
        self.assertIsNone(p.radius([0], -1))

    def test_equality_and_order(self):
        rows = [{"gap": 20000, "deadlineExcess": 0}]
        limits, _ = p.bounds(rows, [0, 20000], 10000, False)
        self.assertEqual(rows[0]["exact"][-1], "within")
        self.assertEqual(rows[0]["nearest"], [19001, 20999, "ambiguous"])
        self.assertEqual(limits["nearest"]["maximum"], 1)
        with self.assertRaises(ValueError):
            p.bounds(rows, [1, 0], 10000, False)

    def test_clocks(self):
        q = list(range(5))
        for t in (4000, 4001):
            fits = p.fits([7 + x * t for x in q], q, 4000)
            self.assertEqual(fits["affine"], (t, 7))
            self.assertEqual(fits["endpoint"], (t, 7))
        jitter = p.fits([0, 4001, 8000, 12000, 16000], q, 4000)
        self.assertEqual(jitter["affine"][0], Fraction(39999, 10))
        stamps = [(x * 4250) // 1000 * 1000 for x in q]
        self.assertEqual(p.fits(stamps, q, 4250)["endpoint"][0], 4250)
        self.assertEqual(p.stats([x % 1000 for x in stamps])["absolute"], ["0"] * 4)
        self.assertEqual(p.stats([-4, 1, 0, 9])["absolute"], ["1", "9", "9", "9"])

    def test_provenance(self):
        t = 4166649
        first = {
            "sequence": 1,
            "presentedNs": 1000000,
            "presentation": "presented",
            "refreshNs": t,
            "syncOutputProxyId": 4,
            "presentationFlags": 7,
        }
        frames = [
            dict(first, sequence=i + 2, presentedNs=2100000000 + i * 4167000)
            for i in range(2)
        ]
        raw = {
            "first": first,
            "frames": frames,
            "originNs": 1000000,
            "motionOffsetNs": 0,
            "startup": {"motionNs": 0},
            "sustained": {"elapsedNs": 8000000000},
            "monotonic": True,
        }
        frames[-1]["presentedNs"] = 7000000000
        with self.assertRaisesRegex(ValueError, "feedback provenance"):
            frames[0]["presentedNs"] += 1
            p.analyze(raw, {}, False)
        frames[0]["presentedNs"] -= 1
        frames[1]["presentation"] = "discarded"
        with self.assertRaisesRegex(ValueError, "feedback provenance"):
            p.analyze(raw, {}, False)

    def test_pairs(self):
        rows = [
            {"step": x, "gap": 10 * x, "window": i // 4}
            for i, x in enumerate([1, 1, 1, 2, 1, 1])
        ]
        result = p.comparisons(rows, 10)
        self.assertEqual(result["windows"][0]["pairs"]["n"], 2)
        self.assertEqual(result["matched"], 1)
        self.assertEqual(result["difference"], "0")


BIND = [
    'wl_registry#1.bind(36, "wp_presentation", 1, new id [unknown]#5)',
    'wl_registry#1.bind(36, "wp_presentation", 2, new id [unknown]#6)',
    "wp_presentation#5.clock_id(1)",
    "wp_presentation#6.clock_id(1)",
]


def exchange(i):
    lines = [
        "wp_presentation#5.feedback(wl_surface#2, new id wp_presentation_feedback#8)",
        "wp_presentation#6.feedback(wl_surface#2, new id wp_presentation_feedback#9)",
        "wl_surface#2.attach(wl_buffer#3, 0, 0)",
        "wl_surface#2.commit()",
        "wl_surface#2.commit()",
    ]
    for proxy in (9, 8):
        prefix = f"wp_presentation_feedback#{proxy}."
        lines.extend([prefix + "sync_output(wl_output#4)"] * 2)
        lines.append(prefix + f"presented(0, 1, {i * 4000000}, 4166649, 0, {i}, 7)")
    return lines


class Protocol(unittest.TestCase):
    def test_lifetimes(self):
        cs = w.parse(BIND + exchange(1) + exchange(2) + exchange(3), 2)
        stored = [dict(c["feedback"][0], presentation="presented") for c in cs[::2]]
        raw = {
            "first": stored[0],
            "frames": stored[1:],
            "requests": [8] * 3,
            "observerId": 5,
        }
        result = w.reconcile(cs, raw)
        self.assertEqual(result["ordinary"]["missing"], 1)
        self.assertEqual(result["withoutAttachment"], 3)
        self.assertEqual(result["compared"], 3)
        cs[0]["feedback"][1]["sequence"] += 1
        with self.assertRaises(ValueError):
            w.reconcile(cs, raw)
        with self.assertRaises(ValueError):
            w.parse(BIND + exchange(1)[:1] * 2, 2)
        lines = BIND + exchange(1)[:-1] + ["wp_presentation_feedback#8.discarded()"]
        with self.assertRaises(ValueError):
            w.reconcile(w.parse(lines, 2), raw)

    def test_wrap(self):
        a = w.decode("0,1,0,10000,1,4294967295,7")
        b = w.decode("0,1,10000,10000,2,0,7")
        self.assertEqual(b["sequence"] - a["sequence"], 1)
        for delta, expected in [
            (-1001, [0, 0]),
            (-1000, [0, 1]),
            (0, [0, 1]),
            (1000, [0, 1]),
            (1001, [1, 1]),
        ]:
            self.assertEqual(
                w.timing(a, b, b["presentedNs"] + delta)["excluded"], expected
            )
        with self.assertRaises(ValueError):
            w.timing(b, a, 0)
        with self.assertRaises(ValueError):
            w.flags(16, 2)


class Decision(unittest.TestCase):
    def test_omission(self):
        ps = [
            {
                "group": g,
                "models": {k: {"deviation": "500"} for k in ("affine", "endpoint")},
            }
            for g in m.m524.GROUPS
            for _ in range(4)
        ]
        self.assertTrue(m.clock_rule(ps)["material"])
        for i in (0, 4, 8):
            ps[i]["models"]["affine"]["deviation"] = "-1"
        self.assertEqual(m.direction(ps, "affine")["direction"], 1)
        self.assertFalse(m.clock_rule(ps)["material"])

    def test_precedence(self):
        traces = [
            {
                "mode": "uninterrupted",
                "session": i,
                "skip": {"timed": 8, "late": 6},
                "ordinary": {"timed": 10, "late": 1},
            }
            for i in range(3)
        ]
        self.assertEqual(m.timer_rule(traces[:2]), "inconclusive")
        self.assertEqual(m.timer_rule(traces), "candidate")
        traces[0]["skip"]["late"] = 5
        self.assertEqual(m.timer_rule(traces), "unsupported")
        for args, word in [
            ((False, "candidate", True, True, True), "integrity"),
            ((True, "candidate", True, True, True), "commit"),
            ((True, "unsupported", True, True, True), "calibration"),
            ((True, "inconclusive", False, True, True), "precision"),
            ((True, "unsupported", False, False, True), "GPU"),
            ((True, "unsupported", False, False, False), "defer"),
        ]:
            self.assertIn(word, m.recommend(*args))

    def test_identity(self):
        digest = hashlib.sha256(b"a").hexdigest()
        for blob, seen in [(b"a", {digest}), (b"b", set())]:
            with self.assertRaises(ValueError):
                m.verify_identity(blob, digest, seen)
        with TemporaryDirectory() as d, patch.object(m, "BASE", Path(d)):
            for name in ("../a", "/tmp", "a/b", ".", ""):
                with self.assertRaises(ValueError):
                    m.run(name)
            m.save(Path(d), "one", {"x": 1, "y": 2})
            m.save(Path(d), "two", {"y": 2, "x": 1})
            self.assertEqual(
                (Path(d) / "one.json.gz").read_bytes(),
                (Path(d) / "two.json.gz").read_bytes(),
            )
            (Path(d) / "existing").mkdir()
            with self.assertRaises(FileExistsError):
                m.run("existing")
