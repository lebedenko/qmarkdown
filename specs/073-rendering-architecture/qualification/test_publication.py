import unittest

from publication import reconstruct, schedule


def evidence():
    events = []

    def emit(t, name, value):
        events.append([t, name, value, False])

    def publish(t, ident, epoch, req, flags):
        eligible = int(req == 2)
        for key, value in (
            ("published", req),
            ("pubId", ident),
            ("pubEpoch", epoch),
            ("pubFlags", flags),
            ("delayMs", 17),
            ("opportunity", eligible),
        ):
            emit(t, key, value)
        if not eligible:
            emit(t, "publication", req)
            emit(t, "surfaceReturn", req)
        else:
            emit(t, "defer" if ident == 2 else "replace", ident)

    emit(1, "window", 1)
    emit(2, "layout", 1)
    publish(3, 1, 1, 1, 31)
    emit(4, "consume", 1)
    emit(11, "consume", 2)
    emit(12, "layout", 2)
    publish(21, 2, 3, 2, 63)
    publish(10000021, 3, 3, 2, 31)
    emit(17000021, "fallback", 3)
    emit(17000022, "flush", 2)
    emit(17000023, "surfaceReturn", 2)
    emit(19000000, "settled", 0)
    return {
        "publication": {
            "version": 1,
            "complete": True,
            "sync": [[2, 1], [3, 1], [4, 2]],
        },
        "updateTrace": {
            "count": len(events),
            "events": events,
            "generations": [[1, 1, 1, 1, 1], [2, 1, 1, 1, 1], [2, 2, 2, 3, 3]],
        },
        "startup": {
            "renders": [
                {"syncStartNs": t, "syncEndNs": t + 1} for t in (10, 20, 18000000)
            ]
        },
    }


class PublicationTests(unittest.TestCase):
    def test_schedule(self):
        cases = set(schedule())
        self.assertEqual(len(cases), 80)
        self.assertEqual(sum(c[4] is None for c in cases), 16)

    def test_replacement_preserves_deadline(self):
        _, counts, delays = reconstruct(evidence(), "coalesced")
        for key in ("defer", "replace", "fallback", "prefetch"):
            self.assertEqual(counts[key], 1)
        self.assertEqual(delays, [7999980])

    def test_missing(self):
        for name in ("defer", "replace", "pubFlags", "fallback", "flush", "settled"):
            raw = evidence()
            t = raw["updateTrace"]
            t["events"] = [e for e in t["events"] if e[1] != name]
            t["count"] = len(t["events"])
            with self.subTest(name=name), self.assertRaises(ValueError):
                reconstruct(raw, "coalesced")

    def test_invalid(self):
        for name, value in (
            ("pubEpoch", 4),
            ("pubId", 2),
            ("pubFlags", 23),
            ("delayMs", 0),
            ("fallback", 2),
            ("opportunity", 0),
        ):
            raw = evidence()
            event = next(
                e for e in reversed(raw["updateTrace"]["events"]) if e[1] == name
            )
            event[2] = value
            with self.subTest(name=name), self.assertRaises(ValueError):
                reconstruct(raw, "coalesced")

    def test_stale(self):
        for index in (0, 2, 3, 4):
            raw = evidence()
            raw["updateTrace"]["generations"][-1][index] -= 1
            with self.assertRaises(ValueError):
                reconstruct(raw, "coalesced")
        raw = evidence()
        raw["publication"]["sync"][-1][1] = 1
        with self.assertRaises(ValueError):
            reconstruct(raw, "coalesced")

    def test_conflict(self):
        raw = evidence()
        events = raw["updateTrace"]["events"]
        events.insert(-5, [10000021, "publication", 2, False])
        raw["updateTrace"]["count"] += 1
        with self.assertRaises(ValueError):
            reconstruct(raw, "coalesced")
        with self.assertRaises(ValueError):
            reconstruct(evidence(), "every")

    def test_early_fallback(self):
        raw = evidence()
        raw["updateTrace"]["events"][-4][0] -= 1
        with self.assertRaisesRegex(ValueError, "early fallback"):
            reconstruct(raw, "coalesced")

    def test_incomplete_or_unknown_refresh_is_immediate(self):
        for name, value in (("pubFlags", 23), ("pubFlags", 29), ("delayMs", 0)):
            raw = evidence()
            t = raw["updateTrace"]
            events = t["events"]
            pos = next(i for i, e in enumerate(events) if e[1] == "defer")
            for event in events[pos - 5 : pos]:
                if event[1] == name:
                    event[2] = value
                if event[1] == "opportunity":
                    event[2] = 0
            events[pos : pos + 1] = [
                [21, "publication", 2, False],
                [21, "surfaceReturn", 2, False],
            ]
            next(e for e in events if e[1] == "replace")[1] = "defer"
            for event in events[-4:]:
                event[0] += 10000000
            for key in ("syncStartNs", "syncEndNs"):
                raw["startup"]["renders"][-1][key] += 10000000
            t["count"] = len(events)
            _, counts, _ = reconstruct(raw, "coalesced")
            self.assertEqual(counts["immediate"], 2)

    def test_missing_take(self):
        raw = evidence()
        events = raw["updateTrace"]["events"]
        events[-4:-1] = [
            [17000021, "take", 3, False],
            [17000022, "early", 3, False],
            [17000023, "earlyReturn", 3, False],
        ]
        reconstruct(raw, "coalesced")
        events.pop(-4)
        raw["updateTrace"]["count"] -= 1
        with self.assertRaises(ValueError):
            reconstruct(raw, "coalesced")
