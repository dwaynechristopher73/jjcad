"""The chunk 4 entity types in the sketch model (Phase 2 chunk 4 item 3):
ellipse, fit-point spline, control-point B-spline and text, through the
model, the solver, picking, messages and the OCCT edges; the composites and
the sweep dimension through ``solve_sketch``; a dimension's name. The solver
forms themselves are pinned by cases 101 to 140 (``test_solver_cases.py``).
"""

from __future__ import annotations

import math

import pytest

from jjcad.core.sketch.curve_types import make_spline
from jjcad.core.sketch.describe import Namer, describe_constraints
from jjcad.core.sketch.dimensions import check_value, measure, solver_value
from jjcad.core.sketch.entity_types import entity_spec
from jjcad.core.sketch.hittest import box_select, pick
from jjcad.core.sketch.model import BSpline, Dimension, Ellipse, Sketch, SketchError, Text
from jjcad.core.sketch.profiles import SketchPlane, build_result, origin_plane
from jjcad.core.sketch.solve import solve_sketch


def project(x, y):
    return (10.0 * x, -10.0 * y)


def ellipse_sketch() -> Sketch:
    s = Sketch()
    e = s._add(Ellipse(s.new_id("ellipse"), "normal", center=(0, 0), major=30, minor=15, angle=math.radians(30)))
    major = s.add_line(e.center, e.axis_end("major"), "construction")
    minor = s.add_line(e.center, e.axis_end("minor"), "construction")
    s.add_constraint("coincident", [f"{major.id}.start", "E1.center"], badge=False)
    s.add_constraint("coincident", [f"{minor.id}.start", "E1.center"], badge=False)
    s.add_constraint("ellipse_major", ["E1", f"{major.id}.end"])
    s.add_constraint("ellipse_minor", ["E1", f"{minor.id}.end"])
    return s


def test_ellipse_is_saved_validated_solved_and_dimensioned_by_its_half_axis_lines():
    s = ellipse_sketch()
    assert Sketch.from_params(s.to_params()).to_params() == s.to_params()
    report = solve_sketch(s)
    assert report.status == "ok" and report.dof == 5 and report.redundant == []
    s.add_dimension("distance", ["L1.start", "L1.end"], 40.0)
    s.add_dimension("angle", ["axis:x", "L1"], 30.0)  # the ellipse's angle is free until its major line's angle is set
    s.add_dimension("distance", ["L2.start", "L2.end"], 35.0)
    report = solve_sketch(s)
    e = s.entities["E1"]
    assert report.status == "ok" and report.dof == 2 and (e.major, e.minor) == pytest.approx((40.0, 35.0), abs=1e-7)
    assert e.angle == pytest.approx(math.radians(30), abs=1e-7)
    bad = s.to_params()
    bad["entities"][0]["minor"] = 50.0
    with pytest.raises(SketchError, match="E1 \\(ellipse\\) is missing or has a bad value: needs 0 < minor radius <= major radius"):
        Sketch.from_params(bad)


def test_ellipse_is_picked_on_its_edge_and_named_in_messages():
    s = ellipse_sketch()
    e = s.entities["E1"]
    edge = (e.center[0] + e.major * math.cos(e.angle + math.pi), e.center[1] + e.major * math.sin(e.angle + math.pi))  # the far end of the major axis
    assert pick(s, project(*edge), project) == "E1"
    assert Namer(s, ["E1"]).ref("E1.center") == "this ellipse's centre"
    words = describe_constraints(s, ["K3"], ["E1"])
    assert "Major axis" in words and "K3" not in words


@pytest.mark.parametrize("plane", ["XY", "XZ", "YZ"])
def test_new_curves_become_edges_whose_ends_lie_where_the_sketch_says_on_every_plane(plane):
    """``GeomAPI.To3d`` on the plane's ``gp_Pln`` must map the sketch's (x, y) to the same 3D point as ``SketchPlane.pnt``."""
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.TopoDS import TopoDS

    sketch_plane: SketchPlane = origin_plane(plane)
    s = Sketch()
    spline = make_spline(s, [(0, 0), (20, 10), (40, -5), (60, 8)])
    curve = BRepAdaptor_Curve(TopoDS.Edge_s(entity_spec("spline").make_edge(spline, sketch_plane)))
    for u, (x, y) in ((curve.FirstParameter(), spline.fit[0]), (curve.LastParameter(), spline.fit[-1])):
        assert curve.Value(u).Distance(sketch_plane.pnt(x, y)) < 1e-7
    e = Ellipse("E9", "normal", center=(5, 5), major=20, minor=8, angle=0.4)
    curve = BRepAdaptor_Curve(TopoDS.Edge_s(entity_spec("ellipse").make_edge(e, sketch_plane)))
    assert curve.Value(curve.FirstParameter()).Distance(sketch_plane.pnt(*e.axis_end("major"))) < 1e-7


