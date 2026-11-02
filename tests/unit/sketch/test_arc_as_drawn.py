"""Chunk 6 item X12 (decision 174, S148): every reader of an arc reads it as drawn, headless. An arc turning right
(a negative sweep, as the tangent-arc tools keep it) gives Break, Trim and its hover, Extend, Fillet, a line cut by
it, Coincident's seating of its end and its arc-angle dimension the same result as its counter-clockwise twin, and
what they leave of it keeps its way round. The Trim tool on the real window is
``tests/ui/sketch/test_sketch_chunk5_trim.py``, the Spline tool leaving such an arc's end
``tests/ui/sketch/test_sketch_chunk4_spline.py``."""

from __future__ import annotations

import math

import pytest

from jjcad.core.sketch import geometry2d as g2
from jjcad.core.sketch import modify
from jjcad.core.sketch.constraints import spec_by_type
from jjcad.core.sketch.model import Arc, Sketch
from jjcad.core.sketch.solve import solve_sketch
from tests.unit.sketch.test_constraints import make

R = 10.0
WAYS = ["counter-clockwise", "clockwise"]


def at(degrees: float) -> tuple[float, float]:
    return (R * math.cos(math.radians(degrees)), R * math.sin(math.radians(degrees)))


def add_arc(sketch: Sketch, way: str, first: float, second: float) -> Arc:
    """The arc covering ``first`` to ``second`` degrees counter-clockwise, drawn that way or turning right."""
    a0, a1 = math.radians(first), math.radians(second)
    return sketch.add_arc((0, 0), R, a1, a0) if way == "clockwise" else sketch.add_arc((0, 0), R, a0, a1)


def covers(arc: Arc) -> tuple[float, float]:
    """The degrees the drawn arc covers, counter-clockwise, the first in [0, 360)."""
    lo, hi = arc.span
    first = math.degrees(lo) % 360
    return (round(first, 3), round(first + math.degrees(hi - lo), 3))


def turns_as(arc: Arc, way: str) -> bool:
    return (arc.sweep < 0) == (way == "clockwise")


def scene(way: str) -> tuple[Sketch, str]:
    """A1 over the top from 30 to 150 degrees; L1 up the Y axis crosses it at 90; L2 at y = -5 crosses only its circle
    (at 210 and 330 degrees)."""
    s = Sketch()
    arc = add_arc(s, way, 30, 150)
    s.add_line((0, 0), (0, 20))
    s.add_line((-20, -5), (20, -5))
    return s, arc.id


@pytest.mark.parametrize("way", WAYS)
def test_break_and_trim_with_its_hover_cut_an_arc_turning_right_where_it_is_drawn(way):
    s, aid = scene(way)
    cache = g2.CrossingCache(s)
    assert modify.break_points(s, cache, aid) == [pytest.approx((0, 10))]  # L1; L2 crosses only its circle
    plan = modify.plan_trim(s, cache, aid, at(120))
    assert plan.refusal == ""
    assert covers(g2.piece(s.entities[aid], *plan.span, "?")) == (90, 150)  # Trim's hover: the piece under the cursor
    result = modify.apply_trim(s, plan)
    (kept,) = [s.entities[p] for p in result.pieces]
    assert covers(kept) == (30, 90) and turns_as(kept, way)
    s, aid = scene(way)
    result = s.split_entity(aid, modify.break_points(s, g2.CrossingCache(s), aid))
    pieces = [s.entities[p] for p in result.pieces]
    assert sorted(covers(p) for p in pieces) == [(30, 90), (90, 150)] and all(turns_as(p, way) for p in pieces)
    assert solve_sketch(s).status == "ok"


@pytest.mark.parametrize("way", WAYS)
def test_a_line_cut_by_an_arc_turning_right_is_cut_where_the_arc_is_drawn(way):
    s, aid = scene(way)
    cache = g2.CrossingCache(s)
    assert modify.break_points(s, cache, "L1") == [pytest.approx((0, 10))]  # not its circle's (0, -10)
    result = modify.apply_trim(s, modify.plan_trim(s, cache, "L1", (0, 15)))
    (kept,) = [s.entities[p] for p in result.pieces]
    assert kept.start == pytest.approx((0, 0)) and kept.end == pytest.approx((0, 10))


