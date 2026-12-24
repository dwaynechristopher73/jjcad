"""A 2D B-spline from another program's knots and weights, in the form the sketch's control-point B-spline takes
(Phase 2 chunk 6 item X3), and a sketch curve in the forms another program's file takes (item X5; no Qt, no ``core``
imports).

The sketch's B-spline (``core.sketch.model.BSpline``) is clamped, so its first and last poles are its ends, and has
no weights. A DXF's spline may be neither: ``clamped`` builds OCCT's curve from the file's flat knot vector and poles
(weights too) and gives back poles, knots and multiplicities of the same curve, clamped at its domain's ends by
``Segment`` (exact: the scratch spike's largest gap 5.0e-16) and, when the weights differ, approximated by a
non-rational curve within ``tolerance`` (``Geom2dConvert_ApproxCurve``: a quarter circle came within 5.9e-7 at 1e-6),
or within what a double can tell at the curve's own size where that is more (``REACH_ULPS``; Phase 2.5 item E15).

The other way (X5's DXF writer): ``control_form`` gives any ``Geom2d`` curve (a fit-point spline, a periodic closed
one, a letter's trimmed Bezier) as a clamped B-spline with its flat knot vector and weights; a periodic curve made
non-periodic is not clamped (a closed fit spline's ends 6.05 mm from its first pole, measured 2026-11-01), so it is
segmented too. ``polyline_within`` gives the points of a polyline within ``tolerance`` of the curve: OCCT's deflection
samplers alone came 2 to 3 percent over it (an open spline at 0.1: 0.1024 by ``GCPnts_QuasiUniformDeflection``, a
closed one 0.1015 by ``GCPnts_UniformDeflection``), so the polyline is measured and refined until it holds, with a
5 percent margin for the curve between the measured points (X5's review, note 4).

For X8's SVG writer, ``bezier_spans`` gives any ``Geom2d`` curve as Bezier spans of degree 3 or less (OCCT's
``Geom2dConvert_BSplineCurveToBezierCurve``): exact for a non-rational curve of degree 3 or less, every curve a sketch
draws; a rational one or one of a higher degree is first approximated by a cubic within the tolerance asked.
"""

from __future__ import annotations

import math
from typing import Any, NamedTuple

from jjcad.core.errors import coded, is_kernel_failure


# An approximation is never asked for finer than this many units in the last place of the curve's largest coordinate
# (item E15; S345 (2)): a tolerance below what a double holds at the curve's size cannot be met, and OCCT then runs to
# its limit of 200 spans and gives back a curve far off (a quarter circle of radius 1e9 asked for 3.9e-8: 1,405 poles,
# 2.65 off, in 3.6 ms; at 4 units in the last place it just converges, 508 poles; at 16, 99 poles in 0.3 ms, measured
# 2026-12-14).
REACH_ULPS = 16
# A rational curve one of whose weights is more than this many times another is refused, not drawn (item E15;
# item-check's round on session PP72's fix): OCCT's approximation of such a curve is not the curve. Measured on a
# quarter circle's middle weight, 2026-12-14: at a million times, 271 poles within the tolerance; at 1e12, 371 poles
# 23,700,000 off; at 1e30 and beyond, a straight line and an error of nothing. No drawing holds such weights (a
# conic's lie within a few times of each other).
WEIGHTS_APART_MOST = 1e6


def weighted(weights: list[float] | None, poles: int) -> bool:
    """Whether ``weights`` make a curve of ``poles`` control points rational: one for each pole, and not all the same."""
    if not weights or len(weights) != poles:
        return False
    if not all(math.isfinite(w) for w in weights):
        return True  # a weight that is no number: rational, for ``clamped`` to refuse, never drawn as if it had no weights
    largest = max(abs(w) for w in weights)
    return max(weights) - min(weights) > 1e-12 * largest  # by their size: weights all scaled small are as rational as any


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


