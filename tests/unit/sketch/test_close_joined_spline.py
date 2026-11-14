"""Chunk 6b item F25 (decision 287, backlog P71): Close Spline on a fit-point spline whose two ends are joined (headless).

Autodesk's API, ``SketchFittedSpline.isClosed``: a spline whose "start and end points ... are merged" is "physically
closed but is not periodic"; setting the property makes it closed and periodic, and the page gives no exception for
merged ends. Before F25 the Close was refused ("Two fit points of a spline are on top of each other"): the last fit
point repeats the first. Now the joint goes, the repeated last fit point goes with its references moved to the first,
and the curve is periodic through the fit points that remain, in one undo step.
"""

from __future__ import annotations

import math

import pytest
from OCP.gp import gp_Pnt2d, gp_Vec2d

from jjcad.core.sketch import Sketch, splines
from jjcad.core.sketch.curve_types import make_spline
from jjcad.core.sketch.solve import solve_sketch
from tests.unit.sketch.test_spline_joined_ends import FIT, joined, open_editor


def coincidents(sketch: Sketch) -> list[list[str]]:
    return [list(c.refs) for c in sketch.constraints.values() if c.type == "coincident"]


def seam(spline) -> tuple[tuple[float, float], tuple[float, float], tuple[float, float]]:
    """The first fit point as the curve has it, and the curve's direction just before and just after it."""
    curve = splines.curve2d(spline.poles, spline.knots, spline.mults, spline.degree, spline.closed)
    step = (curve.LastParameter() - curve.FirstParameter()) * 1e-6
    out = []
    for u in (curve.LastParameter() - step, curve.FirstParameter() + step):
        p, d = gp_Pnt2d(), gp_Vec2d()
        curve.D1(u, p, d)
        out.append((d.X() / d.Magnitude(), d.Y() / d.Magnitude()))
    p = curve.Value(curve.FirstParameter())
    return (p.X(), p.Y()), out[0], out[1]


def test_close_spline_on_joined_ends_drops_the_joint_and_the_repeated_point_and_is_smooth_at_the_first():
    session, editor = open_editor(joined())
    before, steps = editor.feature.params, list(session.undo.labels()[0])
    was = list(editor.sketch.entities["S1"].fit)  # the two ends where the joint's solve put them
    assert len(editor.regions) == 1 and math.dist(was[0], was[4]) < 1e-9  # F17's corner profile
    assert editor.set_spline_closed("S1", True), editor.message
    spline = editor.sketch.entities["S1"]
    assert spline.closed and spline.fit == [pytest.approx(p, abs=1e-9) for p in was[:4]], spline.fit
    assert coincidents(editor.sketch) == [], "the joint between the two ends stayed"
    point, into, out = seam(spline)
    assert point == pytest.approx(was[0], abs=1e-6)
    assert into == pytest.approx(out, abs=1e-3), "the curve turns a corner at its first fit point"
    assert len(editor.regions) == 1 and editor.report.ok
    assert list(session.undo.labels()[0]) == [*steps, "Close Spline (Sketch1)"], "not one undo step"
    again = Sketch.from_params(editor.feature.params)  # what a save, a reload or a rebuild starts from
    assert solve_sketch(again).status == "ok" and again.entities["S1"].closed and len(again.entities["S1"].fit) == 4

    session.do_undo()
    assert editor.feature.params == before, "undo did not give the joined, open spline back exactly"
    assert not editor.sketch.entities["S1"].closed and coincidents(editor.sketch) == [["S1.p0", "S1.p4"]]
    session.do_redo()
    assert editor.sketch.entities["S1"].closed and len(editor.sketch.entities["S1"].fit) == 4 and coincidents(editor.sketch) == []

    # Open Spline afterwards is any closed spline's: the span back to the start goes, no joint comes back
    assert editor.set_spline_closed("S1", False)
    spline = editor.sketch.entities["S1"]
    assert not spline.closed and len(spline.fit) == 4 and coincidents(editor.sketch) == []


@pytest.mark.usefixtures("sketch_registry")
def test_the_closed_design_saves_and_opens_the_same(tmp_path):
    from jjcad.core import fileformat

    session, editor = open_editor(joined())
    assert editor.set_spline_closed("S1", True)
    loaded = fileformat.load(fileformat.save(session.document, tmp_path / "closed.jjcad"))
    feature = next(f for f in loaded.features if f.name == "Sketch1")
    assert feature.params == editor.feature.params
    assert len(loaded.sketches["Sketch1"].regions) == 1


