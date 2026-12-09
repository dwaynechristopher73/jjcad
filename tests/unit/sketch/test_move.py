"""Chunk 5 item 9: Move/Copy through ``SketchEditor.move`` and ``core.sketch.move``, headless (reference 6.7, 14.14;
U40, U64; P20; departure 41; decision 39; spike I's method in ``core.sketch.relocate``). Translate keeps every
constraint and lands exactly, held short moves the selection whole as far as the constraints allow or is refused,
never stretching it, and drops nothing (X15); an offset source moved alone takes its copy along (X15); Rotate removes exactly the links to the rest that forbid the turn and names them, keeps the joints
and the dimensions among the selection, and turns a whole slot dropping only its Horizontal (the held solve reads
"ok" there and the residuals judge it); a fixed entity among the selection moves with it and stays fixed, and a
copy of it keeps the Fix; Create Copy leaves the originals and copies the constraints and plain-number dimensions
among the selection, not the links to the rest nor an expression-driven dimension, which is named; Point to Point
and Point to Position land exactly, the sketch origin accepted as a pick; Free Move shifts and turns a free line
exactly, and with a turn drops the constraints that forbid it as Rotate does while with no turn it keeps them
(decision 40, U65); the refusals change nothing; undo in one step. The solver's view of the
turned shapes is solver cases 178 and 179 (``cases/_make_chunk5_move_cases.py``); the dialog, the tool and the
manipulator on the real window are ``tests/ui/sketch/test_sketch_chunk5_move.py``'s."""

from __future__ import annotations

import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

from jjcad.core.sketch import Sketch
from jjcad.core.sketch import move as mv
from jjcad.core.sketch.pattern import members
from tests.unit.sketch.cases._make_chunk5_move_cases import cases as rotate_cases
from tests.unit.sketch.cases._make_chunk5_move_cases import dimensioned_rectangle, straight_slot
from tests.unit.sketch.conftest import rectangle
from tests.unit.sketch.test_constraints import make
from tests.unit.sketch.test_pattern import rect, the_pattern

IDS = ["L1", "L2", "L3", "L4"]
TURN = math.radians(30)


def square() -> Sketch:
    s = Sketch()
    rectangle(s, 10.0, 10.0, 20.0, 20.0)  # L1 bottom, L2 right, L3 top, L4 left; joints, two Horizontals, two Verticals
    return s


def types_of(sketch: Sketch) -> list[str]:
    return sorted(c.type for c in sketch.constraints.values())


def close(a, b, tol: float = 1e-6) -> bool:
    return math.dist(a, b) <= tol


def test_translate_keeps_every_constraint_moves_the_selection_exactly_and_is_one_undo_step():
    editor, session = make(square())
    width = editor.add_dimension("distance", ["L1.start", "L1.end"])
    assert width is not None and width.value == 20.0
    before, pushed, constraints = editor.report.dof, len(session.pushed), types_of(editor.sketch)
    assert editor.move(IDS, mv.MoveSpec("translate", 15.0, 5.0)), editor.message
    s = editor.sketch
    assert s.entities["L1"].start == (25.0, 15.0) and s.entities["L3"].start == (45.0, 35.0)  # exactly the shift
    assert types_of(s) == constraints and s.dimensions[width.id].value == 20.0  # every constraint kept, the dimension unchanged (6.7, 14.14)
    assert editor.report.status == "ok" and editor.report.dof == before and editor.report.redundant == []
    assert editor.message == "Moved 4 objects 15 mm along X and 5 mm along Y", editor.message
    assert len(session.pushed) == pushed + 1 and session.pushed[-1].label == "Move/Copy (Sketch1)"  # one undo step
    session.pushed[-1].undo()
    assert next(e for e in editor.feature.params["entities"] if e["id"] == "L1")["start"] == [10.0, 10.0]


def test_translate_held_by_a_joint_to_a_fixed_outside_line_moves_the_selection_whole_or_not_at_all():
    """X15 (finding 7; KB 7.17 step 4): a move the constraints hold short moves the selection whole, as far as they
    allow, or not at all, never stretching it. The square's corner is joined to a fixed line's end, so no part of the
    move is allowed: refused, nothing changed. Before: the corner stayed and the rest slid, the square shrunk 7.5 by
    2.5 mm ("Moved 4 objects as far as its constraints allow: 7.5 mm along X and 2.5 mm along Y")."""
    editor, session = make(square())
    s = editor.sketch
    s.add_line((40.0, -10.0), (30.0, 10.0))  # L5, fixed, its end on the corner (30, 10)
    s.add_constraint("coincident", ["L5.end", "L1.end"], badge=False)
    s.add_constraint("fix", ["L5"])
    editor.commit("Test geometry")
    before, pushed = editor.sketch.to_params(), len(session.pushed)
    assert not editor.move(IDS, mv.MoveSpec("translate", 15.0, 5.0))
    assert editor.message == "4 objects cannot move that way: their constraints hold them where they are", editor.message
    assert editor.sketch.to_params() == before and len(session.pushed) == pushed


