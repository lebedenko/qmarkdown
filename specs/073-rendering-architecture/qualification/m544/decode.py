"""Validate lifetimes before passing tracked submissions to M5.42."""

from unittest.mock import patch

from m527 import check
from m542 import decode as previous

SCHEMA = {
    **previous.SCHEMA,
    32: previous.SCHEMA[32] + " FLUS1 ACKD2",
    2560: previous.SCHEMA[2560] + " PEER3 DOWN2 GONE2 MAKE3 LINK2 LIVE3 REAP2",
}


def acknowledged(rows):
    check(
        [r[0] for r in rows]
        == [
            "OPEN",
            "CSRF",
            "EMPT",
            "BUFF",
            "CREQ",
            "CREQ",
            "CCMT",
            "FLUS",
            "ACKD",
            "WDRA",
            "CLOS",
        ],
        "withdraw sequence",
    )
    surface = rows[1][1]
    check(rows[7:9] == [("FLUS", surface), ("ACKD", surface, 2)], "acknowledgement")
    return rows[:7] + rows[9:]


def lifecycle(rows, pid, client):
    """Project only proven retirements into the old ownership contract.

    The contract requires destroy after withdrawal. Defer the logical destroy
    until late teardown, keeping all submission indices in their original slots.
    """
    peers = {}
    closing = set()
    surfaces = {}
    resources = {}
    wires = {}
    participants = set()
    generation = 0
    target = None
    surface = None
    created = []
    attached = []
    linked = []
    applied = []
    attempts = set()
    sending = {}
    freed = set()
    buffer, requests = client.commits[0]
    expected = [r.wire for r in requests]
    initial = buffered = destroyed = complete = False
    committed = 0
    content = 0
    result = list(rows)
    for i, row in enumerate(rows):
        op = row[0]
        match row:
            case ("PEER", c, g, owner):
                check(
                    c and c not in peers and g == generation + 1,
                    "connection generation",
                )
                peers[c] = (g, owner)
                generation = g
                if owner == pid:
                    check(target is None, "ambiguous peer")
                    target = g
            case ("DOWN", c, g):
                check(peers[c][0] == g and g not in closing, "early destruction")
                if g == target:
                    check(
                        applied == created and len(applied) == 2 and content,
                        "missing application",
                    )
                closing.add(g)
            case ("GONE", c, g):
                check(
                    peers.pop(c)[0] == g
                    and g in closing
                    and g not in resources.values()
                    and g not in surfaces.values(),
                    "late destruction",
                )
                closing.remove(g)
                if g == target:
                    check(destroyed, "surface retirement")
                    result[i] = ("DEST", surface)
                    complete = True
            case ("SURF", owner, wire, s, c):
                g, peer = peers[c]
                check(
                    peer == owner and g not in closing and s and s not in surfaces,
                    "surface lifetime",
                )
                participants.add(g)
                surfaces[s] = g
                if g == target:
                    check(surface is None and wire == client.wire, "withdraw surface")
                    surface = s
            case ("MAKE", f, g, wire):
                check(
                    f
                    and f not in resources
                    and g in surfaces.values()
                    and g not in closing,
                    "resource creation",
                )
                resources[f] = g
                wires[f] = wire
                if g == target:
                    check(buffered and wire == expected[len(created)], "withdraw wire")
                    created.append(f)
            case ("FBRQ", s, wire, f, c):
                check(
                    wires[f] == wire and resources[f] == surfaces[s] == peers[c][0],
                    "resource owner",
                )
                if resources[f] == target:
                    check(
                        not committed
                        and f == created[len(attached)]
                        and wire == expected[len(attached)],
                        "request attachment",
                    )
                    attached.append(f)
            case ("ATCH", s, wire) if surfaces[s] == target:
                check(initial and not buffered and wire == buffer, "withdraw buffer")
                buffered = True
            case ("CMIT", s, 0, 0) if surfaces[s] == target:
                check(not initial, "duplicate initial commit")
                initial = True
            case ("CMIT", s, b, count) if surfaces[s] == target:
                check(
                    not committed and b and count == len(attached) == 2,
                    "withdraw commit",
                )
                committed = b
            case ("LINK", s, f):
                check(surfaces[s] == resources[f], "pending owner")
                if resources[f] == target:
                    check(
                        committed and not content and f == attached[len(linked)],
                        "pending feedback",
                    )
                    linked.append(f)
            case ("APLY", s, _, b, value) if surfaces[s] == target and b:
                check(
                    b == committed and not content and value and len(linked) == 2,
                    "withdraw content",
                )
                content = value
            case ("LIVE", s, f, value):
                check(surfaces[s] == resources[f], "applied owner")
                if resources[f] == target:
                    check(
                        content and value == content and f == linked[len(applied)],
                        "applied feedback",
                    )
                    applied.append(f)
            case ("SYNC" | "KIND" | "SEND" | "DISC", f, *_) if resources[f] == target:
                check(
                    target in closing and f not in attempts and f not in freed,
                    "live terminal",
                )
                # A presentation attempt may omit sync_output when no output
                # resource survives. KIND must still precede SEND.
                prior = sending.get(f)
                if op == "SYNC":
                    check(prior is None, "duplicate teardown sync")
                    sending[f] = op
                elif op == "KIND":
                    check(prior in (None, "SYNC"), "duplicate teardown policy")
                    sending[f] = op
                else:
                    check(
                        sending.pop(f, None) == ("KIND" if op == "SEND" else None),
                        "conflicting teardown attempt",
                    )
                    attempts.add(f)
                result[i] = ("META",)
            case ("FREE", f, done):
                check(f in resources and f not in freed, "wrapper destruction")
                if resources[f] == target:
                    check(
                        target in closing and done == int(f in attempts),
                        "ambiguous terminal",
                    )
                freed.add(f)
                result[i] = ("META",)
            case ("REAP", f, g):
                check(resources.pop(f) == g, "resource retirement")
                del wires[f]
                freed.discard(f)
                if g == target:
                    check(
                        g in closing and f in applied and f not in sending,
                        "premature retirement",
                    )
                    result[i] = ("FREE", f, 0)
            case ("DEST", s):
                if surfaces.pop(s) == target:
                    check(target in closing and not destroyed, "surface destruction")
                    destroyed = True
                    result[i] = ("META",)
    check(
        complete
        and not resources
        and not surfaces
        and not closing
        and all(g not in participants for g, _ in peers.values()),
        "incomplete teardown",
    )
    return result


