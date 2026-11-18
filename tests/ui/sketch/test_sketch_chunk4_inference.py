"""Phase 2 chunk 4 item 7: inference on screen (reference 2.3, 3, 9.1, 9.3,
14.7; U25; departure 5) and the new entity types drawn.

Real QTest presses, moves, releases and key clicks on the window (never the
real pointer), judged on screen grabs: the blue-cyan snap marker at an
endpoint, an intersection and a Shift-forced midpoint, with the badge
pictogram of the constraint beside the cursor, none with Ctrl; the click
joins the geometry and writes that constraint; a dashed tracking line from
an endpoint the cursor rested on for the 400 ms dwell (none without the
dwell) and the horizontal constraint a level click writes; the parallel
glyph and constraint for a line hovered for the dwell; the tangent glyph
on a line leaving a tangent arc along it (U25); Snap to grid from the
palette putting clicks on the grid while object snaps still win; the
constraint tools' pictogram at the cursor (9.1); Rectangle and Circle on
the finders (a corner on a line's end, a centre on a circle's centre gives
Concentric); the snap context built once per commit; a cursor move at 400
entities inside the spike D limits; ellipses, splines, B-splines and text
drawn with their badges and a spline's grey fit points.
"""

from __future__ import annotations

import math
import random
import statistics
import time

import pytest
from PySide6.QtCore import QPoint, QRectF, Qt

from jjcad.core.sketch.curve_types import make_spline
from jjcad.core.sketch.entity_types import spec_of
from jjcad.core.sketch.model import TEXT_DEFAULTS, BSpline, Ellipse, Text
from jjcad.plugins.sketch import controller as ctl
from jjcad.plugins.sketch.tools import DWELL_MS
from tests.ui.sketch.conftest import (
    CTRL,
    LEFT,
    NONE,
    SHIFT,
    at,
    click,
    coverage,
    drag,
    draw_lines,
    editor,
    grab_canvas,
    has_colour_near,
    is_sketch_blue,
    key,
    move_to,
    pixel,
    settle,
    start_sketch_on_xy,
    toolbar_run,
    typed, typed_arc,
    typed_circle, typed_line,
)
from tests.ui.sketch.test_sketch_chunk2_badges import is_badge_grey
from tests.ui.sketch.test_sketch_chunk2_palette import tick
from tests.ui.test_benchmark import is_software_renderer

# a cursor move of a create tool at 400 entities (the finders plus the tool's own work): spike D's
# finder limits, two tiers, measured on this PC before they were written (STATUS, chunk 4 item 7)
MAX_MOVE_HARDWARE_S = 0.004
MAX_MOVE_SOFTWARE_S = 0.016


def is_inference(rgb) -> bool:
    """The blue-cyan of snap markers, tracking lines and cursor glyphs (theme.SKETCH_INFERENCE, 80 215 235), anti-aliased
    edges included; not the sketch blue (green under 0.8 of blue), the hover (red too high) or the selection (green too low)."""
    r, g, b = rgb
    return b > r + 60 and g >= 0.8 * b and g >= 100


def is_fit_grey(rgb) -> bool:
    r, g, b = rgb
    return 125 <= r <= 175 and max(r, g, b) - min(r, g, b) <= 18


def painter(window):
    return window.canvas_overlay.painter("sketch")


def count_near(image, ratio, centre: QPoint, radius: int, predicate=is_inference) -> int:
    return sum(1 for dx in range(-radius, radius + 1) for dy in range(-radius, radius + 1) if predicate(pixel(image, ratio, centre + QPoint(dx, dy))))


def count_in(image, ratio, rect: QRectF, predicate=is_inference) -> int:
    return sum(
        1 for x in range(int(rect.left()), int(rect.right()) + 1) for y in range(int(rect.top()), int(rect.bottom()) + 1)
        if predicate(pixel(image, ratio, QPoint(x, y)))
    )


def tool(session):
    t = editor(session).tool
    assert t is not None, "no tool is running"
    return t


def constraints_of(session, kind: str) -> list:
    return [c for c in editor(session).sketch.constraints.values() if c.type == kind]


def dwell(qtbot) -> None:
    qtbot.wait(DWELL_MS + 250)


# -- object snaps --------------------------------------------------------------------------------


