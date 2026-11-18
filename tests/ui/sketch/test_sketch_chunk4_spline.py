"""Phase 2 chunk 4 item 11: Fit Point Spline on the real window (reference
5.8, 9.2; U16; spike B and E; departures 19 and 25 to 30; 24 withdrawn).

Real QTest input on the window (never the real pointer), judged on screen
grabs: four clicks draw a spline through them, its thin preview reshapes as
the cursor moves, the green check finishes it and Enter ends the tool; Esc
drops the spline in progress and exits, as Fusion does, while Enter keeps
it and the marking menu's Cancel drops it (session 3c fix); a click on the first
fit point closes the spline; a press-drag from a line's end starts the
spline along the line with a Tangent; a selected spline shows its two end
handles and dragging one turns the end through the same fit points;
right-click Close Spline, Open Spline and Insert Fit Point; the Curvature
tool joins the spline to a line with its badge and replaces the Tangent;
Toggle Curvature Display draws the comb; a handle's right-click activates
its curvature handle, which reshapes the end when dragged.
"""

from __future__ import annotations

import math

import pytest
from PySide6.QtCore import QPoint, Qt

from jjcad.core.sketch import splines
from jjcad.ui import theme
from tests.ui.sketch.conftest import (
    RIGHT,
    NONE,
    at,
    click,
    drag,
    draw_lines,
    editor,
    grab_canvas,
    has_colour_near,
    key,
    move_to,
    settle,
    start_sketch_on_xy,
    toolbar_run,
    typed_arc,
)
from tests.ui.sketch.test_sketch_chunk2_constraints import is_fix_green
from tests.ui.sketch.test_sketch_chunk3_dimension_tool import choose, listed
from tests.ui.sketch.test_sketch_chunk4_arcs import blue_at
from tests.ui.sketch.test_sketch_chunk3_dimensions import painter
from tests.ui.sketch.test_sketch_chunk4_polygon_slot_ellipse import away, badge_drawn
from tests.ui.sketch.test_sketch_chunk4_shapes import constraints_of

FIT = [(-40.0, -10.0), (-15.0, 15.0), (10.0, -5.0), (35.0, 12.0)]


def is_handle_amber(rgb) -> bool:
    r, g, b = rgb
    tr, tg, tb = theme.SKETCH_HANDLE
    return abs(r - tr) <= 30 and abs(g - tg) <= 30 and abs(b - tb) <= 40


def is_comb_violet(rgb) -> bool:
    r, g, b = rgb
    tr, tg, tb = theme.SKETCH_COMB
    return abs(r - tr) <= 40 and abs(g - tg) <= 40 and abs(b - tb) <= 40


def splines_of(session) -> list:
    return [e for e in editor(session).sketch.entities.values() if e.type == "spline"]


def curve_points(spline, n: int = 24) -> list[tuple[float, float]]:
    c = splines.curve2d(spline.poles, spline.knots, spline.mults, spline.degree, spline.closed)
    u0, u1 = c.FirstParameter(), c.LastParameter()
    return [(c.Value(u0 + (u1 - u0) * i / n).X(), c.Value(u0 + (u1 - u0) * i / n).Y()) for i in range(n + 1)]


def curve_drawn(window, canvas, session, spline, n: int = 24) -> float:
    image, ratio = grab_canvas(window, canvas)
    pts = curve_points(spline, n)
    return sum(blue_at(image, ratio, canvas, session, x, y) for x, y in pts) / len(pts)


def preview_polyline(session) -> list[tuple[float, float]]:
    (polyline,) = [item[1] for item in editor(session).tool.preview_items() if item[0] == "polyline"]
    return polyline


def start_spline(window, canvas, session, qtbot) -> None:
    toolbar_run(qtbot, window, "sketch.spline")
    settle(qtbot, canvas)
    assert editor(session).tool_id == "spline"


def draw_spline(window, canvas, session, qtbot, points=FIT) -> None:
    """Spline, the clicks, the green check on the last point, Esc out of the tool."""
    start_spline(window, canvas, session, qtbot)
    for p in points:
        click(qtbot, canvas, at(canvas, session, *p))
    click(qtbot, canvas, at(canvas, session, *points[-1]))  # the check
    key(qtbot, window, Qt.Key.Key_Escape)
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas)


