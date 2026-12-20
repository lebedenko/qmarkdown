"""Validate all expected attempts independently, retaining partial results."""

import itertools
import json
import math

from runner import HASHES, ROOT, module


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def distribution(values, allow_zero=False):
    data = sorted(values)
    check(
        data
        and all(math.isfinite(x) and (x >= 0 if allow_zero else x > 0) for x in data),
        "invalid interval",
    )
    return {str(p): data[math.ceil(len(data) * p / 100) - 1] for p in (50, 95, 99, 100)}


def intervals(rows, key):
    return [b[key] - a[key] for a, b in itertools.pairwise(rows)]


def motion(frames):
    for i, f in enumerate(frames):
        check(
            f["serial"] == i
            and 2e9 <= f["submissionNs"] < 7e9
            and f["swapNs"] >= f["submissionNs"],
            "association",
        )
        check(f["presentation"] in ("presented", "missing", "discarded"), "feedback")
        if f["presentation"] == "presented":
            for field in ("refreshNs", "sequence", "presentedNs"):
                check(type(f[field]) is int and f[field] >= 0, field)
    distribution(intervals(frames, "submissionNs"))
    shown = [f for f in frames if f["presentation"] == "presented"]
    gaps = intervals(shown, "presentedNs")
    periods = [f["refreshNs"] or 1e9 / 240 for f in shown[1:]]
    return {
        "presented": len(shown),
        "missing": sum(f["presentation"] == "missing" for f in frames),
        "discarded": sum(f["presentation"] == "discarded" for f in frames),
        "fallback": sum(not f["refreshNs"] for f in shown[1:]),
        "presentation": distribution(gaps) if gaps else None,
        "swaps": distribution(intervals(frames, "swapNs")),
        "compliance": [
            sum(g <= k * p for g, p in zip(gaps, periods)) / len(gaps) for k in (1.1, 2)
        ]
        if gaps
        else None,
        "stalls": sum(g > 1e8 for g in gaps),
    }


def identity(row, v, api, size, mode, screen):
    expected = {
        "qt": v,
        "api": api,
        "size": size,
        "mode": mode,
        "screen": screen,
        "hash": HASHES[size],
        "platform": "wayland",
        "dpr": 1.25,
        "width": 480,
        "height": 640,
        "body": "DejaVu Sans",
        "mono": "DejaVu Sans Mono",
        "bodyPx": 16,
        "monoPx": 16,
    }
    for key, value in expected.items():
        check(row[key] == value, key)
    lib = module(v, mode)
    for prefix in [
        lib / "src/QMarkdown/libQMarkdown.so",
        ROOT / f"build/qt-{v}/lib/libQt6Core.so",
    ]:
        check(any(p.startswith(str(prefix)) for p in row["paths"]), str(prefix))


def read(directory, v, api, size, mode, screen):
    result = {}
    try:
        status_file = directory / "exit.json"
        status = (
            json.loads(status_file.read_text())
            if status_file.exists()
            else {"status": "unrecorded", "code": None}
        )
        result.update(status=status["status"], code=status["code"])
        lines = (directory / "stdout").read_text().splitlines()
        identity(json.loads(lines[0]), v, api, size, mode, screen)
        for line in lines[1:]:
            row = json.loads(line)
            check(isinstance(row, dict), "invalid row")
            if "frames" in row:
                check(
                    "motion" not in result and type(row["clock"]) is int,
                    "motion record",
                )
                result["motion"] = motion(row["frames"])
                check(
                    result["motion"]["presentation"] is not None,
                    "missing presentations",
                )
            elif "phase" in row:
                check(
                    row["phase"] in ("initial", "forward", "reverse", "redraw")
                    and row["phase"] not in result,
                    "phase",
                )
                result[row["phase"]] = row
            else:
                check(not row.keys() & result.keys(), "duplicate metric")
                check(
                    row.keys()
                    <= {
                        "forward",
                        "reverse",
                        "parseNs",
                        "replaceNs",
                        "resets",
                        "layoutNs",
                        "items",
                        "height",
                        "renderNs",
                        "swapNs",
                        "rssKiB",
                    },
                    "unexpected metric",
                )
                result.update(row)
        required = {
            "model": ["parseNs", "replaceNs", "resets"],
            "layout": ["layoutNs", "items", "height"],
        }.get(mode, ["renderNs", "swapNs"])
        for key in required + ["rssKiB"]:
            check(math.isfinite(result[key]) and result[key] > 0, key)
        if "renderNs" in result:
            check(result["renderNs"] <= result["swapNs"], "swap before render")
        if mode == "scroll":
            for key in ("forward", "reverse"):
                check(len(result[key]) == 60, key)
                result[key] = distribution(result[key])
        if mode == "motion":
            check("motion" in result, "motion")
        if mode in ("control", "probe"):
            for key in ["initial", "forward", "reverse"] + (
                ["redraw"] if mode == "control" else []
            ):
                phase = result[key]
                check(phase["items"] > 0, "empty view")
                for field in ("paintCalls", "paintNs", "uploads", "bytes", "items"):
                    check(isinstance(phase[field], int) and phase[field] >= 0, field)
    except (
        OSError,
        KeyError,
        ValueError,
        TypeError,
        IndexError,
        OverflowError,
    ) as error:
        result["incomplete"] = str(error)
    return result


