import sys

from m527 import check, read
from m548.__main__ import retain

from . import OUT, audit, build, contracts, history, prepare_arm


def main(args):
    data = history()
    path = OUT / "manifest.json"
    if args == ["prepare"]:
        retain(path, data)
        return
    check(read(path) == data, "inputs")
    if args == ["build"]:
        manifest = OUT / "builds.json"
        for arm in "UI":
            root = OUT / arm
            prepare_arm(root)
            if not (root / "hl-out/Hyprland").exists():
                build(root)
            contracts.compile_tests(root)
        retain(manifest, audit.inventory())
        retain(OUT / "contracts.json", contracts.verify())
        return
    check(read(OUT / "builds.json") == audit.inventory(), "build drift")
    from . import evidence

    check(read(OUT / "contracts.json") == contracts.verify(), "contract drift")
    if args == ["selftest"]:
        import unittest

        suite = unittest.defaultTestLoader.loadTestsFromNames(
            ["test_m549", "test_m548.Overhead"]
        )
        check(
            unittest.TextTestRunner().run(suite).wasSuccessful(), "focused acceptance"
        )
        evidence.collect()
        evidence.report()
    else:
        check(args in (["replay", "one"], ["replay", "two"]), "command")
        retain(OUT / (args[1] + ".json"), evidence.report())


if __name__ == "__main__":
    main(sys.argv[1:])
