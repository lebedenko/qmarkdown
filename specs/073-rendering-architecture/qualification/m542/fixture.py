import subprocess
import tempfile
from pathlib import Path

import m536

from . import HERE, NEW, OUT, environment


def compile_fixture():
    setup = (m536.HERE / "drm.cpp").read_text().split("    assert(submit(1,")[0]
    (OUT / "setup.inc").write_text("#include <sys/wait.h>\n" + setup)
    m536.native(NEW, HERE / "fixture.cpp", "fixture", ["-I" + str(OUT)])
    subprocess.run(
        ["gcc", "-Wall", "-Werror", HERE / "collect.c", "-o", OUT / "collector"],
        check=True,
    )


def record(case):
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        env = dict(environment(NEW), TRACE542=tmp, nonce="a" * 32, case=case)
        data = {}
        for role, size in [("withdraw", 32), ("client", 160), ("dispatch", 2560)]:
            with subprocess.Popen(
                [NEW / "fixture"], env=dict(env, ROLE542=role)
            ) as child:
                pid = child.pid
                if child.wait():
                    raise ValueError(role)
            env["WITHDRAW" if size == 32 else "NORMAL"] = str(pid)
            path = Path(tmp) / f"{size}.{pid}"
            data[size] = subprocess.check_output(
                [OUT / "collector", path, str(size), str(pid)]
            )
        return data
