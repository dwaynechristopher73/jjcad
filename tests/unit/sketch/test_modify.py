"""Chunk 5 item 2: the sketch operations under Break, Trim and Extend
(``Sketch.split_entity``, ``trim_entity``, ``extend_entity``;
``core.sketch.modify``), headless: what each re-attaches, what it removes
and returns for the message (reference 6.2 to 6.4, 14.15). The solved
shapes are pinned by solver cases 141 to 150 (``test_solver_cases.py``)."""

from __future__ import annotations

import math

import pytest

from jjcad.core.sketch.curve_types import make_spline
from jjcad.core.sketch.model import Sketch, SketchError
from jjcad.core.sketch.solve import solve_sketch


def refs_of(sketch: Sketch, type_: str) -> list[list[str]]:
    return [c.refs for c in sketch.constraints.values() if c.type == type_]


def test_a_split_line_keeps_its_place_its_horizontal_on_both_halves_and_its_joined_start_and_loses_its_length():
    s = Sketch()
    s.add_line((-10, 5), (0, 0))  # L1, joined to L2's start
    s.add_line((0, 0), (40, 0))  # L2, to be split
    s.add_line((50, 0), (60, 9))  # L3, after it in the order
    s.add_constraint("coincident", ["L1.end", "L2.start"], badge=False)
    s.add_constraint("horizontal", ["L2"])
    s.add_dimension("distance", ["L2.start", "L2.end"], 40.0)  # its length: gone with the line it measured
    s.add_dimension("distance", ["L3.start", "L2.end"], 10.0)  # to its end: follows the end
    result = s.split_entity("L2", [(25, 0)])
    assert result.pieces == ["L2", "L4"] and result.removed == ["d1"]
    assert list(s.entities) == ["L1", "L2", "L4", "L3"]  # the halves where the line was
    assert s.entities["L2"].end == pytest.approx((25, 0)) and s.entities["L4"].start == pytest.approx((25, 0))
    assert s.entities["L4"].end == pytest.approx((40, 0))
    assert ["L1.end", "L2.start"] in refs_of(s, "coincident") and ["L2.end", "L4.start"] in refs_of(s, "coincident")
    assert refs_of(s, "horizontal") == [["L2"], ["L4"]]
    assert s.dimensions["d2"].refs == ["L3.start", "L4.end"]
    report = solve_sketch(s)
    assert report.status == "ok" and report.redundant == []


def test_a_broken_circle_becomes_joined_arcs_carrying_its_concentric_equal_and_diameter():
    s = Sketch()
    s.add_circle((0, 0), 10)  # C1
    s.add_circle((0, 0), 20)  # C2
    s.add_circle((50, 0), 10)  # C3
    s.add_constraint("concentric", ["C1", "C2"])
    s.add_constraint("equal", ["C1", "C3"])
    s.add_dimension("diameter", ["C1"], 20.0)
    result = s.split_entity("C1", [(0, 10), (0, -10)])
    assert result.removed == [] and result.pieces == ["A1", "A2"] and "C1" not in s.entities
    a1, a2 = s.entities["A1"], s.entities["A2"]
    assert a1.start == pytest.approx((0, 10)) and a1.end == pytest.approx((0, -10)) and a2.start == pytest.approx((0, -10))  # from the first cut round
    assert sorted(refs_of(s, "coincident")) == [["A1.end", "A2.start"], ["A2.end", "A1.start"]]
    assert refs_of(s, "concentric") == [["A1", "C2"], ["A2", "C2"]] and refs_of(s, "equal") == [["A1", "C3"], ["A2", "C3"]]
    assert s.dimensions["d1"].refs == ["A1"]
    report = solve_sketch(s)
    assert report.status == "ok" and report.redundant == [] and a2.center == pytest.approx((0, 0)) and a2.radius == pytest.approx(10)
    with pytest.raises(SketchError, match="A closed circle is split at two points or more"):
        s.split_entity("C3", [(60, 0)])


def test_a_point_on_the_curve_and_a_tangent_go_with_the_piece_they_belong_to_and_symmetry_is_removed():
    s = Sketch()
    s.add_line((0, 0), (40, 0))  # L1
    s.add_arc((40, 10), 10, -math.pi / 2, 0.0)  # A1, leaving L1's end upwards
    s.add_constraint("coincident", ["L1.end", "A1.start"], badge=False)
    s.add_constraint("tangent", ["L1", "A1"])
    s.add_point((30, 0))
    s.add_constraint("coincident", ["P1", "L1"])
    s.add_line((0, -20), (0, 20), "construction")  # L2
    s.add_line((-40, 0), (-5, 0))  # L3
    s.add_constraint("symmetric", ["L1", "L3", "L2"])
    result = s.split_entity("L1", [(20, 0)])
    assert result.pieces == ["L1", "L4"] and result.removed == ["K4"]  # the Symmetry of the whole line
    assert refs_of(s, "tangent") == [["L4", "A1"]]  # the half that keeps the joined end
    assert ["P1", "L4"] in refs_of(s, "coincident") and ["L4.end", "A1.start"] in refs_of(s, "coincident")
    assert solve_sketch(s).redundant == []