def test_what_named_the_old_last_point_names_the_first():
    sketch = joined()
    sketch.add_line((-30.0, 5.0), (-10.0, 0.0))
    sketch.add_constraint("horizontal", ["S1.p4", "L1.end"])
    dimension = sketch.add_dimension("distance", ["L1.end", "S1.p4"], 10.0)
    assert solve_sketch(sketch).status == "ok"
    session, editor = open_editor(sketch)
    assert editor.set_spline_closed("S1", True), editor.message
    sketch = editor.sketch
    assert [c.refs for c in sketch.constraints.values() if c.type == "horizontal"] == [["S1.p0", "L1.end"]]
    assert sketch.dimensions[dimension.id].refs == ["L1.end", "S1.p0"]
    assert coincidents(sketch) == [] and editor.report.ok
    assert math.dist(sketch.point("L1.end"), sketch.point("S1.p0")) == pytest.approx(10.0, abs=1e-6)


def test_ends_joined_through_a_lines_end_count_as_joined_and_the_line_stays_on_the_first():
    sketch = Sketch()
    make_spline(sketch, FIT)
    sketch.add_line((-20.0, 15.0), (-5.0, 5.0))
    sketch.add_constraint("coincident", ["L1.end", "S1.p0"], badge=False)
    sketch.add_constraint("coincident", ["L1.end", "S1.p4"], badge=False)
    assert solve_sketch(sketch).status == "ok" and math.dist(sketch.point("S1.p0"), sketch.point("S1.p4")) < 1e-9
    session, editor = open_editor(sketch)
    assert editor.set_spline_closed("S1", True), editor.message
    spline = editor.sketch.entities["S1"]
    assert spline.closed and len(spline.fit) == 4
    assert coincidents(editor.sketch) == [["L1.end", "S1.p0"]], "the line's joint was lost or said twice"
    assert math.dist(editor.sketch.point("L1.end"), spline.fit[0]) < 1e-9


def test_ends_on_one_spot_with_no_joint_take_the_same_path():
    sketch = Sketch()
    make_spline(sketch, [*FIT[:4], FIT[0]])  # as Insert DXF makes of a closed spline that Export DXF wrote (F17)
    assert solve_sketch(sketch).status == "ok" and coincidents(sketch) == []
    session, editor = open_editor(sketch)
    assert editor.set_spline_closed("S1", True), editor.message
    spline = editor.sketch.entities["S1"]
    assert spline.closed and len(spline.fit) == 4 and spline.fit[0] == pytest.approx(FIT[0], abs=1e-9)


def test_three_fit_points_with_joined_ends_are_refused_with_the_count_and_nothing_changes():
    sketch = Sketch()
    make_spline(sketch, [(0.0, 0.0), (20.0, 10.0), (5.0, -12.0)], start_tangent=(0.0, 1.0))  # five poles: its ends can be joined (F17)
    sketch.add_constraint("coincident", ["S1.p0", "S1.p2"], badge=False)
    assert solve_sketch(sketch).status == "ok"
    session, editor = open_editor(sketch)
    before, steps = editor.feature.params, list(session.undo.labels()[0])
    assert not editor.set_spline_closed("S1", True)
    assert "at least three fit points" in editor.message and "would have 2" in editor.message, editor.message
    assert editor.feature.params == before and list(session.undo.labels()[0]) == steps
    assert not editor.sketch.entities["S1"].closed and coincidents(editor.sketch) == [["S1.p0", "S1.p2"]]


def test_a_dimension_between_the_two_ends_refuses_the_close_and_is_named():
    sketch = Sketch()
    make_spline(sketch, [*FIT[:4], FIT[0]])
    dimension = sketch.add_dimension("distance", ["S1.p0", "S1.p4"], 0.0, driven=True)
    session, editor = open_editor(sketch)
    before = editor.feature.params
    assert not editor.set_spline_closed("S1", True)
    assert dimension.id in editor.message and "between the spline's two ends" in editor.message, editor.message
    assert editor.feature.params == before and not editor.sketch.entities["S1"].closed


# -- F25's review (S181) --------------------------------------------------------------------------


def test_a_circular_pattern_centred_on_the_old_last_point_is_centred_on_the_first():
    from tests.unit.sketch.test_pattern import circ

    sketch = joined()
    sketch.add_circle((60.0, 20.0), 3.0)
    assert solve_sketch(sketch).status == "ok"
    session, editor = open_editor(sketch)
    assert editor.pattern("circular", ["C1"], circ(3, center="S1.p4")), editor.message
    assert editor.set_spline_closed("S1", True), editor.message
    link = next(c for c in editor.sketch.constraints.values() if c.type == "pattern")
    assert link.params["center"] == "S1.p0" and "S1.p4" not in link.refs, (link.params, link.refs)
    assert editor.report.ok and editor.sketch.entities["S1"].closed
    assert solve_sketch(Sketch.from_params(editor.feature.params)).status == "ok"


