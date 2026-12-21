"""Opt-in reader-v1 Xvfb capture and independent replay."""

import hashlib
import json
import os
import subprocess
import sys
from bisect import bisect_right
from collections import Counter

from acceptance import check, identity, sample
from alignment import decisions, matrices
from pacing import timing
from prepare import ROOT, VERSIONS
from prepare_reader import BASE
from startup import capture, kind
from updates import timeline, validate_trace

FIELDS = (
    "scroll",
    "requested",
    "publishedGeneration",
    "painted",
    "composed",
    "flags",
    "eligible",
)
RESET = {"window", "document", "visibility", "coordinator", "viewport"}
DECISIONS = {"ordinary", "consume", "unchanged", "expired"}
BARRIERS = RESET | DECISIONS | {"scroll"}
EXTRA = (
    set(FIELDS)
    | RESET
    | DECISIONS
    | {"early", "earlyReturn", "coalesce", "ineligible", "unrelated"}
)


def lifecycle(events, policy, sync):
    ticket = None
    suppressed = set()
    i = 0
    while i < len(events):
        ns, name, v, _pending = events[i]
        if name == "scroll":
            group = events[i : i + 7]
            check(tuple(e[1] for e in group) == FIELDS, "notification fields")
            epoch, req, pub, paint, composed, flags, eligible = [e[2] for e in group]
            valid = flags & 1
            settled = flags == 7 and req == pub == paint == composed and req > 0
            expected = bool(
                valid and (policy == "every" or policy == "settled" and settled)
            )
            check(eligible == expected, "eligibility")
            key = (epoch, bisect_right(sync, ns))
            if ticket == key and valid:
                names = ["coalesce"]
            elif expected:
                names = ["early", "earlyReturn"]
                ticket = key
            else:
                names = ["ineligible" if valid else "unrelated"]
            i += 7
            check(
                [e[1:3] for e in events[i : i + len(names)]]
                == [[n, epoch] for n in names],
                "request attribution",
            )
            check(
                bisect_right(sync, events[i + len(names) - 1][0]) == key[1],
                "interrupted request",
            )
            i += len(names)
            continue
        if name in RESET:
            ticket = None
        elif name in DECISIONS:
            check(
                i + 1 < len(events) and events[i + 1][1] == "calculate",
                "decision timing",
            )
            assigned = i + 2 < len(events) and events[i + 2][1] == "assigned"
            covered = ticket == (v, bisect_right(sync, ns))
            expected = (
                ("consume" if assigned else "unchanged")
                if covered
                else "expired"
                if ticket
                else "ordinary"
            )
            check(name == expected, "coverage")
            if name == "consume":
                suppressed.add(events[i + 2][2])
            ticket = None
        elif name == "calculate":
            check(i and events[i - 1][1] in DECISIONS, "missing coverage")
        else:
            check(name not in EXTRA, "orphan request")
        i += 1
    check(ticket is None, "unresolved request")
    return suppressed


def schedule():
    for v in VERSIONS:
        for api in ("opengl", "vulkan"):
            for scale in (1, 1.25, 1.5, 2):
                for repeat in (False, True):
                    for policy in ("control", "settled", "every"):
                        yield v, api, scale, repeat, policy, "A"
            for mode in "ABCD":
                yield v, api, 1, False, None, mode


def launch(path, v, api, scale, repeat, policy, mode, *, base=BASE):
    sdk = ROOT / f"build/qt-{v}"
    dest = base / v
    env = dict(
        os.environ,
        QT_QPA_PLATFORM="xcb",
        QT_SCALE_FACTOR=str(scale),
        QSG_RHI_BACKEND=api,
        QT_PLUGIN_PATH=str(sdk / "plugins"),
        QML_IMPORT_PATH=str(dest / "qml"),
        LD_LIBRARY_PATH=f"{dest}/src/QMarkdown:{sdk}/lib",
    )
    env.pop("M59_REPEAT", None)
    if repeat:
        env["M59_REPEAT"] = "1"
    command = [
        "xvfb-run",
        "-a",
        "-s",
        "-screen 0 1920x1440x24",
        dest / "pacing-driver/viewer",
        "102400",
        mode,
    ]
    if policy:
        command.append("--" + policy)
    with path.open("xb") as out, path.with_suffix(".log").open("wb") as log:
        subprocess.run(command, env=env, stdout=out, stderr=log, timeout=90, check=True)


