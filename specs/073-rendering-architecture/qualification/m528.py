"""M5.28 private desktop readiness and separately authorized timing capture."""

import json
import os
import re
import signal
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import ExitStack, contextmanager
from pathlib import Path

import m527
import m527_analysis as a
from m527 import HERE, ROOT, check, digest, encode, read, safe

BASE = ROOT / "build/m528"
LIMITS = {"readiness": 10, "capture": 30}
BINARIES = ("probe", "mock", "courier", "test-client", "server")
SOURCES = (
    "m527.cpp",
    "m527.py",
    "m527_analysis.py",
    "m528.cpp",
    "m528_server.c",
    "m528.py",
    "test_m528.py",
)


def identity(root):
    files = [HERE / n for n in SOURCES] + [root / n for n in BINARIES]
    return {p.name: digest(read(p)) for p in files}


def prepare(root):
    safe(root)
    root.mkdir(parents=True, exist_ok=True)
    check(not any((root / n).exists() for n in LIMITS), "reserved evidence")
    xml = (
        Path(
            subprocess.check_output(
                ["pkg-config", "--variable=pkgdatadir", "wayland-protocols"], text=True
            ).strip()
        )
        / "staging/drm-lease/drm-lease-v1.xml"
    )
    with tempfile.TemporaryDirectory(dir=root) as temp:
        stage = Path(temp)
        m527.prepare(stage)

        def run(*args):
            subprocess.run(args, cwd=stage, check=True)

        for mode, out in (
            ("client-header", "lease-client.h"),
            ("server-header", "lease-server.h"),
            ("private-code", "lease.c"),
        ):
            run("wayland-scanner", mode, xml, out)
        flags = ["-Wall", "-Wextra", "-Werror", "-I."]
        run("cc", *flags, "-c", "lease.c")
        for name in BINARIES[2:]:
            server = name == "server"
            libs = subprocess.check_output(
                [
                    "pkg-config",
                    "--cflags",
                    "--libs",
                    "libdrm",
                    "wayland-server" if server else "wayland-client",
                ],
                text=True,
            ).split()
            compiler = (
                ["cc", HERE / "m528_server.c"]
                if server
                else ["c++", "-std=c++20", HERE / "m528.cpp"]
            )
            run(
                *compiler,
                *flags,
                *(["-DM528_MOCK"] if name == "test-client" else []),
                "lease.o",
                *libs,
                "-o",
                name,
            )
        (stage / "manifest.json").write_bytes(encode(identity(stage)))
        for name in (*BINARIES, "manifest.json"):
            (stage / name).replace(root / name)


def verified(root):
    safe(root)
    tools = identity(root)
    check(read(root / "manifest.json") == encode(tools), "tool identity")
    return tools


@contextmanager
def child(raw, args, interactive=False, **kwargs):
    log = raw["processes"][Path(args[0]).name] = {}
    with (
        tempfile.TemporaryFile(dir=raw["_folder"]) as out,
        tempfile.TemporaryFile(dir=raw["_folder"]) as err,
        subprocess.Popen(
            args,
            stdin=subprocess.PIPE if interactive else subprocess.DEVNULL,
            stdout=subprocess.PIPE if interactive else out,
            stderr=err,
            **kwargs,
        ) as proc,
    ):
        log["stdout"] = ""
        try:
            yield proc, log
            proc.wait()
        finally:
            if proc.poll() is None:
                proc.kill()
            log["status"] = proc.wait()
            err.seek(0)
            log["stderr"] = err.read().decode(errors="replace")
            if interactive:
                log["stdout"] += proc.stdout.read().decode(errors="replace")
            else:
                out.seek(0)
                log["stdout"] = out.read().decode(errors="replace")


def success(log, name):
    check(log["status"] == 0, f"{name} exited {log['status']} {log['stderr'].strip()}")


def monitors(raw):
    session = raw["session"] = {
        k: bool(os.getenv(k))
        for k in ("HYPRLAND_INSTANCE_SIGNATURE", "WAYLAND_DISPLAY", "XDG_RUNTIME_DIR")
    }
    check(os.getuid() == os.geteuid() != 0, "desktop user required")
    check(session["HYPRLAND_INSTANCE_SIGNATURE"], "missing HYPRLAND_INSTANCE_SIGNATURE")
    check(session["WAYLAND_DISPLAY"], "missing WAYLAND_DISPLAY")
    with child(raw, ["hyprctl", "monitors", "-j"]) as (_, log):
        pass
    success(log, "hyprctl")
    return json.loads(log["stdout"])


