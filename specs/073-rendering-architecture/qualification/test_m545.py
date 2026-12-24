"""Test M5.45 progression without launching a guest."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import m545
from m527 import digest, encode


class Progression(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.enterContext(patch.object(m545, "OUT", self.root))
        self.report = self.enterContext(patch.object(m545, "report"))

    def record(self, case, **changes):
        folder = self.root / case
        folder.mkdir(exist_ok=True)
        wire = b"fixture"
        (folder / "serial").write_bytes(wire)
        side = {
            "nonce": "a" * 32,
            "case": case,
            "manifest": m545.PIN,
            "serial": digest(wire),
        }
        (folder / "capture.json").write_bytes(encode(side))
        result = {
            "status": "passed",
            "reason": case,
            "attribution": "unproven",
            "payload": "unproven",
            "timestamp_accuracy": "unproven",
            **changes,
        }
        self.report.return_value = encode(result)
        for name in ("one.json", "two.json"):
            (folder / name).write_bytes(encode(result))

    def test_control_integrity(self):
        for name in ("serial", "capture.json", "one.json", "two.json"):
            self.record("reference")
            m545.review("reference", {})
            with (self.root / "reference" / name).open("ab") as stream:
                stream.write(b" ")
            with self.subTest(name=name), self.assertRaises(ValueError):
                m545.review("reference", {})

    def test_stop_on_nonpass_or_wrong_verdict(self):
        for changes in (
            {"status": "blocked"},
            {"attribution": "exact"},
            {"timestamp_accuracy": "proven"},
        ):
            self.record("fallback", **changes)
            with self.assertRaises(ValueError):
                m545.review("fallback", {})

    def test_complete_queue(self):
        statuses = ["presented"] * 12 + ["withdrawn"] * 2 + ["replaced"] * 4
        requests = {str(i): {"status": s} for i, s in enumerate(statuses)}

        def record():
            self.record(
                "queue", attribution="exact", payload="matched", requests=requests
            )

        record()
        with self.assertRaisesRegex(ValueError, "worker path"):
            m545.review("queue", {})
        requests["0"]["path"] = "queued"
        record()
        m545.review("queue", {})
        del requests["12"]
        record()
        with self.assertRaisesRegex(ValueError, "workload"):
            m545.review("queue", {})

    def test_single_case(self):
        with (
            patch.object(m545, "preflight", return_value={}),
            patch.object(m545.runtime, "capture") as capture,
            patch.object(m545.runtime, "replay") as replay,
        ):
            self.record("reference", status="failed")
            with self.assertRaises(ValueError):
                m545.validate("reference")
            capture.assert_called_once_with("reference", m545.PIN)
            self.assertEqual([c.args[1] for c in replay.call_args_list], ["one", "two"])
