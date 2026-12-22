"""M5.11 isolated publication scheduling and replay."""

import hashlib
import json
import sys
from collections import Counter
from itertools import product

import reader
from acceptance import check
from cadence_analysis import transitions
from deadlines import cadence
from prepare_publication import BASE, VERSIONS
from startup import capture
from updates import timeline


def schedule():
    for v, api in product(VERSIONS, ("opengl", "vulkan")):
        for scale, repeat, policy in product(
            (1, 1.25, 1.5, 2), (False, True), ("every", "coalesced")
        ):
            yield v, api, scale, repeat, policy, "A"
        for mode in "ABCD":
            yield v, api, 1, False, None, mode


def files(root):
    for args in schedule():
        yield root / ("-".join(map(str, args)) + ".jsonl"), args


def run(root):
    root.mkdir()
    for path, args in files(root):
        print(path.name, flush=True)
        reader.launch(path, *args, base=BASE)


FIELDS = ("pubId", "pubEpoch", "pubFlags", "delayMs", "opportunity")
ACTIONS = {
    "defer",
    "replace",
    "take",
    "superseded",
    "stop",
    "fallback",
    "cancel",
    "flush",
    "settled",
}


def reconstruct(
    raw, policy, *, checkpoint=False, native=False, compositions=None, failures=None
):
    """Merge GUI events with sync barriers before projecting onto reader-v1."""
    extra = raw["publication"]
    trace = raw["updateTrace"]
    renders = raw["startup"]["renders"]
    events = trace["events"]
    check(
        type(extra["version"]) is int
        and extra["version"] == 1
        and extra["complete"] is True,
        "final content",
    )
    check(
        type(trace["count"]) is int and 0 < len(events) == trace["count"] <= 131072,
        "length",
    )
    if not native:
        check(events[-1][1:3] == ["settled", 0], "missing settlement")
    settled = False
    if checkpoint:
        ends = [e[0] for e in events if e[1] == "endMotion"]
        startup = raw["startup"]
        check(
            len(ends) == 1
            and ends[0] >= startup["motionNs"] + startup["updates"][-1]["returnNs"],
            "motion end",
        )
        if native:
            finish = (
                startup["motionNs"]
                + raw["sustained"]["elapsedNs"]
                - raw["motionOffsetNs"]
            )
            check(
                events[-1][0] <= finish
                and renders[-1]["swapNs"] <= finish
                and not events[-1][3],
                "drain end",
            )
    previous = 0
    for ns, name, value, state in events:
        check(
            type(ns) is int
            and ns >= previous
            and type(value) is int
            and value >= 0
            and type(state) is bool,
            "event",
        )
        previous = ns
    check(len(renders) == len(extra["sync"]) == len(trace["generations"]), "sync count")
    common = []
    counts = Counter()
    delays = []
    i = j = epoch = covered = motion = request = 0
    pub = pending = deadline = paint = composed = due = 0
    eligible_ids = set()
    stamps = {}
    interval = None
    continuous = False
    while i < len(events) or j < len(renders):
        if j < len(renders) and (
            i == len(events) or renders[j]["syncStartNs"] < events[i][0]
        ):
            sync = renders[j]
            epoch += 1
            actual, exact = extra["sync"][j]
            req, _, paint, latest, applied = trace["generations"][j]
            check((actual, req, latest) == (epoch, request, pub), "sync identity")
            check(not pending, "unflushed publication")
            if settled:
                check(applied == pub and not sync["tick"], "late composition")
                counts["drainSyncs"] += 1
            if due or (covered == epoch - 1 and latest):
                check(applied == latest and applied >= due, "stale publication")
                due = 0
            if applied:
                when, generation, flags = stamps[applied]
                check(paint == generation, "paint generation")
                if flags & 8:
                    composed = paint
                    if when and applied in eligible_ids:
                        delays.append(sync["syncEndNs"] - when)
                    if when and compositions is not None:
                        compositions.append(
                            (j, sync["syncEndNs"] - when, applied in eligible_ids)
                        )
                    stamps[applied] = (0, generation, flags)
            check(type(actual) is int and type(exact) is int, "sync fields")
            check(exact == composed, "composed generation")
            j += 1
            continue
        ns, name, v, state = events[i]
        if settled:
            check(
                name in ("delivery", "delivered", "animating", "ordinary", "calculate"),
                "late work",
            )
            counts["drainEvents"] += 1
        if name in reader.RESET:
            epoch = v
            covered = motion = 0
        elif name in reader.DECISIONS:
            check(v == epoch, "decision epoch")
            check(not pending, "missing publication resolution")
            continuous = covered > 0 and covered + 1 == epoch
            covered = epoch if name in ("consume", "unchanged") else 0
            motion = 0
        elif name in ("layout", "reset"):
            request = v
            motion = v if continuous and covered == epoch and name == "layout" else 0
        elif name == "early":
            check(not pending, "missed pending publication")
        elif name == "composed":
            check(v == composed, "reader composition")
        elif name == "published":
            pub += 1
            fields = events[i + 1 : i + 6]
            check(tuple(e[1] for e in fields) == FIELDS, "publication fields")
            ident, barrier, flags, ms, eligible = [e[2] for e in fields]
            check(
                (ident, barrier, v) == (pub, epoch, request) and flags < 64,
                "publication identity",
            )
            if interval is None and ms:
                interval = ms
            check((not ms or ms == interval) and ms <= 1000, "refresh interval")
            expected = bool(
                flags & 31 == 31
                and ms
                and v == motion
                and epoch == covered + 1
                and paint == composed == v - 1
            )
            check(eligible == expected, "eligibility")
            if failures is not None:
                reasons = {
                    "flags": flags & 31 != 31,
                    "refresh": not ms,
                    "continuity": not continuous,
                    "motionRequest": motion != v,
                    "barrier": epoch != covered + 1,
                    "paint": paint != v - 1,
                    "composition": composed != v - 1,
                }
                failures[i] = [k for k, failed in reasons.items() if failed]
            stamps[pub] = (ns, v, flags)
            if eligible:
                eligible_ids.add(pub)
            counts["opportunities"] += eligible
            counts["prefetch"] += bool(eligible and flags & 32)
            common.append(events[i])
            i += 6
            if policy == "coalesced" and expected:
                action = "replace" if pending else "defer"
                check(events[i][1:3] == [action, pub], "pending action")
                if not pending:
                    deadline = events[i][0] + ms * 1000000
                pending = pub
                counts[action] += 1
                i += 1
            else:
                if pending:
                    check(events[i][1:3] == ["superseded", pending], "supersession")
                    counts["superseded"] += 1
                    pending = 0
                    i += 1
                check(
                    [e[1:3] for e in events[i : i + 2]]
                    == [["publication", v], ["surfaceReturn", v]],
                    "actual update",
                )
                common.extend(events[i : i + 2])
                counts["immediate"] += 1
                i += 2
            continue
        elif name in ("take", "stop", "fallback"):
            check(v == pending > 0, "orphan resolution")
            counts[name] += 1
            due = pending
            pending = 0
            i += 1
            if name == "take":
                check(events[i][1:3] == ["early", epoch], "missing early")
            else:
                check(name != "fallback" or ns >= deadline, "early fallback")
                check(
                    [e[1:3] for e in events[i : i + 2]]
                    == [["flush", request], ["surfaceReturn", request]],
                    "missing flush",
                )
                i += 2
                if name == "stop":
                    check(events[i][1] in ("ordinary", "expired"), "unexpected stop")
            continue
        elif name == "settled":
            check(not pending and not due and not v, "unresolved")
            if checkpoint:
                # Qt's default coarse single shot may wake up to 5% early.
                check(ns - ends[0] >= 142_500_000 and not state, "settlement timer")
                if native:
                    check(finish - ns >= 475_000_000, "truncated feedback drain")
                check(
                    j
                    and renders[j - 1]["swapNs"] <= ns
                    and trace["generations"][j - 1][4] == pub > 0
                    and request == composed == paint > 0
                    and stamps[pub][0] == 0
                    and stamps[pub][2] & 60 == 28,
                    "settlement content",
                )
            settled = True
            i += 1
            continue
        else:
            check(
                name not in ACTIONS and name not in FIELDS and name != "publication",
                "orphan action",
            )
        common.append(events[i])
        i += 1
    check(
        settled
        and not pending
        and not due
        and stamps[pub][0] == 0
        and request == composed == paint > 0,
        "lost final publication",
    )
    check(
        counts["defer"]
        == sum(counts[k] for k in ("take", "stop", "fallback", "superseded")),
        "unbalanced deferrals",
    )
    projected = dict(raw, updateTrace=dict(trace, events=common, count=len(common)))
    return projected, counts, delays


