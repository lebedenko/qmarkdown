"""Check observations in physical order before M5.44 projects logical teardown."""

from unittest.mock import patch

from m527 import check
from m542 import decode as previous
from m544 import decode as frozen

SCHEMA = {
    **frozen.SCHEMA,
    2560: frozen.SCHEMA[2560] + " BORN4 ROLE4 USED4 DEAD4 MAPD4 BUFF2 PATH2",
}
STAGES = [
    "BORN",
    "ROLE",
    "CMIT",
    "ENQU",
    "SCHD",
    "APLY",
    "USED",
    "ATCH",
    "BUFF",
    "MAKE",
    "FBRQ",
    "MAKE",
    "FBRQ",
    "ROLE",
    "CMIT",
    "LINK",
    "LINK",
    "ENQU",
    "SCHD",
    "APLY",
    "USED",
    "LIVE",
    "LIVE",
    "DOWN",
    "DEAD",
    "DEST",
    "GONE",
]
SNAPSHOTS = {"BORN", "ROLE", "USED", "DEAD", "MAPD"}
SURFACE_OPS = SNAPSHOTS | set(STAGES) - {"DOWN", "GONE", "MAKE"}
retire = frozen.lifecycle


def lifecycle(rows, pid, client):
    # The frozen reader validates exclusive pointer lifetimes, peer generations,
    # feedback membership, resource retirement and the two closure boundaries.
    result = retire(rows, pid, client)
    owners = {}
    mapped = {}
    generation = None
    feedback = {}
    connection = target = None
    stages = []
    buffer = state = 0
    for i, row in enumerate(rows):
        op, *args = row
        if op == "PEER" and row[3] == pid:
            generation = row[2]
        elif op == "MAKE" and row[2] == generation:
            stages.append(op)
        elif op == "SURF":
            owner, _, s, c = args
            owners[s] = c
            mapped[s] = 0
            if owner == pid:
                connection, target = c, s
        elif op == "FBRQ":
            feedback[row[3]] = row[1]
        elif op == "REAP":
            del feedback[row[1]]
        elif op in ("DOWN", "GONE") and row[1] == connection:
            stages.append(op)
            if op == "GONE":
                target = connection = None
        elif op in ("DROP", "MRGE"):
            raise ValueError("unsupported state transition")
        elif op in ("SYNC", "KIND", "SEND"):
            check(feedback[row[1]] != target, "withdraw presentation")
        elif op == "MEMB":
            check(feedback[row[2]] != target, "withdraw batch")
        elif op in ("QUEU", "ROUT"):
            check(rows[i + 1][:2] == ("PATH", row[-1]), "missing route owner")
        elif op == "PATH":
            check(
                i and rows[i - 1][0] in ("QUEU", "ROUT") and row[1] == rows[i - 1][-1],
                "route identity",
            )
            check(row[2] in owners and row[2] != target, "withdraw routing")
        elif op in ("DRAW", "SAMP", "MOVE"):
            s = row[1] if op == "DRAW" else row[3]
            check(
                (op == "DRAW" and not s and not row[2])
                or (s in owners and s != target),
                "withdraw rendering",
            )

        if op not in SURFACE_OPS:
            continue
        s = row[1]
        check(s in owners, "expired surface")
        if op in SNAPSHOTS:
            check(row[2] == owners[s] and row[4] in (0, 1), "snapshot owner")
            if op == "MAPD":
                mapped[s] ^= 1
            check(row[4] == mapped[s], "inconsistent mapping")
        if op == "DEST":
            del owners[s], mapped[s]
        if s != target:
            continue
        stages.append(op)
        if op in SNAPSHOTS:
            check(row[3:] == (0, 0) and op != "MAPD", "withdraw role or mapping")
        elif op == "BUFF":
            buffer = row[2]
            check(buffer, "attached buffer")
        elif op == "CMIT":
            check(row[2] == buffer, "committed attachment")
        elif op == "ENQU":
            state = row[2]
            check(state, "empty state identity")
        elif op in ("SCHD", "APLY"):
            check(row[2] == state, "state generation")
            if op == "APLY":
                check(row[3] == buffer, "applied buffer")
    check(stages == STAGES, "withdraw lifecycle")
    return result


def lane(*args):
    with patch.object(previous, "SCHEMA", SCHEMA):
        return previous.lane(*args)


def decode(*args, **kwargs):
    with patch.multiple(frozen, lane=lane, lifecycle=lifecycle):
        return frozen.decode(*args, **kwargs)
