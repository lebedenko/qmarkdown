"""Sequence joins for a single output and a known sub-wrap capture window."""

from dataclasses import asdict, dataclass, replace
from fractions import Fraction
from math import ceil

from acceptance import check


@dataclass(frozen=True)
class Observation:
    ns: int
    clock: str
    output: str
    sequence: int
    frame: int | None
    error: int
    source: str
    delivery: int = 0


@dataclass(frozen=True)
class Calibration:
    clock: str
    origin: int
    target: int
    rate: Fraction
    error: int
    rate_error: Fraction
    mapping: int

    def convert(self, row):
        check(
            row.clock == self.clock
            and self.rate > self.rate_error >= 0
            and min(row.error, self.error, self.mapping) >= 0,
            "clock bounds",
        )
        delta = row.ns - self.origin
        return self.target + delta * self.rate, ceil(
            self.error
            + self.mapping
            + row.error * self.rate
            + (abs(delta) + row.error) * self.rate_error
        )


def extend(rows, start, stop, modulus):
    """Lift residues into an independently established inclusive capture window."""
    check(0 <= start <= stop and stop - start < modulus, "unknown epoch")
    result = []
    for row in rows:
        seq = start + (row.sequence - start) % modulus
        check(0 <= row.sequence < modulus and seq <= stop, "outside window")
        result.append(replace(row, sequence=seq))
    return result


def pair(measured, observed, cal, modulus, independent=False):
    """Input sequences are epoch-extended. Frame tags are independent anchors."""
    check(measured and observed and modulus > 1, "coverage")
    output = measured[0].output

    def index(rows, clock):
        check(
            all(
                output
                and clock
                and r.output == output
                and r.clock == clock
                and r.source
                and r.error >= 0
                and r.sequence >= 0
                for r in rows
            ),
            "identity",
        )
        seq = {r.sequence: r for r in rows}
        check(
            len(seq) == len(rows) and max(seq) - min(seq) < modulus,
            "ambiguous sequences",
        )
        tags = [r.frame for r in rows if r.frame is not None]
        check(
            len(tags) == len(set(tags)) and len({r.source for r in rows}) == 1,
            "conflicting identity",
        )
        return {r.frame: r for r in rows if r.frame is not None}

    frames = index(measured, "mono")
    tags = index(observed, cal.clock)
    check(len(frames) == len(measured), "missing frame identity")
    shared = measured[0].source == observed[0].source
    check(not independent or not shared, "shared source")
    offsets = {
        tags[f].sequence - frames[f].sequence for f in frames.keys() & tags.keys()
    }
    check(len(offsets) == 1, "ambiguous mapping")
    offset = offsets.pop()
    available = {r.sequence: r for r in observed}
    pairs = []
    missing = []
    for a in sorted(measured, key=lambda r: r.sequence):
        b = available.pop(a.sequence + offset, None)
        if b is None:
            missing.append(asdict(a))
            continue
        check(b.frame in (None, a.frame), "frame conflict")
        central, error = cal.convert(b)
        pairs.append(
            {
                "frame": a.frame,
                "sequence": b.sequence,
                "residual": str(central - a.ns),
                "error": error + a.error,
            }
        )
    return {
        "offset": offset,
        "shared": shared,
        "pairs": pairs,
        "missing": missing,
        "extra": [asdict(r) for r in available.values()],
        "complete": not missing,
    }


def quantize(ns, nearest):
    return (ns + 500 * nearest) // 1000 * 1000


def validate():
    timelines = {}
    for case in ("truncate", "round", "double", "independent", "missing"):
        separate = case in ("independent", "missing")
        clock = "sensor" if separate else "mono"
        rate = Fraction(1000001, 1000000) if separate else Fraction(1)
        cal = Calibration(
            clock,
            0,
            7321 if separate else 0,
            rate,
            4 if separate else 0,
            Fraction(int(separate), 10000000),
            2 if separate else 0,
        )
        measured = []
        observed = []
        truth = {}
        for i in range(7):
            tick = 4000000 * i + 499 + 137 * i
            ns = round(tick * rate) + (7324 if separate else 0)
            frame = None if i in (1, 4) else i + 10
            if frame is not None:
                truth[frame] = ns
                stamp = ns if separate else quantize(ns, case != "truncate")
                if case == "double":
                    stamp = quantize(quantize(ns, False) + 501, True)
                measured.append(
                    Observation(
                        stamp,
                        "mono",
                        "panel",
                        (254 + i) % 256,
                        frame,
                        0
                        if separate
                        else {"round": 500, "truncate": 999, "double": 1000}[case],
                        "kms",
                    )
                )
            if case == "missing" and i == 3:
                continue
            jitter = (i % 3 - 1) * 3 if separate else 0
            observed.append(
                Observation(
                    tick + jitter,
                    clock,
                    "panel",
                    (511 + i) % 256,
                    frame if i in (0, 6) else None,
                    4 if separate else 0,
                    "sensor" if separate else "kms",
                    ns + 100000000 - i * 8000000,
                )
            )
        observed.reverse()
        left = extend(measured, 254, 260, 256)
        right = extend(observed, 511, 517, 256)
        result = pair(left, right, cal, 256, separate)
        check(
            result["complete"] == (case != "missing")
            and len(result["extra"]) == 2
            and [r["frame"] for r in result["missing"]]
            == ([13] if case == "missing" else []),
            "synthetic coverage",
        )
        for item in result["pairs"]:
            f = item["frame"]
            residual = Fraction(item["residual"])
            a = next(r for r in measured if r.frame == f)
            check(
                item["sequence"] == 501 + f
                and abs(residual) <= item["error"]
                and abs(a.ns + residual - truth[f]) <= item["error"] - a.error,
                "synthetic recovery",
            )
        timelines[case] = {
            "windows": [[254, 260], [511, 517]],
            "modulus": 256,
            "measured": list(map(asdict, measured)),
            "observed": list(map(asdict, observed)),
            "truth": truth,
            "calibration": {k: str(v) for k, v in asdict(cal).items()},
            "result": result,
        }
    repeated = right + [replace(right[0], frame=None)]
    try:
        pair(left, repeated, cal, 256)
    except ValueError as exc:
        check(str(exc) == "ambiguous sequences", "wrong rejection")
        timelines["repeated"] = {
            "observed": list(map(asdict, repeated)),
            "measured": list(map(asdict, left)),
            "rejected": str(exc),
        }
    else:
        raise ValueError("accepted repeated sequence")
    return timelines
