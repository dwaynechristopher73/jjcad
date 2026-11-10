"""Item N21 (backlog P22 and P30; decisions 80 and 212; reference 9.2) on the real window, judged on the canvas's
pixels: after a Mirror of ten lines by real clicks, the mirror line's Symmetry badges stand in one column beside it,
inside its length, none past its ends; a 3-Tangent Circle drawn by real clicks carries its Tangent badges where it
touches each line, none at its rightmost point, where all three stood before. The rules themselves are
``tests/unit/sketch/test_badge_placement.py``'s."""

from __future__ import annotations

import math

from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QApplication

from tests.ui.sketch.conftest import LEFT, at, click, editor, grab_canvas, move_to, pixel, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk3_dimensions import is_dimension_grey
from tests.ui.sketch.test_sketch_chunk4_shapes import create_button, pick_from_dropdown
from tests.ui.sketch.test_sketch_chunk5_trim import modify_button

MIRROR_LINE = ((-30.0, -28.0), (-30.0, -6.0))  # left of the navigation bar and of the sample's box
LINES = [((-65.0, -30.0 + 3.0 * i), (-50.0, -30.0 + 3.0 * i)) for i in range(10)]  # left of the mirror line, under the x axis


def grey_in(image, ratio, x0: int, y0: int, x1: int, y1: int) -> int:
    """How many pixels of the badges' light grey the grab holds in a box of logical canvas pixels."""
    return sum(1 for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) if is_dimension_grey(pixel(image, ratio, QPoint(x, y))))


def test_a_mirror_of_ten_lines_keeps_the_mirror_lines_badges_inside_its_length(window, canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, canvas, session)
    for a, b in LINES:
        ed.sketch.add_line(a, b)
    mirror_line = ed.sketch.add_line(*MIRROR_LINE, linetype="construction").id
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    qtbot.mouseClick(modify_button(window, "sketch.mirror"), LEFT)
    QApplication.instance().processEvents()
    dialog = window.region("command_dialogs").active_widget
    assert dialog is not None and dialog.objectName() == "mirror_dialog"
    for a, b in LINES:
        click(qtbot, canvas, at(canvas, session, (a[0] + b[0]) / 2, a[1]))
    qtbot.mouseClick(dialog.line, LEFT)
    click(qtbot, canvas, at(canvas, session, -30.0, -17.0))
    assert ed.tool.line_id == mirror_line and len(ed.tool.objects) == 10
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert len([c for c in ed.sketch.constraints.values() if c.type == "symmetric"]) == 10
    move_to(canvas, at(canvas, session, -60.0, 20.0))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    top, bottom = at(canvas, session, *MIRROR_LINE[1]), at(canvas, session, *MIRROR_LINE[0])  # the line's ends on screen, y down
    left, right = top.x() + 5, top.x() + 23  # the column the badges stand in, beside the line
    inside = grey_in(image, ratio, left, top.y(), right, bottom.y())
    above = grey_in(image, ratio, left, top.y() - 120, right, top.y() - 2)
    below = grey_in(image, ratio, left, bottom.y() + 2, right, bottom.y() + 120)
    assert inside >= 60, f"no column of Symmetry badges beside the mirror line ({inside} grey pixels inside its length)"
    assert above == 0 and below == 0, (
        f"Symmetry badges past the mirror line's ends ({above} grey pixels above its top end, {below} below its bottom end; {inside} inside)"
    )


TRIANGLE = (((-70.0, -28.0), (-20.0, -28.0)), ((-70.0, -28.0), (-45.0, 15.301)), ((-20.0, -28.0), (-45.0, 15.301)))  # side 50, left of the y axis
CENTRE, RADIUS = (-45.0, -28.0 + 50.0 * math.sqrt(3) / 6), 50.0 * math.sqrt(3) / 6
TOUCH = ((-45.0, -28.0), (-57.5, -6.349), (-32.5, -6.349))


def test_a_three_tangent_circles_badges_sit_where_it_touches_each_line(window, canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, canvas, session)
    for a, b in TRIANGLE:
        ed.sketch.add_line(a, b)
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    pick_from_dropdown(qtbot, create_button(window, "sketch.circle"), "sketch.circle.3tangent")
    settle(qtbot, canvas, 3)
    for a, b in TRIANGLE:  # each line clicked a quarter along it, away from where the circle will touch it
        click(qtbot, canvas, at(canvas, session, a[0] + (b[0] - a[0]) * 0.25, a[1] + (b[1] - a[1]) * 0.25))
    settle(qtbot, canvas, 3)
    sketch = editor(session).sketch
    circles = [e for e in sketch.entities.values() if e.type == "circle"]
    assert len(circles) == 1 and math.dist(circles[0].center, CENTRE) < 1e-3 and abs(circles[0].radius - RADIUS) < 1e-3, circles
    assert len([c for c in sketch.constraints.values() if c.type == "tangent"]) == 3
    QApplication.instance().sendEvent(window, _escape())
    move_to(canvas, at(canvas, session, -100.0, 30.0))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    rightmost = at(canvas, session, CENTRE[0] + RADIUS, CENTRE[1])
    stacked = grey_in(image, ratio, rightmost.x() + 6, rightmost.y() - 30, rightmost.x() + 26, rightmost.y() + 12)
    assert stacked == 0, f"Tangent badges still stacked at the circle's rightmost point ({stacked} grey pixels beside it)"
    for touch in TOUCH:
        p = at(canvas, session, *touch)
        near = grey_in(image, ratio, p.x() - 34, p.y() - 34, p.x() + 34, p.y() + 34)
        assert near >= 50, f"no pair of Tangent badges where the circle touches a line at {touch} ({near} grey pixels within 34 px)"


def _escape():
    from PySide6.QtCore import QEvent, Qt
    from PySide6.QtGui import QKeyEvent

    return QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Escape, Qt.KeyboardModifier.NoModifier)
