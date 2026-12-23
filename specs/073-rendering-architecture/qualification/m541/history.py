"""Read-only replay of the frozen M5.40 evidence."""

import base64
import json
import subprocess

import m536
import m537
import m539
from m527 import check, digest, encode, read
from m539.evidence import report

MANIFEST = "57215b949ed27f3374c661f8df02d144723965dced8f20892fbde46aae73d1ee"
# Serial, sidecar, decoded profile and each report from verification.md.
PINS = {
    "reference": [
        "51f20f74b346d273dd0f8f46d609032f84c3692b4c7c3299fd7502b6cec1aa34",
        "5bc447f3b50c16d3430f80763eb1e754daccbaaed239eb2108297539b764eddb",
        "11d0811c1e79bd02861f78ab8d469a5ca26e006c69fd42145b3ee4fe7fed45f2",
        "262cd2ce3fdd69fe11715b418e88b07cd3a78dd74420d7cf2c20bf0a5c456a55",
    ],
    "fallback": [
        "edfb69352744be16baebb7a31babe10e44536864f713ee7b7841b5ad5066480e",
        "c608990a204f90fe92052dfce7e28888a7be3534466fa3c73a6e28efa86790c4",
        "06ad78f4337ab94b1d52f07c2912607acd61a4d3e18b39f0c2ce9a3acc763819",
        "fad960e37f89c9f471239b132fd57b4b3dd748ccb4091bb551ffec4c7d5cadcc",
    ],
    "sync": [
        "2e7997c373b75fe85d3b5fb1ada12389a76893d57148cc5466a2ffa200801595",
        "8d17fc339b43d76a2a3256ca1e9ca76a13a93d868b8175147ca05704242c5efc",
        "37b4915de20b7ce7a3157b2707059501de92215e3116a1c7c5198cc831f5cc5f",
        "c1e5c8e04e37459a940d4a0b33b8cdbe330413197fc5b9fffe79e39dc6bd7a14",
    ],
    "queue": [
        "54088e44d5938d23d0e9750e2a7346ba10c6beccc0ab65a5fd6685eac12cbf96",
        "1d4339acf0c8eb7686448c1fa25c5e1274f32bb8a38b9104fb72422e2f09fed5",
        "87d1665d3d936d6b540882e52564b6d34598a0861008cb166344b954ea5c1d2c",
        "17d6fbf924811ad72905becaddad9abbdab6db51bc4195e17bccc995079aa8ce",
    ],
}


def builds(manifest):
    image = m539.OUT / "guest.cpio"
    check(m536.filehash(image) == manifest["image"], "image")
    for path, sha in manifest["accepted"].items():
        if path == "replay":
            for run in ("one", "two"):
                check(
                    m536.filehash(m536.BASE / "replay" / run / "report.json") == sha,
                    "native replay",
                )
        else:
            check(m536.filehash(m536.BASE / path) == sha, path)
    sources = json.loads(read(m536.BASE / "manifest.json"))["sources"]
    drift = {}
    for root in (m536.OLD, m536.NEW):
        check(digest(encode(m536.tree(root))) == sources[root.name], "source tree")
        frozen = json.loads(read(root / "build.json"))
        live = json.loads(m536.artifacts(root))
        old, new = frozen.pop("libraries"), live.pop("libraries")
        check(frozen == live and old.keys() == new.keys(), "build files")
        drift[root.name] = sorted(k for k in old if old[k] != new[k])
        for name in drift[root.name]:
            # The guest archive preserves dependencies superseded on the host.
            with image.open("rb") as stream:
                data = subprocess.check_output(
                    ["cpio", "--quiet", "-i", "--to-stdout", "usr/lib/" + name],
                    stdin=stream,
                )
            check(
                digest(data) == old[name] == manifest["files"]["/usr/lib/" + name], name
            )
    return drift


def audit():
    raw = read(m539.OUT / "manifest.json")
    check(digest(raw) == MANIFEST, "manifest")
    manifest = json.loads(raw)
    result = {"host_library_drift": builds(manifest), "cases": {}}
    nonces = set()
    for case in m537.CASES:
        root = m539.OUT / case
        wire, side, one, two = (
            read(root / name)
            for name in ("serial", "capture.json", "one.json", "two.json")
        )
        (profile,) = [
            line for line in wire.splitlines() if line.startswith(b"profile ")
        ]
        decoded = base64.b64decode(profile.split()[2], validate=True)
        check(
            [digest(x) for x in (wire, side, decoded, one)] == PINS[case]
            and one == two,
            "capture pins",
        )
        nonce = json.loads(side)["nonce"]
        check(
            nonce not in nonces
            and side
            == encode(
                {
                    "nonce": nonce,
                    "case": case,
                    "manifest": MANIFEST,
                    "serial": digest(wire),
                }
            ),
            "sidecar",
        )
        nonces.add(nonce)
        check(
            report(case, nonce, wire, manifest) == one
            and json.loads(one)["status"] == "passed",
            "historical score",
        )
        callbacks = [
            line.split() for line in wire.splitlines() if line.startswith(b"P ")
        ]
        check(
            len(callbacks) == 12 and all(row[6:8] == [b"0", b"0"] for row in callbacks),
            "sequence",
        )
        result["cases"][case] = {
            "original": "passed",
            "attribution": "unproven",
            "zero_sequence": len(callbacks),
        }
    return result