def clamp_ends(knots: list[float], mults: list[int], degree: int) -> tuple[list[float], list[int]]:
    """An open curve's knots with an outermost one past an end that is clamped already taken in: the same curve, its ends'
    multiplicities ``degree + 1``. The first and the last of a curve's flat knots never bear on it, so a drawing may hold
    any there (0, 0, 0, 0, 5, 5, 5, 5.1 for a cubic that ends at 5), and OCCT keeps them as a knot of their own. PlaneGCS
    finds a point's span by counting from the first knot, so on such a curve it read another span, and past its arrays
    from degree 2 on (item E29 (a))."""
    knots, mults = list(knots), list(mults)
    if len(mults) == len(knots) > 2 and mults[0] == 1 and mults[1] == degree:
        del knots[0], mults[0]
        mults[0] = degree + 1
    if len(mults) == len(knots) > 2 and mults[-1] == 1 and mults[-2] == degree:
        del knots[-1], mults[-1]
        mults[-1] = degree + 1
    return knots, mults


def _finite(poles: list[tuple[float, float]], knots: list[float]) -> bool:
    """Every number a number: with one that is not, OCCT's ``Segment`` wrote past its memory and ended the process (item
    E29: a drawing the deep fuzz step made, a control point of ``nan``)."""
    return all(math.isfinite(k) for k in knots) and all(math.isfinite(c) for pole in poles for c in pole)


def clamp(poles: list[tuple[float, float]], knots: list[float], mults: list[int], degree: int) -> tuple[list[tuple[float, float]], list[float], list[int]]:
    """An open curve's control points, knots and multiplicities clamped at its two ends, the same curve: ``clamp_ends``,
    and for ends still not clamped OCCT's ``Segment`` over the curve's own domain. By the knots, never by where the curve
    starts: on even knots, with its end points repeated, a curve starts on its first point and is not clamped (item E29's
    check). Numbers that make no curve come back as they are, for ``splines.misfit`` to name."""
    knots, mults = clamp_ends(knots, mults, degree)
    if len(knots) != len(mults) or len(knots) < 2 or len(poles) < 2 or degree < 1 or (mults[0] == degree + 1 and mults[-1] == degree + 1):
        return poles, knots, mults
    if not _finite(poles, knots):
        return poles, knots, mults  # never OCCT's to clamp: the check names the number
    from OCP.Geom2d import Geom2d_BSplineCurve
    from OCP.gp import gp_Pnt2d
    from OCP.TColgp import TColgp_Array1OfPnt2d
    from OCP.TColStd import TColStd_Array1OfInteger, TColStd_Array1OfReal

    points, places, counts = TColgp_Array1OfPnt2d(1, len(poles)), TColStd_Array1OfReal(1, len(knots)), TColStd_Array1OfInteger(1, len(mults))
    try:
        for i, (x, y) in enumerate(poles, 1):
            points.SetValue(i, gp_Pnt2d(float(x), float(y)))
        for i, (k, m) in enumerate(zip(knots, mults), 1):
            places.SetValue(i, float(k))
            counts.SetValue(i, int(m))
        curve = Geom2d_BSplineCurve(points, places, counts, degree)
        curve.Segment(curve.FirstParameter(), curve.LastParameter())
    except Exception as exc:  # OCCT's refusal of what makes no curve, or a number it cannot be given
        if not (is_kernel_failure(exc) or isinstance(exc, (TypeError, ValueError, OverflowError))):
            raise
        return poles, knots, mults
    ends = range(1, curve.NbKnots() + 1)
    knots, mults = clamp_ends([curve.Knot(i) for i in ends], [curve.Multiplicity(i) for i in ends], degree)
    return [(curve.Pole(i).X(), curve.Pole(i).Y()) for i in range(1, curve.NbPoles() + 1)], knots, mults


