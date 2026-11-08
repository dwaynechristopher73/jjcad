"""Item F11, decision 246: a Fix on a point draws that point green and leaves the curve it ends in its own colour, geometry
being drawn green only when it is itself fixed (Autodesk's Fix/UnFix: "The selected geometry turns green, indicating that
the geometry is locked."). Before F11 a Fix on a line's end drew the whole line green (S64, `p2c2.step_05_fixed`), though
a line with one end fixed can still turn and stretch about it. Real clicks on the Fix button and the canvas, judged on the
canvas's rendered pixels.
"""

from __future__ import annotations

from PySide6.QtCore import Qt

from jjcad.ui import theme
from tests.ui.sketch.conftest import (
    LEFT,
    at,
    click,
    coverage,
    draw_lines,
    editor,
    grab_canvas,
    has_colour_near,
    is_sketch_blue,
    key,
    move_to,
    settle,
    start_sketch_on_xy,
)
from tests.ui.sketch.test_sketch_chunk2_constraints import constraint_button


def is_fixed_green(rgb) -> bool:
    return all(abs(v - t) <= 45 for v, t in zip(rgb, theme.SKETCH_FIXED)) and rgb[1] > rgb[0] + 50 and rgb[1] > rgb[2] + 30


def fix(qtbot, window, canvas, session, x: float, y: float) -> None:
    qtbot.mouseClick(constraint_button(window, "fix"), LEFT)
    click(qtbot, canvas, at(canvas, session, x, y))
    key(qtbot, window, Qt.Key.Key_Escape)
    move_to(canvas, at(canvas, session, 40, 40))  # the cursor away, so nothing is lit by its hover
    settle(qtbot, canvas, 3)


def test_a_fix_on_a_lines_end_greens_that_point_and_not_the_line(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-50, -10), (-10, -10)], window=window)
    fix(qtbot, window, canvas, session, *editor(session).sketch.point("L1.end"))
    ed = editor(session)
    assert [c.refs for c in ed.sketch.constraints.values() if c.type == "fix"] == [["L1.end"]]
    image, ratio = grab_canvas(window, canvas)
    middle = (at(canvas, session, -44, -10), at(canvas, session, -16, -10))
    assert coverage(image, ratio, *middle, is_sketch_blue) >= 0.8, "the line is not drawn in its own colour"
    assert coverage(image, ratio, *middle, is_fixed_green) <= 0.1, "the line is drawn green for a Fix on its end"
    assert has_colour_near(image, ratio, at(canvas, session, -10, -10), is_fixed_green, radius=4), "the fixed end is not green"
    assert not has_colour_near(image, ratio, at(canvas, session, -50, -10), is_fixed_green, radius=4), "the free end is green"
    # a Fix on the line itself still greens the whole line (decision 246: geometry that is itself fixed)
    fix(qtbot, window, canvas, session, -30, -10)
    image, ratio = grab_canvas(window, canvas)
    assert coverage(image, ratio, *middle, is_fixed_green) >= 0.8, "the fixed line is not green"
