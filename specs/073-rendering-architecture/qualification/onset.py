"""M5.21 offline transition windows. Indices are zero based, ranges half open."""

import gzip
import json
import sys
from collections import Counter, defaultdict
from itertools import pairwise

import onset_sources
import publication
from acceptance import check
from deadlines import cadence
from presentation import ranks

BUILD = onset_sources.BUILD
STATES = (("stable", "onset"), ("recovery", "continuation"))


def classify(gaps):
    previous = None
    length = 0
    for i, g in enumerate(gaps):
        extra = g["delta"] - 1
        check(extra >= 0, "render order")
        current = bool(extra)
        length = length + 1 if previous == current else 1
        g.update(
            extra=extra,
            kind="initial" if previous is None else STATES[previous][current],
            runLengthSoFar=length,
            window=[max(0, i - 10), min(len(gaps), i + 11)],
        )
        previous = current


def content(before, after):
    if before is None or after is None or after < before:
        return "ambiguous"
    return "advance" if after > before else "repeat"


def delivery(gui, a, b, known):
    times = [t for t, name, *_ in gui if name == "delivery"]
    check(times and all(x[0] <= y[0] for x, y in pairwise(gui)), "delivery sequence")
    cutoff = times[1] if len(times) > 1 else b["advanceNs"]
    before = [e for e in gui if e[0] < cutoff]
    after = [e for e in before if e[0] > times[0]]
    names = Counter(e[1] for e in before)
    raised = [
        y[0]
        for x, y in pairwise(after)
        if x[1] == "publication" and y[1] == "surfaceReturn" and not x[3] and y[3]
    ]
    flags = {
        "pending": gui[0][3],
        "early": bool(names["early"]),
        "explicit": bool(names["explicit"]),
        "assigned": bool(names["assigned"]),
        "prior": any(t < times[0] and n == "publication" for t, n, *_ in before),
        "repaint": any(e[1] == "publication" for e in after),
        "multiple": names["publication"] > 1,
        "raised": bool(raised),
        "beforeSubmit": any(t < a["submissionNs"] for t in raised),
        "lead50": any(a["submissionNs"] - t >= 50000 for t in raised),
        "swapLead150": any(a["swapNs"] - t >= 150000 for t in raised),
        "beforeSwap": any(t < a["swapNs"] for t in raised),
    }
    eligible = None
    if known:
        eligible = any(n == "opportunity" and v for t, n, v, _ in after)
        flags.update(
            deferred=bool(names["defer"]),
            replaced=bool(names["replace"]),
            taken=bool(names["take"]),
        )
    anchors = [a[k] for k in ("syncStartNs", "syncEndNs", "submissionNs", "swapNs")] + [
        b["advanceNs"]
    ]
    offsets = [[t - x for x in anchors] for t in times]
    outcomes = {
        "second": len(times) > 1,
        "secondBeforeSwap": len(times) > 1 and times[1] < a["swapNs"],
    }
    timing = {"firstToSync": a["syncStartNs"] - times[0]}
    if raised:
        timing["lead"] = a["submissionNs"] - raised[0]
    if len(times) > 1:
        timing["secondMinusSubmission"] = offsets[1][2]
    return {
        "eligible": eligible,
        "signals": flags,
        "outcomes": outcomes,
        "deliveries": offsets,
        "timing": timing,
    }


def join(g, events, left, right, prior):
    end = events.get(right)
    if g["phase"] == "measurement":
        check(
            end
            and end["gap"]["spacing"] == g["spacing"]
            and end["gap"]["extra"] == g["extra"],
            "gap join",
        )
    roles = [("prior", prior), ("left", left), ("right", right)]
    roles.extend((f"extra{j - left}", j) for j in range(left + 1, right))
    for role, index in roles:
        e = events.get(index)
        if not e:
            continue
        for key in ("lead", "execution", "residual", "swap"):
            g["timing"][role + "." + key] = e[key]
        if "linked" in e:
            for k, (start, end) in e["linked"].items():
                g["timing"][role + ".linked." + k] = end - start
            if role == "left" and len(g["deliveries"]) > 1:
                g["timing"]["presentEndMinusSecond"] = (
                    e["linked"]["present"][1] - g["deliveries"][1][2]
                )
        if "full" in e:
            for k, v in e["full"].items():
                g["timing"][role + "." + k] = v
        if "components" in e:
            for shift, parts in e["components"].items():
                for k, v in parts.items():
                    g["timing"][role + "." + shift + "." + k] = v


def reconstruct(raw, line, policy, detail, native):
    frames, events, gaps = line["frames"], line["events"], line["gaps"]
    known = "publication" in raw
    failures = {}
    if known:
        publication.reconstruct(
            raw, policy, checkpoint=True, native=native, failures=failures
        )
    for f in frames:
        f["painted"] = f.pop("composed")
        f["exact"] = raw["publication"]["sync"][f["serial"]][1] if known else None
    ticks = [f for f in frames if f["tick"]]
    setters = [i for i, e in enumerate(events) if e[1] == "setter"]
    check(len(setters) == len(ticks) == len(gaps) + 1, "setter coverage")
    timed = (
        {e["serial"]: e for e in detail["warmup"] + detail["events"] + detail["tail"]}
        if detail
        else {}
    )
    classify(gaps)
    for i, (a, b) in enumerate(pairwise(ticks)):
        start, stop = setters[i : i + 2]
        gui = [e for e in events[start:stop] if e[0] < b["advanceNs"]]
        g = gaps[i]
        left, right = a["serial"], b["serial"]
        check(
            right - left == g["delta"] and a["submissionNs"] < b["submissionNs"],
            "submission order",
        )
        g.update(
            delivery(gui, a, b, known),
            renders=[left, right],
            gui=[start, start + len(gui)],
            spacing=b["submissionNs"] - a["submissionNs"],
        )
        for x in g["intervening"]:
            j = x["serial"]
            x["content"] = content(frames[j - 1]["exact"], frames[j]["exact"])
        if detail:
            join(g, timed, left, right, ticks[i - 1]["serial"] if i else None)
    check(
        sum(g["extra"] for g in gaps)
        == ticks[-1]["serial"] - ticks[0]["serial"] - len(gaps),
        "extra coverage",
    )
    return {
        "frames": frames,
        "events": events,
        "gaps": gaps,
        "failures": failures,
        "bounds": line["boundariesNs"],
    }