def descriptors(root, raw, fixture, stack):
    receiver, sender = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    stack.enter_context(receiver)
    stack.enter_context(sender)
    env = os.environ.copy()
    env.pop("WAYLAND_SOCKET", None)
    args = [sender.fileno()]
    client = "courier"
    if fixture is not None:
        client = "test-client"
        local, remote = socket.socketpair()
        stack.enter_context(local)
        stack.enter_context(remote)
        scenario = fixture.get("scenario", "single")
        stack.enter_context(
            child(
                raw,
                [root / "server", str(remote.fileno()), scenario],
                pass_fds=(remote.fileno(),),
            )
        )
        remote.close()
        args.append(local.fileno())
        env["WAYLAND_SOCKET"] = str(local.fileno())
        if scenario == "master":
            env["MOCK_MASTER"] = "1"
    with child(raw, [root / client, str(sender.fileno())], pass_fds=args, env=env) as (
        _,
        log,
    ):
        sender.close()
        if fixture is not None:
            local.close()
    success(log, client)
    fds = []
    while True:
        data, rights, flags, _ = socket.recv_fds(
            receiver, 32, 1, socket.MSG_CMSG_CLOEXEC
        )
        for fd in rights:
            stack.callback(os.close, fd)
        if not data and not rights:
            break
        check(
            len(rights) == 1 and not flags & (socket.MSG_TRUNC | socket.MSG_CTRUNC),
            "invalid SCM_RIGHTS",
        )
        fd = rights[0]
        number = os.fstat(fd).st_rdev
        raw["descriptors"].append(
            {"global": int(data), "device": [os.major(number), os.minor(number)]}
        )
        fds.append(fd)
    check(fds, "no descriptors")
    return fds


def configuration(raw):
    focused = a.display(raw["monitors"])
    return {
        "display": {
            k: focused[k] for k in ("name", "width", "height", "scale", "refreshRate")
        },
        "devices": sorted(d["device"] for d in raw["descriptors"]),
        "cards": raw["cards"],
        "gpus": raw["gpus"],
    }


def observe(root, raw, fixture, baseline):
    mock = fixture is not None
    raw["monitors"] = fixture["monitors"] if mock else monitors(raw)
    a.display(raw["monitors"])
    with ExitStack() as stack:
        fds = descriptors(root, raw, fixture, stack)
        proc, log = stack.enter_context(
            child(raw, [root / ("mock" if mock else "probe")], True, pass_fds=fds)
        )

        def send(value):
            proc.stdin.write(encode(value))
            proc.stdin.flush()

        def receive():
            line = proc.stdout.readline()
            log["stdout"] += line.decode(errors="replace")
            check(line, "unexpected helper exit")
            value = json.loads(line)
            if isinstance(value, dict) and "error" in value:
                raise ValueError(value["error"])
            return value

        send({"cards": fixture["cards"]} if mock else fds)
        inventory = receive()
        while "node" in inventory or "card" in inventory:
            key = "node" if "node" in inventory else "card"
            raw[key + "s"].append(inventory[key])
            inventory = receive()
        if mock:
            raw["cards"] = inventory["cards"]
        else:
            check(inventory == {"complete": True}, "incomplete inventory")
            check(
                sorted(c["primary"] for c in raw["cards"])
                == sorted(d["device"] for d in raw["descriptors"]),
                "descriptor inventory mismatch",
            )
        check(len(fds) == len(raw["cards"]), "descriptor count")
        target = raw["controller"] = a.controller(raw["cards"])
        send({**target, "gpus": fixture["gpus"]} if mock else target)
        raw["gpus"] = receive()
        raw["association"], raw["timing"] = a.association(
            raw["gpus"], raw["cards"], target
        )
        if baseline is None:
            # M5.27 treats EOF before sample zero as explicit cancellation.
            proc.stdin.close()
            line = proc.stdout.readline()
            log["stdout"] += line.decode(errors="replace")
            check(
                proc.wait() == 1 and line == b'{"error":"cancelled"}\n',
                "unexpected readiness termination",
            )
            return
        check(configuration(raw) == configuration(baseline), "configuration changed")
        previous = None
        for i in range(a.COUNT):
            send(i)
            if mock:
                send({**fixture["expected"], **fixture["reads"][i]})
            row = receive()
            raw["reads"].append(row)
            issue = a.inspect_read(row, previous, target["period"])
            check(not issue, issue)
            previous = row
        check(proc.wait() == 0, "probe failed")