@pytest.mark.parametrize("side", [1, -1])
def test_an_offset_copy_of_the_joined_spline_is_closed_with_it(side):
    session, editor = open_editor(joined())
    assert editor.offset("S1", 3.0, side), editor.message
    copy = next(e for e in editor.sketch.entities.values() if e.type == "spline" and e.id != "S1")
    assert [c for c in coincidents(editor.sketch) if all(r.startswith(f"{copy.id}.") for r in c)], "the copy has no joint of its own to start with"
    assert editor.set_spline_closed("S1", True), editor.message
    sketch = editor.sketch
    copy = sketch.entities[copy.id]
    assert sketch.entities["S1"].closed and copy.closed and editor.report.ok
    assert coincidents(sketch) == [], "a joint between a closed curve's own ends was left"
    again = Sketch.from_params(editor.feature.params)  # raises on a reference to a point that is gone
    assert solve_sketch(again).status == "ok"
    session.do_undo()
    assert not editor.sketch.entities["S1"].closed and len(coincidents(editor.sketch)) == 2


def test_two_dimensions_that_come_to_say_one_thing_leave_one():
    sketch = Sketch()
    make_spline(sketch, [*FIT[:4], FIT[0]])  # ends at one place, no joint: two points until the Close
    sketch.add_line((-30.0, 0.0), (-10.0, 0.0))
    first = sketch.add_dimension("distance", ["L1.end", "S1.p0"], 10.0)
    second = sketch.add_dimension("distance", ["L1.end", "S1.p4"], 10.0)
    assert solve_sketch(sketch).status == "ok"
    session, editor = open_editor(sketch)
    assert editor.set_spline_closed("S1", True), editor.message
    assert list(editor.sketch.dimensions) == [first.id], f"{second.id} stayed beside {first.id}, saying the same thing"
    assert editor.report.ok and not editor.report.redundant and "already satisfied" not in editor.message, editor.message


def test_a_symmetric_between_the_two_ends_leaves_the_point_on_its_axis():
    from jjcad.core.sketch.curve_types import set_spline_closed

    sketch = Sketch()
    make_spline(sketch, [*FIT[:4], FIT[0]])
    sketch.add_line((0.0, -30.0), (0.0, 30.0))  # through the two ends' place
    sketch.add_constraint("symmetric", ["S1.p0", "S1.p4", "L1"])
    set_spline_closed(sketch, "S1", True)
    assert [(c.type, c.refs) for c in sketch.constraints.values()] == [("coincident", ["S1.p0", "L1"])]
    assert solve_sketch(sketch).status == "ok"


def test_a_close_the_solver_cannot_take_is_refused_in_plain_words_and_nothing_changes(monkeypatch):
    session, editor = open_editor(joined())
    before, steps = editor.feature.params, list(session.undo.labels()[0])

    def broken(label="", structural=True):
        raise RuntimeError("S1.p4 is not a point of this sketch")

    monkeypatch.setattr(editor, "commit", broken)
    assert editor.set_spline_closed("S1", True) is False
    assert "Close Spline was not done, so nothing changed" in editor.message, editor.message
    assert editor.feature.params == before and list(session.undo.labels()[0]) == steps
    assert not editor.sketch.entities["S1"].closed and coincidents(editor.sketch) == [["S1.p0", "S1.p4"]]


# -- F25's review, round two (S182) ---------------------------------------------------------------


def test_an_offset_of_the_offset_copy_is_closed_with_them():
    session, editor = open_editor(joined())
    assert editor.offset("S1", 3.0, 1), editor.message
    copy = next(e.id for e in editor.sketch.entities.values() if e.type == "spline" and e.id != "S1")
    assert editor.offset(copy, 3.0, 1), editor.message
    assert len(coincidents(editor.sketch)) == 3  # the spline's joint and each copy's own
    assert editor.set_spline_closed("S1", True), editor.message
    splines_now = [e for e in editor.sketch.entities.values() if e.type == "spline"]
    assert len(splines_now) == 3 and all(e.closed for e in splines_now) and coincidents(editor.sketch) == []
    assert solve_sketch(Sketch.from_params(editor.feature.params)).status == "ok"


@pytest.mark.parametrize("driven_first", [True, False])
def test_of_a_driven_and_a_driving_dimension_that_come_to_say_one_thing_the_driving_one_stays(driven_first):
    sketch = Sketch()
    make_spline(sketch, [*FIT[:4], FIT[0]])
    sketch.add_line((-30.0, 0.0), (-10.0, 0.0))
    a = sketch.add_dimension("distance", ["L1.end", "S1.p0"], 10.0, driven=driven_first)
    b = sketch.add_dimension("distance", ["L1.end", "S1.p4"], 10.0, driven=not driven_first)
    assert solve_sketch(sketch).status == "ok"
    session, editor = open_editor(sketch)
    assert editor.set_spline_closed("S1", True), editor.message
    driving = b.id if driven_first else a.id
    assert list(editor.sketch.dimensions) == [driving] and not editor.sketch.dimensions[driving].driven
    assert editor.report.ok and not editor.report.redundant
