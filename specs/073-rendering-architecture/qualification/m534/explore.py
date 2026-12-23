"""Compare public ID, local serial and round-tripped identity."""

from collections import Counter, deque
from copy import deepcopy
from dataclasses import asdict, replace

from m527 import check, digest, encode
from m533 import association
from m533.explore import Frame, events

from .model import POLICIES, Simulation, run


class Replacement(Frame):
    @property
    def sequence(self):
        # Alternative histories have identical visible refresh payloads.
        return 301


class Reused(Frame):
    @property
    def public(self):
        return 101


def extensions():
    a, b, c = Frame(1), Frame(2), Frame(3)
    x = replace(a, asynchronous=True)
    start = "commit1 queue1 "
    sync = start + "sync1 "
    late = sync + "commit2 stage2 flip1 "
    state = Replacement(2, observers=0)
    direct = replace(a, buffer=8)
    repeated = replace(b, buffer=8)
    cases = {
        "state-preserved": ((a, state), sync + "retain2 flip1"),
        "state-replaced": (
            (replace(a, result="discard"), state),
            sync + "rearm2 flip1 flip2",
        ),
        "silent-invalidation": (
            (replace(a, result="discard"),),
            sync + "invalidate1 idle1",
        ),
        "two-resets": (
            (
                replace(a, result="discard"),
                replace(b, result="discard", controller="crtc/2"),
                replace(c, controller="crtc/3"),
            ),
            sync
            + "invalidate1 commit2 queue2 sync2 invalidate2 commit3 queue3 sync3 flip1 flip2 flip3",
        ),
        "stage-chain": ((a, b, c), late + "sync2 commit3 stage3 flip2 sync3 flip3"),
        "deferred-failure": (
            (a, replace(b, result="syncFail"), c),
            late + "sync2 fenceRetry2 syncFail2 commit3 queue3 sync3 flip3",
        ),
        "staged-removal": (
            (replace(a, result="discard"), replace(b, result="discard")),
            sync + "commit2 stage2 remove1 flip1",
        ),
        "abandon": ((replace(a, result="discard"),), start + "abandon1"),
        "cursor-primary": (
            (direct, repeated),
            sync + "flip1 commit2 queue2 cursorPrimary2 flip2",
        ),
        "cursor-only": (
            (direct, replace(repeated, result="discard")),
            sync + "flip1 commit2 queue2 cursor2",
        ),
        "direct-fallback": ((direct,), start + "directFail1 compose1 sync1 flip1"),
        "direct-abandoned": (
            (replace(direct, result="discard"),),
            start + "directFail1 abandon1",
        ),
        "direct-fallback-failed": (
            (replace(direct, result="syncFail"),),
            start + "directFail1 compose1 sync1 syncFail1",
        ),
        "fallback-retry": ((a,), start + "unsupported1 sync1 fenceRetry1 flip1"),
        "lost-surface": (
            (replace(x, result="discard"),),
            start + "async1 flip1 unmap1 ready1",
        ),
        "old-generation": (
            (
                replace(x, result="cancel"),
                Reused(2, output="panel/2", controller="crtc/2", asynchronous=True),
            ),
            start + "async1 remove1 commit2 queue2 async2 flip1 ready2 flip2",
        ),
    }
    for name, path in {
        "requested": "request1 withdraw1",
        "applied": "commit1 destroy1",
        "drawn": start + "destroy1 sync1 flip1",
        "accepted": start + "async1 destroy1 ready1 flip1",
        "submitted": start + "async1 ready1 destroy1 flip1",
        "early": start + "async1 flip1 destroy1 ready1",
    }.items():
        cases["destroy-" + name] = (
            (replace(x if "async" in path else a, result="destroyed"),),
            path,
        )
    cases["destroy-staged"] = (
        (a, replace(b, result="destroyed")),
        sync + "commit2 stage2 destroy2 flip1 sync2 flip2",
    )
    cases["destroy-after"] = ((a,), sync + "flip1 destroy1")
    return cases


def faults():
    a = Frame(1, asynchronous=True)
    b = Reused(2, asynchronous=True)
    return {
        "missing-cookie": (
            (Frame(1), Frame(2, observers=0)),
            "commit1 queue1 sync1 inject2 flip1",
        ),
        "old-async-id": (
            (a, b),
            "commit1 queue1 async1 ready1 flip1 commit2 queue2 async2 ready2 inject1 flip2",
        ),
    }


OUTPUTS = (
    Frame(1, asynchronous=True, surfaces=("app/1", "menu/1"), observers=2),
    Frame(
        2, output="external/1", controller="other/1", surfaces=("other/1",), observers=2
    ),
)
LANES = (
    events("commit1 queue1 async1 flip1 ready1"),
    events("commit2 queue2 sync2 flip2 flip2"),
)


