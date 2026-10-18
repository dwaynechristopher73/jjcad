"""Closed-profile detection and face building on the sketch plane."""

from __future__ import annotations

import math

import pytest

from jjcad.core.sketch import Sketch, build_result, origin_plane, solve_sketch
from jjcad.core.sketch.profiles import SketchPlane, face_plane, find_loops
from jjcad.kernel import topo
from tests.unit.sketch.conftest import rectangle


def _result(sketch: Sketch, plane: str = "XY"):
    return build_result("Sketch1", sketch, origin_plane(plane), solve_sketch(sketch))


def test_rectangle_is_one_closed_loop_and_one_face():
    sketch = Sketch()
    rectangle(sketch, 0, 0, 40, 20)
    loops, chains = find_loops(sketch)
    assert loops == [["L1", "L2", "L3", "L4"]] and chains == []
    result = _result(sketch)
    assert len(result.profiles) == 1 and topo.area(result.profiles[0]) == pytest.approx(800)


def test_touching_endpoints_without_a_constraint_still_close_a_loop():
    sketch = Sketch()
    sketch.add_line((0, 0), (30, 0))
    sketch.add_line((30, 0), (15, 20))
    sketch.add_line((15, 20), (0, 0))
    loops, chains = find_loops(sketch)
    assert loops == [["L1", "L2", "L3"]] and chains == []
    assert topo.area(_result(sketch).profiles[0]) == pytest.approx(300)


def test_open_chain_is_a_wire_not_a_profile():
    sketch = Sketch()
    sketch.add_line((0, 0), (30, 0))
    sketch.add_line((30, 0), (30, 20))
    sketch.add_arc((30, 25), 5, -math.pi / 2, math.pi / 2)
    loops, chains = find_loops(sketch)
    assert loops == [] and chains == [["L1", "L2", "A1"]]
    result = _result(sketch)
    assert result.profiles == [] and len(result.open_wires) == 1


def test_construction_never_bounds_a_profile_but_a_centerline_does():
    sketch = Sketch()
    rectangle(sketch, 0, 0, 40, 20)
    sketch.add_line((20, 0), (20, 20), linetype="construction")
    assert find_loops(sketch)[0] == [["L1", "L2", "L3", "L4"]]  # the diagonal splits nothing
    assert len(_result(sketch).profiles) == 1
    other = Sketch()
    rectangle(other, 0, 0, 40, 20)
    other.add_circle((20, 10), 3, linetype="centerline")
    result = _result(other)  # the centerline circle bounds two regions: its disc and the plate round it (chunk 2 split)
    assert len(result.profiles) == 2 and topo.area(result.profiles[0]) == pytest.approx(math.pi * 9, rel=1e-6)
    assert topo.area(result.profiles[1]) == pytest.approx(800 - math.pi * 9, rel=1e-6)
    construction_hole = Sketch()
    rectangle(construction_hole, 0, 0, 40, 20)
    construction_hole.add_circle((20, 10), 3, linetype="construction")
    assert topo.area(_result(construction_hole).profiles[0]) == pytest.approx(800)


def test_nested_loops_become_faces_with_holes_and_islands():
    sketch = Sketch()
    rectangle(sketch, 0, 0, 100, 60)
    sketch.add_circle((50, 30), 20)  # hole
    sketch.add_circle((50, 30), 5)  # island inside the hole
    result = _result(sketch)  # every region is a profile (chunk 2): the island, the annulus and the plate with its hole
    assert len(result.profiles) == 3
    areas = [topo.area(f) for f in result.profiles]  # smallest first
    assert areas[0] == pytest.approx(math.pi * 25, rel=1e-6)
    assert areas[1] == pytest.approx(math.pi * 375, rel=1e-6)
    assert areas[2] == pytest.approx(6000 - math.pi * 400, rel=1e-6)
    assert result.profile_loops == [["C2"], ["C1"], ["L1", "L2", "L3", "L4"]]
    assert [len(r.holes) for r in result.regions] == [0, 1, 1]