def test_endpoint_marker_and_glyph_show_near_an_end_none_with_ctrl_and_the_click_joins_the_line(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-40, -15), (-10, -15)], window=window)
    key(qtbot, window, Qt.Key.Key_L)
    end = at(canvas, session, -10, -15)
    near = end + QPoint(3, -2)
    move_to(canvas, near)
    settle(qtbot, canvas)
    image, ratio = grab_canvas(window, canvas)
    snap = tool(session).snap_hit
    assert snap is not None and snap.kind == "endpoint" and snap.ref == "L1.end"
    marker = count_near(image, ratio, end, 7)
    glyph = painter(window).glyph_rect
    assert glyph is not None and glyph.center().x() > near.x() and glyph.center().y() < near.y()  # beside the cursor, above right (the value boxes are below right)
    glyph_pixels = count_in(image, ratio, glyph)
    assert marker >= 8 and glyph_pixels >= 6, (marker, glyph_pixels)
    # Ctrl held: no snap, no marker, no glyph (2.3, 14.7)
    move_to(canvas, near, modifiers=CTRL)
    settle(qtbot, canvas)
    image, ratio = grab_canvas(window, canvas)
    assert tool(session).snap_hit is None and painter(window).glyph_rect is None
    assert count_near(image, ratio, end, 7) <= 2
    # the click joins the new line's start to the end exactly, with a badge-less coincident (14.9)
    click(qtbot, canvas, near)
    click(qtbot, canvas, at(canvas, session, 15, 12))
    key(qtbot, window, Qt.Key.Key_Escape)
    sketch = editor(session).sketch
    assert sketch.entities["L2"].start == sketch.entities["L1"].end
    joint = [c for c in constraints_of(session, "coincident") if set(c.refs) == {"L1.end", "L2.start"}]
    assert len(joint) == 1 and not joint[0].badge


def test_intersection_marker_and_the_click_writes_two_coincidents(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    # crossing at (-25, -5), well away from both midpoints, (-15, 5) and (-20, -10): run 146 drew two lines whose
    # midpoints were the crossing, and on the runner's canvas a midpoint landed nearer the cursor than the crossing
    draw_lines(qtbot, canvas, session, [(-40, -20), (10, 30)], window=window)
    draw_lines(qtbot, canvas, session, [(-40, 10), (0, -30)], window=window)
    key(qtbot, window, Qt.Key.Key_L)
    crossing = at(canvas, session, -25, -5)
    move_to(canvas, crossing + QPoint(2, 3))
    settle(qtbot, canvas)
    image, ratio = grab_canvas(window, canvas)
    snap = tool(session).snap_hit
    assert snap is not None and snap.kind == "intersection"
    assert count_near(image, ratio, crossing, 7) >= 8
    click(qtbot, canvas, crossing + QPoint(2, 3))
    click(qtbot, canvas, at(canvas, session, -25, 25))
    key(qtbot, window, Qt.Key.Key_Escape)
    sketch = editor(session).sketch
    on = {tuple(c.refs) for c in constraints_of(session, "coincident")}
    assert ("L3.start", "L1") in on and ("L3.start", "L2") in on, on
    l1, l2 = sketch.entities["L1"], sketch.entities["L2"]
    start = sketch.entities["L3"].start
    for line in (l1, l2):  # on both lines as drawn (whole-pixel clicks put them a little off the nominal points)
        (x0, y0), (x1, y1) = line.start, line.end
        assert abs((x1 - x0) * (start[1] - y0) - (y1 - y0) * (start[0] - x0)) / math.dist(line.start, line.end) < 1e-6


def test_shift_over_a_line_shows_the_midpoint_marker_and_the_click_writes_midpoint_with_its_badge(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-45, -20), (-5, -20)], window=window)
    key(qtbot, window, Qt.Key.Key_L)
    quarter = at(canvas, session, -35, -20) + QPoint(0, 2)
    move_to(canvas, quarter)
    settle(qtbot, canvas)
    assert tool(session).snap_hit is None or tool(session).snap_hit.kind == "on_curve"  # without Shift: the curve, not its middle
    move_to(canvas, quarter, modifiers=SHIFT)
    settle(qtbot, canvas)
    image, ratio = grab_canvas(window, canvas)
    snap = tool(session).snap_hit
    assert snap is not None and snap.kind == "midpoint" and snap.ref == "L1"
    middle = at(canvas, session, -25, -20)
    assert count_near(image, ratio, middle, 7) >= 8  # the marker sits on the middle, away from the cursor
    assert count_in(image, ratio, painter(window).glyph_rect) >= 6
    click(qtbot, canvas, quarter, modifiers=SHIFT)
    click(qtbot, canvas, at(canvas, session, -10, 15))
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    (midpoint,) = constraints_of(session, "midpoint")
    assert set(midpoint.refs) == {"L2.start", "L1"} and midpoint.badge
    assert painter(window).badge_boxes.get(midpoint.id)


