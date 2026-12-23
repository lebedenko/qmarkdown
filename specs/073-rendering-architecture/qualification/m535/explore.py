"""Frozen workloads, independent verdicts and bounded result/flip races."""

from collections import Counter, deque
from dataclasses import asdict, dataclass, replace
from itertools import product

from m527 import check, digest, encode
from m533 import association
from m533.explore import Frame, events
from m534.explore import freeze, inventory

from .model import CONTRACTS, run


@dataclass(frozen=True)
class Frozen(Frame):
    supplied_id: int = 0
    supplied_seq: int = 0

    @property
    def public(self):
        return self.supplied_id

    @property
    def sequence(self):
        return self.supplied_seq


def restore(row):
    data = dict(row)
    token = data.pop("token")
    data["surfaces"] = tuple(data["surfaces"])
    public, seq = data.pop("public"), data.pop("sequence")
    frame = Frozen(**data, supplied_id=public, supplied_seq=seq)
    check(frame.flip == tuple(token), "frozen token")
    return frame


def extra():
    a, b = Frame(1), Frame(2)
    x = replace(a, asynchronous=True)
    lost = replace(a, result="discard")
    cancelled = replace(x, result="cancel")
    state = replace(b, observers=0)
    prefix = "commit1 queue1 "
    return {
        "legacy-success": ((a,), prefix + "sync1 flip1"),
        "legacy-page-flip-failure": (
            (replace(a, result="syncFail"),),
            prefix + "sync1 syncFail1",
        ),
        "failed-rearm": ((lost, state), prefix + "sync1 failedRearm2 flip1"),
        "no-primary": ((lost,), prefix + "noFlip1"),
        "original-primary": ((a,), prefix + "sync1 flip1"),
        "substituted-primary": ((lost,), prefix + "substitute1 flip1"),
        "max-bpc": ((a,), prefix + "atomicRetry1 sync1 flip1"),
        "before-return": ((a,), prefix + "reentrant1 flip1"),
        "callback-submit": ((a, b), prefix + "sync1 callback1 flip2"),
        "shutdown-queued": ((cancelled,), prefix + "async1 shutdown1 ready1 flip1"),
        "shutdown-submitted": ((cancelled,), prefix + "async1 ready1 shutdown1 flip1"),
        "two-pending": (
            (
                cancelled,
                replace(
                    cancelled,
                    number=2,
                    output="aux/1",
                    controller="other/1",
                    surfaces=("menu/1",),
                ),
            ),
            prefix + "async1 commit2 queue2 async2 shutdown1 flip2 ready1",
        ),
        "reassign": (
            (lost, replace(b, output="new/1")),
            prefix + "sync1 invalidate1 commit2 queue2 sync2 flip1 flip2",
        ),
        "rollover": (
            (a, replace(b, output="panel/2")),
            prefix + "sync1 flip1 remove1 commit2 queue2 sync2 flip1 flip2",
        ),
        "early-cancel": ((cancelled,), prefix + "async1 flip1 cancel1 ready1 flip1"),
    }


def injected():
    a = Frame(1, asynchronous=True)
    return {
        **{
            op: ((a,), f"commit1 queue1 async1 ready1 {op}1 flip1")
            for op in ("badID", "badOutput", "badPayload", "missing")
        },
        "early-failure": (
            (replace(a, result="fail"),),
            "commit1 queue1 async1 flip1 fail1 ready1",
        ),
        "stale-context": (
            (Frame(1), Frame(2, output="panel/2")),
            "commit1 queue1 sync1 flip1 remove1 commit2 queue2 sync2 inject1 flip2",
        ),
    }


LANES = (events("ready1"), events("flip1 flip1"), events("cancel1 cancel1"))
PREFIX = events("commit1 queue1 async1")
BACKENDS = ("atomic", "legacy", "wayland", "headless")


def negotiate(client, library, backend, version=1):
    if not client:
        return "historical"
    if not library or version != 1 or backend not in ("atomic", "legacy"):
        return "compatibility"
    return "strict"


def matrix():
    return {
        f"{int(h)}{int(a)}-{backend}": negotiate(h, a, backend)
        for h, a, backend in product((False, True), (False, True), BACKENDS)
    }