def ellipse_arc_sketch() -> Sketch:
    """An elliptical arc (chunk 5 item 2) with the ellipse tool's two half-axis lines held on it."""
    s = Sketch()
    e = s.add_ellipse_arc((10, 5), 30, 15, math.radians(30), 0.4, 2.6)
    ux, uy = math.cos(e.angle), math.sin(e.angle)
    major = s.add_line(e.center, (e.center[0] + 30 * ux, e.center[1] + 30 * uy), "construction")
    minor = s.add_line(e.center, (e.center[0] - 15 * uy, e.center[1] + 15 * ux), "construction")
    s.add_constraint("coincident", [f"{major.id}.start", "EA1.center"], badge=False)
    s.add_constraint("coincident", [f"{minor.id}.start", "EA1.center"], badge=False)
    s.add_constraint("ellipse_major", ["EA1", f"{major.id}.end"])
    s.add_constraint("ellipse_minor", ["EA1", f"{minor.id}.end"])
    return s


def test_elliptical_arc_is_saved_validated_and_solves_in_place_with_its_axes_a_point_on_it_a_tangent_and_a_fix():
    """Spike G: PlaneGCS's arc of ellipse solves free without moving, 7 degrees of freedom; the wheel's
    point-on-ellipse, axis alignment and line tangent go through the hidden carrier ellipse."""
    s = ellipse_arc_sketch()
    assert Sketch.from_params(s.to_params()).to_params() == s.to_params()
    e = s.entities["EA1"]
    assert e.start == pytest.approx(e.at(0.4)) and s.point("EA1.end") == pytest.approx(e.at(2.6))
    before = s.to_params()
    report = solve_sketch(s)
    assert report.status == "ok" and report.dof == 7 and report.redundant == [] and report.conflicting == []
    def values(entity):
        return [*entity["center"], *(entity[k] for k in ("major", "minor", "angle", "start_param", "end_param"))]

    assert values(s.to_params()["entities"][0]) == pytest.approx(values(before["entities"][0]), abs=1e-9)  # nothing moved
    p = s.add_point(e.at(1.5))
    s.add_constraint("coincident", [p.id, "EA1"])
    line = s.add_line((-40, 40), (50, 40))
    s.add_constraint("tangent", [line.id, "EA1"])
    report = solve_sketch(s)
    assert report.status == "ok" and report.dof == 7 + 1 + 3 and report.redundant == []
    assert math.dist(s.point(p.id), e.at(e.parameter_of(*s.point(p.id)))) < 1e-7  # the point on the ellipse
    s.add_constraint("fix", ["EA1"])
    report = solve_sketch(s)
    assert report.status == "ok" and report.dof == 1 + 3 and report.redundant == []
    bad = s.to_params()
    bad["entities"][0]["end_param"] = bad["entities"][0]["start_param"] + 7.0
    with pytest.raises(SketchError, match="EA1 \\(ellipse_arc\\) is missing or has a bad value: needs a sweep between nothing and a full turn"):
        Sketch.from_params(bad)


def test_elliptical_arc_is_an_edge_and_closes_a_profile_with_its_chord():
    """The segment between an elliptical arc and its chord has the area ab/2 (s - sin s) for a sweep s."""
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.TopoDS import TopoDS

    from jjcad.core.sketch.regions import regions

    s = Sketch()
    e = s.add_ellipse_arc((10, 5), 30, 15, math.radians(30), 0.4, 2.6)
    s.add_line(e.end, e.start)
    s.add_constraint("coincident", ["EA1.end", "L1.start"], badge=False)
    s.add_constraint("coincident", ["L1.end", "EA1.start"], badge=False)
    plane = origin_plane("XY")
    curve = BRepAdaptor_Curve(TopoDS.Edge_s(entity_spec("ellipse_arc").make_edge(e, plane)))
    assert curve.Value(curve.FirstParameter()).Distance(plane.pnt(*e.start)) < 1e-7
    assert curve.Value(curve.LastParameter()).Distance(plane.pnt(*e.end)) < 1e-7
    found = regions(s)
    assert len(found) == 1 and found[0].area == pytest.approx(30 * 15 / 2 * (2.2 - math.sin(2.2)), rel=1e-9)
    assert s.free_endpoints() == [] and pick(s, project(*e.at(1.5)), project) == "EA1"
    assert Namer(s, ["EA1"]).ref("EA1.center") == "this elliptical arc's centre"


