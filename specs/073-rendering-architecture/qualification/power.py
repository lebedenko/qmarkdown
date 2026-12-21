"""M5.17 isolated observer experiment and historical preflight."""

import argparse
import json
from statistics import median

import drift
import overhead
import power_analysis as analysis
import sampler
import stability
from acceptance import check

BASE = drift.BASE.with_name("m517")
SESSIONS = ("ABBABAABBAABABBA", "BAABABBAABBABAAB")


def inspect(row, path):
    stability.inspect(row, path)
    check(row["late"] is not None, "empty quarter")
    raw = json.loads(path.read_text().splitlines()[2])
    start, events = analysis.timeline(raw)
    onset = analysis.onsets(events, start)
    bins = [
        analysis.window(events, a, a + analysis.BIN)
        for a in range(start, start + analysis.SECOND, analysis.BIN)
    ]
    row.update(
        start=start,
        events=events,
        onset=onset,
        differences=analysis.differences(onset),
        bins=bins,
        postP5=row["post"]["pstate"] == 5,
    )
    if row.get("condition") == "B":
        row["observer"] = analysis.correlate(
            json.loads(path.with_suffix(".samples.json").read_text()), row
        )


def historical():
    pins, old = stability.historical()
    base = stability.BASE
    check(
        overhead.digest(base / "isolated/manifest.json")
        == "62aaca2b494c3123493d981ecbe3853fe14dc33d80fdb1b9e6ca0fe059db47bd"
        and overhead.digest(base / "analysis.json")
        == "1e547cc63362e5d2c95ea6ca1b3975b43f00fa0590216c128629b93aeeea8c62",
        "M5.16 pins",
    )
    current, idles = drift.run(
        False,
        base=base,
        sessions=stability.SESSIONS,
        pins=pins,
        inspect=stability.inspect,
    )
    saved = json.loads((base / "analysis.json").read_text())
    check(
        current == saved["rows"] and [b - a for a, b in idles] == saved["idleNs"],
        "M5.16 replay",
    )
    history = {}
    for folder, rows, size, expected, ms in (
        (drift.BASE, old, 16, stability.EXPECTED, 743),
        (base, current, 8, [23, 24, 31, 32], 665),
    ):
        for i, row in enumerate(rows):
            inspect(
                row,
                folder
                / "isolated"
                / str(i // size + 1)
                / f"{i % size + 1:02}-{row['mode']}.jsonl",
            )
        check(
            [i for i, r in enumerate(rows, 1) if r["late"]] == expected
            and [
                (i, round((r["onset"]["gpuSubmission"] - r["start"]) / analysis.MS))
                for i, r in enumerate(rows, 1)
                if r["onset"]["gpuSubmission"]
            ]
            == [(31, ms)],
            "historical detectors",
        )
        groups = {}
        for late in (True, False):
            group = [r for r in rows if r["late"] == late]
            groups[str(late)] = {
                "count": len(group),
                "swap": sum(r["onset"]["swap"] is not None for r in group),
                "spacing": sum(r["onset"]["spacing"] is not None for r in group),
                "bins": [
                    {
                        k: median(values)
                        if (values := [w["ns"][k][0] for w in windows if w["ns"][k]])
                        else None
                        for k in windows[0]["ns"]
                    }
                    for windows in zip(*(r["bins"] for r in group))
                ],
            }
        history[folder.name] = {"rows": rows, "groups": groups}
    return pins, history


def write(name, value):
    (BASE / name).write_text(json.dumps(value, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["preflight", "capture", "replay"])
    action = parser.parse_args().command
    pins, history = historical()
    BASE.mkdir(exist_ok=True)
    if action == "preflight":
        write("history.json", history)
    else:
        if action == "replay":
            check(
                overhead.digest(BASE / "isolated/manifest.json")
                == "858f039b0c78560c1a3ce44cae4b0c0487273743601a02e9398639411449d116",
                "M5.17 manifest",
            )
        rows, idles = drift.run(
            action == "capture",
            base=BASE,
            sessions=SESSIONS,
            pins=pins,
            inspect=inspect,
            observer=sampler,
        )
        if action == "replay":
            write(
                "analysis.json",
                {
                    "rows": rows,
                    "idles": idles,
                    "comparison": analysis.compare(rows),
                    "history": history,
                },
            )
