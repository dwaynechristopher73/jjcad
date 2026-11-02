"""Chunk 5 item 4: Fillet through ``SketchEditor.fillet`` and ``core.sketch.modify``'s fillet section, headless
(reference 6.1, 14.2; spike H; decision 4 of 2026-10-24; departure 44; U19). The arc is tangent to both curves with
the typed radius, the curves end at the touch points, the dof falls by what the two tangents and the radius take,
the refusals change nothing, a dimension on a filleted line survives and is obeyed, one to a moved end stays
attached, and the whole fillet is one undo step. The tool on the real window (the repeat with the radius carried,
U35) is ``tests/ui/sketch/test_sketch_chunk5_fillet.py``."""

from __future__ import annotations

import math

import pytest

from jjcad.core.sketch import Sketch
from jjcad.core.sketch import geometry2d as g2
from jjcad.core.sketch.curve_types import explode_text
from jjcad.core.sketch.entity_types import spec_of
from jjcad.core.sketch.modify import fillet_pick_refusal, first_fillet, plan_fillet, radius_toward
from jjcad.core.sketch.solve import solve_sketch
from tests.unit.sketch.conftest import rectangle
from tests.unit.sketch.test_constraints import make


def line_gap(line, xy) -> float:
    (x0, y0), (x1, y1) = line.start, line.end
    return abs((x1 - x0) * (xy[1] - y0) - (y1 - y0) * (xy[0] - x0)) / math.dist(line.start, line.end)


def corner(angle_deg: float) -> Sketch:
    """L1 along the X axis to the origin's right, L2 leaving its end at ``angle_deg``, joined there."""
    s = Sketch()
    s.add_line((0, 0), (40, 0))
    a = math.radians(angle_deg)
    s.add_line((40, 0), (40 + 30 * math.cos(a), 30 * math.sin(a)))
    s.add_constraint("coincident", ["L1.end", "L2.start"], badge=False)
    return s


@pytest.mark.parametrize("angle", [90.0, 120.0, 45.0])
def test_the_arc_is_tangent_to_both_lines_with_the_typed_radius_and_the_lines_end_at_the_touch_points(angle):
    editor, _session = make(corner(angle))
    a = math.radians(angle)
    assert editor.fillet(("L1", (30, 0)), ("L2", (40 + 20 * math.cos(a), 20 * math.sin(a))), 5.0, "5"), editor.message
    s = editor.sketch
    arc = next(e for e in s.entities.values() if e.type == "arc")
    l1, l2 = s.entities["L1"], s.entities["L2"]
    assert arc.radius == pytest.approx(5.0, abs=1e-12)
    for line in (l1, l2):  # tangent: the centre lies the radius from each line
        assert line_gap(line, arc.center) == pytest.approx(5.0, abs=1e-9)
    ends = {tuple(round(v, 6) for v in p) for p in (arc.start, arc.end)}
    assert ends == {tuple(round(v, 6) for v in l1.end), tuple(round(v, 6) for v in l2.start)}  # the lines end at the touch points
    assert min(math.dist(arc.start, l1.end), math.dist(arc.end, l1.end)) < 1e-9 and min(math.dist(arc.start, l2.start), math.dist(arc.end, l2.start)) < 1e-9
    assert l1.start == (0.0, 0.0) and l1.end[0] < 40.0  # shortened from the corner, its far end kept
    types = sorted(c.type for c in s.constraints.values())
    assert types == ["coincident", "coincident", "tangent", "tangent"]  # the corner's joint gone, the arc's two joints
    assert all(not c.badge for c in s.constraints.values() if c.type == "coincident")  # point to point: no badge (14.9)
    (dimension,) = s.dimensions.values()
    assert dimension.type == "radius" and dimension.refs == [arc.id] and dimension.value == 5.0 and dimension.expr == "5"
    report = solve_sketch(s)
    assert report.status == "ok" and report.redundant == [] and report.conflicting == []
    assert line_gap(s.entities["L1"], s.entities[arc.id].center) == pytest.approx(5.0, abs=1e-9)


