"""Phase 2 chunk 4 item 11, headless: the Fit Point Spline's model edits
and Curvature (G2) (reference 5.8, 9.2; spike B and E; departures 19 and
24 to 30).

Curvature to a line leaves the spline's end straight (curvature 0) and to
an arc bends it to the arc's own curvature on the arc's side, each taking
the tangent's degree of freedom and one more; it refuses curves that do not
meet end to end in plain English and replaces a Tangent between the same
two; Close and Open keep the fit points and their constraints; Insert Fit
Point renumbers the references to later fit points; a curvature handle
adds a pole without changing the shape and goes again with the end
direction kept; a handle drag moves its pole with every fit point held.
"""

from __future__ import annotations

import math

import pytest

from jjcad.core.sketch import splines
from jjcad.core.sketch.constraints import BUILTIN_SPECS, explain_curvature, prepare_curvature, validate_curvature
from jjcad.core.sketch.curve_types import (
    curvature_handles,
    insert_fit_point,
    make_spline,
    raise_fit_knot,
    set_curvature_handle,
    set_spline_closed,
    spline_handles,
)
from jjcad.core.sketch.drag import DragSession
from jjcad.core.sketch.entity_types import spec_of
from jjcad.core.sketch.model import Sketch, SketchError
from jjcad.core.sketch.solve import solve_sketch

FIT = [(0.0, 0.0), (10.0, 6.0), (22.0, 4.0), (30.0, 12.0)]


def curve_of(sketch, spline_id):
    e = sketch.entities[spline_id]
    return splines.curve2d(e.poles, e.knots, e.mults, e.degree, e.closed)


def end_curvature(sketch, spline_id, end: int) -> float:
    c = curve_of(sketch, spline_id)
    return splines.curvature(c, c.FirstParameter() if end == 0 else c.LastParameter())[2]


def samples(sketch, spline_id, n: int = 40) -> list[tuple[float, float]]:
    c = curve_of(sketch, spline_id)
    u0, u1 = c.FirstParameter(), c.LastParameter()
    return [(c.Value(u0 + (u1 - u0) * i / n).X(), c.Value(u0 + (u1 - u0) * i / n).Y()) for i in range(n + 1)]


def flat(points) -> list[float]:
    return [v for p in points for v in p]


def line_and_spline():
    sketch = Sketch()
    line = sketch.add_line((-30.0, 0.0), (0.0, 0.0))
    spline = make_spline(sketch, FIT)
    sketch.add_constraint("coincident", [f"{line.id}.end", f"{spline.id}.p0"], badge=False)
    return sketch, line.id, spline.id


def test_curvature_to_a_line_straightens_the_end_and_takes_two_degrees_of_freedom():
    sketch, line_id, spline_id = line_and_spline()
    before = solve_sketch(sketch)
    assert abs(end_curvature(sketch, spline_id, 0)) > 0.01
    sketch.add_constraint("curvature", [spline_id, line_id])
    report = solve_sketch(sketch)
    assert report.status == "ok" and not report.redundant and not report.conflicting
    assert report.dof == before.dof - 2  # the tangent's one and the curvature's one (spike E)
    assert end_curvature(sketch, spline_id, 0) == pytest.approx(0.0, abs=1e-9)
    e, line = sketch.entities[spline_id], sketch.entities[line_id]
    (x0, y0), (x1, y1) = line.start, line.end
    for px, py in e.poles[:3]:  # the first three poles lie on the (solved) line
        assert ((x1 - x0) * (py - y0) - (y1 - y0) * (px - x0)) / math.dist(line.start, line.end) == pytest.approx(0.0, abs=1e-9)


def test_curvature_at_the_spline_end_works_too():
    sketch = Sketch()
    spline = make_spline(sketch, [(-30.0, 20.0), (-22.0, 8.0), (-10.0, 3.0), (0.0, 0.0)])
    line = sketch.add_line((0.0, 0.0), (30.0, 0.0))
    sketch.add_constraint("coincident", [f"{line.id}.start", f"{spline.id}.p3"], badge=False)
    sketch.add_constraint("curvature", [line.id, spline.id])
    assert solve_sketch(sketch).status == "ok"
    assert end_curvature(sketch, spline.id, 1) == pytest.approx(0.0, abs=1e-8)


def test_curvature_to_an_arc_matches_its_radius_on_its_side():
    sketch = Sketch()
    arc = sketch.add_arc((0.0, 20.0), 20.0, -math.pi / 2 - 0.8, -math.pi / 2)  # ends at the origin, counter-clockwise
    spline = make_spline(sketch, [(0.0, 0.0), (10.0, 3.0), (22.0, 8.0), (30.0, 20.0)])
    sketch.add_constraint("coincident", [f"{arc.id}.end", f"{spline.id}.p0"], badge=False)
    before = solve_sketch(sketch)
    assert end_curvature(sketch, spline.id, 0) < 0  # it starts out bending away from the arc's centre
    sketch.add_constraint("curvature", [spline.id, arc.id])
    report = solve_sketch(sketch)
    assert report.status == "ok" and report.dof == before.dof - 2 and not report.redundant
    assert end_curvature(sketch, spline.id, 0) == pytest.approx(1.0 / sketch.entities[arc.id].radius, rel=1e-6)
    sketch.add_dimension("radius", [arc.id], 30.0)
    assert solve_sketch(sketch).status == "ok"
    assert end_curvature(sketch, spline.id, 0) == pytest.approx(1.0 / 30.0, rel=1e-6)