def test_split_pieces_are_named_per_piece_and_whole_entities_keep_their_edge():
    sketch = Sketch()
    rectangle(sketch, 0, 0, 50, 20)
    sketch.add_line((25, -5), (25, 25), linetype="centerline")
    result = _result(sketch)
    assert len(result.profiles) == 2 and all(topo.area(f) == pytest.approx(500) for f in result.profiles)
    names = set(result.names.ids())
    assert {"E:Sketch1:L1#1", "E:Sketch1:L1#2", "E:Sketch1:L3#1", "E:Sketch1:L3#2", "E:Sketch1:L5#2"} <= names
    assert "E:Sketch1:L2#1" not in names and "E:Sketch1:L2" in names  # the short sides are whole
    assert "E:Sketch1:L5#1" not in names and "E:Sketch1:L5#3" not in names  # the centerline's dangling ends bound nothing
    # the piece between the two halves is one edge shared by both faces, and every face edge has a profile name
    shared = result.names.shape_of("E:Sketch1:L5#2")
    assert all(any(e.IsSame(shared) for e in topo.sub_shapes(face, "edge")) for face in result.profiles)
    for face in result.profiles:
        assert all(result.profile_names.id_of(e) is not None for e in topo.sub_shapes(face, "edge"))
    assert result.profile_names.id_of(shared) == "E:Sketch1:L5#2"
    whole = result.profile_names.shape_of("E:Sketch1:L2")
    assert any(e.IsSame(whole) for face in result.profiles for e in topo.sub_shapes(face, "edge"))
    assert result.names.shape_of("E:Sketch1:L2").IsSame(result.edges["L2"])  # the stand-alone entity edge keeps the plain name


def test_a_dangling_curve_into_a_region_bounds_nothing_and_leaves_no_piece_name():
    sketch = Sketch()
    rectangle(sketch, 0, 0, 40, 20)
    sketch.add_line((20, 10), (60, 10))  # starts inside, crosses the right side, ends outside
    result = _result(sketch)
    assert len(result.profiles) == 1 and topo.area(result.profiles[0]) == pytest.approx(800)
    names = set(result.names.ids())
    assert "E:Sketch1:L2#1" in names and "E:Sketch1:L2#2" in names and not any(n.startswith("E:Sketch1:L5#") for n in names)


def test_two_separate_loops_are_two_faces():
    sketch = Sketch()
    rectangle(sketch, 0, 0, 10, 10)
    rectangle(sketch, 20, 0, 10, 10)
    result = _result(sketch)
    assert len(result.profiles) == 2 and all(topo.area(f) == pytest.approx(100) for f in result.profiles)


def test_origin_planes_and_ray_hits():
    xy, xz, yz = origin_plane("XY"), origin_plane("XZ"), origin_plane("YZ")
    assert xy.normal == (0, 0, 1) and xz.normal == (0, -1, 0) and yz.normal == (1, 0, 0)
    assert xz.to_3d(3, 4) == (3, 0, 4) and yz.to_3d(3, 4) == (0, 3, 4)
    assert xy.to_2d((7, 8, 9)) == (7, 8)
    assert xy.ray_hit((5, 5, 100), (0, 0, -1)) == pytest.approx((5, 5))
    assert xy.ray_hit((0, 0, 100), (1, 0, 0)) is None
    plane = SketchPlane((0, 0, 10), (1, 0, 0), (0, 1, 0))
    assert plane.ray_hit((0, 0, 20), (0.6, 0, -0.8)) == pytest.approx((7.5, 0))
    with pytest.raises(Exception, match="not an origin plane"):
        origin_plane("UV")


def test_face_plane_of_a_box_face(sketch_registry):
    from jjcad.kernel.shapes import make_box

    box = make_box(40, 20, 10)
    top = face_plane(box.named_faces["top"])
    assert top.normal == pytest.approx((0, 0, 1)) and top.origin == pytest.approx((0, 0, 10))
    bottom = face_plane(box.named_faces["bottom"])
    assert bottom.normal == pytest.approx((0, 0, -1))
    left = face_plane(box.named_faces["left"])
    assert left.normal == pytest.approx((0, -1, 0)) and left.origin == pytest.approx((0, 0, 0))
    # right-handed: X x Y is the outward normal
    for plane in (top, bottom, left):
        x, y, n = plane.x_dir, plane.y_dir, plane.normal
        assert (x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0]) == pytest.approx(n)
