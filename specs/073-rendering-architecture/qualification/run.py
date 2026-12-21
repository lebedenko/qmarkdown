"""Serial matrix. Xvfb is the default. Native runs require separate authorization."""

import argparse
import json
import os
import resource
import signal
import subprocess

import publication_cd as cd
import reader_ac
from acceptance import (
    association,
    check,
    reference_screen,
    report,
    validate_native,
    write_report,
)
from alignment import POLICIES, TIMING
from prepare import BASE, ROOT, VERSIONS
from prepare_alignment import BASE as ALIGN_BASE
from prepare_alignment_phase import BASE as PHASE_BASE
from prepare_alignment_timing import BASE as TIMING_BASE
from prepare_updates import BASE as UPDATE_BASE

# The prepare module adds the shared desktop helpers to the import path.
# isort: split
from runner import PAIRS, SIZES, interrupt, supervise


def display(root):
    monitors = json.loads(
        subprocess.check_output(["hyprctl", "monitors", "-j"], timeout=2)
    )
    focused = [m for m in monitors if m["focused"]]
    check(len(focused) == 1, "focused display")
    screen = focused[0]
    saved = root / "display.json"
    info = {
        k: screen[k]
        for k in (
            "name",
            "scale",
            "refreshRate",
            "width",
            "height",
            "activeWorkspace",
            "specialWorkspace",
        )
    }
    if saved.exists():
        baseline = json.loads(saved.read_text())
        changed = [key for key in info if baseline.get(key) != info[key]]
        check(not changed, "display changed: " + ", ".join(changed))
    else:
        saved.write_text(json.dumps(info))
    reference_screen(root)


def attempt(
    root,
    v,
    api,
    size=0,
    index=0,
    native=False,
    trace=False,
    mode=None,
    startup=False,
    updates=False,
    variant=None,
    phase=False,
    timing_policy=False,
    reader_scale=None,
    publication_cd=False,
):
    if native:
        display(root)
        if reader_scale:
            reader_ac.screen(root)
    dest = (
        cd.BASE
        if publication_cd
        else reader_ac.BASE
        if reader_scale
        else TIMING_BASE
        if timing_policy
        else PHASE_BASE
        if phase
        else ALIGN_BASE
        if variant
        else UPDATE_BASE
        if updates
        else BASE
    ) / v
    sdk = ROOT / f"build/qt-{v}"
    path = root / (f"{v}-layout" if not size else f"{v}-{api}-{size}-{index}")
    if mode:
        path = root / f"{v}-{api}-{mode}-{index}"
    path.mkdir()
    env = dict(
        os.environ,
        QT_PLUGIN_PATH=str(sdk / "plugins"),
        QML_IMPORT_PATH=str(dest / "qml"),
        LD_LIBRARY_PATH=f"{dest}/src/QMarkdown:{sdk}/lib",
        QSG_RHI_BACKEND=api,
        QT_QPA_PLATFORM="wayland" if native else "xcb" if size else "offscreen",
    )
    env.pop("QT_SCALE_FACTOR", None)
    env.pop("WAYLAND_DEBUG", None)
    if reader_scale:
        env.pop("M59_REPEAT", None)
        if publication_cd:
            for key in (
                "QT_SCREEN_SCALE_FACTORS",
                "QT_AUTO_SCREEN_SCALE_FACTOR",
                "QT_SCALE_FACTOR_ROUNDING_POLICY",
                "QT_ENABLE_HIGHDPI_SCALING",
                "QT_DEVICE_PIXEL_RATIO",
                "QT_FONT_DPI",
            ):
                env.pop(key, None)
        if not native:
            env["QT_SCALE_FACTOR"] = str(reader_scale)
    if trace:
        env["WAYLAND_DEBUG"] = "client"
    if size:
        command = [dest / "driver/viewer", str(size)]
        if mode:
            command = [dest / "pacing-driver/viewer", str(size), mode]
        if variant:
            check(
                (v, api, mode) == ("6.12.0", "vulkan", "A")
                and variant
                in (
                    cd.POLICY.values()
                    if publication_cd
                    else reader_ac.POLICY.values()
                    if reader_scale
                    else TIMING
                    if timing_policy
                    else POLICIES
                    if phase
                    else ("control", "treatment")
                ),
                "alignment mode",
            )
            command.append("--" + variant)
        elif updates or startup:
            command.append("--updates" if updates else "--startup")
        if not native:
            command = ["xvfb-run", "-a", *command]
    else:
        command = [dest / "tests/qmarkdown-layout-benchmark", "--dejavu"]
    status = supervise(command, path, env, timeout=20 if native else 60)
    if native and status == "clean":
        display(root)
    print(path.name, status, flush=True)
    return path, status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("--authorized-idle-wayland", action="store_true")
    args = parser.parse_args()
    native = args.authorized_idle_wayland
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    signal.signal(signal.SIGTERM, interrupt)
    if not args.name or "/" in args.name or args.name in (".", ".."):
        parser.error("use a new directory name under build/m51")
    root = BASE / args.name
    root.mkdir()
    if native:
        session(root)
        return
    for v in VERSIONS:
        attempt(root, v, "layout")
    for v, api in PAIRS:
        for size in SIZES:
            for i in range(-2, 10):
                _, status = attempt(root, v, api, size, i)
                if status != "clean":
                    break


def compatible():
    isolated = BASE / "isolated"
    check(
        report(isolated) == json.loads((isolated / "report.json").read_text()),
        "isolated evidence changed",
    )
    for v in VERSIONS:
        for folder in (BASE / v, BASE / v / "driver"):
            cache = (folder / "CMakeCache.txt").read_text().splitlines()
            check(
                "CMAKE_BUILD_TYPE:STRING=Release" in cache
                and f"CMAKE_PREFIX_PATH:UNINITIALIZED={ROOT}/build/qt-{v}" in cache,
                "Release SDK",
            )


def session(root):
    state = {"status": "running", "completed": []}

    def save():
        temp = root / "session.tmp"
        temp.write_text(json.dumps(state, indent=2))
        temp.replace(root / "session.json")

    def launch(v, api, size, index):
        state["current"] = f"{v}-{api}-{size}-{index}"
        save()
        trace = index == "trace"
        path, status = attempt(root, v, api, size, index, True, trace)
        device = validate_native(path, status, v, api, size)
        if trace:
            association(path)
            devices[v, api] = device
        else:
            check(device == devices[v, api], "device changed")
        state["completed"].append(state.pop("current"))
        save()

    devices = {}
    try:
        save()
        compatible()
        for v, api in PAIRS:
            launch(v, api, 102400, "trace")
        for v, api in PAIRS:
            for size in SIZES:
                for i in range(-2, 10):
                    launch(v, api, size, i)
        state["status"] = "complete"
    except (Exception, KeyboardInterrupt) as error:
        state.update(status="interrupted", reason=str(error) or type(error).__name__)
        raise
    finally:
        save()
        result = report(BASE / "isolated", root)
        write_report(root, result)


if __name__ == "__main__":
    main()
