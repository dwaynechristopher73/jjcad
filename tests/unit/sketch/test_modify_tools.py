"""Chunk 5 item 3: Trim, Extend, Break and Delete through ``SketchEditor``
(``trim``, ``extend``, ``break_at``; ``core.sketch.modify``'s plans),
headless: each outcome, its one commit and its plain message (reference
6.2 to 6.4, 6.8, 14.15; decisions 6 to 11 of 2026-10-24; departure 41;
U20, U36, U45). The real window's hover, click and stroke are
``tests/ui/sketch/test_sketch_chunk5_trim.py``."""

from __future__ import annotations

import math

import pytest

from jjcad.core.sketch import Sketch
from jjcad.core.sketch.pattern import members
from tests.unit.sketch.conftest import rectangle
from tests.unit.sketch.test_constraints import make
from tests.unit.sketch.test_pattern import circle_sketch, rect, the_pattern


def refs_of(sketch: Sketch, type_: str) -> list[list[str]]:
    return [c.refs for c in sketch.constraints.values() if c.type == type_]


def crossed_line() -> Sketch:
    s = Sketch()
    s.add_line((0, 0), (100, 0))  # L1
    s.add_line((30, -10), (30, 10))  # L2
    s.add_line((70, -10), (70, 10))  # L3
    s.add_constraint("horizontal", ["L1"])
    s.add_dimension("distance", ["L1.start", "L1.end"], 100.0)
    return s


def test_trim_removes_exactly_the_hovered_piece_keeps_the_rest_and_names_the_removed_dimension():
    editor, session = make(crossed_line())
    assert editor.trim([("L1", (50, 0))])
    sketch = editor.sketch
    assert sorted(sketch.entities) == ["L1", "L2", "L3", "L5"] and len(session.pushed) == 1  # one undo step
    assert sketch.entities["L1"].end == pytest.approx((30, 0)) and sketch.entities["L5"].start == pytest.approx((70, 0))
    assert refs_of(sketch, "horizontal") == [["L1"], ["L5"]] and not sketch.dimensions
    assert editor.message == "Trimmed this line; removed d1 (100 mm)"


def test_trim_deletes_a_curve_nothing_crosses_and_refuses_a_line_that_meets_others_only_at_its_ends():
    s = Sketch()
    rectangle(s, 0, 0, 40, 20)
    s.add_circle((100, 0), 5)  # C1, crossed by nothing
    editor, session = make(s)
    assert editor.trim([("C1", (105, 0))])
    assert "C1" not in editor.sketch.entities and editor.message == "Deleted this circle: nothing crosses it"
    assert not editor.trim([("L1", (20, 0))])  # a rectangle's side meets the others only at its corners (6.2)
    assert editor.message == "The line meets other curves only at its ends, so there is nothing to trim"
    assert "L1" in editor.sketch.entities and len(session.pushed) == 1


def test_a_press_drag_stroke_trims_every_piece_it_crosses_in_one_commit():
    s = Sketch()
    s.add_line((0, 0), (40, 0))  # L1
    s.add_line((20, -10), (20, 10))  # L2, crossing L1 at (20, 0)
    s.add_line((0, 30), (40, 30))  # L3
    s.add_line((20, 20), (20, 40))  # L4, crossing L3 at (20, 30)
    editor, session = make(s)
    assert editor.trim([("L1", (30, 0)), ("L3", (30, 30))])  # the stroke crossed L1 and L3 right of their crossings
    sketch = editor.sketch
    assert sketch.entities["L1"].end == pytest.approx((20, 0)) and sketch.entities["L3"].end == pytest.approx((20, 30))
    assert len(session.pushed) == 1 and editor.message == "Trimmed 2 curves"


def test_extend_reaches_the_next_curve_and_a_second_extend_goes_on_to_the_one_after():
    s = Sketch()
    s.add_line((0, 0), (40, 0))  # L1
    s.add_line((60, -10), (60, 10))  # L2
    s.add_line((80, -10), (80, 10))  # L3
    editor, session = make(s)
    assert editor.extend("L1", "end")
    assert editor.sketch.entities["L1"].end == pytest.approx((60, 0)) and editor.message == "Extended this line to the second line"
    assert editor.extend("L1", "end")  # U20: the chain
    assert editor.sketch.entities["L1"].end == pytest.approx((80, 0)) and refs_of(editor.sketch, "coincident") == [["L1.end", "L3"]]
    assert not editor.extend("L2", "end")  # straight up from (60, 10): nothing
    assert editor.message == "The line's extension meets no other curve, so there is nothing to extend to"
    assert len(session.pushed) == 2


