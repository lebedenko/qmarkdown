"""Validate physical side records before projecting onto the M5.50 joins."""

import json
from collections import Counter

import m548
from m527 import check, read
from m544.evidence import bundle
from m546.decode import SCHEMA, lane
from m549.capacity import HEADER, budget, decode, envelope
from m550.reader import associate
from m550.submissions import WIDTH, workers

# Ambiguous changes of ownership or presentation path invalidate the arm.
REJECT = {
    "FULL",
    "DROP",
    "MRGE",
    "CTRL",
    "QUEU",
    "CTAG",
    "MOVE",
    "FALL",
    "SAVE",
    "CNCL",
    "STAL",
    "BLIT",
    "LIOC",
}
WIDTHS = {x[:4]: int(x[4]) for x in SCHEMA[2560].split()} | WIDTH
check(set(WIDTHS) | {"FULL"} == set().union(*budget()), "unclassified tag")


def physical(rows, worker, refresh):
    work = workers([pad(row) for row in worker])
    output = None
    detached = False
    arms, results, surfaces, sampled = {}, set(), {}, {}
    batches = {}
    core = []
    initial = 0
    for i, row in enumerate(rows):
        tag = row[0]
        check(tag not in REJECT, f"unsupported {tag}")
        prev = rows[i - 1] if i else ()
        following = rows[i + 1] if i + 1 < len(rows) else ()
        # These probes are emitted together on the dispatch thread. Missing
        # side records must fail even when the reduced M5.50 join would pass.
        if tag == "PRIM":
            check(prev == ("BTAG", row[1], 0, 0), "missing capture")
        elif tag == "RCPT":
            check(following == ("RSLV", *row[1:]), "missing resolution")
        elif tag == "RETI":
            check(following == ("FLSH", row[2], row[4], 0), "missing flush")
        elif tag == "ROUT":
            check(following[:2] == ("PATH", row[2]), "missing delivery path")
        elif tag == "CALL":
            check(prev[:2] == ("RECV", row[1]), "missing callback receipt")
        keep = tag in WIDTH
        match row:
            case ("CONN", g, out, 1):
                check(g and out and not output and not detached, "output connection")
                output = (g, out)
            case ("DTCH", g):
                check(output and g == output[0] and not arms and not batches, "detach")
                detached = True
                output = None
            case ("SURF", _, _, s, c):
                check(s not in surfaces and c, "surface")
                surfaces[s] = c
            case ("BORN" | "ROLE" | "USED" | "DEAD" | "MAPD", s, c, _, mapped):
                check(surfaces.get(s) == c and mapped in (0, 1), "surface lifetime")
            case ("DEST", s):
                check(s in surfaces, "destroy")
                del surfaces[s]
            case ("ATCH", s, _) | ("BUFF", s, _):
                check(s in surfaces, "attachment")
            case ("SCHD", s, state):
                check(prev == ("ENQU", s, state), "scheduled state")
            case ("FREE", o, done):
                check(
                    done in (0, 1) and following[:2] == ("REAP", o), "resource release"
                )
            case ("DRAW", 0, 0, b, g, 0):
                check(
                    output and output[0] == g and b and b not in batches,
                    "batch lifetime",
                )
                batches[b] = None
            case ("DRAW", s, content, 0, 0, 0 | 1):
                check(s in surfaces and content, "discarded draw")
            case ("DRAW", s, content, b, 0, 0):
                check(b in batches and s in surfaces and content, "draw")
            case ("SAMP", b, d, s, content, 0):
                check(
                    prev == ("DRAW", s, content, b, 0, 0) and d not in sampled,
                    "draw sample",
                )
                sampled[d] = (b, s)
            case ("PATH", d, s):
                check(
                    d in sampled
                    and sampled.pop(d) == (prev[1], s)
                    and prev == ("ROUT", prev[1], d),
                    "delivery path",
                )
            case ("CAPT", b, buf):
                check(
                    b in batches and buf and following == ("BTAG", b, 0, 0), "capture"
                )
            case ("BTAG", b, 0, 0):
                check(
                    prev[0] == "CAPT" and following == ("PRIM", b, prev[2], prev[2]),
                    "fixed refresh",
                )
            case ("BEGN", h, g, out):
                check(output == (g, out) and following[:2] == ("TRYH", h), "generation")
            case ("TRYH", h, b, out, q, g):
                check(
                    output == (g, out)
                    and b in batches
                    and prev == ("BEGN", h, g, out)
                    and following == ("SUBM", h, out, q),
                    "submission owner",
                )
                batches[b] = h
            case ("SUBM", h, out, q):
                check(
                    prev[:2] == ("TRYH", h)
                    and following[0] == "RSRV"
                    and following[2:] == (h, out),
                    "submit",
                )
            case ("LINE", 0, buf, fb, primary, 0):
                check(
                    output
                    and buf
                    and fb
                    and primary in (0, 1)
                    and following[:3] == ("CMFB", 0, fb),
                    "unregistered plane",
                )
                keep = False
            case ("CMFB", r, fb, slot):
                check(
                    prev[:2] == ("LINE", r)
                    and prev[3] == fb
                    and following[:2] == ("PLAN", fb)
                    and following[3] == slot,
                    "commit framebuffer",
                )
            case ("PLAN", fb, fbid, slot, k, buf):
                line = rows[i - 2] if prev[0] == "CMFB" else prev
                check(
                    line[0] == "LINE"
                    and (buf, fb) == line[2:4]
                    and fbid
                    and slot
                    and k,
                    "plane change or blit",
                )
                keep = bool(line[1])
                check(
                    following[0] == "PREV"
                    or (not keep and following[:3] == ("SIOC", 0, 0)),
                    "plane terminal",
                )
            case ("PREV", slot, k, 0):
                check(
                    prev[0] == "PLAN"
                    and prev[3:5] == (slot, k)
                    and following[:3] == ("ARMD", slot, k)
                    and k not in arms,
                    "previous flip",
                )
            case ("ARMD", slot, k, t, p, 0, ready):
                check(prev == ("PREV", slot, k, 0) and t and ready == int(not p), "arm")
                line = rows[i - 4] if rows[i - 3][0] == "CMFB" else rows[i - 3]
                r = line[1]
                check(
                    line[0] == "LINE" and (r or (not p and not initial)), "initial flip"
                )
                arms[k] = (r, slot, t, p)
                keep = bool(r)
                if p:
                    check(following == ("BIND", r, slot, t, p), "missing binding")
                    check(work.pop(r, None) == (t, p), "worker ownership")
                else:
                    check(following[:3] == ("SIOC", t, 0), "sync ioctl")
            case ("SIOC", t, 0, flags):
                check(
                    (t and prev[0] == "ARMD" and prev[3] == t and flags & 1)
                    or (not t and (prev[0] == "PLAN" or detached) and not flags & 1),
                    "ioctl",
                )
                if t and arms[prev[2]][0]:
                    check(
                        following == ("BIND", arms[prev[2]][0], prev[1], t, 0),
                        "missing binding",
                    )
            case ("BIND", r, slot, t, p):
                check(
                    r
                    and (r, slot, t, p) in arms.values()
                    and prev[0] in ("ARMD", "SIOC")
                    if slot
                    else r
                    and not t
                    and prev[0] == "LOOK"
                    and prev[1] == r
                    and prev[4] == p
                    and following[0] == "DISA",
                    "binding",
                )
            case ("RSLV", h, p, err):
                check(prev == ("RCPT", h, p, err), "receipt resolution")
            case ("ASYN", p, err):
                check(prev[0] == "RSLV" and prev[2:] == (p, err), "async receipt")
            case ("RSLT", r, t, slot, p, 1, 1, 0):
                check(
                    p
                    and (r, slot, t, p) in arms.values()
                    and r not in results
                    and following == ("HRES", p, 0),
                    "worker result",
                )
                results.add(r)
            case ("HRES", p, 0):
                check(
                    prev[0] == "RSLT" and prev[4] == p,
                    "result",
                )
            case ("RAWE" | "FLIP", k, t, sec, usec, seq, *rest):
                r, slot, token, p = arms[k]
                check(
                    t == token
                    and sec > 2
                    and usec < 10**6
                    and rest == ([slot] if tag == "FLIP" else []),
                    "physical flip",
                )
                keep = bool(r)
                if not r:
                    if tag == "RAWE":
                        check(
                            following == ("FLIP", k, t, sec, usec, seq, slot),
                            "initial clock",
                        )
                    else:
                        check(
                            prev == ("RAWE", k, t, sec, usec, seq)
                            and following == ("LOOK", 0, slot, t, 0),
                            "initial payload",
                        )
            case ("LOOK", r, slot, t, p):
                check(
                    prev[0] == "FLIP"
                    and arms[prev[1]] == (r, slot, t, p)
                    and (not p or r in results),
                    "flip lookup",
                )
                keep = bool(r)
                if r:
                    check(following == ("BIND", r, 0, 0, p), "missing unbind")
                else:
                    initial += 1
                    check(following == ("DISA", slot, prev[1], t), "initial disarm")
            case ("DISA", slot, k, t):
                r, s, token, p = arms.pop(k)
                check(
                    (s, token) == (slot, t)
                    and following[:4] == ("EVNT", r, t, refresh),
                    "disarm",
                )
            case ("EVNT", r, t, hz, 15, 0, 1, gpu):
                check(
                    prev[0] == "DISA"
                    and prev[3] == t
                    and hz == refresh
                    and gpu in (0, 1),
                    "event",
                )
            case ("FLSH", h, p, 0):
                check(
                    prev[0] == "RETI"
                    and prev[2:5] == (h, output[1], p)
                    and following == ("RECV", h, p, 0, output[1]),
                    "terminal flush",
                )
            case ("RECV", h, p, 0, out):
                check(
                    prev == ("FLSH", h, p, 0)
                    and out == output[1]
                    and following == ("CALL", h),
                    "terminal receive",
                )
            case ("BACK", h):
                check(
                    h in batches.values() and following[0] == "DONE", "callback return"
                )
            case ("DONE", b, 0, 0, 0, 0, 0):
                h = batches.pop(b)
                check(
                    h
                    and (
                        prev == ("BACK", h)
                        or (prev[0] in ("RSLV", "ASYN") and prev[-1])
                    ),
                    "batch destruction",
                )
                keep = False
            case _:
                check(keep, "unsupported " + str(row))
        if keep:
            core.append(pad(row))
    check(
        detached and not any((output, arms, batches, surfaces, sampled, work)),
        "physical closure",
    )
    return core, {"initial": initial, "events": Counter(r[0] for r in rows + worker)}


