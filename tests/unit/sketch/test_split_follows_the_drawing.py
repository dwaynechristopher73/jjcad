"""Phase 2.5 item E28: the region split's time follows the drawing's size, and its answer is the one it always gave.

S344 (7) measured the split at 1.29 s for about 2,900 pieces of a text and 18.91 s at 20,000: five of its steps compared
each piece, hole, end or name with every other (``regions._touching_pairs``, ``_prune``, ``assemble`` and
``profile_keys``, and ``profiles._node_groups``). Each is asked of ``regions.Spans`` or of cells now. Two things are
held here. The answer: on random drawings the same regions, pieces, holes, keys and joined ends as the forms before the
item, which are kept below as they stood, word for word but for their names. The work: the calls each step makes, counted
and not timed, grow with the drawing (twice the drawing, about twice the calls; four times before).
"""

from __future__ import annotations

import math
import random
import sys

import pytest

from jjcad.core.sketch import profiles, regions
from jjcad.core.sketch.entity_types import spec_of
from jjcad.core.sketch.model import Sketch
from jjcad.core.sketch.regions import NODE_TOLERANCE, Cycle, Outline, Region, Spans, _boxes_touch, _Nodes, _point_in_polygon

XY = {"kind": "origin", "name": "XY"}


# -- the forms before the item ------------------------------------------------------------------------------------------
def pairs_before(curves):
    order = sorted(range(len(curves)), key=lambda i: curves[i].box[0])
    active: list[int] = []
    for i in order:
        a = curves[i]
        active = [j for j in active if curves[j].box[2] + NODE_TOLERANCE >= a.box[0]]
        for j in active:
            if _boxes_touch(a, curves[j]):
                yield a, curves[j]
        active.append(i)


def prune_before(edges, nodes):
    alive = list(edges)
    while True:
        degree: dict[int, int] = {}
        for edge in alive:
            a, b = nodes.get(edge.start), nodes.get(edge.end)
            degree[a] = degree.get(a, 0) + 1
            degree[b] = degree.get(b, 0) + 1
        kept = [e for e in alive if degree[nodes.get(e.start)] >= 2 and degree[nodes.get(e.end)] >= 2]
        if len(kept) == len(alive):
            return kept
        alive = kept


def contains_before(region: Region, point) -> bool:
    return _point_in_polygon(point, region.polygon) and not any(_point_in_polygon(point, hole) for hole in region.hole_polygons)


def assemble_before(found: list[Cycle]) -> list[Region]:
    bounded: list[Region] = []
    outer_cycles = []
    for cycle in found:
        if cycle.area > 0:
            bounded.append(Region(cycle.edges, [], cycle.polygon, [], cycle.area))
        else:
            outer_cycles.append((cycle.polygon, cycle.edges, -cycle.area))
    bounded.sort(key=lambda r: r.area)
    for polygon, sub_edges, hole_area in outer_cycles:
        probe = polygon[0]
        for region in bounded:
            if (
                region.area > hole_area * (1 + 1e-9) + 1e-9
                and contains_before(region, probe)
                and not any(_point_in_polygon(p, polygon) for p in region.polygon[:1])
            ):
                region.hole_polygons.append(polygon)
                region.holes.append(sub_edges)
                break
    return bounded


def keys_before(found: list[Region]) -> list[str]:
    def round_it(region):
        return list(region.boundary) + [e for hole in region.holes for e in hole]

    bounding: dict[str, set[int]] = {}
    for region in found:
        for edge in round_it(region):
            bounding.setdefault(edge.entity_id, set()).add(edge.index)
    keys: list[str] = []
    for region in found:
        held: dict[str, set[int]] = {}
        for edge in round_it(region):
            held.setdefault(edge.entity_id, set()).add(edge.index)
        names = [entity for entity, own in held.items() if own == bounding[entity]]
        names += [f"{entity}/{index + 1}" for entity, own in held.items() if own != bounding[entity] for index in own]
        key = "+".join(sorted(names))
        same = sum(1 for other in keys if other == key or other.startswith(f"{key}~"))
        keys.append(key if not same else f"{key}~{same + 1}")
    return keys