def test_a_line_and_an_arc_and_a_line_and_a_circle_are_filleted_tangent_at_the_touch_points():
    s = Sketch()
    s.add_line((0, 0), (40, 0))  # L1, ending on the arc
    s.add_arc((60, 0), 20, math.pi / 2, math.pi)  # A1: from (60, 20) round to (40, 0)
    s.add_constraint("coincident", ["L1.end", "A1.end"], badge=False)
    s.add_line((0, 50), (40, 50))  # L2, short of the circle
    s.add_circle((60, 50), 10)  # C1
    editor, _session = make(s)
    assert editor.fillet(("L1", (30, 0)), ("A1", (60 - 20 * math.cos(0.6), 20 * math.sin(0.6))), 4.0), editor.message
    assert editor.fillet(("L2", (30, 50)), ("C1", (60 - 10 * math.cos(0.5), 50 + 10 * math.sin(0.5))), 3.0), editor.message
    s = editor.sketch
    arcs = [e for e in s.entities.values() if e.type == "arc" and e.id != "A1"]
    assert [a.radius for a in arcs] == [4.0, 3.0]
    first, second = arcs
    assert math.dist(first.center, s.entities["A1"].center) == pytest.approx(20 + 4, abs=1e-9)  # outside the arc, tangent to it
    assert math.dist(second.center, s.entities["C1"].center) == pytest.approx(10 + 3, abs=1e-9)
    assert line_gap(s.entities["L2"], second.center) == pytest.approx(3.0, abs=1e-9)
    held = [c for c in s.constraints.values() if c.type == "coincident" and "C1" in c.refs]
    assert len(held) == 1 and held[0].badge  # the arc's end held on the whole circle: point-on-curve, with its badge (decision 10)
    report = solve_sketch(s)
    assert report.status == "ok" and report.redundant == [] and report.conflicting == []


def test_the_dof_falls_by_what_the_two_tangents_and_the_radius_take():
    """Spike H: two crossing lines (not joined) 8 -> 6: +5 the arc, -4 its two joints, -2 the tangents, -1 the radius;
    a rectangle's corner keeps its dof: the corner's joint (-2) goes as the arc comes."""
    s = Sketch()
    s.add_line((-20, 0), (20, 0))
    s.add_line((0, -20), (0, 20))
    editor, _session = make(s)
    assert editor.report.dof == 8
    assert editor.fillet(("L1", (10, 0)), ("L2", (0, 10)), 3.0)
    assert editor.report.dof == 6 and editor.report.redundant == []
    assert editor.sketch.entities["L1"].start == pytest.approx((3, 0), abs=1e-9) and editor.sketch.entities["L2"].start == pytest.approx((0, 3), abs=1e-9)
    s = Sketch()
    rectangle(s, 0, 0, 120, 90)
    editor, _session = make(s)
    dof = editor.report.dof
    assert editor.fillet(("L1", (100, 0)), ("L2", (120, 20)), 5.0)
    assert editor.report.dof == dof and editor.report.redundant == []


def test_parallel_lines_a_corner_point_and_a_line_through_a_full_circle_are_refused_and_nothing_changes():
    s = Sketch()
    s.add_line((0, 0), (40, 0))  # L1
    s.add_line((0, 10), (40, 10))  # L2, parallel to it
    s.add_line((-20, 50), (20, 50))  # L3, through the circle
    s.add_circle((0, 50), 8)  # C1
    s.add_line((40, 0), (40, -30))  # L4, meeting L1 at a corner
    s.add_constraint("coincident", ["L1.end", "L4.start"], badge=False)
    editor, session = make(s)
    before = editor.sketch.to_params()
    assert not editor.fillet(("L1", (20, 0)), ("L2", (20, 10)), 2.0)
    assert editor.message == "Two parallel lines cannot be filleted"  # U19
    assert not editor.fillet(("L1.end", (40, 0)), ("L4", (40, -10)), 2.0)
    assert editor.message == "Fillet rounds the corner between two curves: click each of the two curves, not the corner point"  # U19
    assert not editor.fillet(("L3", (15, 50)), ("C1", (0, 58)), 2.0)
    assert editor.message == "The line crosses the circle: trim it first"  # 6.1
    assert not editor.fillet(("L1", (30, 0)), ("L4", (40, -10)), 500.0)
    assert editor.message.startswith(("No fillet of radius 500 mm fits", "The fillet does not fit"))
    assert editor.sketch.to_params() == before and session.pushed == []


