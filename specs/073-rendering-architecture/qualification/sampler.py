"""Private read-only M5.17 observer. Keep the collection loop free of disk I/O."""

import ctypes as c
import json
import select
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

PERIOD = 20_000_000
CONFIG = {
    "periodNs": PERIOD,
    "fields": ["pstate", "graphicsMHz", "memoryMHz"],
    "timeoutSeconds": 5,
}


def require(code):
    if code:
        raise RuntimeError(f"NVML status {code}")


def collect(lib, uuid, samples, ready, stopped, now=time.monotonic_ns):
    require(lib.nvmlInit_v2())
    try:
        device = c.c_void_p()
        require(lib.nvmlDeviceGetHandleByUUID(uuid.encode(), c.byref(device)))
        actual = c.create_string_buffer(96)
        require(lib.nvmlDeviceGetUUID(device, actual, len(actual)))
        if actual.value != uuid.encode():
            raise ValueError("GPU identity")
        deadline = now()
        while not stopped(max(0, deadline - now()) / 1e9):
            start = now()
            if start < deadline:
                continue
            missed = (start - deadline) // PERIOD
            deadline += missed * PERIOD
            values = []
            errors = []
            for query, args in (
                (lib.nvmlDeviceGetPerformanceState, ()),
                (lib.nvmlDeviceGetClockInfo, (0,)),
                (lib.nvmlDeviceGetClockInfo, (2,)),
            ):
                value = c.c_uint()
                code = query(device, *args, c.byref(value))
                values.append(None if code else value.value)
                errors.append(code)
            samples.append(
                {
                    "deadline": deadline,
                    "start": start,
                    "end": now(),
                    "missed": missed,
                    "values": values,
                    "errors": errors,
                }
            )
            for code in errors:
                require(code)
            if len(samples) == 1:
                ready()
            deadline += PERIOD
    finally:
        require(lib.nvmlShutdown())


@contextmanager
def observe(path, uuid):
    timeout = CONFIG["timeoutSeconds"]
    with subprocess.Popen(
        [sys.executable, __file__, uuid, path.with_suffix(".samples.json")],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as proc:
        try:
            if (
                not select.select([proc.stdout], [], [], timeout)[0]
                or proc.stdout.readline() != b"ready\n"
            ):
                raise RuntimeError("observer startup")
            yield
        finally:
            proc.stdin.close()
            try:
                status = proc.wait(timeout)
            except subprocess.TimeoutExpired:
                proc.kill()
                raise
            if status:
                raise RuntimeError(f"observer exit {status}")


if __name__ == "__main__":
    _, uuid, file = sys.argv
    data = {"uuid": uuid, "samples": []}
    try:
        collect(
            c.CDLL("libnvidia-ml.so.1"),
            uuid,
            data["samples"],
            lambda: print("ready", flush=True),
            lambda delay: select.select([sys.stdin], [], [], delay)[0],
        )
    except Exception as error:
        data["failure"] = str(error)
        raise
    finally:
        data["stop"] = time.monotonic_ns()
        with Path(file).open("x") as out:
            json.dump(data, out)