def node_groups_before(sketch: Sketch) -> dict[str, int]:
    groups = dict(sketch.joined_points())
    next_group = max(groups.values(), default=-1) + 1
    positions: list[tuple[int, tuple[float, float]]] = []
    for ref in sketch.point_refs():
        entity = sketch.entities[sketch.entity_of(ref)]
        spec = spec_of(entity)
        if not spec.is_curve or ref.partition(".")[2] not in spec.end_roles_of(entity):
            continue
        xy = sketch.point(ref)
        if ref in groups:
            positions.append((groups[ref], xy))
            continue
        for group, other in positions:
            if math.dist(xy, other) <= profiles.JOIN_TOLERANCE:
                groups[ref] = group
                break
        else:
            groups[ref] = next_group
            positions.append((next_group, xy))
            next_group += 1
    return groups


# -- the same answer ----------------------------------------------------------------------------------------------------
def drawing(seed: int) -> Sketch:
    """Lines, circles and arcs at random, half the drawings with every place on a 5 mm grid (ends that meet, curves that
    touch and lie on each other); rectangles one inside the next; chains, open or closed on themselves."""
    rng = random.Random(seed)
    sketch = Sketch(XY)
    grid = rng.random() < 0.5

    def at(reach: float = 50.0) -> tuple[float, float]:
        x, y = rng.uniform(-reach, reach), rng.uniform(-reach, reach)
        return (round(x / 5) * 5.0, round(y / 5) * 5.0) if grid else (x, y)

    def chain(points) -> None:
        for a, b in zip(points, points[1:]):
            if math.dist(a, b) > 0.1:
                sketch.add_line(a, b)

    for _ in range(rng.randint(1, 45)):
        kind = rng.random()
        if kind < 0.3:
            chain([at(), at()])
        elif kind < 0.5:
            sketch.add_circle(at(), rng.choice([0.5, 1, 2, 5, 10, 20, 45]))
        elif kind < 0.6:
            sketch.add_arc(at(), rng.choice([1, 5, 12.5, 20]), rng.uniform(0, 3), rng.uniform(3.2, 6))
        elif kind < 0.8:
            (x, y), w, h = at(), rng.choice([5, 10, 40]), rng.choice([5, 10, 40])
            for d in (0.9 * n for n in range(rng.randint(1, 3))):
                chain([(x + d, y + d), (x + w - d, y + d), (x + w - d, y + h - d), (x + d, y + h - d), (x + d, y + d)])
        else:
            points = [at(30) for _ in range(rng.randint(2, 9))]
            chain(points + points[:1] if rng.random() < 0.3 else points)
    return sketch


def told(found: list[Region]) -> list:
    return [(r.area, r.polygon, r.boundary, r.hole_polygons, r.holes) for r in found]


# 1842 is the one of the first 3,000 in which an island starts on the edge of another that its region already has
@pytest.mark.parametrize("seed", [*range(40), 1842])
def test_the_split_gives_what_it_gave_before(seed):
    sketch = drawing(seed)
    curves = regions._profile_curves(sketch)
    assert [(id(a), id(b)) for a, b in regions._touching_pairs(curves)] == [(id(a), id(b)) for a, b in pairs_before(curves)]
    nodes = _Nodes()
    edges = regions._split(sketch, nodes)
    assert regions._prune(edges, nodes) == prune_before(edges, nodes)
    found = regions.cycles(sketch)
    now = regions.assemble(found)
    assert told(now) == told(assemble_before(found))
    assert regions.profile_keys(now) == keys_before(now)
    assert profiles._node_groups(sketch) == node_groups_before(sketch)


def test_the_drawings_compared_hold_what_the_steps_are_for():
    """Islands, dangling pieces, cut curves and ends that meet with no joint: a comparison of drawings with none would
    hold whatever the steps did."""
    found = [regions.regions(drawing(seed)) for seed in range(40)]
    assert sum(len(r.holes) for regions_ in found for r in regions_) > 60
    assert sum("/" in key for regions_ in found for key in regions.profile_keys(regions_)) > 1000
    dropped = ends = 0
    for seed in range(40):
        sketch, nodes = drawing(seed), _Nodes()
        edges = regions._split(sketch, nodes)
        dropped += len(edges) - len(regions._prune(edges, nodes))
        groups = profiles._node_groups(sketch)
        ends += len(groups) - len(set(groups.values()))
    assert dropped > 200 and ends > 500


