"""Serial native desktop runner. One new directory per invocation."""

import argparse
import json
import os
import signal
import subprocess
from itertools import product

from build import BASE, ROOT, VERSIONS

HASHES = {
    1024: "9d5aaa5155251c50483a3280227b34067645f4776af29bdb88e6ea7dcac39fc9",
    10240: "b45df99cdca65c6429f0e7fa09e60621a2aebd2a69698f0319a7390149965e53",
    102400: "8ba3f00b756a3cd95eb77670bad64197660e6f9e7b382b8456962de1af983fad",
    1048576: "8b226e6b1b4e2999db309361d432227a0a837e90b9d625a5082dc0c2c684bf5c",
}
PAIRS = list(product(VERSIONS, ("opengl", "vulkan")))
MODES = ("model", "layout", "scroll", "motion", "probe")
SIZES = (102400, 10240, 1048576)


def supervise(command, directory, env, timeout=180):
    with (
        (directory / "stdout").open("wb") as out,
        (directory / "stderr").open("wb") as err,
    ):
        child = subprocess.Popen(
            command,
            cwd=directory,
            env=env,
            start_new_session=True,
            stdout=out,
            stderr=err,
        )
        try:
            code = child.wait(timeout)
            status = "signal" if code < 0 else "exit" if code else "clean"
        except (subprocess.TimeoutExpired, KeyboardInterrupt) as error:
            os.killpg(child.pid, signal.SIGKILL)
            code = child.wait()
            status = (
                "interrupted" if isinstance(error, KeyboardInterrupt) else "timeout"
            )
    (directory / "exit.json").write_text(json.dumps({"status": status, "code": code}))
    if status == "interrupted":
        raise KeyboardInterrupt
    return status


def module(version, mode):
    return BASE / (version + ("-probe" if mode in ("probe", "control") else ""))


def run(root, version, api, size, mode, index, trace=False):
    directory = root / f"{version}-{api}-{size}-{mode}-{index}"
    directory.mkdir()
    lib = module(version, mode)
    sdk = ROOT / "build" / ("qt-" + version)
    env = dict(
        os.environ,
        QT_QPA_PLATFORM="wayland",
        QSG_RHI_BACKEND=api,
        QML_IMPORT_PATH=str(lib / "qml"),
        QT_PLUGIN_PATH=str(sdk / "plugins"),
        LD_LIBRARY_PATH=f"{lib}/src/QMarkdown:{sdk}/lib",
    )
    if trace:
        env.update(WAYLAND_DEBUG="client", QSG_INFO="1")
    status = supervise([lib / "driver/viewer", str(size), mode], directory, env)
    print(directory.name, status, flush=True)


def legacy_modes(size):
    # The synchronous legacy view triggers repeated compositor hang dialogs at 1 MiB.
    return ("model",) if size == 1048576 else MODES


def interrupt(signum, frame):
    raise KeyboardInterrupt


def main():
    signal.signal(signal.SIGTERM, interrupt)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["smoke", "diagnose", "matrix"])
    parser.add_argument("name")
    args = parser.parse_args()
    root = BASE / args.name
    root.mkdir()
    monitors = json.loads(subprocess.check_output(["hyprctl", "monitors", "-j"]))
    (root / "monitors.json").write_text(json.dumps(monitors))
    if not any(
        m["scale"] == 1.25
        and m["width"] == 2560
        and m["height"] == 1600
        and abs(m["refreshRate"] - 240) < 0.1
        for m in monitors
    ):
        raise SystemExit("Reference display unavailable")
    if args.stage == "matrix":
        for size in SIZES:
            for mode, (version, api), index in product(
                legacy_modes(size), PAIRS, range(-2, 10)
            ):
                run(root, version, api, size, mode, index)
    else:
        for version, api in PAIRS:
            for mode in ["scroll"] if args.stage == "smoke" else ["motion", "control"]:
                run(root, version, api, 1024, mode, 0, args.stage == "diagnose")


if __name__ == "__main__":
    main()
