"""Chunk 2: the constraint tools' rules and refusals (headless, reference
9.1 to 9.3, 14.10, 14.11): what each tool accepts, the nearer axis,
Equal copying the first pick's size, Coincident moving the second pick
onto the first, Fix toggling to UnFix, Delete Coincident on a joint, a
conflicting constraint refused with the culprits named, a redundant one
refused with the approved wording, and the marking menu's list showing
only the constraints valid for the selection."""

from __future__ import annotations

import math

import pytest

from jjcad.core.sketch import Sketch
from jjcad.core.sketch.constraints import BUILTIN_SPECS, kind_of, nearer_axis, spec_by_type
from jjcad.core.sketch.editor import SketchEditor
from jjcad.core.sketch.hittest import pick_kinds
from jjcad.core.sketch.model import ORIGIN, SketchError
from jjcad.core.sketch.solve import solve_sketch
from tests.unit.sketch.conftest import rectangle
from tests.unit.sketch.test_selection import FakeSession, project


def make(sketch: Sketch):
    from jjcad.plugins.sketch.feature import SketchFeature

    solve_sketch(sketch)
    session = FakeSession()
    feature = SketchFeature("Sketch1", sketch.to_params())
    session.document.features.append(feature)
    editor = SketchEditor(session, feature)
    session.active_sketch = editor
    session.mode = "sketch"
    return editor, session


def zigzag_and_circle() -> Sketch:
    sketch = Sketch()
    sketch.add_line((-50, -10), (-30, 8))
    sketch.add_line((-30, 8), (-10, -12))
    sketch.add_constraint("coincident", ["L1.end", "L2.start"], badge=False)
    sketch.add_line((20, -20), (22, 10))
    sketch.add_circle((40, 0), 6)
    sketch.add_arc((60, 0), 5, 0.0, math.pi)
    return sketch


def two_slanted_lines() -> Sketch:
    sketch = Sketch()
    sketch.add_line((0, 0), (40, 3))
    sketch.add_line((50, 7), (80, 12))
    return sketch


def test_specs_accept_the_kinds_of_the_reference_table():
    sketch = zigzag_and_circle()
    assert [s.type for s in BUILTIN_SPECS] == ["horizontal_vertical", "coincident", "tangent", "equal", "parallel", "perpendicular", "fix", "midpoint", "concentric", "collinear", "curvature", "symmetric"]  # Curvature in chunk 4 item 11
    hv, co, ta, eq, pa, pe, fx, mi, cc, cl, _cu, sy = BUILTIN_SPECS
    assert hv.refs_for(sketch, ["L1"]) == ["L1"] and hv.picks == 2 and hv.fewest == 1  # a line alone applies after one pick
    assert hv.refs_for(sketch, ["L1.start"]) is None  # one point waits for the second
    assert hv.refs_for(sketch, ["L1.start", "L3.end"]) == ["L1.start", "L3.end"]
    assert hv.refs_for(sketch, ["L1.start", "L1.end"]) is None  # two points of one line
    assert co.refs_for(sketch, ["L1.start", "C1.center"]) == ["L1.start", "C1.center"]
    assert co.refs_for(sketch, ["L3", "L1.start"]) == ["L1.start", "L3"]  # point first
    assert co.refs_for(sketch, ["L3", "L1"]) is None and co.refs_for(sketch, ["L1.start", "L1"]) is None
    assert ta.refs_for(sketch, ["L3", "C1"]) == ["L3", "C1"] and ta.refs_for(sketch, ["L1", "L2"]) is None
    assert eq.refs_for(sketch, ["L1", "L3"]) == ["L1", "L3"] and eq.refs_for(sketch, ["C1", "A1"]) == ["C1", "A1"] and eq.refs_for(sketch, ["L1", "C1"]) is None
    assert pa.refs_for(sketch, ["L1", "L3"]) == ["L1", "L3"] and pa.refs_for(sketch, ["L1", "C1"]) is None
    assert pe.refs_for(sketch, ["L1", "L3"]) == ["L1", "L3"]
    assert fx.refs_for(sketch, ["C1"]) == ["C1"] and fx.refs_for(sketch, ["L2.end"]) == ["L2.end"]
    assert mi.refs_for(sketch, ["L3", "C1.center"]) == ["C1.center", "L3"] and mi.refs_for(sketch, ["L3.start", "L3"]) is None
    assert mi.refs_for(sketch, ["A1", "L1.start"]) == ["L1.start", "A1"] and mi.refs_for(sketch, ["C1", "L1.start"]) is None  # an arc (N19), not a circle
    assert cc.refs_for(sketch, ["C1", "A1"]) == ["C1", "A1"] and cc.refs_for(sketch, ["C1", "L1"]) is None
    assert cl.refs_for(sketch, ["L1", "L3"]) == ["L1", "L3"]
    assert sy.refs_for(sketch, ["L1.start", "L2.end", "L3"]) == ["L1.start", "L2.end", "L3"]
    assert sy.refs_for(sketch, ["L1", "L2", "L3"]) == ["L1", "L2", "L3"] and sy.refs_for(sketch, ["L1", "L3", "L3"]) is None
    assert sy.refs_for(sketch, ["C1", "A1", "L3"]) is None  # a circle and an arc do not mirror onto each other
    assert kind_of(sketch, "L1.end") == "point" and kind_of(sketch, "A1") == "arc" and kind_of(sketch, "K1") is None


