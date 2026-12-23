"""Offline replacement image and process-bound evidence for M5.39."""

from pathlib import Path

import m537
from m537 import CASES as CASES

HERE = Path(__file__).resolve().parent
OUT = m537.OUT.with_name("m539")


def command(case, nonce):
    argv = m537.command(case, nonce)
    argv[argv.index("-initrd") + 1] = str(OUT / "guest.cpio")
    return argv
