"""The planar region split of a sketch (``core.sketch.regions``, reference
2.1 and 8): every closed region the profile curves bound, a click picking
the smallest one, holes and islands, and the timing limits set from the
figures measured before these tests were written: the hand-off's smoke
measured 1.7 ms for 50 random entities and 237 ms for 400 (719 regions);
this file's denser ``random_sketch`` (4214 regions at 400 entities) took
11 s until the node lookup became a hash grid, then 2.4 ms at 50 and
118 ms at 400 on Dwayne's PC. The split therefore runs on commits only
(drag release, tool end, undo, redo), never per drag frame or hover."""

from __future__ import annotations

import math
import os
import random
import time

import pytest

from jjcad.core.sketch import Sketch
from jjcad.core.sketch.regions import Region, entity_ids_in_regions, pick_region, regions
from tests.unit.sketch.conftest import rectangle

# Limits: ten times the measured figures (2.4 ms at 50 entities, 118 ms at 400 with the hash grid), on this PC. The
# hosted runner takes about seven times as long (run 949: 1204.6 ms at 400, the best of 3, the slowest 1498.6 ms, against
# 169.4 ms here; its headless job 596 s against run 945's 461 s), so it has its own tier, three times the local limits,
# keyed on GITHUB_ACTIONS or CI as the timing rule asks (.claude/rules/ui-and-tests.md, "Timing"; KB B33)
RUNNER = bool(os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI"))
LIMIT_50_S = 0.075 if RUNNER else 0.025
LIMIT_400_S = 3.6 if RUNNER else 1.2


def areas(found: list[Region]) -> list[float]:
    return [round(r.area, 6) for r in found]


def test_rectangle_is_one_region():
    sketch = Sketch()
    rectangle(sketch, 0, 0, 40, 20)
    found = regions(sketch)
    assert len(found) == 1
    region = found[0]
    assert region.area == pytest.approx(800) and region.holes == []
    assert region.entity_ids == ["L1", "L2", "L3", "L4"] or set(region.entity_ids) == {"L1", "L2", "L3", "L4"}
    assert all(edge.index == 0 for edge in region.boundary)  # every side is whole
    assert region.contains((20, 10)) and not region.contains((50, 10))


def test_a_centerline_across_a_rectangle_makes_two_regions_and_the_pick_takes_the_right_half():
    sketch = Sketch()
    rectangle(sketch, 0, 0, 50, 20)
    sketch.add_line((25, -5), (25, 25), linetype="centerline")
    found = regions(sketch)
    assert areas(found) == [500.0, 500.0]
    right = pick_region(found, (40, 10))
    left = pick_region(found, (10, 10))
    assert right is not None and left is not None and right != left
    assert found[right].contains((40, 10)) and not found[right].contains((10, 10))
    assert pick_region(found, (60, 10)) is None
    # the centerline is split into pieces, the top and bottom sides too; the dangling ends bound nothing
    pieces = {(e.entity_id, e.index) for region in found for e in region.boundary}
    assert ("L5", 1) in pieces and ("L1", 0) in pieces and ("L1", 1) in pieces
    assert entity_ids_in_regions(found) == {"L1", "L2", "L3", "L4", "L5"}


def test_a_construction_line_splits_nothing():
    sketch = Sketch()
    rectangle(sketch, 0, 0, 50, 20)
    sketch.add_line((25, -5), (25, 25), linetype="construction")
    found = regions(sketch)
    assert areas(found) == [1000.0]
    assert "L5" not in entity_ids_in_regions(found)


def test_a_circle_inside_a_rectangle_is_an_island_and_a_hole():
    sketch = Sketch()
    rectangle(sketch, 0, 0, 40, 20)
    sketch.add_circle((20, 10), 3)
    found = regions(sketch)
    assert len(found) == 2
    island, outer = found  # smallest first
    assert island.area == pytest.approx(math.pi * 9, rel=1e-3) and island.holes == []
    assert island.boundary[0].is_full_circle and island.entity_ids == ["C1"]
    assert outer.area == pytest.approx(800) and len(outer.holes) == 1
    assert outer.holes[0][0].entity_id == "C1" and outer.holes[0][0].is_full_circle
    assert outer.contains((5, 5)) and not outer.contains((20, 10)) and island.contains((20, 10))
    assert pick_region(found, (20, 10)) == 0 and pick_region(found, (5, 5)) == 1


def test_two_overlapping_rectangles_give_three_regions():
    sketch = Sketch()
    rectangle(sketch, 0, 0, 40, 20)
    rectangle(sketch, 30, 10, 40, 20)
    found = regions(sketch)
    assert areas(found) == [100.0, 700.0, 700.0]
    assert pick_region(found, (35, 15)) == 0  # the overlap is the smallest region
    assert pick_region(found, (10, 10)) in (1, 2) and pick_region(found, (60, 25)) in (1, 2)
    assert pick_region(found, (10, 10)) != pick_region(found, (60, 25))


def test_a_hole_with_an_island_inside_it():
    sketch = Sketch()
    rectangle(sketch, 0, 0, 100, 60)
    sketch.add_circle((50, 30), 20)
    sketch.add_circle((50, 30), 5)
    found = regions(sketch)
    assert len(found) == 3
    assert areas(found)[0] == pytest.approx(math.pi * 25, rel=1e-3)
    assert found[1].area == pytest.approx(math.pi * 400, rel=1e-3) and len(found[1].holes) == 1  # the annulus has the small circle as its hole
    assert found[2].area == pytest.approx(6000) and len(found[2].holes) == 1  # the plate has the big circle as its hole
    assert found[2].holes[0][0].entity_id == "C1" and found[1].holes[0][0].entity_id == "C2"


def test_an_open_chain_and_a_lone_line_bound_nothing():
    sketch = Sketch()
    sketch.add_line((0, 0), (30, 0))
    sketch.add_line((30, 0), (30, 20))
    sketch.add_line((50, 50), (80, 90))
    assert regions(sketch) == []


def test_a_line_through_a_circle_splits_it_in_two():
    sketch = Sketch()
    sketch.add_circle((0, 0), 10)
    sketch.add_line((-20, 0), (20, 0))
    found = regions(sketch)
    assert len(found) == 2 and all(a == pytest.approx(math.pi * 50, rel=1e-3) for a in areas(found))
    assert pick_region(found, (0, 5)) != pick_region(found, (0, -5))


@pytest.mark.parametrize(
    ("closed", "size"),
    [("circle", 10.0), ("circle", 10.0 - 1e-13), ("circle", 10.0 + 1e-14), ("ellipse", 10.0)],
    ids=["circle touching", "circle a hair short", "circle a hair past", "ellipse touching"],
)
def test_a_closed_curve_touching_the_sides_of_a_rectangle_bounds_its_inside_and_the_four_corners(closed, size):
    """Session 4f fix 2: a closed curve tangent to lines (the 3-Tangent and
    2-Tangent tools hold a circle so by Tangent constraints, which the
    solver leaves up to about 1e-14 mm off) cuts each line once where it
    touches it, and the regions are its inside and the corners round it.
    The split found no cut for a line a hair outside the circle (a
    discriminant threshold in mm to the fourth power) and two cuts a hair
    apart for one a hair inside, and at a contact the walk ordered the line
    and the curve leaving in the same direction by rounding: the inside and
    the corners came out as one invalid region (`p2c4` step 6, session 4e
    review). An ellipse (OCCT's intersection, a general curve's bend) too."""
    sketch = Sketch()
    if closed == "circle":
        rectangle(sketch, -10, -10, 20, 20)
        sketch.add_circle((0, 0), size)
        inside, box = math.pi * size**2, 400.0
    else:
        rectangle(sketch, -2 * size, -size, 4 * size, 2 * size)
        sketch.add_ellipse((0, 0), 2 * size, size, 0.0)
        inside, box = math.pi * 2 * size * size, 8 * size * size
    found = regions(sketch)
    curve_id = next(e.id for e in sketch.entities.values() if e.type == closed)
    assert len(found) == 5, areas(found)
    assert found[-1].entity_ids == [curve_id] and found[-1].area == pytest.approx(inside, abs=1e-6)
    corners = found[:-1]
    assert all(len(r.entity_ids) == 3 and curve_id in r.entity_ids and r.area == pytest.approx((box - inside) / 4, abs=1e-6) for r in corners), areas(found)
    assert pick_region(found, (0, 0)) == len(found) - 1


@pytest.mark.parametrize("across", ["", "small", "big"], ids=["two circles", "and a line across the small one", "and a line across the big one"])
def test_two_circles_held_tangent_a_hair_deep_bound_their_discs_and_their_faces_build(across):
    """Fault 3 (session 7's random-order test, seeds 11 and 21; decision 50): a circular pattern's copy held tangent
    to another circle, as the solver left them, the centres 15 mm apart less 1.4e-14 mm for radii 9 and 6 (seed 11's
    C24 and C3). The overlap reads as two crossings about 3.3e-7 mm either side of the touch point, one node; the
    split kept the pieces between them by angle (more than 1e-9 rad apart), so a piece began and ended on that node,
    and building it raised ``GC_MakeArcOfCircle::Value() - no result`` in the commit. Crossings on a circle that land
    on one node are one crossing (as a tangent line's are, A10). On the small circle the two lie either side of angle
    pi, between a line's two crossings when one crosses it; on the big one either side of angle 0, the first and the
    last of its crossings when a line crosses it too."""
    from jjcad.core.sketch import build_result, origin_plane, solve_sketch

    sketch = Sketch()
    small = sketch.add_circle((-112.5, -105.0), 6.0)
    big = sketch.add_circle((-127.49999999999999, -105.00000000000001), 9.0)
    expected = {"": [36.0, 81.0], "small": [18.0, 18.0, 81.0], "big": [36.0, 40.5, 40.5]}[across]
    if across:
        x = -112.5 if across == "small" else -127.5
        sketch.add_line((x, -120.0), (x, -90.0))  # through the circle's centre: its two halves
    result = build_result("Sketch1", sketch, origin_plane("XY"), solve_sketch(sketch, write=False))  # raised
    assert len(result.profiles) == len(expected)
    found = regions(sketch)
    assert sorted(areas(found)) == [pytest.approx(math.pi * a, abs=1e-6) for a in sorted(expected)], areas(found)
    assert {small.id, big.id} <= entity_ids_in_regions(found)


def _chain(sketch: Sketch, start, steps) -> None:
    """Curves joined end to end from ``start``, as the Line tool chains them: ``("line", to)``; ``("tangent", to)``,
    the press-drag tangent arc leaving the last curve along it, stored as the tool stores it (``tangent_arc``: an arc
    turning right keeps its negative sweep); ``("corner", centre, a0, a1)``, an R5 corner stored counter-clockwise."""
    from jjcad.plugins.sketch.tools import tangent_arc

    at, direction = start, None
    for step in steps:
        if step[0] == "line":
            sketch.add_line(at, step[1])
            direction, at = (step[1][0] - at[0], step[1][1] - at[1]), step[1]
        elif step[0] == "tangent":
            centre, r, a0, a1 = tangent_arc(at, direction, step[1])
            sketch.add_arc(centre, r, a0, a1)
            sign = 1.0 if a1 > a0 else -1.0
            direction, at = (-math.sin(a1) * sign, math.cos(a1) * sign), step[1]
        else:
            _kind, centre, a0, a1 = step
            sketch.add_arc(centre, 5.0, min(a0, a1), max(a0, a1))
            direction = (-math.sin(a1) * (1 if a1 > a0 else -1), math.cos(a1) * (1 if a1 > a0 else -1))
            at = (centre[0] + 5.0 * math.cos(a1), centre[1] + 5.0 * math.sin(a1))


H = math.pi / 2
# p2c6's card holder (step 4, decision 170): 90 x 55 from (-100, 10), R5 corners, a thumb notch 10 deep with a
# tangent arc of R10 about (-55, 55); counter-clockwise round the card the notch's arc turns right (the tool keeps
# it clockwise, start 0 and end -pi), clockwise round the card it turns left
CARD_COUNTER_CLOCKWISE = ((-95, 10), [
    ("line", (-15, 10)), ("corner", (-15, 15), -H, 0.0), ("line", (-10, 60)), ("corner", (-15, 60), 0.0, H), ("line", (-45, 65)),
    ("line", (-45, 55)), ("tangent", (-65, 55)), ("line", (-65, 65)), ("line", (-95, 65)), ("corner", (-95, 60), H, 2 * H),
    ("line", (-100, 15)), ("corner", (-95, 15), 2 * H, 3 * H),
])
CARD_CLOCKWISE = ((-100, 15), [
    ("line", (-100, 60)), ("corner", (-95, 60), 2 * H, H), ("line", (-65, 65)), ("line", (-65, 55)), ("tangent", (-45, 55)),
    ("line", (-45, 65)), ("line", (-15, 65)), ("corner", (-15, 60), H, 0.0), ("line", (-10, 15)), ("corner", (-15, 15), 0.0, -H),
    ("line", (-95, 10)), ("corner", (-95, 15), -H, -2 * H),
])
CARD_AREA = 90 * 55 - 4 * (25 - 25 * math.pi / 4) - 20 * 10 - 50 * math.pi  # less the corners, the notch's sides and its half disc
# a slot drawn as lines and two press-drag tangent arcs, 30 between its ends' centres, 10 wide
SLOT_COUNTER_CLOCKWISE = ((0, 0), [("line", (30, 0)), ("tangent", (30, 10)), ("line", (0, 10)), ("tangent", (0, 0))])
SLOT_CLOCKWISE = ((0, 10), [("line", (30, 10)), ("tangent", (30, 0)), ("line", (0, 0)), ("tangent", (0, 10))])
SLOT_AREA = 30 * 10 + 25 * math.pi


def _slot_tool(sketch: Sketch, c1, c2) -> None:
    """The Slot tool's outline from ``c1`` to ``c2``, half-width 5: two sides and two half-turn ends."""
    from jjcad.plugins.sketch.slot_tools import straight_slot_outline

    top, bottom, cap1, cap2 = straight_slot_outline(c1, c2, 5.0)
    sketch.add_line(*top)
    sketch.add_line(*bottom)
    sketch.add_arc(*cap1)
    sketch.add_arc(*cap2)


CARD_INSIDE, CARD_OUTSIDE = [(-80, 40), (-30, 60), (-55, 40)], [(-55, 50), (-55, 60), (-55, 46), (-48, 52)]
SLOT_INSIDE, SLOT_OUTSIDE = [(15, 5), (33, 5), (-3, 5)], [(36, 5), (-6, 5), (15, 12)]


@pytest.mark.parametrize(
    "draw, area, inside, outside",
    [
        (lambda s: _chain(s, *CARD_COUNTER_CLOCKWISE), CARD_AREA, CARD_INSIDE, CARD_OUTSIDE),
        (lambda s: _chain(s, *CARD_CLOCKWISE), CARD_AREA, CARD_INSIDE, CARD_OUTSIDE),
        (lambda s: _chain(s, *SLOT_COUNTER_CLOCKWISE), SLOT_AREA, SLOT_INSIDE, SLOT_OUTSIDE),
        (lambda s: _chain(s, *SLOT_CLOCKWISE), SLOT_AREA, SLOT_INSIDE, SLOT_OUTSIDE),
        (lambda s: _slot_tool(s, (0, 5), (30, 5)), SLOT_AREA, SLOT_INSIDE, SLOT_OUTSIDE),
        (lambda s: _slot_tool(s, (30, 5), (0, 5)), SLOT_AREA, SLOT_INSIDE, SLOT_OUTSIDE),
    ],
    ids=[
        "card holder, the notch turning right (a clockwise arc)", "card holder drawn the other way round", "slot by Line, the ends turning left",
        "slot by Line, the ends turning right", "Slot tool, left to right", "Slot tool, right to left",
    ],
)
def test_a_half_turn_arc_drawn_either_way_round_bounds_the_profile_it_draws(draw, area, inside, outside):
    """Decision 170 (X11): the card holder's thumb notch drawn right in p2c6 while its profile filled the whole circle,
    the other half of the half-turn arc. The tangent-arc tools keep an arc turning right with its negative sweep (start
    0, end -pi for the notch), the model's own form, which the drawn edge reads that way; the region split read every
    arc counter-clockwise from its start to its end, so a negative sweep gave the arc's complement: for a half turn
    the circle's other half. One region, the drawn outline's area, and a valid face of that area."""
    from jjcad.core.sketch import build_result, origin_plane, solve_sketch
    from tests.unit.sketch.test_regions_curves import face_area

    sketch = Sketch()
    draw(sketch)
    found = regions(sketch)
    assert areas(found) == [pytest.approx(area, abs=1e-6)], areas(found)
    assert all(found[0].contains(p) for p in inside) and not any(found[0].contains(p) for p in outside)
    result = build_result("Sketch1", sketch, origin_plane("XY"), solve_sketch(sketch, write=False))
    assert len(result.profiles) == 1 and face_area(result.profiles[0]) == pytest.approx(area, abs=1e-6)


def random_sketch(count: int, seed: int) -> Sketch:
    """Lines, circles and arcs scattered over a 200 mm square (the hand-off's timing sketch)."""
    rng = random.Random(seed)
    sketch = Sketch()
    for i in range(count):
        kind = i % 3
        x, y = rng.uniform(0, 200), rng.uniform(0, 200)
        if kind == 0:
            sketch.add_line((x, y), (x + rng.uniform(-60, 60), y + rng.uniform(-60, 60)))
        elif kind == 1:
            sketch.add_circle((x, y), rng.uniform(5, 30))
        else:
            a0 = rng.uniform(0, 2 * math.pi)
            sketch.add_arc((x, y), rng.uniform(5, 30), a0, a0 + rng.uniform(0.5, 5.0))
    return sketch


@pytest.mark.timing
@pytest.mark.parametrize("count, limit", [(50, LIMIT_50_S), (400, LIMIT_400_S)])
def test_region_split_timing(count, limit):
    sketch = random_sketch(count, seed=7)
    regions(sketch)  # warm up
    times = []
    for _ in range(3):
        start = time.perf_counter()
        found = regions(sketch)
        times.append(time.perf_counter() - start)
    best = min(times)
    line = f"{count} entities: {best * 1000:.1f} ms, the best of 3 (the slowest {max(times) * 1000:.1f} ms), limit {limit * 1000:.0f} ms, {'runner' if RUNNER else 'local'} tier"
    print(line)
    assert found, "the random sketch has closed regions"
    assert best < limit, line