def evidence(root, phase, tools, kind, parent=None):
    folder = root / phase
    safe(folder)
    blob = read(folder / "observations.json")
    manifest = {
        "phase": phase,
        "tools": tools,
        "kind": kind,
        "sha256": digest(blob),
        "readiness": parent,
    }
    check(read(folder / "manifest.json") == encode(manifest), "evidence identity")
    raw = json.loads(blob)
    check(
        encode(raw) == blob
        and (
            0 <= raw["elapsed"] < LIMITS[phase] * 10**9 or raw["failure"] == "timeout"
        ),
        "invalid observations",
    )
    if phase == "readiness":
        check(not raw["failure"] and not raw["reads"], "readiness required")
    if not raw["failure"] or raw["reads"]:
        config = configuration(raw)
        cards = raw["cards"]
        target = a.controller(cards)
        check(target == raw["controller"], "controller identity")
        check(
            a.association(raw["gpus"], cards, target)
            == (raw["association"], raw["timing"]),
            "renderer identity",
        )
        if kind == "native":
            check(
                config["devices"] == sorted(c["primary"] for c in cards),
                "descriptor identity",
            )
            check(
                len(cards) == len(raw["nodes"])
                and all(
                    node.items() <= card.items()
                    for node, card in zip(raw["nodes"], cards, strict=True)
                ),
                "inventory identity",
            )
            for name in ("hyprctl", "courier"):
                success(raw["processes"][name], name)
    return raw, manifest


def execute(root, phase, fixture=None):
    tools = verified(root)
    kind = "native" if fixture is None else "synthetic"
    baseline = parent = None
    if phase == "capture":
        baseline, meta = evidence(root, "readiness", tools, kind)
        parent = meta["sha256"]
    folder = root / phase
    folder.mkdir(mode=0o700)
    raw = {
        "_folder": folder,
        "nodes": [],
        "cards": [],
        "descriptors": [],
        "reads": [],
        "processes": {},
        "failure": None,
    }
    start = time.monotonic_ns()
    handlers = {
        s: signal.signal(s, m527.stop)
        for s in (signal.SIGALRM, signal.SIGINT, signal.SIGTERM)
    }
    try:
        signal.setitimer(signal.ITIMER_REAL, LIMITS[phase])
        observe(root, raw, fixture, baseline)
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        IndexError,
        subprocess.SubprocessError,
    ) as exc:
        raw["failure"] = str(exc) or type(exc).__name__
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        raw.pop("_folder")
        raw["elapsed"] = time.monotonic_ns() - start
        if raw["elapsed"] >= LIMITS[phase] * 10**9:
            raw["failure"] = "timeout"
        blob = encode(raw)
        (folder / "observations.json").write_bytes(blob)
        (folder / "manifest.json").write_bytes(
            encode(
                {
                    "phase": phase,
                    "tools": tools,
                    "kind": kind,
                    "sha256": digest(blob),
                    "readiness": parent,
                }
            )
        )
        for s, h in handlers.items():
            signal.signal(s, h)
    return raw


def replay(root, name, kind="native"):
    check(re.fullmatch("[a-z][a-z0-9_-]{0,31}", name), "unsafe replay name")
    tools = verified(root)
    baseline, meta = evidence(root, "readiness", tools, kind)
    raw, manifest = evidence(root, "capture", tools, kind, meta["sha256"])
    if raw["reads"]:
        check(configuration(raw) == configuration(baseline), "configuration changed")
    result = encode({"capture": manifest, "analysis": a.analyze(raw)})
    dest = root / "replay" / name
    safe(dest)
    dest.mkdir(parents=True)
    (dest / "report.json").write_bytes(result)
    return result


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["prepare"]:
        prepare(BASE)
    elif args == ["selftest"]:
        verified(BASE)
        unittest.main(module="test_m528", argv=[sys.argv[0]])
    elif args in (["readiness"], ["preflight"]):
        raw = execute(BASE, "capture" if args == ["preflight"] else "readiness")
        if raw["failure"]:
            raise SystemExit(raw["failure"])
    elif len(args) == 2 and args[0] == "replay":
        replay(BASE, args[1])
    else:
        raise SystemExit("prepare | selftest | readiness | preflight | replay NAME")
