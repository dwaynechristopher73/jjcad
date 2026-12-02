"""Item E14c (decision 533): the region split kept cycle by cycle (``regions.cycles_keeping``) is the whole split.

Seeded random sketches of rectangles, triangles and circles, some inside others and some of one size (equal areas, whose
order the walk decides), each then edited (a shape moved, resized, deleted or added, sometimes onto another); wherever
the kept form answers at all, its regions are those of a split of the whole sketch: the same profiles in the same order,
each with the same pieces round it and the same holes in the same order."""

from __future__ import annotations

import math
import random

from jjcad.core.sketch import Sketch
from jjcad.core.sketch import profiles as profiles_module
from jjcad.core.sketch import regions as regions_module
from jjcad.core.sketch.passes import recording
from jjcad.core.sketch.profiles import build_result, edge_count, plane_from_params, vertex_point
from jjcad.core.sketch.regions import assemble, cycles, cycles_keeping, profile_keys, regions
from jjcad.core.sketch.solve import SolveReport

CASES = 400


def add_shape(s: Sketch, rng: random.Random, kind: str, at: tuple[float, float], size: float) -> list[str]:
    x, y = at
    if kind == "circle":
        return [s.add_circle((x, y), size / 2).id]
    if kind == "triangle":
        points = [(x - size / 2, y - size / 2), (x + size / 2, y - size / 2), (x, y + size / 2)]
    else:
        points = [(x - size / 2, y - size / 2), (x + size / 2, y - size / 2), (x + size / 2, y + size / 2), (x - size / 2, y + size / 2)]
    return [s.add_line(points[i], points[(i + 1) % len(points)]).id for i in range(len(points))]


def random_sketch(rng: random.Random) -> tuple[Sketch, list[list[str]]]:
    s = Sketch()
    shapes: list[list[str]] = []
    spots = [(40.0 * i, 40.0 * j) for i in range(4) for j in range(3)]
    rng.shuffle(spots)
    for spot in spots[: rng.randint(3, 8)]:
        size = rng.choice([10.0, 10.0, 16.0, 24.0])  # sizes repeat: equal areas
        kind = rng.choice(["rectangle", "triangle", "circle"])
        shapes.append(add_shape(s, rng, kind, spot, size))
        if rng.random() < 0.4:  # one inside it, and sometimes one inside that
            shapes.append(add_shape(s, rng, rng.choice(["rectangle", "circle"]), spot, size / 2))
            if rng.random() < 0.4:
                shapes.append(add_shape(s, rng, "circle", spot, size / 5))
    if rng.random() < 0.3:  # an open line that bounds nothing
        s.add_line((-30.0, -30.0), (-20.0, -25.0))
    return s, shapes


def move(s: Sketch, ids: list[str], dx: float, dy: float, scale: float = 1.0) -> None:
    for entity_id in ids:
        entity = s.entities[entity_id]
        if hasattr(entity, "start"):
            entity.start = (entity.start[0] * scale + dx, entity.start[1] * scale + dy)
            entity.end = (entity.end[0] * scale + dx, entity.end[1] * scale + dy)
        else:
            entity.center = (entity.center[0] * scale + dx, entity.center[1] * scale + dy)
            entity.radius *= scale


def edit(s: Sketch, shapes: list[list[str]], rng: random.Random) -> str:
    what = rng.choice(["move", "move onto", "resize", "delete", "add", "add inside", "none"])
    ids = rng.choice(shapes)
    if what == "move":
        move(s, ids, rng.choice([200.0, -200.0, 3.0, 40.0]), rng.choice([0.0, 200.0, 2.0]))
    elif what == "move onto":
        move(s, ids, 40.0, 0.0)  # the next spot: often another shape's
    elif what == "resize":
        move(s, ids, 0.0, 0.0, rng.choice([0.5, 1.5, 3.0]))
    elif what == "delete":
        for entity_id in ids:
            del s.entities[entity_id]
    elif what == "add":
        add_shape(
            s,
            rng,
            rng.choice(["rectangle", "triangle", "circle"]),
            (rng.choice([-80.0, 60.0, 500.0]), rng.choice([-80.0, 20.0])),
            rng.choice([10.0, 16.0, 300.0]),
        )
    elif what == "add inside":
        entity = s.entities[ids[0]]
        centre = entity.center if hasattr(entity, "center") else entity.start
        add_shape(s, rng, "circle", (centre[0] + 0.5, centre[1] + 0.5), 0.6)
    return what