def test_a_move_held_by_a_chain_s_reach_goes_whole_as_far_as_the_chain_reaches():
    """X15's review (major): the "as far as allowed" half. The square's corner (20, 0) hangs from the origin by two
    dimensioned lines of sqrt(125) mm each (an elbow at (10, 5)), so it can reach 2 sqrt(125) = 22.3607 mm out;
    asked 10 mm out along X, the square goes whole until the chain is straight, 2.3607 mm, its sides kept, nothing
    dropped, one undo step, the message's figures the square's own."""
    s = Sketch()
    rectangle(s, 20.0, 0.0, 20.0, 20.0)  # L1 bottom from the corner (20, 0)
    s.add_line((0.0, 0.0), (10.0, 5.0))  # L5
    s.add_line((10.0, 5.0), (20.0, 0.0))  # L6
    s.add_constraint("coincident", ["origin", "L5.start"], badge=False)
    s.add_constraint("coincident", ["L5.end", "L6.start"], badge=False)
    s.add_constraint("coincident", ["L6.end", "L1.start"], badge=False)
    s.add_dimension("distance", ["L5.start", "L5.end"], math.sqrt(125.0))
    s.add_dimension("distance", ["L6.start", "L6.end"], math.sqrt(125.0))
    editor, session = make(s)
    constraints, pushed = types_of(editor.sketch), len(session.pushed)
    assert editor.move(IDS, mv.MoveSpec("translate", 10.0, 0.0)), editor.message
    sk = editor.sketch
    reach = 2 * math.sqrt(125.0)
    assert abs(sk.entities["L1"].start[0] - reach) < 1e-4 and abs(sk.entities["L1"].start[1]) < 1e-9  # the chain straight
    x0 = sk.entities["L1"].start[0]
    assert close(sk.entities["L1"].end, (x0 + 20.0, 0.0), 1e-9) and close(sk.entities["L3"].end, (x0, 20.0), 1e-9)  # whole, its sides kept
    assert types_of(sk) == constraints and len(session.pushed) == pushed + 1
    assert editor.message.startswith("Moved 4 objects as far as their constraints allow: 2.36"), editor.message
    assert editor.message.endswith("along X and 0 mm along Y; asked for 10 mm along X and 0 mm along Y"), editor.message


def test_moving_an_offset_source_alone_takes_its_copy_along_and_keeps_the_link():
    """X15's review (major): Move/Copy's held solve met the offset copy where it was while its source had moved, as
    Scale's did (finding 4, S164). A1 moved alone 5 mm along X and 3 along Y: its copy goes with it, L1 follows
    by its joint, the joint, the link and its dimension kept, the dof unchanged."""
    from tests.unit.sketch.test_scale import line_and_tangent_arc

    editor, _session = make(line_and_tangent_arc("right"))
    assert editor.offset("L1", 2.0, -1, "one", "2"), editor.message
    dof = editor.report.dof
    assert editor.move(["A1"], mv.MoveSpec("translate", 5.0, 3.0)), editor.message
    assert editor.message == "Moved this arc 5 mm along X and 3 mm along Y", editor.message
    s = editor.sketch
    assert close(s.entities["A1"].center, (15.146, -1.914)) and close(s.entities["A2"].center, s.entities["A1"].center)
    assert any(c.type == "offset" for c in s.constraints.values()) and len(s.dimensions) == 1
    assert close(s.entities["L1"].end, s.entities["A1"].start) and editor.report.dof == dof and editor.report.redundant == []


@pytest.mark.parametrize("depth", [1, 2], ids=["offset", "offset-of-the-offset"])
@pytest.mark.parametrize("turn", ["right", "left"])
@pytest.mark.parametrize("rise", [3.0, 8.0, 12.0, 30.0, -30.0])
def test_an_offset_source_a_move_drags_along_takes_its_copy_to_the_right_side_however_far(turn, rise, depth):
    """S166: A1 moved alone drags L1 along by its joint, and L1's copy L2 was left to the held solve from its old place. Past
    that place, 2 mm above L1, it landed on the far side: at 8 mm below L1 and 4 mm off A2 under a message that said done,
    from 12 mm the move held short. Each copy stays 2 mm out on its own side, joined to the next, the whole way."""
    from tests.unit.sketch.test_scale import line_and_tangent_arc

    editor, _session = make(line_and_tangent_arc(turn))
    assert editor.offset("L1", 2.0, -1, "one", "2"), editor.message
    if depth == 2:
        assert editor.offset("L2", 2.0, -1, "one", "2"), editor.message  # L3 and A3, a copy of the copy (N9's review, blocker 2)
    dof = editor.report.dof
    assert editor.move(["A1"], mv.MoveSpec("translate", 0.0, rise)), editor.message
    assert editor.message == f"Moved this arc 0 mm along X and {rise:g} mm along Y", editor.message
    s = editor.sketch
    assert close(s.entities["A1"].center, (10.146, -4.914 + rise)) and close(s.entities["A2"].center, s.entities["A1"].center)
    assert abs(s.entities["L1"].start[1] - (7.086 + rise)) < 1e-6 and abs(s.entities["L2"].start[1] - (9.086 + rise)) < 1e-6
    assert close(s.entities["L2"].end, (10.146, 9.086 + rise)) and s.entities["A2"].radius == pytest.approx(14.0)
    if depth == 2:
        assert abs(s.entities["L3"].start[1] - (11.086 + rise)) < 1e-6 and close(s.entities["L3"].end, (10.146, 11.086 + rise))
        assert s.entities["A3"].radius == pytest.approx(16.0) and close(s.entities["A3"].center, s.entities["A1"].center)
    assert editor.report.status == "ok" and editor.report.dof == dof and editor.report.redundant == []
    assert sum(c.type == "offset" for c in s.constraints.values()) == depth and len(s.dimensions) == depth


