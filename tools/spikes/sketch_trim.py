"""Chunk 5 spike G: the geometry of Trim, Extend and Break, measured before
any test expectation is written (docs/PHASE2-PLAN.md, chunk 5, (b) G).

Questions:

  1  splitting each curve type at a parameter: a line, an arc, a circle
     (two cuts make an arc), an ellipse (two cuts make an elliptical arc:
     OCCT's trimmed ellipse and PlaneGCS's arc of ellipse, solved free),
     an open and a closed fit-point spline (``Geom2d_BSplineCurve.Segment``,
     across the seam for the closed one) and an exploded letter's
     quadratic B-spline: the worst distance of the piece from the original
     curve, which must be under 1e-9 mm;
  2  what a trimmed fit-point spline becomes: interpolated again through
     its remaining fit points and the cut point (how far it moves), or kept
     as the segment's own poles and knots with the fit points inside it at
     their parameters, as a ``Spline`` entity (solved with nothing holding
     it: does it move?);
  3  the extended-crossing search: every crossing of a hovered curve with
     every other curve as extended (a line continued both ways, an arc
     completed to its circle, the other curves as they are), analytic for
     lines, arcs and circles, OCCT's ``Geom2dInt_GInter`` otherwise; at 50
     and 400 entities, the first hover of a curve after a commit (that
     curve against every other) and a later hover of the same curve (the
     cached list, a bisection for the nearest crossing on each side), and,
     for comparison, every curve's list at once;
  4  the tolerance between "no crossing" and "a crossing at the very end":
     how far from a curve's end the crossing lies when the end is joined
     to another curve by a solved coincident (an L corner, a T, an arc
     tangent at its end, a spline's end on a line).

Stop rule (the build order): a type that cannot be split exactly (the piece
not within 1e-9 mm of the original curve): report; it is refused with a
message, never trimmed approximately.

Results (2026-10-24, this PC; STATUS.md, "Chunk 5 spikes", G):

  1  every type splits exactly: a line 3.7e-15 mm, an arc 4.0e-15, a
     circle 3.7e-15, an ellipse 1.8e-14 (OCCT's trimmed ellipse), an open
     spline 5.0e-15 (Segment: 5 poles), a closed one across its seam
     1.2e-14 (6 poles, no longer periodic), a letter's quadratic B-spline
     5.0e-16. PlaneGCS's arc of ellipse (``add_arc_of_ellipse``) solves
     free without moving (0 mm) with 7 degrees of freedom, so a cut
     ellipse can be an elliptical arc entity, which JJ CAD does not have
     yet;
  2  a trimmed fit-point spline interpolated again through its kept fit
     points and the cut point moves 0.126 mm off the original: it must
     keep the segment's own poles and knots, its fit points inside the
     piece at their parameters and the cut point as its new end; built
     so and solved free it stays put (poles 0 mm, the curve 6.0e-15 mm),
     2 degrees of freedom per pole;
  3  the first hover of a curve after a commit (it against every other
     curve as extended) at 50 entities 0.18 ms (a line, an arc, a circle),
     0.73 (an ellipse), 1.2 (a spline); at 400 entities 1.4, 5.7 and 9.4
     ms; a later hover of the same curve from its cached, sorted list
     0.1 us (a bisection); every curve's list at once 16.6 ms at 50 and
     1,078 ms at 400 (64,862 crossings), too slow for every commit, so
     each curve's list is made on its first hover and kept until the
     next commit;
  4  after a solve, the crossing at a joined end lies 0 mm (an L corner,
     a T's stem), 1.1e-16 mm (an arc tangent at its end) and 7.8e-13 mm
     (a spline's end on a line, by OCCT) from the end: a crossing within
     1e-6 mm of an end (the region split's ``NODE_TOLERANCE``) is at the
     end, six orders above what a solve leaves.

The stop rule is not met: every type splits within 1e-9 mm.

Run from the repo root inside .venv::

    python -u tools/spikes/sketch_trim.py
"""