def described(found) -> list[tuple]:
    return [
        (key, round(region.area, 9), [(e.entity_id, e.index) for e in region.boundary], [[(e.entity_id, e.index) for e in hole] for hole in region.holes])
        for region, key in zip(found, profile_keys(found))
    ]


def unchanged_of(before: Sketch, after: Sketch) -> frozenset[str]:
    return frozenset(i for i, e in after.entities.items() if i in before.entities and before.entities[i].to_dict() == e.to_dict())


def test_the_kept_split_is_the_whole_split_on_random_edits():
    rng = random.Random(533)
    answered: dict[str, int] = {}
    for case in range(CASES):
        before, shapes = random_sketch(rng)
        kept = cycles(before)
        after = Sketch.from_params(before.to_params())
        what = edit(after, shapes, rng)
        found = cycles_keeping(after, before, kept, unchanged_of(before, after))
        if found is None:
            continue
        answered[what] = answered.get(what, 0) + 1
        assert described(assemble(found)) == described(regions(after)), f"case {case} ({what}): the kept split is not the whole split"
    print(f"the kept split answered {sum(answered.values())} of {CASES} random edits: {sorted(answered.items())}")
    assert sum(answered.values()) >= CASES // 3 and len(answered) == 7, answered


def test_the_kept_split_is_not_used_where_a_changed_curve_comes_near_an_unchanged_one():
    """A line moved to cross a rectangle it stood clear of cuts the rectangle's sides: no cycle of the last split
    stands, so the kept form does not answer; nor where the sketch holds a curve whose box it cannot say."""
    before = Sketch()
    add_shape(before, random.Random(0), "rectangle", (0.0, 0.0), 10.0)
    line = before.add_line((30.0, -20.0), (30.0, 20.0))
    kept = cycles(before)
    after = Sketch.from_params(before.to_params())
    move(after, [line.id], -30.0, 0.0)
    assert cycles_keeping(after, before, kept, unchanged_of(before, after)) is None
    assert len(regions(after)) == 2
    clear = Sketch.from_params(before.to_params())
    move(clear, [line.id], 5.0, 0.0)
    found = cycles_keeping(clear, before, kept, unchanged_of(before, clear))
    # the rectangle's four sides are every unchanged curve: its cycles are kept all the same
    assert found is not None and described(assemble(found)) == described(regions(clear)) and len(assemble(found)) == 1
    just = Sketch.from_params(before.to_params())
    move(just, [line.id], -25.0 + regions_module.BOX_MARGIN / 2, 0.0)  # within the margin of the rectangle's right side
    assert cycles_keeping(just, before, kept, unchanged_of(before, just)) is None
    curved = Sketch.from_params(before.to_params())
    curved.add_ellipse((100.0, 0.0), 8.0, 4.0, math.radians(20.0))
    assert cycles_keeping(curved, before, kept, unchanged_of(before, curved)) is None


def test_the_kept_split_is_not_used_where_the_unchanged_curves_changed_order():
    before = Sketch()
    first = add_shape(before, random.Random(0), "circle", (0.0, 0.0), 10.0)
    add_shape(before, random.Random(0), "circle", (40.0, 0.0), 10.0)
    kept = cycles(before)
    after = Sketch.from_params(before.to_params())
    after.entities[first[0]] = after.entities.pop(first[0])  # the first circle now stands last, as it was
    assert unchanged_of(before, after) == frozenset(after.entities)
    assert cycles_keeping(after, before, kept, unchanged_of(before, after)) is None
    assert [key for key in profile_keys(regions(after))] == [key for key in profile_keys(assemble(cycles(after)))]


