"""Run only the retained shell fragment in a disposable namespace."""

import ast
import os
import re
import select
import socket
import subprocess
from pathlib import Path

import m549
from m527 import check

RUNTIME = "/r"
HOOK = (
    "systemctl --user import-environment DISPLAY WAYLAND_DISPLAY HYPRLAND_INSTANCE_SIGNATURE "
    "XDG_CURRENT_DESKTOP QT_QPA_PLATFORMTHEME PATH XDG_DATA_DIRS && hash "
    "dbus-update-activation-environment 2>/dev/null && "
    "dbus-update-activation-environment --systemd WAYLAND_DISPLAY XDG_CURRENT_DESKTOP "
    "HYPRLAND_INSTANCE_SIGNATURE QT_QPA_PLATFORMTHEME PATH XDG_DATA_DIRS"
)


def extent(runtime):
    # SHA-1, signed 64-bit time_t (including sign), nonnegative int32.
    size = (
        len(
            os.fsencode(
                runtime
                + "/hypr/"
                + "a" * 40
                + "_-9223372036854775808_2147483647/.socket2.sock"
            )
        )
        + 1
    )
    check(size <= 108, "sun_path overflow")
    return size


def source():
    for arm in "UI":
        src = m549.OUT / arm / "hl/src"
        executor = (src / "config/supplementary/executor/Executor.cpp").read_text()
        fragment = executor.split("// update dbus env")[1].split(");", 1)[0]
        check(
            "hasSession()" in fragment
            and "".join(ast.literal_eval(x) for x in re.findall(r'"[^"]+"', fragment))
            == HOOK
            and 'execl("/bin/sh"' in executor,
            "startup hook drift",
        )
        compositor = (src / "Compositor.cpp").read_text()
        check(
            re.search(
                r'GIT_COMMIT_HASH\s+"[a-f0-9]{40}"', (src / "version.h").read_text()
            )
            and "distribution(0, INT32_MAX)" in compositor
            and all(
                "HYPRLAND_NO_SD_" + k in compositor
                for k in ("VARS", "TARGET", "NOTIFY")
            ),
            "signature or guards",
        )
        rules = (src / "config/lua/bindings/LuaBindingsConfigRules.cpp").read_text()
        values = (src / "config/values/ConfigValues.cpp").read_text()
        check(
            "hl.workspace_rule" in rules
            and "hl.monitor" in rules
            and all(
                '"' + key + '"' in values
                for key in (
                    "misc:vrr",
                    "misc:disable_hyprland_logo",
                    "misc:disable_splash_rendering",
                    "misc:disable_hyprland_guiutils_check",
                    "misc:disable_watchdog_warning",
                    "animations:enabled",
                    "xwayland:enabled",
                )
            ),
            "Lua source declarations",
        )
    return extent(RUNTIME)


# The outer wrapper has already replaced /run and /tmp and isolated networking.
PROBE = """
import os, socket, subprocess, sys
from pathlib import Path
for name in ('home','r','config','cache'):
    p = Path('/'+name)
    p.chmod(0o700)
    if p.stat().st_uid != os.getuid() or list(p.iterdir()):
        raise RuntimeError(name)
for key in ('VARS','TARGET','NOTIFY'):
    if os.environ.get('HYPRLAND_NO_SD_'+key) != '1':
        raise RuntimeError(key)
if os.environ['PATH'] != '/empty' or list(Path('/empty').iterdir()) or not os.statvfs('/empty').f_flag & os.ST_RDONLY:
    raise RuntimeError('PATH')
if any(int(p.name)>2 and p.exists() for p in Path('/proc/self/fd').iterdir()):
    raise RuntimeError('inherited fd')
with socket.socket(socket.AF_UNIX) as control:
    control.connect('/seat')
    control.sendall(b'fixture')
for name in sys.argv[2:]:
    with socket.socket(socket.AF_UNIX) as s:
        if s.connect_ex(name.replace('@',chr(0))) == 0:
            raise RuntimeError(name)
if Path('/proc/1/root/tmp/canary').exists() or Path('/run/user').exists():
    raise RuntimeError('mount escape')
for cmd in (sys.argv[1],sys.argv[1].split(' && ')[-1]):
    if subprocess.run(['/bin/sh','-c',cmd],capture_output=True).returncode != 127:
        raise RuntimeError('hook reached executable')
"""


