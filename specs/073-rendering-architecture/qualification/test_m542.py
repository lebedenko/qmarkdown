"""Offline regression, adversarial binary observations and inherited gates."""

import base64
import json
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import m536
import m537
from m527 import digest, encode, read
from m537.evidence import Violation, submission
from m542 import HERE, NEW, OLD, OUT
from m542.decode import HEADER, SLOT, decode, lane
from m542.evidence import bundle, report
from m542.guest import command, init, profile
from test_m537 import COUNTS, NONCE, envelope
from test_m539 import sample


def changed(data, role, op, field, value, skip=0):
    part = bytearray(data[role])
    for offset in range(64, len(part), 64):
        if part[offset + 4 : offset + 8] == op:
            if skip:
                skip -= 1
                continue
            struct.pack_into("<Q", part, offset + 8 + field * 8, value)
            return {**data, role: bytes(part)}
    raise AssertionError(op)


class Bounds(unittest.TestCase):
    def test_limits(self):
        self.assertEqual((32 + 160 + 2560 + 320) * 64, 192 * 1024)
        for case in m537.CASES:
            args = command(case, NONCE, "a" * 64)
            self.assertIn("q35,accel=tcg", args)
            self.assertEqual(args[args.index("-initrd") + 1], str(OUT / "guest.cpio"))
            self.assertEqual((m537.CAP, m537.LIMIT), (524288, 600))
        subprocess.run(["bash", "-n"], input=init(), check=True)

    def test_overflow(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            source = '#define _GNU_SOURCE\n#include "trace.h"\nint main(){ for(int i=0;i<40;i++) T542("OPEN",1); }'
            subprocess.run(
                ["gcc", "-I", HERE, "-xc", "-", "-o", path / "test"],
                input=source.encode(),
                check=True,
            )
            subprocess.run(
                [path / "test"],
                env=dict(
                    m537.ENV, TRACE542=tmp, ROLE542="withdraw", nonce=NONCE, case="sync"
                ),
                check=True,
            )
            raw = read(next(path.glob("32.*")))
            pid, _, count, overflow, *_ = HEADER.unpack_from(raw)
            self.assertEqual((count, overflow), (31, 1))
            with self.assertRaises(ValueError):
                lane(raw, 32, pid, "sync", NONCE)

    def test_coordinator(self):
        self.assertEqual(submission("queue", COUNTS)[0], "passed")
        for k in ("plain_queue", "182", "191"):
            with self.assertRaises(Violation):
                submission("queue", {**COUNTS, k: 1})
        self.assertEqual(submission("queue", {**COUNTS, "175": 0})[0], "blocked")


@unittest.skipUnless(
    (OUT / "queue.json").exists(), "run M5.42 selftest to generate private lanes"
)
class Observations(unittest.TestCase):
    def setUp(self):
        self.data = {
            int(k): base64.b64decode(v)
            for k, v in json.loads(read(OUT / "queue.json")).items()
        }
        self.pids = {k: HEADER.unpack_from(v)[0] for k, v in self.data.items()}

    def verify(self, data):
        return decode(data, self.pids, "queue", NONCE)

    def test_fork_and_repeat(self):
        result = self.verify(self.data)
        self.assertEqual(
            (result["attribution"], result["payload"], result["timestamp_accuracy"]),
            ("exact", "matched", "unproven"),
        )
        self.assertEqual(encode(result), encode(self.verify(self.data)))
        self.assertNotIn(b"BAD!", self.data[2560])

    def test_writer_integrity(self):
        for role in self.data:
            for offset in (0, 4, 8, 12, 16, 20, 24, 56, 64):
                part = bytearray(self.data[role])
                part[offset] ^= 1
                with (
                    self.subTest(role=role, offset=offset),
                    self.assertRaises(ValueError),
                ):
                    self.verify({**self.data, role: bytes(part)})
            with self.assertRaises(ValueError):
                self.verify({k: v for k, v in self.data.items() if k != role})
        with self.assertRaises(ValueError):
            self.verify({**self.data, 42: b""})

    def test_reference_control(self):
        clients = {
            s: raw[:56] + b"ref" + bytes(5) + raw[64:]
            for s, raw in self.data.items()
            if s != 2560
        }
        result = decode(clients, {s: self.pids[s] for s in clients}, "reference", NONCE)
        self.assertEqual(result["attribution"], "unproven")

    def test_private_swaps(self):
        for op, field in [
            (b"FBRQ", 1),
            (b"MEMB", 1),
            (b"PRIM", 1),
            (b"TRYH", 4),
            (b"LINE", 2),
            (b"PLAN", 4),
            (b"ARMD", 2),
            (b"BIND", 0),
            (b"WIOC", 0),
            (b"WORK", 1),
            (b"RAWE", 1),
            (b"LOOK", 2),
            (b"RETI", 1),
            (b"CALL", 0),
            (b"ROUT", 1),
            (b"SEND", 5),
            (b"SYNC", 1),
            (b"RSLT", 1),
            (b"FLIP", 2),
            (b"APLY", 1),
        ]:
            with self.subTest(op=op), self.assertRaises(ValueError):
                self.verify(changed(self.data, 2560, op, field, 999))

    def test_payload(self):
        bad = changed(self.data, 160, b"PRES", 4, 5)
        with self.assertRaises(ValueError):
            self.verify(bad)
        result = self.verify(changed(bad, 2560, b"SEND", 4, 5, 1))
        self.assertEqual(
            (result["attribution"], result["payload"]), ("exact", "mismatch")
        )
        with self.assertRaises(ValueError):
            self.verify(changed(self.data, 160, b"PRES", 2, 10**9 << 32))

    def test_missing_or_duplicate(self):
        for code in (b"ENQU", b"PRIM", b"ROUT", b"FLIP", b"RSRV", b"CALL", b"MEMB"):
            raw = self.data[2560]
            count = HEADER.unpack_from(raw)[2]
            rows = [SLOT.unpack_from(raw, i * 64) for i in range(1, count + 1)]
            i = next(i for i, r in enumerate(rows) if r[1] == code)
            for copies in (0, 2):
                changed_rows = rows[:i] + [rows[i]] * copies + rows[i + 1 :]
                part = bytearray(raw)
                struct.pack_into("<I", part, 8, len(changed_rows))
                part[64 : 2560 * 64] = bytes(2559 * 64)
                for n, r in enumerate(changed_rows, 1):
                    SLOT.pack_into(part, n * 64, n, *r[1:])
                with (
                    self.subTest(code=code, copies=copies),
                    self.assertRaises(ValueError),
                ):
                    self.verify({**self.data, 2560: bytes(part)})

    def test_transport(self):
        body, manifest = sample()
        manifest["files"]["/client"] = "e" * 64
        lines = [b"manifest " + digest(encode(manifest)).encode()]
        for role, raw in self.data.items():
            sha = manifest["files"]["/modified/Hyprland" if role == 2560 else "/client"]
            lines.append(
                f"trace {role} {self.pids[role]} {sha} {digest(raw)} ".encode()
                + base64.b64encode(raw)
            )
        self.assertEqual(
            bundle(lines.copy(), "queue", manifest), (self.data, self.pids)
        )
        with self.assertRaises(ValueError):
            bundle(lines + [lines[1]], "queue", manifest)
        with self.assertRaises(ValueError):
            bundle([*lines[:-1], lines[-1][:-1] + b"!"], "queue", manifest)
        wire = envelope(body.replace(b"end ok", b"\n".join(lines) + b"\nend ok"))
        self.assertEqual(
            json.loads(report("queue", NONCE, wire, manifest))["status"],
            "insufficiently evidenced",
        )

        pid = str(self.pids[2560]).encode()
        events = ["W"]
        for i in range(8):
            events.extend(f"R {j} {i}" for j in (2 * i, 2 * i + 1))
            if i % 4 == 1:
                continue
            if i % 4 == 2:
                events.extend([f"D {2 * i - 2}", f"D {2 * i - 1}"])
            for j in (2 * i + 1, 2 * i):
                events.extend([f"O {j}", f"P {j} 0 45 67000 16666666 0 123 7"])
            if i % 4 == 3:
                events.append("S")
        events.append("E")
        body = (
            body.split(b"\nW\n")[0]
            + b"\n"
            + "\n".join(events).encode()
            + b"\nwriters 0\nprofile "
            + body.split(b"\nprofile ")[1]
        )
        body = body.replace(b"compositor 22 ", b"compositor " + pid + b" ").replace(
            b"/22" + bytes(m536.BASE), b"/" + pid + bytes(OUT)
        )
        wire = envelope(body.replace(b"end ok", b"\n".join(lines) + b"\nend ok"))
        with patch("m539.evidence.coverage", return_value=COUNTS):
            result = json.loads(report("queue", NONCE, wire, manifest))
            self.assertEqual(result["status"], "passed", result["reason"])
            self.assertEqual(len(result["requests"]), 18)
            self.assertLess(len(wire), m537.CAP)

    def test_linked_profiles(self):
        for root in OLD, NEW:
            self.assertEqual(
                profile(root), read(OUT / (root.name + ".gcda"))[:16].hex()
            )
