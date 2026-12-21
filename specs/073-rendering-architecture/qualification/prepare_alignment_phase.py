"""Build the four-policy M5.7 viewer against a separate instrumented copy."""

from prepare import ROOT
from prepare_alignment import alignment
from prepare_updates import build

BASE = ROOT / "build/m57"

if __name__ == "__main__":
    build(BASE, alignment, "-DM56_ALIGNMENT=ON", "-DM57_PHASE=ON")
