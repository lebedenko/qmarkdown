"""Two endpoints and a harness. Only the harness can join a delivery to a flip."""

from dataclasses import dataclass, field, replace

from m527 import check
from m533.model import Frame, Queue

CONTRACTS = {
    "A": "public ID plus displaced/invalidated notices",
    "B": "optional per-attempt terminal callback with opaque context",
    "C": "attempt key in submission, result and presentation structures",
}


@dataclass(frozen=True)
class Notice:
    output: str
    public: int
    key: tuple | None
    status: str
    sequence: int | None = None


@dataclass
class Client(Queue):
    """Reuse only surface transitions and scoring. Never inspect a DRM slot."""

    draws: dict = field(default_factory=dict)
    attempts: dict = field(default_factory=dict)
    slots: dict = field(default_factory=dict)
    provisional: set = field(default_factory=set)
    saved: dict = field(default_factory=dict)
    requests: set = field(default_factory=set)
    serials: dict = field(default_factory=dict)
    closed: list = field(default_factory=list)
    visible: list = field(default_factory=list)

    def surface(self, op, content):
        out = content.output
        if op == "request":
            self.requests.update(r for r, _ in content.requests())
        elif op == "withdraw":
            for r, _ in content.requests():
                self.requests.remove(r)
                self.finish(r, "destroyed")
        elif op in ("queue", "stage"):
            check(out not in self.draws, "draw collision")
            self.serials[out] = self.serials.get(out, 0) + 1
            batch = (out, self.serials[out])
            self.draws[out] = batch
            for r, commit in list(self.current.items()):
                if commit[0] in content.surfaces:
                    self.queued[r] = (commit, out, content.number, batch)
                    del self.current[r]
        else:
            super().step(op, content)

    def finish_batch(self, batch, completion=None):
        for r, (commit, _, _, tag) in list(self.queued.items()):
            if tag == batch:
                if completion is None:
                    self.finish(r, "discarded")
                else:
                    self.finish(r, "presented", (commit, *completion))

    def begin(self, out):
        batch = self.draws[out]
        attempt = self.attempts.get(batch, 0) + 1
        self.attempts[batch] = attempt
        key = (*batch, attempt)
        self.provisional.add(key)
        self.slots[key] = 0
        return key

    def resolve(self, key, accepted, public=0):
        self.visible.append(("return", key, accepted, public))
        self.provisional.remove(key)
        saved = self.saved.pop(key, None)
        if not accepted:
            del self.slots[key]
            return
        self.slots[key] = public
        self.draws.pop(key[0])
        if saved:
            self.consume(key, *saved)

    def receive(self, notice, index, context=None):
        self.visible.append(notice)
        if self.model == "A":
            keys = [
                k
                for k, v in self.slots.items()
                if (k[0], v) == (notice.output, notice.public)
            ]
            if len(keys) != 1:
                return
            key = keys[0]
        else:
            key = context if self.model == "B" else notice.key
        if (
            key not in self.slots
            or key[0] != notice.output
            or self.slots[key] != notice.public
        ):
            return
        if notice.status not in ("present", "discard", "cancel") or (
            notice.status == "present"
        ) != (notice.sequence is not None):
            return
        if key in self.provisional:
            self.saved.setdefault(key, (notice, index))
        else:
            self.consume(key, notice, index)

    def consume(self, key, notice, index):
        del self.slots[key]
        self.closed.append((key, notice.status))
        # Opaque event index for post-run scoring. No lookup during dispatch.
        completion = (index, notice.sequence) if notice.status == "present" else None
        self.finish_batch(key[:2], completion)