def test_an_end_beside_two_places_is_the_earlier_one_s():
    """Two ends too far apart to be one place, and a third within the tolerance of both."""
    sketch = Sketch(XY)
    for a, b in (((-10.0, 0.0), (0.0, 0.0)), ((10.0, 5.0), (1.5e-6, 0.0)), ((0.0, -10.0), (0.75e-6, 0.0))):
        sketch.add_line(a, b)
    groups = profiles._node_groups(sketch)
    assert groups == node_groups_before(sketch)
    assert groups["L3.end"] == groups["L1.end"] != groups["L2.end"]
    # the earlier place is the one read first, not the one of the lower number: a joint's ends are numbered before any is read
    sketch = Sketch(XY)
    for a, b in (((-10.0, 0.0), (0.0, 0.0)), ((10.0, 5.0), (1.5e-6, 0.0)), ((1.5e-6, 0.0), (20.0, 5.0)), ((0.0, -10.0), (0.75e-6, 0.0))):
        sketch.add_line(a, b)
    sketch.add_constraint("coincident", ["L2.end", "L3.start"])
    groups = profiles._node_groups(sketch)
    assert groups == node_groups_before(sketch)
    assert groups["L2.end"] < groups["L1.end"] == groups["L4.end"]


def test_profiles_of_one_boundary_are_still_numbered():
    """Two regions with one key are never met in a split; the rule that keeps their ids apart is held on made ones."""
    square = regions.regions(rectangle_at(0.0))[0]
    assert regions.profile_keys([square, square, square]) == keys_before([square, square, square]) == ["L1+L2+L3+L4", "L1+L2+L3+L4~2", "L1+L2+L3+L4~3"]


def rectangle_at(x: float) -> Sketch:
    sketch = Sketch(XY)
    p = [(x, 0.0), (x + 10, 0.0), (x + 10, 10.0), (x, 10.0)]
    for a, b in zip(p, p[1:] + p[:1]):
        sketch.add_line(a, b)
    return sketch


# -- what is near what --------------------------------------------------------------------------------------------------
def test_spans_give_back_every_stretch_that_meets_the_one_asked_about():
    rng = random.Random(28)
    held = []
    for _ in range(300):
        lo = rng.uniform(-1000, 1000)
        held.append((lo, lo + rng.choice([0.0, 1e-9, 0.01, 1.0, 64.0, 900.0])))
    held += [(1e15, 1e15), (-1e300, 1e300), (-math.inf, 5.0), (math.nan, math.nan), (-1.7e308, 1.7e308)]  # places no cell has (item E23)
    spans = Spans()
    for i, (lo, hi) in enumerate(held):
        spans.add(i, lo, hi)
    for lo, length in [(rng.uniform(-1100, 1100), rng.choice([0.0, 0.5, 300.0])) for _ in range(300)] + [(-1e300, 2e300), (-math.inf, math.inf), (1e15, 0.0)]:
        meeting = {i for i, (a, b) in enumerate(held) if a <= lo + length and b >= lo}
        assert meeting <= spans.near(lo, lo + length), (lo, length)
    assert len(spans.near(0.0, 0.0)) < 60  # and not every one it holds


def test_a_stretch_the_sweep_has_passed_is_looked_at_once():
    spans, asked = Spans(), []
    for i in range(10):
        spans.add(i, 0.0, 1.0)

    def stands(i: int) -> bool:
        asked.append(i)
        return i >= 8

    assert spans.near(0.0, 0.0, stands) == {8, 9} and len(asked) == 10
    assert spans.near(0.0, 0.0, stands) == {8, 9} and len(asked) == 12  # the eight passed are gone, not asked again


def test_an_outline_holds_the_points_its_polygon_holds():
    rng = random.Random(28)
    star = [((30 + 12 * (k % 2)) * math.cos(math.tau * k / 400), (30 + 12 * (k % 2)) * math.sin(math.tau * k / 400)) for k in range(400)]
    outline = Outline(star)
    places = [(rng.uniform(-50, 50), rng.uniform(-50, 50)) for _ in range(2000)] + star[:50]
    answers = [outline.holds(p) for p in places]
    assert answers == [_point_in_polygon(p, star) for p in places]
    assert 400 < sum(answers) < 1600


