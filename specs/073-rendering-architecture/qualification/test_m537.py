"""Device-free fixtures for M5.37. Never start the compositor or emulator."""

import base64
import json
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import m536
import m537 as m
from m527 import digest, encode
from m537 import evidence as e
from m537 import image, runtime

NONCE = "a" * 32
FILES = {
    "/modified/Hyprland": "a" * 64,
    "/modified/" + m.AQ: "b" * 64,
    "/usr/lib/libgallium-test.so": "c" * 64,
    "/usr/lib/libEGL_mesa.so.0": "d" * 64,
}
MANIFEST = {"files": FILES}
COUNTS = {
    "70": 4,
    "accepted": 4,
    "completed": 4,
    "64": 4,
    "191": 0,
    "182": 0,
    "plain_queue": 0,
    "163": 4,
    "tracked_queue": 4,
    "175": 4,
    "237": 4,
}
LOG = b"drm: Atomic supported, using atomic for modesetting\nDRM driver information: virtio_gpu\nRenderer: llvmpipe"


def envelope(body):
    return f"{digest(body)}  /run/result\n".encode() + body


def fixture():
    lines = [
        f"M537 {NONCE} queue",
        "fresh",
        *[f"{sha}  {name}" for name, sha in FILES.items()],
        "log " + base64.b64encode(LOG).decode(),
        "W",
    ]
    for i in range(8):
        lines.extend(f"R {j} {i}" for j in (2 * i, 2 * i + 1))
        for j in (2 * i, 2 * i + 1):
            if i % 4 != 1:
                lines.append(f"O {j}")
            lines.append(f"D {j}" if i % 4 == 1 else f"P {j} 0 1 2 3 4 {i} 0")
        if i % 4 == 3:
            lines.append("S")
    lines.extend(["E", "profile " + e.profile_name("queue", NONCE) + " YWJj", "end ok"])
    return ("\n".join(lines) + "\n").encode()


class Evidence(unittest.TestCase):
    def classify(self, body, counts=COUNTS):
        with patch.object(e, "coverage", return_value=counts):
            return json.loads(e.report("queue", NONCE, envelope(body), MANIFEST))[
                "status"
            ]

    def test_shared_feedback(self):
        self.assertEqual(self.classify(fixture()), "passed")
        self.assertEqual(self.classify(fixture().replace(b"O 0\n", b"O 1\n")), "failed")
        for replacement in (b"", b"D 2\nD 2\n", b"D 17\n", b"P 2 0 1 2 3 4 5 6\n"):
            self.assertEqual(
                self.classify(fixture().replace(b"D 2\n", replacement)), "failed"
            )

    def test_malformed(self):
        for wire in (
            b"",
            envelope(fixture())[:-1],
            b"x" * (m.CAP + 1),
            envelope(b"\xff\n"),
        ):
            self.assertEqual(
                json.loads(e.report("queue", NONCE, wire, MANIFEST))["status"],
                "insufficiently evidenced",
            )
        for bad in (
            fixture().replace(b"fresh", b"old"),
            fixture().replace(b"profiles/a", b"profiles/b"),
            fixture().replace(b"modified/Hyprland", b"baseline/Hyprland"),
            fixture().replace(b"YWJj", b"??"),
            fixture().replace(base64.b64encode(LOG), b""),
        ):
            self.assertEqual(self.classify(bad), "insufficiently evidenced")

    def test_paths(self):
        self.assertEqual(
            self.classify(fixture(), dict(COUNTS, **{"175": 0})), "blocked"
        )
        self.assertEqual(
            self.classify(fixture(), dict(COUNTS, completed=0)),
            "insufficiently evidenced",
        )
        self.assertEqual(
            self.classify(fixture(), dict(COUNTS, plain_queue=1)), "failed"
        )
        self.assertEqual(self.classify(fixture(), dict(COUNTS, **{"191": 3})), "failed")
        self.assertEqual(
            self.classify(f"M537 {NONCE} queue\nend drm\n".encode()), "blocked"
        )
        for case, counts in (
            ("reference", {"127": 1, "141": 1, "113": 0}),
            ("fallback", {"70": 0, "163": 0, "191": 1, "212": 2}),
            (
                "sync",
                {**COUNTS, "196": 1, "212": 2, "163": 0, "175": 0, "tracked_queue": 0},
            ),
        ):
            self.assertEqual(e.submission(case, counts)[0], "passed")

    def test_frozen(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(runtime, "OUT", Path(tmp)),
            patch.object(e, "coverage", return_value=COUNTS),
        ):
            dest = Path(tmp) / "queue"
            dest.mkdir()
            data = envelope(fixture())
            (dest / "serial").write_bytes(data)
            (dest / "capture.json").write_bytes(
                encode(
                    {
                        "case": "queue",
                        "nonce": NONCE,
                        "manifest": digest(encode(MANIFEST)),
                        "serial": digest(data),
                    }
                )
            )
            for name in ("one", "two"):
                runtime.replay("queue", name, MANIFEST)
            one = (dest / "one.json").read_bytes()
            self.assertEqual(one, (dest / "two.json").read_bytes())
            self.assertEqual(json.loads(one)["status"], "passed")
            with self.assertRaisesRegex(ValueError, "drift"):
                runtime.replay("queue", "one", {})
            (dest / "serial").write_bytes(data + b"x")
            with self.assertRaisesRegex(ValueError, "drift"):
                runtime.replay("queue", "two", MANIFEST)

    @unittest.skipUnless(m536.NEW.exists(), "local M5.36 notes required")
    def test_profile(self):
        headers = image.profile_headers()
        for case, root in (("reference", m536.OLD), ("sync", m536.NEW)):
            note = root / (m.UNIT + ".gcno")
            manifest = {"inputs": {str(note): m.filehash(note)}, "profiles": headers}
            # Synthetic single-run summary with no hits exercises real gcov.
            raw = bytes.fromhex(headers[root.name]) + struct.pack(
                "<IIIII", 0xA1000000, 8, 1, 0, 0
            )
            counts = e.coverage(case, raw, manifest)
            self.assertFalse(any(counts.values()))
            for offset in (4, 8, 12, 24):
                bad = bytearray(raw)
                bad[offset] ^= 1
                with self.assertRaises(ValueError):
                    e.coverage(case, bad, manifest)


