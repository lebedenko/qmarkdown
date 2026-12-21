import json
import unittest
from itertools import count
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import drift
import stability as s


class Schedule(unittest.TestCase):
    def test_balance(self):
        self.assertEqual(
            ["".join(pair) for pair in s.SESSIONS],
            ["OBFSBSOF", "SFBOFOSB", "FOSBSFBO", "BSOFOBFS"],
        )
        self.assertEqual(sum(s.SESSIONS, ()), sum(drift.SESSIONS, ()))
        for pair in s.SESSIONS:
            for block in pair:
                self.assertCountEqual(block, "OBSF")
        for i in (0, 2):
            for position in zip(*sum(s.SESSIONS[i : i + 2], ()), strict=True):
                self.assertCountEqual(position, "OBSF")

    def test_capture_and_replay(self):
        ticks = count(1, drift.IDLE)

        def snapshot():
            return {"start": next(ticks), "duration": 1, "uuid": "GPU-test"}

        def validate(path, mode, pre, post):
            return {"pre": pre, "windows": {"measurement": {"frames": 1}}}

        with (
            TemporaryDirectory() as folder,
            patch.object(drift.cd, "build"),
            patch.object(drift, "snapshot", snapshot),
            patch.object(drift, "validate", validate),
            patch.object(
                drift.reader,
                "launch",
                side_effect=lambda path, *a, **kw: path.write_text("fixture"),
            ) as launch,
            patch.object(drift.time, "sleep") as sleep,
            patch.object(drift.time, "monotonic_ns", side_effect=lambda: next(ticks)),
            patch.dict(drift.os.environ),
            patch("builtins.print"),
        ):
            base = Path(folder)
            viewer = base / "viewer"
            viewer.write_text("binary")
            module = f"{drift.gpu.VERSION}/src/QMarkdown/libQMarkdown.so"
            (base / module).parent.mkdir(parents=True)
            (base / module).write_text("module")
            binaries = {"m511/" + module: drift.o.digest(base / module)}
            pins = {
                "viewer": drift.o.digest(viewer),
                "uuid": "GPU-test",
                "binaries": binaries,
            }

            def run(capture=False):
                return drift.run(capture, base=base, sessions=s.SESSIONS, pins=pins)

            with (
                patch.object(drift, "BASE", base),
                patch.object(drift, "VIEWER", viewer),
                patch.object(drift.cd, "BINARIES", binaries),
            ):
                rows, intervals = run(True)
                self.assertEqual(run(), (rows, intervals))
                self.assertEqual([c.args for c in sleep.call_args_list], [(120,)] * 3)
                self.assertEqual(launch.call_count, 32)
                root = base / "isolated"
                manifest = json.loads((root / "manifest.json").read_text())
                for i, (start, end) in enumerate(intervals):
                    self.assertLess(manifest["sessions"][i]["end"], start)
                    self.assertLess(end, manifest["sessions"][i + 1]["start"])
                    idle = root / f"idle-{i + 1}.json"
                    idle.write_text(json.dumps([start, end - 1]))
                    with self.assertRaisesRegex(ValueError, "interval"):
                        run()
                    idle.write_text(json.dumps([start, end]) + "\n")
                (root / "3/01-F.jsonl").write_text("changed")
                with self.assertRaisesRegex(ValueError, "altered"):
                    run()
                with self.assertRaises(FileExistsError):
                    run(True)


class Quarters(unittest.TestCase):
    def test_limits(self):
        def window(n, t):
            return {"frames": n, "ns": {"swap": [t]}}

        first = [window(19, 101), window(21, 99), window(20, 100)]
        for n, t, expected in (
            (17, 105, True),
            (16, 106, True),
            (18, 106, False),
            (16, 104, False),
            (0, 105, None),
        ):
            self.assertIs(s.slowdown(first + [window(n, t)]), expected)
        with self.assertRaises(ValueError):
            s.slowdown(first)

    @patch("overhead.publication.reconstruct")
    def test_boundaries(self, _):
        q = 250_000_000
        renders = []
        for i, offset in enumerate((-1, 0, q - 1, q, 3 * q, 4 * q), 1):
            t = q + 100 + offset
            renders.append(
                {
                    "tick": 0 if i == 3 else i,
                    "submissionNs": t,
                    "swapNs": t + 1,
                    "renderStartNs": t - 2,
                    "syncStartNs": t - 4,
                    "syncEndNs": t - 3,
                }
            )
        raw = {
            "startup": {"motionNs": 100, "warmupNs": q, "renders": renders},
            "frames": [1, 2, 3],
        }
        windows = s.overhead.windows(raw, list(range(6)), quarters=True)
        self.assertEqual([w["frames"] for w in windows], [1, 1, 0, 1])
        self.assertEqual([w["gaps"] for w in windows], [1, 1, 0, 1])
        self.assertEqual(windows[1]["rate"], 100)
        self.assertEqual(windows[1]["ns"]["spacing"], [q] * 4)
        self.assertEqual(windows[1]["ns"]["gpu"], [3] * 4)
        self.assertIsNone(s.slowdown(windows))
        raw["frames"].append(4)
        with self.assertRaisesRegex(ValueError, "attribution"):
            s.overhead.windows(raw, None, quarters=True)


class Decisions(unittest.TestCase):
    def test_environment(self):
        rows = [
            {
                "windows": {"measurement": {"frames": 100}},
                "late": False,
                "pre": {"pstate": 5},
                "post": {"pstate": {"unavailable": "N/A"}},
            }
            for _ in range(32)
        ]
        sessions = [
            {
                "metrics": {"frames": [0, 100], "rate": [0, 10]},
                "blocks": {"rate": {"change": 0}},
                "frameChangePercent": 0,
            }
            for _ in range(4)
        ]

        def stable():
            return s.environment(rows, sessions)["stable"]

        self.assertTrue(stable())
        for key in ("rate", "frames"):
            sessions[0]["metrics"][key][1] += 5
            self.assertFalse(stable())
            sessions[0]["metrics"][key][1] -= 5
        for i, session in enumerate(sessions):
            session["frameChangePercent"] = -5
            self.assertEqual(stable(), i < 2)
        for session in sessions:
            session["frameChangePercent"] = 5
            session["blocks"]["rate"]["change"] = 5
        self.assertFalse(stable())
        for session in sessions:
            session["blocks"]["rate"]["change"] = -5
        self.assertTrue(stable())
        rows[0]["late"] = True
        self.assertFalse(stable())
        self.assertEqual(s.states(rows, "pre")["P5"]["late"], 1)
        rows[0]["late"] = None
        self.assertFalse(stable())

    def test_reversal(self):
        stats = {"percent": {"sessions": [-5, 5]}, "rate": {"sessions": [5, -4.99]}}
        self.assertEqual(s.reversals({"FS": {"stats": stats}}), {"FS": ["percent"]})

    def test_historical_pin(self):
        with (
            patch.object(s.overhead, "digest", return_value="changed"),
            self.assertRaisesRegex(ValueError, "manifest"),
        ):
            s.historical()
