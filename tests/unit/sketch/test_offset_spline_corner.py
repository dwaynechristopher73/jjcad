"""Chunk 6b item N29 (backlog P25, decision 213, Confirm row U107): an outward offset round a convex corner next
to a spline. The two offset curves stand apart there; each is carried on until they meet at a sharp corner, the
spline's offset straight on along its end tangent, and the copy stays one curve per source. Headless: the
corner against the hand answer, the copy against the ideal path (the equidistant curve, then the straight
tail), the link after a solve, a spline beside an arc, a closed loop, a near-hairpin corner, the offset curves'
own crossing where the carried-on curves miss, and the plain refusal when the two cannot meet. The spike's
figures (session PL23): the copy within 7.2e-4 mm of the ideal path at 96 samples."""

from __future__ import annotations

import math

import pytest
from OCP.Geom2d import Geom2d_OffsetCurve
from OCP.Geom2dAPI import Geom2dAPI_ProjectPointOnCurve
from OCP.gp import gp_Pnt2d, gp_Vec2d

from jjcad.core.sketch import Sketch
from jjcad.core.sketch import offset as off
from jjcad.core.sketch.curve_types import make_spline
from jjcad.core.sketch.entity_types import spec_of
from tests.unit.sketch.test_constraints import make

FIT_LIMIT = 1e-3  # mm: the copy against the ideal path (the spike's worst: 7.2e-4 at 96 samples)


def end_refs(entity) -> list[str]:
    return [f"{entity.id}.{role}" for role in spec_of(entity).end_roles_of(entity)]


def end_tangent(entity, at_start: bool) -> tuple[tuple[float, float], tuple[float, float]]:
    """A curve's end point and its unit direction of travel there (start to end)."""
    curve = spec_of(entity).curve2d(entity)
    p, v = gp_Pnt2d(), gp_Vec2d()
    curve.D1(curve.FirstParameter() if at_start else curve.LastParameter(), p, v)
    n = math.hypot(v.X(), v.Y())
    return (p.X(), p.Y()), (v.X() / n, v.Y() / n)


def right_of(point, direction, d: float) -> tuple[float, float]:
    return (point[0] + d * direction[1], point[1] - d * direction[0])


def cross_of_lines(p, u, q, v) -> tuple[float, float]:
    """Where the line through ``p`` along ``u`` crosses the line through ``q`` along ``v``."""
    den = u[0] * v[1] - u[1] * v[0]
    t = ((q[0] - p[0]) * v[1] - (q[1] - p[1]) * v[0]) / den
    return (p[0] + t * u[0], p[1] + t * u[1])


def to_segment(p, a, b) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.dist(p, (a[0] + t * dx, a[1] + t * dy))


def worst_from_ideal(copy, source, d: float, tails) -> float:
    """How far the copy strays from the ideal path: the source's equidistant curve at ``d`` to its right, then
    each straight tail (``tails``: the equidistant curve's end and the corner the tail runs to)."""
    curve, src = spec_of(copy).curve2d(copy), spec_of(source).curve2d(source)
    true = Geom2d_OffsetCurve(src, float(d))
    u0, u1 = curve.FirstParameter(), curve.LastParameter()
    worst = 0.0
    for k in range(2001):
        q = curve.Value(u0 + (u1 - u0) * k / 2000)
        xy = (q.X(), q.Y())
        near = [to_segment(xy, a, b) for a, b in tails]
        projection = Geom2dAPI_ProjectPointOnCurve(gp_Pnt2d(*xy), true, src.FirstParameter(), src.LastParameter())
        if projection.NbPoints():
            near.append(projection.LowerDistance())
        worst = max(worst, min(near))
    return worst


def line_then_spline():
    """East along a 40 mm line, then a spline leaving to the north: a turn to the left, so the right is the outside."""
    s = Sketch()
    s.add_line((0, 0), (40, 0))
    spline = make_spline(s, [(40, 0), (45, 15), (35, 30), (20, 35)])
    s.add_constraint("coincident", ["L1.end", end_refs(spline)[0]], badge=False)
    return s, spline.id


def copies_of(sketch):
    link = next(c for c in sketch.constraints.values() if c.type == "offset")
    sources, copies, _of = off.members(link)
    return link, [sketch.entities[c] for c in copies]


