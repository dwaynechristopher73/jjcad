"""Chunk 5 spike J: the pattern and mirror composites in PlaneGCS, measured
before any test expectation is written (docs/PHASE2-PLAN.md, chunk 5,
(b) J).

The ``pattern`` form: each copy's points tied to the seed's by shared
parameters through ``difference`` relations (a copy's x minus its
neighbour's is the step), the way the curved slot's composite ties its
arcs (spike C, KB A9). Rectangular: two step vectors (dx1, dy1) and
(dx2, dy2); circular: a centre, each point's distance from it shared with
the seed's, its angle about it one angle step on from its neighbour's.

Questions:

  1  a 3 x 2 rectangular pattern of a circle in four forms: the copies'
     positions tied (each copy keeping its own radius, as "copies do not
     inherit the seed's constraints and dimensions", reference 7, can be
     read) or every parameter tied (the radius too); the steps free
     parameters or fixed by the dialog's values. For each: the dof, what
     the diagnosis names, whether a free solve moves anything, whether the
     copies follow a moved seed, what a radius dimension on one copy does,
     and the dof with the composite removed;
  2  solve plus diagnose of 10 x 10 and 20 x 20 patterns of a circle and
     a 10 x 10 pattern of a rectangle (the cap of 400 copies, departure
     43, comes from here);
  3  a circular pattern of six circles about the sketch origin, Full (the
     angle step fixed at 60 degrees, across the +-180 degree seam);
  4  mirror groups through ``symmetric`` per pair about a fixed
     construction line: a straight slot (with and without the copy's own
     joints as coincidents), a fit-point spline (its fit points, its
     poles, or both), a text frame's two corners.

Stop rule (the build order): a false redundancy named on any pattern or
mirror form (spike C's mechanism at shared points): stop and report before
item 6 or 7 is started.

Results (2026-10-24, this PC; STATUS.md, "Chunk 5 spikes", J):

  1  a 3 x 2 pattern of a circle is clean in all four forms (nothing named,
     a free solve moves nothing): positions tied with free steps dof 12,
     fixed steps 8; every parameter tied with free steps 7 (the build
     order's "the seed's 3 plus 4"), fixed steps 3. With the copies'
     positions tied a radius dimension on one copy changes that copy alone
     (the build order's item 7 test); with every parameter tied it changes
     the seed and every copy. The build order expects both "dof 3 plus 4"
     and "that copy alone changes", which no one form gives; reference 7
     ("copies do not inherit the seed's constraints and dimensions") does
     not settle which: a question for Dwayne before item 7. With free steps
     a moved seed stretches the pattern (the copies 3.7 mm off); with fixed
     steps they follow exactly. The composite removed frees every copy
     (dof 18, plus the four orphaned step parameters when they were free);
  2  solve with both diagnoses: a circle 10 x 10 11 ms (positions tied) and
     17 ms (all tied), 20 x 20 126 and 296 ms; a rectangle seed (four
     lines) must tie one point per joint, since its copies' own joints
     already join the rest: every point tied names 32 equations on a 3 x 2
     pattern (a true redundancy of that form), one per joint names nothing,
     1.4 ms at 3 x 2, 532 ms at 10 x 10 and 32,050 ms at 20 x 20 (399
     copies): departure 43's cap of 400 copies holds a circle but not a
     four-line seed;
  3  a circular pattern of six circles about the origin, Full: clean, dof
     8 (positions tied) or 3 (all tied), nothing moves across the seam;
  4  mirror groups: a straight slot by ``symmetric`` per pair names its two
     end caps' Symmetric constraints (K14, K15) redundant, with or without
     the copy's joints as coincidents (without them the copy shows 10
     hollow free ends); a fit-point spline mirrored by its fit points keeps
     4 free dof (its end tangents), by its poles (the backend's hidden
     handles) it is held exactly with nothing named; a text frame's two
     corners: clean;
  5  the cause, one free arc mirrored at each sweep: chunk 2's arc form
     (both end pairs mirrored plus equal radius) is named redundant at
     exactly 180 degrees (dof 6 for 5) and nowhere else (90, 120, 170,
     179, 181 and 270 clean): at a half-turn the chord is a diameter and
     the equal radius meets a double root, spike C's mechanism. A slot's
     caps are half-turns. Measured for the report only, not built: the
     form "centres mirrored, one end pair mirrored, a shared sweep
     parameter" is clean at every sweep, 180 included.

THE STOP RULE IS MET: the build order's mirror form names a false
redundancy on a slot (5). The session stopped here, as the prompt says, and
reported; nothing works round it.

Run from the repo root inside .venv::

    python -u tools/spikes/sketch_pattern_mirror.py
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

from jjcad.core.sketch.curve_types import make_spline  # noqa: E402
from jjcad.core.sketch.model import Sketch  # noqa: E402
from jjcad.core.sketch.solve import build_backend, solve_sketch  # noqa: E402

TAU = 2 * math.pi


# -- 1 to 3: patterns in PlaneGCS --------------------------------------------------------------------------------------


class Pattern:
    """A rectangular pattern of circles (or of rectangles) built straight into a PlaneGCS sketch."""

    def __init__(self, nx: int, ny: int, tie_radius: bool, fixed_steps: bool, seed: str = "circle", tie_joined: bool = True):
        """``tie_joined`` False: a rectangle copy's line ends, already joined to the next line's start by the copy's own
        coincident, are not tied again (one point per joint is tied)."""
        self.s = s = planegcs.Sketch()
        self.zero = s.add_param(0.0, fixed=True)
        self.steps = [s.add_param(v, fixed=fixed_steps) for v in (20.0, 0.0, 0.0, 15.0)]
        self.copies: dict[tuple[int, int], list] = {}
        self.radii: dict[tuple[int, int], int] = {}
        self.tags: list = []
        for j in range(ny):
            for i in range(nx):
                points = self._seed_at(seed, 20.0 * i, 15.0 * j, (i, j) == (0, 0))
                self.copies[(i, j)] = points
                if (i, j) == (0, 0):
                    continue
                prev = self.copies[(i - 1, j)] if i else self.copies[(0, j - 1)]
                dx, dy = (self.steps[0], self.steps[1]) if i else (self.steps[2], self.steps[3])
                tied = list(zip(prev, points)) if (seed == "circle" or tie_joined) else list(zip(prev[:4], points[:4]))
                for p, q in tied:
                    (px, py), (qx, qy) = s.solver.get_point_param_ids(p), s.solver.get_point_param_ids(q)
                    self.tags += [s.difference(px, qx, dx), s.difference(py, qy, dy)]
                if seed == "circle" and tie_radius:
                    self.tags.append(s.difference(self.radii[(0, 0)], self.radii[(i, j)], self.zero))

    def _seed_at(self, seed, x, y, is_seed):
        s = self.s
        if seed == "circle":
            c = s.add_point(x, y)
            r = s.add_param(5.0)
            s.add_circle(c, r)
            self.radii[(round(x / 20), round(y / 15))] = r
            return [c]
        corners = [(x, y), (x + 8, y), (x + 8, y + 6), (x, y + 6)]
        pts = [s.add_point(*xy) for xy in corners]
        ends = [s.add_point(*xy) for xy in corners]  # each line's end, joined to the next line's start
        for k in range(4):
            s.add_line(pts[k], ends[k])
            s.coincident(ends[k], pts[(k + 1) % 4])
        if is_seed:  # the seed's own constraints: copies carry none of them (reference 7)
            s.horizontal_points(pts[0], ends[0])
            s.vertical_points(pts[1], ends[1])
            s.horizontal_points(pts[2], ends[2])
            s.vertical_points(pts[3], ends[3])
        return pts + ends


def diagnose(s):
    d = s.diagnose()
    return int(d.dof), list(d.conflicting), list(d.redundant), list(d.partially_redundant)


def positions(p: Pattern):
    return {k: [tuple(p.s.get_point(q)) for q in v] for k, v in p.copies.items()}


def q1_forms():
    print("== 1 a 3 x 2 rectangular pattern of a circle (seed 3 dof, five copies) ==")
    named_all = []
    for tie_radius in (False, True):
        for fixed_steps in (False, True):
            p = Pattern(3, 2, tie_radius, fixed_steps)
            s = p.s
            dof, conflicting, redundant, partial = diagnose(s)
            named_all += conflicting + redundant + partial
            before = positions(p)
            status = s.solve()
            moved = max(math.dist(a, b) for k in before for a, b in zip(before[k], positions(p)[k]))
            # the seed moved by (3, 2), held there: do the copies follow?
            (sx, sy) = s.solver.get_point_param_ids(p.copies[(0, 0)][0])
            s.set_param(sx, 3.0)
            s.set_param(sy, 2.0)
            s.solver.set_param_fixed(sx, True)
            s.solver.set_param_fixed(sy, True)
            s.solve()
            follow = max(math.dist(positions(p)[(i, j)][0], (3.0 + 20 * i, 2.0 + 15 * j)) for (i, j) in p.copies)
            s.solver.set_param_fixed(sx, False)
            s.solver.set_param_fixed(sy, False)
            # a radius dimension of 3 on copy (1, 1): its radius parameter held at 3
            r_tag = s.difference(p.zero, p.radii[(1, 1)], s.add_param(3.0, fixed=True))
            s.solve()
            radii = {k: round(s.get_param(v), 9) for k, v in p.radii.items()}
            changed = sorted(k for k, v in radii.items() if abs(v - 5.0) > 1e-9)
            s.clear_by_tag(r_tag)
            for tag in p.tags:
                s.clear_by_tag(tag)
            freed = diagnose(s)[0]
            form = ("every parameter tied" if tie_radius else "positions tied") + (", steps fixed" if fixed_steps else ", steps free")
            print(f"  {form:38s}: dof {dof:2d}; named conflicting {conflicting}, redundant {redundant}, partially {partial}; "
                  f"a free solve ({status}) moved {moved:.1e} mm; the copies follow a moved seed within {follow:.1e} mm; "
                  f"a copy's R3 changes {changed}; the composite removed: dof {freed}")
    return named_all


def q2_timing():
    print("== 2 solve with the two diagnoses (as the backend's solve), median of 3 ==")
    for nx, ny, seed, tie_joined in ((10, 10, "circle", True), (20, 20, "circle", True), (3, 2, "rectangle", True),
                                     (3, 2, "rectangle", False), (10, 10, "rectangle", False), (20, 20, "rectangle", False)):
        for tie in ((False, True) if seed == "circle" else (False,)):
            times, dof, named = [], 0, []
            for _ in range(3):
                t = time.perf_counter()
                p = Pattern(nx, ny, tie, False, seed, tie_joined)
                built = time.perf_counter() - t
                t = time.perf_counter()
                d0 = p.s.diagnose()
                p.s.solve()
                d1 = p.s.diagnose()
                times.append((built, time.perf_counter() - t))
                dof = int(d1.dof)
                named = list(d1.conflicting) + list(d1.redundant) + list(d0.redundant)
            built = statistics.median(t[0] for t in times)
            solve = statistics.median(t[1] for t in times)
            what = f"{nx} x {ny} of a {seed}" + (", every parameter tied" if tie else ", positions tied")
            if seed == "rectangle":
                what += ", every point tied" if tie_joined else ", one point per joint tied"
            shown = named if len(named) <= 6 else f"{len(named)} equations, e.g. {named[:4]}"
            print(f"  {what:62s}: {nx * ny - 1:3d} copies, build {built * 1000:7.1f} ms, diagnose + solve + diagnose "
                  f"{solve * 1000:8.1f} ms; dof {dof}; named {shown or 'nothing'}")


def q3_circular():
    print("== 3 a circular pattern of six circles about the origin, Full (60 degrees fixed) ==")
    named_all = []
    for tie_radius in (False, True):
        s = planegcs.Sketch()
        centre = s.add_fixed_point(0.0, 0.0)
        theta = s.add_param(math.radians(60), fixed=True)
        zero = s.add_param(0.0, fixed=True)
        rho = s.add_param(30.0)  # every copy's distance from the centre, shared with the seed's
        phis, radii, pts = [], [], []
        for k in range(6):
            a = math.radians(20 + 60 * k)
            c = s.add_point(30 * math.cos(a), 30 * math.sin(a))
            r = s.add_param(5.0)
            s.add_circle(c, r)
            phi = s.add_param(a)  # unwrapped: 20, 80 ... 320 degrees
            s.p2p_angle(centre, c, phi)
            s.p2p_distance(centre, c, rho)
            if k:
                s.difference(phis[-1], phi, theta)
                if tie_radius:
                    s.difference(radii[0], r, zero)
            phis.append(phi)
            radii.append(r)
            pts.append(c)
        dof, conflicting, redundant, partial = diagnose(s)
        named_all += conflicting + redundant + partial
        before = [tuple(s.get_point(c)) for c in pts]
        status = s.solve()
        moved = max(math.dist(a, tuple(s.get_point(c))) for a, c in zip(before, pts))
        form = "every parameter tied" if tie_radius else "positions tied"
        print(f"  {form:22s}: dof {dof} (the seed's centre 2 and radius, the copies' radii when free); named conflicting "
              f"{conflicting}, redundant {redundant}, partially {partial}; a free solve ({status}) moved {moved:.1e} mm")
    return named_all


# -- 4: mirrors through ``symmetric`` ----------------------------------------------------------------------------------


def mirror_x(x: float, axis_x: float) -> float:
    return 2 * axis_x - x


def q4_mirrors():
    print("== 4 mirror groups: symmetric per pair about a fixed vertical construction line at x = 60 ==")
    named_all = []
    from tools.spikes.sketch_move_rotate import slot  # noqa: E402

    for with_joints in (False, True):
        s, members, _pivot, _report = slot()
        axis = s.add_line((60, -40), (60, 40), linetype="construction")
        s.add_constraint("fix", [axis.id])
        before = solve_sketch(s.copy())
        mapping = {}
        for eid in sorted(members):
            e = s.entities[eid]
            if e.type == "line":
                c = s.add_line((mirror_x(e.end[0], 60), e.end[1]), (mirror_x(e.start[0], 60), e.start[1]), linetype=e.linetype)
            else:
                # a mirrored arc runs the other way round: its start is the mirror of the original's end
                c = s.add_arc((mirror_x(e.center[0], 60), e.center[1]), e.radius, math.pi - e.end_angle, math.pi - e.start_angle)
            mapping[eid] = c.id
            s.add_constraint("symmetric", [eid, c.id, axis.id])
        if with_joints:
            for k in list(s.constraints.values()):
                if k.type == "coincident" and all(s.entity_of(r) in members for r in k.refs):
                    refs = []
                    for r in k.refs:
                        eid, _sep, role = r.partition(".")
                        flipped = {"start": "end", "end": "start"}.get(role, role)
                        refs.append(f"{mapping[eid]}.{flipped}")
                    s.add_constraint("coincident", refs, badge=False)
        report = solve_sketch(s)
        named_all += list(report.redundant) + list(report.conflicting)
        how = "with the copy's joints as coincidents" if with_joints else "symmetric per pair only"
        print(f"  slot, {how:38s}: dof {before.dof} before, {report.dof} after; status {report.status}; redundant "
              f"{report.redundant}, conflicting {report.conflicting}; hollow free ends on the copy {sum(1 for r in s.free_endpoints() if s.entity_of(r) in mapping.values())}")
    # a fit-point spline: symmetric on its fit points, its poles (in the backend: the poles are hidden points), or both
    for which in ("fit points", "poles", "both"):
        s = Sketch()
        axis = s.add_line((60, -40), (60, 40), linetype="construction")
        s.add_constraint("fix", [axis.id])
        sp = make_spline(s, [(0, 0), (15, 12), (30, 4), (45, 10)])
        copy = make_spline(s, [(mirror_x(x, 60), y) for x, y in sp.fit])
        copy.poles = [(mirror_x(x, 60), y) for x, y in sp.poles]
        before_dof = solve_sketch(s.copy(), write=False).dof
        if which in ("fit points", "both"):
            for i in range(len(sp.fit)):
                s.add_constraint("symmetric", [f"{sp.id}.p{i}", f"{copy.id}.p{i}", axis.id])
        backend = build_backend(s)
        if which in ("poles", "both"):
            line_id = backend._curve(axis.id, "line")[1]
            for i in range(len(sp.poles)):
                backend._sketch.symmetric_line(backend._handles[f"{sp.id}.pole{i}"], backend._handles[f"{copy.id}.pole{i}"], line_id)
        result = backend.solve(probe=False)
        named_all += list(result.redundant) + list(result.conflicting)
        print(f"  fit-point spline, symmetric on its {which:10s}: dof {before_dof} with the copy free, {result.dof} after "
              f"(the seed alone has {2 * len(sp.poles)}); status {result.status}; redundant {result.redundant}, conflicting {result.conflicting}")
    # a text frame
    s = Sketch()
    axis = s.add_line((60, -40), (60, 40), linetype="construction")
    s.add_constraint("fix", [axis.id])
    t = s.add_text((0, 0), (30, 10), "JJ")
    m = s.add_text((mirror_x(0, 60), 0), (mirror_x(30, 60), 10), "JJ", {"flip_h": True})
    before_dof = solve_sketch(s.copy(), write=False).dof
    s.add_constraint("symmetric", [f"{t.id}.corner", f"{m.id}.corner", axis.id])
    s.add_constraint("symmetric", [f"{t.id}.opposite", f"{m.id}.opposite", axis.id])
    report = solve_sketch(s)
    named_all += list(report.redundant) + list(report.conflicting)
    print(f"  text frame, its two corners symmetric (the copy Flip H): dof {before_dof} with the copy free, {report.dof} after; "
          f"status {report.status}; redundant {report.redundant}, conflicting {report.conflicting}")
    return named_all


def q5_arc_sweeps():
    """The slot's caps are half-turn arcs: is the mirror form of an arc (both end pairs mirrored plus equal radius,
    chunk 2's) dependent there? One free arc mirrored about a fixed line, each sweep; and, as an option for the
    report, the form "centres mirrored, one end pair mirrored, equal sweep" (one shared sweep parameter)."""
    print("== 5 the arc's mirror form against the sweep (one free arc and its mirror) ==")
    named_chunk2, named_option = {}, {}
    for degrees in (90, 120, 170, 179, 180, 181, 270):
        sweep = math.radians(degrees)
        for form in ("chunk 2", "option"):
            s = Sketch()
            axis = s.add_line((60, -40), (60, 40), linetype="construction")
            s.add_constraint("fix", [axis.id])
            a = s.add_arc((20, 0), 10, -sweep / 2, sweep / 2)
            m = s.add_arc((100, 0), 10, math.pi - sweep / 2, math.pi + sweep / 2)
            if form == "chunk 2":
                s.add_constraint("symmetric", [a.id, m.id, axis.id])
                report = solve_sketch(s)
                named, dof, status = list(report.redundant) + list(report.conflicting), report.dof, report.status
            else:
                backend = build_backend(s)
                sk = backend._sketch
                line_id = backend._curve(axis.id, "line")[1]
                sk.symmetric_line(backend._points[f"{a.id}.center"], backend._points[f"{m.id}.center"], line_id)
                sk.symmetric_line(backend._points[f"{a.id}.start"], backend._points[f"{m.id}.end"], line_id)
                common = sk.add_param(sweep)
                pa, pm = backend._params[a.id], backend._params[m.id]
                sk.difference(pa[3], pa[4], common)
                sk.difference(pm[3], pm[4], common)
                d = sk.diagnose()
                status = sk.solve()
                d2 = sk.diagnose()
                named, dof = list(d.redundant) + list(d.conflicting) + list(d2.redundant) + list(d2.conflicting), int(d2.dof)
            (named_chunk2 if form == "chunk 2" else named_option)[degrees] = (named, dof, status)
    for degrees in named_chunk2:
        n2, d2, s2 = named_chunk2[degrees]
        no, do, so = named_option[degrees]
        print(f"  sweep {degrees:3d} degrees: chunk 2's form dof {d2} (5 expected: the arc's own), named {n2 or 'nothing'}; "
              f"the option dof {do}, named {no or 'nothing'}")
    return [d for d, (n, _dof, _s) in named_chunk2.items() if n], [d for d, (n, _dof, _s) in named_option.items() if n]


def main() -> None:
    named = q1_forms()
    q2_timing()
    named += q3_circular()
    named += q4_mirrors()
    bad_chunk2, bad_option = q5_arc_sweeps()
    print(f"  sweeps where chunk 2's arc mirror form is named: {bad_chunk2}; where the option is: {bad_option or 'none'}")
    print("== stop rule ==")
    print(f"  named on a pattern or mirror form: {named or 'nothing'}"
          + (f"; the arc's mirror form is named at {bad_chunk2} degrees only: a false redundancy, THE STOP RULE IS MET"
             if bad_chunk2 else "; the stop rule is not met"))


if __name__ == "__main__":
    main()