def test_extend_replaces_a_user_made_point_on_curve_hold_and_the_message_names_it():
    """Decision 11 (U45): an end held only by point-on-curve coincidents, whoever made them, is extended and each
    of them is replaced by one to the new curve, the status bar naming what was replaced (departure 41)."""
    s = Sketch()
    s.add_line((0, 0), (40, 0))  # L1
    s.add_line((40, -10), (40, 10))  # L2: L1's end held on it by the user
    s.add_line((60, -10), (60, 10))  # L3
    s.add_constraint("coincident", ["L1.end", "L2"])  # the user's point-on-curve coincident, with its badge
    editor, session = make(s)
    assert editor.extend("L1", "end")
    assert editor.sketch.entities["L1"].end == pytest.approx((60, 0)) and refs_of(editor.sketch, "coincident") == [["L1.end", "L3"]]
    assert editor.message == "Extended this line to the third line; replaced the Coincident constraint joining this line's end to the second line"
    assert len(session.pushed) == 1


def test_break_splits_a_curve_at_every_crossing_and_refuses_a_curve_that_crosses_nothing():
    s = Sketch()
    s.add_circle((0, 0), 10)  # C1
    s.add_line((-20, 0), (20, 0))  # L1, through it
    s.add_line((0, -20), (0, 20))  # L2, through it and L1
    s.add_line((100, 0), (120, 0))  # L3, alone
    editor, session = make(s)
    assert editor.break_at(["C1"])
    arcs = [e for e in editor.sketch.entities.values() if e.type == "arc"]
    assert "C1" not in editor.sketch.entities and len(arcs) == 4 and editor.message == "Broke this circle into 4 pieces"
    assert editor.break_at(["L1"])  # at the circle twice and at L2
    assert len([e for e in editor.sketch.entities.values() if e.type == "line"]) == 3 + 3
    assert not editor.break_at(["L3"])
    assert editor.message == "This line crosses no other curve, so there is nowhere to break it" and len(session.pushed) == 2


def test_break_names_the_pattern_and_the_dimension_the_split_removed_as_trim_does():
    """Decision 77(e) (departure 41; the explore pass's row 6): Break's message names the dimensions, offset links and
    patterns the split removed, as Trim's does. A pattern copy broken takes its pattern with it (the split rule,
    ``core.sketch.modify``'s module note: a composite on the whole curve goes), and a line broken loses the dimension
    of its own length."""
    editor, session = make(circle_sketch())  # C1, radius 4 at (10, 5)
    assert editor.pattern("rectangular", ["C1"], rect(3, 1)), editor.message  # copies at (30, 5) and (50, 5)
    copy = members(the_pattern(editor.sketch))[1][0][1][0]
    editor.sketch.add_line((30.0, -10.0), (30.0, 20.0))  # through the first copy
    editor.commit("Test geometry")
    assert editor.break_at([copy])
    assert not [c for c in editor.sketch.constraints.values() if c.type == "pattern"]
    assert editor.message == "Broke this circle into 2 pieces; removed the Pattern constraint (rectangular) tying 2 copies to the first circle", editor.message
    editor, session = make(crossed_line())  # L1 with d1 (100 mm), crossed by L2 and L3
    assert editor.break_at(["L1"])
    assert editor.message == "Broke this line into 3 pieces; removed d1 (100 mm)", editor.message
    assert not editor.sketch.dimensions and len(session.pushed) == 1


