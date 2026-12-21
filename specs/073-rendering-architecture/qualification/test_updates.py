import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import diagnose
import test_startup
from updates import classify, correlate, validate_trace


class Updates(unittest.TestCase):
    def setUp(self):
        fixture = test_startup.Startup()
        fixture.setUp()
        self.raw, self.times = fixture.raw, fixture.t
        s = self.raw["startup"]
        events = [
            [1, "animating", 0, False],
            [2, "layout", 1, False],
            [3, "published", 1, False],
            [3, "publication", 1, False],
            [3, "surfaceReturn", 1, True],
        ]
        for i in list(range(1, 61)) * 2:
            events.extend([[50, "traverse", i, False], [50, "traversed", i, True]])
        for i, u in enumerate(s["updates"], 1):
            start = s["motionNs"] + u["advanceNs"]
            events.extend(
                [
                    [start, "setter", i, False],
                    [start, "set", i, True],
                    [start + 1, "explicit", i, True],
                    [start + 2, "updated", i, True],
                    [start + 2, "delivery", 0, False],
                    [start + 2, "animating", 0, False],
                    [start + 6, "delivered", 0, False],
                ]
            )
            if i == 1:
                events.extend(
                    [
                        [1010, "layout", 2, False],
                        [1011, "published", 2, False],
                        [1012, "publication", 2, False],
                        [1013, "surfaceReturn", 2, True],
                        [1014, "delivery", 0, False],
                        [1015, "animating", 0, False],
                        [1020, "delivered", 0, False],
                    ]
                )
        s["renders"].insert(
            2,
            dict(
                s["renders"][0],
                syncStartNs=1016,
                syncEndNs=1017,
                renderStartNs=1018,
                submissionNs=1019,
                swapNs=1021,
            ),
        )
        self.raw["updateTrace"] = {
            "version": 1,
            "count": len(events),
            "events": events,
            "generations": [[v] * 5 for v in [1, 1, 2, 2, 2, 2, 2, 2, 2]],
        }

    def test_replay(self):
        with (
            tempfile.TemporaryDirectory() as temp,
            patch.object(diagnose, "identity", return_value="software"),
            patch.object(
                diagnose,
                "sample",
                return_value={
                    "stale": 0,
                    "obsolete": 0,
                    "preparations": 1,
                    "paints": 1,
                    "uploads": 1,
                },
            ),
            patch.object(diagnose, "timing", return_value={}),
        ):
            root = Path(temp)
            path = root / "6.12.0-vulkan-A-0"
            path.mkdir()
            (path / "exit.json").write_text('{"status":"clean","code":0}')
            self.raw.update(requests=[], monotonic=False)
            (path / "stdout").write_text(
                "\n".join(
                    map(
                        json.dumps,
                        [{"mode": "A", "device": "test"}, self.times, self.raw],
                    )
                )
            )
            result = diagnose.collect(root, False, pair=diagnose.TARGET, updates=True)
            self.assertEqual(result["status"], "complete", result.get("reason"))
            (root / "report.json").write_text(json.dumps(result))
            a = diagnose.update_analysis(root)
            self.assertEqual(a, diagnose.update_analysis(root))
            t = a[path.name]
            self.assertEqual(t["unarmed"]["count"], 2)
            self.assertEqual(t["gaps"][0]["delta"], 2)
            self.assertEqual(t["frames"][2]["evidence"]["attribution"], "publication")
            self.assertFalse(t["frames"][2]["samePublication"])
            self.assertEqual(t["frames"][1]["evidence"]["alreadyPending"], 1)
            result["schedule"] = "startup-v1"
            (root / "report.json").write_text(json.dumps(result))
            with self.assertRaises(ValueError):
                diagnose.replay(root)

    def test_overlap_and_pending(self):
        events = [
            [1, "alignment", 1, False],
            [2, "surfaceReturn", 1, True],
            [3, "publication", 2, True],
            [4, "surfaceReturn", 2, True],
            [5, "delivery", 0, False],
        ]
        row = classify(events, 1, 2)
        self.assertEqual(row["attribution"], "inconclusive")
        self.assertEqual(row["candidates"], ["alignment", "publication"])
        self.assertIn("update coalescing", row["investigate"])
        self.assertEqual(classify(events[2:], 1, 2)["attribution"], "inconclusive")
        self.assertEqual(classify([], 2, 2)["investigate"], ["render loop"])
        self.assertEqual(classify(events[:2], 1, 1)["attribution"], "inconclusive")

    def test_carry_and_republication(self):
        trace = self.raw["updateTrace"]
        events = trace["events"]
        i = next(i for i, e in enumerate(events) if e[0] == 1006)
        events[i:i] = [[1002, "alignment", 1, False], [1002, "surfaceReturn", 1, True]]
        i = next(i for i, e in enumerate(events) if e[0] > 1020)
        events[i:i] = [
            [1022, "published", 2, False],
            [1023, "publication", 2, True],
            [1024, "surfaceReturn", 2, True],
        ]
        for g in trace["generations"][3:]:
            g[3:] = [3, 3]
        trace["count"] = len(events)
        validate_trace(self.raw)
        frames = self.raw["startup"]["renders"]
        correlate(frames, trace)
        self.assertEqual(
            frames[2]["evidence"]["candidates"], ["alignment", "publication"]
        )
        self.assertEqual(frames[3]["evidence"]["content"], "repeat")
        self.assertFalse(frames[3]["samePublication"])

    def test_rejection(self):
        validate_trace(self.raw)
        for change in [
            lambda t: t.update(version=2),
            lambda t: t["generations"].pop(),
            lambda t: t["generations"][2].__setitem__(2, 1),
            lambda t: t["events"].pop(),
            lambda t: t["events"][3].__setitem__(0, 1),
            lambda t: t["events"][3].__setitem__(3, None),
            lambda t: t["events"][-1].__setitem__(1, "unknown"),
            lambda t: t["events"][-2].__setitem__(1, "delivered"),
        ]:
            raw = json.loads(json.dumps(self.raw))
            change(raw["updateTrace"])
            with self.assertRaises(ValueError):
                validate_trace(raw)
        self.raw["startup"]["overflow"] = True
        with self.assertRaisesRegex(ValueError, "overflow"):
            diagnose.capture(self.times, self.raw, False)

    def test_selection(self):
        for option in (
            "--startup",
            "--replay",
            "--pair=6.12.0-vulkan",
            "--update-analysis",
        ):
            with (
                patch("sys.argv", ["diagnose", "--updates", option, "session"]),
                patch("sys.stderr", io.StringIO()),
                self.assertRaises(SystemExit),
            ):
                diagnose.main()
        jobs = list(diagnose.schedule(True, diagnose.TARGET, startup=True))
        self.assertEqual(len(jobs), 13)
        self.assertEqual({job[:3] for job in jobs}, {("6.12.0", "vulkan", "A")})
