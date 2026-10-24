"""Chunk 5 spike H: the sketch Fillet's geometry and what the solver makes of
it, measured before any test expectation is written (docs/PHASE2-PLAN.md,
chunk 5, (b) H).

Questions:

  1  the rounding arc between line-line (a 90 and a 60 degree corner),
     line-arc, arc-arc, line-circle, line-ellipse and line-spline at radii
     1, 5 and 50: its centre where the two curves offset by the radius
     cross (OCCT's exact ``Geom2d_OffsetCurve``, the curves as extended: a
     line continued, an arc completed), the touch points the centre's feet
     on the two curves, then refined by Newton steps; the worst distance
     of each touch point from its curve and from the arc, and the angle
     between the arc and the curve there; whether the touch point lies on
     the curve as drawn (the fillet fits) or only on its extension;
  2  the cases Fusion refuses, detected before any geometry changes: two
     parallel lines (U19) and a line through a full circle (reference 6.1,
     "trim first");
  3  the solver: each case built as the tool will leave it (the curves cut
     back to the touch points, the arc joined to them by two badge-less
     coincidents, or held on a closed curve, two Tangent constraints and
     a radius dimension), solved and diagnosed: the dof before and after,
     anything redundant or conflicting, and whether the solve moved
     anything; and a fully constrained rectangle with one corner filleted.

Stop rule (the build order): a redundancy named at the fillet's tangents in
any case: stop and report (the slot's lesson, KB A1 and spike C).

Results (2026-10-24, this PC; STATUS.md, "Chunk 5 spikes", H):

  1  the touch points lie within 2.0e-12 mm of both curves and the arc and
     the arc is tangent there to 2.1e-12 rad, in every case at R1, R5 and
     R50 (one Newton pass after OCCT's offset crossing). Where the touch
     point is off the curve as drawn the fillet does not fit (R50 on the
     60 degree corner and on the arc-arc corner) or lengthens the curve
     (a line towards a circle or an ellipse 1.5 mm clear of it, R1 and R5);
  2  two parallel lines: their directions say so (sin < 1e-12) and the
     offsets cross nowhere; a line through a full circle: two crossings
     and the circle is closed: both refused before anything changes;
  3  solved as the tool leaves it (the curves cut back, two badge-less
     coincidents or a point held on a closed curve, two Tangents, a radius
     dimension): nothing redundant, conflicting or partially redundant in
     any case; the dof is unchanged for two curves that met at a corner
     (6, 6, 7, 8 and 14) and falls by one where a free line end becomes
     the touch point on a circle or an ellipse (7 to 6, 9 to 8); nothing
     moves on the solve. A fully constrained 120 x 90 rectangle filleted
     at a corner stays at dof 0, but its trimmed side's 90 mm length
     dimension then pulls the geometry 5.0 mm on the solve; with that
     dimension removed nothing moves and the dof is 1. What Fusion does
     with a length dimension on a filleted line is not in the reference:
     item 4 settles it before building (a question for Dwayne).

The stop rule is not met.

Run from the repo root inside .venv::

    python -u tools/spikes/sketch_fillet.py
"""

from __future__ import annotations

import math
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)

from jjcad.core.sketch.curve_types import make_spline  # noqa: E402
from jjcad.core.sketch.entity_types import spec_of  # noqa: E402
from jjcad.core.sketch.model import Arc, Circle, Ellipse, Line, Sketch, Spline  # noqa: E402
from jjcad.core.sketch.solve import solve_sketch  # noqa: E402
from jjcad.core.sketch import splines  # noqa: E402

TAU = 2 * math.pi
EXTENT = 1e4


def extended_curve(entity):
    """The Geom2d curve of ``entity`` as extended: a line continued both ways, an arc completed, the rest as drawn."""
    from OCP.GCE2d import GCE2d_MakeSegment
    from OCP.gp import gp_Pnt2d

    if isinstance(entity, Line):
        (x0, y0), (x1, y1) = entity.start, entity.end
        n = math.dist(entity.start, entity.end)
        ux, uy = (x1 - x0) / n, (y1 - y0) / n
        return GCE2d_MakeSegment(gp_Pnt2d(x0 - EXTENT * ux, y0 - EXTENT * uy), gp_Pnt2d(x1 + EXTENT * ux, y1 + EXTENT * uy)).Value()
    if isinstance(entity, Arc):
        from jjcad.core.sketch.entity_types import _circle2d

        return _circle2d(entity.center, entity.radius)
    return spec_of(entity).curve2d(entity)


