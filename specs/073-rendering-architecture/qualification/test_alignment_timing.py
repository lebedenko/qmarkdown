import unittest

from alignment import TIMING, validate_alignment
from deadlines import cadence, ordering
from diagnose import TARGET, schedule
from test_alignment_phase import sample_phase
from updates import validate_trace


def fixture(variant):
    raw, _ = sample_phase("skipfirst" if variant == "earlyfirst" else variant)
    raw["alignment"]["variant"] = variant
    trace = raw["updateTrace"]
    events = trace["events"]
    i = next(i for i, e in enumerate(events) if e[1] == "explicit")
    if variant == "earlyfirst":
        events[i:i] = [[1000, "early", 1, True], [1000, "earlyReturn", 1, True]]
    trace["count"] = len(events)
    return raw, i


def validate(raw):
    variant = raw["alignment"]["variant"]
    validate_trace(raw, True, variant == "earlyfirst")
    return validate_alignment(raw, variant, 1.25, timing=True)


class Timing(unittest.TestCase):
    def test_policy(self):
        jobs = list(schedule(True, TARGET, timing_policy=True))
        self.assertEqual(len(set(jobs)), 39)
        self.assertEqual(
            "".join("ABC"[list(TIMING).index(j[-1].split("-")[-1])] for j in jobs),
            "ABCBCACAB" + "ABCBCACABCBAACBBACABCBCACABCBA",
        )
        for v in TIMING:
            raw, _ = fixture(v)
            report = validate(raw)
            self.assertEqual(report["suppressed"], int(v != "control"))
            self.assertEqual(report["mismatches"], int(v != "control"))
            decision = next(
                e
                for e in raw["updateTrace"]["events"]
                if e[1] in ("alignment", "suppressed")
            )
            decision[1] = "alignment" if v != "control" else "suppressed"
            with self.assertRaisesRegex(ValueError, "intervention"):
                validate(raw)

    def test_requests(self):
        for change in ("missing", "extra", "wrong", "late", "control", "skipfirst"):
            raw, i = fixture("earlyfirst")
            trace = raw["updateTrace"]
            events = trace["events"]
            if change == "missing":
                del events[i : i + 2]
            elif change == "extra":
                events[i:i] = events[i : i + 2]
            elif change == "wrong":
                events[i][2] = events[i + 1][2] = 2
            elif change == "late":
                events[i - 1 : i + 2] = events[i : i + 2] + events[i - 1 : i]
            else:
                raw["alignment"]["variant"] = change
            trace["count"] = len(events)
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate(raw)

    def test_late_transition(self):
        ticks = [{"serial": i, "advanceNs": 10 * i} for i in range(3)]
        events = [
            [t, n, 0, False]
            for t, n in [
                (0, "setter"),
                (1, "delivery"),
                (10, "setter"),
                (11, "delivery"),
                (12, "published"),
                (13, "delivery"),
                (20, "setter"),
            ]
        ]
        result = {
            "events": events,
            "frames": ticks,
            "cadence": cadence([{"tick": 1, "delta": 1}, {"tick": 2, "delta": 2}]),
        }

        def flags():
            return [
                w["secondBeforeAdvanceAndPublication"] for w in ordering(result, ticks)
            ]

        self.assertEqual(flags(), [False, False])
        events.insert(2, [2, "delivery", 0, False])
        self.assertEqual(flags(), [True, False])
