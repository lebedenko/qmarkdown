"""Build the M5.8 viewer with a separate instrumented module."""

from prepare import ROOT
from prepare_alignment import alignment
from prepare_updates import build

BASE = ROOT / "build/m58"

if __name__ == "__main__":
    build(BASE, alignment, "-DM56_ALIGNMENT=ON", "-DM57_PHASE=ON", "-DM58_TIMING=ON")
