"""Private offline observer controls."""

import json
from unittest.mock import patch

import m536
import m542
import m548
import publication_cd
from m527 import check, digest, encode, read
from m548.analysis import report

OUT = m548.DEST.with_name("m549")


def history():
    publication_cd.build()
    data, manifest = m548.prepare()
    prior = report(data, manifest)
    check(
        digest(data)
        == "b5d7ec696ceccc6a3208fbf92b7c87ceb93982a98faaff2ac61a8c7a3839bda7"
        and data == read(m548.DEST / "manifest.json"),
        "manifest",
    )
    check(
        digest(prior)
        == "db71984002db0021a1537fd69cc1a63b00e5c363a1a82e826a34f71d9ed621e7"
        and prior == read(m548.DEST / "one.json") == read(m548.DEST / "two.json"),
        "reports",
    )
    return encode(
        {
            "reference": publication_cd.BINARIES,
            "manifest": digest(data),
            "reports": digest(prior),
            "archives": m536.archives,
            "dependencies": m536.deps,
            "patches": {p.name: m536.filehash(p) for p in m536.HERE.glob("*.patch")},
        }
    )


def sources(root):
    if not root.exists():
        m536.extract(root)
        m536.apply(root)
    check(
        digest(encode(m536.tree(root)))
        == json.loads(read(m536.BASE / "manifest.json"))["sources"]["modified"],
        "ownership source",
    )


def build(root):
    with m542.private():
        run = m536.run

        def release(*args, **kw):
            env = kw["env"]
            env.update(
                LDFLAGS=f"-L{m542.PREFIX}/lib -Wl,-rpath-link,{m542.PREFIX}/lib",
                CMAKE_PREFIX_PATH=str(m542.PREFIX),
                LIBRARY_PATH=str(m542.PREFIX / "lib"),
            )
            if args[:2] == ("cmake", "-G"):
                args = tuple(
                    x
                    for x in args
                    if not str(x).startswith(
                        (
                            "-DCMAKE_BUILD_TYPE",
                            "-DCMAKE_CXX_FLAGS_DEBUG",
                            "-DCMAKE_EXE_LINKER_FLAGS",
                        )
                    )
                ) + (
                    "-DCMAKE_BUILD_TYPE=Release",
                    "-DCMAKE_EXPORT_COMPILE_COMMANDS=ON",
                    "-DBUILD_TESTING=OFF",
                    "-DWITH_TESTS=OFF",
                    "-DCMAKE_EXE_LINKER_FLAGS=-fuse-ld=lld -Wl,-Map=exe.map",
                    "-DCMAKE_SHARED_LINKER_FLAGS=-fuse-ld=lld -Wl,-Map=shared.map",
                )
            elif args[0] == "ninja":
                args = (*args[:3], "-j16", args[4])
            run(*args, **kw)

        with patch.object(m536, "run", release):
            m536.build(root)


def prepare_arm(root):
    import tempfile
    from pathlib import Path

    from .instrument import install

    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        fresh = Path(tmp) / "source"
        sources(fresh)
        if root.name == "I":
            install(fresh)
        if not root.exists():
            fresh.rename(root)
        else:
            check(m536.tree(fresh) == m536.tree(root), "source drift")
            if root.name == "I":
                check(
                    read(fresh / "trace.h") == read(root / "trace.h"), "recorder drift"
                )