def measures(rows):
    hits = Counter()
    timing = defaultdict(list)
    for g in rows:
        hits.update(g["signals"])
        hits.update(g["outcomes"])
        for key, value in g["timing"].items():
            timing[key].append(value)
    return {
        "count": len(rows),
        "hits": hits,
        "content": Counter(x["content"] for g in rows for x in g["intervening"]),
        "ranks": {k: ranks(v) for k, v in timing.items()},
        "samples": {k: len(v) for k, v in timing.items()},
    }


def metrics(m):
    return {
        **{k: v / m["count"] for k, v in m["hits"].items()},
        **{k: v[0] for k, v in m["ranks"].items()},
    }


def summarize(gaps):
    groups = defaultdict(list)
    for g in gaps:
        groups[g["phase"], g["kind"], g["eligible"]].append(g)
    result = {}
    for (phase, kind, eligible), rows in groups.items():
        item = measures(rows)
        if kind in ("onset", "continuation"):
            reference = "stable" if kind == "onset" else "recovery"
            peers = groups.get((phase, reference, eligible), [])
            item["controls"] = len(peers)
            a, b = metrics(item), metrics(measures(peers))
            # Evaluate the same threshold in cases and controls. Strictly
            # greater keeps a tie with the ordinary median out of both counts.
            item["aboveControlMedian"] = {
                k: [
                    sum(g["timing"].get(k, threshold) > threshold for g in cohort)
                    for cohort in (rows, peers)
                ]
                for k, threshold in b.items()
                if k in item["ranks"]
            }
            item["delta"] = {k: a[k] - b[k] for k in a.keys() & b.keys()}
        result[f"{phase}/{kind}/{eligible}"] = item
    return result


def aggregate(processes):
    groups = defaultdict(list)
    for p in processes:
        for stratum, m in p["strata"].items():
            for key, value in {
                **metrics(m),
                **{"delta." + k: v for k, v in m.get("delta", {}).items()},
            }.items():
                groups[p["group"] + "/" + stratum, key].append(value)
    result = defaultdict(dict)
    for (group, key), values in groups.items():
        omissions = (
            [ranks(values[:i] + values[i + 1 :])[0] for i in range(len(values))]
            if len(values) > 1
            else []
        )
        result[group][key] = {
            "n": len(values),
            "median": ranks(values)[0],
            "positive": sum(x > 0 for x in values),
            "omissionRange": [min(omissions), max(omissions)] if omissions else None,
        }
    return result


def differences(sessions):
    """B minus A or D minus C, only for strata observed in both arms."""
    result = {}
    for name, rows in sessions.items():
        arm = "B" if "/B/" in name else "D" if "/D/" in name else None
        if arm is None:
            continue
        reference = sessions.get(
            name.replace("/" + arm + "/", "/A/" if arm == "B" else "/C/")
        )
        if reference:
            result[name] = {
                k: v["median"] - reference[k]["median"]
                for k, v in rows.items()
                if k in reference
            }
    return result


def encode(data):
    return (
        json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"
    ).encode()


def run(output):
    output.mkdir(parents=True, exist_ok=False)
    processes = []
    for (
        group,
        path,
        digest,
        raw,
        line,
        policy,
        detail,
        native,
    ) in onset_sources.sources():
        trace = reconstruct(raw, line, policy, detail, native is not None)
        gaps = trace["gaps"]
        record = {
            "path": str(path.relative_to(BUILD)),
            "sha256": digest,
            "group": group,
            "native": native,
            "cadence": cadence(gaps),
            "strata": summarize(gaps),
        }
        if detail:
            record["pricing"] = {
                name: {k: w["change"][k] for k in ("extraCost", "durationCost")}
                for name, w in (
                    ("final100", detail["bins"][-1]),
                    ("quarter", detail["quarter"]),
                )
            }
        processes.append(record)
        (output / f"{len(processes):03}.json.gz").write_bytes(
            gzip.compress(encode(dict(trace, detail=detail)), compresslevel=1, mtime=0)
        )
    check(
        Counter(p["group"].split("/")[0] for p in processes)
        == {
            "m515": 8,
            "m516": 8,
            "m517": 32,
            "m520": 32,
            "reader-01": 10,
            "publication-01": 20,
            "publication-02": 20,
        },
        "process coverage",
    )
    sessions = aggregate(processes)
    (output / "summary.json").write_bytes(
        encode(
            {
                "processes": processes,
                "sessions": sessions,
                "contrasts": differences(sessions),
                "pins": onset_sources.PINS,
            }
        )
    )


if __name__ == "__main__":
    check(sys.argv[1].isalnum(), "output name")
    run(BUILD / "m521" / sys.argv[1])