def right_click_list(qtbot, canvas, window, pos: QPoint):
    move_to(canvas, pos)
    qtbot.mouseClick(canvas, RIGHT, NONE, pos)
    menu = window.marking_menu
    assert menu is not None and menu.isVisible()
    return menu


def body_point(spline) -> tuple[float, float]:
    """The point of the curve farthest from every fit point and handle end: a pick there is the spline itself."""
    marks = list(spline.fit) + list(spline.poles[1:2]) + list(spline.poles[-2:-1])
    return max(curve_points(spline, 48), key=lambda p: min(math.dist(p, q) for q in marks))


def select(qtbot, canvas, session, spline) -> QPoint:
    """Click the spline on its body (away from the fit points); returns where."""
    pos = at(canvas, session, *body_point(spline))
    click(qtbot, canvas, pos)
    assert editor(session).selection == [spline.id]
    return pos


def test_after_a_spline_and_esc_the_marking_menus_repeat_is_fit_point_spline_and_runs_it(window, canvas, session, qtbot):
    """Session 4f fix 4 (the session 4e review's `step_10_right_click`):
    the marking menu's top wedge repeats the last command the user ran
    (reference 12), never a selection action: after a spline finished by its
    check and Esc, it read "Repeat Clear se..." (Esc's Clear selection). Real
    input: the right-click on the canvas, the click on the wedge."""
    start_sketch_on_xy(qtbot, canvas, session)
    draw_spline(window, canvas, session, qtbot)  # Spline, four clicks, the check, Esc
    ed = editor(session)
    assert ed.tool is None and len(splines_of(session)) == 1
    qtbot.mouseClick(canvas, RIGHT, Qt.KeyboardModifier.NoModifier, away(canvas, session))
    menu = window.marking_menu
    assert menu is not None and menu.isVisible()
    assert menu.items["n"].label == "Repeat Fit Point Spline" and menu.items["n"].enabled, menu.items["n"].label
    qtbot.mouseClick(menu, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, menu.item_rect("n").center())
    settle(qtbot, canvas)
    assert window.marking_menu is None and editor(session).tool_id == "spline"
    for p in ((-40.0, 25.0), (-20.0, 30.0), (0.0, 25.0)):
        click(qtbot, canvas, at(canvas, session, *p))
    click(qtbot, canvas, at(canvas, session, 0.0, 25.0))  # the check
    assert len(splines_of(session)) == 2  # the repeated command drew a second spline
    key(qtbot, window, Qt.Key.Key_Escape)


