"""Synthetic single-output processes. No clocks, devices or cross-run joins."""

import json
from collections import Counter

import m525_protocol
from m527 import check, digest, encode, read
from m548.analysis import projection

from . import OUT
from .capacity import FRAMES, SLOT, pack

PERIOD = 4166649


def reference():
    name = "publication-02/6.12.0-vulkan-A-trace-every"
    path = OUT.parent / "m52" / name
    client, wire = read(path / "stdout"), read(path / "stderr")
    check(
        digest(client)
        == "18cfbca3148d3c0694c85273c1bfa500eefef5c9df07ea41a92bf4b4c3452d85"
        and digest(wire) == m525_protocol.PINS[name],
        "reference trace",
    )
    raw = json.loads(client.splitlines()[2])
    commits = m525_protocol.parse(wire.decode().splitlines(), raw["surfaceId"])
    result = m525_protocol.reconcile(commits, raw)
    check(
        result["paired"] == result["compared"] == len(raw["frames"]) + 1,
        "reference pairs",
    )
    return result


def synthetic(queued):
    pid = 101 + int(queued)
    rows = []
    add = rows.append
    viewer = {
        "pid": pid,
        "surfaceId": 37,
        "observerId": 83,
        "requests": [],
        "frames": [],
    }
    # Reuse the connection, surface, manager, feedback and content addresses.
    for peer in (1, 2):
        rows.extend(
            [("PEER", 1, peer, pid), ("SURF", pid, 37, 2, 1), ("MGRB", 1, 4, 62, 2)]
        )
        if peer == 1:
            rows.extend(
                [
                    ("MAKE", 8, peer, 75, 1),
                    ("FBRQ", 2, 75, 8, 1, 4, 62, 2),
                    ("DOWN", 1, peer),
                    ("REAP", 8, peer, 1),
                    ("DEST", 2),
                    ("MGRE", 1, 62),
                    ("GONE", 1, peer),
                ]
            )
    add(("MGRB", 1, 3, 83, 1))
    viewer["originNs"] = 6000000000
    generation = 1
    handle = 0
    for n in range(FRAMES):
        measured = 481 < n < FRAMES - 1
        primary = n == 0 or measured
        primary_id = (75, 90)[n % 2]
        if n == 0:
            ns = -10000000
        elif n <= 481:
            ns = (n - 1) * 2000000000 // 481
        else:
            ns = 2000000000 + (n - 482) * 5000000000 // 1201
        objects = [8, 9] if primary else [9]
        # Secondary-only applied content is displaced before sampling.
        if n == 1:
            generation += 1
            rows.extend(
                [
                    ("MAKE", 19, 2, 77, generation),
                    ("FBRQ", 2, 77, 19, 1, 4, 62, 2),
                    ("CMIT", 2, 6, 1),
                    ("LINK", 2, 19),
                    ("ENQU", 2, 5),
                    ("APLY", 2, 5, 6, 7),
                    ("LIVE", 2, 19, 7),
                ]
            )
        for obj in objects:
            generation += 1
            wire = primary_id if obj == 8 else 76
            add(("MAKE", obj, 2, wire, generation))
            add(("FBRQ", 2, wire, obj, 1, obj - 5, 83 if obj == 8 else 62, obj - 7))
        add(("CMIT", 2, 6, len(objects)))
        rows.extend(("LINK", 2, obj) for obj in objects)
        content = 10 + n % 2
        rows.extend([("ENQU", 2, 5), ("APLY", 2, 5, 6, content)])
        if n == 1:
            # Use a distinct still-live object until replacement is complete.
            add(("DISC", 19))
            add(("REAP", 19, 2, generation - 1))
        rows.extend(("LIVE", 2, obj, content) for obj in objects)
        add(("SAMP", 12, 13, 2, content, 0))
        rows.extend(("MEMB", 13, obj) for obj in objects)
        for background in [True, False] if n % 40 == 0 else [False]:
            batch = 14 if background else 12
            if not background and n % 100 == 0:
                handle += 1
                rows.extend(
                    [
                        ("TRYH", handle, batch, 16, int(queued), 17),
                        ("RSRV", 10000 + handle, handle, 16),
                        ("RJCT", 10000 + handle),
                        ("RCPT", handle, 0, 22),
                        ("RETR", batch),
                    ]
                )
            handle += 1
            reg, flip = 10000 + handle, 20000 + handle
            seq = 0 if n % 5 == 0 else 30000 + handle
            seconds, micro = divmod(
                (viewer["originNs"] + ns) // 1000 + (100 if background else 1000),
                1000000,
            )
            stamp = seconds << 32 | micro * 1000
            early = queued and n % 2 == 0
            public = handle if queued else 0
            rows.extend(
                [
                    ("PRIM", batch, 20, 20),
                    ("TRYH", handle, batch, 16, int(queued), 17),
                    ("RSRV", reg, handle, 16),
                    ("LINE", reg, 20, 21, 1, 0),
                    ("PLAN", 21, 40 + n % 2, 22, 23, 20),
                    ("ARMD", 22, 23, flip, public, 0, int(not queued)),
                    ("RCPT", handle, public, 0),
                ]
            )
            if queued:
                rows.extend([("WIOC", flip, 0, 1), ("WORK", reg, flip, public, 1, 0)])
            event = ("FLIP", 23, flip, seconds, micro, seq, 22)
            add(("RAWE", 23, flip, seconds, micro, seq))
            if early:
                rows.extend([event, ("ERLY", 23, flip)])
            rows.extend(
                [
                    event,
                    ("LOOK", reg, 22, flip, public),
                    ("RETI", reg, handle, 16, public, 0, stamp, seq),
                    ("CALL", handle),
                    ("WHEN", batch, stamp, stamp, 15, 15, seq, PERIOD),
                    ("DONE", batch, 1, stamp, PERIOD, seq, 15),
                ]
            )
        add(("ROUT", 12, 13))
        for obj in reversed(objects):
            rows.extend(
                [
                    ("SYNC", obj, 26, 16),
                    ("KIND", obj, 0, 0, 0, 0, obj - 7, 15),
                    ("SEND", obj, seconds, micro * 1000 << 32 | PERIOD, seq, 7, 13),
                    ("REAP", obj, 2, generation - (obj == 8)),
                ]
            )
        if primary:
            viewer["requests"].append(primary_id)
            frame = {
                "presentation": "presented",
                "presentedNs": seconds * 10**9 + micro * 1000,
                "sequence": seq,
                "presentationFlags": 7,
                "refreshNs": PERIOD,
                "syncOutputProxyId": 26,
            }
            if measured:
                serial = len(viewer["frames"])
                viewer["frames"].append(
                    dict(frame, serial=serial, submissionNs=ns, swapNs=ns + 1)
                )
            else:
                viewer["first"] = frame
    rows.extend(
        [("DEST", 2), ("MGRE", 1, 62), ("MGRE", 1, 83), ("DOWN", 1, 2), ("GONE", 1, 2)]
    )
    return viewer, rows