def validate(path, v, api, scale, repeat, policy, mode, *, base=BASE, project=None):
    meta, t, raw = map(json.loads, path.read_text().splitlines())
    check(meta["mode"] == mode and meta["dpr"] == scale, "configuration")
    identity(meta, v, api, 102400, False, base, scale)
    check(not raw["monotonic"] and not raw["requests"], "feedback")
    timing(raw["frames"], mode, False)
    if mode in "AD":
        row = sample(t, raw, False)
        check(not row["stale"] and not row["obsolete"], "reader revision")
    else:
        check(
            0 < t["compositionNs"] <= t["swapNs"] <= t["reverse"]["elapsedNs"],
            "control startup",
        )
    if not policy:
        check("reader" not in raw, "unexpected reader")
        return {"mode": mode}
    check(
        type(raw["reader"]["version"]) is int
        and type(raw["reader"]["repeat"]) is bool
        and raw["reader"] == {"version": 1, "repeat": repeat}
        and raw["alignment"]["variant"] == policy
        and raw["alignment"]["dpr"] == scale,
        "reader identity",
    )
    startup = capture(t, raw, False)
    projected, deferred = project(raw, policy) if project else (raw, 0)
    matrix = verify_trace(projected, "every" if project else policy, deferred=deferred)
    line = timeline(raw, startup["boundariesNs"])
    return {
        **motion_counts(raw, repeat),
        "traversal": {
            k: t["reverse"][k] for k in ("preparations", "paints", "uploads")
        },
        "stale": matrix["mismatches"],
        "renders": line["renders"],
        "gaps": line["serialDifferences"],
        "swap": Counter(kind(f) for f in line["frames"]),
        "work": {
            k: raw["sustained"][k] - t["reverse"][k]
            for k in ("preparations", "paints", "uploads")
        },
    }


def verify_trace(raw, policy, *, deferred=0):
    trace = raw["updateTrace"]
    events = trace["events"]
    check(
        type(trace["count"]) is int and len(events) == trace["count"] <= 131072,
        "trace length",
    )
    sync = [f["syncStartNs"] for f in raw["startup"]["renders"]]
    previous = 0
    # The coordinator is installed before the viewer attaches its trace.
    # Anchor the generation at window attachment, then count each barrier.
    anchor = None
    requested = published = 0
    for i, (ns, name, value, pending) in enumerate(events):
        if name in BARRIERS:
            barriers = bisect_right(sync, ns)
            if anchor is None:
                check(name == "window", "missing window attachment")
                anchor = value - barriers
            elif name in RESET:
                anchor += 1
            check(value == anchor + barriers, "synchronization generation")
        if name in ("layout", "reset"):
            requested = value
            if name == "reset":
                published = 0
        elif name == "published":
            published = value
        elif name == "scroll":
            painted = trace["generations"][barriers - 1][2] if barriers else 0
            check(
                [e[2] for e in events[i + 1 : i + 4]]
                == [requested, published, painted],
                "notification generation",
            )
        check(
            type(ns) is int
            and ns >= previous
            and type(value) is int
            and value >= 0
            and type(pending) is bool,
            "reader event",
        )
        previous = ns
    covered = lifecycle(events, policy, sync)
    # Project the reader stream onto the existing schema for the common checks.
    common = [e for e in events if e[1] not in EXTRA]
    projected = dict(raw, updateTrace=dict(trace, events=common, count=len(common)))
    validate_trace(projected, True, deferred=deferred)
    rows = decisions(projected, False, True, covered)
    matrix = matrices(raw, rows)
    check(
        {r["revision"] for r in rows if not r["executed"]} == covered,
        "suppression evidence",
    )
    return matrix


