"""Serial matrix. Xvfb is the default. Native runs require separate authorization."""

import argparse
import json
import os
import resource
import signal
import subprocess

from acceptance import association, check, reference_screen, validate_native
from prepare import BASE, ROOT, VERSIONS

# The prepare module adds the shared desktop helpers to the import path.
# isort: split
from runner import PAIRS, SIZES, interrupt, supervise


def display(root):
    monitors = json.loads(
        subprocess.check_output(["hyprctl", "monitors", "-j"], timeout=2)
    )
    screen = next(m for m in monitors if m["focused"])
    saved = root / "display.json"
    info = {k: screen[k] for k in ("name", "scale", "refreshRate")}
    if saved.exists():
        check(json.loads(saved.read_text()) == info, "display changed")
    else:
        saved.write_text(json.dumps(info))
    reference_screen(root)


def attempt(root, v, api, size=0, index=0, native=False, trace=False):
    if native:
        display(root)
    dest = BASE / v
    sdk = ROOT / f"build/qt-{v}"
    path = root / (f"{v}-layout" if not size else f"{v}-{api}-{size}-{index}")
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
    if trace:
        env["WAYLAND_DEBUG"] = "client"
    if size:
        command = [dest / "driver/viewer", str(size)]
        if not native:
            command = ["xvfb-run", "-a", *command]
    else:
        command = [dest / "tests/qmarkdown-layout-benchmark", "--dejavu"]
    status = supervise(command, path, env, timeout=20 if native else 60)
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
    if not native:
        for v in VERSIONS:
            attempt(root, v, "layout")
    for v, api in PAIRS:
        if native:
            path, status = attempt(root, v, api, 102400, "trace", True, True)
            validate_native(path, status, v, api, 102400)
            association(path, extra_feedback=1)
        for size in SIZES:
            for i in range(-2, 10):
                path, status = attempt(root, v, api, size, i, native)
                if native:
                    validate_native(path, status, v, api, size)
                elif status != "clean":
                    break


if __name__ == "__main__":
    main()
