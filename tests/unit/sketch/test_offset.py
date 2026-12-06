"""Chunk 5 item 5a: Offset through ``SketchEditor.offset`` and ``core.sketch.offset``, headless (reference 6.5,
14.13; spike F; U21, U36, U41). The copies, the link with its badge, the offset dimension driving the shared
distance, the delete rules, the side, Two Sides and Symmetric, a construction chain, a self-crossing result cleaned
by Clipper2, nothing left refused, an open chain's ends, a circle, an ellipse's fit-point copy following its
source, a tangent chain with nothing redundant, and the 200-segment timing. The golden files are
``tests/golden/sketch/test_offset_goldens.py``; the dialog and the tool on the real window are item 5b's."""

from __future__ import annotations

import copy
import math
import os
import time
from pathlib import Path

import pytest

from jjcad.core.sketch import Sketch
from jjcad.core.sketch import offset as off
from jjcad.core.sketch.badges import badge_anchors
from jjcad.core.sketch.dimension_display import measured_points
from jjcad.core.sketch.solve import solve_sketch
from tests.golden.sketch.offset_shapes import bracket, draw, dumbbell, total_length
from tests.unit.sketch.conftest import rectangle
from tests.unit.sketch.test_constraints import make

RUNNER = bool(os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI"))
MAX_OFFSET_S = 0.300 if RUNNER else 0.060  # a 200-segment chain: 14 ms on this PC (spike F's geometry 0.12 ms, the rest the model)
OUTPUT = Path(__file__).resolve().parents[3] / "test-output" / "sketch_offset.txt"
SOURCE = ("L1", "L2", "L3", "L4")


def coords(sketch, skip=SOURCE):
    return sorted({round(v, 6) for e in sketch.entities.values() if e.id not in skip for v in (*e.start, *e.end)} if True else [])


def xs_ys(sketch, skip=SOURCE):
    lines = [e for e in sketch.entities.values() if e.id not in skip and e.type == "line"]
    return (sorted({round(v, 6) for e in lines for v in (e.start[0], e.end[0])}), sorted({round(v, 6) for e in lines for v in (e.start[1], e.end[1])}))


def offset_rectangle(side: int = 1, mode: str = "one", distance: float = 5.0, expr: str = "5"):
    s = Sketch()
    rectangle(s, 0, 0, 40, 20)
    editor, session = make(s)
    assert editor.offset("L1", distance, side, mode, expr), editor.message
    return editor, session


def the_link(sketch):
    return next(c for c in sketch.constraints.values() if c.type == "offset")


def test_a_rectangle_loop_offset_outward_gives_four_parallel_copies_a_link_and_a_dimension_and_keeps_the_dof():
    editor, session = offset_rectangle()
    s = editor.sketch
    assert xs_ys(s) == ([-5.0, 45.0], [-5.0, 25.0])  # the whole loop 5 mm out, its corners met
    link = the_link(s)
    assert link.refs == ["L1", "L2", "L3", "L4", "L5", "L6", "L7", "L8"] and link.badge
    assert link.params == {"sources": 4, "of": [0, 1, 2, 3], "reversed": [False, False, False, False], "closed": True, "side": 1, "distance": 5.0}
    joints = [c for c in s.constraints.values() if c.type == "coincident" and all(r.partition(".")[0] in link.refs[4:] for r in c.refs)]
    assert len(joints) == 4 and all(not c.badge for c in joints)  # a chain, joined end to end without badges (14.9)
    (dimension,) = s.dimensions.values()
    assert dimension.type == "distance" and dimension.refs == [link.id] and dimension.value == 5.0 and dimension.expr == "5" and not dimension.driven
    assert editor.report.dof == 4 and editor.report.redundant == []  # the copy adds nothing: its distance is the dimension's
    assert editor.message == "Offset this line's chain of 4 curves by 5 mm"
    assert len(session.pushed) == 1 and session.pushed[0].label == "Offset (Sketch1)"  # one undo step


def test_the_dimensions_value_moves_the_copy_and_leaves_the_source_where_it_is():
    editor, _session = offset_rectangle()
    dimension = next(iter(editor.sketch.dimensions.values()))
    assert editor.set_dimension_expression(dimension.id, "8"), editor.message
    s = editor.sketch
    assert xs_ys(s) == ([-8.0, 48.0], [-8.0, 28.0])
    assert (s.entities["L1"].start, s.entities["L3"].start) == ((0.0, 0.0), (40.0, 20.0))  # the free source did not move
    assert editor.report.dof == 4
    assert editor.set_dimension_expression(dimension.id, "2"), editor.message
    assert xs_ys(editor.sketch) == ([-2.0, 42.0], [-2.0, 22.0])
    assert the_link(editor.sketch).params["distance"] == 2.0


@pytest.mark.parametrize("source, copy, radius", [("C1", "C2", 3.0), ("A1", "A2", 5.0)])
def test_an_offset_distance_that_collapses_the_copy_is_refused_with_the_collapse_in_words(source, copy, radius):
    """Chunk 6 item B10's property test found it: a circle of radius 3 (an arc of radius 5) offset 1 inward, then its
    offset dimension set to 5, seated the copy at radius -2 (0) and the solver raised; the value is refused as a
    collapse (decision 52: never the crash dialog) and nothing changes."""
    s = Sketch()
    if source == "C1":
        s.add_circle((0.0, 0.0), radius)
    else:
        s.add_arc((0.0, 0.0), radius, 0.0, 1.0)
    editor, session = make(s)
    assert editor.offset(source, 1.0, -1, "one"), editor.message
    assert editor.sketch.entities[copy].radius == pytest.approx(radius - 1.0)  # inward
    dimension = next(iter(editor.sketch.dimensions.values()))
    before, pushed = editor.feature.params, len(session.pushed)
    assert editor.set_dimension_expression(dimension.id, "5") is False
    assert f"{dimension.parameter_name} cannot be 5: The solution would collapse" in editor.message and "to nothing" in editor.message, editor.message
    assert editor.feature.params == before and len(session.pushed) == pushed and editor.report.status == "ok"
    assert editor.sketch.dimensions[dimension.id].value == 1.0


@pytest.mark.parametrize("source, radius", [("C1", 3.0), ("A1", 5.0)])
def test_the_same_collapse_typed_in_change_parameters_is_refused_and_the_model_stays(sketch_registry, source, radius):
    """B10's review, finding 5: the offset dimension set to 5 from the Parameters table regenerates the document, which
    builds the sketch's edges; the collapse is refused with the plain message, the model as it was, and no error from
    building a curve of radius zero or less."""
    from jjcad.core.commands import ExpressionError, SetModelParameterExpression
    from jjcad.core.session import Session
    from jjcad.core.sketch.editor import SketchEditor
    from jjcad.plugins.sketch.feature import SketchFeature

    s = Sketch()
    if source == "C1":
        s.add_circle((0.0, 0.0), radius)
    else:
        s.add_arc((0.0, 0.0), radius, 0.0, 1.0)
    session = Session()
    feature = SketchFeature("Sketch1", s.to_params())
    session.document.features.append(feature)
    session.document.regenerate()
    editor = SketchEditor(session, feature)
    session.set_mode("sketch", editor)
    assert editor.offset(source, 1.0, -1, "one"), editor.message
    (name,) = [m.name for m in session.document.model_parameters()]
    before = copy.deepcopy(feature.params)
    with pytest.raises(ExpressionError, match=f"{name} cannot be 5"):
        session.push(SetModelParameterExpression(session.document, name, expr="5"))
    assert feature.params == before and session.document.sketches["Sketch1"].report.status == "ok"


def test_deleting_the_badge_frees_the_copy_and_takes_the_dimension_deleting_the_dimension_keeps_the_link_and_add_offset_dimension_puts_it_back():
    """Reference 6.5, 14.13; U36: deleting a copy curve removes the link and its dimension and leaves the rest."""
    editor, session = offset_rectangle()
    link, dimension = the_link(editor.sketch), next(iter(editor.sketch.dimensions.values()))
    editor.set_selection([dimension.id])
    editor.delete_selection()
    assert link.id in editor.sketch.constraints and not editor.sketch.dimensions and editor.report.dof == 5  # the distance is free
    assert editor.add_offset_dimension(link.id), editor.message
    (again,) = editor.sketch.dimensions.values()
    assert again.refs == [link.id] and again.value == 5.0 and editor.report.dof == 4 and editor.message == "Added d2 (5 mm) to the offset"
    assert not editor.add_offset_dimension(link.id) and editor.message == "This offset already has its dimension"
    editor.set_selection([link.id])
    editor.delete_selection()
    s = editor.sketch
    assert link.id not in s.constraints and not s.dimensions and editor.report.dof == 12  # the copy loop is free geometry: + 8
    assert sum(1 for c in s.constraints.values() if c.type == "coincident") == 8  # the copies stay a joined chain
    editor, session = offset_rectangle()
    editor.set_selection(["L6"])
    editor.delete_selection()
    s = editor.sketch
    assert "L6" not in s.entities and not any(c.type == "offset" for c in s.constraints.values()) and not s.dimensions
    assert all(e in s.entities for e in ("L5", "L7", "L8")) and editor.report.dof == 4 + 12 - 4  # three free lines, two joints left


def test_the_cursors_side_chooses_the_direction_and_a_distance_of_zero_or_less_is_refused():
    s = Sketch()
    rectangle(s, 0, 0, 40, 20)
    chain = off.chain_from(s, "L1")
    assert chain == off.Chain(["L1", "L2", "L3", "L4"], [False, False, False, False], True)
    assert off.side_of(s, chain, (20, -30)) == 1 and off.side_of(s, chain, (20, 10)) == -1  # outside, inside
    editor, session = offset_rectangle(side=-1)
    assert xs_ys(editor.sketch) == ([5.0, 35.0], [5.0, 15.0])  # inward
    assert the_link(editor.sketch).params["side"] == -1
    before = editor.sketch.to_params()
    assert not editor.offset("L1", 0.0, 1) and editor.message == "The offset distance must be more than zero; the side chooses the direction"
    assert editor.sketch.to_params() == before and len(session.pushed) == 1


def test_two_sides_makes_two_links_and_symmetric_one_each_side_at_half_the_distance():
    editor, _session = offset_rectangle(side=1, mode="two", distance=5.0, expr="5")
    s = editor.sketch
    links = [c for c in s.constraints.values() if c.type == "offset"]
    assert sorted(c.params["side"] for c in links) == [-1, 1] and all(c.params["distance"] == 5.0 for c in links)
    assert xs_ys(s) == ([-5.0, 5.0, 35.0, 45.0], [-5.0, 5.0, 15.0, 25.0])
    assert sorted(d.value for d in s.dimensions.values()) == [5.0, 5.0] and len(s.dimensions) == 2 and editor.report.dof == 4
    assert editor.message == "Offset this line's chain of 4 curves by 5 mm on both sides"
    editor, _session = offset_rectangle(side=1, mode="symmetric", distance=6.0, expr="6")
    s = editor.sketch
    assert xs_ys(s) == ([-3.0, 3.0, 37.0, 43.0], [-3.0, 3.0, 17.0, 23.0])
    assert sorted(d.value for d in s.dimensions.values()) == [3.0, 3.0] and editor.report.dof == 4
    assert editor.message == "Offset this line's chain of 4 curves by 6 mm symmetrically, 3 mm each side"


def test_a_construction_chain_offsets_to_a_construction_copy():
    """U21: offsetting construction geometry is allowed; the copy takes the source's linetype."""
    s = Sketch()
    for line in rectangle(s, 0, 0, 40, 20):
        line.linetype = "construction"
    editor, _session = make(s)
    assert editor.offset("L2", 5.0, 1), editor.message
    copies = [e for e in editor.sketch.entities.values() if e.id not in SOURCE]
    assert len(copies) == 4 and all(e.linetype == "construction" for e in copies)


def test_nothing_left_is_refused_and_nothing_changes():
    """A 20 x 10 rectangle inward by 5 or 7 (spike F: zero or negative area, Clipper2 returns no path); an open chain
    whose offset would cross itself; a distance that empties an ellipse."""
    s = Sketch()
    rectangle(s, 0, 0, 20, 10)
    editor, session = make(s)
    before = editor.sketch.to_params()
    for distance in (5.0, 7.0):
        assert not editor.offset("L1", distance, -1)
        assert editor.message == f"Nothing is left of the chain offset by {distance:g} mm on that side: the offset is larger than half its width"
    assert editor.sketch.to_params() == before and session.pushed == []
    s = Sketch()
    s.add_line((0, 0), (20, 0))
    s.add_line((20, 0), (20, 4))
    s.add_line((20, 4), (0, 4))
    s.add_constraint("coincident", ["L1.end", "L2.start"], badge=False)
    s.add_constraint("coincident", ["L2.end", "L3.start"], badge=False)
    editor, session = make(s)
    assert not editor.offset("L1", 3.0, -1) and editor.message == "The chain cannot be offset by 3 mm on that side: the offset would cross itself"
    s = Sketch()
    e = s.add_ellipse((0, 0), 20.0, 10.0, 0.0)
    editor, session = make(s)
    assert not editor.offset(e.id, 6.0, -1) and editor.message == "The ellipse cannot be offset that far on that side: the offset curve would cross itself"


def test_a_self_crossing_offset_is_cut_at_its_crossings_and_clipper2s_union_decides_what_survives():
    """The dumbbell inward by 1.5 (spike F): the bridge's offsets cross; the surviving pieces are two 7 x 7 squares,
    56 mm, the overlapping inner sides merged; the link's copies name their sources, and it solves clean."""
    s = Sketch()
    ids = dumbbell(s)
    editor, _session = make(s)
    assert editor.offset(ids[0], 1.5, -1), editor.message
    s = editor.sketch
    link = the_link(s)
    copies = link.refs[12:]
    assert len(copies) == 8 and total_length(s, copies) == pytest.approx(56.0, abs=1e-9)
    xs, ys = xs_ys(s, skip=set(ids))
    assert (xs, ys) == ([1.5, 8.5, 21.5, 28.5], [1.5, 8.5])
    assert len(link.params["of"]) == 8 and set(link.params["of"]) < set(range(12))  # the bridge's pieces dropped, a merged side names its first source
    assert editor.report.status == "ok" and editor.report.redundant == [] and editor.report.conflicting == []


def rounded_loop(fix: bool = True) -> Sketch:
    """A 10.5 x 12.9 loop with one corner rounded at radius 8 (Q22's construction, item E26): bottom L1, right L2, the
    fillet A1, top L3, left L4, drawn counter-clockwise, the bottom fixed."""
    s = Sketch()
    s.add_line((0, 0), (10.5, 0))
    s.add_line((10.5, 0), (10.5, 4.9))
    s.add_arc((2.5, 4.9), 8.0, 0.0, math.pi / 2)
    s.add_line((2.5, 12.9), (0, 12.9))
    s.add_line((0, 12.9), (0, 0))
    for a, b in (("L1.end", "L2.start"), ("L2.end", "A1.start"), ("A1.end", "L3.start"), ("L3.end", "L4.start"), ("L4.end", "L1.start")):
        s.add_constraint("coincident", [a, b], badge=False)
    for kind, refs in (("horizontal", ["L1"]), ("vertical", ["L2"]), ("horizontal", ["L3"]), ("vertical", ["L4"]), ("tangent", ["L2", "A1"]), ("tangent", ["L3", "A1"])):
        s.add_constraint(kind, refs)
    if fix:
        s.add_constraint("fix", ["L1"])
    return s


@pytest.mark.parametrize("fix", [True, False])
def test_a_cut_down_results_copies_meet_where_they_cross_and_the_solve_moves_nothing(fix, monkeypatch):
    """Item E26 (queue row Q22's fault, S195): inward by 5 the loop's right and top copies turn round and go, and what
    is left is three pieces of three sources that are not neighbours (the left's, the bottom's, the fillet's), meeting
    at three crossings. A crossing is a corner, never a chain's smooth joint read from the sources' nearest ends: the
    geometry Offset writes meets the link's equations as it stands, so the solve moves neither a source nor a copy, the
    copies stay joined, and the params solve the same when read back. Every probe has the time it needs, so the colours
    compared are the true ones: within its 50 ms the runner's read-back probe gave up once and coloured L1 free (run
    1122; a probe cut short shows nothing fixed, decision 444), as run 1099's did."""
    from jjcad.core.sketch import solve as solve_module
    from jjcad.core.sketch.solve import build_backend

    monkeypatch.setattr(solve_module, "DEFAULT_PROBE_BUDGET_S", 60.0)
    editor, _session = make(rounded_loop(fix))
    sources = {e.id: copy.deepcopy(e.points()) for e in editor.sketch.entities.values()}
    dof = editor.report.dof
    assert editor.offset("L2", 5.0, -1), editor.message
    s = editor.sketch
    link = the_link(s)
    assert link.refs[:5] == ["L2", "A1", "L3", "L4", "L1"]  # the chain, in travel order from the pick
    assert link.params["of"] == [3, 4, 1] and not off.one_to_one(link)  # the left's, the bottom's and the fillet's pieces
    left, bottom, arc = (s.entities[c] for c in link.refs[5:])
    up = 4.9 + math.sqrt(3.0**2 - 2.5**2)  # where the fillet's copy (radius 3 about (2.5, 4.9)) crosses x = 5
    across = 2.5 + math.sqrt(3.0**2 - 0.1**2)  # and where it crosses y = 5
    assert (left.start, left.end) == (pytest.approx((5.0, up), abs=1e-9), pytest.approx((5.0, 5.0), abs=1e-9))
    assert (bottom.start, bottom.end) == (pytest.approx((5.0, 5.0), abs=1e-9), pytest.approx((across, 5.0), abs=1e-9))
    assert (arc.center, arc.radius) == (pytest.approx((2.5, 4.9), abs=1e-9), pytest.approx(3.0, abs=1e-9))
    assert (arc.points()["start"], arc.points()["end"]) == (pytest.approx((across, 5.0), abs=1e-9), pytest.approx((5.0, up), abs=1e-9))
    for entity_id, points in sources.items():  # the offset moved no source
        for role, at in points.items():
            assert s.entities[entity_id].points()[role] == pytest.approx(at, abs=1e-9), f"{entity_id}.{role} moved"
    assert editor.report.status == "ok" and editor.report.conflicting == [] and editor.report.dof == dof
    read_back = Sketch.from_params(editor.feature.params)
    assert build_backend(read_back).worst_residual() <= 1e-9, "the params as written do not meet their own equations when loaded"
    again = solve_sketch(read_back)
    assert again.probe_complete and editor.report.probe_complete, (again.probe_complete, editor.report.probe_complete)
    assert (again.status, again.dof, again.constrained) == ("ok", dof, editor.report.constrained)


def test_a_cut_down_results_dimension_moves_its_pieces_and_they_still_meet_and_read_back():
    """E26's review, a note: the link of a cut-down result keeps its dimension (Confirm row U135), and a new value
    moves the pieces (``offset.seat``'s branch for a result not one copy a source), the solver finishing the
    crossings: the pieces meet, and the params solve the same when read back."""
    from jjcad.core.sketch.solve import build_backend

    editor, _session = make(rounded_loop())
    assert editor.offset("L2", 5.0, -1), editor.message
    dof = editor.report.dof
    (dimension,) = editor.sketch.dimensions.values()
    assert editor.set_dimension_expression(dimension.id, "4"), editor.message
    s = editor.sketch
    link = the_link(s)
    left, bottom, arc = (s.entities[c] for c in link.refs[5:])
    assert link.params["distance"] == 4.0 and editor.report.status == "ok" and editor.report.dof == dof
    assert left.start[0] == pytest.approx(4.0, abs=1e-9) and bottom.start[1] == pytest.approx(4.0, abs=1e-9)  # 4 mm in from the left and the bottom
    assert left.end == pytest.approx(bottom.start, abs=1e-9) and bottom.end == pytest.approx(arc.points()["start"], abs=1e-9)
    assert arc.points()["end"] == pytest.approx(left.start, abs=1e-9)
    read_back = Sketch.from_params(editor.feature.params)
    assert build_backend(read_back).worst_residual() <= 1e-9
    again = solve_sketch(read_back)
    assert (again.status, again.dof) == ("ok", dof)


def test_a_whole_links_smooth_joint_keeps_its_form_when_a_copy_end_was_moved_before_the_solve():
    """E26's mutation step: a link with one copy a source is read from the model, as before E26 (X15's review: Scale
    and Move/Copy move part of a chain before the solve). A copy end 0.01 mm along its line is brought back onto the
    normal through its source's end; read by where it stands, the smooth joint passed for a corner, a tangent double
    root: the link named redundant, a freedom too many, the end left where the solve stopped."""
    editor, _session = make(rounded_loop())
    assert editor.offset("L2", 2.0, -1), editor.message
    link = the_link(editor.sketch)
    assert off.one_to_one(link) and editor.report.dof == 2 and link.id not in editor.report.redundant
    moved = Sketch.from_params(editor.feature.params)
    line = moved.entities[link.refs[5]]  # the right side's copy, its end the smooth joint with the fillet's copy
    line.end = (line.end[0], line.end[1] + 0.01)
    report = solve_sketch(moved)
    assert report.status == "ok" and report.dof == 2 and link.id not in report.redundant, (report.dof, report.redundant)
    assert moved.entities[link.refs[5]].end == pytest.approx((8.5, 4.9), abs=1e-9)


def test_a_cut_down_links_own_smooth_joint_keeps_the_smooth_joints_form():
    """E26's mutation step: in a link that was cut down, a joint whose two copy ends stand on the normals through the
    sources' joint ends is still the chain's own, and a smooth one keeps its form (held as a corner it is a tangent
    double root: the link named redundant, two freedoms too many). The link is cut down by hand, its top copy taken."""
    editor, _session = make(rounded_loop())
    assert editor.offset("L2", 2.0, -1), editor.message
    cut = Sketch.from_params(editor.feature.params)
    link = the_link(cut)
    gone = link.refs[7]  # the top's copy
    for cid in [c.id for c in cut.constraints.values() if c.type == "coincident" and any(r.partition(".")[0] == gone for r in c.refs)]:
        del cut.constraints[cid]
    del cut.entities[gone]
    link.refs = [r for r in link.refs if r != gone]
    link.params["of"] = [0, 1, 3, 4]
    assert not off.one_to_one(link)
    report = solve_sketch(cut)
    assert report.status == "ok" and report.dof == 3 and link.id not in report.redundant, (report.dof, report.redundant)


def test_two_arcs_of_one_circle_keep_each_smooth_joint_on_its_own_pair_of_source_ends_once_the_sources_part():
    """E26's review, round 1: two arcs of one circle meet twice and are tangent at both meetings (Break leaves them
    where a line crosses a circle twice), so two model joints lie between the same two sources and each of the copies'
    joints must be read with its own: the pair nearest, each source's end against its own copy's end. One arc and its
    copy carried off together, the model's joints still there (a held solve's first round): read from one source's end
    alone, a joint took the other meeting's pair and held the copy's end on a radius it never stood on."""
    from jjcad.core.sketch.solve import build_backend

    s = Sketch()
    s.add_arc((0, 0), 10.0, 0.0, math.radians(100))
    s.add_arc((0, 0), 10.0, math.radians(100), 2 * math.pi)
    s.add_constraint("coincident", ["A1.end", "A2.start"], badge=False)
    s.add_constraint("coincident", ["A2.end", "A1.start"], badge=False)
    editor, _session = make(s)
    assert editor.offset("A1", 1.0, 1), editor.message
    parted = Sketch.from_params(editor.feature.params)
    link = the_link(parted)
    assert link.refs == ["A1", "A2", "A3", "A4"] and off.one_to_one(link)
    for arc in (parted.entities["A1"], parted.entities["A3"]):  # the first arc and its copy carried off together
        arc.center = (arc.center[0] + 11.910, arc.center[1] - 10.833)
    assert build_backend(parted).residuals()[link.id] <= 1e-9, "a copy's end is held on the normal through the other meeting's source end"


def test_a_smooth_joints_source_ends_are_read_from_each_copys_own_end_once_the_sources_have_parted():
    """Item E26 (seed 189094 of the random-order run, S196): a Scale's or a Move's held solve drops the sources' own
    joint and leaves one source, with its copy, far from the other. No model joint then says which two source ends
    the copies' joint stands for, and each is the end nearest its own copy's end: read from one copy's end for both,
    the arc's far end was the nearer, the smooth joint passed for a corner, and the link got equations the geometry
    never met (65 mm out when the params were read back)."""
    from jjcad.core.sketch.solve import build_backend

    s = Sketch()
    s.add_line((0, 0), (10, 0))
    s.add_arc((10, 5), 5.0, -math.pi / 2, 0.0)
    s.add_constraint("coincident", ["L1.end", "A1.start"], badge=False)
    s.add_constraint("tangent", ["L1", "A1"])
    editor, _session = make(s)
    assert editor.offset("L1", 2.0, 1), editor.message
    parted = Sketch.from_params(editor.feature.params)
    link = the_link(parted)
    assert link.refs == ["L1", "A1", "L2", "A2"] and off.one_to_one(link)
    for cid in [c.id for c in parted.constraints.values() if c.type in ("coincident", "tangent") and set(c.refs) & {"L1", "A1", "L1.end", "A1.start"}]:
        del parted.constraints[cid]  # as a held solve drops the constraints that cross to the moved part
    for arc in (parted.entities["A1"], parted.entities["A2"]):  # the arc and its copy carried off together
        arc.center = (arc.center[0] - 20.0, arc.center[1] - 20.0)
    assert math.dist(parted.entities["L2"].end, parted.entities["A1"].points()["end"]) < math.dist(parted.entities["L2"].end, parted.entities["A1"].points()["start"])
    before = {e.id: copy.deepcopy(e.points()) for e in parted.entities.values()}
    assert build_backend(parted).worst_residual() <= 1e-9, "the link's equations are not met by a geometry that keeps every copy beside its source"
    report = solve_sketch(parted)
    assert report.status == "ok" and report.conflicting == []
    for entity_id, points in before.items():
        for role, at in points.items():
            assert parted.entities[entity_id].points()[role] == pytest.approx(at, abs=1e-9), f"{entity_id}.{role} moved"


def test_an_open_chain_holds_its_copy_ends_on_the_normals_through_the_source_ends():
    s = Sketch()
    s.add_line((0, 0), (40, 0))
    s.add_line((40, 0), (40, 30))
    s.add_constraint("coincident", ["L1.end", "L2.start"], badge=False)
    editor, _session = make(s)
    assert editor.report.dof == 6
    assert editor.offset("L1", 4.0, 1), editor.message
    s = editor.sketch
    assert (s.entities["L3"].start, s.entities["L3"].end, s.entities["L4"].end) == ((0.0, -4.0), (44.0, -4.0), (44.0, 30.0))
    assert editor.report.dof == 6 and editor.report.redundant == []  # the ends are held, not free
    dimension = next(iter(s.dimensions.values()))
    assert editor.set_dimension_expression(dimension.id, "6"), editor.message
    s = editor.sketch
    assert (s.entities["L3"].start, s.entities["L4"].end) == ((0.0, -6.0), (46.0, 30.0))


def test_a_circle_offsets_to_a_concentric_circle_and_an_ellipse_to_a_fit_point_spline_that_follows_its_source():
    """U41: an ellipse's copy is a fit-point spline through equidistant points (spike F: within 2.2e-4 mm at 96
    samples); held as constants it adds no dof and is re-fitted from the solved source, so it follows a drag."""
    from OCP.Geom2d import Geom2d_Ellipse, Geom2d_OffsetCurve
    from OCP.Geom2dAPI import Geom2dAPI_ProjectPointOnCurve
    from OCP.gp import gp_Ax22d, gp_Dir2d, gp_Pnt2d

    s = Sketch()
    s.add_circle((0, 0), 10)
    s.add_constraint("fix", ["C1"])
    editor, _session = make(s)
    assert editor.offset("C1", 3.0, 1), editor.message
    copy = editor.sketch.entities["C2"]
    assert copy.type == "circle" and copy.center == (0.0, 0.0) and copy.radius == 13.0 and editor.report.dof == 0
    assert editor.message == "Offset this circle by 3 mm"

    def worst(copy, source, d):
        axes = gp_Ax22d(gp_Pnt2d(*source.center), gp_Dir2d(math.cos(source.angle), math.sin(source.angle)), gp_Dir2d(-math.sin(source.angle), math.cos(source.angle)))
        true = Geom2d_OffsetCurve(Geom2d_Ellipse(axes, source.major, source.minor), d)
        return max(Geom2dAPI_ProjectPointOnCurve(gp_Pnt2d(*p), true).LowerDistance() for p in copy.fit)

    s = Sketch()
    e = s.add_ellipse((0, 0), 20.0, 10.0, 0.0)
    editor, _session = make(s)
    assert editor.report.dof == 5
    assert editor.offset(e.id, 3.0, 1), editor.message
    copy = next(x for x in editor.sketch.entities.values() if x.type == "spline")
    assert copy.closed and len(copy.fit) == off.SAMPLES and worst(copy, editor.sketch.entities[e.id], 3.0) < 2.2e-4
    assert editor.report.dof == 5 and editor.report.constrained[copy.id] is False  # the copy holds nothing of its own; it is as free as its source
    editor.begin_drag(f"{e.id}.center", (0, 0))
    editor.drag_to((10, 5))
    assert editor.end_drag().status == "ok"
    source, copy = editor.sketch.entities[e.id], editor.sketch.entities[copy.id]
    assert source.center == pytest.approx((10.0, 5.0), abs=1e-9)
    assert worst(copy, source, 3.0) < 1e-9  # re-fitted on the moved ellipse


def test_a_tangent_chain_offsets_with_nothing_redundant_and_its_dof_kept():
    """Spike F's bracket with Tangents at its four line-arc joints: a joint coincident beside the parallel and
    concentric forms is the double root of KB A1, so the link holds each tangent joint on the radius through the
    source joint instead; dof 12 before and after, nothing named."""
    s = Sketch()
    ids = bracket(s, tangents=True)
    editor, _session = make(s)
    assert editor.report.dof == 12 and editor.report.redundant == []
    for side in (1, -1):
        assert editor.offset(ids[0], 3.0, side), editor.message
        assert editor.report.dof == 12 and editor.report.redundant == [] and editor.report.conflicting == [] and editor.report.partially_redundant == []
        assert editor.message == "Offset this line's chain of 7 curves by 3 mm"
    s = editor.sketch
    assert sum(1 for c in s.constraints.values() if c.type == "offset") == 2 and len(s.entities) == 21


def test_the_badge_sits_midway_between_the_chains_and_the_dimension_runs_between_them():
    editor, _session = offset_rectangle()
    s = editor.sketch
    link = the_link(s)
    (anchor,) = [a for a in badge_anchors(s) if a.constraint_id == link.id]
    assert anchor.badge == "offset" and anchor.at == pytest.approx((20.0, 22.5))  # between the top side (y 20) and its copy (y 25)
    a, b = measured_points(s, next(iter(s.dimensions.values())))
    assert (a, b) == ((20.0, 0.0), (20.0, -5.0))  # the first side's middle and its foot on the copy, 5 apart
    assert off.measure(s, link) == 5.0


@pytest.mark.timing
def test_the_offset_of_a_200_segment_chain_is_quick(capsys):
    """Timing with the two renderer tiers (a headless test keys its tier on the runner): spike F's rounded polygon of
    100 lines and 100 arcs offset by 1 mm, the whole model operation; the better of two passes, printed and appended
    to ``test-output/sketch_offset.txt``."""
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools" / "spikes"))
    try:
        from sketch_offset import rounded_polygon
    finally:
        sys.path.pop(0)
    pieces = [("line", p["a"], p["b"]) if p["kind"] == "line" else ("arc", p["c"], p["r"], p["t0"], p["t1"]) for p in rounded_polygon(200)]
    times = []
    for _ in range(2):
        s = Sketch()
        ids = draw(s, pieces)
        t0 = time.perf_counter()
        result = off.offset_entities(s, ids[0], 1.0, 1)
        times.append(time.perf_counter() - t0)
    best = min(times)
    assert len(result.copies) == 200
    line = f"offset of a 200-segment chain: {best * 1000:.2f} ms, the better of 2 (the slower {max(times) * 1000:.2f} ms; limit {MAX_OFFSET_S * 1000:.0f} ms)"
    print(line)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    assert best <= MAX_OFFSET_S, line