def motion_counts(raw, repeat):
    events = raw["updateTrace"]["events"]
    before = [e[1] for e in events if e[0] < raw["startup"]["motionNs"]]
    traversal = [n for n in before if n in ("traverse", "scroll", "traversed")]
    check(
        traversal == ["traverse", "scroll", "traversed"] * 120, "traversal notification"
    )
    motion = [e for e in events if e[0] >= raw["startup"]["motionNs"]]
    counts = Counter(e[1] for e in motion)
    tick = 0
    starts = []
    notifications = Counter()
    for _, name, value, _ in motion:
        if name == "setter":
            tick = value
        elif name == "set":
            expected = (
                1
                if not repeat or tick == 1 or tick % 32 == 0
                else 3
                if tick % 32 >= 8
                else 0
            )
            check(notifications[tick] == expected, "notification count")
            tick = 0
        elif name == "scroll":
            check(tick, "misattributed notification")
            notifications[tick] += 1
        elif name == "early":
            starts.append(tick)
    check(counts["setter"] and counts["scroll"], "missing motion")
    expected_starts = {1}
    if repeat:
        expected_starts.update(range(8, counts["setter"] + 1, 32))
    check(
        not any(e[1] in ("expired", "unrelated") for e in events), "unexpected fallback"
    )
    return {
        "events": counts,
        "starts": starts,
        "missedStarts": sorted(expected_starts - set(starts)),
        "additionalRequests": len(set(starts) - expected_starts),
        "changedTicks": sum(bool(n) for n in notifications.values()),
    }


def summarize(results):
    """Compare work at matched SDK, API, scale and trajectory."""
    summary = {}
    for policy in ("control", "settled", "every"):
        for repeat in (False, True):
            group = []
            work_differences = []
            for v, api, scale, scenario, variant, _ in schedule():
                if variant != policy or scenario != repeat:
                    continue
                prefix = f"{v}-{api}-{scale}-{repeat}-"
                row = results[prefix + policy + "-A.jsonl"]
                control = results[prefix + "control-A.jsonl"]
                group.append(row)
                if (
                    row["traversal"] != control["traversal"]
                    or row["work"] != control["work"]
                    or row["events"]["layout"] != row["changedTicks"]
                ):
                    work_differences.append(prefix + policy)
            summary[policy + ("-repeat" if repeat else "-reference")] = {
                "processes": len(group),
                "syncs": sum(r["renders"] for r in group),
                "stale": sum(r["stale"] for r in group),
                "changedTicks": sum(r["changedTicks"] for r in group),
                "requests": sum(len(r["starts"]) for r in group),
                "additional": sum(r["additionalRequests"] for r in group),
                "reactivated": sum(bool(r["additionalRequests"]) for r in group),
                "missed": sum(len(r["missedStarts"]) for r in group),
                "coalesced": sum(r["events"].get("coalesce", 0) for r in group),
                "workDifferences": work_differences,
            }
    return summary


def main(action, name):
    check(name.isidentifier(), "session name")
    root = BASE / name
    check(action in ("capture", "analyze", "replay"), "action")
    if action == "capture":
        root.mkdir()
    results = {}
    for args in schedule():
        path = root / ("-".join(map(str, args)) + ".jsonl")
        print(path.name, flush=True)
        if action == "capture":
            launch(path, *args)
        check(
            not path.with_suffix(".log").read_bytes(), "unexpected viewer diagnostics"
        )
        results[path.name] = validate(path, *args)
        results[path.name]["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    check(set(root.glob("*.jsonl")) == {root / k for k in results}, "mixed session")
    report = json.dumps(
        {"schedule": "reader-v1", "results": results, "summary": summarize(results)},
        sort_keys=True,
        indent=2,
    )
    target = root / "report.json"
    if action == "replay":
        check(report == target.read_text(), "report changed")
    else:
        with target.open("x") as output:
            output.write(report)


if __name__ == "__main__":
    main(*sys.argv[1:])
