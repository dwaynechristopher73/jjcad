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

import functools
import math
from dataclasses import dataclass

from jjcad.core.errors import is_kernel_failure

SAMPLES_PER_SPAN = 12
MAX_DEGREE = 25  # OCCT's own most (``BSplCLib::MaxDegree``)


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


def periodic_tangent(points: list[tuple[float, float]]) -> tuple[float, float]:
    """The first derivative at ``points[0]`` of the cubic through ``points`` (three or more) that closes on itself smooth
    all the way round, in chord-length parameters. OCCT's periodic interpolation estimates this one tangent from the
    neighbours and the rest of the curve pays for it (N12: a radius of 0.04 mm at the last of four fit points); given
    this one it returns that curve.

    The second derivatives are equal at every fit point, the seam among them: row ``i`` of their equations holds three
    terms, the fit point's own and its two neighbours', the first row's and the last's going round the seam. That is a
    tridiagonal system with two corner entries, solved here in a time and a memory that grow with the count of points
    (item E15; S345 (1)): the corners are taken out as a rank-one correction (Sherman and Morrison's formula) and the
    tridiagonal rest solved by Thomas's two sweeps, once forward for all three right-hand sides. The system written out
    whole and solved directly took the square of the count in memory and its cube in time (20,000 fit points of a closed
    spline in a DXF file: 3.2 GB)."""
    n = len(points)
    steps = [math.dist(points[i], points[(i + 1) % n]) for i in range(n)]
    slopes = [((points[(i + 1) % n][0] - points[i][0]) / steps[i], (points[(i + 1) % n][1] - points[i][1]) / steps[i]) for i in range(n)]
    diagonal = [2.0 * (steps[i - 1] + steps[i]) for i in range(n)]  # below it ``steps[i - 1]``, above it ``steps[i]``
    seam = steps[n - 1]  # the two corners: row 0's term in the last column and the last row's in column 0
    gamma = -diagonal[0]
    diagonal[0] -= gamma
    diagonal[n - 1] -= seam * seam / gamma
    corner = [0.0] * n
    corner[0], corner[n - 1] = gamma, seam
    columns = [[6.0 * (slopes[i][0] - slopes[i - 1][0]) for i in range(n)], [6.0 * (slopes[i][1] - slopes[i - 1][1]) for i in range(n)], corner]
    pivots = [diagonal[0]] + [0.0] * (n - 1)
    for i in range(1, n):  # forward: each row less its share of the row above
        ratio = steps[i - 1] / pivots[i - 1]
        pivots[i] = diagonal[i] - ratio * steps[i - 1]
        for column in columns:
            column[i] -= ratio * column[i - 1]
    for column in columns:  # and back
        column[n - 1] /= pivots[n - 1]
        for i in range(n - 2, -1, -1):
            column[i] = (column[i] - steps[i] * column[i + 1]) / pivots[i]
    x, y, z = columns
    scale = 1.0 + z[0] + seam * z[n - 1] / gamma
    tangent = []
    for axis, column in enumerate((x, y)):
        factor = (column[0] + seam * column[n - 1] / gamma) / scale
        first, second = column[0] - factor * z[0], column[1] - factor * z[1]  # the second derivatives at the first two fit points
        tangent.append(slopes[0][axis] - steps[0] * (2.0 * first + second) / 6.0)
    return (tangent[0], tangent[1])


