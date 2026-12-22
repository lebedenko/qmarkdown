"""Feature 073 offline precision replay. Run with 'replay NAME'."""

import gzip
import hashlib
import json
import re
import sys
from collections import Counter
from fractions import Fraction
from statistics import median

import delays
import m524
import m525_precision as precision
import m525_protocol as protocol
import presentation
import publication_cd
import reader_ac
from acceptance import check
from m524 import encode, verify_identity

BASE = m524.BASE.parent / "m525"
PIN = "eb0b3d1b3451c43b373c42aab2c18fb65ea0ed6075c8b07dd28e355f2e3f8afb"


def direction(processes, model):
    values = [Fraction(p["models"][model]["deviation"]) for p in processes]
    groups = {
        g: median([v for p, v in zip(processes, values) if p["group"] == g])
        for g in m524.GROUPS
    }
    counts = [sum(v * s > 0 for v in values) for s in (-1, 1)]
    sign = next(
        (
            s
            for s, n in zip((-1, 1), counts)
            if n * 100 >= 85 * len(values) and all(s * v > 0 for v in groups.values())
        ),
        0,
    )
    return {
        "direction": sign,
        "negative": counts[0],
        "positive": counts[1],
        "groups": {k: str(v) for k, v in groups.items()},
        "absolute": str(median(list(map(abs, values)))),
    }


def clock_rule(ps):
    fit = direction(ps, "affine")
    endpoint = direction(ps, "endpoint")
    omitted = [
        direction(ps[:i] + ps[i + 1 :], "affine")["direction"] for i in range(len(ps))
    ]
    sign = fit["direction"]
    return {
        "fit": fit,
        "endpoint": endpoint,
        "omitted": omitted,
        "material": bool(
            sign
            and sign == endpoint["direction"]
            and Fraction(fit["absolute"]) >= 500
            and all(x == sign for x in omitted)
        ),
    }


def timer_rule(traces):
    eligible = [
        x
        for x in traces
        if x["mode"] == "uninterrupted" and x["skip"].get("timed", 0) >= 5
    ]

    def covered(xs):
        return len(xs) >= 3 and len({x["session"] for x in xs}) >= 2

    if not covered(eligible):
        return "inconclusive"
    supporting = []
    for x in eligible:
        a, b = x["skip"], x["ordinary"]
        if (
            4 * a.get("late", 0) >= 3 * a["timed"]
            and b.get("timed", 0) > 0
            and 10 * b.get("late", 0) <= b["timed"]
        ):
            supporting.append(x)
    return "candidate" if covered(supporting) else "unsupported"


def recommend(integrity, timer, clock, material, post):
    if not integrity:
        return "resolve measurement integrity"
    if timer == "candidate":
        return "native commit scheduling"
    if clock:
        return "native refresh-clock calibration"
    if material:
        return "native presentation precision and independent timing"
    if post:
        return "native GPU and presentation timing feasibility"
    return "defer native execution"


def aggregate(ps):
    result = {}
    for name in precision.MODELS:
        rows = [p["bounds"][name] for p in ps]
        result[name] = dict(
            Counter(r["verdict"] for r in rows),
            **{
                k: sum(r.get(k, 0) for r in rows)
                for k in ("minimum", "maximum", "couldPass", "couldFail")
            },
        )
    return result


def summarize(ps, traces, previous):
    native = [p for p in ps if p["mode"] == "uninterrupted"]
    check(
        len(ps) == len({p["label"] for p in ps}) == 50
        and len(native) == 46
        and sum(p["intervals"] for p in ps) == 56839
        and [sum(p[k] for p in native) for k in ("intervals", "skips", "lost")]
        == [53775, 1356, 1383]
        and {x["label"] for x in traces} == set(protocol.PINS)
        and len(traces) == 6,
        "incomplete replay",
    )
    clock = clock_rule(native)
    timer = timer_rule(traces)
    dependent = [p for p in native if p["bounds"]["nearest"]["verdict"] == "dependent"]
    material = (
        4 * len(dependent) >= len(native) and len({p["group"] for p in dependent}) >= 3
    )
    post = (
        any(p["bounds"]["nearest"]["verdict"] == "fail" for p in native)
        and previous["postSwap"] * 2 > 1356
    )
    groups = {}
    for mode in ("uninterrupted", "mixed"):
        sample = [p for p in ps if p["mode"] == mode]
        groups[mode] = {"all": aggregate(sample)}
        for key in ("session", "policy", "group", "position", "half", "launch"):
            groups[mode][key] = {
                str(v): aggregate([p for p in sample if p[key] == v])
                for v in {p[key] for p in sample}
            }
    return {
        "m513": m524.PIN,
        "m524": PIN,
        "offsets": previous["offsets"]["all"],
        "processes": ps,
        "traces": traces,
        "groups": groups,
        "clock": clock,
        "timer": timer,
        "material": material,
        "recommendation": recommend(True, timer, clock["material"], material, post),
    }