def add_polyline(s: Sketch, at: tuple[float, float], joined: bool) -> list[str]:
    """Three lines end to end, an open chain; ``joined``: with coincident constraints, else by place alone."""
    x, y = at
    points = [(x, y), (x + 6.0, y + 2.0), (x + 12.0, y), (x + 18.0, y + 3.0)]
    ids = [s.add_line(points[i], points[i + 1]).id for i in range(3)]
    if joined:
        for a, b in zip(ids, ids[1:]):
            s.add_constraint("coincident", [f"{a}.end", f"{b}.start"], badge=False)
    return ids


def built(result) -> tuple:
    places = [(i, tuple(round(c, 9) for c in vertex_point(result.names.shape_of(i)))) for i in result.names.ids("vertex")]
    return (
        result.names.ids(),
        list(result.edges),
        result.profile_ids,
        result.profile_loops,
        result.profile_names.ids(),
        [chain for chain, _wires in result.chains],
        [edge_count(wire) for wire in result.open_wires],
        places,
        [(i, result.names.id_of(shape)) for i, shape in result.edges.items()],
    )


def test_a_build_from_the_last_build_is_a_build_from_nothing_on_random_edits():
    """``build_result`` with the last build (its edges, cycles and chains kept where a curve is untouched) names what a
    build from nothing names: every edge and vertex and its place, each profile and the curves round it, each open
    chain and its wires' edges."""
    rng = random.Random(541)
    ok = SolveReport("ok", 0)
    kept_some = 0
    for case in range(200):
        before, shapes = random_sketch(rng)
        for spot in [(-100.0, 100.0 + 20.0 * k) for k in range(rng.randint(0, 3))]:
            shapes.append(add_polyline(before, spot, rng.random() < 0.5))
        plane = plane_from_params(before.plane)
        last = build_result("Sketch1", before, plane, ok)
        after = Sketch.from_params(before.to_params())
        what = edit(after, shapes, rng)
        if rng.random() < 0.3:
            shapes.append(add_polyline(after, (-100.0, 60.0), rng.random() < 0.5))
        gone = [c.id for c in after.constraints.values() if any(after.entity_of(r) not in after.entities for r in c.refs)]
        for constraint_id in gone:  # a deleted line's joints go with it, as Delete takes them
            del after.constraints[constraint_id]
        if rng.random() < 0.2 and after.constraints:  # a joint between untouched curves goes: every chain walked again
            del after.constraints[rng.choice(list(after.constraints))]
        with recording() as passes:
            from_last = build_result("Sketch1", after, plane, ok, previous=last)
        from_nothing = build_result("Sketch1", Sketch.from_params(after.to_params()), plane, ok)
        assert built(from_last) == built(from_nothing), f"case {case} ({what})"
        kept_some += sum(passes.get("edges", [0])) < len(after.entities)
    assert kept_some >= 150, kept_some


def test_the_kept_forms_switched_off_build_everything(monkeypatch):
    s = Sketch()
    add_shape(s, random.Random(0), "rectangle", (0.0, 0.0), 10.0)
    line = s.add_line((30.0, 0.0), (40.0, 0.0))
    plane = plane_from_params(s.plane)
    last = build_result("Sketch1", s, plane, SolveReport("ok", 0))
    after = Sketch.from_params(s.to_params())
    move(after, [line.id], 0.0, 5.0)
    walked = {}
    for keep in (True, False):
        monkeypatch.setattr(profiles_module, "KEEP_SPLIT", keep)
        with recording() as passes:
            build_result("Sketch1", after, plane, SolveReport("ok", 0), previous=last)
        walked[keep] = {name: sum(sizes) for name, sizes in passes.items()}
    assert (walked[True]["edges"], walked[True]["regions"], walked[True]["find_loops"]) == (1, 1, 1)
    assert (walked[False]["edges"], walked[False]["regions"], walked[False]["find_loops"]) == (5, 5, 5)


def test_the_kept_split_is_not_used_beside_an_untouched_curve_whose_box_it_cannot_say():
    """An ellipse that did not change may still be crossed by the line that moved: with no box for it, nothing is kept."""
    before = Sketch()
    before.add_ellipse((0.0, 0.0), 20.0, 8.0, 0.0)
    line = before.add_line((40.0, -30.0), (40.0, 30.0))
    kept = cycles(before)
    after = Sketch.from_params(before.to_params())
    move(after, [line.id], -40.0, 0.0)  # now through the ellipse
    with recording() as passes:
        assert cycles_keeping(after, before, kept, unchanged_of(before, after)) is None
    assert passes == {"boxes": [1], "box_tests": [0]}, passes  # the ellipse is the one unchanged curve: no comparison made
    assert len(regions(after)) == 2


