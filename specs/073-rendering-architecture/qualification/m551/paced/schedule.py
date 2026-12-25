"""Use only the authenticated publication-02 motion clock."""

import json

from m527 import check, digest, read
from m549.workload import OUT, reference

SECOND = 10**9


def schedule():
    reference()
    path = OUT.parent / "m52/publication-02/6.12.0-vulkan-A-trace-every/stdout"
    client = read(path)
    check(
        digest(client)
        == "18cfbca3148d3c0694c85273c1bfa500eefef5c9df07ea41a92bf4b4c3452d85",
        "client changed",
    )
    startup = json.loads(client.splitlines()[2])["startup"]
    times = [row["advanceNs"] for row in startup["updates"]]
    check(
        not startup["overflow"]
        and len(times) == 1649
        and times == sorted(set(times))
        and 0 <= times[0]
        and times[479] < startup["warmupNs"] == 2 * SECOND <= times[480]
        and times[-1] < startup["endNs"] == 7 * SECOND,
        "update clock",
    )
    return times


if __name__ == "__main__":
    print(*schedule())
