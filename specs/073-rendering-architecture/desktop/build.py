"""Build isolated released modules and desktop drivers from the repository root."""

import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = ROOT / "build/m1"
VERSIONS = ("6.8.0", "6.12.0")
REV = "b22d5196fa5ee94ce6f36dada45bc61c9fa6106d"


def build():
    assert (
        subprocess.check_output(["git", "rev-parse", "v1.18.0^{}"], text=True).strip()
        == REV
    )
    for diagnostic in (False, True):
        source = BASE / ("probe" if diagnostic else "release")
        source.mkdir(parents=True, exist_ok=True)
        archive = subprocess.check_output(["git", "archive", REV])
        subprocess.run(["tar", "-xC", source], input=archive, check=True)
        benchmark = (source / "tests/benchmark.cpp").read_text()
        helpers = benchmark[
            benchmark.index("int items(") : benchmark.index("template<class Predicate>")
        ]
        helpers += benchmark[
            benchmark.index("QString workload") : benchmark.index("struct Result")
        ]
        (BASE / "helpers.h").write_text(
            helpers.replace("30000", "180000").replace("30 seconds", "180 seconds")
        )
        if diagnostic:
            path = source / "src/QMarkdown/private/formattedtext.cpp"
            hook = "        m_owner->paint(painter);"
            assert path.read_text().count(hook) == 1
            path.write_text(
                "#include <QElapsedTimer>\n#include <atomic>\n"
                "std::atomic<long long> paintCalls{}, paintNs{};\n"
                + path.read_text().replace(
                    hook,
                    "        QElapsedTimer t; t.start();\n"
                    + hook
                    + "\n        paintNs += t.nsecsElapsed(); ++paintCalls;",
                )
            )
        for version in VERSIONS:
            output = BASE / (version + ("-probe" if diagnostic else ""))
            sdk = ROOT / "build" / ("qt-" + version)
            for src, dest in ((source, output), (HERE, output / "driver")):
                subprocess.run(
                    [
                        "cmake",
                        "-G",
                        "Ninja",
                        "-S",
                        src,
                        "-B",
                        dest,
                        "-DCMAKE_BUILD_TYPE=Release",
                        f"-DCMAKE_PREFIX_PATH={sdk}",
                        "-DQMARKDOWN_WITH_MATH=OFF",
                        f"-DRELEASE_SRC={source}",
                        f"-DPROBE={int(diagnostic)}",
                    ],
                    check=True,
                )
                subprocess.run(["cmake", "--build", dest, "-j12"], check=True)


if __name__ == "__main__":
    build()
