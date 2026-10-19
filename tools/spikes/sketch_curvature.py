"""Chunk 4 spike E: Curvature (G2) feasibility in PlaneGCS (plan question 17).

The decision rule (approved 2026-10-19): a formulation that converges and
diagnoses correctly on the spline-to-line and the spline-to-arc pairs is
built in item 11; otherwise G2 is deferred and recorded in STATUS.md, never
built partially.

Spline form: spike B's form 2 (a PlaneGCS cubic B-spline from
``Geom2dAPI_Interpolate``, fit points held by ``point_on_bspline``).

  1  what the binding offers: every Sketch method whose name or docstring
     mentions curvature;
  2  spline to line: curvature zero at the spline's end means its first
     three poles are collinear; with the tangent (angle via point) the
     line already carries pole 1, so G2 adds pole 2 on the line
     (``point_on_line``): one equation, linear in the poles;
  3  spline to arc: the curvature at a clamped cubic's start is
     c * h / a**2 (c = (2/3) * t4 / t5 from the flat knots, a = |P1 - P0|,
     h = the distance of P2 from the tangent line); kappa = 1/R is the
     product a**2 = h * (c R), which no constraint states directly, so it is
     built as a right angle (the geometric mean theorem) with two helper
     points on the normal through P1. A first draft of this spike called
     the pair infeasible without trying it; this construction is the try;
  4  spline to spline: not tried (the rule names line and arc).

Run from the repo root inside .venv::

    python -u tools/spikes/sketch_curvature.py
"""

from __future__ import annotations

import inspect
import math
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "tools", "spikes"))

import planegcs  # noqa: E402
from OCP.Geom2d import Geom2d_BSplineCurve  # noqa: E402
from OCP.Geom2dLProp import Geom2dLProp_CLProps2d  # noqa: E402
from OCP.gp import gp_Pnt2d  # noqa: E402
from OCP.TColgp import TColgp_HArray1OfPnt2d  # noqa: E402
from OCP.TColStd import TColStd_Array1OfInteger, TColStd_Array1OfReal  # noqa: E402

from sketch_spline import fit_points, form2  # noqa: E402


def curvature_at_start(s, ids) -> float:
    curve = ids["curve"]
    poles = TColgp_HArray1OfPnt2d(1, len(ids["poles"]))
    for i, pid in enumerate(ids["poles"], 1):
        x, y = tuple(s.get_point(pid))[:2]
        poles.SetValue(i, gp_Pnt2d(x, y))
    knots = TColStd_Array1OfReal(1, curve.NbKnots())
    mults = TColStd_Array1OfInteger(1, curve.NbKnots())
    for i in range(1, curve.NbKnots() + 1):
        knots.SetValue(i, curve.Knot(i))
        mults.SetValue(i, curve.Multiplicity(i))
    rebuilt = Geom2d_BSplineCurve(poles.Array1(), knots, mults, curve.Degree(), curve.IsPeriodic())
    props = Geom2dLProp_CLProps2d(rebuilt, rebuilt.FirstParameter(), 2, 1e-9)
    return props.Curvature()


def main() -> None:
    print("1. Sketch methods that mention curvature")
    found = []
    for name, member in inspect.getmembers(planegcs.Sketch):
        if name.startswith("_"):
            continue
        doc = (member.__doc__ or "").lower()
        if "curvature" in name.lower() or "curvature" in doc or "g2" in name.lower():
            found.append(name)
    print(f"   {found or 'none'}")

    pts = fit_points(8)
    print("\n2. Spline to line at the spline's start")

    def tangent_only(s, ids):
        a = s.add_point(pts[0][0] - 20.0, pts[0][1] - 20.0)
        line = s.add_line(a, ids["fit"][0])
        angle = s.calculate_angle_via_point(ids["bs"], line, ids["fit"][0])
        s.angle_via_point(ids["bs"], line, ids["fit"][0], s.add_param(0.0 if abs(math.remainder(angle, 2 * math.pi)) < math.pi / 2 else math.pi, fixed=True))
        ids["line"] = line
        ids["a"] = a

    s, ids, _ = form2(pts, extra=tangent_only)
    status = s.solve()
    diag = s.diagnose()
    print(f"   tangent only: status {status}, dof {diag.dof}, redundant {list(diag.redundant)}, curvature at the start {curvature_at_start(s, ids):.5f} per mm")

    def g2_line(s, ids):
        tangent_only(s, ids)
        ids["g2"] = s.point_on_line(ids["poles"][2], ids["line"])

    s, ids, _ = form2(pts, extra=g2_line)
    status = s.solve()
    diag = s.diagnose()
    print(f"   tangent plus pole 2 on the line (G2): status {status}, dof {diag.dof} (one fewer), redundant {list(diag.redundant)}, conflicting {list(diag.conflicting)}, curvature at the start {curvature_at_start(s, ids):.2e} per mm")

    def g2_twice(s, ids):
        g2_line(s, ids)
        s.point_on_line(ids["poles"][2], ids["line"])

    s, ids, _ = form2(pts, extra=g2_twice)
    s.solve()
    diag = s.diagnose()
    print(f"   G2 added twice: redundant {list(diag.redundant)} (the diagnosis names the duplicate)")

    print("\n3. Spline to arc: curvature 1/R at the shared end, by the geometric mean theorem")
    print("   kappa(0) = c * h / a^2 with c = (2/3) * t4 / t5 (flat knots of the clamped cubic), a = |P1 - P0|,")
    print("   h = the distance of P2 from the tangent line. kappa = 1/R is a^2 = h * (c R): with Q at distance h and")
    print("   T at distance c R on either side of P1 along the normal through P1, that is P0Q perpendicular to P0T.")
    for radius in (None, 30.0, 12.0):
        s, ids, info = spline_to_arc(pts, radius)
        status = s.solve()
        diag = s.diagnose()
        kappa = curvature_at_start(s, ids)
        r_now = s.get_param(ids["r"])
        print(f"   {'as drawn' if radius is None else f'arc radius {radius}'}: status {status}, dof {diag.dof} (tangent only: {info['dof_tangent']}), redundant {list(diag.redundant)}, conflicting {list(diag.conflicting)}; spline curvature {kappa:.6f}, 1/R {1 / r_now:.6f}")
    print("\n4. Spline to spline: not tried (the decision rule names spline to line and spline to arc); the same construction would put the second spline's c, a and h in place of R.")