def foot(curve, xy):
    """(point, parameter, distance) of the nearest point of ``curve`` to ``xy``."""
    from OCP.Geom2dAPI import Geom2dAPI_ProjectPointOnCurve
    from OCP.gp import gp_Pnt2d

    proj = Geom2dAPI_ProjectPointOnCurve(gp_Pnt2d(*xy), curve)
    if not proj.NbPoints():
        return None
    p = proj.NearestPoint()
    return (p.X(), p.Y()), proj.LowerDistanceParameter(), proj.LowerDistance()


def tangent(curve, u):
    from OCP.gp import gp_Pnt2d, gp_Vec2d

    p, v = gp_Pnt2d(), gp_Vec2d()
    curve.D1(u, p, v)
    n = math.hypot(v.X(), v.Y())
    return (v.X() / n, v.Y() / n)


def fillet_centre(c1, c2, r, pick1, pick2):
    """The centre of the radius-``r`` arc tangent to both curves: where their offsets by +-r cross, the candidate whose
    feet lie nearest the two picks; then Newton steps on |c - foot1| = r, |c - foot2| = r."""
    from OCP.Geom2d import Geom2d_OffsetCurve
    from OCP.Geom2dAdaptor import Geom2dAdaptor_Curve
    from OCP.Geom2dInt import Geom2dInt_GInter

    candidates = []
    for s1 in (r, -r):
        for s2 in (r, -r):
            o1, o2 = Geom2d_OffsetCurve(c1, s1), Geom2d_OffsetCurve(c2, s2)
            found = Geom2dInt_GInter(Geom2dAdaptor_Curve(o1), Geom2dAdaptor_Curve(o2), 1e-9, 1e-9)
            if found.IsDone():
                for k in range(1, found.NbPoints() + 1):
                    v = found.Point(k).Value()
                    candidates.append((v.X(), v.Y()))
    best, score = None, math.inf
    for c in candidates:
        f1, f2 = foot(c1, c), foot(c2, c)
        if f1 is None or f2 is None:
            continue
        sc = math.dist(f1[0], pick1) + math.dist(f2[0], pick2)
        if sc < score:
            best, score = c, sc
    if best is None:
        return None
    c = best
    for _ in range(8):  # Newton on the two distance equations
        f1, f2 = foot(c1, c), foot(c2, c)
        g = [math.dist(c, f1[0]) - r, math.dist(c, f2[0]) - r]
        n1 = ((c[0] - f1[0][0]) / max(f1[2], 1e-300), (c[1] - f1[0][1]) / max(f1[2], 1e-300))
        n2 = ((c[0] - f2[0][0]) / max(f2[2], 1e-300), (c[1] - f2[0][1]) / max(f2[2], 1e-300))
        det = n1[0] * n2[1] - n1[1] * n2[0]
        if abs(det) < 1e-15:
            break
        dx = (g[0] * n2[1] - g[1] * n1[1]) / det
        dy = (n1[0] * g[1] - n2[0] * g[0]) / det
        c = (c[0] - dx, c[1] - dy)
        if math.hypot(dx, dy) < 1e-15:
            break
    return c


def check_fillet(e1, e2, r, pick1, pick2):
    """The fillet between two entities: centre, touch points, and their errors."""
    c1, c2 = extended_curve(e1), extended_curve(e2)
    c = fillet_centre(c1, c2, r, pick1, pick2)
    if c is None:
        return None
    out = {"centre": c}
    for key, curve, entity in (("1", c1, e1), ("2", c2, e2)):
        (t, u, d) = foot(curve, c)
        on_curve = foot(curve, t)[2]
        off_arc = abs(math.dist(t, c) - r)
        tx, ty = tangent(curve, u)
        rx, ry = (t[0] - c[0]) / r, (t[1] - c[1]) / r  # the arc's radial direction at the touch point
        angle = abs(math.asin(max(-1.0, min(1.0, tx * rx + ty * ry))))  # tangent: the curve's direction is perpendicular to the radius
        on_drawn = foot(spec_of(entity).curve2d(entity), t)  # None: no foot on the curve as drawn
        inside = on_drawn is not None and on_drawn[2] < 1e-9
        out[key] = {"touch": t, "param": u, "on_curve": on_curve, "off_arc": off_arc, "angle": angle, "fits": inside}
    return out


