"""Offline synthetic observations and optional retained evidence."""

import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch

import m530 as m
from test_m527 import fixture


def synthetic():
    raw = fixture()
    raw["monitors"][0]["vrr"] = False
    card = raw["cards"][0]
    card.update(driver="i915", primary=[226, 1], render=[226, 129])
    card["connectors"][0].update(
        crtc=152, mode=[2560, 1600, 1175045, 2720, 1800, 10, 0]
    )
    raw["cards"].append({"primary": [226, 0], "render": [226, 128], "connectors": []})
    return raw


class Policy(unittest.TestCase):
    def setUp(self):
        self.raw = synthetic()
        self.rows = self.raw["reads"]
        self.first = self.rows[0]
        self.period, self.blank = m.timing(self.raw)

    def run_policy(self):
        return m.diagnose(self.raw, self.rows)

    def test_boundary(self):
        for lead, position, stop in [
            (-101, "before", None),
            (-100, "within", None),
            (0, "within", None),
            (1, "after", None),
            (462960, "after", None),
            (462961, "after", "beyond nominal blanking"),
        ]:
            row = dict(self.first, stamp=self.first["end"] + lead)
            result = m.inspect(row, None, self.period, self.blank)
            self.assertEqual((result["position"], result["stop"]), (position, stop))
        for lead in (400000, 400001):
            row = dict(self.first, stamp=self.first["end"] + lead)
            self.assertEqual(
                m.inspect(row, None, self.period, Fraction(400000))[
                    "blankingCompatible"
                ],
                lead == 400000,
            )

    def test_age(self):
        for stamp in (0, -1, self.first["start"] - int(2 * self.period) - 1):
            self.first["stamp"] = stamp
            self.assertEqual(self.run_policy()["stop"], "invalid timestamp age")

    def test_sequence(self):
        for seq, dt, stop in [
            (0, 0, None),
            (0, 1, "conflicting repeat"),
            (-1, 1, "counter discontinuity"),
            (1, -1, "counter discontinuity"),
            (1, 100, "implausible period"),
        ]:
            row = dict(self.rows[1], sequence=seq, stamp=self.first["stamp"] + dt)
            self.assertEqual(
                m.inspect(row, self.first, self.period, self.blank)["stop"], stop
            )
        self.assertEqual(self.run_policy()["diagnostics"]["reads"][5]["skipped"], 1)
        self.rows[1].update(sequence=0, stamp=self.rows[1]["end"] + 1)
        self.assertEqual(self.run_policy()["stop"], "conflicting repeat")

    def test_preconditions(self):
        card = self.raw["cards"][0]
        mode = card["connectors"][0]["mode"]

        def forbidden():
            self.fail("sampled")
            yield

        for index, value in ((3, 2500), (4, 1600), (5, 16), (5, 32), (6, 2)):
            with self.subTest(index=index, value=value):
                card["connectors"][0]["mode"] = mode.copy()
                card["connectors"][0]["mode"][index] = value
                self.assertTrue(m.diagnose(self.raw, forbidden())["stop"])
        card["connectors"][0]["mode"] = mode
        for obj, key, value in [
            (card, "driver", "other"),
            (card, "monotonic", 0),
            (self.raw["monitors"][0], "vrr", True),
        ]:
            with patch.dict(obj, {key: value}):
                self.assertTrue(m.diagnose(self.raw, forbidden())["stop"])
            with patch.dict(obj):
                del obj[key]
                self.assertTrue(m.diagnose(self.raw, forbidden())["stop"])

    def test_termination(self):
        for changes, issue in [
            ({"active": 0}, "invalid active state"),
            ({"rc": -1, "errno": 13}, "ioctl errno 13"),
            (
                {"end": self.first["deadline"] + 5000000, "duration": 4999950},
                "missed deadline",
            ),
            ({"stamp": self.first["end"] + 462961}, "beyond nominal blanking"),
        ]:

            def stream(changes=changes):
                yield dict(self.first, **changes)
                self.fail("continued")

            result = m.diagnose(self.raw, stream())
            self.assertEqual(result["stop"], issue)
            self.assertEqual(result["classification"], "inconclusive")

    def test_interruption(self):
        def stream():
            yield self.first
            raise InterruptedError

        result = m.diagnose(self.raw, stream())
        self.assertEqual(result["stop"], "InterruptedError")
        self.assertEqual(result["diagnostics"]["distinct"], 1)
        self.assertEqual(
            m.diagnose(self.raw, self.rows[:-1])["classification"], "inconclusive"
        )
        self.raw["failure"] = "timeout"
        self.assertEqual(self.run_policy()["classification"], "inconclusive")

    def test_precision(self):
        self.assertEqual(
            self.run_policy()["classification"], "sub-microsecond information"
        )
        for row in self.rows:
            row["stamp"] -= row["stamp"] % 1000
        self.assertEqual(
            self.run_policy()["classification"], "observed microsecond grid"
        )


@unittest.skipUnless(
    (m.m529.BASE / "capture/observations.json").exists(), "retained M5.29 required"
)
class Evidence(unittest.TestCase):
    def test_original(self):
        _, raw, old = m.audit()
        self.assertEqual(
            old["diagnostics"]["reads"][-1]["anomaly"], "invalid timestamp age"
        )
        new = m.diagnose(raw, raw["reads"])
        self.assertIsNone(new["stop"])
        self.assertEqual(new["classification"], "inconclusive")
        rows = new["diagnostics"]["reads"]
        self.assertEqual(len(rows), 11)
        self.assertEqual(rows[0]["position"], "within")
        self.assertTrue(rows[5]["exitInNominalBlank"])
        self.assertEqual(rows[-1]["lead"], [411365, 401498])
        self.assertTrue(rows[-1]["blankingCompatible"])

    def test_tampering(self):
        for name in (
            "capture/observations.json",
            "readiness/manifest.json",
            "replay/two/report.json",
        ):
            with (
                patch.object(
                    m,
                    "read",
                    lambda path, name=name: (
                        b"changed" if path == m.m529.BASE / name else path.read_bytes()
                    ),
                ),
                self.assertRaisesRegex(ValueError, "historical identity"),
            ):
                m.audit()

    def test_replay(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            m.prepare(root)
            self.assertEqual(m.replay(root, "one"), m.replay(root, "two"))
            with self.assertRaises(FileExistsError):
                m.replay(root, "one")
            (root / "manifest.json").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "prepared identity"):
                m.replay(root, "three")