def arc_meeting_a_line(turn: str) -> Sketch:
    """The explore pass's finding 1 (decision 175, X13): A1 (centre (10.1, -5), R 14.86) from its top round to the
    vertical line L1 at x = 20.04, which it crosses at y 6.04 and ends on at y -16.05: turning right (clockwise from 90
    degrees, as the tangent-arc tools keep it) or left (its counter-clockwise twin); L1 runs from y 14.9 down to -20."""
    s = Sketch()
    low = -math.acos((20.04 - 10.1) / 14.86)
    s.add_arc((10.1, -5.0), 14.86, math.pi / 2, low) if turn == "right" else s.add_arc((10.1, -5.0), 14.86, low, math.pi / 2)
    s.add_line((20.04, 14.9), (20.04, -20.0))
    return s


@pytest.mark.parametrize("turn", ["right", "left"])
def test_a_radius_too_large_for_the_picked_corner_is_refused_and_never_built_on_a_neighbouring_wedge(turn):
    """Finding 1: the picks (A1 at -40 degrees, L1 at y -12) choose the thin wedge inside A1's circle and right of L1,
    where no R3 arc fits (its centre would lie 11.86 from A1's centre and 3 right of L1, 12.94 away). It was built
    outside the circle below the corner, L1 kept past the corner: a cusp, on either arc direction. Refused with the
    pair kept (decision 77(a)); R0.5, which fits, is made in the wedge, tangent inside the arc."""
    s = arc_meeting_a_line(turn)
    picks = ("A1", (10.1 + 14.86 * math.cos(math.radians(-40)), -5.0 + 14.86 * math.sin(math.radians(-40)))), ("L1", (20.04, -12.0))
    editor, session = make(s)
    before = editor.sketch.to_params()
    assert not editor.fillet(*picks, 3.0)
    assert editor.message == "No fillet of radius 3 mm fits between these curves"
    assert editor.sketch.to_params() == before and session.pushed == []
    assert editor.fillet(*picks, 0.5), editor.message
    sk = editor.sketch
    arc = next(e for e in sk.entities.values() if e.id != "A1" and e.type == "arc")
    assert math.dist(arc.center, sk.entities["A1"].center) == pytest.approx(14.86 - 0.5, abs=1e-9)  # inside the circle
    assert arc.center[0] == pytest.approx(20.04 + 0.5, abs=1e-9) and arc.center[1] < -14.0  # right of L1, at the lower corner
    assert sk.entities["L1"].start == (20.04, 14.9) and sk.entities["L1"].end[1] == pytest.approx(arc.center[1], abs=1e-9)  # cut back to the arc
    a1 = sk.entities["A1"]  # A1 keeps its top and ends at the fillet, the stub past it gone, on either turn
    assert math.dist(a1.start if turn == "right" else a1.end, (10.1, 9.86)) < 1e-9
    assert min(math.dist(a1.end if turn == "right" else a1.start, p) for p in (arc.start, arc.end)) < 1e-9
    assert editor.report.status == "ok" and editor.report.redundant == []


@pytest.mark.parametrize("towards", [False, True], ids=["drawn-from-the-corner", "drawn-towards-the-corner"])
def test_the_corner_ends_are_cut_back_wherever_the_curves_were_clicked(towards):
    """Found while building X13: the end that moved was the one on the touch point's side of the click, judged by its
    gap to the other curve, so an R20 fillet on an L of two 40 mm lines clicked 5 mm from the corner was refused as
    reaching "past its far end", and an R5 one clicked on its own touch point too when the line was drawn towards the
    corner. The corner end is the one the arc heads for as it leaves the touch point, wherever the click was."""
    for radius, picks in ((20.0, ((5.0, 0.0), (0.0, 5.0))), (5.0, ((5.0, 0.0), (0.0, 30.0)))):
        s = Sketch()
        s.add_line((40.0, 0.0), (0.0, 0.0)) if towards else s.add_line((0.0, 0.0), (40.0, 0.0))
        s.add_line((0.0, 0.0), (0.0, 40.0))
        editor, _session = make(s)
        assert editor.fillet(("L1", picks[0]), ("L2", picks[1]), radius), editor.message
        l1, l2 = editor.sketch.entities["L1"], editor.sketch.entities["L2"]
        assert [v for p in sorted([l1.start, l1.end]) for v in p] == pytest.approx([radius, 0.0, 40.0, 0.0], abs=1e-9)
        assert [v for p in sorted([l2.start, l2.end]) for v in p] == pytest.approx([0.0, radius, 0.0, 40.0], abs=1e-9)


