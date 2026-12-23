"""M5.31 one-shot Intel timing supervisor and offline evidence replay."""

import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import ExitStack
from fractions import Fraction

import m527
import m527_analysis as a
import m528
import m529
import m530
from m527 import HERE, ROOT, check, digest, encode, read, safe

BASE = ROOT / "build/m531"
KERNEL = "7.3.9-arch1-1"
LIMIT = 30
PREPARED = "e476a368127eb903aac023dcdf8ce1b8e2aa04605ef7e89c6d85c9198bcdd27c"
REPORT = "c0245323664cfd23138157b00be83a646a9bb3e18fd0838eb6862688f4d68330"


def identity():
    manifest, _, _ = m530.verified(m530.BASE)
    check(digest(manifest) == PREPARED, "M5.30 manifest")
    for name in ("one", "two"):
        check(
            digest(read(m530.BASE / "replay" / name / "report.json")) == REPORT,
            "M5.30 replay",
        )
    return {
        "tools": {n: digest(read(HERE / n)) for n in ("m531.py", "test_m531.py")},
        "m529": m529.verified(m529.BASE),
        "inputs": json.loads(manifest),
        "m530": PREPARED,
        "report": REPORT,
    }


def prepare(root):
    safe(root)
    tools = identity()
    root.mkdir(parents=True, exist_ok=True)
    check(not (root / "capture").exists(), "reserved evidence")
    with tempfile.TemporaryDirectory(dir=root) as temp:
        path = root / temp / "manifest.json"
        path.write_bytes(encode(tools))
        path.replace(root / "manifest.json")


def verified(root):
    safe(root)
    tools = identity()
    check(read(root / "manifest.json") == encode(tools), "prepared identity")
    baseline, meta = m529.evidence(m529.BASE, "readiness", tools["m529"], "native")
    return tools, baseline, meta["sha256"]


def configuration(raw, baseline, mock):
    check(raw["kernel"] == KERNEL, "kernel mismatch")
    bounds = m530.timing(raw)
    expected = m528.configuration(baseline)
    if mock:
        # The hybrid test server sends /dev/null and /dev/zero.
        expected["devices"] = [[1, 3], [1, 5]]
    else:
        check(
            raw["descriptors"] == baseline["descriptors"],
            "descriptor provenance changed",
        )
        check(raw["nodes"] == baseline["nodes"], "node inventory changed")
    check(m528.configuration(raw) == expected, "configuration changed")
    return bounds


def inspect(row, prev, period, blank):
    detail = m530.inspect(row, prev, period, blank)
    # The inherited historical validator divides intervals as floats.
    if prev and detail["stop"] in (None, "implausible period"):
        advance = row["sequence"] - prev["sequence"]
        if advance > 0:
            interval = Fraction(row["stamp"] - prev["stamp"], advance)
            detail["stop"] = (
                "implausible period" if abs(interval - period) > period / 10 else None
            )
    return detail


def observe(raw, fixture, baseline):
    mock = fixture is not None
    raw["kernel"] = fixture["kernel"] if mock else os.uname().release
    check(raw["kernel"] == KERNEL, "kernel mismatch")
    raw["monitors"] = fixture["monitors"] if mock else m528.monitors(raw)
    check(a.display(raw["monitors"]).get("vrr") is False, "unresolved VRR")
    with ExitStack() as stack:
        fds = m528.descriptors(m529.BASE, raw, fixture, stack)
        m529.validate_transfer(raw, "test-client" if mock else "courier")
        probe = m529.BASE / ("mock" if mock else "probe")
        proc, log = stack.enter_context(m528.child(raw, [probe], True, pass_fds=fds))

        def send(value):
            proc.stdin.write(encode(value))
            proc.stdin.flush()

        def receive():
            line = proc.stdout.readline()
            log["stdout"] += line.decode(errors="replace")
            check(line, "unexpected helper exit")
            value = json.loads(line)
            if isinstance(value, dict) and "error" in value:
                raise ValueError(value["error"])
            return value

        send({"cards": fixture["cards"]} if mock else fds)
        inventory = receive()
        while "node" in inventory or "card" in inventory:
            key = "node" if "node" in inventory else "card"
            raw[key + "s"].append(inventory[key])
            inventory = receive()
        if mock:
            raw["cards"] = inventory["cards"]
        else:
            check(inventory == {"complete": True}, "incomplete inventory")
            check(
                sorted(c["primary"] for c in raw["cards"])
                == sorted(d["device"] for d in raw["descriptors"]),
                "descriptor inventory mismatch",
            )
        check(len(fds) == len(raw["cards"]), "descriptor count")
        target = raw["controller"] = a.controller(raw["cards"])
        send({**target, "gpus": fixture["gpus"]} if mock else target)
        raw["gpus"] = receive()
        raw["association"], raw["timing"] = a.association(
            raw["gpus"], raw["cards"], target
        )
        bounds = configuration(raw, baseline, mock)
        previous = None
        for i in range(a.COUNT):
            send(i)
            if mock:
                send({**target, **fixture["reads"][i]})
            row = receive()
            raw["reads"].append(row)
            issue = inspect(row, previous, *bounds)["stop"]
            check(not issue, issue)
            previous = row
        check(proc.wait() == 0, "probe failed")


