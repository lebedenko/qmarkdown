import unittest

from .compare import summarize


class SelectiveReport(unittest.TestCase):
    def setUp(self):
        self.rows = []
        for i in range(12):
            for extra in (0, 24) if i % 2 == 0 else (24, 0):
                for code in ("012", "120", "201", "210", "021", "102")[i % 6]:
                    other, stops, calls, cost = {
                        "0": (0, 0, 0, 1),
                        "1": (6144, 15361, 1536, 8) if extra else (0, 3073, 1536, 4),
                        "2": (0, 3072, 1536, 4),
                    }[code]
                    self.rows.append(
                        f"{extra} {other} {stops} {code} {calls} {cost} 0 {cost} 0 {cost}"
                    )

    def test_ratios(self):
        result = summarize(self.rows)
        self.assertEqual(result["mixed"]["cpuMs"]["selective/full"]["median"], 0.5)
        self.assertEqual(result["mapping"]["elapsedMs"]["selective/full"]["faster"], 0)
        self.assertEqual(
            result["mixed"]["elapsedMs"]["selective/baseline"]["median"], 4
        )

    def test_coverage_and_order(self):
        for damaged in (self.rows[:-1], self.rows[1:] + self.rows[:1]):
            with self.assertRaises(ValueError):
                summarize(damaged)
        for index, value in enumerate((0, 1, 3070, 1, 1535, 0, -1)):
            fields = self.rows[5].split()
            fields[index] = str(value)
            with self.subTest(index=index), self.assertRaises(ValueError):
                summarize([*self.rows[:5], " ".join(fields), *self.rows[6:]])