from __future__ import annotations

import bisect
import math
import os
import random
import statistics
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)

from jjcad.core.sketch.curve_types import explode_text, make_spline  # noqa: E402
from jjcad.core.sketch.entity_types import spec_of  # noqa: E402
from jjcad.core.sketch.model import Arc, Circle, Ellipse, Line, Sketch, Spline  # noqa: E402
from jjcad.core.sketch.solve import solve_sketch  # noqa: E402
from jjcad.core.sketch import splines  # noqa: E402

TAU = 2 * math.pi
RUNS = 7
EXTENT = 1e4  # mm: a line "continued both ways" is trimmed here for OCCT


def _project_distance(xy, curve) -> float:
    from OCP.Geom2dAPI import Geom2dAPI_ProjectPointOnCurve
    from OCP.gp import gp_Pnt2d

    proj = Geom2dAPI_ProjectPointOnCurve(gp_Pnt2d(*xy), curve)
    return proj.LowerDistance() if proj.NbPoints() else math.inf


def _worst(piece, original, n: int = 400) -> float:
    u0, u1 = piece.FirstParameter(), piece.LastParameter()
    worst = 0.0
    for k in range(n + 1):
        p = piece.Value(u0 + (u1 - u0) * k / n)
        worst = max(worst, _project_distance((p.X(), p.Y()), original))
    return worst


# -- 1 and 2: splitting ------------------------------------------------------------------------------------------


def q1_split():
    from OCP.Geom2d import Geom2d_BSplineCurve, Geom2d_TrimmedCurve

    print("== 1 splitting each type: the piece's worst distance from the original curve ==")
    sketch = Sketch()
    line = sketch.add_line((0, 0), (40, 10))
    arc = sketch.add_arc((0, 0), 20, 0.2, 2.5)
    circle = sketch.add_circle((5, 5), 12)
    ellipse = sketch.add_ellipse((0, 0), 20, 10, 0.4)
    open_spline = make_spline(sketch, [(0, 0), (10, 8), (20, 0), (30, -8), (40, 0)])
    closed_spline = make_spline(sketch, [(0, 0), (20, -5), (30, 10), (10, 20)], closed=True)
    text = sketch.add_text((0, 0), (30, 10), "S")
    pieces = explode_text(sketch, text.id)
    letter = next(sketch.entities[p] for p in pieces if sketch.entities[p].type == "bspline")
    worst_all = {}
    for name, entity in (("line", line), ("arc", arc), ("circle", circle), ("ellipse", ellipse), ("open spline", open_spline),
                         ("closed spline", closed_spline), ("letter B-spline", letter)):
        curve = spec_of(entity).curve2d(entity)
        u0, u1 = curve.FirstParameter(), curve.LastParameter()
        a, b = u0 + 0.3 * (u1 - u0), u0 + 0.7 * (u1 - u0)
        if isinstance(curve, Geom2d_BSplineCurve) or curve.DynamicType().Name() == "Geom2d_BSplineCurve":
            from OCP.Geom2d import Geom2d_BSplineCurve as _B

            seg = _B.DownCast(curve.Copy()) if hasattr(_B, "DownCast") else curve.Copy()
            if name == "closed spline":
                a, b = u0 + 0.8 * (u1 - u0), u0 + 1.2 * (u1 - u0)  # across the seam
            seg.Segment(a, b)
            piece = seg
            how = f"Segment: {seg.NbPoles()} poles, degree {seg.Degree()}, periodic {seg.IsPeriodic()}"
        else:
            piece = Geom2d_TrimmedCurve(curve, a, b)
            how = "trimmed " + curve.DynamicType().Name()
        worst = _worst(piece, curve)
        ends = max(math.dist((piece.Value(piece.FirstParameter()).X(), piece.Value(piece.FirstParameter()).Y()),
                             (curve.Value(a).X(), curve.Value(a).Y())),
                   math.dist((piece.Value(piece.LastParameter()).X(), piece.Value(piece.LastParameter()).Y()),
                             (curve.Value(b if b <= u1 else b - (u1 - u0)).X(), curve.Value(b if b <= u1 else b - (u1 - u0)).Y())))
        worst_all[name] = max(worst, ends)
        print(f"  {name:16s}: {how}; worst {worst:.2e} mm off the original, its ends {ends:.2e} mm from the cut points")
    return sketch, open_spline, closed_spline, ellipse, worst_all