# -- the work follows the drawing ---------------------------------------------------------------------------------------
def test_an_outline_of_sixty_four_sides_is_asked_whole_and_one_of_more_by_its_sides_levels():
    for sides, by_level in ((64, False), (65, True)):
        outline = Outline([(math.cos(math.tau * i / sides), math.sin(math.tau * i / sides)) for i in range(sides)])
        assert outline.holds((0.0, 0.01)) and not outline.holds((2.0, 0.01))
        assert (outline._sides is not None) is by_level, f"{sides} sides"


def test_a_point_on_an_outlines_own_edge_is_read_alike_with_its_box_asked_first():
    """The even-odd test says yes to a point on an outline's left edge and no to one on its right: the box looked at before
    it (for a region round a hole, for a hole a region has) is let out so that it never answers for the outline."""
    square = [(5.0, 5.0), (15.0, 5.0), (15.0, 15.0), (5.0, 15.0)]
    holes = regions._Holes()
    holes.add(square)
    x0, y0, x1, y1 = regions._polygon_box(square)
    for point in ((5.0, 7.0), (15.0, 7.0), (7.0, 5.0), (7.0, 15.0), (4.9, 7.0), (15.1, 7.0), (10.0, 10.0)):
        inside = _point_in_polygon(point, square)
        assert holes.hold(point) is inside, point
        assert not inside or (x0 < point[0] < x1 and y0 <= point[1] <= y1), f"{point} is inside the outline and not inside its box"
    assert _point_in_polygon((5.0, 7.0), square), "the left edge is no longer the outline's own: this test asks nothing"


def lines(points) -> Sketch:
    sketch = Sketch(XY)
    for a, b in points:
        sketch.add_line(a, b)
    return sketch


def hatch(n: int, pitch: float = 0.5) -> Sketch:
    return lines([((0.0, pitch * i), (100.0, pitch * i)) for i in range(n)])


def fine_hatch(n: int) -> Sketch:
    """Every line of it within a millimetre: a stretch of no length stood in cells of one, all of them in one."""
    return hatch(n, 5e-5)


def close_hatch(n: int) -> Sketch:
    return hatch(n, 0.01)


def turned_hatch(n: int) -> Sketch:
    """A hatch as a turn leaves it: each line's two ends a last digit apart in height."""
    return lines([((0.0, 0.5 * i), (100.0, 0.5 * i + 1e-13)) for i in range(n)])


