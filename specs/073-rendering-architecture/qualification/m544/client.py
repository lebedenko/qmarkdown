"""The normal M5.42 exercise and stdout transcript stay byte-for-byte intact."""

from m527 import check
from m542.client import source as previous


def source():
    text = previous()
    marker = 'T542("WDRA",ID(surface));'
    check(text.count(marker) == 1, "withdraw insertion")
    return text.replace(
        marker,
        """T542("FLUS",ID(surface));
      if (wl_display_roundtrip(display) < 0 || pending != 2 ||
          requests[0].done || requests[1].done)
        exit(6);
      T542("ACKD",ID(surface),(unsigned)pending);
      """
        + marker,
    )