def test_spline_through_four_clicks_reshapes_its_preview_the_check_finishes_it_and_enter_ends_the_tool(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    start_spline(window, canvas, session, qtbot)
    for p in FIT[:3]:
        click(qtbot, canvas, at(canvas, session, *p))
    # the thin preview runs through the cursor: two cursor positions, two different curves on screen
    move_to(canvas, at(canvas, session, 35, 12))
    settle(qtbot, canvas)
    first, ratio = grab_canvas(window, canvas)
    first_curve = preview_polyline(session)
    move_to(canvas, at(canvas, session, 30, -25))
    settle(qtbot, canvas)
    second, _ = grab_canvas(window, canvas)
    moved = [p for p in preview_polyline(session) if min(math.dist(p, q) for q in first_curve) > 4.0]
    assert len(moved) >= 5, "the preview reshapes"
    assert sum(blue_at(second, ratio, canvas, session, *p) for p in moved) >= 0.8 * len(moved)
    assert sum(blue_at(first, ratio, canvas, session, *p) for p in moved) <= 0.2 * len(moved)
    assert has_colour_near(second, ratio, at(canvas, session, *FIT[2]), is_fix_green, radius=10), "the green check beside the last point"
    click(qtbot, canvas, at(canvas, session, *FIT[3]))
    click(qtbot, canvas, at(canvas, session, *FIT[3]))  # the check on the last point finishes it
    ed = editor(session)
    (spline,) = splines_of(session)
    assert not spline.closed and len(spline.fit) == 4
    for p, q in zip(spline.fit, FIT):
        assert math.dist(p, q) < 1.0  # where the clicks were (whole-pixel clicks)
    assert ed.tool_id == "spline"  # the tool waits for the next spline (5.8)
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    for p in FIT:
        assert blue_at(image, ratio, canvas, session, *p, radius=3), p
    assert curve_drawn(window, canvas, session, spline) >= 0.9
    key(qtbot, window, Qt.Key.Key_Return)
    assert editor(session).tool is None  # Enter ends the tool (5.8)
    assert len(splines_of(session)) == 1


def interpolated(points, n: int = 24) -> list[tuple[float, float]]:
    """Points along the curve OCCT interpolates through ``points`` (what the tool would have made)."""
    made = splines.interpolate(list(points))
    c = splines.curve2d(made.poles, made.knots, made.mults, made.degree, made.periodic)
    u0, u1 = c.FirstParameter(), c.LastParameter()
    return [(c.Value(u0 + (u1 - u0) * i / n).X(), c.Value(u0 + (u1 - u0) * i / n).Y()) for i in range(1, n)]


def blue_count(window, canvas, session, points) -> int:
    image, ratio = grab_canvas(window, canvas)
    return sum(blue_at(image, ratio, canvas, session, *p) for p in points)


def test_esc_drops_the_spline_in_progress_enter_keeps_it_and_cancel_drops_it(window, canvas, session, qtbot):
    """Esc cancels the spline in progress and exits (Fusion, departure 24 withdrawn 2026-10-20; U16);
    Enter keeps it (5.8); the marking menu's Cancel drops it too."""
    start_sketch_on_xy(qtbot, canvas, session)
    dropped = interpolated(FIT[:3])
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    assert blue_count(window, canvas, session, dropped) == 0  # nothing there before the spline
    start_spline(window, canvas, session, qtbot)
    for p in FIT[:3]:
        click(qtbot, canvas, at(canvas, session, *p))
    move_to(canvas, at(canvas, session, *FIT[2]))  # the cursor on the last point: the preview is the three-point curve
    settle(qtbot, canvas, 3)
    assert blue_count(window, canvas, session, dropped) >= 0.8 * len(dropped)
    key(qtbot, window, Qt.Key.Key_Escape)
    ed = editor(session)
    assert ed.tool is None  # U16: Esc exits the tool
    assert ed.sketch.entities == {}  # the spline in progress is dropped: no entity made
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    assert blue_count(window, canvas, session, dropped) == 0  # no spline pixels where it was
    # Enter after three fit points keeps the spline and ends the tool (5.8)
    start_spline(window, canvas, session, qtbot)
    for p in FIT[:3]:
        click(qtbot, canvas, at(canvas, session, *p))
    key(qtbot, window, Qt.Key.Key_Return)
    assert editor(session).tool is None
    (spline,) = splines_of(session)
    assert len(spline.fit) == 3 and not spline.closed
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    assert curve_drawn(window, canvas, session, spline) >= 0.9
    # the marking menu's Cancel drops the spline in progress
    third = [(-40.0, 30.0), (-10.0, 42.0), (20.0, 30.0)]
    cancelled = interpolated(third)
    start_spline(window, canvas, session, qtbot)
    for p in third:
        click(qtbot, canvas, at(canvas, session, *p))
    empty = at(canvas, session, 45, -30)
    move_to(canvas, empty)
    qtbot.mouseClick(canvas, RIGHT, NONE, empty)
    menu = window.marking_menu
    assert menu is not None and menu.isVisible() and menu.items["w"].label == "Cancel"
    qtbot.mouseClick(menu, Qt.MouseButton.LeftButton, NONE, menu.item_rect("w").center())
    settle(qtbot, canvas)
    assert editor(session).tool is None
    assert [e.id for e in editor(session).sketch.entities.values()] == [spline.id]  # entity count unchanged
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    assert blue_count(window, canvas, session, cancelled) == 0


def test_a_click_on_the_first_fit_point_closes_the_spline(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    start_spline(window, canvas, session, qtbot)
    loop = [(-30.0, -15.0), (20.0, -15.0), (25.0, 15.0), (-25.0, 18.0)]  # a loop that does not cross itself
    for p in loop:
        click(qtbot, canvas, at(canvas, session, *p))
    click(qtbot, canvas, at(canvas, session, *loop[0]))
    (spline,) = splines_of(session)
    assert spline.closed and len(spline.fit) == 4
    key(qtbot, window, Qt.Key.Key_Escape)
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    closing = curve_points(spline, 40)[34:39]  # the span from the last fit point back to the first
    assert sum(blue_at(image, ratio, canvas, session, *p) for p in closing) >= 4
    assert editor(session).regions, "a closed spline bounds a profile"


def test_press_drag_from_a_line_end_starts_the_spline_tangent_to_it(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-45, -10), (-15, -10)], window=window)
    start_spline(window, canvas, session, qtbot)
    drag(qtbot, canvas, at(canvas, session, -15, -10), at(canvas, session, -5, -10), steps=4)
    for p in [(5, 5), (25, 0)]:
        click(qtbot, canvas, at(canvas, session, *p))
    click(qtbot, canvas, at(canvas, session, 25, 0))  # the check
    key(qtbot, window, Qt.Key.Key_Escape)
    (spline,) = splines_of(session)
    (tangent,) = constraints_of(session, "tangent")
    assert set(tangent.refs) == {"L1", spline.id}
    assert any(set(c.refs) == {"L1.end", f"{spline.id}.p0"} for c in constraints_of(session, "coincident"))
    assert editor(session).report.status == "ok"
    d = splines.end_tangents(spline.poles)[0]
    assert abs(math.degrees(math.atan2(d[1], d[0]))) < 1e-6  # it leaves along the line
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    line = editor(session).sketch.entities["L1"]
    ahead = (line.end[0] + 3.0, line.end[1])  # the spline's first pixels continue the line's direction
    assert blue_at(image, ratio, canvas, session, *ahead, radius=2)
    assert badge_drawn(window, canvas, tangent.id)


