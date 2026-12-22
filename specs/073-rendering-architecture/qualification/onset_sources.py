"""Read-only replay of the M5.21 cohorts."""

import json

import diagnose
import drift
import overhead
import power
import power_analysis
import residual
import startup
import vulkan_analysis
import vulkan_calls as vk
import vulkan_trace
from acceptance import check
from presentation import correlate_presentations
from updates import timeline

BUILD = residual.BASE.parent
PINS = {
    "m518/analysis.json": "7943bbb8c24446cc37c957be266f5e57724d178d36e5b9fc2d086908041fe49e",
    "m520/analysis.json": "c552624daab14e1e61b27f4bde09c636fe8f6dd60667a1826e5e250e21ddbb10",
    "m520/isolated/manifest.json": "dd4c555c073afa7338a9b5eab051fa74dc93f6888d4e45afc9d41b180c6c85cb",
    "m52/reader-01/report.json": "c7797ba22f3f88b52544eb75680a50800962adbb1595ee3ad6ae60ec3c1ca40a",
    "m52/publication-01/report.json": "a38c8ffd0d9c698f91b622ed842790ece487081f212aaa032d6db41debf32ffb",
    "m52/publication-02/report.json": "8a0935b54a07c4fa02da8478b5dfac82407920b188def3cac1bd441e4883ffdd",
    "m512/comparison-1.json": "82db158e5e0728f873e7b6186f3838555dd0a7b28a70178521556754e81d39e8",
    "m510/final_a.json": "d47b84dded7713be4774ce460db4a0851a37aa5d4468974eeecc5e9ca3f66777",
}


def verify(path, expected, seen):
    digest = overhead.digest(path)
    check(digest == expected, f"changed evidence {path}")
    check(digest not in seen, "duplicate process")
    seen.add(digest)


def calibrated():
    historical = residual.replay()
    check(
        vk.encode(historical).encode()
        == (residual.BASE / "analysis.json").read_bytes(),
        "M5.18 replay",
    )
    layer = vk.BalancedLayer()
    rows, idles = drift.run(
        False,
        base=vk.BALANCED,
        sessions=power.SESSIONS,
        pins=json.loads((drift.BASE / "isolated/manifest.json").read_text()),
        inspect=layer.inspect,
        observer=layer,
    )
    current = vulkan_analysis.analyze(rows, idles, vk.BALANCED / "isolated")
    check(
        vk.encode(current).encode() == (vk.BALANCED / "analysis.json").read_bytes(),
        "M5.20 replay",
    )
    for d in historical["rows"] + current["details"]:
        group = d["group"]
        base = group[:4] if group.startswith("m") else "m520"
        arm = group if base == "m520" else (group[4:] or "F")
        size = 8 if base == "m516" else 16
        session, index = divmod(d.get("position", d["index"]) - 1, size)
        path = (
            BUILD / base / "isolated" / str(session + 1) / f"{index + 1:02}-{arm}.jsonl"
        )
        yield path, f"{base}/{session + 1}/{arm}", d


def extend(raw, path, detail):
    """Keep measured intersections intact. Add warmup and exact linked call offsets."""
    start, events = power_analysis.timeline(raw)
    check(start == detail["start"], "calibration origin")
    measured = iter(detail["events"])
    links = None
    if detail["group"] == "B":
        calls = vulkan_trace.decode(
            json.loads(path.with_suffix(".calls.json").read_text())
        )
        links = vulkan_trace.associate(calls, events)
        timed = sorted(
            (c for c in calls if c.name in vulkan_trace.CATEGORY), key=lambda c: c.start
        )
    detail["warmup"] = []
    detail["tail"] = []
    for i, e in enumerate(events):
        if e["phase"] == "measurement":
            saved = next(measured)
            check(
                saved["at"] == e["at"] and saved.get("calls") == e.get("calls"),
                "measured association",
            )
            e = saved
        elif e["phase"] in ("warmup", "settlement"):
            residual.split(e)
            if links:
                tid = links[i]["submit"].tid
                near = [
                    c
                    for c in timed
                    if c.end > e["markers"][1] - detail["error"]
                    and c.start < e["at"] + e["swap"]
                ]
                e["components"] = vulkan_analysis.account(e, near, tid, detail["error"])
            detail["warmup" if e["phase"] == "warmup" else "tail"].append(e)
        else:
            continue
        e["serial"] = i
        if links:
            e["linked"] = {
                k: [c.start - e["at"], c.end - e["at"]]
                for k, c in links[i].items()
                if isinstance(c, vulkan_trace.Call)
            }
    check(next(measured, None) is None, "measured coverage")


def sources():
    seen = set()
    for name, digest in PINS.items():
        verify(BUILD / name, digest, seen)
    for path, group, d in calibrated():
        manifest = json.loads((path.parents[1] / "manifest.json").read_text())
        digest = manifest["hashes"][str(path.relative_to(path.parents[1]))]
        verify(path, digest, seen)
        _, traversal, raw = map(json.loads, path.read_bytes().splitlines())
        bounds = startup.capture(traversal, raw, False)["boundariesNs"]
        extend(raw, path, d)
        yield group, path, digest, raw, timeline(raw, bounds), "every", d, None

    reader = json.loads((BUILD / "m510/final_a.json").read_text())["processes"]
    sessions = json.loads((BUILD / "m512/comparison-1.json").read_text())["sessions"]
    for session in ("reader-01", *sessions):
        root = diagnose.OUTPUT / session
        report = diagnose.replay(root)
        for key, record in sorted(report["attempts"].items()):
            stage, policy = key.split("-A-")[1].split("-", 1)
            arm = "C" if policy == "every" else "D"
            if not stage.isdigit() or (session == "reader-01" and arm == "D"):
                continue
            path = root / key / "stdout"
            verify(path, record["sha256"], seen)
            raw = json.loads(path.read_bytes().splitlines()[2])
            line = timeline(raw, record["startup"]["boundariesNs"])
            data = correlate_presentations(raw, line, key)
            expected = (
                reader[session + "/" + key]
                if session == "reader-01"
                else sessions[session]["pairs"][session + "/" + stage][arm]
            )
            check(
                data["cadence"] == expected["cadence"] and not data["feedback"],
                "native cadence",
            )
            native = {
                "cadence": data["cadence"],
                "misses": [r["index"] for r in data["intervals"] if not r["withinTwo"]],
            }
            yield (
                session + "/" + arm,
                path,
                record["sha256"],
                raw,
                line,
                policy,
                None,
                native,
            )
