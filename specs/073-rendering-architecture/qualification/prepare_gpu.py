"""Generate private M5.13 through M5.15 viewers, linking the pinned M5.11 module."""

import subprocess

import publication_cd as cd
from acceptance import check
from prepare import HERE, ROOT

BASE = ROOT / "build/m513"
VERSION = "6.12.0"
DEST = BASE / VERSION
DRIVER = DEST / "pacing-driver"


def prepare(*, experiment=False, diagnostic=False):
    base = ROOT / "build/m514" if experiment else BASE
    if diagnostic:
        base = ROOT / "build/m515"
    dest = base / VERSION
    driver = dest / "pacing-driver"
    cd.build()
    source = base / "viewer"
    source.mkdir(parents=True, exist_ok=True)
    dest.mkdir(exist_ok=True)
    for link, target in [
        (base / "source", cd.BASE / "source"),
        (base / "desktop", HERE.parent / "desktop"),
        (dest / "src", cd.BASE / VERSION / "src"),
        (dest / "qml", cd.BASE / VERSION / "qml"),
    ]:
        if not link.exists():
            link.symlink_to(target)
        check(link.resolve() == target.resolve(), "unexpected build layout")
    code = (HERE / "viewer.cpp").read_text()
    mode = (
        'const auto probeMode = qgetenv("M514_MODE"); if (probeMode != "F" && probeMode != "B" && probeMode != "O") return 2; const bool enabled = probeMode == "F";'
        if experiment
        else 'const bool enabled = qEnvironmentVariableIsSet("M513_GPU");'
    )
    attach = (
        'if (probeMode != "O") timing.attach(window, *probe, enabled);'
        if experiment
        else "if (enabled) timing.attach(window, *probe);"
    )
    record = 'if (enabled) result["gpuTiming"] = timing.finish(probe->completed);'
    if experiment:
        record += '\n    result["experiment"] = timing.experiment(probeMode, probe->completed);'
    calibration = "    if (enabled) timing.before = timing.calibrate();"
    if diagnostic:
        mode = 'const auto probeMode = qgetenv("M515_MODE"); if (probeMode.size() != 1 || !QByteArray("OBSF").contains(probeMode)) return 2; const bool enabled = probeMode == "F";'
        attach = 'if (probeMode != "O") timing.attach(window, *probe, enabled, probeMode == "S");'
        calibration = '    if (enabled || probeMode == "S") timing.before = timing.timedCalibration(timing.beforeNs);'
        record = 'result["experiment"] = timing.diagnostic(probeMode, probe->completed, result);'
    for marker, addition in [
        ('#include "startup.h"', '#include "gpu_timing.h"'),
        (
            "std::unique_ptr<StartupCapture> probe;",
            "GpuTiming timing;\n    "
            + mode
            + '\n    if (app.platformName() != "xcb" || !updates || variant != "--every") return 2;',
        ),
        (
            "probe = std::make_unique<StartupCapture>(window);",
            attach,
        ),
        ("    const auto motionOffset = timer.nsecsElapsed();", ""),
        (
            'result["startup"] = probe->record(warmup, end);',
            record,
        ),
    ]:
        check(code.count(marker) == 1, marker)
        code = code.replace(
            marker,
            marker + "\n    " + addition if addition else calibration + "\n" + marker,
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
            driver,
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
    subprocess.run(["cmake", "--build", driver, "-j2"], check=True)


if __name__ == "__main__":
    prepare()