@pytest.mark.parametrize("pick_x", [3.0, 30.0], ids=["clicked-by-the-corner", "clicked-far-out"])
@pytest.mark.parametrize("towards", [False, True], ids=["drawn-from-the-corner", "drawn-towards-the-corner"])
def test_a_split_b_spline_keeps_its_body_wherever_it_was_clicked(towards, pick_x):
    """X13's review (major): a spline or a B-spline is split at its touch point, and the piece kept was the one
    nearest the click, so a B-spline leaving a corner along X clicked 3 mm out, between the corner and its touch point
    near x = 8, kept the corner stub and lost its body. The piece kept is the one away from the corner, the side the
    arc does not head for, wherever it was clicked."""
    poles = [(0.0, 0.0), (15.0, 0.0), (30.0, 2.0), (40.0, 5.0)]
    s = Sketch()
    s.add_bspline(poles[::-1] if towards else poles, [0.0, 1.0], [4, 4], 3)  # B1, leaving the corner (0, 0) along X
    s.add_line((0.0, 0.0), (0.0, 40.0))  # L1, up from the corner
    lo, hi = g2.drawn_range(s.entities["B1"])
    pick = min((g2.point_at(s.entities["B1"], lo + (hi - lo) * k / 400) for k in range(401)), key=lambda p: abs(p[0] - pick_x))
    editor, _session = make(s)
    assert editor.fillet(("B1", pick), ("L1", (0.0, 30.0)), 8.0), editor.message
    kept = [e for e in editor.sketch.entities.values() if e.type == "bspline"]
    assert len(kept) == 1, kept
    lo, hi = g2.drawn_range(kept[0])
    ends = sorted((g2.point_at(kept[0], lo), g2.point_at(kept[0], hi)))
    assert math.dist(ends[1], (40.0, 5.0)) < 1e-9 and ends[0][0] > 5.0, f"the kept piece runs {ends}"  # the body, not the stub
    assert editor.sketch.entities["L1"].start[1] > 5.0 and editor.sketch.entities["L1"].end == (0.0, 40.0)  # the line cut back from the corner


def test_two_lines_that_do_not_meet_are_refused_naming_the_near_end_and_never_lengthened():
    """Decision 177 (finding 10): Fillet refuses two lines that do not meet rather than lengthening them, and the
    refusal names the end it means. Finding 10's lines (the vertical one picked at y -35, the other, from x 23.156,
    picked at x 27.8) were refused as reaching "past its far end" though the touch point lay 64 mm before the second
    line's near end; an L whose lines stop 2 and 3 mm short of the corner was lengthened at R1. At R4 the L's touch
    points lie on both lines, so nothing is lengthened and the fillet is made."""
    s = Sketch()
    s.add_line((-46.16, 26.65), (-46.16, -44.76))
    s.add_line((23.156, -30.0), (73.956, -30.0))
    editor, session = make(s)
    before = editor.sketch.to_params()
    assert not editor.fillet(("L1", (-46.16, -35.0)), ("L2", (27.8, -30.0)), 5.0)
    assert editor.message == "The lines do not meet: the fillet would touch the second line beyond its near end, and Fillet does not lengthen a line"
    assert editor.sketch.to_params() == before and session.pushed == []
    s = Sketch()
    s.add_line((2.0, 0.0), (10.0, 0.0))
    s.add_line((0.0, 3.0), (0.0, 10.0))
    editor, session = make(s)
    before = editor.sketch.to_params()
    assert not editor.fillet(("L1", (6.0, 0.0)), ("L2", (0.0, 6.0)), 1.0)
    assert editor.message == "The lines do not meet: the fillet would touch the first line beyond its near end, and Fillet does not lengthen a line"
    assert editor.sketch.to_params() == before and session.pushed == []
    assert editor.fillet(("L1", (6.0, 0.0)), ("L2", (0.0, 6.0)), 4.0), editor.message
    assert editor.sketch.entities["L1"].start == pytest.approx((4.0, 0.0), abs=1e-9) and editor.sketch.entities["L2"].start == pytest.approx((0.0, 4.0), abs=1e-9)


