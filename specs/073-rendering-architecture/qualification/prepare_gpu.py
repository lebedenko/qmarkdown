"""Generate only a private M5.13 viewer, linking the pinned M5.11 module."""

import subprocess

import publication_cd as cd
from acceptance import check
from prepare import HERE, ROOT

BASE = ROOT / "build/m513"
VERSION = "6.12.0"
DEST = BASE / VERSION
DRIVER = DEST / "pacing-driver"


def prepare():
    cd.build()
    source = BASE / "viewer"
    source.mkdir(parents=True, exist_ok=True)
    DEST.mkdir(exist_ok=True)
    for link, target in [
        (BASE / "source", cd.BASE / "source"),
        (BASE / "desktop", HERE.parent / "desktop"),
        (DEST / "src", cd.BASE / VERSION / "src"),
        (DEST / "qml", cd.BASE / VERSION / "qml"),
    ]:
        if not link.exists():
            link.symlink_to(target)
        check(link.resolve() == target.resolve(), "unexpected build layout")
    code = (HERE / "viewer.cpp").read_text()
    for marker, addition in [
        ('#include "startup.h"', '#include "gpu_timing.h"'),
        (
            "std::unique_ptr<StartupCapture> probe;",
            'GpuTiming timing;\n    const bool enabled = qEnvironmentVariableIsSet("M513_GPU");\n    if (app.platformName() != "xcb" || !updates || variant != "--every") return 2;',
        ),
        (
            "probe = std::make_unique<StartupCapture>(window);",
            "if (enabled) timing.attach(window, *probe);",
        ),
        ("    const auto motionOffset = timer.nsecsElapsed();", ""),
        (
            'result["startup"] = probe->record(warmup, end);',
            'if (enabled) result["gpuTiming"] = timing.finish(probe->completed);',
        ),
    ]:
        check(code.count(marker) == 1, marker)
        code = code.replace(
            marker,
            marker + "\n    " + addition
            if addition
            else "    if (enabled) timing.before = timing.calibrate();\n" + marker,
        )
    (source / "viewer.cpp").write_text("#include <vulkan/vulkan.h>\n" + code)
    (source / "CMakeLists.txt").write_text(
        (HERE / "CMakeLists.txt").read_text()
        + f"""
find_package(Vulkan REQUIRED)
target_include_directories(viewer PRIVATE "{HERE}")
target_link_libraries(viewer PRIVATE Vulkan::Vulkan)
"""
    )
    subprocess.run(
        [
            "cmake",
            "-G",
            "Ninja",
            "-S",
            source,
            "-B",
            DRIVER,
            "-DCMAKE_BUILD_TYPE=Release",
            f"-DCMAKE_PREFIX_PATH={ROOT}/build/qt-{VERSION}",
            *[
                f"-D{k}=ON"
                for k in (
                    "M55_UPDATES",
                    "M56_ALIGNMENT",
                    "M57_PHASE",
                    "M59_READER",
                    "M511_PUBLICATION",
                )
            ],
        ],
        check=True,
    )
    subprocess.run(["cmake", "--build", DRIVER, "-j2"], check=True)


if __name__ == "__main__":
    prepare()
