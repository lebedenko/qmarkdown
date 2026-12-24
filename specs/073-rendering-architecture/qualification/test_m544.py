"""Offline M5.44 acceptance and fail-closed lifecycle mutations."""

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
from m542.decode import HEADER, SLOT
from m544 import HERE, OUT
from m544.decode import decode
from m544.evidence import budgets, bundle, report
from m544.guest import command, init
from m544.history import audit
from m544.socket_fixture import verify
from test_m537 import COUNTS, NONCE, envelope
from test_m539 import sample
from test_m542 import changed


class Offline(unittest.TestCase):
    def test_socket(self):
        verify()

    def test_limits(self):
        limits = [196608, 262144, 16384, 245760, 524288]
        budgets(*limits)
        for i in range(5):
            sizes = [0] * 5
            sizes[i] = limits[i] + 1
            with self.subTest(index=i), self.assertRaises(ValueError):
                budgets(*sizes)

    def test_dry_run(self):
        for case in m537.CASES:
            args = command(case, NONCE, "a" * 64)
            for flag, value in [
                ("-machine", "q35,accel=tcg"),
                ("-smp", "4"),
                ("-m", "8192"),
                ("-display", "none"),
                ("-nic", "none"),
                ("-initrd", str(OUT / "guest.cpio")),
            ]:
                self.assertEqual(args[args.index(flag) + 1], value)
            self.assertEqual(sum("virtio-gpu" in arg for arg in args), 1)
            self.assertEqual((m537.LIMIT, m537.CAP), (600, 524288))
        self.assertIn(b"GALLIUM_DRIVER=llvmpipe", init())
        self.assertIn(b"drm: Atomic supported", init())
        subprocess.run(["bash", "-n"], input=init(), check=True)


def mutate(data, role, op, copies):
    raw = data[role]
    rows = [
        SLOT.unpack_from(raw, i * 64)[1:]
        for i in range(1, HEADER.unpack_from(raw)[2] + 1)
    ]
    i = next(i for i, r in enumerate(rows) if r[0] == op)
    rows[i : i + 1] = rows[i : i + 1] * copies
    part = bytearray(raw)
    struct.pack_into("<I", part, 8, len(rows))
    part[64 : role * 64] = bytes((role - 1) * 64)
    for i, row in enumerate(rows, 1):
        SLOT.pack_into(part, i * 64, i, *row)
    return {**data, role: bytes(part)}


