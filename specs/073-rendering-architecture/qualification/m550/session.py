"""Offline only. All login, desktop, sensor and process data are invented."""

import json

from m527 import check, digest, encode, read, safe
from m548.analysis import SCHEDULE, paired

from . import HERE, OUT, verify
from .analysis import accounting, metrics, tree
from .reader import sealed
from .synthetic import binary, generate

ORDER = "".join(SCHEDULE)
STEPS = [
    "prepare",
    "identity",
    "startup",
    "ready",
    "viewer",
    "drain",
    "seal",
    "shutdown",
    "collect",
    "account",
    "validate",
    "restore",
]
REFERENCE = {
    "qt": "6.12.0 Release",
    "backend": "Wayland Vulkan",
    "gpu": "RTX 4080 Laptop",
    "output": "Intel eDP-1",
    "mode": [2560, 1600, 240001],
    "scale": 125,
    "vrr": False,
    "focused": 6,
    "special": False,
    "viewer": "C",
    "workload": [102400, 480, 640, 720, 2, 5],
    "cache": "empty",
    "settle": 30,
    "power": "AC",
    "inputEvents": 0,
    "backgroundClients": 0,
    "notifications": 0,
}
DESKTOP = {
    "vt": 1,
    "applications": ["editor"],
    "workspace": 4,
    "targets": ["graphical-session"],
    "environment": "unchanged",
    "notifications": 0,
}
LOGIN = {
    "vt": 2,
    "local": True,
    "active": True,
    "owner": True,
    "seat": "seat0",
    "desktop": DESKTOP,
}


def environment(index, arm, manifest):
    base = OUT / "session" / str(index)
    env = {f"HYPRLAND_NO_SD_{key}": "1" for key in ("VARS", "TARGET", "NOTIFY")}
    env.update(
        HOME=str(base / "home"),
        XDG_RUNTIME_DIR=str(base / "run"),
        XDG_CONFIG_HOME=str(base / "config"),
        XDG_CACHE_HOME=str(base / "cache"),
        PATH=str(base / "empty"),
        DBUS_SESSION_BUS_ADDRESS="unix:path=" + str(base / "absent"),
        LD_LIBRARY_PATH=manifest["arms"][arm]["search"],
    )
    if arm == "I":
        env["M549_TRACE"] = str(base / "trace.bin")
    return env


def viewer_environment(index, arm, manifest):
    env = environment(index, arm, manifest)
    env.pop("M549_TRACE", None)
    sdk = OUT.parent / "qt-6.12.0"
    env.update(
        WAYLAND_DISPLAY=env["XDG_RUNTIME_DIR"] + "/private-wayland",
        QT_QPA_PLATFORM="wayland",
        QSG_RHI_BACKEND="vulkan",
        QT_PLUGIN_PATH=str(sdk / "plugins"),
        LD_LIBRARY_PATH=":".join(
            map(
                str,
                [
                    OUT.parent / "m511/6.12.0/src/QMarkdown",
                    sdk / "lib",
                    OUT.parent / "m542/deps/usr/lib",
                    OUT.parent / "m546",
                ],
            )
        ),
    )
    return env


def identity(manifest, arm):
    entry = manifest["arms"][arm]
    return {
        "executable": entry["executable"],
        "sha": entry["sha"],
        "mapped": entry["libraries"],
        "viewer": manifest["reference"],
        "viewerExecutable": str(OUT.parent / "m511/6.12.0/pacing-driver/viewer"),
        "config": str(HERE / "hyprland.lua"),
        "dynamic": {
            "private/qt-wayland": "mock-plugin",
            "private/vulkan": "mock-driver",
        },
    }


def ready(record, index, manifest):
    arm = ORDER[index]
    verify(
        [index, arm, 100 + 10 * index], [record["index"], record["arm"], record["pid"]]
    )
    verify(LOGIN, record["login"])
    verify(environment(index, arm, manifest), record["environment"])
    verify(viewer_environment(index, arm, manifest), record["viewerEnvironment"])
    verify(identity(manifest, arm), record["identity"])
    verify(REFERENCE, record["reference"])
    samples = record["samples"]
    check(
        len(samples) == 30
        and all(
            35 <= cpu <= 70
            and 30 <= gpu <= 60
            and 0 <= busy <= 5
            and 0 <= graphics <= 2
            for cpu, gpu, busy, graphics in samples
        ),
        "thermal or load window",
    )


def restored(record):
    verify(DESKTOP, record["after"])
    check(
        record["confirmed"] is True
        and record["remaining"] == []
        and 0 <= record["shutdownSeconds"] <= 5,
        "restoration",
    )


def evaluate(record, index, manifest, view, trace):
    ready(record, index, manifest)
    restored(record)
    verify(STEPS, record["steps"])
    pid = record["pid"]
    check(
        view["pid"] == pid + 2
        and record["serialized"] is True
        and record["drained"] is True,
        "collection",
    )
    cpu = accounting(record["cpu"], pid, view)
    result, work, publication = metrics(view)
    lineage = None
    if record["arm"] == "I":
        lineage = sealed(view, trace, record["trace"], pid, pid + 1)
    else:
        check(trace is None and record["trace"] is None, "observer in U")
    result.update(
        cpu=sum(cpu["total"]),
        arm=record["arm"],
        complete=True,
        correct=True,
        equivalent=True,
        overflow=False,
    )
    return result, {
        "temperatures": record["samples"][-1][:2],
        "viewer": digest(encode(view)),
        "cpu": cpu,
        "work": work,
        "publication": publication,
        "lineage": lineage,
        "metrics": {k: str(v) for k, v in result.items()},
    }


