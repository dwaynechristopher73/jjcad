"""Phase 2 chunk 4 item 9: the arcs (reference 5.4; U12, U15; spike C).

Real QTest input on the window (never the real pointer), judged on screen
grabs and the model: the Create panel's Arc dropdown lists 3-Point, Center
Point and Tangent; a 3-Point Arc's rubber band bulges to whichever side of
the chord the cursor is on and the placed arc passes the third click, a
typed Chord length becoming a distance between its ends; a Center Point
Arc's sweep follows the cursor's travel both ways (a clockwise one stored
with its ends swapped) and a typed 90 gives a 90 degree arc with its angle
dimension drawn; a Tangent Arc refuses a first click away from a curve's
end in plain English, leaves a line's end along it with a tangent badge,
and takes a typed Radius.
"""

from __future__ import annotations

import math

from PySide6.QtCore import QPoint, Qt

from jjcad.plugins.sketch.tools import DWELL_MS
from tests.ui.sketch.conftest import (
    at,
    click,
    draw_lines,
    editor,
    full_status,
    grab_canvas,
    has_colour_near,
    is_sketch_blue,
    key,
    move_to,
    settle,
    start_sketch_on_xy,
)
from tests.ui.sketch.test_sketch_chunk2_badges import is_badge_grey
from tests.ui.sketch.test_sketch_chunk3_dimensions import painter, text_pixels
from tests.ui.sketch.test_sketch_chunk3_tool_boxes import open_boxes
from tests.ui.sketch.test_sketch_chunk3_value_box import focused_key, type_text
from tests.ui.sketch.test_sketch_chunk4_inference import count_in
from tests.ui.sketch.test_sketch_chunk4_shapes import constraints_of, create_button, pick_from_dropdown


def arcs_of(session) -> list:
    return [e for e in editor(session).sketch.entities.values() if e.type == "arc"]


def blue_at(image, ratio, canvas, session, x, y, radius: int = 2) -> bool:
    return has_colour_near(image, ratio, at(canvas, session, x, y), is_sketch_blue, radius)


def walk(canvas, session, centre, r, a_from, a_to, steps=12) -> None:
    """Move the cursor round ``centre`` from one angle to another (degrees), as a hand would."""
    for i in range(1, steps + 1):
        a = math.radians(a_from + (a_to - a_from) * i / steps)
        move_to(canvas, at(canvas, session, centre[0] + r * math.cos(a), centre[1] + r * math.sin(a)))


