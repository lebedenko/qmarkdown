"""Reuse the M5.42 archive inventory, gates and dry-run command builder."""

from unittest.mock import patch

import m542
from m536 import filehash
from m542 import guest

from . import HERE, NEW, OLD, OUT, workspace
from .client import source
from .history import MANIFEST


def init():
    return guest_init().replace(
        (m542.HERE / "export.sh").read_bytes(), (HERE / "export.sh").read_bytes()
    )


guest_init = guest.init
previous_gates = guest.gates


def gates():
    inputs = previous_gates()
    for path in [*HERE.iterdir(), HERE.parent / "test_m544.py"]:
        if path.is_file():
            inputs[str(path)] = filehash(path)
    return inputs


def command(case, nonce, manifest):
    with patch.object(guest, "OUT", OUT):
        return guest.command(case, nonce, manifest)


def assemble():
    with (
        workspace(),
        patch.multiple(
            guest,
            OLD=OLD,
            NEW=NEW,
            OUT=OUT,
            source=source,
            init=init,
            gates=gates,
            MANIFEST=MANIFEST,
        ),
    ):
        return guest.assemble()
