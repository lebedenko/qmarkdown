"""Offline GCC, guest selection and replay fixtures. No guest launch."""

import base64
import json
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import m536
import m537
import m539
from m527 import digest, encode
from m537.image import profile_headers
from m539 import evidence, runtime
from test_m537 import COUNTS, FILES, NONCE, envelope, fixture


class Isolation(unittest.TestCase):
    def test_forks(self):
        m539.OUT.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=m539.OUT) as tmp:
            root = Path(tmp)
            subprocess.run(
                [
                    "gcc",
                    "--coverage",
                    "-Wall",
                    "-Werror",
                    m539.HERE / "fork.c",
                    "-o",
                    "fork",
                ],
                env=m537.ENV,
                cwd=root,
                check=True,
            )
            for prefix in ("shared", "isolated/%p"):
                env = dict(
                    m537.ENV, GCOV_PREFIX=str(root / prefix), GCOV_PREFIX_STRIP="0"
                )
                ids = subprocess.check_output(
                    ["./fork"], cwd=root, env=env, text=True
                ).splitlines()
                self.assertEqual(len(set(ids)), 4)
                profiles = list((root / prefix.split("/")[0]).rglob("*.gcda"))
                runs = {
                    p.relative_to(root).parts[1]: struct.unpack_from(
                        "<I", p.read_bytes(), 24
                    )[0]
                    for p in profiles
                }
                if prefix == "shared":
                    self.assertEqual(len(profiles), 1)
                    self.assertEqual(list(runs.values()), [4])
                else:
                    self.assertEqual(len(profiles), 4)
                    self.assertEqual(runs, dict.fromkeys(ids, 1))

    def test_guest_selection(self):
        # Exercise only the post-shutdown shell fragment on temporary files.
        tail = (m539.HERE / "init").read_text().split("shopt -s globstar", 1)[1]
        script = 'finish() { echo "end $1"; exit; }; shopt -s globstar' + tail
        with tempfile.TemporaryDirectory() as tmp:

            def select():
                return subprocess.check_output(
                    ["bash", "-c", script],
                    env=dict(m537.ENV, root=tmp, pid="22"),
                    text=True,
                )

            def add(path):
                dest = Path(tmp) / path / (m537.UNIT + ".gcda")
                dest.parent.mkdir(parents=True)
                dest.write_bytes(path.encode())
                return dest

            self.assertEqual(select(), "end coverage\n")
            chosen = add("22")
            self.assertEqual(select(), f"writers 0\nprofile {chosen} MjI=\nend ok\n")
            for pid in range(100, 140):
                add(str(pid))
            lines = select().splitlines()
            self.assertEqual(
                lines[0].split(), ["writers", "32", *map(str, range(100, 132))]
            )
            self.assertEqual(lines[1], f"profile {chosen} MjI=")
            add("22/extra")
            self.assertEqual(select(), "end coverage\n")

    def test_isolation_arguments(self):
        for case in m537.CASES:
            expected = m537.command(case, NONCE)
            expected[expected.index("-initrd") + 1] = str(m539.OUT / "guest.cpio")
            self.assertEqual(m539.command(case, NONCE), expected)


def sample(case="queue", raw=b"abc"):
    hl, aq = m537.CASES[case]
    exe = f"/{hl}/Hyprland"
    files = {
        p.replace("/modified/", f"/{hl if p.endswith('Hyprland') else aq}/"): sha
        for p, sha in FILES.items()
    }
    events = fixture().split(b"\nlog ")[1].split(b"\nprofile ")[0].decode()
    path = f"/profiles/{NONCE}/22{m536.BASE}/{hl}/{m537.UNIT}.gcda"
    lines = [
        f"M539 {NONCE} {case}",
        "fresh",
        f"compositor 22 {exe}",
        *[f"{sha}  {name}" for name, sha in files.items()],
        "log " + events,
        "writers 2 23 24",
        f"profile {path} {base64.b64encode(raw).decode()}",
        "end ok",
        "",
    ]
    return "\n".join(lines).encode(), {"files": files}