@pytest.mark.parametrize("rise", [12.1, 30.0, 300.0])
def test_a_line_joined_and_tangent_to_a_moved_arc_goes_with_it_however_far(rise):
    """N9's spike: S166's 12 mm is the arc's radius and needs no offset. A tangent's side is read from where a solve starts,
    so L1 left where it stood could not reach A1 once A1's centre had crossed it, and the move held short."""
    from tests.unit.sketch.test_scale import line_and_tangent_arc

    editor, _session = make(line_and_tangent_arc("right"))
    constraints = types_of(editor.sketch)
    assert editor.move(["A1"], mv.MoveSpec("translate", 0.0, rise)), editor.message
    assert editor.message == f"Moved this arc 0 mm along X and {rise:g} mm along Y", editor.message
    s = editor.sketch
    assert close(s.entities["L1"].end, s.entities["A1"].start) and abs(s.entities["L1"].start[1] - (7.086 + rise)) < 1e-6
    assert types_of(s) == constraints and editor.report.status == "ok"


def test_the_second_start_leaves_what_a_fix_holds():
    """The line's far end is fixed, so nothing joined to it can go along: the arc's move is held as it was before N9."""
    from tests.unit.sketch.test_scale import line_and_tangent_arc

    s = line_and_tangent_arc("right")
    s.add_constraint("fix", ["L1.start"])
    editor, session = make(s)
    before, pushed = editor.sketch.to_params(), len(session.pushed)
    assert not editor.move(["A1"], mv.MoveSpec("translate", 0.0, 30.0))
    assert editor.message == "This arc cannot move that way: its constraints hold it where it is", editor.message
    assert editor.sketch.to_params() == before and len(session.pushed) == pushed


@pytest.mark.parametrize("fixed", ["L2", "A2", "L2.start"])
@pytest.mark.parametrize("rise", [4.0, 8.0, 30.0])
def test_a_fixed_copy_stays_where_it_is_and_the_move_is_held(fixed, rise):
    """N9's review, blocker 1: the seat wrote a fixed copy at its new place, and a Fix pins what it finds when the solve is
    built, so the fixed copy went with the move under a message that said done. And 4 mm up puts L1 exactly 2 mm above the
    fixed L2, the link's distance met from the far side, which the solve reads ok: the slide stopped there (S35)."""
    from tests.unit.sketch.test_scale import line_and_tangent_arc

    editor, session = make(line_and_tangent_arc("right"))
    assert editor.offset("L1", 2.0, -1, "one", "2"), editor.message
    editor.sketch.add_constraint("fix", [fixed])
    editor.commit("Test geometry")
    before, pushed = editor.sketch.to_params(), len(session.pushed)
    assert not editor.move(["A1"], mv.MoveSpec("translate", 0.0, rise))
    assert editor.message == "This arc cannot move that way: its constraints hold it where it is", editor.message
    assert editor.sketch.to_params() == before and len(session.pushed) == pushed


def test_a_dragged_arc_that_shrinks_past_the_offset_is_held_short_and_the_sketch_stays_whole():
    """N9's review, major: A1's centre is fixed, so L1 dragged down shrinks it, and its inner copy, 10 mm in, would reach a
    radius of zero and less, which the solver cannot load: a raw ``SolverError`` out of the tool with the sketch half moved.
    A1 is R12 and A2 R2, so 2 mm is the most the move can take."""
    from tests.unit.sketch.test_scale import line_and_tangent_arc

    s = line_and_tangent_arc("right")
    s.add_constraint("fix", ["A1.center"])
    editor, _session = make(s)
    assert editor.offset("L1", 10.0, 1, "one", "10"), editor.message
    assert editor.sketch.entities["A2"].radius == pytest.approx(2.0)
    assert editor.move(["L1"], mv.MoveSpec("translate", 0.0, -5.0)), editor.message
    assert editor.message.startswith("Moved this line as far as its constraints allow: 0 mm along X and -"), editor.message
    moved = editor.sketch
    assert 0.0 < moved.entities["A2"].radius < 2.0 and moved.entities["A1"].radius == pytest.approx(moved.entities["A2"].radius + 10.0)
    assert editor.report.status == "ok"


def test_a_link_already_on_the_far_side_does_not_hold_a_move_of_something_else():
    """N9's review, round 2, blocker: the side check read every link in the sketch, so one already on its far side, which a
    Rotate or an older file can leave and a solve reads ok, refused every move: a free circle "cannot move that way"."""
    s = Sketch()
    s.add_line((0.0, 0.0), (10.0, 0.0))  # L1
    editor, _session = make(s)
    assert editor.offset("L1", 2.0, 1, "one", "2"), editor.message
    copy = editor.sketch.entities["L2"]
    copy.start, copy.end = (copy.start[0], -copy.start[1]), (copy.end[0], -copy.end[1])  # the same distance, the far side
    editor.sketch.add_circle((30.0, 30.0), 5.0)  # C1
    editor.commit("Test geometry")
    assert editor.move(["C1"], mv.MoveSpec("translate", 5.0, 5.0)), editor.message
    assert editor.sketch.entities["C1"].center == (35.0, 35.0)


