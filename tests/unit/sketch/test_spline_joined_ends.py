"""Chunk 6b item F17: an open spline whose two ends are joined to each other (headless).

Autodesk's API, ``SketchFittedSpline.isClosed``: the property "can return false even in the case where the spline
is physically closed", which "can happen when the start and end points of an open curve are merged"; the curve is
then "physically closed but is not periodic and can have a discontinuity at the joint". So the joint is an ordinary
Coincident between two points, the spline stays open (a corner at the joint, never Close Spline's smooth curve) and
the sketch has a closed profile of one curve.

Before F17 such a sketch could not be rebuilt (S147 note 5): OCCT gives the closed edge one vertex for both ends and
``build_result`` named it twice, so every commit was refused by the safety net. The same fault was reached with no
constraint at all by a curve whose ends lie at one place, which is what Insert DXF makes of a closed spline that
Export DXF wrote. Measured 2026-11-12 (session PL25) before these asserts were written.
"""

from __future__ import annotations

import math

import pytest

from jjcad.core.naming import NameMap
from jjcad.core.session import Session
from jjcad.core.sketch import Sketch
from jjcad.core.sketch.constraints import spec_by_type
from jjcad.core.sketch.curve_types import make_spline
from jjcad.core.sketch.editor import SketchEditor
from jjcad.core.sketch.model import BSpline
from jjcad.core.sketch.profiles import build_result, find_loops, origin_plane, vertex_point
from jjcad.core.sketch.regions import regions
from jjcad.core.sketch.solve import solve_sketch

FIT = [(0.0, 0.0), (20.0, 10.0), (40.0, -5.0), (30.0, -20.0), (5.0, -12.0)]


def joined() -> Sketch:
    """An open spline of five fit points with a Coincident between its own two ends, solved."""
    sketch = Sketch()
    make_spline(sketch, FIT)
    sketch.add_constraint("coincident", ["S1.p0", "S1.p4"], badge=False)
    assert solve_sketch(sketch).status == "ok"
    return sketch


def open_editor(sketch: Sketch):
    from jjcad.plugins.sketch.feature import SketchFeature

    session = Session()
    feature = SketchFeature("Sketch1", sketch.to_params())
    session.document.features.append(feature)
    session.document.regenerate()
    editor = SketchEditor(session, feature)
    session.set_mode("sketch", editor)
    return session, editor


def test_a_spline_whose_ends_are_joined_rebuilds_as_a_closed_profile_of_one_curve_with_both_end_names():
    sketch = joined()
    spline = sketch.entities["S1"]
    assert not spline.closed and math.dist(spline.fit[0], spline.fit[-1]) < 1e-9  # still an open spline: its ends are one place
    assert sketch.free_endpoints() == []
    assert find_loops(sketch) == ([["S1"]], [])  # a loop of one, no open chain
    result = build_result("Sketch1", sketch, origin_plane("XY"), solve_sketch(sketch))
    assert len(result.profiles) == 1 and result.profile_loops == [["S1"]] and result.open_wires == []
    assert result.regions[0].area == pytest.approx(regions(sketch)[0].area) and result.regions[0].area > 500.0
    assert result.names.ids() == ["E:Sketch1:S1", "V:Sketch1:S1.p0"]
    assert result.profile_names.ids() == ["E:Sketch1:S1"]
    # both ends' names resolve, to the one vertex at the joint
    start, end = result.names.shape_of("V:Sketch1:S1.p0"), result.names.shape_of("V:Sketch1:S1.p4")
    assert "V:Sketch1:S1.p4" in result.names and start.IsSame(end)
    assert vertex_point(start)[:2] == pytest.approx(spline.fit[0], abs=1e-7)


def test_a_second_name_goes_only_to_a_sub_shape_that_has_one_and_never_twice():
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
    from OCP.gp import gp_Pnt

    names = NameMap()
    a, b = BRepBuilderAPI_MakeVertex(gp_Pnt(0, 0, 0)).Vertex(), BRepBuilderAPI_MakeVertex(gp_Pnt(1, 0, 0)).Vertex()
    names.assign(a, "V:S:a")
    names.alias(a, "V:S:also")
    assert names.shape_of("V:S:also").IsSame(a) and names.id_of(a) == "V:S:a" and names.ids() == ["V:S:a"] and len(names) == 1
    with pytest.raises(ValueError, match="Duplicate element id 'V:S:also'"):
        names.alias(a, "V:S:also")
    with pytest.raises(ValueError, match="no name yet"):
        names.alias(b, "V:S:b")


def test_a_curve_whose_ends_lie_at_one_place_with_no_constraint_rebuilds_too():
    """What Insert DXF makes of a closed control-point spline: one curve, its first and last poles the same place."""
    sketch = Sketch()
    sketch._add(BSpline(sketch.new_id("bspline"), "normal", poles=[(0, 0), (30, 40), (-30, 40), (0, 0)], knots=[0.0, 1.0], mults=[4, 4], degree=3))
    result = build_result("Sketch1", sketch, origin_plane("XY"), solve_sketch(sketch))
    assert len(result.profiles) == 1 and result.names.ids() == ["E:Sketch1:B1", "V:Sketch1:B1.start"] and "V:Sketch1:B1.end" in result.names