def test_a_dimension_on_a_filleted_line_survives_is_obeyed_and_named_and_one_to_a_moved_end_stays_attached():
    """Decision 4 of 2026-10-24 (Jeff Strater: "If you dimension to the line itself, instead, the dimension should
    survive"); departure 44 (a dimension to the moved endpoint stays attached; Fusion loses it)."""
    s = Sketch()
    rectangle(s, 0, 0, 120, 90)  # L1 bottom, L2 right, L3 top, L4 left, joined, H and V
    s.add_constraint("fix", ["L1.start"])
    s.add_dimension("distance", ["L1.start", "L1.end"], 120.0)  # d1, on the bottom line itself
    s.add_dimension("distance", ["L2.start", "L2.end"], 90.0)  # d2, on the right line itself
    s.add_point((150, 40))  # P1
    s.add_dimension("distance_x", ["L1.end", "P1"], 30.0)  # d3, to the bottom line's end: the corner that moves
    editor, session = make(s)
    session.document.note_dimension_ids()  # the next d-number after d3, as a loaded sketch's document has it
    assert editor.report.dof == 1  # P1's y and nothing else: the rectangle is held
    assert editor.fillet(("L1", (100, 0)), ("L2", (120, 20)), 5.0, "5"), editor.message
    s = editor.sketch
    assert sorted(s.dimensions) == ["d1", "d2", "d3", "d4"]  # all three survive; d4 the radius
    assert s.dimensions["d3"].refs == ["L1.end", "P1"]  # attached to the moved end (departure 44)
    assert math.dist(s.entities["L1"].start, s.entities["L1"].end) == pytest.approx(120.0, abs=1e-9)  # the shortened line obeys d1
    assert math.dist(s.entities["L2"].start, s.entities["L2"].end) == pytest.approx(90.0, abs=1e-9)
    assert s.point("P1")[0] - s.point("L1.end")[0] == pytest.approx(30.0, abs=1e-9)
    assert editor.message == ("Filleted the first line and the second line with a 5 mm radius; "
                              "d1 (120 mm) now measures the first line shortened; d2 (90 mm) now measures the second line shortened")


def test_the_whole_fillet_is_one_undo_step():
    s = Sketch()
    rectangle(s, 0, 0, 40, 20)
    editor, session = make(s)
    before = editor.sketch.to_params()
    assert editor.fillet(("L1", (30, 0)), ("L2", (40, 10)), 4.0)
    assert len(session.pushed) == 1 and session.pushed[0].label == "Fillet (Sketch1)"
    assert session.pushed[0].old == before  # Ctrl+Z puts every piece back at once


def test_the_first_radius_is_in_proportion_to_the_smaller_curve_and_the_handle_drag_puts_the_arc_through_the_cursor():
    """6.1: "initial radius proportional to the smaller curve"; the radius handle sits half way along the arc and a
    drag puts that point where the cursor is (for two lines it slides along the bisector)."""
    s = Sketch()
    rectangle(s, 0, 0, 40, 20)
    plan = first_fillet(s, "L1", (30, 0), "L2", (40, 10))
    assert plan.refusal == "" and plan.radius == pytest.approx(0.2 * 20)  # a fifth of the shorter side
    k = 1 - 1 / math.sqrt(2)  # the middle of an R r arc in this corner lies at (40 - r k, r k)
    r0 = plan.radius
    target = (40 - r0 * k - 2 / math.sqrt(2), r0 * k + 2 / math.sqrt(2))  # 2 mm further along the bisector
    radius = radius_toward(s, "L1", (30, 0), "L2", (40, 10), r0, target)
    arc = plan_fillet(s, "L1", (30, 0), "L2", (40, 10), radius).arc
    middle = (arc.center[0] + radius * math.cos((arc.start_angle + arc.end_angle) / 2), arc.center[1] + radius * math.sin((arc.start_angle + arc.end_angle) / 2))
    assert math.dist(middle, target) < 1e-6 and radius == pytest.approx(r0 + 2 / (math.sqrt(2) - 1), abs=1e-6)


