"""Item N12, chunk 4's finding (c): a closed spline through four points turned sharply at its last fit point. OCCT's periodic
interpolation sets the tangent at the first point from its neighbours and leaves the rest of the curve to pay for it: through
p2c4's four points a radius of 0.04 mm at the last fit point, and four corners of a rectangle drew a lopsided curve. Given the
tangent of the curve that is smooth all the way round, it returns that curve, in the form it always had.
"""

from __future__ import annotations

import math

import pytest
from OCP.gp import gp_Pnt2d, gp_Vec2d

from jjcad.core.sketch import splines

P2C4 = [(-85.0, -12.0), (-62.0, 14.0), (-38.0, -6.0), (-14.0, 12.0)]
RECTANGLE = [(0.0, 0.0), (40.0, 0.0), (40.0, 30.0), (0.0, 30.0)]
TRIANGLE = [(0.0, 0.0), (60.0, 0.0), (20.0, 40.0)]


def closed(points):
    made = splines.interpolate(points, closed=True)
    return made, splines.curve2d(made.poles, made.knots, made.mults, made.degree, made.periodic)


def derivatives(curve, u):
    p, first, second = gp_Pnt2d(), gp_Vec2d(), gp_Vec2d()
    curve.D2(u, p, first, second)
    return (p.X(), p.Y()), (first.X(), first.Y()), (second.X(), second.Y())


def curvature(first, second) -> float:
    return (first[0] * second[1] - first[1] * second[0]) / math.hypot(*first) ** 3


@pytest.mark.parametrize("points", [P2C4, RECTANGLE, TRIANGLE], ids=["p2c4", "rectangle", "triangle"])
def test_a_closed_spline_is_smooth_at_its_seam_and_passes_through_every_fit_point(points):
    made, curve = closed(points)
    period = curve.LastParameter() - curve.FirstParameter()
    for fit, u in zip(points, made.params):
        assert math.dist(derivatives(curve, u)[0], fit) < 1e-6
    step = period * 1e-6  # either side of the seam, at the first fit point
    _, before_first, before_second = derivatives(curve, curve.LastParameter() - step)
    _, after_first, after_second = derivatives(curve, curve.FirstParameter() + step)
    assert math.hypot(*before_first) == pytest.approx(math.hypot(*after_first), rel=1e-3)
    assert curvature(before_first, before_second) == pytest.approx(curvature(after_first, after_second), rel=1e-2, abs=1e-5)


def test_p2c4s_four_points_no_longer_turn_sharply_at_the_last():
    _made, curve = closed(P2C4)
    period = curve.LastParameter() - curve.FirstParameter()
    samples = [derivatives(curve, curve.FirstParameter() + period * k / 2000) for k in range(2000)]
    tightest = 1.0 / max(abs(curvature(s[1], s[2])) for s in samples)
    assert tightest > 0.5, f"a radius of {tightest:.3f} mm"  # 0.04 mm before; 0.84 mm is what a curve smooth all the way round has here
    assert min(math.hypot(*s[1]) for s in samples) > 0.2  # measured 0.28; 0.075 before: the curve all but stopped


def test_four_corners_of_a_rectangle_draw_a_curve_as_even_as_they_are():
    _made, curve = closed(RECTANGLE)
    points = splines.sample(curve, 400)
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    assert (min(xs) + max(xs)) / 2 == pytest.approx(20.0, abs=0.01) and (min(ys) + max(ys)) / 2 == pytest.approx(15.0, abs=0.01)


@pytest.mark.parametrize("points, mults", [(P2C4, [2, 1, 1, 1, 2]), (TRIANGLE, [2, 1, 1, 2])], ids=["four", "three"])
def test_a_closed_spline_keeps_its_form(points, mults):
    """What the solver, the saved file and its degrees of freedom (2N + 2) read: one more pole than fit points, a double knot at the seam."""
    made, _curve = closed(points)
    assert made.degree == 3 and made.periodic and len(made.poles) == len(points) + 1
    assert made.mults == mults and made.params == pytest.approx(splines.chord_parameters(points, True))


@pytest.mark.parametrize(
    "points", [[(0.0, 0.0), (10.0, 0.0), (20.0, 0.0)], [(0.0, 0.0), (10.0, 0.0), (20.0, 0.0), (10.0, 0.0)]], ids=["three in a line", "there and back"]
)
def test_points_whose_smooth_curve_stops_at_the_seam_still_close(points):
    """N12's review, finding 1, measured: the tangent is zero there, OCCT's Load raised Standard_ConstructionError, which no caller
    catches, on a preview's paint as well. OCCT's own estimate stands for these, as it did."""
    made, curve = closed(points)
    for fit, u in zip(points, made.params):
        assert math.dist(derivatives(curve, u)[0], fit) < 1e-6


def test_a_last_fit_point_on_the_first_is_refused_in_the_words_of_any_two_together():
    with pytest.raises(ValueError, match="on top of each other"):
        splines.interpolate([(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 0.0)], closed=True)