@dataclass
class Backend:
    kind: str
    armed: dict = field(default_factory=dict)
    waiting: set = field(default_factory=set)
    early: set = field(default_factory=set)
    leases: dict = field(default_factory=dict)
    tracked: set = field(default_factory=set)
    accepted: list = field(default_factory=list)
    terminals: list = field(default_factory=list)
    wire: list = field(default_factory=list)

    def submit(self, f, key, op):
        self.accepted.append(f.flip)
        if op in ("noFlip", "substitute"):
            self.terminals.append((f.flip, "discard"))
            if key is not None:
                self.leases[f.flip] = key
                self.emit(f, "discard")
                self.leases.pop(f.flip)
            if op == "substitute":
                self.arm(f, None)
        else:
            self.tracked.add(f.flip)
            self.arm(f, key)
        if op == "reentrant":
            self.complete(f, "flip")
        return f.public

    def failed_arm(self, f):
        # Distinct ioctl token. Failure revokes the provisional slot only.
        trial = replace(f, number=f.number + 1000)
        self.arm(trial, None)
        del self.armed[trial.controller]
        self.complete(trial, "flip")

    def emit(self, f, status):
        key = self.leases.get(f.flip)
        if self.kind != "A" and key is None:
            return
        self.wire.append(
            Notice(
                f.output,
                f.public,
                key,
                status,
                f.sequence if status == "present" else None,
            )
        )

    def current(self, f):
        slot = self.armed.get(f.controller)
        return slot is not None and slot.flip == f.flip and slot.output == f.output

    def retire(self, f, status):
        if not self.current(f):
            return
        del self.armed[f.controller]
        self.waiting.discard(f.flip)
        self.early.discard(f.flip)
        self.emit(f, status)
        self.leases.pop(f.flip, None)
        if f.flip in self.tracked:
            self.tracked.remove(f.flip)
            self.terminals.append((f.flip, status))

    def arm(self, f, key):
        check(f.controller not in self.armed, "silent replacement")
        self.armed[f.controller] = f
        if key is not None:
            self.leases[f.flip] = key
        if f.asynchronous:
            self.waiting.add(f.flip)

    def complete(self, f, op):
        if not self.current(f):
            return
        f = self.armed[f.controller]
        if op == "flip":
            if f.flip in self.waiting:
                self.early.add(f.flip)
            else:
                self.retire(f, "present")
        elif op == "ready":
            self.waiting.discard(f.flip)
            if f.flip in self.early:
                self.retire(f, "present")
        elif op in ("invalidate", "fail"):
            self.retire(f, "discard")
        else:
            self.retire(f, "cancel")