@pytest.mark.parametrize("way", WAYS)
@pytest.mark.parametrize(("near", "reached", "preview", "extended"), [(148, 210, (150, 210), (30, 210)), (32, 330, (330, 390), (330, 510))])
def test_extend_takes_the_end_nearer_the_cursor_of_an_arc_turning_right_round_its_circle(way, near, reached, preview, extended):
    """Either end: the one at 150 degrees runs on round to L2 at 210, the one at 30 back round to L2 at 330."""
    s, aid = scene(way)
    cache = g2.CrossingCache(s)
    plan = modify.plan_extend(s, cache, aid, at(near))
    assert plan.refusal == "" and plan.role == ("start" if (way == "clockwise") == (near > 90) else "end")
    assert plan.target.point == pytest.approx(at(reached))
    assert covers(modify.extension_piece(s.entities[aid], plan)) == preview
    s.extend_entity(aid, plan.role, plan.target.point)
    arc = s.entities[aid]
    assert covers(arc) == extended and turns_as(arc, way)


@pytest.mark.parametrize("way", WAYS)
@pytest.mark.parametrize(("pick", "rounding", "kept"), [(120, (279.594, 360.0), (99.594, 150.0)), (60, (180.0, 260.406), (30.0, 80.406))])
def test_fillet_rounds_an_arc_turning_right_and_cuts_it_back_keeping_its_way_round(way, pick, rounding, kept):
    """Either side of L1: the arc is cut back at its end at 30 degrees or at 150, whichever way it was drawn."""
    s, aid = scene(way)
    plan = modify.plan_fillet(s, aid, at(pick), "L1", (0, 15), 2.0)
    assert plan.refusal == ""
    assert covers(plan.arc) == pytest.approx(rounding, abs=1e-3)
    editor, _session = make(s)
    assert editor.fillet((aid, at(pick)), ("L1", (0, 15)), 2.0), editor.message
    arc, line = editor.sketch.entities[aid], editor.sketch.entities["L1"]
    assert covers(arc) == pytest.approx(kept, abs=1e-3) and turns_as(arc, way)
    assert line.start == pytest.approx((0, 11.8322), abs=1e-4) and line.end == pytest.approx((0, 20))
    assert editor.report.status == "ok" and editor.report.redundant == []


@pytest.mark.parametrize("way", WAYS)
def test_coincident_seats_an_arcs_end_past_a_half_turn_without_turning_it_the_other_way_round(way):
    s = Sketch()
    arc = add_arc(s, way, 0, 170)
    s.add_point(at(190))
    s.add_point((50, 50))
    editor, _session = make(s)
    moved = "start" if way == "clockwise" else "end"  # the end at 170 degrees
    assert editor.add_constraint(spec_by_type("coincident"), ["P1", f"{arc.id}.{moved}"]), editor.message
    arc = editor.sketch.entities[arc.id]
    assert covers(arc) == pytest.approx((0, 190), abs=1e-6) and turns_as(arc, way)


@pytest.mark.parametrize("way", WAYS)
def test_an_end_seated_just_past_the_other_end_of_a_nearly_whole_arc_stays_within_a_turn(way):
    """Seated as near its old angle as it can, the end at 350 degrees would go to 370, past a whole turn: it takes 10."""
    s = Sketch()
    arc = add_arc(s, way, 0, 350)
    s.add_point(at(10))
    s.add_point((50, 50))
    editor, _session = make(s)
    moved = "start" if way == "clockwise" else "end"  # the end at 350 degrees
    assert editor.add_constraint(spec_by_type("coincident"), ["P1", f"{arc.id}.{moved}"]), editor.message
    arc = editor.sketch.entities[arc.id]
    assert covers(arc) == pytest.approx((0, 10), abs=1e-6) and turns_as(arc, way)


@pytest.mark.parametrize("way", WAYS)
def test_an_arc_angle_dimension_holds_an_arc_turning_right_on_its_own_side(way):
    s = Sketch()
    arc = add_arc(s, way, 0, 100)
    s.add_constraint("fix", [f"{arc.id}.center"])
    s.add_constraint("fix", [f"{arc.id}.{'end' if way == 'clockwise' else 'start'}"])  # the end at 0 degrees
    s.add_dimension("sweep", [arc.id], 60.0)
    assert solve_sketch(s).status == "ok"
    assert covers(arc) == pytest.approx((0, 60), abs=1e-6) and turns_as(arc, way)
