"""M5.22 single-use isolated capture and offline replay."""

import argparse
import gzip
import json
import tempfile
from pathlib import Path

import drift
import onset
import onset_sources as sources
import power
import recurrence
import vulkan_analysis
import vulkan_calls as vk
from acceptance import check
from overhead import digest

BASE = vk.BASE.with_name("m522")
SUMMARY = "cdafaa088635cb2b4eea2c8b7ad0191480ed48204b440d6c453ff029f1479b1e"


def pins():
    path = drift.BASE / "isolated/manifest.json"
    check(
        digest(path)
        == "c52e52909bc5b1d4add21cb925f9e58bcc6d1b957eadfef40c709a7d8535ac57",
        "M5.15 manifest",
    )
    return json.loads(path.read_text())


def history():
    vk.run("preflight", True)
    with tempfile.TemporaryDirectory(dir=BASE.parent) as folder:
        out = Path(folder) / "history"
        onset.run(out)
        check(digest(out / "summary.json") == SUMMARY, "M5.21 findings")
        processes = json.loads((out / "summary.json").read_bytes())["processes"]
        results = []
        for i, p in enumerate(processes, 1):
            if p["group"].startswith("m520/") and p["group"].endswith("/B"):
                trace = json.loads(
                    gzip.decompress((out / f"{i:03}.json.gz").read_bytes())
                )
                recurrence.annotate(trace, trace["detail"])
                results.append(recurrence.compare(trace["gaps"])[recurrence.PRIMARY])
        check(
            len(results) == 16
            and sum(r["total"] for r in results) == 254
            and sum(r["matched"] for r in results) == 239
            and all(r["ranks"]["primary"][0] > 0 for r in results),
            "historical matching",
        )
        print(
            "Historical replay passed",
            [(r["matched"], r["ranks"]["primary"][0]) for r in results],
            flush=True,
        )
        return {p["sha256"] for p in processes}


class Supervisor(vk.BalancedLayer):
    def __init__(self, seen):
        super().__init__()
        self.seen = seen
        self.processes = []
        self.traces = []

    def inspect(self, row, path):
        sha = digest(path)
        sources.verify(path, sha, self.seen)
        super().inspect(row, path)
        _, traversal, raw = map(json.loads, path.read_bytes().splitlines())
        bounds = sources.startup.capture(traversal, raw, False)["boundariesNs"]
        detail = row["detail"]
        sources.extend(raw, path, detail)
        trace = onset.reconstruct(
            raw, sources.timeline(raw, bounds), "every", detail, False
        )
        position = len(self.processes) + 1
        matches = {}
        if row["condition"] == "B":
            recurrence.annotate(trace, detail)
            matches = recurrence.compare(trace["gaps"])
        self.processes.append(
            {
                "position": position,
                "sha256": sha,
                "matches": matches,
                "unmatched": onset.summarize(trace["gaps"]),
            }
        )
        self.traces.append(trace)


def experiment(layer, capture):
    rows, idles = drift.run(
        capture,
        base=BASE,
        sessions=power.SESSIONS,
        pins=pins(),
        inspect=layer.inspect,
        observer=layer,
    )
    data = vulkan_analysis.analyze(rows, idles, BASE / "isolated")
    comparison = data["comparison"]
    for p in layer.processes:
        p["order"] = comparison["orders"][(p["position"] - 1) // 2]
    data["decision"] = recurrence.decide(layer.processes, comparison["metrics"])
    data["processes"] = layer.processes
    return data


def capture(layer):
    BASE.mkdir()
    try:
        experiment(layer, True)
    except BaseException as exc:
        completed = len(layer.processes)
        hashes = {
            str(p.relative_to(BASE)): digest(p) for p in BASE.rglob("*") if p.is_file()
        }
        (BASE / "interrupted.json").write_bytes(
            onset.encode(
                {
                    "completed": completed,
                    "position": min(32, completed + 1),
                    "reason": repr(exc),
                    "hashes": hashes,
                }
            )
        )
        raise


def run(command, output):
    if command == "replay":
        check(not (BASE / "interrupted.json").exists(), "interrupted")
        check(
            digest(BASE / "isolated/manifest.json")
            == "cdeb13879ea9fe0ae2771a9aad96d6d03f525ee5c9b23bcb68c51bcd38bccd3b",
            "M5.22 manifest",
        )
        report = sources.BUILD / "m521/run1/summary.json"
        check(digest(report) == SUMMARY, "historical identities")
        layer = Supervisor(
            {p["sha256"] for p in json.loads(report.read_bytes())["processes"]}
        )
        data = experiment(layer, False)
        check(output and output.isalnum(), "unused output name")
        dest = BASE / output
        dest.mkdir()
        (dest / "summary.json").write_bytes(onset.encode(data))
        for i, t in enumerate(layer.traces, 1):
            (dest / f"{i:02}.json.gz").write_bytes(
                gzip.compress(onset.encode(t), compresslevel=1, mtime=0)
            )
        return
    check(not BASE.exists(), "no retries")
    layer = Supervisor(history())
    if command == "capture":
        check(Path("/dev/nvidia0").exists(), "GPU unavailable")
        capture(layer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["capture", "preflight", "replay"])
    parser.add_argument("output", nargs="?")
    args = parser.parse_args()
    run(args.command, args.output)