def test_a_joint_gone_between_untouched_curves_walks_every_chain_again():
    """``find_loops`` joins two ends a Coincident names wherever they lie (a sketch not yet solved, or one whose solve
    failed): with the joint gone and another curve moved, the two lines are two chains, as a build from nothing has them."""
    before = Sketch()
    a = before.add_line((0.0, 0.0), (10.0, 0.0))
    b = before.add_line((10.5, 0.0), (20.0, 5.0))  # its start half a millimetre from a's end: joined by the constraint alone
    joint = before.add_constraint("coincident", [f"{a.id}.end", f"{b.id}.start"], badge=False)
    other = before.add_line((50.0, 0.0), (60.0, 0.0))
    plane = plane_from_params(before.plane)
    ok = SolveReport("ok", 0)
    last = build_result("Sketch1", before, plane, ok)
    assert [chain for chain, _wires in last.chains] == [[a.id, b.id], [other.id]]
    after = Sketch.from_params(before.to_params())
    del after.constraints[joint.id]
    move(after, [other.id], 0.0, 5.0)
    from_last = build_result("Sketch1", after, plane, ok, previous=last)
    assert [chain for chain, _wires in from_last.chains] == [[a.id], [b.id], [other.id]]
    assert built(from_last) == built(build_result("Sketch1", Sketch.from_params(after.to_params()), plane, ok))


def test_new_curves_joined_by_a_constraint_alone_are_one_chain_beside_kept_ones():
    """The changed curves are walked among themselves with their own joints: two new lines half a millimetre apart
    that a Coincident joins are one chain, as a build from nothing has them, and a Parallel between them joins nothing."""
    before = Sketch()
    kept_line = before.add_line((50.0, 0.0), (60.0, 0.0))
    plane = plane_from_params(before.plane)
    ok = SolveReport("ok", 0)
    last = build_result("Sketch1", before, plane, ok)
    after = Sketch.from_params(before.to_params())
    a = after.add_line((0.0, 0.0), (10.0, 0.0))
    b = after.add_line((10.5, 0.0), (20.0, 5.0))
    c = after.add_line((0.0, 20.0), (10.0, 20.0))
    after.add_constraint("coincident", [f"{a.id}.end", f"{b.id}.start"], badge=False)
    after.add_constraint("parallel", [a.id, c.id])
    from_last = build_result("Sketch1", after, plane, ok, previous=last)
    assert [chain for chain, _wires in from_last.chains] == [[kept_line.id], [a.id, b.id], [c.id]]
    assert built(from_last) == built(build_result("Sketch1", Sketch.from_params(after.to_params()), plane, ok))


def test_a_regions_curves_are_named_once_in_the_order_its_boundary_first_meets_them():
    """A circle cut by a line that crosses it: each half's boundary meets the line's piece and the circle's piece, and a
    lens between two crossing circles meets each circle once though the walk passes pieces of both."""
    s = Sketch()
    circle = s.add_circle((0.0, 0.0), 10.0)
    line = s.add_line((-20.0, 0.0), (20.0, 0.0))
    for region in regions(s):
        ids = region.entity_ids
        assert sorted(ids) == sorted({circle.id, line.id}) and ids[0] == region.boundary[0].entity_id
    from jjcad.core.sketch.regions import Region, SubEdge

    walk = [SubEdge(name, "line", (0.0, 0.0), (1.0, 0.0)) for name in ("L2", "L1", "L2", "L3", "L1")]
    assert Region(walk).entity_ids == ["L2", "L1", "L3"]


