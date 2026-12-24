"""Private offline builds with the pinned M5.42 toolchain."""

from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

import m536
import m542

HERE = Path(__file__).resolve().parent
OUT = m536.BASE.with_name("m544")
OLD, NEW = OUT / "baseline", OUT / "modified"


@contextmanager
def workspace():
    with patch.multiple(m542, OUT=OUT, OLD=OLD, NEW=NEW):
        yield


def build(root):
    with workspace():
        m542.build(root)


def prepare():
    from m542 import patch as original

    from .history import audit
    from .instrument import instrument

    audit()
    with m542.private():
        for tree in m542.OLD, m542.NEW:
            m542.validate(tree)
    with workspace(), patch.object(original, "patch", instrument):
        m542.prepare()