def test_curvature_refuses_curves_that_do_not_meet_end_to_end_in_plain_english():
    sketch = Sketch()
    line = sketch.add_line((-30.0, -5.0), (0.0, -5.0))
    spline = make_spline(sketch, FIT)
    circle = sketch.add_circle((50.0, 0.0), 5.0)
    assert validate_curvature(sketch, [spline.id, line.id]) is None
    assert explain_curvature(sketch, [spline.id, line.id]) == "Curvature joins the spline's end to the end of the line or arc; join them at a point first"
    assert validate_curvature(sketch, [spline.id, circle.id]) is None
    assert explain_curvature(sketch, [spline.id, circle.id]) == "Curvature joins a spline to a line or an arc; pick a spline and a line or an arc"
    closed = make_spline(sketch, [(0.0, 40.0), (10.0, 50.0), (20.0, 40.0)], closed=True)
    assert explain_curvature(sketch, [closed.id, line.id]) == "A closed spline has no end for Curvature; pick an open spline"
    sketch.add_constraint("coincident", [f"{line.id}.end", f"{spline.id}.p0"], badge=False)
    assert validate_curvature(sketch, [line.id, spline.id]) == [spline.id, line.id]


def test_curvature_replaces_a_tangent_between_the_same_two_curves():
    sketch, line_id, spline_id = line_and_spline()
    tangent = sketch.add_constraint("tangent", [line_id, spline_id])
    spec = next(s for s in BUILTIN_SPECS if s.type == "curvature")
    assert spec.prepare is prepare_curvature
    prepare_curvature(sketch, [spline_id, line_id])
    assert tangent.id not in sketch.constraints


def test_close_and_open_keep_the_fit_points_and_their_constraints():
    sketch, line_id, spline_id = line_and_spline()
    set_spline_closed(sketch, spline_id, True)
    e = sketch.entities[spline_id]
    assert e.closed and e.fit == FIT and spec_of(e).ends(e) == ()
    assert solve_sketch(sketch).status == "ok"
    assert curve_of(sketch, spline_id).IsPeriodic()
    assert any(c.refs == [f"{line_id}.end", f"{spline_id}.p0"] for c in sketch.constraints.values())
    set_spline_closed(sketch, spline_id, False)
    e = sketch.entities[spline_id]
    assert not e.closed and len(e.fit) == 4 and len(e.poles) == 6
    assert samples(sketch, spline_id)[-1] == pytest.approx(FIT[-1], abs=1e-9)  # the span back to the start is gone
    two = make_spline(sketch, [(0.0, 50.0), (10.0, 50.0)])
    with pytest.raises(SketchError, match="A closed spline needs at least three fit points"):
        set_spline_closed(sketch, two.id, True)


def test_insert_fit_point_goes_between_its_neighbours_and_renumbers_later_references():
    sketch = Sketch()
    spline = make_spline(sketch, FIT)
    point = sketch.add_point((22.0, 4.0))
    c = sketch.add_constraint("coincident", [point.id, f"{spline.id}.p2"], badge=False)
    d = sketch.add_dimension("distance", [f"{spline.id}.p0", f"{spline.id}.p3"], math.dist(FIT[0], FIT[3]))
    on_curve = samples(sketch, spline.id, 80)[10]  # inside the first span
    index = insert_fit_point(sketch, spline.id, (on_curve[0] + 0.05, on_curve[1] - 0.05))
    e = sketch.entities[spline.id]
    assert index == 1 and len(e.fit) == 5 and len(e.poles) == 7
    assert e.fit[1] == pytest.approx(on_curve, abs=0.06)
    assert c.refs == [point.id, f"{spline.id}.p3"]  # the old p2
    assert d.refs == [f"{spline.id}.p0", f"{spline.id}.p4"]
    assert solve_sketch(sketch).status == "ok"
    with pytest.raises(SketchError, match="A fit point is already there"):
        insert_fit_point(sketch, spline.id, e.fit[2])


