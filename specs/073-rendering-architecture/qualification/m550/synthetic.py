"""Deterministic independent input producer. No system clock or process API."""

from m549.capacity import HEADER, LIMITS, SLOT
from m549.workload import PERIOD


def binary(pid, dispatch, worker):
    header = [549, 1, pid, 64]
    body = bytearray()
    for tid, rows, size in zip((pid, pid + 1), (dispatch, worker), LIMITS):
        n = len(rows)
        header.extend([tid, n, n, 0, size, n])
        for i, (tag, *args) in enumerate(rows, 1):
            body.extend(SLOT.pack(i, tag.encode(), *args, *([0] * (7 - len(args)))))
    data = HEADER.pack(*header) + body
    checksum = 14695981039346656037
    for byte in data:
        checksum = ((checksum ^ byte) * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return data + checksum.to_bytes(8, "little")


def generate(pid, n=1200):
    origin = pid * 10**9
    offset = 10**9
    startup = {
        "motionNs": offset,
        "warmupNs": 2 * 10**9,
        "endNs": 7 * 10**9,
        "renders": [],
        "updates": [],
        "overflow": False,
    }
    pub = {"version": 1, "complete": True, "sync": []}
    trace = {"events": [], "generations": []}
    view = {
        "pid": pid,
        "originNs": origin,
        "motionOffsetNs": offset,
        "surfaceId": 31,
        "observerId": 32,
        "requests": [],
        "frames": [],
        "monotonic": True,
        "publication": pub,
        "updateTrace": trace,
        "startup": startup,
        "cpu": 20_000_000,
        "prepared": 97000,
        "items": 71,
        "delegates": 0,
        "obsolete": 0,
        "sustained": {
            "elapsedNs": 9 * 10**9,
            "uploads": 18,
            "paints": 20,
            "preparations": 6,
            "evictions": 0,
            "gpuEvictions": 0,
            "cpuEvictions": 0,
        },
    }
    dispatch = [
        ("PEER", 1, 1, pid),
        ("MGRB", 1, 3, 32, 1),
        ("SURF", pid, 31, 2, 1),
        ("MGRB", 1, 4, 33, 2),
    ]
    worker = []
    deliveries = []
    release = []
    for i in range(n + 1):
        if i:
            ns = 2 * 10**9 + (i - 1) * PERIOD
            h = i + 480
        else:
            ns = -10000000
            h = 1
        sec, usec = divmod((origin + offset + ns + 1000000) // 1000, 1000000)
        seq = 5000 + h
        frame = {
            "presentedNs": sec * 10**9 + usec * 1000,
            "sequence": seq,
            "presentation": "presented",
            "refreshNs": PERIOD,
            "presentationFlags": 7,
            "syncOutputProxyId": 30,
        }
        if i:
            view["frames"].append(
                dict(
                    frame,
                    serial=i - 1,
                    tick=h,
                    submissionNs=ns,
                    swapNs=ns + 10000,
                    advanceNs=ns - 50000,
                    requestNs=ns - 40000,
                    syncStartNs=ns - 30000,
                    syncEndNs=ns - 20000,
                    renderStartNs=ns - 10000,
                )
            )
        else:
            view["first"] = frame
        obj = 100 + i * 2
        wire = obj + 10000
        view["requests"].append(wire)
        b, d, t, r = 20000 + h, 30000 + h, 40000 + h, 50000 + h
        stamp = sec << 32 | usec * 1000
        dispatch.extend(
            [
                ("CMIT", 2, 0, 0),
                ("ENQU", 2, 5),
                ("APLY", 2, 5, 0, i),
                ("MAKE", obj, 1, wire, 2 * i + 1),
                ("FBRQ", 2, wire, obj, 1, 3, 32, 1),
                ("MAKE", obj + 1, 1, wire + 1, 2 * i + 2),
                ("FBRQ", 2, wire + 1, obj + 1, 1, 4, 33, 2),
                ("CMIT", 2, 6, 2),
                ("LINK", 2, obj),
                ("LINK", 2, obj + 1),
                ("ENQU", 2, 5),
                ("APLY", 2, 5, 6, i + 1),
                ("LIVE", 2, obj, i + 1),
                ("LIVE", 2, obj + 1, i + 1),
                ("SAMP", b, d, 2, i + 1, 0),
                ("MEMB", d, obj + 1),
                ("MEMB", d, obj),
                ("PRIM", b, 7, 7),
                ("TRYH", h, b, 8, 1, 9),
                ("RSRV", r, h, 8),
                ("LINE", r, 7, 10, 1, 0),
                ("PLAN", 10, 11, 12, 13, 7),
                ("ARMD", 12, 13, t, h, 0, 0),
                ("RAWE", 13, t, sec, usec, seq),
                ("FLIP", 13, t, sec, usec, seq, 12),
                ("LOOK", r, 12, t, h),
                ("RETI", r, h, 8, h, 0, stamp, seq),
                ("RCPT", h, h, 0),
                ("CALL", h),
                ("WHEN", b, stamp, stamp, 15, 15, seq, PERIOD),
                ("DONE", b, 1, stamp, PERIOD, seq, 15),
            ]
        )
        worker.append([("WIOC", t, 0, 1), ("WORK", r, t, h, 1, 0)])
        send = [("ROUT", b, d)]
        for j in (0, 1):
            send.extend(
                [
                    ("SYNC", obj + j, 30, 8),
                    ("KIND", obj + j, 0, 0, 0, 1, 1 + j, 15),
                    ("SEND", obj + j, sec, usec * 1000 << 32 | PERIOD, seq, 7, d),
                ]
            )
            release.append(("REAP", obj + j, 1, 2 * i + 1 + j))
        deliveries.append(send)
        if i % 2 or i == n:
            for group in reversed(deliveries):
                dispatch.extend(group)
            deliveries.clear()
            dispatch.extend(reversed(release))
            release.clear()
    dispatch.extend(
        [("MGRE", 1, 32), ("DEST", 2), ("DOWN", 1, 1), ("MGRE", 1, 33), ("GONE", 1, 1)]
    )
    for tick in range(1, 481 + n):
        ns = (tick - 1) * PERIOD if tick <= 480 else 2 * 10**9 + (tick - 481) * PERIOD
        t = offset + ns
        startup["renders"].append(
            {
                "tick": tick,
                "submissionNs": t,
                "swapNs": t + 10000,
                "syncStartNs": t - 30000,
                "syncEndNs": t - 20000,
                "renderStartNs": t - 10000,
            }
        )
        startup["updates"].append(
            {"advanceNs": ns - 50000, "requestNs": ns - 40000, "returnNs": ns - 35000}
        )
        pub["sync"].append([tick, tick])
        trace["generations"].append([tick, tick, tick, tick, tick])
        for k, v in (
            ("layout", tick),
            ("published", tick),
            ("pubId", tick),
            ("pubEpoch", tick - 1),
            ("pubFlags", 28),
            ("delayMs", 5),
            ("opportunity", 0),
            ("publication", tick),
            ("surfaceReturn", tick),
        ):
            trace["events"].append([t - 35000, k, v, False])
    trace["events"].extend(
        [[8 * 10**9, "endMotion", 0, False], [8200000000, "settled", 0, False]]
    )
    trace["count"] = len(trace["events"])
    return view, dispatch, [row for pair in reversed(worker) for row in pair]
