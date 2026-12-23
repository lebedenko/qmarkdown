"""Frozen inputs cross the process boundary without targets or expected results."""

import json
import subprocess
from collections import Counter

import m535
from m527 import check, digest, encode, read, safe
from m533 import association
from m533.model import Queue
from m535.explore import FAULTS, workloads

MANIFEST = "88e02f5c4e39cf035b801e9599419a166d67e818887d817e147a966e45ab725c"
REPORT = "118b5838d3aa9fe7974a65fd998fe168f11a6a9fee2208c54fbfa5454a6b379a"


def history():
    root = m535.BASE
    for path, sha in [
        ("manifest.json", MANIFEST),
        *((f"replay/{n}/report.json", REPORT) for n in ("one", "two")),
    ]:
        safe((root / path).parent)
        check(digest(read(root / path)) == sha, "M5.35 pin")
    identity, prior = m535.verified(root)
    check(
        identity == MANIFEST and digest(m535.report(identity, prior)) == REPORT,
        "M5.35 reconstruction",
    )
    return prior


def steps(path):
    for i, (op, n) in enumerate(path):
        following = path[i + 1][0] if i + 1 < len(path) else None
        if op == "sync" and following in ("fenceRetry", "syncFail"):
            continue
        yield op, n
        if op == "fenceRetry" and following != "syncFail":
            yield "sync", n


def inputs(cases):
    lines = []
    for _, _, frames, path in cases:
        lines.append(str(len(frames)))
        for f in frames:
            requests = iter(f.requests())
            row = [
                f.number,
                f.output,
                f.controller,
                f.flip[1],
                f.public,
                f.sequence,
                int(f.asynchronous),
                len(f.surfaces),
                f.observers,
            ]
            for surface in f.surfaces:
                row.append(surface)
                row.extend(next(requests)[0] for _ in range(f.observers))
            lines.append(" ".join(map(str, row)))
        lines.extend(f"{op} {n}" for op, n in steps(path))
        lines.append("end")
    return "\n".join(lines) + "\n"


def score(frames, lines):
    queue = Queue("native")
    terminals = {}
    for line in lines:
        kind, *args = line.split()
        if kind == "E":
            accepted, notices, closed, pending = map(int, args)
            if not (accepted == notices == closed == len(terminals)) or pending:
                queue.violations.add("submission accounting")
            result = queue.assess(frames)
            result.pop("trace")
            return {
                **result,
                "accepted": accepted,
                "terminals": terminals,
            }, queue.outcomes
        if kind == "T":
            index, end = map(int, args)
            if index in terminals:
                queue.violations.add("duplicate terminal")
            terminals[index] = end
            continue
        check(kind == "R", "unexpected record")
        request, status, surface, commit, witness, seq = args
        delivery = None
        if status == "presented":
            check(0 < int(witness) <= len(frames), "physical event")
            event = frames[int(witness) - 1]
            delivery = ((surface, int(commit)), event.owner, event.flip, int(seq))
        queue.finish(int(request), status, delivery)
    raise ValueError("incomplete replay")


def run(exe, prior):
    cases = list(workloads(prior, Counter()))
    data = inputs(cases)
    lines = iter(subprocess.check_output([exe], input=data, text=True).splitlines())
    groups = {"source": Counter(), "injected": Counter()}
    results = {}
    shortest = {}
    timing = None
    frozen = json.loads(read(m535.BASE / "replay/one/report.json"))
    for group, name, frames, path in cases:
        result, outcomes = score(frames, lines)
        if group == "focused" and name == "reused-zero" and not result["violations"]:
            timing = association.associate(frames, outcomes)
            check(encode(timing) == encode(prior["timing"]), "M5.32 association drift")
        old = frozen["groups"][group]["cases"][name]["runs"]["B"]
        if (
            encode(result["feedback"]) != encode(old["feedback"])
            or result["accepted"] != old["accepted"]
        ):
            result["violations"].append("frozen outcomes")
        # Compare individual accepted owners even when a request was withdrawn.
        accepted = {
            i
            for op, i in steps(path)
            if op
            in {"sync", "async", "reentrant", "noFlip", "substitute", "cursorPrimary"}
        }
        if any(op == "callback" for op, _ in path):
            accepted.add(2)
        positives = sum(value == 0 for value in result["terminals"].values())
        expected = sum(status == "present" for _, status in old["closed"])
        if set(result["terminals"]) != accepted or positives != expected:
            result["violations"].append("accepted identity")
        counts = groups["injected" if group in FAULTS else "source"]
        counts.update(
            schedules=1,
            accepted=result["accepted"],
            requests=len(outcomes),
            presented=sum(s == "presented" for s, _ in outcomes.values()),
            violations=len(result["violations"]),
        )
        for v in result["violations"]:
            if v not in shortest or len(shortest[v]["path"]) > len(path):
                shortest[v] = {"case": name, "path": path, "result": result}
        results[f"{group}/{name}"] = result
    check(next(lines, None) is None, "extra replay")
    return {
        "timing": timing,
        "groups": groups,
        "shortest": shortest,
        "results": results,
        "inputs": digest(data.encode()),
    }