class Mock:
    def __init__(self, index, manifest):
        arm = ORDER[index]
        self.record = {
            "index": index,
            "arm": arm,
            "pid": 100 + 10 * index,
            "steps": [],
            "login": LOGIN,
            "environment": environment(index, arm, manifest),
            "identity": identity(manifest, arm),
            "viewerEnvironment": viewer_environment(index, arm, manifest),
            "reference": REFERENCE,
            "samples": [[50, 40, 2, 0] for _ in range(30)],
            "trace": None,
        }
        self.record = json.loads(encode(self.record))
        self.active = []
        self.manifest = manifest
        self.trace = None

    def step(self, name):
        r = self.record
        check(
            len(r["steps"]) < len(STEPS) and STEPS[len(r["steps"])] == name,
            "launch order",
        )
        pid = r["pid"]
        match name:
            case "prepare":
                self.active.append("observer")
            case "identity" | "ready":
                ready(r, r["index"], self.manifest)
            case "startup":
                self.active.extend(["compositor", "helper"])
            case "viewer":
                self.active.append("viewer")
                self.view, self.dispatch, self.worker = generate(
                    pid + 2, 1200 - r["index"] // 2 % 2
                )
            case "drain":
                self.active.remove("viewer")
                r["drained"] = True
            case "seal":
                if r["arm"] == "I":
                    self.trace = binary(pid, self.dispatch, self.worker)
                    r["trace"] = digest(self.trace)
            case "shutdown":
                self.active.remove("helper")
                self.active.remove("compositor")
            case "collect":
                r["serialized"] = True
                r["viewer"] = digest(encode(self.view))
            case "account":
                self.active.remove("observer")
                start = self.view["originNs"] + self.view["motionOffsetNs"]
                r["cpu"] = [
                    {
                        "role": role,
                        "pid": p,
                        "parent": parent,
                        "reaped": True,
                        "exclusive": True,
                        "clock": "synthetic-exact",
                        "motion": [start, start + 2000000000, start + 7000000000],
                        "samples": [
                            [0, 0],
                            [10, 3],
                            [30, 8],
                            [80, 20],
                            [95 + int(r["arm"] == "I"), 25],
                        ],
                    }
                    for role, (p, parent) in tree(pid).items()
                ]
            case "validate":
                accounting(r["cpu"], pid, self.view)
                metrics(self.view)
                if self.trace:
                    sealed(self.view, self.trace, r["trace"], pid)
            case "restore":
                self.restore()
        r["steps"].append(name)

    def restore(self):
        self.record.update(
            remaining=self.active.copy(),
            shutdownSeconds=2,
            after=DESKTOP,
            confirmed=True,
        )
        restored(self.record)

    def run(self, path, interrupt=None):
        path.mkdir(mode=0o700)
        with (path / "journal").open("x") as journal:
            try:
                for name in STEPS:
                    if name == interrupt:
                        raise InterruptedError(name)
                    self.step(name)
                    if name == "drain":
                        (path / "viewer.json").write_bytes(encode(self.view))
                    if name == "seal" and self.trace:
                        (path / "trace.bin").write_bytes(self.trace)
                    print(name, file=journal, flush=True)
            except BaseException:
                self.record["stopped"] = self.active[::-1]
                self.active.clear()
                self.restore()
                (path / "partial.json").write_bytes(encode(self.record))
                raise
        (path / "record.json").write_bytes(encode(self.record))


def load(path, index, manifest):
    safe(path)
    r = json.loads(read(path / "record.json"))
    verify(STEPS, read(path / "journal").decode().splitlines())
    raw = read(path / "viewer.json")
    verify(r["viewer"], digest(raw))
    trace = path / "trace.bin"
    return evaluate(
        r, index, manifest, json.loads(raw), read(trace) if trace.exists() else None
    )


def equivalent(a, b):
    verify(a["work"], b["work"])
    verify(a["publication"], b["publication"])
    check(
        all(
            abs(x - y) <= 3
            for x, y in zip(a["temperatures"], b["temperatures"], strict=True)
        ),
        "pair temperature drift",
    )


def compare(results):
    runs, details = zip(*results)
    for a, b in zip(details[::2], details[1::2]):
        equivalent(a, b)
    verify("demonstrated", paired(runs))
    return details


def rehearse(root, manifest):
    safe(root)
    root.mkdir(mode=0o700)
    try:
        Mock(1, manifest).run(root / "interrupted", "seal")
    except InterruptedError:
        pass
    for i in range(len(ORDER)):
        Mock(i, manifest).run(root / str(i))
        if i % 2:
            left, right = [load(root / str(j), j, manifest)[1] for j in (i - 1, i)]
            equivalent(left, right)
    return inventory(root)


def inventory(root):
    safe(root)
    return {
        str(p.relative_to(root)): digest(read(p))
        for p in root.rglob("*")
        if not p.is_dir()
    }


def replay(root, manifest):
    verify(json.loads(read(root.parent / "inventory.json")), inventory(root))
    verify(
        {p.name for p in root.iterdir()}, {"interrupted", *map(str, range(len(ORDER)))}
    )
    partial = json.loads(read(root / "interrupted/partial.json"))
    ready(partial, 1, manifest)
    verify(partial["steps"], read(root / "interrupted/journal").decode().splitlines())
    check(
        not (root / "interrupted/trace.bin").exists() and partial["trace"] is None,
        "interrupted seal",
    )
    restored(partial)
    verify(STEPS[: STEPS.index("seal")], partial["steps"])
    verify(["helper", "compositor", "observer"], partial["stopped"])
    return compare([load(root / str(i), i, manifest) for i in range(len(ORDER))])
