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
    assert refs_of(s, "coincident") == [["P1", "L5.end"]] and {"L1.end", "L5.start"} <= set(s.free_endpoints())  # the cut ends are free
    result = s.trim_entity("L5", None, (70, 0))  # from its start at the crossing to the start: nothing to keep
    assert result.pieces == [] and "L5" not in s.entities and sorted(result.removed) == ["K3", "K7"]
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
    s.add_constraint("coincident", ["L1.end", "L2"])
    with pytest.raises(SketchError, match="That end of the line is joined to other geometry; Extend moves a free end"):
        s.extend_entity("L1", "end", (80, 0))
    s.add_constraint("fix", ["L2"])
    with pytest.raises(SketchError, match="The line is fixed, so it cannot be extended"):
        s.extend_entity("L2", "end", (60, 30))
    arc = s.add_arc((0, 50), 10, 0.0, math.pi / 2)
    s.extend_entity(arc.id, "end", (-10, 50))
    assert arc.end == pytest.approx((-10, 50)) and arc.sweep == pytest.approx(math.pi)