def test_a_fixed_curve_is_refused_and_nothing_changes():
    """Decision 14 of 2026-10-24 (U51): a fixed curve is refused with a plain message, one rule with Extend's
    (decision 11); the hover takes the same rule, so a fixed curve never previews."""
    s = corner(90.0)
    s.add_constraint("fix", ["L2"])
    editor, session = make(s)
    before = editor.sketch.to_params()
    assert not editor.fillet(("L1", (30, 0)), ("L2", (40, 20)), 5.0)
    assert editor.message == "The line is fixed, so it cannot be filleted"
    assert fillet_pick_refusal(editor.sketch, "L2") == "The line is fixed, so it cannot be filleted"
    assert fillet_pick_refusal(editor.sketch, "L1") == ""
    assert editor.sketch.to_params() == before and session.pushed == []


@pytest.mark.parametrize("which", ["copy", "original"])
def test_a_corner_whose_moved_ends_a_mirror_symmetry_holds_is_filleted_and_the_message_names_the_symmetries_removed(which):
    """Decision 78 (U76; the explore pass's row 3): Mirror ties each copy to its original by a Symmetry on the whole
    curve, which holds both its ends, so a fillet that moved a corner's ends failed to solve ("The sketch cannot be
    solved from its current position"). The Symmetries holding a moved end go with the corner's Coincident, the
    fillet is made and the message names them (departure 41); the other sides keep theirs. A rectangle mirrored
    about a line to its right, filleted at the copy's top-left corner and at the original's top-right corner."""
    s = Sketch()
    rectangle(s, -100.0, -50.0, 40.0, 30.0)  # L1 bottom, L2 right, L3 top, L4 left
    s.add_line((-50.0, -60.0), (-50.0, -110.0))  # L5, the mirror line
    editor, session = make(s)
    assert editor.mirror(["L1", "L2", "L3", "L4"], "L5"), editor.message  # L6 to L9, each tied to its original
    if which == "copy":
        first, second = ("L8", (-35.0, -20.0)), ("L7", (-40.0, -25.0))  # the copies of L3 and L2, the corner at (-40, -20)
    else:
        first, second = ("L3", (-65.0, -20.0)), ("L2", (-60.0, -25.0))  # the original's corner at (-60, -20)
    assert editor.fillet(first, second, 3.0), editor.message
    sk = editor.sketch
    assert sorted(c.refs for c in sk.constraints.values() if c.type == "symmetric") == [["L1", "L6", "L5"], ["L4", "L9", "L5"]]
    arc = next(e for e in sk.entities.values() if e.type == "arc")
    assert arc.radius == 3.0 and abs(line_gap(sk.entities[first[0]], arc.center) - 3.0) < 1e-9 and abs(line_gap(sk.entities[second[0]], arc.center) - 3.0) < 1e-9
    assert editor.report.status == "ok" and editor.report.redundant == [] and len(session.pushed) == 2  # the mirror, then the fillet
    assert editor.message == "Filleted the first line and the second line with a 3 mm radius; removed the Symmetry constraints mirroring them about the fifth line", editor.message


def test_a_point_symmetric_on_a_moved_corner_end_goes_with_the_fillet_named_and_the_cut_line_keeps_its_direction():
    """Decision 88 (U76 widened; session 8e's open point (vvvvvv)): a point Symmetric the user put on a single corner
    end held that end after the fillet had moved it along the line (L1's end to (35, 0)): the pair's middle sat at
    (47.5, 0) against the line of symmetry at x = 50, and the solve met it by moving all the free geometry, L1 turned
    1.7 degrees (its end at (35.17, 1.07)), the line of symmetry and the partner moved too. A fillet trims a line back
    along itself and never turns it, so that Symmetric goes with the corner's Coincident, as Mirror's does (decision
    78), and the message names it (departure 41)."""
    s = corner(90.0)  # L1 along X to (40, 0), L2 up from there, joined
    s.add_line((50.0, -20.0), (50.0, 40.0))  # L3, a free vertical line: the line of symmetry
    s.add_line((60.0, 0.0), (80.0, 0.0))  # L4, its start the mirror of L1's end about L3
    s.add_constraint("symmetric", ["L1.end", "L4.start", "L3"])
    editor, session = make(s)
    assert editor.fillet(("L1", (30, 0)), ("L2", (40, 20)), 5.0), editor.message
    sk = editor.sketch
    l1 = sk.entities["L1"]
    assert math.dist(l1.start, (0.0, 0.0)) < 1e-6 and math.dist(l1.end, (35.0, 0.0)) < 1e-6, f"the cut line turned: {l1.start} to {l1.end}"
    assert math.dist(sk.entities["L4"].start, (60.0, 0.0)) < 1e-6 and math.dist(sk.entities["L3"].start, (50.0, -20.0)) < 1e-6  # nothing else moved
    assert not any(c.type == "symmetric" for c in sk.constraints.values())
    assert editor.report.status == "ok" and editor.report.redundant == [] and len(session.pushed) == 1
    assert editor.message == ("Filleted the first line and the second line with a 5 mm radius; removed the Symmetry constraint mirroring "
                              "the first line's end and the fourth line's start about the third line"), editor.message