def inventory(frames):
    return [
        dict(asdict(f), public=f.public, sequence=f.sequence, token=f.flip)
        for f in frames
    ]


def definitions():
    return {
        "outputs": inventory(OUTPUTS),
        "lanes": LANES,
        **{
            group: {
                name: (inventory(frames), path)
                for name, (frames, path) in cases.items()
            }
            for group, cases in (("extensions", extensions()), ("faults", faults()))
        },
    }


def freeze(value):
    if isinstance(value, dict):
        return frozenset((k, freeze(v)) for k, v in value.items())
    if isinstance(value, list):
        return tuple(value)
    if isinstance(value, set):
        return frozenset(value)
    return value


def state(sim):
    # Only diagnostics are irrelevant to future transitions.
    fields = {k: v for k, v in vars(sim).items() if k not in ("log", "policy")}
    fields["policy"] = {
        k: v for k, v in vars(sim.policy).items() if k != "observations"
    }
    return freeze(fields)


def interleave(stats):
    work = deque([((0, 0), (), [Simulation(k) for k in POLICIES])])
    seen = set()
    while work:
        positions, path, sims = work.popleft()
        key = (positions, tuple(state(s) for s in sims))
        if key in seen:
            stats["merged"] += 1
            continue
        stats["states"] += 1
        seen.add(key)
        if positions == tuple(map(len, LANES)):
            yield path, sims
            continue
        for index, lane in enumerate(LANES):
            if positions[index] == len(lane):
                continue
            op, n = lane[positions[index]]
            children = deepcopy(sims)
            for sim in children:
                sim.step(op, OUTPUTS[n - 1])
            advanced = list(positions)
            advanced[index] += 1
            work.append((tuple(advanced), path + ((op, n),), children))


def scenarios(prior, stats):
    for group, summary in prior["groups"].items():
        for name, case in summary["cases"].items():
            frames = tuple(Frame(**f) for f in case["frames"])
            yield group, name, frames, case["schedule"], None
    for group, cases in (("extensions", extensions()), ("faults", faults())):
        for name, (frames, path) in cases.items():
            yield group, name, frames, events(path), None
    for i, (path, sims) in enumerate(interleave(stats)):
        yield "outputs", str(i), OUTPUTS, path, sims


def compare(prior):
    groups = {}
    stats = Counter()
    for group, name, frames, path, sims in scenarios(prior, stats):
        summary = groups.setdefault(
            group,
            {
                "cases": {},
                "violations": {k: Counter() for k in POLICIES},
                "shortest": {k: {} for k in POLICIES},
            },
        )
        runs = {}
        for sim in sims or [run(frames, path, k) for k in POLICIES]:
            kind = sim.model
            result = sim.assess(frames)
            runs[kind] = result
            summary["violations"][kind].update(result["violations"])
            shortest = summary["shortest"][kind]
            for error in result["violations"]:
                if error not in shortest or len(path) < len(
                    shortest[error]["schedule"]
                ):
                    shortest[error] = {"name": name, "schedule": path}
        summary["cases"][name] = {
            "workload": inventory(frames),
            "schedule": path,
            "runs": runs,
        }
        summary["count"] = len(summary["cases"])
    pair = groups["extensions"]["cases"]
    for kind in ("A", "B"):
        check(
            pair["state-preserved"]["runs"][kind]["visible"]
            == pair["state-replaced"]["runs"][kind]["visible"],
            "distinguishable state histories",
        )
    passing = [
        k
        for k in POLICIES
        if all(
            not g["violations"][k]
            for group, g in groups.items()
            if group not in ("adversarial", "faults")
        )
    ]
    selected = passing[0] if passing else None
    frames = (Frame(1), Frame(2))
    rows = (
        run(
            frames,
            events("commit1 queue1 sync1 flip1 commit2 queue2 sync2 flip2"),
            selected,
        ).outcomes
        if selected
        else {}
    )
    # Changing call order avoids the overlap, but changes which submission wins.
    control = (Frame(1), Frame(2, observers=0))
    order = events("commit1 queue1 sync1 defer2 flip1 flushState2 flip2")
    serialized = run(control, order, "B").assess(control)
    return {
        "serializationControl": {"schedule": order, "run": serialized},
        "groups": groups,
        "selected": selected,
        "outputs": stats,
        "inherited": prior["exploration"],
        "reproduced": {
            g: summary["violations"] for g, summary in prior["groups"].items()
        },
        "timing": association.associate(frames, rows) if selected else None,
        "definitions": digest(encode(definitions())),
    }
