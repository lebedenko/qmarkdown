"""Translate selected M5.36 schedules to observations without Frame.result."""

from collections import Counter
from copy import deepcopy

from m527 import check, encode
from m533.model import Frame
from m536.replay import steps, workloads

from . import seal, verify

WORDS = [0, 21, 123000, 16666667, 0, 0, 7]
START = [["connect", 1], ["surface", 1, 1], ["output", 1, 1]]
STOP = [["destroy", 1], ["disconnect", 1], ["detach", 1]]


def commit(s, n, requests):
    buffer = 10 * s + n
    return [
        ["commit", 1, s, n, buffer, len(requests)],
        *(["request", r, s, n] for r in requests),
        ["apply", s, n, buffer, buffer],
    ]


def schedule(frames, path):
    surfaces = {}
    outputs = {}
    ordinals = Counter()
    rows = [["connect", 1]]
    for f in frames:
        for surface in f.surfaces:
            if surface not in surfaces:
                surfaces[surface] = len(surfaces) + 1
                rows.append(["surface", 1, surfaces[surface]])
        if f.output not in outputs:
            outputs[f.output] = len(outputs) + 1
            rows.append(["output", outputs[f.output], outputs[f.output]])
    for op, i in steps(path):
        f = frames[i - 1]
        o = outputs[f.output]
        t = f.flip[1]
        reg = 300 + i
        primary = 400 + i
        match op:
            case "commit":
                for surface in f.surfaces:
                    s = surfaces[surface]
                    ordinals[s] += 1
                    rows += commit(
                        s,
                        ordinals[s],
                        [r for r, key in f.requests() if key[0] == surface],
                    )
            case "queue":
                rows.append(["batch", i, o, primary])
                for surface in f.surfaces:
                    s = surfaces[surface]
                    rows.append(["sample", i, s, 10 * s + ordinals[s]])
            case "fenceRetry":
                rows += [
                    ["attempt", i + 10, i, o, 0, reg + 10],
                    ["arm", i + 10, reg + 10, o, t + 10, primary],
                    ["receipt", i + 10, 0, 0],
                ]
            case "sync" | "async":
                rows += [
                    ["attempt", i, i, o, int(op == "async"), reg],
                    ["arm", i, reg, o, t, primary],
                    ["receipt", i, 1, f.public],
                ]
            case "ready":
                rows.append(["submitted", i, reg])
            case "flip":
                rows += [
                    ["flip", o, t, i, 21, 123, 0],
                    ["end", i, o, reg, t, f.public, 0, WORDS[3], WORDS[6]],
                ]
                rows.extend(["present", r, o, i, t, *WORDS] for r, _ in f.requests())
            case "blocked":
                continue
            case _:
                raise ValueError(op)
    rows.extend(["destroy", s] for s in surfaces.values())
    rows.append(["disconnect", 1])
    rows.extend(["detach", o] for o in outputs.values())
    return rows


def row(rows, op):
    return next(r for r in rows if r[0] == op)


def synthetic():
    a, b = Frame(1), Frame(2)
    base = schedule([a], [("commit", 1), ("queue", 1), ("sync", 1), ("flip", 1)])
    yield "sync", base
    queued = deepcopy(base)
    row(queued, "attempt")[4] = 1
    row(queued, "receipt")[3] = row(queued, "end")[5] = 101
    queued.insert(queued.index(row(queued, "end")), ["submitted", 1, 301])
    yield "early-queued", queued
    early = deepcopy(base)
    receipt = row(early, "receipt")
    early.remove(receipt)
    early.insert(early.index(row(early, "present")), receipt)
    yield "before-receipt", early
    collision = schedule(
        [a, b], [(op, i) for i in (1, 2) for op in ("commit", "queue", "sync", "flip")]
    )
    # Both completions precede either delivery, even in the valid trace.
    first = row(collision, "present")
    collision.remove(first)
    collision.insert(collision.index(row(collision, "present")), first)
    yield "collision", collision
    swapped = deepcopy(collision)
    left, right = [r for r in swapped if r[0] == "present"]
    left[3:5], right[3:5] = right[3:5], left[3:5]
    yield "swapped", swapped
    yield (
        "lifetimes",
        START
        + commit(1, 1, [1, 2])
        + [["withdraw", 1]]
        + commit(1, 2, [3])
        + [["discard", 2, 0], ["withdraw", 3], ["destroy", 1], ["surface", 1, 2]]
        + commit(2, 1, [4])
        + [["withdraw", 4], ["destroy", 2], ["disconnect", 1], ["detach", 1]],
    )
    for reason, name in enumerate(
        ("cancelled", "displaced", "substituted", "discarded"), 1
    ):
        rows = deepcopy(base)
        if reason == 3:
            row(rows, "arm")[-1] += 1
        else:
            rows.remove(row(rows, "flip"))
        row(rows, "end")[6] = reason
        row(rows, "present")[:] = ["discard", 100, 1]
        yield name, rows
        bad = deepcopy(rows)
        row(bad, "discard")[:] = row(base, "present")
        yield "false-" + name, bad
    failed = (
        base[: base.index(row(base, "receipt"))]
        + [["receipt", 1, 0, 0], ["reject", 1], ["discard", 100, 0]]
        + STOP
    )
    yield "rejected", failed
    background = [
        ["batch", 2, 1, 402],
        ["attempt", 2, 2, 1, 0, 302],
        ["arm", 2, 302, 1, 202, 402],
        ["receipt", 2, 1, 0],
        ["flip", 1, 202, 2, 21, 123, 0],
        ["end", 2, 1, 302, 202, 0, 0, 16666667, 7],
    ]
    yield "background", base[:-3] + background + STOP
    yield "no-feedback", [["output", 1, 1], *background, ["detach", 1]]
    wrong = deepcopy(base)
    row(wrong, "present")[-1] = 3
    yield "wrong-payload", wrong


def corpus(prior):
    cases = {name: seal(rows) for name, rows in synthetic()}
    for group, name, frames, path in workloads(prior, Counter()):
        if group == "focused" and name in (
            "observers",
            "retry",
            "serialized",
            "two-outputs",
            "reused-zero",
        ):
            cases["m536/" + name] = seal(schedule(frames, path))
    check(len([k for k in cases if k.startswith("m536/")]) == 5, "schedule coverage")
    base = cases["sync"]
    cases["overflow"] = dict(base, overflow=1)
    cases["missing"] = seal([r for r in base["rows"] if r[0] != "flip"])
    cases["reuse"] = seal([*base["rows"], ["connect", 1], ["disconnect", 1]])
    return cases


def replay(cases):
    results = {name: verify(trace) for name, trace in cases.items()}
    for name, result in results.items():
        invalid = name.startswith("false-") or name in (
            "swapped",
            "overflow",
            "missing",
            "reuse",
        )
        check(result["attribution"] == ("insufficient" if invalid else "exact"), name)
        check(result["timestamp_accuracy"] == "unproven", name)
        if not invalid:
            presented = name not in {
                "cancelled",
                "displaced",
                "substituted",
                "discarded",
                "lifetimes",
                "rejected",
                "no-feedback",
            }
            if presented:
                check(
                    result["requests"]
                    and all(
                        r["status"] == "presented"
                        and r["attempt"] == key // 100
                        and r["flip"] == 200 + key // 100
                        for key, r in result["requests"].items()
                    ),
                    "unexpected owner: " + name,
                )
            expected = (
                "mismatch"
                if name == "wrong-payload"
                else ("matched" if presented else "unproven")
            )
            check(result["payload"] == expected, name)
    return encode(results)
