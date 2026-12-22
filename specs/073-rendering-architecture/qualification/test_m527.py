import errno
import json
import shutil
import signal
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import m527 as m
import m527_analysis as a


def fixture():
    monitor = {
        "name": "eDP-1",
        "focused": True,
        "width": 2560,
        "height": 1600,
        "scale": 1.25,
        "refreshRate": 240.001,
    }
    connector = {
        "id": 7,
        "type": 14,
        "index": 1,
        "state": 1,
        "encoder": 3,
        "crtc": 4,
        "active": True,
        "mode": [2560, 1600, 1200245, 3000, 1667, 0, 0],
    }
    card = {
        "primary": [226, 0],
        "render": [226, 128],
        "driver": "mock",
        "monotonic": 1,
        "connectors": [connector],
    }
    gpu = {
        "name": a.RENDERER,
        "vendor": 0x10DE,
        "device": 1,
        "extensions": dict.fromkeys(a.EXTENSIONS, 1),
        "primary": card["primary"],
        "render": card["render"],
    }
    rows = []
    for i in range(a.COUNT):
        deadline = 10**10 + (i + 1) * a.STEP
        seq = 6 * i // 5
        rows.append(
            {
                "start": deadline + 50,
                "end": deadline + 150,
                "duration": 100,
                "deadline": deadline,
                "rc": 0,
                "errno": 0,
                "active": 1,
                "sequence": seq,
                "stamp": 10004999001 + seq * 4166649,
            }
        )
    return {
        "expected": {"minor": 0, "crtc": 4},
        "monitors": [monitor],
        "cards": [card],
        "gpus": [gpu],
        "reads": rows,
        "failure": None,
    }


class Analysis(unittest.TestCase):
    def test_precision(self):
        report = a.analyze(fixture())
        d = report["diagnostics"]
        self.assertEqual(d["distinct"], 32)
        self.assertEqual(d["intervalGcd"], 4166649)
        self.assertEqual(d["reads"][5]["advance"], 2)
        self.assertEqual(d["reads"][0]["age"], [1049, 1149])
        self.assertIn("CRTC", report["recommendation"])
        self.assertIn("independence", report["unresolved"])
        self.assertEqual(report["targets"]["bothNs"], 148)
        self.assertFalse(d["compatibleWithEitherMicrosecondGrid"])

    def test_conversions(self):
        for offsets in [(0,), (500,), (0, 500), (500, 0), (0, 1001)]:
            raw = fixture()
            for r in raw["reads"]:
                for offset in offsets:
                    r["stamp"] = (r["stamp"] + offset) // 1000 * 1000
            report = a.analyze(raw)
            self.assertEqual(report["classification"], "observed microsecond grid")
            self.assertTrue(
                report["diagnostics"]["compatibleWithEitherMicrosecondGrid"]
            )
            self.assertIn("Vulkan", report["recommendation"])
            raw["gpus"] = [{"name": a.RENDERER, "vendor": 0x10DE, "extensions": {}}]
            report = a.analyze(raw)
            self.assertEqual(report["association"], "unknown")
            self.assertIn("external", report["recommendation"])

    def test_decisions(self):
        for i, text in enumerate(
            ["conflict", "CRTC", "Vulkan", "blocker", "external", "robust"]
        ):
            self.assertIn(
                text,
                a.decide("conflict" if not i else None, i <= 1, i <= 2, i <= 3, i == 5),
            )

    def test_invalid_records(self):
        for key in ("cards", "monitors", "reads", "gpus"):
            raw = fixture()
            raw[key].insert(0, deepcopy(raw[key][0]))
            with self.assertRaises(ValueError):
                a.analyze(raw)
        raw = fixture()
        raw["reads"][1] = raw["reads"][0]
        with self.assertRaisesRegex(ValueError, "schedule"):
            a.analyze(raw)


