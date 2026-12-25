"""No-mapping controls with predetermined identities and costs."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from m551.paced import matched as m
from m551.paced.schedule import SECOND, schedule


def line(*values):
    return " ".join(map(str, values))


def evidence(times, aa=0, selective=0):
    ticks = line(*times)
    yield ticks
    for pid, (block, comparison, candidate) in enumerate(m.order(), 2):
        origin = pid * 8 * SECOND
        yield line(block, comparison, candidate)
        yield line(block, 0, comparison * candidate, pid, origin, 0, 78960033)
        # Measured CPU is 100 ms for each reference. Excluded candidates
        # deliberately fail both screens if included.
        change = (aa, selective)[comparison] if block else 100000
        cost = 100000 + candidate * change
        yield line(origin - 2, 0, 0, 0, 0, 0, 0, 0)
        yield line(origin - 1, 0, 0, 0, 0, 0, 0, 0)
        yield line(origin + 2 * SECOND, 50000, 0, 0, 0, 0, 0, 0)
        for offset in (0, 1):
            yield line(origin + 7 * SECOND + offset, 50000 + cost, 0, 0, 0, 0, 0, 0)
        yield ticks
        yield ""


class Matched(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.times = schedule()
        cls.rows = list(evidence(cls.times))

    def test_order(self):
        order = list(m.order())
        self.assertEqual(len(order), 100)
        expected = [
            [(0, 0), (0, 1), (1, 0), (1, 1)],
            [(1, 1), (1, 0), (0, 1), (0, 0)],
            [(0, 1), (0, 0), (1, 1), (1, 0)],
            [(1, 0), (1, 1), (0, 0), (0, 1)],
        ]
        for block in range(1, 25):
            self.assertEqual(
                [(c, r) for b, c, r in order if b == block], expected[(block - 1) % 4]
            )

    def test_stable(self):
        report = m.summarize(self.rows, self.times)
        self.assertIn("repeat sparse", report["decision"])
        self.assertEqual(len({a["pid"] for a in report["arms"]}), 100)
        for arm in report["arms"]:
            for window, count in (("total", 1649), ("measured", 1169)):
                phase = arm["phases"][window]
                self.assertEqual(phase["updates"], count)
                self.assertEqual(phase["observedCalls"] + phase["stops"], 0)
        for result in report["comparisons"].values():
            self.assertEqual(len(result["total"]["pairs"]), 24)
            self.assertEqual(
                result["measured"]["byFirstRole"]["candidate"]["count"], 12
            )
            self.assertEqual(result["total"]["byArrangement"]["3"]["count"], 6)

    def test_variability_and_overhead(self):
        for aa, selective, action in (
            (-12980, 0, "baseline stability"),
            (0, 6000, "isolate ptrace"),
            (-12980, 6000, "selective overhead unresolved"),
        ):
            with self.subTest(aa=aa, selective=selective):
                report = m.summarize(evidence(self.times, aa, selective), self.times)
                self.assertIn(action, report["decision"])
                baseline = report["comparisons"]["A/A"]["measured"]
                self.assertEqual(baseline["atLeastHistorical"], 24 if aa else 0)
                self.assertEqual(baseline["above10"], 0)
                self.assertEqual(baseline["stats"]["cpuMs"]["median"], aa / 1000)
                contrast = report["selectiveMinusBaselinePoints"]["measured"]
                self.assertAlmostEqual(contrast["median"], (selective - aa) / 1000)
                self.assertEqual(contrast["positive"], 24)
                self.assertFalse(report["comparisons"]["A/S"]["total"]["failed"])

    def test_swap_identities(self):
        arms = m.read_arms(self.rows, self.times)
        arms = [a for a in arms if a["round"] and a["comparison"] == "A/A"]
        arms[1]["phases"]["measured"]["combinedUs"] = 125000

        def delta():
            return m.analyze(arms, "measured", True)["pairs"][0]

        self.assertEqual(delta()["cpuPercent"], 25)
        arms[0]["role"], arms[1]["role"] = arms[1]["role"], arms[0]["role"]
        self.assertEqual(delta()["cpuPercent"], -20)
        self.assertEqual(delta()["cpuMs"], -25)

    def test_boundaries(self):
        report = m.summarize(evidence(self.times, -10000, 5000), self.times)
        self.assertTrue(all(r["pass"] for r in report["comparisons"].values()))
        self.assertEqual(report["comparisons"]["A/S"]["measured"]["above5"], 0)
        self.assertEqual(m.distribution(range(1, 25))["p95"], 23)

    def test_invalid(self):
        for rows in (
            self.rows[:-2],
            self.rows[:1] + self.rows[10:],
            self.rows + [""],
            ["bad"],
        ):
            with self.assertRaises(ValueError):
                m.read_arms(rows, self.times)
        for index, field, value in (
            (1, 2, "1"),
            (2, 2, "1"),
            (2, 5, "1"),
            (5, 5, "1"),
            (6, 7, "1"),
            (6, 1, "1"),
            (8, 1, ""),
            (9, None, "1"),
            (11, 3, "2"),
        ):
            rows = self.rows.copy()
            fields = rows[index].split()
            if field is None:
                fields.append(value)
            else:
                fields[field] = value
            rows[index] = line(*fields)
            with self.subTest(index=index, field=field), self.assertRaises(ValueError):
                m.read_arms(rows, self.times)

    def test_repeat(self):
        original = m.summarize(self.rows, self.times)
        repeat = m.summarize(self.rows, self.times, repeat=True)
        self.assertEqual(repeat["decision"], original["decision"])
        self.assertEqual(sum(a["selective"] for a in repeat["arms"]), 25)
        self.assertEqual(
            sum(a["phases"]["total"]["updates"] for a in repeat["arms"]), 164900
        )
        for arm in repeat["arms"]:
            for name, cost, count in (
                ("warmup", 50000, 480),
                ("measured", 100000, 1169),
            ):
                if arm["round"]:
                    self.assertEqual(
                        arm["phases"][name]["childUsPerUpdate"], cost / count
                    )
        for name, result in repeat["comparisons"].items():
            for window in m.WINDOWS:
                current = result[window]
                previous = original["comparisons"][name][window]
                self.assertEqual(current["stats"], previous["stats"])
                self.assertNotIn("byEightBlocks", previous)
                self.assertEqual(
                    [g["count"] for g in current["byEightBlocks"]], [8] * 3
                )
                self.assertEqual(current["byPairPosition"]["first"]["count"], 12)

    def test_repeat_outliers(self):
        for aa, selective, action in (
            (-10000, 5000, "repeat sparse"),
            (-12980, -12981, "baseline stability"),
            (0, 10001, "isolate ptrace"),
            (12981, 12981, "selective overhead unresolved"),
        ):
            with self.subTest(aa=aa, selective=selective):
                report = m.summarize(
                    evidence(self.times, aa, selective), self.times, repeat=True
                )
                self.assertIn(action, report["decision"])
                for name, change in (("A/A", aa), ("A/S", selective)):
                    result = report["comparisons"][name]["measured"]
                    for field, delta in (
                        ("cpuPercent", change),
                        ("absolutePercent", abs(change)),
                    ):
                        for limit in (5, 10, 12.98):
                            blocks = list(range(1, 25)) if delta / 1000 > limit else []
                            self.assertEqual(
                                result[field + "BlocksAbove"][str(limit)], blocks
                            )
                            self.assertEqual(
                                result[field + "CountsAbove"][str(limit)], len(blocks)
                            )
                    for pair in result["pairs"]:
                        self.assertEqual(
                            pair["contributionsUs"],
                            {
                                "childUserUs": change,
                                "childSystemUs": 0,
                                "observerUs": 0,
                            },
                        )
                        self.assertEqual(
                            "cpuPercent" in pair["outliers"], change > 10000
                        )
                        self.assertEqual(
                            "absolutePercent" in pair["outliers"],
                            name == "A/A" and abs(change) > 10000,
                        )


@unittest.skipIf(os.geteuid() == 0, "the private runner refuses root")
class Runner(unittest.TestCase):
    def test_destinations(self):
        qualification = Path(__file__).resolve().parent
        runner = qualification / "m551/paced/run"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            out = root / "build/m551"
            out.mkdir(mode=0o700, parents=True)
            (root / "specs").symlink_to(qualification.parents[1])
            # Capture the isolated command without starting a real collection.
            box = root / "bwrap"
            box.write_text('#!/bin/bash\necho "$@"\n')
            box.chmod(0o700)
            env = dict(os.environ, PATH=f"{root}:{os.environ['PATH']}")
            for action, filename, suffix in (
                ("clock-check", "clock-check.log", "fixture clock-check"),
                ("clock-check-one", "clock-check-one.json", "m551.paced.clock_check"),
                ("clock-check-two", "clock-check-two.json", "m551.paced.clock_check"),
                ("decomposition", "decomposition.log", "fixture decomposition"),
                (
                    "decomposition-one",
                    "decomposition-one.json",
                    "m551.paced.decomposition",
                ),
                (
                    "decomposition-two",
                    "decomposition-two.json",
                    "m551.paced.decomposition",
                ),
                ("matched", "matched.log", "fixture matched"),
                ("matched-repeat", "matched-repeat.log", "fixture matched"),
                ("matched-one", "matched-one.json", "m551.paced.matched"),
                ("matched-two", "matched-two.json", "m551.paced.matched"),
                (
                    "matched-repeat-one",
                    "matched-repeat-one.json",
                    "m551.paced.matched --repeat",
                ),
                (
                    "matched-repeat-two",
                    "matched-repeat-two.json",
                    "m551.paced.matched --repeat",
                ),
            ):
                with self.subTest(action=action):
                    command = ["bash", runner, action]
                    if action == "clock-check":
                        box.write_text(box.read_text() + 'kill -TERM "$$"\n')
                        stopped = subprocess.run(
                            command, cwd=root, env=env, check=False
                        )
                        self.assertLess(stopped.returncode, 0)
                        box.write_text('#!/bin/bash\necho "$@"\n')
                    else:
                        subprocess.run(command, cwd=root, env=env, check=True)
                    path = out / filename
                    self.assertIn(
                        "--unshare-all --die-with-parent --ro-bind / / --dev /dev",
                        path.read_text(),
                    )
                    self.assertIn("--tmpfs /sys --clearenv", path.read_text())
                    self.assertTrue(path.read_text().strip().endswith(suffix))
                    self.assertEqual(path.stat().st_mode & 0o777, 0o600)
                    path.write_text("partial")
                    retry = subprocess.run(
                        command, cwd=root, env=env, capture_output=True, check=False
                    )
                    self.assertNotEqual(retry.returncode, 0)
                    self.assertEqual(path.read_text(), "partial")
