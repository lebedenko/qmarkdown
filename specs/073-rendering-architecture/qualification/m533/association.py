"""Supply only independently witnessed flips to the unchanged M5.32 join."""

from dataclasses import replace
from fractions import Fraction

import m532 as m
from m527 import check

from .explore import events, execute, focused


def associate(frames, rows):
    # One synthetic client stream. Inventory and samples precede observation.
    first = frames[0]
    epoch = m.Epoch(
        "synthetic", first.output, first.controller, "fixed", first.surfaces[0]
    )
    samples = []
    flips = []
    wanted = []
    for f in frames:
        if f.result != "presented":
            continue
        wanted.append(f.number)
        ns = 4000000 * f.number
        samples.append(m.Sample(epoch, f.sequence, ns, ns + 100, ns + 200, 60))
        for r, (_, commit) in f.requests():
            flips.append((f.number, commit, r, f.sequence))
    feedback = []
    for request, (status, actual) in rows.items():
        check(status == "presented", "missing feedback")
        (surface, commit), owner, token, seq = actual
        matches = [
            f
            for f in frames
            if f.result == "presented" and owner == f.owner and token == f.flip
        ]
        check(len(matches) == 1, "missing or ambiguous ownership")
        witness = matches[0]
        check(witness.sequence == seq, "wrong flip")
        feedback.append(
            m.Feedback(
                replace(epoch, surface=surface),
                witness.number,
                commit,
                request,
                seq,
                4000000 * witness.number,
                7,
                10,
            )
        )
    check(samples, "missing inventory")
    proof = m.Evidence(
        epoch, "low32", (samples[0].sequence, samples[-1].sequence), tuple(flips)
    )
    cal = m.pairing.Calibration("mono", 0, 0, Fraction(1), 10, Fraction(1, 1000000), 20)
    result = m.associate(wanted, feedback, samples, proof, cal)
    check(result["usable"] and result["shared"], "incomplete association")
    return result


def audit():
    frames, path = focused()["reused-zero"]
    rows = execute(frames, events(path), "strict").outcomes
    good = associate(frames, rows)
    (surface, commit), owner, token, seq = rows[100][1]
    rejected = {}

    def reject(name, workload, observed):
        try:
            associate(workload, observed)
        except ValueError as exc:
            rejected[name] = str(exc)
        else:
            raise ValueError(name)

    for name, actual in {
        "wrong commit": ((surface, 99), owner, token, seq),
        "stale generation": (("app/0", commit), owner, token, seq),
        "missing": ((surface, commit), None, token, seq),
        "zero alone": ((surface, commit), 0, None, seq),
    }.items():
        reject(name, frames, {**rows, 100: ("presented", actual)})
    failed, path = focused()["agreement-on-failure"]
    observed = execute(failed, events(path), "existing").outcomes
    check(
        observed[100]
        == observed[101]
        == ("presented", (("app/1", 1), failed[1].owner, failed[1].flip, 302)),
        "observer disagreement",
    )
    for r in (100, 101):
        reject(f"observer {r}", failed, {r: observed[r]})
    return {"verified": good, "rejected": rejected}
