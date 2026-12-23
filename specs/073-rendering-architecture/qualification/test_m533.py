"""Synthetic presentation queue regressions. No display or device access."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import m533 as m
from m533.explore import MODELS, Frame, events, execute, focused


class QueueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = m.explore.explore()
        cls.groups = cls.report["groups"]

    def test_bound_and_shortest(self):
        group = self.groups["bounded"]
        self.assertEqual(group["count"], 7 + 49 + 343 + 12)
        self.assertGreater(self.report["exploration"]["merged"], 0)
        self.assertEqual(group["violations"]["existing"]["association"], 147)
        self.assertEqual(group["violations"]["minimal"]["association"], 12)
        for group in self.groups.values():
            for model in MODELS:
                for error, example in group["shortest"][model].items():
                    paths = [
                        c["schedule"]
                        for c in group["cases"].values()
                        if error in c["models"][model]["violations"]
                    ]
                    self.assertIn(example["schedule"], paths)
                    self.assertEqual(len(example["schedule"]), min(map(len, paths)))

    def test_strict(self):
        self.assertEqual(self.report["selected"], "strict")
        for group in self.groups.values():
            self.assertFalse(group["violations"]["strict"])

    def test_failure_then_recovery(self):
        for cause in ("fail", "cancel", "syncFail"):
            runs = self.groups["bounded"]["cases"][cause + "/sync#0"]["models"]
            self.assertEqual(
                runs["existing"]["feedback"][100],
                (
                    "incorrect",
                    (("app/1", 1), ("panel/1", "crtc/1", 2), ("crtc/1", 202), 302),
                ),
            )
            for model in ("minimal", "strict"):
                self.assertEqual(runs[model]["feedback"][100], ("discarded", None))
                self.assertEqual(runs[model]["feedback"][200][0], "correct")

    def test_staged_before_sync_completion(self):
        frames, path = focused()["late-render"]
        for model in MODELS:
            q = execute(frames, events(path)[:6], model)
            if model == "strict":
                self.assertIn(200, q.queued)
                self.assertNotIn(200, q.outcomes)
            else:
                self.assertEqual(q.outcomes[200][1][-1], 301)
            with self.assertRaisesRegex(ValueError, "busy"):
                execute(
                    focused()["serialized"][0],
                    events("commit1 queue1 async1 commit2 stage2"),
                    model,
                )

    def test_no_overlap(self):
        frames, _ = focused()["serialized"]
        for model in MODELS:
            for result in ("", "ready1 "):
                with self.assertRaisesRegex(ValueError, "busy"):
                    execute(
                        frames,
                        events("commit1 queue1 async1 commit2 " + result + "queue2"),
                        model,
                    )

    def test_early_and_duplicate(self):
        frames, path = focused()["duplicates"]
        for model in MODELS:
            early = execute(frames, events(path)[:4], model)
            self.assertFalse(early.outcomes)
            self.assertTrue(early.pending)
            full = execute(frames, events(path), model)
            self.assertEqual(full.log.count("stale flip"), 2)
            self.assertEqual([v[1][-1] for v in full.outcomes.values()], [301, 302])

    def test_zero_requires_lifetime(self):
        cases = self.groups["focused"]["cases"]
        self.assertEqual(
            {name for name, c in cases.items() if c["models"]["minimal"]["violations"]},
            {"cursor", "repeat", "controller", "late-render"},
        )
        for name in ("repeat", "cursor"):
            runs = cases[name]["models"]
            self.assertEqual(runs["minimal"]["feedback"][200][1][-1], 303)
            self.assertEqual(runs["strict"]["feedback"][200], ("discarded", None))

    def test_adversarial(self):
        cases = self.groups["adversarial"]["cases"]
        self.assertIn(
            "stable ownership",
            cases["populated-tag"]["models"]["existing"]["violations"],
        )
        self.assertIn(
            "unrelated completion", cases["wildcard"]["models"]["minimal"]["violations"]
        )
        self.assertNotIn(
            "stable ownership", self.groups["bounded"]["violations"]["existing"]
        )

    def test_terminal_and_observer_checks(self):
        frames = (Frame(1, observers=2),)
        q = execute(frames, events("commit1 queue1"), "strict")
        self.assertIn("accounting", q.assess(frames)["violations"])
        q.finish(100, "discarded")
        q.finish(100, "destroyed")
        self.assertTrue(
            {"single terminal", "observers"} <= set(q.assess(frames)["violations"])
        )

    def test_witness_gate(self):
        with patch.object(m.m532, "compare", wraps=m.m532.compare) as compare:
            result = m.association.audit()
            compare.assert_called_once()
        good = result["verified"]
        self.assertTrue(good["shared"] and good["usable"] and good["complete"])
        self.assertEqual([p["candidateError"] for p in good["pairs"]], [95, 99])
        self.assertEqual([p["error"] for p in good["pairs"]], [105, 109])
        errors = result["rejected"]
        for name in ("observer 100", "observer 101", "wrong commit"):
            self.assertEqual(errors[name], "unproven commit")
        self.assertEqual(errors["stale generation"], "feedback identity")
        for name in ("missing", "zero alone"):
            self.assertIn("ownership", errors[name])


class EvidenceTests(unittest.TestCase):
    def test_pins_and_reconstruction(self):
        with (
            patch.object(m.m532, "pinned", return_value=b"") as pinned,
            patch.object(m.m532, "verified", return_value={}),
        ):
            with self.assertRaisesRegex(ValueError, "reconstruction"):
                m.history()
            self.assertEqual(
                [call.args[1] for call in pinned.call_args_list],
                [m.MANIFEST, m.REPORT, m.REPORT],
            )
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(m.m532, "BASE", Path(folder)),
        ):
            (Path(folder) / "manifest.json").write_bytes(b"tampered")
            with self.assertRaisesRegex(ValueError, "historical identity"):
                m.history()

    def test_unsafe_paths(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "replay").symlink_to(root)
            for name in ("../one", "one", "/tmp"):
                with self.assertRaises(ValueError):
                    m.replay(root, name)
            (root / "manifest.json").symlink_to(root / "missing")
            with self.assertRaises(ValueError):
                m.verified(root)

    def test_replay_and_tamper(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(m, "history", return_value={}),
        ):
            root = Path(folder)
            m.prepare(root)
            self.assertEqual(m.replay(root, "one"), m.replay(root, "two"))
            with self.assertRaises(FileExistsError):
                m.prepare(root)
            with (
                patch.object(m, "SOURCES", {}),
                self.assertRaisesRegex(ValueError, "prepared identity"),
            ):
                m.verified(root)
            (root / "manifest.json").write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "prepared identity"):
                m.verified(root)
