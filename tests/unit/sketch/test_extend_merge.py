"""Chunk 6b item N28 (backlog P24; Confirm row U106): Extend that joins a curve to another merges the two, and an arc
extended until it closes becomes a circle. The Fusion API's ``SketchCurve.extend``, Return Value: "If the extend joins a
curve to another, the two original curves are deleted and a new curve is returned" and "If an arc is extended so as to
become a circle, the original arc is deleted and a new circle is returned". Headless: the plan, the sketch operation and
``SketchEditor.extend`` with its one commit and its message; the solved shape through ``solve_sketch``. The real window's
hover and click are ``tests/ui/sketch/test_chunk6b_extend_merge.py``."""

from __future__ import annotations

import math

import pytest

from jjcad.core.sketch import geometry2d as g2
from jjcad.core.sketch import modify
from jjcad.core.sketch.model import Sketch, SketchError
from jjcad.core.sketch.solve import solve_sketch
from tests.unit.sketch.test_constraints import make


def refs_of(sketch: Sketch, type_: str) -> list[list[str]]:
    return [c.refs for c in sketch.constraints.values() if c.type == type_]


def plan(sketch: Sketch, entity_id: str, role: str) -> modify.ExtendPlan:
    return modify.plan_extend(sketch, g2.CrossingCache(sketch), entity_id, sketch.entities[entity_id].points()[role])


def collinear() -> Sketch:
    s = Sketch()
    s.add_line((0, 0), (10, 0))  # L1, extended at its end
    s.add_line((15, 0), (30, 0))  # L2, on the same line, ahead of it
    s.add_line((40, -5), (40, 5))  # L3, crossing the line beyond L2
    return s


def test_a_line_extended_to_a_collinear_line_becomes_one_line_with_it_and_stops_at_its_far_end():
    editor, session = make(collinear())
    assert editor.extend("L1", "end")
    sketch = editor.sketch
    assert sorted(sketch.entities) == ["L1", "L3"]  # the two lines are one, under the extended line's ID
    assert sketch.entities["L1"].start == pytest.approx((0, 0)) and sketch.entities["L1"].end == pytest.approx((30, 0))
    assert refs_of(sketch, "coincident") == []  # nothing joined: the line ends where the other ended
    assert editor.message == "Extended this line to join the second line: one line now"  # three lines before: this, the second, the third
    assert len(session.pushed) == 1  # one undo step
    assert editor.extend("L1", "end")  # U20: the chain goes on to the crossing beyond
    assert editor.sketch.entities["L1"].end == pytest.approx((40, 0)) and editor.message == "Extended this line to the other line"