# -- tracking and the inference set ----------------------------------------------------------------


def test_a_tracking_line_from_an_endpoint_needs_the_dwell_and_a_level_click_writes_horizontal(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-40, 20), (-20, 30)], window=window)
    source = at(canvas, session, -20, 30)
    level = at(canvas, session, 25, 30) + QPoint(0, 3)
    # no dwell: passing over the end adds nothing, so a level cursor later shows no tracking line
    key(qtbot, window, Qt.Key.Key_L)
    move_to(canvas, source + QPoint(2, 1))
    move_to(canvas, at(canvas, session, 0, -20))
    click(qtbot, canvas, at(canvas, session, 0, -20))
    move_to(canvas, level)
    settle(qtbot, canvas)
    assert "L1.end" not in tool(session).inference.points
    assert tool(session).snap_hit is None
    image, ratio = grab_canvas(window, canvas)
    before = coverage(image, ratio, source, at(canvas, session, 25, 30), is_inference, samples=16)
    key(qtbot, window, Qt.Key.Key_Escape)
    # with the dwell
    key(qtbot, window, Qt.Key.Key_L)
    move_to(canvas, source + QPoint(2, 1))
    dwell(qtbot)
    assert "L1.end" in tool(session).inference.points
    move_to(canvas, at(canvas, session, 0, -20))
    click(qtbot, canvas, at(canvas, session, 0, -20))
    move_to(canvas, level)
    settle(qtbot, canvas)
    snap = tool(session).snap_hit
    assert snap is not None and snap.kind == "horizontal" and snap.refs == ("L1.end",), snap
    image, ratio = grab_canvas(window, canvas)
    after = coverage(image, ratio, source, at(canvas, session, 25, 30), is_inference, samples=16)
    glyph = count_in(image, ratio, painter(window).glyph_rect)
    assert before <= 0.1 and after >= 0.3 and glyph >= 6, (before, after, glyph)
    click(qtbot, canvas, level)
    key(qtbot, window, Qt.Key.Key_Escape)
    sketch = editor(session).sketch
    new = sketch.entities["L2"]
    assert abs(new.end[1] - sketch.entities["L1"].end[1]) < 1e-6  # level with the tracked end
    assert any(set(c.refs) == {"L1.end", "L2.end"} for c in constraints_of(session, "horizontal"))


def test_a_line_hovered_for_the_dwell_gives_the_parallel_glyph_and_constraint(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-45, -30), (-15, -15)], window=window)
    key(qtbot, window, Qt.Key.Key_L)
    move_to(canvas, at(canvas, session, -36, -25.5) + QPoint(0, 2))  # on the line, away from its ends and middle
    dwell(qtbot)
    assert "L1" in tool(session).inference.curves
    start = (5.0, 0.0)
    click(qtbot, canvas, at(canvas, session, *start))
    ux, uy = 2 / math.sqrt(5), 1 / math.sqrt(5)
    target = at(canvas, session, start[0] + 30 * ux, start[1] + 30 * uy) + QPoint(1, -2)
    move_to(canvas, target)
    settle(qtbot, canvas)
    snap = tool(session).snap_hit
    assert snap is not None and snap.kind == "parallel" and snap.refs == ("L1",), snap
    image, ratio = grab_canvas(window, canvas)
    dashed = coverage(image, ratio, at(canvas, session, *start), at(canvas, session, start[0] + 30 * ux, start[1] + 30 * uy), is_inference, samples=16)
    glyph = count_in(image, ratio, painter(window).glyph_rect)
    assert dashed >= 0.3 and glyph >= 6, (dashed, glyph)
    click(qtbot, canvas, target)
    key(qtbot, window, Qt.Key.Key_Escape)
    sketch = editor(session).sketch
    assert any(set(c.refs) == {"L2", "L1"} for c in constraints_of(session, "parallel"))
    a, b = sketch.entities["L1"], sketch.entities["L2"]
    cross = (a.end[0] - a.start[0]) * (b.end[1] - b.start[1]) - (a.end[1] - a.start[1]) * (b.end[0] - b.start[0])
    assert abs(cross) < 1e-6


