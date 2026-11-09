"""Phase 2 chunk 6b item N16 (backlog P1 as decision 210 reworded it; Confirm row U98, the plan's CN1; reference 5.1's
"perpendicular when press-dragging away from an existing edge"): Line's first press on the inside of an existing line,
dragged, draws a line perpendicular to it; on an arc, a line tangent to it; each with a point-on-curve coincident at
its start and a Perpendicular or Tangent constraint. No perpendicular arc.

Real QTest presses, moves and releases on the window (never the real pointer), judged on screen grabs: the preview
runs along the curve's normal or tangent whatever side the cursor wanders to, with the constraint's glyph beside the
cursor; the release places that line, and the chain goes on from its end.
"""

from __future__ import annotations

import math

from PySide6.QtCore import QPoint, Qt

from tests.ui.sketch.conftest import (
    LEFT,
    NONE,
    at,
    drag,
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
from tests.ui.sketch.test_sketch_chunk4_inference import constraints_of, count_in, painter


def line_through(session, sketch_before: set[str]) -> str:
    new = [i for i, e in editor(session).sketch.entities.items() if i not in sketch_before and e.type == "line"]
    assert len(new) == 1, f"one new line expected, got {new}"
    return new[0]


def press_drag(qtbot, window, canvas, session, start: tuple[float, float], path: list[tuple[float, float]]) -> None:
    """Line's first press at ``start`` (sketch mm), moves through ``path`` with the button held: the last move's preview
    is read before the release (``check``)."""
    pos = at(canvas, session, *start)
    move_to(canvas, pos)
    settle(qtbot, canvas)
    qtbot.mousePress(canvas, LEFT, NONE, pos)
    for x, y in path:
        move_to(canvas, at(canvas, session, x, y), LEFT)
    settle(qtbot, canvas)


def test_a_press_drag_from_inside_a_line_draws_a_line_perpendicular_to_it(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-30, 10), (30, 10)], window=window)
    before = set(editor(session).sketch.entities)
    key(qtbot, window, Qt.Key.Key_L)
    press_drag(qtbot, window, canvas, session, (12, 10), [(13, 14), (15, 20), (18, 26), (20, 30)])  # the cursor wanders off the normal

    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, at(canvas, session, 12, 20), is_sketch_blue, 2), "the preview does not run along the line's normal"
    assert not has_colour_near(image, ratio, at(canvas, session, 16, 20), is_sketch_blue, 2), "the preview follows the cursor, not the normal"
    assert count_in(image, ratio, painter(window).glyph_rect) >= 6, "no Perpendicular glyph beside the cursor"

    qtbot.mouseRelease(canvas, LEFT, NONE, at(canvas, session, 20, 30))
    settle(qtbot, canvas)
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    sketch = editor(session).sketch
    new = line_through(session, before)
    line, base = sketch.entities[new], sketch.entities["L1"]  # the base line as real clicks drew it (y about 10)
    (ax, ay), (bx, by) = base.start, base.end
    (x0, y0), (x1, y1) = line.start, line.end
    assert abs((bx - ax) * (y0 - ay) - (by - ay) * (x0 - ax)) / math.hypot(bx - ax, by - ay) < 1e-6, "the line's start is not on L1"
    assert abs(x0 - 12.0) < 0.5 and y1 - y0 > 15.0, (line.start, line.end)  # at the press, the drag's length up the normal
    assert abs((bx - ax) * (x1 - x0) + (by - ay) * (y1 - y0)) < 1e-6 * math.hypot(bx - ax, by - ay) * math.hypot(x1 - x0, y1 - y0), "not perpendicular to L1"
    assert any(c.refs == [f"{new}.start", "L1"] for c in constraints_of(session, "coincident")), "no point-on-curve coincident at the start"
    assert any(set(c.refs) == {new, "L1"} for c in constraints_of(session, "perpendicular")), "no Perpendicular to the line"
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, at(canvas, session, 12, 20), is_sketch_blue, 2), "the perpendicular line is not drawn"


def test_a_press_drag_from_an_arc_draws_a_line_tangent_to_it(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-40, -20), (-10, -20)], end_with_escape=False, window=window)
    drag(qtbot, canvas, at(canvas, session, -10, -20), at(canvas, session, 0, -10), steps=6)  # the press-drag tangent arc
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    sketch = editor(session).sketch
    arc = sketch.entities["A1"]
    (cx, cy), r = arc.center, arc.radius
    angle = (arc.start_angle + arc.end_angle) / 2.0 + (arc.end_angle - arc.start_angle) / 6.0  # inside the arc, off its middle
    on = (cx + r * math.cos(angle), cy + r * math.sin(angle))
    tangent = (-math.sin(angle), math.cos(angle))
    radial = (math.cos(angle), math.sin(angle))
    far = (on[0] + 18 * tangent[0] + 3 * radial[0], on[1] + 18 * tangent[1] + 3 * radial[1])  # off the tangent by 3 mm
    path = [(on[0] + k * (far[0] - on[0]) / 4, on[1] + k * (far[1] - on[1]) / 4) for k in range(1, 5)]
    before = set(sketch.entities)
    key(qtbot, window, Qt.Key.Key_L)
    press_drag(qtbot, window, canvas, session, on, path)

    image, ratio = grab_canvas(window, canvas)
    along = (on[0] + 12 * tangent[0], on[1] + 12 * tangent[1])
    assert has_colour_near(image, ratio, at(canvas, session, *along), is_sketch_blue, 2), "the preview does not run along the arc's tangent"
    assert count_in(image, ratio, painter(window).glyph_rect) >= 6, "no Tangent glyph beside the cursor"

    qtbot.mouseRelease(canvas, LEFT, NONE, at(canvas, session, *far))
    settle(qtbot, canvas)
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    sketch = editor(session).sketch
    new = line_through(session, before)
    line = sketch.entities[new]
    assert abs(math.dist(line.start, (cx, cy)) - r) < 1e-6, "the line's start is not on the arc"
    (x0, y0), (x1, y1) = line.start, line.end
    reach = abs((x1 - x0) * (cy - y0) - (y1 - y0) * (cx - x0)) / math.hypot(x1 - x0, y1 - y0)
    assert abs(reach - r) < 1e-6, f"the line is not tangent to the arc: the centre is {reach} from it, the radius {r}"
    assert any(c.refs == [f"{new}.start", "A1"] for c in constraints_of(session, "coincident")), "no point-on-curve coincident at the start"
    assert any(set(c.refs) == {new, "A1"} for c in constraints_of(session, "tangent")), "no Tangent to the arc"
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, at(canvas, session, *along), is_sketch_blue, 2), "the tangent line is not drawn"


def test_a_click_inside_a_line_still_starts_a_line_there_and_a_short_press_drag_draws_nothing(window, canvas, session, qtbot):
    """The press-drag needs a drag past the click slop (5.1's hazard): a click on the line starts a chain as before."""
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-30, 10), (30, 10)], window=window)
    before = set(editor(session).sketch.entities)
    key(qtbot, window, Qt.Key.Key_L)
    pos = at(canvas, session, 12, 10)
    move_to(canvas, pos)
    qtbot.mousePress(canvas, LEFT, NONE, pos)
    move_to(canvas, pos + QPoint(2, 1), LEFT)  # inside the 3 px click slop
    qtbot.mouseRelease(canvas, LEFT, NONE, pos + QPoint(2, 1))
    settle(qtbot, canvas)
    assert set(editor(session).sketch.entities) == before, "a click drew a line"
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
