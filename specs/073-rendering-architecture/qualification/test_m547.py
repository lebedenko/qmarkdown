"""Exercise the single-case adapter without starting a guest."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import m537
import m539
import m545
import m547
from m527 import digest, encode


class Progression(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("builtins.print"))
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.enterContext(patch.object(m539, "OUT", self.root))
        self.enterContext(patch.object(m547, "OUT", self.root))
        self.enterContext(patch.object(m547, "profile", return_value="linked"))
        self.enterContext(
            patch.object(m547.socket, "if_nameindex", return_value=[(1, "lo")])
        )
        self.enterContext(patch.dict("os.environ", {}, clear=True))
        self.enterContext(patch.object(m545.os, "geteuid", return_value=1000))
        self.enterContext(
            patch.object(m545.os, "sched_getaffinity", return_value=set(range(4)))
        )
        self.enterContext(patch.object(Path, "exists", return_value=False))
        self.enterContext(
            patch.object(Path, "read_text", return_value="MemAvailable: 99999999 kB")
        )
        host = encode({"inputs": {}})
        (self.root / "manifest.json").write_bytes(host)
        self.enterContext(patch.object(m545, "HISTORICAL", digest(host)))
        image = b"guest"
        (self.root / "guest.cpio").write_bytes(image)
        self.enterContext(patch.object(m547, "IMAGE", digest(image)))
        self.manifest = {
            "inputs": {},
            "profiles": {"baseline": "linked", "modified": "linked"},
            "image": digest(image),
            "commands": {c: m547.command(c, "NONCE", "MANIFEST") for c in m537.CASES},
            "seconds": 600,
            "bytes": 524288,
        }
        raw = encode(self.manifest)
        (self.root / "guest.json").write_bytes(raw)
        self.enterContext(patch.object(m547, "PIN", digest(raw)))
        self.supervise = self.enterContext(
            patch.object(m547.runtime, "supervise", return_value=b"wire")
        )
        self.report = self.enterContext(patch.object(m547, "report"))
        self.result = {
            "status": "passed",
            "reason": "fixture",
            "timestamp_accuracy": "unproven",
            "attribution": "unproven",
            "payload": "unproven",
        }
        self.report.side_effect = lambda *args: encode(self.result)

    def test_pins(self):
        for name in ("PIN", "IMAGE"):
            with patch.object(m547, name, "bad"), self.assertRaises(ValueError):
                m547.validate("reference")
        self.supervise.assert_not_called()

    def test_progression(self):
        with self.assertRaisesRegex(ValueError, "unsafe file"):
            m547.validate("fallback")
        (self.root / "queue").symlink_to("missing")
        with self.assertRaisesRegex(ValueError, "existing capture"):
            m547.validate("reference")
        self.supervise.assert_not_called()

    def test_one_boot(self):
        m547.validate("reference")
        nonce = json.loads((self.root / "reference/capture.json").read_bytes())["nonce"]
        self.supervise.assert_called_once_with(
            m547.command("reference", nonce, m547.PIN)
        )
        self.assertEqual(self.report.call_count, 3)
        with self.assertRaisesRegex(ValueError, "existing capture"):
            m547.validate("reference")
        (self.root / "reference/serial").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "sidecar"):
            m547.validate("fallback")
        self.supervise.assert_called_once()

    def test_disagreement(self):
        self.report.side_effect = [
            encode(self.result),
            encode(dict(self.result, status="failed")),
        ]
        with self.assertRaisesRegex(ValueError, "non-deterministic"):
            m547.validate("reference")

    def test_invalid_control(self):
        self.result["payload"] = "matched"
        with self.assertRaisesRegex(ValueError, "verdict"):
            m547.validate("reference")
        with self.assertRaisesRegex(ValueError, "verdict"):
            m547.validate("fallback")
        self.supervise.assert_called_once()

    def test_queue(self):
        requests = {
            str(i): {"status": s}
            for i, s in enumerate(
                ["presented"] * 12 + ["replaced"] * 4 + ["withdrawn"] * 2
            )
        }
        self.result.update(attribution="exact", payload="matched", requests=requests)
        with (
            patch.object(m547, "preflight", return_value=self.manifest),
            self.assertRaisesRegex(ValueError, "worker path"),
        ):
            m547.validate("queue")

        def review():
            for name in ("one.json", "two.json"):
                (self.root / "queue" / name).write_bytes(encode(self.result))
            m547.review("queue", self.manifest)

        requests["0"]["path"] = "queued"
        with self.assertRaisesRegex(ValueError, "worker completion"):
            review()
        requests["0"]["flip"] = 1
        review()
        del requests["17"]
        with self.assertRaisesRegex(ValueError, "workload"):
            review()
