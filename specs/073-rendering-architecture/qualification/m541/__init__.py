"""Private M5.41 evidence replay. No schedule or oracle inputs."""

from dataclasses import dataclass

from m527 import check, digest, encode
from m537 import CAP


def seal(rows):
    return {
        "version": 1,
        "count": len(rows),
        "overflow": 0,
        "sha256": digest(encode(rows)),
        "rows": rows,
    }


@dataclass
class Attempt:
    batch: int
    output: int
    queued: int
    registration: int
    token: int = 0
    primary: int = 0
    receipt: int | None = None
    ready: bool = False
    raw: tuple | None = None
    context: tuple | None = None
    end: tuple | None = None


class Replay:
    def __init__(self):
        self.seen = set()
        self.connections = set()
        self.surfaces = {}
        self.ordinal = {}
        self.pending = {}
        self.current = {}
        self.commits = {}
        self.requests = {}
        self.outputs = {}
        self.batches = {}
        self.sampled = {}
        self.started = set()
        self.attempts = {}
        self.active = {}
        self.armed = {}
        self.eligible = {}
        self.results = {}
        self.payload = None

    def fresh(self, kind, key):
        check(key and (kind, key) not in self.seen, "reused " + kind)
        self.seen.add((kind, key))

    def release(self, a):
        controller = self.outputs[a.output]
        if self.armed.get(controller) == a.token:
            del self.armed[controller]

    def resolve(self, a):
        if a.receipt is None or a.end is None:
            return
        public, reason = a.end
        check(public == a.receipt, "receipt mismatch")
        self.batches.pop(a.batch)
        handle = self.active.pop(a.batch)
        self.eligible[a.batch] = (
            handle,
            ("presented", "cancelled", "displaced", "substituted", "discarded")[reason],
        )

    def consume(self, row):
        check(
            type(row) is list
            and row
            and type(row[0]) is str
            and all(type(x) is int and 0 <= x < 2**64 for x in row[1:]),
            "record",
        )
        match row:
            case ["connect", c]:
                self.fresh("connection", c)
                self.connections.add(c)
            case ["surface", c, s]:
                check(c in self.connections, "connection")
                self.fresh("surface", s)
                self.surfaces[s] = c
                self.ordinal[s] = 0
            case ["output", o, controller]:
                self.fresh("output", o)
                check(
                    controller and controller not in self.outputs.values(), "controller"
                )
                self.outputs[o] = controller
            case ["commit", c, s, n, buffer, count]:
                check(
                    self.surfaces[s] == c
                    and n == self.ordinal[s] + 1
                    and buffer
                    and s not in self.pending,
                    "commit",
                )
                self.ordinal[s] = n
                self.pending[s] = (s, n)
                self.commits[s, n] = (buffer, count)
            case ["request", r, s, n]:
                self.fresh("feedback", r)
                check(self.pending[s] == (s, n), "feedback commit")
                self.requests[r] = (s, n)
            case ["withdraw", r]:
                check(r in self.requests and r not in self.results, "withdrawal")
                self.results[r] = {"status": "withdrawn"}
            case ["apply", s, n, buffer, content]:
                self.fresh("content", content)
                check(
                    self.pending.pop(s) == (s, n)
                    and self.commits[s, n]
                    == (buffer, sum(key == (s, n) for key in self.requests.values())),
                    "applied buffer",
                )
                self.current[s] = (n, content)
            case ["batch", b, o, primary]:
                self.fresh("batch", b)
                check(o in self.outputs and primary, "batch")
                self.batches[b] = (o, primary)
            case ["sample", b, s, content]:
                n, actual = self.current[s]
                check(
                    b in self.batches
                    and b not in self.started
                    and content == actual
                    and (s, n) not in self.sampled,
                    "sample",
                )
                self.sampled[s, n] = b
            case ["attempt", h, b, o, q, reg]:
                self.fresh("attempt", h)
                self.fresh("registration", reg)
                check(
                    self.batches[b][0] == o and b not in self.active and q in (0, 1),
                    "submission",
                )
                self.started.add(b)
                self.active[b] = h
                self.attempts[h] = Attempt(b, o, q, reg)
            case ["arm", h, reg, k, t, primary]:
                a = self.attempts[h]
                self.fresh("flip", t)
                check(
                    a.receipt is None
                    and not a.token
                    and a.registration == reg
                    and self.outputs[a.output] == k
                    and k not in self.armed
                    and primary,
                    "arm",
                )
                self.armed[k] = a.token = t
                a.primary = primary
            case ["receipt", h, accepted, public]:
                a = self.attempts[h]
                check(a.receipt is None and accepted in (0, 1), "receipt")
                a.receipt = public
                if not accepted:
                    check(not public and not a.raw and not a.end, "failed attempt")
                    self.release(a)
                    self.active.pop(a.batch)
                else:
                    check(a.token and bool(public) == bool(a.queued), "path")
                    self.resolve(a)
            case ["submitted", h, reg]:
                a = self.attempts[h]
                check(
                    a.queued
                    and a.receipt
                    and a.registration == reg
                    and not a.ready
                    and not a.end,
                    "queue result",
                )
                a.ready = True
            case ["flip", k, t, h, sec, usec, seq]:
                a = self.attempts[h]
                check(
                    self.outputs[a.output] == k
                    and self.armed[k] == t == a.token
                    and not a.raw
                    and sec < 2**32
                    and usec < 10**6
                    and seq < 2**32,
                    "raw flip",
                )
                a.raw = (sec, usec, seq)
            case ["end", h, o, reg, t, public, reason, refresh, flags]:
                a = self.attempts[h]
                check(
                    (a.output, a.registration, a.token) == (o, reg, t)
                    and self.armed[self.outputs[o]] == t
                    and not a.end,
                    "terminal identity",
                )
                check(
                    reason in range(5)
                    and (reason == 3) == (a.primary != self.batches[a.batch][1]),
                    "primary lineage",
                )
                check(refresh < 2**32 and flags < 16, "payload context")
                if not reason:
                    check(a.raw and (not a.queued or a.ready), "premature success")
                a.end = (public, reason)
                a.context = (refresh, flags)
                self.release(a)
                self.resolve(a)
            case ["reject", b]:
                check(b in self.started and b not in self.active, "unresolved receipt")
                self.batches.pop(b)
                self.eligible[b] = (0, "rejected")
            case ["discard", r, h]:
                s, n = self.requests[r]
                check(r not in self.results and s in self.surfaces, "discard")
                if (s, n) in self.sampled:
                    owner, status = self.eligible[self.sampled[s, n]]
                    check(h == owner and status != "presented", "negative terminal")
                else:
                    check(not h and self.current[s][0] > n, "replacement")
                    status = "replaced"
                self.results[r] = {
                    "status": status,
                    "terminal": "discarded",
                    "attempt": h,
                }
            case ["present", r, o, h, t, *words]:
                s, n = self.requests[r]
                b = self.sampled[s, n]
                a = self.attempts[h]
                check(
                    r not in self.results
                    and s in self.surfaces
                    and self.eligible[b] == (h, "presented")
                    and o == a.output
                    and o in self.outputs
                    and t == a.token,
                    "delivery owner",
                )
                check(len(words) == 7 and max(words) < 2**32, "protocol words")
                sec, usec, seq = a.raw
                self.payload = self.payload is not False and words == [
                    0,
                    sec,
                    usec * 1000,
                    a.context[0],
                    0,
                    seq,
                    a.context[1],
                ]
                self.results[r] = {
                    "status": "presented",
                    "connection": self.surfaces[s],
                    "surface": s,
                    "commit": n,
                    "buffer": self.commits[s, n][0],
                    "path": "queued" if a.queued else "sync",
                    "batch": b,
                    "attempt": h,
                    "output": o,
                    "controller": self.outputs[o],
                    "registration": a.registration,
                    "flip": t,
                }
            case ["destroy", s]:
                check(
                    s not in self.pending
                    and all(
                        r in self.results
                        for r, key in self.requests.items()
                        if key[0] == s
                    ),
                    "live feedback",
                )
                self.surfaces.pop(s)
                self.current.pop(s, None)
            case ["disconnect", c]:
                check(c not in self.surfaces.values(), "live surface")
                self.connections.remove(c)
            case ["detach", o]:
                check(
                    all(pair[0] != o for pair in self.batches.values()), "live output"
                )
                self.outputs.pop(o)
            case _:
                raise ValueError("unknown record")

    def finish(self):
        check(
            (self.requests or self.eligible)
            and self.results.keys() == self.requests.keys()
            and not any(
                (self.connections, self.outputs, self.batches, self.active, self.armed)
            ),
            "incomplete evidence",
        )
        return {
            "attribution": "exact",
            "payload": "unproven"
            if self.payload is None
            else ("matched" if self.payload else "mismatch"),
            "requests": self.results,
        }


def verify(trace):
    try:
        rows = trace["rows"]
        check(
            type(rows) is list
            and len(encode(trace)) <= CAP
            and encode(trace) == encode(seal(rows)),
            "envelope",
        )
        replay = Replay()
        for row in rows:
            replay.consume(row)
        result = replay.finish()
    except (KeyError, TypeError, ValueError, IndexError) as exc:
        result = {
            "attribution": "insufficient",
            "payload": "unproven",
            "reason": str(exc),
        }
    return dict(result, timestamp_accuracy="unproven")
