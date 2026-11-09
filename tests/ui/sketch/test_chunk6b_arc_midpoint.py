"""Item N19 (backlog P5; reference 9.2: Midpoint takes a point and a line or an arc; 2.3: Shift forces the midpoint):
an arc's midpoint is a snap and a Midpoint constraint, as a line's is. By real QTest input on the window, judged on screen
grabs and the model: Shift over an arc in the Line tool shows the midpoint marker at the arc's middle and the click writes
Midpoint with its badge; the Midpoint tool puts a point at an arc's middle; Line's press-drag from an arc's midpoint (N16)
draws the tangent there, held by a Midpoint.
"""

from __future__ import annotations

import math

from PySide6.QtCore import Qt

from tests.ui.sketch.conftest import (
    LEFT,
    NONE,
    SHIFT,
    at,
    click,
    editor,
    grab_canvas,
    has_colour_near,
    is_sketch_blue,
    key,
    move_to,
    settle,
    start_sketch_on_xy,
)
from tests.ui.sketch.test_chunk6b_line_press_drag import assert_clean_solve, line_through, press_drag
from tests.ui.sketch.test_sketch_chunk2_badges import is_badge_grey
from tests.ui.sketch.test_sketch_chunk2_constraints import constraint_button
from tests.ui.sketch.test_sketch_chunk4_inference import constraints_of, count_in, count_near, painter, tool

CENTRE, RADIUS, A0, A1 = (-20.0, -10.0), 20.0, 0.3, 2.4  # an arc turning left, its middle at 1.35 rad


def arc_sketch(qtbot, canvas, session, start: float = A0, end: float = A1):
    """An arc drawn into the sketch; its middle in sketch millimetres."""
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_arc(CENTRE, RADIUS, start, end)  # A1
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    middle = (start + end) / 2
    return (CENTRE[0] + RADIUS * math.cos(middle), CENTRE[1] + RADIUS * math.sin(middle))


def on_arc(angle: float) -> tuple[float, float]:
    return (CENTRE[0] + RADIUS * math.cos(angle), CENTRE[1] + RADIUS * math.sin(angle))


def badge_drawn(window, canvas, constraint_id: str) -> bool:
    image, ratio = grab_canvas(window, canvas)
    boxes = painter(window).badge_boxes.get(constraint_id)
    return bool(boxes) and all(count_in(image, ratio, b, is_badge_grey) >= 6 for b in boxes)


def test_shift_over_an_arc_shows_the_midpoint_marker_at_its_middle_and_the_click_writes_midpoint_with_its_badge(window, canvas, session, qtbot):
    middle = arc_sketch(qtbot, canvas, session, A1, A0)  # turning right: the middle is half way round either way
    key(qtbot, window, Qt.Key.Key_L)
    low = at(canvas, session, *on_arc(0.75))  # on the arc, far from its middle and its ends
    move_to(canvas, low)
    settle(qtbot, canvas)
    assert tool(session).snap_hit is None or tool(session).snap_hit.kind == "on_curve", tool(session).snap_hit  # no Shift: the curve
    move_to(canvas, low, modifiers=SHIFT)
    settle(qtbot, canvas)
    image, ratio = grab_canvas(window, canvas)
    snap = tool(session).snap_hit
    assert snap is not None and snap.kind == "midpoint" and snap.ref == "A1", snap
    assert count_near(image, ratio, at(canvas, session, *middle), 7) >= 8, "no midpoint marker on the arc's middle"
    assert count_in(image, ratio, painter(window).glyph_rect) >= 6, "no Midpoint glyph beside the cursor"
    click(qtbot, canvas, low, modifiers=SHIFT)
    click(qtbot, canvas, at(canvas, session, 25, 30))
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas, 3)
    sketch = editor(session).sketch
    (midpoint,) = constraints_of(session, "midpoint")
    assert set(midpoint.refs) == {"L1.start", "A1"} and midpoint.badge, midpoint
    arc = sketch.entities["A1"]
    half = (arc.start_angle + arc.end_angle) / 2
    assert math.dist(sketch.entities["L1"].start, (arc.center[0] + arc.radius * math.cos(half), arc.center[1] + arc.radius * math.sin(half))) < 1e-6
    assert_clean_solve(session)
    assert badge_drawn(window, canvas, midpoint.id), "the Midpoint badge is not drawn"


def test_the_midpoint_tool_puts_a_point_at_an_arc_s_middle(window, canvas, session, qtbot):
    middle = arc_sketch(qtbot, canvas, session)
    ed = editor(session)
    ed.sketch.add_point((25.0, -20.0), "construction")  # P1, away from the arc
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    qtbot.mouseClick(constraint_button(window, "midpoint"), Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    assert editor(session).tool_id == "constraint.midpoint"
    click(qtbot, canvas, at(canvas, session, 25.0, -20.0))
    click(qtbot, canvas, at(canvas, session, *on_arc(0.6)))
    settle(qtbot, canvas, 3)
    sketch = editor(session).sketch
    (midpoint,) = constraints_of(session, "midpoint")
    assert set(midpoint.refs) == {"P1", "A1"}, midpoint.refs
    assert math.dist(sketch.entities["P1"].at, middle) < 1e-6, (sketch.entities["P1"].at, middle)  # the arc stays, the point goes
    assert_clean_solve(session)
    assert badge_drawn(window, canvas, midpoint.id), "the Midpoint badge is not drawn"


def test_a_press_drag_from_an_arc_s_midpoint_draws_the_tangent_there_held_by_a_midpoint(window, canvas, session, qtbot):
    """N16 (S104) took a line's midpoint as inside it; an arc's middle, a midpoint snap since N19, starts the tangent
    press-drag too, its start held by a Midpoint in place of the point-on-curve coincident."""
    middle = arc_sketch(qtbot, canvas, session)
    half = (A0 + A1) / 2
    tangent = (-math.sin(half), math.cos(half))
    far = (middle[0] + 18 * tangent[0], middle[1] + 18 * tangent[1])
    before = set(editor(session).sketch.entities)
    key(qtbot, window, Qt.Key.Key_L)
    press_drag(
        qtbot, window, canvas, session, middle, [(middle[0] + k * (far[0] - middle[0]) / 4, middle[1] + k * (far[1] - middle[1]) / 4) for k in range(1, 5)]
    )
    assert tool(session).snap_hit is not None and tool(session).snap_hit.kind == "tangent", tool(session).snap_hit
    image, ratio = grab_canvas(window, canvas)
    along = (middle[0] + 12 * tangent[0], middle[1] + 12 * tangent[1])
    assert has_colour_near(image, ratio, at(canvas, session, *along), is_sketch_blue, 2), "the preview does not run along the arc's tangent"
    qtbot.mouseRelease(canvas, LEFT, NONE, at(canvas, session, *far))
    settle(qtbot, canvas)
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas, 3)
    sketch = editor(session).sketch
    new = line_through(session, before)
    line = sketch.entities[new]
    assert math.dist(line.start, middle) < 1e-6, (line.start, middle)
    assert any(c.refs == [f"{new}.start", "A1"] for c in constraints_of(session, "midpoint")), "no Midpoint at the start"
    assert any(set(c.refs) == {new, "A1"} for c in constraints_of(session, "tangent")), "no Tangent to the arc"
    assert_clean_solve(session)
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, at(canvas, session, *along), is_sketch_blue, 2), "the tangent line is not drawn"
