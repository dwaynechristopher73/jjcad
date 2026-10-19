"""B-spline helpers for the sketch's fit-point and control-point splines
(Phase 2 chunk 4; no Qt).

``interpolate`` is OCCT's ``Geom2dAPI_Interpolate`` through the fit points
with chord-length parameters, the curve the solver starts from (spike B,
form 2: the PlaneGCS B-spline gets these poles and knots, and each fit
point is held on it at its parameter). ``curve2d`` rebuilds a
``Geom2d_BSplineCurve`` from poles and knots for sampling, edges and
intersections.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

SAMPLES_PER_SPAN = 12


@dataclass
class Interpolation:
    params: list[float]  # one per fit point
    knots: list[float]
    mults: list[int]
    poles: list[tuple[float, float]]
    degree: int
    periodic: bool


def chord_parameters(points: list[tuple[float, float]], closed: bool) -> list[float]:
    params = [0.0]
    pts = points + ([points[0]] if closed else [])
    for a, b in zip(pts, pts[1:]):
        params.append(params[-1] + math.dist(a, b))
    return params[: len(points)]


def interpolate(points: list[tuple[float, float]], closed: bool = False) -> Interpolation:
    """The interpolating B-spline through ``points`` (two or more, no two
    consecutive ones together); closed makes a periodic curve."""
    from OCP.Geom2dAPI import Geom2dAPI_Interpolate
    from OCP.gp import gp_Pnt2d
    from OCP.TColgp import TColgp_HArray1OfPnt2d

    if len(points) < 2:
        raise ValueError("A spline needs at least two fit points")
    for a, b in zip(points, points[1:]):
        if math.dist(a, b) < 1e-9:
            raise ValueError("Two fit points of a spline are on top of each other")
    arr = TColgp_HArray1OfPnt2d(1, len(points))
    for i, (x, y) in enumerate(points, 1):
        arr.SetValue(i, gp_Pnt2d(float(x), float(y)))
    interp = Geom2dAPI_Interpolate(arr, bool(closed), 1e-9)
    interp.Perform()
    if not interp.IsDone():
        raise ValueError("OCCT could not interpolate the fit points")
    curve = interp.Curve()
    return Interpolation(
        params=chord_parameters(list(points), closed),
        knots=[curve.Knot(i) for i in range(1, curve.NbKnots() + 1)],
        mults=[curve.Multiplicity(i) for i in range(1, curve.NbKnots() + 1)],
        poles=[(curve.Pole(i).X(), curve.Pole(i).Y()) for i in range(1, curve.NbPoles() + 1)],
        degree=curve.Degree(),
        periodic=curve.IsPeriodic(),
    )


def curve2d(poles, knots, mults, degree: int, periodic: bool = False):
    from OCP.Geom2d import Geom2d_BSplineCurve
    from OCP.gp import gp_Pnt2d
    from OCP.TColgp import TColgp_Array1OfPnt2d
    from OCP.TColStd import TColStd_Array1OfInteger, TColStd_Array1OfReal

    pole_array = TColgp_Array1OfPnt2d(1, len(poles))
    for i, (x, y) in enumerate(poles, 1):
        pole_array.SetValue(i, gp_Pnt2d(float(x), float(y)))
    knot_array = TColStd_Array1OfReal(1, len(knots))
    mult_array = TColStd_Array1OfInteger(1, len(mults))
    for i, (k, m) in enumerate(zip(knots, mults), 1):
        knot_array.SetValue(i, float(k))
        mult_array.SetValue(i, int(m))
    return Geom2d_BSplineCurve(pole_array, knot_array, mult_array, int(degree), bool(periodic))


def sample(curve, spans: int) -> list[tuple[float, float]]:
    """Points along a ``Geom2d`` curve, ends included."""
    u0, u1 = curve.FirstParameter(), curve.LastParameter()
    n = max(16, SAMPLES_PER_SPAN * max(1, spans))
    out = []
    for i in range(n + 1):
        p = curve.Value(u0 + (u1 - u0) * i / n)
        out.append((p.X(), p.Y()))
    return out


def flat_knots(knots, mults) -> list[float]:
    out: list[float] = []
    for k, m in zip(knots, mults):
        out += [float(k)] * int(m)
    return out