def test_a_curvature_handle_adds_a_pole_without_changing_the_shape_and_goes_again():
    sketch = Sketch()
    spline = make_spline(sketch, FIT)
    shape = samples(sketch, spline.id)
    direction = splines.end_tangents(spline.poles)[0]
    before = solve_sketch(sketch).dof
    set_curvature_handle(sketch, spline.id, 0, True)
    e = sketch.entities[spline.id]
    assert curvature_handles(e) == (True, False) and len(e.poles) == 7
    assert flat(samples(sketch, spline.id)) == pytest.approx(flat(shape), abs=1e-9)
    assert [h[0] for h in spline_handles(e)] == ["t0", "t1", "k0"]
    assert solve_sketch(sketch).dof == before + 2
    set_curvature_handle(sketch, spline.id, 1, True)
    set_curvature_handle(sketch, spline.id, 0, False)
    e = sketch.entities[spline.id]
    assert curvature_handles(e) == (False, True) and len(e.poles) == 7
    a, b = splines.end_tangents(e.poles)[0], direction
    assert a[0] * b[1] - a[1] * b[0] == pytest.approx(0.0, abs=1e-9) and a[0] * b[0] + a[1] * b[1] > 0  # the start's direction kept


def test_dragging_a_tangent_handle_moves_its_pole_and_holds_every_fit_point():
    sketch = Sketch()
    spline = make_spline(sketch, FIT)
    pole = spline.poles[1]
    drag = DragSession(sketch, f"{spline.id}#t0", pole)
    assert drag.move_to((pole[0] + 2.0, pole[1] + 6.0))
    e = sketch.entities[spline.id]
    assert flat(e.fit) == pytest.approx(flat(FIT), abs=1e-9)
    assert e.poles[1] == pytest.approx((pole[0] + 2.0, pole[1] + 6.0), abs=1e-6)
    assert samples(sketch, spline.id)[0] == pytest.approx(FIT[0], abs=1e-9)


LOOP = [(-30.0, -15.0), (20.0, -15.0), (25.0, 15.0), (-25.0, 18.0)]


@pytest.mark.parametrize("closed, index", [(False, 1), (False, 2), (True, 2)], ids=["open-p1", "open-p2", "closed-p2"])
def test_a_fit_points_handle_raises_its_knot_without_moving_the_curve_and_a_drag_turns_it_there(closed, index):
    """Departures 25 (as changed on 2026-10-20) and 31: the handle runs through the fit point
    between the two poles it depends on; the first drag raises its knot (shape unchanged, two more
    degrees of freedom) and turns the curve at the point with every fit point held."""
    sketch = Sketch()
    fit = LOOP if closed else FIT
    spline = make_spline(sketch, fit, closed)
    shape = samples(sketch, spline.id)
    dof = solve_sketch(sketch).dof
    (name_a, p, a, _ja), (name_b, _p, b, jb) = spline_handles(spline, (index,), ends=False)
    assert (name_a, name_b) == (f"f{index}a", f"f{index}b") and p == fit[index]
    cross = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
    assert cross == pytest.approx(0.0, abs=1e-9)  # the fit point lies on the handle, between its ends
    assert 0.0 < math.dist(a, p) < math.dist(a, b)
    assert raise_fit_knot(spline, index) and not raise_fit_knot(spline, index)
    assert flat(samples(sketch, spline.id)) == pytest.approx(flat(shape), abs=1e-9)
    assert spline.poles[jb] == pytest.approx(b, abs=1e-9)
    assert solve_sketch(sketch).dof == dof + 2
    target = (b[0] - 2.0, b[1] + 5.0)
    drag = DragSession(sketch, f"{spline.id}#{name_b}", b)
    assert drag.move_to(target)
    e = sketch.entities[spline.id]
    assert flat(e.fit) == pytest.approx(flat(fit), abs=1e-9)
    c = curve_of(sketch, spline.id)
    d = c.DN(e.params[index], 1)
    aim = (target[0] - p[0], target[1] - p[1])
    assert (d.X() * aim[1] - d.Y() * aim[0]) / (math.hypot(d.X(), d.Y()) * math.hypot(*aim)) == pytest.approx(0.0, abs=1e-6)
    assert d.X() * aim[0] + d.Y() * aim[1] > 0  # the curve now leaves the point towards the dropped end


def test_a_closed_splines_first_fit_point_has_its_handle_without_a_new_knot():
    sketch = Sketch()
    spline = make_spline(sketch, LOOP, True)
    assert [h[0] for h in spline_handles(spline, (0,), ends=False)] == ["f0a", "f0b"]
    assert not raise_fit_knot(spline, 0)  # OCCT's periodic interpolation is already C1 there (session 3c spike)
    assert [h[0] for h in spline_handles(make_spline(sketch, FIT), (0, 3), ends=False)] == ["t0", "t1"]  # an open end's handle is its end handle


def test_a_spline_started_along_a_line_leaves_in_its_direction():
    sketch = Sketch()
    spline = make_spline(sketch, [(0.0, 0.0), (10.0, 10.0), (20.0, 0.0)], start_tangent=(1.0, 0.0))
    d = splines.end_tangents(spline.poles)[0]
    assert d[1] == pytest.approx(0.0, abs=1e-12) and d[0] > 0
    assert spec_of(spline).free_params_of(spline) == 2 * len(spline.poles) == 2 * 3 + 4