def q1_ellipse_arc_in_planegcs(ellipse: Ellipse):
    """PlaneGCS's arc of ellipse, built free from an ellipse's centre, focus and minor radius and two angles."""
    import planegcs

    s = planegcs.Sketch()
    cx, cy = ellipse.center
    focal = math.sqrt(ellipse.major ** 2 - ellipse.minor ** 2)
    c = s.add_point(cx, cy)
    f = s.add_point(cx + focal * math.cos(ellipse.angle), cy + focal * math.sin(ellipse.angle))
    t0, t1 = 0.5, 2.0  # eccentric anomalies, the ellipse's own parameter

    def at(t):
        ca, sa = math.cos(ellipse.angle), math.sin(ellipse.angle)
        x, y = ellipse.major * math.cos(t), ellipse.minor * math.sin(t)
        return (cx + x * ca - y * sa, cy + x * sa + y * ca)

    p0, p1 = s.add_point(*at(t0)), s.add_point(*at(t1))
    arc_id = s.add_arc_of_ellipse(c, f, float(ellipse.minor), t0, t1, p0, p1)
    before = [s.get_point(p) for p in (c, f, p0, p1)]
    dof0 = s.diagnose().dof
    status = s.solve()
    after = [s.get_point(p) for p in (c, f, p0, p1)]
    moved = max(math.dist(tuple(a), tuple(b)) for a, b in zip(before, after))
    info = s.get_arc_of_ellipse(arc_id)
    print(f"  ellipse arc in PlaneGCS (add_arc_of_ellipse): status {status}, dof {dof0} free (centre 2, focus 2, minor 1, "
          f"two angles), moved {moved:.2e} mm on a free solve; {info!r:.160s}")
    return moved


def q2_spline_pieces(sketch: Sketch, spline: Spline):
    print("== 2 a trimmed fit-point spline ==")
    curve = spec_of(spline).curve2d(spline)
    u0, u1 = curve.FirstParameter(), curve.LastParameter()
    cut = u0 + 0.62 * (u1 - u0)  # keep the start to here
    seg = curve.Copy()
    seg.Segment(u0, cut)
    kept = [(p, u) for p, u in zip(spline.fit, spline.params) if u < cut - 1e-12]
    end = (curve.Value(cut).X(), curve.Value(cut).Y())
    again = splines.interpolate([p for p, _u in kept] + [end])
    refit = splines.curve2d(again.poles, again.knots, again.mults, again.degree, again.periodic)
    moved = _worst(refit, curve)
    print(f"  interpolated again through its {len(kept)} kept fit points and the cut point: {moved:.2e} mm off the original curve")
    poles = [(seg.Pole(i).X(), seg.Pole(i).Y()) for i in range(1, seg.NbPoles() + 1)]
    knots = [seg.Knot(i) for i in range(1, seg.NbKnots() + 1)]
    mults = [seg.Multiplicity(i) for i in range(1, seg.NbKnots() + 1)]
    piece = Sketch()
    entity = piece._add(Spline("S1", fit=[p for p, _u in kept] + [end], params=[u for _p, u in kept] + [cut],
                               knots=knots, mults=mults, poles=poles, degree=seg.Degree(), closed=False))
    report = solve_sketch(piece)
    rebuilt = splines.curve2d(entity.poles, entity.knots, entity.mults, entity.degree, False)
    drift = _worst(rebuilt, curve)
    pole_move = max(math.dist(a, b) for a, b in zip(poles, entity.poles))
    print(f"  kept as the segment's poles and knots ({len(poles)} poles; the fit points inside it at their parameters, the cut "
          f"point the new last one), solved free: status {report.status}, dof {report.dof} (2 per pole: {2 * len(poles)}), poles moved "
          f"{pole_move:.2e} mm, the curve {drift:.2e} mm off the original")
    return moved, drift


