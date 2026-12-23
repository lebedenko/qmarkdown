"""Decode fixed lanes, then join wire generations and private dispatch handles."""

import struct
from collections import defaultdict, deque
from dataclasses import dataclass, field

import m541
from m527 import check

HEADER = struct.Struct("<6I32s8s")
SLOT = struct.Struct("<I4s7Q")
SCHEMA = {
    32: "OPEN1 CSRF2 EMPT1 BUFF3 CREQ4 CCMT2 WDRA1 CLOS1",
    160: "OPEN1 CSRF2 EMPT1 BUFF3 CREQ4 CCMT2 COUT2 PRES5 CDIS1 CEND1 CLOS1",
    320: "WIOC3 WORK5",
    2560: """SURF4 ATCH2 CMIT3 ENQU2 SCHD2 APLY4 DEST1 DRAW5 BACK1 BLIT2 ROUT2 HRES2 DROP1 MRGE2 FREE2
    SYNC3 KIND7 SEND6 DISC1 FBRQ4 CTRL2 QUEU1 CTAG3 MOVE4 SAMP5 MEMB2 FALL1
    BTAG3 DONE6 CAPT2 CONN3 PRIM3 WHEN7 TRYH5 RCPT3 ASYN2 RETR1 BEGN3 RSLV3
    RECV4 SAVE1 CALL1 DTCH1 RSRV3 RJCT1 BIND4 RETI7 FLSH3 SUBM3 CNCL2 RSLT7
    PREV3 ARMD6 DISA3 RAWE5 FLIP6 STAL2 ERLY2 LOOK4 EVNT7 CMFB3 LINE5 PLAN5 SIOC3 LIOC3""",
}


def lane(raw, size, pid, case, nonce):
    check(len(raw) == size * 64, "lane size")
    if case == "reference":
        case = "ref"
    owner, role, count, overflow, tid, sealed, n, c = HEADER.unpack_from(raw)
    check(
        (owner, role, overflow, sealed, n, c)
        == (pid, size, 0, 542, nonce.encode(), case.encode().ljust(8, b"\0"))
        and 1 < pid < 2**22,
        "lane identity",
    )
    check(
        count < size and not any(raw[(count + 1) * 64 :]), "truncation or extra records"
    )
    if size == 320:
        check((count and tid > 1 and tid != pid) or (not count and not tid), "worker")
    else:
        check(count and tid == pid, "writer")
    codes = {x[:4]: int(x[4]) for x in SCHEMA[size].split()}
    rows = []
    for i in range(1, count + 1):
        index, op, *args = SLOT.unpack_from(raw, 64 * i)
        key = op.decode("ascii")
        check(index == i and key in codes and not any(args[codes[key] :]), "slot")
        rows.append((key, *args[: codes[key]]))
    return rows


def split(n):
    return n >> 32, n & 0xFFFFFFFF


def words(packed):
    sec, time, seq, flags = packed
    check(sec < 2**64 and split(time)[0] < 10**9 and flags < 16, "callback")
    return [*split(sec), *split(time), *split(seq), flags]


@dataclass
class Request:
    number: int
    wire: int
    label: int
    output: int = 0
    result: tuple | None = None
    data: int = 0
    policy: tuple | None = None
    synced: bool = False


@dataclass
class Surface:
    number: int
    wire: int
    commits: deque = field(default_factory=deque)
    pending: list = field(default_factory=list)
    ordinal: int = 0
    buffer: int = 0
    state: int = 0
    content: int = 0
    current: list = field(default_factory=list)
    empty: bool = False