@pytest.mark.parametrize("way", ["counter-clockwise", "clockwise"])
def test_press_drag_from_an_arcs_end_starts_the_spline_on_along_it_either_way_round(window, canvas, session, qtbot, way):
    """X12 (decision 174, S148): from the end of an arc turning right (a negative sweep, as the tangent-arc tools keep
    it) the spline leaves along the arc, as from its counter-clockwise twin's; before, it left back into the arc."""
    ed = start_sketch_on_xy(qtbot, canvas, session)
    centre = (-25.0, -10.0)  # the quarter from (-25, -20) round to (-15, -10), drawn either way: on upwards from there
    if way == "clockwise":  # an arc stored turning right has no typed form (S89): built on the model
        arc = ed.sketch.add_arc(centre, 10.0, 0.0, -math.pi / 2)
        ed.commit("Test geometry")
    else:
        arc = ed.sketch.entities[typed_arc(session, centre, 10.0, -math.pi / 2, 0.0)]
    settle(qtbot, canvas, 3)
    start_spline(window, canvas, session, qtbot)
    drag(qtbot, canvas, at(canvas, session, -15, -10), at(canvas, session, -15, 0), steps=4)
    for p in [(-5, 10), (15, 5)]:
        click(qtbot, canvas, at(canvas, session, *p))
    click(qtbot, canvas, at(canvas, session, 15, 5))  # the check
    key(qtbot, window, Qt.Key.Key_Escape)
    (spline,) = splines_of(session)
    (tangent,) = constraints_of(session, "tangent")
    assert set(tangent.refs) == {arc.id, spline.id}
    assert editor(session).report.status == "ok"
    d = splines.end_tangents(spline.poles)[0]
    assert math.degrees(math.atan2(d[1], d[0])) == pytest.approx(90.0, abs=1e-6)  # it leaves upwards, on along the arc
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    assert blue_at(image, ratio, canvas, session, -15.0, -7.0, radius=2)  # its first pixels continue the arc upwards


def test_a_selected_spline_shows_end_handles_and_dragging_one_turns_its_end(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_spline(window, canvas, session, qtbot)
    (spline,) = splines_of(session)
    image, ratio = grab_canvas(window, canvas)
    start_handle, end_handle = spline.poles[1], spline.poles[-2]
    assert not has_colour_near(image, ratio, at(canvas, session, *start_handle), is_handle_amber, radius=3)
    select(qtbot, canvas, session, spline)
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    for p in (start_handle, end_handle):
        assert has_colour_near(image, ratio, at(canvas, session, *p), is_handle_amber, radius=3), p
    fit = list(spline.fit)
    target = (start_handle[0] - 4.0, start_handle[1] + 12.0)
    drag(qtbot, canvas, at(canvas, session, *start_handle), at(canvas, session, *target), steps=6)
    (spline,) = splines_of(session)
    assert all(math.dist(a, b) < 1e-6 for a, b in zip(spline.fit, fit))  # the curve keeps its fit points
    assert math.dist(spline.poles[1], target) < 1.0  # the handle's end is where it was dropped
    assert editor(session).selection == [spline.id]
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, at(canvas, session, *spline.poles[1]), is_handle_amber, radius=3)
    assert curve_drawn(window, canvas, session, spline) >= 0.9


