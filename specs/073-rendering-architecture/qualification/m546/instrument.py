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

    def snapshot(tag):
        return f'T542("{tag}", PTR542(this), PTR542(m_client), unsigned(m_role->role()), m_mapped);'

    surface[94] = snapshot("BORN")
    surface[127] = (
        'T542("BUFF", PTR542(this), PTR542(m_pending.buffer.m_buffer.get()));'
    )
    surface[134] = snapshot("ROLE") + "\n" + surface[134]
    surface[673] = snapshot("USED") + surface[673]
    surface[302] = snapshot("DEAD") + "\n" + surface[302]
    surface[561] = surface[577] = snapshot("MAPD")
    routes = points["hl/src/protocols/PresentationTime.cpp"]
    for line in (174, 280):
        routes[line] += (
            '\nT542("PATH", PTR542(data.get()), PTR542(data->m_surface.lock().get()));'
        )
    # Keep the header inside the inventory checked by m536.tree.
    (root / "hl/listeners.hpp").write_bytes(
        (HERE.parent / "m544/listeners.hpp").read_bytes()
    )
    with patch.object(original, "POINTS", points):
        insert(root)