def test_pick_kinds_filters_to_what_the_step_accepts():
    sketch = zigzag_and_circle()
    end = project(-50, -10)
    assert pick_kinds(sketch, end, project, ("point", "line")) == "L1.start"
    assert pick_kinds(sketch, end, project, ("line",)) == "L1"  # Parallel near an endpoint takes the line
    assert pick_kinds(sketch, project(46, 0), project, ("line",)) is None
    assert pick_kinds(sketch, project(46, 0), project, ("circle", "arc")) == "C1"


def test_nearer_axis_for_a_line_and_for_two_points():
    sketch = zigzag_and_circle()
    assert nearer_axis(sketch, ["L1"]) == "horizontal"  # 20 across, 18 up
    assert nearer_axis(sketch, ["L3"]) == "vertical"
    assert nearer_axis(sketch, ["L1.start", "L3.end"]) == "horizontal"


def test_horizontal_vertical_applies_the_nearer_axis_and_commits_once():
    editor, session = make(zigzag_and_circle())
    hv = spec_by_type("horizontal_vertical")
    assert editor.add_constraint(hv, ["L1"]) and editor.message == ""
    line = editor.sketch.entities["L1"]
    assert line.start[1] == pytest.approx(line.end[1]) and editor.sketch.constraints["K2"].type == "horizontal"
    assert len(session.pushed) == 1 and session.pushed[0].label == "Add Horizontal (Sketch1)"
    assert editor.add_constraint(hv, ["L3"])
    line = editor.sketch.entities["L3"]
    assert line.start[0] == pytest.approx(line.end[0]) and editor.sketch.constraints["K3"].type == "vertical"
    assert editor.add_constraint(hv, ["L1.start", "C1.center"])
    assert editor.sketch.point("L1.start")[1] == pytest.approx(editor.sketch.point("C1.center")[1])


def test_equal_copies_the_first_pick_and_coincident_moves_the_second_pick():
    editor, _session = make(zigzag_and_circle())

    def length(line_id: str) -> float:
        line = editor.sketch.entities[line_id]
        return math.dist(line.start, line.end)

    first_length = length("L1")
    assert editor.add_constraint(spec_by_type("equal"), ["L1", "L3"]), editor.message
    assert length("L3") == pytest.approx(first_length, abs=1e-7)
    assert length("L1") == pytest.approx(first_length, abs=1e-7)
    assert editor.sketch.entities["L3"].start == pytest.approx((20, -20), abs=1e-7)  # the second kept its start
    corner = editor.sketch.point("L3.start")
    assert editor.add_constraint(spec_by_type("coincident"), ["L3.start", "C1.center"])
    assert editor.sketch.point("C1.center") == pytest.approx(corner, abs=1e-7)  # the circle jumped to the corner
    assert editor.sketch.point("L3.start") == pytest.approx(corner, abs=1e-7)
    assert editor.sketch.constraints["K3"].badge is False  # point to point: no badge (14.9)
    assert editor.add_constraint(spec_by_type("equal"), ["C1", "A1"])
    assert editor.sketch.entities["A1"].radius == pytest.approx(6)


