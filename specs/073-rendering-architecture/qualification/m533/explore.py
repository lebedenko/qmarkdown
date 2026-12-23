"""Bounded schedule generator and focused source-path regressions."""

from collections import Counter, deque
from copy import deepcopy
from dataclasses import asdict, replace
from itertools import product

from m527 import digest, encode

from .model import MODELS, Frame, Queue

# Each route declares its oracle before execution.
ROUTES = {
    "sync": ("presented", "sync flip"),
    "async": ("presented", "async ready flip"),
    "early": ("presented", "async flip ready"),
    "fail": ("fail", "async fail"),
    "cancel": ("cancel", "async cancel"),
    "syncFail": ("syncFail", "sync syncFail"),
    "reject": ("reject", "reject"),
}


def events(text):
    return tuple((word[:-1], int(word[-1])) for word in text.split())


def focused():
    a, b = Frame(1), Frame(2)
    async_a = replace(a, asynchronous=True)
    recovery = "commit2 queue2 sync2 flip2"
    start = "commit1 queue1 "
    other = replace(b, output="external/1", controller="other/1", surfaces=("other/1",))
    return {
        "serialized": (
            (async_a, b),
            start + "async1 commit2 blocked2 ready1 blocked1 flip1 queue2 sync2 flip2",
        ),
        "fallback": ((a,), start + "unsupported1 sync1 flip1"),
        "retry": ((a,), start + "sync1 fenceRetry1 flip1"),
        "duplicates": (
            (async_a, b),
            start + "async1 flip1 ready1 ready1 commit2 queue2 sync2 flip1 flip2 flip2",
        ),
        "direct-new": ((replace(a, buffer=41),), start + "sync1 flip1"),
        "reused-zero": ((a, b), start + "sync1 flip1 " + recovery),
        "observers": (
            (replace(a, observers=2, surfaces=("app/1", "popup/1")),),
            start + "sync1 flip1",
        ),
        "agreement-on-failure": (
            (replace(async_a, result="fail", observers=2), b),
            start + "async1 fail1 " + recovery,
        ),
        "two-outputs": (
            (async_a, other),
            start + "async1 commit2 queue2 sync2 ready1 flip2 flip1",
        ),
        "no-buffer-append": (
            (replace(a, target=2), b),
            "commit1 append2 queue2 sync2 flip2",
        ),
        "late-render": ((a, b), start + "sync1 commit2 stage2 flip1 sync2 flip2"),
        "staged": ((a, b), start + "commit2 sync1 flip1 queue2 sync2 flip2"),
        "retry-failure": (
            (replace(a, result="syncFail"), b),
            start + "sync1 fenceRetry1 syncFail1 " + recovery,
        ),
        "cancel-recovery": (
            (replace(async_a, result="cancel"), b),
            start + "async1 cancel1 " + recovery,
        ),
        "replacement": ((replace(a, result="discard"), b), "commit1 " + recovery),
        "recreation": (
            (replace(a, result="discard"), replace(b, surfaces=("app/2",))),
            start + "sync1 unmap1 flip1 " + recovery,
        ),
        "resource": ((replace(a, result="destroyed"),), start + "sync1 destroy1 flip1"),
        "skipped": ((replace(a, result="discard"),), "commit1 skip1"),
        "missing": ((replace(a, observers=0),), start + "sync1 flip1"),
        "negative": (
            (replace(async_a, result="discard"),),
            start + "async1 ready1 invalidate1 flip1",
        ),
        "disconnect": (
            (
                replace(async_a, result="cancel"),
                replace(b, output="panel/2", controller="crtc/2"),
            ),
            start + "async1 remove1 commit2 queue2 sync2 flip1 fail1 flip2 unmap1",
        ),
        "controller": (
            (replace(a, result="discard"), replace(b, controller="crtc/2")),
            start + "sync1 invalidate1 commit2 queue2 sync2 flip1 flip2",
        ),
        **{
            op: (
                (
                    replace(a, buffer=41),
                    replace(b, result="discard", buffer=41),
                    Frame(3, buffer=42),
                ),
                start + f"sync1 flip1 commit2 queue2 {op}2 commit3 queue3 sync3 flip3",
            )
            for op in ("repeat", "cursor")
        },
    }


