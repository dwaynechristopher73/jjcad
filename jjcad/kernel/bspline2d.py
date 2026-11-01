"""A 2D B-spline from another program's knots and weights, in the form the sketch's control-point B-spline takes
(Phase 2 chunk 6 item X3; no Qt, no ``core`` imports).

The sketch's B-spline (``core.sketch.model.BSpline``) is clamped, so its first and last poles are its ends, and has
no weights. A DXF's spline may be neither: ``clamped`` builds OCCT's curve from the file's flat knot vector and poles
(weights too) and gives back poles, knots and multiplicities of the same curve, clamped at its domain's ends by
``Segment`` (exact: the scratch spike's largest gap 5.0e-16) and, when the weights differ, approximated by a
non-rational curve within ``tolerance`` (``Geom2dConvert_ApproxCurve``: a quarter circle came within 5.9e-7 at 1e-6).
"""

from __future__ import annotations

from typing import NamedTuple


class Clamped(NamedTuple):
    poles: list[tuple[float, float]]
    knots: list[float]
    mults: list[int]
    degree: int
    approximated: bool  # a rational curve replaced by a non-rational one within the tolerance
    error: float  # the approximation's largest error as OCCT reports it; 0.0 when exact


def _distinct(flat: list[float]) -> tuple[list[float], list[int]]:
    knots: list[float] = []
    mults: list[int] = []
    for k in flat:
        if knots and abs(k - knots[-1]) < 1e-12:
            mults[-1] += 1
        elif knots and k < knots[-1]:
            raise ValueError("the knots go backwards")
        else:
            knots.append(k)
            mults.append(1)
    return knots, mults


def clamped(poles: list[tuple[float, float]], flat_knots: list[float], degree: int, weights: list[float] | None, tolerance: float) -> Clamped:
    """The curve of ``poles`` on ``flat_knots`` (``len(poles) + degree + 1`` of them) as a clamped non-rational
    B-spline; ``ValueError`` in words for a curve OCCT refuses or cannot approximate."""
    from OCP.Geom2d import Geom2d_BSplineCurve
    from OCP.Geom2dConvert import Geom2dConvert_ApproxCurve
    from OCP.GeomAbs import GeomAbs_C2
    from OCP.gp import gp_Pnt2d
    from OCP.TColgp import TColgp_Array1OfPnt2d
    from OCP.TColStd import TColStd_Array1OfInteger, TColStd_Array1OfReal

    if len(flat_knots) != len(poles) + degree + 1:
        raise ValueError(f"{len(flat_knots)} knots for {len(poles)} control points of degree {degree}")
    knots, mults = _distinct(flat_knots)
    rational = bool(weights) and len(weights or ()) == len(poles) and max(weights or [1.0]) - min(weights or [1.0]) > 1e-12
    pole_array = TColgp_Array1OfPnt2d(1, len(poles))
    for i, (x, y) in enumerate(poles, 1):
        pole_array.SetValue(i, gp_Pnt2d(float(x), float(y)))
    knot_array = TColStd_Array1OfReal(1, len(knots))
    mult_array = TColStd_Array1OfInteger(1, len(knots))
    for i, (k, m) in enumerate(zip(knots, mults), 1):
        knot_array.SetValue(i, k)
        mult_array.SetValue(i, m)
    try:
        if rational:
            weight_array = TColStd_Array1OfReal(1, len(poles))
            for i, w in enumerate(weights or (), 1):
                weight_array.SetValue(i, float(w))
            curve = Geom2d_BSplineCurve(pole_array, weight_array, knot_array, mult_array, degree)
        else:
            curve = Geom2d_BSplineCurve(pole_array, knot_array, mult_array, degree)
    except Exception as exc:  # noqa: BLE001 - OCCT's Standard_ConstructionError: a knot vector it refuses
        raise ValueError(f"OCCT refused the spline: {exc}") from None
    error = 0.0
    try:  # OCCT's Standard_Failure from either step is a spline that cannot be read, said in words
        first, last = curve.FirstParameter(), curve.LastParameter()
        if curve.Value(first).Distance(curve.Pole(1)) > 1e-12 or curve.Value(last).Distance(curve.Pole(curve.NbPoles())) > 1e-12:
            curve.Segment(first, last)  # clamped at the domain's ends: the same curve
        if rational:
            approx = Geom2dConvert_ApproxCurve(curve, tolerance, GeomAbs_C2, 200, 9)
            if not approx.HasResult():
                raise ValueError("a rational spline could not be approximated")
            curve, error = approx.Curve(), approx.MaxError()
    except ValueError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"OCCT could not clamp or approximate the spline: {exc}") from None
    return Clamped(
        poles=[(curve.Pole(i).X(), curve.Pole(i).Y()) for i in range(1, curve.NbPoles() + 1)],
        knots=[curve.Knot(i) for i in range(1, curve.NbKnots() + 1)],
        mults=[curve.Multiplicity(i) for i in range(1, curve.NbKnots() + 1)],
        degree=curve.Degree(),
        approximated=rational,
        error=error,
    )
