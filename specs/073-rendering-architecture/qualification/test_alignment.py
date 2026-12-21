import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import diagnose
import test_updates
from alignment import decisions, matrices, validate_alignment
from updates import classify, validate_trace


def fixture(variant):
    base = test_updates.Updates()
    base.setUp()
    raw = base.raw
    treatment = variant == "treatment"
    trace = raw["updateTrace"]
    events = []
    revision = 0
    for event in trace["events"]:
        ns, name, _, _ = event
        if name == "setter" and ns == 1000:
            events.append([ns, "beginMotion", int(treatment), False])
        events.append(event)
        if name == "animating":
            events.append([ns, "calculate", revision, False])
            if ns == 1002:
                revision += 1
                events.extend(
                    [
                        [ns, "assigned", 1, False],
                        [ns, "suppressed" if treatment else "alignment", 1, False],
                        [ns, "surfaceReturn", 1, not treatment],
                    ]
                )
    events.append([1250001000, "endMotion", 0, False])
    trace.update(events=events, count=len(events))
    old = [0, 0, 0]
    new = [1, 0, 0.25]
    sync = [[0, 0, 0, 1, old], [*new, 1, old] if treatment else [*new, 2, new]]
    sync.extend([*new, 3 - int(treatment), new] for _ in range(7))
    raw.update(
        requests=[],
        monotonic=False,
        alignment={
            "variant": variant,
            "dpr": 1.25,
            "assignments": [new[1:]],
            "sync": sync,
        },
    )
    return raw, base.times


class Alignment(unittest.TestCase):
    def test_schedule(self):
        jobs = list(diagnose.schedule(True, diagnose.TARGET, alignment=True))
        self.assertEqual(len(jobs), 26)
        for i, index in enumerate(["trace", "-2", "-1", *map(str, range(10))]):
            variants = ["control", "treatment"]
            if i % 2:
                variants.reverse()
            self.assertEqual(
                jobs[2 * i : 2 * i + 2],
                [("6.12.0", "vulkan", "A", index + "-" + v) for v in variants],
            )
        for options in (
            {"pair": None},
            {"pair": diagnose.TARGET, "paired": True},
            {"pair": diagnose.TARGET, "startup": True},
        ):
            with self.assertRaises(ValueError):
                list(diagnose.schedule(True, alignment=True, **options))

    def test_suppression_and_publication(self):
        raw, _ = fixture("treatment")
        validate_trace(raw, True)
        events = [e for e in raw["updateTrace"]["events"] if 1002 <= e[0] <= 1015]
        result = classify(events, 1, 2)
        self.assertNotIn("alignment", result["candidates"])
        self.assertNotIn("suppressed", result["candidates"])
        self.assertEqual(result["pendingRaisedBy"], ["publication"])
        report = matrices(raw, decisions(raw, True))
        self.assertEqual(report["maxPhysical"], 0.3125)
        self.assertEqual(report["sync"][1]["state"], "retained")
        self.assertEqual(
            report["runs"], [{"startNs": 1003, "length": 1, "recoveryNs": 13}]
        )

    def test_retained_run_and_absence(self):
        raw, _ = fixture("treatment")
        rows = decisions(raw, True)
        sync = raw["alignment"]["sync"]
        generations = raw["updateTrace"]["generations"]
        sync[2] = sync[1]
        generations[2][-2:] = [2, 1]
        generations[2][2] = 1
        report = matrices(raw, rows)
        self.assertEqual(report["longestRun"], 2)
        self.assertEqual(report["runs"][0]["recoveryNs"], 90000000)
        sync[2] = [1, 0, 0.25, 1, None]
        generations[2][2] = generations[2][4] = 0
        report = matrices(raw, rows)
        self.assertEqual(report["states"]["absent"], 1)
        self.assertIsNone(report["runs"][0]["recoveryNs"])

    def test_invalid_observations(self):
        for field, key, value in [
            ("alignment", "variant", "control"),
            ("alignment", "assignments", []),
            ("alignment", "sync", []),
            ("generation", 2, 0),
            ("matrix", 4, None),
            ("matrix", 0, 0),
            ("matrix", 4, [1, 0, 0.25]),
            ("matrix", 3, 2),
            ("beginMotion", 2, 0),
            ("endMotion", 0, 1250000999),
            ("suppressed", 1, "alignment"),
            ("suppressed", 3, True),
            ("assigned", 2, 2),
            ("calculate", 1, "assigned"),
        ]:
            raw, _ = fixture("treatment")
            trace = raw["updateTrace"]
            objects = {e[1]: e for e in trace["events"]}
            objects.update(
                alignment=raw["alignment"],
                generation=trace["generations"][1],
                matrix=raw["alignment"]["sync"][1],
            )
            objects[field][key] = value
            with self.subTest(field=field, key=key), self.assertRaises(ValueError):
                validate_trace(raw, True)
                validate_alignment(raw, "treatment", 1.25)

    def test_outside_motion(self):
        raw, _ = fixture("treatment")
        e = raw["updateTrace"]["events"]
        ns = e[-1][0] + 1
        e.extend(
            [
                [ns, "animating", 0, False],
                [ns, "calculate", 1, False],
                [ns, "assigned", 2, False],
                [ns, "suppressed", 2, False],
                [ns, "surfaceReturn", 2, False],
            ]
        )
        raw["alignment"]["assignments"].append([0, 0])
        with self.assertRaises(ValueError):
            decisions(raw, True)
        e[-2][1] = "alignment"
        self.assertTrue(decisions(raw, True)[-1]["executed"])

    def test_replay(self):
        with (
            tempfile.TemporaryDirectory() as temp,
            patch.object(diagnose, "identity", return_value="software"),
            patch.object(
                diagnose,
                "sample",
                return_value=dict.fromkeys(
                    ["stale", "obsolete", "preparations", "paints", "uploads"], 0
                ),
            ),
            patch.object(diagnose, "timing", return_value={}),
        ):
            root = Path(temp)
            for variant in ("control", "treatment"):
                raw, t = fixture(variant)
                path = root / ("6.12.0-vulkan-A-0-" + variant)
                path.mkdir()
                (path / "exit.json").write_text('{"status":"clean","code":0}')
                (path / "stdout").write_text(
                    "\n".join(
                        map(
                            json.dumps,
                            [{"mode": "A", "device": "test", "dpr": 1.25}, t, raw],
                        )
                    )
                )
            report = diagnose.collect(root, False, pair=diagnose.TARGET, alignment=True)
            self.assertEqual(report["status"], "complete", report.get("reason"))
            (root / "report.json").write_text(json.dumps(report))
            first = diagnose.alignment_analysis(root)
            self.assertEqual(first, diagnose.alignment_analysis(root))
            self.assertEqual(
                [r["alignment"]["mismatches"] for r in first["runs"].values()], [0, 1]
            )
            (root / "mixed").mkdir()
            with self.assertRaises(ValueError):
                diagnose.replay(root)
