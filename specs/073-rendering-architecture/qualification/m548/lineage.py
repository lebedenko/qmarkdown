"""Additional physical joins over lanes accepted by the frozen reader."""

from collections import Counter, defaultdict

from m527 import check
from m542.decode import split, words
from m544.evidence import bundle
from m546.decode import lane


def clock(raw, observed):
    sec, usec, seq = raw
    before, after, refresh, public, flags = observed
    fallback = sec <= 2
    check(
        0 <= usec < 10**6
        and split(before) == (sec, usec * 1000)
        and (fallback or before == after)
        and split(after)[1] < 10**9
        and seq == public
        and refresh == 10**12 // 74994
        and flags == (13 if fallback else 15),
        "clock conversion",
    )
    return {
        "seconds": sec,
        "microseconds": usec,
        "sequence": seq,
        "substituted": fallback,
        "converted": split(before),
        "deliveredTime": split(after),
        "refresh": refresh,
        "flags": flags,
    }


def submissions(rows, clocks):
    # Scope pointer lookups to the latest plan at arm time, before reuse.
    plans, arms, raw, attempts, lines, results = {}, {}, {}, {}, {}, {}
    early = set()
    flips = Counter()
    rejected = []
    initial = []
    for i, row in enumerate(rows, 1):
        match row:
            case ("RSRV", reg, h, out):
                attempts[reg] = (h, out)
            case ("RJCT", reg):
                rejected.append(attempts[reg][0])
            case ("LINE", reg, primary, fb, 1, 0) if reg:
                lines[reg] = (primary, fb)
            case ("PLAN", fb, fbid, slot, k, primary):
                plans[slot, k] = (primary, fb, fbid, i)
            case ("ARMD", slot, k, t, *_):
                arms[k, t] = (slot, *plans[slot, k])
            case ("RAWE", k, t, *stamp):
                raw[k, t] = stamp
            case ("FLIP", k, t, *_):
                flips[k, t] += 1
            case ("ERLY", k, t):
                early.add((k, t))
            case ("LOOK", reg, slot, t, public):
                # Both pinned guests use a single controller.
                ((k, _),) = [key for key in arms if key[1] == t]
                actual, primary, fb, fbid, pos = arms[k, t]
                check(
                    slot == actual and flips[k, t] == 1 + ((k, t) in early),
                    "redispatch",
                )
                if not reg:
                    initial.append(t)
                    continue
                h, out = attempts[reg]
                check(lines[reg] == (primary, fb) and h not in results, "plane lineage")
                results[h] = {
                    "attempt": h,
                    "registration": reg,
                    "output": out,
                    "controller": k,
                    "flip": t,
                    "slot": slot,
                    "primary": primary,
                    "framebuffer": fb,
                    "framebufferId": fbid,
                    "planRecord": pos,
                    "lookupRecord": i,
                    "publicSubmission": public,
                    "early": (k, t) in early,
                    "clock": clock(raw[k, t], clocks[str(h)]),
                }
            case ("EVNT", reg, t, *policy) if reg:
                check(policy == [74994, 15, 0, 1, 0], "refresh or flip flags")
            case ("CALL", h):
                results[h]["callbackRecord"] = i
    check(
        rejected == [1]
        and initial == [1]
        and len(attempts) == len(results) + 1
        and set(map(int, clocks)) == results.keys()
        and all("callbackRecord" in r for r in results.values()),
        "submission closure",
    )
    return results


def clients(lanes, pids):
    requests = {}
    for role in (32, 160):
        prefix = pids[role] << 32
        live = {}
        for row in lanes[role]:
            match row:
                case ("CSRF", _, generation):
                    surface = prefix | generation
                case ("CREQ", _, wire, n, label):
                    key = str(prefix | (label + 1))
                    live[wire] = key
                    requests[key] = {"surface": surface, "commit": n, "wire": wire}
                case ("PRES", wire, *values):
                    requests[live.pop(wire)]["received"] = words(values)
                case ("CDIS", wire):
                    requests[live.pop(wire)]["discarded"] = True
    return requests


def applications(rows, requests):
    # FBRQ and CREQ are in per-client wire order, including discarded requests.
    pending = iter(requests.values())
    resources = {}
    current = {}
    for pos, row in enumerate(rows, 1):
        match row:
            case ("FBRQ", s, wire, f, _):
                req = next(pending)
                check(req["wire"] == wire, "wire order")
                req["resource"] = f
                resources[f] = req
            case ("CMIT", s, attachment, 2):
                current[s] = (pos, attachment)
            case ("APLY", s, state, attachment, content) if attachment:
                start, buffer = current.pop(s)
                check(attachment == buffer, "applied attachment")
                for link in rows[start : start + 2]:
                    check(link[:2] == ("LINK", s), "commit link")
                    resources[link[2]].update(
                        commitRecord=start,
                        applyRecord=pos,
                        state=state,
                        content=content,
                    )
            case ("REAP", f, _):
                resources.pop(f)["retirementRecord"] = pos
    check(
        not resources
        and not current
        and next(pending, None) is None
        and all("applyRecord" in r for r in requests.values()),
        "application inventory",
    )