def test_the_merged_line_takes_what_survives_of_the_other_lines_constraints_and_dimensions():
    s = collinear()
    s.add_line((30, 0), (30, 20))  # L4, joined to L2's far end
    s.add_line((15, 0), (15, -20))  # L5, joined to L2's near end
    s.add_line((0, 12), (20, 12))  # L6, parallel to L2
    s.add_point((22, 0))  # P1, held on L2
    s.add_constraint("horizontal", ["L1"])
    s.add_constraint("horizontal", ["L2"])  # the merged line has it already: gone without a word
    s.add_constraint("collinear", ["L1", "L2"])  # would tie the line to itself: gone without a word
    s.add_constraint("coincident", ["L4.start", "L2.end"], badge=False)
    s.add_constraint("coincident", ["L5.start", "L2.start"], badge=False)
    s.add_constraint("parallel", ["L2", "L6"])
    s.add_constraint("coincident", ["P1", "L2"])
    s.add_dimension("distance", ["L2.start", "L2.end"], 15.0)  # d1, L2's own length: removed and named
    s.add_dimension("distance", ["L1.start", "L1.end"], 10.0)  # d2, L1's own length: removed, as every Extend does
    s.add_dimension("distance", ["L6.start", "L2"], 12.0)  # d3, a point to L2 as a line: goes to the merged line
    s.add_dimension("distance", ["L4.end", "L2.end"], 20.0)  # d4, to L2's far end: follows to the merged line's end
    # L5 stands at the very place L2 begins, so the first Extend stops there, as before N28 ("to the next intersection")
    first = modify.apply_extend(s, plan(s, "L1", "end"))
    assert (
        not first.joined and first.removed == ["d2"] and s.entities["L1"].end == pytest.approx((15, 0)) and ["L1.end", "L2"] in refs_of(s, "coincident")
    )  # held on the first curve through the place
    # the second goes on (U20) and joins L2; that hold is replaced, as every Extend replaces a point-on-curve hold
    result = modify.apply_extend(s, plan(s, "L1", "end"))
    assert result.pieces == ["L1"] and result.joined == "L2" and not result.closed and "L2" not in s.entities
    assert result.removed == ["d1"] and len(result.replaced) == 1
    assert refs_of(s, "horizontal") == [["L1"]] and refs_of(s, "collinear") == [] and refs_of(s, "parallel") == [["L1", "L6"]]
    assert sorted(refs_of(s, "coincident")) == [["L4.start", "L1.end"], ["L5.start", "L1"], ["P1", "L1"]]
    assert s.dimensions["d3"].refs == ["L6.start", "L1"] and s.dimensions["d4"].refs == ["L4.end", "L1.end"]
    report = solve_sketch(s)
    assert report.status == "ok" and report.redundant == [] and report.conflicting == []
    assert s.entities["L1"].start == pytest.approx((0, 0)) and s.entities["L1"].end == pytest.approx((30, 0))


def test_a_crossing_before_the_collinear_line_or_at_the_very_place_it_begins_is_reached_first_as_before():
    s = collinear()
    s.add_line((12, -5), (12, 5))  # L4, crossing the gap between the two lines
    assert plan(s, "L1", "end").target.other == "L4" and plan(s, "L1", "end").target.kind == ""
    s = collinear()
    s.add_line((15, -5), (15, 5))  # L4, crossing at the place L2 begins
    target = plan(s, "L1", "end").target
    assert target.kind == "" and target.point == pytest.approx((15, 0)) and target.other == "L4"


def test_a_collinear_line_behind_the_end_or_overlapping_the_line_is_not_joined_and_the_start_joins_one_behind_it():
    s = Sketch()
    s.add_line((0, 0), (10, 0))  # L1
    s.add_line((-30, 0), (-12, 0))  # L2, behind its start
    s.add_line((5, 0), (20, 0))  # L3, overlapping it
    assert plan(s, "L1", "end").refusal == "The line's extension meets no other curve, so there is nothing to extend to"
    target = plan(s, "L1", "start").target
    assert target.kind == "merge" and target.other == "L2" and target.point == pytest.approx((-30, 0))
    result = modify.apply_extend(s, plan(s, "L1", "start"))
    assert result.joined == "L2" and s.entities["L1"].start == pytest.approx((-30, 0)) and s.entities["L1"].end == pytest.approx((10, 0))
    assert sorted(s.entities) == ["L1", "L3"]


def test_a_line_that_begins_at_the_end_unjoined_is_merged_and_a_fixed_line_is_refused_in_plain_words():
    s = Sketch()
    s.add_line((0, 0), (10, 0))  # L1
    s.add_line((10, 0), (25, 0))  # L2, beginning where L1 ends, not joined to it
    assert plan(s, "L1", "end").target.kind == "merge"
    s.add_constraint("fix", ["L2"])
    editor, session = make(s)
    assert not editor.extend("L1", "end")
    assert editor.message == "The line it would join is fixed, so the two cannot be made one line"
    assert sorted(editor.sketch.entities) == ["L1", "L2"] and not session.pushed
    with pytest.raises(SketchError, match="The line it would join is fixed"):
        modify.merge_extend(editor.sketch, "L1", "end", "L2")