def test_an_inner_copy_that_would_pass_through_its_source_is_held_short():
    """N9's review, round 2, major: both sides offset, A1's centre fixed, so L1 dragged down shrinks A1. Past 10 mm the inner
    link collapses and the outer one still seats A1, so the inner copy, left at R10 against a source of R1, solved to the
    outside of it, 4 mm off its line, under a message that said done. The side check holds the move near 10 mm."""
    from tests.unit.sketch.test_scale import line_and_tangent_arc

    s = line_and_tangent_arc("right")
    s.add_constraint("fix", ["A1.center"])
    editor, _session = make(s)
    assert editor.offset("L1", 2.0, 1, "two", "2"), editor.message
    arcs = [e for e in editor.sketch.entities.values() if e.type == "arc" and e.id != "A1"]
    inner = min(arcs, key=lambda arc: arc.radius).id
    assert editor.move(["L1"], mv.MoveSpec("translate", 0.0, -11.0)), editor.message
    assert editor.message.startswith("Moved this line as far as its constraints allow: 0 mm along X and -"), editor.message
    moved = editor.sketch
    assert 0.0 < moved.entities[inner].radius < moved.entities["A1"].radius and editor.report.status == "ok"


def test_a_move_held_past_a_tangents_crossing_goes_as_far_as_the_chain_reaches():
    """N9's review, note 2: L1's far end hangs from the origin by a dimensioned line, so it can rise until that line stands
    upright, 23.469 mm. The slide started each share from the plain place and stopped at the crossing, 12 mm."""
    from tests.unit.sketch.test_scale import line_and_tangent_arc

    s = line_and_tangent_arc("right")
    reach = math.hypot(29.722, 7.086)
    s.add_line((0.0, 0.0), (-29.722, 7.086))  # L2
    s.add_constraint("coincident", ["origin", "L2.start"], badge=False)
    s.add_constraint("coincident", ["L2.end", "L1.start"], badge=False)
    s.add_dimension("distance", ["L2.start", "L2.end"], reach)
    editor, _session = make(s)
    assert editor.move(["A1"], mv.MoveSpec("translate", 0.0, 30.0)), editor.message
    assert editor.message.startswith("Moved this arc as far as its constraints allow: 0 mm along X and 23.4"), editor.message
    assert abs(editor.sketch.entities["L1"].start[1] - reach) < 1e-3 and close(editor.sketch.entities["L1"].end, editor.sketch.entities["A1"].start)


def test_a_line_held_by_a_dimension_moves_whole_where_it_may_and_not_at_all_where_it_may_not():
    """X15 (finding 7): a line with no constraints of its own, its start held 40 mm above the origin by a vertical
    distance. Moved 10 mm along Y it turned and grew from 20 to 22.36 mm, the message's figures its midpoint's; now
    refused, nothing changed. Moved along X, which the dimension allows, it goes the whole way, its length kept."""
    s = Sketch()
    s.add_line((-45.0, 40.0), (-25.0, 40.0))  # L1
    s.add_dimension("distance_y", ["origin", "L1.start"], 40.0)  # d1
    editor, session = make(s)
    before, pushed = editor.sketch.to_params(), len(session.pushed)
    assert not editor.move(["L1"], mv.MoveSpec("translate", 0.0, 10.0))
    assert editor.message == "This line cannot move that way: its constraints hold it where it is", editor.message
    assert editor.sketch.to_params() == before and len(session.pushed) == pushed
    assert editor.move(["L1"], mv.MoveSpec("translate", 10.0, 0.0)), editor.message
    assert editor.sketch.entities["L1"].start == (-35.0, 40.0) and editor.sketch.entities["L1"].end == (-15.0, 40.0)
    assert editor.message == "Moved this line 10 mm along X and 0 mm along Y", editor.message


def test_rotate_drops_exactly_the_links_that_forbid_it_names_them_and_keeps_the_constraints_and_dimensions_among_the_selection():
    s = Sketch()
    ids = dimensioned_rectangle(s)  # spike I's case: 40 x 20, H and V, width and height, a corner joined to a fixed outside line L5
    editor, session = make(s)
    pushed = len(session.pushed)
    assert editor.move(ids, mv.MoveSpec("rotate", angle=TURN)), editor.message
    s = editor.sketch
    assert types_of(s) == ["coincident"] * 4 + ["fix"]  # the two Horizontals, two Verticals and the joint to L5 went; the corner joints and L5's own Fix stay
    assert sorted(d.value for d in s.dimensions.values()) == [20.0, 40.0]  # both dimensions kept, unchanged
    c, t = math.cos(TURN), math.sin(TURN)
    cx, cy = 20.0, 10.0  # the centre of the selection, the default pivot
    for ref, (x, y) in {"L1.start": (0.0, 0.0), "L1.end": (40.0, 0.0), "L2.end": (40.0, 20.0), "L3.end": (0.0, 20.0)}.items():
        assert close(s.point(ref), (cx + c * (x - cx) - t * (y - cy), cy + t * (x - cx) + c * (y - cy))), ref
    assert s.entities["L5"].start == (80.0, -30.0) and s.entities["L5"].end == (40.0, 0.0)  # the rest untouched
    assert editor.report.status == "ok" and editor.report.dof == 6 and editor.report.redundant == []
    assert editor.message.startswith("Rotated 4 objects 30 degrees about the centre of the selection; removed the Horizontal constraints"), editor.message
    assert "the Vertical constraints" in editor.message and "the Coincident constraint joining" in editor.message  # departure 41, U40
    assert len(session.pushed) == pushed + 1


