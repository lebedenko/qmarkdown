"""M5.34 policies over M5.33 surface and DRM transitions."""

from dataclasses import dataclass, field

from m527 import check
from m533.model import Queue

POLICIES = ("A", "B", "C")


@dataclass
class Policy:
    """Only public observations enter here. No Frame, sequence or oracle."""

    kind: str
    serial: int = 0
    drawn: dict = field(default_factory=dict)
    submitted: dict = field(default_factory=dict)
    ambiguous: set = field(default_factory=set)
    observations: list = field(default_factory=list)

    def draw(self, out):
        check(out not in self.drawn, "staged batch collision")
        self.serial += 1
        self.drawn[out] = self.serial
        return self.serial

    def accept(self, out, public):
        batch = self.drawn.pop(out)
        self.observations.append(("submit", out, public))
        # A promotes the whole isolated draw list under the public ID.
        # B keeps its own serial. C also passes that serial to the backend.
        key = public if self.kind == "A" else batch
        self.submitted.setdefault((out, public), []).append(key)
        return key

    def state_commit(self, out):
        # No buffer, success, pendingPageFlip true before and after.
        self.observations.append(("state", out, True, True, True))
        if self.kind == "B" and (out, 0) in self.submitted:
            self.ambiguous.add(out)

    def terminal(self, out, public, cookie, presented):
        self.observations.append(("terminal", out, public, cookie, presented))
        slot = (out, public)
        keys = self.submitted.get(slot, [])
        if self.kind == "C":
            if cookie is None or cookie not in keys:
                return [], False
            keys.remove(cookie)
            matched = [cookie]
        else:
            matched = keys.copy()
            keys.clear()
        if not keys:
            self.submitted.pop(slot, None)
        if out in self.ambiguous and public == 0:
            self.ambiguous.remove(out)
            presented = False
        return matched, presented


