import sys
import unittest

from m527 import check, digest, encode

from . import (
    BASE,
    NEW,
    OLD,
    built,
    compile_pair,
    filehash,
    prepare,
    replay,
    run,
    save,
    verify,
)
from .checks import compatibility, sanitizer_hashes, sanitizers


def main(args):
    match args:
        case ["prepare"]:
            prepare()
        case ["baseline"] | ["build"]:
            compile_pair(OLD if args == ["baseline"] else NEW)
        case ["selftest"] | ["compatibility"] | ["replay", "one" | "two"]:
            verify()
            for root in [OLD, NEW]:
                built(root)
            if args == ["compatibility"]:
                compatibility()
                return
            prior = replay.history()
            if args == ["selftest"]:
                tests = unittest.main(
                    module="test_m536", argv=[sys.argv[0]], exit=False
                )
                if not tests.result.wasSuccessful():
                    raise SystemExit(1)
                run(NEW / "drm")
                save(BASE / "sanitizers.json", encode(sanitizers(prior)))
                return
            files = [
                "manifest.json",
                "baseline/build.json",
                "modified/build.json",
                "compatibility.json",
                "sanitizers.json",
            ]
            sanitizer_manifest = BASE / "sanitizers.json"
            check(
                filehash(sanitizer_manifest) == digest(encode(sanitizer_hashes())),
                "sanitized binaries changed",
            )
            evidence = {name: filehash(BASE / name) for name in files}
            native = replay.run(NEW / "native", prior)
            result = encode({"evidence": evidence, **native})
            save(BASE / "replay" / args[1] / "report.json", result)
            print(native["groups"], digest(result))
            check(not native["shortest"] and native["timing"], "ownership discrepancy")
        case _:
            raise SystemExit(
                "prepare | baseline | build | selftest | compatibility | replay one|two"
            )


main(sys.argv[1:])