def test_rotate_of_a_whole_slot_drops_only_its_horizontal_and_turns_it():
    """The selection is the whole sketch: with every parameter held PlaneGCS reports the held solve "ok" and skips
    the violated Horizontal (KB A5, A6), so ``relocate.settle`` judges an "ok" solve by its residuals too."""
    s = Sketch()
    ids = straight_slot(s)
    editor, _session = make(s)
    before = types_of(editor.sketch)
    assert editor.move(ids, mv.MoveSpec("rotate", angle=TURN, pivot_ref="L3.start")), editor.message
    s = editor.sketch
    assert types_of(s) == [t for t in before if t != "horizontal"] and before.count("horizontal") == 1
    line = s.entities["L3"]
    assert close(line.start, (0.0, 0.0)) and math.isclose(math.atan2(line.end[1] - line.start[1], line.end[0] - line.start[0]), TURN, abs_tol=1e-9)
    assert editor.report.status == "ok" and editor.report.dof == 3 and editor.report.redundant == []
    assert editor.message == "Rotated 5 objects 30 degrees about this line's start; removed the Horizontal constraint on the third line", editor.message


def test_a_fixed_entity_among_the_selection_moves_with_it_and_stays_fixed_and_a_copy_of_it_keeps_the_fix():
    """Decision 39, U64: a fixed entity the user selected goes with the selection and holds its new place."""
    editor, _session = make(Sketch())
    editor.sketch.add_line((0.0, 0.0), (10.0, 0.0))  # L1, free
    editor.sketch.add_line((0.0, 20.0), (10.0, 25.0))  # L2, fixed
    editor.sketch.add_constraint("fix", ["L2"])
    editor.commit("Test geometry")
    assert editor.report.dof == 4
    assert editor.move(["L1", "L2"], mv.MoveSpec("translate", 10.0, 0.0)), editor.message
    s = editor.sketch
    assert s.entities["L2"].start == (10.0, 20.0) and s.entities["L2"].end == (20.0, 25.0) and types_of(s) == ["fix"]
    assert editor.report.status == "ok" and editor.report.dof == 4 and "removed" not in editor.message  # the Fix holds the new place
    assert editor.move(["L1", "L2"], mv.MoveSpec("rotate", angle=math.pi / 2, pivot_ref="origin")), editor.message
    s = editor.sketch
    assert close(s.entities["L2"].start, (-20.0, 10.0)) and close(s.entities["L2"].end, (-25.0, 20.0)) and types_of(s) == ["fix"]
    assert editor.message == "Rotated 2 objects 90 degrees about the sketch origin", editor.message  # nothing removed: the Fix went with the line
    assert editor.move(["L1", "L2"], mv.MoveSpec("translate", 0.0, -40.0, copy=True)), editor.message
    s = editor.sketch
    assert types_of(s) == ["fix", "fix"] and close(s.entities["L4"].start, (-20.0, -30.0))  # the copy of the fixed line is fixed too
    assert close(s.entities["L2"].start, (-20.0, 10.0)) and editor.report.status == "ok"


def test_create_copy_leaves_the_originals_and_copies_the_constraints_and_plain_dimensions_among_the_selection_not_the_links_to_the_rest():
    editor, session = make(square())
    s = editor.sketch
    s.add_line((40.0, -10.0), (30.0, 10.0))  # L5, outside and free, joined to the corner: a link to the rest
    s.add_constraint("coincident", ["L5.end", "L1.end"], badge=False)
    s.add_line((40.0, 30.0), (60.0, 30.0))  # L6, outside, parallel to L1: a link to the rest
    s.add_constraint("parallel", ["L1", "L6"])
    editor.commit("Test geometry")
    width = editor.add_dimension("distance", ["L1.start", "L1.end"])
    height = editor.add_dimension("distance", ["L2.start", "L2.end"])
    assert width is not None and height is not None and editor.set_dimension_expression(height.id, width.id), editor.message  # the height follows the width
    before, pushed = editor.sketch.to_params(), len(session.pushed)
    assert editor.move(IDS, mv.MoveSpec("translate", 40.0, 0.0, copy=True)), editor.message
    s = editor.sketch
    for e in before["entities"]:
        assert s.entities[e["id"]].to_dict() == e  # the originals stay where they were
    copies = [i for i in s.entities if i not in {e["id"] for e in before["entities"]}]
    assert len(copies) == 4 and close(s.entities[copies[0]].start, (50.0, 10.0)) and close(s.entities[copies[2]].start, (70.0, 30.0))
    own = [c for c in s.constraints.values() if all(s.entity_of(r) in copies for r in c.refs)]
    assert sorted(c.type for c in own) == ["coincident"] * 4 + ["horizontal"] * 2 + ["vertical"] * 2  # the constraints among the selection
    assert all(not c.badge for c in own if c.type == "coincident")  # the joints copied without their badges, as the originals
    assert not any(c.type == "parallel" and any(s.entity_of(r) in copies for r in c.refs) for c in s.constraints.values())  # no link to the rest
    assert not any("L5.end" in c.refs and any(s.entity_of(r) in copies for r in c.refs) for c in s.constraints.values())
    new = [d for d in s.dimensions.values() if d.id not in (width.id, height.id)]
    assert len(new) == 1 and new[0].type == "distance" and new[0].value == 20.0 and mv.plain_number(new[0].expr) is not None and new[0].id == "d3"
    assert all(s.entity_of(r) in copies for r in new[0].refs)
    assert editor.report.status == "ok"
    assert editor.message == f"Copied 4 objects 40 mm along X and 0 mm along Y; the copy keeps 8 constraints and d3 (20 mm); {height.id} (20 mm) stays on the original only, driven by an expression", editor.message
    assert len(session.pushed) == pushed + 1
    session.pushed[-1].undo()
    assert len(editor.feature.params["entities"]) == 6


