"""M5.27 observations and offline classification. Times are monotonic ns."""

import errno
import math
from collections import Counter

from acceptance import check

EXTENSIONS = (
    "VK_GOOGLE_display_timing",
    "VK_EXT_present_timing",
    "VK_KHR_calibrated_timestamps",
    "VK_EXT_calibrated_timestamps",
    "VK_KHR_present_id",
    "VK_KHR_present_wait",
    "VK_KHR_present_id2",
    "VK_KHR_present_wait2",
    "VK_EXT_physical_device_drm",
)
RENDERER = "NVIDIA GeForce RTX 4080 Laptop GPU"
STEP = 5_000_000
COUNT = 32
UNSUPPORTED = {errno.ENOTTY, errno.EOPNOTSUPP, errno.ENOSYS}


def display(monitors):
    focused = [m for m in monitors if m["focused"]]
    check(len(focused) == 1, "ambiguous focus")
    m = focused[0]
    check(
        m["name"] == "eDP-1"
        and (m["width"], m["height"], m["scale"]) == (2560, 1600, 1.25)
        and round(m["refreshRate"], 3) == 240.001,
        "reference display mismatch",
    )
    return m


def controller(cards):
    nodes = [tuple(c[k]) for c in cards for k in ("primary", "render") if k in c]
    check(len(nodes) == len(set(nodes)), "duplicate node")
    paths = []
    for card in cards:
        connectors = card["connectors"]
        check(
            len({c["id"] for c in connectors}) == len(connectors), "duplicate connector"
        )
        for c in connectors:
            if (c["type"], c["index"], c["state"]) == (14, 1, 1):
                paths.append((card, c))
    check(len(paths) == 1, "missing or ambiguous eDP-1")
    card, c = paths[0]
    check(c["encoder"] and c.get("crtc") and c["active"], "inactive eDP-1")
    w, h, khz, x, y, flags, scan = c["mode"]
    check(
        (w, h) == (2560, 1600)
        and min(khz, x, y) > 0
        and not flags & (16 | 32)
        and scan <= 1,
        "invalid mode",
    )
    hz = khz * 1000 / (x * y)
    check(round(hz, 3) == 240.001, "mode refresh mismatch")
    check(card["monotonic"] == 1, "unresolved clock")
    return {"minor": card["primary"][1], "crtc": c["crtc"], "period": 1e9 / hz}


def association(gpus, cards, target):
    matches = [g for g in gpus if g["name"] == RENDERER and g["vendor"] == 0x10DE]
    check(len(matches) == 1, "missing or ambiguous renderer")
    gpu = matches[0]
    owners = []
    for key in ("primary", "render"):
        if key in gpu:
            check(EXTENSIONS[-1] in gpu["extensions"], "unadvertised DRM properties")
            found = [c for c in cards if c.get(key) == gpu[key]]
            check(len(found) == 1, "unmapped renderer node")
            owners.append(found[0]["primary"][1])
    check(len(set(owners)) <= 1, "conflicting renderer nodes")
    return (
        "unknown"
        if not owners
        else "same"
        if owners[0] == target["minor"]
        else "different",
        any(e in gpu["extensions"] for e in EXTENSIONS[:2]),
    )


def inspect_read(r, prev, period):
    fields = {
        "deadline",
        "start",
        "end",
        "duration",
        "rc",
        "errno",
        "active",
        "stamp",
        "sequence",
    }
    check(r.keys() == fields and all(type(v) is int for v in r.values()), "read schema")
    check(
        0 < r["deadline"] <= r["start"] <= r["end"]
        and r["duration"] == r["end"] - r["start"],
        "invalid bracket",
    )
    if prev:
        check(
            r["deadline"] == prev["deadline"] + STEP and r["start"] >= prev["end"],
            "schedule discontinuity",
        )
    if r["rc"]:
        check(r["rc"] == -1 and r["errno"] > 0, "invalid result")
        return (
            "unsupported" if r["errno"] in UNSUPPORTED else f"ioctl errno {r['errno']}"
        )
    if r["errno"] or r["active"] != 1:
        return "invalid active state"
    if r["end"] >= r["deadline"] + STEP:
        return "missed deadline"
    if not (0 < r["stamp"] <= r["end"] and r["start"] - r["stamp"] <= 2 * period):
        return "invalid timestamp age"
    if r["sequence"] < 0:
        return "counter discontinuity"
    if prev:
        distance = r["sequence"] - prev["sequence"]
        dt = r["stamp"] - prev["stamp"]
        if not distance and dt:
            return "conflicting repeat"
        if distance < 0 or distance and dt <= 0:
            return "counter discontinuity"
        if distance and abs(dt / distance - period) > period / 10:
            return "implausible period"
    return None