def two_arcs() -> Sketch:
    s = Sketch()
    s.add_arc((0, 0), 10, 0.0, math.pi / 2)  # A1: from (10, 0) round to (0, 10)
    s.add_arc((0, 0), 10, math.pi, 1.5 * math.pi)  # A2: from (-10, 0) round to (0, -10), on the same circle
    return s


def test_an_arc_extended_to_an_arc_of_the_same_circle_becomes_one_arc_with_one_radius():
    s = two_arcs()
    s.add_dimension("radius", ["A1"], 10.0)  # d1
    s.add_dimension("radius", ["A2"], 10.0)  # d2: the merged arc has one already: removed and named
    s.add_dimension("sweep", ["A2"], 90.0)  # d3: A2's own sweep: removed
    s.add_line((0, -10), (20, -10))  # L1, joined to A2's far end
    s.add_constraint("coincident", ["L1.start", "A2.end"], badge=False)
    editor, session = make(s)
    assert editor.extend("A1", "end")
    sketch = editor.sketch
    arc = sketch.entities["A1"]
    assert "A2" not in sketch.entities and arc.points()["start"] == pytest.approx((10, 0)) and arc.points()["end"] == pytest.approx((0, -10))
    assert arc.sweep == pytest.approx(1.5 * math.pi)
    assert list(sketch.dimensions) == ["d1"] and refs_of(sketch, "coincident") == [["L1.start", "A1.end"]]
    assert editor.message == "Extended this arc to join the other arc: one arc now; removed d2 (10 mm) and d3 (90 deg)"
    assert len(session.pushed) == 1
    report = solve_sketch(sketch)
    assert report.status == "ok" and report.redundant == []


def test_an_arc_turning_right_joins_the_arc_ahead_of_it_the_way_it_turns():
    """KB A23: an arc kept with a negative sweep (the tangent-arc tools') is read as drawn."""
    s = Sketch()
    s.add_arc((0, 0), 10, math.pi / 2, 0.0)  # A1: from (0, 10) clockwise to (10, 0)
    s.add_arc((0, 0), 10, -math.pi / 2, -math.pi / 4)  # A2: ahead of A1's end, clockwise
    target = plan(s, "A1", "end").target
    assert target.kind == "merge" and target.point == pytest.approx((0, -10), abs=1e-9)
    modify.apply_extend(s, plan(s, "A1", "end"))
    arc = s.entities["A1"]
    assert list(s.entities) == ["A1"] and arc.points()["start"] == pytest.approx((0, 10), abs=1e-9) and arc.points()["end"] == pytest.approx((0, -10), abs=1e-9)
    assert arc.sweep == pytest.approx(-math.pi)  # still turning right, half way round


def test_two_arcs_that_close_their_circle_become_a_circle():
    s = Sketch()
    s.add_arc((0, 0), 10, 0.0, math.pi)  # A1, the upper half
    s.add_arc((0, 0), 10, math.pi + 0.5, 2 * math.pi)  # A2, ending where A1 starts
    s.add_dimension("radius", ["A1"], 10.0)
    editor, session = make(s)
    assert editor.extend("A1", "end")
    sketch = editor.sketch
    assert list(sketch.entities) == ["C1"] and sketch.entities["C1"].type == "circle"
    assert sketch.entities["C1"].center == pytest.approx((0, 0)) and sketch.entities["C1"].radius == pytest.approx(10)
    assert sketch.dimensions["d1"].refs == ["C1"]
    assert editor.message == "Extended this arc to join the other arc: a circle now" and len(session.pushed) == 1


def closing_arc() -> Sketch:
    s = Sketch()
    s.add_arc((0, 0), 10, 0.0, math.pi / 2)  # A1: from (10, 0) round to (0, 10)
    s.add_circle((15, 0), 5)  # C1, touching A1's circle from outside at A1's start, and nowhere else
    return s