@unittest.skipUnless((OUT / "queue.json").exists(), "requires private M5.44 fixtures")
class Observations(unittest.TestCase):
    def setUp(self):
        self.load("queue")

    def load(self, case):
        self.case = case
        self.data = {
            int(k): base64.b64decode(v)
            for k, v in json.loads(read(OUT / (case + ".json"))).items()
        }
        self.pids = {k: HEADER.unpack_from(v)[0] for k, v in self.data.items()}

    def verify(self, data):
        return decode(data, self.pids, self.case, NONCE)

    def test_history(self):
        audit()

    def test_orders_and_reuse(self):
        for case in ("sync", "queue"):
            self.load(case)
            result = self.verify(self.data)
            self.assertEqual(
                (
                    result["attribution"],
                    result["payload"],
                    result["timestamp_accuracy"],
                ),
                ("exact", "matched", "unproven"),
            )
            self.assertEqual(
                sorted(r["status"] for r in result["requests"].values()),
                ["presented"] * 12 + ["replaced"] * 4 + ["withdrawn"] * 2,
            )
            self.assertNotIn(b"BAD!", self.data[2560])

    def test_missing_duplicate(self):
        for role, codes in [
            (32, b"FLUS ACKD CCMT CLOS"),
            (2560, b"PEER SURF ATCH MAKE FBRQ CMIT LINK APLY LIVE DOWN DEST REAP GONE"),
        ]:
            for op in codes.split():
                for count in (0, 2):
                    with (
                        self.subTest(op=op, count=count),
                        self.assertRaises(ValueError),
                    ):
                        self.verify(mutate(self.data, role, op, count))

    def test_teardown_attempt(self):
        # Insert KIND before a teardown SEND without changing the other
        # resource's teardown discard.
        raw = mutate(self.data, 2560, b"DISC", 2)[2560]
        offset = raw.index(b"DISC") - 4
        part = bytearray(raw)
        SLOT.pack_into(part, offset, offset // 64, b"KIND", 22, 0, 0, 0, 0, 1, 7)
        with self.assertRaisesRegex(ValueError, "conflicting teardown"):
            self.verify({**self.data, 2560: bytes(part)})
        part[offset + 68 : offset + 72] = b"SEND"
        self.assertEqual(
            self.verify({**self.data, 2560: bytes(part)})["attribution"], "exact"
        )

    def test_disconnect(self):
        flushed = mutate(self.data, 32, b"ACKD", 0)
        for data in (flushed, mutate(flushed, 32, b"FLUS", 0)):
            with self.assertRaisesRegex(ValueError, "withdraw sequence"):
                self.verify(data)

    def test_conflicts(self):
        for role, op, field, value in [
            (32, b"ACKD", 1, 1),
            (2560, b"MAKE", 1, 2),
            (2560, b"REAP", 1, 2),
            (2560, b"LIVE", 2, 26),
            (2560, b"LINK", 1, 23),
            (2560, b"DOWN", 0, 22),
            (2560, b"DISC", 0, 23),
        ]:
            with self.subTest(op=op), self.assertRaises(ValueError):
                self.verify(changed(self.data, role, op, field, value))
        raw = mutate(self.data, 2560, b"DOWN", 2)[2560]
        offset = raw.index(b"DOWN") - 4
        for op in (b"SEND", b"DISC"):
            part = bytearray(raw)
            SLOT.pack_into(part, offset, offset // 64, op, 22, 0, 0, 0, 0, 0, 0)
            with self.assertRaisesRegex(ValueError, "live terminal"):
                self.verify({**self.data, 2560: bytes(part)})
        for role, raw in self.data.items():
            with self.assertRaises(ValueError):
                self.verify(
                    {**self.data, role: raw[:12] + struct.pack("<I", 1) + raw[16:]}
                )

    def transport(self):
        body, manifest = sample()
        manifest["files"]["/client"] = "e" * 64
        lines = [b"manifest " + digest(encode(manifest)).encode()]
        payload = b""
        for role in (32, 160, 2560):
            raw = self.data[role]
            sha = manifest["files"]["/modified/Hyprland" if role == 2560 else "/client"]
            lines.append(
                f"writer544 {role} {self.pids[role]} {len(raw)} {sha} {digest(raw)}".encode()
            )
            payload += raw
        encoded = base64.b64encode(payload)
        self.assertEqual((len(payload), len(encoded)), (196608, 262144))
        self.assertEqual(
            sum(len(base64.b64encode(x)) for x in self.data.values()), 262148
        )
        return body, manifest, [*lines, b"payload544 " + encoded]

    def test_corruption(self):
        _, manifest, lines = self.transport()
        self.assertEqual(bundle(lines, "queue", manifest), (self.data, self.pids))
        for bad in [
            lines[:-1],
            lines + [lines[1]],
            [lines[0], lines[2], lines[1], *lines[3:]],
            [lines[0], lines[1][:-64] + b"0" * 64, *lines[2:]],
            [lines[0], lines[1].replace(b" 2048 ", b" 2049 "), *lines[2:]],
            *[
                lines[:-1] + [tail]
                for tail in (
                    lines[-1][:-4],
                    lines[-1][:-1] + b"!",
                    lines[-1] + b"A",
                    lines[-1] + b"====",
                )
            ],
        ]:
            with self.assertRaises(ValueError):
                bundle(bad, "queue", manifest)

    def test_transport(self):
        body, manifest, lines = self.transport()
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

    def test_export(self):
        # Supply private files in place of guest absolute paths. Run the actual
        # collector, shell framing and decoder with both writer inventories.
        for case in ("reference", "queue"):
            with tempfile.TemporaryDirectory() as tmp:
                work = Path(tmp)
                traces = work / "traces"
                traces.mkdir()
                files = {}
                for role, path in [
                    (32, "/client"),
                    (160, "/client"),
                    (2560, "/modified/Hyprland"),
                ]:
                    if case == "reference" and role == 2560:
                        continue
                    binary = work / path[1:]
                    binary.parent.mkdir(exist_ok=True)
                    binary.write_bytes(path.encode())
                    files[path] = digest(path.encode())
                    raw = bytearray(self.data[role])
                    for start in [0, 2560 * 64] if role == 2560 else [0]:
                        struct.pack_into("<I", raw, start + 20, 0)
                    (traces / f"{role}.{self.pids[role]}").write_bytes(raw)
                manifest = {"files": files}
                for role, name in [(32, "withdraw"), (160, "client")]:
                    (work / (name + ".pid")).write_text(str(self.pids[role]))
                script = (
                    (HERE / "export.sh")
                    .read_text()
                    .replace("/run/", "./")
                    .replace("program=/", "program=./")
                )
                env = dict(
                    m537.ENV,
                    TRACE542=str(traces),
                    manifest=digest(encode(manifest)),
                    hl=m537.CASES[case][0],
                    pid=str(self.pids[2560]),
                    collector=str(OUT / "collector"),
                )
                out = subprocess.check_output(
                    [
                        "bash",
                        "-c",
                        'finish() { exit 1; }\ncollect542() { "$collector" "$@"; }\n'
                        + script,
                    ],
                    env=env,
                    cwd=work,
                )
                data, pids = bundle(out.splitlines(), case, manifest)
                self.assertEqual(data, {k: self.data[k] for k in pids})
                self.assertEqual(
                    set(pids), {32, 160} if case == "reference" else {32, 160, 2560}
                )
