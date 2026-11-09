"""Phase 2 chunk 6b item N16 (backlog P1 as decision 210 reworded it; Confirm row U98, the plan's CN1; reference 5.1's
"perpendicular when press-dragging away from an existing edge"): Line's first press on the inside of an existing line,
its midpoint included, dragged, draws a line perpendicular to it; on an arc, a line tangent to it; each with a
point-on-curve coincident (a Midpoint at the midpoint) at its start and a Perpendicular or Tangent constraint. No
perpendicular arc.

Real QTest presses, moves and releases on the window (never the real pointer), judged on screen grabs: the preview
runs along the curve's normal or tangent, on whichever side the cursor goes, with the constraint's glyph beside the
cursor; the release places that line, the solve clean, and the chain goes on from its end. A click there (inside the
3 px slop) and a drag that runs along the line (under 2 px on its normal) start a line as before.
"""

from __future__ import annotations

import math

from PySide6.QtCore import QPoint, Qt

from tests.ui.sketch.conftest import (
    LEFT,
    NONE,
    at,
    click,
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
from tests.ui.sketch.test_sketch_chunk4_inference import constraints_of, count_in, painter, tool


def line_through(session, sketch_before: set[str]) -> str:
    new = [i for i, e in editor(session).sketch.entities.items() if i not in sketch_before and e.type == "line"]
    assert len(new) == 1, f"one new line expected, got {new}"
    return new[0]


def press_drag(qtbot, window, canvas, session, start: tuple[float, float], path: list[tuple[float, float]]) -> None:
    """Line's first press at ``start`` (sketch mm), moves through ``path`` with the button held, the canvas painted: the
    preview is read before the release."""
    pos = at(canvas, session, *start)
    move_to(canvas, pos)
    settle(qtbot, canvas)
    qtbot.mousePress(canvas, LEFT, NONE, pos)
    for x, y in path:
        move_to(canvas, at(canvas, session, x, y), LEFT)
    settle(qtbot, canvas)


def assert_clean_solve(session) -> None:
    report = editor(session).report
    assert report.status not in ("failed", "degenerate") and not report.redundant and not report.conflicting, (
        f"the solve is not clean: {report.status}, redundant {report.redundant}, conflicting {report.conflicting}"
    )


def perpendicular_to(base, line) -> bool:
    (ax, ay), (bx, by) = base.start, base.end
    (x0, y0), (x1, y1) = line.start, line.end
    on = abs((bx - ax) * (y0 - ay) - (by - ay) * (x0 - ax)) / math.hypot(bx - ax, by - ay) < 1e-6
    square = abs((bx - ax) * (x1 - x0) + (by - ay) * (y1 - y0)) < 1e-6 * math.hypot(bx - ax, by - ay) * math.hypot(x1 - x0, y1 - y0)
    return on and square


def test_a_press_drag_from_inside_a_line_draws_a_line_perpendicular_to_it_and_the_chain_goes_on(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-30, 10), (30, 10)], window=window)
    before = set(editor(session).sketch.entities)
    key(qtbot, window, Qt.Key.Key_L)
    press_drag(qtbot, window, canvas, session, (12, 10), [(13, 14), (15, 20), (18, 26), (20, 30)])  # the cursor wanders off the normal

    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, at(canvas, session, 12, 20), is_sketch_blue, 2), "the preview does not run along the line's normal"
    assert not has_colour_near(image, ratio, at(canvas, session, 16, 20), is_sketch_blue, 2), "the preview follows the cursor, not the normal"
    assert count_in(image, ratio, painter(window).glyph_rect) >= 6, "no glyph beside the cursor"
    assert tool(session).snap_hit is not None and tool(session).snap_hit.kind == "perpendicular", tool(session).snap_hit

    qtbot.mouseRelease(canvas, LEFT, NONE, at(canvas, session, 20, 30))
    settle(qtbot, canvas)
    sketch = editor(session).sketch
    new = line_through(session, before)
    line, base = sketch.entities[new], sketch.entities["L1"]  # the base line as real clicks drew it (y about 10)
    assert perpendicular_to(base, line), (line.start, line.end, base.start, base.end)
    assert abs(line.start[0] - 12.0) < 0.5 and line.end[1] - line.start[1] > 15.0, (line.start, line.end)  # at the press, up the normal
    assert any(c.refs == [f"{new}.start", "L1"] for c in constraints_of(session, "coincident")), "no point-on-curve coincident at the start"
    assert any(set(c.refs) == {new, "L1"} for c in constraints_of(session, "perpendicular")), "no Perpendicular to the line"
    assert_clean_solve(session)

    end = line.end  # the chain goes on from the new line's end, as after a clicked segment (5.1)
    click(qtbot, canvas, at(canvas, session, end[0] + 15, end[1]))
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    sketch = editor(session).sketch
    after = [i for i, e in sketch.entities.items() if e.type == "line" and i not in before and i != new]
    assert len(after) == 1 and math.dist(sketch.entities[after[0]].start, sketch.entities[new].end) < 1e-6, after
    joint = [c for c in sketch.constraints.values() if c.type == "coincident" and set(c.refs) == {f"{new}.end", f"{after[0]}.start"}]
    assert joint and not joint[0].badge, "the chain's joint is not a badge-less coincident"
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, at(canvas, session, 12, 20), is_sketch_blue, 2), "the perpendicular line is not drawn"
    mid = sketch.entities[after[0]]
    assert has_colour_near(image, ratio, at(canvas, session, (mid.start[0] + mid.end[0]) / 2, (mid.start[1] + mid.end[1]) / 2), is_sketch_blue, 2), "the chain's next line is not drawn"


