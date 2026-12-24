"""Single-output fixed-refresh submission lifetimes, independent of worker order."""

from collections import Counter

from m527 import check
from m549.workload import PERIOD


def put(table, key, value):
    check(key and key not in table, "duplicate live identity")
    table[key] = value


def events(rows):
    for tag, *args in rows:
        # Field counts are the recorder ABI, including mandatory zero fields.
        width = WIDTH[tag]
        check(len(args) == 7 and not any(args[width:]), "record padding")
        yield (tag, *args[:width])


WIDTH = {
    tag: n
    for n, names in enumerate(
        (
            "",
            "DEST RJCT RETR CALL DISC",
            "DOWN GONE MGRE LINK ENQU MEMB ERLY ROUT",
            "PEER REAP CMIT LIVE PRIM RSRV RCPT SYNC WIOC",
            "SURF MGRB MAKE APLY LOOK",
            "SAMP TRYH LINE PLAN RAWE WORK",
            "ARMD FLIP DONE SEND",
            "FBRQ RETI WHEN KIND",
        )
    )
    for tag in names.split()
}


def workers(rows):
    io = set()
    work = {}
    for row in events(rows):
        match row:
            case ("WIOC", token, 0, flags) if flags and token and token not in io:
                io.add(token)
            case ("WORK", reg, token, public, 1, 0) if token in io:
                io.remove(token)
                put(work, reg, (token, public))
            case _:
                raise ValueError("worker evidence")
    check(not io, "unmatched worker")
    return work


class Submissions:
    def __init__(self, worker):
        self.work = workers(worker)
        self.buffers = {}
        self.handles = {}
        self.batches = {}
        self.regs = {}
        self.lines = {}
        self.plans = {}
        self.flips = {}
        self.retry = set()
        self.output = None
        self.count = Counter()

    def event(self, row):
        match row:
            case ("PRIM", b, buf, actual):
                check(buf == actual and buf and b not in self.batches, "primary")
                put(self.buffers, b, buf)
            case ("TRYH", h, b, out, q, g):
                check(out and g and q in (0, 1) and b not in self.retry, "submission")
                self.output = self.output or (out, g)
                check(self.output == (out, g), "output generation")
                a = {
                    "batch": b,
                    "out": out,
                    "queued": q,
                    "h": h,
                    "buf": self.buffers.pop(b, None),
                    "stage": "try",
                }
                put(self.handles, h, a)
                put(self.batches, b, a)
            case ("RSRV", r, h, out):
                a = self.handles[h]
                check(a["stage"] == "try" and out == a["out"], "reservation")
                a.update(reg=r, stage="reserved")
                put(self.regs, r, a)
            case ("RJCT", r):
                a = self.regs[r]
                check(a["stage"] == "reserved", "rejection")
                a.update(stage="rejected")
            case ("RCPT", h, public, error):
                a = self.handles[h]
                check("receipt" not in a, "duplicate receipt")
                if error:
                    check(a["stage"] == "rejected" and not public, "rejected receipt")
                    self.retry.add(a["batch"])
                    del self.batches[a["batch"]]
                else:
                    check(a["public"] == public, "submission receipt")
                a["receipt"] = True
            case ("RETR", b):
                self.retry.remove(b)
                self.count["retries"] += 1
            case ("LINE", r, buf, fb, 1, 0):
                a = self.regs[r]
                check(a["stage"] == "reserved" and buf and buf == a["buf"], "plane")
                a.update(stage="line", fb=fb)
                put(self.lines, fb, a)
            case ("PLAN", fb, fbid, slot, k, buf):
                a = self.lines.pop(fb)
                check(buf == a["buf"] and fbid and slot and k, "framebuffer")
                a.update(slot=slot, k=k, fbid=fbid)
                put(self.plans, (slot, k), a)
            case ("ARMD", slot, k, t, p, 0, ready):
                a = self.plans.pop((slot, k))
                check(t and bool(p) == a["queued"] == 1 - ready, "arm")
                if p:
                    check(self.work.pop(a["reg"]) == (t, p), "worker join")
                a.update(token=t, public=p, stage="armed")
                put(self.flips, (k, t), a)
            case ("RAWE", k, t, s, u, seq):
                a = self.flips[k, t]
                check(
                    a["stage"] == "armed" and 2 < s < 2**32 and u < 10**6, "raw clock"
                )
                a.update(
                    raw=(s, u, seq), stamp=s << 32 | u * 1000, seq=seq, stage="raw"
                )
            case ("FLIP", k, t, s, u, seq, slot):
                a = self.flips[k, t]
                check(
                    a["stage"] == "raw"
                    and a["raw"] == (s, u, seq)
                    and a["slot"] == slot,
                    "flip",
                )
                a["stage"] = "flip"
            case ("ERLY", k, t):
                a = self.flips[k, t]
                check(
                    a["queued"] and a["stage"] == "flip" and "early" not in a, "early"
                )
                a.update(early=True, stage="raw")
                self.count["early"] += 1
            case ("LOOK", r, slot, t, p):
                a = self.regs[r]
                check(
                    a["stage"] == "flip"
                    and (slot, t, p) == (a["slot"], a["token"], a["public"]),
                    "lookup",
                )
                a["stage"] = "lookup"
            case ("RETI", r, h, out, p, 0, stamp, seq):
                a = self.regs[r]
                check(
                    a["stage"] == "lookup"
                    and (h, out, p, stamp, seq)
                    == (a["h"], a["out"], a["public"], a["stamp"], a["seq"]),
                    "retirement",
                )
                a["stage"] = "retired"
            case ("CALL", h):
                a = self.handles[h]
                check(a["stage"] == "retired" and a["receipt"], "callback")
                a["stage"] = "called"
            case ("WHEN", b, before, after, 15, 15, seq, period):
                a = self.batches[b]
                check(
                    a["stage"] == "called"
                    and before == after == a["stamp"]
                    and seq == a["seq"]
                    and period == PERIOD,
                    "conversion",
                )
                a["stage"] = "converted"
            case ("DONE", b, 1, stamp, period, seq, 15):
                a = self.batches.pop(b)
                check(
                    a["stage"] == "converted"
                    and (stamp, period, seq) == (a["stamp"], PERIOD, a["seq"]),
                    "completion",
                )
                a["stage"] = "done"
                return a
            case _:
                raise ValueError("unsupported submission")

    def finish(self):
        check(
            not (self.buffers or self.batches or self.retry or self.work)
            and all(
                a["receipt"] and a["stage"] in ("done", "rejected")
                for a in self.handles.values()
            ),
            "incomplete submission",
        )
