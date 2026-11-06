"""Phase 2 chunk 4 item 10: Polygon (three modes, the Sides count box, one
composite badge), Slot (five modes) and Ellipse (half-axis lines)
(reference 5.5 to 5.7; U14; spike C; departures 6, 7, 8, 20 to 22).

Real QTest input on the window (never the real pointer), judged on screen
grabs: a Circumscribed polygon with Sides typed draws that many sides and
one polygon badge, and deleting the badge frees the lines (dof rises); an
Inscribed polygon's typed Radius puts its vertices on that circle; an Edge
polygon's first side is the two clicks and Sides picks the count; a Center
to Center slot has dof 5 and D on one end arc typed 5 changes both arcs; an
Overall and a Center Point slot take typed values; a 3-Point Arc slot and
a Center Point Arc slot draw their outer and inner arcs with one slot
badge, and the Center Point Arc slot's sweep changed from 45 to 300 degrees
keeps the slot on its side (spike C's known issue); an Ellipse by `30`,
Tab, `30`, click, `15`, Enter has those axes, its dashed half-axis lines
and their two badges.
"""

from __future__ import annotations

import math

import pytest
from PySide6.QtCore import QPoint, QRectF, Qt

from tests.ui.sketch.conftest import (
    at,
    click,
    coverage,
    editor,
    grab_canvas,
    has_colour_near,
    is_sketch_blue,
    key,
    move_to,
    settle,
    start_sketch_on_xy,
)
from tests.ui.sketch.test_sketch_chunk2_badges import is_badge_grey
from tests.ui.sketch.test_sketch_chunk3_dimensions import painter, text_centre
from tests.ui.sketch.test_sketch_chunk3_tool_boxes import no_boxes, open_boxes
from tests.ui.sketch.test_sketch_chunk3_value_box import focused_key, open_box, type_text
from tests.ui.sketch.test_sketch_chunk4_arcs import blue_at, walk
from tests.ui.sketch.test_sketch_chunk4_inference import count_in
from tests.ui.sketch.test_sketch_chunk4_shapes import constraints_of, create_button, dof, lines_of, pick_from_dropdown


def entities(session, kind: str) -> list:
    return [e for e in editor(session).sketch.entities.values() if e.type == kind]


def away(canvas, session) -> QPoint:
    return at(canvas, session, 60, 40)


def badge_drawn(window, canvas, constraint_id: str) -> bool:
    boxes = painter(window).badge_boxes.get(constraint_id)
    if not boxes:
        return False
    image, ratio = grab_canvas(window, canvas)
    return count_in(image, ratio, boxes[0], is_badge_grey) >= 8


def side_drawn(image, ratio, canvas, session, line) -> float:
    return coverage(image, ratio, at(canvas, session, *line.start), at(canvas, session, *line.end), is_sketch_blue, samples=10)


def arc_drawn(image, ratio, canvas, session, arc, samples: int = 9) -> float:
    a0, a1 = arc.start_angle, arc.end_angle
    hits = 0
    for i in range(1, samples + 1):
        a = a0 + (a1 - a0) * i / (samples + 1)
        if blue_at(image, ratio, canvas, session, arc.center[0] + arc.radius * math.cos(a), arc.center[1] + arc.radius * math.sin(a)):
            hits += 1
    return hits / samples


# -- polygons ----------------------------------------------------------------------------------------