def test_midpoint_on_an_arc_shifts_the_arc_onto_the_origin_which_does_not_move():
    """Chunk 6b item N19 (9.2): the sketch origin as the point, the arc is moved so its middle (half way round its sweep)
    lies on the origin, its size and sweep kept, as a line is shifted onto it."""
    editor, _session = make(zigzag_and_circle())
    assert editor.add_constraint(spec_by_type("midpoint"), [ORIGIN, "A1"]), editor.message
    arc = editor.sketch.entities["A1"]
    middle = (arc.start_angle + arc.end_angle) / 2
    assert (arc.center[0] + arc.radius * math.cos(middle), arc.center[1] + arc.radius * math.sin(middle)) == pytest.approx((0, 0), abs=1e-7)
    assert arc.radius == pytest.approx(5) and arc.end_angle - arc.start_angle == pytest.approx(math.pi)
    assert editor.report.status == "ok" and not editor.report.redundant, editor.report


def test_midpoint_on_a_point_already_on_the_arc_takes_its_point_on_curve_coincident_s_place():
    """N19's review, major 2: a point held on an arc by a point-on-curve coincident (N16's press-drag from an arc, a line
    end clicked onto it) takes the Midpoint: the Midpoint holds it on the arc, so the coincident goes (as Curvature takes
    a Tangent's place), where the Midpoint was refused as already satisfied."""
    editor, _session = make(zigzag_and_circle())
    assert editor.add_constraint(spec_by_type("coincident"), ["L3.start", "A1"]), editor.message
    assert editor.add_constraint(spec_by_type("midpoint"), ["L3.start", "A1"]), editor.message
    sketch = editor.sketch
    arc = sketch.entities["A1"]
    middle = (arc.start_angle + arc.end_angle) / 2
    assert sketch.point("L3.start") == pytest.approx((arc.center[0] + arc.radius * math.cos(middle), arc.center[1] + arc.radius * math.sin(middle)), abs=1e-7)
    assert not [c for c in sketch.constraints.values() if c.type == "coincident" and set(c.refs) == {"L3.start", "A1"}]
    assert [c for c in sketch.constraints.values() if c.type == "midpoint" and c.refs == ["L3.start", "A1"]]
    assert editor.report.status == "ok" and not editor.report.redundant and not editor.report.partially_redundant, editor.report


def test_fix_turns_into_unfix_on_fixed_geometry():
    editor, session = make(zigzag_and_circle())
    fix = spec_by_type("fix")
    assert editor.add_constraint(fix, ["C1"]) and editor.fix_on("C1") == "K2"
    assert editor.report.constrained["C1"] is True and session.pushed[-1].label == "Fix (Sketch1)"
    assert editor.add_constraint(fix, ["C1"]) and editor.fix_on("C1") is None
    assert session.pushed[-1].label == "UnFix (Sketch1)" and editor.report.constrained["C1"] is False


def test_conflicting_constraint_is_refused_naming_the_culprits_and_nothing_is_added():
    editor, session = make(zigzag_and_circle())
    fix = spec_by_type("fix")
    editor.add_constraint(fix, ["L1.start"])
    editor.add_constraint(fix, ["L1.end"])
    before = editor.sketch.to_params()
    pushed = len(session.pushed)
    assert editor.add_constraint(spec_by_type("horizontal_vertical"), ["L1.start", "L1.end"]) is False
    assert editor.message == "Horizontal cannot be added: it conflicts with the Fix constraints on this line's two ends", editor.message  # in words, never K2 and K3 (item 5)
    assert editor.sketch.to_params() == before and len(session.pushed) == pushed
    # a collapse (parallel plus perpendicular) is a conflict too
    editor.add_constraint(spec_by_type("parallel"), ["L1", "L3"])
    pushed = len(session.pushed)
    assert editor.add_constraint(spec_by_type("perpendicular"), ["L1", "L3"]) is False
    assert "Perpendicular cannot be added" in editor.message and len(session.pushed) == pushed