def fence(n: int) -> Sketch:
    """Half of it level lines, each at a height of its own; half upright ones of a millimetre and a half beside them."""
    level = [((0.0, 0.5 * i), (10.0, 0.5 * i)) for i in range(n // 2)]
    return lines(level + [((20.0 + i, 0.5 * i), (20.0 + i, 0.5 * i + 1.5)) for i in range(n // 2)])


def contour(n: int) -> Sketch:
    points = [(0.5 * i, 5 * math.sin(0.05 * i)) for i in range(n + 1)]
    return lines(zip(points, points[1:]))


def apart(n: int) -> Sketch:
    return lines([((3.0 * (i % 50), 3.0 * (i // 50)), (3.0 * (i % 50) + 2, 3.0 * (i // 50) + 1)) for i in range(n)])


def standing(n: int) -> Sketch:
    """``n`` upright lines in a row: their ends on two levels, all of them in one row of cells."""
    return lines([((3.0 * i, 0.0), (3.0 * i, 10.0)) for i in range(n)])


def plate(n: int) -> Sketch:
    """A round outline of ``n`` sides with ``n`` holes in it."""
    side = math.ceil(math.sqrt(n))
    outline = [(3 * side * math.cos(math.tau * i / n), 3 * side * math.sin(math.tau * i / n)) for i in range(n)]
    sketch = lines(zip(outline, outline[1:] + outline[:1]))
    for i in range(n):
        sketch.add_circle((3.0 * (i % side) - 1.5 * side, 3.0 * (i // side) - 1.5 * side), 1.0)
    return sketch


def washers(n: int) -> Sketch:
    """``n`` squares in rows, each with a round hole: every square is larger than every hole."""
    sketch = tiles(n)
    for i in range(n):
        sketch.add_circle((3.0 * (i % 20) + 1, 3.0 * (i // 20) + 1), 0.5)
    return sketch


def tiles(n: int) -> Sketch:
    """``n`` squares in rows, none touching another: a key each."""
    sketch = Sketch(XY)
    for i in range(n):
        x, y = 3.0 * (i % 20), 3.0 * (i // 20)
        p = [(x, y), (x + 2, y), (x + 2, y + 2), (x, y + 2)]
        for a, b in zip(p, p[1:] + p[:1]):
            sketch.add_line(a, b)
    return sketch


def fan(n: int) -> Sketch:
    """``n`` spokes of a rim, all leaving one point: the walk asks each spoke's place among them."""
    rim = [(100 * math.cos(math.tau * i / n), 100 * math.sin(math.tau * i / n)) for i in range(n)]
    return lines([*(((0.0, 0.0), p) for p in rim), *zip(rim, rim[1:] + rim[:1])])


def calls(work) -> int:
    """The calls ``work`` makes, Python's and the interpreter's own, each step of a generator one."""
    count = 0

    def heard(_frame, event, _arg):
        nonlocal count
        count += event in ("call", "c_call")

    held = sys.getprofile()
    sys.setprofile(heard)
    try:
        work()
    finally:
        sys.setprofile(held)
    return count


def pruned(sketch: Sketch):
    nodes = _Nodes()
    edges = regions._split(sketch, nodes)
    return lambda: regions._prune(edges, nodes)


STEPS = [
    pytest.param(hatch, lambda s: lambda: list(regions._touching_pairs(regions._profile_curves(s))), id="the curves whose boxes touch"),
    pytest.param(fine_hatch, lambda s: lambda: list(regions._touching_pairs(regions._profile_curves(s))), id="the curves of a fine hatch"),
    pytest.param(contour, pruned, id="the dangling pieces dropped"),
    pytest.param(washers, lambda s: (lambda found: lambda: regions.assemble(found))(regions.cycles(s)), id="the region round each hole"),
    pytest.param(plate, lambda s: (lambda found: lambda: regions.assemble(found))(regions.cycles(s)), id="the holes one region has already"),
    pytest.param(tiles, lambda s: (lambda found: lambda: regions.profile_keys(found))(regions.regions(s)), id="the profiles' ids"),
    pytest.param(apart, lambda s: lambda: profiles._node_groups(s), id="the ends that meet"),
    pytest.param(standing, lambda s: lambda: profiles._node_groups(s), id="the ends on one level"),
]


@pytest.mark.parametrize("make, step", STEPS)
def test_twice_the_drawing_is_about_twice_the_work(make, step):
    once, twice = (calls(step(make(n))) for n in (400, 800))
    print(f"\n{make.__name__}: {once:,} calls at 400, {twice:,} at 800, {twice / once:.2f} times")
    assert twice < 2.5 * once


@pytest.mark.parametrize("make", [hatch, close_hatch, fine_hatch, turned_hatch, fence, tiles, contour], ids=lambda make: make.__name__)
def test_twice_the_drawing_looks_in_about_twice_the_cells(monkeypatch, make):
    """The cells looked in or gone through, which make no call the test above could count: with a level line's height in cells
    of 2 ** -40 mm every question went through every level line's cell, the square of them, and no call told."""
    looked = [0]

    class Counted(dict):
        def get(self, *args):
            looked[0] += 1
            return super().get(*args)

        def __iter__(self):
            looked[0] += len(self)
            return super().__iter__()

    monkeypatch.setattr(Spans, "CELLS", Counted)
    counts = []
    for n in (400, 800):
        curves = regions._profile_curves(make(n))
        looked[0] = 0
        list(regions._touching_pairs(curves))
        counts.append(looked[0])
    print(f"\n{make.__name__}: {counts[0]:,} cells at 400, {counts[1]:,} at 800")
    assert 0 < counts[1] < 2.5 * counts[0]


def test_a_walk_through_a_point_where_many_curves_meet_looks_none_of_them_up(monkeypatch):
    """The next edge at a node was sought down the list of those leaving it, at each of them: the square of a fan's
    spokes. The list itself is now read by place alone."""
    sought = []

    class Told(list):
        def index(self, *args):
            sought.append(len(self))
            return super().index(*args)

    order = regions._leaving_order
    monkeypatch.setattr(regions, "_leaving_order", lambda *args: Told(order(*args)))
    assert len(regions.cycles(fan(60))) == 61 and not sought