def test_a_line_leaving_a_tangent_arc_along_it_shows_the_tangent_glyph_and_writes_tangent(window, canvas, session, qtbot):
    """U25: the tangent inference continuing from an arc."""
    start_sketch_on_xy(qtbot, canvas, session)
    key(qtbot, window, Qt.Key.Key_L)
    click(qtbot, canvas, at(canvas, session, -40, -20))
    click(qtbot, canvas, at(canvas, session, -10, -20))
    drag(qtbot, canvas, at(canvas, session, -10, -20), at(canvas, session, 0, -10), steps=6)  # the press-drag tangent arc
    sketch = editor(session).sketch
    assert "A1" in sketch.entities
    arc_end = sketch.entities["A1"].end
    target = at(canvas, session, arc_end[0], arc_end[1] + 25) + QPoint(3, 0)
    move_to(canvas, target)
    settle(qtbot, canvas)
    snap = tool(session).snap_hit
    assert snap is not None and snap.kind == "tangent" and snap.ref == "A1" and snap.group == "tracking", snap
    image, ratio = grab_canvas(window, canvas)
    assert count_in(image, ratio, painter(window).glyph_rect) >= 6
    click(qtbot, canvas, target)
    key(qtbot, window, Qt.Key.Key_Escape)
    assert any(set(c.refs) == {"A1", "L2"} for c in constraints_of(session, "tangent"))


def test_a_press_drag_tangent_arc_held_still_past_the_dwell_keeps_its_preview_and_places_the_arc(window, canvas, session, qtbot):
    """Session 4e step 0(b), the dwell defect in Line's press-drag tangent arc
    (5.1): the drag's moves never snap, so a dwell started on the chain end's
    endpoint snap fired during a pause with the button held and re-ran the
    move before the press: the preview went back to the chain's end, and the
    release placed a straight line instead of the arc. The preview follows
    the cursor (5.4, U15) and the release places what it shows."""
    start_sketch_on_xy(qtbot, canvas, session)
    key(qtbot, window, Qt.Key.Key_L)
    click(qtbot, canvas, at(canvas, session, -30, -10))
    end = at(canvas, session, 0, -10)
    click(qtbot, canvas, end)
    move_to(canvas, end)
    settle(qtbot, canvas)
    snap = tool(session).snap_hit
    assert snap is not None and snap.kind == "endpoint" and snap.ref == "L1.end", snap  # the snap that starts the dwell
    qtbot.mousePress(canvas, LEFT, NONE, end)
    for x, y in ((4, -9), (8, -7), (11, -4), (13, 0), (14, 4)):  # along the quarter circle about (0, 4) tangent to L1 at its end
        move_to(canvas, at(canvas, session, x, y), LEFT)
    settle(qtbot, canvas)
    arc_mid, chord_mid = (14 * math.cos(math.radians(-45)), 4 + 14 * math.sin(math.radians(-45))), (7.0, -3.0)

    def arc_drawn() -> bool:
        image, ratio = grab_canvas(window, canvas)
        return has_colour_near(image, ratio, at(canvas, session, *arc_mid), is_sketch_blue, 2) and not has_colour_near(image, ratio, at(canvas, session, *chord_mid), is_sketch_blue, 2)

    assert arc_drawn()  # the tangent arc's preview
    dwell(qtbot)  # the button held still past the dwell
    settle(qtbot, canvas)
    assert arc_drawn(), "the press-drag arc's preview left the cursor during the pause"
    qtbot.mouseRelease(canvas, LEFT, NONE, at(canvas, session, 14, 4))
    settle(qtbot, canvas)
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    sketch = editor(session).sketch
    assert sorted(e.type for e in sketch.entities.values()) == ["arc", "line"], sorted((e.id, e.type) for e in sketch.entities.values())
    assert any(set(c.refs) == {"L1", "A1"} for c in constraints_of(session, "tangent"))
    assert arc_drawn()