def test_point_to_point_and_point_to_position_land_exactly_and_the_sketch_origin_is_accepted_as_a_pick():
    editor, _session = make(square())
    assert editor.move(IDS, mv.MoveSpec("point_to_point", from_ref="L1.start", to_ref="origin")), editor.message
    s = editor.sketch
    assert s.entities["L1"].start == (0.0, 0.0) and s.entities["L3"].start == (20.0, 20.0)
    assert editor.message == "Moved 4 objects from the first line's start onto the sketch origin: -10 mm along X and -10 mm along Y", editor.message
    assert editor.move(IDS, mv.MoveSpec("point_to_position", from_ref="L2.end", position=(5.0, 7.0))), editor.message
    s = editor.sketch
    assert s.entities["L2"].end == (5.0, 7.0) and s.entities["L1"].start == (-15.0, -13.0)
    assert editor.message == "Moved 4 objects so the second line's end lies at (5 mm, 7 mm)", editor.message
    assert editor.report.status == "ok" and editor.report.dof == 4
    assert editor.move_refusal(IDS, mv.MoveSpec("point_to_point", from_ref="L1.start", to_ref="L4.end")) == "The two points are at the same place; nothing to move"


def test_free_move_shifts_and_turns_a_free_line_exactly():
    editor, _session = make(Sketch())
    editor.sketch.add_line((0.0, 0.0), (10.0, 0.0))  # L1
    editor.commit("Test geometry")
    assert editor.move(["L1"], mv.MoveSpec("free", 5.0, 5.0, math.radians(45))), editor.message  # the turn about the line's centre, then the shift
    line = editor.sketch.entities["L1"]
    assert close(((line.start[0] + line.end[0]) / 2, (line.start[1] + line.end[1]) / 2), (10.0, 5.0))
    assert math.isclose(math.atan2(line.end[1] - line.start[1], line.end[0] - line.start[0]), math.radians(45), abs_tol=1e-9)
    assert editor.message == "Moved this line 5 mm along X and 5 mm along Y, turned 45 degrees about the centre of the selection", editor.message


def test_a_free_move_with_a_turn_drops_the_constraints_that_forbid_it_as_rotate_does_and_one_with_no_turn_keeps_them():
    """Decision 40, U65: a Free Move whose angle is not zero drops the blockers and names them (Rotate's rule); X and Y
    alone honour the constraints as Translate does."""
    editor, _session = make(Sketch())
    editor.sketch.add_line((0.0, 0.0), (10.0, 0.0))  # L1, held horizontal by a constraint
    editor.sketch.add_constraint("horizontal", ["L1"])
    editor.commit("Test geometry")
    assert editor.move(["L1"], mv.MoveSpec("free", 10.0, 0.0, TURN)), editor.message  # 30 degrees about its centre, then 10 mm along X
    line = editor.sketch.entities["L1"]
    assert types_of(editor.sketch) == []  # the Horizontal forbade the turn: dropped, as Rotate drops it (U40, U65)
    assert close(((line.start[0] + line.end[0]) / 2, (line.start[1] + line.end[1]) / 2), (15.0, 0.0))
    assert math.isclose(math.atan2(line.end[1] - line.start[1], line.end[0] - line.start[0]), TURN, abs_tol=1e-9)
    assert editor.report.status == "ok" and editor.report.dof == 4
    assert editor.message == "Moved this line 10 mm along X and 0 mm along Y, turned 30 degrees about the centre of the selection; removed the Horizontal constraint on this line", editor.message
    editor, _session = make(Sketch())
    editor.sketch.add_line((0.0, 0.0), (10.0, 0.0))
    editor.sketch.add_constraint("horizontal", ["L1"])
    editor.commit("Test geometry")
    assert editor.move(["L1"], mv.MoveSpec("free", 10.0, 0.0)), editor.message  # no turn: the constraints are honoured, as Translate does
    line = editor.sketch.entities["L1"]
    assert types_of(editor.sketch) == ["horizontal"] and line.start == (10.0, 0.0) and line.end == (20.0, 0.0)
    assert editor.report.status == "ok" and editor.report.dof == 3
    assert editor.message == "Moved this line 10 mm along X and 0 mm along Y", editor.message