def test_the_arc_dropdown_lists_the_three_arcs(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    button = create_button(window, "sketch.arc")
    assert [a.text() for a in button.menu().actions()] == ["3-Point Arc", "Center Point Arc", "Tangent Arc"]
    assert pick_from_dropdown(qtbot, button, "sketch.arc.tangent") >= 20
    assert editor(session).tool_id == "arc.tangent"
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    qtbot.mouseClick(create_button(window, "sketch.arc"), Qt.MouseButton.LeftButton)  # the button itself (re-fetched: the row rebuilds on a tool change): 3-Point Arc
    settle(qtbot, canvas)
    assert editor(session).tool_id == "arc.3point"
    assert window.region("sketch_palette").feature_types.currentText() == "3-Point Arc"
    key(qtbot, window, Qt.Key.Key_Escape)


def test_three_point_arc_bulges_live_to_the_cursors_side_and_passes_the_third_click(window, canvas, session, qtbot):
    """U15: the 3-Point Arc's bulge preview updates live."""
    start_sketch_on_xy(qtbot, canvas, session)
    qtbot.mouseClick(create_button(window, "sketch.arc"), Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    click(qtbot, canvas, at(canvas, session, -40, -10))
    click(qtbot, canvas, at(canvas, session, -10, -10))
    move_to(canvas, at(canvas, session, -25, 0))
    settle(qtbot, canvas)
    image, ratio = grab_canvas(window, canvas)
    above = blue_at(image, ratio, canvas, session, -25, 0) and blue_at(image, ratio, canvas, session, -36, -4)
    below_then = blue_at(image, ratio, canvas, session, -25, -20)
    move_to(canvas, at(canvas, session, -25, -20))
    settle(qtbot, canvas)
    image, ratio = grab_canvas(window, canvas)
    below = blue_at(image, ratio, canvas, session, -25, -20) and blue_at(image, ratio, canvas, session, -36, -16)
    above_now = blue_at(image, ratio, canvas, session, -25, 0)
    assert above and not below_then and below and not above_now, (above, below_then, below, above_now)
    third = at(canvas, session, -25, -20)
    clicked = canvas.plane_point_under_cursor(third, editor(session).plane)
    click(qtbot, canvas, third)
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas, 3)
    (arc,) = arcs_of(session)
    assert abs(math.dist(arc.center, clicked) - arc.radius) < 1e-6  # passes the third click
    assert 0 < arc.sweep < 2 * math.pi  # stored counter-clockwise
    ends = sorted([arc.start, arc.end])
    assert abs(ends[0][0] - (-40)) < 0.6 and abs(ends[1][0] - (-10)) < 0.6
    image, ratio = grab_canvas(window, canvas)
    assert blue_at(image, ratio, canvas, session, -25, -20) and not blue_at(image, ratio, canvas, session, -25, 0)


def test_three_point_arc_takes_a_typed_chord_length(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    qtbot.mouseClick(create_button(window, "sketch.arc"), Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    click(qtbot, canvas, at(canvas, session, -40, -10))
    move_to(canvas, at(canvas, session, -15, -10))
    assert list(open_boxes(window)) == ["chord"]
    type_text(qtbot, "30")
    focused_key(qtbot, Qt.Key.Key_Return)  # the only box: Enter places the second end along the cursor
    assert editor(session).tool.p1 is not None
    click(qtbot, canvas, at(canvas, session, -25, 2))
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas, 3)
    (arc,) = arcs_of(session)
    assert abs(math.dist(arc.start, arc.end) - 30.0) < 1e-6
    (dimension,) = editor(session).sketch.dimensions.values()
    assert dimension.type == "distance" and set(dimension.refs) == {f"{arc.id}.start", f"{arc.id}.end"} and dimension.value == 30.0
    image, ratio = grab_canvas(window, canvas)
    assert text_pixels(image, ratio, painter(window).dimension_boxes[dimension.id]) >= 15


def test_center_point_arc_sweep_follows_the_cursor_both_ways(window, canvas, session, qtbot):
    """U15: the Center Point Arc's sweep follows the cursor."""
    start_sketch_on_xy(qtbot, canvas, session)
    pick_from_dropdown(qtbot, create_button(window, "sketch.arc"), "sketch.arc.center")
    centre, r = (-25.0, 0.0), 15.0
    click(qtbot, canvas, at(canvas, session, *centre))
    click(qtbot, canvas, at(canvas, session, centre[0] + r, centre[1]))
    walk(canvas, session, centre, r, 0, 120)
    settle(qtbot, canvas)
    image, ratio = grab_canvas(window, canvas)
    on = lambda deg: blue_at(image, ratio, canvas, session, centre[0] + r * math.cos(math.radians(deg)), centre[1] + r * math.sin(math.radians(deg)))  # noqa: E731
    assert on(60) and not on(-60) and not on(200)
    click(qtbot, canvas, at(canvas, session, centre[0] + r * math.cos(math.radians(120)), centre[1] + r * math.sin(math.radians(120))))
    (ccw,) = arcs_of(session)
    assert 115 < math.degrees(ccw.sweep) < 125
    assert math.dist(ccw.start, (centre[0] + r, centre[1])) < 0.6  # drawn counter-clockwise: the first end is the start
    # clockwise: the same tool, a second arc round another centre
    centre2 = (15.0, 0.0)
    click(qtbot, canvas, at(canvas, session, *centre2))
    click(qtbot, canvas, at(canvas, session, centre2[0] + r, centre2[1]))
    walk(canvas, session, centre2, r, 0, -90)
    settle(qtbot, canvas)
    image, ratio = grab_canvas(window, canvas)
    on2 = lambda deg: blue_at(image, ratio, canvas, session, centre2[0] + r * math.cos(math.radians(deg)), centre2[1] + r * math.sin(math.radians(deg)))  # noqa: E731
    assert on2(-45) and not on2(45)
    click(qtbot, canvas, at(canvas, session, centre2[0], centre2[1] - r))
    key(qtbot, window, Qt.Key.Key_Escape)
    cw = arcs_of(session)[1]
    assert 85 < math.degrees(cw.sweep) < 95 and math.dist(cw.end, (centre2[0] + r, centre2[1])) < 0.6  # stored with its ends swapped


def test_center_point_arc_preview_holds_its_sweep_through_a_pause_after_an_endpoint_snap(window, canvas, session, qtbot):
    """Session 4e step 0(b), the dwell defect: the dwell re-ran the last
    snapped event, not the last move, so in the sweep stage (whose moves
    never snap) a dwell started on the first point's endpoint snap fired up
    to 400 ms later and re-ran that click's 0 degree event: the preview
    jumped from 270 degrees to a near-full circle, and the click placed the
    sweep short of the preview by the full-turn margin. Fusion's preview
    follows the cursor (reference 5.4, U15)."""
    start_sketch_on_xy(qtbot, canvas, session)
    centre, r = (-10.0, 0.0), 15.0
    draw_lines(qtbot, canvas, session, [(centre[0] + r, centre[1]), (centre[0] + r, centre[1] + 20)], window=window)
    pick_from_dropdown(qtbot, create_button(window, "sketch.arc"), "sketch.arc.center")
    click(qtbot, canvas, at(canvas, session, *centre))
    click(qtbot, canvas, at(canvas, session, centre[0] + r, centre[1]))  # on the line's end: the endpoint snap starts the dwell
    tool = editor(session).tool
    assert tool.first_snap is not None and tool.first_snap.kind == "endpoint"
    walk(canvas, session, centre, r, 0, 270)
    settle(qtbot, canvas)
    preview = math.degrees(tool.sweep)

    def on(deg: float) -> bool:
        return blue_at(image, ratio, canvas, session, centre[0] + r * math.cos(math.radians(deg)), centre[1] + r * math.sin(math.radians(deg)))

    image, ratio = grab_canvas(window, canvas)
    assert on(135) and on(225) and not on(315)  # a 270 degree preview
    qtbot.wait(DWELL_MS + 250)  # the cursor held still past the dwell
    settle(qtbot, canvas)
    image, ratio = grab_canvas(window, canvas)
    assert on(135) and on(225) and not on(315), "the preview left 270 degrees during the pause"
    click(qtbot, canvas, at(canvas, session, centre[0] + r * math.cos(math.radians(270)), centre[1] + r * math.sin(math.radians(270))))
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    (arc,) = arcs_of(session)
    assert abs(math.degrees(arc.sweep) - preview) < 0.01, (math.degrees(arc.sweep), preview)  # the arc the preview showed
    image, ratio = grab_canvas(window, canvas)
    assert on(225) and not on(315)


def test_center_point_arc_typed_90_gives_a_90_degree_arc_with_its_angle_dimension(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    pick_from_dropdown(qtbot, create_button(window, "sketch.arc"), "sketch.arc.center")
    centre, r = (-25.0, 0.0), 15.0
    click(qtbot, canvas, at(canvas, session, *centre))
    click(qtbot, canvas, at(canvas, session, centre[0] + r, centre[1]))
    walk(canvas, session, centre, r, 0, 40, steps=6)
    assert list(open_boxes(window)) == ["angle"]
    type_text(qtbot, "90")
    focused_key(qtbot, Qt.Key.Key_Return)  # the only box: Enter places the arc
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas, 3)
    (arc,) = arcs_of(session)
    assert abs(math.degrees(arc.sweep) - 90.0) < 1e-6
    (dimension,) = editor(session).sketch.dimensions.values()
    assert dimension.type == "sweep" and dimension.refs == [arc.id] and dimension.value == 90.0
    box = painter(window).dimension_boxes.get(dimension.id)
    assert box is not None, "the sweep dimension has a drawing"
    image, ratio = grab_canvas(window, canvas)
    assert text_pixels(image, ratio, box) >= 15
    assert painter(window).text_for(dimension).startswith("90")


def test_the_parameters_table_takes_a_sweep_as_an_angle(window, canvas, session, qtbot):
    """Session 4 (a defect found in item 14's code): the table's model
    parameters gave a ``sweep`` dimension the unit mm, so its row read
    "90 mm" and ``60 deg`` typed into its Expression was refused ("needs a
    length"). A sweep is an angle, as ``Dimension.unit`` says."""
    from jjcad.plugins.sketch.parameters_panel import EXPR, UNIT, VALUE
    from tests.ui.sketch.test_sketch_chunk3_parameters import cell_text, grab_cell, light_pixels, replace_cell, toolbar_button

    start_sketch_on_xy(qtbot, canvas, session)
    pick_from_dropdown(qtbot, create_button(window, "sketch.arc"), "sketch.arc.center")
    centre, r = (-25.0, 0.0), 15.0
    click(qtbot, canvas, at(canvas, session, *centre))
    click(qtbot, canvas, at(canvas, session, centre[0] + r, centre[1]))
    walk(canvas, session, centre, r, 0, 40, steps=6)
    type_text(qtbot, "90")
    focused_key(qtbot, Qt.Key.Key_Return)
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas, 3)
    (dimension,) = editor(session).sketch.dimensions.values()
    name = dimension.parameter_name
    click(qtbot, canvas, at(canvas, session, 60, 40))  # the canvas, away from the arc
    qtbot.mouseClick(toolbar_button(window, "sketch", "parameters.change"), Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    assert cell_text(window, "model", name, UNIT) == "deg" and cell_text(window, "model", name, VALUE) == "90 deg"
    image, _ratio = grab_cell(window, "model", name, VALUE, qtbot)
    assert len(light_pixels(image)) >= 20  # the value is on screen
    replace_cell(qtbot, window, "model", name, EXPR, "60 deg")
    settle(qtbot, canvas, 3)
    assert full_status(window) != f"{name} needs a length, but the expression gives an angle", full_status(window)
    (arc,) = arcs_of(session)
    dimension = editor(session).sketch.dimensions[dimension.id]
    assert abs(math.degrees(arc.sweep) - 60.0) < 1e-6 and dimension.expr == "60 deg" and dimension.value == 60.0
    assert cell_text(window, "model", name, VALUE) == "60 deg"
    move_to(canvas, at(canvas, session, 60, 40))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    mid = arc.start_angle + arc.sweep / 2
    assert blue_at(image, ratio, canvas, session, centre[0] + r * math.cos(mid), centre[1] + r * math.sin(mid))  # the 60 degree arc on screen
    assert painter(window).text_for(dimension).startswith("60")
    assert text_pixels(image, ratio, painter(window).dimension_boxes[dimension.id]) >= 15


def test_tangent_arc_needs_a_curve_end_and_leaves_a_line_along_it_with_a_tangent_badge(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-45, -20), (-15, -20)], window=window)
    pick_from_dropdown(qtbot, create_button(window, "sketch.arc"), "sketch.arc.tangent")
    click(qtbot, canvas, at(canvas, session, 10, 15))  # empty canvas
    assert "starts on the end of a line or an arc" in full_status(window) and editor(session).tool.start is None
    end = at(canvas, session, -15, -20)
    move_to(canvas, end + QPoint(2, 1))
    settle(qtbot, canvas)
    image, ratio = grab_canvas(window, canvas)
    assert editor(session).tool.snap_hit is not None and editor(session).tool.snap_hit.kind == "endpoint"
    click(qtbot, canvas, end + QPoint(2, 1))
    click(qtbot, canvas, at(canvas, session, -5, -10))
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas, 3)
    sketch = editor(session).sketch
    (arc,) = arcs_of(session)
    line = sketch.entities["L1"]
    assert math.dist(arc.start, line.end) < 1e-6
    # leaving the line along it: the centre is square off the line at the joint
    assert abs((arc.center[0] - line.end[0]) * (line.end[0] - line.start[0]) + (arc.center[1] - line.end[1]) * (line.end[1] - line.start[1])) < 1e-6
    (tangent,) = constraints_of(session, "tangent")
    assert set(tangent.refs) == {"L1", arc.id}
    joint = [k for k in constraints_of(session, "coincident") if set(k.refs) == {"L1.end", f"{arc.id}.start"}]
    assert len(joint) == 1 and not joint[0].badge
    image, ratio = grab_canvas(window, canvas)
    # the arc's first pixels continue the line's direction (3 px past the joint along the line)
    j = at(canvas, session, *line.end)
    assert has_colour_near(image, ratio, j + QPoint(4, 0), is_sketch_blue, 1)
    boxes = painter(window).badge_boxes.get(tangent.id)
    assert boxes and all(count_in(image, ratio, b, is_badge_grey) >= 6 for b in boxes)


def test_tangent_arc_takes_a_typed_radius(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-45, -20), (-15, -20)], window=window)
    pick_from_dropdown(qtbot, create_button(window, "sketch.arc"), "sketch.arc.tangent")
    click(qtbot, canvas, at(canvas, session, -15, -20) + QPoint(1, 1))
    move_to(canvas, at(canvas, session, -2, -8))
    assert list(open_boxes(window)) == ["radius"]
    type_text(qtbot, "12")
    click(qtbot, canvas, at(canvas, session, -2, -8))
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas, 3)
    (arc,) = arcs_of(session)
    assert abs(arc.radius - 12.0) < 1e-6
    (dimension,) = editor(session).sketch.dimensions.values()
    assert dimension.type == "radius" and dimension.value == 12.0