def execute(root, fixture=None):
    tools, baseline, parent = verified(root)
    kind = "native" if fixture is None else "synthetic"
    check((root == BASE) == (kind == "native"), "reservation kind")
    folder = root / "capture"
    folder.mkdir(mode=0o700)
    raw = {
        "_folder": folder,
        "nodes": [],
        "cards": [],
        "descriptors": [],
        "reads": [],
        "processes": {},
        "failure": None,
    }
    start = time.monotonic_ns()
    handlers = {
        s: signal.signal(s, m527.stop)
        for s in (signal.SIGALRM, signal.SIGINT, signal.SIGTERM)
    }
    try:
        signal.setitimer(signal.ITIMER_REAL, LIMIT)
        observe(raw, fixture, baseline)
    except (
        OSError,
        ValueError,
        LookupError,
        TypeError,
        StopIteration,
        subprocess.SubprocessError,
    ) as exc:
        raw["failure"] = str(exc) or type(exc).__name__
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        raw.pop("_folder")
        raw["elapsed"] = time.monotonic_ns() - start
        if raw["elapsed"] >= LIMIT * 10**9:
            raw["failure"] = "timeout"
        blob = encode(raw)
        (folder / "observations.json").write_bytes(blob)
        (folder / "manifest.json").write_bytes(
            encode(
                {
                    "phase": "capture",
                    "tools": tools,
                    "kind": kind,
                    "sha256": digest(blob),
                    "readiness": parent,
                }
            )
        )
        for s, handler in handlers.items():
            signal.signal(s, handler)
    return raw


def analyze(raw, baseline, mock):
    rows = raw["reads"]
    check(
        len(rows) <= a.COUNT and (raw["failure"] or len(rows) == a.COUNT),
        "capture status",
    )
    # Reuse the original targets and unresolved questions without applying
    # the old early-stop rule to the extended series.
    reference = a.analyze(dict(baseline, failure="unsampled"))
    result = {key: reference[key] for key in ("history", "targets", "unresolved")}
    counts = {"before": 0, "within": 0, "after": 0}
    result.update(
        classification="inconclusive",
        positions=counts,
        originalStop=None,
        stop=raw["failure"],
    )
    if not rows:
        return result
    period, blank = configuration(raw, baseline, mock)
    result.update(period=str(period), blank=str(blank))
    details = []
    previous = None
    issue = None
    for index, row in enumerate(rows, 1):
        check(not issue, "read after termination")
        try:
            detail = inspect(row, previous, period, blank)
        except ValueError as exc:
            check(
                index == len(rows) and raw["failure"] == str(exc), "invalid termination"
            )
            result["invalidRead"] = index
            break
        issue = detail["stop"]
        if detail["original"] and not result["originalStop"]:
            result["originalStop"] = {"read": index, "reason": detail["original"]}
        if not row["rc"]:
            counts[detail["position"]] += 1
            detail["margin"] = str(blank + row["end"] - row["stamp"])
            detail["residual"] = str(
                row["stamp"]
                - rows[0]["stamp"]
                - (row["sequence"] - rows[0]["sequence"]) * period
            )
        details.append(detail)
        previous = row
    check(
        not issue or raw["failure"] in (issue, "timeout", "cancelled"),
        "termination mismatch",
    )
    diag = result["diagnostics"] = a.diagnostics(rows[: len(details)])
    for item, detail in zip(diag["reads"], details, strict=True):
        item.update(detail)
        if item.get("advance", 0) > 0:
            item["normalized"] = str(Fraction(item["interval"], item["advance"]))
            item["skipped"] = item["advance"] - 1
    if issue in ("counter discontinuity", "conflicting repeat", "implausible period"):
        result["classification"] = "integrity investigation required"
    elif not raw["failure"] and diag["distinct"] >= 2:
        result["classification"] = (
            "sub-microsecond numerical information"
            if any(diag["residues"])
            else "observed microsecond grid"
        )
    return result


def replay(root, name, kind="native"):
    check(name in ("one", "two"), "replay name")
    tools, baseline, parent = verified(root)
    raw, manifest = m529.evidence(root, "capture", tools, kind, parent)
    result = encode(
        {
            "capture": manifest,
            "observations": raw,
            "analysis": analyze(raw, baseline, kind == "synthetic"),
        }
    )
    dest = root / "replay" / name
    safe(dest)
    dest.mkdir(parents=True)
    (dest / "report.json").write_bytes(result)
    return result


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["prepare"]:
        prepare(BASE)
    elif args == ["selftest"]:
        verified(BASE)
        unittest.main(module="test_m531", argv=[sys.argv[0]])
    elif args == ["preflight"]:
        raw = execute(BASE)
        if raw["failure"]:
            raise SystemExit(raw["failure"])
    elif len(args) == 2 and args[0] == "replay":
        replay(BASE, args[1])
    else:
        raise SystemExit("prepare | selftest | preflight | replay one|two")