def test_an_outward_offset_round_a_line_and_spline_corner_meets_at_a_sharp_corner_on_the_splines_end_tangent():
    s, spline_id = line_then_spline()
    editor, session = make(s)
    dof = editor.report.dof
    assert editor.offset("L1", 4.0, 1), editor.message  # refused until N29: "the corner at the line and the spline does not meet"
    s = editor.sketch
    link, (line_copy, spline_copy) = copies_of(s)
    assert (line_copy.type, spline_copy.type) == ("line", "spline") and off.one_to_one(link)  # one curve per source: the tail is the spline copy's own
    start, tangent = end_tangent(s.entities[spline_id], True)
    own_end = right_of(start, tangent, 4.0)  # where the spline's equidistant curve begins
    corner = cross_of_lines(own_end, tangent, (0.0, -4.0), (1.0, 0.0))  # its end tangent carried back to the line's copy
    assert corner[0] > 40.0 and math.dist(corner, own_end) > 1.0  # the corner lies beyond the line's own end, a tail's length from the curve
    assert line_copy.start == (0.0, -4.0) and line_copy.end == pytest.approx(corner, abs=1e-9)
    assert spline_copy.fit[0] == line_copy.end and len(spline_copy.fit) == off.SAMPLES + 1  # the corner is an exact fit point
    joints = [c for c in s.constraints.values() if c.type == "coincident" and set(c.refs) == {f"{line_copy.id}.end", end_refs(spline_copy)[0]}]
    assert len(joints) == 1 and not joints[0].badge
    assert any(math.dist(p, own_end) < 1e-9 for p in spline_copy.fit)  # the curve's own end is a fit point: the tail starts exactly there
    worst = worst_from_ideal(spline_copy, s.entities[spline_id], 4.0, [(own_end, corner)])
    print(f"line and spline, 4 mm: the copy within {worst:.2e} mm of the ideal path")
    assert worst < FIT_LIMIT
    assert editor.report.status == "ok" and editor.report.dof == dof and editor.report.redundant == [] and editor.report.conflicting == []
    assert editor.message == "Offset this line's chain of 2 curves by 4 mm"
    assert len(session.pushed) == 1  # one undo step


def test_the_corner_follows_a_new_distance_and_a_moved_source():
    s, spline_id = line_then_spline()
    editor, _session = make(s)
    assert editor.offset("L1", 4.0, 1), editor.message
    dimension = next(iter(editor.sketch.dimensions.values()))
    assert editor.set_dimension_expression(dimension.id, "6"), editor.message
    s = editor.sketch
    _link, (line_copy, spline_copy) = copies_of(s)
    start, tangent = end_tangent(s.entities[spline_id], True)
    corner = cross_of_lines(right_of(start, tangent, 6.0), tangent, (0.0, -6.0), (1.0, 0.0))
    assert line_copy.end == pytest.approx(corner, abs=1e-6) and spline_copy.fit[0] == pytest.approx(corner, abs=1e-6)
    far = end_refs(s.entities[spline_id])[1]
    editor.begin_drag(far, s.entities[spline_id].points()[far.partition(".")[2]])
    editor.drag_to((18.0, 38.0))  # a move the 6 mm offset still fits (a sharper bend would cross itself and the copy would wait)
    assert editor.end_drag().status == "ok"
    s = editor.sketch
    _link, (line_copy, spline_copy) = copies_of(s)
    start, tangent = end_tangent(s.entities[spline_id], True)
    line = s.entities["L1"]
    along = ((line.end[0] - line.start[0]) / math.dist(line.start, line.end), (line.end[1] - line.start[1]) / math.dist(line.start, line.end))
    own_end = right_of(start, tangent, 6.0)
    corner = cross_of_lines(own_end, tangent, right_of(line.start, along, 6.0), along)
    assert spline_copy.fit[0] == pytest.approx(corner, abs=1e-6) and line_copy.end == pytest.approx(
        corner, abs=1e-6
    )  # re-fitted on the moved spline, the line's copy with it
    assert worst_from_ideal(spline_copy, s.entities[spline_id], 6.0, [(own_end, corner)]) < FIT_LIMIT


