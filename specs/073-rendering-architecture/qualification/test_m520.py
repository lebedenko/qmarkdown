import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import vulkan_analysis as a
import vulkan_calls as v
from test_m519 import trace
from vulkan_trace import associate, decode


def synthetic(path, condition):
    data, events = trace()
    for c in data[2:]:
        c[3] *= 10_000_000
        c[4] *= 10_000_000
    events[0].update(at=700_000_000, swap=300_000_000, tick=1, phase="warmup")
    events[1].update(
        at=1_500_000_000,
        swap=220_000_000,
        markers=[1_510_000_000, 1_600_000_000],
        tick=2,
        delta=1,
        spacing=800_000_000,
    )
    startup = {
        "motionNs": 0,
        "updates": [{}, {"advanceNs": 1, "requestNs": 2, "updatedNs": 3}],
        "renders": [
            {"submissionNs": 700_000_000},
            {
                "syncStartNs": 1_020_000_000,
                "syncEndNs": 1_030_000_000,
                "renderStartNs": 1_040_000_000,
                "submissionNs": 1_500_000_000,
            },
        ],
    }
    path.write_text("\n\n" + v.encode({"startup": startup}))
    if condition == "B":
        path.with_suffix(".calls.json").write_text(v.encode(data))
    w = {
        "frames": 1,
        "renders": 1,
        "gaps": 1,
        "rate": 0,
        "extra": 0,
        "transitions": 0,
        "uninterrupted": 1,
        "alternating": 0,
        "ns": {k: [1] * 4 for k in ("gpu", "swap", "render", "publication")},
    }
    return {
        "condition": condition,
        "events": events,
        "sha256": v.digest(path),
        "pre": {"start": 0},
        "post": {"start": 2_000_000_000},
        "start": 1_010_000_000,
        "deviationNs": [1],
        "driftNs": 0,
        "onset": {"gpu": None},
        "late": True,
        "postP5": False,
        "windows": {"measurement": w},
        "startupNs": dict.fromkeys(
            ("composition", "swap", "forward", "reverse", "motion"), 10
        ),
    }


class Balanced(unittest.TestCase):
    def test_crossings(self):
        for offset in (3, 37, 1000000):
            data, events = trace()
            data[-1][4] = 180 + offset
            associate(decode(data), events)
            self.assertEqual(events[-1]["returnMinusSwap"], offset)
            parts, other = a.partition(165, 180, 7, decode(data)[-2:])
            self.assertEqual((parts["present"], parts["outside"], other), (9, 6, []))

    def test_contradictions(self):
        for index, col, value in [
            (-1, 7, 44),  # Unknown presentation semaphore
            (-2, 10, 99),  # Wrong command buffer
            (-1, -1, 2),  # Different image
            (-2, 3, 151),  # Overlap on the same thread
        ]:
            data, events = trace()
            data[index][col] = value
            with self.assertRaises((KeyError, ValueError)):
                associate(decode(data), events)
        for at, swap in [(162, 30), (150, 21)]:
            data, events = trace()
            events[-1].update(at=at, swap=swap)
            with self.assertRaisesRegex(ValueError, "outside swap"):
                associate(decode(data), events)
        data, events = trace()
        data[0] -= 1
        with self.assertRaises(ValueError):
            associate(decode(data[:-1]), events)

    def test_interruption(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(v, "BALANCED", Path(tmp) / "run"),
            patch.object(v.drift, "run", side_effect=ValueError("stop")),
        ):
            with self.assertRaises(ValueError):
                v.capture(v.BalancedLayer, None)
            record = json.loads((v.BALANCED / "interrupted.json").read_text())
            self.assertEqual(record["position"], 1)
            self.assertIn("stop", record["reason"])
            with self.assertRaisesRegex(ValueError, "no retries"):
                v.run("capture", True)

    def test_full_analysis(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(v.power, "inspect"),
            patch.object(v.Layer, "verify"),
        ):
            layer = object.__new__(v.BalancedLayer)
            root = Path(tmp)
            rows = []
            for session, order in enumerate(v.power.SESSIONS, 1):
                folder = root / str(session)
                folder.mkdir()
                for i, c in enumerate(order, 1):
                    path = folder / f"{i:02}-{c}.jsonl"
                    row = synthetic(path, c)
                    layer.inspect(row, path)
                    rows.append(row)
            result = a.analyze(rows, [[0, v.drift.IDLE]], root)
            self.assertEqual(len(result["comparison"]["pairs"]), 16)
            self.assertEqual(
                result["attribution"]["quarter"]["all"]["present"]["count"], 16
            )
            for d in result["details"]:
                if d["group"] == "B":
                    self.assertEqual(
                        sum(d["events"][0]["refined"].values()), 800_000_000
                    )
                    self.assertEqual(d["offsets"]["positive"], 0)