def _leaving(entity, role: str) -> tuple[float, float]:
    """The test's own reading of the direction leaving a curve's end, from its OCCT curve."""
    from OCP.gp import gp_Pnt2d, gp_Vec2d

    curve = spec_of(entity).curve2d(entity)
    at_role = entity.points()[role]
    ends = []
    for u, sign in ((curve.FirstParameter(), -1.0), (curve.LastParameter(), 1.0)):
        p, v = gp_Pnt2d(), gp_Vec2d()
        curve.D1(u, p, v)
        ends.append((math.dist((p.X(), p.Y()), at_role), sign * v.X() / v.Magnitude(), sign * v.Y() / v.Magnitude()))
    _gap, dx, dy = min(ends)
    return dx, dy


@pytest.mark.parametrize("kind", ["arc", "spline"])
def test_a_line_started_on_a_free_curves_end_shows_the_tangent_glyph_and_writes_tangent_none_with_ctrl(window, canvas, session, qtbot, kind):
    """U25 (9.3), the p2c4 step 2 FAIL: a line started on an existing arc's
    (or spline's) end and moved along it gets the tangent glyph, and the
    click writes Tangent with its badges; with Ctrl held, neither."""
    start_sketch_on_xy(qtbot, canvas, session)
    ed = editor(session)
    sketch = ed.sketch
    if kind == "arc":
        curve = sketch.entities[typed_arc(session, (-20.0, -15.0), 15.0, -math.pi / 2, 0.0)]
        first, last = "start", "end"
    else:
        fit = [(-45.0, -25.0), (-32.0, -12.0), (-18.0, -22.0), (-5.0, -15.0)]
        curve = sketch.entities[typed(session, "sketch.spline", {"points": [{"at": [x, y]} for x, y in fit]})["added"][0]]
        first, last = "p0", "p3"
    settle(qtbot, canvas)
    dof = ed.report.dof
    entity = ed.sketch.entities[curve.id]

    def along(role: str, mm: float) -> tuple[QPoint, tuple[float, float]]:
        (x, y), (dx, dy) = entity.points()[role], _leaving(entity, role)
        normal = QPoint(round(-dy * 3), round(dx * 3))  # 3 px off the tangent ray, inside its 6 px
        return at(canvas, session, x + dx * mm, y + dy * mm) + normal, (dx, dy)

    key(qtbot, window, Qt.Key.Key_L)
    click(qtbot, canvas, at(canvas, session, *entity.points()[last]))
    target, (dx, dy) = along(last, 25.0)
    move_to(canvas, target)
    settle(qtbot, canvas)
    snap = tool(session).snap_hit
    assert snap is not None and snap.kind == "tangent" and snap.ref == curve.id and snap.group == "tracking", snap
    image, ratio = grab_canvas(window, canvas)
    glyph = count_in(image, ratio, painter(window).glyph_rect)
    assert glyph >= 6, glyph
    click(qtbot, canvas, target)
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    (tangent,) = constraints_of(session, "tangent")
    assert set(tangent.refs) == {curve.id, "L1"}
    assert ed.report.dof == dof + 1  # the line's 4, less the joint's 2 and the Tangent's 1: the solver holds it
    line = ed.sketch.entities["L1"]
    ux, uy = line.end[0] - line.start[0], line.end[1] - line.start[1]
    assert abs(ux * dy - uy * dx) / math.hypot(ux, uy) < 1e-6 and ux * dx + uy * dy > 0
    boxes = painter(window).badge_boxes.get(tangent.id)
    image, ratio = grab_canvas(window, canvas)
    grey = [count_in(image, ratio, box, is_badge_grey) for box in boxes or []]
    assert len(grey) == 2 and min(grey) >= 6, grey
    # from the other end with Ctrl held: the same move offers the tangent without Ctrl, and nothing with it
    key(qtbot, window, Qt.Key.Key_L)
    click(qtbot, canvas, at(canvas, session, *entity.points()[first]))
    target, _direction = along(first, 25.0)
    move_to(canvas, target)
    settle(qtbot, canvas)
    snap = tool(session).snap_hit
    assert snap is not None and snap.kind == "tangent" and snap.ref == curve.id, snap
    rect = painter(window).glyph_rect
    move_to(canvas, target, modifiers=CTRL)
    settle(qtbot, canvas)
    assert tool(session).snap_hit is None and painter(window).glyph_rect is None
    image, ratio = grab_canvas(window, canvas)
    assert count_in(image, ratio, rect) <= 2
    click(qtbot, canvas, target, modifiers=CTRL)
    key(qtbot, window, Qt.Key.Key_Escape)
    assert [set(c.refs) for c in constraints_of(session, "tangent")] == [{curve.id, "L1"}]
    assert ed.report.dof == dof + 3  # the second line: 4, less its joint's 2


