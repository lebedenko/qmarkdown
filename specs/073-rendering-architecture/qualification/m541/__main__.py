"""Offline only, with immutable local artifacts."""

import json

import m536
from m527 import check, digest, encode, read

from .corpus import corpus, replay
from .history import audit

out = m536.BASE.with_name("m541")
history = audit()
cases = corpus(m536.replay.history())
m536.save(out / "history.json", encode(history))
m536.save(out / "corpus.json", encode(cases))
for name in ("one", "two"):
    m536.save(out / f"{name}.json", replay(json.loads(read(out / "corpus.json"))))
one = read(out / "one.json")
check(one == read(out / "two.json"), "repeatability")
print(len(cases), digest(one), history)
