"""Untraced stability replay with deterministic synthetic work samples."""

import unittest

from m551.paced import stability as s
from m551.paced.schedule import SECOND, schedule
from test_m551_matched import evidence, line


def fixture(times):
    rows = iter(evidence(times))
    yield next(rows)
    yield "2 3"
    for block, diagnostic, _ in s.order():
        yield next(rows)
        header = next(rows).split()
        header[2] = "0"
        yield line(*header)
        for _ in range(7):
            yield next(rows)
        if diagnostic:
            yield from ("0 0", "1 0", "481 1", "1650 3", "1651 3")
            for i, t in enumerate(times):
                cpu = i * 100000 if i < 480 else 50000000 + (i - 480) * 85000
                yield line(2, t, cpu, cpu + 80000, t + 80100, 2)


class Stability(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.times = schedule()
        cls.rows = list(fixture(cls.times))

    def test_stable(self):
        report = s.summarize(self.rows, self.times)
        arms = report["arms"]
        self.assertEqual(report["workNsByCPU"]["2"]["count"], 48 * 1649)
        self.assertEqual(
            report["intervalWorkNsPerUpdateByChange"]["unchanged"]["count"], 48 * 28
        )
        self.assertEqual(len({a["pid"] for a in arms}), 100)
        for a, (block, control, candidate) in zip(arms, s.order(), strict=True):
            self.assertEqual(a["round"], block)
            self.assertEqual(a["role"], s.ROLES[candidate])
            self.assertEqual(a["comparison"], ("A/A", "D/D")[control])
            self.assertFalse(a["selective"])
            total = a["phases"]["total"]
            self.assertEqual(total["updates"], 1649)
            self.assertEqual(total["observedCalls"] + total["stops"], 0)
            self.assertEqual("intervals" in a, bool(control))
            if control:
                points = a["intervals"]
                self.assertEqual(len(points), 28)
                self.assertEqual(points[8]["startNs"], 2 * SECOND)
                self.assertEqual(sum(p["updates"] for p in points[:8]), 480)
                self.assertEqual(sum(p["updates"] for p in points[8:]), 1169)
                phase = a["phases"]["measured"]
                self.assertEqual(phase["voluntary"], 1169)
                self.assertEqual(phase["involuntary"], 2)
                self.assertEqual(phase["workNs"], 1169 * 80000)
                self.assertEqual(
                    phase["workNs"] + phase["residualNs"], phase["childUs"] * 1000
                )
        for result in report["comparisons"].values():
            self.assertTrue(result["pass"])
            for window in s.WINDOWS:
                stats = result[window]
                self.assertEqual(stats["count"], 24)
                self.assertEqual([g["count"] for g in stats["byEightBlocks"]], [8] * 3)
                self.assertEqual(stats["byPairPosition"]["first"]["count"], 12)
                self.assertEqual(stats["byArrangement"]["1"]["count"], 6)
                self.assertEqual(stats["byFirstRole"]["reference"]["count"], 12)
                self.assertFalse(
                    report["samplingPercent"][window]["potentiallyIntrusive"]
                )

    def test_work_changes(self):
        targets = [i * s.INTERVAL for i in range(28)]
        clocks = {
            "actual": [t + 10 for t in targets],
            "warmup": 2 * SECOND,
            "measured": 7 * SECOND,
        }
        phases = {
            p: {"childUs": 100, "updates": 8 if p == "warmup" else 20}
            for p in ("startup", "warmup", "measured", "teardown", "total")
        }
        phases["startup"]["childUs"] = 0
        phases["warmup"]["childUs"] = 24
        rows = ["0 0"] * 5
        for i, t in enumerate(targets):
            work = 1000 if i < 8 else 2000
            delay = 500 if i == 8 else 10
            rows.append(
                line(
                    2 if i < 4 else 3,
                    t + 10,
                    i * 3000,
                    i * 3000 + work,
                    t + 10 + work + delay,
                    2 if i < 3 else 3,
                )
            )
        result = s.diagnostics(iter(rows), targets, clocks, {2, 3}, phases)
        points = result["intervals"]
        self.assertEqual(points[3]["during"], 1)
        self.assertEqual(points[3]["cpus"], [2, 3])
        self.assertEqual(points[7]["workNsPerUpdate"], 1000)
        self.assertEqual(points[8]["workNsPerUpdate"], 2000)
        self.assertEqual(points[8]["delayNs"]["p95"], 500)
        self.assertEqual(points[8]["lateNs"]["median"], 10)
        self.assertEqual(result["workNsByCPU"]["3"]["count"], 24)
        self.assertEqual(
            result["intervalWorkNsPerUpdateByChange"]["changed"]["count"], 1
        )
        rows[8] = rows[8][:-1] + "2"
        result = s.diagnostics(iter(rows), targets, clocks, {2, 3}, phases)
        self.assertEqual(result["intervals"][4]["between"], 1)

    def test_sampling_and_outliers(self):
        _, arms = s.read_arms(self.rows, self.times)
        dd = [a for a in arms if a["round"] and a["comparison"] == "D/D"]
        for a in dd:
            a["phases"]["measured"]["combinedUs"] = (
                110000 if a["round"] == 1 else 105000
            )

        def sampling():
            return s.interference(arms, "measured")

        self.assertFalse(sampling()["potentiallyIntrusive"])
        dd[0]["phases"]["measured"]["combinedUs"] += 1
        self.assertEqual(sampling()["aboveIndividual"], [1])
        self.assertTrue(sampling()["potentiallyIntrusive"])
        for a in dd:
            a["phases"]["measured"]["combinedUs"] = 105001
        self.assertTrue(sampling()["potentiallyIntrusive"])
        for a in dd:
            cost = 100000
            if a["role"] == "candidate":
                cost += {1: 12980, 2: -12981, 9: 10000, 24: 12981}.get(a["round"], 0)
            a["phases"]["measured"]["combinedUs"] = cost
        stats = s.comparison(dd, "measured")
        self.assertEqual(stats["absolutePercentBlocksAbove"]["12.98"], [2, 24])
        self.assertEqual(stats["cpuPercentBlocksAbove"]["10"], [1, 24])
        self.assertEqual(
            [p["block"] for p in stats["pairs"] if p["outliers"]], [1, 2, 24]
        )

    def test_corruption_and_interruption(self):
        # First diagnostic child starts after schedule, mask and assignment.
        for index, replacement in (
            (1, "2 1024"),
            (2, "0 1 1"),
            (3, "0 0 1 2 16000000000 0 78960033"),
            (6, "18000000000 1 0 0 0 0 0 0"),
            (12, "1 2"),
            (13, "1"),
            (16, ""),
            (16, "2 1 -1 4 5 2"),
            (16, "4 300 0 1 301 2"),
            (16, "2 300 1 1 301 2"),
            (16, "2 300 1 2 299 2"),
            (16, "2 300 1 100 301 2"),
            (16, "2 300 1 2 99999999 2"),
            (16, "2 300 0 100001 100301 2"),
        ):
            with (
                self.subTest(index=index, replacement=replacement),
                self.assertRaises(ValueError),
            ):
                s.read_arms(
                    self.rows[:index] + [replacement] + self.rows[index + 1 :],
                    self.times,
                )
        with self.assertRaisesRegex(ValueError, "interrupted"):
            s.read_arms(self.rows[:100], self.times)