class Evidence(unittest.TestCase):
    def test_matrix(self):
        for case, counts in [
            ("reference", {"127": 1, "141": 1, "113": 0}),
            ("fallback", {"70": 0, "163": 0, "191": 1, "212": 2}),
            (
                "sync",
                {**COUNTS, "196": 1, "212": 2, "163": 0, "175": 0, "tracked_queue": 0},
            ),
            ("queue", COUNTS),
        ]:
            body, manifest = sample(case)
            wire = envelope(body)
            with (
                tempfile.TemporaryDirectory() as tmp,
                patch.object(runtime, "OUT", Path(tmp)),
                patch.object(evidence, "coverage", return_value=counts),
            ):
                dest = Path(tmp) / case
                dest.mkdir()
                (dest / "serial").write_bytes(wire)
                (dest / "capture.json").write_bytes(
                    encode(
                        {
                            "case": case,
                            "nonce": NONCE,
                            "serial": digest(wire),
                            "manifest": digest(encode(manifest)),
                        }
                    )
                )
                for run in ("one", "two"):
                    runtime.replay(case, run, manifest)
                result = json.loads((dest / "two.json").read_bytes())
                self.assertEqual(result["status"], "passed")
                self.assertEqual(result["pid"], 22)
                self.assertEqual(result["other_writers"], [23, 24])

    def test_invalid(self):
        body, manifest = sample()
        profile = body.splitlines(keepends=True)[-2]
        for old, new in [
            (b"fresh", b"stale"),
            (b"M539", b"M537"),
            (b"profiles/a", b"profiles/b"),
            (b"compositor 22", b"compositor 23"),
            (b"compositor 22", b"compositor 022"),
            (b"/22/", b"/24/"),
            (b"/22/", b"/22/../22/"),
            (b"22 /modified", b"22 /baseline"),
            (b"a" * 64, b"f" * 64),
            (profile, b""),
            (profile, profile * 2),
            (b"YWJj", b"!"),
            (b"23 24", b"22 24"),
            (b"23 24", b"23 23"),
            (b"writers 2", b"writers 3"),
        ]:
            with (
                self.subTest(old=old, new=new),
                patch.object(evidence, "coverage", return_value=COUNTS),
            ):
                wire = envelope(body.replace(old, new))
                self.assertEqual(
                    json.loads(evidence.report("queue", NONCE, wire, manifest))[
                        "status"
                    ],
                    "insufficiently evidenced",
                )

    @unittest.skipUnless(m536.NEW.exists(), "local M5.36 notes required")
    def test_metadata(self):
        headers = profile_headers()
        note = m536.NEW / (m537.UNIT + ".gcno")
        raw = bytes.fromhex(headers["modified"]) + struct.pack(
            "<IIIII", 0xA1000000, 8, 1, 0, 0
        )

        expected = m537.filehash(note)

        def reason(data, sha=expected):
            body, manifest = sample(raw=data)
            manifest.update(inputs={str(note): sha}, profiles=headers)
            return json.loads(
                evidence.report("queue", NONCE, envelope(body), manifest)
            )["reason"]

        # A real gcov read accepts this synthetic one-run summary with zero hits.
        self.assertEqual(reason(raw), "no submission evidence")
        self.assertEqual(reason(raw, "bad"), "coverage notes")
        for offset in (4, 8, 12, 24):
            bad = bytearray(raw)
            bad[offset] ^= 7
            self.assertEqual(
                reason(bad),
                "merged or missing profile"
                if offset == 24
                else "coverage version, stamp or checksum",
            )

    @unittest.skipUnless(m536.OLD.exists(), "local M5.36 notes required")
    def test_single_run_reference(self):
        # Synthetic submitSynchronously success. Function ID, checksums and
        # non-tree arc indices from gcov-dump -l on the pinned baseline notes.
        headers = profile_headers()
        hits = {0, 1, 3, 4, 6, 8, 9, 12, 17, 23, 31}
        raw = bytes.fromhex(headers["baseline"])
        raw += struct.pack("<4I", 0xA1000000, 8, 1, 1)
        raw += struct.pack("<5I", 0x01000000, 12, 373807042, 0x600DD66F, 0x92A7DF3A)
        raw += struct.pack(
            "<2I34QI", 0x01A10000, 34 * 8, *(i in hits for i in range(34)), 0
        )
        note = m536.OLD / (m537.UNIT + ".gcno")
        body, manifest = sample("reference", raw)
        manifest.update(inputs={str(note): m537.filehash(note)}, profiles=headers)
        result = json.loads(
            evidence.report("reference", NONCE, envelope(body), manifest)
        )
        self.assertEqual(result["status"], "passed", result)