# -- 3: the extended-crossing search ---------------------------------------------------------------------------------


def extended(entity):
    """(kind, data, Geom2d curve as extended) of an entity: a line continued both ways, an arc completed to its circle."""
    from OCP.GCE2d import GCE2d_MakeSegment
    from OCP.gp import gp_Pnt2d

    if isinstance(entity, Line):
        (x0, y0), (x1, y1) = entity.start, entity.end
        n = math.dist(entity.start, entity.end)
        ux, uy = (x1 - x0) / n, (y1 - y0) / n
        far0, far1 = (x0 - EXTENT * ux, y0 - EXTENT * uy), (x1 + EXTENT * ux, y1 + EXTENT * uy)
        return "line", (entity.start, entity.end), lambda: GCE2d_MakeSegment(gp_Pnt2d(*far0), gp_Pnt2d(*far1)).Value()
    if isinstance(entity, (Arc, Circle)):
        from jjcad.core.sketch.entity_types import _circle2d

        return "circle", (entity.center, entity.radius), lambda: _circle2d(entity.center, entity.radius)
    return "curve", None, lambda: spec_of(entity).curve2d(entity)


def _line_line(a, b):
    (x1, y1), (x2, y2) = a
    (x3, y3), (x4, y4) = b
    den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(den) < 1e-15:
        return []
    t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
    return [(x1 + t * (x2 - x1), y1 + t * (y2 - y1))]


def _line_circle(a, c, r):
    (x1, y1), (x2, y2) = a
    dx, dy = x2 - x1, y2 - y1
    qa = dx * dx + dy * dy
    foot = ((c[0] - x1) * dx + (c[1] - y1) * dy) / qa
    fx, fy = x1 + foot * dx, y1 + foot * dy
    d = math.hypot(fx - c[0], fy - c[1])
    if d > r + 1e-6:
        return []
    if d >= r - 1e-6:
        return [(fx, fy)]
    h = math.sqrt(r * r - d * d) / math.sqrt(qa)
    return [(fx - h * dx, fy - h * dy), (fx + h * dx, fy + h * dy)]


def _circle_circle(c0, r0, c1, r1):
    d = math.dist(c0, c1)
    if d < 1e-12 or d > r0 + r1 + 1e-9 or d < abs(r0 - r1) - 1e-9:
        return []
    k = (r0 * r0 - r1 * r1 + d * d) / (2 * d)
    h = math.sqrt(max(r0 * r0 - k * k, 0.0))
    mx, my = c0[0] + k * (c1[0] - c0[0]) / d, c0[1] + k * (c1[1] - c0[1]) / d
    return [(mx + h * (c1[1] - c0[1]) / d, my - h * (c1[0] - c0[0]) / d), (mx - h * (c1[1] - c0[1]) / d, my + h * (c1[0] - c0[0]) / d)]


def _occt(ga, gb):
    from OCP.Geom2dAdaptor import Geom2dAdaptor_Curve
    from OCP.Geom2dInt import Geom2dInt_GInter

    found = Geom2dInt_GInter(Geom2dAdaptor_Curve(ga), Geom2dAdaptor_Curve(gb), 1e-7, 1e-7)
    out = []
    if found.IsDone():
        for k in range(1, found.NbPoints() + 1):
            v = found.Point(k).Value()
            out.append((v.X(), v.Y()))
    return out


def crossings_of(a, b) -> list[tuple[float, float]]:
    ka, da, ga = a
    kb, db, gb = b
    if ka == "line" and kb == "line":
        return _line_line(da, db)
    if ka == "line" and kb == "circle":
        return _line_circle(da, *db)
    if ka == "circle" and kb == "line":
        return _line_circle(db, *da)
    if ka == "circle" and kb == "circle":
        return _circle_circle(da[0], da[1], db[0], db[1])
    return _occt(ga(), gb())


