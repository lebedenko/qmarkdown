"""No subcommand launches the guest."""

import shlex
import sys

import m537
from m527 import digest, encode

from . import NEW, OLD, build, prepare
from .checks import regression
from .guest import assemble, command
from .offline import coverage, fixtures, replay


def main(args):
    match args:
        case ["prepare"]:
            prepare()
        case ["build"]:
            prepare()
            for root in OLD, NEW:
                build(root)
        case ["selftest"]:
            prepare()
            regression()
            coverage()
            fixtures()
        case ["replay"]:
            replay()
        case ["image"] | ["dry-run"]:
            prepare()
            replay()
            manifest = assemble()
            if args == ["dry-run"]:
                for case in m537.CASES:
                    print(shlex.join(command(case, "NONCE", digest(encode(manifest)))))
        case _:
            raise SystemExit("prepare | build | selftest | replay | image | dry-run")


main(sys.argv[1:])