def client(rows, pid, withdraw, events):
    (op, monitor) = rows[0]
    check(op == "OPEN" and monitor and rows[-1] == ("CLOS", 1), "connection")
    surfaces = deque()
    live = {}
    current = None
    ordinal = 0
    labels = 0
    pending = []
    buffer = 0
    empty = False
    buffers = set()
    for row in rows[1:-1]:
        match row:
            case ("CSRF", s, g):
                check(
                    s and current is None and g == len(surfaces) + 1,
                    "surface generation",
                )
                current = Surface((pid << 32) | g, s)
                surfaces.append(current)
                ordinal = 0
                buffers.clear()
                empty = False
            case ("EMPT", s):
                check(current and current.wire == s and not empty, "empty")
                empty = True
            case ("BUFF", s, b, n):
                check(
                    current
                    and current.wire == s
                    and empty
                    and not buffer
                    and b
                    and b not in buffers
                    and n == ordinal + 1,
                    "attach",
                )
                buffers.add(b)
                buffer = b
            case ("CREQ", s, r, n, label):
                check(
                    current
                    and current.wire == s
                    and buffer
                    and n == ordinal + 1
                    and r
                    and r not in live
                    and label == labels,
                    "request",
                )
                labels += 1
                live[r] = Request((pid << 32) | labels, r, label)
                pending.append(live[r])
                if not withdraw:
                    events.append(f"R {label} {label // 2}")
            case ("CCMT", s, n):
                check(
                    current
                    and current.wire == s
                    and buffer
                    and n == ordinal + 1
                    and len(pending) == 2,
                    "commit",
                )
                current.commits.append((buffer, pending))
                ordinal = n
                buffer = 0
                pending = []
            case ("COUT", r, o):
                check(not live[r].output and o == monitor, "client sync")
                live[r].output = o
                events.append(f"O {live[r].label}")
            case ("PRES", r, *values):
                req = live.pop(r)
                check(req.output, "missing output")
                req.result = tuple(words(values))
                events.append(" ".join(map(str, ["P", req.label, *req.result])))
            case ("CDIS", r):
                req = live.pop(r)
                check(not req.output, "discard")
                req.result = ()
                events.append(f"D {req.label}")
            case ("WDRA" | "CEND" as kind, s):
                check(
                    current
                    and current.wire == s
                    and ordinal == (1 if withdraw else 4)
                    and (kind == "WDRA") == withdraw == bool(live)
                    and not buffer,
                    "close",
                )
                current = None
                events.append("W" if withdraw else "S")
            case _:
                raise ValueError("unexpected client event")
    check(
        len(surfaces) == (1 if withdraw else 2) and current is None and not pending,
        "incomplete client",
    )
    if not withdraw:
        events.append("E")
    return surfaces


def workers(rows):
    io = {}
    work = {}
    for op, *v in rows:
        if op == "WIOC":
            t, error, flags = v
            check(t and t not in io and flags & 1, "worker ioctl")
            io[t] = error
        else:
            reg, t, public, ok, error = v
            check(
                reg and reg not in work and ok == int(not io.pop(t)) == int(not error),
                "worker outcome",
            )
            work[reg] = (t, public, ok)
    check(not io, "missing worker outcome")
    return work


