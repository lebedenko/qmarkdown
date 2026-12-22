"""Decode the retained Wayland client logs in request order."""

import re
from collections import Counter
from itertools import pairwise

from acceptance import check

PINS = {
    "reader-01/6.12.0-vulkan-A-trace-control": "159db46aa0a2ad0185e2c9ed27c9b150ed2dd79899bd2144a45381334eea72a9",
    "reader-01/6.12.0-vulkan-A-trace-every": "41f8ef3eaca7cf3ada6ba5ae15aa419727f76396c640b4b941ef7ce856952cff",
    "publication-01/6.12.0-vulkan-A-trace-coalesced": "8f52aba43d1895554ae7db488beeb5c71bfed6d70b997b65c4080cde0e1e2daf",
    "publication-01/6.12.0-vulkan-A-trace-every": "32e994cf04d96b7ec7577b375fb6ced11af8b0439d5c7cb0ac7ec8a4af672df6",
    "publication-02/6.12.0-vulkan-A-trace-coalesced": "e3b24d0fe1bd9023738e6a2d0a258dcdfd2d067d21d485d31e95700a5f6c209a",
    "publication-02/6.12.0-vulkan-A-trace-every": "7f8715344858763b817d51b9cb48240f1a28a48c634ba09fe11d0d2cfe533146",
}


def flags(bits, version):
    check(version in (1, 2) and bits & ~15 == 0, "presentation flags")
    return [
        name
        for i, name in enumerate(("vsync", "hw_clock", "hw_completion", "zero_copy"))
        if bits & (1 << i)
    ]


def timestamp(hi, lo, ns):
    check(0 <= ns < 10**9, "nanoseconds")
    return ((hi << 32) | lo) * 10**9 + ns


def decode(args):
    hi, lo, ns, t, a, b, bits = map(int, args.split(","))
    return {
        "presentedNs": timestamp(hi, lo, ns),
        "sequence": (a << 32) | b,
        "refreshNs": t,
        "presentationFlags": bits,
    }


def pending():
    return {"feedback": [], "fifo": []}


def parse(lines, surface):
    versions = {}
    clocks = set()
    objects = {}
    active = {}
    commits = []
    c = pending()
    for n, line in enumerate(lines, 1):
        if m := re.search(
            r'\.bind\(\d+, "wp_presentation", (\d+), new id .*?#(\d+)\)', line
        ):
            versions[int(m[2])] = int(m[1])
        if m := re.search(
            r"\.get_(timer|fifo)\(new id \w+#(\d+), wl_surface#(\d+)\)", line
        ):
            objects[m[1]] = int(m[2]), int(m[3])
        # A destroyed startup proxy may have unread events. delete_id alone
        # does not terminate a request on another dispatch queue.
        if m := re.search(r"discarded \[unknown\]#(\d+)\.\[event [12]\]", line):
            f = active.pop(int(m[1]), None)
            if f:
                f.update(status="unread", response=n)
        m = re.search(
            r"(wp_presentation(?:_feedback)?|wl_surface|wp_commit_timer_v1|wp_fifo_v1)#(\d+)\.(\w+)\((.*)\)",
            line,
        )
        if not m:
            continue
        kind, obj, op, args = m.groups()
        obj = int(obj)
        if kind == "wp_presentation":
            if op == "clock_id":
                check(args == "1" and obj in versions, "presentation clock")
                clocks.add(obj)
            if op == "feedback":
                s, proxy = map(int, re.findall(r"#(\d+)", args))
                check(
                    s == surface
                    and obj in clocks
                    and proxy not in active
                    and all(f["observer"] != obj for f in c["feedback"]),
                    "ambiguous feedback",
                )
                active[proxy] = {
                    "observer": obj,
                    "version": versions[obj],
                    "proxy": proxy,
                    "request": n,
                    "outputs": [],
                    "status": "pending",
                }
                c["feedback"].append(active[proxy])
        elif kind == "wp_presentation_feedback":
            check(
                obj in active and active[obj] not in c["feedback"], "feedback lifetime"
            )
            f = active[obj]
            if op == "sync_output":
                f["outputs"].append(int(args.split("#")[1]))
            else:
                check(op in ("presented", "discarded"), "response")
                active.pop(obj)
                f.update(status=op, response=n)
                if op == "presented":
                    f.update(decode(args))
                    f["flags"] = flags(f["presentationFlags"], f["version"])
                    check(f["outputs"], "missing output")
                    f["syncOutputProxyId"] = f["outputs"][-1]
        elif kind == "wl_surface" and obj == surface:
            if op == "attach":
                check("buffer" not in c, "multiple attachments")
                c.update(buffer=args, attach=n)
            if op == "commit":
                c["commit"] = n
                commits.append(c)
                c = pending()
        elif op == "set_timestamp":
            check(
                objects.get("timer") == (obj, surface) and "target" not in c,
                "timer association",
            )
            c.update(target=timestamp(*map(int, args.split(","))), timer=n)
        elif op in ("wait_barrier", "set_barrier"):
            check(objects.get("fifo") == (obj, surface), "fifo association")
            c["fifo"].append([n, op])
    check(c == pending(), "uncommitted requests")
    return commits