def parameter_on(entity, xy) -> float:
    """Where ``xy`` lies along ``entity`` as extended: a line's 0 to 1 and beyond, an arc's or circle's angle, a curve's parameter."""
    if isinstance(entity, Line):
        (x0, y0), (x1, y1) = entity.start, entity.end
        dx, dy = x1 - x0, y1 - y0
        return ((xy[0] - x0) * dx + (xy[1] - y0) * dy) / (dx * dx + dy * dy)
    if isinstance(entity, (Arc, Circle)):
        return math.atan2(xy[1] - entity.center[1], xy[0] - entity.center[0])
    from OCP.Geom2dAPI import Geom2dAPI_ProjectPointOnCurve
    from OCP.gp import gp_Pnt2d

    proj = Geom2dAPI_ProjectPointOnCurve(gp_Pnt2d(*xy), spec_of(entity).curve2d(entity))
    return proj.LowerDistanceParameter()


def random_sketch(n: int, seed: int = 5) -> Sketch:
    """n curves in a 200 mm square: half lines, then arcs, circles, ellipses and fit-point splines."""
    rng = random.Random(seed)
    sketch = Sketch()
    for i in range(n):
        x, y = rng.uniform(-100, 100), rng.uniform(-100, 100)
        kind = i % 10
        if kind < 5:
            sketch.add_line((x, y), (x + rng.uniform(-40, 40), y + rng.uniform(-40, 40)))
        elif kind < 7:
            a0 = rng.uniform(0, TAU)
            sketch.add_arc((x, y), rng.uniform(5, 30), a0, a0 + rng.uniform(0.5, 4.0))
        elif kind < 8:
            sketch.add_circle((x, y), rng.uniform(3, 25))
        elif kind < 9:
            major = rng.uniform(8, 30)
            sketch.add_ellipse((x, y), major, major * rng.uniform(0.3, 0.9), rng.uniform(0, math.pi))
        else:
            make_spline(sketch, [(x + 10 * k, y + rng.uniform(-10, 10)) for k in range(5)])
    return sketch


def hover_list(sketch: Sketch, entity_id: str, ext: dict) -> list[tuple[float, tuple[float, float], str]]:
    """Every crossing of ``entity_id`` with every other curve as extended, sorted along it."""
    entity = sketch.entities[entity_id]
    own = ext[entity_id]
    out = []
    for other_id, other in ext.items():
        if other_id == entity_id:
            continue
        for xy in crossings_of(own, other):
            out.append((parameter_on(entity, xy), xy, other_id))
    out.sort()
    return out


def q3_search():
    print("== 3 the extended-crossing search per cursor position (median of %d) ==" % RUNS)
    figures = {}
    for n in (50, 400):
        sketch = random_sketch(n)
        ext = {eid: extended(e) for eid, e in sketch.entities.items()}
        ids = list(sketch.entities)
        kinds = {}
        for eid in ids:
            kinds.setdefault(type(sketch.entities[eid]).__name__, []).append(eid)
        for kind_name, members in sorted(kinds.items()):
            eid = members[0]
            first, later, count = [], [], 0
            for _ in range(RUNS):
                t = time.perf_counter()
                cached = hover_list(sketch, eid, ext)
                first.append(time.perf_counter() - t)
                count = len(cached)
                keys = [c[0] for c in cached]
                t = time.perf_counter()
                for k in range(100):  # 100 cursor positions along it
                    u = keys[0] + (keys[-1] - keys[0]) * k / 99 if keys else 0.0
                    i = bisect.bisect_left(keys, u)
                    _below, _above = (keys[i - 1] if i else None), (keys[i] if i < len(keys) else None)
                later.append((time.perf_counter() - t) / 100)
            figures[(n, kind_name)] = statistics.median(first)
            print(f"  {n:3d} entities, a {kind_name:7s} hovered first after a commit: {statistics.median(first) * 1000:8.2f} ms "
                  f"({count} crossings as extended); a later hover from the cache: {statistics.median(later) * 1e6:6.2f} us")
        t = time.perf_counter()
        total = sum(len(hover_list(sketch, eid, ext)) for eid in ids)
        whole = time.perf_counter() - t
        figures[(n, "all")] = whole
        print(f"  {n:3d} entities, every curve's list at once (a per-commit cache of everything): {whole * 1000:9.1f} ms, {total} crossings")
    return figures


