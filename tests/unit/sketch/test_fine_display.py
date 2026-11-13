"""Chunk 6b item F22 (decision 283, PL25's finding), headless: a shown curve is drawn in as many pieces as the
screen's scale asks for. ``fine_steps`` counts them, ``fine_polyline`` samples them, and Insert DXF's and Insert
SVG's ``Display`` gives the painter the fine polyline for a curve large on the canvas, its own polyline otherwise."""

from __future__ import annotations

import math

from jjcad.core.sketch import Sketch
from jjcad.core.sketch.curve_types import FINE_CAP, FINE_TOLERANCE, fine_polyline, fine_steps, make_spline
from jjcad.core.sketch.entity_types import spec_of
from jjcad.plugins.sketch.insert_display import Display


def worst_gap(points, centre, radius) -> float:
    """How far the middle of the polyline's longest side stands inside the circle, millimetres."""
    return max(radius - math.dist(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), centre) for a, b in zip(points, points[1:]))


def test_a_circle_is_counted_and_sampled_so_no_side_stands_a_quarter_pixel_off_it():
    sketch = Sketch()
    circle = sketch.add_circle((10.0, -5.0), 2.5)
    own = spec_of(circle).sample(circle)
    for scale in (0.3, 10.0, 1250.0):  # pixels a millimetre: a far view, a working view, a close zoom
        steps = fine_steps(circle, scale)
        points = fine_polyline(circle, steps)
        assert len(points) == steps + 1 and points[0] == points[-1] or math.dist(points[0], points[-1]) < 1e-9
        assert all(abs(math.dist(p, circle.center) - 2.5) < 1e-9 for p in points)
        assert worst_gap(points, circle.center, 2.5) * scale <= FINE_TOLERANCE + 1e-9, f"at {scale} px/mm a side stands off the circle"
    assert fine_steps(circle, 0.3) < len(own) - 1 < fine_steps(circle, 1250.0)  # the circle's own polyline does for a far view, not for a close one
    assert worst_gap(own, circle.center, 2.5) * 1250.0 > 10.0  # PL25's finding: its own 32-odd sides stand over 10 px inside at a close zoom
    arc = sketch.add_arc((0.0, 0.0), 2.5, 0.0, -math.pi / 2)  # a quarter, turning right: a quarter of the circle's count, the ends kept
    points = fine_polyline(arc, fine_steps(arc, 1250.0))
    assert abs(fine_steps(arc, 1250.0) - fine_steps(circle, 1250.0) / 4) <= 1
    assert math.dist(points[0], (2.5, 0.0)) < 1e-9 and math.dist(points[-1], (0.0, -2.5)) < 1e-9


def test_a_line_needs_no_finer_drawing_a_spline_takes_pieces_by_its_length_and_the_count_is_capped():
    sketch = Sketch()
    line = sketch.add_line((0.0, 0.0), (500.0, 0.0))
    assert fine_steps(line, 1000.0) == 0
    spline = make_spline(sketch, [(0.0, 0.0), (10.0, 8.0), (20.0, -8.0), (30.0, 0.0)])
    own = spec_of(spline).sample(spline)
    length = sum(math.dist(p, q) for p, q in zip(own, own[1:]))
    assert fine_steps(spline, 10.0, own) == math.ceil(length * 10.0 / 3.0)  # pieces 3 px long
    fine = fine_polyline(spline, fine_steps(spline, 10.0, own))
    assert len(fine) - 1 >= fine_steps(spline, 10.0, own) and math.dist(fine[0], own[0]) < 1e-9 and math.dist(fine[-1], own[-1]) < 1e-9
    assert fine_steps(sketch.add_circle((0.0, 0.0), 1000.0), 1e6) == FINE_CAP


def test_the_display_draws_a_large_curve_fine_keeps_a_far_or_an_off_canvas_one_as_it_is_and_samples_once():
    sketch = Sketch()
    circle = sketch.add_circle((0.0, 0.0), 2.5)
    line = sketch.add_line((0.0, 0.0), (5.0, 0.0))
    point = sketch.add_point((1.0, 1.0))
    display = Display()
    display.set([circle, line, point])
    box = display.box()  # from the curves' own polylines: within a fiftieth of a millimetre here, well inside the fit's margin
    assert box is not None and all(abs(a - b) <= 0.02 for a, b in zip(box, (-2.5, -2.5, 5.0, 2.5))), box
    own = spec_of(circle).sample(circle)

    def project_at(scale, origin=(400.0, 300.0)):
        return lambda x, y: (origin[0] + x * scale, origin[1] - y * scale)

    far = display.items(project_at(0.3), 0.3, (800.0, 600.0))
    # a far view: every curve's own polyline; the circle a smooth item (off the pixel grid), the line on it as every sketch line is
    assert far == [("point", (1.0, 1.0)), ("smooth", own), ("polyline", [(0.0, 0.0), (5.0, 0.0)])]
    close = display.items(project_at(200.0), 200.0, (800.0, 600.0))
    fine = close[1][1]
    assert len(fine) - 1 >= fine_steps(circle, 200.0) > len(own) - 1 and worst_gap(fine, circle.center, 2.5) * 200.0 <= FINE_TOLERANCE
    assert display.items(project_at(200.0), 200.0, (800.0, 600.0))[1][1] is fine  # sampled once for that size, not on every frame
    assert display.items(project_at(210.0), 210.0, (800.0, 600.0))[1][1] is fine  # nor at each step of a zoom: once per doubling
    away = display.items(project_at(200.0, origin=(-5000.0, 300.0)), 200.0, (800.0, 600.0))
    assert away[1][1] == own  # the circle far off the canvas: not sampled finer
