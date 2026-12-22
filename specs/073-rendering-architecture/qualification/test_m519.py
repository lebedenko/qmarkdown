import unittest
from unittest.mock import patch

import vulkan_analysis as a
import vulkan_calls as v
from vulkan_trace import Call, associate, decode


def trace():
    rows = [["CreateSwapchainKHR", 0, 8], ["CreateQueryPool", 2, 16384, 9]]
    events = []
    for i in range(2):
        rows.extend(
            [
                ["AcquireNextImageKHR", 8, 4, 0, 1],
                ["BeginCommandBuffer", 2],
                ["CmdWriteTimestamp", 2, 9, i * 2, 1],
                ["CmdWriteTimestamp", 2, 9, i * 2 + 1, 8192],
                ["EndCommandBuffer", 2],
                ["QueueSubmit", 1, 0, 1, 0, 0, 0],
                ["QueueSubmit2KHR", 1, 5, 1, 1, 2, 1, 4, 1, 3],
                ["QueuePresentKHR", 1, 1, 3, 1, 8, 1],
            ]
        )
        events.append(
            {"tick": i, "phase": "measurement", "at": len(rows) * 10 - 30, "swap": 30}
        )
    return [
        len(rows),
        0,
        *[
            [i, n, 7, i * 10 + 1, i * 10 + 2, 0, *args]
            for i, (n, *args) in enumerate(rows)
        ],
    ], events


class Trace(unittest.TestCase):
    def test_reuse(self):
        data, events = trace()
        links = associate(decode(data), events)
        self.assertEqual([links[i]["submit"].seq for i in range(2)], [8, 16])
        self.assertEqual(v.encode(events), v.encode(list(events)))

    def test_invalid(self):
        for row, col in [(0, 0), (2, 4), (5, 8), (8, -1), (9, -1), (9, 2)]:
            data, events = trace()
            data[row + 2][col] += -5 if col == 4 else 1
            with self.assertRaises((ValueError, KeyError)):
                associate(decode(data), events)
        data, _ = trace()
        with self.assertRaises(ValueError):
            decode(data[:-1])
        data[1] = 1
        with self.assertRaises(ValueError):
            decode(data)


class Accounting(unittest.TestCase):
    def test_clipped_intervals(self):
        calls = [
            Call(0, "QueueSubmit", 1, 1, 12, 0, []),
            Call(1, "QueuePresentKHR", 1, 11, 19, 0, []),
            Call(2, "DeviceWaitIdle", 2, 12, 25, 0, []),
        ]
        event = {"at": 5, "markers": [6, 10], "swap": 15, "residual": 10}
        levels = a.account(event, calls, 1, 12)
        p = levels["nominal"]
        self.assertEqual((p["submit"], p["present"], p["outside"]), (2, 7, 1))
        self.assertEqual(event["otherThreads"], [[2, 8]])
        self.assertEqual(levels["late"]["negative"], -2)
        self.assertEqual(levels["early"]["balance"], 22)

    def test_return_crosses_reconstructed_swap(self):
        data, events = trace()
        data[11][4] = 101
        associate(decode(data), events)
        self.assertEqual(events[0]["returnMinusSwap"], 1)
        events[0]["swap"] = 20
        with self.assertRaises(ValueError):
            associate(decode(data), events)

    def test_swapchain_generation(self):
        data, events = trace()
        data[12:12] = [
            [0, "DestroySwapchainKHR", 7, 0, 0, 0, 8],
            [0, "CreateSwapchainKHR", 7, 0, 0, 0, 0, 8],
        ]
        data[0] += 2
        for i, c in enumerate(data[2:]):
            c[0], c[3], c[4] = i, 10 * i + 1, 10 * i + 2
        events[1]["at"] += 20
        links = associate(decode(data), events)
        self.assertNotEqual(links[0]["generation"], links[1]["generation"])

    def test_dominance(self):
        def window(value):
            row = {"count": 1}
            for shift in a.SHIFTS:
                for name in (*a.PARTS, "balance"):
                    row[shift + "_" + name] = {
                        "sum": value if name in ("balance", "present") else 0
                    }
            return {k: row for k in a.KINDS}

        ds = [
            {
                "position": i,
                "session": i % 2 + 1,
                "group": "B",
                "late": True,
                "quarter": window(100),
                "baseline": window(0),
            }
            for i in range(7)
        ]

        def result(rows):
            return a.attribution(rows, "quarter")["armed"]["present"]

        self.assertFalse(result(ds[:2])["passes"])
        self.assertFalse(result(ds[::2])["passes"])
        self.assertTrue(result(ds)["passes"])
        ds[0]["quarter"]["armed"]["early_present"]["sum"] = 74
        vote = result(ds)
        self.assertEqual(vote["support"], 6)
        self.assertFalse(vote["passes"])
        self.assertEqual(vote["shares"]["0"]["nominal_nominal"], 1)

    def test_incidence(self):
        for n, flag in [(2, None), (3, "amplification"), (-3, "suppression")]:
            self.assertEqual(
                a.incidence([1 if n > 0 else -1] * abs(n) + [0] * (16 - abs(n)))[
                    "flag"
                ],
                flag,
            )

    def test_interrupted_evidence(self):
        with (
            patch.object(v, "digest", return_value="changed"),
            self.assertRaisesRegex(ValueError, "interrupted manifest"),
        ):
            v.partial(None, None)
        self.assertEqual(v.encode({"b": 1, "a": 2}), v.encode({"a": 2, "b": 1}))

    def test_balanced_comparison(self):
        rows = []
        for i, c in enumerate("".join(v.power.SESSIONS)):
            detail = {
                "group": c,
                "index": i % 16 + 1,
                "late": False,
                "onset": {"gpu": None},
                "events": [{"residual": 10 if c == "A" else 13}],
            }
            rows.append(
                {"condition": c, "late": False, "postP5": False, "detail": detail}
            )

        def metrics(row):
            return dict.fromkeys(
                [
                    "frames",
                    "render50",
                    "gpu50",
                    "swap50",
                    "composition",
                    "swap",
                    "forward",
                    "reverse",
                    "motion",
                    "publication50",
                ],
                100,
            ) | {"rate": 15 if row["condition"] == "B" else 10}

        with (
            patch.object(a.timing.drift_analysis, "metrics", metrics),
            patch.object(a, "enrich") as mock,
        ):
            result = a.analyze(rows, [], v.ROOT)
        self.assertEqual(mock.call_count, 16)
        stats = result["comparison"]["metrics"]
        self.assertTrue(stats["rate"]["effect"])
        self.assertEqual(stats["medianResidual"]["sessions"], [3, 3])
        self.assertFalse(result["attribution"]["gpu"]["all"]["present"]["passes"])

    def test_child_scope(self):
        from pathlib import Path

        layer = object.__new__(v.Layer)
        with patch.dict(v.os.environ, {}, clear=True), patch.object(layer, "verify"):
            with layer.observe(Path("01-B.jsonl"), "GPU"):
                self.assertEqual(v.os.environ["VK_INSTANCE_LAYERS"], v.NAME)
            self.assertFalse(v.os.environ)
