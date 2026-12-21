import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import acceptance as gates
import run

# isort: split
from runner import supervise


class Qualification(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.failed = set()
        self.missing = set()

    def test_layout_boundaries(self):
        path = self.root / "6.8.0-layout"
        path.mkdir()
        (path / "exit.json").write_text('{"status":"clean","code":0}')
        for size, limit in gates.LAYOUT.items():
            for delta, status in ((0, "PASS"), (0.001, "FAIL")):
                lines = ["6.8.0 DejaVu Sans / DejaVu Sans Mono", "header"]
                for i in range(-2, 10):
                    ms = 9999 if i < 0 else limit + delta if i == 9 else 1
                    lines.append(f"{size} {i} 1 1 1 {ms} 0 0 1 1 0")
                (path / "stdout").write_text("\n".join(lines))
                self.assertEqual(
                    gates.layout(self.root, "6.8.0", size)["status"], status
                )
        self.assertEqual(gates.distribution(range(1, 101))["95"], 95)

    def test_first_frame(self):
        for size, limit in gates.FIRST.items():
            for delta, status in ((0, "PASS"), (0.001, "FAIL")):
                row = {
                    "kind": "hardware",
                    "device": "GPU",
                    "firstMs": limit + delta,
                    "stale": False,
                    "obsolete": 0,
                }
                with (
                    patch.object(gates, "read", return_value=row),
                    patch.object(gates, "outcome", return_value=True),
                    patch.object(gates, "limits"),
                ):
                    case = gates.graphics(self.root, "6.8.0", "vulkan", size, False)
                self.assertEqual(case["status"], status)

    def test_missing_and_stale(self):
        self.assertEqual(
            gates.graphics(self.root, "6.8.0", "opengl", 102400, False)["status"],
            "INCOMPLETE",
        )
        phase = {
            "preparations": 1,
            "paints": 1,
            "uploads": 1,
            "evictions": 0,
            "gpuEvictions": 0,
            "cpuEvictions": 0,
        }
        t = {
            "submissionNs": 1,
            "publicationNs": 2,
            "compositionNs": 3,
            "swapNs": 4,
            "layoutNs": 5,
            "rasterNs": 1,
            "creationNs": 1,
            "revision": 1,
            "document": 2,
            "generation": 4,
            "initial": dict(phase, elapsedNs=6),
            "forward": dict(phase, elapsedNs=7),
            "reverse": dict(phase, elapsedNs=8),
        }
        r = {
            "items": 512,
            "queue": 1,
            "delegates": 0,
            "obsolete": 0,
            "rssKiB": 1,
            "cpu": gates.BUDGET,
            "gpu": 1,
            "prepared": 1,
            "sustained": dict(phase, elapsedNs=9),
            "frames": [
                {"submissionNs": 250000000 + i, "swapNs": 250000001 + i, "serial": i}
                for i in range(2)
            ],
        }
        row = gates.sample(t, r, False)
        gates.limits(row, self.failed, self.missing, False)
        self.assertEqual(self.failed, {"stale"})
        self.assertFalse(self.missing)
        row.update(items=513, cpu=gates.BUDGET + 1, uploads=1, paints=1, preparations=1)
        gates.limits(row, self.failed, self.missing, False)
        self.assertEqual(
            self.failed, {"stale", "items", "preparations", "uploads", "paints"}
        )
        self.assertTrue(self.missing)
        del t["compositionNs"]
        with self.assertRaises(KeyError):
            gates.sample(t, r, False)

    def test_feedback(self):
        m = {
            "missing": 0,
            "compliance": [0.95, 0.99],
            "stalls": 0,
            "edgeStall": False,
            "swaps": {"100": 100000000},
        }
        gates.pacing(m, self.failed, self.missing)
        self.assertEqual(gates.verdict(self.failed, self.missing), "PASS")
        m.update(missing=1)
        gates.pacing(m, self.failed, self.missing)
        self.assertEqual(gates.verdict(self.failed, self.missing), "INCOMPLETE")
        m.update(missing=0, compliance=[0.949, 0.989], stalls=1)
        gates.pacing(m, self.failed, self.missing)
        self.assertEqual(len(self.failed), 3)
        self.assertEqual(gates.verdict(self.failed, self.missing), "FAIL")

    def test_association(self):
        data = {"frames": [{}], "surfaceId": 2, "observerId": 1, "requests": [4, 5]}
        (self.root / "stdout").write_text("{}\n{}\n" + json.dumps(data))
        trace = "wp_presentation#1.feedback(wl_surface#2, new id wp_presentation_feedback#4)\nwl_surface#2.attach(wl_buffer#3)\nwl_surface#2.commit()\n"
        full = trace + trace.replace("#4", "#5")
        (self.root / "stderr").write_text(full)
        self.assertEqual(gates.association(self.root), 2)
        for bad in (
            full + trace,
            full.replace("#4", "#6"),
            full.replace("attach", "damage"),
            full.replace("surface#2", "surface#8"),
        ):
            (self.root / "stderr").write_text(bad)
            with self.assertRaises(ValueError):
                gates.association(self.root)

    @patch.object(run, "compatible")
    @patch.object(run, "validate_native", return_value="GPU")
    @patch.object(run, "association")
    @patch.object(run, "attempt")
    def test_session(self, attempt, association, validate, compatible):
        attempt.return_value = (self.root, "clean")
        run.session(self.root)
        calls = [c.args[1:5] for c in attempt.call_args_list]
        self.assertEqual(calls[:4], [(v, a, 102400, "trace") for v, a in run.PAIRS])
        self.assertEqual(len(calls), 148)
        self.assertEqual(association.call_count, 4)
        self.assertEqual(len(set(calls)), 148)

    def test_early_stop(self):
        for error in (ValueError("association"), KeyboardInterrupt()):
            with (
                patch.object(run, "compatible"),
                patch.object(
                    run, "attempt", return_value=(self.root, "clean")
                ) as attempt,
                patch.object(run, "validate_native", return_value="GPU"),
                patch.object(run, "association", side_effect=[1, error]),
                self.assertRaises(type(error)),
            ):
                run.session(self.root)
            self.assertEqual(attempt.call_count, 2)
            state = json.loads((self.root / "session.json").read_text())
            self.assertEqual(state["status"], "interrupted")
            self.assertEqual(len(state["completed"]), 1)
            self.assertEqual(
                json.loads((self.root / "report.json").read_text())["status"],
                "INCOMPLETE",
            )

    def test_native_coverage(self):
        t = {"compositionNs": 1, "reverse": {"elapsedNs": 8}}
        frames = [
            {
                "serial": i,
                "submissionNs": ns,
                "swapNs": ns + 1,
                "presentation": "presented",
                "presentedNs": ns + 20,
                "sequence": i + 1,
                "refreshNs": 4166650,
            }
            for i, ns in enumerate(range(2000000000, 7000000000, 100000000))
        ]
        r = {
            "originNs": 1,
            "motionOffsetNs": 9,
            "monotonic": True,
            "requests": list(range(1, len(frames) + 2)),
            "first": {
                "presentation": "presented",
                "presentedNs": 3,
                "sequence": 0,
                "refreshNs": 0,
            },
            "sustained": {"elapsedNs": 7000000010},
            "frames": frames,
        }
        self.assertFalse(gates.native_motion(r, t)["edgeStall"])
        frames[-1]["presentation"] = "discarded"
        self.assertTrue(gates.native_motion(r, t)["edgeStall"])
        for state in ("discarded", "missing"):
            r["first"]["presentation"] = state
            with self.assertRaisesRegex(ValueError, "first presentation"):
                gates.native_motion(r, t)

    def test_missing_feedback(self):
        row = {
            "kind": "hardware",
            "obsolete": 0,
            "stale": False,
            "motion": {"missing": 1},
        }
        with (
            patch.object(gates, "read", return_value=row),
            self.assertRaisesRegex(ValueError, "missing feedback"),
        ):
            gates.validate_native(self.root, "clean", "6.8.0", "opengl", 102400)

    def test_timeout_and_crash(self):
        self.assertEqual(
            supervise(
                [sys.executable, "-c", "import time; time.sleep(5)"],
                self.root,
                os.environ,
                0.1,
            ),
            "timeout",
        )
        gates.outcome(self.root, self.failed, self.missing)
        self.assertEqual(gates.verdict(self.failed, self.missing), "FAIL")
        (self.root / "exit.json").write_text(
            json.dumps({"status": "signal", "code": -11})
        )
        with self.assertRaises(ValueError):
            gates.validate_native(self.root, "signal", "6.8.0", "vulkan", 102400)
        self.assertFalse(gates.outcome(self.root, self.failed, self.missing))
        self.assertIn("signal (-11)", self.failed)

    def test_native_stops_without_relaunch(self):
        with (
            patch.object(run, "BASE", self.root),
            patch.object(run, "compatible"),
            patch.object(run, "attempt", return_value=(self.root, "timeout")) as launch,
            patch.object(run.resource, "setrlimit"),
            patch.object(run.signal, "signal"),
            patch.object(
                sys, "argv", ["run.py", "session", "--authorized-idle-wayland"]
            ),
            self.assertRaisesRegex(ValueError, "stop: timeout"),
        ):
            run.main()
        launch.assert_called_once()

    def test_monitor_change(self):
        monitor = {
            "focused": True,
            "name": "eDP-1",
            "width": 2560,
            "height": 1600,
            "activeWorkspace": {},
            "specialWorkspace": {},
            "scale": 1.25,
            "refreshRate": 240,
        }
        with patch.object(run.subprocess, "check_output") as read:
            read.return_value = json.dumps([monitor])
            run.display(self.root)
            read.return_value = json.dumps([dict(monitor, scale=1)])
            with self.assertRaisesRegex(ValueError, "display changed"):
                run.display(self.root)

    def test_software(self):
        self.assertEqual(
            gates.hardware({"device": "Mesa llvmpipe", "deviceType": 0}), "software"
        )
        self.assertEqual(
            gates.hardware({"device": "unidentified", "deviceType": 0}), "unknown"
        )


if __name__ == "__main__":
    unittest.main()