def pad(row):
    return (*row, *([0] * (8 - len(row))))


def native(view, data, sha, pid, tid):
    dispatch, worker = decode(data, sha)
    header = HEADER.unpack_from(data)
    check(
        header[2] == pid != view["pid"]
        and header[10] == tid
        and bool(tid) == bool(worker),
        "process binding",
    )
    occupancy = envelope(dispatch + worker)

    def unpack(rows):
        result = []
        for row in rows:
            n = WIDTHS[row[0]] + 1
            check(not any(row[n:]), "event padding")
            result.append(row[:n])
        return result

    try:
        core, details = physical(unpack(dispatch), unpack(worker), 240001)
    except (KeyError, IndexError, TypeError) as e:
        raise ValueError("missing physical identity") from e
    joined = associate(view, [core, worker])
    joined.update(physical=details, occupancy=occupancy)
    return joined


def guests():
    # The frozen decoder authenticates old client schemas and payloads separately.
    manifest = json.loads(read(m548.OUT / "guest.json"))
    result = {}
    for case in ("sync", "queue"):
        wire, nonce, _ = m548.authenticate(m548.OUT / case, m548.PINS[case])
        trailer = b"manifest " + wire.split(b"\nmanifest ")[1].removesuffix(
            b"\nend ok\n"
        )
        data, pids = bundle(trailer.splitlines(), case, manifest)
        split = 2560 * 64
        rows = lane(data[2560][:split], 2560, pids[2560], case, nonce)
        worker = lane(data[2560][split:], 320, pids[2560], case, nonce)
        _, result[case] = physical(rows, worker, 74994)
    return result