def test_spline_ends_drag_and_dof():
    s = Sketch()
    open_ = make_spline(s, [(0, 0), (20, 10), (40, -5), (60, 8)])
    closed = make_spline(s, [(100, 0), (130, 20), (100, 40), (70, 20)], closed=True)
    assert s.free_endpoints() == ["S1.p0", "S1.p3"]  # a closed spline has no ends
    assert s.unconstrained_dof() == (2 * 4 + 4) + (2 * 4 + 2)
    report = solve_sketch(s)
    assert report.status == "ok" and report.dof == 22
    from jjcad.core.sketch.drag import DragSession

    drag = DragSession(s, "S1", (20, 10))
    assert drag.kind == "translate" and set(drag.points) == {f"S1.p{i}" for i in range(4)}
    assert drag.move_to((25, 10)) and s.point("S1.p0") == pytest.approx((5.0, 0.0), abs=1e-6)
    assert closed.closed and entity_spec("spline").closed_of(closed) and not entity_spec("spline").closed_of(open_)
    with pytest.raises(SketchError, match="Two fit points of a spline are on top of each other"):
        make_spline(s, [(0, 0), (0, 0), (5, 5)])


def test_dragging_one_fit_point_leaves_the_others_where_they_are():
    """Spike B: with the others free they moved up to 1.8 mm; the drag holds them."""
    from jjcad.core.sketch.drag import DragSession

    s = Sketch()
    fit = [(0.0, 0.0), (20.0, 10.0), (40.0, -5.0), (60.0, 8.0), (80.0, 0.0)]
    make_spline(s, fit)
    drag = DragSession(s, "S1.p2", fit[2])
    assert drag.kind == "point" and drag.held == ["S1.p0", "S1.p1", "S1.p3", "S1.p4"]
    assert drag.move_to((40.0, 1.0))
    assert s.point("S1.p2") == pytest.approx((40.0, 1.0), abs=1e-6)
    for i in (0, 1, 3, 4):
        assert s.point(f"S1.p{i}") == pytest.approx(fit[i], abs=1e-9)


@pytest.mark.parametrize("closed", [False, True])
def test_solving_a_free_spline_moves_nothing(closed):
    """Found in item 4: a free closed spline moved by 2.56 mm on a solve (its
    curve start began at the first pole, which a closed spline does not pass)."""
    s = Sketch()
    spline = make_spline(s, [(20, 10), (40, 10), (40, 20), (20, 20)], closed=closed)
    before_fit, before_poles = list(spline.fit), list(spline.poles)
    report = solve_sketch(s)
    assert report.status == "ok" and report.dof == (10 if closed else 12)
    assert max(math.dist(a, b) for a, b in zip(before_fit, spline.fit)) < 1e-9
    assert max(math.dist(a, b) for a, b in zip(before_poles, spline.poles)) < 1e-9


def test_two_and_three_fit_points_make_a_spline_too():
    for fit in ([(0, 0), (30, 10)], [(0, 0), (15, 12), (30, 0)]):
        s = Sketch()
        make_spline(s, fit)
        report = solve_sketch(s)
        assert report.status == "ok", (fit, report.message)
        assert [c for i in range(len(fit)) for c in s.point(f"S1.p{i}")] == pytest.approx([float(c) for p in fit for c in p], abs=1e-9)  # flat: pytest 9.2 refuses nested data (run 329)


def test_a_point_on_a_spline_between_its_fit_points():
    s = Sketch()
    make_spline(s, [(0, 0), (20, 10), (40, -5), (60, 8)])
    s.add_point((30.0, 3.0))
    s.add_constraint("coincident", ["P1", "S1"])
    report = solve_sketch(s)
    assert report.status == "ok" and report.dof == 13
    curve = entity_spec("spline").curve2d(s.entities["S1"])
    from OCP.Geom2dAPI import Geom2dAPI_ProjectPointOnCurve
    from OCP.gp import gp_Pnt2d

    assert Geom2dAPI_ProjectPointOnCurve(gp_Pnt2d(*s.point("P1")), curve).LowerDistance() < 1e-7


def test_bspline_and_text_entities():
    s = Sketch()
    b = s._add(BSpline(s.new_id("bspline"), "normal", poles=[(0, 0), (10, 10), (20, 0)], knots=[0.0, 1.0], mults=[3, 3], degree=2))
    t = s._add(Text(s.new_id("text"), "normal", corner=(30, 0), opposite=(70, 10), string="JJ"))
    assert s.unconstrained_dof() == 6 + 4
    assert t.is_profile_edge and b.is_profile_edge  # text's letters bound profiles (item 4, U18)
    assert box_select(s, (project(28, 12)[0], project(28, 12)[1], project(72, -2)[0], project(72, -2)[1]), project, crossing=False) == ["T1"]
    t.settings["angle"] = math.pi / 2
    corners = t.frame()
    assert corners[0] == (30, 0) and corners[2] == (70, 10)
    report = solve_sketch(s)
    assert report.status == "ok" and report.dof == 10
    bad = s.to_params()
    bad["entities"][1]["settings"] = {"colour": "red"}
    with pytest.raises(SketchError, match="unknown text settings \\['colour'\\]"):
        Sketch.from_params(bad)