def group(requests, owners):
    check(requests.keys() == owners.keys(), "request inventory")
    groups = defaultdict(list)
    for key, r in requests.items():
        owner = owners[key]
        identity = r["surface"], r["commit"]
        if owner["status"] == "presented":
            check(
                identity == (owner["surface"], owner["commit"]) and "received" in r,
                "client commit",
            )
            groups[identity].append(key)
        else:
            check(
                "received" not in r
                and ("discarded" in r) == (owner["status"] == "replaced"),
                "nonpresentation",
            )
    seen = set()
    for pair in groups.values():
        check(len(pair) == 2, "resource count")
        a, b = pair
        check(
            owners[a] == owners[b]
            and requests[a]["wire"] != requests[b]["wire"]
            and requests[a]["received"] == requests[b]["received"]
            and owners[a]["attempt"] not in seen,
            "conflicting ownership",
        )
        seen.add(owners[a]["attempt"])
    return groups


def presentations(rows, requests, owners, completed):
    frames = []
    for keys in group(requests, owners).values():
        owner = owners[keys[0]]
        submission = completed[owner["attempt"]]
        check(
            all(
                owner[k] == submission[k]
                for k in ("registration", "flip", "controller", "output")
            ),
            "submission",
        )
        start, batch = owner["buffer"], owner["batch"]
        op, s, buffer, count = rows[start - 1]
        check(op == "CMIT" and count == 2, "commit record")
        resources = [r[2] for r in rows[start : start + 2] if r[:2] == ("LINK", s)]
        apply = next(r for r in rows[start:] if r[:2] == ("APLY", s))
        content = apply[4]
        check(
            apply[3] == buffer and rows[batch - 1][:3] == ("DRAW", 0, 0), "application"
        )
        batch_ptr = rows[batch - 1][3]
        sample = next(r for r in rows[batch:] if r[0] == "SAMP")
        check(sample[1] == batch_ptr and sample[3:5] == (s, content), "sample")
        stamp = submission["clock"]
        expected = [
            0,
            *stamp["deliveredTime"],
            stamp["refresh"],
            0,
            stamp["sequence"],
            stamp["flags"] & 7,
        ]
        callback = submission["callbackRecord"]
        end = next(
            i
            for i in range(callback, len(rows))
            if rows[i] == ("BACK", owner["attempt"])
        )
        for key, f in zip(keys, resources, strict=True):
            req = requests[key]
            creation = next(
                r for r in reversed(rows[:start]) if r[0] == "FBRQ" and r[3] == f
            )
            check(
                creation[1:3] == (s, req["wire"])
                and ("LIVE", s, f, content) in rows[start:batch]
                and ("MEMB", sample[2], f) in rows[batch:callback],
                "resource membership",
            )
            (send,) = [r for r in rows[callback:end] if r[:2] == ("SEND", f)]
            check(
                send[-1] == sample[2]
                and words(send[2:-1]) == expected == req["received"],
                "seven words",
            )
            check(
                req["resource"] == f
                and req["content"] == content
                and req["commitRecord"] == start,
                "client application",
            )
        frames.append(
            {
                "owner": owner,
                "requests": keys,
                "content": content,
                "state": apply[2],
                "attachment": buffer,
                "sample": sample[2],
            }
        )
    return frames


def analyze(case, manifest, wire, nonce, result):
    trailer = b"manifest " + wire.split(b"\nmanifest ")[1].removesuffix(b"\nend ok\n")
    data, pids = bundle(trailer.splitlines(), case, manifest)
    if 2560 in data:
        data[2560], data[320] = data[2560][: 2560 * 64], data[2560][2560 * 64 :]
        pids[320] = pids[2560]
    lanes = {k: lane(v, k, pids[k], case, nonce) for k, v in data.items()}
    summary = {
        "occupancy": {k: len(v) for k, v in lanes.items()},
        "attribution": result["attribution"],
        "payload": result["payload"],
    }
    if case in ("reference", "fallback"):
        return summary
    rows = lanes[2560]
    completed = submissions(rows, result["clocks"])
    requests = clients(lanes, pids)
    applications(rows, requests)
    owners = result["requests"]
    frames = presentations(rows, requests, owners, completed)
    application = {f["owner"]["attempt"] for f in frames}
    early = sum(r["early"] for r in completed.values())
    check(
        len(frames) == 6
        and (len(completed), early) == ((24, 0) if case == "sync" else (22, 13))
        and all(
            not r["clock"]["sequence"] and not r["clock"]["substituted"]
            for r in completed.values()
        ),
        "guest observations",
    )
    return dict(
        summary,
        requests={k: dict(v, **owners[k]) for k, v in requests.items()},
        counts=Counter(r["status"] for r in owners.values()),
        frames=frames,
        completed=completed,
        background=sorted(completed.keys() - application),
        rejected=[1],
        unregisteredFlip=[1],
        early=early,
    )