def spline_to_arc(pts, radius):
    """Form 2 spline whose start continues an arc: coincident, tangent (angle
    via point), then the G2 construction. ``radius`` None leaves the arc's
    radius free; a value fixes it (a radius dimension)."""
    info = {}

    def build(s, ids, g2: bool):
        p0 = tuple(s.get_point(ids["poles"][0]))[:2]
        p1 = tuple(s.get_point(ids["poles"][1]))[:2]
        p2 = tuple(s.get_point(ids["poles"][2]))[:2]
        a = math.dist(p0, p1)
        d = ((p1[0] - p0[0]) / a, (p1[1] - p0[1]) / a)
        n = (-d[1], d[0])
        side = 1.0 if (p1[0] - p0[0]) * (p2[1] - p1[1]) - (p1[1] - p0[1]) * (p2[0] - p1[0]) > 0 else -1.0
        n = (n[0] * side, n[1] * side)  # towards the side the spline turns
        R0 = 20.0
        c = (p0[0] + R0 * n[0], p0[1] + R0 * n[1])
        theta_end = math.atan2(p0[1] - c[1], p0[0] - c[0])
        sweep = math.radians(60) * (1 if side > 0 else -1)
        a0, a1 = (theta_end - sweep, theta_end) if side > 0 else (theta_end, theta_end - sweep)
        center = s.add_point(*c)
        start = s.add_point(c[0] + R0 * math.cos(a0), c[1] + R0 * math.sin(a0))
        end = s.add_point(c[0] + R0 * math.cos(a1), c[1] + R0 * math.sin(a1))
        r = s.add_param(R0, fixed=radius is not None)
        if radius is not None:
            s.set_param(r, radius)
        arc = s.add_arc(center, start, end, r, s.add_param(a0), s.add_param(a1))
        joint = end if side > 0 else start
        s.coincident(joint, ids["fit"][0])
        angle = s.calculate_angle_via_point(ids["bs"], arc, ids["fit"][0])
        s.angle_via_point(ids["bs"], arc, ids["fit"][0], s.add_param(0.0 if abs(math.remainder(angle, 2 * math.pi)) < math.pi / 2 else math.pi, fixed=True))
        ids["r"] = r
        if not g2:
            return
        flat = []
        curve = ids["curve"]
        for i in range(1, curve.NbKnots() + 1):
            flat += [curve.Knot(i)] * curve.Multiplicity(i)
        k = (2.0 / 3.0) * (flat[4] - flat[1]) / (flat[5] - flat[2])
        P0, P1, P2 = ids["poles"][0], ids["poles"][1], ids["poles"][2]
        h = abs((p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0])) / a
        tangent = s.add_line(P0, P1)
        T = s.add_point(p1[0] - k * R0 * n[0], p1[1] - k * R0 * n[1])  # away from the turn
        Q = s.add_point(p1[0] + h * n[0], p1[1] + h * n[1])  # towards the turn
        normal = s.add_line(P1, T)
        t_len = s.add_param(k * R0)
        h_len = s.add_param(h)
        s.perpendicular(tangent, normal)
        s.p2p_distance(P1, T, t_len)
        s.proportional(t_len, r, k)
        s.point_on_line(Q, normal)
        s.p2l_distance(P2, tangent, h_len)
        s.p2p_distance(P1, Q, h_len)
        s.perpendicular(s.add_line(P0, Q), s.add_line(P0, T))

    s0, ids0, _ = form2(pts, extra=lambda s, ids: build(s, ids, False))
    s0.solve()
    info["dof_tangent"] = s0.diagnose().dof
    s, ids, _ = form2(pts, extra=lambda s, ids: build(s, ids, True))
    return s, ids, info


if __name__ == "__main__":
    main()