def test_a_press_drag_from_a_line_s_midpoint_draws_the_perpendicular_there_on_either_side(window, canvas, session, qtbot):
    """N16's review, major 2: the midpoint snap beats the on-curve one near a line's middle; the press-drag starts there
    too, with a Midpoint at its start; dragged below the line, the perpendicular goes down."""
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-30, 10), (30, 10)], window=window)
    base = editor(session).sketch.entities["L1"]
    middle = ((base.start[0] + base.end[0]) / 2, (base.start[1] + base.end[1]) / 2)
    before = set(editor(session).sketch.entities)
    key(qtbot, window, Qt.Key.Key_L)
    press_drag(qtbot, window, canvas, session, middle, [(middle[0] - 1, middle[1] - 5), (middle[0] - 3, middle[1] - 12), (middle[0] - 5, middle[1] - 18)])
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, at(canvas, session, middle[0], middle[1] - 9), is_sketch_blue, 2), "the preview does not run down the normal"
    qtbot.mouseRelease(canvas, LEFT, NONE, at(canvas, session, middle[0] - 5, middle[1] - 18))
    settle(qtbot, canvas)
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    sketch = editor(session).sketch
    new = line_through(session, before)
    line = sketch.entities[new]
    assert perpendicular_to(sketch.entities["L1"], line) and line.end[1] < line.start[1] - 10, (line.start, line.end)
    assert any(c.refs == [f"{new}.start", "L1"] for c in constraints_of(session, "midpoint")), "no Midpoint at the start"
    assert any(set(c.refs) == {new, "L1"} for c in constraints_of(session, "perpendicular")), "no Perpendicular to the line"
    assert_clean_solve(session)
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, at(canvas, session, middle[0], middle[1] - 9), is_sketch_blue, 2), "the perpendicular line is not drawn"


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
    assert count_in(image, ratio, painter(window).glyph_rect) >= 6, "no glyph beside the cursor"
    assert tool(session).snap_hit is not None and tool(session).snap_hit.kind == "tangent", tool(session).snap_hit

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
    assert_clean_solve(session)  # KB A1: the Tangent on the line's start held on the arc takes the angle form
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, at(canvas, session, *along), is_sketch_blue, 2), "the tangent line is not drawn"


def test_a_click_inside_a_line_starts_a_line_there_as_before(window, canvas, session, qtbot):
    """5.1 and 14's hazard (N16's review, major 1): a press moved 3 px, inside the click slop, is a click, though 3 px on
    the line's normal would make a line past the 2 px least size: the click sets the first point and the rubber band
    then runs from there to the cursor, not along the normal."""
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-30, 10), (30, 10)], window=window)
    before = set(editor(session).sketch.entities)
    key(qtbot, window, Qt.Key.Key_L)
    pos = at(canvas, session, 12, 10)
    move_to(canvas, pos)
    qtbot.mousePress(canvas, LEFT, NONE, pos)
    move_to(canvas, pos + QPoint(0, -3), LEFT)  # 3 px on the normal: still a click (CLICK_SLOP)
    qtbot.mouseRelease(canvas, LEFT, NONE, pos + QPoint(0, -3))
    settle(qtbot, canvas)
    assert set(editor(session).sketch.entities) == before, "a click drew a line"
    move_to(canvas, at(canvas, session, 20, 30))
    settle(qtbot, canvas)
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, at(canvas, session, 16, 20), is_sketch_blue, 2), "no rubber band from the click to the cursor"
    assert not has_colour_near(image, ratio, at(canvas, session, 12, 20), is_sketch_blue, 2), "the rubber band runs along the normal after a click"
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)


def test_a_press_drag_along_the_line_draws_nothing_and_starts_a_line_there(window, canvas, session, qtbot):
    """N16's review, major 1: a drag past the slop that stays on the line runs under 2 px on its normal: no line; the
    first point stays at the press, the rubber band then runs to the cursor, and no Perpendicular glyph is left."""
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-30, 10), (30, 10)], window=window)
    before = set(editor(session).sketch.entities)
    key(qtbot, window, Qt.Key.Key_L)
    pos = at(canvas, session, 12, 10)
    move_to(canvas, pos)
    qtbot.mousePress(canvas, LEFT, NONE, pos)
    move_to(canvas, pos + QPoint(4, 0), LEFT)
    move_to(canvas, pos + QPoint(8, 0), LEFT)
    qtbot.mouseRelease(canvas, LEFT, NONE, pos + QPoint(8, 0))
    settle(qtbot, canvas)
    assert set(editor(session).sketch.entities) == before, "a drag along the line drew a line"
    assert tool(session).snap_hit is None or tool(session).snap_hit.kind != "perpendicular", "the Perpendicular glyph stays after the release"
    move_to(canvas, at(canvas, session, 20, 30))
    settle(qtbot, canvas)
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, at(canvas, session, 16, 20), is_sketch_blue, 2), "no rubber band from the press to the cursor"
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
