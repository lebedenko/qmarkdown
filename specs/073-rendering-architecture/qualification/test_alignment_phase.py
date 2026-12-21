import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import diagnose
from alignment import decisions, validate_alignment
from deadlines import analysis, cadence, deadlines, limits
from test_alignment import fixture
from updates import timeline

VARIANTS = ("control", "skipfirst", "firstonly", "suppress")


def sample_phase(variant):
    raw, t = fixture("treatment" if variant in ("skipfirst", "suppress") else "control")
    raw["alignment"].update(variant=variant, ticks=[1])
    return raw, t


def add_assignment(raw, tick, suppress):
    events = raw["updateTrace"]["events"]
    start = next(i for i, e in enumerate(events) if e[1:3] == ["setter", tick])
    pos = next(
        i
        for i in range(start, len(events))
        if events[i][1] == "calculate" and events[i][0] > 1002
    )
    ns = events[pos][0]
    for e in events[pos + 1 :]:
        if e[1] == "calculate":
            e[2] += 1
    events[pos + 1 : pos + 1] = [
        [ns, "assigned", 2, False],
        [ns, "suppressed" if suppress else "alignment", 2, False],
        [ns, "surfaceReturn", 2, False],
    ]
    raw["alignment"]["ticks"].append(tick)
    raw["alignment"]["assignments"].append([0, 0])


class Phase(unittest.TestCase):
    def test_orders(self):
        jobs = list(diagnose.schedule(True, diagnose.TARGET, phase=True))
        letters = "".join("ABCD"[VARIANTS.index(j[-1].split("-")[-1])] for j in jobs)
        self.assertEqual(letters, "ABCDDCBABDAC" + "ABDCBCADCDBADACB" * 2 + "ABCDDCBA")
        self.assertEqual(len(set(jobs)), 52)

    def test_independent_switches(self):
        for i, v in enumerate(VARIANTS):
            raw, _ = sample_phase(v)
            add_assignment(raw, 2, i >= 2)
            rows = decisions(raw, False, True)
            self.assertEqual([r["executed"] for r in rows], [i % 2 == 0, i < 2])
            raw["alignment"]["variant"] = VARIANTS[i ^ 2]
            with self.assertRaisesRegex(ValueError, "intervention"):
                decisions(raw, False, True)

    def test_ambiguous_or_wrong_tick(self):
        raw, _ = sample_phase("control")
        add_assignment(raw, 1, False)
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            decisions(raw, False, True)
        for ticks in ([], [2], [0], [True]):
            raw, _ = sample_phase("control")
            raw["alignment"]["ticks"] = ticks
            with self.assertRaisesRegex(ValueError, "assignment tick"):
                decisions(raw, False, True)
        with self.assertRaisesRegex(ValueError, "identity"):
            validate_alignment(raw, "firstonly", 1.25, True)

    def test_boundaries(self):
        for k, n in (("withinFast", 110), ("withinTwo", 200)):
            self.assertEqual(
                [limits(n + i, 100)[k] for i in (-1, 0, 1)], [True, True, False]
            )
        self.assertEqual(limits(8334000, 4166649)["excessNs"], 702)

    def test_presentation_join(self):
        raw, _ = sample_phase("control")
        raw["originNs"] = 1
        for i, f in enumerate(raw["frames"]):
            f.update(
                presentation="presented",
                sequence=10 + 2 * i,
                presentedNs=2000000000 + i * 8334000,
                refreshNs=4166649,
            )
        frames = timeline(
            raw, {"reverse": 50, "measurement": 250001000, "end": 1250001000}
        )["frames"]
        ticks = [f for f in frames if f["tick"]]
        result = deadlines(raw, ticks)
        self.assertEqual(result["missRuns"]["withinTwo"], [2])
        self.assertEqual(result["sequenceCounts"], {"2": {"overTwo": 2}})
        self.assertEqual(result["intervals"][0]["context"], [5, 6, 7, 8])
        self.assertEqual(result["intervals"][0]["durationsNs"]["interval"], 10000000)
        self.assertEqual(
            result["distributionsMs"]["withinTwoMiss"]["presentation"]["99"], 8.334
        )
        raw["frames"][1]["presentedNs"] = 0
        with self.assertRaises(ValueError):
            deadlines(raw, ticks)

    def test_transitions(self):
        for deltas, label in [
            ("11", "uninterrupted"),
            ("22", "persistently alternating"),
            ("211", "mixed"),
            ("12212", "mixed"),
        ]:
            result = cadence(
                [{"tick": i, "delta": int(d)} for i, d in enumerate(deltas, 1)]
            )
            self.assertEqual(result["classification"], label)
        self.assertEqual([r["tick"] for r in result["runs"]], [1, 2, 4, 5])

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
            for v in VARIANTS:
                raw, t = sample_phase(v)
                path = root / ("6.12.0-vulkan-A-0-" + v)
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
            report = diagnose.collect(root, False, pair=diagnose.TARGET, phase=True)
            self.assertEqual(report["status"], "complete", report.get("reason"))
            (root / "report.json").write_text(json.dumps(report))
            runs = analysis(root, diagnose.replay(root), True)
            self.assertEqual(
                json.dumps(runs, sort_keys=True),
                json.dumps(analysis(root, diagnose.replay(root), True), sort_keys=True),
            )
            run = runs[path.name]
            self.assertEqual(run["assignmentExceptions"]["2"], 0)
            self.assertEqual(run["alignment"]["first"]["runLengths"], [1])
            self.assertEqual(run["alignment"]["first"]["unresolved"], 0)
            self.assertFalse(run["frames"][2]["samePublication"])
            (path / "stdout").write_text("")
            with self.assertRaises(ValueError):
                diagnose.replay(root)