def clamped(poles: list[tuple[float, float]], flat_knots: list[float], degree: int, weights: list[float] | None, tolerance: float) -> Clamped:
    """The curve of ``poles`` on ``flat_knots`` (``len(poles) + degree + 1`` of them) as a clamped non-rational
    B-spline; ``ValueError`` in words for a curve OCCT refuses or cannot approximate. A rational curve is approximated
    within ``tolerance``, or within ``REACH_ULPS`` units in the last place of its largest coordinate where that is more."""
    from OCP.Geom2d import Geom2d_BSplineCurve
    from OCP.Geom2dConvert import Geom2dConvert_ApproxCurve
    from OCP.GeomAbs import GeomAbs_C2
    from OCP.gp import gp_Pnt2d
    from OCP.TColgp import TColgp_Array1OfPnt2d
    from OCP.TColStd import TColStd_Array1OfInteger, TColStd_Array1OfReal

    if len(flat_knots) != len(poles) + degree + 1:
        raise ValueError(f"{len(flat_knots)} knots for {len(poles)} control points of degree {degree}")
    knots, mults = _distinct(flat_knots)
    rational = weighted(weights, len(poles))
    sizes = [abs(w) for w in weights or ()] if rational else []
    if rational and (not all(math.isfinite(size) for size in sizes) or max(sizes) > WEIGHTS_APART_MOST * min(sizes)):  # a weight that is no number among them
        raise coded(ValueError("one of its weights is more than a million times another, past what JJ CAD draws"), "import.file.invalid", detail="weights past drawing")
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
        off = curve.Value(first).Distance(curve.Pole(1)) > 1e-12 or curve.Value(last).Distance(curve.Pole(curve.NbPoles())) > 1e-12
        if off and _finite(poles, flat_knots):
            curve.Segment(first, last)  # clamped at the domain's ends: the same curve
        if rational:
            reach = REACH_ULPS * math.ulp(max(abs(c) for pole in poles for c in pole))
            approx = Geom2dConvert_ApproxCurve(curve, max(tolerance, reach), GeomAbs_C2, 200, 9)
            if not approx.HasResult():
                raise ValueError("a rational spline could not be approximated")
            curve, error = approx.Curve(), approx.MaxError()
    except ValueError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"OCCT could not clamp or approximate the spline: {exc}") from None
    numbers = range(1, curve.NbKnots() + 1)
    points = [(curve.Pole(i).X(), curve.Pole(i).Y()) for i in range(1, curve.NbPoles() + 1)]
    points, knots, mults = clamp(points, [curve.Knot(i) for i in numbers], [curve.Multiplicity(i) for i in numbers], curve.Degree())
    return Clamped(
        poles=points,
        knots=knots,
        mults=mults,
        degree=curve.Degree(),
        approximated=rational,
        error=error,
    )


class ControlForm(NamedTuple):
    poles: list[tuple[float, float]]
    flat_knots: list[float]  # len(poles) + degree + 1 of them, the ends repeated degree + 1 times
    degree: int
    weights: list[float] | None  # None for a non-rational curve


def is_straight(curve: Any) -> bool:
    """True for a ``Geom2d`` line, trimmed or not (a letter's straight piece)."""
    from OCP.Geom2d import Geom2d_Line, Geom2d_TrimmedCurve

    basis = curve.BasisCurve() if isinstance(curve, Geom2d_TrimmedCurve) else curve
    return isinstance(basis, Geom2d_Line)


def ends(curve: Any) -> tuple[tuple[float, float], tuple[float, float]]:
    first, last = curve.Value(curve.FirstParameter()), curve.Value(curve.LastParameter())
    return (first.X(), first.Y()), (last.X(), last.Y())


def control_form(curve: Any) -> ControlForm:
    """``curve`` (any bounded ``Geom2d`` curve) as a clamped B-spline: the same curve, its poles first and last at its
    ends. ``ValueError`` in words for a curve OCCT cannot convert."""
    from OCP.Geom2dConvert import Geom2dConvert

    try:
        spline = Geom2dConvert.CurveToBSplineCurve_s(curve)
        if spline.IsPeriodic():
            spline = spline.Copy()
            spline.SetNotPeriodic()
        first, last = spline.FirstParameter(), spline.LastParameter()
        if spline.Value(first).Distance(spline.Pole(1)) > 1e-12 or spline.Value(last).Distance(spline.Pole(spline.NbPoles())) > 1e-12:
            spline = spline.Copy()
            spline.Segment(first, last)  # clamped at the domain's ends: the same curve
    except Exception as exc:  # noqa: BLE001 - OCCT's Standard_Failure
        raise coded(ValueError("its curve could not be turned into a spline"), "export.curve.unwritable", detail=f"{type(exc).__name__}: {exc}") from None
    flat: list[float] = []
    for i in range(1, spline.NbKnots() + 1):
        flat += [spline.Knot(i)] * spline.Multiplicity(i)
    weights = [spline.Weight(i) for i in range(1, spline.NbPoles() + 1)] if spline.IsRational() else None
    return ControlForm([(spline.Pole(i).X(), spline.Pole(i).Y()) for i in range(1, spline.NbPoles() + 1)], flat, spline.Degree(), weights)


