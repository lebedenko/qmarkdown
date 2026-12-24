"""One process per reader. Pointer reuse is scoped to the active lifetime."""

from m527 import check, digest, encode
from m549.capacity import HEADER, decode, envelope
from m549.workload import PERIOD

from .submissions import Submissions, events, put


def receipts(view):
    frames = view["frames"]
    ids = view["requests"]
    check(
        len(frames) >= 2
        and type(view["originNs"]) is int
        and view["originNs"] > 0
        and len(ids) == len(frames) + 1
        and view["surfaceId"] != view["observerId"]
        and not {view["surfaceId"], view["observerId"]}.intersection(ids)
        and all(
            type(i) is int and i > 0
            for i in [*ids, view["surfaceId"], view["observerId"]]
        ),
        "viewer inventory",
    )
    origin = view["originNs"] + view.get("motionOffsetNs", 0)
    last = 0
    swap = 0
    result = []
    for i, f in enumerate([view["first"], *frames]):
        fields = [
            "presentedNs",
            "refreshNs",
            "syncOutputProxyId",
            "presentationFlags",
            "sequence",
        ]
        if i:
            fields.extend(["submissionNs", "swapNs", "serial"])
        check(all(type(f[k]) is int for k in fields), "non-integer receipt")
        stamp = f["presentedNs"]
        if i:
            check(
                f["serial"] == i - 1
                and max(swap, 2000000000) <= f["submissionNs"] < 7000000000
                and f["submissionNs"] <= f["swapNs"]
                and origin + f["submissionNs"] <= stamp,
                "submission window",
            )
            swap = f["swapNs"]
        check(
            f["presentation"] == "presented"
            and stamp > last
            and f["refreshNs"] == PERIOD
            and f["presentationFlags"] == 7
            and f["syncOutputProxyId"] > 0
            and 0 <= f["sequence"] < 2**64,
            "presentation payload",
        )
        last = stamp
        result.append((stamp, f["sequence"], f["syncOutputProxyId"]))
    return result


def sealed(view, data, sha, pid, worker_tid=None):
    lanes = decode(data, sha)
    header = HEADER.unpack_from(data)
    check(header[2] == pid and pid != view["pid"], "recorder process")
    check(
        bool(header[10]) == bool(lanes[1])
        and (worker_tid is None or worker_tid == header[10]),
        "worker identity",
    )
    return associate(view, lanes)


def associate(view, lanes):
    try:
        return join(view, *lanes)
    except (KeyError, IndexError, TypeError) as e:
        raise ValueError("missing or stale identity") from e


