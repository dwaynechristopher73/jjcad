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
import random
import time

import pytest

from jjcad.core.sketch import Sketch
from jjcad.core.sketch.regions import Region, entity_ids_in_regions, pick_region, regions
from tests.unit.sketch.conftest import rectangle

# Limits: ten times the measured figures (2.4 ms at 50 entities, 118 ms at 400 with the hash grid).
LIMIT_50_S = 0.025
LIMIT_400_S = 1.2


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
    line = f"{count} entities: {best * 1000:.1f} ms, the best of 3 (the slowest {max(times) * 1000:.1f} ms), limit {limit * 1000:.0f} ms"
    print(line)
    assert found, "the random sketch has closed regions"
    assert best < limit, line
