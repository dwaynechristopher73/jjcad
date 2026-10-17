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
    result = _result(other)
    assert len(result.profiles) == 1 and topo.area(result.profiles[0]) == pytest.approx(800 - math.pi * 9, rel=1e-6)
    construction_hole = Sketch()
    rectangle(construction_hole, 0, 0, 40, 20)
    construction_hole.add_circle((20, 10), 3, linetype="construction")
    assert topo.area(_result(construction_hole).profiles[0]) == pytest.approx(800)


def test_nested_loops_become_faces_with_holes_and_islands():
    sketch = Sketch()
    rectangle(sketch, 0, 0, 100, 60)
    sketch.add_circle((50, 30), 20)  # hole
    sketch.add_circle((50, 30), 5)  # island inside the hole
    result = _result(sketch)
    assert len(result.profiles) == 2
    areas = sorted(topo.area(f) for f in result.profiles)
    assert areas[0] == pytest.approx(math.pi * 25, rel=1e-6)
    assert areas[1] == pytest.approx(6000 - math.pi * 400, rel=1e-6)
    assert result.profile_loops[0] == ["L1", "L2", "L3", "L4"] and result.profile_loops[1] == ["C2"]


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
