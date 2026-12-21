import unittest
from unittest.mock import Mock

import power
import power_analysis as a
import sampler


class Observer(unittest.TestCase):
    def test_schedule(self):
        x, y = power.SESSIONS
        self.assertEqual(x, "ABBABAABBAABABBA")
        self.assertEqual(y, x.translate(str.maketrans("AB", "BA")))
        for order in (x, y):
            self.assertEqual(
                sorted(order[i : i + 2] for i in range(0, 16, 2)),
                ["AB"] * 4 + ["BA"] * 4,
            )
        self.assertEqual(power.drift.IDLE, 120_000_000_000)

    def test_library(self):
        for error in ("", "init", "uuid", "query"):
            with self.subTest(error=error):
                self.exercise_library(error)

    def exercise_library(self, error):
        lib = Mock()
        lib.nvmlInit_v2.return_value = int(error == "init")
        lib.nvmlDeviceGetHandleByUUID.return_value = 0

        def identity(device, buffer, size):
            buffer.value = b"other" if error == "uuid" else b"GPU"
            return 0

        lib.nvmlDeviceGetUUID.side_effect = identity
        lib.nvmlDeviceGetPerformanceState.return_value = 0
        lib.nvmlDeviceGetClockInfo.return_value = int(error == "query")
        lib.nvmlShutdown.return_value = 0
        ready = Mock()
        samples = []
        clock = iter([1, 1, 40000001, 40000002, 40000003])

        def run():
            sampler.collect(
                lib,
                "GPU",
                samples,
                ready,
                Mock(side_effect=[False, True]),
                clock.__next__,
            )

        if error:
            with self.assertRaises((RuntimeError, ValueError)):
                run()
            ready.assert_not_called()
        else:
            run()
            ready.assert_called_once()
            self.assertEqual(samples[0]["missed"], 2)
            self.assertEqual(lib.nvmlDeviceGetHandleByUUID.call_args.args[0], b"GPU")
            self.assertEqual(
                [call.args[1] for call in lib.nvmlDeviceGetClockInfo.call_args_list],
                [0, 2],
            )
        if error == "query":
            self.assertEqual(samples[0]["errors"], [0, 1, 1])
        self.assertEqual(lib.nvmlShutdown.call_count, int(error != "init"))

    def test_coverage(self):
        def samples(skip):
            missed = 0
            for i in range(1, 53):
                if i in skip:
                    missed += 1
                    continue
                t = i * sampler.PERIOD
                yield {
                    "deadline": t,
                    "start": t,
                    "end": t + 1,
                    "values": [0, 500, 500],
                    "errors": [0] * 3,
                    "missed": missed,
                }
                missed = 0

        def check(rows):
            return a.coverage(rows, 2 * sampler.PERIOD)

        self.assertEqual(check(list(samples([])))["samples"], 50)
        self.assertEqual(check(list(samples([4, 5, 10, 20, 30])))["samples"], 45)
        for skip in ([4, 5, 6], range(3, 15, 2), [52]):
            with self.assertRaises(ValueError):
                check(list(samples(skip)))
        for key, val in (("start", 1), ("values", [16, 1, 2]), ("errors", [1, 0, 0])):
            rows = list(samples([]))
            rows[2][key] = val
            with self.assertRaises(ValueError):
                check(rows)


class Timing(unittest.TestCase):
    def test_threshold(self):
        rows = [
            {
                "at": t * a.MS,
                "markers": [t, t + 1],
                "tick": 1,
                "gpu": 20000,
                "swap": 100 if t <= 500 else 105,
                "spacing": 1,
                "delta": 2,
                "publication": [],
                "render": 1,
            }
            for t in [0, 500, *range(501, 511), 1000]
        ]
        self.assertIsNone(a.onsets(rows, 0)["gpu"])
        self.assertEqual(a.onsets(rows, 0)["swap"], 501 * a.MS)
        self.assertIsNone(a.onsets(rows[:-2], 0)["swap"])
        for e in rows[-5:]:
            e["gpu"] = 20001
        self.assertIsNone(a.onsets(rows, 0)["gpu"])
        rows[-6]["gpu"] = 20001
        self.assertEqual(a.onsets(rows, 0)["gpu"], 506)
        self.assertEqual(a.window(rows, 500 * a.MS, 501 * a.MS)["extra"], 1)

    def test_uncertainty(self):
        self.assertEqual(
            [a.relation(10, 20, t, 2) for t in (7, 8, 22, 23, None)],
            ["after", "overlap", "overlap", "before", "undetected"],
        )

    def test_direction(self):
        self.assertTrue(a.summarize([-5] * 14 + [1, 1])["effect"])
        self.assertFalse(a.summarize([5] * 13 + [-1] * 3)["effect"])
        self.assertFalse(a.summarize([5] * 8 + [-5] * 8)["effect"])
        self.assertEqual(set(a.summarize([5] * 8 + [-5] * 8)["omitted"]), {-5, 5})


