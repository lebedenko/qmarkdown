import unittest
from unittest.mock import Mock, patch

import residual as r


class Residual(unittest.TestCase):
    def test_signed_means(self):
        rows = [
            {"at": 10, "swap": 10, "markers": [8, 21]},
            {"at": 20, "swap": 20, "markers": [23, 30]},
        ]
        for e in rows:
            r.split(e)
        self.assertEqual((rows[0]["lead"], rows[0]["residual"]), (-2, -1))
        d = r.distribution(rows, r.RENDER)
        self.assertEqual(sum(d[k]["mean"] for k in r.RENDER[:3]), 15)
        self.assertEqual(d["residual"]["median"], -1)
        self.assertEqual(d["residual"]["p95"], 10)
        for pair in ([5, 5], [6, 5], [1.5, 2]):
            with self.assertRaises(ValueError):
                r.split({"at": 1, "swap": 3, "markers": pair})

    def test_cross_boundary(self):
        events = []
        frames = []
        for i, tick in enumerate([1, 0, 0, 2]):
            s = i * 10
            frames.append(
                {
                    "submissionNs": s,
                    "syncStartNs": s - 4,
                    "syncEndNs": s - 3,
                    "renderStartNs": s - 2,
                }
            )
            events.append(
                {
                    "at": s,
                    "tick": tick,
                    "swap": 4,
                    "markers": [s + 1, s + 2],
                    "phase": "measurement" if i else "warmup",
                }
            )
        events.append({"at": 10 + r.SECOND, "tick": 0, "phase": "settlement"})
        events[3].update(delta=3, spacing=30)
        startup = {
            "motionNs": 0,
            "renders": frames,
            "updates": [{}, {"advanceNs": 21, "requestNs": 25, "updatedNs": 26}],
        }
        row = {
            "events": events,
            "start": 10,
            "windows": {"measurement": {"renders": 3, "frames": 1}},
        }
        measured = r.measurement(row, startup)
        self.assertEqual(len(measured), 3)
        g = measured[-1]["gap"]
        self.assertEqual([g[k] for k in r.GAP[:4]], [4, 8, 18, 30])
        self.assertEqual((g["advance"], g["update"]), (1, 1))
        a, b = r.window(measured, 10, 30), r.window(measured, 30, 40)
        self.assertEqual(a["unarmed"]["count"], 2)
        self.assertEqual(a["gaps"]["count"], 0)
        self.assertEqual(b["cadence"]["rate"], 200)
        self.assertEqual(b["gaps"]["spacing"]["sum"], 30)
        events[3]["spacing"] = 29
        with self.assertRaisesRegex(ValueError, "gap identity"):
            r.measurement(row, startup)
        frames[1]["syncStartNs"] = 3
        with self.assertRaisesRegex(ValueError, "CPU order"):
            r.measurement(row, startup)

    def test_repricing(self):
        def sample(extra, cost):
            gap = dict.fromkeys(r.GAP, 0)
            gap.update(extra=extra, intervening=cost)
            e = dict.fromkeys(r.RENDER, 0)
            return r.window([dict(e, at=1, tick=1, delta=extra + 1, gap=gap)], 0, 2)

        change = r.changes(sample(1, 10), sample(3, 36))
        self.assertEqual((change["extraCost"], change["durationCost"]), (20, 6))

    def test_onset(self):
        half = 5 * r.BIN
        rows = [{"at": 0, "tick": 1, "residual": 100}]
        rows.extend({"at": half + i, "tick": i + 2, "residual": 105} for i in range(11))
        self.assertIsNone(r.residual_onset(rows[:-1], 0))
        self.assertEqual(r.residual_onset(rows, 0), half + 1)
        rows[-3:] = [dict(e, residual=104) for e in rows[-3:]]
        self.assertIsNone(r.residual_onset(rows, 0))
        self.assertIsNone(r.residual_onset(rows[1:], 0))
        self.assertIsNone(r.around([], 0, 9 * r.BIN + 1)["change"])
        self.assertIsNotNone(r.around([], 0, 9 * r.BIN)["change"])

    def test_support(self):
        def sample(s, d):
            return r.distribution([{"swap": s, "residual": d}], ("swap", "residual"))

        base = sample(100, 90)
        d = r.dominance(base, sample(200, 165), 1)
        self.assertTrue(d["nominal"])
        self.assertFalse(d["low"])
        self.assertFalse(r.dominance(base, sample(100, 95), 0)["nominal"])
        self.assertIsNone(r.dominance(base, {"count": 0}, 0))
        self.assertTrue(r.decision({i: i != 0 for i in range(9)})["passes"])
        self.assertFalse(r.decision({i: i != 0 for i in range(7)})["passes"])

    def test_replay_guards(self):
        with (
            patch.object(r.power, "historical", return_value=({}, {})),
            patch.object(r.overhead, "digest", return_value="altered"),
            self.assertRaisesRegex(ValueError, "pins"),
        ):
            r.replay()
        with self.assertRaisesRegex(ValueError, "detector replay"):
            r.summarize([], True)
        path = Mock()
        path.read_bytes.return_value = b"incomplete"
        with self.assertRaisesRegex(ValueError, "changed render"):
            r.process({"sha256": "old"}, path, "m515", 1)
