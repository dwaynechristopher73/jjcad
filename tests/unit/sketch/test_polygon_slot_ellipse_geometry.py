"""Chunk 4 item 10, headless: the count field of ``ToolValueBoxes`` (the
polygon's Sides) and the geometry the Polygon, Slot and Ellipse tools
build before the solve."""

from __future__ import annotations

import math

import pytest

from jjcad.core.sketch.model import Sketch
from jjcad.core.sketch.solve import solve_sketch
from jjcad.core.sketch.value_boxes import COUNT, ToolValueBoxes, ValueField
from jjcad.plugins.sketch.ellipse_tools import ellipse_model, ellipse_through
from jjcad.plugins.sketch.polygon_tools import edge_polygon, regular_vertices
from jjcad.plugins.sketch.slot_tools import curved_slot_outline, straight_slot_outline


def test_a_count_field_takes_a_whole_number_shows_its_live_value_whole_and_is_never_dimensioned():
    boxes = ToolValueBoxes((ValueField("radius", "Radius"), ValueField("sides", "Sides", COUNT, "")))
    boxes.set_live("sides", 6)
    assert boxes.text("sides") == "6" and boxes.constrained("sides") is None
    boxes.set_typed("sides", "8")
    assert boxes.constrained("sides") == 8.0
    boxes.set_typed("radius", "20")
    assert boxes.dimensioned() == [("radius", "20")]  # the count never becomes a dimension
    for bad in ("2", "65", "6.5", "six", "-4"):
        boxes.set_typed("sides", bad)
        assert boxes.constrained("sides") is None
        with pytest.raises(ValueError, match="Sides takes a whole number from 3 to 64"):
            boxes.check()


def test_regular_and_edge_polygons():
    verts = regular_vertices((1.0, 2.0), 6, 10.0, 0.3)
    assert all(math.dist(v, (1.0, 2.0)) == pytest.approx(10.0) for v in verts)
    assert {round(math.dist(verts[i], verts[(i + 1) % 6]), 9) for i in range(6)} == {10.0}
    for side in ((5.0, 5.0), (5.0, -5.0)):
        centre, poly = edge_polygon((0.0, 0.0), (10.0, 0.0), 5, side)
        assert poly[0] == (0.0, 0.0) and math.dist(poly[1], (10.0, 0.0)) < 1e-9
        assert math.copysign(1.0, centre[1]) == math.copysign(1.0, side[1])  # on the cursor's side
        assert {round(math.dist(poly[i], poly[(i + 1) % 5]), 9) for i in range(5)} == {10.0}


def test_the_outlines_join_at_their_ends():
    top, bottom, cap1, cap2 = straight_slot_outline((0.0, 0.0), (30.0, 10.0), 4.0)
    ends = lambda arc: [(arc[0][0] + arc[1] * math.cos(a), arc[0][1] + arc[1] * math.sin(a)) for a in arc[2:]]  # noqa: E731
    assert math.dist(ends(cap1)[0], top[0]) < 1e-9 and math.dist(ends(cap1)[1], bottom[1]) < 1e-9
    assert math.dist(ends(cap2)[0], bottom[0]) < 1e-9 and math.dist(ends(cap2)[1], top[1]) < 1e-9
    path, outer, inner, c0, c1 = curved_slot_outline((0.0, 0.0), 20.0, 0.5, 2.0, 3.0)
    assert math.dist(ends(c0)[1], ends(outer)[0]) < 1e-9 and math.dist(ends(c0)[0], ends(inner)[0]) < 1e-9
    assert math.dist(ends(c1)[0], ends(outer)[1]) < 1e-9 and math.dist(ends(c1)[1], ends(inner)[1]) < 1e-9


@pytest.mark.parametrize("third", [(0.0, 8.0), (3.0, -20.0)])
def test_ellipse_through_a_point_and_the_first_axis_held_as_major_or_minor(third):
    a, b, theta, _phi = ellipse_through((0.0, 0.0), (15.0, 0.0), third)
    x, y = third
    assert (x / a) ** 2 + (y / b) ** 2 == pytest.approx(1.0)  # the ellipse passes the third click
    major, minor, angle, first_is_major = ellipse_model(a, b, theta)
    assert major >= minor and first_is_major == (a >= b)
    # the solver keeps the first half-axis line's end where it was drawn (its positive end)
    s = Sketch()
    e = s.add_ellipse((0.0, 0.0), major, minor, angle)
    first = s.add_line((0.0, 0.0), (15.0, 0.0), "construction")
    other_angle = theta + math.pi / 2 if first_is_major else angle  # the minor's positive end, or the major's
    other = (b * math.cos(other_angle), b * math.sin(other_angle))
    second = s.add_line((0.0, 0.0), other, "construction")
    for line in (first, second):
        s.add_constraint("coincident", [f"{line.id}.start", f"{e.id}.center"], badge=False)
    major_line, minor_line = (first, second) if first_is_major else (second, first)
    s.add_constraint("ellipse_major", [e.id, f"{major_line.id}.end"])
    s.add_constraint("ellipse_minor", [e.id, f"{minor_line.id}.end"])
    assert solve_sketch(s).status == "ok"
    assert math.dist(first.end, (15.0, 0.0)) < 1e-6 and math.dist(e.center, (0.0, 0.0)) < 1e-6