def analyze(path, args):
    check(not path.with_suffix(".log").read_bytes(), "viewer diagnostics")
    policy = args[4]
    details = {}

    def project(raw, variant):
        projected, counts, delays = reconstruct(raw, variant)
        details.update(publications=counts, delayNs=delays)
        return projected, counts["defer"] + counts["replace"]

    row = reader.validate(path, *args, base=BASE, project=project)
    row.update(details, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    if policy:
        _, t, raw = map(json.loads, path.read_text().splitlines())
        line = timeline(raw, capture(t, raw, False)["boundariesNs"])
        for frame in line["frames"]:
            if frame["tick"]:
                start, end = frame["eventRange"]
                names = Counter(e[1] for e in line["events"][start:end])
                check(
                    names["layout"] == names["early"] == int(bool(names["scroll"])),
                    "motion tick work",
                )
        result = transitions(line)
        row["transitions"] = result["counts"]
        row["onset"] = result["window"]["tick"] if result["window"] else None
        row["extra"] = sum(g["delta"] - 1 for g in line["gaps"])
        row["cadence"] = cadence(line["gaps"])["classification"]
        check(
            row["events"]["layout"] == row["changedTicks"]
            and not row["stale"]
            and not any(row["work"].values()),
            "correctness/work",
        )
    return row


def summarize(results):
    summary = {}
    for repeat, policy in product((False, True), ("every", "coalesced")):
        rows = []
        for args, row in results.items():
            if args[3:5] != (repeat, policy):
                continue
            control = results[(*args[:4], "every", "A")]
            check(row["traversal"] == control["traversal"], "traversal mismatch")
            rows.append(row)
        delays = sorted(d for r in rows for d in r["delayNs"])
        if not delays:
            raise ValueError("inconclusive: no eligible compositions")
        summary[f"{policy}-{'repeat' if repeat else 'reference'}"] = {
            "processes": len(rows),
            "syncs": sum(r["renders"] for r in rows),
            "changed": sum(r["changedTicks"] for r in rows),
            "cadence": Counter(r["cadence"] for r in rows),
            "extra": sum(r["extra"] for r in rows),
            "onsets": sum(
                (Counter(r["transitions"].get("mixedStart", {})) for r in rows),
                Counter(),
            ),
            "signals": sum(
                (Counter(c) for r in rows for c in r["transitions"].values()), Counter()
            ),
            "actions": sum((Counter(r["publications"]) for r in rows), Counter()),
            "compositions": len(delays),
            "medianNs": delays[len(delays) // 2],
            "p95Ns": delays[(len(delays) * 95 - 1) // 100],
            "maxNs": max(delays),
        }
    return summary


def report(root):
    check(set(root.glob("*.jsonl")) == {p for p, _ in files(root)}, "mixed session")
    results = {args: analyze(path, args) for path, args in files(root)}
    data = {
        "schedule": "publication-v1",
        "summary": summarize(results),
        "results": {path.name: results[args] for path, args in files(root)},
    }
    return json.dumps(data, sort_keys=True, indent=2)


if __name__ == "__main__":
    action, name = sys.argv[1:]
    check(
        name.isidentifier() and action in ("capture", "analyze", "replay"), "arguments"
    )
    root = BASE / name
    if action == "capture":
        run(root)
    content = report(root)
    target = root / "report.json"
    if action == "replay":
        check(content == target.read_text(), "replay mismatch")
    else:
        with target.open("x") as out:
            out.write(content)
    print(hashlib.sha256(content.encode()).hexdigest())