class Offline(unittest.TestCase):
    def test_isolation(self):
        for case in m.CASES:
            args = m.command(case, NONCE)
            self.assertEqual(
                args[1:-6],
                [
                    "-no-user-config",
                    "-nodefaults",
                    "-machine",
                    "q35,accel=tcg",
                    "-cpu",
                    "max",
                    "-smp",
                    "4",
                    "-m",
                    "8192",
                    "-display",
                    "none",
                    "-monitor",
                    "none",
                    "-nic",
                    "none",
                    "-vga",
                    "none",
                    "-device",
                    "virtio-gpu-pci,max_outputs=1",
                    "-serial",
                    "stdio",
                    "-no-reboot",
                    "-bios",
                    "/usr/share/qemu/bios-256k.bin",
                ],
            )
            self.assertIn("case=" + case, args[-1])
        self.assertEqual(set(m.ENV), {"PATH", "LC_ALL"})

    def test_limits(self):
        with (
            tempfile.TemporaryDirectory() as temp,
            patch.object(m, "OUT", Path(temp)),
            patch.object(m.os, "geteuid", return_value=1000),
        ):
            with self.assertRaises(TimeoutError):
                m.supervise(["/usr/bin/sleep", "60"], seconds=0.05)
            with self.assertRaisesRegex(ValueError, "output cap"):
                m.supervise(["/usr/bin/printf", "abcd"], cap=3)
            self.assertEqual(m.supervise(["/usr/bin/printf", "abc"]), b"abc")

    def test_closure(self):
        for line in ("libx => not found", "libx => /tmp/foreign.so (0x10)"):
            with (
                patch.object(subprocess, "check_output", return_value=line),
                self.assertRaises((ValueError, FileNotFoundError)),
            ):
                list(image.dependencies("fixture"))

    def test_archive(self):
        with tempfile.TemporaryDirectory() as temp:
            tmp = Path(temp)
            path, hashes = image.archive(tmp, {"init": b"guest", "etc/test": b"data"})
            self.assertEqual(hashes["/init"], digest(b"guest"))
            with path.open("rb") as stream:
                self.assertEqual(
                    subprocess.check_output(
                        ["cpio", "--quiet", "-i", "--to-stdout", "etc/test"],
                        stdin=stream,
                    ),
                    b"data",
                )