# -- the cases ---------------------------------------------------------------------------------------------------------


def case_sketches():
    """(name, sketch, entity 1, entity 2, pick 1, pick 2, joint): the two curves as the user has them before the fillet."""
    cases = []
    s = Sketch()
    a, b = s.add_line((0, 0), (120, 0)), s.add_line((120, 0), (120, 90))
    s.add_constraint("coincident", [f"{a.id}.end", f"{b.id}.start"], badge=False)
    cases.append(("line-line 90", s, a, b, (110, 0), (120, 10), (f"{a.id}.end", f"{b.id}.start")))
    s = Sketch()
    a = s.add_line((0, 0), (120, 0))
    b = s.add_line((120, 0), (120 + 120 * math.cos(math.radians(120)), 120 * math.sin(math.radians(120))))
    s.add_constraint("coincident", [f"{a.id}.end", f"{b.id}.start"], badge=False)
    cases.append(("line-line 60", s, a, b, (110, 0), (115, 8), (f"{a.id}.end", f"{b.id}.start")))
    s = Sketch()
    a = s.add_line((0, 0), (100, 0))
    b = s.add_arc((160, 0), 60, math.pi, math.pi + 1.2)  # starts at the line's end heading down: a 90 degree corner
    s.add_constraint("coincident", [f"{a.id}.end", f"{b.id}.start"], badge=False)
    cases.append(("line-arc", s, a, b, (90, 0), (102.7, -17.7), (f"{a.id}.end", f"{b.id}.start")))
    s = Sketch()
    a = s.add_arc((-40, -60), math.hypot(40, 60), math.atan2(60, 40) - 0.9, math.atan2(60, 40))  # ends at (0, 0)
    b = s.add_arc((60, 40), math.hypot(60, 40), math.atan2(-40, -60), math.atan2(-40, -60) + 0.9)  # starts at (0, 0): a corner
    s.add_constraint("coincident", [f"{a.id}.end", f"{b.id}.start"], badge=False)
    cases.append(("arc-arc", s, a, b, a.start, b.end, (f"{a.id}.end", f"{b.id}.start")))
    s = Sketch()
    a, b = s.add_line((0, 0), (100, 0)), s.add_circle((140, 41.5), 40)  # 1.5 mm clear of the line
    cases.append(("line-circle", s, a, b, (95, 0), (110, 15), None))
    s = Sketch()
    a, b = s.add_line((0, 0), (100, 0)), s.add_ellipse((150, 21.5), 40, 20, 0.0)  # 1.5 mm clear of the line
    cases.append(("line-ellipse", s, a, b, (95, 0), (125, 6), None))
    s = Sketch()
    a = s.add_line((0, 0), (100, 0))
    b = make_spline(s, [(100, 0), (110, 30), (140, 50), (170, 40)])
    s.add_constraint("coincident", [f"{a.id}.end", f"{b.id}.p0"], badge=False)
    cases.append(("line-spline", s, a, b, (90, 0), (115, 35), (f"{a.id}.end", f"{b.id}.p0")))
    return cases


def q1_geometry():
    print("== 1 the rounding arc: touch points against both curves (after Newton) ==")
    worst = 0.0
    for name, sketch, e1, e2, p1, p2, _joint in case_sketches():
        for r in (1.0, 5.0, 50.0):
            got = check_fillet(e1, e2, r, p1, p2)
            if got is None:
                print(f"  {name:13s} R{r:<4g}: no centre found")
                continue
            errs = [got[k][f] for k in ("1", "2") for f in ("on_curve", "off_arc")]
            angles = [got[k]["angle"] for k in ("1", "2")]
            worst = max(worst, *errs)
            fits = "fits" if got["1"]["fits"] and got["2"]["fits"] else "touches an extension (" + ", ".join(
                k for k in ("1", "2") if not got[k]["fits"]) + ")"
            print(f"  {name:13s} R{r:<4g}: touch points within {max(errs):.1e} mm of both curves and the arc, tangent to "
                  f"{max(angles):.1e} rad; {fits}")
    print(f"  worst {worst:.1e} mm")
    return worst


