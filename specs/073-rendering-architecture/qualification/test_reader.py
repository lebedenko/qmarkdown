import unittest

from presentation import components, interval, process, ranks
from reader import lifecycle, schedule, summarize, verify_trace
from test_alignment_phase import sample_phase


class ReaderTests(unittest.TestCase):
    def events(self, epoch=1):
        names = [
            "scroll",
            "requested",
            "publishedGeneration",
            "painted",
            "composed",
            "flags",
            "eligible",
            "early",
            "earlyReturn",
            "consume",
            "calculate",
            "assigned",
            "suppressed",
        ]
        return [
            [i + 1, n, v, False]
            for i, (n, v) in enumerate(
                zip(names, [1, 0, 0, 0, 0, 1, 1, 1, 1, epoch, 0, 1, 0])
            )
        ]

    def test_coverage(self):
        events = self.events()
        self.assertEqual(lifecycle(events, "every", []), {1})
        for bad in [
            events[:7] + events[9:],
            events[:7] + events[7:9] + events[7:],
            self.events(2),
            events[:6] + events[7:9] + events[6:7] + events[9:],
        ]:
            with self.assertRaises(ValueError):
                lifecycle(bad, "every", [])
        with self.assertRaises(ValueError):
            lifecycle(events, "settled", [])
        with self.assertRaises(ValueError):
            lifecycle(events, "every", [9])

    def test_unchanged(self):
        e = self.events()[:-2]
        e[-2][1] = "unchanged"
        self.assertFalse(lifecycle(e, "every", []))

    def test_threshold(self):
        self.assertEqual(interval(2, 200, 100), "twoPass")
        self.assertEqual(interval(2, 201, 100), "twoMiss")
        self.assertEqual(interval(3, 299, 100), "threePlus")
        self.assertEqual(interval(1, 100, 0), "ambiguous")

    def test_coalescing_and_expiry(self):
        e = self.events()
        repeat = e[:9] + e[:7] + [[9, "coalesce", 1, False]] + e[9:]
        self.assertEqual(lifecycle(repeat, "every", []), {1})
        for reset in ("visibility", "viewport", "window", "coordinator", "document"):
            with (
                self.subTest(reset=reset),
                self.assertRaisesRegex(ValueError, "coverage"),
            ):
                lifecycle(e[:9] + [[9, reset, 2, False]] + e[9:], "every", [])
        with self.assertRaisesRegex(ValueError, "orphan"):
            lifecycle(e + e[7:9], "every", [])
        e[9][1] = "expired"
        e[-1][1] = "alignment"
        self.assertFalse(lifecycle(e, "every", [10]))

    def test_settled_start(self):
        e = self.events()
        for i in range(1, 5):
            e[i][2] = 3
        e[5][2] = 7
        self.assertEqual(lifecycle(e, "settled", []), {1})
        for index, value in ((1, 4), (2, 2), (3, 2), (4, 2), (5, 15), (5, 23), (5, 6)):
            changed = [x.copy() for x in e]
            changed[index][2] = value
            with self.assertRaisesRegex(ValueError, "eligibility"):
                lifecycle(changed, "settled", [])

    def test_signed_identity(self):
        a = {"P": 200, "submissionNs": 100, "L": 100, "swap": 30, "remaining": 70}
        b = {
            "P": 300,
            "submissionNs": 210,
            "L": 90,
            "swap": 15,
            "remaining": 75,
            "period": 100,
        }
        self.assertEqual(components(a, b), [10, -15, 5])
        for field in ("L", "remaining"):
            with self.assertRaisesRegex(ValueError, "identity"):
                components(a, {**b, field: 0})
        self.assertEqual(ranks([-10, 2, 1, -1]), [-1, 2, 2, 2])

    def test_feedback_gap(self):
        raw, _ = sample_phase("control")
        raw["originNs"] = 1
        for i, f in enumerate(raw["frames"]):
            f.update(
                presentation="presented",
                sequence=10 + 2 * i,
                presentedNs=2000000000 + i * 8334000,
                refreshNs=4166649,
            )
        record = {
            "startup": {
                "boundariesNs": {
                    "reverse": 50,
                    "measurement": 250001000,
                    "end": 1250001000,
                }
            }
        }
        result = process(raw, record, "sample")
        self.assertEqual(result["summary"]["twoMiss"]["count"], 2)
        self.assertEqual(result["intervals"][0]["context"], [0, 1, 2])
        for status in ("missing", "discarded"):
            raw["frames"][1]["presentation"] = status
            result = process(raw, record, "sample")
            self.assertEqual(result["feedback"], [[1, status]])
            self.assertEqual(result["intervals"][0]["category"], "missingFeedback")

    def test_matrix_schedule(self):
        jobs = list(schedule())
        self.assertEqual(len(jobs), 112)
        self.assertEqual(len(set(jobs)), 112)
        self.assertEqual(sum(job[4] is None for job in jobs), 16)

    def test_intervention_and_retained_matrix(self):
        raw, _ = sample_phase("skipfirst")
        raw["alignment"]["variant"] = "settled"
        trace = raw["updateTrace"]
        events = [[1, "window", 3, False]]
        epoch = 3
        for e in trace["events"]:
            ns, name, _, _ = e
            if name == "beginMotion":
                e[2] = 0
            if name == "set" and ns == 1000:
                for _, field, value, _ in self.events()[:9]:
                    if field in ("scroll", "early", "earlyReturn"):
                        value = epoch
                    elif field == "flags":
                        value = 7
                    else:
                        value = 1
                    events.append([ns, field, value, True])
            if name == "calculate":
                events.append(
                    [ns, "consume" if ns == 1002 else "ordinary", epoch, False]
                )
                epoch += 1
            events.append(e)
        trace.update(events=events, count=len(events))
        report = verify_trace(raw, "settled")
        self.assertEqual(report["mismatches"], 1)
        self.assertEqual(report["runs"][0]["recoveryNs"], 13)
        for field in ("painted", "composed", "earlyReturn", "consume", "eligible"):
            event = next(e for e in events if e[1] == field)
            original = event[2]
            event[2] = 0
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify_trace(raw, "settled")
            event[2] = original

    def test_work_comparison(self):
        rows = {}
        for args in schedule():
            rows["-".join(map(str, args)) + ".jsonl"] = {
                "traversal": {"uploads": 4},
                "work": {"paints": 0},
                "events": {"layout": 2},
                "changedTicks": 2,
                "renders": 3,
                "stale": 0,
                "additionalRequests": 0,
                "starts": [],
                "missedStarts": [],
            }
        rows["6.8.0-opengl-1-False-every-A.jsonl"]["work"]["paints"] = 1
        rows["6.12.0-vulkan-2-True-settled-A.jsonl"]["events"]["layout"] = 3
        results = summarize(rows)
        self.assertEqual(
            results["every-reference"]["workDifferences"],
            ["6.8.0-opengl-1-False-every"],
        )
        self.assertEqual(
            results["settled-repeat"]["workDifferences"],
            ["6.12.0-vulkan-2-True-settled"],
        )
        self.assertEqual(results["every-repeat"]["processes"], 16)
        self.assertFalse(results["every-repeat"]["workDifferences"])
