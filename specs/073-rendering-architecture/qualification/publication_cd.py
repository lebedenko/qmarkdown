"""M5.11 supervised C/D comparison on the pinned publication build."""

import json
from collections import Counter, defaultdict

import reader_ac as ac
from acceptance import check
from prepare_publication import BASE

SCHEDULE = "publication-cd-v1"
DC_SCHEDULE = "publication-dc-v1"
POLICY = {"C": "every", "D": "coalesced"}
BINARIES = {
    "m511/6.12.0/pacing-driver/viewer": "f8b33cfbe45e6c51928d9756b47561a5fcaea4e1de1f4d95461c6ebb6e95ddd8",
    "m511/6.12.0/src/QMarkdown/libQMarkdown.so": "57d0f1ad18439c01407c314bc9123c40a5134a40b7ae59bd5875ea457f8a91e1",
    "qt-6.12.0/lib/libQt6Core.so": "26341368e3f2017ab9e33a3faa8806ae87fd59f2f8491f4c5aa7e8c1053b8a05",
}


def build():
    ac.build(BASE, BINARIES, {"M511_PUBLICATION"})


def jobs(native, reverse=False):
    return ac.jobs(native, {k: POLICY[k] for k in "DC"} if reverse else POLICY)


def origin(path, previous):
    value = json.loads((path / "stdout").read_text().splitlines()[2])["originNs"]
    check(type(value) is int and value > previous, "publication launch order")
    return value


def evidence(t, raw, variant, scale, result, native):
    from cadence_analysis import transitions
    from publication import reconstruct
    from updates import timeline

    projected, counts, delays = reconstruct(
        raw, variant, checkpoint=True, native=native
    )
    reader = ac.evidence(t, projected, variant, scale, publications=counts)
    line = timeline(raw, result["startup"]["boundariesNs"])
    for frame in line["frames"]:
        if frame["tick"]:
            start, end = frame["eventRange"]
            names = Counter(e[1] for e in line["events"][start:end])
            check(
                names["layout"] == names["early"] == int(bool(names["scroll"])),
                "motion tick work",
            )
    if native:
        check(
            all(e[2] in (0, 5) for e in line["events"] if e[1] == "delayMs"),
            "publication interval",
        )
        check_feedback(raw, line, variant)
    transitions(line)
    result.update(reader=reader, publications=counts, delayNs=delays)


def check_feedback(raw, line, variant):
    from presentation import correlate_presentations

    check(
        all(
            type(f.get("refreshNs")) is int
            and f["refreshNs"] > 0
            and round(1_000_000_000 / f["refreshNs"], 3) == 240.001
            for f in [raw["first"], *raw["frames"]]
        ),
        "missing or invalid refresh",
    )
    data = correlate_presentations(raw, line, variant)
    check(
        not data["feedback"]
        and all(r["category"] != "ambiguous" for r in data["intervals"]),
        "invalid presentation",
    )


def summarize(runs):
    from presentation import comparison_summary, ranks

    counts = Counter()
    delays = []
    rows = []
    for run in runs:
        counts.update(run["counts"])
        delays.extend(run["delayNs"])
        rows.extend(run["intervals"])
    changed = counts["changedTicks"]
    return {
        "status": Counter(r["status"] for r in runs),
        "cadence": Counter(r["cadence"]["classification"] for r in runs),
        "counts": counts,
        "perChangedTick": {
            k: counts[k] / changed for k in ("secondDelivery", "extraRenders")
        },
        "delayNs": dict(zip(("median", "p95", "p99", "max"), ranks(delays)))
        if delays
        else None,
        "presentation": comparison_summary(rows),
        "skippedRefreshes": sum(r["step"] - 1 for r in rows),
        "misses": {k: sum(not r[k] for r in rows) for k in ("withinFast", "withinTwo")},
    }


def measurement(path, record):
    from cadence_analysis import transitions
    from presentation import correlate_presentations
    from updates import timeline

    raw = json.loads((path / "stdout").read_text().splitlines()[2])

    line = timeline(raw, record["startup"]["boundariesNs"])
    trace = transitions(line)
    data = correlate_presentations(raw, line, path.name)
    for row in data["intervals"]:
        row["metrics"]["submissionExcess"] = (
            row["metrics"]["interval"] - data["frames"][row["index"]]["period"]
        )
    motion = record["reader"]["motion"]
    counts = Counter(
        {
            k: motion["events"].get(k, 0)
            for k in ("layout", "early", "assigned", "suppressed")
        }
    )
    counts.update(record.get("publications", {}))
    counts["changedTicks"] = motion["changedTicks"]
    counts["extraRenders"] = sum(g["delta"] - 1 for g in line["gaps"])
    for group in trace["counts"].values():
        counts["secondDelivery"] += group["secondDelivery"]
        # Reconstruction proves every D opportunity immediately defers or replaces.
        if record["reader"]["variant"] == "coalesced":
            counts["deferredBeforeSecond"] += group["eligibleBeforeSecond"]
    return {
        "counts": counts,
        "delayNs": record.get("delayNs", []),
        "status": record["status"],
        "cadence": data["cadence"],
        "transitions": trace,
        "intervals": data["intervals"],
        "work": record["reader"]["work"],
        "traversal": record["reader"]["traversal"],
    }


def analysis(root, report):
    from diagnose import replay

    check(
        report.get("schedule") == SCHEDULE and report["status"] == "complete",
        "publication session",
    )
    sessions = [(root, report)]
    if report["native"]:
        history = root.parent / "reader-01"
        prior = replay(history)
        check(
            prior.get("schedule") == "reader-ac-v1" and prior["native"],
            "historical reader session",
        )
        sessions.append((history, prior))
    processes = {}
    groups = defaultdict(list)
    pairs = defaultdict(dict)
    for path, session in sessions:
        for key, record in session["attempts"].items():
            stage, _, policy = key.split("-A-")[1].partition("-")
            historical = path != root
            if not stage.isdigit() or (historical and policy != "every"):
                continue
            label = path.name + "/" + key
            group = "historical-C" if historical else policy
            if not session["native"]:
                group += "/" + stage
            run = measurement(path / key, record)
            groups[group].append(run)
            groups[group + "/" + run["cadence"]["classification"]].append(run)
            stats = summarize([run])
            processes[label] = {**run, "summary": stats}
            if not historical:
                pairs[stage][policy] = stats
    check(
        len(pairs) == (10 if report["native"] else 2)
        and all(set(p) == set(POLICY.values()) for p in pairs.values()),
        "incomplete pairs",
    )
    return {
        "processes": processes,
        "pairs": pairs,
        "groups": {k: summarize(v) for k, v in groups.items()},
    }