def test_polygon_dropdown_lists_the_three_modes(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    polygon = create_button(window, "sketch.polygon")
    assert [a.text() for a in polygon.menu().actions()] == ["Circumscribed Polygon", "Inscribed Polygon", "Edge Polygon"]
    assert pick_from_dropdown(qtbot, polygon, "sketch.polygon.edge") >= 20
    assert editor(session).tool_id == "polygon.edge"
    key(qtbot, window, Qt.Key.Key_Escape)
    slot = create_button(window, "sketch.slot")
    assert [a.text() for a in slot.menu().actions()] == ["Center to Center Slot", "Overall Slot", "Center Point Slot", "3-Point Arc Slot", "Center Point Arc Slot"]
    ellipse = create_button(window, "sketch.ellipse")
    assert ellipse is not None and ellipse.isVisible()


def test_circumscribed_polygon_sides_typed_has_one_badge_and_deleting_it_frees_the_lines(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    before = dof(window)
    qtbot.mouseClick(create_button(window, "sketch.polygon"), Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    assert editor(session).tool_id == "polygon.circumscribed"
    centre = (-15.0, 0.0)
    click(qtbot, canvas, at(canvas, session, *centre))
    move_to(canvas, at(canvas, session, 5, 0))
    settle(qtbot, canvas)
    boxes = open_boxes(window)
    assert set(boxes) == {"radius", "sides"} and boxes["sides"].text() == "6"  # the Sides box starts at 6 (departure 20)
    focused_key(qtbot, Qt.Key.Key_Tab)  # Radius untouched: Tab moves on without a lock
    type_text(qtbot, "8")
    move_to(canvas, at(canvas, session, 5, 2))
    settle(qtbot, canvas)
    band = [i for i in editor(session).tool.preview_items() if i[0] == "line"]
    assert len(band) == 8  # the rubber band has the typed count
    click(qtbot, canvas, at(canvas, session, 5, 2))
    key(qtbot, window, Qt.Key.Key_Escape)
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    sides = lines_of(session)
    assert len(sides) == 8 and all(line.linetype == "normal" for line in sides)
    composite = constraints_of(session, "polygon")
    assert len(composite) == 1 and composite[0].badge and len(composite[0].refs) == 9
    point = editor(session).sketch.entities[composite[0].refs[0]]
    assert point.type == "point" and point.linetype == "construction" and math.dist(point.at, centre) < 0.5
    apothem = math.dist(point.at, ((sides[0].start[0] + sides[0].end[0]) / 2, (sides[0].start[1] + sides[0].end[1]) / 2))
    assert apothem == pytest.approx(math.dist(centre, (5, 2)), abs=0.6)  # the cursor was the first side's midpoint
    assert dof(window) == before + 4  # the composite: dof 4 with the centre free (spike C)
    image, ratio = grab_canvas(window, canvas)
    assert all(side_drawn(image, ratio, canvas, session, line) >= 0.8 for line in sides)
    assert badge_drawn(window, canvas, composite[0].id)  # one polygon badge (U14)
    badge_boxes = painter(window).badge_boxes
    assert len(badge_boxes[composite[0].id]) == 1
    # Del on the badge: the composite goes, the sides are free lines (chained), the dof rises
    centre_px = badge_boxes[composite[0].id][0].center().toPoint()
    click(qtbot, canvas, centre_px)
    assert editor(session).selection == [composite[0].id]
    key(qtbot, window, Qt.Key.Key_Delete)
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    assert not constraints_of(session, "polygon") and len(lines_of(session)) == 8
    assert dof(window) == before + 8 * 2 + 2  # eight chained lines (16) and the centre point (2)
    image, ratio = grab_canvas(window, canvas)
    assert count_in(image, ratio, QRectF(centre_px.x() - 7, centre_px.y() - 7, 14, 14), is_badge_grey) < 4  # the badge is gone


def test_inscribed_polygon_typed_radius_puts_its_vertices_on_that_circle_with_a_dimension(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    pick_from_dropdown(qtbot, create_button(window, "sketch.polygon"), "sketch.polygon.inscribed")
    centre = (-10.0, 0.0)
    click(qtbot, canvas, at(canvas, session, *centre))
    type_text(qtbot, "20")
    focused_key(qtbot, Qt.Key.Key_Tab)  # lock 20
    type_text(qtbot, "5")
    focused_key(qtbot, Qt.Key.Key_Return)  # every box locked: placed at once, oriented by the cursor
    settle(qtbot, canvas)
    key(qtbot, window, Qt.Key.Key_Escape)
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    sides = lines_of(session)
    assert len(sides) == 5
    point = editor(session).sketch.entities[constraints_of(session, "polygon")[0].refs[0]]
    assert all(math.dist(point.at, line.start) == pytest.approx(20.0, abs=1e-6) for line in sides)
    dims = list(editor(session).sketch.dimensions.values())
    assert len(dims) == 1 and dims[0].type == "distance" and dims[0].refs == [point.id, f"{sides[0].id}.start"] and dims[0].expr == "20"
    image, ratio = grab_canvas(window, canvas)
    assert all(side_drawn(image, ratio, canvas, session, line) >= 0.8 for line in sides)
    assert all(blue_at(image, ratio, canvas, session, *line.start) for line in sides)  # the vertices, on the circle of 20


def test_edge_polygon_first_side_is_the_two_clicks_and_sides_picks_the_count(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    pick_from_dropdown(qtbot, create_button(window, "sketch.polygon"), "sketch.polygon.edge")
    click(qtbot, canvas, at(canvas, session, -20, -15))
    type_text(qtbot, "20")
    focused_key(qtbot, Qt.Key.Key_Tab)
    type_text(qtbot, "0")
    focused_key(qtbot, Qt.Key.Key_Return)  # Length 20 at 0 degrees: the second end is placed
    settle(qtbot, canvas)
    boxes = open_boxes(window)
    assert set(boxes) == {"sides"}
    type_text(qtbot, "4")  # replaces the selected 6
    click(qtbot, canvas, at(canvas, session, -10, 0))  # above the side: the square goes up
    key(qtbot, window, Qt.Key.Key_Escape)
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    sides = lines_of(session)
    assert len(sides) == 4
    first = sides[0]
    assert math.dist(first.start, (-20, -15)) < 0.6 and math.dist(first.end, (0, -15)) < 0.6
    assert all(line.length == pytest.approx(20.0, abs=1e-6) for line in sides)
    assert max(line.start[1] for line in sides) == pytest.approx(5.0, abs=0.6)  # the cursor's side
    names = sorted(d.type for d in editor(session).sketch.dimensions.values())
    assert names == ["angle", "distance"]
    image, ratio = grab_canvas(window, canvas)
    assert all(side_drawn(image, ratio, canvas, session, line) >= 0.8 for line in sides)


# -- slots -------------------------------------------------------------------------------------------------


def test_center_to_center_slot_has_dof_5_and_d_on_an_end_arc_typed_5_changes_both(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    before = dof(window)
    qtbot.mouseClick(create_button(window, "sketch.slot"), Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    assert editor(session).tool_id == "slot.center_to_center"
    click(qtbot, canvas, at(canvas, session, -30, 0))
    click(qtbot, canvas, at(canvas, session, 10, 3))
    assert set(open_boxes(window)) == {"width"}
    click(qtbot, canvas, at(canvas, session, -10, 10))
    key(qtbot, window, Qt.Key.Key_Escape)
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    sketch = editor(session).sketch
    arcs = entities(session, "arc")
    sides = [line for line in lines_of(session) if line.linetype == "normal"]
    centreline = [line for line in lines_of(session) if line.linetype == "construction"]
    assert len(arcs) == 2 and len(sides) == 2 and len(centreline) == 1
    assert len(constraints_of(session, "tangent")) == 4 and len(constraints_of(session, "equal")) == 1
    assert dof(window) == before + 5  # spike C, case 126
    image, ratio = grab_canvas(window, canvas)
    assert all(side_drawn(image, ratio, canvas, session, line) >= 0.8 for line in sides)
    assert all(arc_drawn(image, ratio, canvas, session, arc) >= 0.8 for arc in arcs)
    # D on one end arc, 5, Enter: both arcs take radius 5 (Equal)
    first = arcs[0]
    on = (first.center[0] + first.radius * math.cos((first.start_angle + first.end_angle) / 2), first.center[1] + first.radius * math.sin((first.start_angle + first.end_angle) / 2))
    key(qtbot, window, Qt.Key.Key_D)
    click(qtbot, canvas, at(canvas, session, *on))
    click(qtbot, canvas, at(canvas, session, on[0] - 12, on[1] + 12))
    box = open_box(window)
    type_text(qtbot, "5")
    focused_key(qtbot, Qt.Key.Key_Return)
    key(qtbot, window, Qt.Key.Key_Escape)
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    assert not box.isVisible()
    sketch = editor(session).sketch
    arcs = [sketch.entities[a.id] for a in arcs]
    assert all(a.radius == pytest.approx(5.0, abs=1e-6) for a in arcs)
    assert dof(window) == before + 4
    image, ratio = grab_canvas(window, canvas)
    assert all(arc_drawn(image, ratio, canvas, session, arc) >= 0.8 for arc in arcs)  # both arcs drawn at radius 5


def test_overall_and_center_point_slots_take_typed_values(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    pick_from_dropdown(qtbot, create_button(window, "sketch.slot"), "sketch.slot.overall")
    click(qtbot, canvas, at(canvas, session, -45, 15))
    type_text(qtbot, "40")
    focused_key(qtbot, Qt.Key.Key_Tab)
    type_text(qtbot, "0")
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas)
    type_text(qtbot, "10")
    focused_key(qtbot, Qt.Key.Key_Return)  # Width 10: placed
    settle(qtbot, canvas)
    sketch = editor(session).sketch
    arcs = entities(session, "arc")
    assert len(arcs) == 2 and math.dist(arcs[0].center, arcs[1].center) == pytest.approx(30.0, abs=1e-6)  # 40 overall less two half-widths
    assert all(a.radius == pytest.approx(5.0, abs=1e-6) for a in arcs)
    assert sorted(d.type for d in sketch.dimensions.values()) == ["angle", "distance", "distance"]
    # Center Point: the centre, one arc centre at a typed half-length, the width by a click
    pick_from_dropdown(qtbot, create_button(window, "sketch.slot"), "sketch.slot.center_point")
    click(qtbot, canvas, at(canvas, session, -20, -15))
    type_text(qtbot, "15")
    focused_key(qtbot, Qt.Key.Key_Tab)
    type_text(qtbot, "0")
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas)
    click(qtbot, canvas, at(canvas, session, -20, -11))
    key(qtbot, window, Qt.Key.Key_Escape)
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    sketch = editor(session).sketch
    new = [a for a in entities(session, "arc") if a.id not in {x.id for x in arcs}]
    assert len(new) == 2 and math.dist(new[0].center, new[1].center) == pytest.approx(30.0, abs=1e-6)
    mid = next(e for e in entities(session, "point"))
    assert math.dist(mid.at, ((new[0].center[0] + new[1].center[0]) / 2, (new[0].center[1] + new[1].center[1]) / 2)) < 1e-6
    assert len(constraints_of(session, "midpoint")) == 1
    image, ratio = grab_canvas(window, canvas)
    assert all(arc_drawn(image, ratio, canvas, session, a) >= 0.8 for a in entities(session, "arc"))


def test_three_point_arc_slot_draws_its_outer_and_inner_arcs_with_one_slot_badge(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    before = dof(window)
    pick_from_dropdown(qtbot, create_button(window, "sketch.slot"), "sketch.slot.3point_arc")
    click(qtbot, canvas, at(canvas, session, -35, -10))
    click(qtbot, canvas, at(canvas, session, 5, -10))
    assert no_boxes(window)  # no box for the point on the arc
    click(qtbot, canvas, at(canvas, session, -15, 8))
    assert set(open_boxes(window)) == {"width"}
    type_text(qtbot, "6")
    focused_key(qtbot, Qt.Key.Key_Return)
    key(qtbot, window, Qt.Key.Key_Escape)
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    arcs = entities(session, "arc")
    path = next(a for a in arcs if a.linetype == "construction")
    members = [a for a in arcs if a.linetype == "normal"]
    assert len(members) == 4
    assert {round(a.radius - path.radius, 6) for a in members if math.dist(a.center, path.center) < 1e-6} == {3.0, -3.0}
    composite = constraints_of(session, "slot_arc")
    assert len(composite) == 1 and composite[0].refs[0] == path.id
    assert dof(window) == before + 5  # spike C's composite is dof 6; the typed Width takes one
    image, ratio = grab_canvas(window, canvas)
    assert all(arc_drawn(image, ratio, canvas, session, a) >= 0.8 for a in members)
    assert badge_drawn(window, canvas, composite[0].id)


def test_center_point_arc_slot_sweep_changed_from_45_to_300_keeps_the_slot_on_its_side(window, canvas, session, qtbot):
    """Spike C's known issue: a curved slot's sweep jump from 45 to 300 degrees converged to the
    complement; the ``sweep`` dimension's move before the solve keeps it on its side."""
    start_sketch_on_xy(qtbot, canvas, session)
    pick_from_dropdown(qtbot, create_button(window, "sketch.slot"), "sketch.slot.center_point_arc")
    centre = (-10.0, 0.0)
    click(qtbot, canvas, at(canvas, session, *centre))
    type_text(qtbot, "20")
    focused_key(qtbot, Qt.Key.Key_Return)  # Radius 20: the first end centre at the cursor's direction
    settle(qtbot, canvas)
    walk(canvas, session, centre, 20, 0, 30, steps=6)  # counter-clockwise
    type_text(qtbot, "45")
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas)
    type_text(qtbot, "4")
    focused_key(qtbot, Qt.Key.Key_Return)
    key(qtbot, window, Qt.Key.Key_Escape)
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    sketch = editor(session).sketch
    sweep = next(d for d in sketch.dimensions.values() if d.type == "sweep")
    path = next(a for a in entities(session, "arc") if a.linetype == "construction")
    assert math.degrees(path.end_angle - path.start_angle) == pytest.approx(45.0, abs=1e-6)
    # double-click the sweep's text, 300, Enter
    qtbot.mouseDClick(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, text_centre(window, sweep.id))
    settle(qtbot, canvas)
    open_box(window)
    type_text(qtbot, "300")
    focused_key(qtbot, Qt.Key.Key_Return)
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    sketch = editor(session).sketch
    path = sketch.entities[path.id]
    assert math.degrees(path.end_angle - path.start_angle) == pytest.approx(300.0, abs=1e-6)  # not the -60 complement
    outer, inner, cap0, cap1 = (sketch.entities[r] for r in constraints_of(session, "slot_arc")[0].refs[1:])
    assert outer.radius == pytest.approx(22.0, abs=1e-6) and inner.radius == pytest.approx(18.0, abs=1e-6)
    assert math.dist(cap0.center, path.start) < 1e-6 and math.dist(cap1.center, path.end) < 1e-6
    assert (outer.start_angle, outer.end_angle) == pytest.approx((path.start_angle, path.end_angle), abs=1e-9)
    image, ratio = grab_canvas(window, canvas)
    for arc in (outer, inner):  # the outer and inner arcs drawn all the way round the 300 degrees
        assert arc_drawn(image, ratio, canvas, session, arc, samples=15) >= 0.85


# -- ellipse ---------------------------------------------------------------------------------------------------


def test_ellipse_30_tab_30_click_15_enter_has_those_axes_dashed_half_axis_lines_and_their_badges(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    before = dof(window)
    qtbot.mouseClick(create_button(window, "sketch.ellipse"), Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    centre = (-10.0, 0.0)
    click(qtbot, canvas, at(canvas, session, *centre))
    assert set(open_boxes(window)) == {"major", "angle"}
    type_text(qtbot, "30")
    focused_key(qtbot, Qt.Key.Key_Tab)
    type_text(qtbot, "30")
    click(qtbot, canvas, at(canvas, session, 15, 10))  # placed by the typed Major and Angle
    assert set(open_boxes(window)) == {"minor"}
    type_text(qtbot, "15")
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas)
    assert editor(session).tool_id == "ellipse"  # the tool runs on for the next ellipse (5.6)
    key(qtbot, window, Qt.Key.Key_Escape)
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    sketch = editor(session).sketch
    (ellipse,) = entities(session, "ellipse")
    assert (ellipse.major, ellipse.minor, math.degrees(ellipse.angle)) == pytest.approx((30.0, 15.0, 30.0), abs=1e-6)
    axes = [line for line in lines_of(session) if line.linetype == "construction"]
    assert len(axes) == 2
    assert sorted(round(d.value, 6) for d in sketch.dimensions.values()) == [15.0, 30.0, 30.0]
    assert dof(window) == before + 2  # the centre is free (spike C, case 103 less the Fix)
    image, ratio = grab_canvas(window, canvas)
    t = ellipse.angle
    for s in (0.0, math.pi / 2, math.pi, 3 * math.pi / 2):  # the four axis ends on screen
        x = ellipse.center[0] + ellipse.major * math.cos(s) * math.cos(t) - ellipse.minor * math.sin(s) * math.sin(t)
        y = ellipse.center[1] + ellipse.major * math.cos(s) * math.sin(t) + ellipse.minor * math.sin(s) * math.cos(t)
        assert blue_at(image, ratio, canvas, session, x, y), (s, x, y)
    for line in axes:
        drawn = coverage(image, ratio, at(canvas, session, *line.start), at(canvas, session, *line.end), is_sketch_blue, samples=30, radius=1)  # a slanted dash read at one pixel moves with any line near it (S54)
        assert 0.2 <= drawn <= 0.85, drawn  # dashed construction
    for kind in ("ellipse_major", "ellipse_minor"):
        (k,) = constraints_of(session, kind)
        assert badge_drawn(window, canvas, k.id), kind  # the point-on-curve badge at the half-axis end (departure 22)
    assert has_colour_near(image, ratio, at(canvas, session, *ellipse.center), lambda rgb: max(rgb) >= 90, 3)
