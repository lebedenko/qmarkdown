"""Summarize the isolated syscall diagnostic, separate from M5.48 acceptance."""

import json
import sys
from statistics import median


def summarize(lines):
    rows = [tuple(map(int, line.split())) for line in lines]
    if len(rows) != 20:
        raise ValueError("incomplete fixture")
    pairs = []
    for index, (first, second) in enumerate(zip(rows[::2], rows[1::2], strict=True)):
        if [first[0], second[0]] != [index % 2, 1 - index % 2]:
            raise ValueError("fixture order")
        pair = {}
        for traced, calls, ns, user, system, parent_user, parent_system in (
            first,
            second,
        ):
            cpu = user + system + parent_user + parent_system
            if (
                calls != traced * 1536
                or min(ns, cpu) <= 0
                or min(user, system, parent_user, parent_system) < 0
            ):
                raise ValueError("fixture coverage or time")
            pair[traced] = {"elapsedMs": ns / 1e6, "cpuMs": cpu / 1000}
        pairs.append(pair)
    report = {}
    for metric in ("elapsedMs", "cpuMs"):
        baseline = [pair[0][metric] for pair in pairs]
        observed = [pair[1][metric] for pair in pairs]
        ratios = [b / a for a, b in zip(baseline, observed, strict=True)]
        report[metric] = {
            "baselineMedian": median(baseline),
            "observedMedian": median(observed),
            "pairedRatioMedian": median(ratios),
            "pairedRatioMin": min(ratios),
            "pairedRatioMax": max(ratios),
        }
    return report


if __name__ == "__main__":
    print(json.dumps(summarize(sys.stdin), indent=2))
