"""Offline only. Never open a session or run the measured programs."""

import json
import tempfile
import unittest
from copy import deepcopy
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch

from m527 import digest, read
from m548.analysis import PAIRED, paired
from m549.capacity import HEADER
from m549.workload import lanes
from m550 import HERE
from m550.__main__ import main
from m550.analysis import accounting, metrics
from m550.reader import associate, sealed
from m550.session import ORDER, STEPS, Mock, compare, evaluate, ready, restored
from m550.synthetic import binary, generate


class Evidence(unittest.TestCase):
    def setUp(self):
        self.view, self.rows, self.worker = generate(20, 4)

    def test_interleaving(self):
        data = binary(12, self.rows, self.worker)
        result = sealed(self.view, data, digest(data), 12)
        self.assertEqual(result["frames"], 4)
        self.assertEqual(result["counts"]["empty"], 5)
        self.assertEqual(result, associate(self.view, lanes(self.rows + self.worker)))

    def test_integrity(self):
        data = binary(12, self.rows, self.worker)
        for offset in (0, 8, 16, 20, 24, 28, 32, 36, 40, 44, 48, 52, 56, 60, 64, -1):
            broken = bytearray(data)
            broken[offset] ^= 1
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                sealed(self.view, broken, digest(broken), 12)
        with self.assertRaises(ValueError):
            sealed(self.view, data, digest(data), 13)
        self.assertEqual(HEADER.unpack_from(data)[2], 12)

    def test_loss_and_corruption(self):
        rows = self.rows + self.worker
        for tag in {r[0] for r in rows}:
            i = next(i for i, r in enumerate(rows) if r[0] == tag)
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                associate(self.view, lanes(rows[:i] + rows[i + 1 :]))
        for tag, field in (
            ("REAP", 3),
            ("FBRQ", 7),
            ("LINK", 2),
            ("SEND", 4),
            ("WORK", 2),
            ("FLIP", 5),
            ("SYNC", 2),
            ("RSRV", 2),
            ("KIND", 6),
            ("CMIT", 3),
            ("PLAN", 5),
            ("WHEN", 4),
        ):
            changed = list(rows)
            i = next(i for i, r in enumerate(rows) if r[0] == tag)
            r = list(rows[i])
            r[field] += 1
            changed[i] = tuple(r)
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                associate(self.view, lanes(changed))
        for extra in ([("FULL", 1)], [("SURF", 1, 2, 3, 4)] * 257, [("DROP", 2)]):
            with self.assertRaises(ValueError):
                associate(self.view, lanes(rows + extra))

    def test_viewer(self):
        for field in (
            "sequence",
            "syncOutputProxyId",
            "refreshNs",
            "presentationFlags",
            "serial",
            "presentedNs",
            "submissionNs",
        ):
            v = deepcopy(self.view)
            v["frames"][1][field] += 1
            with self.subTest(field=field), self.assertRaises(ValueError):
                if field == "submissionNs":
                    metrics(v)
                else:
                    associate(v, lanes(self.rows + self.worker))
        for key in ("observerId", "surfaceId", "pid"):
            with self.assertRaises(ValueError):
                associate(dict(self.view, **{key: 55}), lanes(self.rows + self.worker))
        self.view["requests"][1] += 1
        with self.assertRaises(ValueError):
            associate(self.view, lanes(self.rows + self.worker))

    def test_stalls_sequences_publication_and_cadence(self):
        for change in ("stall", "sequence", "publication", "cadence"):
            v = deepcopy(self.view)
            if change == "stall":
                v["frames"][-1]["presentedNs"] += 100000001
            if change == "sequence":
                v["frames"][-1]["sequence"] = 0
            if change == "publication":
                v["publication"]["sync"][0][1] += 1
            if change == "cadence":
                v["startup"]["renders"][1]["tick"] = 0
            with self.subTest(change=change), self.assertRaises(ValueError):
                metrics(v)


