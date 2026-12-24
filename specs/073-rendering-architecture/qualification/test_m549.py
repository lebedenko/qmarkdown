"""Offline controls, record integrity and independent frame joins."""

import unittest
from copy import deepcopy
from unittest.mock import patch

from m527 import digest, encode
from m549 import OUT, audit, capacity, evidence, workload


class Controls(unittest.TestCase):
    def test_flags(self):
        line = "g++ -O3 -DNDEBUG"
        audit.validate_flags(line)
        for changed in (
            " -O0",
            " -O2",
            " -pg",
            " --coverage",
            " -lgcov",
            " -fprofile-arcs",
            " -fsanitize=address",
        ):
            with self.assertRaises(ValueError):
                audit.validate_flags(line + changed)

    def test_substitution(self):
        def arm(name):
            build = {"flags": [], "link": "lld", "generated": {}, "binary": name}
            return {
                "hl": build,
                "aq": build,
                "libraries": {
                    audit.LIB: [str(OUT / name / "prefix/lib" / audit.LIB), name],
                    "libc": "x",
                },
            }

        u, i = arm("U"), arm("I")
        audit.matched(u, i)
        for key in (audit.LIB, "libc"):
            changed = deepcopy(i)
            changed["libraries"][key] = (
                u["libraries"][key] if key == audit.LIB else "substitute"
            )
            with self.assertRaises(ValueError):
                audit.matched(u, changed)

    def test_conflicting_inputs(self):
        with (
            patch.object(
                evidence, "read", return_value=encode({"version": 1, "inputs": {}})
            ),
            patch.object(evidence, "inputs", return_value={"builds": "conflict"}),
            patch.object(evidence, "probes"),
            self.assertRaisesRegex(ValueError, "conflicting"),
        ):
            evidence.report()

    def test_capacity(self):
        d, w = capacity.budget()
        self.assertEqual([sum(d.values()), sum(w.values())], [439880, 14496])
        for limits in ((439879, 65536), (524288, 14495)):
            with (
                patch.object(capacity, "LIMITS", limits),
                self.assertRaises(ValueError),
            ):
                capacity.budget()
        with self.assertRaises(ValueError):
            capacity.budget(2000)
        for tag in ("FULL", "PEER", "WORK", "UNKNOWN"):
            with self.assertRaises(ValueError):
                capacity.envelope([(tag,)] * (1 + d.get(tag, w.get(tag, 0))))

    def test_integrity(self):
        raw = capacity.HEADER.pack(
            549, 1, 10, 64, 10, 2, 2, 0, 524288, 2, 0, 0, 0, 0, 65536, 0
        )
        for index in (1, 2):
            raw += capacity.SLOT.pack(index, b"PEER", *([0] * 7))
        checksum = 14695981039346656037
        for byte in raw:
            checksum = ((checksum ^ byte) * 1099511628211) & 0xFFFFFFFFFFFFFFFF
        raw += checksum.to_bytes(8, "little")
        self.assertEqual(len(capacity.decode(raw, digest(raw))[0]), 2)
        for offset in (0, 4, 16, 20, 24, 28, 32, 36, 64, 128, 150, -1):
            altered = bytearray(raw)
            altered[offset] ^= 3
            with self.assertRaises(ValueError):
                capacity.decode(altered, digest(altered))
        for missing in (raw[:-1], raw[64:], raw[:64] + raw[128:], raw + b"x"):
            with self.assertRaises(ValueError):
                capacity.decode(missing, digest(missing))
        with self.assertRaises(ValueError):
            capacity.decode(raw, "wrong")


class Association(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.viewer, source = workload.synthetic(True)
        cls.rows = workload.lanes(source)

    def test_projected(self):
        for queued in (True, False):
            viewer, source = workload.synthetic(queued)
            rows = workload.lanes(source)
            self.assertEqual(capacity.envelope(source), list(map(len, rows)))
            result = workload.associate(viewer, rows, queued)
            c = result["counts"]
            self.assertEqual(
                [c[k] for k in ("startup", "warmup", "measured", "final")],
                [1, 481, 1201, 1],
            )
            for k in (
                "withdrawn",
                "replaced",
                "background",
                "retries",
                "secondaryOnly",
                "zeroSequence",
            ):
                self.assertGreater(c[k], 0)
            self.assertEqual(c["early"] > 0, queued)
            self.assertEqual(result["hardwareRefresh"], "unproven")

    def test_ownership(self):
        for tag, index in (
            ("FBRQ", 7),
            ("LIVE", 3),
            ("MEMB", 1),
            ("LINK", 2),
            ("SAMP", 4),
            ("PLAN", 5),
            ("LOOK", 1),
            ("FLIP", 2),
            ("ROUT", 1),
            ("REAP", 3),
            ("ERLY", 2),
            ("SEND", 6),
            ("WORK", 1),
            ("KIND", 6),
        ):
            rows = [lane.copy() for lane in self.rows]
            lane = rows[tag in capacity.WORKER]
            n = next(i for i, r in enumerate(lane) if r[0] == tag)
            fields = list(lane[n])
            fields[index] += 1
            lane[n] = tuple(fields)
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                workload.associate(self.viewer, rows, True)

    def test_ambiguous_or_missing(self):
        lane, worker = self.rows
        i = next(
            i for i, r in enumerate(lane) if r[0] == "SEND" and r[1] == 8 and i > 20000
        )
        for changed in (lane[:i] + lane[i + 1 :], lane[:i] + lane[i - 1 :]):
            with self.assertRaises(ValueError):
                workload.associate(self.viewer, [changed, worker], True)

    def test_viewer(self):
        for key, value in (
            ("serial", 4),
            ("submissionNs", 0),
            ("swapNs", 7000000000),
            ("sequence", 123),
            ("presentation", "discarded"),
        ):
            viewer = deepcopy(self.viewer)
            viewer["frames"][0][key] = value
            with self.assertRaises(ValueError):
                workload.associate(viewer, self.rows, True)
        for key in ("observerId", "pid", "surfaceId", "originNs"):
            with self.assertRaises(ValueError):
                workload.associate({**self.viewer, key: 1}, self.rows, True)
        viewer = deepcopy(self.viewer)
        viewer["requests"][1:3] = reversed(viewer["requests"][1:3])
        with self.assertRaises(ValueError):
            workload.associate(viewer, self.rows, True)