def test_redundant_constraint_is_refused_with_the_approved_wording():
    editor, session = make(zigzag_and_circle())
    hv = spec_by_type("horizontal_vertical")
    assert editor.add_constraint(hv, ["L1"])
    pushed = len(session.pushed)
    before = editor.sketch.to_params()
    assert editor.add_constraint(hv, ["L1"]) is False
    assert editor.message == "Already satisfied by the existing constraints (the Horizontal constraint on this line), so nothing was added"  # item E9 names them
    assert editor.sketch.to_params() == before and len(session.pushed) == pushed
    # collinear twice, which only shows at the solution (two roughly parallel free lines)
    editor, _session = make(two_slanted_lines())
    assert editor.add_constraint(spec_by_type("collinear"), ["L1", "L2"]), editor.message
    assert editor.add_constraint(spec_by_type("collinear"), ["L1", "L2"]) is False
    assert editor.message == SketchEditor.REDUNDANT_NAMED.format(names="the Collinear constraint between the first line and the second line"), editor.message
    assert editor.add_constraint(spec_by_type("parallel"), ["L1", "L2"]) is False  # parallel on collinear lines too
    assert editor.message == SketchEditor.REDUNDANT_NAMED.format(names="the Collinear constraint between the first line and the second line"), editor.message


def test_symmetric_on_a_v_whose_apex_lies_on_the_centreline_is_accepted():
    """Fault 4's cause (session 7c, decision 51) in chunk 2's tool: two lines drawn as a V about a centreline, their
    ends meeting on it, unjoined; PlaneGCS's pair symmetry is degenerate for the apex pair, which mirrors onto itself,
    so Symmetric was refused as "the sketch cannot be solved with it". Held by the form for a pair on the line, the
    two lines' four equations take four freedoms. (Joined at the apex: the next test, chunk 6b item N23.)"""
    sketch = Sketch()
    sketch.add_line((0.0, -20.0), (0.0, 20.0), linetype="construction")  # L1
    sketch.add_line((0.0, 10.0), (-10.0, 0.0))  # L2
    sketch.add_line((0.0, 10.0), (10.0, 0.0))  # L3, its start on L2's, on the line
    editor, session = make(sketch)
    before, pushed = editor.report.dof, len(session.pushed)
    assert editor.add_constraint(spec_by_type("symmetric"), ["L2", "L3", "L1"]), editor.message
    assert editor.report.status == "ok" and editor.report.dof == before - 4 and not editor.report.redundant and len(session.pushed) == pushed + 1



@pytest.mark.parametrize(
    ("order", "apex_on_line"),
    [(("L2", "L3"), False), (("L3", "L2"), False), (("L2", "L3"), True)],
    ids=["left first", "right first", "apex clicked onto the line"],
)
def test_symmetric_on_a_v_joined_at_its_apex_on_the_centreline_is_accepted_and_mirrors_the_open_ends(order, apex_on_line):
    """Chunk 6b item N23 (backlog P27, Confirm row U73, chunk 5 decision 58): two lines joined at a point on the line
    of symmetry take Symmetric about it, and the open ends snap to mirror each other. The joint and the apex pair's
    mirroring overlapped (refused as already satisfied); a point joined to its own mirror image lies on the axis, so
    while the Symmetry exists the joint is held in the solver by that point on the axis, the rule Mirror uses for a
    joint the Symmetry implies (KB A18), and the model keeps the joint: deleting the Symmetry leaves the V joined."""
    sketch = Sketch()
    sketch.add_line((0.0, -20.0), (0.0, 20.0), linetype="construction")  # L1, the centreline
    sketch.add_constraint("fix", ["L1"])
    sketch.add_line((0.0, 10.0), (-10.0, 0.0))  # L2
    sketch.add_line((0.0, 10.0), (12.0, 3.0))  # L3, joined to L2 at the apex on the centreline; its open end not mirrored
    sketch.add_constraint("coincident", ["L2.start", "L3.start"], badge=False)
    if apex_on_line:  # the apex clicked onto the centreline as the V was drawn: a point-on-line coincident holds it there already
        sketch.add_constraint("coincident", ["L2.start", "L1"])
    editor, session = make(sketch)
    before, pushed = editor.report.dof, len(session.pushed)
    assert editor.add_constraint(spec_by_type("symmetric"), [*order, "L1"]), editor.message
    assert editor.message == "" and len(session.pushed) == pushed + 1
    report = editor.report
    assert report.status == "ok" and not report.redundant and not report.partially_redundant, report
    taken = 2 if apex_on_line else 3  # the apex onto the axis (1, unless it is held there already) and the open ends mirrored (2)
    assert report.dof == before - taken, (before, report.dof)
    left, right = editor.sketch.entities["L2"], editor.sketch.entities["L3"]
    assert left.start == pytest.approx(right.start, abs=1e-7) and left.start[0] == pytest.approx(0.0, abs=1e-7)
    assert right.end == pytest.approx((-left.end[0], left.end[1]), abs=1e-7), (left.end, right.end)
    # solved again from the saved parameters, as on reopening: the same, with nothing named
    again = Sketch.from_params(editor.sketch.to_params())
    second = solve_sketch(again)
    assert second.status == "ok" and not second.redundant and second.dof == report.dof, second
    # the Symmetry deleted: the joint is in force again, the V stays joined
    symmetry = next(cid for cid, c in again.constraints.items() if c.type == "symmetric")
    again.remove_constraint(symmetry)
    third = solve_sketch(again)
    assert third.status == "ok" and not third.redundant and third.dof == before, third
    assert again.point("L2.start") == pytest.approx(again.point("L3.start"), abs=1e-9)



