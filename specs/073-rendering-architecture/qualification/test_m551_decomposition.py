"""Offline split-clock regression evidence."""

import unittest

from m551.paced import decomposition as d
from m551.paced import history
from m551.paced import stability as s
from m551.paced.schedule import schedule
from test_m551_stability import fixture


def split_rows(times):
    for line in fixture(times):
        fields = line.split()
        if len(fields) == 6:
            fields.insert(3, str(int(fields[2]) + 70000))
            line = " ".join(fields)
        yield line


class Decomposition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.times = schedule()
        cls.rows = list(split_rows(cls.times))
        cls.report = d.summarize(cls.rows, cls.times)

    def test_assignment_and_counts(self):
        arms = self.report["arms"]
        self.assertEqual(len({a["pid"] for a in arms}), 100)
        self.assertEqual(sum(a["phases"]["total"]["updates"] for a in arms), 164900)
        self.assertEqual(
            sum(p["updates"] for a in arms for p in a.get("intervals", [])), 82450
        )
        for a, (block, control, candidate) in zip(arms, s.order(), strict=True):
            self.assertEqual(
                (a["round"], a["comparison"], a["role"]),
                (block, s.CONTROLS[control], s.ROLES[candidate]),
            )
            self.assertFalse(a["selective"])
            self.assertEqual("intervals" in a, bool(control))
        for result in self.report["comparisons"].values():
            self.assertTrue(result["pass"])
        self.assertFalse(
            self.report["samplingPercent"]["total"]["potentiallyIntrusive"]
        )

    def test_intervals(self):
        arm = self.report["arms"][0]
        for i, p in enumerate(arm["intervals"]):
            self.assertEqual(p["startNs"], i * s.INTERVAL)
            self.assertEqual(
                p["updates"], sum(t // s.INTERVAL == i for t in self.times)
            )
            self.assertEqual(p["recurrenceNsPerUpdate"], 70000)
            self.assertEqual(p["syscallRegionDistributionNs"]["max"], 10000)
            self.assertEqual(p["sumDelayNs"], 100 * p["updates"])
        for name, count in (("warmup", 480), ("measured", 1169), ("total", 1649)):
            phase = arm["phases"][name]
            self.assertEqual(phase["recurrenceNs"], count * 70000)
            self.assertEqual(phase["syscallRegionNs"], count * 10000)
            self.assertEqual(
                phase["residualNs"], phase["childUs"] * 1000 - count * 80000
            )

    def test_midpoint(self):
        for value in ("", "bad", "0", "-1", "80000", "80001", "1 2"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                rows = self.rows.copy()
                rows[16] = rows[16].replace(" 70000 ", f" {value} ")
                s.read_arms(rows, self.times, split=True)
        with self.assertRaisesRegex(ValueError, "interrupted"):
            d.summarize(self.rows[:-1], self.times)
        with self.assertRaises(ValueError):
            s.read_arms(self.rows, self.times)
        with self.assertRaises(ValueError):
            d.summarize(fixture(self.times), self.times)

    def test_rounding_and_regions(self):
        # One update per scheduled interval. Warmup ends exactly 2 us
        # above truncated child CPU. Another nanosecond must fail.
        targets = [i * s.INTERVAL for i in range(28)]
        clocks = {
            "actual": targets,
            "warmup": 8 * s.INTERVAL,
            "measured": 28 * s.INTERVAL,
        }

        def replay(recurrence, syscalls, extra=0):
            rows = ["0 0"] * 5
            phases = {
                "startup": {"childUs": 0},
                "warmup": {"updates": 8, "childUs": 6},
                "measured": {"updates": 20, "childUs": 60},
                "teardown": {},
                "total": {},
            }
            cpu = 0
            for i, t in enumerate(targets):
                mid = cpu + (600 if i < 8 else recurrence)
                end = mid + (400 if i < 8 else syscalls) + (extra if i == 7 else 0)
                rows.append(f"2 {t} {cpu} {mid} {end} {t + end - cpu + 500} 2")
                cpu = end
            s.diagnostics(iter(rows), targets, clocks, {2}, phases, split=True)
            self.assertEqual(phases["warmup"]["residualNs"], -2000)
            return phases["measured"]

        with self.assertRaises(ValueError):
            replay(600, 400, 1)
        for rec, calls in ((600, 400), (1200, 400), (600, 800)):
            phase = replay(rec, calls)
            self.assertEqual(phase["recurrenceNs"], 20 * rec)
            self.assertEqual(phase["syscallRegionNs"], 20 * calls)
            self.assertEqual(phase["sumDelayNs"], 10000)

    def test_component_differences(self):
        for key in d.COMPONENTS:
            for change in (-2000, 2000):
                ref = dict.fromkeys(d.COMPONENTS, 10000)
                ref["combinedUs"] = 40
                candidate = {
                    **ref,
                    key: ref[key] + change,
                    "combinedUs": 40 + change // 1000,
                }
                pair = {"cpuUs": change // 1000}
                d.contributions(pair, {"reference": ref, "candidate": candidate})
                self.assertEqual(pair["largestAbsoluteContributors"], [key])
                self.assertEqual(pair["differenceNs"][key], change)
                pair["cpuUs"] = 0
                with self.assertRaises(ValueError):
                    d.contributions(pair, {"reference": ref, "candidate": candidate})

    def test_thresholds(self):
        for aa, dd in ((0, 12980), (-12981, 0), (12981, -12980), (10000, -10000)):
            rows = self.rows.copy()
            for i, line in enumerate(rows):
                if len(line.split()) == 3:
                    b, control, candidate = map(int, line.split())
                    if b:
                        for j in (i + 5, i + 6):
                            rows[j] = rows[j].replace(
                                " 150000 ",
                                f" {250000 + candidate * 2 * (aa, dd)[control]} ",
                            )
            report = d.summarize(rows, self.times)
            for name, change in zip(s.CONTROLS, (aa, dd), strict=True):
                result = report["comparisons"][name]["measured"]
                self.assertEqual(
                    result["atLeastHistorical"], 24 if abs(change) >= 12980 else 0
                )
                self.assertEqual(
                    result["absolutePercentCountsAbove"]["12.98"],
                    24 if abs(change) > 12980 else 0,
                )
                self.assertEqual(
                    "absolutePercent" in result["failed"], abs(change) > 10000
                )
                self.assertEqual(
                    [p["block"] for p in result["pairs"] if p["outliers"]],
                    list(range(1, 25)) if abs(change) > 10000 else [],
                )

    def test_history(self):
        report = history.describe(self.report["arms"])
        self.assertEqual(report["medianUs"]["measured"], 100000)
        self.assertEqual(report["timeline"][0]["measured"]["fromMedianUs"], 0)
        pair = report["comparisons"]["A/A"]["measured"]["pairs"][0]
        self.assertEqual(pair["adjacentIndices"], [3, 4, 5, 6])