def join(view, dispatch, worker):
    inventory = envelope(dispatch + worker)
    expected = receipts(view)
    sub = Submissions(worker)
    count = sub.count
    clients, peers, surfaces, managers = {}, {}, {}, {}
    down = set()
    feedback, wires, states = {}, {}, {}
    samples, batches = {}, {}
    primary = []
    epoch = None
    for index, row in enumerate(events(dispatch), 1):
        match row:
            case ("PEER", c, g, pid):
                check(g == len(peers) + 1 and pid, "connection generation")
                put(clients, c, (g, pid))
                put(peers, g, c)
            case ("DOWN", c, g):
                check(clients[c][0] == g and g not in down, "client teardown")
                down.add(g)
            case ("GONE", c, g):
                check(
                    clients.pop(c)[0] == g
                    and g in down
                    and not any(x["g"] == g for x in feedback.values())
                    and not any(x["g"] == g for x in surfaces.values())
                    and not any(k[0] == g for k in managers),
                    "client lifetime",
                )
            case ("SURF", pid, wire, s, c):
                g, owner = clients[c]
                check(
                    pid == owner
                    and wire
                    and g not in down
                    and not any(
                        (x["g"], x["wire"]) == (g, wire) for x in surfaces.values()
                    ),
                    "surface",
                )
                put(
                    surfaces,
                    s,
                    {
                        "g": g,
                        "wire": wire,
                        "born": index,
                        "pending": [],
                        "commit": None,
                        "live": [],
                        "content": None,
                    },
                )
            case ("DEST", s):
                surf = surfaces.pop(s)
                check(
                    not surf["commit"]
                    and not any(x[0] is surf for x in states.values()),
                    "unfinished surface",
                )
            case ("MGRB", c, m, w, v):
                g = clients[c][0]
                check(
                    g not in down
                    and m
                    and w
                    and v in (1, 2)
                    and all(x[0] != m for x in managers.values()),
                    "manager",
                )
                put(managers, (g, w), (m, v, index))
            case ("MGRE", c, w):
                managers.pop((clients[c][0], w))
            case ("MAKE", o, g, w, gen):
                count["requests"] += 1
                check(
                    g not in down
                    and clients[peers[g]][0] == g
                    and w
                    and gen == count["requests"]
                    and len(feedback) < 1024,
                    "ticket",
                )
                put(wires, (g, w), gen)
                put(feedback, o, {"g": g, "wire": w, "gen": gen, "stage": "new"})
            case ("FBRQ", s, w, o, c, m, mid, v):
                f = feedback[o]
                surf = surfaces[s]
                g, pid = clients[c]
                mgr = managers[g, mid]
                check(
                    f["stage"] == "new"
                    and f["g"] == g == surf["g"]
                    and g not in down
                    and w == f["wire"]
                    and mgr[:2] == (m, v),
                    "feedback origin",
                )
                f.update(stage="pending", version=v, surface=surf["born"])
                surf["pending"].append(f)
                if v == 1:
                    identity = (g, surf["born"], mgr[2])
                    epoch = epoch or identity
                    check(
                        epoch == identity
                        and pid == view["pid"]
                        and mid == view["observerId"]
                        and surf["wire"] == view["surfaceId"]
                        and w == view["requests"][len(primary)],
                        "viewer ownership",
                    )
                    f["serial"] = len(primary)
                    primary.append(f)
            case ("CMIT", s, buf, n):
                surf = surfaces[s]
                pending = surf["pending"]
                check(
                    not surf["commit"]
                    and n == len(pending)
                    and sum(f["version"] == 1 for f in pending) <= 1,
                    "commit inventory",
                )
                surf.update(commit=(index, buf, pending), pending=[])
                count["commits"] += 1
                if not n:
                    count["empty"] += 1
                elif all(f["version"] == 2 for f in pending):
                    count["secondaryOnly"] += 1
            case ("LINK", s, o):
                pos, _, members = surfaces[s]["commit"]
                f = feedback[o]
                check(f["stage"] == "pending" and f in members, "commit member")
                f.update(stage="linked", commit=pos)
            case ("ENQU", s, state):
                surf = surfaces[s]
                _, buf, members = surf["commit"]
                check(all(f["stage"] == "linked" for f in members), "missing link")
                put(states, state, (surf, buf, members))
                surf["commit"] = None
            case ("APLY", s, state, buf, content):
                surf, original, members = states.pop(state)
                check(
                    surf is surfaces[s]
                    and original == buf
                    and (content or not members),
                    "apply",
                )
                for f in surf["live"]:
                    if f["stage"] == "live" and content != surf["content"]:
                        f["stage"] = "replaced"
                        count["replaced"] += 1
                for f in members:
                    check(f["stage"] == "linked", "applied feedback")
                    f.update(stage="applied", apply=index, content=content)
                if content != surf["content"]:
                    surf.update(content=content, live=[])
                surf["live"].extend(members)
            case ("LIVE", s, o, content):
                f = feedback[o]
                check(
                    f["stage"] == "applied"
                    and f in surfaces[s]["live"]
                    and content == f["content"],
                    "live content",
                )
                f["stage"] = "live"
            case ("SAMP", b, d, s, content, 0):
                surf = surfaces[s]
                members = [f for f in surf["live"] if f["stage"] == "live"]
                check(
                    content == surf["content"] and members and b not in sub.batches,
                    "sample",
                )
                for f in members:
                    f.update(stage="sample", sample=index, data=d)
                put(samples, d, {"batch": b, "members": members})
                batches.setdefault(b, set()).add(d)
            case ("MEMB", d, o):
                f = feedback[o]
                check(
                    f["stage"] == "sample" and f in samples[d]["members"],
                    "sample membership",
                )
                f["stage"] = "member"
            case ("ROUT", b, d):
                sample = samples.pop(d)
                check(sample["batch"] == b, "route")
                for f in sample["members"]:
                    check(f["stage"] == "member", "missing member")
                    f.update(stage="routed", owner=sample["owner"])
            case ("SYNC", o, wire, out):
                f = feedback[o]
                check(
                    f["stage"] == "routed" and wire and f["owner"]["out"] == out,
                    "sync output",
                )
                f.update(stage="sync", output=wire)
            case ("KIND", o, 0, 0, 0, cap, v, 15):
                f = feedback[o]
                check(
                    f["stage"] == "sync" and v == f["version"] and cap in (0, 1), "kind"
                )
                f["stage"] = "kind"
            case ("SEND", o, sec, packed, seq, 7, d):
                f = feedback[o]
                a = f["owner"]
                s, u, n = a["raw"]
                check(
                    f["stage"] == "kind"
                    and d == f["data"]
                    and (sec, packed, seq) == (s, u * 1000 << 32 | PERIOD, n),
                    "send",
                )
                if f["version"] == 1:
                    check(
                        expected[f["serial"]] == (s * 10**9 + u * 1000, n, f["output"]),
                        "receipt",
                    )
                f["stage"] = "sent"
            case ("DISC", o):
                f = feedback[o]
                check(
                    f["version"] == 2
                    and f["stage"] in ("pending", "replaced", "live", "applied"),
                    "discard",
                )
                f["stage"] = "discarded"
                count["discarded"] += 1
            case ("REAP", o, g, gen):
                f = feedback.pop(o)
                check(
                    g == f["g"] and gen == f["gen"] == wires.pop((g, f["wire"])),
                    "stale ticket",
                )
                if f["stage"] not in ("sent", "discarded"):
                    check(g in down and f["version"] == 2, "withdrawal")
                    count["withdrawn"] += 1
            case _:
                owner = sub.event(row)
                if owner:
                    group = batches.pop(owner["batch"], set())
                    if not group:
                        count["background"] += 1
                    for d in group:
                        sample = samples[d]
                        check(
                            all(f["stage"] == "member" for f in sample["members"]),
                            "late membership",
                        )
                        sample["owner"] = owner
    sub.finish()
    check(
        not any(
            (clients, surfaces, managers, feedback, wires, states, samples, batches)
        )
        and len(primary) == len(expected)
        and all(f["stage"] == "sent" for f in primary),
        "incomplete evidence",
    )
    check(len({f["owner"]["h"] for f in primary}) == len(primary), "ambiguous frames")
    return {
        "counts": count,
        "frames": len(primary) - 1,
        "owners": digest(encode(primary)),
        "occupancy": inventory,
    }