def test_a_split_spline_keeps_each_pieces_own_poles_and_its_fit_points_follow_them():
    s = Sketch()
    sp = make_spline(s, [(0, 0), (10, 8), (20, 0), (30, -8), (40, 0)])
    s.add_point((20, 0))
    s.add_constraint("coincident", ["P1", "S1.p2"], badge=False)
    s.add_point((40, 0))
    s.add_constraint("coincident", ["P2", "S1.p4"], badge=False)
    u = sp.params[2] - 0.3 * (sp.params[2] - sp.params[1])
    from jjcad.core.sketch import geometry2d as g2

    cut = g2.point_at(sp, u)
    result = s.split_entity("S1", [cut])
    first, second = (s.entities[p] for p in result.pieces)
    assert first.id == "S1" and first.fit[-1] == pytest.approx(cut) and second.fit[0] == pytest.approx(cut)
    assert ["P1", f"{second.id}.p1"] in refs_of(s, "coincident") and ["P2", f"{second.id}.p{len(second.fit) - 1}"] in refs_of(s, "coincident")
    assert ["S1.p2", f"{second.id}.p0"] in refs_of(s, "coincident")
    before = [list(first.poles), list(second.poles)]
    report = solve_sketch(s)
    assert report.status == "ok" and report.redundant == []
    assert max(math.dist(a, b) for old, new in zip(before, (first.poles, second.poles)) for a, b in zip(old, new)) < 1e-9


def test_a_broken_ellipse_becomes_elliptical_arcs_with_its_axes_on_the_first():
    from tests.unit.sketch.test_curve_types import ellipse_sketch

    s = ellipse_sketch()
    e = s.entities["E1"]
    ux, uy = math.cos(e.angle), math.sin(e.angle)
    points = [(e.center[0] + 15 * -uy, e.center[1] + 15 * ux), (e.center[0] + 30 * ux, e.center[1] + 30 * uy)]  # minor and major ends
    result = s.split_entity("E1", points)
    assert [s.entities[p].type for p in result.pieces] == ["ellipse_arc", "ellipse_arc"] and result.removed == []
    assert refs_of(s, "ellipse_major") == [["EA1", "L1.end"]] and refs_of(s, "ellipse_minor") == [["EA1", "L2.end"]]
    report = solve_sketch(s)
    assert report.status == "ok" and report.redundant == [] and report.conflicting == []


def test_trim_removes_the_piece_with_the_trimmed_curves_dimensions_and_deletes_a_curve_with_nothing_to_trim_to():
    s = Sketch()
    s.add_line((0, 0), (100, 0))  # L1
    s.add_line((30, -10), (30, 10))  # L2
    s.add_line((70, -10), (70, 10))  # L3
    s.add_constraint("horizontal", ["L1"])
    s.add_constraint("fix", ["L1.start"])
    s.add_point((100, 0))
    s.add_constraint("coincident", ["P1", "L1.end"], badge=False)
    s.add_dimension("distance", ["L1.start", "L1.end"], 100.0)
    s.add_dimension("distance", ["L2.start", "L1.start"], 31.0)
    result = s.trim_entity("L1", (30, 0), (70, 0))  # the middle piece (L4 of the three) goes
    assert result.pieces == ["L1", "L5"] and "L4" not in s.entities
    assert sorted(result.removed) == ["d1", "d2"]  # the trimmed entity's dimensions (6.2)
    assert s.entities["L1"].end == pytest.approx((30, 0)) and s.entities["L5"].start == pytest.approx((70, 0))
    assert refs_of(s, "horizontal") == [["L1"], ["L5"]] and ["L1.start"] in refs_of(s, "fix")
    assert refs_of(s, "coincident") == [["P1", "L5.end"], ["L1.end", "L2"], ["L5.start", "L3"]]  # the cut ends joined (decision 6)
    result = s.trim_entity("L5", None, (70, 0))  # from its start at the crossing to the start: nothing to keep
    assert result.pieces == [] and "L5" not in s.entities and sorted(result.removed) == ["K3", "K7", "K9"]
    s.add_circle((300, 0), 5)
    result = s.trim_entity("C1", None, None)  # an isolated circle vanishes (6.2)
    assert result.pieces == [] and "C1" not in s.entities
    ring = s.add_circle((0, 50), 10)
    result = s.trim_entity(ring.id, (10, 50), (0, 60))  # the quarter from 0 to 90 degrees goes
    (left,) = result.pieces
    arc = s.entities[left]
    assert arc.type == "arc" and arc.start == pytest.approx((0, 60)) and arc.end == pytest.approx((10, 50))