def test_the_refusals_are_plain_english_and_change_nothing():
    editor, session = make(square())
    before, pushed = editor.sketch.to_params(), len(session.pushed)
    cases = [
        (((), mv.MoveSpec("translate", 1.0, 0.0)), "Select the objects to move"),
        ((tuple(IDS), mv.MoveSpec("slide", 1.0, 0.0)), "There is no move type called 'slide'"),
        ((tuple(IDS), mv.MoveSpec("translate")), "Nothing to move: type a distance or an angle, or drag the manipulator"),
        ((tuple(IDS), mv.MoveSpec("rotate")), "Nothing to rotate: type an angle or drag the ring"),
        ((tuple(IDS), mv.MoveSpec("rotate", angle=1.0, pivot_ref="L1")), "The pivot must be a point: an end, a centre, a sketch point or the sketch origin"),
        ((tuple(IDS), mv.MoveSpec("point_to_point")), "Pick the point to move"),
        ((tuple(IDS), mv.MoveSpec("point_to_point", from_ref="L1.start")), "Pick the point to move it onto"),
        ((tuple(IDS), mv.MoveSpec("point_to_point", from_ref="L1", to_ref="L2.end")), "The point to move must be a point: an end, a centre, a sketch point or the sketch origin"),
        ((tuple(IDS), mv.MoveSpec("point_to_position", from_ref="L1.start")), "Type the X and Y position to move the point to"),
        ((tuple(IDS), mv.MoveSpec("point_to_position", from_ref="L1.start", position=(10.0, 10.0))), "The point is already at that position; nothing to move"),
    ]
    for (ids, spec), expected in cases:
        assert editor.move_refusal(list(ids), spec) == expected, spec
        assert not editor.move(list(ids), spec) and editor.message == expected, spec
        assert editor.move_preview(list(ids), spec) == []
    assert editor.sketch.to_params() == before and len(session.pushed) == pushed
    assert len(editor.move_preview(IDS, mv.MoveSpec("translate", 1.0, 0.0))) == 4 and editor.move_centre(IDS) == (20.0, 20.0)
    assert editor.move_centre([]) is None


def test_the_preview_is_the_moved_images_and_leaves_the_sketch_alone():
    editor, _session = make(square())
    before = editor.sketch.to_params()
    images = editor.move_preview(IDS, mv.MoveSpec("rotate", angle=math.pi / 2, pivot_ref="L1.start"))
    assert [e.type for e in images] == ["line"] * 4 and close(images[0].end, (10.0, 30.0)) and all(e.id.startswith("?") for e in images)
    assert editor.sketch.to_params() == before
    assert mv.degrees_text(TURN) == "30" and mv.degrees_text(-math.pi / 2) == "-90" and mv.degrees_text(0.0) == "0"
    with pytest.raises(mv.SketchError):
        mv.centre_of(editor.sketch, [])


def patterned_circle():
    """C1 (a 4 mm circle at (10, 5)) patterned 3 x 1 at 20 mm: its copies at (30, 5) and (50, 5)."""
    editor, session = make(Sketch())
    editor.sketch.add_circle((10.0, 5.0), 4.0)
    editor.commit("Test geometry")
    assert editor.pattern("rectangular", ["C1"], rect(q1=3, q2=1, d1=20.0, d2=15.0)), editor.message
    copies = [c for _index, ids in members(the_pattern(editor.sketch))[1] for c in ids]
    return editor, session, copies


def lone_copy_spec(kind: str, copy: str, create_copy: bool = False) -> mv.MoveSpec:
    return {
        "free": mv.MoveSpec("free", dx=10.0, copy=create_copy),
        "translate": mv.MoveSpec("translate", dx=10.0, copy=create_copy),
        "rotate": mv.MoveSpec("rotate", angle=TURN, copy=create_copy),
        "point_to_point": mv.MoveSpec("point_to_point", from_ref=f"{copy}.center", to_ref="C1.center", copy=create_copy),
        "point_to_position": mv.MoveSpec("point_to_position", from_ref=f"{copy}.center", position=(30.0, 40.0), copy=create_copy),
    }[kind]


@pytest.mark.parametrize("kind", mv.MOVE_TYPES)
def test_a_pattern_copy_selected_without_its_seed_is_refused_for_every_move_type_pointing_to_the_seed(kind):
    """Decision 89 (U77 widened; session 8e's open point (wwwwww)): the pattern drives its copies from the seed
    (decision 18), so Move/Copy with a copy selected without its seed is refused, as Scale is (decision 79), for every
    move type, with a plain message that points to the seed; before, Translate moved the seed and every copy 10 mm
    and the message named one circle. With the seed among the selection the pattern moves whole."""
    editor, session, copies = patterned_circle()
    before, pushed = editor.sketch.to_params(), len(session.pushed)
    assert not editor.move([copies[0]], lone_copy_spec(kind, copies[0]))
    assert editor.message == "This circle is a pattern copy, driven by its seed: move the seed to move every copy", editor.message
    assert editor.sketch.to_params() == before and len(session.pushed) == pushed
    assert editor.move_preview([copies[0]], lone_copy_spec(kind, copies[0])) == []
    assert editor.move_refusal(["C1", copies[0]], lone_copy_spec(kind, copies[0])) == ""  # the seed with a copy: allowed


def test_create_copy_of_a_lone_pattern_copy_makes_a_free_circle_outside_the_pattern():
    """Decision 89: with Create Copy on, a lone pattern copy is copied, as session 8e measured: the copy made is a free
    circle outside the pattern (no constraint, three more degrees of freedom), the seed and its copies where they were."""
    editor, session, copies = patterned_circle()
    entities, dof, pattern = set(editor.sketch.entities), editor.report.dof, the_pattern(editor.sketch).params
    assert editor.move([copies[0]], mv.MoveSpec("translate", dy=30.0, copy=True)), editor.message
    sk = editor.sketch
    (made,) = set(sk.entities) - entities
    assert close(sk.entities[made].center, (30.0, 35.0)) and sk.entities[made].radius == 4.0
    assert not any(sk.entity_of(r) == made for c in sk.constraints.values() for r in c.refs)
    assert the_pattern(sk).params == pattern and [close(sk.entities[i].center, (10.0 + 20.0 * k, 5.0)) for k, i in enumerate(["C1", *copies])] == [True] * 3
    assert editor.report.status == "ok" and editor.report.dof == dof + 3
    assert editor.message == "Copied this circle 0 mm along X and 30 mm along Y", editor.message


