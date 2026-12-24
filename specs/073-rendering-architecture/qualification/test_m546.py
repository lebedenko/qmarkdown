"""M5.46 device-free withdrawal and adversarial attribution checks."""

import struct
import unittest
from unittest.mock import patch

import test_m542
import test_m544
from m542.decode import HEADER, SLOT
from m546 import OUT
from m546.decode import decode
from m546.evidence import report
from m546.guest import command, init
from m546.history import audit
from m546.socket_fixture import verify
from test_m542 import changed
from test_m544 import mutate


class Offline(test_m544.Offline):
    def setUp(self):
        self.enterContext(
            patch.multiple(
                test_m544, OUT=OUT, command=command, init=init, verify=verify
            )
        )


def insert(data, marker, *events):
    part = bytearray(mutate(data, 2560, marker, len(events) + 1)[2560])
    index = next(
        i
        for i in range(1, HEADER.unpack_from(part)[2] + 1)
        if SLOT.unpack_from(part, 64 * i)[1] == marker
    )
    for i, (tag, *args) in enumerate(events, index):
        SLOT.pack_into(part, i * 64, i, tag, *args, *([0] * (7 - len(args))))
    return {**data, 2560: bytes(part)}


@unittest.skipUnless((OUT / "queue.json").exists(), "requires private M5.46 fixtures")
class Observations(test_m544.Observations):
    def setUp(self):
        # Reuse the complete transport and ownership tests on the new recordings.
        self.enterContext(
            patch.multiple(
                test_m544, OUT=OUT, decode=decode, report=report, audit=audit
            )
        )
        super().setUp()

    test_payload = test_m542.Observations.test_payload
    test_private_swaps = test_m542.Observations.test_private_swaps
    test_missing_or_duplicate = test_m542.Observations.test_missing_or_duplicate
    test_writer_integrity = test_m542.Observations.test_writer_integrity

    def test_reference_control(self):
        with patch.object(test_m542, "decode", decode):
            test_m542.Observations.test_reference_control(self)

    def test_snapshots(self):
        for tag in (b"BORN", b"ROLE", b"BUFF", b"SCHD", b"USED", b"DEAD", b"PATH"):
            for copies in (0, 2):
                with (
                    self.subTest(tag=tag, copies=copies),
                    self.assertRaises(ValueError),
                ):
                    self.verify(mutate(self.data, 2560, tag, copies))
        for tag in (b"BORN", b"ROLE", b"USED", b"DEAD"):
            for field in range(4):
                for skip in range(2 if tag in (b"ROLE", b"USED") else 1):
                    with (
                        self.subTest(tag=tag, field=field, skip=skip),
                        self.assertRaises(ValueError),
                    ):
                        self.verify(changed(self.data, 2560, tag, field, 1, skip))
        with self.assertRaises(ValueError):
            self.verify(changed(self.data, 2560, b"BUFF", 1, 101))

    def test_unsampled(self):
        for events in [
            [(b"MAPD", 20, 21, 0, 1), (b"MAPD", 20, 21, 0, 0)],
            [(b"DRAW", 20, 25, 0)],
            [(b"SAMP", 26, 27, 20, 25)],
            [(b"MOVE", 26, 27, 20, 25)],
            [(b"MEMB", 27, 22)],
            [(b"QUEU", 27), (b"PATH", 27, 20)],
            [(b"ROUT", 26, 27), (b"PATH", 27, 20)],
        ]:
            with self.subTest(events=events), self.assertRaises(ValueError):
                self.verify(insert(self.data, b"DOWN", *events))

    def test_teardown_attempt(self):
        self.load("sync")
        for marker in (b"DOWN", b"FREE"):
            data = insert(
                self.data,
                marker,
                (b"KIND", 22, 0, 0, 0, 0, 1, 7),
                (b"SEND", 22, 45, 0, 123, 7, 27),
            )
            data = changed(data, 2560, b"FREE", 1, 1)
            with (
                self.subTest(marker=marker),
                self.assertRaisesRegex(
                    ValueError, "live terminal|withdraw presentation"
                ),
            ):
                self.verify(data)

    def test_fallback(self):
        self.load("sync")
        data = {}
        for role, raw in self.data.items():
            part = bytearray(raw)
            part[56:64] = b"fallback"
            if role == 2560:
                # Keep the withdrawal generation, omit tracked submissions.
                end = next(
                    i
                    for i in range(1, HEADER.unpack_from(raw)[2] + 1)
                    if SLOT.unpack_from(raw, 64 * i)[1] == b"GONE"
                )
                struct.pack_into("<I", part, 8, end)
                part[(end + 1) * 64 : 2560 * 64] = bytes((2559 - end) * 64)
                part[2560 * 64 + 56 : 2561 * 64] = b"fallback"
            data[role] = bytes(part)
        self.case = "fallback"
        self.assertEqual(self.verify(data)["attribution"], "unproven")
        for tag in (b"LIVE", b"USED", b"REAP", b"DEAD"):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                self.verify(mutate(data, 2560, tag, 0))
        with self.assertRaises(ValueError):
            self.verify(insert(data, b"DOWN", (b"DRAW", 20, 25, 0)))