def fixture():
    size = source()
    mounts = Path("/proc/self/mounts").read_text().splitlines()
    for path in ("/run", "/tmp"):
        check(
            any(line.split()[1:3] == [path, "tmpfs"] for line in mounts)
            and not list(Path(path).iterdir()),
            "use private wrapper",
        )
    root = Path("/tmp/canary")
    root.mkdir(mode=0o700)
    marker = root / "called"
    for name in ("systemctl", "dbus-update-activation-environment"):
        p = root / name
        p.write_text('#!/bin/sh\necho "$0" >> /tmp/canary/called\n')
        p.chmod(0o700)
    subprocess.run(["/bin/sh", "-c", HOOK], env={"PATH": str(root)}, check=True)
    before = marker.read_bytes()
    check(len(before.splitlines()) == 2, "positive control")
    addresses = [
        "/run/user/1000/bus",
        "/run/user/1000/systemd/private",
        "/run/user/1000/wayland-0",
        "/run/systemd/private",
        "/tmp/canary/alternate",
        "/tmp/.X11-unix/X0",
        "@activation",
    ]
    seat = socket.socket(socket.AF_UNIX)
    seat.bind("/tmp/seat")
    seat.listen()
    seat.settimeout(1)
    listeners = []
    try:
        for name in addresses:
            if not name.startswith("@"):
                Path(name).parent.mkdir(parents=True, exist_ok=True)
            s = socket.socket(socket.AF_UNIX)
            listeners.append(s)
            s.bind(name.replace("@", chr(0)))
            s.listen()
            s.set_inheritable(True)
        args = [
            "bwrap",
            "--unshare-all",
            "--die-with-parent",
            "--clearenv",
            "--dev",
            "/dev",
            "--proc",
            "/proc",
            "--ro-bind",
            "/usr/lib",
            "/usr/lib",
            "--symlink",
            "usr/lib",
            "/lib64",
            "--symlink",
            "usr/lib",
            "/lib",
            "--ro-bind",
            "/bin/sh",
            "/bin/sh",
            "--ro-bind",
            "/usr/bin/python3",
            "/usr/bin/python3",
            "--ro-bind",
            "/tmp/seat",
            "/seat",
            "--tmpfs",
            "/empty",
            "--remount-ro",
            "/empty",
        ]
        env = {
            "PATH": "/empty",
            "HOME": "/home",
            "XDG_RUNTIME_DIR": RUNTIME,
            "XDG_CONFIG_HOME": "/config",
            "XDG_CACHE_HOME": "/cache",
            "DBUS_SESSION_BUS_ADDRESS": "unix:path=/r/absent",
        }
        for path in ("/home", RUNTIME, "/config", "/cache"):
            args.extend(["--tmpfs", path])
        for k in ("VARS", "TARGET", "NOTIFY"):
            env["HYPRLAND_NO_SD_" + k] = "1"
        for key, value in env.items():
            args.extend(["--setenv", key, value])
        subprocess.run(
            [*args, "--", "/usr/bin/python3", "-ISB", "-c", PROBE, HOOK, *addresses],
            check=True,
            timeout=10,
            close_fds=True,
        )
        with seat.accept()[0] as peer:
            check(peer.recv(16) == b"fixture", "synthetic logind channel")
        check(
            marker.read_bytes() == before
            and not any(select.select(listeners, [], [], 0)[0]),
            "propagation",
        )
    finally:
        seat.close()
        for s in listeners:
            s.close()
    return {"socketBytes": size, "deniedEndpoints": len(addresses)}
