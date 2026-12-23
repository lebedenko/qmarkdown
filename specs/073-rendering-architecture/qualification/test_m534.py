"""Regression tests for M5.34 ownership boundaries."""

import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import m533
import m534 as m
from m534.explore import POLICIES, Frame, events, extensions, faults, run
from m534.model import Policy


class Ownership(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prior = json.loads(m533.report(m.MANIFEST))
        cls.results = m.compare(cls.prior)
        cls.groups = cls.results["groups"]

    def test_history(self):
        self.assertEqual(
            sum(self.groups[g]["count"] for g in self.prior["groups"]), 438
        )
        for group, old in self.prior["groups"].items():
            new = self.groups[group]["cases"]
            self.assertEqual(old["cases"].keys(), new.keys())
            for name, case in old["cases"].items():
                self.assertEqual(case["schedule"], new[name]["schedule"])
        self.assertEqual(
            self.results["reproduced"]["bounded"]["existing"]["association"], 147
        )
        self.assertEqual(
            self.results["reproduced"]["bounded"]["minimal"]["association"], 12
        )

    def test_controls_and_selection(self):
        self.assertEqual(self.results["selected"], "C")
        self.assertEqual(self.results["outputs"], {"states": 52, "merged": 33})
        for group in self.groups.values():
            self.assertFalse(group["violations"]["C"])
            for case in group["cases"].values():
                self.assertFalse(case["runs"]["C"]["violations"])
        self.assertFalse(self.results["serializationControl"]["run"]["violations"])

    def test_indistinguishable(self):
        cases = self.groups["extensions"]["cases"]
        keep = cases["state-preserved"]["runs"]
        drop = cases["state-replaced"]["runs"]
        for kind in ("A", "B"):
            self.assertEqual(keep[kind]["visible"], drop[kind]["visible"])
            self.assertEqual(
                keep[kind]["feedback"][100][1] is None,
                drop[kind]["feedback"][100][1] is None,
            )
        self.assertEqual(
            drop["A"]["feedback"][100][1][-1], keep["A"]["feedback"][100][1][-1]
        )
        self.assertIn("association", drop["A"]["violations"])
        self.assertIn("delivery", keep["B"]["violations"])
        self.assertEqual(keep["C"]["feedback"][100][0], "correct")
        self.assertEqual(drop["C"]["feedback"][100][0], "discarded")

    def test_minimal_witnesses(self):
        for group in self.groups.values():
            for kind in POLICIES:
                best = group["shortest"][kind]
                self.assertEqual(best.keys(), group["violations"][kind].keys())
                for error, record in best.items():
                    paths = [
                        c["schedule"]
                        for c in group["cases"].values()
                        if error in c["runs"][kind]["violations"]
                    ]
                    self.assertIn(record["schedule"], paths)
                    self.assertEqual(len(record["schedule"]), min(map(len, paths)))

    def test_cookie_scope(self):
        p = Policy("C")
        p.draw("panel/1")
        serial = p.accept("panel/1", 0)
        for out, public, cookie in (
            ("panel/2", 0, serial),
            ("panel/1", 0, None),
            ("panel/1", 42, serial),
            ("panel/1", 0, serial + 1),
        ):
            self.assertEqual(p.terminal(out, public, cookie, True), ([], False))
        self.assertEqual(p.terminal("panel/1", 0, serial, True), ([serial], True))
        self.assertEqual(p.terminal("panel/1", 0, serial, True), ([], False))

    def test_no_consumption_on_injection(self):
        for frames, text in faults().values():
            path = events(text)
            sim = run(frames, path[:-1], "C")
            target = frames[path[-1][1] - 1]
            self.assertEqual(set(sim.queued), {r for r, _ in target.requests()})
            self.assertTrue(sim.policy.submitted)

    def test_serial_survives_retries(self):
        for name in ("direct-fallback", "fallback-retry", "deferred-failure"):
            frames, text = extensions()[name]
            sim = run(frames, events(text), "C")
            self.assertEqual(sim.policy.serial, len(frames))
            self.assertEqual(len(sim.cookies), len(frames))
        sim = run((Frame(1, buffer=8),), events("commit1 queue1 directFail1"), "C")
        with self.assertRaisesRegex(ValueError, "fallback content"):
            sim.step("compose", Frame(2, buffer=9))

    def test_staging_and_teardown(self):
        frames, text = extensions()["stage-chain"]
        sim = run(frames, events(text)[:6], "C")
        self.assertEqual(sim.outcomes[100][1][-1], 301)
        self.assertIn(200, sim.queued)
        self.assertTrue(sim.policy.drawn)
        for name in (
            "staged-removal",
            "direct-abandoned",
            "cursor-only",
            "silent-invalidation",
        ):
            cases = self.groups["extensions"]["cases"]
            self.assertIn(
                ("discarded", None), cases[name]["runs"]["C"]["feedback"].values()
            )

    def test_lifetime(self):
        for name, (frames, text) in extensions().items():
            if name.startswith("destroy-"):
                sim = run(frames, events(text), "C")
                expected = "presented" if name == "destroy-after" else "destroyed"
                self.assertEqual(sim.outcomes[frames[-1].number * 100][0], expected)

    def test_timing(self):
        timing = self.results["timing"]
        self.assertTrue(timing["usable"] and timing["shared"] and timing["complete"])
        self.assertEqual([p["candidateError"] for p in timing["pairs"]], [95, 99])
        self.assertEqual([p["error"] for p in timing["pairs"]], [105, 109])
        self.assertTrue(
            all(p["preferred"] and p["both"] and p["positive"] for p in timing["pairs"])
        )
        frames = (Frame(1), Frame(2))
        rows = run(
            frames, events("commit1 queue1 sync1 flip1 commit2 queue2 sync2 flip2"), "C"
        ).outcomes
        with (
            patch.object(m533.m532, "compare") as conversion,
            self.assertRaisesRegex(ValueError, "unproven commit"),
        ):
            m533.association.associate(
                (replace(frames[0], observers=0), frames[1]), rows
            )
        conversion.assert_not_called()

    def test_deterministic_replay(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(m, "history", return_value=({}, self.prior)),
        ):
            root = Path(folder)
            m.prepare(root)
            self.assertEqual(m.replay(root, "one"), m.replay(root, "two"))
            with self.assertRaises(FileExistsError):
                m.replay(root, "one")
            with (
                patch.object(m, "definitions", return_value={}),
                self.assertRaisesRegex(ValueError, "prepared identity"),
            ):
                m.verified(root)
            (root / "manifest.json").write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "prepared identity"):
                m.verified(root)


class Evidence(unittest.TestCase):
    def test_historical_checks(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(m533, "BASE", Path(folder)),
        ):
            (Path(folder) / "manifest.json").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "M5.33 pin"):
                m.history()
        with (
            patch.object(m, "read", side_effect=[b"x", b"y", b"y"]),
            patch.object(m, "MANIFEST", m.digest(b"x")),
            patch.object(m, "REPORT", m.digest(b"y")),
            patch.object(m533, "verified", return_value=m.digest(b"x")),
            patch.object(m533, "report", return_value=b"changed"),
            self.assertRaisesRegex(ValueError, "reconstruction"),
        ):
            m.history()

    def test_paths(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "replay").symlink_to(root)
            (root / "manifest.json").symlink_to(root / "absent")
            for name in ("../one", "one", "/tmp"):
                with self.assertRaises(ValueError):
                    m.replay(root, name)
            with self.assertRaises(ValueError):
                m.verified(root)