def test_an_arc_that_comes_round_to_a_curve_at_its_own_start_becomes_a_circle_keeping_its_centre_and_radius():
    s = closing_arc()
    s.add_line((10, 0), (10, -20))  # L1, joined to the arc's start; continued, it only touches the circle there
    s.add_circle((0, 0), 4)  # C2, concentric with the arc
    s.add_constraint("coincident", ["L1.start", "A1.start"], badge=False)
    s.add_constraint("concentric", ["A1", "C2"])
    s.add_constraint("tangent", ["A1", "C1"])
    s.add_dimension("radius", ["A1"], 10.0)  # d1: kept, on the circle
    s.add_dimension("sweep", ["A1"], 90.0)  # d2: removed
    s.add_dimension("distance", ["A1.center", "L1.end"], math.hypot(10, 20))  # d3: to the centre: follows
    target = plan(s, "A1", "end").target
    assert target.kind == "close" and target.point == pytest.approx((10, 0)) and target.u == pytest.approx(g2.TAU)
    editor, session = make(s)
    assert editor.extend("A1", "end")
    sketch = editor.sketch
    assert "A1" not in sketch.entities and list(sketch.entities)[0] == "C3"  # the circle where the arc was in the order
    circle = sketch.entities["C3"]
    assert circle.type == "circle" and circle.center == pytest.approx((0, 0), abs=1e-6) and circle.radius == pytest.approx(10)
    assert refs_of(sketch, "coincident") == [["L1.start", "C3"]]  # the line's end, joined to the arc's start, is held on the circle
    assert refs_of(sketch, "concentric") == [["C3", "C2"]] and refs_of(sketch, "tangent") == [["C3", "C1"]]
    assert sketch.dimensions["d1"].refs == ["C3"] and "d2" not in sketch.dimensions and sketch.dimensions["d3"].refs == ["C3.center", "L1.end"]
    assert editor.message == "Extended this arc all the way round: a circle now; removed d2 (90 deg)"
    assert len(session.pushed) == 1
    assert solve_sketch(sketch).status == "ok"


def test_the_start_of_an_arc_closes_the_same_way_and_an_arc_with_nothing_at_its_other_end_is_still_refused():
    s = Sketch()
    s.add_arc((0, 0), 10, 0.0, math.pi / 2)  # A1
    s.add_circle((0, 15), 5)  # C1, touching A1's circle at A1's end (0, 10)
    target = plan(s, "A1", "start").target
    assert target.kind == "close" and target.point == pytest.approx((0, 10))
    result = modify.apply_extend(s, plan(s, "A1", "start"))
    assert result.closed and result.pieces == ["C2"] and s.entities["C2"].type == "circle"
    alone = Sketch()
    alone.add_arc((0, 0), 10, 0.0, math.pi / 2)
    assert plan(alone, "A1", "end").refusal == "The arc's extension meets no other curve, so there is nothing to extend to"


def test_a_crossing_on_the_way_round_stops_the_arc_before_it_closes_and_the_preview_piece_runs_to_the_place_it_ends():
    s = closing_arc()
    s.add_line((-20, -3), (20, -3))  # L1, crossing the circle below the arc
    target = plan(s, "A1", "end").target
    assert target.kind == "" and target.other == "L1"
    s = closing_arc()
    piece = modify.extension_piece(s.entities["A1"], plan(s, "A1", "end"))  # what the hover highlights: the rest of the circle
    assert piece.points()["start"] == pytest.approx((0, 10)) and piece.points()["end"] == pytest.approx((10, 0)) and piece.sweep == pytest.approx(1.5 * math.pi)
    s = collinear()
    piece = modify.extension_piece(s.entities["L1"], plan(s, "L1", "end"))  # to the far end of the line it joins
    assert piece.start == pytest.approx((10, 0)) and piece.end == pytest.approx((30, 0))