def lane(*args):
    with patch.object(previous, "SCHEMA", SCHEMA):
        return previous.lane(*args)


def decode(data, pids, case, nonce, transcript=None):
    try:
        return reconstruct(data, pids, case, nonce, transcript)
    except (KeyError, IndexError, TypeError, StopIteration) as exc:
        raise ValueError("unresolved lifetime") from exc


def reconstruct(data, pids, case, nonce, transcript):
    check(case in ("reference", "fallback", "sync", "queue"), "case")
    roles = {32, 160} if case == "reference" else {32, 160, 2560}
    check(
        roles == set(data) == set(pids) and len(set(pids.values())) == len(pids),
        "writer inventory",
    )
    events = []
    clients = {
        pids[size]: previous.client(
            acknowledged(lane(data[32], 32, pids[32], case, nonce))
            if size == 32
            else lane(data[size], size, pids[size], case, nonce),
            pids[size],
            size == 32,
            events,
        )
        for size in (32, 160)
    }
    if transcript is not None:
        check(events == transcript, "independent stdout")
    if case != "reference":
        raw = data[2560]
        rows = lane(raw[: 2560 * 64], 2560, pids[2560], case, nonce)
        work = previous.workers(lane(raw[2560 * 64 :], 320, pids[2560], case, nonce))
        rows = lifecycle(rows, pids[32], clients[pids[32]][0])
        if case != "fallback":
            result = previous.normalize(rows, work, clients)
            check(
                any(r.get("path") == "queued" for r in result["requests"].values())
                == (case == "queue"),
                "submission path",
            )
            return result
        check(not work and not any(r[0] == "TRYH" for r in rows), "fallback")
    return {
        "attribution": "unproven",
        "payload": "unproven",
        "timestamp_accuracy": "unproven",
    }