# -- the grid, the constraint tools, Rectangle and Circle --------------------------------------------


def test_snap_to_grid_from_the_palette_puts_clicks_on_the_grid_and_object_snaps_still_win(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    off_grid = [(-31.3, -17.2), (-12.6, 8.9)]
    draw_lines(qtbot, canvas, session, off_grid, window=window)
    first = editor(session).sketch.entities["L1"]
    step = ctl.controller(session).adaptive_spacing()
    assert any(abs(v / step - round(v / step)) > 1e-3 for v in (*first.start, *first.end))  # Snap to grid off: the clicks as they fell
    tick(qtbot, window, canvas, "snap_grid")
    assert editor(session).option("snap_grid") is True
    key(qtbot, window, Qt.Key.Key_L)
    click(qtbot, canvas, at(canvas, session, 7.3, -21.8))
    click(qtbot, canvas, at(canvas, session, 23.6, 13.1))
    key(qtbot, window, Qt.Key.Key_Escape)
    line = editor(session).sketch.entities["L2"]
    for v in (*line.start, *line.end):
        assert abs(v / step - round(v / step)) < 1e-9, (v, step)
    # an object snap comes before the grid (departure 5): a click near L1's end lands on it
    key(qtbot, window, Qt.Key.Key_L)
    click(qtbot, canvas, at(canvas, session, *first.end) + QPoint(2, 2))
    click(qtbot, canvas, at(canvas, session, 30, 30))
    key(qtbot, window, Qt.Key.Key_Escape)
    sketch = editor(session).sketch
    assert sketch.entities["L3"].start == sketch.entities["L1"].end


def test_a_constraint_tool_shows_its_pictogram_beside_the_cursor(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-40, -15), (-10, -15)], window=window)
    empty = at(canvas, session, 10, 20)
    for kind in ("parallel", "fix"):
        move_to(canvas, empty)
        settle(qtbot, canvas)
        image, ratio = grab_canvas(window, canvas)
        beside = QRectF(empty.x() + 7, empty.y() - 25, 18, 18)
        assert count_in(image, ratio, beside) <= 2  # nothing before the tool runs
        toolbar_run(qtbot, window, f"sketch.constraint.{kind}")
        settle(qtbot, canvas)
        move_to(canvas, empty)
        settle(qtbot, canvas)
        image, ratio = grab_canvas(window, canvas)
        glyph = painter(window).glyph_rect
        assert glyph is not None and glyph.intersects(beside)
        assert count_in(image, ratio, glyph) >= 6, kind
        key(qtbot, window, Qt.Key.Key_Escape)
        settle(qtbot, canvas)
        assert painter(window).glyph_rect is None


def test_rectangle_corner_and_circle_centre_use_the_finders(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-45, -25), (-25, -25)], window=window)
    key(qtbot, window, Qt.Key.Key_R)
    corner = at(canvas, session, -25, -25) + QPoint(2, -2)
    move_to(canvas, corner)
    settle(qtbot, canvas)
    image, ratio = grab_canvas(window, canvas)
    assert tool(session).snap_hit.kind == "endpoint" and count_near(image, ratio, at(canvas, session, -25, -25), 7) >= 8
    click(qtbot, canvas, corner)
    click(qtbot, canvas, at(canvas, session, -5, -5))
    key(qtbot, window, Qt.Key.Key_Escape)
    sketch = editor(session).sketch
    assert sketch.entities["L2"].start == sketch.entities["L1"].end
    key(qtbot, window, Qt.Key.Key_C)
    click(qtbot, canvas, at(canvas, session, 20, 20))
    click(qtbot, canvas, at(canvas, session, 30, 20))
    centre = at(canvas, session, 20, 20) + QPoint(2, 2)
    move_to(canvas, centre)
    settle(qtbot, canvas)
    snap = tool(session).snap_hit
    assert snap is not None and snap.kind == "concentric" and snap.ref == "C1"
    click(qtbot, canvas, centre)
    click(qtbot, canvas, at(canvas, session, 25, 20))
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    (concentric,) = constraints_of(session, "concentric")
    assert set(concentric.refs) == {"C1", "C2"}
    assert painter(window).badge_boxes.get(concentric.id)


