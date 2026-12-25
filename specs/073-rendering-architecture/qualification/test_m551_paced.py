"""Paced R2 replay tests. No process observation or device access."""

import unittest
from unittest.mock import patch

from m551.paced import analysis as a
from m551.paced.schedule import SECOND, schedule


def line(values):
    return " ".join(map(str, values))


def evidence(times):
    yield line(times)
    for pid, (block, case, mode) in enumerate(a.order(), 2):
        origin = pid * 8 * SECOND
        rate = (0, 1, 10, 100, 100)[case]
        yield line([block, case, mode, pid, origin, rate * 7, 78960033])
        for index, offset in enumerate(
            (-2000, -1000, 2 * SECOND, 7 * SECOND, 7 * SECOND + 1000)
        ):
            completed = mode * rate * (0, 0, 2, 7, 7)[index]
            yield line(
                [
                    origin + offset,
                    index * 100,
                    index,
                    index,
                    index,
                    completed * 6,
                    completed,
                    completed * 12,
                ]
            )
        yield line(times)
        yield line(a.groups(case))


class Paced(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.times = schedule()
        cls.rows = list(evidence(cls.times))

    def test_pinned_schedule(self):
        self.assertEqual(self.times, schedule())
        self.assertEqual(len(self.times), 1649)
        self.assertEqual(sum(t < 2 * SECOND for t in self.times), 480)
        with (
            patch("m551.paced.schedule.read", return_value=b"changed"),
            self.assertRaises(ValueError),
        ):
            schedule()

    def test_order_and_bursts(self):
        order = list(a.order())
        self.assertEqual(len(order), 110)
        for case in range(5):
            modes = [m for b, c, m in order if c == case and b]
            self.assertEqual(modes, [1, 0, 0, 1] * 5)
        for case, hz in enumerate((0, 1, 10, 100, 10)):
            self.assertEqual(
                a.groups(case), list(range(0, 7 * SECOND, SECOND // hz)) if hz else []
            )
        self.assertEqual(a.groups(4)[19:21], [1900000000, 2000000000])

    def test_complete(self):
        report = a.summarize(self.rows, self.times)
        self.assertEqual(len(report["arms"]), 110)
        self.assertEqual(report["highestEvenCyclesPerSecond"], 100)
        self.assertEqual(len(report["scenarios"]["burst"]["total"]["pairs"]), 10)
        measured = report["arms"][9]["phases"]["measured"]
        self.assertEqual(measured["observedCalls"], 3000)
        self.assertEqual(measured["observedFailures"], 500)
        self.assertEqual(measured["stops"], 6000)
        self.assertEqual(measured["updates"], 1169)

    def test_corruption(self):
        # First selective sparse arm, followed by the rest of the run.
        first = 1 + 3 * 8
        for offset, field in [
            (0, 0),
            (0, 1),
            (0, 2),
            (0, 3),
            (0, 5),
            (0, 6),
            (3, 5),
            (4, 6),
            (5, 7),
            (6, 1),
            (7, 2),
            (2, 0),
            (3, 1),
        ]:
            rows = self.rows.copy()
            fields = rows[first + offset].split()
            fields[field] = "2" if offset == 0 else "0"
            rows[first + offset] = " ".join(fields)
            with (
                self.subTest(offset=offset, field=field),
                self.assertRaises(ValueError),
            ):
                a.summarize(rows, self.times)

    def test_partial_or_extra(self):
        for rows in ([], self.rows[:10], self.rows[:-1], self.rows + [""], ["invalid"]):
            with self.assertRaises(ValueError):
                a.summarize(rows, self.times)

    def test_deadlines(self):
        t = a.PERIOD
        timing = a.timing([0, t - 1, t, t + 1, 0, 2 * t])
        self.assertEqual(timing["misses"], 3)
        self.assertEqual(timing["longestMissRun"], 2)
        self.assertEqual(timing["maxNs"], 2 * t)

    def test_inclusive_limits(self):
        for key, (typical, worst) in a.LIMITS.items():
            pairs = [{k: v[0] for k, v in a.LIMITS.items()} for _ in range(10)]
            pairs[0][key] = worst
            self.assertFalse(a.screen(pairs)["failed"])
            pairs[0][key] += 0.00001
            self.assertEqual(a.screen(pairs)["failed"], [key])
            for pair in pairs:
                pair[key] = typical + 0.00001
            self.assertEqual(a.screen(pairs)["failed"], [key])