def expected_fit_handle(spline, i: int) -> tuple[tuple[float, float], tuple[float, float]]:
    """Where fit point ``i``'s tangent handle ends lie, found here on its own: the curve with the
    knot at the point's parameter raised to two (shape unchanged), then the two poles the point
    depends on (moving any other leaves the point where it is)."""
    from OCP.gp import gp_Pnt2d

    c = splines.curve2d(spline.poles, spline.knots, spline.mults, spline.degree, spline.closed)
    u = spline.params[i]
    c.InsertKnot(u, 2, 1e-9)
    p = c.Value(u)
    ends = []
    for j in range(1, c.NbPoles() + 1):
        moved = c.Copy()
        q = moved.Pole(j)
        moved.SetPole(j, gp_Pnt2d(q.X() + 1.0, q.Y()))
        if moved.Value(u).Distance(p) > 1e-9:
            ends.append((q.X(), q.Y()))
    assert len(ends) == 2, ends
    return ends[0], ends[1]


def tangent_angle(spline, i: int) -> float:
    c = splines.curve2d(spline.poles, spline.knots, spline.mults, spline.degree, spline.closed)
    d = c.DN(spline.params[i], 1)
    return math.degrees(math.atan2(d.Y(), d.X()))


def is_amber_line(rgb) -> bool:
    """The handle's 1.5 px line in amber's hue: a line between pixel rows is antialiased to about
    three quarters amber on the dark canvas (measured (190, 160, 77) against amber (240, 200, 90))."""
    r, g, b = rgb
    return r >= 150 and r >= g and r - b >= 80 and g - b >= 50


def amber_along(image, ratio, canvas, session, a, b, samples: int = 8) -> float:
    pts = [(a[0] + (b[0] - a[0]) * k / samples, a[1] + (b[1] - a[1]) * k / samples) for k in range(1, samples)]
    return sum(has_colour_near(image, ratio, at(canvas, session, *p), is_amber_line, radius=2) for p in pts) / len(pts)


@pytest.mark.parametrize("closed", [False, True], ids=["open", "closed"])
def test_a_clicked_fit_point_shows_its_tangent_handle_and_dragging_it_turns_the_curve_there(window, canvas, session, qtbot, closed):
    """Departure 25 as changed on 2026-10-20: a fit point that is clicked shows its own tangent
    handle, at any fit point, closed splines included; dragging the handle's end turns the curve
    at that point while it still passes through every fit point."""
    start_sketch_on_xy(qtbot, canvas, session)
    if closed:
        loop = [(-35.0, -15.0), (5.0, -22.0), (35.0, -5.0), (20.0, 20.0), (-25.0, 18.0)]
        start_spline(window, canvas, session, qtbot)
        for p in loop:
            click(qtbot, canvas, at(canvas, session, *p))
        click(qtbot, canvas, at(canvas, session, *loop[0]))  # closes it
        key(qtbot, window, Qt.Key.Key_Escape)
        move_to(canvas, away(canvas, session))
        settle(qtbot, canvas)
        index = 2
    else:
        draw_spline(window, canvas, session, qtbot, [(-40.0, -10.0), (-20.0, 14.0), (0.0, -8.0), (20.0, 14.0), (40.0, -5.0)])
        index = 2
    (spline,) = splines_of(session)
    assert spline.closed == closed and len(spline.fit) >= 4
    a, b = expected_fit_handle(spline, index)
    point = spline.fit[index]
    select(qtbot, canvas, session, spline)
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    assert amber_along(image, ratio, canvas, session, point, b) == 0  # no handle there while only the spline is selected
    click(qtbot, canvas, at(canvas, session, *point))  # click the fit point
    assert editor(session).selection == [f"{spline.id}.p{index}"]
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    for end in (a, b):
        assert has_colour_near(image, ratio, at(canvas, session, *end), is_handle_amber, radius=3), end
        assert amber_along(image, ratio, canvas, session, point, end) >= 0.8
    # drag the handle's end round the fit point: the curve turns there and keeps every fit point
    before = tangent_angle(spline, index)
    fit = list(spline.fit)
    r = math.dist(point, b)
    turn = math.atan2(b[1] - point[1], b[0] - point[0]) + math.radians(30.0)
    target = (point[0] + r * math.cos(turn), point[1] + r * math.sin(turn))
    drag(qtbot, canvas, at(canvas, session, *b), at(canvas, session, *target), steps=6)
    (spline,) = splines_of(session)
    assert all(math.dist(p, q) < 1e-6 for p, q in zip(spline.fit, fit))
    c = splines.curve2d(spline.poles, spline.knots, spline.mults, spline.degree, spline.closed)
    for u, p in zip(spline.params, spline.fit):
        assert math.dist((c.Value(u).X(), c.Value(u).Y()), p) < 1e-6  # still through every fit point
    after = tangent_angle(spline, index)
    assert abs((after - before + 180.0) % 360.0 - 180.0) > 15.0  # the curve turned at the point
    aim = math.degrees(math.atan2(target[1] - point[1], target[0] - point[0]))
    assert abs((after - aim + 180.0) % 360.0 - 180.0) < 2.0  # towards where the handle's end was dropped (whole-pixel drag)
    assert editor(session).selection == [f"{spline.id}.p{index}"]
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, at(canvas, session, *target), is_handle_amber, radius=3)
    assert curve_drawn(window, canvas, session, spline) >= 0.9


