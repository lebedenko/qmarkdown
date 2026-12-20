import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

from runner import HASHES, supervise
from validate import distribution, motion, read


class Desktop(unittest.TestCase):
    def test_legacy_scope(self):
        from runner import MODES, legacy_modes

        self.assertEqual(legacy_modes(1048576), ("model",))
        for size in (10240, 102400):
            self.assertEqual(legacy_modes(size), MODES)

    def test_fixtures(self):
        for size, digest in HASHES.items():
            unit = (
                b"**a** *b* `c` "
                if size == 10240
                else b"Plain text with several words to wrap at the fixed viewport width.\n\n"
                b"A **strong** and *emphasized* paragraph with `code`.\n\n"
                b"``` cpp\nint value = 42;\n```\n\n> - Outer\n>   - Inner **value**\n\n"
            )
            source = (unit * ((size - 2) // len(unit))).ljust(size - 2, b"x") + b"\n\n"
            self.assertEqual(hashlib.sha256(source).hexdigest(), digest)

    def test_statistics(self):
        self.assertEqual(
            list(distribution(range(100, 0, -1)).values()), [50, 95, 99, 100]
        )
        frames = [
            {
                "serial": i,
                "submissionNs": 2000000000 + i,
                "swapNs": 2000000001 + i,
                "presentation": status,
                "presentedNs": i * 60000000,
                "refreshNs": 0,
                "sequence": i,
            }
            for i, status in enumerate(
                ("presented", "missing", "discarded", "presented")
            )
        ]
        row = motion(frames)
        self.assertEqual(
            (row["missing"], row["discarded"], row["stalls"], row["fallback"]),
            (1, 1, 1, 1),
        )

    def test_partial_and_duplicate(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmp, patch("validate.identity"):
            path = Path(tmp)
            (path / "exit.json").write_text('{"status":"signal","code":-11}')
            for tail in ["", '{"parseNs":1}', '{"replaceNs":']:
                (path / "stdout").write_text('{}\n{"parseNs":10}\n' + tail)
                row = read(path, "6.8.0", "opengl", 1024, "model", "screen")
                self.assertEqual(row["parseNs"], 10)
                self.assertEqual(row["code"], -11)
                self.assertIn("incomplete", row)

    def test_failure(self):
        for expected, code in [
            ("timeout", "time.sleep(5)"),
            ("signal", "os.kill(os.getpid(),9)"),
            ("clean", "pass"),
        ]:
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp)
                command = [sys.executable, "-uc", 'import time,os;print("{}");' + code]
                self.assertEqual(supervise(command, path, os.environ, 0.5), expected)
                self.assertEqual(json.loads((path / "stdout").read_text()), {})
                row = read(path, "6.8.0", "opengl", 1024, "scroll", "screen")
                self.assertEqual(row["status"], expected)
                self.assertIn("incomplete", row)


if __name__ == "__main__":
    unittest.main()
