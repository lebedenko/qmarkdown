import shlex
import sys
import unittest

from . import CASES
from .image import assemble
from .runtime import replay

match sys.argv[1:]:
    case ["prepare"]:
        assemble(True)
    case ["dry-run"]:
        manifest = assemble()
        for argv in manifest["commands"].values():
            print(shlex.join(argv))
    case ["selftest"]:
        unittest.main(module="test_m537", argv=[sys.argv[0]], exit=True)
    case ["replay", case, run] if case in CASES and run in ("one", "two"):
        replay(case, run, assemble())
    case _:
        raise SystemExit(
            "prepare | selftest | dry-run | replay reference|fallback|sync|queue one|two"
        )
