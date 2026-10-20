"""Chunk 4 item 8: the circle geometry behind 3-Point, 2-Tangent and
3-Tangent Circle (headless; reference 5.3, departures 13 and 14), and the
constraint sets the rectangle and circle tools write, solved."""

from __future__ import annotations

import math

import pytest

from jjcad.core.sketch import Sketch
from jjcad.core.sketch.solve import solve_sketch
from jjcad.plugins.sketch.shape_tools import circumcircle, nearest_three_tangent_circle, three_tangent_circles, two_tangent_circle


def _distance_to_line(p, line) -> float:
    (x0, y0), (x1, y1) = line.start, line.end
    return abs((x1 - x0) * (p[1] - y0) - (y1 - y0) * (p[0] - x0)) / math.dist(line.start, line.end)


def test_circumcircle_and_points_in_a_line():
    centre, r = circumcircle((10, 0), (0, 10), (-10, 0))
    assert centre == pytest.approx((0, 0), abs=1e-12) and r == pytest.approx(10)
    assert circumcircle((0, 0), (1, 1), (2, 2)) is None


def test_two_tangent_circle_takes_the_cursors_quarter_and_a_typed_radius():
    sketch = Sketch()
    a = sketch.add_line((0, 0), (40, 0))
    b = sketch.add_line((0, 0), (0, 40))
    for cursor, sign in (((10, 12), (1, 1)), ((-9, 11), (-1, 1)), ((-8, -14), (-1, -1)), ((12, -7), (1, -1))):
        centre, r = two_tangent_circle(a, b, cursor)
        assert _distance_to_line(centre, a) == pytest.approx(r) and _distance_to_line(centre, b) == pytest.approx(r)
        assert (math.copysign(1, centre[0]), math.copysign(1, centre[1])) == sign
    centre, r = two_tangent_circle(a, b, (30, 5), radius=8.0)
    assert r == 8.0 and centre == pytest.approx((8.0, 8.0))
    # parallel lines: half the gap, the centre on the midline under the cursor
    c = sketch.add_line((0, 20), (40, 20))
    centre, r = two_tangent_circle(a, c, (17, 3))
    assert r == pytest.approx(10) and centre == pytest.approx((17, 10))


def test_three_tangent_circles_of_a_triangle_and_the_one_nearest_the_picks():
    sketch = Sketch()
    base = sketch.add_line((0, 0), (40, 0))
    right = sketch.add_line((40, 0), (0, 30))
    left = sketch.add_line((0, 30), (0, 0))
    circles = three_tangent_circles([base, right, left])
    assert len(circles) == 4  # the incircle and three excircles
    # the 3-4-5 triangle's incircle: radius (a + b - c) / 2 = (40 + 30 - 50) / 2 = 10 at (10, 10)
    centre, r = nearest_three_tangent_circle([base, right, left], [(15, 0), (25, 12), (0, 12)])
    assert r == pytest.approx(10) and centre == pytest.approx((10, 10))
    # picks outside the base, beyond the right corner: an excircle, not the incircle
    centre, r = nearest_three_tangent_circle([base, right, left], [(60, 0), (52, -9), (0, -40)])
    assert r > 10.5
    assert three_tangent_circles([base, sketch.add_line((0, 5), (40, 5)), sketch.add_line((0, 9), (40, 9))]) == []


def _solved(sketch: Sketch):
    report = solve_sketch(sketch)
    assert report.status == "ok", report.message
    return report


def test_the_tools_constraint_sets_solve_with_the_spike_c_degrees_of_freedom():
    """3-Point Rectangle's set gives dof 5 with nothing redundant (spike C, solver case 137;
    Center Rectangle's is case 138); 2-Tangent's two tangents on fixed lines leave dof 1 and touch both."""
    from jjcad.plugins.sketch.shape_tools import ThreePointRectangleTool  # noqa: F401 - the module the sets come from

    sketch = Sketch()
    lines = [sketch.add_line(p, q) for p, q in (((0, 0), (30, 10)), ((30, 10), (25, 25)), ((25, 25), (-5, 15)), ((-5, 15), (0, 0)))]
    for i in range(4):
        sketch.add_constraint("coincident", [f"{lines[i].id}.end", f"{lines[(i + 1) % 4].id}.start"], badge=False)
    sketch.add_constraint("perpendicular", [lines[0].id, lines[1].id])
    sketch.add_constraint("parallel", [lines[0].id, lines[2].id])
    sketch.add_constraint("parallel", [lines[1].id, lines[3].id])
    report = _solved(sketch)
    assert report.dof == 5 and not report.redundant
    tangent = Sketch()
    a = tangent.add_line((0, 0), (40, 0))
    b = tangent.add_line((0, 0), (0, 40))
    tangent.add_constraint("fix", [a.id])
    tangent.add_constraint("fix", [b.id])
    centre, r = two_tangent_circle(a, b, (9, 11))
    circle = tangent.add_circle(centre, r)
    tangent.add_constraint("tangent", [a.id, circle.id])
    tangent.add_constraint("tangent", [b.id, circle.id])
    report = _solved(tangent)
    assert report.dof == 1 and not report.redundant
    solved = tangent.entities[circle.id]
    assert _distance_to_line(solved.center, a) == pytest.approx(solved.radius, abs=1e-6)
    assert _distance_to_line(solved.center, b) == pytest.approx(solved.radius, abs=1e-6)
