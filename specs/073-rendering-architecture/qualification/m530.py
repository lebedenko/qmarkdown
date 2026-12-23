"""Offline M5.30 Intel timing audit. All rational strings are exact ns."""

import re
import sys
import unittest
from fractions import Fraction

import m527_analysis as a
import m528
import m529
from m527 import HERE, ROOT, check, digest, encode, read, safe

BASE = ROOT / "build/m530"
INPUTS = (
    "history.sha256",
    "manifest.json",
    "readiness/manifest.json",
    "readiness/observations.json",
    "capture/manifest.json",
    "capture/observations.json",
    "replay/one/report.json",
    "replay/two/report.json",
)
# SHA-256 of the ordered sha256sum listing, relative to build/m529.
PIN = "5badff164c36130c29ce45294cfdb104bcc9c12e1bd8409d6970de59cf8ef86b"


def audit():
    old = m529.BASE
    inputs = {name: digest(read(old / name)) for name in INPUTS}
    listing = "".join(f"{sha}  {name}\n" for name, sha in inputs.items())
    check(digest(listing.encode()) == PIN, "historical identity")
    history = read(old / "history.sha256").decode().splitlines()
    check(len(history) == 48, "history length")
    for line in history:
        sha, name = line.split("  ", 1)
        check(digest(read(ROOT / name)) == sha, "history mismatch")
    tools = m529.verified(old)
    baseline, meta = m529.evidence(old, "readiness", tools, "native")
    raw, manifest = m529.evidence(old, "capture", tools, "native", meta["sha256"])
    check(
        m528.configuration(raw) == m528.configuration(baseline), "configuration changed"
    )
    check(timing(raw) == timing(baseline), "timing changed")
    original = a.analyze(raw)
    check(
        encode({"analysis": original, "capture": manifest})
        == read(old / "replay/one/report.json"),
        "original replay",
    )
    sources = {name: digest(read(HERE / name)) for name in ("m530.py", "test_m530.py")}
    return encode({"tools": sources, "inputs": inputs}), raw, original


def timing(raw):
    check(a.display(raw["monitors"]).get("vrr") is False, "unresolved VRR")
    cards = raw["cards"]
    target = a.controller(cards)
    check(target["minor"] == 1 and target["crtc"] == 152, "unexpected controller")
    check(
        a.association(raw["gpus"], cards, target)[0] == "different", "renderer identity"
    )
    card = next(c for c in cards if c["primary"] == [226, 1])
    check(card.get("driver") == "i915", "unsupported driver")
    connector = next(
        c
        for c in card["connectors"]
        if (c["type"], c["index"], c["state"]) == (14, 1, 1)
    )
    mode = connector["mode"]
    check(
        all(type(n) is int for n in mode)
        and mode == [2560, 1600, 1175045, 2720, 1800, 10, 0],
        "unaudited mode",
    )
    _, height, clock, width, total, _, _ = mode
    line = Fraction(width * 1_000_000, clock)
    return total * line, (total - height) * line


def inspect(row, prev, period, blank):
    original = a.inspect_read(row, prev, period)
    if row["rc"]:
        return {"original": original, "stop": original}
    stamp = row["stamp"]
    entry, exit_age = (row[k] - stamp for k in ("start", "end"))
    position = "before" if entry > 0 else "after" if exit_age < 0 else "within"
    result = {
        "original": original,
        "stop": original,
        "position": position,
        "lead": [-entry, -exit_age],
        "phase": [str(entry % period), str(exit_age % period)],
        "exitInNominalBlank": exit_age % period >= period - blank,
    }
    if original != "invalid timestamp age" or exit_age >= 0:
        return result
    # The old validator exits before checking sequence integrity for future stamps.
    issue = None
    if row["sequence"] < 0:
        issue = "counter discontinuity"
    elif prev:
        advance = row["sequence"] - prev["sequence"]
        dt = stamp - prev["stamp"]
        if not advance and dt:
            issue = "conflicting repeat"
        elif advance < 0 or advance and dt <= 0:
            issue = "counter discontinuity"
        elif advance and abs(Fraction(dt, advance) - period) > period / 10:
            issue = "implausible period"
    result["blankingCompatible"] = -exit_age <= blank
    result["margin"] = str(blank + exit_age)
    result["stop"] = issue or (
        None if -exit_age <= blank else "beyond nominal blanking"
    )
    return result


def diagnose(raw, observations):
    """Consume at most 32 observations, validating before requesting another."""
    report = {"classification": "inconclusive", "accuracy": "unresolved", "stop": None}
    try:
        period, blank = timing(raw)
    except (KeyError, ValueError, TypeError, StopIteration, IndexError) as exc:
        report["stop"] = str(exc) or "unresolved configuration"
        return report
    report.update(period=str(period), blank=str(blank))
    rows = []
    details = []
    stream = iter(observations)
    for _ in range(a.COUNT):
        try:
            row = next(stream)
        except StopIteration:
            break
        except OSError as exc:
            report["stop"] = type(exc).__name__
            break
        prev = rows[-1] if rows else None
        detail = inspect(row, prev, period, blank)
        rows.append(row)
        details.append(detail)
        if detail["stop"]:
            report["stop"] = detail["stop"]
            break
    diag = report["diagnostics"] = a.diagnostics(rows)
    for item, detail in zip(diag["reads"], details):
        item.update(detail)
        if not item["rc"]:
            item["residual"] = str(
                item["stamp"]
                - rows[0]["stamp"]
                - (item["sequence"] - rows[0]["sequence"]) * period
            )
            if item.get("advance", 0) > 0:
                item["normalized"] = str(Fraction(item["interval"], item["advance"]))
                item["skipped"] = item["advance"] - 1
    if (
        not report["stop"]
        and not raw["failure"]
        and len(rows) == a.COUNT
        and diag["distinct"] >= 2
    ):
        report["classification"] = (
            "sub-microsecond information"
            if any(diag["residues"])
            else "observed microsecond grid"
        )
    report["captureFailure"] = raw["failure"]
    return report


def prepare(root):
    safe(root)
    manifest, _, _ = audit()
    root.mkdir(parents=True, exist_ok=True)
    (root / "manifest.json").write_bytes(manifest)


def verified(root):
    safe(root)
    manifest, raw, original = audit()
    check(read(root / "manifest.json") == manifest, "prepared identity")
    return manifest, raw, original


def replay(root, name):
    check(re.fullmatch("[a-z][a-z0-9_-]{0,31}", name), "unsafe replay name")
    manifest, raw, original = verified(root)
    result = encode(
        {
            "manifest": digest(manifest),
            "original": original,
            "diagnostic": diagnose(raw, raw["reads"]),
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
        unittest.main(module="test_m530", argv=[sys.argv[0]])
    elif len(args) == 2 and args[0] == "replay":
        replay(BASE, args[1])
    else:
        raise SystemExit("prepare | selftest | replay NAME")
