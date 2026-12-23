"""Reuse M5.36 probes in the replacement workspace only."""

import json
import subprocess

import m536
from m527 import check, encode, read
from m536 import checks, save

from . import NEW, OLD, OUT, environment, private, validate


def regression():
    prior = m536.replay.history()
    frozen = json.loads(read(m536.BASE / "replay/one/report.json"))
    frozen.pop("evidence")
    with private():
        for root in OLD, NEW:
            validate(root)
        checks.compatibility()
        subprocess.run([NEW / "drm"], env=environment(NEW), check=True)
        for name in ["one", "two"]:
            report = encode(m536.replay.run(NEW / "native", prior))
            check(report == encode(frozen), "native replay")
            save(OUT / f"replay/{name}.json", report)
        save(OUT / "sanitizers.json", encode(checks.sanitizers(prior)))