@pytest.mark.parametrize("gap", [0.0, -4e-7], ids=["touching", "touching-4e-7-deep"])
@pytest.mark.parametrize("turn", ["left", "right"])
def test_break_does_not_cut_where_another_curve_only_touches(turn, gap):
    """X14 (decision 175, finding 2's outcome): curves that only touch, tangent within the crossings' tolerance
    (END_TOLERANCE, 1e-6 mm), are not cut there, on an arc either way round. The top half of a circle (A1) is touched
    at its top by a line (L1) and from above by an arc (A2), each crossed by the line L2 at x = 5. Breaking A1, L1 or
    A2 cuts only at L2. Before: each was cut at the touch too, and 4e-7 mm deep the two circles gave two cuts 0.002 mm
    either side of it (the circle-circle touch was judged by its chord, not its gap). A touch at a closed curve's seam
    too (the review's major): E1 at its +major vertex, a circle at +X by an ellipse."""
    from math import radians

    s = Sketch()
    a0, a1 = (0.0, 180.0) if turn == "left" else (180.0, 0.0)
    s.add_arc((0.0, 0.0), 10.0, radians(a0), radians(a1))  # A1, the top half of its circle, touched at (0, 10)
    s.add_line((-8.0, 10.0 + gap), (8.0, 10.0 + gap))  # L1, tangent at its top
    b0, b1 = (200.0, 340.0) if turn == "left" else (340.0, 200.0)
    s.add_arc((0.0, 20.0 + gap), 10.0, radians(b0), radians(b1))  # A2, touching it from above
    s.add_line((5.0, 0.0), (5.0, 20.0))  # L2, across all three
    for curve in ("A1", "L1", "A2"):
        editor, _session = make(s)
        assert editor.break_at([curve]), editor.message
        assert editor.message == f"Broke this {'arc' if curve != 'L1' else 'line'} into 2 pieces", editor.message
        ends = [p for e in editor.sketch.entities.values() if e.id == curve or e.id.startswith(curve[0]) and e.id not in s.entities for p in (e.start, e.end)]
        assert all(abs(p[0]) > 1e-3 for p in ends), f"{curve} was cut at the touch: {ends}"
    ellipse = Sketch()
    ellipse.add_ellipse((0.0, 0.0), 20.0, 10.0, 0.0)  # E1, touched at its top by L1 (OCCT's crossings)
    ellipse.add_line((-8.0, 10.0 + gap), (8.0, 10.0 + gap))
    ellipse.add_line((5.0, -20.0), (5.0, 20.0))  # L2, across both
    ellipse.add_line((20.0 + gap, -8.0), (20.0 + gap, 8.0))  # L3, touching E1 at its +major vertex, where its parameter starts
    editor, _session = make(ellipse)
    assert editor.break_at(["L1"]), editor.message
    assert editor.message == "Broke this line into 2 pieces", editor.message
    editor, _session = make(ellipse)
    assert editor.break_at(["E1"]), editor.message  # X14's review (major): a touch at the seam too
    assert editor.message == "Broke this ellipse into 2 pieces", editor.message
    seam = Sketch()
    seam.add_circle((0.0, 0.0), 10.0)  # C1, touched at +X (where its parameter starts) by E1 from outside
    seam.add_ellipse((20.0 + gap, 0.0), 10.0, 5.0, 0.0)
    seam.add_line((5.0, -20.0), (5.0, 20.0))  # L1, across C1
    editor, _session = make(seam)
    assert editor.break_at(["C1"]), editor.message
    assert editor.message == "Broke this circle into 2 pieces", editor.message


def test_break_cuts_where_a_curve_ends_tangent_on_it_as_at_any_junction():
    """X14's review (major): a curve that ends on the broken curve meets it there, as a line ending square on it does
    (a T-junction), whether it arrives tangent or not, so Break cuts there; only a curve that runs on past the touch
    leaves it whole. A belt: two circles and the two lines tangent to both, each ending on them."""
    s = Sketch()
    s.add_circle((0.0, 0.0), 10.0)  # C1
    s.add_circle((40.0, 0.0), 10.0)  # C2
    s.add_line((0.0, 10.0), (40.0, 10.0))  # L1, from C1's top to C2's
    s.add_line((0.0, -10.0), (40.0, -10.0))  # L2, from C1's bottom to C2's
    editor, _session = make(s)
    assert editor.break_at(["C1"]), editor.message
    assert editor.message == "Broke this circle into 2 pieces", editor.message
    arcs = [e for e in editor.sketch.entities.values() if e.type == "arc"]
    assert sorted(tuple(round(v, 9) + 0.0 for v in p) for a in arcs for p in (a.start, a.end)) == [(0.0, -10.0), (0.0, -10.0), (0.0, 10.0), (0.0, 10.0)]