def test_the_api_is_1_17_and_reaches_the_merge_through_its_modify_module():
    import jjcad.api as api
    from jjcad.api import sketch as api_sketch

    major, minor, _patch = (int(part) for part in api.API_VERSION.split("."))
    assert (major, minor) >= (1, 17) and "1.17.0" in api.__doc__ and "apply_extend" in api.__doc__
    s = collinear()
    result = api_sketch.modify.apply_extend(s, api_sketch.modify.plan_extend(s, api_sketch.geometry2d.CrossingCache(s), "L1", (9, 0)))
    assert result.joined == "L2" and api_sketch.geometry2d.Crossing(0.0, (0.0, 0.0), "L1", True).kind == ""


# -- N28's review (S142): the far end by its place along the way round, a lone Horizontal kept, every removal named ----


def test_a_long_arc_ahead_is_joined_to_its_far_end_along_the_way_round_not_its_nearer_end_as_the_crow_flies():
    """The review's blocker 1: A2's far end (355 degrees) lies nearer the moving end in a straight line than its near
    end (200 degrees); the merged arc must still run on through A2 to 355 degrees, as the preview shows."""
    s = Sketch()
    s.add_arc((0, 0), 10, 0.0, math.pi / 2)  # A1: 0 to 90 degrees
    s.add_arc((0, 0), 10, math.radians(200), math.radians(355))  # A2
    far = (10 * math.cos(math.radians(355)), 10 * math.sin(math.radians(355)))
    target = plan(s, "A1", "end").target
    assert target.kind == "merge" and target.point == pytest.approx(far)
    result = modify.apply_extend(s, plan(s, "A1", "end"))
    arc = s.entities["A1"]
    assert result.joined == "A2" and list(s.entities) == ["A1"]
    assert arc.points()["start"] == pytest.approx((10, 0)) and arc.points()["end"] == pytest.approx(far) and arc.sweep == pytest.approx(math.radians(355))


def test_a_short_arc_and_a_long_one_that_close_their_circle_become_a_circle():
    s = Sketch()
    s.add_arc((0, 0), 10, 0.0, math.radians(30))  # A1
    s.add_arc((0, 0), 10, math.radians(200), 2 * math.pi)  # A2, ending where A1 starts
    result = modify.apply_extend(s, plan(s, "A1", "end"))
    assert result.closed and result.joined == "A2" and [e.type for e in s.entities.values()] == ["circle"]


def test_merge_extend_refuses_a_curve_that_does_not_lie_ahead_of_the_end():
    s = collinear()
    with pytest.raises(SketchError, match="does not lie ahead of that end"):
        modify.merge_extend(s, "L1", "start", "L2")  # L2 lies beyond L1's end, not its start
    with pytest.raises(SketchError, match="does not lie ahead of that end"):
        modify.merge_extend(s, "L1", "end", "L3")  # L3 crosses the line; it is not on it


def test_the_other_lines_lone_horizontal_goes_to_the_merged_line():
    """The review's blocker 2: only a constraint that named both curves ties the merged curve to itself."""
    s = collinear()
    s.add_constraint("horizontal", ["L2"])  # L1 has none
    s.add_constraint("collinear", ["L1", "L2"])
    result = modify.apply_extend(s, plan(s, "L1", "end"))
    assert result.removed == [] and refs_of(s, "horizontal") == [["L1"]] and refs_of(s, "collinear") == []
    report = solve_sketch(s)
    assert report.status == "ok" and report.redundant == []


