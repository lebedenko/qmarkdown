"""Per-attempt frame timings. All distributions are in nanoseconds."""

import json
from collections import Counter
from itertools import pairwise

from acceptance import BASE, check, distribution, validate_native


def timing(frames, mode=None, native=True):
    check(len(frames) >= 2, "insufficient frames")
    for i, f in enumerate(frames):
        check(type(f["serial"]) is int and f["serial"] == i, "serial")
        for key in ("submissionNs", "swapNs"):
            check(type(f[key]) is int and f[key] > 0, key)
        if native:
            check(
                f["presentation"] in ("presented", "missing", "discarded"), "feedback"
            )
        else:
            check(f["presentation"] == "missing", "isolated presentation")
    shown = [f for f in frames if f["presentation"] == "presented"]
    check(
        all(type(f["sequence"]) is int and f["sequence"] >= 0 for f in shown),
        "sequence",
    )
    check(
        all(b["sequence"] >= a["sequence"] for a, b in pairwise(shown)),
        "sequence order",
    )
    result = {
        "frames": len(frames),
        "renderEndToSwap": distribution(
            [f["swapNs"] - f["submissionNs"] for f in frames], allow_zero=True
        ),
        "swapToNextRenderEnd": distribution(
            [b["submissionNs"] - a["swapNs"] for a, b in pairwise(frames)]
        ),
        "sequenceDeltas": dict(
            Counter(str(b["sequence"] - a["sequence"]) for a, b in pairwise(shown))
        ),
    }

    if mode:
        keys = (
            "advanceNs",
            "requestNs",
            "syncStartNs",
            "syncEndNs",
            "renderStartNs",
            "submissionNs",
            "swapNs",
        )
        start, end = (2000000000, 7000000000) if native else (250000000, 1250000000)
        for f in frames:
            check(
                all(type(f[k]) is int and f[k] > 0 for k in (*keys, "tick")),
                "timestamp",
            )
            check(start <= f["submissionNs"] < end, "measurement window")
        for a, b in pairwise(frames):
            check(
                a["tick"] < b["tick"]
                and a["advanceNs"] < b["advanceNs"]
                and a["swapNs"] <= b["syncStartNs"],
                "frame association",
            )
            if mode in "AB":
                check(
                    a["swapNs"] <= b["advanceNs"] and a["tick"] + 1 == b["tick"],
                    "swap trigger",
                )
        for a, b in pairwise(keys):
            result[a[:-2] + "To" + b[0].upper() + b[1:-2]] = distribution(
                [f[b] - f[a] for f in frames], allow_zero=True
            )
        result["coalescedTicks"] = (
            frames[-1]["tick"] - frames[0]["tick"] + 1 - len(frames)
        )
        result["swapToNextSync"] = distribution(
            [b["syncStartNs"] - a["swapNs"] for a, b in pairwise(frames)],
            allow_zero=True,
        )
    return result


def retained():
    root = BASE / "native"
    rows = {}
    for name in json.loads((root / "session.json").read_text())["completed"]:
        v, api, size, index = name.split("-", 3)
        if not index.isdecimal():
            continue
        path = root / name
        status = json.loads((path / "exit.json").read_text())["status"]
        validate_native(path, status, v, api, int(size))
        check(name not in rows, "duplicate attempt")
        rows[name] = timing(
            json.loads((path / "stdout").read_text().splitlines()[2])["frames"]
        )
    check(len(rows) == 100, "M5.1 measurement count")
    return rows


if __name__ == "__main__":
    print(json.dumps(retained(), indent=2, sort_keys=True))