def adversarial():
    a, b = Frame(1), Frame(2, observers=0, asynchronous=True)
    return {
        "wildcard": ((a, b), "commit1 queue1 inject2 sync1 flip1"),
        "populated-tag": ((a, b), "commit1 queue1 sync1 seed1 retag2 flip1"),
        "zero-alias": (
            (a, replace(b, asynchronous=False)),
            "commit1 queue1 sync1 inject2 flip1",
        ),
    }


def execute(frames, schedule, model):
    q = Queue(model)
    for op, n in schedule:
        q.step(op, frames[n - 1])
    return q


def interleave(routes, stats):
    """Breadth first, with an optional late draw before a synchronous flip."""
    frames = []
    steps = []
    for n, route in enumerate(routes, 1):
        result, actions = ROUTES[route]
        frames.append(Frame(n, result, asynchronous=actions.startswith("async")))
        steps.extend((op, n) for op in ("queue " + actions).split())
    can_stage = all(route in ("sync", "syncFail") for route in routes)
    work = deque([(0, 0, (), [Queue(m) for m in MODELS])])
    seen = set()
    while work:
        i, applied, path, queues = work.popleft()
        # Within a fixed workload, history is irrelevant once all live state,
        # terminal observations and violation flags agree.
        staged = bool(path and path[-1][0] == "stage")
        key = (
            i,
            applied,
            staged,
            tuple(
                (
                    tuple(q.current.items()),
                    tuple(q.queued.items()),
                    tuple(q.primary.items()),
                    tuple(q.pending.items()),
                    tuple(q.armed.items()),
                    frozenset(q.waiting),
                    tuple(q.early.items()),
                    tuple(q.outcomes.items()),
                    frozenset(q.violations),
                )
                for q in queues
            ),
        )
        if key in seen:
            stats["merged"] += 1
            continue
        seen.add(key)
        stats["states"] += 1
        if i == len(steps):
            yield frames, path, queues
            continue
        op, n = steps[i]
        choices = []
        if staged:
            # The draw already consumed the next queue step.
            choices.append(("flip", n, i + 2, applied))
        elif n <= applied:
            choices.append((op, n, i + 1, applied))
            if can_stage and op == "flip" and applied == n + 1:
                choices.append(("stage", n + 1, i, applied))
        # Submission and immediate errors are synchronous with drawing.
        if applied < len(frames) and (
            applied < n or applied == n and op in ("ready", "flip", "fail", "cancel")
        ):
            choices.append(("commit", applied + 1, i, applied + 1))
        for action, num, next_i, next_applied in choices:
            children = deepcopy(queues)
            for q in children:
                q.step(action, frames[num - 1])
            work.append((next_i, next_applied, path + ((action, num),), children))


def definitions():
    return {
        "routes": ROUTES,
        "bound": 3,
        **{
            group: {
                name: ([asdict(f) for f in frames], path)
                for name, (frames, path) in cases.items()
            }
            for group, cases in (("focused", focused()), ("adversarial", adversarial()))
        },
    }


def compare(group, stats):
    counts = {m: Counter() for m in MODELS}
    shortest = {m: {} for m in MODELS}
    cases = {}

    def record(name, frames, path, queues):
        runs = {}
        for q in queues:
            run = q.assess(frames)
            runs[q.model] = run
            counts[q.model].update(run["violations"])
            for violation in run["violations"]:
                best = shortest[q.model].get(violation)
                if not best or len(path) < len(best["schedule"]):
                    shortest[q.model][violation] = {"case": name, "schedule": path}
        cases[name] = {
            "frames": [asdict(f) for f in frames],
            "schedule": path,
            "models": runs,
        }

    if group == "bounded":
        for size in range(1, 4):
            for routes in product(ROUTES, repeat=size):
                for j, (frames, path, queues) in enumerate(interleave(routes, stats)):
                    record("/".join(routes) + f"#{j}", frames, path, queues)
    else:
        for name, (frames, text) in (
            focused() if group == "focused" else adversarial()
        ).items():
            path = events(text)
            record(name, frames, path, [execute(frames, path, m) for m in MODELS])
    return {
        "count": len(cases),
        "violations": counts,
        "shortest": shortest,
        "cases": cases,
    }


def explore():
    stats = Counter()
    groups = {
        group: compare(group, stats) for group in ("bounded", "focused", "adversarial")
    }
    passing = [
        m
        for m in MODELS
        if all(not groups[g]["violations"][m] for g in ("bounded", "focused"))
    ]
    return {
        "groups": groups,
        "exploration": stats,
        "selected": passing[0] if passing else None,
        "definitions": digest(encode(definitions())),
    }