def routes():
    # Probe a queued-capable request. A zero-ID ENOTSUP permits a sync fallback.
    paths = {}
    for pair, mode in matrix().items():
        backend = pair.split("-", 1)[1]
        if mode != "strict":
            paths[pair] = ["commit"]
        elif backend == "legacy":
            paths[pair] = ["trackedSync"]
        else:
            paths[pair] = ["trackedAsync", "ENOTSUP", "trackedSync"]
    return paths


def definitions():
    return {
        "contracts": CONTRACTS,
        "matrix": matrix(),
        "routes": routes(),
        "lanes": LANES,
        "prefix": PREFIX,
        **{
            group: {
                name: (inventory(frames), events(path))
                for name, (frames, path) in cases.items()
            }
            for group, cases in (("contract", extra()), ("injected", injected()))
        },
    }


def operational(sim):
    client = {k: v for k, v in vars(sim.client).items() if k not in ("log", "visible")}
    return (freeze(client), freeze(vars(sim.drm)), freeze(sim.witnesses))


def races(stats):
    # Independent oracle: both success prerequisites must precede cancellation.
    work = deque([((0, 0, 0), PREFIX)])
    seen = set()
    while work:
        pos, path = work.popleft()
        ops = [op for op, _ in path]
        delivered = {"ready", "flip"} <= set(
            ops[: ops.index("cancel")] if "cancel" in ops else ops
        )
        frames = (
            Frame(1, asynchronous=True, result="presented" if delivered else "cancel"),
        )
        key = (
            pos,
            delivered,
            tuple(operational(run(frames, path, k)) for k in CONTRACTS),
        )
        if key in seen:
            stats["merged"] += 1
            continue
        seen.add(key)
        stats["states"] += 1
        if pos == tuple(map(len, LANES)):
            yield frames, path
        for i, lane in enumerate(LANES):
            if pos[i] < len(lane):
                advanced = list(pos)
                advanced[i] += 1
                work.append((tuple(advanced), path + (lane[pos[i]],)))


def workloads(prior, stats):
    for group, summary in prior["groups"].items():
        for name, case in summary["cases"].items():
            frames = tuple(restore(row) for row in case["workload"])
            yield group, name, frames, case["schedule"]
    for group, cases in (("contract", extra()), ("injected", injected())):
        for name, (frames, path) in cases.items():
            yield group, name, frames, events(path)
    for i, (frames, path) in enumerate(races(stats)):
        yield "races", str(i), frames, path


FAULTS = ("adversarial", "faults", "injected")


def compare(prior):
    groups = {}
    stats = Counter()
    for group, name, frames, path in workloads(prior, stats):
        summary = groups.setdefault(
            group,
            {
                "cases": {},
                "violations": {k: Counter() for k in CONTRACTS},
                "shortest": {k: {} for k in CONTRACTS},
            },
        )
        runs = {}
        for kind in CONTRACTS:
            sim = run(frames, path, kind)
            result = sim.score(frames)
            runs[kind] = result
            if group in ("extensions", "contract"):
                result["visible"] = digest(
                    encode(
                        [
                            asdict(x) if hasattr(x, "status") else x
                            for x in sim.client.visible
                        ]
                    )
                )
            summary["violations"][kind].update(result["violations"])
            shortest = summary["shortest"][kind]
            for error in result["violations"]:
                if error not in shortest or len(path) < len(
                    shortest[error]["schedule"]
                ):
                    shortest[error] = {"name": name, "schedule": path}
        summary["cases"][name] = {"schedule": path, "runs": runs}
        summary["count"] = len(summary["cases"])
    check(sum(groups[g]["count"] for g in prior["groups"]) == 466, "schedule count")
    passing = [
        k
        for k in CONTRACTS
        if all(not v["violations"][k] for g, v in groups.items() if g not in FAULTS)
    ]
    selected = next(iter(passing), None)
    timing = None
    if selected:
        frames = (Frame(1), Frame(2))
        sim = run(
            frames,
            events("commit1 queue1 sync1 flip1 commit2 queue2 sync2 flip2"),
            selected,
        )
        check(not sim.score(frames)["violations"], "association input")
        timing = association.associate(frames, sim.client.outcomes)
        check(encode(timing) == encode(prior["timing"]), "timing drift")
    return {
        "groups": groups,
        "selected": selected,
        "search": stats,
        "matrix": matrix(),
        "routes": routes(),
        "timing": timing,
    }