@dataclass
class Run:
    kind: str
    frames: tuple
    client: Client = field(init=False)
    drm: Backend = field(init=False)
    # Private instrumentation. A notice never includes the owner or flip.
    witnesses: list = field(default_factory=list)
    expected: dict = field(default_factory=dict)
    retry: dict = field(default_factory=dict)
    stale: dict = field(default_factory=dict)

    def __post_init__(self):
        self.client = Client(self.kind)
        self.drm = Backend(self.kind)

    def deliver(self, f, callback=None):
        while self.drm.wire:
            event = self.drm.wire.pop(0)
            self.witnesses.append((f.owner, f.flip))
            context = None
            if self.kind == "B":
                context, event = event.key, replace(event, key=None)
            before = len(self.client.closed)
            self.client.receive(event, len(self.witnesses) - 1, context)
            if callback and len(self.client.closed) > before:
                callback()

    def step(self, op, f):
        # Only workload inputs enter the backend. Targets and results are oracle-only.
        f = replace(f, result="", target=None)
        c, b, out = self.client, self.drm, f.output
        if op in (
            "commit",
            "append",
            "destroy",
            "unmap",
            "skip",
            "request",
            "withdraw",
            "queue",
            "stage",
        ):
            # Strip all backend fields and expected outcomes.
            c.surface(
                op,
                Frame(f.number, output=out, surfaces=f.surfaces, observers=f.observers),
            )
        elif op in ("repeat", "cursor", "abandon"):
            c.finish_batch(c.draws.pop(out))
        elif op in ("blocked", "idle", "seed", "retag", "compose"):
            # No transfer on blocked work, fallback resampling or public retag.
            if op == "blocked":
                check(any(k[0] == out for k in c.slots), "unblocked")
            elif op == "compose":
                check(out in c.draws, "lost direct batch")
            elif op == "seed":
                check(c.slots, "missing slot")
        elif op in (
            "unsupported",
            "reject",
            "directFail",
            "fenceRetry",
            "syncFail",
            "atomicRetry",
        ):
            key = c.begin(out)
            if op == "atomicRetry":
                b.failed_arm(f)
                self.retry[out] = key
            else:
                if op in ("syncFail", "fenceRetry"):
                    b.failed_arm(f)
                c.resolve(key, False)
                if op in ("reject", "syncFail"):
                    c.finish_batch(c.draws.pop(out))
        elif op in (
            "sync",
            "cursorPrimary",
            "async",
            "reentrant",
            "noFlip",
            "substitute",
        ):
            key = self.retry.pop(out, None) or c.begin(out)
            self.expected[f.flip] = key
            wire_key = None if self.kind == "A" else key
            self.stale[f.flip] = wire_key
            public = b.submit(f, wire_key, op)
            if op == "reentrant":
                self.deliver(f)
            c.resolve(key, True, public)
            self.deliver(f)
        elif op in ("retain", "rearm", "failedRearm"):
            prior = b.armed[f.controller]
            if op != "retain":
                b.retire(prior, "discard")
                if op == "rearm":
                    b.arm(f, None)
                else:
                    b.failed_arm(f)
                self.deliver(prior)
            c.visible.append(("state", out, op != "failedRearm"))
        elif op in ("inject", "badID", "badOutput", "badPayload", "missing"):
            event = Notice(out, f.public, self.stale.get(f.flip), "present", f.sequence)
            if op == "badID":
                event = replace(event, public=f.public + 1)
            elif op == "badOutput":
                event = replace(event, output="wrong")
            elif op == "badPayload":
                event = replace(event, sequence=None)
            elif op == "missing":
                event = replace(event, key=None)
            b.wire.append(event)
            self.deliver(f)
        elif op == "callback":

            def submit_next():
                check(not c.slots, "callback before detach")
                for action in ("commit", "queue", "sync"):
                    self.step(action, self.frames[1])

            b.complete(f, "flip")
            self.deliver(f, submit_next)
        elif op in (
            "remove",
            "shutdown",
            "flip",
            "ready",
            "fail",
            "cancel",
            "invalidate",
        ):
            if op in ("remove", "shutdown"):
                for frame in self.frames:
                    if op == "shutdown" or frame.output == out:
                        b.complete(replace(frame, result="", target=None), op)
                        self.deliver(frame)
                        if frame.output in c.draws:
                            c.finish_batch(c.draws.pop(frame.output))
            else:
                b.complete(f, op)
                self.deliver(f)
        else:
            raise ValueError(op)

    def score(self, frames):
        c, b = self.client, self.drm
        for r, (status, actual) in list(c.outcomes.items()):
            if actual:
                commit, index, seq = actual
                c.outcomes[r] = (status, (commit, *self.witnesses[index], seq))
        if (
            c.requests
            or c.draws
            or c.slots
            or c.saved
            or c.provisional
            or self.retry
            or b.armed
            or b.leases
            or b.waiting
            or b.early
            or b.wire
            or b.tracked
        ):
            c.violations.add("unretired state")
        terminals = [
            (self.expected[token], status)
            for token, status in b.terminals
            if token in self.expected
        ]
        if (
            len(terminals) != len(b.terminals)
            or sorted(b.accepted) != sorted(self.expected)
            or sorted(k for k, _ in terminals) != sorted(self.expected.values())
            or sorted(terminals) != sorted(c.closed)
        ):
            c.violations.add("submission accounting")
        result = c.assess(frames)
        del result["trace"]
        result.update(accepted=len(b.accepted), closed=c.closed)
        return result


def run(frames, path, kind):
    sim = Run(kind, frames)
    for i, (op, n) in enumerate(path):
        # Frozen schedules spell a synchronous attempt before its return.
        if (
            op == "sync"
            and i + 1 < len(path)
            and path[i + 1][0] in ("fenceRetry", "syncFail")
        ):
            continue
        sim.step(op, frames[n - 1])
        if op == "fenceRetry" and path[i + 1][0] != "syncFail":
            sim.step("sync", frames[n - 1])
    return sim
