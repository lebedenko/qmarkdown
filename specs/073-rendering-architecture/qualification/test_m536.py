"""Offline checks for the boundary between the native adapter and scoring."""

import unittest
from dataclasses import replace
from unittest.mock import patch

import m536 as m
from m533.model import Frame
from m536 import replay


class Native(unittest.TestCase):
    def test_separation(self):
        f = Frame(1)

        def wire(frame):
            return replay.inputs([("group", "name", [frame], [("sync", 1)])])

        self.assertEqual(wire(f), wire(replace(f, result="fail", target=99)))
        self.assertNotEqual(wire(f), wire(replace(f, controller="aux")))

    def test_retry(self):
        steps = list(replay.steps([("sync", 1), ("fenceRetry", 1), ("flip", 1)]))
        self.assertEqual(steps, [("fenceRetry", 1), ("sync", 1), ("flip", 1)])
        self.assertEqual(
            list(replay.steps([("sync", 1), ("syncFail", 1)])), [("syncFail", 1)]
        )

    def errors(self, *records):
        return replay.score([Frame(1)], iter(records))[0]["violations"]

    def test_association(self):
        good = "R 100 presented app/1 1 1 301"
        end = ["T 1 0", "E 1 1 1 0"]
        self.assertFalse(self.errors(good, *end))
        self.assertIn("association", self.errors(good.replace("301", "303"), *end))
        self.assertIn("single terminal", self.errors(good, good, *end))
        self.assertIn("delivery", self.errors("R 100 discarded app/1 1 0 0", *end))

    def test_terminal(self):
        self.assertIn("duplicate terminal", self.errors("T 1 0", "T 1 1", "E 1 1 1 0"))
        for row in ["E 1 0 0 0", "E 0 1 0 0", "E 0 0 0 1"]:
            self.assertIn("submission accounting", self.errors(row))
        with self.assertRaises(ValueError):
            self.errors("R 100 presented app/1 1 0 301")

    def test_pin(self):
        with (
            patch.object(replay, "read", return_value=b"changed"),
            self.assertRaisesRegex(ValueError, "M5.35"),
        ):
            replay.history()

    def test_sources(self):
        self.assertFalse(m.generated("hl/protocols/wayland.xml"))
        self.assertFalse(m.generated("aq/include/aquamarine/backend/DRM.hpp"))
        self.assertFalse(m.generated("hl/src/output/PresentationAttempts.hpp"))
        self.assertTrue(m.generated("hl/protocols/wayland.cpp"))
