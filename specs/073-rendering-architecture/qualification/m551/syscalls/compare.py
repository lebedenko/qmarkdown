"""Compare complete balanced triples. No native qualification decisions."""

import json
import sys
from statistics import median

ORDER = ("012", "120", "201", "210", "021", "102")
MODES = ("baseline", "full", "selective")


def summarize(lines):
    rows = [tuple(map(int, line.split())) for line in lines]
    if len(rows) != 72:
        raise ValueError("expected 24 triples")
    groups = {"mapping": [], "mixed": []}
    for start in range(0, len(rows), 3):
        block, workload = divmod(start // 3, 2)
        extra = (block + workload) % 2 * 24
        triple = {}
        for expected, row in zip(
            ORDER[block % 6], rows[start : start + 3], strict=True
        ):
            count, other, stops, mode, calls, ns, *usage = row
            if mode != int(expected) or count != extra:
                raise ValueError("wrong mode or workload order")
            mappings = 1536 if mode else 0
            unrelated = extra * 256 if mode == 1 else 0
            expected_stops = 2 * (mappings + unrelated) + (mode == 1)
            if (calls, other, stops) != (mappings, unrelated, expected_stops):
                raise ValueError("incomplete or unexpected stops")
            if len(usage) != 4 or min(usage) < 0 or ns <= 0 or sum(usage) <= 0:
                raise ValueError("invalid timing")
            triple[MODES[mode]] = {"elapsedMs": ns / 1e6, "cpuMs": sum(usage) / 1000}
        groups["mixed" if extra else "mapping"].append(triple)
    return {
        name: {metric: compare(group, metric) for metric in ("elapsedMs", "cpuMs")}
        for name, group in groups.items()
    }


def compare(group, metric):
    result = {mode: median(t[mode][metric] for t in group) for mode in MODES}
    for mode in ("baseline", "full"):
        ratios = [t["selective"][metric] / t[mode][metric] for t in group]
        result["selective/" + mode] = {
            "median": median(ratios),
            "min": min(ratios),
            "max": max(ratios),
            "faster": sum(r < 1 for r in ratios),
        }
    return result


if __name__ == "__main__":
    print(json.dumps(summarize(sys.stdin), indent=2))