def association(path, extra_feedback=0):
    import re

    pending = None
    count = 0
    for line in (path / "stderr").read_text(errors="replace").splitlines():
        request = re.search(
            r"wp_presentation[#@]\d+\.feedback\((wl_surface[#@]\d+),", line
        )
        if request and "{Default Queue}" in line:
            check(not pending, "overlapping feedback")
            pending = request[1]
            attached = False
        elif pending and pending + ".attach(wl_buffer" in line:
            check(not attached, "duplicate attachment")
            attached = True
        elif pending and pending + ".commit(" in line:
            check(attached, "unrelated commit")
            pending = None
            count += 1
    frames = json.loads((path / "stdout").read_text().splitlines()[2])["frames"]
    check(
        not pending and count == extra_feedback + len(frames),
        "feedback count",
    )
    return count


def flatten(row, prefix=""):
    for key, value in row.items():
        if isinstance(value, dict):
            yield from flatten(value, prefix + key + ".")
        elif isinstance(value, list):
            yield from flatten(dict(enumerate(value)), prefix + key + ".")
        elif isinstance(value, (float, int)):
            yield prefix + str(key), value


def summarize(rows):
    from collections import defaultdict

    metrics = defaultdict(list)
    for row in rows:
        for key, value in flatten(row):
            if key != "code":
                metrics[key].append(value)
    return {
        key: distribution(values, allow_zero=True) for key, values in metrics.items()
    }


def validate(root, stage):
    from runner import MODES, PAIRS, SIZES, legacy_modes

    monitors = json.loads((root / "monitors.json").read_text())
    screen = next(
        m["name"]
        for m in monitors
        if m["scale"] == 1.25
        and m["width"] == 2560
        and m["height"] == 1600
        and abs(m["refreshRate"] - 240) < 0.1
    )
    full = stage in ("matrix", "retained")
    modes = (
        MODES if full else (["scroll"] if stage == "smoke" else ["motion", "control"])
    )
    omitted = []
    output = {}
    gaps = {}
    for size in SIZES if full else [1024]:
        for v, api in PAIRS:
            for mode in modes:
                name = f"{v}-{api}-{size}-{mode}"
                if (
                    full
                    and mode not in legacy_modes(size)
                    and (stage == "matrix" or mode in ("motion", "probe"))
                ):
                    omitted.append(name)
                    continue
                rows = []
                for index in range(-2, 10) if full else [0]:
                    path = root / f"{name}-{index}"
                    row = read(path, v, api, size, mode, screen)
                    if (
                        row.get("status") != "clean"
                        or row.get("code") != 0
                        or "incomplete" in row
                    ):
                        gaps[path.name] = row
                        continue
                    if stage == "diagnose":
                        try:
                            if mode == "motion":
                                row["associated"] = association(path)
                            else:
                                redraw = row["redraw"]
                                check(
                                    redraw["paintCalls"] == redraw["uploads"] == 5
                                    and redraw["bytes"] == 423500
                                    and redraw["paintNs"] > 0,
                                    "redraw",
                                )
                                check((path / "content.png").is_file(), "capture")
                        except (ValueError, OSError, IndexError) as error:
                            gaps[path.name] = {"incomplete": str(error)}
                            continue
                    if index >= 0:
                        rows.append(row)
                output[name] = {"n": len(rows), "metrics": summarize(rows)}
    (root / f"{stage}-summary.json").write_text(
        json.dumps({"groups": output, "gaps": gaps, "omitted": omitted}, indent=2)
    )
    print(
        len(output),
        "groups,",
        sum(group["n"] for group in output.values()),
        "valid measured attempts,",
        len(gaps),
        "gaps",
    )
    return not gaps


if __name__ == "__main__":
    import argparse

    from runner import BASE

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["retained", "matrix", "diagnose", "smoke"])
    parser.add_argument("name")
    args = parser.parse_args()
    raise SystemExit(0 if validate(BASE / args.name, args.stage) else 1)
