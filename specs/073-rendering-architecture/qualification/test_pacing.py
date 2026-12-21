import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import diagnose
from pacing import correlations, timing


class Pacing(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.frames = []
        for i in range(3):
            start = 2000000000 + i * 8000000
            self.frames.append(
                {
                    "serial": i,
                    "tick": i + 5,
                    "advanceNs": start,
                    "requestNs": start + 1,
                    "syncStartNs": start + 2,
                    "syncEndNs": start + 3,
                    "renderStartNs": start + 4,
                    "submissionNs": start + 5,
                    "swapNs": start + 9,
                    "sequence": i * 2,
                    "presentation": "presented",
                    "presentedNs": start + 100,
                    "refreshNs": 4166650,
                }
            )

    def test_phase_order_and_association(self):
        report = timing(self.frames, "A")
        self.assertEqual(report["sequenceDeltas"], {"2": 2})
        self.assertEqual(report["renderEndToSwap"]["50"], 4)
        self.assertEqual(report["swapToNextRenderEnd"]["95"], 7999996)
        for key, value in (
            ("sequence", 5),
            ("serial", 0),
            ("tick", 5),
            ("requestNs", 1),
            ("syncEndNs", 2008000005),
            ("swapNs", 0),
            ("submissionNs", True),
            ("renderStartNs", None),
        ):
            bad = [self.frames[0], dict(self.frames[1], **{key: value}), self.frames[2]]
            with self.subTest(key=key), self.assertRaises(ValueError):
                timing(bad, "A")
        self.frames[-1]["tick"] += 1
        self.assertEqual(timing(self.frames, "D")["coalescedTicks"], 1)
        with self.assertRaisesRegex(ValueError, "swap trigger"):
            timing(self.frames, "A")

    def test_rotation(self):
        jobs = list(diagnose.schedule(True))
        self.assertEqual(len(set(jobs)), 128)
        self.assertEqual(jobs[0], ("6.12.0", "opengl", "A", "trace"))
        for i in range(0, 128, 32):
            self.assertEqual([j[3] for j in jobs[i : i + 4]], ["trace"] * 4)
            self.assertEqual([j[2] for j in jobs[i + 12 : i + 32 : 4]], list("ABCDA"))
            for mode in "ABCD":
                self.assertEqual(
                    [j[3] for j in jobs[i : i + 32] if j[2] == mode],
                    ["trace", "-2", "-1", "0", "1", "2", "3", "4"],
                )

    def test_interruption(self):
        (self.root / "exit.json").write_text('{"status":"exit","code":75}')
        for reason in (
            "activeChanged",
            "widthChanged",
            "heightChanged",
            "screenChanged",
            "geometryChanged",
            "refreshRateChanged",
            "effectiveDevicePixelRatio",
        ):
            (self.root / "stderr").write_text(
                "noise\ndesktop interrupted: " + reason + "\n"
            )
            with self.assertRaisesRegex(ValueError, reason):
                diagnose.clean(self.root)

    @patch.object(diagnose, "reference_screen", return_value="eDP-1")
    @patch.object(diagnose, "identity", return_value="hardware")
    def test_missing_and_malformed(self, *_):
        (self.root / "exit.json").write_text('{"status":"clean","code":0}')
        (self.root / "stderr").write_text("")
        meta = {"mode": "C", "device": "GPU", "screen": "eDP-1"}
        t = {"compositionNs": 1, "swapNs": 2, "reverse": {"elapsedNs": 5}}
        r = {
            "originNs": 1,
            "motionOffsetNs": 9,
            "monotonic": True,
            "requests": [1, 2, 3, 4],
            "first": {
                "presentation": "presented",
                "presentedNs": 4,
                "refreshNs": 0,
                "sequence": 0,
            },
            "sustained": {"elapsedNs": 7000000010},
            "frames": self.frames,
        }
        self.frames[1]["presentation"] = "missing"
        path = self.root / "stdout"
        path.write_text("\n".join(map(json.dumps, (meta, t, r))))
        args = self.root, True, "6.12.0", "opengl", "C", "0"
        self.assertEqual(diagnose.analyze(*args)["status"], "INCOMPLETE")
        path.write_text("{}\n{}\n{")
        with self.assertRaises(ValueError):
            diagnose.analyze(*args)

    @patch("builtins.print")
    @patch.object(diagnose, "attempt")
    @patch.object(
        diagnose, "analyze", return_value={"status": "SMOKE", "device": "GPU"}
    )
    def test_replay(self, analyze, attempt, _):
        diagnose.collect(self.root, False, True)
        saved = json.loads((self.root / "report.json").read_text())
        self.assertEqual(diagnose.replay(self.root), saved)
        with self.assertRaisesRegex(ValueError, "complete native"):
            diagnose.compare([self.root])
        self.assertEqual(attempt.call_count, 16)
        analyze.return_value = {"status": "INCOMPLETE", "device": "GPU"}
        with self.assertRaisesRegex(ValueError, "missing feedback"):
            diagnose.collect(self.root, True, True)
        self.assertEqual(attempt.call_count, 17)
        self.assertEqual(
            diagnose.collect(self.root, True),
            json.loads((self.root / "report.json").read_text()),
        )
        self.assertEqual(
            json.loads((self.root / "report.json").read_text())["status"], "interrupted"
        )

    def test_independent_rotations(self):
        combined = []
        for pair in ("6.12.0-opengl", "6.8.0-opengl", "6.8.0-vulkan", "6.12.0-vulkan"):
            jobs = list(diagnose.schedule(True, pair))
            self.assertEqual(len(jobs), 32)
            self.assertEqual({"-".join(j[:2]) for j in jobs}, {pair})
            self.assertEqual(
                "".join(j[2] for j in jobs), "ABCDCDABDABCABCDBCDACDABDABCABCD"
            )
            combined.extend(jobs)
        self.assertEqual(combined, list(diagnose.schedule(True)))

    @patch("sys.stderr", new_callable=io.StringIO)
    def test_invalid_arguments(self, _):
        pair = ["--pair", "6.12.0-opengl"]
        for args in (
            pair,
            ["--paired"],
            ["--paired", "--authorized-idle-wayland", *pair],
            ["--paired", "--pair", diagnose.TARGET, "--frames"],
            ["--frames", "--authorized-idle-wayland"],
            ["--compare", *pair],
            ["--replay", *pair],
            ["--authorized-idle-wayland", "--pair", "6.8-vulkan"],
            ["--compare", "../outside"],
            ["--replay", "extra"],
        ):
            with (
                self.subTest(args=args),
                patch("sys.argv", ["diagnose", *args, "session"]),
                self.assertRaises(SystemExit) as error,
            ):
                diagnose.main()
            self.assertEqual(error.exception.code, 2)

    def session(self, pair):
        path = self.root / (pair or "matrix")
        path.mkdir()
        result = diagnose.collect(path, True, pair=pair)
        (path / "report.json").write_text(json.dumps(result))
        return path

    @patch.object(diagnose, "analyze")
    @patch("sys.stdout", new_callable=io.StringIO)
    def test_comparison(self, output, analyze):
        analyze.return_value = {
            "status": "FAIL",
            "device": "GPU",
            "motion": {"compliance": [0.5, 1]},
        }
        pilot, a, b, c = map(self.session, diagnose.CONFIGS)
        diagnose.compare([pilot])
        self.assertIn(
            "Outstanding confirmations: 6.8.0-opengl, 6.8.0-vulkan, 6.12.0-vulkan",
            output.getvalue(),
        )
        self.assertEqual(output.getvalue().count("FAIL"), 20)
        output.truncate(0)
        output.seek(0)
        diagnose.compare([b, c, pilot, a])
        self.assertEqual(output.getvalue().count("FAIL 50.00%/100.00%"), 80)
        self.assertNotIn("Preliminary", output.getvalue())
        matrix = self.session(None)
        self.assertEqual(len(diagnose.replay(matrix)["attempts"]), 128)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            diagnose.compare([matrix, pilot])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            diagnose.compare([pilot, pilot])
        with self.assertRaisesRegex(ValueError, "pilot required"):
            diagnose.compare([a])
        path = a / "report.json"
        saved = json.loads(path.read_text())
        saved["attempts"].popitem()
        path.write_text(json.dumps(saved))
        with self.assertRaisesRegex(ValueError, "report changed"):
            diagnose.compare([pilot, a])

    @patch.object(diagnose, "analyze")
    def test_incompatible_devices(self, analyze):
        def row(path, native, version, *args, startup=False):
            return {"status": "PASS", "device": version}

        analyze.side_effect = row
        with self.assertRaisesRegex(ValueError, "incompatible devices"):
            diagnose.compare(
                [self.session("6.12.0-opengl"), self.session("6.8.0-opengl")]
            )

    @patch("sys.stdout", new_callable=io.StringIO)
    @patch.object(diagnose, "attempt")
    @patch.object(
        diagnose, "analyze", return_value={"status": "INCOMPLETE", "device": "GPU"}
    )
    def test_interrupted_pair(self, analyze, attempt, output):
        pair = "6.12.0-opengl"
        with self.assertRaisesRegex(ValueError, "missing feedback"):
            diagnose.collect(self.root, True, True, pair)
        report = diagnose.replay(self.root)
        self.assertEqual(report["status"], "interrupted")
        self.assertEqual(report["expectedAttempts"], 32)
        self.assertEqual(report["pair"], pair)
        self.assertIn("1/32", output.getvalue())
        with self.assertRaisesRegex(ValueError, "complete native"):
            diagnose.compare([self.root])
        attempt.assert_called_once()

    @patch.object(
        diagnose, "analyze", return_value={"status": "PASS", "device": diagnose.GPU}
    )
    def test_paired_replay(self, analyze):
        report = diagnose.collect(self.root, True, pair=diagnose.TARGET, paired=True)
        self.assertEqual(report["expectedAttempts"], 32)
        self.assertEqual(report["schedule"], "paired-v1")
        path = self.root / "report.json"
        path.write_text(json.dumps(report, sort_keys=True))
        analyze.reset_mock()
        replay = diagnose.replay(self.root)
        self.assertEqual(len(replay["attempts"]), 32)
        self.assertEqual(
            "".join(c.args[-2] for c in analyze.call_args_list),
            "ABCDDABCBCDAADCBDABCCBADBCDAADCB",
        )
        report["schedule"] = "unknown"
        path.write_text(json.dumps(report))
        with self.assertRaises(ValueError):
            diagnose.replay(self.root)
        analyze.return_value["device"] = "other"
        interrupted = diagnose.collect(
            self.root, True, pair=diagnose.TARGET, paired=True
        )
        self.assertEqual(interrupted["reason"], "device changed")

    def test_correlations(self):
        raw = {"frames": self.frames, "originNs": 10, "motionOffsetNs": 20}
        a, b, c = self.frames
        for f in self.frames:
            f["refreshNs"] = 4000000
        a["swapNs"] = a["submissionNs"] + 1999999
        b["swapNs"] = b["submissionNs"] + 2000000
        c["presentedNs"] += 1
        c["tick"] += 1
        self.assertEqual(timing(self.frames, "D")["coalescedTicks"], 1)
        result = correlations(raw)
        self.assertEqual(result["swapCounts"], {"short": 2, "long": 1})
        self.assertEqual([s["serial"] for s in result["segments"]], [0, 1, 2])
        self.assertEqual(result["latency"]["100"], 66)
        groups = result["following"]
        self.assertEqual(groups["short/within2"]["swapToNextSync"]["50"], 5999998)
        self.assertEqual(groups["long/over2"]["submissionInterval"]["95"], 8000000)
        self.assertEqual(groups["long/gap"]["nextLatency"]["50"], 66)
        a["presentedNs"] += 4000000
        b["presentedNs"] = a["presentedNs"] + 4400000
        self.assertIn("short/within1.1", correlations(raw)["following"])
        b["presentation"] = "discarded"
        result = correlations(raw)
        self.assertEqual(result["intervals"][0]["delta"], 4)
        self.assertNotIn("presentationInterval", result["following"]["all"])
        with self.assertRaisesRegex(ValueError, "clock origin"):
            correlations(dict(raw, originNs=True))
        with self.assertRaisesRegex(ValueError, "invalid interval"):
            correlations(dict(raw, motionOffsetNs=1000))
        b["presentation"] = "missing"
        with self.assertRaisesRegex(ValueError, "feedback"):
            correlations(raw)