def timing(previous, current, target):
    t = previous["refreshNs"]
    delta = target - previous["presentedNs"]
    step = current["sequence"] - previous["sequence"]
    check(
        step > 0
        and current["presentedNs"] > previous["presentedNs"]
        and t == current["refreshNs"] > 0,
        "timer order",
    )
    # Strictly earlier boundaries, with both choices at either margin.
    excluded = [max(0, (delta + d) // t) for d in (-1001, 1000)]
    return {
        "step": step,
        "fromPrevious": delta,
        "fromNext": delta - t,
        "actualMinusTarget": current["presentedNs"] - target,
        "excluded": excluded,
        "residualLoss": [step - 1 - x for x in excluded],
    }


def reconcile(commits, raw):
    main = raw["observerId"]
    paired = []
    statuses = Counter()
    compared = 0
    previous = None
    surface = Counter()
    for c in commits:
        fs = c["feedback"]
        # Separately follow all surface presentations, including intervening
        # secondary-only commits in the alternating and mixed traces.
        shown = [f for f in fs if f["status"] == "presented"]
        for f in shown:
            check(
                f["presentedNs"] % 1000 == 0 and f["refreshNs"] == 4166649,
                "protocol grid",
            )
        if "buffer" in c:
            if previous and shown and "target" in c:
                c["surfaceTiming"] = row = timing(previous, shown[0], c["target"])
                surface["timed"] += 1
                surface["skips"] += row["step"] > 1
                surface["earlySkips"] += row["step"] > 1 and row["fromNext"] < -1000
                surface["lateOrdinary"] += row["step"] == 1 and row["fromNext"] > 1000
            previous = shown[0] if shown else None
        statuses.update(f["status"] for f in fs)
        for f in fs:
            if f["observer"] != main:
                continue
            check(len(fs) == 2 and "buffer" in c and f["version"] == 1, "observer pair")
            other = next(g for g in fs if g is not f)
            check(
                other["version"] == 2 and f["status"] == "presented", "paired response"
            )
            if other["status"] == "pending" and len(paired) == len(raw["frames"]):
                paired.append((f, c))
                continue
            check(other["status"] == "presented", "secondary feedback")
            compared += 1
            check(
                all(
                    f[k] == other[k]
                    for k in (
                        "sequence",
                        "presentedNs",
                        "refreshNs",
                        "presentationFlags",
                    )
                )
                and set(f["outputs"]) == set(other["outputs"]),
                "same commit",
            )
            paired.append((f, c))
    check([f["proxy"] for f, c in paired] == raw["requests"], "request sequence")
    for (f, c), stored in zip(paired, [raw["first"], *raw["frames"]], strict=True):
        check(
            stored["presentation"] == "presented"
            and all(
                f[k] == stored[k]
                for k in (
                    "presentedNs",
                    "refreshNs",
                    "sequence",
                    "presentationFlags",
                    "syncOutputProxyId",
                )
            ),
            "stored response",
        )
    counts = {"ordinary": Counter(), "skip": Counter()}
    for (a, _), (b, c) in pairwise(paired[1:]):
        group = counts["skip" if b["sequence"] - a["sequence"] > 1 else "ordinary"]
        if "target" not in c:
            group["missing"] += 1
            continue
        c["timing"] = row = timing(a, b, c["target"])
        group["timed"] += 1
        x = row["fromNext"]
        group["late" if x > 1000 else "early" if x < -1000 else "uncertain"] += 1
        group["positive"] += x > 0
    return dict(
        counts,
        paired=len(paired),
        compared=compared,
        surface=surface,
        statuses=statuses,
        commits=len(commits),
        withoutAttachment=sum("buffer" not in c for c in commits),
    )