def test_two_splines_and_an_elliptical_arc_with_a_line_meet_the_same_way_and_the_inside_of_the_corner_is_cut_as_before():
    s = Sketch()
    first = make_spline(s, [(0, 0), (15, 8), (30, 5), (40, 0)])
    second = make_spline(s, [(40, 0), (45, 15), (35, 30), (20, 35)])
    s.add_constraint("coincident", [end_refs(first)[1], end_refs(second)[0]], badge=False)
    editor, _session = make(s)
    assert editor.offset(first.id, 4.0, 1), editor.message
    s = editor.sketch
    _link, (copy_a, copy_b) = copies_of(s)
    (end_a, dir_a), (start_b, dir_b) = end_tangent(s.entities[first.id], False), end_tangent(s.entities[second.id], True)
    own_a, own_b = right_of(end_a, dir_a, 4.0), right_of(start_b, dir_b, 4.0)
    corner = cross_of_lines(own_a, dir_a, own_b, dir_b)  # the two end tangents carried on
    assert copy_a.fit[-1] == pytest.approx(corner, abs=1e-9) and copy_b.fit[0] == copy_a.fit[-1]
    assert worst_from_ideal(copy_a, s.entities[first.id], 4.0, [(own_a, corner)]) < FIT_LIMIT
    assert worst_from_ideal(copy_b, s.entities[second.id], 4.0, [(own_b, corner)]) < FIT_LIMIT

    s = Sketch()  # an elliptical arc that ends heading up and to the left, then a line to the left: a turn to the left
    arc = s.add_ellipse_arc((0, 0), 20.0, 10.0, 0.0, 0.0, 1.0)
    end = arc.points()["end"]
    s.add_line(end, (end[0] - 30.0, end[1]))
    s.add_constraint("coincident", [f"{arc.id}.end", "L1.start"], badge=False)
    editor, _session = make(s)
    assert editor.offset(arc.id, 3.0, 1), editor.message
    s = editor.sketch
    _link, (arc_copy, line_copy) = copies_of(s)
    end, tangent = end_tangent(s.entities[arc.id], False)
    own_end = right_of(end, tangent, 3.0)
    corner = cross_of_lines(own_end, tangent, (0.0, end[1] + 3.0), (-1.0, 0.0))
    assert arc_copy.type == "spline" and arc_copy.fit[-1] == line_copy.start and line_copy.start == pytest.approx(corner, abs=1e-9)
    assert worst_from_ideal(arc_copy, s.entities[arc.id], 3.0, [(own_end, corner)]) < FIT_LIMIT

    s, spline_id = line_then_spline()  # the same corner from the inside: the two offset curves cross and are cut there, no tail
    editor, _session = make(s)
    assert editor.offset("L1", 4.0, -1), editor.message
    _link, (line_copy, spline_copy) = copies_of(editor.sketch)
    assert line_copy.end[0] < 40.0 and spline_copy.fit[0] == line_copy.end
    assert worst_from_ideal(spline_copy, editor.sketch.entities[spline_id], -4.0, []) < 1e-5


def test_an_outside_corner_whose_curves_cannot_meet_is_refused_in_plain_words_and_nothing_changes():
    """A spline arriving eastward at the origin, then an arc turning back sharply to the right (150 degrees) and
    curving left: offset to the left by 2 the arc's copy is the smaller circle, which the spline's end tangent
    passes above, and the two offset curves as drawn do not cross either."""
    s = Sketch()
    spline = make_spline(s, [(-30, 12), (-20, 14), (-10, 6), (0, 0)])
    (end, (tx, ty)) = end_tangent(spline, False)
    turn = math.radians(150.0)
    bx, by = tx * math.cos(turn) + ty * math.sin(turn), -tx * math.sin(turn) + ty * math.cos(turn)  # the arc's direction at the joint: 150 degrees to the right
    centre = (end[0] - 10.0 * by, end[1] + 10.0 * bx)  # 10 mm to the left of that direction: the arc turns left
    start_angle = math.atan2(end[1] - centre[1], end[0] - centre[0])
    arc = s.add_arc(centre, 10.0, start_angle, start_angle + math.radians(80.0))
    s.add_constraint("coincident", [end_refs(spline)[1], f"{arc.id}.start"], badge=False)
    editor, session = make(s)
    before = editor.sketch.to_params()
    assert not editor.offset(spline.id, 2.0, -1)
    assert editor.message == "The chain cannot be offset that way: the corner at the spline and the arc does not meet (offset the curve on its own)"
    assert editor.sketch.to_params() == before and session.pushed == []

    # carried on, never back: on the inside of the line-and-spline corner the spline's end tangent reaches the line's copy only behind its own end
    s, _spline_id = line_then_spline()
    line_piece, spline_piece = (off._offset_piece(p, -4.0) for p in off.pieces_of(s, off.chain_from(s, "L1")))
    assert not off._meet_outside(line_piece, spline_piece, (40.0, 0.0))
    assert spline_piece.tail_start is None and spline_piece.corner_start is None and line_piece.b == (40.0, 4.0)  # nothing moved