class Supervision(unittest.TestCase):
    def setUp(self):
        self.manifest = {
            "arms": {
                a: {
                    "executable": "/" + a,
                    "sha": a,
                    "libraries": {"lib": a},
                    "search": "/private/" + a,
                }
                for a in "UI"
            },
            "reference": {"viewer": "pinned"},
        }
        self.mock = Mock(0, self.manifest)
        with patch(
            "m550.session.generate", side_effect=lambda pid, n: generate(pid, 4)
        ):
            for step in STEPS:
                self.mock.step(step)
        self.r = self.mock.record

    def test_control_drift(self):
        for section, k, v in (
            ("login", "vt", 1),
            ("login", "active", False),
            ("environment", "WAYLAND_DISPLAY", "inherited"),
            ("viewerEnvironment", "WAYLAND_DISPLAY", "desktop"),
            ("viewerEnvironment", "M549_TRACE", "leaked"),
            ("environment", "NOTIFY_SOCKET", "service"),
            ("environment", "HYPRLAND_NO_SD_TARGET", "0"),
            ("environment", "PATH", "/usr/bin"),
            ("environment", "LD_LIBRARY_PATH", "/private/I"),
            ("environment", "WAYLAND_DEBUG", "1"),
            ("identity", "sha", "changed"),
            ("identity", "dynamic", {"private/vulkan": "other"}),
            ("identity", "executable", "/I"),
            ("identity", "mapped", {"lib": "I"}),
            ("identity", "mapped", {"lib": "U", "plugin": "asan"}),
            ("reference", "scale", 100),
            ("reference", "workload", []),
        ):
            r = deepcopy(self.r)
            r[section][k] = v
            with self.subTest(k=k), self.assertRaises(ValueError):
                ready(r, 0, self.manifest)
        self.r["samples"][0][1] = 90
        with self.assertRaises(ValueError):
            ready(self.r, 0, self.manifest)

    def test_restore(self):
        for key, value in (
            ("after", {}),
            ("confirmed", False),
            ("remaining", ["viewer"]),
            ("shutdownSeconds", 6),
        ):
            with self.assertRaises(ValueError):
                restored(dict(self.r, **{key: value}))

    def test_shutdown_order_and_drain(self):
        for key, value in (
            ("arm", "I"),
            ("steps", STEPS[::-1]),
            ("serialized", False),
            ("drained", False),
        ):
            with self.assertRaises(ValueError):
                evaluate(
                    dict(self.r, **{key: value}), 0, self.manifest, self.mock.view, None
                )
        with self.assertRaises(ValueError):
            Mock(0, self.manifest).step("viewer")
        with self.assertRaises(ValueError):
            main(["native"])

    def test_accounting(self):
        cpu = self.r["cpu"]
        view = self.mock.view
        result = accounting(cpu, 100, view)
        self.assertEqual(result["total"], [380, 100])
        self.assertEqual(result["measured"], [200, 48])
        self.assertEqual(result, accounting(cpu, 100, dict(view, cpu=0)))
        for broken in (
            cpu[1:],
            cpu + cpu[:1],
            *[
                [dict(cpu[0], **{k: v}), *cpu[1:]]
                for k, v in (
                    ("exclusive", False),
                    ("parent", 42),
                    ("clock", "estimated"),
                    ("reaped", False),
                    ("motion", [0, 1]),
                    ("samples", [[0, 0]]),
                )
            ],
        ):
            with self.assertRaises(ValueError):
                accounting(broken, 100, view)

    def test_interrupt_reserves_session(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "slot"
            with self.assertRaises(InterruptedError):
                Mock(0, self.manifest).run(path, "drain")
            r = json.loads(read(path / "partial.json"))
            restored(r)
            self.assertIn("viewer", r["stopped"])
            with self.assertRaises(FileExistsError):
                Mock(0, self.manifest).run(path)
            self.assertEqual(json.loads(read(path / "partial.json")), r)

    def test_pair_work(self):
        run, details = evaluate(self.r, 0, self.manifest, self.mock.view, None)
        with self.assertRaisesRegex(ValueError, "drift"):
            compare([(run, details), (run, dict(details, work={}))])

    def test_config(self):
        conf = read(HERE / "hyprland.lua").decode()
        for key in ("exec", "source", "plugin", "env", "bind"):
            self.assertNotRegex(conf, rf"(?m)^\s*(hl\.)?{key}")
        self.assertIn("vrr = 0", conf)

    def test_interruption_at_each_stage(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch("m550.session.generate", side_effect=lambda pid, n: generate(pid, 4)),
        ):
            for name in STEPS:
                path = Path(folder) / name
                with self.subTest(name=name), self.assertRaises(InterruptedError):
                    Mock(1, self.manifest).run(path, name)
                partial = json.loads(read(path / "partial.json"))
                restored(partial)
                self.assertEqual(partial["steps"], STEPS[: STEPS.index(name)])

    def test_all_paired_boundaries(self):
        base = dict(
            cpu=1000,
            frames=1000,
            skip=0,
            median=1,
            p95=2,
            p99=3,
            maxGapNs=100000000,
            complete=True,
            correct=True,
            equivalent=True,
            overflow=False,
            cadence="uninterrupted",
            **{"within1.1T": 1, "within2T": 1},
        )
        for k, limit in PAIRED.items():
            delta = limit * (
                base[k]
                if k in ("frames", "cpu")
                else -1
                if k.startswith("within")
                else 1
            )
            for multiple in (1, 2):
                for excess in (0, Fraction(1, 10000)):
                    runs = [dict(base, arm=a) for a in ORDER]
                    for i, r in enumerate(runs):
                        if r["arm"] == "I" and (i == 3 or multiple == 1 and i > 1):
                            r[k] += delta * (multiple + excess)
                    with self.subTest(k=k, multiple=multiple, excess=excess):
                        self.assertEqual(
                            paired(runs), "failed" if excess else "demonstrated"
                        )
