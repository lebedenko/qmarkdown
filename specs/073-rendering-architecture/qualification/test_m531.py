"""Private Wayland server, synthetic probe and verified historical inputs."""

import json
import os
import signal
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

import m531 as m
from test_m527 import fixture


def case():
    raw = json.loads(m.read(m.m529.BASE / "readiness/observations.json"))
    raw.update(kernel=m.KERNEL, scenario="hybrid", reads=fixture()["reads"])
    return raw


class Capture(unittest.TestCase):
    def root(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        m.prepare(root)
        return root

    def run_case(self, sample, failure=None):
        root = self.root()
        raw = m.execute(root, sample)
        self.assertEqual(raw["failure"], failure, raw["processes"].keys())
        report = json.loads(m.replay(root, "one", "synthetic"))
        self.assertEqual(report["observations"], raw)
        return report["analysis"]

    def test_precision(self):
        sample = case()
        fine = self.run_case(sample)
        self.assertEqual(
            fine["classification"], "sub-microsecond numerical information"
        )
        self.assertEqual(fine["diagnostics"]["reads"][5]["skipped"], 1)
        for row in sample["reads"]:
            row["stamp"] -= row["stamp"] % 1000
        self.assertEqual(
            self.run_case(sample)["classification"], "observed microsecond grid"
        )

    def test_continuation(self):
        sample = case()
        old = json.loads(m.read(m.m529.BASE / "capture/observations.json"))["reads"]
        # Translate the original series to the mock's absolute clock.
        offset = old[0]["deadline"] - sample["reads"][0]["deadline"]
        for i, row in enumerate(sample["reads"]):
            if i < len(old):
                row.update(old[i])
                for key in ("deadline", "start", "end", "stamp"):
                    row[key] -= offset
            else:
                row["start"] += 150000
                row["end"] += 150000
                row["sequence"] += old[0]["sequence"]
                row["stamp"] = (
                    old[-1]["stamp"]
                    - offset
                    + (row["sequence"] - old[-1]["sequence"]) * 4166649
                )
        result = self.run_case(sample)
        self.assertEqual(
            result["originalStop"], {"read": 11, "reason": "invalid timestamp age"}
        )
        reads = result["diagnostics"]["reads"]
        self.assertEqual(len(reads), 32)
        self.assertEqual(reads[10]["lead"][1], 401498)
        self.assertTrue(all(result["positions"].values()))

    def test_stop(self):
        for changes, reason in [
            ({"stamp": 10005000150 + 462961}, "beyond nominal blanking"),
            ({"stamp": 0}, "invalid timestamp age"),
            ({"stamp": 10005000050 - 8333298}, "invalid timestamp age"),
            ({"active": 0}, "invalid active state"),
            ({"rc": -1, "errno": 13}, "ioctl errno 13"),
            ({"end": 10010000000}, "missed deadline"),
            ({"start": 1}, "invalid bracket"),
        ]:
            sample = case()
            sample["reads"][0].update(changes)
            sample["reads"] = sample["reads"][:1]
            with patch.object(m, "encode", wraps=m.encode) as sent:
                result = self.run_case(sample, reason)
            requests = [
                call.args[0]
                for call in sent.call_args_list
                if type(call.args[0]) is int
            ]
            self.assertEqual(requests, [0])
            self.assertEqual(result["classification"], "inconclusive")

    def test_exact_limits(self):
        sample = case()
        bounds = m.m530.timing(sample)
        row = sample["reads"][0]
        for stamp in (
            row["end"] + 462960,
            row["end"],
            row["start"],
            row["start"] - 8333297,
        ):
            self.assertIsNone(m.inspect(dict(row, stamp=stamp), None, *bounds)["stop"])

    def test_integrity(self):
        for seq, dt, issue in [
            (0, 0, None),
            (0, 1, "conflicting repeat"),
            (-1, 1, "counter discontinuity"),
            (1, 0, "counter discontinuity"),
            (1, 1, "implausible period"),
        ]:
            sample = case()
            first, second = sample["reads"][:2]
            first["sequence"] = 1
            second.update(sequence=1 + seq, stamp=first["stamp"] + dt)
            if issue:
                result = self.run_case(sample, issue)
                self.assertEqual(
                    result["classification"], "integrity investigation required"
                )
                self.assertEqual(len(result["diagnostics"]["reads"]), 2)
            else:
                self.assertIsNone(
                    m.inspect(second, first, *m.m530.timing(sample))["stop"]
                )

    def test_configuration(self):
        for change, reason in [
            (lambda r: r.update(kernel="other"), "kernel mismatch"),
            (lambda r: r["monitors"][0].pop("vrr"), "unresolved VRR"),
            (lambda r: r["cards"][1].pop("monotonic"), "'monotonic'"),
            (lambda r: r["cards"][0].update(driver="other"), "configuration changed"),
        ]:
            sample = case()
            change(sample)
            sample["reads"] = []
            self.run_case(sample, reason)
        raw = m.execute(self.root(), dict(case(), scenario="master"))
        self.assertIn("non-master", raw["failure"])
        self.assertNotIn("mock", raw["processes"])

    def test_interrupt(self):
        for reason in ("cancelled", "timeout"):
            root = self.root()
            timer = threading.Timer(0.2, os.kill, args=(os.getpid(), signal.SIGTERM))
            before = len(os.listdir("/proc/self/fd"))
            with patch.object(m, "LIMIT", 0.35 if reason == "timeout" else 3):
                if reason == "cancelled":
                    timer.start()
                try:
                    raw = m.execute(root, dict(case(), scenario="stall"))
                finally:
                    timer.cancel()
                    if timer.ident:
                        timer.join()
            self.assertEqual(raw["failure"], reason)
            self.assertEqual(len(os.listdir("/proc/self/fd")), before)
            self.assertEqual(
                json.loads(m.replay(root, "one", "synthetic"))["analysis"]["stop"],
                reason,
            )
            with self.assertRaises(FileExistsError):
                m.execute(root, case())

    def test_evidence(self):
        root = self.root()
        m.execute(root, case())
        with self.assertRaises(ValueError):
            m.replay(root, "one")
        for name in (
            "manifest.json",
            "capture/manifest.json",
            "capture/observations.json",
        ):
            path = root / name
            data = path.read_bytes()
            path.write_bytes(data + b" ")
            with self.assertRaises(ValueError):
                m.replay(root, "one", "synthetic")
            path.write_bytes(data)
        self.assertEqual(
            m.replay(root, "one", "synthetic"), m.replay(root, "two", "synthetic")
        )
        with self.assertRaises(FileExistsError):
            m.replay(root, "one", "synthetic")
        with self.assertRaises(ValueError):
            m.prepare(root)
