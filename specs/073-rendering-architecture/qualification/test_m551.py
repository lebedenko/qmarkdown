import io
import struct
import unittest
from unittest.mock import patch

from m527 import digest
from m549.capacity import budget
from m550.analysis import tree
from m550.synthetic import binary, generate
from m551.fixtures import extended
from m551.isolation import extent
from m551.monitor import reconcile, records
from m551.phases import MS, bounds, receive, synthetic
from m551.reader import REJECT, WIDTHS, guests, native


def evaluate(view, rows, worker):
    data = binary(100, rows, worker)
    return native(view, data, digest(data), 100, 101)


class Qualification(unittest.TestCase):
    def test_socket(self):
        self.assertEqual(extent("/r"), 95)
        self.assertEqual(extent("/" + "a" * 14), 108)
        with self.assertRaises(ValueError):
            extent("/" + "a" * 15)

    def test_guests(self):
        for case, result in guests().items():
            self.assertEqual(result["initial"], 1)
            self.assertEqual(result["events"]["ERLY"], 13 if case == "queue" else 0)

    def test_tag_inventory(self):
        self.assertEqual(len(set().union(*budget())), 84)
        view, rows, worker = extended()
        self.assertEqual(evaluate(view, rows, worker)["frames"], 3)
        for tag in REJECT:
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                evaluate(view, [(tag, *([1] * WIDTHS.get(tag, 1))), *rows], worker)

    def test_corruption(self):
        view, rows, worker = extended()
        for tag in (
            "CONN",
            "PREV",
            "BIND",
            "RSLT",
            "EVNT",
            "RECV",
            "PATH",
            "SEND",
            "DTCH",
            "WHEN",
            "LOOK",
            "LINE",
        ):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                evaluate(
                    view,
                    [(r[0], 0, *r[2:]) if r[0] == tag else r for r in rows],
                    worker,
                )
        with self.assertRaises(ValueError):
            evaluate(view, rows, worker[2:])

    def test_missing_side_records(self):
        view, rows, worker = extended()
        for tag in (
            "BIND",
            "RSLV",
            "CAPT",
            "HRES",
            "DISA",
            "PATH",
            "FLSH",
            "RECV",
            "BACK",
        ):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                evaluate(view, [row for row in rows if row[0] != tag], worker)

    def test_stale_mapping(self):
        path = b"/stale"
        mapping = (
            struct.pack("=II3Q2I2Q2I", 2, 2, 4096, 4096, 0, 0, 1, 4, 0, 5, 2)
            + path
            + b"\0"
        )
        events = [(3, 1 << 13, struct.pack("II", 2, 2)), (10, 0, mapping)]
        with self.assertRaisesRegex(ValueError, "unexpected executable"):
            reconcile(events, 2, [], {"/stale": ["/stale", 1, 3, "old"]})

    def test_ring(self):
        for kind in (2, 13, 99):
            buf = bytearray(8192)
            struct.pack_into("4Q", buf, 1024, 16, 0, 4096, 4096)
            struct.pack_into("IHH", buf, 4096, kind, 0, 16)
            with self.assertRaises(ValueError):
                list(records(buf))

    def test_escape(self):
        with self.assertRaisesRegex(ValueError, "escaped"):
            reconcile([(7, 0, struct.pack("4I", 3, 9, 3, 9))], 2, [], {})
        with self.assertRaisesRegex(ValueError, "incomplete"):
            reconcile([], 2, [], {})

    def test_receipt(self):
        with patch("time.clock_gettime_ns", return_value=42):
            self.assertEqual(
                receive(io.BytesIO(b'{"reverse":{"elapsedNs":10}}\n')), (10, 42)
            )
        with self.assertRaises(ValueError):
            receive(io.BytesIO(b"{}"))

    def evidence(self):
        view = generate(102, 3)[0]
        cpu = [
            {
                "role": k,
                "pid": p,
                "parent": parent,
                "motion": [103000000000, 105000000000, 110000000000],
                "samples": [[0, 0], [0, 1], [2, 2], [102, 2], [103, 3]],
            }
            for k, (p, parent) in tree(100).items()
        ]
        return view, synthetic(view, {"cpu": cpu})

    def test_uncertainty(self):
        v, e = self.evidence()
        e["samples"][3][2] -= 4
        self.assertEqual(bounds(v, 100, e)["measured"]["lower"], [400, 0])
        e["samples"][3][2] -= 1
        with self.assertRaisesRegex(ValueError, "uncertainty"):
            bounds(v, 100, e)

    def test_limits(self):
        v, e = self.evidence()
        e["received"] += MS - 1000
        for frame in v["frames"]:
            frame["presentedNs"] += 1000
        for r in e["samples"][2:7:2]:
            r[0] += 2 * MS - 3000
            r[1] = r[0]
        e["samples"][-1] = [111000000000, 111000000000, 412, 12]
        self.assertEqual(bounds(v, 100, e)["intervals"], [2 * MS] * 3)
        for key in (
            "received",
            "elapsed",
            "exitUsage",
            "exclusive",
            "samples",
            "motionOffsetNs",
            "renders",
        ):
            v2, e2 = self.evidence()
            if key == "received" or key == "elapsed":
                e2[key] += MS
            elif key == "exclusive":
                e2[key][0][1] += 1
            elif key == "exitUsage":
                e2[key][0] += 1
            elif key == "samples":
                e2[key][1][0] -= 2 * MS
            elif key == "renders":
                v2["startup"][key][-1]["submissionNs"] += 1
            else:
                v2[key] += 1
            with self.subTest(key=key), self.assertRaises(ValueError):
                bounds(v2, 100, e2)