# -- cost ---------------------------------------------------------------------------------------------


def test_the_snap_context_is_built_once_per_commit(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-40, -15), (-10, -15)], window=window)
    ed = editor(session)
    key(qtbot, window, Qt.Key.Key_L)
    before = ed.snap_context_builds
    for i in range(20):
        move_to(canvas, at(canvas, session, -30 + i, 10 + (i % 3)))
    assert ed.snap_context_builds == before + 1
    click(qtbot, canvas, at(canvas, session, 0, 0))
    click(qtbot, canvas, at(canvas, session, 20, 0))  # a commit
    for i in range(20):
        move_to(canvas, at(canvas, session, 20 + i, 10 + (i % 3)))
    assert ed.snap_context_builds == before + 2
    key(qtbot, window, Qt.Key.Key_Escape)


def typed_mix(session, count: int, seed: int = 4) -> None:
    """Spike D's random mix (``tests.unit.sketch.test_regions_curves.mixed_sketch``: the same draws in the same order),
    each piece a typed step; the axes the Ellipse command draws with each ellipse are deleted in one step at the end,
    so the sketch holds the spike's pieces and nothing else (item E5f). The time it takes is printed."""
    t0, rng, axes = time.perf_counter(), random.Random(seed), []
    for _ in range(count):
        x, y = rng.uniform(0, 400), rng.uniform(0, 300)
        roll = rng.random()
        if roll < 0.40:
            a, length = rng.uniform(0, 2 * math.pi), rng.uniform(10, 60)
            typed_line(session, (x, y), (x + length * math.cos(a), y + length * math.sin(a)))
        elif roll < 0.60:
            a0 = rng.uniform(0, 2 * math.pi)
            radius = rng.uniform(5, 30)
            typed_arc(session, (x, y), radius, a0, a0 + rng.uniform(0.5, 4.0))
        elif roll < 0.75:
            typed_circle(session, (x, y), rng.uniform(3, 25))
        elif roll < 0.90:
            a = rng.uniform(5, 30)
            b, angle = a * rng.uniform(0.3, 0.9), rng.uniform(0, math.pi)
            ends = [[x + a * math.cos(angle), y + a * math.sin(angle)], [x - b * math.sin(angle), y + b * math.cos(angle)]]
            made = typed(session, "sketch.ellipse", {"points": [{"at": [x, y]}, {"at": ends[0]}, {"at": ends[1]}]})["added"]
            axes += [eid for eid in made if editor(session).sketch.entities[eid].type != "ellipse"]
        else:
            fit = [(x + 12 * k, y + rng.uniform(-10, 10)) for k in range(5)]
            typed(session, "sketch.spline", {"points": [{"at": [px, py]} for px, py in fit]})
    if axes:
        typed(session, "edit.delete", {"items": axes})
    print(f"spike D's mix of {count} drawn by typed steps in {time.perf_counter() - t0:.1f} s")


