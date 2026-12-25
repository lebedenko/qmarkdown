"""Offline clock evidence and synthetic child termination checks."""

import os
import subprocess
import tempfile
import unittest
from itertools import islice
from pathlib import Path

from m551.paced import clock_check as c
from m551.paced.schedule import schedule
from test_m551_decomposition import split_rows


class ClockCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.times = schedule()
        rows = list(islice(split_rows(cls.times), 16 + len(cls.times)))
        cls.header = [*rows[:2], "99 1 2", "1 " * 100000]
        cls.complete = [*cls.header, "paced\n", *rows[3:], "complete\n"]
        cls.samples = rows[16:]

    def test_calibration(self):
        report = c.summarize(
            [*self.header[:3], "1 3 3 3 8 7", "calibration-regression\n"], self.times
        )
        stats = report["calibration"]
        self.assertEqual(stats["positiveIncrementNs"]["min"], 2)
        self.assertEqual(stats["positiveCount"], 2)
        self.assertEqual(stats["equalPairs"], 2)
        self.assertEqual(stats["longestEqualReadings"], 3)
        self.assertEqual(stats["regressions"], 1)
        for values in ([1, 2], [1, 0, 2], [1] * 100001):
            with self.assertRaises(ValueError):
                c.calibration(values)

    def test_complete(self):
        report = c.summarize(self.complete, self.times)
        self.assertEqual(report["status"], "complete")
        self.assertIsNone(report["calibration"]["positiveIncrementNs"])
        phases = report["arm"]["phases"]
        for name, n in (("warmup", 480), ("measured", 1169), ("total", 1649)):
            p = phases[name]
            self.assertEqual(p["updates"], n)
            self.assertEqual(p["workNs"], 80000 * n)
            self.assertEqual(p["residualNs"] + p["workNs"], p["childUs"] * 1000)
            self.assertEqual(p["sumDelayNs"], 100 * n)
            if name != "total":
                self.assertEqual(p["syscallRegionDistributionNs"]["min"], 10000)

    def failed(self, n, first=70000, second=0):
        phase = 2 if n <= 480 else 3
        rows = [
            *self.header,
            f"invalid-midpoint 2 {n} {phase} 100",
            "99 0",
            "2000000100 50000000",
        ]
        if phase == 3:
            rows.append("7000000100 160000000")
        for t, sample in zip(self.times[:n], self.samples[:n], strict=True):
            rows.append(f"{t} {sample}")
        fields = rows[-1].split()
        mid = int(fields[3]) + first
        fields[4:6] = [str(mid), str(mid + second)]
        rows[-1] = " ".join(fields)
        return [*rows, "failed\n"]

    def test_boundaries(self):
        for n, a, b, label in (
            (1, 0, 1, "Recurrence-region tie"),
            (480, 5, 0, "System-call-region tie"),
            (481, -1, 2, "Recurrence-region regression"),
            (1649, 10, -2, "System-call-region regression"),
            (700, 0, -2, "Combined clock failure"),
            (2, 0, 0, "Combined clock failure"),
        ):
            failure = c.summarize(self.failed(n, a, b), self.times)["failure"]
            self.assertEqual(failure["classification"], label)
            self.assertEqual(len(failure["violations"]), 2 if a <= 0 and b <= 0 else 1)
            self.assertEqual(failure["update"], n)
            self.assertEqual(failure["scheduledNs"], self.times[n - 1])
            self.assertEqual(
                (failure["recurrenceNs"], failure["syscallRegionNs"]), (a, b)
            )

    def test_invalid(self):
        failed = self.failed(2)
        for rows in (failed, self.complete):
            for bad in (
                rows[:-2],
                rows[:-1],
                rows + [""],
                [*rows[:-1], rows[-1].strip()],
            ):
                with self.assertRaises(ValueError):
                    c.summarize(bad, self.times)
        for rows, i, value in (
            (failed, 4, "invalid-midpoint 2 1 2 100"),
            (failed, 4, "invalid-midpoint 2 2 3 100"),
            (failed, 5, ""),
            (failed, 7, self.failed(1)[-2]),
            (failed, -2, "bad"),
            (failed, -2, f"{self.times[1]} {self.samples[1]}"),
            (failed, 3, "4 3"),
            (self.complete, 5, "0 0 0 2 16000000000 0 0"),
            (self.complete, 8, "18000000000 30000 0 0 0 0 0 0"),
            (self.complete, 8, "17999999999 50000 0 0 0 0 0 0"),
            (self.complete, 11, "0"),
        ):
            with self.subTest(i=i, value=value), self.assertRaises(ValueError):
                bad = rows.copy()
                bad[i] = value
                c.summarize(bad, self.times)

    @unittest.skipIf(os.geteuid() == 0, "fixture refuses root")
    def test_reaped_prefix(self):
        # Drive the real fork/wait path with two immediate synthetic updates.
        source = """
#include <time.h>
static int fake_clock(clockid_t id, struct timespec *ts) {
    if (id != CLOCK_THREAD_CPUTIME_ID)
        return clock_gettime(id, ts);
    static int i;
    const long times[] = {1,2,3,4,5,5};
    *ts = (struct timespec){0, times[i++]};
    return 0;
}
#define clock_gettime fake_clock
#define main fixture_main
#include "fixture.c"
#undef main
int main(void) {
    struct record *r = mmap(NULL, sizeof(*r), PROT_READ | PROT_WRITE,
                            MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    diagnostics = mmap(NULL, updates * sizeof(*diagnostics), PROT_READ | PROT_WRITE,
                       MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    REQUIRE(sched_getaffinity(0, sizeof(allowed), &allowed) == 0);
    clock_check = decomposition = 1;
    arm(0, 0, 0, r);
    return 0;
}
"""
        with tempfile.TemporaryDirectory() as tmp:
            binary = Path(tmp) / "test"
            subprocess.run(
                ["gcc", "-D_GNU_SOURCE", "-O2", "-x", "c", "-", "-o", binary],
                input=source,
                text=True,
                cwd=Path(__file__).parent / "m551/paced",
                check=True,
            )
            result = subprocess.run(
                [binary], check=False, capture_output=True, text=True, timeout=5
            )
        self.assertEqual(result.returncode, 1, result.stderr)
        header, ready, reaped, first, last, marker = result.stdout.splitlines()
        self.assertEqual(header.split()[2:4], ["2", "2"])
        self.assertLess(int(ready.split()[0]), int(reaped.split()[0]))
        self.assertEqual(first.split()[3:6], ["1", "2", "3"])
        self.assertEqual(last.split()[3:6], ["4", "5", "5"])
        self.assertEqual(marker, "failed")
