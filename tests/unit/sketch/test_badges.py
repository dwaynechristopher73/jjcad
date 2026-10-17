"""Chunk 2: where constraint badges sit (headless, reference 9.2, 14.9):
one per member for the pair constraints, none for a chain joint or Fix,
stacked when several share an entity, generous hit boxes, and the picker
finding the badge under a point."""

from __future__ import annotations

import math

from jjcad.core.sketch import Sketch
from jjcad.core.sketch.badges import BADGE_HIT_PIXELS, BADGE_OFFSET, BADGE_STEP, badge_anchors, badge_rects, pick_badge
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


def pytest_approx(value):
    import pytest

    return pytest.approx(value, abs=1e-6)