def test_polygon_composite_removed_with_a_side_frees_the_rest():
    s = Sketch()
    n = 6
    pts = [(20 * math.cos(2 * math.pi * i / n), 20 * math.sin(2 * math.pi * i / n)) for i in range(n)]
    for i in range(n):
        s.add_line(pts[i], pts[(i + 1) % n])
    for i in range(n):
        s.add_constraint("coincident", [f"L{i + 1}.end", f"L{(i + 1) % n + 1}.start"], badge=False)
    s.add_point((0.0, 0.0))
    polygon = s.add_constraint("polygon", ["P1", *[f"L{i + 1}" for i in range(n)]])
    assert solve_sketch(s).dof == 4
    assert "the Polygon constraint" in describe_constraints(s, [polygon.id], [])
    s.remove_constraint(polygon.id)  # deleting the badge (chunk 4 item 10) removes the record: the sides are free
    assert solve_sketch(s).dof == 2 * n + 2


def test_sweep_dimension_measures_checks_and_does_not_flip_on_a_big_jump():
    s = Sketch()
    a = s.add_arc((0.0, 0.0), 25.0, 0.0, math.radians(45))
    s.add_constraint("fix", ["A1.center"])
    s.add_constraint("fix", ["A1.start"])
    d = s.add_dimension("sweep", ["A1"], 45.0)
    assert measure(s, d) == pytest.approx(45.0) and d.unit == "deg" and solver_value(d) == pytest.approx(math.radians(45))
    d.value = 300.0
    report = solve_sketch(s)
    assert report.status == "ok" and math.degrees(a.sweep) == pytest.approx(300.0, abs=1e-6)
    for bad in (0.0, 360.0, -10.0):
        with pytest.raises(SketchError, match="An arc's angle must be more than 0 and less than 360 degrees"):
            check_value("sweep", bad)


def test_a_free_curved_slot_keeps_its_place_and_side_when_its_sweep_goes_from_45_to_300():
    """Chunk 4 item 10 (spike C's known issue): with nothing fixed, a 45 to 300 degree sweep change
    neither flips the slot to the complement nor moves it (the members are seated on the path first)."""
    from jjcad.plugins.sketch.slot_tools import curved_slot_outline

    s = Sketch()
    path, *members = (s.add_arc(c, r, b0, b1) for c, r, b0, b1 in curved_slot_outline((5.0, -3.0), 20.0, 0.2, 0.2 + math.radians(45), 2.0))
    s.add_constraint("slot_arc", [path.id, *(m.id for m in members)])
    d = s.add_dimension("sweep", [path.id], 45.0)
    assert solve_sketch(s).status == "ok"
    d.value = 300.0
    report = solve_sketch(s)
    assert report.status == "ok" and math.degrees(path.sweep) == pytest.approx(300.0, abs=1e-6)
    assert math.dist(path.center, (5.0, -3.0)) < 1e-6 and path.radius == pytest.approx(20.0, abs=1e-6) and path.start_angle == pytest.approx(0.2, abs=1e-9)
    outer, inner, cap0, cap1 = members
    assert outer.radius == pytest.approx(22.0, abs=1e-6) and inner.radius == pytest.approx(18.0, abs=1e-6)
    assert math.dist(cap0.center, path.start) < 1e-6 and math.dist(cap1.center, path.end) < 1e-6
    assert (outer.start_angle, outer.end_angle, inner.end_angle) == pytest.approx((path.start_angle, path.end_angle, path.end_angle), abs=1e-9)


def test_a_dimension_keeps_its_id_and_saves_its_name_only_when_renamed():
    d = Dimension("d4", "distance", ["L1.start", "L1.end"], 40.0)
    assert d.parameter_name == "d4" and "name" not in d.to_dict()
    d.name = "side"
    assert d.parameter_name == "side" and d.to_dict()["name"] == "side" and d.id == "d4"
    assert Dimension.from_dict(d.to_dict()).name == "side"


def test_build_result_names_the_new_curves():
    s = ellipse_sketch()
    make_spline(s, [(50, 0), (70, 10), (90, 0)])
    result = build_result("Sketch1", s, origin_plane("XY"), solve_sketch(s))
    assert all(name in result.names for name in ("E:Sketch1:E1", "E:Sketch1:S1", "V:Sketch1:S1.p0", "V:Sketch1:S1.p2"))