class Supervisor(unittest.TestCase):
    def test_intervention_and_manifest(self):
        from contextlib import contextmanager
        from itertools import count
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        drift = power.drift
        ticks = count(1, drift.IDLE)
        active = []

        def snapshot():
            self.assertFalse(active)
            return {"uuid": "GPU", "start": next(ticks), "duration": 1}

        @contextmanager
        def observe(path, uuid):
            self.assertEqual(uuid, "GPU")
            active.append(path)
            try:
                yield
            finally:
                active.pop()
                path.with_suffix(".samples.json").write_text("[]")

        def launch(path, *args, **kwargs):
            self.assertEqual(drift.os.environ["M515_MODE"], "F")
            self.assertEqual(active, [path] if path.stem.endswith("B") else [])
            path.write_text("fixture")

        with (
            TemporaryDirectory() as folder,
            patch.object(drift.cd, "build"),
            patch.object(drift, "snapshot", snapshot),
            patch.object(
                drift,
                "validate",
                return_value={
                    "pre": {"start": 1},
                    "windows": {"measurement": {"frames": 1}},
                },
            ),
            patch.object(drift.reader, "launch", side_effect=launch) as viewer,
            patch.object(drift.time, "sleep") as sleep,
            patch.object(drift.time, "monotonic_ns", side_effect=lambda: next(ticks)),
            patch.dict(drift.os.environ),
            patch("builtins.print"),
            patch.object(sampler, "observe", observe),
        ):
            base = Path(folder)
            module = f"{drift.gpu.VERSION}/src/QMarkdown/libQMarkdown.so"
            binary = base / module
            binary.parent.mkdir(parents=True)
            binary.write_text("fixture")
            digest = drift.o.digest(binary)
            binaries = {"m511/" + module: digest}
            pins = {"viewer": digest, "uuid": "GPU", "binaries": binaries}

            def run(capture):
                return drift.run(
                    capture,
                    base=base,
                    sessions=power.SESSIONS,
                    pins=pins,
                    observer=sampler,
                )

            with (
                patch.object(drift, "BASE", base),
                patch.object(drift, "VIEWER", binary),
                patch.object(drift.cd, "BINARIES", binaries),
            ):
                run(True)
                run(False)
                sleep.assert_called_once_with(120)
                self.assertEqual(viewer.call_count, 32)
                root = base / "isolated/1"
                self.assertEqual(len(list(root.glob("*.samples.json"))), 8)
                (root / "02-B.samples.json").write_text("altered")
                with self.assertRaisesRegex(ValueError, "altered"):
                    run(False)
                with self.assertRaises(FileExistsError):
                    run(True)


class Matched(unittest.TestCase):
    def test_order_reversal_and_suppression(self):
        from unittest.mock import patch

        rows = []
        for i, c in enumerate("".join(power.SESSIONS)):
            rows.append(
                {
                    "condition": c,
                    "late": i == 0,
                    "postP5": i == 0,
                    "frames": 100 + 10 * (i % 2),
                }
            )

        def metrics(row):
            return dict.fromkeys(
                (
                    "rate",
                    "render50",
                    "gpu50",
                    "swap50",
                    "composition",
                    "swap",
                    "forward",
                    "reverse",
                    "motion",
                    "publication50",
                ),
                1,
            ) | {"frames": row["frames"]}

        with patch.object(a.drift_analysis, "metrics", metrics):
            result = a.compare(rows)
        frames = result["metrics"]["framesPercent"]
        self.assertEqual(frames["orders"]["AB"], 10)
        self.assertLess(frames["orders"]["BA"], -9)
        self.assertFalse(frames["effect"])
        self.assertEqual(result["discordant"], [1])
        self.assertEqual(result["pairs"][0]["late"], -1)
