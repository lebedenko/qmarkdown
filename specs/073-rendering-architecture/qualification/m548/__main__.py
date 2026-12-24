import sys
import unittest

from m527 import check, read, safe

from . import DEST, prepare


def retain(path, data):
    try:
        with path.open("xb") as stream:
            stream.write(data)
    except FileExistsError:
        check(read(path) == data, "retained evidence drift")


def main(args):
    safe(DEST)
    if args == ["selftest"]:
        unittest.main(module="test_m548", argv=[sys.argv[0]])
    check(
        args in (["prepare"], ["replay", "one"], ["replay", "two"]),
        "prepare | selftest | replay one|two",
    )
    path = DEST / "manifest.json"
    inputs, manifest = prepare()
    if args == ["prepare"]:
        retain(path, inputs)
    else:
        from .analysis import report

        check(read(path) == inputs, "prepared inputs")
        result = report(inputs, manifest)
        retain(DEST / (args[1] + ".json"), result)


if __name__ == "__main__":
    main(sys.argv[1:])
