import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import diagnose
import publication_cd as cd
import run
import test_cadence_analysis
import test_publication
from publication import reconstruct


def drain():
    raw = test_publication.evidence()
    raw.update(motionOffsetNs=1, sustained={"elapsedNs": 670000001})
    raw["startup"].update(motionNs=1, updates=[{"returnNs": 18000000}])
    for r in raw["startup"]["renders"]:
        r.update(tick=0, swapNs=r["syncEndNs"] + 1)
    trace = raw["updateTrace"]
    trace["events"][-1:] = [
        [19000000, "endMotion", 0, False],
        [169000000, "settled", 0, False],
        [170000000, "delivery", 0, False],
        [170000001, "delivered", 0, False],
    ]
    trace["count"] = len(trace["events"])
    return raw


class PublicationCD(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_schedule(self):
        jobs = list(cd.jobs(True))
        self.assertEqual(len(set(jobs)), 26)
        self.assertEqual(
            [j[-1].rsplit("-", 1)[1] for j in jobs],
            [cd.POLICY[c] for c in "CDDCCD" + "CDDC" * 5],
        )
        self.assertEqual(
            [j[-1] for j in cd.jobs(False)],
            ["100-every", "100-coalesced", "125-every", "125-coalesced"],
        )

    def test_conflicts(self):
        for args in (
            "--publication-cd --reader-ac x",
            "--publication-cd --replay x",
            "--publication-cd --publication-cd-analysis x",
            "--publication-cd publication-01",
            "--publication-cd --authorized-idle-wayland x",
            "--reader-ac publication-01",
            "--publication-cd-analysis x y",
        ):
            with (
                patch("sys.argv", ["diagnose", *args.split()]),
                contextlib.redirect_stderr(io.StringIO()),
                self.assertRaises(SystemExit),
            ):
                diagnose.main()

    def test_guards(self):
        base = self.root / "6.12.0"
        driver = base / "pacing-driver"
        driver.mkdir(parents=True)
        cache = f"CMAKE_BUILD_TYPE:STRING=Release\nCMAKE_PREFIX_PATH:UNINITIALIZED={cd.ac.ROOT}/build/qt-6.12.0\n"
        flags = "".join(
            f"{k}:BOOL=ON\n"
            for k in (
                "M55_UPDATES",
                "M56_ALIGNMENT",
                "M57_PHASE",
                "M59_READER",
                "M511_PUBLICATION",
            )
        )
        binary = self.root / "viewer"
        binary.write_bytes(b"changed")
        for parent, child, error in [
            (cache.replace("Release", "Debug"), cache + flags, "SDK"),
            (cache, cache.replace("6.12", "6.8") + flags, "SDK"),
            (cache, cache + flags.replace("M511", "M512"), "instrumentation"),
            (cache, cache + flags, "checksum"),
        ]:
            (base / "CMakeCache.txt").write_text(parent)
            (driver / "CMakeCache.txt").write_text(child)
            with (
                patch.object(cd, "BASE", self.root),
                patch.object(cd, "BINARIES", {str(binary): "bad"}),
                self.assertRaisesRegex(ValueError, error),
            ):
                cd.build()

    def test_environment_and_display(self):
        with (
            patch.dict(
                os.environ,
                M59_REPEAT="1",
                WAYLAND_DEBUG="1",
                QT_SCALE_FACTOR="2",
                QT_SCREEN_SCALE_FACTORS="2",
            ),
            patch("run.supervise", return_value="clean") as child,
            patch("run.display") as display,
            patch("reader_ac.screen") as screen,
            contextlib.redirect_stdout(io.StringIO()),
        ):
            for v, api, mode, index in cd.jobs(True):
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
                    publication_cd=True,
                )
                cmd, _, env = child.call_args.args
                self.assertEqual(cmd[0], cd.BASE / v / "pacing-driver/viewer")
                self.assertEqual(cmd[-1], "--" + variant)
                self.assertFalse(
                    {"M59_REPEAT", "QT_SCALE_FACTOR", "QT_SCREEN_SCALE_FACTORS"}
                    & env.keys()
                )
                self.assertEqual("WAYLAND_DEBUG" in env, index.startswith("trace"))
            self.assertEqual(display.call_count, 52)
            self.assertEqual(screen.call_count, 26)

    def test_feedback_drain(self):
        projected, counts, _ = reconstruct(
            drain(), "coalesced", checkpoint=True, native=True
        )
        self.assertEqual(counts["fallback"], 1)
        self.assertEqual(counts["drainEvents"], 2)
        self.assertEqual(projected["updateTrace"]["events"][-1][1], "delivered")
        for name in ("settled", "published", "layout", "fallback", "defer", "early"):
            raw = drain()
            raw["updateTrace"]["events"][-1][1] = name
            with self.assertRaisesRegex(ValueError, "late work"):
                reconstruct(raw, "coalesced", checkpoint=True, native=True)

    def test_drain_sync(self):
        raw = drain()
        raw["startup"]["renders"].append(
            {
                "syncStartNs": 171000000,
                "syncEndNs": 171000001,
                "swapNs": 171000010,
                "tick": 0,
            }
        )
        raw["publication"]["sync"].append([5, 2])
        trace = raw["updateTrace"]
        trace["generations"].append([2, 2, 2, 3, 3])
        _, counts, _ = reconstruct(raw, "coalesced", checkpoint=True, native=True)
        self.assertEqual(counts["drainSyncs"], 1)
        trace["generations"][-1][-1] = 2
        with self.assertRaisesRegex(ValueError, "late composition"):
            reconstruct(raw, "coalesced", checkpoint=True, native=True)

    def test_checkpoint(self):
        for change in (
            "pending",
            "early",
            "stale",
            "swap",
            "short",
            "fallback",
            "prefetch",
        ):
            raw = drain()
            trace = raw["updateTrace"]
            marker = trace["events"][-3]
            if change == "pending":
                marker[2] = 1
            if change == "early":
                marker[0] = 20000000
            if change == "stale":
                trace["generations"][-1][-1] = 2
            if change == "swap":
                raw["startup"]["renders"][-1]["swapNs"] = 170000000
            if change == "short":
                raw["sustained"]["elapsedNs"] -= 50000000
            if change == "fallback":
                next(e for e in trace["events"] if e[1] == "fallback")[0] -= 1
            if change == "prefetch":
                next(e for e in reversed(trace["events"]) if e[1] == "pubFlags")[2] = 63
            with self.subTest(change=change), self.assertRaises(ValueError):
                reconstruct(raw, "coalesced", checkpoint=True, native=True)

    def test_feedback(self):
        fixture = test_cadence_analysis.Diagnostics()
        fixture.setUp()
        raw = fixture.raw
        raw["first"] = {}
        for frame in [raw["first"], *raw["frames"]]:
            frame["refreshNs"] = 4166649
        cd.check_feedback(raw, fixture.trace(), "every")
        for frame in [raw["first"], *raw["frames"]]:
            with (
                patch.dict(frame, refreshNs=0),
                self.assertRaisesRegex(ValueError, "refresh"),
            ):
                cd.check_feedback(raw, fixture.trace(), "every")
        raw["frames"][1]["presentation"] = "discarded"
        with self.assertRaises(ValueError):
            cd.check_feedback(raw, fixture.trace(), "every")

    def test_interruption_and_replay(self):
        with (
            patch("publication_cd.build", side_effect=KeyboardInterrupt),
            contextlib.redirect_stdout(io.StringIO()),
            self.assertRaises(KeyboardInterrupt),
        ):
            diagnose.collect(
                self.root, True, True, diagnose.TARGET, publication_cd=True
            )
        report = json.loads((self.root / "report.json").read_text())
        self.assertEqual(report["current"], "6.12.0-vulkan-A-trace-every")
        self.assertEqual(report["status"], "interrupted")
        with self.assertRaises(ValueError):
            diagnose.replay(self.root)
        with self.assertRaises(ValueError):
            cd.analysis(
                self.root, dict(report, status="complete", schedule="reader-ac-v1")
            )

    def test_altered_and_mixed(self):
        def launch(root, v, api, size, index, native, trace, mode, *args, **options):
            (root / diagnose.name(v, api, mode, index)).mkdir()

        row = {
            "device": diagnose.GPU,
            "reader": {"traversal": {}},
            "status": "SMOKE",
            "sha256": "original",
        }
        with (
            patch("diagnose.attempt", side_effect=launch),
            patch("publication_cd.build") as build,
            patch("diagnose.analyze", return_value=row),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            report = diagnose.collect(
                self.root, False, True, diagnose.TARGET, publication_cd=True
            )
            self.assertEqual(build.call_count, 4)
            self.assertEqual(diagnose.replay(self.root), report)
            row["sha256"] = "changed"
            with self.assertRaisesRegex(ValueError, "report changed"):
                diagnose.replay(self.root)
            (self.root / "other").mkdir()
            with self.assertRaisesRegex(ValueError, "mixed"):
                diagnose.replay(self.root)