def interpolate(points: list[tuple[float, float]], closed: bool = False, start_tangent: tuple[float, float] | None = None,
                end_tangent: tuple[float, float] | None = None) -> Interpolation:
    """The interpolating B-spline through ``points`` (two or more, no two
    consecutive ones together); closed makes a periodic curve, smooth at
    every fit point (``periodic_tangent``). An open curve may be given the
    direction it leaves its first point and arrives
    at its last (OCCT scales each to the chord): a spline started on a
    line's end, or one rebuilt with its end handles kept."""
    from OCP.Geom2dAPI import Geom2dAPI_Interpolate
    from OCP.gp import gp_Pnt2d, gp_Vec2d
    from OCP.TColgp import TColgp_Array1OfVec2d, TColgp_HArray1OfPnt2d
    from OCP.TColStd import TColStd_HArray1OfBoolean

    if len(points) < 2:
        raise ValueError("A spline needs at least two fit points")
    for a, b in zip(points, [*points[1:], *points[:1]] if closed else points[1:]):  # a closed curve's last point has the first after it
        if math.dist(a, b) < 1e-9:
            raise ValueError("Two fit points of a spline are on top of each other")
    arr = TColgp_HArray1OfPnt2d(1, len(points))
    for i, (x, y) in enumerate(points, 1):
        arr.SetValue(i, gp_Pnt2d(float(x), float(y)))
    interp = Geom2dAPI_Interpolate(arr, bool(closed), 1e-9)
    tangents = [(1, start_tangent), (len(points), end_tangent)]
    seam = periodic_tangent(list(points)) if closed and len(points) >= 3 else None
    if seam is not None and math.hypot(*seam) > 1e-6:  # points in a line or retraced stop dead at the seam: Load refuses that, OCCT's own estimate stands
        vecs = TColgp_Array1OfVec2d(1, len(points))
        flags = TColStd_HArray1OfBoolean(1, len(points))
        for i in range(1, len(points) + 1):
            vecs.SetValue(i, gp_Vec2d(1.0, 0.0))
            flags.SetValue(i, False)
        vecs.SetValue(1, gp_Vec2d(*seam))
        flags.SetValue(1, True)
        interp.Load(vecs, flags, False)  # not scaled: this is the derivative itself
    if not closed and any(t is not None and math.hypot(*t) > 1e-12 for _i, t in tangents):
        vecs = TColgp_Array1OfVec2d(1, len(points))
        flags = TColStd_HArray1OfBoolean(1, len(points))
        for i in range(1, len(points) + 1):
            vecs.SetValue(i, gp_Vec2d(1.0, 0.0))
            flags.SetValue(i, False)
        for i, t in tangents:
            if t is not None and math.hypot(*t) > 1e-12:
                vecs.SetValue(i, gp_Vec2d(float(t[0]), float(t[1])))
                flags.SetValue(i, True)
        interp.Load(vecs, flags, True)
    try:
        interp.Perform()
        done = interp.IsDone()
    except Exception as exc:  # item E23: fit points far beyond any size the kernel fits a curve through (1e50 mm)
        if not is_kernel_failure(exc):
            raise
        done = False
    if not done:
        raise ValueError("The spline cannot be fitted through these points")
    curve = interp.Curve()
    return Interpolation(
        params=chord_parameters(list(points), closed),
        knots=[curve.Knot(i) for i in range(1, curve.NbKnots() + 1)],
        mults=[curve.Multiplicity(i) for i in range(1, curve.NbKnots() + 1)],
        poles=[(curve.Pole(i).X(), curve.Pole(i).Y()) for i in range(1, curve.NbPoles() + 1)],
        degree=curve.Degree(),
        periodic=curve.IsPeriodic(),
    )


def is_whole(value) -> bool:
    """A whole number, written as one or as a decimal with nothing after its point; a flag is none."""
    return not isinstance(value, bool) and (isinstance(value, int) or (isinstance(value, float) and value.is_integer()))


def shown(value) -> str:
    """A stored value as a sentence quotes it: a damaged file's number can run to any length."""
    text = repr(value)
    return text if len(text) <= 40 else f"{text[:40]}..."


