"""Extend frozen M5.46 probes only in I."""

from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from m542 import patch as probes
from m546.instrument import instrument

HERE = Path(__file__).parent
DRM = probes.AQ + "DRM.cpp"


def install(root):
    points = deepcopy(probes.POINTS)
    points["hl/src/main.cpp"] = {
        305: """if (const char* file549 = getenv("M549_TRACE")) {
    if (!Trace549::recorder549().finish(file549))
        return EXIT_FAILURE;
}"""
    }
    protocol = points["hl/src/protocols/PresentationTime.cpp"]
    protocol[109] = 'T542("MGRB",PTR542(client),PTR542(RESOURCE),id,ver);'
    protocol[117] = (
        'if(res) { T542("MGRE",PTR542(wl_resource_get_client(res)),wl_resource_get_id(res)); }'
    )
    protocol[137] = protocol[137].replace(
        "PTR542(CLIENT)",
        "PTR542(CLIENT),PTR542(pMgr),wl_resource_get_id(pMgr->resource()),uint64_t(pMgr->version())",
    )
    with patch.object(probes, "POINTS", points):
        instrument(root)
    (root / "trace.h").write_bytes((HERE / "trace.h").read_bytes())
    (root / "hl/listeners.hpp").write_bytes((HERE / "listeners.hpp").read_bytes())
    with (root / DRM).open("a") as stream:
        stream.write("""
namespace Trace549 {
static Recorder storage549;
Recorder& recorder549() { return storage549; }
}
""")