def test_extend_moves_a_free_end_drops_its_length_dimension_and_refuses_a_joined_end_or_a_fixed_curve():
    s = Sketch()
    s.add_line((0, 0), (40, 0))  # L1
    s.add_line((60, -10), (60, 10))  # L2
    s.add_dimension("distance", ["L1.start", "L1.end"], 40.0)
    result = s.extend_entity("L1", "end", (60, 0))
    assert result.removed == ["d1"] and s.entities["L1"].end == pytest.approx((60, 0))
    assert [(c.refs, c.badge) for c in s.constraints.values()] == [(["L1.end", "L2"], True)]  # joined to L2 (decision 6), its badge shown (decision 10)
    s.add_constraint("fix", ["L2"])
    with pytest.raises(SketchError, match="The line is fixed, so it cannot be extended"):
        s.extend_entity("L2", "end", (60, 30))
    arc = s.add_arc((0, 50), 10, 0.0, math.pi / 2)
    s.extend_entity(arc.id, "end", (-10, 50))
    assert arc.end == pytest.approx((-10, 50)) and arc.sweep == pytest.approx(math.pi)


# -- decisions 6, 7 and 9 to 11 of 2026-10-24 (STATUS.md, chunk 5, "Decisions 6 to 9", "Decisions 10 to 12") ------


def joins(sketch: Sketch) -> list[list[str]]:
    """The point-on-curve coincidents (the joins Trim and Extend leave among them)."""
    from jjcad.core.sketch.modify import is_point_on_curve

    return [c.refs for c in sketch.constraints.values() if is_point_on_curve(sketch, c)]


def test_a_trimmed_end_is_joined_to_the_curve_it_stopped_at_and_follows_it_when_that_curve_moves():
    s = Sketch()
    s.add_line((0, 0), (100, 0))  # L1
    s.add_line((30, -10), (30, 10))  # L2, crossing it
    s.add_line((60, 0), (60, 30))  # L3, a T: its start held on L1
    s.add_constraint("horizontal", ["L1"])
    s.add_constraint("fix", ["L1.start"])
    s.add_constraint("coincident", ["L3.start", "L1"])
    result = s.trim_entity("L1", (30, 0), (60, 0))  # the piece between L2 and the T goes
    assert result.pieces == ["L1", "L5"]
    assert ["L1.end", "L2"] in joins(s) and ["L5.start", "L3"] in joins(s)  # each cut end joined (U42)
    assert ["L3.start", "L5"] in refs_of(s, "coincident")  # the T's point stays on the piece that keeps the cut
    for role in ("start", "end"):  # L2 moves 5 mm right and is held there: the trimmed end goes with it
        x, y = s.entities["L2"].points()[role]
        s.entities["L2"].set_point(role, x + 5, y)
    s.add_constraint("fix", ["L2"])
    report = solve_sketch(s)
    assert report.status == "ok" and report.redundant == [] and report.conflicting == []
    assert s.entities["L1"].end == pytest.approx((35, 0), abs=1e-9)


def test_trim_and_break_cut_only_where_the_other_curve_is_drawn_not_on_its_extension():
    from jjcad.core.sketch import geometry2d as g2

    s = Sketch()
    s.add_line((0, 0), (100, 0))  # L1
    s.add_line((50, 10), (50, 40))  # L2: continued down it would cross L1 at x = 50; as drawn it does not
    s.add_line((80, -10), (80, 10))  # L3, crossing L1 as drawn
    cache = g2.CrossingCache(s)
    assert [c.other for c in cache.crossings("L1")] == ["L2", "L3"]  # geometry2d keeps every crossing
    _u, below, above = cache.nearest("L1", (40, 0))
    assert below is None and above.other == "L3"  # Trim's piece runs from the start to L3, past L2's extension
    assert [c.other for c in cache.cuts("L1")] == ["L3"]  # Break splits at L3 only


def extend_sketch() -> Sketch:
    s = Sketch()
    s.add_line((0, 0), (40, 0))  # L1, to be extended to the right
    s.add_arc((50, 6), 10, 0.0, math.pi / 2)  # A1: its circle crosses L1's line at x = 42 and 58; the arc is above
    s.add_line((70, 10), (70, 30))  # L2: its extension crosses L1's line at x = 70
    s.add_circle((100, 0), 5)  # C1: crossed as drawn at x = 95
    return s


