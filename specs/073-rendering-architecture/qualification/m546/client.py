"""Keep mapped setup and pacing exclusive to the normal exercise."""

from m527 import check
from m544.client import source as mapped


def source():
    text = mapped()
    for old, new in [
        (
            "struct xdg_surface *xdg = xdg_wm_base_get_xdg_surface",
            """struct xdg_surface *xdg = NULL;
  struct xdg_toplevel *top = NULL;
  if (!withdraw) {
    xdg = xdg_wm_base_get_xdg_surface""",
        ),
        (
            "struct xdg_toplevel *top = xdg_surface_get_toplevel",
            "top = xdg_surface_get_toplevel",
        ),
        (
            'xdg_toplevel_set_title(top, "M5.37");',
            'xdg_toplevel_set_title(top, "M5.37");\n  }',
        ),
        ("while (!configured)", "while (!withdraw && !configured)"),
        ("if (i != 1) {", "if (!withdraw && i != 1) {"),
        ('T542("CREQ",', 'if (withdraw && !proxy) exit(6);\n      T542("CREQ",'),
        (
            "wp_presentation_feedback_add_listener(",
            "if (wp_presentation_feedback_add_listener(",
        ),
        ("&requests[id]);", "&requests[id]) < 0 && withdraw) exit(6);"),
        ("static void output(", "static int withdrawing;\nstatic void output("),
        ("if (out != monitor)", "if (withdrawing) exit(6);\n  if (out != monitor)"),
        ("!shell || !presentation", "(argc != 2 && !shell) || !presentation"),
        (
            "xdg_wm_base_add_listener(shell,",
            "if (argc != 2) xdg_wm_base_add_listener(shell,",
        ),
        ("exercise(0, 1);", "withdrawing = 1;\n    exercise(0, 1);"),
    ]:
        check(text.count(old) == 1, "client insertion")
        text = text.replace(old, new)
    return text
