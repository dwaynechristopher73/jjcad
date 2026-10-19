"""Chunk 4 spike B: fit-point spline solving in PlaneGCS.

Two forms for a Fit Point spline (reference 5.8):

  form 1  the fit points are free solver points and the curve is
          interpolated in core after every solve (OCCT
          ``Geom2dAPI_Interpolate``); the solver never sees the curve, so a
          point cannot be put *on* the spline between fit points;
  form 2  a PlaneGCS cubic B-spline whose poles and knots are the ones
          ``Geom2dAPI_Interpolate`` produces for the fit points, each fit
          point held on the curve by ``point_on_bspline`` at its fixed
          parameter. The interpolating spline has as many poles as fit
          points, so the fit points determine it: dof should be 2N.

For each: dof for 4, 20 and 100 fit points, open and closed (periodic);
an end tangent set by a handle; a line tangent at a shared end (the
press-drag start of 5.8); a point-on-curve coincident mid-curve (Fusion
allows one); the diagnosis of a redundant and of a conflicting pair; solve
plus diagnose time against the ROADMAP's 50 ms; the curve moving when a
fit point is dragged (set, solve, compare with the OCCT interpolation).

Choice rule (plan, chunk 4 item 1): the form that supports a point-on-
curve coincident and stays under 50 ms at 20 points; neither: stop.

Run from the repo root inside .venv::

    python -u tools/spikes/sketch_spline.py
"""

from __future__ import annotations

import math
import os
import statistics
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)

import planegcs  # noqa: E402
from OCP.Geom2dAPI import Geom2dAPI_Interpolate  # noqa: E402
from OCP.gp import gp_Pnt2d  # noqa: E402
from OCP.TColgp import TColgp_HArray1OfPnt2d  # noqa: E402

RUNS = 10


def fit_points(n: int, closed: bool = False) -> list[tuple[float, float]]:
    """A wavy open curve, or a wobbly closed loop."""
    if closed:
        return [((40 + 6 * math.sin(3 * t)) * math.cos(t), (25 + 4 * math.cos(2 * t)) * math.sin(t)) for t in (2 * math.pi * i / n for i in range(n))]
    return [(i * 100.0 / (n - 1), 15.0 * math.sin(i * 6.0 / (n - 1)) + 3.0 * (i % 2)) for i in range(n)]


def occt_interpolate(points: list[tuple[float, float]], closed: bool):
    arr = TColgp_HArray1OfPnt2d(1, len(points))
    for i, (x, y) in enumerate(points, 1):
        arr.SetValue(i, gp_Pnt2d(x, y))
    interp = Geom2dAPI_Interpolate(arr, closed, 1e-9)
    interp.Perform()
    return interp.Curve()


def bspline_data(curve):
    """Poles, weights, distinct knots with multiplicities, degree, periodic, and the parameter of each fit point."""
    poles = [(curve.Pole(i).X(), curve.Pole(i).Y()) for i in range(1, curve.NbPoles() + 1)]
    knots = [curve.Knot(i) for i in range(1, curve.NbKnots() + 1)]
    mults = [curve.Multiplicity(i) for i in range(1, curve.NbKnots() + 1)]
    return poles, knots, mults, curve.Degree(), curve.IsPeriodic()


def chord_parameters(points, closed):
    """Geom2dAPI_Interpolate's own parameterisation: cumulative chord length (checked against the curve below)."""
    params = [0.0]
    pts = points + ([points[0]] if closed else [])
    for a, b in zip(pts, pts[1:]):
        params.append(params[-1] + math.dist(a, b))
    return params