@pytest.mark.parametrize("held_by", ["the axis's end", "the origin the axis starts from", "a Midpoint on the axis"])
def test_symmetric_on_a_v_whose_apex_is_held_on_the_centreline_another_way_is_accepted(held_by):
    """N23's review, major 1: the apex already held on the line of symmetry by something other than a point-on-line
    coincident (the apex at the line's end, both at the sketch origin, a Midpoint on the line, each written by a snap as
    the V is drawn) needs no equation in the joint's place either; one more would be redundant, and the Symmetry
    refused or the hidden joint named as already satisfied."""
    sketch = Sketch()
    if held_by == "the axis's end":
        sketch.add_line((0.0, 10.0), (0.0, 30.0), linetype="construction")  # L1, the centreline starting at the apex
        sketch.add_constraint("fix", ["L1"])
        apex = (0.0, 10.0)
    elif held_by == "the origin the axis starts from":
        sketch.add_line((0.0, 0.0), (0.0, 20.0), linetype="construction")  # L1 from the origin
        sketch.add_constraint("coincident", [ORIGIN, "L1.start"], badge=False)
        apex = (0.0, 0.0)
    else:
        sketch.add_line((0.0, 0.0), (0.0, 20.0), linetype="construction")  # L1, its middle at the apex
        sketch.add_constraint("fix", ["L1"])
        apex = (0.0, 10.0)
    sketch.add_line(apex, (-10.0, apex[1] - 10.0))  # L2
    sketch.add_line(apex, (12.0, apex[1] - 7.0))  # L3, its open end not mirrored
    sketch.add_constraint("coincident", ["L2.start", "L3.start"], badge=False)
    if held_by == "the axis's end":
        sketch.add_constraint("coincident", ["L1.start", "L2.start"], badge=False)
    elif held_by == "the origin the axis starts from":
        sketch.add_constraint("coincident", [ORIGIN, "L2.start"], badge=False)
    else:
        sketch.add_constraint("midpoint", ["L2.start", "L1"])
    editor, session = make(sketch)
    before = editor.report.dof
    assert editor.add_constraint(spec_by_type("symmetric"), ["L2", "L3", "L1"]), editor.message
    report = editor.report
    assert editor.message == "" and report.status == "ok" and not report.redundant and not report.partially_redundant, (editor.message, report)
    assert report.dof == before - 2, (before, report.dof)  # the open ends mirrored; the apex was on the line already
    axis, left, right = (editor.sketch.entities[i] for i in ("L1", "L2", "L3"))
    (ax, ay), (bx, by) = axis.start, axis.end
    dx, dy = bx - ax, by - ay
    t = ((left.end[0] - ax) * dx + (left.end[1] - ay) * dy) / (dx * dx + dy * dy)
    foot = (ax + t * dx, ay + t * dy)
    assert right.end == pytest.approx((2 * foot[0] - left.end[0], 2 * foot[1] - left.end[1]), abs=1e-7)
    assert left.start == pytest.approx(right.start, abs=1e-7)