@unittest.skipUnless((m.BASE / "mock").is_file(), "run m527.py prepare first")
class Mock(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=m.BASE)
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.count = 0

    def tools(self):
        self.count += 1
        root = self.base / str(self.count)
        root.mkdir()
        for name in ("probe", "mock", "manifest.json"):
            shutil.copy(m.BASE / name, root)
        return root

    def observe(self, case):
        root = self.tools()
        raw = m.capture(root, case)
        return raw, json.loads(m.replay(root, "first"))["analysis"]

    def test_replay(self):
        root = self.tools()
        with patch("subprocess.check_output", side_effect=AssertionError):
            self.assertIsNone(m.capture(root, fixture())["failure"])
        one = m.replay(root, "one")
        self.assertEqual(one, m.replay(root, "two"))
        self.assertEqual(json.loads(one)["analysis"]["association"], "same")
        for call in (lambda: m.capture(root, fixture()), lambda: m.replay(root, "one")):
            with self.assertRaises(FileExistsError):
                call()
        for name in ("../bad", "/tmp", "a/b", ".", ""):
            with self.assertRaises(ValueError):
                m.replay(root, name)
        (root / "replay" / "link").symlink_to(self.base)
        with self.assertRaises(ValueError):
            m.replay(root, "link")

    def test_integrity(self):
        for name in (
            "capture/observations.json",
            "capture/manifest.json",
            "mock",
            "probe",
            "manifest.json",
        ):
            root = self.tools()
            m.capture(root, fixture())
            with (root / name).open("ab") as f:
                f.write(b" ")
            with self.assertRaises(ValueError):
                m.replay(root, "altered")

    def test_hybrid(self):
        case = fixture()
        second = {
            "primary": [226, 1],
            "render": [226, 129],
            "driver": "other",
            "monotonic": 1,
            "connectors": [],
        }
        case["cards"].append(second)
        case["gpus"][0].update(primary=second["primary"], render=second["render"])
        self.assertEqual(self.observe(case)[1]["association"], "different")
        case["gpus"][0]["primary"] = [226, 0]
        self.assertIn("conflicting", self.observe(case)[0]["failure"])

    def test_selected_card_only(self):
        case = fixture()
        case["cards"][0]["primary"] = [226, 3]
        case["gpus"][0]["primary"] = [226, 3]
        case["expected"]["minor"] = 3
        self.assertIsNone(self.observe(case)[0]["failure"])
        case["expected"]["crtc"] = 5
        self.assertIn("unexpected mock controller", self.observe(case)[0]["failure"])

    def test_mapping_stops(self):
        for change in (
            {"state": 2},
            {"active": False},
            {"encoder": 0},
            {"crtc": 0},
        ):
            case = fixture()
            case["cards"][0]["connectors"][0].update(change)
            self.assertEqual(self.observe(case)[0]["reads"], [])
        case = fixture()
        case["cards"][0]["monotonic"] = 0
        self.assertIn("clock", self.observe(case)[0]["failure"])
        case = fixture()
        case["monitors"][0]["refreshRate"] = 240
        self.assertIn("display", self.observe(case)[0]["failure"])
        case = fixture()
        card = deepcopy(case["cards"][0])
        card.update(primary=[226, 1], render=[226, 129])
        case["cards"].append(card)
        self.assertIn("ambiguous", self.observe(case)[0]["failure"])

    def test_controller_guard(self):
        for reason in (
            "missing inherited non-master descriptor",
            "non-master status unconfirmed",
            "Permission denied",
        ):
            case = fixture()
            case["inventory"] = {"error": reason}
            raw, report = self.observe(case)
            self.assertEqual(raw["failure"], reason)
            self.assertEqual(raw["reads"], [])
            self.assertIn("blocker", report["recommendation"])

    def test_wall_timer(self):
        with (
            patch.object(m, "LIMIT", 0.03),
            patch.object(m, "acquire", side_effect=lambda *_: signal.pause()),
        ):
            raw, report = self.observe(fixture())
        self.assertEqual(raw["failure"], "timeout")
        self.assertEqual(report["classification"], "inconclusive")

    def test_ioctl(self):
        for code, text in ((errno.EACCES, "blocker"), (errno.ENOTTY, "Vulkan")):
            case = fixture()
            case["reads"][0].update(rc=-1, errno=code, active=0, stamp=0)
            raw, report = self.observe(case)
            self.assertEqual(len(raw["reads"]), 1)
            self.assertIn(text, report["recommendation"])
            self.assertEqual(report["classification"], "inconclusive")

    def test_repeated(self):
        case = fixture()
        case["reads"][1].update(sequence=0, stamp=case["reads"][0]["stamp"])
        d = self.observe(case)[1]["diagnostics"]
        self.assertEqual(d["repeated"], 1)
        self.assertEqual(d["reads"][1]["anomaly"], "identical repeat")
        case["reads"][1]["stamp"] += 1
        raw, report = self.observe(case)
        self.assertEqual(len(raw["reads"]), 2)
        self.assertIn("conflicting repeat", report["recommendation"])

    def test_stop(self):
        for changes, reason in [
            ({"sequence": 0}, "discontinuity"),
            ({"sequence": 10}, "period"),
            ({"stamp": 1}, "age"),
            ({"stamp": 10**15}, "age"),
            ({"active": 0}, "active"),
            ({"duration": 5000000, "end": 10020000050}, "deadline"),
        ]:
            case = fixture()
            case["reads"][2].update(changes)
            raw, report = self.observe(case)
            self.assertEqual(len(raw["reads"]), 3)
            self.assertIn(reason, raw["failure"])
            self.assertEqual(report["classification"], "inconclusive")

    def test_cancellation(self):
        for sig, reason in [(signal.SIGTERM, "cancelled"), (signal.SIGALRM, "timeout")]:

            def interrupt(*args, sig=sig):
                signal.raise_signal(sig)

            with patch.object(a, "inspect_read", side_effect=interrupt):
                root = self.tools()
                raw = m.capture(root, fixture())
            self.assertEqual(raw["failure"], reason)
            self.assertEqual(len(raw["reads"]), 1)
            self.assertIn(b"inconclusive", m.replay(root, "partial"))