def lanes(rows):
    result = [[], []]
    for row in rows:
        w, tag, *fields = SLOT.unpack(pack(row))
        result[w].append((tag.decode(), *fields))
    return result


class Lane:
    """Strict reader for the synthetic subset, including padding and order."""

    def __init__(self, rows):
        self.rows = iter(rows)
        self.next = next(self.rows, None)

    def has(self, op):
        return self.next is not None and self.next[0] == op

    def take(self, op, *expected):
        check(self.has(op), "missing " + op)
        _, *args = self.next
        check(
            all(a is None or a == b for a, b in zip(expected, args))
            and not any(args[len(expected) :]),
            "conflicting " + op,
        )
        self.next = next(self.rows, None)
        return args[: len(expected)]


def associate(viewer, records, queued):
    dispatch, worker = map(Lane, records)
    take = dispatch.take
    pid = viewer["pid"]
    check(pid == 101 + int(queued), "process")
    counts = Counter()
    generations = 0

    def connect(peer):
        client, _, _ = take("PEER", None, peer, pid)
        _, _, surface, _ = take("SURF", pid, viewer["surfaceId"], None, client)
        _, qt, qt_id, _ = take("MGRB", client, None, None, 2)
        return client, surface, qt, qt_id

    def request(peer, version, manager, manager_id):
        nonlocal generations
        generations += 1
        obj, _, wire, _ = take("MAKE", None, peer, None, generations)
        take("FBRQ", surface, wire, obj, client, manager, manager_id, version)
        return obj, wire, generations

    client, surface, qt, qt_id = connect(1)
    obj, _, gen = request(1, 2, qt, qt_id)
    take("DOWN", client, 1)
    take("REAP", obj, 1, gen)
    take("DEST", surface)
    take("MGRE", client, qt_id)
    take("GONE", client, 1)
    counts["withdrawn"] += 1
    client, surface, qt, qt_id = connect(2)
    observer = viewer["observerId"]
    _, primary, _, _ = take("MGRB", client, None, observer, 1)
    check(qt != primary and qt_id != observer, "manager ambiguity")
    frames = viewer["frames"]
    check(
        len(frames) == projection()["measured"]
        and len(viewer["requests"]) == len(frames) + 1,
        "viewer inventory",
    )
    handles = set()
    registrations = set()
    flips = set()
    owners = []
    last_swap = 0

    def submit(batch):
        _, buf, actual = take("PRIM", batch, None, None)
        check(buf == actual and buf, "primary substitution")
        h, _, out, _, output_generation = take(
            "TRYH", None, batch, None, int(queued), None
        )
        reg, _, _ = take("RSRV", None, h, out)
        check(h not in handles and reg not in registrations, "attempt reuse")
        handles.add(h)
        registrations.add(reg)
        _, _, fb, _, _ = take("LINE", reg, buf, None, 1, 0)
        _, fbid, slot, controller, _ = take("PLAN", fb, None, None, None, buf)
        _, _, token, public, _, _ = take(
            "ARMD", slot, controller, None, None, 0, int(not queued)
        )
        check(
            token and (controller, token) not in flips and bool(public) == queued,
            "flip identity",
        )
        flips.add((controller, token))
        take("RCPT", h, public, 0)
        if queued:
            worker.take("WIOC", token, 0, 1)
            worker.take("WORK", reg, token, public, 1, 0)
        _, _, sec, usec, seq = take("RAWE", controller, token, None, None, None)
        check(sec > 2 and usec < 1000000, "clock")
        take("FLIP", controller, token, sec, usec, seq, slot)
        if dispatch.has("ERLY"):
            check(queued, "early sync")
            take("ERLY", controller, token)
            take("FLIP", controller, token, sec, usec, seq, slot)
            counts["early"] += 1
        take("LOOK", reg, slot, token, public)
        stamp = sec << 32 | usec * 1000
        take("RETI", reg, h, out, public, 0, stamp, seq)
        take("CALL", h)
        take("WHEN", batch, stamp, stamp, 15, 15, seq, PERIOD)
        take("DONE", batch, 1, stamp, PERIOD, seq, 15)
        return (
            (output_generation, out, batch, h, reg, fb, fbid, controller, token),
            sec,
            usec,
            seq,
        )

    commit = 0
    for n in range(FRAMES):
        measured = projection()["warmup"] < n < FRAMES - 1
        phase = (
            "startup"
            if n == 0
            else "final"
            if n == FRAMES - 1
            else "measured"
            if measured
            else "warmup"
        )
        counts[phase] += 1
        displaced = None
        if n == 1:
            displaced = request(2, 2, qt, qt_id)
            _, buffer, _ = take("CMIT", surface, None, 1)
            take("LINK", surface, displaced[0])
            _, state = take("ENQU", surface, None)
            _, _, _, old = take("APLY", surface, state, buffer, None)
            take("LIVE", surface, displaced[0], old)
            commit += 1
        resources = {}
        if measured or n == 0:
            resources[1] = request(2, 1, primary, observer)
            check(resources[1][1] == viewer["requests"][len(owners)], "ordered primary")
        else:
            counts["secondaryOnly"] += 1
        resources[2] = request(2, 2, qt, qt_id)
        live = [*resources.values(), *([displaced] if displaced else [])]
        for i in (0, 1):
            check(len({x[i] for x in live}) == len(live), "premature reuse")
        commit += 1
        _, buffer, _ = take("CMIT", surface, None, len(resources))
        for obj, _, _ in resources.values():
            take("LINK", surface, obj)
        _, state = take("ENQU", surface, None)
        _, _, _, content = take("APLY", surface, state, buffer, None)
        if displaced:
            check(content != old, "replacement")
            take("DISC", displaced[0])
            take("REAP", displaced[0], 2, displaced[2])
            counts["replaced"] += 1
        for obj, _, _ in resources.values():
            take("LIVE", surface, obj, content)
        batch, data, *_ = take("SAMP", None, None, surface, content, 0)
        for obj, _, _ in resources.values():
            take("MEMB", data, obj)
        while True:
            if dispatch.has("TRYH"):
                rejected, _, out, _, _ = take(
                    "TRYH", None, batch, None, int(queued), None
                )
                reg, _, _ = take("RSRV", None, rejected, out)
                check(rejected not in handles and reg not in registrations, "rejection")
                handles.add(rejected)
                registrations.add(reg)
                take("RJCT", reg)
                take("RCPT", rejected, 0, 22)
                take("RETR", batch)
                counts["retries"] += 1
            check(dispatch.has("PRIM"), "no submission")
            submitted = dispatch.next[1]
            owner, sec, usec, seq = submit(submitted)
            if submitted == batch:
                break
            counts["background"] += 1
        elapsed = sec * 10**9 + usec * 1000 - viewer["originNs"]
        check(
            phase
            == (
                "startup"
                if elapsed < 0
                else "warmup"
                if elapsed < 2000000000
                else "measured"
                if elapsed < 7000000000
                else "final"
            ),
            "phase",
        )
        take("ROUT", batch, data)
        for version, (obj, wire, gen) in reversed(resources.items()):
            _, output, _ = take("SYNC", obj, None, owner[1])
            take("KIND", obj, 0, 0, 0, 0, version, 15)
            take("SEND", obj, sec, usec * 1000 << 32 | PERIOD, seq, 7, data)
            take("REAP", obj, 2, gen)
            if version == 1:
                serial = len(owners) - 1
                frame = frames[serial] if measured else viewer["first"]
                if measured:
                    check(
                        frame["serial"] == serial
                        and max(last_swap, 2000000000)
                        <= frame["submissionNs"]
                        <= frame["swapNs"]
                        < 7000000000
                        and viewer["originNs"] + frame["swapNs"]
                        <= frame["presentedNs"],
                        "frame order",
                    )
                    last_swap = frame["swapNs"]
                check(
                    frame["presentation"] == "presented"
                    and frame["syncOutputProxyId"] == output
                    and frame["presentedNs"] == sec * 10**9 + usec * 1000
                    and frame["sequence"] == seq
                    and frame["refreshNs"] == PERIOD
                    and frame["presentationFlags"] == 7,
                    "receipt",
                )
                owners.append(
                    (serial, 2, surface, wire, gen, commit, content, data, owner, seq)
                )
                counts["zeroSequence"] += seq == 0
    take("DEST", surface)
    take("MGRE", client, qt_id)
    take("MGRE", client, observer)
    take("DOWN", client, 2)
    take("GONE", client, 2)
    check(
        not dispatch.next and not worker.next and len(owners) == len(frames) + 1,
        "residual evidence",
    )
    return {
        "counts": counts,
        "owners": digest(encode(owners)),
        "hardwareRefresh": "unproven",
    }
