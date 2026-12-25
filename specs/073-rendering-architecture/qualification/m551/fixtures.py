"""Exercise the extended recorder ABI without running a target."""

from m550.synthetic import generate


def extended(n=3):
    view, rows, worker = generate(102, n)
    result = [("CONN", 9, 8, 1)]
    for row in rows:
        tag, *a = row
        if tag == "SAMP":
            b, _d, s, content, _ = a
            result.extend([("DRAW", 0, 0, b, 9, 0), ("DRAW", s, content, b, 0, 0)])
        elif tag == "PRIM":
            result.extend([("CAPT", a[0], 7), ("BTAG", a[0], 0, 0)])
        elif tag == "TRYH":
            h = a[0]
            result.append(("BEGN", h, 9, 8))
        elif tag == "RSRV":
            r = a[0]
        elif tag == "ARMD":
            t = a[2]
            result.append(("PREV", 12, 13, 0))
        elif tag == "ROUT":
            result.append(row)
            result.append(("PATH", a[1], 2))
            continue
        elif tag == "RCPT":
            continue  # emitted at reservation completion
        result.append(row)
        if tag == "TRYH":
            result.append(("SUBM", h, 8, 1))
        elif tag == "ARMD":
            result.extend(
                [
                    ("BIND", r, 12, t, h),
                    ("RCPT", h, h, 0),
                    ("RSLV", h, h, 0),
                    ("ASYN", h, 0),
                    ("RSLT", r, t, 12, h, 1, 1, 0),
                    ("HRES", h, 0),
                ]
            )
        elif tag == "LOOK":
            result.extend(
                [
                    ("BIND", r, 0, 0, h),
                    ("DISA", 12, 13, t),
                    ("EVNT", r, t, 240001, 15, 0, 1, 0),
                ]
            )
        elif tag == "RETI":
            result.extend([("FLSH", h, h, 0), ("RECV", h, h, 0, 8)])
        elif tag == "DONE":
            result.extend([("BACK", h), ("DONE", a[0], 0, 0, 0, 0, 0)])
    result.append(("DTCH", 9))
    return view, result, worker
