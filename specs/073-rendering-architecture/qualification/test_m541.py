"""Offline synthetic evidence, independent of retained builds."""

import unittest
from copy import deepcopy

from m527 import encode
from m533.explore import events, focused
from m541 import seal, verify
from m541.corpus import replay, row, schedule, synthetic


class Attribution(unittest.TestCase):
    def setUp(self):
        self.cases = dict(synthetic())
        for name in ("observers", "retry", "serialized", "two-outputs", "reused-zero"):
            frames, path = focused()[name]
            self.cases[name] = schedule(frames, events(path))

    def result(self, name):
        return verify(seal(self.cases[name]))

    def invalid(self, rows):
        self.assertEqual(verify(seal(rows))["attribution"], "insufficient")

    def test_public_collision(self):
        def public(name):
            return encode(
                [r[:3] + r[5:] if r[0] == "present" else r for r in self.cases[name]]
            )

        self.assertEqual(public("collision"), public("swapped"))
        self.assertEqual(self.result("swapped")["reason"], "delivery owner")
        good = self.result("collision")["requests"]
        self.assertEqual([good[r]["flip"] for r in (100, 200)], [201, 202])
        rows = self.cases["collision"]
        i = rows.index(row(rows, "present"))
        rows[i], rows[i + 1] = rows[i + 1], rows[i]
        self.assertEqual(self.result("collision")["requests"], good)

    def test_owners(self):
        shared = self.result("observers")["requests"]
        self.assertEqual(len(shared), 4)
        self.assertEqual(shared[100], shared[101])
        self.assertEqual(shared[110], shared[111])
        self.assertNotEqual(shared[100]["surface"], shared[110]["surface"])
        self.assertEqual({x["flip"] for x in shared.values()}, {201})
        self.assertEqual(self.result("no-feedback")["requests"], {})
        for name in ("sync", "early-queued", "before-receipt", "retry", "background"):
            self.assertEqual(self.result(name)["requests"][100]["attempt"], 1)
        for name in ("serialized", "two-outputs", "reused-zero"):
            owners = self.result(name)["requests"]
            self.assertEqual([owners[r]["attempt"] for r in (100, 200)], [1, 2])
        rows = self.cases["retry"]
        row(rows, "present")[3:5] = [11, 211]
        self.invalid(rows)

    def test_negative(self):
        for name in ("cancelled", "substituted", "displaced", "discarded", "rejected"):
            request = self.result(name)["requests"][100]
            self.assertEqual(
                (request["status"], request["terminal"]), (name, "discarded")
            )
        life = self.result("lifetimes")["requests"]
        self.assertEqual(
            [life[i]["status"] for i in range(1, 5)],
            ["withdrawn", "replaced", "withdrawn", "withdrawn"],
        )
        rows = self.cases["lifetimes"]
        rows.insert(-3, ["discard", 1, 0])
        self.invalid(rows)

    def test_missing_or_duplicate(self):
        for name in ("sync", "early-queued", "before-receipt"):
            rows = self.cases[name]
            for i, record in enumerate(rows):
                with self.subTest(name=name, record=record):
                    self.invalid(rows[:i] + rows[i + 1 :])
                    self.invalid(rows[:i] + [record] + rows[i:])

    def test_wrong_links(self):
        for op, indices in {
            "commit": [1, 2, 3, 4, 5],
            "apply": [1, 2, 3, 4],
            "sample": [1, 2, 3],
            "arm": [1, 2, 3, 4, 5],
            "end": [1, 2, 3, 4, 5, 6],
            "present": [1, 2, 3, 4],
            "flip": [1, 2, 3],
        }.items():
            for index in indices:
                with self.subTest(op=op, index=index):
                    rows = deepcopy(self.cases["sync"])
                    row(rows, op)[index] += 1
                    self.invalid(rows)

    def test_payload(self):
        for index in range(5, 12):
            rows = deepcopy(self.cases["sync"])
            row(rows, "present")[index] += 1
            result = verify(seal(rows))
            self.assertEqual(
                (
                    result["attribution"],
                    result["payload"],
                    result["timestamp_accuracy"],
                ),
                ("exact", "mismatch", "unproven"),
            )

    def test_integrity(self):
        trace = seal(self.cases["sync"])
        for field, value in (
            ("overflow", 1),
            ("count", 0),
            ("version", True),
            ("sha256", ""),
            ("oracle", "presented"),
        ):
            self.assertEqual(
                verify({**trace, field: value})["attribution"], "insufficient"
            )
        for record in (
            ["connect", True],
            ["connect", 2**64],
            ["unknown"],
            ["x" * 524288],
        ):
            self.invalid([*trace["rows"], record])

    def test_repeat(self):
        traces = {name: seal(rows) for name, rows in self.cases.items()}
        self.assertEqual(replay(traces), replay(deepcopy(traces)))
