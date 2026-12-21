"""M5.4 mode A phase attribution. Input nanoseconds, output milliseconds."""

from itertools import pairwise

from acceptance import check, distribution


def kind(f):
    duration = f["swapNs"] - f["submissionNs"]
    return "short" if 2 * duration < (f.get("refreshNs") or 1e9 / 240) else "long"


def phases(a, b):
    points = {
        "swap": a["submissionNs"],
        "wake" if "returnNs" in a else "swapToAdvance": a["swapNs"],
    }
    if "returnNs" in a:
        points["returnToAdvance"] = a["returnNs"]
    points.update(advance=b["advanceNs"], update=b["requestNs"])
    if "updatedNs" in b:
        points["updatedToSync"] = b["updatedNs"]
    else:
        points["requestToSync"] = points.pop("update")
    points.update(
        sync=b["syncStartNs"],
        syncToRender=b["syncEndNs"],
        render=b["renderStartNs"],
        interval=b["submissionNs"],
    )
    values = {key: end - start for (key, start), (_, end) in pairwise(points.items())}
    interval = b["submissionNs"] - a["submissionNs"]
    check(min(values.values()) >= 0 and sum(values.values()) == interval, "phase order")
    return dict(values, interval=interval)


def stats(rows):
    if not rows:
        return {"pairs": 0}
    return dict(
        pairs=len(rows),
        **{
            key: {
                rank: ns / 1e6
                for rank, ns in distribution(
                    [r[key] for r in rows], allow_zero=True
                ).items()
            }
            for key in rows[0]
        },
    )


def summary(frames):
    groups = {}
    transitions = []
    pairs = []
    for a, b in pairwise(frames):
        check(b["tick"] == a["tick"] + 1, "missing neighbor")
        row = phases(a, b)
        pairs.append(row)
        groups.setdefault(kind(a) + "-" + kind(b), []).append(row)
        if kind(a) != kind(b):
            transitions.append([b["serial"], kind(b)])
    short = sum(kind(f) == "short" for f in frames)
    return {
        "short": short,
        "long": len(frames) - short,
        "transitions": transitions,
        "nominal240Hz": sum(not f.get("refreshNs") for f in frames),
        "all": stats(pairs),
        "byClass": {k: stats(v) for k, v in groups.items()},
    }


def capture(t, raw, native):
    s = raw["startup"]
    check(type(s["version"]) is int and s["version"] == 1, "startup schema")
    check(s["overflow"] is False, "startup overflow")
    doc, origin = s["documentNs"], s["motionNs"]
    warm, end = s["warmupNs"], s["endNs"]
    check(all(type(v) is int for v in (doc, origin, warm, end)), "startup timestamps")
    check(
        (warm, end)
        == ((2000000000, 7000000000) if native else (250000000, 1250000000)),
        "startup boundaries",
    )
    check(
        0 < doc < origin
        and t["reverse"]["elapsedNs"] <= raw["motionOffsetNs"] <= origin - doc,
        "startup clock",
    )
    boundaries = {
        "document": doc,
        "composition": doc + t["compositionNs"],
        "settled": doc + t["initial"]["elapsedNs"],
        "reverse": doc + t["forward"]["elapsedNs"],
        "reversed": doc + t["reverse"]["elapsedNs"],
        "motion": origin,
        "measurement": origin + warm,
        "end": origin + end,
    }
    check(all(a < b for a, b in pairwise(boundaries.values())), "phase boundaries")
    updates = s["updates"]
    renders = s["renders"]
    check(0 < len(updates) <= len(renders) <= 8192, "startup size")
    frames = []
    unmatched = []
    keys = ("syncStartNs", "syncEndNs", "renderStartNs", "submissionNs", "swapNs")
    last = 0
    for serial, r in enumerate(renders):
        tick = r["tick"]
        times = [r[k] for k in keys]
        check(
            type(tick) is int and all(type(v) is int and v > 0 for v in times),
            "render stamps",
        )
        check(last <= times[0] and times == sorted(times), "render order")
        last = times[-1]
        if tick == 0:
            unmatched.append(serial)
            continue
        check(tick == len(frames) + 1 and tick <= len(updates), "startup tick")
        u = updates[tick - 1]
        f = dict(serial=serial, tick=tick, **{k: r[k] - origin for k in keys})
        for k in ("advanceNs", "requestNs", "updatedNs", "returnNs"):
            check(type(u[k]) is int, "update stamps")
            f[k] = u[k]
        check(
            0 <= f["advanceNs"] <= f["requestNs"] <= f["updatedNs"] <= f["syncStartNs"]
            and f["swapNs"] <= f["returnNs"],
            "update order",
        )
        frames.append(f)
    check(
        len(frames) == len(updates) and frames[-1]["returnNs"] >= end,
        "truncated startup",
    )
    check(
        renders[0]["syncStartNs"] < doc and frames[0]["advanceNs"] < warm,
        "missing startup",
    )
    measured = [f for f in frames if warm <= f["submissionNs"] < end]
    check(len(measured) == len(raw["frames"]) > 0, "measurement count")
    for f, m in zip(measured, raw["frames"]):
        check(
            all(f[k] == m[k] for k in (*keys, "tick", "advanceNs", "requestNs")),
            "measurement mismatch",
        )
        f["refreshNs"] = m.get("refreshNs")
    windows = []
    step = 100000000
    for start in [*range(0, warm, step), warm]:
        stop = min(start + step, warm) if start < warm else warm + step
        subset = [f for f in frames if start <= f["submissionNs"] < stop]
        windows.append(
            dict(
                startMs=start / 1e6,
                endMs=stop / 1e6,
                incomplete=stop - start < step or len(subset) < 2,
                **summary(subset),
            )
        )
    return {
        "first": frames[0],
        "unarmedSerials": unmatched,
        "windows": windows,
        "boundariesNs": boundaries,
        "wholeMotion": summary(frames),
        "measured": summary(measured),
    }
