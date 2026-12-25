"""Describe one independently verified report in execution order."""

import json
import sys
from statistics import median

from .analysis import WINDOWS
from .matched import comparison
from .stability import MOTION


def describe(arms):
    included = [a for a in arms if a["round"]]
    medians = {
        w: median(a["phases"][w]["combinedUs"] for a in included) for w in WINDOWS
    }
    timeline = []
    for index, a in enumerate(arms):
        phases = a["phases"]
        entry = {
            "index": index,
            "block": a["round"],
            "comparison": a["comparison"],
            "role": a["role"],
            "childUsPerUpdate": {
                w: phases[w]["childUs"] / phases[w]["updates"] for w in MOTION
            },
        }
        for w in WINDOWS:
            p = phases[w]
            entry[w] = {
                k: p[k]
                for k in ("combinedUs", "childUserUs", "childSystemUs", "observerUs")
            }
            entry[w]["fromMedianUs"] = p["combinedUs"] - medians[w]
        if "intervals" in a:
            entry["intervals"] = a["intervals"]
        timeline.append(entry)
    comparisons = {}
    for name in sorted({a["comparison"] for a in included}):
        records = [a for a in included if a["comparison"] == name]
        comparisons[name] = {}
        for w in WINDOWS:
            result = comparison(records, w, name != "A/S")
            for pair in result["pairs"]:
                block = pair["block"]
                indices = [
                    a["index"]
                    for a in timeline
                    if a["block"] == block and a["comparison"] == name
                ]
                pair["adjacentIndices"] = [
                    indices[0] - 1,
                    *indices,
                    indices[1] + 1 if indices[1] + 1 < len(arms) else None,
                ]
                for i in indices:
                    pair[timeline[i]["role"]] = timeline[i][w]
                pair["contributionsUs"] = {
                    key: pair["candidate"][key] - pair["reference"][key]
                    for key in ("childUserUs", "childSystemUs", "observerUs")
                }
            comparisons[name][w] = result
    return {"medianUs": medians, "timeline": timeline, "comparisons": comparisons}


if __name__ == "__main__":
    print(json.dumps(describe(json.load(sys.stdin)["arms"]), indent=2, sort_keys=True))
