"""Finite offline envelope. Every enabled tag has an independent ceiling."""

import re
from collections import Counter
from struct import Struct

from m527 import check, digest
from m548.analysis import projection

SLOT = Struct("<I4s7Q")
HEADER = Struct("<16I")
LIMITS = (524288, 65536)
WORKER = {"WIOC", "WORK"}
FRAMES = projection()["transactions"]


def budget(frames=FRAMES):
    # Allow empty commits, startup probes and a second output submission per
    # transaction, plus a separate rejection and retry for each submission.
    commits = 2 * frames + 640
    resources = 2 * commits
    submissions = 2 * frames + 256
    attempts = 2 * submissions
    groups = [
        (256, "PEER DOWN GONE MGRB MGRE SURF BORN DEAD DEST CONN DTCH"),
        (0, "FULL"),
        (commits, "ATCH BUFF ROLE CMIT ENQU SCHD APLY USED DROP MRGE"),
        (2 * commits, "MAPD"),
        (resources, "MAKE REAP FREE FBRQ LINK LIVE SYNC KIND SEND DISC MEMB"),
        (
            submissions,
            "CAPT CTRL QUEU CTAG MOVE SAMP FALL ROUT DONE RETR WHEN CALL BACK SAVE CNCL ERLY LOOK EVNT RAWE RETI FLSH",
        ),
        (2 * submissions, "FLIP PATH RECV"),
        (
            attempts,
            "PRIM TRYH RCPT ASYN HRES BEGN RSLV RSRV RJCT SUBM RSLT PREV ARMD DISA STAL CMFB LINE PLAN SIOC LIOC BTAG WORK WIOC",
        ),
        (2 * attempts, "BIND DRAW"),
        (3 * attempts, "BLIT"),
    ]
    tags = {tag: n for n, names in groups for tag in names.split()}
    lanes = [
        {t: n for t, n in tags.items() if (t in WORKER) == w} for w in (False, True)
    ]
    check(
        0 < frames
        and resources <= 8192
        and all(sum(l.values()) <= size for l, size in zip(lanes, LIMITS)),
        "capacity",
    )
    return lanes


def probes(root):
    files = [
        root / "hl/listeners.hpp",
        *(root / "hl/src").rglob("*.cpp"),
        *(root / "hl/src").rglob("*.hpp"),
        *(root / "aq/src").rglob("*.cpp"),
        *(root / "aq/src").rglob("*.hpp"),
    ]
    found = {"T": set(), "W": set()}
    for p in files:
        for lane, tag in re.findall(r'([TW])542\("([A-Z]{4})"', p.read_text()):
            found[lane].add(tag)
    check([found["T"], found["W"]] == [set(l) for l in budget()], "unbudgeted probes")


def pack(row):
    tag, *fields = row
    return SLOT.pack(
        int(tag in WORKER), tag.encode(), *fields, *([0] * (7 - len(fields)))
    )


def envelope(rows):
    counts = Counter(row[0] for row in rows)
    limits = {**budget()[0], **budget()[1]}
    check(all(n <= limits.get(tag, 0) for tag, n in counts.items()), "event envelope")
    return [sum(counts[k] for k in lane) for lane in budget()]


def decode(data, sha):
    check(len(data) >= 72 and digest(data) == sha, "binary digest")
    magic, version, pid, width, *meta = HEADER.unpack_from(data)
    check((magic, version, width) == (549, 1, 64) and pid > 0, "format")
    check(meta[0] == pid and meta[6] != pid, "owner")
    offset = 64
    lanes = []
    for w, limit in enumerate(LIMITS):
        tid, attempts, count, failed, size, terminal = meta[6 * w : 6 * w + 6]
        check(
            size == limit
            and attempts == count == terminal <= limit
            and not failed
            and (tid or not count),
            "lane seal",
        )
        rows = []
        for index in range(1, count + 1):
            check(offset + 64 <= len(data) - 8, "truncated")
            i, op, *args = SLOT.unpack_from(data, offset)
            tag = op.decode("ascii")
            check(i == index and (tag in WORKER) == bool(w), "publication")
            rows.append((tag, *args))
            offset += 64
        lanes.append(rows)
    check(offset + 8 == len(data), "extent")
    checksum = 14695981039346656037
    for byte in memoryview(data)[:offset]:
        checksum = ((checksum ^ byte) * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    check(checksum == int.from_bytes(data[offset:], "little"), "trailer")
    return lanes