def form2(points, closed=False, extra=None):
    """Build the PlaneGCS system; ``extra(sketch, ids)`` adds test constraints. Returns (sketch, ids, build ms)."""
    t0 = time.perf_counter()
    curve = occt_interpolate(points, closed)
    poles, knots, mults, degree, periodic = bspline_data(curve)
    params = chord_parameters(points, closed)[: len(points)]
    s = planegcs.Sketch()
    pole_ids = [s.add_point(x, y) for x, y in poles]
    weight_ids = [s.add_param(1.0, fixed=True) for _ in poles]
    knot_ids = [s.add_param(k, fixed=True) for k in knots]
    first = curve.Value(curve.FirstParameter())
    last = curve.Value(curve.LastParameter())
    start_id = s.add_point(first.X(), first.Y())
    end_id = s.add_point(last.X(), last.Y())
    bs = s.add_bspline(start_id, end_id, pole_ids, weight_ids, knot_ids, mults, degree, periodic)
    fit_ids = [s.add_point(x, y) for x, y in points]
    tags = []
    for pid, u in zip(fit_ids, params):
        tags.append(s.point_on_bspline(pid, bs, s.add_param(u, fixed=True)))
    if not periodic:
        tags.append(s.coincident(start_id, fit_ids[0]))
        tags.append(s.coincident(end_id, fit_ids[-1]))
    else:  # a closed spline starts and ends on its first fit point
        tags.append(s.coincident(start_id, fit_ids[0]))
        tags.append(s.coincident(end_id, fit_ids[0]))
    ids = {"bs": bs, "fit": fit_ids, "poles": pole_ids, "start": start_id, "end": end_id, "params": params, "curve": curve}
    if extra is not None:
        extra(s, ids)
    return s, ids, 1000 * (time.perf_counter() - t0)


def solve_and_diagnose(s):
    t0 = time.perf_counter()
    status = s.solve()
    t1 = time.perf_counter()
    diag = s.diagnose()
    t2 = time.perf_counter()
    return status, diag, 1000 * (t1 - t0), 1000 * (t2 - t1)


def max_gap(s, ids, points) -> float:
    return max(math.dist(points[i], tuple(s.get_point(pid))[:2]) for i, pid in enumerate(ids["fit"]))


def curve_through(s, ids) -> float:
    """Largest distance from each fit point to the solver's curve, evaluated from the solved poles with OCCT."""
    from OCP.Geom2d import Geom2d_BSplineCurve
    from OCP.TColStd import TColStd_Array1OfInteger, TColStd_Array1OfReal

    info = s.get_bspline(ids["bs"])
    curve = ids["curve"]
    poles = TColgp_HArray1OfPnt2d(1, len(ids["poles"]))
    for i, pid in enumerate(ids["poles"], 1):
        p = s.get_point(pid)
        poles.SetValue(i, gp_Pnt2d(p[0], p[1]))
    knots = TColStd_Array1OfReal(1, curve.NbKnots())
    mults = TColStd_Array1OfInteger(1, curve.NbKnots())
    for i in range(1, curve.NbKnots() + 1):
        knots.SetValue(i, curve.Knot(i))
        mults.SetValue(i, curve.Multiplicity(i))
    rebuilt = Geom2d_BSplineCurve(poles.Array1(), knots, mults, curve.Degree(), curve.IsPeriodic())
    worst = 0.0
    for pid, u in zip(ids["fit"], ids["params"]):
        p = s.get_point(pid)
        v = rebuilt.Value(u)
        worst = max(worst, math.hypot(v.X() - p[0], v.Y() - p[1]))
    del info
    return worst


def form1(points, closed=False):
    """Fit points only in the solver; the curve is interpolated after the solve."""
    t0 = time.perf_counter()
    s = planegcs.Sketch()
    ids = [s.add_point(x, y) for x, y in points]
    s.solve()
    diag = s.diagnose()
    t1 = time.perf_counter()
    occt_interpolate([tuple(s.get_point(i))[:2] for i in ids], closed)
    t2 = time.perf_counter()
    return diag.dof, 1000 * (t1 - t0), 1000 * (t2 - t1)


