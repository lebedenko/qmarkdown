"""Offline regressions for the coordinated ownership contract."""

import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import m533
import m534
import m535 as m
from m533.explore import Frame, events
from m535.explore import FAULTS, extra, matrix, negotiate, races
from m535.model import CONTRACTS, Client, Notice, run


class Ownership(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = m534.report(m.MANIFEST, json.loads(m533.report(m534.MANIFEST)))
        m.check(m.digest(data) == m.REPORT, "M5.34 pin")
        cls.prior = json.loads(data)
        cls.report = m.compare(cls.prior)
        cls.groups = cls.report["groups"]

    def case(self, group, name, kind="B"):
        return self.groups[group]["cases"][name]["runs"][kind]

    def test_reproduction(self):
        self.assertEqual(
            sum(self.groups[g]["count"] for g in self.prior["groups"]), 466
        )
        for group, old in self.prior["groups"].items():
            for name, case in old["cases"].items():
                self.assertEqual(
                    self.groups[group]["cases"][name]["schedule"], case["schedule"]
                )
                for kind in ("B", "C"):
                    self.assertEqual(
                        m.encode(self.case(group, name, kind)["feedback"]),
                        m.encode(case["runs"]["C"]["feedback"]),
                    )

    def test_selection_and_accounting(self):
        self.assertEqual(self.report["selected"], "B")
        for g, group in self.groups.items():
            for kind in ("B", "C"):
                self.assertFalse(group["violations"][kind], g)
                for case in group["cases"].values():
                    result = case["runs"][kind]
                    keys = [k for k, _ in result["closed"]]
                    self.assertEqual(len(keys), len(set(keys)))
                    self.assertEqual(len(keys), result["accepted"])
            for kind in CONTRACTS:
                for error, witness in group["shortest"][kind].items():
                    lengths = [
                        len(case["schedule"])
                        for case in group["cases"].values()
                        if error in case["runs"][kind]["violations"]
                    ]
                    self.assertEqual(len(witness["schedule"]), min(lengths))
        self.assertEqual(
            [
                g
                for g, s in self.groups.items()
                if g not in FAULTS and s["violations"]["A"]
            ],
            ["contract"],
        )

    def test_displacement(self):
        for kind in CONTRACTS:
            kept = self.case("extensions", "state-preserved", kind)
            lost = self.case("extensions", "state-replaced", kind)
            self.assertNotEqual(kept["visible"], lost["visible"])
            self.assertEqual(kept["feedback"][100][0], "correct")
            self.assertEqual(lost["feedback"][100][0], "discarded")
            self.assertEqual(
                self.case("contract", "failed-rearm", kind)["closed"],
                [(("panel/1", 1, 1), "discard")],
            )

    def test_minimum_signal(self):
        good = self.case("contract", "original-primary", "A")
        bad = self.case("contract", "substituted-primary", "A")
        self.assertEqual(good["visible"], bad["visible"])
        self.assertIn("association", bad["violations"])
        self.assertIn(
            "unretired state", self.case("contract", "no-primary", "A")["violations"]
        )
        for name in ("substituted-primary", "no-primary"):
            self.assertEqual(
                self.case("contract", name)["feedback"][100], ("discarded", None)
            )

    def test_attempts(self):
        for group, name, attempt in (
            ("contract", "max-bpc", 1),
            ("extensions", "fallback-retry", 3),
            ("extensions", "direct-fallback", 2),
        ):
            self.assertEqual(
                self.case(group, name)["closed"], [(("panel/1", 1, attempt), "present")]
            )
        self.assertEqual(self.case("contract", "callback-submit")["accepted"], 2)

    def test_early_and_shutdown(self):
        for name in (
            "shutdown-queued",
            "shutdown-submitted",
            "two-pending",
            "early-cancel",
        ):
            self.assertTrue(
                all(
                    status == "cancel"
                    for _, status in self.case("contract", name)["closed"]
                )
            )
        self.assertEqual(
            self.case("injected", "early-failure")["feedback"][100][0], "discarded"
        )
        self.assertEqual(
            self.case("contract", "before-return")["feedback"][100][0], "correct"
        )

    def test_races(self):
        stats = Counter()
        paths = list(races(stats))
        self.assertEqual(
            {frames[0].result for frames, _ in paths}, {"cancel", "presented"}
        )
        self.assertEqual(stats, self.report["search"])
        self.assertGreater(stats["merged"], 0)

    def test_provisional_rejection(self):
        client = Client("B")
        client.surface("commit", Frame(1))
        client.surface("queue", Frame(1))
        key = client.begin("panel/1")
        notice = Notice("panel/1", 0, None, "present", 301)
        client.receive(notice, 0, key)
        self.assertFalse(client.closed)
        client.resolve(key, False)
        second = client.begin("panel/1")
        client.resolve(second, True)
        for context in (key, None, ("panel/2", 1, 2)):
            client.receive(notice, 0, context)
        self.assertFalse(client.closed)
        client.receive(notice, 1, second)
        client.receive(notice, 1, second)
        self.assertEqual(client.closed, [(second, "present")])

    def test_unretired(self):
        frames, path = extra()["original-primary"]
        sim = run(frames, events(path)[:-1], "B")
        self.assertIn("submission accounting", sim.score(frames)["violations"])

    def test_matrix(self):
        self.assertEqual(
            Counter(matrix().values()),
            {"strict": 2, "historical": 8, "compatibility": 6},
        )
        self.assertEqual(negotiate(True, True, "atomic", 2), "compatibility")
        self.assertEqual(negotiate(True, False, "legacy"), "compatibility")
        self.assertEqual(negotiate(True, True, "wayland"), "compatibility")

    def test_routes(self):
        routes = self.report["routes"]
        self.assertEqual(routes["11-legacy"], ["trackedSync"])
        self.assertEqual(
            routes["11-atomic"], ["trackedAsync", "ENOTSUP", "trackedSync"]
        )
        for pair, steps in routes.items():
            if matrix()[pair] != "strict":
                self.assertEqual(steps, ["commit"])
        self.assertEqual(
            self.case("contract", "legacy-page-flip-failure")["accepted"], 0
        )

    def test_association(self):
        timing = self.report["timing"]
        self.assertTrue(timing["usable"] and timing["shared"] and timing["complete"])
        self.assertEqual(
            [(p["candidateError"], p["error"]) for p in timing["pairs"]],
            [(95, 105), (99, 109)],
        )
        self.assertTrue(
            all(p["preferred"] and p["both"] and p["positive"] for p in timing["pairs"])
        )
        frames, path = extra()["original-primary"]
        sim = run(frames, events(path), "B")
        sim.score(frames)
        with (
            patch.object(m533.m532, "compare") as conversion,
            self.assertRaises(ValueError),
        ):
            m533.association.associate((Frame(1, observers=0),), sim.client.outcomes)
        conversion.assert_not_called()

    def test_replay(self):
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
            with self.assertRaises(ValueError):
                m.replay(root, "../outside")


class Integrity(unittest.TestCase):
    def test_pins(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(m534, "BASE", Path(folder)),
        ):
            (Path(folder) / "manifest.json").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "M5.34 pin"):
                m.history()

    def test_reconstruction(self):
        with (
            patch.object(m, "read", side_effect=[b"a", b"b", b"b"]),
            patch.object(m, "MANIFEST", m.digest(b"a")),
            patch.object(m, "REPORT", m.digest(b"b")),
            patch.object(m534, "verified", return_value=(m.digest(b"a"), {})),
            patch.object(m534, "report", return_value=b"changed"),
            self.assertRaisesRegex(ValueError, "reconstruction"),
        ):
            m.history()