def test_close_open_and_insert_fit_point_from_the_right_click_list(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_spline(window, canvas, session, qtbot)
    (spline,) = splines_of(session)
    pos = select(qtbot, canvas, session, spline)
    menu = right_click_list(qtbot, canvas, window, pos)
    assert {"sketch.spline.open_close", "sketch.spline.insert_fit_point", "sketch.spline.comb"} <= set(listed(menu))
    assert next(i for i in menu.list_items if i.spec.id == "sketch.spline.open_close").label == "Close Spline"
    choose(qtbot, canvas, menu, "sketch.spline.open_close")
    (spline,) = splines_of(session)
    assert spline.closed
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    closing = curve_points(spline, 40)[34:39]
    assert sum(blue_at(image, ratio, canvas, session, *p) for p in closing) >= 4
    menu = right_click_list(qtbot, canvas, window, at(canvas, session, *body_point(spline)))
    assert next(i for i in menu.list_items if i.spec.id == "sketch.spline.open_close").label == "Open Spline"
    choose(qtbot, canvas, menu, "sketch.spline.open_close")
    (spline,) = splines_of(session)
    assert not spline.closed and len(spline.fit) == 4
    # Insert Fit Point: the entry, then a click on the spline where it goes
    pos = at(canvas, session, *body_point(spline))
    menu = right_click_list(qtbot, canvas, window, pos)
    choose(qtbot, canvas, menu, "sketch.spline.insert_fit_point")
    assert editor(session).tool_id == "spline_insert"
    target = curve_points(spline, 24)[3]
    click(qtbot, canvas, at(canvas, session, *target))
    (spline,) = splines_of(session)
    assert len(spline.fit) == 5 and editor(session).tool is None
    assert math.dist(spline.fit[1], target) < 1.0
    click(qtbot, canvas, away(canvas, session))  # nothing selected: the grey fit point alone
    move_to(canvas, at(canvas, session, 60, -40))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    fit_grey = lambda rgb: max(abs(c - t) for c, t in zip(rgb, theme.SKETCH_FIT_POINT)) <= 25  # noqa: E731
    assert has_colour_near(image, ratio, at(canvas, session, *spline.fit[1]), fit_grey, radius=2)


def test_curvature_tool_joins_the_spline_to_the_line_with_its_badge_departure_30(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-45, -10), (-15, -10)], window=window)
    start_spline(window, canvas, session, qtbot)
    drag(qtbot, canvas, at(canvas, session, -15, -10), at(canvas, session, -5, -10), steps=4)
    for p in [(5, 8), (25, 0)]:
        click(qtbot, canvas, at(canvas, session, *p))
    click(qtbot, canvas, at(canvas, session, 25, 0))
    key(qtbot, window, Qt.Key.Key_Escape)
    (spline,) = splines_of(session)
    dof = editor(session).report.dof
    c = splines.curve2d(spline.poles, spline.knots, spline.mults, spline.degree, False)
    assert abs(splines.curvature(c, c.FirstParameter())[2]) > 1e-3
    toolbar_run(qtbot, window, "sketch.constraint.curvature")
    settle(qtbot, canvas)
    assert editor(session).tool_id == "constraint.curvature"
    click(qtbot, canvas, at(canvas, session, *body_point(spline)))
    click(qtbot, canvas, at(canvas, session, -30, -10))
    key(qtbot, window, Qt.Key.Key_Escape)
    ed = editor(session)
    (curvature,) = constraints_of(session, "curvature")
    assert set(curvature.refs) == {spline.id, "L1"}
    assert not constraints_of(session, "tangent")  # Curvature holds the tangency (departure 30)
    assert ed.report.dof == dof - 1
    (spline,) = splines_of(session)
    c = splines.curve2d(spline.poles, spline.knots, spline.mults, spline.degree, False)
    assert splines.curvature(c, c.FirstParameter())[2] == pytest.approx(0.0, abs=1e-8)
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    assert badge_drawn(window, canvas, curvature.id)
    # a spline and a line that do not meet: a plain refusal
    draw_lines(qtbot, canvas, session, [(-45, 30), (-15, 30)], window=window)
    toolbar_run(qtbot, window, "sketch.constraint.curvature")
    click(qtbot, canvas, at(canvas, session, *body_point(spline)))
    click(qtbot, canvas, at(canvas, session, -30, 30))
    assert editor(session).message == "Curvature joins the spline's end to the end of the line or arc; join them at a point first"
    assert len(constraints_of(session, "curvature")) == 1


