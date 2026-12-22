"""Decode private M5.19 records in reservation order."""

from collections import namedtuple

from acceptance import check

Call = namedtuple("Call", "seq name tid start end result args")
CATEGORIES = {
    "submit": ("QueueSubmit", "QueueSubmit2", "QueueSubmit2KHR"),
    "present": ("QueuePresentKHR",),
    "acquire": ("AcquireNextImageKHR", "AcquireNextImage2KHR"),
    "wait": (
        "WaitForFences",
        "GetFenceStatus",
        "ResetFences",
        "WaitSemaphores",
        "WaitSemaphoresKHR",
        "QueueWaitIdle",
        "DeviceWaitIdle",
    ),
    "completion": ("EndCommandBuffer",),
}
CATEGORY = {n: k for k, names in CATEGORIES.items() for n in names}
LIFETIME = {
    "BeginCommandBuffer",
    "ResetCommandBuffer",
    "FreeCommandBuffers",
    "CmdWriteTimestamp",
    "CreateQueryPool",
    "DestroyQueryPool",
    "CreateSwapchainKHR",
    "DestroySwapchainKHR",
}


def decode(trace):
    count, overflow, *records = trace
    check(
        not overflow and 0 < count == len(records) <= 65536,
        "trace overflow or truncation",
    )
    last = {}
    calls = []
    for i, (seq, name, tid, start, end, result, *args) in enumerate(records):
        check(
            all(type(x) is int for x in (seq, tid, start, end, result, *args))
            and seq == i
            and tid > 0
            and 0 < start <= end
            and last.get(tid, 0) <= start
            and len(args) <= 24,
            "call order",
        )
        check(name in CATEGORY or name in LIFETIME, "unknown dispatch")
        check(
            result == 0
            or (result == 1000001003 and CATEGORY.get(name) in ("present", "acquire"))
            or (result in (1, 2) and CATEGORY.get(name) == "wait"),
            "Vulkan failure",
        )
        last[tid] = end
        calls.append(Call(seq, name, tid, start, end, result, args))
    return calls


def take(args):
    n = args.pop(0)
    check(0 <= n <= len(args), "handle count")
    values = args[:n]
    del args[:n]
    return values


def associate(calls, events):
    # Follow binary semaphore payloads, consuming each once, even on unrelated submits.
    waits = {}
    resets = {}
    chains = {}
    pending = {}
    payload = {}
    buffers = {}
    ended = set()
    pool = None
    pairs = {}
    links = {}
    for c in calls:
        n = c.name
        h, *a = c.args
        if n in ("WaitForFences", "ResetFences") and not c.result:
            for fence in take(a):
                if n == "WaitForFences":
                    waits[fence] = c
                else:
                    resets[fence] = (waits.pop(fence, None), c)
        elif n == "CreateQueryPool" and h == 2 and a[0] == 16384:
            check(pool is None, "ambiguous query pool")
            pool = a[1]
        elif n == "DestroyQueryPool" and h == pool:
            pool = None
        elif n == "CreateSwapchainKHR":
            check(a[0] not in chains, "live swapchain reused")
            chains[a[0]] = c.seq
        elif n == "DestroySwapchainKHR":
            del chains[h]
        elif n in ("BeginCommandBuffer", "ResetCommandBuffer", "FreeCommandBuffers"):
            for cmd in take(a) if n == "FreeCommandBuffers" else [h]:
                buffers.pop(cmd, None)
                ended.discard(cmd)
            if n == "BeginCommandBuffer":
                buffers[h] = []
        elif n == "CmdWriteTimestamp" and a[0] == pool:
            check(h in buffers and h not in ended, "query outside recording")
            buffers[h].append(c)
        elif n == "EndCommandBuffer":
            check(h in buffers and h not in ended, "command lifecycle")
            ended.add(h)
            if buffers[h]:
                first, last = buffers[h]
                i = first.args[2] // 2
                check(
                    first.args[2:] == [2 * i, 1]
                    and last.args[2:] == [2 * i + 1, 8192]
                    and i not in pairs
                    and i < len(events),
                    "query pair",
                )
                pairs[i] = (first, last, c)
        elif CATEGORY.get(n) == "acquire":
            sem, fence, image = a
            key = (chains[h], image)
            check(
                key not in pending and sem and sem not in payload,
                "ambiguous acquisition",
            )
            pending[key] = c
            payload[sem] = ({key}, set())
        elif CATEGORY.get(n) in ("submit", "present"):
            present = n == "QueuePresentKHR"
            batches = 1 if present else a.pop(1)
            if not present:
                fence = a.pop(0)
                sync = resets.pop(fence, None)
            for _ in range(batches):
                commands = [] if present else take(a)
                keys = set()
                indices = set()
                for sem in take(a):
                    images, serials = payload.pop(sem, (set(), set()))
                    keys.update(images)
                    indices.update(serials)
                if present:
                    for _ in range(a.pop(0)):
                        key = (chains[a.pop(0)], a.pop(0))
                        acquired = pending.pop(key)
                        if indices:
                            check(
                                keys == {key} and len(indices) == 1,
                                "image or submission mismatch",
                            )
                            i = next(iter(indices))
                            submit = links[i]["submit"]
                            first, last, end = pairs[i]
                            check(
                                len({x.tid for x in (first, last, end, submit, c)}) == 1
                                and acquired.end <= first.start
                                and submit.end <= c.start
                                and "present" not in links[i],
                                "render association",
                            )
                            links[i].update(
                                acquire=acquired,
                                present=c,
                                generation=key[0],
                                image=key[1],
                            )
                else:
                    for cmd in commands:
                        if buffers.get(cmd):
                            i = buffers[cmd][0].args[2] // 2
                            check(
                                cmd in ended and i in pairs and i not in links,
                                "duplicate or incomplete submit",
                            )
                            links[i] = {
                                "submit": c,
                                "completion": pairs[i][-1],
                                "first": pairs[i][0],
                                "last": pairs[i][1],
                            }
                            if sync:
                                wait, reset = sync
                                links[i]["reset"] = reset
                                if wait:
                                    links[i]["wait"] = wait
                            indices.add(i)
                    for sem in take(a):
                        check(sem not in payload, "unconsumed semaphore")
                        payload[sem] = (keys, indices)
            check(not a, "trailing handles")
    check(len(links) == len(events) == len(pairs), "missing render")
    for i, e in enumerate(events):
        link = links[i]
        check("present" in link, "missing presentation")
        if e["phase"] == "measurement":
            check(
                link["submit"].start >= e["at"]
                and link["present"].start < e["at"] + e["swap"],
                "outside swap",
            )
            # Qt samples origin before starting its elapsed timer. Keep the
            # signed offset and clip intersections, without moving either clock.
            e["returnMinusSwap"] = link["present"].end - e["at"] - e["swap"]
        e["serial"] = i
        e["calls"] = {k: v.seq if isinstance(v, Call) else v for k, v in link.items()}
    return links
