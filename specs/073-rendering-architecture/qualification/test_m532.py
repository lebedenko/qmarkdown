"""Offline regression cases for M5.32."""

import tempfile
import unittest
from dataclasses import replace
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch

import m532 as m

N = m.WORD - 1
E = m.Epoch("run", "eDP-1", "card1/152", "fixed", "surface#1/g1")
CAL = m.pairing.Calibration("mono", 0, 0, Fraction(1), 0, Fraction(0), 0)
S = [
    m.Sample(
        E,
        N + i,
        1000450 + 4000001 * i,
        1001000 + 4000000 * i,
        1001100 + 4000000 * i,
        100,
    )
    for i in range(3)
]
F = [
    m.Feedback(E, i, i + 1, i + 10, N + i, m.project(S[i].ns)["floor"], 7, 999)
    for i in (0, 2)
]
P = m.Evidence(E, "direct64", (N, N + 2), ((0, 1, 10, N), (2, 3, 12, N + 2)))


def join(feedback=F, samples=S, proof=P, cal=CAL, **kwargs):
    return m.associate([0, 2], feedback, samples, proof, cal, **kwargs)


class Association(unittest.TestCase):
    def test_direct(self):
        r = join(F[::-1], S[::-1])
        self.assertTrue(r["usable"] and r["shared"])
        self.assertEqual([p["sequence"] for p in r["pairs"]], [N, N + 2])
        self.assertEqual(r["extra"][0]["sequence"], N + 1)
        self.assertEqual(r["conversion"]["models"]["floor"]["matches"], 2)
        with self.assertRaises(ValueError):
            join(independent=True)

    def test_projection(self):
        low = [replace(f, sequence=f.sequence % m.WORD) for f in F]
        proof = replace(P, model="low32")
        self.assertTrue(join(low, proof=proof)["usable"])
        with self.assertRaises(ValueError):
            join(proof=proof)
        with self.assertRaises(ValueError):
            join(low, proof=replace(proof, window=(N, N + m.WORD)))
        for seq in (0, None, -1, m.LIMIT):
            with self.assertRaises(ValueError):
                join([replace(F[0], sequence=seq), F[1]])

    def test_translation(self):
        fs = [replace(f, sequence=f.sequence - 50) for f in F]
        anchors = ((N - 50, N), (N - 48, N + 2))
        proof = replace(P, model="translation", anchors=anchors)
        self.assertEqual(join(fs, proof=proof)["offset"], 50)
        for bad in (
            P,
            replace(P, model="unknown"),
            replace(proof, anchors=()),
            replace(proof, anchors=(anchors[0], (N - 49, N + 2))),
            replace(P, anchors=anchors),
        ):
            with self.assertRaises(ValueError):
                join(fs, proof=bad)

    def test_untagged_queue(self):
        # A different flip can consume a monitor-only entry. Even a perfect
        # timestamp fit cannot substitute for the independently witnessed ID.
        for flips in ((), (P.flips[0], (2, 3, 12, N + 1)), P.flips + (P.flips[1],)):
            with self.assertRaises(ValueError):
                join(proof=replace(P, flips=flips))
        for field in ("frame", "commit", "request", "sequence"):
            with self.assertRaises(ValueError):
                join([F[0], replace(F[1], **{field: getattr(F[0], field)})])

    def test_epoch(self):
        for field in ("capture", "mode", "surface", "controller", "output"):
            changed = replace(E, **{field: "new"})
            with self.assertRaises(ValueError):
                join([F[0], replace(F[1], epoch=changed)])
            with self.assertRaises(ValueError):
                join(samples=[S[0], replace(S[1], epoch=changed), S[2]])
        with self.assertRaises(ValueError):
            join(samples=[replace(S[0], clock="other")])

    def test_reads(self):
        repeat = replace(S[0], start=S[0].end + 1, end=S[0].end + 2, error=149)
        r = join(samples=S + [repeat])
        self.assertEqual(len(r["samples"]), 4)
        self.assertEqual(r["pairs"][0]["candidateError"], 149)
        for bad in (
            replace(repeat, ns=repeat.ns + 1),
            replace(repeat, start=repeat.end + 1),
            replace(repeat, start=S[2].end + 1, end=S[2].end + 2),
            replace(repeat, sequence=0),
        ):
            with self.assertRaises(ValueError):
                join(samples=S + [bad])
        self.assertFalse(join(samples=S[::2])["usable"])
        self.assertEqual(join(samples=S[1:])["missingFrames"], [0])
        self.assertEqual(join(samples=S[1:2])["missingFrames"], [0, 2])

    def test_missing(self):
        self.assertEqual(join(F[:1])["missingFrames"], [2])
        for state in ("pending", "discarded", "unread"):
            r = join([F[0], replace(F[1], status=state, sequence=None)])
            self.assertFalse(r["usable"])
            self.assertEqual(r["unavailable"][0]["status"], state)
        r = join([F[0], replace(F[1], flags=5)])
        self.assertFalse(r["usable"])
        self.assertEqual(r["conversion"]["fallbackCandidates"], [2])

    def test_bounds(self):
        for error in (100, 101, 148, 149, 350, 351):
            p = join(samples=[replace(s, error=error) for s in S])["pairs"][0]
            self.assertEqual(
                (p["preferred"], p["both"], p["positive"]),
                (error <= 100, error <= 148, error <= 350),
            )
        cal = replace(
            CAL,
            target=10,
            rate=Fraction(1000001, 1000000),
            rate_error=Fraction(1, 1000000),
            mapping=4,
            error=2,
        )
        p = join(cal=cal)["pairs"][0]
        self.assertEqual(p["error"], 1107)
        self.assertEqual(Fraction(p["residual"]), 460 + Fraction(S[0].ns, 1000000))

    def test_conversion(self):
        for model in ("direct", "nearest", "floor", "nearest100ThenNearest"):
            rows = [
                (i, n, m.project(n)[model], 7)
                for i, n in enumerate((1449, 1450, 1500, 1980))
            ]
            r = m.compare(rows)
            self.assertEqual(r["models"][model]["matches"], 4)
            self.assertIn(["floor", "floorThenNearest"], r["equivalent"])
            self.assertEqual(len(r["equivalent"]), 4)
        r = m.compare([(1, 1000, 1000, 7), (2, 2000, 2010, 7)])
        self.assertEqual(len(r["equivalent"]), 1)
        self.assertEqual(r["unexplained"], [2])
        self.assertEqual(r["models"]["direct"]["residualNs"], {"0": 1, "10": 1})


class Replay(unittest.TestCase):
    def test_tampering(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "manifest.json"
            path.write_bytes(b"changed")
            with (
                patch.object(m.m531, "BASE", root),
                self.assertRaisesRegex(ValueError, "historical identity"),
            ):
                m.native()
            link = root / "link"
            link.symlink_to(root)
            with self.assertRaises(ValueError):
                m.prepare(link)
            with self.assertRaises(ValueError):
                m.replay(root, "../one")

    def test_destinations(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(m, "audit", return_value=(b"identity", {"test": 1})),
        ):
            root = Path(tmp)
            m.prepare(root)
            self.assertEqual(m.replay(root, "one"), m.replay(root, "two"))
            with self.assertRaises(FileExistsError):
                m.replay(root, "one")
            (root / "manifest.json").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                m.verified(root)