def test_extend_reaches_a_lines_extension_and_ignores_an_arcs():
    from jjcad.core.sketch import geometry2d as g2

    s = extend_sketch()
    target = g2.CrossingCache(s).extension("L1", "end")
    assert target.other == "L2" and target.point == pytest.approx((70, 0))  # the virtual intersection (U43)
    s.extend_entity("L1", "end", target.point)
    assert s.entities["L1"].end == pytest.approx((70, 0)) and joins(s) == [["L1.end", "L2"]]


def test_extend_refuses_a_corner_and_a_fixed_curve_with_a_plain_message():
    s = extend_sketch()
    s.add_line((40, 0), (40, -20))  # L3, meeting L1's end at a corner
    s.add_constraint("coincident", ["L1.end", "L3.start"], badge=False)
    with pytest.raises(SketchError, match="^That end of the line meets the end of another curve; Extend moves a free end$"):
        s.extend_entity("L1", "end", (70, 0))
    s.add_line((0, 50), (30, 50))  # L4, fixed
    s.add_constraint("fix", ["L4"])
    with pytest.raises(SketchError, match="^The line is fixed, so it cannot be extended$"):
        s.extend_entity("L4", "end", (70, 50))
    assert s.entities["L1"].end == pytest.approx((40, 0)) and s.entities["L4"].end == pytest.approx((30, 50))  # nothing moved


def test_a_chained_extend_replaces_the_earlier_join_with_one_to_the_next_curve():
    from jjcad.core.sketch import geometry2d as g2

    s = extend_sketch()
    s.extend_entity("L1", "end", g2.CrossingCache(s).extension("L1", "end").point)  # to L2's extension
    target = g2.CrossingCache(s).extension("L1", "end")  # a new cache after the commit, as the editor makes
    assert target.other == "C1" and target.point == pytest.approx((95, 0))
    s.extend_entity("L1", "end", target.point)  # the end held only by the first Extend's join: extended (U20, U45)
    assert s.entities["L1"].end == pytest.approx((95, 0)) and joins(s) == [["L1.end", "C1"]]
    s.add_constraint("fix", ["C1"])
    report = solve_sketch(s)
    assert report.status == "ok" and report.redundant == [] and s.entities["L1"].end == pytest.approx((95, 0), abs=1e-9)


def test_a_trimmed_ends_join_has_the_badge_a_user_made_point_on_curve_coincident_has():
    """Decision 10 (U42, U46): the join is an ordinary point-on-curve coincident, so the badge list places its
    badge by the same rule as one the user makes for the same shape (reference 9.2's Coincident row)."""
    from jjcad.core.sketch.badges import badge_anchors

    s = Sketch()
    s.add_line((0, 0), (100, 0))  # L1
    s.add_line((30, -10), (30, 10))  # L2, crossing it
    s.add_line((200, 0), (230, 0))  # L3
    s.add_line((230, -10), (230, 10))  # L4: L3's end held on it by the user
    user = s.add_constraint("coincident", ["L3.end", "L4"])
    s.trim_entity("L1", (30, 0), None)  # the piece from L2 to the end goes; the cut end joined to L2
    join = next(c for c in s.constraints.values() if c.refs == ["L1.end", "L2"])
    anchors = {a.constraint_id: a for a in badge_anchors(s)}
    assert join.id in anchors, "the trimmed end's join has no badge"
    mine, theirs = anchors[join.id], anchors[user.id]
    assert mine.badge == theirs.badge == "coincident" and mine.slot == theirs.slot == 0
    assert mine.at == pytest.approx((30, 0)) and theirs.at == pytest.approx((230, 0)) and mine.direction == pytest.approx(theirs.direction)
    assert "L1.end" in s.free_endpoints() and "L3.end" in s.free_endpoints()  # both keep the hollow dot (14.9, U46)


def test_extend_refuses_an_end_joined_point_to_point_to_a_point_a_centre_or_the_origin():
    """Decision 11 (U45): a point-to-point join to anything is refused, not only a corner; nothing moves."""
    message = "^That end of the line is joined to other geometry; Extend moves a free end$"
    for target in ("point", "centre", "origin"):
        s = extend_sketch()
        role = "end"
        if target == "point":
            point = s.add_point((40, 0))
            s.add_constraint("coincident", [point.id, "L1.end"], badge=False)
        elif target == "centre":
            circle = s.add_circle((40, -30), 3)
            s.entities["L1"].set_point("end", 40, -30)
            s.add_constraint("coincident", ["L1.end", f"{circle.id}.center"], badge=False)
        else:
            role = "start"
            s.add_constraint("coincident", ["origin", "L1.start"], badge=False)
        before = s.entities["L1"].points()[role]
        with pytest.raises(SketchError, match=message):
            s.extend_entity("L1", role, (-50, 0) if role == "start" else (70, 0))
        assert s.entities["L1"].points()[role] == before, target