def turned(v, degrees: float) -> tuple[float, float]:
    """``v`` turned to the left by ``degrees`` (to the right when negative)."""
    a = math.radians(degrees)
    return (v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a))


def crossings_ahead(origin, direction, centre, radius: float) -> list[tuple[float, float]]:
    """Where the ray from ``origin`` along the unit ``direction`` crosses the circle, the nearest first."""
    ox, oy = origin[0] - centre[0], origin[1] - centre[1]
    b = ox * direction[0] + oy * direction[1]
    under = b * b - (ox * ox + oy * oy - radius * radius)
    if under < 0:
        return []  # the line passes clear of the circle
    root = math.sqrt(under)
    return [(origin[0] + s * direction[0], origin[1] + s * direction[1]) for s in sorted((-b - root, -b + root)) if s >= 0]


def spline_then_arc(turn: float, curl: int, fit=((-30, 12), (-20, 14), (-10, 6), (0, 0)), radius: float = 10.0, sweep: float = 60.0):
    """A spline, then an arc that leaves its end ``turn`` degrees to the left and curves to the left (``curl`` 1,
    joined at its start) or to the right (``curl`` -1, joined at its end, so the chain travels it clockwise)."""
    s = Sketch()
    spline = make_spline(s, list(fit))
    end, tangent = end_tangent(spline, False)
    bx, by = turned(tangent, turn)
    centre = (end[0] - curl * radius * by, end[1] + curl * radius * bx)
    at = math.atan2(end[1] - centre[1], end[0] - centre[0])
    arc = s.add_arc(centre, radius, at, at + math.radians(sweep)) if curl > 0 else s.add_arc(centre, radius, at - math.radians(sweep), at)
    s.add_constraint("coincident", [end_refs(spline)[1], f"{arc.id}.{'start' if curl > 0 else 'end'}"], badge=False)
    return s, spline.id, arc.id


def on_radius(arc, point, radius: float) -> tuple[float, float]:
    """The place on the circle of ``radius`` about the arc's centre, on the radius through ``point``."""
    (cx, cy), k = arc.center, radius / math.dist(arc.center, point)
    return (cx + k * (point[0] - cx), cy + k * (point[1] - cy))


def sweep_of(arc) -> float:
    return (arc.end_angle - arc.start_angle) % (2 * math.pi)