def _chord_gap(curve: Any, t0: float, t1: float, a: tuple[float, float], b: tuple[float, float], probes: int = 16) -> float:
    """The largest distance from the curve between ``t0`` and ``t1`` to the chord ``a``-``b``, at ``probes`` points."""
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    length2 = dx * dx + dy * dy
    worst = 0.0
    for k in range(1, probes):
        p = curve.Value(t0 + (t1 - t0) * k / probes)
        px, py = p.X() - ax, p.Y() - ay
        u = min(1.0, max(0.0, (px * dx + py * dy) / length2)) if length2 > 0.0 else 0.0
        worst = max(worst, math.hypot(px - u * dx, py - u * dy))
    return worst


def polyline_within(curve: Any, tolerance: float) -> list[tuple[float, float]]:
    """The points of a polyline along ``curve`` (any bounded ``Geom2d`` curve), its ends the curve's, each chord
    within ``tolerance`` of the curve: OCCT's deflection sampling, then any chord found further off split in two until
    every one holds (the module's note)."""
    from OCP.GCPnts import GCPnts_QuasiUniformDeflection
    from OCP.Geom2dAdaptor import Geom2dAdaptor_Curve

    sampler = GCPnts_QuasiUniformDeflection(Geom2dAdaptor_Curve(curve), tolerance)
    if not sampler.IsDone() or sampler.NbPoints() < 2:
        params = [curve.FirstParameter() + (curve.LastParameter() - curve.FirstParameter()) * k / 64 for k in range(65)]
    else:
        params = [sampler.Parameter(i) for i in range(1, sampler.NbPoints() + 1)]
    points: list[tuple[float, float]] = []
    limit = 0.95 * tolerance  # the probes see 16 points a chord: a margin for the curve between them
    stack = [(params[i], params[i + 1]) for i in range(len(params) - 1)][::-1]
    while stack:
        t0, t1 = stack.pop()
        a, b = curve.Value(t0), curve.Value(t1)
        pa, pb = (a.X(), a.Y()), (b.X(), b.Y())
        if _chord_gap(curve, t0, t1, pa, pb) > limit and t1 - t0 > 1e-12:
            mid = (t0 + t1) / 2
            stack += [(mid, t1), (t0, mid)]
            continue
        if not points:
            points.append(pa)
        points.append(pb)
    return points


def bezier_spans(curve: Any, tolerance: float) -> list[list[tuple[float, float]]]:
    """``curve`` (any bounded ``Geom2d`` curve) as Bezier spans of degree 3 or less, each span its poles in order (X8's
    SVG writer: ``L``, ``Q`` and ``C`` commands): exact for a non-rational curve of degree 3 or less, else a cubic
    approximation within ``tolerance`` (``Geom2dConvert_ApproxCurve``, as ``clamped`` does). ``ValueError`` in words for
    a curve OCCT cannot convert."""
    from OCP.Geom2dConvert import Geom2dConvert, Geom2dConvert_ApproxCurve, Geom2dConvert_BSplineCurveToBezierCurve
    from OCP.GeomAbs import GeomAbs_C1

    try:
        spline = Geom2dConvert.CurveToBSplineCurve_s(curve)
        if spline.IsPeriodic():
            spline = spline.Copy()
            spline.SetNotPeriodic()
        if spline.IsRational() or spline.Degree() > 3:
            # C1: asked for C2 with cubics at most, OCCT gave a degree-5 curve back unchanged (X8's review, finding 4;
            # measured: C1 gave cubics, 64 poles, 8.0e-05 mm at 1e-4)
            approx = Geom2dConvert_ApproxCurve(spline, tolerance, GeomAbs_C1, 200, 3)
            if not approx.HasResult() or approx.MaxError() > tolerance or approx.Curve().Degree() > 3:
                raise ValueError(f"the curve could not be written as Bezier curves within {tolerance} mm")
            spline = approx.Curve()
        spans = Geom2dConvert_BSplineCurveToBezierCurve(spline)
        out = []
        for i in range(1, spans.NbArcs() + 1):
            arc = spans.Arc(i)
            out.append([(arc.Pole(k).X(), arc.Pole(k).Y()) for k in range(1, arc.NbPoles() + 1)])
    except ValueError:
        raise
    except Exception as exc:  # noqa: BLE001 - OCCT's Standard_Failure
        raise coded(ValueError("its curve could not be turned into Bezier curves"), "export.curve.unwritable", detail=f"{type(exc).__name__}: {exc}") from None
    if not out:
        raise ValueError("the curve has no span to write")
    return out