def step_16_as_drawn() -> Sketch:
    """p2c6 step 16 as real clicks drew it (run 2's state dump, 2026-11-03), but L1 lowered onto the circle's top as
    L2 lies on its bottom, 1e-9 mm inside it: a line from a point on the circle (a Coincident holds L2's start there),
    tangent to it within a fraction of a micron; the touch's foot lies 0.000158 mm before L2's start."""
    s = Sketch()
    s.add_circle((0.0, 0.0), 9.994202157)  # C1
    s.add_line((-7.970059948, 9.994202156), (7.970059948, 9.994202156))  # L1, touching the top and running on
    s.add_line((0.000157834, -9.994202156), (29.982606471, -9.994202156))  # L2, leaving the bottom
    s.add_line((5.060355523, -15.023894297), (5.060355523, 15.085221062))  # L3, across it
    s.add_constraint("coincident", ["origin", "C1.center"])
    s.add_constraint("horizontal", ["L1"])
    s.add_constraint("coincident", ["L2.start", "C1"])
    s.add_constraint("horizontal", ["L2"])
    s.add_constraint("vertical", ["L3"])
    return s


def test_break_and_trim_cut_where_a_drawn_line_ends_on_the_circle_within_a_touch():
    """X20 (S185): a curve that ends within a touch of the broken curve meets it there, as the exact tangent geometry
    does (X14's review rule): Break cuts the circle at L2's start, so "into 3 pieces" (the checklist's step 11), and
    Trim's cuts are the same, so a click between L2's start and L3 removes only that arc. L1 only touches and runs
    on: no cut. Before: the touch's one contact, the foot of the centre on L2, lay off L2 as drawn, so neither cut
    there ("into 2 pieces"; Trim removed the arc from L1's touch at the top round the left to L3)."""
    from math import cos, radians, sin

    editor, _session = make(step_16_as_drawn())
    start = editor.sketch.entities["L2"].start
    assert editor.break_at(["C1"]), editor.message
    assert editor.message == "Broke this circle into 3 pieces", editor.message
    ends = [p for e in editor.sketch.entities.values() if e.type == "arc" for p in (e.start, e.end)]
    assert sum(math.dist(p, start) <= 1e-6 for p in ends) == 2, f"no cut at L2's start {start}: {ends}"
    assert all(p[1] < 9.9 for p in ends), f"cut at the top, where L1 only touches: {ends}"
    editor, _session = make(step_16_as_drawn())
    r = editor.sketch.entities["C1"].radius
    assert editor.trim([("C1", (r * cos(radians(-75)), r * sin(radians(-75))))]), editor.message
    (kept,) = [e for e in editor.sketch.entities.values() if e.type == "arc"]
    assert math.dist(kept.start, start) <= 1e-6 or math.dist(kept.end, start) <= 1e-6, f"Trim did not cut at L2's start {start}: {kept}"


def test_extend_finds_nothing_beyond_a_line_start_that_already_meets_the_circle_within_a_touch():
    """X20's review (major 2): the line's own list names the same contact, its start (u 0), so Extend on that start
    finds nothing beyond it, as with the exact tangent geometry (reference 6.3: the end already meets the circle).
    Before: the foot, 0.000158 mm before the start, was a crossing beyond it, and Extend lengthened the line to it
    ("Extended this line to the circle; replaced the Coincident constraint ...")."""
    editor, session = make(step_16_as_drawn())
    before = editor.sketch.entities["L2"].start
    assert not editor.extend("L2", "start")
    assert editor.message == "The line's extension meets no other curve, so there is nothing to extend to", editor.message
    assert editor.sketch.entities["L2"].start == before and not session.pushed