@pytest.mark.parametrize("fix_first", [False, True], ids=["drawn mirrored", "first fixed"])
def test_symmetric_on_two_half_turn_arcs_is_accepted_and_mirrors_them(fix_first):
    """Chunk 5 decision 1 (spike J): chunk 2's arc form, both end pairs plus equal radius, met a double root at a
    half-turn, so the tool refused two half-turn arcs (a slot's caps) as already satisfied, the second drawn as the
    mirror, or as a conflict with the first one's Fix; centres, one end pair and a shared sweep are clean there."""
    sketch = Sketch()
    sketch.add_line((60, -40), (60, 40), linetype="construction")
    sketch.add_constraint("fix", ["L1"])
    sketch.add_arc((20, 0), 10, -math.pi / 2, math.pi / 2)
    if fix_first:
        sketch.add_arc((97, 3), 9, math.pi / 2 + 0.1, 3 * math.pi / 2 + 0.1)  # off the mirror
        sketch.add_constraint("fix", ["A1"])
    else:
        sketch.add_arc((100, 0), 10, math.pi / 2, 3 * math.pi / 2)  # drawn as the mirror
    editor, session = make(sketch)
    before, pushed = editor.report.dof, len(session.pushed)
    assert editor.add_constraint(spec_by_type("symmetric"), ["A1", "A2", "L1"]), editor.message
    assert editor.message == "" and len(session.pushed) == pushed + 1
    assert editor.report.dof == before - 5 and not editor.report.redundant
    first, second = editor.sketch.entities["A1"], editor.sketch.entities["A2"]

    def mirrored(point):
        return (120 - point[0], point[1])

    assert second.center == pytest.approx(mirrored(first.center), abs=1e-7) and second.radius == pytest.approx(first.radius, abs=1e-7)
    assert second.start == pytest.approx(mirrored(first.end), abs=1e-7) and second.end == pytest.approx(mirrored(first.start), abs=1e-7)
    assert second.sweep == pytest.approx(math.pi, abs=1e-7) and first.sweep == pytest.approx(math.pi, abs=1e-7)


def test_delete_coincident_takes_a_joint_apart():
    editor, session = make(zigzag_and_circle())
    assert editor.coincident_at("L1.end") == ["K1"] and editor.coincident_at("L1.start") == []
    editor.set_selection(["L2.start"])
    assert editor.delete_coincident() == ["K1"]
    assert "K1" not in editor.sketch.constraints and set(editor.sketch.free_endpoints()) >= {"L1.end", "L2.start"}
    assert session.pushed[-1].label == "Delete Coincident (Sketch1)"
    editor.set_selection(["L1.start"])
    with pytest.raises(SketchError, match="is not joined"):
        editor.delete_coincident()
    editor.set_selection(["L1", "L2"])
    with pytest.raises(SketchError, match="Select one point"):
        editor.delete_coincident()


def test_marking_menu_list_offers_only_the_valid_constraints(sketch_registry):
    from jjcad.core.session import Session

    session = Session(sketch_registry)
    editor, _fake = make(zigzag_and_circle())
    session.mode, session.active_sketch = "sketch", editor

    def listed() -> list[str]:
        return [s.command_id for s in sketch_registry.marking_menu_list(("sketch",), session)]

    assert listed() == ["edit.delete"]  # nothing selected: only Delete (dim)
    editor.set_selection(["L1", "L3"])
    assert "edit.delete" in listed()
    two_lines = {c for c in listed() if c.startswith("sketch.constraint")}
    assert two_lines == {"sketch.constraint.equal", "sketch.constraint.parallel", "sketch.constraint.perpendicular", "sketch.constraint.collinear"}
    editor.set_selection(["L3", "C1"])
    assert {c for c in listed() if c.startswith("sketch.constraint")} == {"sketch.constraint.tangent"}  # line + circle: Tangent (Fix takes one pick)
    editor.set_selection(["L2.start"])
    assert "sketch.delete_coincident" in listed() and "sketch.constraint.fix" in listed()
    editor.set_selection(["C1"])
    assert "sketch.constraint.fix" in listed() and "sketch.delete_coincident" not in listed()
    assert session.sketch_selection == ["C1"]
    session.mode = ""
    assert session.sketch_selection == []


def test_fix_items_fixes_a_whole_selection_in_one_commit_and_unfixes_it_again(sketch_registry):
    from jjcad.core.document import Document
    from jjcad.core.session import Session
    from jjcad.core.sketch.editor import SketchEditor
    from jjcad.plugins.sketch.feature import SketchFeature
    from tests.unit.sketch.conftest import plate_sketch

    session = Session(sketch_registry)
    session.set_document(Document())
    feature = SketchFeature("Sketch1", plate_sketch().to_params())
    session.document.add_feature(feature)
    session.document.regenerate()
    editor = SketchEditor(session, feature)
    everything = list(editor.sketch.entities)
    depth = len(session.undo._undo) if hasattr(session.undo, "_undo") else None
    assert editor.fix_items(everything) is True
    assert editor.report.fully_constrained and all(editor.fix_on(e) is not None for e in everything)
    if depth is not None:
        assert len(session.undo._undo) == depth + 1  # one undo step
    assert editor.fix_items(everything) is True  # all fixed: the same call unfixes them
    assert all(editor.fix_on(e) is None for e in everything) and not editor.report.fully_constrained
    assert editor.fix_items(["L1"]) is True and editor.fix_on("L1") is not None  # one item: the toggle
    assert editor.region_ids, "the sketch has a profile to offer"
    with pytest.raises(Exception, match="Select sketch geometry to fix"):
        editor.fix_items([editor.profile_item(0)])  # a real profile's name: Fix takes geometry, never a profile (E2's review)