def misfit(knots, mults, poles: int, degree, closed: bool, params=None, fit: int | None = None) -> str:
    """Why a stored spline's numbers do not make a curve, in words that follow "its curve is damaged:"; "" when they do
    (item E29 (a)). ``poles`` counts its control points; ``params`` and ``fit`` are a fit-point spline's parameters and
    the count of its fit points, None for a control-point curve.

    PlaneGCS checks none of this and reads its arrays by it (``ConstraintPointOnBSpline``, ``BSpline::splineValue``): a
    file whose spline had five multiplicities for four knots ended the app as it opened. With what is asked here every
    place it reads is inside them: a span's first pole is the sum of the multiplicities up to it, so the control points
    must be as many as the knots say, and at a closed curve's last knot it looks for a span after the last one, so no fit
    point's parameter may stand there (a free point's has a lap to spare: the backend's ``_twice_round``). OCCT asks the same of its own curves but for the parameters, which are JJ CAD's."""
    if not is_whole(degree) or not 1 <= degree <= MAX_DEGREE:
        return f"its degree is {shown(degree)}, where a curve takes a whole number from 1 to {MAX_DEGREE}"
    degree, count = int(degree), len(knots)
    if count < 2:
        return f"it has {count} knot{'' if count == 1 else 's'}, where a curve takes two at least"
    still = next((i for i in range(1, count) if not knots[i] > knots[i - 1]), None)
    if still is not None:
        return f"its knot {still + 1} ({shown(knots[still])}) is not greater than the one before it ({shown(knots[still - 1])})"
    if len(mults) != count:
        return f"it has {len(mults)} multiplicities for its {count} knots"
    bad = next((i for i, m in enumerate(mults) if not is_whole(m) or m < 1 or (0 < i < count - 1 and m > degree)), None)
    if bad is not None:
        most = f"a whole number from 1 to {degree}" if 0 < bad < count - 1 else "a whole number of 1 or more"
        return f"its knot {bad + 1} has the multiplicity {shown(mults[bad])}, where it takes {most}"
    first, last, total = int(mults[0]), int(mults[-1]), sum(int(m) for m in mults)
    if closed:
        if first != last or first > degree:
            return f"its first and last knots have the multiplicities {shown(first)} and {shown(last)}, where a closed curve takes one number at both, from 1 to {degree}"
        wanted, least = total - last, degree + 1 - first
    else:
        ends = (degree + 1, 1) if degree == 1 else (degree + 1,)  # Insert DXF stored a curve of degree 1 whose ends have 1 (``clamp_ends``)
        for name, m in (("first", first), ("last", last)):
            if m not in ends:
                return f"its {name} knot has the multiplicity {shown(m)}, where an open curve of degree {degree} takes {' or '.join(str(e) for e in ends)}"
        wanted, least = total - degree - 1, degree + 1
    if poles != wanted:
        return f"it has {poles} control points, where its knots take {shown(wanted)}"
    if poles < least:
        return f"it has {poles} control point{'' if poles == 1 else 's'}, where a curve of degree {degree} with these knots takes {least} at least"
    if fit is None:
        return ""
    params = params if params is not None else []
    if fit < 2:
        return f"it has {fit} fit point{'' if fit == 1 else 's'}, where it takes two at least"
    if len(params) != fit:
        return f"it has {len(params)} parameters for its {fit} fit points"
    for i, u in enumerate(params):
        near = 1e-9 * max(1.0, abs(u))  # ``knot_index``'s rounding: the parameters are Python's sums and the knots OCCT's
        if not (knots[0] - near <= u and (u < knots[-1] if closed else u <= knots[-1] + near)):
            return f"the parameter of its fit point {i + 1} ({shown(u)}) is not within its knots, from {shown(knots[0])} to {shown(knots[-1])}"
    return ""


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


def end_tangents(poles: list[tuple[float, float]]) -> tuple[tuple[float, float], tuple[float, float]]:
    """The directions an open clamped spline leaves its start and arrives at its end (its end handles)."""
    (x0, y0), (x1, y1) = poles[0], poles[1]
    (xa, ya), (xb, yb) = poles[-2], poles[-1]
    return (x1 - x0, y1 - y0), (xb - xa, yb - ya)


def extra_knots(params: list[float], knots: list[float]) -> tuple[bool, bool]:
    """Whether the first and the last span carry a knot beyond the fit
    points' parameters: an activated curvature handle at that end (the
    interpolation's knots are exactly the parameters)."""
    inner = [k for k in knots if not any(abs(k - u) <= 1e-9 * max(1.0, abs(u)) for u in params)]
    if len(params) < 2:
        return (False, False)
    first = any(params[0] < k < params[1] for k in inner)
    last = any(params[-2] < k < params[-1] for k in inner)
    return (first, last)


def insert_end_knot(poles, knots, mults, degree: int, params: list[float], at_start: bool):
    """The same curve with one more knot in its first (or last) span, so the
    end's curvature has a pole of its own (a curvature handle, reference
    5.8): the shape is unchanged, the poles one more."""
    curve = curve2d(poles, knots, mults, degree, False)
    u = (params[0] + params[1]) / 2.0 if at_start else (params[-2] + params[-1]) / 2.0
    curve.InsertKnot(float(u), 1, 1e-9)
    return (
        [(curve.Pole(i).X(), curve.Pole(i).Y()) for i in range(1, curve.NbPoles() + 1)],
        [curve.Knot(i) for i in range(1, curve.NbKnots() + 1)],
        [curve.Multiplicity(i) for i in range(1, curve.NbKnots() + 1)],
    )


def knot_index(knots, u: float) -> int | None:
    """The index of the knot at parameter ``u`` (a fit point's), or None."""
    return next((i for i, k in enumerate(knots) if abs(k - u) <= 1e-9 * max(1.0, abs(u))), None)