def normalize(rows, work, clients):
    # Only the pinned single-output, one-connection-per-PID workload is supported.
    controllers = {r[2] for r in rows if r[0] == "ARMD"}
    check(len(controllers) == 1, "controller")
    controller = controllers.pop()
    normalized = [["connect", p] for p in clients]

    def emit(*args):
        normalized.append(list(args))

    surfaces = {}
    connections = {}
    resources = {}
    scheduled = set()
    batches = {}
    primary = {}
    sampled = {}
    members = defaultdict(set)
    tags = {}
    direct = {}
    by_handle = {}
    registrations = {}
    attempts = {}
    slots = {}
    armed = {}
    io = {}
    raw = {}
    early = set()
    looked = set()
    events = {}
    receipts = {}
    retired = {}
    ready = {}
    contexts = {}
    times = {}
    delivered = {}
    stack = []
    routes = {}
    groups = {}
    blits = {}
    fallback = set()
    captured = set()
    submitted = None
    idle = set()
    active_slots = {}
    prior_slots = {}
    unbound = set()
    disarmed = set()
    seen_flips = set()
    rejected = set()
    retry = {}
    displaced = set()
    saved = set()
    output = generation = 0
    payload = True
    for index, row in enumerate(rows, 1):
        match row:
            case ("SURF", pid, wire, s, c):
                check(
                    pid in clients and clients[pid] and s and c and s not in surfaces,
                    "surface peer",
                )
                surf = clients[pid].popleft()
                check(
                    surf.wire == wire and connections.setdefault(pid, c) == c,
                    "surface wire",
                )
                surfaces[s] = surf
                emit("surface", pid, surf.number)
            case ("ATCH", s, b):
                surf = surfaces[s]
                check(
                    surf.empty
                    and surf.commits
                    and surf.commits[0][0] == b
                    and not surf.buffer,
                    "attachment",
                )
                surf.buffer = b
            case ("FBRQ", s, r, f, c):
                surf = surfaces[s]
                req = surf.commits[0][1][len(surf.pending)]
                check(
                    c == connections[surf.number >> 32]
                    and surf.buffer
                    and f
                    and f not in resources
                    and req.wire == r,
                    "resource epoch",
                )
                resources[f] = req
                surf.pending.append(req)
            case ("CMIT", s, b, count):
                surf = surfaces[s]
                if not surf.empty:
                    check(not b and not count, "initial commit")
                    surf.empty = True
                    continue
                wire, requests = surf.commits.popleft()
                check(
                    surf.buffer == wire
                    and b
                    and count == len(requests)
                    and surf.pending == requests,
                    "pending state",
                )
                surf.ordinal += 1
                surf.current = requests
                surf.pending = []
                surf.buffer = b
                emit(
                    "commit", surf.number >> 32, surf.number, surf.ordinal, index, count
                )
                for req in requests:
                    emit("request", req.number, surf.number, surf.ordinal)
            case ("ENQU", s, state):
                surf = surfaces[s]
                check(state and not surf.state, "state queue")
                surf.state = state
            case ("SCHD", s, state):
                check(surfaces[s].state == state and state not in scheduled, "schedule")
                scheduled.add(state)
            case ("APLY", s, state, b, content):
                surf = surfaces[s]
                check(
                    state == surf.state and state in scheduled and b == surf.buffer,
                    "state application",
                )
                scheduled.remove(state)
                surf.state = surf.buffer = 0
                if surf.ordinal:
                    check(content, "applied content")
                    surf.content = content
                    commit = next(
                        r
                        for r in reversed(normalized)
                        if r[0] == "commit" and r[2] == surf.number
                    )
                    emit("apply", surf.number, surf.ordinal, commit[4], index)
            case ("FREE", f, 0):
                req = resources.pop(f)
                check(req.result is None, "withdrawal")
                emit("withdraw", req.number)
            case ("DEST", s):
                surf = surfaces.pop(s)
                check(
                    not surf.commits and not surf.pending and not surf.state,
                    "surface close",
                )
                emit("destroy", surf.number)
            case ("CONN", gen, out, 1):
                check(not output and gen and out, "generation")
                output, generation = out, gen
                emit("output", output, controller)
            case ("DRAW", 0, 0, b, gen, 0):
                check(gen == generation and b and gen, "draw")
                primary.pop(b, None)
                tags.pop(b, None)
                batches[b] = index
                idle.add(index)
                emit("batch", index, output, index)
            case ("DRAW", s, content, b, d, 0) if b:
                check(surfaces[s].content == content and b in batches, "draw content")
                sampled[b, s] = (content, d)
            case ("SAMP", b, data, s, content, d):
                surf = surfaces[s]
                check(
                    sampled.pop((b, s)) == (content, d)
                    and surf.content == content
                    and data,
                    "sampling",
                )
                applied = next(
                    r
                    for r in reversed(normalized)
                    if r[0] == "apply" and r[1] == surf.number
                )
                emit("sample", batches[b], surf.number, applied[-1])
                routes.pop(data, None)
                groups[data] = (batches[b], s, content)
                direct[data] = d
                members[data] = {r.number for r in surf.current}
                for req in surf.current:
                    req.data = data
            case ("MEMB", data, f):
                req = resources[f]
                check(req.data == data and req.number in members[data], "membership")
                members[data].remove(req.number)
            case ("FALL", b):
                fallback.add(batches[b])
            case ("MOVE", b, data, s, content):
                check(
                    groups[data] == (batches[b], s, content)
                    and batches[b] in fallback
                    and sampled[b, s] == (content, 0),
                    "fallback lineage",
                )
                direct[data] = 0
            case ("CAPT", b, p):
                primary[b] = p
            case ("BTAG", b, tear, vrr):
                tags[b] = (tear, vrr)
            case ("PRIM", b, p, actual):
                check(batches[b] not in captured, "duplicate primary")
                captured.add(batches[b])
                check(primary[b] == p == actual and p, "primary capture")
            case ("BEGN", h, g, o):
                check(
                    h and h not in by_handle and (g, o) == (generation, output), "begin"
                )
                by_handle[h] = None
            case ("TRYH", h, b, o, q, g):
                check(
                    by_handle[h] is None
                    and (o, g) == (output, generation)
                    and b in tags
                    and batches[b] in captured,
                    "attempt generation",
                )
                captured.remove(batches[b])
                by_handle[h] = (b, q)
            case ("SUBM", h, o, q):
                check(o == output and by_handle[h][1] == q, "submit")
                submitted = h
            case ("RSRV", reg, h, o):
                check(
                    reg not in registrations and submitted == h and o == output,
                    "registration",
                )
                b, q = by_handle[h]
                retry.pop(batches[b], None)
                idle.discard(batches[b])
                submitted = None
                registrations[reg] = h
                attempts[h] = {"reg": reg, "batch": b, "queue": q, "id": batches[b]}
                emit("attempt", h, batches[b], o, q, reg)
            case ("BLIT", src, dst):
                blits[dst] = src
            case ("LINE", reg, p, fb, valid, copy) if reg:
                a = attempts[registrations[reg]]
                check(p == primary[a["batch"]] and valid and fb, "primary lineage")
                a["line"] = (fb, p, copy)
            case ("CMFB", reg, fb, slot) if reg:
                a = attempts[registrations[reg]]
                check(fb == a["line"][0], "framebuffer")
                a["slot"] = slot
            case ("PLAN", fb, fbid, slot, k, buffer):
                check(fbid and buffer and k == controller, "plane")
                slots[slot] = (fb, buffer)
            case ("PREV", slot, k, previous):
                check(
                    k == controller and previous == active_slots.get(slot, 0),
                    "previous slot",
                )
                if previous:
                    displaced.add(previous)
                prior_slots[slot] = k
            case ("DISA", slot, k, t) if t:
                check(active_slots.pop(slot) == t and k == controller, "disarm")
                disarmed.add(t)
            case ("ARMD", slot, k, t, public, async_flip, initial):
                check(
                    prior_slots.pop(slot) == k
                    and slot not in active_slots
                    and initial == int(not public),
                    "slot ownership",
                )
                check(async_flip in (0, 1), "async mode")
                active_slots[slot] = t
                check(t and t not in armed and k == controller, "arm token")
                armed[t] = (slot, public, slots.pop(slot, None))
            case ("SIOC" | "LIOC", t, error, flags) if t:
                check(t in armed and t not in io and flags & 1, "ioctl")
                io[t] = error
            case ("BIND", reg, slot, t, public) if slot and reg:
                h = registrations[reg]
                a = attempts[h]
                fb, p, copy = a["line"]
                actual, owner, plane = armed[t]
                check(
                    (actual, owner) == (slot, public)
                    and plane[0] == fb
                    and (plane[1] == p or blits.get(plane[1]) == p),
                    "plane lineage",
                )
                check(
                    a["queue"] or (a["slot"] == slot and not io[t]), "submission result"
                )
                a.update(token=t, slot=slot, public=public)
                emit("arm", h, reg, controller, t, a["id"])
            case ("BIND", reg, 0, 0, public) if reg:
                a = attempts[registrations[reg]]
                check(reg in looked and public == a["public"], "unbind")
                unbound.add(reg)
            case ("RJCT", reg):
                rejected.add(registrations[reg])
            case ("RCPT", h, public, error):
                a = attempts[h]
                check(h not in receipts and (error or public == a["public"]), "receipt")
                check(bool(error) == (h in rejected), "rejection")
                if error:
                    retry[a["id"]] = h
                receipts[h] = (public, error)
                emit("receipt", h, int(not error), public)
            case ("RSLV", h, public, error):
                check(receipts[h] == (public, error), "resolution")
                attempts[h]["resolved"] = True
            case ("RSLT", reg, t, slot, public, ok, current, status) if reg:
                h = registrations[reg]
                a = attempts[h]
                check(
                    (t, slot, public) == (a["token"], a["slot"], a["public"])
                    and current
                    and ok == int(status == 0)
                    and work.pop(reg) == (t, public, ok),
                    "worker join",
                )
                if ok:
                    emit("submitted", h, reg)
            case ("RAWE", k, t, sec, usec, seq):
                check((k, t) not in raw, "duplicate raw event")
                raw[k, t] = (sec, usec, seq)
            case ("FLIP", k, t, sec, usec, seq, slot):
                check(raw[k, t] == (sec, usec, seq), "redispatch")
                if t in armed:
                    check(armed[t][0] == slot, "slot")
                check(t not in seen_flips or t in early, "duplicate dispatch")
                seen_flips.add(t)
                early.discard(t)
            case ("ERLY", k, t):
                check(
                    (k, t) in raw and t in seen_flips and t not in early,
                    "early completion",
                )
                early.add(t)
            case ("LOOK", reg, slot, t, public) if reg:
                h = registrations[reg]
                a = attempts[h]
                check(
                    (slot, t, public) == (a["slot"], a["token"], a["public"])
                    and t in seen_flips
                    and t not in early
                    and active_slots[slot] == t,
                    "lookup",
                )
                looked.add(reg)
                emit("flip", controller, t, h, *raw[controller, t])
            case ("EVNT", reg, t, hz, flags, async_flip, active, nvidia) if reg:
                h = registrations[reg]
                check(
                    reg in unbound and t in disarmed and attempts[h]["token"] == t,
                    "event owner",
                )
                sec, usec, seq = raw[controller, t]
                expected = (
                    12 | (0 if async_flip else 1) | (0 if nvidia and not seq else 2)
                )
                check(flags == expected and active, "hardware flags")
                events[h] = (
                    (sec << 32) | usec * 1000,
                    seq,
                    flags,
                    10**12 // hz if hz else 0,
                )
            case ("RETI", reg, h, o, public, reason, stamp, seq):
                check(
                    registrations[reg] == h and output == o and h not in retired,
                    "retirement",
                )
                if not reason:
                    check(events[h][:2] == (stamp, seq), "raw conversion")
                retired[h] = (public, reason)
            case ("FLSH", h, public, reason):
                check(retired[h] == (public, reason), "notice")
                ready[h] = False
            case ("RECV", h, public, reason, o):
                check(
                    h in ready and retired[h] == (public, reason) and o == output,
                    "receive",
                )
                if h in saved:
                    check(attempts[h].get("resolved"), "early replay")
                    saved.remove(h)
                ready[h] = True
            case ("SAVE", h):
                check(ready[h] and not attempts[h].get("resolved"), "early callback")
                saved.add(h)
                ready[h] = False
            case ("CALL", h):
                check(ready.pop(h) and attempts[h]["resolved"], "delivery context")
                stack.append(h)
                contexts[attempts[h]["batch"]] = h
            case ("BACK", h):
                check(
                    stack.pop() == h and h not in contexts.values(), "callback return"
                )
            case ("WHEN", b, before, after, flags, final, seq, refresh):
                h = contexts[b]
                if not retired[h][1]:
                    check(
                        events[h] == (before, seq, flags, refresh), "terminal payload"
                    )
                    clock_fallback = split(before)[0] <= 2
                    check(
                        (clock_fallback or before == after)
                        and final == (flags & ~2 if clock_fallback else flags),
                        "clock policy",
                    )
                    times[h] = (before, after, refresh, seq, final)
            case ("DONE", b, presented, stamp, refresh, seq, flags) if b in contexts:
                h = contexts.pop(b)
                a = attempts[h]
                public, reason = retired[h]
                check(presented == int(not reason) and a["id"] == batches[b], "finish")
                if presented:
                    check(
                        times[h][1:] == (stamp, refresh, seq, flags), "finish payload"
                    )
                delivered[b] = h
                tear, vrr = tags[b]
                emit(
                    "end",
                    h,
                    output,
                    a["reg"],
                    a["token"],
                    public,
                    2 if reason and a["token"] in displaced else (0, 4, 1)[reason],
                    refresh,
                    (flags & 6) | int(not tear),
                )
            case ("DONE", b, 0, *_) if batches.get(b) in retry:
                retry.pop(batches[b])
                emit("reject", batches[b])
                delivered[b] = 0
            case ("ROUT", b, data) if delivered.get(b) == 0:
                check(groups[data][0] == batches[b], "rejection batch")
                routes[data] = 0
            case ("ROUT", b, data):
                check(
                    data not in routes
                    and stack
                    and delivered[b] == stack[-1]
                    and groups[data][0] == batches[b],
                    "member move",
                )
                routes[data] = stack[-1]
            case ("SYNC", f, o, out):
                req = resources[f]
                check(
                    req.output == o and out == output and not req.synced, "sync output"
                )
                req.synced = True
            case ("KIND", f, tear, zero, vrr, cap, version, flags):
                resources[f].policy = (tear, zero, vrr, cap, version, flags)
            case ("SEND", f, sec, packed, seq, flags, data):
                req = resources.pop(f)
                check(
                    req.synced and req.data == data and not members[data],
                    "resource delivery",
                )
                actual = words((sec, packed, seq, flags))
                check(tuple(actual) == req.result, "callback disagreement")
                tear, zero, vrr, cap, version, reported = req.policy
                h = routes[data]
                check(stack and stack[-1] == h, "send context")
                a = attempts[h]
                before, after, refresh, sequence, final = times[h]
                check(
                    version == 1
                    and cap in (0, 1)
                    and all(x in (0, 1) for x in (tear, zero, vrr)),
                    "wire policy",
                )
                check(
                    (tear, vrr) == tags[a["batch"]]
                    and direct[data] == zero
                    and final == reported,
                    "feedback policy",
                )
                expected_refresh = 0 if version == 1 and vrr and cap else refresh
                expected_flags = int(not tear) | (zero << 3) | (final & 6)
                payload &= actual == [
                    0,
                    *split(after),
                    expected_refresh,
                    0,
                    sequence,
                    expected_flags,
                ]
                emit("present", req.number, output, h, a["token"], *actual)
            case ("DISC", f):
                req = resources.pop(f)
                check(req.result == (), "discard disagreement")
                emit("discard", req.number, routes[req.data] if req.data else 0)
            case ("DTCH", g):
                check(g == generation, "detach")
                emit("detach", output)
                output = generation = 0
            case ("DROP" | "MRGE", *_):
                raise ValueError("unsupported state transition")
            case _:
                pass
    normalized = [r for r in normalized if not (r[0] == "batch" and r[1] in idle)]
    check(
        not any(clients.values())
        and not any(
            (
                surfaces,
                resources,
                scheduled,
                work,
                early,
                ready,
                contexts,
                stack,
                saved,
                retry,
            )
        )
        and not any(members.values()),
        "open identities",
    )
    check(
        by_handle.keys() == attempts.keys() == receipts.keys()
        and all(a.get("resolved") for a in attempts.values()),
        "partial attempt",
    )
    for p in clients:
        emit("disconnect", p)
    result = m541.verify(m541.seal(normalized))
    check(result["attribution"] == "exact", result.get("reason", "attribution"))
    if times:
        result["payload"] = "matched" if payload else "mismatch"
    return dict(result, clocks=times)


def decode(data, pids, case, nonce, transcript=None):
    try:
        return reconstruct(data, pids, case, nonce, transcript)
    except (KeyError, IndexError, TypeError, StopIteration, struct.error) as exc:
        raise ValueError("unresolved observation") from exc


def reconstruct(data, pids, case, nonce, transcript):
    check(case in ("reference", "fallback", "sync", "queue"), "case")
    roles = {32, 160} if case == "reference" else {32, 160, 2560}
    check(
        roles == set(data) == set(pids) and len(set(pids.values())) == len(pids),
        "writer inventory",
    )
    events = []
    clients = {
        pids[size]: client(
            lane(data[size], size, pids[size], case, nonce),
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
        work = workers(lane(raw[2560 * 64 :], 320, pids[2560], case, nonce))
        if case != "fallback":
            result = normalize(rows, work, clients)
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