def test_a_tangent_between_ends_that_touch_unjoined_keeps_the_line_grazing_the_arc():
    # the random-order run's seed 187728 (session PP19, item E5f's deep step): a fillet's joint deleted, its Tangent
    # stayed. Ends that only touch were taken as one point and the Tangent held as an angle at it, which keeps no
    # contact: the solve left the line off the arc's circle, and the read-back, the ends apart by then, held it as the
    # curves grazing, which that geometry did not meet (the working copy then could not solve). A Tangent with no joint
    # is held as the curves grazing, the distance form a tangent between curves that share no point has had since
    # chunk 1 (solver case 24)
    for joined in (False, True):
        sketch = Sketch()
        sketch.add_arc((0.0, 0.0), 5.0, math.pi / 2, math.pi)  # A1, its start at (0, 5)
        sketch.add_line((0.0, 5.0), (10.0, 5.0))  # L1, its start on the arc's start: touching
        sketch.add_constraint("fix", ["A1"])
        sketch.add_constraint("tangent", ["L1", "A1"])
        if joined:  # joined, the Tangent is at the joint and the joint holds the line's end on the arc
            sketch.add_constraint("coincident", ["L1.start", "A1.start"])
        else:  # the touching end pulled 2 mm along the line: only the line's grazing the circle keeps it tangent
            sketch.add_dimension("distance_x", ["A1.center", "L1.start"], 2.0)
        report = solve_sketch(sketch)
        assert report.status == "ok", report.message
        (x0, y0), (x1, y1) = sketch.entities["L1"].start, sketch.entities["L1"].end
        distance = abs((x1 - x0) * y0 - (y1 - y0) * x0) / math.hypot(x1 - x0, y1 - y0)  # the arc's centre to the line
        assert distance == pytest.approx(5.0, abs=1e-6), f"{'joined' if joined else 'touching'}: the line stands {distance} mm from the arc's centre, not on its circle"
        again = solve_sketch(Sketch.from_params(sketch.to_params()), write=False)  # and its params solve again
        assert again.status == "ok", again.message


@pytest.mark.parametrize(
    ("shape", "center", "radius", "sweep"),
    [("a dome, one circle", (0.0, 0.0), 10.0, (0.0, math.pi / 2)), ("back to back", (5.0, 10.0), 5.0, (math.pi / 2, math.pi))],
)
def test_a_tangent_between_an_arc_and_its_mirror_image_at_an_end_held_on_the_mirror_line_is_at_that_point(shape, center, radius, sweep):
    # the review of the touching-ends fix (session PP19, item E5f, major 1): an arc's end held on the mirror line and its
    # image meet through the Symmetry alone, no coincident; they are one point, so the Tangent is at it, as before the
    # fix, not the curves grazing (for a dome the two circles are one, where grazing is degenerate)
    sketch = Sketch()
    sketch.add_line((0.0, -20.0), (0.0, 30.0), linetype="construction")  # L1, the mirror line
    sketch.add_arc(center, radius, *sweep)  # A1, its end at (0, 10)
    sketch.add_constraint("coincident", ["A1.end", "L1"])  # held on the mirror line
    editor, _session = make(sketch)
    assert editor.mirror(["A1"], "L1"), editor.message
    before = editor.report.dof
    assert editor.add_constraint(spec_by_type("tangent"), ["A1", "A2"]), f"{shape}: {editor.message}"
    assert editor.report.status == "ok" and editor.report.redundant == [] and editor.report.dof == before - 1, (shape, editor.report)
    again = solve_sketch(Sketch.from_params(editor.sketch.to_params()), write=False)
    assert again.status == "ok", again.message