def q2_refusals():
    print("== 2 refusals detected before any geometry changes ==")
    s = Sketch()
    a, b = s.add_line((0, 0), (100, 0)), s.add_line((0, 10), (100, 10))
    for r in (5.0, 3.0):
        got = check_fillet(a, b, r, (90, 0), (90, 10))
        da, db = math.atan2(a.end[1] - a.start[1], a.end[0] - a.start[0]), math.atan2(b.end[1] - b.start[1], b.end[0] - b.start[0])
        parallel = abs(math.sin(da - db)) < 1e-12
        print(f"  two parallel lines 10 mm apart, R{r:g}: parallel by their directions {parallel}; the offsets "
              f"{'cross nowhere' if got is None else 'cross at ' + str(tuple(round(v, 6) for v in got['centre']))}")
    s = Sketch()
    a, c = s.add_line((0, 0), (100, 0)), s.add_circle((50, 5), 20)
    from jjcad.core.sketch.regions import intersections

    hits = intersections(a, c)
    print(f"  a line through a full circle: {len(hits)} crossings (two: refuse, trim first); the circle is closed: "
          f"{spec_of(c).closed_of(c)}")


# -- 3: the solver ---------------------------------------------------------------------------------------------------


def _arc_through(centre, r, t1, t2):
    """The minor arc about ``centre`` from t1 to t2, stored counter-clockwise; returns (start angle, end angle, reversed)."""
    a1 = math.atan2(t1[1] - centre[1], t1[0] - centre[0])
    a2 = math.atan2(t2[1] - centre[1], t2[0] - centre[0])
    sweep = (a2 - a1) % TAU
    if sweep <= math.pi:
        return a1, a1 + sweep, False
    return a2, a2 + (TAU - sweep), True


def apply_fillet(sketch, e1, e2, r, p1, p2, joint):
    """The sketch as the tool will leave it; returns the arc's ID."""
    got = check_fillet(e1, e2, r, p1, p2)
    centre, t1, t2 = got["centre"], got["1"]["touch"], got["2"]["touch"]
    if joint is not None:
        for cid, k in list(sketch.constraints.items()):
            if k.type == "coincident" and sorted(k.refs) == sorted(joint):
                del sketch.constraints[cid]
    ends = {}
    for key, entity, t in (("1", e1, t1), ("2", e2, t2)):
        if isinstance(entity, Line):
            role = "end" if math.dist(entity.end, t) < math.dist(entity.start, t) else "start"
            entity.set_point(role, *t)
            ends[key] = f"{entity.id}.{role}"
        elif isinstance(entity, Arc):
            role = "start" if joint is not None and joint[1].startswith(entity.id) or joint and joint[0] == f"{entity.id}.start" else "end"
            entity.set_point(role, *t)
            ends[key] = f"{entity.id}.{role}"
        elif isinstance(entity, Spline):
            curve = spec_of(entity).curve2d(entity)
            u = got[key]["param"]
            seg = curve.Copy()
            seg.Segment(u, curve.LastParameter())
            kept = [(p, v) for p, v in zip(entity.fit, entity.params) if v > u + 1e-12]
            entity.fit = [t] + [p for p, _v in kept]
            entity.params = [u] + [v for _p, v in kept]
            entity.poles = [(seg.Pole(i).X(), seg.Pole(i).Y()) for i in range(1, seg.NbPoles() + 1)]
            entity.knots = [seg.Knot(i) for i in range(1, seg.NbKnots() + 1)]
            entity.mults = [seg.Multiplicity(i) for i in range(1, seg.NbKnots() + 1)]
            ends[key] = f"{entity.id}.p0"
        else:
            ends[key] = None  # a closed curve: the arc's end is held on it
    a0, a1, rev = _arc_through(centre, r, t1, t2)
    arc = sketch.add_arc(centre, r, a0, a1)
    first, second = (f"{arc.id}.end", f"{arc.id}.start") if rev else (f"{arc.id}.start", f"{arc.id}.end")
    for key, arc_end, entity in (("1", first, e1), ("2", second, e2)):
        if ends[key] is not None:
            sketch.add_constraint("coincident", [ends[key], arc_end], badge=False)
        else:
            sketch.add_constraint("coincident", [arc_end, entity.id])
        sketch.add_constraint("tangent", [entity.id, arc.id])
    sketch.add_dimension("radius", [arc.id], r)
    return arc.id