def test_a_closed_spline_written_to_dxf_and_inserted_again_rebuilds(tmp_path):
    from jjcad.core.sketch.dxf import read_dxf
    from jjcad.core.sketch.dxf_export import DxfExportOptions, write_dxf
    from jjcad.core.sketch.imported import centred_map, drawing_box, place

    sketch = Sketch()
    make_spline(sketch, [(0, 0), (30, 20), (0, 40), (-30, 20)], closed=True)
    solve_sketch(sketch)
    write_dxf(sketch, tmp_path / "closed.dxf", DxfExportOptions(version="R2010"))
    drawing = read_dxf(tmp_path / "closed.dxf")
    back = Sketch()
    place(back, drawing, centred_map(drawing_box(drawing)))
    assert [e.type for e in back.entities.values()] == ["bspline"]  # one curve whose ends are one place
    result = build_result("Sketch1", back, origin_plane("XY"), solve_sketch(back))
    assert len(result.profiles) == 1


@pytest.mark.usefixtures("sketch_registry")
def test_coincident_takes_a_splines_own_two_ends_and_the_sketch_goes_on_taking_commits():
    sketch = Sketch()
    make_spline(sketch, FIT)
    sketch.add_line((60.0, 0.0), (80.0, 0.0))
    make_spline(sketch, [(100.0, 0.0), (120.0, 10.0)])  # S2: two fit points, nothing between its ends
    co = spec_by_type("coincident")
    assert co.refs_for(sketch, ["S1.p0", "S1.p4"]) == ["S1.p0", "S1.p4"]
    assert co.refs_for(sketch, ["S1.p0", "S1.p2"]) is None  # an end and a fit point between: not the two ends
    assert co.refs_for(sketch, ["S1.p0", "S1"]) is None and co.refs_for(sketch, ["L1.start", "L1.end"]) is None
    assert co.refs_for(sketch, ["S2.p0", "S2.p1"]) is None  # it would have no length left
    # three poles joined end to end are a line run out and back, bounding nothing (measured 2026-11-12: no region): refused;
    # a spline of three clicks is one such span, the same three clicks started along a tangent have five poles
    three = make_spline(sketch, [(0.0, 50.0), (20.0, 65.0), (40.0, 50.0)])
    led = make_spline(sketch, [(0.0, 80.0), (20.0, 95.0), (40.0, 80.0)], start_tangent=(0.0, 1.0))
    quadratic = sketch._add(
        BSpline(sketch.new_id("bspline"), "normal", poles=[(60.0, 50.0), (80.0, 80.0), (100.0, 50.0)], knots=[0.0, 1.0], mults=[3, 3], degree=2)
    )
    cubic = sketch._add(
        BSpline(sketch.new_id("bspline"), "normal", poles=[(60.0, 90.0), (70.0, 120.0), (90.0, 120.0), (100.0, 90.0)], knots=[0.0, 1.0], mults=[4, 4], degree=3)
    )
    assert (len(three.poles), len(led.poles)) == (3, 5)
    assert co.refs_for(sketch, [f"{three.id}.p0", f"{three.id}.p2"]) is None and co.refs_for(sketch, [f"{quadratic.id}.start", f"{quadratic.id}.end"]) is None
    assert co.refs_for(sketch, [f"{led.id}.p0", f"{led.id}.p2"]) is not None and co.refs_for(sketch, [f"{cubic.id}.start", f"{cubic.id}.end"]) is not None
    session, editor = open_editor(sketch)
    dof = editor.report.dof
    assert editor.add_constraint(co, ["S1.p0", "S1.p4"]) and editor.message == ""
    assert editor.report.status == "ok" and editor.report.dof == dof - 2
    spline = editor.sketch.entities["S1"]
    assert math.dist(spline.fit[0], spline.fit[-1]) < 1e-9 and not spline.closed  # the two ends came together; still an open spline
    assert session.undo.labels()[0] == ["Add Coincident (Sketch1)"]
    assert len(session.document.sketches["Sketch1"].profiles) == 1
    editor.sketch.add_circle((60.0, 30.0), 5.0)
    assert editor.commit("Circle").status == "ok" and editor.message == ""  # refused by the safety net before F17
    assert len(session.document.sketches["Sketch1"].profiles) == 2
    session.undo.undo()
    session.undo.undo()
    undone = session.document.sketches["Sketch1"]
    assert not any(c.type == "coincident" for c in undone.sketch.constraints.values()) and undone.sketch.free_endpoints()[:2] == ["S1.p0", "S1.p4"]
    assert len(undone.profiles) == 0
    session.undo.redo()
    assert len(session.document.sketches["Sketch1"].profiles) == 1