def curve_gap(entity, xy) -> float:
    """The distance from ``xy`` to a curve entity (OCCT's projection)."""
    from OCP.Geom2dAPI import Geom2dAPI_ProjectPointOnCurve
    from OCP.gp import gp_Pnt2d

    projector = Geom2dAPI_ProjectPointOnCurve(gp_Pnt2d(*map(float, xy)), spec_of(entity).curve2d(entity))
    return projector.LowerDistance() if projector.NbPoints() else float("inf")


def test_an_exploded_letters_b_spline_unfixed_is_filleted_to_a_line_tangent_and_clean():
    """Decision 14's measurement (2026-10-24): an exploded letter's B-spline with its Fix removed, filleted to a line
    crossing it at 60 degrees: the arc is tangent to both within 1e-9 mm, its ends meet the line's end and the kept
    piece's end, the solve is clean and nothing is redundant, so B-splines stay accepted. Measured before the test
    was written: 4.4e-16 mm off the radius, dof 6, nothing named, on "D", "O" and "C" in Arial at R0.5, R1 and R2."""
    s = Sketch()
    text = s.add_text((0.0, 0.0), (40.0, 25.0), "D", {"height": 20.0, "font": "Arial"})
    pieces = [s.entities[i] for i in explode_text(s, text.id)]
    b = max((e for e in pieces if e.type == "bspline"), key=lambda e: g2.drawn_range(e)[1] - g2.drawn_range(e)[0])
    for cid, c in list(s.constraints.items()):
        if c.type == "fix" and c.refs == [b.id]:
            del s.constraints[cid]  # UnFix (9.2): the letter's curve may move
    lo, hi = g2.drawn_range(b)
    mid = g2.point_at(b, (lo + hi) / 2)
    ahead = g2.point_at(b, lo + (hi - lo) * 0.55)
    tx, ty = ahead[0] - mid[0], ahead[1] - mid[1]
    tx, ty = tx / math.hypot(tx, ty), ty / math.hypot(tx, ty)
    a = math.radians(60)
    dx, dy = tx * math.cos(a) - ty * math.sin(a), tx * math.sin(a) + ty * math.cos(a)
    line = s.add_line((mid[0] - 15 * dx, mid[1] - 15 * dy), (mid[0] + 15 * dx, mid[1] + 15 * dy))
    editor, _session = make(s)
    assert editor.fillet((line.id, (mid[0] + 8 * dx, mid[1] + 8 * dy)), (b.id, g2.point_at(b, lo + (hi - lo) * 0.3)), 1.0), editor.message
    sk = editor.sketch
    arc = next(e for e in sk.entities.values() if e.type == "arc")
    assert arc.radius == 1.0
    kept = next(e for e in sk.entities.values() if e.type == "bspline" and any(math.dist(end, p) < 1e-9 for end in (arc.start, arc.end) for p in e.points().values()))
    assert abs(line_gap(sk.entities[line.id], arc.center) - 1.0) < 1e-9  # tangent to the line
    assert abs(curve_gap(kept, arc.center) - 1.0) < 1e-9  # tangent to the letter's curve
    line_ends = (sk.entities[line.id].start, sk.entities[line.id].end)
    assert min(math.dist(end, p) for end in (arc.start, arc.end) for p in line_ends) < 1e-9  # the line's cut end is at the arc
    assert sorted(c.type for c in sk.constraints.values() if arc.id in {sk.entity_of(r) for r in c.refs}) == ["coincident", "coincident", "tangent", "tangent"]
    report = solve_sketch(sk)
    assert report.status == "ok" and report.redundant == [] and report.conflicting == [] and report.partially_redundant == []
    assert abs(curve_gap(sk.entities[kept.id], sk.entities[arc.id].center) - 1.0) < 1e-9  # still tangent after the solve
