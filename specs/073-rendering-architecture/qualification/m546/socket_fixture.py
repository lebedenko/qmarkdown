"""Drive the actual withdrawal-only guest executable over a private socket."""

import socket
import subprocess
import tempfile
from pathlib import Path
from unittest.mock import patch

import m542
from m527 import check, read
from m537 import ENV, image
from m542.client import source as immediate
from m542.decode import client
from m544.client import source as mapped
from m544.decode import acknowledged

from . import HERE
from .client import source
from .decode import lane, lifecycle


def compile_pair(tmp):
    (tmp / "trace.h").write_bytes(read(m542.HERE / "trace.h"))
    (tmp / "hl").mkdir()
    (tmp / "hl/listeners.hpp").write_bytes(read(HERE.parent / "m544/listeners.hpp"))
    (tmp / "client.c").write_text(immediate())
    with patch.object(image, "HERE", tmp):
        exe, _ = image.client(tmp)
        exe.rename(tmp / "immediate")
    (tmp / "client.c").write_text(mapped())
    with patch.object(image, "HERE", tmp):
        exe, _ = image.client(tmp)
        exe.rename(tmp / "mapped")
    (tmp / "client.c").write_text(source())
    with patch.object(image, "HERE", tmp):
        _, xmls = image.client(tmp)
    objects = []
    for xml in xmls:
        subprocess.run(
            ["wayland-scanner", "server-header", xml, tmp / (xml.stem + "-server.h")],
            check=True,
        )
        obj = tmp / (xml.stem + ".o")
        subprocess.run(["gcc", "-c", tmp / (xml.stem + ".c"), "-o", obj], check=True)
        objects.append(obj)
    subprocess.run(
        [
            "g++",
            "-std=c++23",
            "-Wall",
            "-Werror",
            "-I",
            tmp,
            "-I",
            tmp / "hl",
            HERE / "server.cpp",
            *objects,
            "-lwayland-server",
            "-o",
            tmp / "server",
        ],
        check=True,
    )
    subprocess.run(["gcc", m542.HERE / "collect.c", "-o", tmp / "collect"], check=True)


def exercise(tmp, mode):
    work = tmp / mode
    work.mkdir()
    nonce = "b" * 32
    env = dict(
        ENV,
        TRACE542=str(work),
        XDG_RUNTIME_DIR=str(work),
        WAYLAND_DISPLAY="test",
        nonce=nonce,
        case="sync",
    )
    with socket.socket(socket.AF_UNIX) as sock:
        sock.bind(str(work / "test"))
        sock.listen()
        fd = sock.fileno()
        with subprocess.Popen(
            [tmp / "server", str(fd)],
            pass_fds=(fd,),
            stderr=subprocess.DEVNULL if mode == "FAIL_ACK" else None,
            env=dict(env, ROLE542="dispatch", **{mode: "1"}),
        ) as server:
            try:
                with subprocess.Popen(
                    [
                        tmp
                        / (
                            mode.lower()
                            if mode in ("IMMEDIATE", "MAPPED")
                            else "client"
                        ),
                        "withdraw",
                    ],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    env=dict(env, ROLE542="withdraw"),
                ) as child:
                    try:
                        out, err = child.communicate(timeout=10)
                    finally:
                        if child.poll() is None:
                            child.kill()
                check(server.wait(timeout=10) == 0, "socket server")
            finally:
                if server.poll() is None:
                    server.kill()
    if mode in ("DELIVER", "PRESENT", "SYNC_OUTPUT", "FAIL_ACK"):
        check(child.returncode == 6 and b"W\n" not in out, "unexpected acknowledgement")
        return
    check(
        child.returncode == 0 and out == b"W\n" and err == f"{child.pid}\n".encode(),
        "socket client",
    )

    def records(size, pid):
        raw = subprocess.check_output(
            [tmp / "collect", work / f"{size}.{pid}", str(size), str(pid)]
        )
        return lane(raw[: size * 64], size, pid, "sync", nonce)

    rows = records(32, child.pid)
    if mode == "IMMEDIATE":
        try:
            acknowledged(rows)
        except ValueError:
            return
        raise ValueError("accepted immediate disconnect")
    (surface,) = client(acknowledged(rows), child.pid, True, [])
    dispatch = records(2560, server.pid)
    if mode == "MAPPED":
        try:
            lifecycle(dispatch, child.pid, surface)
        except ValueError as exc:
            check(str(exc) == "withdraw role or mapping", "mapped rejection")
            return
        raise ValueError("accepted mapped withdrawal")
    lifecycle(dispatch, child.pid, surface)
    tags = [row[0] for row in dispatch]
    check(
        (tags.index("DEST") > tags.index("REAP")) == (mode == "RESOURCE_FIRST"),
        "destruction order",
    )


def verify():
    with tempfile.TemporaryDirectory() as path:
        tmp = Path(path)
        compile_pair(tmp)
        for mode in (
            "RESOURCE_FIRST",
            "SURFACE_FIRST",
            "MAPPED",
            "IMMEDIATE",
            "DELIVER",
            "PRESENT",
            "SYNC_OUTPUT",
            "FAIL_ACK",
        ):
            exercise(tmp, mode)
