"""Offline state transitions. The workload supplies the oracle separately."""

from dataclasses import dataclass, field

from m527 import check

MODELS = ("existing", "minimal", "strict")


@dataclass(frozen=True)
class Frame:
    # A workload declares the client commits sampled together and their outcome.
    number: int
    result: str = "presented"
    output: str = "panel/1"
    controller: str = "crtc/1"
    surfaces: tuple = ("app/1",)
    observers: int = 1
    asynchronous: bool = False
    buffer: int = 0
    target: int | None = None  # Explicit coalescing oracle, never used by dispatch.

    @property
    def public(self):
        return 100 + self.number if self.asynchronous else 0

    @property
    def flip(self):
        return (self.controller, 200 + self.number)

    @property
    def sequence(self):
        return 300 + self.number

    @property
    def owner(self):
        return (self.output, self.controller, self.number)

    def requests(self):
        for index, surface in enumerate(self.surfaces):
            for observer in range(self.observers):
                yield self.number * 100 + index * 10 + observer, (surface, self.number)


@dataclass
class Queue:
    model: str
    current: dict = field(default_factory=dict)
    queued: dict = field(default_factory=dict)
    primary: dict = field(default_factory=dict)
    pending: dict = field(default_factory=dict)
    armed: dict = field(default_factory=dict)
    waiting: set = field(default_factory=set)
    early: dict = field(default_factory=dict)
    outcomes: dict = field(default_factory=dict)
    violations: set = field(default_factory=set)
    log: list = field(default_factory=list)

    def key(self, f):
        return f.owner if self.model == "strict" else f.public

    def finish(self, request, status, completion=None):
        if request in self.outcomes:
            self.violations.add("single terminal")
            return
        self.current.pop(request, None)
        self.queued.pop(request, None)
        self.outcomes[request] = (status, completion)
        self.log.append((request, status, completion))

    def tag(self, f):
        for r, (commit, output, batch, tag) in list(self.queued.items()):
            if output != f.output:
                continue
            if self.model == "existing":
                if tag is None:
                    continue
            elif tag is not None or (self.model == "strict" and batch != f.number):
                continue
            if tag is not None and tag != self.key(f):
                self.violations.add("stable ownership")
            self.queued[r] = (commit, output, batch, self.key(f))
            self.log.append((r, "tag", self.key(f)))

    def drain(self, f, reason):
        for r, (commit, output, batch, tag) in list(self.queued.items()):
            if output != f.output:
                continue
            if reason == "reject":
                match = tag is None and (self.model != "strict" or batch == f.number)
            else:
                wildcard = reason in ("present", "negative") and self.model != "strict"
                match = tag == self.key(f) or (wildcard and tag is None)
            if not match:
                continue
            if reason in ("present", "negative") and batch != f.number:
                self.violations.add("unrelated completion")
            if reason == "present":
                self.finish(r, "presented", (commit, f.owner, f.flip, f.sequence))
            else:
                self.finish(r, "discarded")

    def release(self, f):
        self.armed.pop(f.controller, None)
        self.pending.pop(f.output, None)
        self.waiting.discard(f.flip)
        self.early.pop(f.flip, None)

    def step(self, op, f):
        out = f.output
        self.log.append((op, f.number))
        if op in ("commit", "append"):
            requests = list(f.requests())
            for r, commit in requests:
                self.log.append((r, "requested", commit[0]))
            if op == "commit":
                for r, commit in list(self.current.items()):
                    if commit[0] in f.surfaces:
                        self.finish(r, "discarded")
            for r, commit in requests:
                self.current[r] = commit
                self.log.append((r, "pending", commit))
        elif op in ("queue", "stage"):
            check(out not in self.pending, "busy")
            if op == "stage":
                check(not f.asynchronous and f.controller in self.armed, "staging")
            else:
                check(f.controller not in self.armed, "busy")
            for r, commit in list(self.current.items()):
                if commit[0] in f.surfaces:
                    self.queued[r] = (commit, out, f.number, None)
                    del self.current[r]
                    self.log.append((r, "queued", out, f.buffer))
        elif op == "blocked":
            check(out in self.pending, "missing pending frame")
        elif op in ("sync", "async"):
            check(out not in self.pending and f.controller not in self.armed, "busy")
            check(f.asynchronous == (op == "async"), "submission kind")
            if f.asynchronous:
                self.pending[out] = f.public
                self.waiting.add(f.flip)
            self.armed[f.controller] = f.flip
            self.log.append(("armed", f.public, f.flip))
            self.tag(f)
        elif op in ("repeat", "cursor"):
            check(
                f.buffer and self.primary.get(out) == f.buffer, "not a repeated buffer"
            )
            self.tag(f)
            # Same buffer, no new primary flip. Strict closes this batch here.
            if self.model == "strict":
                self.drain(f, "discard")
        elif op == "reject":
            self.drain(f, op)
        elif op in ("fail", "cancel", "syncFail", "invalidate", "remove"):
            if op in ("fail", "cancel") and self.pending.get(out) != f.public:
                self.log.append("stale result")
                return
            if op == "invalidate":
                if f.public:
                    self.drain(f, "negative")
                elif self.model == "strict":
                    self.drain(f, "discard")
            elif op != "remove" or f.public or self.model == "strict":
                self.drain(f, "discard")
            self.release(f)
        elif op == "ready":
            if self.pending.get(out) != f.public or f.flip not in self.waiting:
                self.log.append("stale result")
                return
            self.waiting.remove(f.flip)
            if f.flip in self.early:
                self.step("flip", self.early.pop(f.flip))
        elif op == "flip":
            if self.armed.get(f.controller) != f.flip:
                self.log.append("stale flip")
            elif f.flip in self.waiting:
                self.early[f.flip] = f
                self.log.append("saved early")
            else:
                self.primary[out] = f.buffer
                self.drain(f, "present")
                self.release(f)
        elif op == "destroy":
            for r, _ in f.requests():
                if r in self.current or r in self.queued:
                    self.finish(r, "destroyed")
        elif op in ("unmap", "skip"):
            for r, commit in list(self.current.items()):
                if commit[0] in f.surfaces:
                    self.finish(r, "discarded")
            if op == "unmap":
                for r, (commit, *_) in list(self.queued.items()):
                    if commit[0] in f.surfaces:
                        self.finish(r, "discarded")
        elif op == "seed":  # Fault injection only, pre-populated optional.
            for r, (commit, output, batch, _) in list(self.queued.items()):
                self.queued[r] = (commit, output, batch, self.key(f))
        elif op == "retag":
            self.tag(f)
        elif op == "inject":
            self.drain(f, "present")
        elif op in ("unsupported", "fenceRetry"):
            check(not f.asynchronous, "synchronous retry")
        else:
            raise ValueError(op)

    def assess(self, frames):
        # No queue state participates in building this inventory.
        expected = {r: (commit, f) for f in frames for r, commit in f.requests()}
        errors = self.violations.copy()
        if set(expected) != set(self.outcomes) or self.current or self.queued:
            errors.add("accounting")
        observers = {}
        results = {}
        for r, (commit, f) in expected.items():
            status, actual = self.outcomes.get(r, ("pending", None))
            if observers.setdefault(commit, (status, actual)) != (status, actual):
                errors.add("observers")
            target = frames[f.target - 1] if f.target else f
            correct = actual == (commit, target.owner, target.flip, target.sequence)
            if status == "presented":
                if not correct or f.result != "presented":
                    errors.add("association")
                    status = "incorrect"
                else:
                    status = "correct"
            if f.result == "presented" and status != "correct":
                errors.add("delivery")
            if (
                f.result in ("fail", "cancel", "syncFail")
                and actual
                and actual[1][2] > f.number
            ):
                errors.add("failed submission")
            if f.result != "presented" and status != (
                "destroyed" if f.result == "destroyed" else "discarded"
            ):
                errors.add("lifetime")
            results[r] = (status, actual)
        return {"violations": sorted(errors), "feedback": results, "trace": self.log}
