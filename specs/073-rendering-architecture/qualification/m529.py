"""M5.29 private desktop readiness and separately authorized timing capture."""

import json
import re
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import ExitStack
from pathlib import Path

import m527
import m527_analysis as a
import m528
from m527 import HERE, ROOT, check, digest, encode, read, safe

BASE = ROOT / "build/m529"
LIMITS = {"readiness": 10, "capture": 30}
BINARIES = ("probe", "mock", "courier", "test-client", "server", "legacy-client")
SOURCES = (
    "m527.cpp",
    "m527.py",
    "m527_analysis.py",
    "m528.py",
    "m528.cpp",
    "test_m527.py",
    "../desktop/validate.py",
    "acceptance.py",
    "m529.cpp",
    "m529_server.c",
    "m529.py",
    "test_m529.py",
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
            source = "m528.cpp" if name == "legacy-client" else "m529.cpp"
            compiler = (
                ["cc", HERE / "m529_server.c"]
                if server
                else ["c++", "-std=c++20", HERE / source]
            )
            run(
                *compiler,
                *flags,
                *(["-DM529_MOCK"] if name == "test-client" else []),
                *(["-DM528_MOCK"] if name == "legacy-client" else []),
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


def validate_transfer(raw, client):
    log = raw["processes"][client]
    m528.success(log, client)
    lines = log["stdout"].splitlines()
    globals_seen = [
        int(line.split()[1])
        for line in lines
        if line.startswith("wp_drm_lease_device_v1 ")
    ]
    received = [d["global"] for d in raw["descriptors"]]
    check(
        received
        and received == sorted(globals_seen)
        and len(set(received)) == len(received),
        "incomplete transfer",
    )
    for descriptor in raw["descriptors"]:
        prefix = f"global {descriptor['global']} "
        events = [
            line.removeprefix(prefix) for line in lines if line.startswith(prefix)
        ]
        major, minor = descriptor["device"]
        check(
            events[:4]
            == [
                f"drm_fd {major}:{minor}",
                "non-master confirmed",
                "transferred",
                "release requested",
            ]
            and events[-1]
            in (
                "acknowledgement immediate",
                "acknowledgement delayed",
                "acknowledgement missing",
            ),
            "invalid descriptor provenance",
        )


def observe(root, raw, fixture, baseline):
    mock = fixture is not None
    raw["monitors"] = fixture["monitors"] if mock else m528.monitors(raw)
    a.display(raw["monitors"])
    with ExitStack() as stack:
        fds = m528.descriptors(root, raw, fixture, stack)
        validate_transfer(raw, "test-client" if mock else "courier")
        proc, log = stack.enter_context(
            m528.child(raw, [root / ("mock" if mock else "probe")], True, pass_fds=fds)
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
        check(
            m528.configuration(raw) == m528.configuration(baseline),
            "configuration changed",
        )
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
    raw, manifest = m528.evidence(root, phase, tools, kind, parent)
    if not raw["failure"] or raw["reads"]:
        validate_transfer(raw, "courier" if kind == "native" else "test-client")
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
        check(
            m528.configuration(raw) == m528.configuration(baseline),
            "configuration changed",
        )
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
        unittest.main(module="test_m529", argv=[sys.argv[0]])
    elif args in (["readiness"], ["preflight"]):
        raw = execute(BASE, "capture" if args == ["preflight"] else "readiness")
        if raw["failure"]:
            raise SystemExit(raw["failure"])
    elif len(args) == 2 and args[0] == "replay":
        replay(BASE, args[1])
    else:
        raise SystemExit("prepare | selftest | readiness | preflight | replay NAME")