def test_every_constraint_and_dimension_the_merge_removes_is_named_and_a_dimension_on_the_moved_end_goes():
    """The review's majors 3 and 4: an Equal on the line merged away is removed and named, as Break names what a
    split removes (X14); a dimension to the moved end would pull the one line back to where its end was, so it is
    removed and named too, and the line ends at the other line's far end."""
    s = collinear()
    s.add_line((0, 20), (15, 20))  # L4, Equal to L2
    s.add_constraint("equal", ["L2", "L4"])
    s.add_dimension("distance", ["L4.start", "L1.end"], math.hypot(10, 20))  # d1, to the end that moves
    editor, session = make(s)
    assert editor.extend("L1", "end")
    sketch = editor.sketch
    assert sketch.entities["L1"].end == pytest.approx((30, 0)) and "L2" not in sketch.entities
    assert refs_of(sketch, "equal") == [] and "d1" not in sketch.dimensions
    assert editor.message.startswith("Extended this line to join the second line: one line now; removed ")
    assert "d1 (22.361 mm)" in editor.message and "Equal" in editor.message
    assert len(session.pushed) == 1


def test_a_hold_taken_off_the_end_by_a_merge_or_a_close_is_said_removed_not_replaced():
    s = Sketch()
    s.add_arc((0, 0), 10, 0.0, math.pi)  # A1, the upper half: what Trim leaves of a circle cut by a line
    s.add_line((-20, 0), (20, 0))  # L1 through both its ends
    s.add_constraint("coincident", ["A1.start", "L1"])
    s.add_constraint("coincident", ["A1.end", "L1"])
    editor, _session = make(s)
    assert editor.extend("A1", "end")
    assert [e.type for e in editor.sketch.entities.values()] == ["circle", "line"]
    assert "replaced" not in editor.message and editor.message.startswith(
        "Extended this arc all the way round: a circle now; removed the Coincident constraint"
    )


def test_a_construction_line_ahead_is_not_joined_to_a_normal_line():
    s = Sketch()
    s.add_line((0, 0), (10, 0))  # L1
    s.add_line((15, 0), (30, 0), linetype="construction")  # L2: of the other line type
    s.add_line((40, -5), (40, 5))  # L3
    target = plan(s, "L1", "end").target
    assert target.kind == "" and target.other == "L3"  # run through to the next crossing, as before N28


def test_the_plain_operation_refuses_to_take_an_arcs_end_to_its_own_other_end():
    """An add-on that follows plan_extend with Sketch.extend_entity (the API before 1.17) gets a plain refusal for a
    close crossing, not an arc of no sweep."""
    s = closing_arc()
    target = plan(s, "A1", "end").target
    assert target.kind == "close"
    with pytest.raises(SketchError, match="becomes a circle"):
        s.extend_entity("A1", "end", target.point)
    assert s.entities["A1"].sweep == pytest.approx(math.pi / 2)


def test_a_merge_that_leaves_an_equivalent_hold_twice_goes_through_and_says_which_is_already_satisfied():
    """The review's note 6, measured: the other line's Parallel to a horizontal line, beside the extended line's own
    Horizontal, is redundant on the one line; the edit is kept and the editor says so, as for any redundant edit."""
    s = Sketch()
    s.add_line((0, 0), (10, 0))  # L1
    s.add_line((15, 0), (30, 0))  # L2
    s.add_line((0, 12), (20, 12))  # L3
    s.add_constraint("horizontal", ["L1"])
    s.add_constraint("horizontal", ["L3"])
    s.add_constraint("parallel", ["L2", "L3"])
    editor, session = make(s)
    assert editor.extend("L1", "end") and len(session.pushed) == 1
    assert sorted(editor.sketch.entities) == ["L1", "L3"] and refs_of(editor.sketch, "parallel") == [["L1", "L3"]]
    assert editor.message == (
        "Extended this line to join the second line: one line now. "
        "The Parallel constraint between the first line and the second line is already satisfied by the other constraints."
    )


# -- N28's review, round 2 (S143) ---------------------------------------------------------------------------------------


