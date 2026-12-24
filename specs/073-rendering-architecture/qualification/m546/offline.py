"""Run the frozen regression and fixture gates against the replacement paths."""

from contextlib import contextmanager
from unittest.mock import patch

import m536
import m542
from m542 import checks, fixture, offline

from . import HERE, NEW, OLD, OUT, workspace
from .decode import decode
from .socket_fixture import verify


@contextmanager
def configured():
    with (
        workspace(),
        patch.multiple(offline, OLD=OLD, NEW=NEW, OUT=OUT, decode=decode),
        patch.multiple(fixture, NEW=NEW, OUT=OUT),
    ):
        yield


def compile_fixture():
    setup = (m536.HERE / "drm.cpp").read_text().split("    assert(submit(1,")[0]
    (OUT / "setup.inc").write_text("#include <sys/wait.h>\n" + setup)
    m536.native(NEW, HERE / "fixture.cpp", "fixture", ["-I" + str(OUT)])
    m536.run(
        "gcc", "-Wall", "-Werror", m542.HERE / "collect.c", "-o", OUT / "collector"
    )


def selftest():
    verify()
    with configured(), patch.multiple(checks, OLD=OLD, NEW=NEW, OUT=OUT):
        checks.regression()
        offline.coverage()
        with patch.object(offline, "compile_fixture", compile_fixture):
            offline.fixtures()


def replay():
    with configured():
        offline.replay()