# -- 4: the end tolerance ---------------------------------------------------------------------------------------------


def q4_end_tolerance():
    print("== 4 a crossing at a joined end, after a solve: how far from the end ==")
    out = []
    # an L corner: L2 starts on L1's end
    s = Sketch()
    l1, l2 = s.add_line((0, 0), (30, 0.3)), s.add_line((30.2, 0.1), (31, 25))
    s.add_constraint("coincident", [f"{l1.id}.end", f"{l2.id}.start"], badge=False)
    s.add_constraint("horizontal", [l1.id])
    solve_sketch(s)
    for xy in _line_line((l1.start, l1.end), (l2.start, l2.end)):
        gap = abs(parameter_on(l1, xy) - 1.0) * l1.length
        out.append(("L corner", gap))
    # a T: L4's end held on L3 (point on curve)
    s = Sketch()
    l3, l4 = s.add_line((0, 0), (40, 1)), s.add_line((20, 20), (20.3, 0.7))
    s.add_constraint("coincident", [f"{l4.id}.end", l3.id])
    solve_sketch(s)
    for xy in _line_line((l3.start, l3.end), (l4.start, l4.end)):
        out.append(("T, the stem's end", abs(parameter_on(l4, xy) - 1.0) * l4.length))
    # an arc tangent to a line at the arc's start
    s = Sketch()
    l5 = s.add_line((-30, 0), (0, 0.2))
    a1 = s.add_arc((0.3, 10), 10, -math.pi / 2, 0.0)
    s.add_constraint("coincident", [f"{l5.id}.end", f"{a1.id}.start"], badge=False)
    s.add_constraint("tangent", [l5.id, a1.id])
    solve_sketch(s)
    for xy in _line_circle((l5.start, l5.end), a1.center, a1.radius):
        out.append(("arc tangent at its end", math.dist(xy, a1.start)))
    # a spline's last fit point on a line
    s = Sketch()
    l6 = s.add_line((0, -5), (40, -4))
    sp = make_spline(s, [(0, 10), (10, 15), (20, 5), (30, -3.9)])
    s.add_constraint("coincident", [f"{sp.id}.p3", l6.id])
    solve_sketch(s)
    found = _occt(extended(l6)[2](), spec_of(sp).curve2d(sp))
    for xy in found:
        out.append(("spline's end on a line (OCCT)", math.dist(xy, sp.fit[-1])))
    for name, gap in out:
        print(f"  {name:32s}: the crossing {gap:.2e} mm from the end")
    worst = max(g for _n, g in out)
    print(f"  worst {worst:.2e} mm")
    return worst


def main() -> None:
    sketch, open_spline, closed_spline, ellipse, worst_split = q1_split()
    ellipse_move = q1_ellipse_arc_in_planegcs(ellipse)
    refit, kept = q2_spline_pieces(sketch, open_spline)
    q3_search()
    end_gap = q4_end_tolerance()
    print("== stop rule ==")
    bad = [name for name, w in worst_split.items() if w > 1e-9]
    print(f"  every type split within 1e-9 mm: {not bad} (worst {max(worst_split.values()):.2e} mm){'; NOT: ' + ', '.join(bad) if bad else ''}")
    print(f"  the elliptical arc solved free moved {ellipse_move:.2e} mm; a trimmed spline kept as its segment drifted {kept:.2e} mm "
          f"(interpolated again it moved {refit:.2e} mm); the end gaps after a solve at most {end_gap:.2e} mm")


if __name__ == "__main__":
    main()