def snapshot(sketch):
    return {ref: sketch.point(ref) for ref in sketch.point_refs()}


def q3_solver():
    print("== 3 the solver: the fillet as the tool leaves it, solved and diagnosed ==")
    named = []
    for name, sketch, e1, e2, p1, p2, joint in case_sketches():
        for r in (5.0,):
            before = solve_sketch(sketch.copy(), write=False)
            s = sketch.copy()
            arc_id = apply_fillet(s, s.entities[e1.id], s.entities[e2.id], r, p1, p2, joint)
            pts = snapshot(s)
            report = solve_sketch(s)
            moved = max(math.dist(pts[k], s.point(k)) for k in pts)
            bad = list(report.redundant) + list(report.conflicting) + list(report.partially_redundant)
            named.extend(bad)
            print(f"  {name:13s} R{r:g}: dof {before.dof} before, {report.dof} after; status {report.status}; redundant "
                  f"{report.redundant}, conflicting {report.conflicting}, partially redundant {report.partially_redundant}; "
                  f"the solve moved the geometry {moved:.1e} mm")
    # a fully constrained 120 x 90 rectangle, its top right corner filleted
    s = Sketch()
    pts = [(0, 0), (120, 0), (120, 90), (0, 90)]
    lines = [s.add_line(pts[i], pts[(i + 1) % 4]) for i in range(4)]
    for i in range(4):
        s.add_constraint("coincident", [f"{lines[i].id}.end", f"{lines[(i + 1) % 4].id}.start"], badge=False)
    s.add_constraint("horizontal", [lines[0].id])
    s.add_constraint("horizontal", [lines[2].id])
    s.add_constraint("vertical", [lines[1].id])
    s.add_constraint("vertical", [lines[3].id])
    s.add_constraint("coincident", [f"{lines[0].id}.start", "origin"], badge=False)
    s.add_dimension("distance", [f"{lines[0].id}.start", f"{lines[0].id}.end"], 120)
    s.add_dimension("distance", [f"{lines[1].id}.start", f"{lines[1].id}.end"], 90)
    before = solve_sketch(s)
    joint = (f"{lines[1].id}.end", f"{lines[2].id}.start")
    for drop_length in (False, True):
        t = s.copy()
        if drop_length:  # the trimmed side's own length dimension removed, as Trim removes a trimmed length's (6.2)
            for did, dim in list(t.dimensions.items()):
                if sorted(dim.refs) == sorted([f"{lines[1].id}.start", f"{lines[1].id}.end"]):
                    del t.dimensions[did]
        apply_fillet(t, t.entities[lines[1].id], t.entities[lines[2].id], 5.0, (120, 80), (110, 90), joint)
        pts = snapshot(t)
        report = solve_sketch(t)
        moved = max(math.dist(pts[k], t.point(k)) for k in pts)
        named.extend(list(report.redundant) + list(report.conflicting))
        how = "its 90 mm side's length dimension removed" if drop_length else "every dimension kept"
        print(f"  fully constrained 120 x 90 rectangle, a corner R5, {how}: dof {before.dof} before ({before.status}), "
              f"{report.dof} after; status {report.status}; redundant {report.redundant}, conflicting {report.conflicting}; "
              f"the solve moved the geometry {moved:.1e} mm")
    return named


def main() -> None:
    worst = q1_geometry()
    q2_refusals()
    named = q3_solver()
    print("== stop rule ==")
    print(f"  the touch points within {worst:.1e} mm; anything named redundant or conflicting after a fillet: {named or 'nothing'}"
          + ("  -> the stop rule is met: STOP" if named else "; the stop rule is not met"))


if __name__ == "__main__":
    main()