def test_a_line_tool_move_at_400_entities_stays_within_the_spike_limits(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    typed_mix(session, 400)  # spike D's mix over 400 x 300 mm from the origin; the moves below are in its corner
    ed = editor(session)
    assert len(ed.sketch.entities) >= 400
    key(qtbot, window, Qt.Key.Key_L)
    handler = tool(session)
    times: list[float] = []
    original = handler.move
    sent = [False]  # a move this test sent that the tool has not taken yet

    def timed(event):
        t0 = time.perf_counter()
        result = original(event)
        if sent[0]:  # only the move sent: a 400 ms dwell on one curve re-runs the last move (resnap), which run 181 counted
            sent[0] = False
            times.append(time.perf_counter() - t0)
        return result

    handler.move = timed
    move_to(canvas, at(canvas, session, 2, 2))  # the first move builds the context (once per commit)
    click(qtbot, canvas, at(canvas, session, 2, 2))
    positions = [at(canvas, session, 4 + 0.7 * i, 4 + (i * 7) % 38) for i in range(60)]
    passes = []
    for _ in range(2):  # the same 60 positions twice: each position keeps its faster move (run 160)
        times.clear()
        for pos in positions:
            sent[0] = True
            move_to(canvas, pos)
        passes.append(list(times))
    assert all(len(p) == len(positions) for p in passes)
    best = [min(pair) for pair in zip(*passes)]
    software = is_software_renderer(canvas.renderer_info().get("renderer", ""))
    limit = MAX_MOVE_SOFTWARE_S if software else MAX_MOVE_HARDWARE_S
    median, worst = statistics.median(best), max(best)
    raw = max(max(p) for p in passes)
    line = (f"400 entities: Line move {median * 1000:.3f} ms median, {worst * 1000:.3f} ms worst of each position's faster pass, "
            f"{raw * 1000:.3f} ms slowest single move (limit {limit * 1000:.0f} ms, {'software' if software else 'hardware'} tier)")
    print(line)
    key(qtbot, window, Qt.Key.Key_Escape)
    assert worst <= limit, line


# -- the new entity types on screen -------------------------------------------------------------------


def test_ellipses_splines_b_splines_and_text_are_drawn_with_their_badges_and_grey_fit_points(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    ed = editor(session)
    sketch = ed.sketch
    ellipse = sketch._add(Ellipse(sketch.new_id("ellipse"), "normal", center=(-28.0, 14.0), major=14.0, minor=7.0, angle=0.3))
    spline = make_spline(sketch, [(-45, -28), (-32, -14), (-18, -30), (-4, -18)])
    bspline = sketch._add(BSpline(sketch.new_id("bspline"), "normal", poles=[(5.0, -30.0), (15.0, -10.0), (25.0, -30.0)], knots=[0.0, 1.0], mults=[3, 3], degree=2))
    text = sketch._add(Text(sketch.new_id("text"), "normal", corner=(8.0, 6.0), opposite=(40.0, 22.0), string="JJ", settings=dict(TEXT_DEFAULTS, height=12.0)))
    line = sketch.add_line((-48.0, 30.0), (-8.0, 30.0))
    tangent = sketch.add_constraint("tangent", [line.id, ellipse.id])
    ed.commit("New types")
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    sketch = ed.sketch
    for entity in (sketch.entities[ellipse.id], sketch.entities[spline.id], sketch.entities[bspline.id]):
        poly = spec_of(entity).sample(entity)
        picks = poly[1:-1:max(1, len(poly) // 16)]
        hits = sum(1 for p in picks if has_colour_near(image, ratio, at(canvas, session, *p), is_sketch_blue, 2))
        assert hits >= 0.8 * len(picks), (entity.id, hits, len(picks))
    corners = [at(canvas, session, *c) for c in sketch.entities[text.id].frame()]
    xs, ys = [c.x() for c in corners], [c.y() for c in corners]
    letters = sum(1 for x in range(min(xs), max(xs) + 1) for y in range(min(ys), max(ys) + 1) if is_sketch_blue(pixel(image, ratio, QPoint(x, y))))
    assert letters >= 40, letters
    # a spline's interior fit points are grey dots; its ends are the hollow free-end dots
    for p in sketch.entities[spline.id].fit[1:-1]:
        assert has_colour_near(image, ratio, at(canvas, session, *p), is_fit_grey, 1), p
    # the tangent's badge on the ellipse sits beside the ellipse (registry anchor), drawn in the badge grey
    boxes = painter(window).badge_boxes.get(tangent.id)
    assert boxes and len(boxes) == 2
    e = sketch.entities[ellipse.id]
    e_poly = [at(canvas, session, *p) for p in spec_of(e).sample(e)]
    near_ellipse = [b for b in boxes if min(math.dist((b.center().x(), b.center().y()), (p.x(), p.y())) for p in e_poly) < 24]
    assert near_ellipse, boxes
    assert count_in(image, ratio, near_ellipse[0], is_badge_grey) >= 6