def save(out, name, data):
    (out / (name + ".json.gz")).write_bytes(
        gzip.compress(encode(data), compresslevel=3, mtime=0)
    )


def run(name):
    check(
        re.fullmatch("[a-zA-Z0-9][a-zA-Z0-9_-]*", name) and not BASE.is_symlink(),
        "output name",
    )
    out = BASE / name
    out.mkdir(parents=True)
    history = delays.analyze()
    check(hashlib.sha256(encode(history)).hexdigest() == m524.PIN, "M5.13 identity")
    processes, prior, traces = [], [], []
    seen = set()
    for session, digest in delays.REPORTS.items():
        root = delays.OUTPUT / session
        blob = (root / "report.json").read_bytes()
        check(hashlib.sha256(blob).hexdigest() == digest, "report identity")
        report = json.loads(blob)
        jobs = (
            reader_ac.jobs(True)
            if session == "reader-01"
            else publication_cd.jobs(
                True, report["schedule"] == publication_cd.DC_SCHEDULE
            )
        )
        previous = 0
        for launch, job in enumerate(jobs):
            key = "-".join(job)
            label = session + "/" + key
            record = report["attempts"][key]
            blob = (root / key / "stdout").read_bytes()
            verify_identity(blob, record["sha256"], seen)
            raw = json.loads(blob.splitlines()[2])
            check(raw["originNs"] > previous, "launch order")
            previous = raw["originNs"]
            if label in protocol.PINS:
                log = (root / key / "stderr").read_bytes()
                verify_identity(log, protocol.PINS[label], seen)
                commits = protocol.parse(log.decode().splitlines(), raw["surfaceId"])
                trace = protocol.reconcile(commits, raw)
                trace.update(
                    label=label,
                    session=session,
                    sha256=protocol.PINS[label],
                    mode=presentation.process(raw, record, label)["cadence"][
                        "classification"
                    ],
                )
                traces.append(trace)
                save(out, f"protocol-{len(traces):02}", commits)
            if label not in history["processes"]:
                continue
            old = history["processes"][label]
            result, timeline = m524.analyze_process(raw, record, label, old)
            number = f"{len(processes) + 1:02}"
            policy = old["policy"]
            item, detail = precision.analyze(raw, timeline, result["official"])
            check(
                record["motion"]["compliance"]
                == [
                    sum(
                        10 * r["gap"] <= k * raw["frames"][0]["refreshNs"]
                        for r in detail["intervals"]
                    )
                    / item["intervals"]
                    for k in (11, 20)
                ],
                "official compliance",
            )
            save(out, number, detail)
            meta = {
                "id": number,
                "label": label,
                "session": session,
                "policy": policy,
                "group": session + "/" + policy,
                "mode": old["mode"],
                "launch": launch,
                "origin": previous,
                "sha256": record["sha256"],
                "position": "second" if launch % 2 else "first",
                "half": "early" if int(job[-1][0]) < 5 else "late",
            }

            prior.append(dict(result, **meta))
            processes.append(dict(item, **meta))
    previous = m524.summarize(prior)
    check(hashlib.sha256(encode(previous)).hexdigest() == PIN, "M5.24 identity")
    (out / "summary.json").write_bytes(encode(summarize(processes, traces, previous)))


if __name__ == "__main__":
    check(len(sys.argv) == 3 and sys.argv[1] == "replay", "usage: replay NAME")
    run(sys.argv[2])
