"""Offline M5.15 replay, with historical controls kept separate."""

import json
from statistics import correlation, median

import drift
import gpu
import overhead as o
from acceptance import check
from presentation import ranks

BLOCKS = sum(drift.SESSIONS, ())
OUTCOMES = ("frames", "rate", "forward", "reverse", "swap50")
PAIRS = ("BO", "SB", "FS", "FB", "FO", "SO")


def sensitivity(values, orders):
    check(
        len(values) == len(orders) == 8
        and all(sum(orders[i : i + 4]) == 2 for i in (0, 4)),
        "balance",
    )

    def split(start, stop):
        return [
            median(
                x for x, b in zip(values[start:stop], orders[start:stop]) if b == flag
            )
            for flag in (True, False)
        ]

    left, right = split(0, 8)
    sessions = [median(values[:4]), median(values[4:])]
    return {
        "blocks": values,
        "median": median(values),
        "sessions": sessions,
        "omit": [median(values[:i] + values[i + 1 :]) for i in range(8)],
        "sessionOrders": [split(0, 4), split(4, 8)],
        "leftFirst": left,
        "rightFirst": right,
        "orderReversal": left * right < 0,
        "sessionReversal": sessions[0] * sessions[1] < 0,
    }


def direction(summary):
    for sign in (1, -1):
        if (
            sum(sign * x > 0 for x in summary["blocks"]) >= 7
            and all(sign * x >= 5 for x in summary["sessions"])
            and all(sign * x > 0 for x in summary["omit"])
        ):
            return sign
    return 0


def verdict(frames, rate):
    signs = {-direction(frames), direction(rate)} - {0}
    if len(signs) > 1:
        return "conflict"
    return "worse" if 1 in signs else "better" if signs else "inconclusive"


def metrics(row):
    w = row["windows"]["measurement"]
    data = {
        k: w[k]
        for k in (
            "frames",
            "rate",
            "extra",
            "transitions",
            "uninterrupted",
            "alternating",
        )
    }
    data.update(row["startupNs"])
    for name, values in w["ns"].items():
        for p, x in zip(("50", "95", "99", "Max"), values, strict=True):
            data[name + p] = x
    if row.get("setup"):
        setup = row["setup"]
        data.update({key: setup[key] for key in drift.TIMES})
        data["setupNs"] = setup["configureNs"] + setup["initializeNs"]
        data["calibrationNs"] = setup["beforeNs"] + setup["afterNs"]
    return data


def compare(rows, left, right):
    check("".join(r["mode"] for r in rows) == "".join(BLOCKS), "schedule")
    orders = []
    pairs = []
    for i, block in enumerate(BLOCKS):
        j, k = block.index(left), block.index(right)
        orders.append(j < k)
        a, b = [metrics(rows[4 * i + p]) for p in (j, k)]
        diff = {key: a[key] - b[key] for key in a.keys() & b.keys()}
        diff["percent"] = 100 * diff["frames"] / b["frames"]
        pairs.append(diff)
    stats = {
        k: sensitivity([p[k] for p in pairs], orders)
        for k in set.intersection(*(set(p) for p in pairs))
    }
    return {
        "leftFirst": orders,
        "stats": stats,
        "outcome": verdict(stats["percent"], stats["rate"]),
    }


def spearman(rows, x, y):
    pairs = [
        (r[x], r[y]) for r in rows if r.get(x) is not None and r.get(y) is not None
    ]
    n = len(pairs)
    if n < 2:
        return {"n": n, "rho": None, "reason": "insufficient"}
    a, b = zip(*pairs)
    if min(len(set(a)), len(set(b))) == 1:
        return {"n": n, "rho": None, "reason": "constant"}
    # Ranked correlation assigns average ranks to ties.
    return {"n": n, "rho": correlation(a, b, method="ranked")}


def observations(row):
    data = metrics(row)
    for side in ("pre", "post", "delta"):

        def flatten(prefix, value):
            if isinstance(value, dict):
                for k, v in value.items():
                    flatten(prefix + "." + k, v)
            elif isinstance(value, list):
                for i, v in enumerate(value):
                    flatten(prefix + "." + str(i), v)
            elif type(value) in (float, int):
                data[prefix] = value

        for k, v in row[side].items():
            if k != "cpu" or side == "delta":
                flatten(side + "." + k, v)
    return data


def describe(rows):
    values = [observations(row) for row in rows]
    keys = set.union(*(set(v) for v in values))
    distributions = {}
    for key in keys:
        samples = [r[key] for r in values if key in r and r[key] is not None]
        if samples:
            distributions[key] = {"n": len(samples), "ranks": ranks(samples)}
    return {
        "distributions": distributions,
        "associations": {
            x: {y: spearman(values, x, y) for y in keys if y != x} for x in OUTCOMES
        },
    }


def halves(rows):
    mid = len(rows) // 2
    a, b = [list(map(observations, part)) for part in (rows[:mid], rows[mid:])]
    result = {}
    for k in set.union(*(set(v) for v in a + b)):
        samples = [[v[k] for v in part if v.get(k) is not None] for part in (a, b)]
        if all(samples):
            x, y = map(median, samples)
            result[k] = {"first": x, "second": y, "change": y - x}
    return result


def history():
    check(
        o.digest(o.HISTORY / "report.json")
        == "e46a929c619ffb05e238c40d9114c6c7eeff42e9d17d2cd7421053750e552f13",
        "M5.13 report",
    )
    gpu.run(o.HISTORY, False)
    old = json.loads((o.HISTORY / "report.json").read_text())["rows"]
    first = []
    for i, (scale, on) in enumerate(gpu.SCHEDULE):
        if scale == 1.25:
            p = o.HISTORY / f"{i}-1.25-{on}.jsonl"
            first.append(o.process(p, old[i], "F" if on else "O"))
            add_startup(first[-1], p)
    check(
        o.digest(o.BASE / "analysis.json")
        == "1682ab3e926a8b9624162cd2ae8eb79386e93adb2be628af9c2d96d7ea81de77",
        "M5.14 analysis",
    )
    root = o.BASE / "isolated"
    second = o.session(root, False)
    for i, row in enumerate(second, 1):
        add_startup(row, root / f"{i:02}-{row['mode']}.jsonl")
    retained = json.loads((o.BASE / "analysis.json").read_text())
    for rows, key in ((first, "history"), (second, "rows")):
        check(
            [{k: v for k, v in r.items() if k != "startupNs"} for r in rows]
            == retained[key],
            "historical replay",
        )
    return {"M5.13": first, "M5.14": second}


def add_startup(row, path):
    _, t, raw = map(json.loads, path.read_text().splitlines())
    row["startupNs"] = drift.startup(t, raw)


def summarize(rows):
    sessions = [rows[:16], rows[16:]]
    return {
        "blocks": BLOCKS,
        "rows": rows,
        "comparisons": {pair: compare(rows, *pair) for pair in PAIRS},
        "halves": list(map(halves, sessions)),
        "sessions": list(map(describe, sessions)),
        "combined": describe(rows),
        "modes": {
            m: describe([r for r in rows if r["mode"] == m])["distributions"]
            for m in "OBSF"
        },
    }


def replay():
    rows, idle = drift.run(False)
    result = dict(summarize(rows), history=history(), idleNs=idle)
    (drift.BASE / "analysis.json").write_text(
        json.dumps(result, sort_keys=True, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    replay()