@functools.lru_cache(maxsize=256)
def _tangent_knot(poles: tuple, knots: tuple, mults: tuple, degree: int, periodic: bool, u: float):
    curve = curve2d(poles, knots, mults, degree, periodic)
    i = knot_index(knots, u)
    if i is None:
        raise ValueError(f"no knot at the fit point's parameter {u}")
    if mults[i] < degree - 1:
        curve.InsertKnot(float(knots[i]), degree - 1, 1e-9)  # raised to (not by) degree - 1: OCCT's Add is False
    from OCP.gp import gp_Pnt2d

    at = curve.Value(float(u))
    pair = []
    for j in range(1, curve.NbPoles() + 1):  # the poles the point depends on: moving any other leaves it where it is
        moved = curve.Copy()
        p = moved.Pole(j)
        moved.SetPole(j, gp_Pnt2d(p.X() + 1.0, p.Y()))
        if moved.Value(float(u)).Distance(at) > 1e-9:
            pair.append(j - 1)
    return (
        tuple((curve.Pole(j).X(), curve.Pole(j).Y()) for j in range(1, curve.NbPoles() + 1)),
        tuple(curve.Knot(j) for j in range(1, curve.NbKnots() + 1)),
        tuple(curve.Multiplicity(j) for j in range(1, curve.NbKnots() + 1)),
        tuple(pair),
    )


def tangent_knot(poles, knots, mults, degree: int, periodic: bool, u: float):
    """The same curve with the knot at ``u`` (a fit point's parameter)
    raised to multiplicity ``degree - 1``, so the curve is C1 there and the
    point depends on two poles only, the segment between them its tangent
    handle (reference 5.8; departures 25 and 31): ``(poles, knots, mults,
    (j, k))``. The shape is unchanged (session 3c spike: 1.4e-14 mm); a
    knot already that high (a closed spline's first fit point) is kept."""
    out = _tangent_knot(tuple(map(tuple, poles)), tuple(knots), tuple(mults), int(degree), bool(periodic), float(u))
    poles2, knots2, mults2, pair = out
    if len(pair) != 2:
        raise ValueError(f"the fit point at {u} depends on {len(pair)} poles, not two")
    return [tuple(p) for p in poles2], list(knots2), list(mults2), pair


def curvature_end_factor(knots, mults, at_start: bool) -> float:
    """``c`` in a clamped cubic's end curvature ``c * h / a**2`` (spike E):
    ``a`` the distance from the end pole to the next, ``h`` the third pole's
    distance from the end tangent."""
    f = flat_knots(knots, mults)
    if at_start:
        return (2.0 / 3.0) * (f[4] - f[1]) / (f[5] - f[2])
    m = len(f)
    return (2.0 / 3.0) * (f[m - 2] - f[m - 5]) / (f[m - 3] - f[m - 6])


def curvature(curve, u: float) -> tuple[tuple[float, float], tuple[float, float], float]:
    """The point, the unit normal (to the left of the direction of travel)
    and the signed curvature (positive turning left) at parameter ``u``."""
    from OCP.Geom2dLProp import Geom2dLProp_CLProps2d

    props = Geom2dLProp_CLProps2d(curve, float(u), 2, 1e-9)
    p = props.Value()
    d1, d2 = props.D1(), props.D2()
    speed = math.hypot(d1.X(), d1.Y())
    if speed < 1e-12:
        return (p.X(), p.Y()), (0.0, 0.0), 0.0
    k = (d1.X() * d2.Y() - d1.Y() * d2.X()) / speed ** 3
    return (p.X(), p.Y()), (-d1.Y() / speed, d1.X() / speed), k


COMB_DENSITY_RANGE = (2, 100)  # Setup Curvature Display's Density, the teeth along the curve (Autodesk: "Range: 2-100"; N17)
COMB_SCALE_RANGE = (0.1, 10.0)  # its Scale, times the comb's longest tooth (no Autodesk range; Confirm row U99)


def comb(curve, spans: int, teeth_per_span: int = 8, teeth: int | None = None) -> list[tuple[tuple[float, float], tuple[float, float], float]]:
    """The curvature comb's teeth along ``curve``: (point, unit normal, signed curvature). ``teeth``, the Density set in
    Setup Curvature Display (N17), counts them; without it, ``teeth_per_span`` a span and at least 17, as before N17."""
    u0, u1 = curve.FirstParameter(), curve.LastParameter()
    n = max(1, int(teeth) - 1) if teeth is not None else max(16, teeth_per_span * max(1, spans))
    return [curvature(curve, u0 + (u1 - u0) * i / n) for i in range(n + 1)]


def comb_teeth_count(spans: int, teeth_per_span: int = 8) -> int:
    """The Density Setup Curvature Display shows for a comb not yet set: the teeth ``comb`` draws by default, within the
    Density's range."""
    return min(COMB_DENSITY_RANGE[1], max(16, teeth_per_span * max(1, spans)) + 1)
