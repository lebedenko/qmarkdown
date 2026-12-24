"""Extend frozen insertions without changing the submission path."""

from copy import deepcopy
from unittest.mock import patch

from m542 import patch as original
from m542.patch import patch as insert

from . import HERE


def instrument(root):
    points = deepcopy(original.POINTS)
    points["hl/src/Compositor.cpp"] = {
        1: '#include "../listeners.hpp"',
        290: "Withdrawal::watch(m_wlDisplay);",
    }
    points["hl/src/protocols/PresentationTime.cpp"].update(
        {
            1: '#include "../../listeners.hpp"',
            40: "Withdrawal::feedback(m_resource->resource(), this);",
        }
    )
    surface = points["hl/src/protocols/core/Compositor.cpp"]
    surface[134] += """
for (const auto& f : m_pending.presentationFeedbacks)
    if (f) { T542("LINK", PTR542(this), PTR542(f.get())); }"""
    surface[673] = """
for (const auto& f : m_current.presentationFeedbacks)
    if (f) { T542("LIVE", PTR542(this), PTR542(f.get()), PTR542(m_content.get())); }"""
    # Keep the header inside the inventory checked by m536.tree.
    (root / "hl/listeners.hpp").write_bytes((HERE / "listeners.hpp").read_bytes())
    with patch.object(original, "POINTS", points):
        insert(root)