@pytest.mark.parametrize(
    ("turn", "curl", "side", "distance", "copy_radius", "ahead"),
    [
        (60.0, 1, 1, 4.0, 14.0, 1),  # a turn to the left, the arc curving on to the left: its copy the larger circle
        (-60.0, -1, -1, 4.0, 14.0, 1),  # the mirror of it: the arc travelled clockwise
        (-60.0, 1, -1, 2.0, 8.0, 2),  # a turn to the right, the arc curving back to the left: its copy the smaller circle, crossed twice ahead
    ],
)
def test_a_spline_then_an_arc_meet_where_the_splines_end_tangent_first_crosses_the_arcs_completed_circle(turn, curl, side, distance, copy_radius, ahead):
    s, spline_id, arc_id = spline_then_arc(turn, curl)
    editor, _session = make(s)
    assert editor.offset(spline_id, distance, side), editor.message
    s = editor.sketch
    _link, (spline_copy, arc_copy) = copies_of(s)
    source = s.entities[arc_id]
    end, tangent = end_tangent(s.entities[spline_id], False)
    own_end = right_of(end, tangent, side * distance)
    found = crossings_ahead(own_end, tangent, source.center, copy_radius)
    assert len(found) == ahead
    corner = found[0]  # the first the tail reaches, the nearest the joint
    near, far = ("start", "end") if curl > 0 else ("end", "start")
    assert arc_copy.type == "arc" and arc_copy.center == pytest.approx(source.center, abs=1e-9) and arc_copy.radius == pytest.approx(copy_radius, abs=1e-9)
    assert arc_copy.points()[near] == pytest.approx(corner, abs=1e-9)  # the arc's copy runs back round its own circle to the corner
    assert arc_copy.points()[far] == pytest.approx(
        on_radius(source, source.points()[far], copy_radius), abs=1e-9
    )  # its other end stays on the source end's radius
    assert sweep_of(source) < sweep_of(arc_copy) < sweep_of(source) + 1.0  # carried on a little, the same way round
    assert spline_copy.fit[-1] == pytest.approx(corner, abs=1e-9)
    assert worst_from_ideal(spline_copy, s.entities[spline_id], side * distance, [(own_end, corner)]) < FIT_LIMIT
    assert editor.report.status == "ok" and editor.report.redundant == [] and editor.report.conflicting == []


def test_an_arc_then_a_spline_meet_on_the_arcs_circle_carried_on_past_its_end():
    s = Sketch()
    spline = make_spline(s, [(0, 0), (10, 6), (20, 14), (30, 12)])
    start, tangent = end_tangent(spline, True)
    ax, ay = turned(tangent, -60.0)  # the arc arrives 60 degrees to the right of the way the spline leaves: a turn to the left
    centre = (start[0] - 10.0 * ay, start[1] + 10.0 * ax)
    at = math.atan2(start[1] - centre[1], start[0] - centre[0])
    arc = s.add_arc(centre, 10.0, at - math.radians(60.0), at)
    s.add_constraint("coincident", [f"{arc.id}.end", end_refs(spline)[0]], badge=False)
    editor, _session = make(s)
    assert editor.offset(arc.id, 4.0, 1), editor.message
    s = editor.sketch
    _link, (arc_copy, spline_copy) = copies_of(s)
    source = s.entities[arc.id]
    start, tangent = end_tangent(s.entities[spline.id], True)
    own_end = right_of(start, tangent, 4.0)
    (corner,) = crossings_ahead(own_end, (-tangent[0], -tangent[1]), source.center, 14.0)  # the spline's tail runs back from its start
    assert arc_copy.center == pytest.approx(source.center, abs=1e-9) and arc_copy.radius == pytest.approx(14.0, abs=1e-9)
    assert arc_copy.points()["end"] == pytest.approx(corner, abs=1e-9)
    assert arc_copy.points()["start"] == pytest.approx(on_radius(source, source.points()["start"], 14.0), abs=1e-9)
    assert sweep_of(source) < sweep_of(arc_copy) < sweep_of(source) + 1.0
    assert spline_copy.fit[0] == pytest.approx(corner, abs=1e-9)
    assert worst_from_ideal(spline_copy, s.entities[spline.id], 4.0, [(own_end, corner)]) < FIT_LIMIT