@pytest.mark.usefixtures("sketch_registry")
def test_dragging_the_joint_moves_both_ends_together_and_the_other_fit_points_stay():
    session, editor = open_editor(joined())
    joint = editor.sketch.point("S1.p0")
    for item, to in (("S1.p0", (-6.0, 2.0)), ("S1.p4", (1.0, -9.0))):  # by either end's name
        editor.begin_drag(item, editor.sketch.point(item))
        assert editor.drag_to(to), f"the joint did not move when dragged by {item}"
        report = editor.end_drag()
        spline = editor.sketch.entities["S1"]
        assert report is not None and report.status == "ok"
        assert spline.fit[0] == pytest.approx(to, abs=1e-6) and spline.fit[-1] == pytest.approx(to, abs=1e-6)
        assert all(math.dist(p, q) < 1e-6 for p, q in zip(spline.fit[1:4], FIT[1:4])), spline.fit
    assert joint != pytest.approx((1.0, -9.0))
    assert len(session.document.sketches["Sketch1"].profiles) == 1


@pytest.mark.usefixtures("sketch_registry")
def test_trim_between_two_crossings_keeps_the_joint_between_the_two_pieces_left():
    session, editor = open_editor(joined())
    editor.sketch.add_line((25.0, -40.0), (25.0, 30.0))  # across the loop, off its fit points
    assert editor.commit("Line").status == "ok"
    from jjcad.core.sketch.entity_types import spec_of

    spline = editor.sketch.entities["S1"]
    far_right = max(spec_of(spline).sample(spline), key=lambda p: p[0])
    assert editor.trim([("S1", far_right)]), editor.message
    left = [e for e in editor.sketch.entities.values() if e.type == "spline"]
    assert len(left) == 2
    first, last = left
    joint = {f"{first.id}.p0", f"{last.id}.p{len(last.fit) - 1}"}
    assert any(c.type == "coincident" and set(c.refs) == joint for c in editor.sketch.constraints.values()), [
        c.refs for c in editor.sketch.constraints.values()
    ]
    assert math.dist(first.fit[0], last.fit[-1]) < 1e-9 and "already satisfied" not in editor.message
    # the two pieces and the line bound the part of the loop that is left
    assert [sorted(set(r.entity_ids)) for r in session.document.sketches["Sketch1"].regions] == [sorted(["L1", first.id, last.id])]


@pytest.mark.usefixtures("sketch_registry")
def test_offset_goes_round_the_joint_on_both_sides_as_a_closed_copy():
    session, editor = open_editor(joined())
    chain = editor.offset_chain("S1")
    assert chain.ids == ["S1"] and chain.closed
    source = regions(editor.sketch)[0].area
    assert editor.offset("S1", 3.0, 1), editor.message  # refused before F17: "the corner ... does not meet"
    assert editor.offset("S1", 3.0, -1), editor.message
    areas = sorted(r.area for r in session.document.sketches["Sketch1"].regions)
    assert len(areas) == 3 and areas[0] < source - 100.0 and areas[1] == pytest.approx(source) and areas[2] > source + 100.0, (source, areas)
    assert sum(c.type == "offset" for c in editor.sketch.constraints.values()) == 2
    # each copy is joined at its own corner as the source is: no free ends, and a closed chain to offset again
    copies = [e.id for e in editor.sketch.entities.values() if e.type == "spline" and e.id != "S1"]
    assert len(copies) == 2 and editor.sketch.free_endpoints() == [], editor.sketch.free_endpoints()
    assert all(editor.offset_chain(copy).closed for copy in copies)
    assert editor.report.status == "ok" and editor.report.redundant == [] and editor.report.conflicting == []


def test_both_ends_joined_to_one_other_point_rebuild_as_a_closed_profile_too():
    """The way the Coincident tool always had to this state: each end onto the same third point (the review's note)."""
    sketch = Sketch()
    make_spline(sketch, FIT)
    point = sketch.add_point((2.0, -6.0))
    sketch.add_constraint("coincident", ["S1.p0", point.id], badge=False)
    sketch.add_constraint("coincident", ["S1.p4", point.id], badge=False)
    report = solve_sketch(sketch)
    assert report.status == "ok" and find_loops(sketch) == ([["S1"]], [])
    result = build_result("Sketch1", sketch, origin_plane("XY"), report)
    assert len(result.profiles) == 1 and "V:Sketch1:S1.p4" in result.names


@pytest.mark.usefixtures("sketch_registry")
def test_mirror_and_a_pattern_copy_the_joined_spline_as_closed_profiles():
    from tests.unit.sketch.test_pattern import rect

    sketch = joined()
    sketch.add_line((60.0, -40.0), (60.0, 40.0))  # L1, the mirror line
    session, editor = open_editor(sketch)
    assert editor.mirror(["S1"], "L1"), editor.message
    assert editor.report.status == "ok" and editor.report.redundant == [] and editor.report.conflicting == []
    assert len(session.document.sketches["Sketch1"].profiles) == 2 and editor.sketch.free_endpoints() == ["L1.start", "L1.end"]
    assert editor.pattern("rectangular", ["S1"], rect(2, 1, 150.0)), editor.message  # one copy, 150 mm to the right
    assert editor.report.status == "ok" and editor.report.redundant == [] and editor.report.conflicting == []
    assert len(session.document.sketches["Sketch1"].profiles) == 3 and editor.sketch.free_endpoints() == ["L1.start", "L1.end"]