def diagnostics(rows):
    stamps = []
    intervals = []
    results = []
    for i, r in enumerate(rows):
        result = {
            "active": r["active"],
            "duration": r["duration"],
            "late": r["start"] - r["deadline"],
            "rc": r["rc"],
            "errno": r["errno"],
        }
        results.append(result)
        if r["rc"]:
            continue
        t = r["stamp"]
        stamps.append(t)
        result.update(
            sequence=r["sequence"],
            stamp=t,
            age=[r["start"] - t, r["end"] - t],
            residue=t % 1000,
            floor=t // 1000 * 1000,
            nearest=(t + 500) // 1000 * 1000,
        )
        if i:
            d = r["sequence"] - rows[i - 1]["sequence"]
            dt = t - stamps[-2]
            intervals.append(dt)
            result.update(
                advance=d,
                monotonic=dt >= 0,
                interval=dt,
                period=dt / d if d > 0 else None,
                anomaly=("identical repeat" if not dt else "conflicting repeat")
                if not d
                else "skipped refreshes"
                if d > 1
                else None,
            )
    residues = Counter(t % 1000 for t in stamps)
    distinct = len({r["sequence"] for r in rows if not r["rc"]})
    return {
        "reads": results,
        "distinct": distinct,
        "repeated": len(stamps) - distinct,
        "residues": dict(residues),
        "timestampGcd": math.gcd(*stamps),
        "intervalGcd": math.gcd(*intervals),
        "compatibleWithEitherMicrosecondGrid": not any(residues) if stamps else None,
    }


def decide(defect, fine, vulkan, blocked, infeasible=False):
    if defect:
        return "Investigate " + defect
    if fine:
        return "Investigate CRTC provenance and exact Wayland sequence association"
    if vulkan:
        return "Investigate Vulkan presentation timing provenance and applicability"
    if blocked:
        return "Document the blocker and design a targeted follow-up"
    if not infeasible:
        return "Assess external physical measurement requirements"
    return "Return to robust deadline failures and native GPU timing feasibility"


def analyze(raw):
    report = {
        "history": {
            "m526SummarySha256": "2e789f5480e4b64cb4ecde315206aae98aa9b9ffc2566abe55bfce0e14dc9cc3",
            "precisionDependent": 41,
            "uninterrupted": 46,
            "reference": "C",
            "M5.1": "failed",
        },
        "targets": {
            "preferredNs": 100,
            "bothNs": 148,
            "positive702Ns": 350,
            "missing": 0,
            "ambiguous": 0,
        },
        "unresolved": [
            "physical accuracy",
            "independence",
            "Wayland sequence and frame association",
            "Vulkan enablement and surface stages",
            "conversion provenance",
        ],
        "classification": "inconclusive",
        "failure": raw["failure"],
    }
    report["nodes"] = raw.get("nodes", [])
    rows = raw["reads"]
    check(len(rows) <= COUNT, "read limit")
    issue = None
    timing = False
    try:
        report["focused"] = display(raw["monitors"])
        cards = report["cards"] = raw["cards"]
        target = report["controller"] = controller(cards)
        gpus = report["gpus"] = raw["gpus"]
        report["advertised"] = [
            {e: e in g["extensions"] for e in EXTENSIONS} for g in gpus
        ]
        report["association"], timing = association(gpus, cards, target)
    except (ValueError, KeyError) as exc:
        check(raw["failure"] and not rows, "incompatible inventory")
        report["blocker"] = raw["failure"] if isinstance(exc, KeyError) else str(exc)
    else:
        for i, r in enumerate(rows):
            check(not issue, "read after termination")
            issue = inspect_read(r, rows[i - 1] if i else None, target["period"])
    check(
        raw["failure"] in (issue, "timeout", "cancelled")
        if issue
        else bool(raw["failure"]) or len(rows) == COUNT,
        "capture status",
    )
    diag = report["diagnostics"] = diagnostics(rows)
    report["sequenceSupport"] = (
        "observed"
        if diag["distinct"]
        else "unsupported"
        if issue == "unsupported"
        else "unresolved"
    )
    if issue:
        diag["reads"][-1]["anomaly"] = issue
    complete = not raw["failure"] and diag["distinct"] >= 2
    fine = complete and any(diag["residues"])
    if complete:
        report["classification"] = (
            "sub-microsecond information" if fine else "observed microsecond grid"
        )
    defect = (
        issue
        if issue
        in ("counter discontinuity", "conflicting repeat", "implausible period")
        else None
    )
    report["recommendation"] = decide(
        defect,
        fine,
        timing and (complete or issue == "unsupported"),
        not complete and issue != "unsupported",
    )
    return report