def test_a_closed_loop_of_a_line_and_a_spline_travelled_backwards_gets_a_tail_at_both_ends():
    """A seam allowance: a line and a spline over it, joined at both ends. From the line the chain travels the
    spline from its end to its start, and the outside is the right."""
    s = Sketch()
    s.add_line((0, 0), (40, 0))
    spline = make_spline(s, [(0, 0), (10, 18), (30, 18), (40, 0)])
    s.add_constraint("coincident", ["L1.end", end_refs(spline)[1]], badge=False)
    s.add_constraint("coincident", ["L1.start", end_refs(spline)[0]], badge=False)
    editor, _session = make(s)
    dof = editor.report.dof
    assert off.chain_from(editor.sketch, "L1") == off.Chain(["L1", spline.id], [False, True], True)
    assert editor.offset("L1", 3.0, 1), editor.message
    s = editor.sketch
    link, (line_copy, spline_copy) = copies_of(s)
    source = s.entities[spline.id]
    (first, first_way), (last, last_way) = end_tangent(source, True), end_tangent(source, False)
    own_first, own_last = right_of(first, first_way, -3.0), right_of(last, last_way, -3.0)  # travelled backwards, the chain's right is the spline's own left
    corner_first = cross_of_lines(own_first, first_way, (0.0, -3.0), (1.0, 0.0))
    corner_last = cross_of_lines(own_last, last_way, (0.0, -3.0), (1.0, 0.0))
    assert corner_first[0] < 0.0 and corner_last[0] > 40.0  # the line's copy runs on past both its ends
    assert line_copy.start == pytest.approx(corner_first, abs=1e-9) and line_copy.end == pytest.approx(corner_last, abs=1e-9)
    assert {spline_copy.fit[0], spline_copy.fit[-1]} == {line_copy.start, line_copy.end} and len(spline_copy.fit) == off.SAMPLES + 1
    assert worst_from_ideal(spline_copy, source, -3.0, [(own_first, corner_first), (own_last, corner_last)]) < FIT_LIMIT
    assert off.one_to_one(link) and editor.report.status == "ok" and editor.report.dof == dof and editor.report.redundant == []


def test_a_long_tail_at_a_near_hairpin_corner_stays_within_the_limit(capsys):
    """A line that turns back 176 degrees on the spline's end: the tail is 115 mm, far longer than the curve. Stepped
    evenly its 24 steps of 4.8 mm follow the curve's of 0.6 mm and the fit wanders 9.5e-3 mm; stepped from the
    curve's own spacing outwards it holds 6.0e-4 mm."""
    s = Sketch()
    spline = make_spline(s, [(-30, 12), (-20, 14), (-10, 6), (0, 0)])
    end, tangent = end_tangent(spline, False)
    way = turned(tangent, 176.0)
    s.add_line(end, (end[0] + 30.0 * way[0], end[1] + 30.0 * way[1]))
    s.add_constraint("coincident", [end_refs(spline)[1], "L1.start"], badge=False)
    chain = off.chain_from(s, spline.id)
    curve_piece, _line_piece = off.raw_offset(s, chain, off.pieces_of(s, chain), 4.0)
    tail = math.dist(curve_piece.tail_end, curve_piece.corner_end)
    copy = off._entity_of_piece(None, curve_piece)
    worst = worst_from_ideal(copy, spline, 4.0, [(curve_piece.tail_end, curve_piece.corner_end)])
    with capsys.disabled():
        print(f"a 176 degree turn, 4 mm: a tail of {tail:.1f} mm, the copy within {worst:.2e} mm of the ideal path")
    assert tail > 100.0 and len(copy.fit) == off.SAMPLES + 1 and worst < FIT_LIMIT


def test_where_the_carried_on_curves_do_not_meet_the_offset_curves_own_crossing_is_used_as_before():
    """A spline that comes round from inside the arc's circle, then the arc turning back 150 degrees to the right:
    offset to the left by 2 the spline's end tangent passes clear of the arc's copy, but the spline's own offset
    crosses that circle further back. Before N29 the two were cut there; they still are (nothing that offset
    before is refused now)."""
    s, spline_id, arc_id = spline_then_arc(-150.0, 1, fit=((5, -6), (-6, -6), (-6, -1), (0, 0)), sweep=80.0)
    editor, _session = make(s)
    assert editor.offset(spline_id, 2.0, -1), editor.message
    s = editor.sketch
    _link, (spline_copy, arc_copy) = copies_of(s)
    end, tangent = end_tangent(s.entities[spline_id], False)
    assert crossings_ahead(right_of(end, tangent, -2.0), tangent, s.entities[arc_id].center, 8.0) == []  # the tail would miss the circle
    assert math.dist(spline_copy.fit[-1], arc_copy.center) == pytest.approx(8.0, abs=1e-9) and arc_copy.points()["start"] == pytest.approx(
        spline_copy.fit[-1], abs=1e-9
    )
    assert math.dist(spline_copy.fit[-1], right_of(end, tangent, -2.0)) > 5.0  # cut well back from its own end
    assert worst_from_ideal(spline_copy, s.entities[spline_id], -2.0, []) < 1e-5  # no tail: the copy is the equidistant curve alone