# -- item M-R33 (decision 574 (b), S309): solver cases 178 and 179 built when a test asks, not at their module's import --

REPO = Path(__file__).resolve().parents[3]
CASES_DIR = Path(__file__).resolve().parent / "cases"
ROTATE_CASES = ["178_rotated_slot_keeps_everything_but_its_horizontal", "179_rotated_dimensioned_rectangle_keeps_its_joints_and_dimensions"]
# the digest of the two cases as the module built them at its import before item M-R33: sha256 of
# json.dumps(cases, sort_keys=True) with every number rounded to 9 places, read in session PP62 from the old module's
# CASES (which equalled the committed JSON files) and from cases(); rounded, so a last-bit change of a solver or a
# library build is no fault (item M-R33's check round 1, Mr. Hamilton's row 5)
ROTATE_CASES_DIGEST = "eb634243a65e1a6cc22ea6c676a6ad5aa5ae1df27c7761117976e9527079bdd5"


def rounded(value):
    """``value`` with every float rounded to 9 places, through dicts and lists."""
    if isinstance(value, float):
        return round(value, 9)
    if isinstance(value, dict):
        return {key: rounded(item) for key, item in value.items()}
    if isinstance(value, list):
        return [rounded(item) for item in value]
    return value


def same_case(a, b, path: str = "case") -> str | None:
    """Where two cases differ, or None: ids, types, refs, statuses and counts exactly, every float within 1e-9."""
    if isinstance(a, float) or isinstance(b, float):
        ok = isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and math.isclose(a, b, rel_tol=0.0, abs_tol=1e-9)
        return None if ok else f"{path}: {a!r} against {b!r}"
    if isinstance(a, dict) and isinstance(b, dict):
        if a.keys() != b.keys():
            return f"{path}: keys {sorted(a)} against {sorted(b)}"
        return next((why for key in a if (why := same_case(a[key], b[key], f"{path}.{key}"))), None)
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return f"{path}: {len(a)} items against {len(b)}"
        return next((why for n, (x, y) in enumerate(zip(a, b, strict=True)) if (why := same_case(x, y, f"{path}[{n}]"))), None)
    return None if a == b and type(a) is type(b) else f"{path}: {a!r} against {b!r}"
_IMPORT_PROBE = """
import json, os, sys
repo = sys.argv[1]
sys.path.insert(0, repo)
root = os.path.normcase(os.path.join(repo, "jjcad")) + os.sep
ran = []
def watch(frame, event, arg):
    if event == "call" and os.path.normcase(frame.f_code.co_filename).startswith(root):
        ran.append(os.path.relpath(frame.f_code.co_filename, repo).replace(os.sep, "/") + "::" + frame.f_code.co_qualname)
sys.setprofile(watch)
import tests.unit.sketch.cases._make_chunk5_move_cases
sys.setprofile(None)
print(json.dumps([ran, sorted(m for m in sys.modules if m == "jjcad" or m.startswith("jjcad."))]))
"""


def test_importing_the_rotate_cases_module_imports_and_runs_no_jjcad_code():
    """Item M-R33: this file imports the cases module's two builders while it is collected, and the Rotate the module ran
    at its import marked ``relocate.py``'s functions ``<import>`` in the gate's reach record (S309). In a fresh interpreter
    the import calls no function of a file under ``jjcad/`` (a module's own top-level code counts as one) and leaves no
    ``jjcad`` module imported."""
    done = subprocess.run([sys.executable, "-c", _IMPORT_PROBE, str(REPO)], cwd=REPO, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert done.returncode == 0, done.stderr
    ran, modules = json.loads(done.stdout.strip().splitlines()[-1])
    assert ran == [] and modules == [], f"importing the cases module ran {len(ran)} jjcad function(s), first {ran[:5]}, and imported {len(modules)} jjcad module(s), first {modules[:5]}"


def test_the_rotate_cases_built_on_use_are_the_committed_solver_cases_178_and_179():
    """Item M-R33: ``cases()`` builds the two cases when a test asks; each matches the JSON file ``test_solver_cases.py``
    runs (the same ids, types, refs and expected status and dof, every number within 1e-9), and their digest, over values
    rounded to 9 places, is the one the old module's import built."""
    built = rotate_cases()
    assert [case["name"] for case in built] == ROTATE_CASES
    for case in built:
        committed = json.loads((CASES_DIR / f"{case['name']}.json").read_text(encoding="utf-8"))
        why = same_case(case, committed)
        assert why is None, f"{case['name']} as built differs from its committed solver case: {why}"
    digest = hashlib.sha256(json.dumps(rounded(built), sort_keys=True).encode("utf-8")).hexdigest()
    print(f"solver cases 178 and 179 built on use: sha256 {digest} (every number rounded to 9 places)")
    assert digest == ROTATE_CASES_DIGEST, digest