@pytest.mark.parametrize("points", [["L1.start", "L2.end"], ["L1.end", "L2.end"]])
def test_a_horizontal_between_a_point_of_each_line_becomes_the_merged_lines_horizontal(points):
    """Round 2's blocker: being one line does not satisfy a Horizontal between that line's two ends; it makes the line
    horizontal, so it stays, as the line's own Horizontal."""
    s = collinear()
    s.add_constraint("horizontal", points)
    result = modify.apply_extend(s, plan(s, "L1", "end"))
    assert result.removed == [] and result.joined == "L2"
    assert refs_of(s, "horizontal") == [["L1"]]
    report = solve_sketch(s)
    assert report.status == "ok" and report.redundant == []


def test_a_constraint_left_naming_one_point_twice_is_removed_and_named():
    s = two_arcs()
    s.add_line((-20, -20), (20, -20))  # L1
    s.add_constraint("symmetric", ["A2.center", "A1.center", "L1"])  # the two centres become one point
    result = modify.apply_extend(s, plan(s, "A1", "end"))
    assert refs_of(s, "symmetric") == [] and len(result.removed) == 1


def test_an_arc_extended_at_its_start_joins_the_arc_behind_it_to_that_arcs_far_end():
    """Round 2's major: from A1's start the way round runs backwards; A2's 200 degree end is met first and its 100
    degree end is the far one, though it lies nearer A1's start as the crow flies."""
    s = Sketch()
    s.add_arc((0, 0), 10, 0.0, math.pi / 2)  # A1: 0 to 90 degrees
    s.add_arc((0, 0), 10, math.radians(100), math.radians(200))  # A2
    far = (10 * math.cos(math.radians(100)), 10 * math.sin(math.radians(100)))
    target = plan(s, "A1", "start").target
    assert target.kind == "merge" and target.point == pytest.approx(far)
    piece = modify.extension_piece(s.entities["A1"], plan(s, "A1", "start"))  # the preview: from the far end round to A1's start
    assert piece.points()["start"] == pytest.approx(far) and piece.points()["end"] == pytest.approx((10, 0))
    result = modify.apply_extend(s, plan(s, "A1", "start"))
    arc = s.entities["A1"]
    assert result.joined == "A2" and list(s.entities) == ["A1"]
    assert arc.points()["start"] == pytest.approx(far) and arc.points()["end"] == pytest.approx((0, 10)) and arc.sweep == pytest.approx(math.radians(350))


def test_an_arc_turning_right_extended_at_its_start_joins_the_arc_behind_it():
    s = Sketch()
    s.add_arc((0, 0), 10, math.pi / 2, 0.0)  # A1: from (0, 10) clockwise to (10, 0)
    s.add_arc((0, 0), 10, math.radians(100), math.radians(200))  # A2, behind A1's start the way A1 turns
    far = (10 * math.cos(math.radians(200)), 10 * math.sin(math.radians(200)))
    assert plan(s, "A1", "start").target.point == pytest.approx(far)
    modify.apply_extend(s, plan(s, "A1", "start"))
    arc = s.entities["A1"]
    assert list(s.entities) == ["A1"] and arc.points()["start"] == pytest.approx(far) and arc.points()["end"] == pytest.approx((10, 0))
    assert arc.sweep == pytest.approx(-math.radians(200))  # still turning right


def test_two_arcs_close_their_circle_from_an_arcs_start_too_and_an_arc_off_the_circle_is_refused():
    s = Sketch()
    s.add_arc((0, 0), 10, 0.0, math.radians(30))  # A1
    s.add_arc((0, 0), 10, math.radians(30), math.radians(300))  # A2, beginning where A1 ends
    result = modify.apply_extend(s, plan(s, "A1", "start"))
    assert result.closed and result.joined == "A2" and [e.type for e in s.entities.values()] == ["circle"]
    s = two_arcs()
    s.add_arc((0, 0), 12, 2.0, 3.0)  # A3, on another circle
    with pytest.raises(SketchError, match="does not lie ahead of that end"):
        modify.merge_extend(s, "A1", "end", "A3")
    with pytest.raises(SketchError, match="has no end called 'middle'"):
        modify.merge_extend(s, "A1", "middle", "A2")