def test_curvature_display_draws_the_comb_and_a_curvature_handle_reshapes_the_end(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_spline(window, canvas, session, qtbot)
    (spline,) = splines_of(session)
    pos = select(qtbot, canvas, session, spline)
    menu = right_click_list(qtbot, canvas, window, pos)
    choose(qtbot, canvas, menu, "sketch.spline.comb")
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    teeth = painter(window).comb_teeth(editor(session), spline.id)
    tips = [tip for p, tip in teeth if math.dist(p, tip) > 1.0]
    assert len(tips) >= 10
    assert sum(has_colour_near(image, ratio, at(canvas, session, *tip), is_comb_violet, radius=2) for tip in tips) >= 0.8 * len(tips)
    # right-click the start's tangent handle: Activate Curvature Handle
    handle = at(canvas, session, *spline.poles[1])
    menu = right_click_list(qtbot, canvas, window, handle)
    entry = next(i for i in menu.list_items if i.spec.id == "sketch.spline.curvature_handle")
    assert entry.label == "Activate Curvature Handle"
    choose(qtbot, canvas, menu, "sketch.spline.curvature_handle")
    (spline,) = splines_of(session)
    assert len(spline.poles) == 7 and editor(session).selection == [spline.id]
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, at(canvas, session, *spline.poles[2]), is_handle_amber, radius=3), "the curvature handle's diamond"
    c = splines.curve2d(spline.poles, spline.knots, spline.mults, spline.degree, False)
    k_before = splines.curvature(c, c.FirstParameter())[2]
    fit = list(spline.fit)
    target = (spline.poles[2][0] + 3.0, spline.poles[2][1] - 6.0)
    drag(qtbot, canvas, at(canvas, session, *spline.poles[2]), at(canvas, session, *target), steps=6)
    (spline,) = splines_of(session)
    c = splines.curve2d(spline.poles, spline.knots, spline.mults, spline.degree, False)
    assert abs(splines.curvature(c, c.FirstParameter())[2] - k_before) > 1e-3
    assert all(math.dist(a, b) < 1e-6 for a, b in zip(spline.fit, fit))
    # the comb follows the new shape, and goes with a second Toggle Curvature Display
    menu = right_click_list(qtbot, canvas, window, at(canvas, session, *body_point(spline)))
    choose(qtbot, canvas, menu, "sketch.spline.comb")
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    assert sum(has_colour_near(image, ratio, at(canvas, session, *tip), is_comb_violet, radius=2) for tip in tips) == 0
