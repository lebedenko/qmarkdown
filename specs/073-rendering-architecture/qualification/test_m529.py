"""Private Wayland socket and synthetic DRM inventory only."""

import os
import shutil
import signal
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

import m528
import m529 as m
from test_m527 import fixture


@unittest.skipUnless((m.BASE / "server").exists(), "run m529.py prepare first")
class Readiness(unittest.TestCase):
    def tools(self):
        folder = tempfile.TemporaryDirectory(dir=m.BASE)
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        for name in (*m.BINARIES, "manifest.json"):
            shutil.copy(m.BASE / name, root)
        return root

    def test_wayland(self):
        for scenario, reason in (
            ("absent", "missing wp_drm"),
            ("wrong", "wrong primary"),
            ("duplicate", "duplicate primary"),
            ("twice", "duplicate drm_fd"),
            ("master", "non-master"),
            ("missing", "missing drm_fd"),
        ):
            with self.subTest(scenario=scenario):
                root = self.tools()
                case = dict(fixture(), scenario=scenario)
                raw = m.execute(root, "readiness", case)
                self.assertIn(reason, raw["failure"])
                self.assertFalse(raw["reads"])
                with self.assertRaises(ValueError):
                    m.execute(root, "capture", case)
                self.assertFalse((root / "capture").exists())
                with self.assertRaises(FileExistsError):
                    m.execute(root, "readiness", case)

    def test_delay_and_hybrid(self):
        for scenario in ("delay", "hybrid"):
            case = dict(fixture(), scenario=scenario)
            if scenario == "hybrid":
                case["cards"].append(
                    {"primary": [226, 1], "render": [226, 129], "connectors": []}
                )
                case["gpus"][0].update(primary=[226, 1], render=[226, 129])
            before = len(os.listdir("/proc/self/fd"))
            raw = m.execute(self.tools(), "readiness", case)
            self.assertIsNone(raw["failure"])
            self.assertEqual(
                raw["association"], "different" if scenario == "hybrid" else "same"
            )
            self.assertEqual(raw["reads"], [])
            self.assertEqual(raw["descriptors"][0]["device"], [1, 3])
            self.assertEqual(before, len(os.listdir("/proc/self/fd")))

    def test_cleanup(self):
        for scenario, outcome in (
            ("single", "immediate"),
            ("late", "delayed"),
            ("silent", "missing"),
            ("mixed", "missing"),
            ("extra", "immediate"),
        ):
            with self.subTest(scenario=scenario):
                case = dict(fixture(), scenario=scenario)
                if scenario == "mixed":
                    case["cards"].append({"primary": [226, 1], "connectors": []})
                raw = m.execute(self.tools(), "readiness", case)
                self.assertIsNone(raw["failure"], raw)
                log = raw["processes"]["test-client"]
                trace = log["stdout"]
                self.assertLess(
                    trace.rindex("transferred"), trace.index("release requested")
                )
                self.assertIn("acknowledgement " + outcome, trace)
                if scenario == "extra":
                    self.assertIn("discarded cleanup", trace)
                if scenario == "mixed":
                    self.assertIn("acknowledgement immediate", trace)
                    raw["descriptors"].pop()
                    with self.assertRaisesRegex(ValueError, "incomplete transfer"):
                        m.validate_transfer(raw, "test-client")
                if outcome == "missing":
                    self.assertIn("warning", log["stderr"])
                self.assertFalse(raw["reads"])
                self.assertTrue(raw["gpus"])

    def test_partial_socket(self):
        receive = m528.socket.recv_fds

        def partial(*args):
            if partial.received:
                return b"", [], 0, None
            partial.received = True
            return receive(*args)

        partial.received = False
        before = len(os.listdir("/proc/self/fd"))
        with patch.object(m528.socket, "recv_fds", partial):
            raw = m.execute(
                self.tools(), "readiness", dict(fixture(), scenario="hybrid")
            )
        self.assertEqual(raw["failure"], "incomplete transfer")
        self.assertEqual(len(raw["descriptors"]), 1)
        self.assertNotIn("mock", raw["processes"])
        self.assertEqual(before, len(os.listdir("/proc/self/fd")))

    def test_prior_failure(self):
        root = self.tools()
        shutil.copy(root / "legacy-client", root / "test-client")
        raw = {"_folder": root, "processes": {}, "descriptors": []}
        with (
            m.ExitStack() as stack,
            self.assertRaisesRegex(ValueError, "missing released event"),
        ):
            m528.descriptors(root, raw, {"scenario": "silent"}, stack)
        self.assertNotIn("transferred", raw["processes"]["test-client"]["stdout"])

    def test_cleanup_errors(self):
        for scenario in ("protocol", "disconnect"):
            before = len(os.listdir("/proc/self/fd"))
            raw = m.execute(
                self.tools(), "readiness", dict(fixture(), scenario=scenario)
            )
            self.assertIn("Wayland", raw["failure"])
            self.assertIn("transferred", raw["processes"]["test-client"]["stdout"])
            self.assertNotIn("mock", raw["processes"])
            self.assertEqual(before, len(os.listdir("/proc/self/fd")))

    def test_inventory_rejections(self):
        case = fixture()
        case["cards"][0]["monotonic"] = 0
        self.assertIn("clock", m.execute(self.tools(), "readiness", case)["failure"])
        case = fixture()
        case["gpus"] = []
        self.assertIn("renderer", m.execute(self.tools(), "readiness", case)["failure"])

    def test_controller(self):
        for change, reason in (
            ({"state": 2}, "missing"),
            ({"active": False}, "inactive"),
            ({}, "ambiguous"),
        ):
            case = fixture()
            ports = case["cards"][0]["connectors"]
            ports[0].update(change)
            if not change:
                ports.append(dict(ports[0], id=12))
            raw = m.execute(self.tools(), "readiness", case)
            self.assertIn(reason, raw["failure"])
            self.assertTrue(raw["cards"])

    def test_session(self):
        root = self.tools()
        with patch.dict(os.environ, {}, clear=True):
            self.assertIn("HYPRLAND", m.execute(root, "readiness")["failure"])
        root = self.tools()
        script = root / "hyprctl"
        script.write_text("#!/bin/sh\necho partial\necho unavailable >&2\nexit 4\n")
        script.chmod(0o700)
        with patch.dict(
            os.environ,
            PATH=str(root),
            HYPRLAND_INSTANCE_SIGNATURE="test",
            WAYLAND_DISPLAY="test",
        ):
            raw = m.execute(root, "readiness")
        self.assertEqual(
            raw["processes"]["hyprctl"],
            {"status": 4, "stdout": "partial\n", "stderr": "unavailable\n"},
        )
        self.assertIn("unavailable", raw["failure"])

    def test_interrupt(self):
        for reason in ("timeout", "cancelled"):
            root = self.tools()
            case = dict(fixture(), scenario="stall")
            timer = threading.Timer(0.2, os.kill, args=(os.getpid(), signal.SIGTERM))
            with patch.dict(m.LIMITS, readiness=0.3 if reason == "timeout" else 2):
                if reason == "cancelled":
                    timer.start()
                try:
                    raw = m.execute(root, "readiness", case)
                finally:
                    timer.cancel()
                    if timer.ident is not None:
                        timer.join()
            self.assertEqual(raw["failure"], reason)
            self.assertIn("wp_drm", raw["processes"]["test-client"]["stdout"])
            self.assertFalse((root / "capture").exists())

    def test_change(self):
        root = self.tools()
        case = fixture()
        m.execute(root, "readiness", case)
        case["cards"][0]["connectors"][0]["crtc"] += 1
        raw = m.execute(root, "capture", case)
        self.assertEqual(raw["failure"], "configuration changed")
        self.assertFalse(raw["reads"])
        m.replay(root, "partial", "synthetic")

    def test_replay(self):
        root = self.tools()
        case = fixture()
        m.execute(root, "readiness", case)
        with self.assertRaises(ValueError):
            m.execute(root, "capture")
        raw = m.execute(root, "capture", case)
        self.assertIsNone(raw["failure"])
        self.assertEqual(len(raw["reads"]), 32)
        self.assertEqual(
            m.replay(root, "one", "synthetic"), m.replay(root, "two", "synthetic")
        )
        for name in (
            "capture/observations.json",
            "readiness/manifest.json",
            "courier",
            "manifest.json",
        ):
            path = root / name
            data = path.read_bytes()
            path.write_bytes(data + b" ")
            with self.assertRaises(ValueError):
                m.replay(root, "bad", "synthetic")
            path.write_bytes(data)
