import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import diagnose
import reader_ac as ac
import run


class ReaderAC(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_schedule(self):
        jobs = list(ac.jobs(True))
        self.assertEqual(len(set(jobs)), 26)
        self.assertEqual(
            [j[-1].rsplit("-", 1)[1] for j in jobs],
            [ac.POLICY[c] for c in "ACCAAC" + "ACCA" * 5],
        )
        self.assertEqual([j[-1] for j in jobs[:2]], ["trace-control", "trace-every"])
        self.assertEqual(len(list(ac.jobs(False))), 4)

    def test_options(self):
        for arg in (
            "--updates",
            "--pair",
            "--paired",
            "--reader-ac-analysis",
            "--replay",
            "--alignment-timing",
        ):
            with (
                patch("sys.argv", ["diagnose", "--reader-ac", arg, "x"]),
                contextlib.redirect_stderr(io.StringIO()),
                self.assertRaises(SystemExit),
            ):
                diagnose.main()

    def test_screen(self):
        baseline = {
            "name": "eDP-1",
            "width": 2560,
            "height": 1600,
            "scale": 1.25,
            "refreshRate": 240.00101,
            "activeWorkspace": {"name": "6", "id": 6, "type": "normal"},
            "specialWorkspace": {"name": "", "address": "", "type": ""},
        }

        def save(**change):
            (self.root / "display.json").write_text(json.dumps({**baseline, **change}))

        save()
        ac.screen(self.root)
        for change in (
            {"refreshRate": 240},
            {"scale": 1},
            {"activeWorkspace": {"id": 5}},
            {"specialWorkspace": {"name": "x"}},
        ):
            save(**change)
            with self.assertRaises(ValueError):
                ac.screen(self.root)

    def test_build(self):
        for cache in ("Debug", "Release"):
            with (
                patch.object(
                    Path,
                    "read_text",
                    return_value=f"CMAKE_BUILD_TYPE:STRING={cache}\nCMAKE_PREFIX_PATH:UNINITIALIZED={ac.ROOT}/build/qt-6.12.0",
                ),
                self.assertRaises(ValueError),
            ):
                ac.build()
        with self.assertRaisesRegex(ValueError, "identity"):
            ac.evidence({}, {"reader": {"version": 1, "repeat": True}}, "every", 1)

    def test_launch(self):
        with (
            patch.dict(os.environ, M59_REPEAT="1", WAYLAND_DEBUG="client"),
            patch("run.supervise", return_value="clean") as child,
            patch("run.display"),
            patch("reader_ac.screen"),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            for v, api, mode, index in ac.jobs(True):
                variant = index.rsplit("-", 1)[1]
                run.attempt(
                    self.root,
                    v,
                    api,
                    102400,
                    index,
                    True,
                    index.startswith("trace"),
                    mode,
                    True,
                    variant=variant,
                    reader_scale=1.25,
                )
                cmd, _, env = child.call_args.args
                self.assertEqual(cmd[-1], "--" + variant)
                self.assertNotIn("M59_REPEAT", env)
                self.assertEqual("WAYLAND_DEBUG" in env, index.startswith("trace"))
            self.assertEqual(child.call_count, 26)

    def test_stop(self):
        for status, failures in [
            ("FAIL", ["stall >100 ms"]),
            ("INCOMPLETE", ["presentation feedback"]),
            ("FAIL", ["within 2 refresh periods"]),
        ]:
            with patch(
                "diagnose.analyze",
                return_value={
                    "device": diagnose.GPU,
                    "reader": {"traversal": {}},
                    "status": status,
                    "failures": failures,
                },
            ):
                report = diagnose.collect(
                    self.root, True, pair=diagnose.TARGET, reader_ac=True
                )
                self.assertEqual(
                    len(report["attempts"]),
                    26 if failures[0].startswith("within") else 1,
                )
        with (
            patch("reader_ac.build", side_effect=KeyboardInterrupt),
            contextlib.redirect_stdout(io.StringIO()),
            self.assertRaises(KeyboardInterrupt),
        ):
            diagnose.collect(self.root, True, True, diagnose.TARGET, reader_ac=True)
        self.assertEqual(
            json.loads((self.root / "report.json").read_text())["status"], "interrupted"
        )

    def test_pacing_boundaries(self):
        from acceptance import motion, pacing

        def evaluate(gaps):
            frames = []
            stamp = 2_000_000_000
            for i, gap in enumerate([0, *gaps]):
                stamp += gap
                frames.append(
                    {
                        "serial": i,
                        "presentation": "presented",
                        "presentedNs": stamp,
                        "submissionNs": stamp,
                        "swapNs": stamp,
                        "sequence": i,
                        "refreshNs": 100,
                    }
                )
            result = motion(frames)
            failed = set()
            pacing(dict(result, edgeStall=False), failed, set())
            return failed

        gaps = [110] * 95 + [200] * 4 + [201]
        self.assertFalse(evaluate(gaps))
        self.assertEqual(evaluate([111, *gaps[1:]]), {"within 1.1 refresh periods"})
        self.assertEqual(evaluate([*gaps[:-2], 201, 201]), {"within 2 refresh periods"})
        self.assertNotIn("stall >100 ms", evaluate([100_000_000]))
        self.assertIn("stall >100 ms", evaluate([100_000_001]))

    def test_replay(self):
        def launch(root, v, api, size, index, native, trace, mode, *args, **kwargs):
            (root / diagnose.name(v, api, mode, index)).mkdir()

        row = {"device": diagnose.GPU, "reader": {"traversal": {}}, "status": "PASS"}
        with (
            patch("diagnose.attempt", side_effect=launch),
            patch("reader_ac.build"),
            patch("diagnose.analyze", return_value=row),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            report = diagnose.collect(
                self.root, True, True, diagnose.TARGET, reader_ac=True
            )
            self.assertEqual(diagnose.replay(self.root), report)
            row["status"] = "FAIL"
            with self.assertRaisesRegex(ValueError, "report changed"):
                diagnose.replay(self.root)

    def test_checksum(self):
        cache = [
            "CMAKE_BUILD_TYPE:STRING=Release",
            f"CMAKE_PREFIX_PATH:UNINITIALIZED={ac.ROOT}/build/qt-6.12.0",
        ]
        cache.extend(
            key + ":BOOL=ON"
            for key in ("M55_UPDATES", "M56_ALIGNMENT", "M57_PHASE", "M59_READER")
        )
        with (
            patch.object(Path, "read_text", return_value="\n".join(cache)),
            patch.object(Path, "read_bytes", return_value=b"changed"),
            self.assertRaisesRegex(ValueError, "checksum"),
        ):
            ac.build()

    def test_analysis(self):
        import presentation

        row = {
            "process": "test",
            "first": "swap",
            "recovery": "flatNormal",
            "metrics": {"gap": 100_000_000},
            "outstanding": {"submissionNs": 1},
            "withinFast": True,
            "withinTwo": True,
            "alignment": "none",
            "publication": "none",
            "delta": 1,
            "swapClass": "long",
        }
        stats = presentation.comparison_summary([row])
        self.assertEqual(stats["compliance"], [1, 1])
        self.assertEqual(stats["stalls"], 0)
        self.assertIsNone(presentation.comparison_summary([]))
