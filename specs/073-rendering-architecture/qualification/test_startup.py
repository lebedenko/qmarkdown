import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import diagnose
from startup import capture, phases, summary


class Startup(unittest.TestCase):
    def setUp(self):
        self.t = {
            "compositionNs": 20,
            "initial": {"elapsedNs": 30},
            "forward": {"elapsedNs": 40},
            "reverse": {"elapsedNs": 50},
        }
        self.s = {
            "version": 1,
            "overflow": False,
            "documentNs": 100,
            "motionNs": 1000,
            "warmupNs": 250000000,
            "endNs": 1250000000,
            "updates": [],
            "renders": [],
        }
        self.raw = {"motionOffsetNs": 899, "startup": self.s, "frames": []}
        for i, ms in enumerate([-0.001, 0, 90, 100, 240, 250, 260, 1249]):
            start = int(ms * 1e6)
            times = {
                "syncStartNs": start + 3,
                "syncEndNs": start + 4,
                "renderStartNs": start + 5,
                "submissionNs": start + 6,
                "swapNs": start + 7,
            }
            self.s["renders"].append(
                {"tick": i, **{k: v + 1000 for k, v in times.items()}}
            )
            if i:
                self.s["updates"].append(
                    {
                        "advanceNs": start,
                        "requestNs": start + 1,
                        "updatedNs": start + 2,
                        "returnNs": start + 8 if ms != 1249 else self.s["endNs"],
                    }
                )
            if ms >= 250:
                self.raw["frames"].append(
                    {
                        "serial": i - 5,
                        "tick": i,
                        "advanceNs": start,
                        "requestNs": start + 1,
                        "refreshNs": 2,
                        **times,
                    }
                )

    def test_windows(self):
        result = capture(self.t, self.raw, False)
        self.assertEqual(result["unarmedSerials"], [0])
        self.assertEqual(result["first"]["tick"], 1)
        self.assertEqual(result["wholeMotion"]["transitions"], [[5, "long"]])
        self.assertEqual(result["wholeMotion"]["nominal240Hz"], 4)
        self.assertEqual(
            [w["incomplete"] for w in result["windows"]], [False, True, True, False]
        )
        self.assertEqual(result["measured"]["all"]["pairs"], 2)
        self.assertEqual(result["measured"]["all"]["wake"]["50"], 0.000001)
        self.assertEqual(result["boundariesNs"]["measurement"], 250001000)
        self.assertEqual(
            result, capture(self.t, json.loads(json.dumps(self.raw)), False)
        )

    def test_reject_invalid_records(self):
        for obj, key, value in [
            (self.s, "version", 2),
            (self.s, "overflow", True),
            (self.s, "motionNs", 999),
            (self.s, "documentNs", 110),
            (self.s, "warmupNs", 1),
            (self.s, "renders", self.s["renders"][:-1]),
            (self.s["renders"][1], "tick", 2),
            (self.s["renders"][1], "syncEndNs", 1),
            (self.s["updates"][1], "updatedNs", 0),
            (self.s["updates"][-1], "returnNs", 1249999999),
            (self.raw["frames"][0], "swapNs", 5),
            (self.t, "compositionNs", 31),
        ]:
            with (
                self.subTest(key=key),
                patch.dict(obj, {key: value}),
                self.assertRaises(ValueError),
            ):
                capture(self.t, self.raw, False)

    def test_baseline(self):
        a, b, c = self.raw["frames"]
        row = phases(a, b)
        self.assertEqual(row.pop("interval"), sum(row.values()))
        self.assertEqual(row["requestToSync"], 2)
        b["refreshNs"] = 3
        self.assertEqual(summary([a, b, c])["transitions"], [[1, "short"], [2, "long"]])
        with self.assertRaisesRegex(ValueError, "neighbor"):
            summary([a, c])
        with self.assertRaisesRegex(ValueError, "phase order"):
            phases(b, a)

    def test_native_windows(self):
        self.s.update(warmupNs=2000000000, endNs=7000000000)
        for r in self.s["renders"][1:]:
            for key in r:
                if key.endswith("Ns"):
                    r[key] = 1000 + 8 * (r[key] - 1000)
        for u in self.s["updates"]:
            for key in u:
                u[key] *= 8
        for f in self.raw["frames"]:
            for key in f:
                if key.endswith("Ns"):
                    f[key] *= 8
        # Last tick now falls beyond the measurement boundary.
        self.raw["frames"].pop()
        result = capture(self.t, self.raw, True)
        self.assertEqual(len(result["windows"]), 21)
        self.assertEqual(result["windows"][-1]["long"], 2)

    def test_isolated_selection_and_replay(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            driver = base / "6.12.0/pacing-driver"
            driver.mkdir(parents=True)
            (driver / "CMakeCache.txt").write_text(
                "CMAKE_BUILD_TYPE:STRING=Release\n"
                f"CMAKE_PREFIX_PATH:UNINITIALIZED={diagnose.ROOT}/build/qt-6.12.0\n"
            )
            with (
                patch.object(diagnose, "OUTPUT", base),
                patch.object(diagnose, "BASE", base),
                patch("sys.argv", ["diagnose", "--startup", "session"]),
                patch("sys.stdout", io.StringIO()),
                patch("signal.signal"),
                patch("resource.setrlimit"),
                patch.object(diagnose, "attempt") as launch,
                patch.object(
                    diagnose,
                    "analyze",
                    return_value={"status": "SMOKE", "device": "GPU"},
                ),
            ):
                diagnose.main()
                launch.assert_called_once_with(
                    base / "session",
                    "6.12.0",
                    "vulkan",
                    102400,
                    "0",
                    False,
                    False,
                    "A",
                    True,
                )
                self.assertEqual(
                    diagnose.replay(base / "session")["schedule"], "startup-v1"
                )

    def test_schedule(self):
        for native in (True, False):
            jobs = list(diagnose.schedule(native, diagnose.TARGET, startup=True))
            self.assertTrue(all(j[:3] == ("6.12.0", "vulkan", "A") for j in jobs))
            self.assertEqual(
                [j[-1] for j in jobs],
                ["trace", "-2", "-1", *map(str, range(10))] if native else ["0"],
            )
        for arg in [
            "--replay",
            "--paired",
            "--frames",
            "--phases",
            "--compare",
            "--pair=6.12.0-vulkan",
        ]:
            with (
                patch("sys.argv", ["diagnose", "--startup", arg, "session"]),
                patch("sys.stderr", io.StringIO()),
                self.assertRaises(SystemExit),
            ):
                diagnose.main()