@pytest.mark.parametrize("turn", ["left", "right"])
def test_break_cuts_a_line_where_a_tangent_arc_drawn_from_it_starts_within_a_touch(turn):
    """X20's review (major 1): an arc's end within a touch is the contact too, whichever way the arc turns: an arc
    drawn tangent from a point on L1 (its start held there, 2e-5 rad round from the foot of its centre, 1e-9 mm
    inside the line) meets L1 at its start, so Break cuts L1 there and at L2: "into 3 pieces". The foot lies before
    the arc's start as drawn, a full turn round by the arc's parameter, so the check runs from the start the near way
    round. Before: the foot lay off the arc as drawn and L1 was cut only at L2."""
    s = Sketch()
    s.add_line((-20.0, 0.0), (20.0, 0.0))  # L1
    a0, a1 = (-math.pi / 2 + 2e-5, 0.0) if turn == "left" else (-math.pi / 2 - 2e-5, -math.pi)
    s.add_arc((0.0, 10.0 - 1e-9), 10.0, a0, a1)  # A1, from a point on L1 up to (10, 10) or (-10, 10)
    s.add_line((12.0, -5.0), (12.0, 5.0))  # L2, across L1
    s.add_constraint("coincident", ["A1.start", "L1"])
    editor, _session = make(s)
    start = editor.sketch.entities["A1"].start
    assert editor.break_at(["L1"]), editor.message
    assert editor.message == "Broke this line into 3 pieces", editor.message
    ends = [p for e in editor.sketch.entities.values() if e.type == "line" and e.id != "L2" for p in (e.start, e.end)]
    assert sum(math.dist(p, start) <= 1e-6 for p in ends) == 2, f"no cut at the arc's start {start}: {ends}"


def test_break_names_every_constraint_the_split_removes_a_symmetric_included():
    """X14 (finding 3; decision 77(e), departure 41): the split rule removes a Symmetry on the whole curve, as it does
    a pattern or an offset link, and the message names it with them. Before: "Broke this line into 2 pieces"."""
    s = Sketch()
    s.add_line((0.0, -20.0), (0.0, 20.0))  # L1, the mirror line
    s.add_line((5.0, -10.0), (5.0, 10.0))  # L2
    s.add_line((-10.0, 0.0), (10.0, 0.0))  # L3, across L1 and L2
    editor, session = make(s)
    assert editor.mirror(["L2"], "L1"), editor.message  # L4, tied to L2 by a Symmetry about L1
    assert editor.break_at(["L2"]), editor.message
    assert not [c for c in editor.sketch.constraints.values() if c.type == "symmetric"]
    assert editor.message == "Broke this line into 2 pieces; removed the Symmetry constraint mirroring this line and the fourth line about the first line", editor.message
    assert len(session.pushed) == 2


def test_deleting_a_member_of_an_offset_or_pattern_group_removes_the_group_and_a_mirror_copy_only_its_own_symmetry():
    """U36 (correction B): today's ``remove_entity`` rule, no new code path; the offset and pattern
    composites (items 5 and 7) are records here, as they are to ``remove_entity``."""
    s = Sketch()
    for y in (0, 10, 20, 30):
        s.add_line((0, y), (10, y))  # L1 to L4
    s.add_line((50, -10), (50, 40), "construction")  # L5, a mirror line
    s.add_line((90, 0), (100, 0))  # L6
    s.add_line((90, 10), (100, 10))  # L7
    offset = s.add_constraint("offset", ["L1", "L2"], params={"distance": "d1"})
    pattern = s.add_constraint("pattern", ["L3", "L4"], params={"kind": "rectangular"})
    mirror_a = s.add_constraint("symmetric", ["L1", "L6", "L5"])
    mirror_b = s.add_constraint("symmetric", ["L2", "L7", "L5"])
    removed = s.remove_entity("L2")  # an offset copy
    assert offset.id in removed and "L1" in s.entities  # the link goes, the source stays as free geometry
    removed = s.remove_entity("L3")  # a pattern's seed
    assert pattern.id in removed and "L4" in s.entities  # the copy stays as free geometry
    assert mirror_b.id not in s.constraints  # it referred to the deleted L2 (the ordinary rule)
    s.remove_entity("L6")  # a mirror copy: its own symmetry only
    assert mirror_a.id not in s.constraints and "L1" in s.entities and "L7" in s.entities