def test_the_box_check_reads_every_unchanged_curve_past_a_construction_line_or_a_point():
    """A construction line and a point bound nothing and are passed over; the rectangle after them is still judged."""
    before = Sketch()
    before.add_line((-50.0, -50.0), (-40.0, -50.0), linetype="construction")
    before.add_point((-60.0, -60.0))
    add_shape(before, random.Random(0), "rectangle", (0.0, 0.0), 10.0)
    line = before.add_line((30.0, -20.0), (30.0, 20.0))
    kept = cycles(before)
    after = Sketch.from_params(before.to_params())
    move(after, [line.id], -30.0, 0.0)  # now through the rectangle
    assert cycles_keeping(after, before, kept, unchanged_of(before, after)) is None


# -- item-check round 1 (session PP49) ---------------------------------------------------------------------------------


def ring(s: Sketch, count: int, radius: float) -> list[str]:
    points = [(radius * math.cos(2 * math.pi * i / count), radius * math.sin(2 * math.pi * i / count)) for i in range(count)]
    return [s.add_line(points[i], points[(i + 1) % count]).id for i in range(count)]


def test_many_changed_curves_are_never_each_judged_against_every_unchanged_one():
    """Mr. Hamilton's FAIL (item-check round 1, row 1): the box check judged every unchanged curve inside the changed
    curves' box against every changed box, so an offset copy's 8,000 curves moved inside an 8,000-segment outline cost
    3,292.9 ms where the whole split costs 247.2 ms (`.gate/pp49-e14c-box-cost-before.txt`). Past ``BOX_LIMIT`` boxes
    the kept split gives no answer before it judges one, and within it the comparisons are counted and bounded."""
    before = Sketch()
    ring(before, 400, 200.0)
    inner = ring(before, 400, 197.0)
    kept = cycles(before)

    def moved(count: int) -> Sketch:
        after = Sketch.from_params(before.to_params())
        for entity_id in inner[:count]:
            e = after.entities[entity_id]
            e.start, e.end = (e.start[0] * 0.999, e.start[1] * 0.999), (e.end[0] * 0.999, e.end[1] * 0.999)
        return after

    many = moved(400)
    with recording() as passes:
        assert cycles_keeping(many, before, kept, unchanged_of(before, many)) is None
    assert passes == {"box_tests": [0]}, passes  # no curve judged, no box read
    # the bound itself (item-check round 2, rows 3 and 5): short lines standing free inside the rings, each clear of
    # every other curve. 32 of them moved are BOX_LIMIT boxes (each as it was and as it is): the kept split answers,
    # with the whole split's regions. One more line added is one box more: no answer, before any box is read.
    free = Sketch.from_params(before.to_params())
    lines = [free.add_line((-60.0 + 4.0 * k, 0.0), (-60.0 + 4.0 * k, 2.0)).id for k in range(regions_module.BOX_LIMIT // 2)]
    stood = cycles(free)
    few = Sketch.from_params(free.to_params())
    move(few, lines, 0.0, 10.0)
    assert len(lines) * 2 == regions_module.BOX_LIMIT == 64
    with recording() as passes:
        found = cycles_keeping(few, free, stood, unchanged_of(free, few))
    assert found is not None and described(assemble(found)) == described(regions(few))
    assert passes["box_tests"] == [0] and passes["boxes"] == [800], passes  # no ring curve lies inside the moved lines' box
    over = Sketch.from_params(few.to_params())
    over.add_line((70.0, 0.0), (70.0, 2.0))
    with recording() as passes:
        assert cycles_keeping(over, free, stood, unchanged_of(free, over)) is None
    assert passes == {"box_tests": [0]}, passes
    # an answer counts its comparisons too: a circle between two lines that moved is judged against each line's two boxes
    apart = Sketch()
    left, right = apart.add_line((-50.0, 0.0), (-40.0, 0.0)), apart.add_line((40.0, 0.0), (50.0, 0.0))
    apart.add_circle((0.0, 0.0), 2.0)
    stood = cycles(apart)
    shifted = Sketch.from_params(apart.to_params())
    move(shifted, [left.id, right.id], 0.0, 1.0)
    with recording() as passes:
        assert cycles_keeping(shifted, apart, stood, unchanged_of(apart, shifted)) is not None
    assert passes["box_tests"] == [4], passes


def test_a_joint_that_stays_between_a_moved_curve_and_an_unchanged_one_walks_every_chain_again():
    """Item-check round 1, rows 5 and 11: two lines a Coincident joins though their ends lie half a millimetre apart
    (a sketch not yet solved); the second moves. Its old chain went with it and the changed curves' own walk left the
    joint out, so the first line was in no chain. Every chain is walked again, as a build from nothing walks them."""
    before = Sketch()
    u = before.add_line((0.0, 0.0), (10.0, 0.0))
    c = before.add_line((10.5, 0.0), (20.0, 5.0))
    before.add_constraint("coincident", [f"{u.id}.end", f"{c.id}.start"], badge=False)
    plane = plane_from_params(before.plane)
    ok = SolveReport("ok", 0)
    last = build_result("Sketch1", before, plane, ok)
    after = Sketch.from_params(before.to_params())
    move(after, [c.id], 0.0, 5.0)
    from_last = build_result("Sketch1", after, plane, ok, previous=last)
    assert [chain for chain, _wires in from_last.chains] == [[u.id, c.id]]
    assert built(from_last) == built(build_result("Sketch1", Sketch.from_params(after.to_params()), plane, ok))


# -- item-check round 2 (session PP49) ---------------------------------------------------------------------------------


def chains_of(result) -> list[list[str]]:
    return [chain for chain, _wires in result.chains]


def test_a_curve_joined_to_the_origin_is_no_crossing_joint_and_a_moved_one_is():
    """Round 2, row 2: the origin names no curve. An unchanged line joined to it keeps its chain when another curve
    moves (the loops are walked for the moved curve alone); a moved line joined to it walks every chain again."""
    before = Sketch()
    from_origin = before.add_line((0.0, 0.0), (10.0, 0.0))
    before.add_constraint("coincident", [f"{from_origin.id}.start", "origin"], badge=False)
    other = before.add_line((50.0, 0.0), (60.0, 0.0))
    plane = plane_from_params(before.plane)
    ok = SolveReport("ok", 0)
    last = build_result("Sketch1", before, plane, ok)
    after = Sketch.from_params(before.to_params())
    move(after, [other.id], 0.0, 5.0)
    with recording() as passes:
        from_last = build_result("Sketch1", after, plane, ok, previous=last)
    assert passes["find_loops"] == [1], passes  # the moved line alone: the line from the origin keeps its chain
    assert built(from_last) == built(build_result("Sketch1", Sketch.from_params(after.to_params()), plane, ok))
    both = Sketch.from_params(before.to_params())
    both.add_constraint("coincident", [f"{other.id}.start", "origin"], badge=False)  # joined to the origin though it lies apart
    last_both = build_result("Sketch1", both, plane, ok)
    assert chains_of(last_both) == [[from_origin.id, other.id]]
    moved = Sketch.from_params(both.to_params())
    move(moved, [other.id], 0.0, 5.0)
    again = build_result("Sketch1", moved, plane, ok, previous=last_both)
    assert chains_of(again) == [[from_origin.id, other.id]]
    assert built(again) == built(build_result("Sketch1", Sketch.from_params(moved.to_params()), plane, ok))


def test_a_construction_line_that_bridges_two_curves_never_leaves_one_in_no_chain():
    """Round 2, rows 6 and 10: a construction line bounds nothing and is given no box, yet its ends join the profile
    curves' by place. Here its end lies on an unchanged line's end and a Coincident joins it to a second line half a
    millimetre off; the construction line and the second line move together. The old chain went with the second line:
    an unchanged curve it held is walked again, and so is every chain where a curve that bounds nothing changed."""
    before = Sketch()
    k = before.add_line((10.0, 0.0), (10.0, -8.0), linetype="construction")
    u = before.add_line((0.0, 0.0), (10.0, 0.0))
    c = before.add_line((10.5, 0.0), (20.0, 5.0))
    before.add_constraint("coincident", [f"{k.id}.start", f"{c.id}.start"], badge=False)
    plane = plane_from_params(before.plane)
    ok = SolveReport("ok", 0)
    last = build_result("Sketch1", before, plane, ok)
    assert chains_of(last) == [[u.id, c.id]]
    after = Sketch.from_params(before.to_params())
    move(after, [k.id, c.id], 0.0, 5.0)
    from_last = build_result("Sketch1", after, plane, ok, previous=last)
    from_nothing = build_result("Sketch1", Sketch.from_params(after.to_params()), plane, ok)
    assert chains_of(from_last) == chains_of(from_nothing) == [[u.id], [c.id]]
    assert built(from_last) == built(from_nothing)
    # the mirror: the construction line alone moves, onto the unchanged line's end
    apart = Sketch()
    k2 = apart.add_line((10.0, 30.0), (10.0, 22.0), linetype="construction")
    u2 = apart.add_line((0.0, 0.0), (10.0, 0.0))
    c2 = apart.add_line((10.5, 0.0), (20.0, 5.0))
    apart.add_constraint("coincident", [f"{k2.id}.start", f"{c2.id}.start"], badge=False)
    last = build_result("Sketch1", apart, plane, ok)
    landed = Sketch.from_params(apart.to_params())
    move(landed, [k2.id], 0.0, -30.0)
    from_last = build_result("Sketch1", landed, plane, ok, previous=last)
    assert built(from_last) == built(build_result("Sketch1", Sketch.from_params(landed.to_params()), plane, ok))
    assert chains_of(from_last) == [[u2.id, c2.id]]


def test_a_side_moved_off_a_loop_its_joints_still_close_is_no_chain_of_its_own():
    """Three lines closed by their joints are a loop, which makes no open wire. One side, standing off already, moves with
    its joints standing (a sketch not yet solved): by the joints it is still the loop's, as a build from nothing reads it, where
    the changed curves' own walk, which leaves a joint to an unchanged curve out, would call it a chain. No last chain
    held it, so only the joint between a changed curve and an unchanged one says so."""
    before = Sketch()
    a = before.add_line((0.0, 0.0), (10.0, 0.0))
    b = before.add_line((10.0, 0.0), (5.0, 8.0))
    c = before.add_line((35.0, 8.0), (30.0, 0.0))  # the third side stands 30 mm off already, clear of the other two
    for x, y in ((a, b), (b, c), (c, a)):
        before.add_constraint("coincident", [f"{x.id}.end", f"{y.id}.start"], badge=False)
    plane = plane_from_params(before.plane)
    ok = SolveReport("ok", 0)
    last = build_result("Sketch1", before, plane, ok)
    assert chains_of(last) == []
    after = Sketch.from_params(before.to_params())
    move(after, [c.id], 5.0, 0.0)
    from_last = build_result("Sketch1", after, plane, ok, previous=last)
    assert chains_of(from_last) == chains_of(build_result("Sketch1", Sketch.from_params(after.to_params()), plane, ok)) == []


def test_a_construction_line_landing_between_two_ends_a_micron_apart_walks_every_chain_again():
    """Two lines whose ends lie 1.5e-6 mm apart are two chains (the join tolerance is 1e-6 mm). A construction line
    drawn before them, moved so that its end lies between the two, is within the tolerance of both, and the walk then
    reads the three ends as one place: one chain. The construction line bounds nothing and has no box, so only the rule
    for a changed curve that bounds nothing says the kept chains may not stand."""
    before = Sketch()
    k = before.add_line((40.0, 40.0), (40.0, 30.0), linetype="construction")
    u = before.add_line((0.0, 0.0), (10.0, 0.0))
    c = before.add_line((10.0 + 1.5e-6, 0.0), (20.0, 5.0))
    plane = plane_from_params(before.plane)
    ok = SolveReport("ok", 0)
    last = build_result("Sketch1", before, plane, ok)
    assert chains_of(last) == [[u.id], [c.id]]
    after = Sketch.from_params(before.to_params())
    after.entities[k.id].start = (10.0 + 0.75e-6, 0.0)
    after.entities[k.id].end = (10.0 + 0.75e-6, -10.0)
    from_nothing = build_result("Sketch1", Sketch.from_params(after.to_params()), plane, ok)
    assert chains_of(from_nothing) == [[u.id, c.id]]
    assert chains_of(build_result("Sketch1", after, plane, ok, previous=last)) == [[u.id, c.id]]
