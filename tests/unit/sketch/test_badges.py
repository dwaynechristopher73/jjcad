"""Chunk 2: where constraint badges sit (headless, reference 9.2, 14.9):
one per member for the pair constraints, none for a chain joint or Fix,
stacked when several share an entity, generous hit boxes, and the picker
finding the badge under a point."""

from __future__ import annotations

import math

from jjcad.core.sketch import Sketch
from jjcad.core.sketch.badges import BADGE_GAP, BADGE_HIT_PIXELS, BADGE_OFFSET, BADGE_STEP, badge_anchors, badge_rects, pick_badge
from tests.unit.sketch.test_selection import project


def sketch_with_badges() -> Sketch:
    sketch = Sketch()
    sketch.add_line((0, 0), (40, 0))
    sketch.add_line((0, 10), (40, 12))
    sketch.add_line((40, 0), (40, 30))
    sketch.add_circle((60, 10), 5)
    sketch.add_arc((80, 10), 5, 0.0, math.pi)
    sketch.add_point((20, 5))
    sketch.add_constraint("coincident", ["L1.end", "L3.start"], badge=False)  # a joint: no badge
    sketch.add_constraint("horizontal", ["L1"])  # K2
    sketch.add_constraint("vertical", ["L3"])  # K3
    sketch.add_constraint("parallel", ["L1", "L2"])  # K4: one per line
    sketch.add_constraint("fix", ["C1"])  # K5: none
    sketch.add_constraint("coincident", ["P1", "L2"])  # K6: point on curve, one badge
    sketch.add_constraint("concentric", ["C1", "A1"])  # K7: one near the centre
    sketch.add_constraint("equal", ["C1", "A1"])  # K8: one per member
    sketch.add_constraint("symmetric", ["L1.start", "L2.start", "L3"])  # K9: one per point plus the axis
    sketch.add_constraint("tangent", ["L3", "A1"])  # K10: one per curve
    return sketch


def test_badge_anchors_follow_the_reference_table():
    sketch = sketch_with_badges()
    anchors = badge_anchors(sketch)
    by_constraint: dict[str, list] = {}
    for anchor in anchors:
        by_constraint.setdefault(anchor.constraint_id, []).append(anchor)
    assert "K1" not in by_constraint and "K5" not in by_constraint  # joint and Fix: no badge
    assert [a.badge for a in by_constraint["K2"]] == ["hv"] and by_constraint["K2"][0].rotate is False
    assert by_constraint["K2"][0].at == (20.0, 0.0)  # beside the line's midpoint
    assert by_constraint["K3"][0].rotate is True  # the comb turns for a vertical line
    assert len(by_constraint["K4"]) == 2 and {a.badge for a in by_constraint["K4"]} == {"parallel"}
    assert len(by_constraint["K6"]) == 1 and by_constraint["K6"][0].at == (20.0, 5.0)
    assert len(by_constraint["K7"]) == 1 and by_constraint["K7"][0].at == (60.0, 10.0)
    assert len(by_constraint["K8"]) == 2
    assert len(by_constraint["K9"]) == 3  # two mirrored points and the axis
    assert len(by_constraint["K10"]) == 2
    # several badges on one entity stack along it: L1 carries the horizontal and the parallel
    on_l1 = [a for a in anchors if a.at == (20.0, 0.0)]
    assert sorted(a.slot for a in on_l1) == [0, 1]


def test_badge_rects_are_generous_offset_from_the_curve_and_pickable():
    sketch = sketch_with_badges()
    rects = badge_rects(sketch, project)
    k2 = next((anchor, rect) for anchor, rect in rects if anchor.constraint_id == "K2")
    anchor, (x0, y0, x1, y1) = k2
    assert x1 - x0 == BADGE_HIT_PIXELS and y1 - y0 == BADGE_HIT_PIXELS
    mid = project(20, 0)
    centre = ((x0 + x1) / 2, (y0 + y1) / 2)
    assert math.dist(mid, centre) == pytest_approx(BADGE_OFFSET)  # beside the line, not on it
    assert centre[1] != mid[1]  # perpendicular to a horizontal line is vertical on screen
    assert pick_badge(sketch, centre, project) == "K2"
    assert pick_badge(sketch, (centre[0] + 7, centre[1] + 7), project) == "K2"  # anywhere in the box
    assert pick_badge(sketch, project(5, 0), project) is None  # the line itself, away from its badges, is not a badge
    # the parallel badge on L1 sits one step further along the line
    k4 = [rect for a, rect in rects if a.constraint_id == "K4" and a.at == (20.0, 0.0)][0]
    assert abs(((k4[0] + k4[2]) / 2) - centre[0]) == pytest_approx(BADGE_STEP)


def test_the_badges_stacked_at_one_point_stand_in_a_row_centred_under_it_with_a_gap():
    """Chunk 6b item N13 (chunk 4 finding (d), p2c4 step 5): a Center Rectangle's centre point lies on both
    diagonals, two point-on-curve badges at one point. They stood edge to edge from the point rightwards (16 px boxes
    a 16 px step apart), so they read as one wide badge, the second crossed by the dashed diagonal; badges stacked at
    one point now stand in a row centred under it, a gap between them. A badge alone at a point keeps its place, and
    the badges stacked along a curve keep theirs."""
    sketch = Sketch()
    one = sketch.add_line((-25, -17.5), (25, 17.5)).id  # the diagonals of a 50 by 35 rectangle (p2c4 step 5's proportions)
    other = sketch.add_line((-25, 17.5), (25, -17.5)).id
    centre = sketch.add_point((0, 0)).id
    sketch.add_constraint("coincident", [centre, one])
    sketch.add_constraint("coincident", [centre, other])
    rects = [rect for _anchor, rect in badge_rects(sketch, project)]
    assert len(rects) == 2
    (a0, a1, a2, a3), (b0, b1, b2, b3) = sorted(rects)
    assert b0 - a2 >= BADGE_GAP - 1e-6 and a1 == b1, rects  # side by side, a gap between them
    middle = project(0, 0)
    assert (a0 + b2) / 2 == pytest_approx(middle[0])  # the row is centred under the point
    assert a1 > middle[1]  # below it, as one badge at a point stands
    lone = Sketch()
    line = lone.add_line((0, 0), (40, 0)).id
    lone.add_constraint("coincident", [lone.add_point((20, 5)).id, line])
    ((anchor, rect),) = badge_rects(lone, project)
    at = project(20, 5)
    assert anchor.slot == 0 and ((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2) == (pytest_approx(at[0]), pytest_approx(at[1] + BADGE_OFFSET))


def test_a_two_point_horizontal_at_a_rows_point_stays_out_of_the_row():
    """N13's review: a two-point Horizontal keyed at its first point but drawn midway joined the point's row, so a
    Center Rectangle's centre with one showed its two badges as a row of three, off centre."""
    sketch = Sketch()
    one = sketch.add_line((-25, -17.5), (25, 17.5)).id
    other = sketch.add_line((-25, 17.5), (25, -17.5)).id
    centre = sketch.add_point((0, 0)).id
    far = sketch.add_point((40, 0)).id
    sketch.add_constraint("coincident", [centre, one])
    sketch.add_constraint("coincident", [centre, other])
    sketch.add_constraint("horizontal", [centre, far])
    row = [a for a in badge_anchors(sketch) if a.badge == "coincident"]
    assert [a.row for a in row] == [2, 2] and sorted(a.slot for a in row) == [0, 1]


def pytest_approx(value):
    import pytest

    return pytest.approx(value, abs=1e-6)