@dataclass
class Simulation(Queue):
    """Backend tokens are private. Only candidate C gets an echoed cookie."""

    # Immutable synthetic wire history, including tokens for stale injections.
    cookies: dict = field(default_factory=dict)
    fallback: dict = field(default_factory=dict)
    deferred: set = field(default_factory=set)
    requested: dict = field(default_factory=dict)
    policy: Policy = field(init=False)

    def __post_init__(self):
        check(self.model in POLICIES, "candidate")
        self.policy = Policy(self.model)

    def close(self, out, keys, completion=None):
        for r, (commit, output, origin, tag) in list(self.queued.items()):
            if output != out or tag not in keys:
                continue
            if completion is None:
                self.finish(r, "discarded")
            else:
                # Ground truth is attached for scoring only AFTER selection.
                owner, _, _ = completion
                if origin != owner[2]:
                    self.violations.add("unrelated completion")
                self.finish(r, "presented", (commit, *completion))

    def drop_draw(self, out):
        batch = self.policy.drawn.pop(out)
        self.close(out, [("draw", batch)])

    def tag(self, f):
        out = f.output
        batch = self.policy.drawn[out]
        key = self.policy.accept(out, f.public)
        if self.model == "C":
            self.cookies[f.flip] = key
        for r, (commit, output, origin, tag) in list(self.queued.items()):
            if output == out and tag == ("draw", batch):
                self.queued[r] = (commit, out, origin, ("submitted", key))
                self.log.append((r, "submitted", key))

    def drain(self, f, reason):
        cookie = self.cookies.get(f.flip)
        keys, deliver = self.policy.terminal(
            f.output, f.public, cookie, reason == "present"
        )
        completion = (f.owner, f.flip, f.sequence) if deliver else None
        self.close(f.output, [("submitted", k) for k in keys], completion)

    def reconcile(self, out):
        # B can observe a cleared scheduler flag at a quiescent boundary.
        if self.model == "B" and (out, 0) in self.policy.submitted:
            keys, _ = self.policy.terminal(out, 0, None, False)
            self.close(out, [("submitted", k) for k in keys])

    def step(self, op, f):
        out = f.output
        if op in ("queue", "stage"):
            super().step(op, f)
            batch = self.policy.draw(out)
            for r, (commit, output, origin, tag) in list(self.queued.items()):
                if output == out and tag is None:
                    self.queued[r] = (commit, out, origin, ("draw", batch))
            return
        if op == "cursorPrimary":
            check(f.buffer and self.primary.get(out) == f.buffer, "cursor plus primary")
            self.log.append((op, f.number))
            op = "sync"
        if op in ("sync", "async"):
            if f.controller not in self.armed:
                self.reconcile(out)
            super().step(op, f)
            return
        if op not in (
            "request",
            "withdraw",
            "repeat",
            "cursor",
            "reject",
            "remove",
            "invalidate",
            "retain",
            "rearm",
            "seed",
            "retag",
            "inject",
            "directFail",
            "compose",
            "abandon",
            "idle",
            "defer",
            "flushState",
        ):
            super().step(op, f)
            return
        self.log.append((op, f.number))
        if op == "request":
            self.requested.update(f.requests())
        elif op == "withdraw":
            for r, _ in f.requests():
                self.requested.pop(r)
                self.finish(r, "destroyed")
        elif op in ("repeat", "cursor", "reject", "abandon"):
            if op in ("repeat", "cursor"):
                check(f.buffer and self.primary.get(out) == f.buffer, "repeated buffer")
            if out in self.fallback:
                batch, _, _ = self.fallback.pop(out)
                self.close(out, [("draw", batch)])
            else:
                self.drop_draw(out)
        elif op == "directFail":
            # Synchronous failure before fallback retains the same drawn batch.
            check(
                out in self.policy.drawn and out not in self.pending, "direct fallback"
            )
            self.fallback[out] = (
                self.policy.drawn.pop(out),
                tuple(f.requests()),
                f.buffer,
            )
        elif op == "compose":
            batch, requests, buffer = self.fallback.pop(out)
            check(
                out not in self.policy.drawn
                and (requests, buffer) == (tuple(f.requests()), f.buffer),
                "fallback content",
            )
            self.policy.drawn[out] = batch
            self.log.append(("retained", batch))
        elif op == "remove":
            self.deferred.discard(out)
            self.fallback.pop(out, None)
            if out in self.policy.drawn:
                self.drop_draw(out)
            for output, public in list(self.policy.submitted):
                if output == out:
                    del self.policy.submitted[(output, public)]
            self.policy.ambiguous.discard(out)
            for r, (_, output, _, _) in list(self.queued.items()):
                if output == out:
                    self.finish(r, "discarded")
            self.release(f)
        elif op == "invalidate":
            if f.public or self.model == "C":
                self.drain(f, "negative")
            self.release(f)
        elif op == "idle":
            check(f.controller not in self.armed, "flip still pending")
            self.reconcile(out)
        elif op == "defer":
            check(f.controller in self.armed, "nothing to defer behind")
            self.deferred.add(out)
            self.policy.observations.append(("defer", out))
        elif op == "flushState":
            check(f.controller not in self.armed, "state still blocked")
            self.deferred.remove(out)
            self.policy.observations.append(("state", out, False, True, True))
            self.armed[f.controller] = f.flip
        elif op in ("retain", "rearm"):
            check(
                f.controller in self.armed and out not in self.pending, "state overlap"
            )
            self.policy.state_commit(out)
            if op == "rearm":
                old = self.armed[f.controller]
                if self.model == "C":
                    keys, _ = self.policy.terminal(out, 0, self.cookies[old], False)
                    self.close(out, [("submitted", k) for k in keys])
                self.armed[f.controller] = f.flip
                # No feedback batch belongs to the independent state commit.
        elif op == "inject":
            self.drain(f, "present")
        elif op == "seed":
            check((out, f.public) in self.policy.submitted, "expected populated tag")
        elif op == "retag":
            # No public mutation of a submitted list in any design.
            self.log.append("immutable")

    def assess(self, frames):
        result = super().assess(frames)
        if (
            self.requested
            or self.deferred
            or self.fallback
            or self.policy.drawn
            or self.policy.submitted
            or self.armed
            or self.early
            or self.waiting
            or self.policy.ambiguous
            or self.pending
        ):
            result["violations"] = sorted(
                set(result["violations"]) | {"unretired state"}
            )
        result["visible"] = self.policy.observations
        return result


def run(frames, path, kind):
    sim = Simulation(kind)
    for op, n in path:
        sim.step(op, frames[n - 1])
    return sim
