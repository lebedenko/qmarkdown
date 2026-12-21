import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import diagnose
import publication_cd as cd
import publication_reproducibility as rep
from deadlines import cadence
from publication import reconstruct
from test_publication_cd import drain


def run_stats(fast=95, two=99, extra=0):
    return {
        "intervals": 100,
        "misses": {"withinFast": 100 - fast, "withinTwo": 100 - two},
        "compliance": [fast / 100, two / 100],
        "passed": fast >= 95 and two >= 99,
        "skippedRefreshes": 100 - fast,
        "counts": {"extraRenders": extra, "defer": 1},
        "samplesNs": [1, 2],
        "traversal": {"uploads": 16},
        "cadence": cadence(
            [{"tick": 1, "delta": 1}, {"tick": 2, "delta": 1 + bool(extra)}]
        ),
    }


class Reproducibility(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_reverse(self):
        self.assertEqual(
            [j[-1] for j in cd.jobs(False, True)],
            ["100-coalesced", "100-every", "125-coalesced", "125-every"],
        )
        jobs = list(cd.jobs(True, True))
        self.assertEqual(
            [j[-1].split("-")[-1] for j in jobs],
            [cd.POLICY[c] for c in "DCCDDC" + "DCCD" * 5],
        )
        self.assertEqual(set(jobs), set(cd.jobs(True)))

    def test_conflicts(self):
        for args in (
            "--publication-dc --publication-cd x",
            "--publication-dc --replay x",
            "--publication-dc --publication-reproducibility-analysis x",
            "--publication-dc publication-02",
            "--publication-cd publication-02",
            "--publication-dc --authorized-idle-wayland x",
            "--publication-reproducibility-analysis publication-02 publication-01",
        ):
            with (
                self.subTest(args=args),
                patch("sys.argv", ["diagnose", *args.split()]),
                contextlib.redirect_stderr(io.StringIO()),
                self.assertRaises(SystemExit),
            ):
                diagnose.main()

    def fixture(self, reverse):
        root = self.root / ("publication-02" if reverse else "publication-01")
        root.mkdir()
        attempts = {}
        for i, job in enumerate(cd.jobs(True, reverse), 1):
            key = diagnose.name(*job)
            path = root / key
            path.mkdir()
            (path / "stdout").write_text("\n\n" + json.dumps({"originNs": i}))
            attempts[key] = {"sha256": f"{reverse}/{i}"}
        report = {
            "native": True,
            "status": "complete",
            "schedule": cd.DC_SCHEDULE if reverse else cd.SCHEDULE,
            "binaries": cd.BINARIES,
            "attempts": attempts,
        }
        (root / "report.json").write_text(json.dumps(report))
        return root, report

    def test_order_and_compatibility(self):
        root, report = self.fixture(True)
        for change in (
            {"native": False},
            {"status": "interrupted"},
            {"binaries": {}},
            {"schedule": cd.SCHEDULE},
            {"attempts": {}},
        ):
            with self.assertRaises(ValueError):
                rep.session(root, {**report, **change}, True)
        keys = list(report["attempts"])
        for value in (1, 0, True):
            (root / keys[1] / "stdout").write_text(
                "\n\n" + json.dumps({"originNs": value})
            )
            with self.assertRaisesRegex(ValueError, "launch order"):
                rep.session(root, report, True)

    def test_replay_guards(self):
        root, _ = self.fixture(True)
        row = {"status": "PASS", "reader": {"traversal": {}}, "device": diagnose.GPU}
        with patch.object(diagnose, "analyze", return_value=row):
            report = diagnose.collect(
                root, True, pair=diagnose.TARGET, publication_dc=True
            )
            self.assertEqual(report["status"], "complete")
            (root / "report.json").write_text(json.dumps(report))
            diagnose.replay(root)
            first = root / next(iter(report["attempts"])) / "stdout"
            original = first.read_text()
            first.write_text(original.replace("1", "2"))
            with self.assertRaisesRegex(ValueError, "incomplete"):
                diagnose.replay(root)
            first.rename(root / "missing")
            with self.assertRaisesRegex(ValueError, "incomplete"):
                diagnose.replay(root)
            first.write_text(original)
            (root / "report.json").write_text(
                json.dumps(dict(report, status="interrupted"))
            )
            with self.assertRaisesRegex(ValueError, "report changed"):
                diagnose.replay(root)
            (root / "duplicate").mkdir()
            with self.assertRaisesRegex(ValueError, "mixed"):
                diagnose.replay(root)

    def test_cross_session(self):
        reports = dict(self.fixture(r) for r in (False, True))
        with (
            patch.object(diagnose, "replay", side_effect=reports.get),
            patch.object(rep, "process", return_value=run_stats()),
        ):
            result = rep.compare_sessions(self.root)
            self.assertEqual(result, rep.compare_sessions(self.root))
            self.assertFalse(result["positiveMediansBothSessions"])
            self.assertEqual(result["combined"]["byOrder"]["DC"]["pairs"], 10)
            for root, r in reports.items():
                self.assertEqual(
                    result["sessions"][root.name]["pairs"][root.name + "/0"]["order"],
                    "CD" if root.name.endswith("01") else "DC",
                )
                next(iter(r["attempts"].values()))["sha256"] = "duplicate"
            with self.assertRaisesRegex(ValueError, "duplicate"):
                rep.compare_sessions(self.root)

    def test_outlier_and_ties(self):
        rows = {
            "a": rep.paired(run_stats(60, 80, 30), run_stats(), "CD"),
            "b": rep.paired(run_stats(), run_stats(94, 98), "DC"),
            "c": rep.paired(run_stats(), run_stats(), "CD"),
        }
        s = rep.sensitivity(rows)
        self.assertEqual(s["all"]["medianDifference"], [0, 0])
        self.assertEqual(s["orderReversals"], list(rep.LIMITS))
        self.assertEqual(s["largestCadenceDifference"], "a")
        self.assertEqual(s["uninterrupted"], s["leaveOneOut"]["a"])
        self.assertFalse(s["aggregateSurvivesEveryOmission"])
        self.assertAlmostEqual(s["uninterrupted"]["medianDifference"][0], -0.005)
        self.assertEqual(s["all"]["C"]["cadence"]["mixed"], 1)

    def test_no_intervention(self):
        d = run_stats()
        d.update(
            samplesNs=[],
            counts={"extraRenders": 99},
            cadence=cadence([{"tick": 1, "delta": 2}]),
        )
        stats = rep.summary([rep.paired(run_stats(), d, "DC")])
        self.assertEqual(stats["missingIntervention"], 1)
        self.assertIsNone(stats["D"]["delayNs"])
        self.assertEqual(stats["D"]["cadence"]["persistently alternating"], 1)

    def test_freshness(self):
        raw = drain()
        raw["publication"]["sync"][-1][1] -= 1
        with self.assertRaisesRegex(ValueError, "composed generation"):
            reconstruct(raw, "coalesced", checkpoint=True, native=True)
