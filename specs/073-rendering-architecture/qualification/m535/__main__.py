import sys
import unittest

from . import BASE, prepare, replay, verified

match sys.argv[1:]:
    case ["prepare"]:
        prepare(BASE)
    case ["selftest"]:
        verified(BASE)
        unittest.main(module="test_m535", argv=[sys.argv[0]])
    case ["replay", name]:
        print(replay(BASE, name))
    case _:
        raise SystemExit("prepare | selftest | replay one|two")
