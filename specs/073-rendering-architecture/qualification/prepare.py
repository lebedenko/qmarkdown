"""Build instrumented copies without modifying the product or CI targets."""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "desktop"))
from build import ROOT, VERSIONS

BASE = ROOT / "build/m51"
SOURCE = BASE / "source"


def instrument(source=SOURCE, extra=None):
    for name in ("src", "tests", "third_party", "cmake"):
        shutil.copytree(ROOT / name, source / name, dirs_exist_ok=True)
    for name in ("CMakeLists.txt", "LICENSE"):
        shutil.copy(ROOT / name, source)
    private = source / "src/QMarkdown/private"

    def hook(file, before, after):
        path = private / file
        code = path.read_text()
        if code.count(before) != 1:
            raise ValueError(before)
        path.write_text(code.replace(before, after))

    hook("tiles.h", "qsizetype bytes = 0;", "qsizetype bytes = 0, evicted = 0;")
    hook("tiles.h", "bytes -= it->cost;", "++evicted; bytes -= it->cost;")
    hook("documentsurface.h", "textureBytes{0}", "textureBytes{0}, gpuEvictions{0}")
    hook(
        "documentsurface.cpp",
        "textureBytes = root->cache->bytes;",
        "gpuEvictions = root->cache->evicted; textureBytes = root->cache->bytes;",
    )
    hook(
        "documentlayout.h",
        "resident = 0;",
        "resident = 0, prepared = 0, cpuEvictions = 0;",
    )
    hook(
        "documentlayout.cpp",
        "static constexpr qsizetype budget",
        "qsizetype occupancy() const { return bytes; } static constexpr qsizetype budget",
    )
    hook(
        "documentlayout.cpp",
        "stats.resident = store.trim();",
        """stats.resident = store.trim();
        { QMutexLocker lock(&store.mutex); stats.cpuEvictions = store.images.evicted; }""",
    )
    hook(
        "documentlayout.cpp",
        "        stats.evictions += cache.trim();\n        return stats;",
        "        stats.evictions += cache.trim(); stats.prepared = cache.occupancy();\n        return stats;",
    )

    if extra:
        extra(hook)


def build():
    instrument()
    for v in VERSIONS:
        dest = BASE / v
        for source, target, targets in [
            (
                SOURCE,
                dest,
                ["QMarkdownPlugin", "qmarkdown-layout-benchmark"]
                + [
                    f"qmarkdown-{s}-test"
                    for s in ("surface", "layout", "raster", "tilecache")
                ],
            ),
            (HERE, dest / "driver", ["viewer"]),
        ]:
            subprocess.run(
                [
                    "cmake",
                    "-G",
                    "Ninja",
                    "-S",
                    source,
                    "-B",
                    target,
                    "-DCMAKE_BUILD_TYPE=Release",
                    f"-DCMAKE_PREFIX_PATH={ROOT}/build/qt-{v}",
                    "-DBUILD_TESTING=ON",
                    "-DQMARKDOWN_BUILD_BENCHMARKS=ON",
                ],
                check=True,
            )
            subprocess.run(
                ["cmake", "--build", target, "-j12", "--target", *targets], check=True
            )


if __name__ == "__main__":
    build()