def main() -> None:
    print("Form 1: fit points as free solver points, curve interpolated in core")
    for n in (4, 20, 100):
        for closed in (False, True):
            dofs, solve_ms, interp_ms = zip(*(form1(fit_points(n, closed), closed) for _ in range(RUNS)))
            print(f"   N={n:3d} {'closed' if closed else 'open  '}: dof {dofs[0]} (2N = {2 * n}); build+solve+diagnose {statistics.median(solve_ms):.2f} ms, interpolation {statistics.median(interp_ms):.3f} ms")
    print("   point-on-curve coincident mid-curve: not expressible (the solver has no curve)")

    print("\nForm 2: PlaneGCS cubic B-spline from Geom2dAPI_Interpolate, fit points by point_on_bspline at fixed parameters")
    for n in (4, 20, 100):
        for closed in (False, True):
            pts = fit_points(n, closed)
            curve = occt_interpolate(pts, closed)
            poles, knots, mults, degree, periodic = bspline_data(curve)
            params = chord_parameters(pts, closed)[: len(pts)]
            param_err = max(math.dist(pts[i], (curve.Value(u).X(), curve.Value(u).Y())) for i, u in enumerate(params))
            builds, solves, diags = [], [], []
            for _ in range(RUNS):
                s, ids, build_ms = form2(pts, closed)
                status, diag, solve_ms, diag_ms = solve_and_diagnose(s)
                builds.append(build_ms)
                solves.append(solve_ms)
                diags.append(diag_ms)
            print(f"   N={n:3d} {'closed' if closed else 'open  '}: poles {len(poles)}, degree {degree}, knots {len(knots)} mults {mults[:2]}..{mults[-2:]}, periodic {periodic}; chord parameters on the OCCT curve within {param_err:.1e} mm")
            print(f"        status {status}, dof {diag.dof} (2N = {2 * n}; open 2N + 4, closed 2N + 2), redundant {list(diag.redundant)}, conflicting {list(diag.conflicting)}; build {statistics.median(builds):.2f} ms, solve {statistics.median(solves):.2f} ms, diagnose {statistics.median(diags):.2f} ms, total {statistics.median(builds) + statistics.median(solves) + statistics.median(diags):.2f} ms")

    print("\nForm 2, N = 20 open: the checks the choice rule and the tools need")
    pts = fit_points(20)

    def drag(s, ids):
        s.fix_point(ids["fit"][7], pts[7][0], pts[7][1] + 6.0)

    s, ids, _ = form2(pts, extra=drag)
    status, diag, solve_ms, diag_ms = solve_and_diagnose(s)
    moved = tuple(s.get_point(ids["fit"][7]))[:2]
    print(f"   fit point 7 moved 6 mm up (fixed there), the others free: status {status}, it sits at ({moved[0]:.4f}, {moved[1]:.4f}), the other fit points moved at most {max(math.dist(pts[i], tuple(s.get_point(p))[:2]) for i, p in enumerate(ids['fit']) if i != 7):.2e} mm, the curve passes every fit point within {curve_through(s, ids):.2e} mm, solve {solve_ms:.2f} ms")

    def drag_holding_the_others(s, ids):
        for i, pid in enumerate(ids["fit"]):
            if i == 7:
                s.fix_point(pid, pts[7][0], pts[7][1] + 6.0)
            else:
                s.fix_point(pid, *pts[i])

    s, ids, _ = form2(pts, extra=drag_holding_the_others)
    status, diag, solve_ms, diag_ms = solve_and_diagnose(s)
    print(f"   the same with the other fit points held (pinned for the drag): status {status}, dof {diag.dof} (the 4 end-handle freedoms), the others moved at most {max(math.dist(pts[i], tuple(s.get_point(p))[:2]) for i, p in enumerate(ids['fit']) if i != 7):.2e} mm, curve through every fit point within {curve_through(s, ids):.2e} mm, solve {solve_ms:.2f} ms")

    def on_curve(s, ids):
        q = s.add_point(51.0, 9.0)  # near the curve between fit points 9 and 10
        s.point_on_bspline(q, ids["bs"], s.add_param((ids["params"][9] + ids["params"][10]) / 2))
        ids["q"] = q

    s, ids, _ = form2(pts, extra=on_curve)
    status, diag, solve_ms, diag_ms = solve_and_diagnose(s)
    q = s.get_point(ids["q"])
    print(f"   a free point put on the curve mid-span (point_on_bspline with a free parameter): status {status}, dof {diag.dof} (2N + 4 + 2 - 1 = {2 * 20 + 5}), point at ({q[0]:.3f}, {q[1]:.3f}), solve {solve_ms:.2f} ms")

    def tangent_line(s, ids):
        a = s.add_point(-30.0, -12.0)
        line = s.add_line(a, ids["fit"][0])
        start = s.get_point(ids["fit"][0])
        # angle via the shared start point, read from the geometry as the tangent constraint does (plan 2.2)
        angle = s.calculate_angle_via_point(ids["bs"], line, ids["fit"][0])
        snapped = 0.0 if abs(math.remainder(angle, 2 * math.pi)) < math.pi / 2 else math.pi
        ids["angle_before"] = angle
        s.angle_via_point(ids["bs"], line, ids["fit"][0], s.add_param(snapped, fixed=True))
        ids["line"] = line
        ids["a"] = a
        del start

    s, ids, _ = form2(pts, extra=tangent_line)
    status, diag, solve_ms, diag_ms = solve_and_diagnose(s)
    after = s.calculate_angle_via_point(ids["bs"], ids["line"], ids["fit"][0])
    print(f"   a line ending at the start, tangent by angle_via_point: angle {math.degrees(ids['angle_before']):.2f} deg before, {math.degrees(after):.4f} after; status {status}, dof {diag.dof} (2N + 4 + 2 - 1 = {2 * 20 + 5}), redundant {list(diag.redundant)}")

    def handle(s, ids):
        h = s.add_point(-5.0, 20.0)  # a tangent handle at the start: a construction line from the start point
        line = s.add_line(ids["fit"][0], h)
        s.angle_via_point(ids["bs"], line, ids["fit"][0], s.add_param(0.0, fixed=True))
        s.fix_point(h, -5.0, 20.0)
        ids["h"] = h

    s, ids, _ = form2(pts, extra=handle)
    status, diag, solve_ms, diag_ms = solve_and_diagnose(s)
    print(f"   an end-tangent handle (line from the start to a fixed handle point, angle 0 at the start): status {status}, dof {diag.dof}, redundant {list(diag.redundant)}, conflicting {list(diag.conflicting)}, fit points within {max_gap(s, ids, pts):.2e} mm of their places (the handle bends the curve, the fit points stay)")

    def redundant(s, ids):
        a, b = ids["fit"][2], ids["fit"][5]
        s.fix_point(a, *pts[2])
        s.fix_point(b, *pts[5])
        s.set_p2p_distance(a, b, math.dist(pts[2], pts[5]))

    s, ids, _ = form2(pts, extra=redundant)
    status, diag, solve_ms, diag_ms = solve_and_diagnose(s)
    print(f"   two fixed fit points plus their own distance: status {status}, dof {diag.dof} (2N + 4 - 4 = {2 * 20}), redundant {list(diag.redundant)}, conflicting {list(diag.conflicting)}")

    def conflict(s, ids):
        a, b = ids["fit"][2], ids["fit"][5]
        s.set_p2p_distance(a, b, 30.0)
        s.set_p2p_distance(a, b, 35.0)

    s, ids, _ = form2(pts, extra=conflict)
    status, diag, solve_ms, diag_ms = solve_and_diagnose(s)
    print(f"   two distances 30 and 35 between the same fit points: status {status}, redundant {list(diag.redundant)}, conflicting {list(diag.conflicting)}")


if __name__ == "__main__":
    main()
