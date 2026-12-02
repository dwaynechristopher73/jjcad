"""The sketch Offset: the geometry and the model operation (Phase 2 chunk 5
item 5; reference 6.5, 14.13; U21, U36, U41; no Qt).

The method is spike F's (``tools/spikes/sketch_offset.py``; STATUS.md,
"Chunk 5 spikes", F):

- the **chain**: every curve joined end to end to the picked one by
  point-to-point coincidents, in travel order from the pick (``chain_from``;
  6.5: "whole connected chain auto-selected"); a branch or a free end ends
  it; a circle, an ellipse or a closed spline is a closed chain of one;
- the **analytic offset** is the result: a line shifted, an arc or a circle
  concentric at the radius plus or minus the distance, a tangent joint kept
  by construction, a corner met at the crossing of the two offset curves as
  extended that lies nearest the joint (within 7.1e-15 mm of the hand
  answer for the bracket and the card holder); a positive distance lies to
  the right of the chain's travel (outward for a counter-clockwise loop),
  ``side`` chooses;
- an **ellipse or a spline** (and an elliptical arc or an exploded
  letter's B-spline) is offset as OCCT's equidistant curve sampled at
  ``SAMPLES`` points and fitted as a fit-point spline (U41; spike F: the
  20 x 10 ellipse by 3 mm within 2.2e-4 mm of the true curve at 96
  samples, the S spline within 3.2e-5); its corner with a neighbour is met
  at the crossing of the two offset curves (OCCT), the corner point made
  an exact fit point; on the outside of a convex corner, where the two
  offset curves stand apart, each is carried on until they meet at a sharp
  corner, the spline's offset straight on along its end tangent (decision
  213, Confirm row U107; ``_meet_outside``): the copy stays one fit-point
  spline, its straight tail sampled with the rest;
- a **self-crossing** result of a closed line-and-arc chain (an inward
  offset larger than half a width) is found by a box-sweep crossing check
  and the reversed-piece test, cut at its crossings, and Clipper2's union
  of the raw offset (through ``pyclipr``, Positive fill for a
  counter-clockwise chain) decides which pieces survive: one kept when
  exactly one of its two side points lies inside the union; two kept
  pieces that overlap or abut on one line are merged; nothing left is refused with
  a message (the 20 x 10 rectangle inward by 5 or 7);
- the **result**: the copy curves joined end to end by badge-less
  coincidents, one composite constraint ``offset`` [source curves...,
  copy curves...] whose ``params`` record the chain (``sources``, each
  copy's source ``of``, ``reversed``, ``closed``), the ``side`` and the
  ``distance``, drawn as one badge midway between the chains, and the
  **offset dimension**, a ``distance`` dimension on the link (its one
  reference the constraint's ID, schema 7) driving the link's shared
  distance; delete the badge and the copy is free geometry and the
  dimension goes; delete the dimension and the link stays with its
  distance free; ``add_offset_dimension`` puts it back (6.5, 14.13).

In the solver (``jjcad.solver.planegcs_backend``, ``_c_offset``) a line
copy is parallel to its source at the shared distance, an arc or circle
copy concentric with its radius the distance apart, an open end held on
the perpendicular (or the radius) through the source's end; an ellipse's
or a spline's copy is held as constants and re-fitted from the solved
source after every solve (``refit``: PlaneGCS has no equidistant), so it
follows its source and adds no degrees of freedom.
"""

from __future__ import annotations

import math
from collections.abc import Collection
from typing import Any, NamedTuple

from jjcad.core.sketch import splines
from jjcad.core.sketch.entity_types import spec_of
from jjcad.core.sketch.model import Arc, BSpline, Circle, Constraint, Ellipse, EllipseArc, Entity, Line, Sketch, SketchError, Spline
from jjcad.core.sketch.regions import intersections

TAU = 2 * math.pi
EXTENT = 1e4  # mm: a line as extended, for OCCT (geometry2d.EXTENT)
MEET_TOLERANCE = 1e-9  # mm: two copy ends this close meet (a tangent joint keeps meeting by construction)
SIDE_POINT = 1e-3  # mm: a piece's two side points for the survival test (spike F, SIDE)
CLIPPER_SCALE = 10**6  # Clipper2's integer grid: a millionth of a millimetre (spike F)
CLIPPER_SEGMENTS = 256  # segments per arc in the raw offset's polygon for the union (spike F)
SAMPLES = 96  # equidistant samples per ellipse or spline copy (U41; spike F: 2.2e-4 mm on the 20 x 10 ellipse by 3)
INTERSECTION_TOLERANCE = 1e-7  # OCCT's curve-curve intersection (regions.py)
ANALYTIC = ("line", "arc")


class Chain(NamedTuple):
    """The curves joined end to end to a pick, in travel order."""

    ids: list[str]
    reversed: list[bool]  # each traversed from its end to its start
    closed: bool


class OffsetResult(NamedTuple):
    constraint_id: str
    copies: list[str]
    dimension_id: str  # "" when made without one
    chain: Chain


# -- the chain ---------------------------------------------------------------------------------------------------


def _roles(sketch: Sketch, entity_id: str) -> tuple[str, ...]:
    entity = sketch.entities[entity_id]
    return spec_of(entity).end_roles_of(entity)


def _is_curve_end(sketch: Sketch, ref: str) -> bool:
    entity_id, sep, role = ref.partition(".")
    entity = sketch.entities.get(entity_id)
    return bool(sep) and entity is not None and spec_of(entity).is_curve and role in spec_of(entity).end_roles_of(entity)


def _offsettable(entity: Entity | None) -> bool:
    return isinstance(entity, (Line, Arc, Circle, Ellipse, EllipseArc, Spline, BSpline))


def chain_from(sketch: Sketch, entity_id: str) -> Chain:
    """The chain the pick selects whole (6.5): along point-to-point joints between curve ends, stopped by a free
    end or a branch; a closed curve is a chain of one."""
    entity = sketch.entities.get(entity_id)
    if not _offsettable(entity):
        raise SketchError("Pick a line, an arc, a circle, an ellipse or a spline to offset")
    roles = _roles(sketch, entity_id)
    if not roles:
        return Chain([entity_id], [False], True)
    groups = sketch.joined_points()

    def partner(ref: str) -> str | None:
        group = groups.get(ref)
        if group is None:
            return None
        others = [r for r, g in groups.items() if g == group and r != ref and _is_curve_end(sketch, r) and _offsettable(sketch.entities[r.partition(".")[0]])]
        return others[0] if len(others) == 1 else None

    ids, revs, closed = [entity_id], [False], False
    current, rev = entity_id, False
    while True:  # forward from the pick's exit end
        exit_role = _roles(sketch, current)[0 if rev else 1]
        found = partner(f"{current}.{exit_role}")
        if found is None:
            break
        next_id, role = found.partition(".")[::2]
        if next_id == entity_id:
            closed = role == roles[0]
            break
        if next_id in ids:
            break
        next_roles = _roles(sketch, next_id)
        rev = role == next_roles[1]  # entered at its end: traversed backwards
        ids.append(next_id)
        revs.append(rev)
        current = next_id
    if not closed:
        current, rev = entity_id, False
        while True:  # backward from the pick's entry end
            entry_role = _roles(sketch, current)[1 if rev else 0]
            found = partner(f"{current}.{entry_role}")
            if found is None:
                break
            prev_id, role = found.partition(".")[::2]
            if prev_id in ids:
                break
            prev_roles = _roles(sketch, prev_id)
            rev = role == prev_roles[0]  # its start meets us: it is traversed backwards
            ids.insert(0, prev_id)
            revs.insert(0, rev)
            current = prev_id
    return Chain(ids, revs, closed)


# -- pieces: a line, an arc (travel from t0 to t1, clockwise when t1 < t0) or an OCCT curve ------------------------


class _Piece:
    def __init__(self, kind: str, source: int, linetype: str, **fields: Any) -> None:
        self.kind, self.source, self.linetype = kind, source, linetype
        self.a = self.b = self.c = None
        self.r = self.t0 = self.t1 = 0.0
        self.geom = None  # a curve piece: the Geom2d curve (the offset curve once moved), travelled by ``rev``
        self.u0 = self.u1 = 0.0
        self.rev = False
        self.closed = False
        self.corner_start: tuple[float, float] | None = None  # a curve piece's exact corner points, once met
        self.corner_end: tuple[float, float] | None = None
        self.tail_start: tuple[float, float] | None = None  # the curve's own end, where a straight tail runs on to that corner (``_meet_outside``)
        self.tail_end: tuple[float, float] | None = None
        for key, value in fields.items():
            setattr(self, key, value)

    def copy(self) -> _Piece:
        return _Piece(self.kind, self.source, self.linetype, a=self.a, b=self.b, c=self.c, r=self.r, t0=self.t0, t1=self.t1, geom=self.geom,
                      u0=self.u0, u1=self.u1, rev=self.rev, closed=self.closed, corner_start=self.corner_start, corner_end=self.corner_end,
                      tail_start=self.tail_start, tail_end=self.tail_end)

    @property
    def ccw(self) -> bool:
        return self.t1 > self.t0

    def _value(self, u: float) -> tuple[float, float]:
        p = self.geom.Value(float(u))
        return (p.X(), p.Y())

    def start(self) -> tuple[float, float]:
        if self.kind == "line":
            return self.a
        if self.kind == "arc":
            return (self.c[0] + self.r * math.cos(self.t0), self.c[1] + self.r * math.sin(self.t0))
        return self.corner_start or self._value(self.u1 if self.rev else self.u0)

    def end(self) -> tuple[float, float]:
        if self.kind == "line":
            return self.b
        if self.kind == "arc":
            return (self.c[0] + self.r * math.cos(self.t1), self.c[1] + self.r * math.sin(self.t1))
        return self.corner_end or self._value(self.u0 if self.rev else self.u1)

    def point_at(self, u: float) -> tuple[float, float]:
        """A point at the fraction ``u`` of the travel."""
        if self.kind == "line":
            return (self.a[0] + u * (self.b[0] - self.a[0]), self.a[1] + u * (self.b[1] - self.a[1]))
        if self.kind == "arc":
            t = self.t0 + u * (self.t1 - self.t0)
            return (self.c[0] + self.r * math.cos(t), self.c[1] + self.r * math.sin(t))
        return self._value(self.u1 - u * (self.u1 - self.u0) if self.rev else self.u0 + u * (self.u1 - self.u0))

    def direction(self, u: float) -> tuple[float, float]:
        """The unit travel direction at the fraction ``u``."""
        if self.kind == "line":
            dx, dy = self.b[0] - self.a[0], self.b[1] - self.a[1]
        elif self.kind == "arc":
            t = self.t0 + u * (self.t1 - self.t0)
            s = 1.0 if self.ccw else -1.0
            dx, dy = -s * math.sin(t), s * math.cos(t)
        else:
            from OCP.gp import gp_Pnt2d, gp_Vec2d

            p, v = gp_Pnt2d(), gp_Vec2d()
            self.geom.D1(self.u1 - u * (self.u1 - self.u0) if self.rev else self.u0 + u * (self.u1 - self.u0), p, v)
            dx, dy = (-v.X(), -v.Y()) if self.rev else (v.X(), v.Y())
        n = math.hypot(dx, dy) or 1.0
        return (dx / n, dy / n)

    def length(self) -> float:
        if self.kind == "line":
            return math.dist(self.a, self.b)
        if self.kind == "arc":
            return abs(self.r) * abs(self.t1 - self.t0)
        pts = self.samples(32)
        return sum(math.dist(p, q) for p, q in zip(pts, pts[1:]))

    def samples(self, n: int) -> list[tuple[float, float]]:
        """``n + 1`` points along the travel (``n`` for a closed curve piece, the start not repeated); a curve
        piece's straight tails take their share of the points (``_samples_with_tails``)."""
        if self.kind == "curve" and (self.tail_start is not None or self.tail_end is not None):
            return self._samples_with_tails(n)
        count = n if (self.kind == "curve" and self.closed) else n + 1
        pts = [self.point_at(k / n) for k in range(count)]
        if self.kind == "curve":
            if self.corner_start is not None:
                pts[0] = self.corner_start
            if self.corner_end is not None and not self.closed:
                pts[-1] = self.corner_end
        return pts

    def _samples_with_tails(self, n: int) -> list[tuple[float, float]]:
        """``n + 1`` points along a curve piece carried on to a corner at one end or both: each tail has its share of
        the ``n`` steps by its length (one at least, a quarter at most), so the fitted copy runs straight along it; the
        curve's own end and the corner are fit points, the corner exactly. A tail longer than its steps at the curve's
        own spacing is stepped from that spacing outwards (``_graded``)."""
        own = [self.point_at(k / 32) for k in range(33)]
        head = (self.tail_start, self.corner_start) if self.corner_start is not None and self.tail_start is not None else None  # curve to corner, against the travel
        tail = (self.tail_end, self.corner_end) if self.tail_end is not None and self.corner_end is not None else None  # curve to corner
        before, after = (math.dist(*head) if head else 0.0), (math.dist(*tail) if tail else 0.0)
        along = sum(math.dist(p, q) for p, q in zip(own, own[1:]))
        total = before + along + after
        k_before, k_after = (0 if length == 0.0 else min(max(1, round(n * length / total)), n // 4) for length in (before, after))
        k_own = n - k_before - k_after
        pts = [_between(*head, f) for f in reversed(_graded(k_before, before, along / k_own))] if head else []
        pts += [self.point_at(k / k_own) for k in range(k_own + 1)]
        if tail:
            pts += [_between(*tail, f) for f in _graded(k_after, after, along / k_own)]
        if head is None and self.corner_start is not None:
            pts[0] = self.corner_start
        if tail is None and self.corner_end is not None:
            pts[-1] = self.corner_end
        return pts

    def box(self) -> tuple[float, float, float, float]:
        if self.kind == "line":
            (x0, y0), (x1, y1) = self.a, self.b
            return (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
        if self.kind == "arc":
            (cx, cy), r = self.c, abs(self.r)
            return (cx - r, cy - r, cx + r, cy + r)
        pts = self.samples(32)
        return (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))


def _between(a: tuple[float, float], b: tuple[float, float], t: float) -> tuple[float, float]:
    """The point the fraction ``t`` of the way from ``a`` to ``b`` (``b`` itself at 1)."""
    return b if t >= 1.0 else (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))


def _graded(k: int, length: float, first: float) -> list[float]:
    """Where a tail's ``k`` steps end, as fractions of its ``length`` from the curve's end outwards: even steps when
    they are no longer than ``first``, the curve's own step; else steps that begin at ``first`` and grow by one ratio.
    A jump in spacing where the curve turns straight lets the fitted copy wander (measured on a 176 degree turn with
    a 115 mm tail: 9.5e-3 mm with even steps)."""
    if k <= 1 or k * first >= length:
        return [i / k for i in range(1, k + 1)]
    lo, hi = 1.0, 2.0
    while first * (hi**k - 1.0) / (hi - 1.0) < length:
        hi *= 2.0
    for _ in range(60):  # the ratio whose k steps add up to the length, by halving
        mid = (lo + hi) / 2.0
        if first * (mid**k - 1.0) / (mid - 1.0) < length:
            lo = mid
        else:
            hi = mid
    ends, run, step = [], 0.0, first
    for _ in range(k):
        run += step
        ends.append(min(run / length, 1.0))
        step *= hi
    ends[-1] = 1.0
    return ends


def _piece_of(sketch: Sketch, entity_id: str, source: int, rev: bool) -> _Piece:
    e = sketch.entities[entity_id]
    if isinstance(e, Line):
        a, b = (e.end, e.start) if rev else (e.start, e.end)
        return _Piece("line", source, e.linetype, a=a, b=b)
    if isinstance(e, Arc):
        t0, t1 = (e.end_angle, e.start_angle) if rev else (e.start_angle, e.end_angle)
        return _Piece("arc", source, e.linetype, c=e.center, r=e.radius, t0=t0, t1=t1)
    if isinstance(e, Circle):
        return _Piece("arc", source, e.linetype, c=e.center, r=e.radius, t0=0.0, t1=TAU)
    curve = spec_of(e).curve2d(e)
    return _Piece("curve", source, e.linetype, geom=curve, u0=curve.FirstParameter(), u1=curve.LastParameter(), rev=rev, closed=spec_of(e).closed_of(e))


def pieces_of(sketch: Sketch, chain: Chain) -> list[_Piece]:
    return [_piece_of(sketch, eid, i, rev) for i, (eid, rev) in enumerate(zip(chain.ids, chain.reversed))]


def _offset_piece(p: _Piece, d: float) -> _Piece:
    """The piece moved ``d`` to the right of its travel."""
    q = p.copy()
    if p.kind == "line":
        ux, uy = p.direction(0.0)
        q.a = (p.a[0] + d * uy, p.a[1] - d * ux)
        q.b = (p.b[0] + d * uy, p.b[1] - d * ux)
    elif p.kind == "arc":
        q.r = p.r + (d if p.ccw else -d)
    else:
        from OCP.Geom2d import Geom2d_OffsetCurve

        q.geom = Geom2d_OffsetCurve(p.geom, float(-d if p.rev else d))  # OCCT's positive offset lies to the right of the curve's own travel (spike F)
    return q


def _offset_fits(p: _Piece, d: float, steps: int = 128) -> bool:
    """A curve piece can be offset by ``d`` without a cusp: 1 + d * curvature stays positive all along (an ellipse
    inward past its smallest radius of curvature would cross itself)."""
    if p.kind != "curve":
        return True
    from OCP.gp import gp_Pnt2d, gp_Vec2d

    signed = -d if p.rev else d
    for k in range(steps + 1):
        u = p.u0 + (p.u1 - p.u0) * k / steps
        pt, v1, v2 = gp_Pnt2d(), gp_Vec2d(), gp_Vec2d()
        p.geom.D2(u, pt, v1, v2)
        speed = math.hypot(v1.X(), v1.Y())
        if speed < 1e-12:
            continue
        curvature = (v1.X() * v2.Y() - v1.Y() * v2.X()) / speed**3  # positive turning left
        if 1.0 + signed * curvature <= 1e-9:
            return False
    return True


# -- corners -----------------------------------------------------------------------------------------------------


def _line_line_ext(a0, a1, b0, b1):
    (x1, y1), (x2, y2), (x3, y3), (x4, y4) = a0, a1, b0, b1
    den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(den) < 1e-15:
        return []
    t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
    return [(x1 + t * (x2 - x1), y1 + t * (y2 - y1))]


def _line_circle_ext(a0, a1, c, r):
    (x1, y1), (x2, y2) = a0, a1
    dx, dy = x2 - x1, y2 - y1
    qa = dx * dx + dy * dy
    foot = ((c[0] - x1) * dx + (c[1] - y1) * dy) / qa
    fx, fy = x1 + foot * dx, y1 + foot * dy
    h2 = r * r - ((fx - c[0]) ** 2 + (fy - c[1]) ** 2)
    if h2 < -1e-18:
        return []
    h = math.sqrt(max(h2, 0.0)) / math.sqrt(qa)
    return [(fx - h * dx, fy - h * dy), (fx + h * dx, fy + h * dy)]


def _circle_circle_ext(c0, r0, c1, r1):
    d = math.dist(c0, c1)
    r0, r1 = abs(r0), abs(r1)
    if d < 1e-15 or d > r0 + r1 + 1e-12 or d < abs(r0 - r1) - 1e-12:
        return []
    k = (r0 * r0 - r1 * r1 + d * d) / (2 * d)
    h = math.sqrt(max(r0 * r0 - k * k, 0.0))
    mx, my = c0[0] + k * (c1[0] - c0[0]) / d, c0[1] + k * (c1[1] - c0[1]) / d
    return [(mx + h * (c1[1] - c0[1]) / d, my - h * (c1[0] - c0[0]) / d), (mx - h * (c1[1] - c0[1]) / d, my + h * (c1[0] - c0[0]) / d)]


def _analytic_crossings(p: _Piece, q: _Piece) -> list[tuple[float, float]]:
    """Where two line or arc pieces cross as extended (a line continued both ways, an arc completed)."""
    if p.kind == "line" and q.kind == "line":
        return _line_line_ext(p.a, p.b, q.a, q.b)
    if p.kind == "line":
        return _line_circle_ext(p.a, p.b, q.c, q.r)
    if q.kind == "line":
        return _line_circle_ext(q.a, q.b, p.c, p.r)
    return _circle_circle_ext(p.c, p.r, q.c, q.r)


def _set_end(p: _Piece, xy: tuple[float, float], at_end: bool) -> None:
    if p.kind == "line":
        if at_end:
            p.b = xy
        else:
            p.a = xy
        return
    t = math.atan2(xy[1] - p.c[1], xy[0] - p.c[0])
    if p.r < 0:
        t += math.pi
    old = p.t1 if at_end else p.t0
    t += TAU * round((old - t) / TAU)  # the angle nearest the old one: the sweep keeps its sense
    if at_end:
        p.t1 = t
    else:
        p.t0 = t


def _adaptor(p: _Piece):
    """An OCCT adaptor of a piece as extended (a line both ways, an arc completed) or, for a curve, as it is."""
    from OCP.Geom2d import Geom2d_Circle, Geom2d_Line, Geom2d_TrimmedCurve
    from OCP.Geom2dAdaptor import Geom2dAdaptor_Curve
    from OCP.gp import gp_Ax2d, gp_Dir2d, gp_Pnt2d

    if p.kind == "line":
        ux, uy = p.direction(0.0)
        line = Geom2d_TrimmedCurve(Geom2d_Line(gp_Pnt2d(*p.a), gp_Dir2d(ux, uy)), -EXTENT, EXTENT)
        return Geom2dAdaptor_Curve(line)
    if p.kind == "arc":
        return Geom2dAdaptor_Curve(Geom2d_Circle(gp_Ax2d(gp_Pnt2d(*p.c), gp_Dir2d(1.0, 0.0)), abs(p.r)))
    return Geom2dAdaptor_Curve(p.geom, p.u0, p.u1)


def _intersections(*adaptors):
    """OCCT's intersection of two curves, or of one curve with itself."""
    from OCP.Geom2dInt import Geom2dInt_GInter

    return Geom2dInt_GInter(*adaptors, INTERSECTION_TOLERANCE, INTERSECTION_TOLERANCE)


def _occt_crossings(p: _Piece, q: _Piece) -> list[tuple[tuple[float, float], float, float]]:
    """(point, parameter on p, parameter on q) where the two pieces cross, by OCCT."""
    found = _intersections(_adaptor(p), _adaptor(q))
    out = []
    if found.IsDone():
        for k in range(1, found.NbPoints() + 1):
            point = found.Point(k)
            out.append(((point.Value().X(), point.Value().Y()), point.ParamOnFirst(), point.ParamOnSecond()))
    return out


def _self_crossings(p: _Piece) -> list[tuple[tuple[float, float], float, float]]:
    """(point, the parameter where the piece's travel ends, the parameter where it starts) where a curve piece
    crosses itself, by OCCT: the inside of the corner where one curve's two ends meet (a spline whose ends are joined
    to each other, chunk 6b item F17), whose offset runs past itself there."""
    found = _intersections(_adaptor(p))
    out = []
    if found.IsDone():
        for k in range(1, found.NbPoints() + 1):
            point = found.Point(k)
            lo, hi = sorted((point.ParamOnFirst(), point.ParamOnSecond()))
            out.append(((point.Value().X(), point.Value().Y()), *((lo, hi) if p.rev else (hi, lo))))
    return out


def _meet_outside(a: _Piece, b: _Piece, joint: tuple[float, float]) -> bool:
    """The outside of a convex corner next to a curve piece (decision 213, Confirm row U107: Autodesk's pages name
    no rule for a sketch offset's corner): ``a``'s end and ``b``'s start are carried on until they meet at a sharp
    corner, a curve piece straight on along its end tangent (its tail), a line continued, an arc completed; the
    crossing nearest the source joint, never behind a curve's end. False, nothing changed, when they do not meet."""
    tails: list[tuple[tuple[float, float], tuple[float, float]]] = []  # (the curve's own end, the way its tail runs)
    for piece, at_end in ((a, True), (b, False)):
        if piece.kind == "curve":
            ux, uy = piece.direction(1.0 if at_end else 0.0)
            tails.append((piece.end(), (ux, uy)) if at_end else (piece.start(), (-ux, -uy)))
    (origin, (ux, uy)), other = tails[0], (b if a.kind == "curve" else a)
    onward = (origin[0] + ux, origin[1] + uy)
    if len(tails) == 2:
        (origin_b, (vx, vy)) = tails[1]
        found = _line_line_ext(origin, onward, origin_b, (origin_b[0] + vx, origin_b[1] + vy))
    elif other.kind == "line":
        found = _line_line_ext(origin, onward, other.a, other.b)
    else:
        found = _line_circle_ext(origin, onward, other.c, other.r)
    found = [xy for xy in found if all((xy[0] - ox) * dx + (xy[1] - oy) * dy >= -MEET_TOLERANCE for (ox, oy), (dx, dy) in tails)]
    if not found:
        return False
    meet = min(found, key=lambda xy: math.dist(xy, joint))
    for piece, at_end in ((a, True), (b, False)):
        if piece.kind in ANALYTIC:
            _set_end(piece, meet, at_end)
            meet = piece.end() if at_end else piece.start()  # exactly on the analytic piece
    for piece, at_end in ((a, True), (b, False)):
        if piece.kind == "curve":
            own = piece.end() if at_end else piece.start()
            tail = own if math.dist(own, meet) > MEET_TOLERANCE else None  # no tail when the neighbour comes to the curve's very end
            if at_end:
                piece.tail_end, piece.corner_end = tail, meet
            else:
                piece.tail_start, piece.corner_start = tail, meet
    return True


def _meet(a: _Piece, b: _Piece, joint: tuple[float, float], noun: str, outside: bool = False) -> None:
    """Met at the crossing of the two offset pieces nearest the source joint: ``a``'s end and ``b``'s start move
    there (a tangent joint already meets). ``outside``: the offset lies on the outside of a convex corner, where
    the two pieces stand apart and a curve piece is carried on to the corner (``_meet_outside``)."""
    if math.dist(a.end(), b.start()) <= MEET_TOLERANCE:
        return
    if a.kind in ANALYTIC and b.kind in ANALYTIC:
        found = _analytic_crossings(a, b)
        if not found:
            raise SketchError(f"The chain cannot be offset that far: its corner at {noun} no longer meets")
        meet = min(found, key=lambda xy: math.dist(xy, joint))
        _set_end(a, meet, True)
        _set_end(b, meet, False)
        return
    if outside and _meet_outside(a, b, joint):
        return
    found = _self_crossings(a) if a is b else _occt_crossings(a, b)
    if not found:
        advice = "" if a is b else " (offset the curve on its own)"  # one curve whose ends meet is on its own already (F17)
        raise SketchError(f"The chain cannot be offset that way: the corner at {noun} does not meet{advice}")
    point, ua, ub = min(found, key=lambda f: math.dist(f[0], joint))
    if a.kind in ANALYTIC:
        _set_end(a, point, True)
        point = a.end()  # exactly on the analytic piece
    else:
        if a.rev:
            a.u0 = ua
        else:
            a.u1 = ua
    if b.kind in ANALYTIC:
        _set_end(b, point, False)
        point = b.start()
    else:
        if b.rev:
            b.u1 = ub
        else:
            b.u0 = ub
    if a.kind == "curve":
        a.corner_end = point
    if b.kind == "curve":
        b.corner_start = point


def raw_offset(sketch: Sketch, chain: Chain, pieces: list[_Piece], d: float) -> list[_Piece]:
    """Every piece moved and every joint met (not yet cleaned)."""
    for p in pieces:
        if not _offset_fits(p, d):
            noun = spec_of(sketch.entities[chain.ids[p.source]]).noun
            raise SketchError(f"The {noun} cannot be offset that far on that side: the offset curve would cross itself")
    out = [_offset_piece(p, d) for p in pieces]
    n = len(pieces)
    for i in range(n if chain.closed else n - 1):
        j = (i + 1) % n
        if n == 1 and out[0].kind == "curve" and out[0].closed:
            break
        joint = pieces[i].end()
        (ax, ay), (bx, by) = pieces[i].direction(1.0), pieces[j].direction(0.0)
        outside = (ax * by - ay * bx) * d > 0  # a turn to the left offset to the right, or a turn to the right offset to the left
        _meet(out[i], out[j], joint, _joint_noun(sketch, chain, i, j), outside)
    return out


def _joint_noun(sketch: Sketch, chain: Chain, i: int, j: int) -> str:
    a, b = sketch.entities[chain.ids[i]], sketch.entities[chain.ids[j]]
    if i == j:
        return f"the {spec_of(a).noun}'s two ends"
    return f"the {spec_of(a).noun} and the {spec_of(b).noun}"


# -- self-crossing results (spike F question 3) ----------------------------------------------------------------


def _as_model(p: _Piece) -> Entity:
    if p.kind == "line":
        return Line("?", start=p.a, end=p.b)
    t0, t1 = (p.t0, p.t1) if p.ccw else (p.t1, p.t0)
    return Arc("?", center=p.c, radius=p.r, start_angle=t0, end_angle=t1)


def _crossings(offset: list[_Piece], closed: bool) -> list[tuple[int, int, tuple[float, float]]]:
    """(i, j, point) for every crossing of two pieces that are not neighbours, by a sweep over x (spike F)."""
    n = len(offset)
    models = [_as_model(p) for p in offset]
    boxes = [p.box() for p in offset]
    order = sorted(range(n), key=lambda k: boxes[k][0])
    active: list[int] = []
    pairs = []
    for i in order:
        active = [j for j in active if boxes[j][2] + 1e-9 >= boxes[i][0]]
        pairs.extend((min(i, j), max(i, j)) for j in active if boxes[j][1] <= boxes[i][3] + 1e-9 and boxes[i][1] <= boxes[j][3] + 1e-9)
        active.append(i)
    out = []
    for i, j in pairs:
        if j == i + 1 or (closed and i == 0 and j == n - 1):
            continue
        for xy in intersections(models[i], models[j]):
            out.append((i, j, xy))
    return out


def _reversed_pieces(chain: list[_Piece], offset: list[_Piece]) -> list[int]:
    """Pieces whose travel turned round: a line now pointing back, an arc whose radius fell through zero."""
    out = []
    for i, (p, q) in enumerate(zip(chain, offset)):
        if p.kind == "line":
            u, v = p.direction(0.0), (q.b[0] - q.a[0], q.b[1] - q.a[1])
            if u[0] * v[0] + u[1] * v[1] <= 1e-12:
                out.append(i)
        elif q.r <= 1e-12 or (q.t1 - q.t0) * (p.t1 - p.t0) <= 0:
            out.append(i)
    return out


def _split_piece(p: _Piece, points: list[tuple[float, float]]) -> list[_Piece]:
    if p.kind == "line":
        dx, dy = p.b[0] - p.a[0], p.b[1] - p.a[1]
        us = sorted(((x - p.a[0]) * dx + (y - p.a[1]) * dy) / (dx * dx + dy * dy) for x, y in points)
        cuts = [0.0] + [u for u in us if 1e-12 < u < 1 - 1e-12] + [1.0]
        return [_Piece("line", p.source, p.linetype, a=p.point_at(u0), b=p.point_at(u1)) for u0, u1 in zip(cuts, cuts[1:])]
    sweep = p.t1 - p.t0
    us = []
    for x, y in points:
        t = math.atan2(y - p.c[1], x - p.c[0])
        turned = ((t - p.t0) if sweep > 0 else (p.t0 - t)) % TAU
        us.append(turned / abs(sweep))
    cuts = [0.0] + sorted(u for u in us if 1e-12 < u < 1 - 1e-12) + [1.0]
    return [_Piece("arc", p.source, p.linetype, c=p.c, r=p.r, t0=p.t0 + u0 * sweep, t1=p.t0 + u1 * sweep) for u0, u1 in zip(cuts, cuts[1:])]


def _polygon(pieces: list[_Piece], per_arc: int) -> list[tuple[float, float]]:
    pts = []
    for p in pieces:
        n = 1 if p.kind == "line" else per_arc
        pts.extend(p.point_at(k / n) for k in range(n))
    return pts


def _signed_area(points: list[tuple[float, float]]) -> float:
    return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1])) / 2


def _inside(xy: tuple[float, float], polygons) -> bool:
    inside = False
    for poly in polygons:
        n = len(poly)
        for k in range(n):
            (x0, y0), (x1, y1) = poly[k], poly[(k + 1) % n]
            if (y0 > xy[1]) != (y1 > xy[1]) and xy[0] < x0 + (xy[1] - y0) * (x1 - x0) / (y1 - y0):
                inside = not inside
    return inside


def _survivors(pieces: list[_Piece], raw: list[_Piece], source_ccw: bool) -> list[_Piece]:
    """The pieces that bound Clipper2's union of the raw offset (Positive fill for a counter-clockwise chain,
    Negative for a clockwise one): kept when exactly one of its two side points lies inside (spike F)."""
    import numpy as np
    import pyclipr

    clipper = pyclipr.Clipper()
    clipper.scaleFactor = CLIPPER_SCALE
    clipper.addPath(np.array(_polygon(raw, CLIPPER_SEGMENTS), dtype=float), pyclipr.Subject)
    rule = pyclipr.FillRule.Positive if source_ccw else pyclipr.FillRule.Negative
    polygons = [[(float(x), float(y)) for x, y in np.asarray(path, dtype=float)] for path in clipper.execute(pyclipr.Union, rule)]
    out = []
    for p in pieces:
        (mx, my), (ux, uy) = p.point_at(0.5), p.direction(0.5)
        left, right = (mx - SIDE_POINT * uy, my + SIDE_POINT * ux), (mx + SIDE_POINT * uy, my - SIDE_POINT * ux)
        if _inside(left, polygons) != _inside(right, polygons):
            out.append(p)
    return out


def _merge_collinear(pieces: list[_Piece]) -> list[_Piece]:
    """Kept lines on one supporting line whose ranges overlap or abut become one (the dumbbell's inner sides, cut
    at the dropped bridge's crossings: a joint between collinear copies has no crossing to hold it); the merged
    piece keeps the first member's travel and source."""
    lines = [p for p in pieces if p.kind == "line"]
    others = [p for p in pieces if p.kind != "line"]
    merged: list[_Piece] = []
    used = [False] * len(lines)
    for i, p in enumerate(lines):
        if used[i]:
            continue
        ux, uy = p.direction(0.0)
        spans = [(0.0, math.dist(p.a, p.b))]
        changed = True
        while changed:
            changed = False
            for j in range(len(lines)):
                q = lines[j]
                if used[j] or j == i:
                    continue
                vx, vy = q.direction(0.0)
                if abs(ux * vy - uy * vx) > 1e-9:
                    continue
                off = (q.a[0] - p.a[0]) * -uy + (q.a[1] - p.a[1]) * ux
                if abs(off) > 1e-9:
                    continue
                s0 = (q.a[0] - p.a[0]) * ux + (q.a[1] - p.a[1]) * uy
                s1 = (q.b[0] - p.a[0]) * ux + (q.b[1] - p.a[1]) * uy
                lo_q, hi_q = min(s0, s1), max(s0, s1)
                lo, hi = min(s for s, _e in spans), max(e for _s, e in spans)
                if lo_q <= hi + 1e-9 and hi_q >= lo - 1e-9:  # overlapping or abutting
                    spans.append((lo_q, hi_q))
                    used[j] = True
                    changed = True
        used[i] = True
        lo, hi = min(s for s, _e in spans), max(e for _s, e in spans)
        merged.append(_Piece("line", p.source, p.linetype, a=(p.a[0] + lo * ux, p.a[1] + lo * uy), b=(p.a[0] + hi * ux, p.a[1] + hi * uy)))
    return merged + others


def clean(pieces: list[_Piece], raw: list[_Piece], closed: bool, distance: float) -> list[_Piece]:
    """The pieces of the raw offset that survive: the raw offset itself when nothing crosses and nothing turned
    round; else, for a closed line-and-arc chain, what Clipper2's union keeps; refused when nothing is left."""
    if any(p.kind == "curve" for p in raw):
        return raw
    crossings = _crossings(raw, closed)
    reversed_ = _reversed_pieces(pieces, raw)
    if not crossings and not reversed_:
        return raw
    if not closed:
        raise SketchError(f"The chain cannot be offset by {_mm(distance)} on that side: the offset would cross itself")
    cuts: dict[int, list] = {}
    for i, j, xy in crossings:
        cuts.setdefault(i, []).append(xy)
        cuts.setdefault(j, []).append(xy)
    split = [piece for i, p in enumerate(raw) for piece in _split_piece(p, cuts.get(i, []))]
    source_ccw = _signed_area(_polygon(pieces, 16)) > 0
    kept = [p for p in _merge_collinear(_survivors(split, raw, source_ccw)) if p.length() > MEET_TOLERANCE and (p.kind == "line" or p.r > MEET_TOLERANCE)]
    if not kept:
        raise SketchError(f"Nothing is left of the chain offset by {_mm(distance)} on that side: the offset is larger than half its width")
    return kept


def _mm(value: float) -> str:
    text = f"{value:.4f}".rstrip("0").rstrip(".")
    return f"{text or '0'} mm"


# -- the entities, the joints, the link and the dimension --------------------------------------------------------


def _entity_of_piece(sketch: Sketch | None, p: _Piece, new_id: str = "?") -> Entity:
    """A model entity for a piece (added to ``sketch`` when given, else free-standing for a preview)."""
    if p.kind == "line":
        return sketch.add_line(p.a, p.b, p.linetype) if sketch is not None else Line(new_id, p.linetype, start=p.a, end=p.b)
    if p.kind == "arc":
        if abs(abs(p.t1 - p.t0) - TAU) <= 1e-9:
            return sketch.add_circle(p.c, p.r, p.linetype) if sketch is not None else Circle(new_id, p.linetype, center=p.c, radius=p.r)
        t0, t1 = (p.t0, p.t1) if p.ccw else (p.t1, p.t0)
        return sketch.add_arc(p.c, p.r, t0, t1, p.linetype) if sketch is not None else Arc(new_id, p.linetype, center=p.c, radius=p.r, start_angle=t0, end_angle=t1)
    fit = p.samples(SAMPLES)
    if sketch is not None:
        from jjcad.core.sketch.curve_types import make_spline

        return make_spline(sketch, fit, p.closed, p.linetype)
    made = splines.interpolate(fit, p.closed)
    return Spline(new_id, p.linetype, fit=fit, closed=p.closed, params=made.params, knots=made.knots, mults=made.mults, poles=made.poles, degree=made.degree)


def _end_points(entity: Entity) -> dict[str, tuple[float, float]]:
    roles = spec_of(entity).end_roles_of(entity)
    points = entity.points()
    return {f"{entity.id}.{role}": points[role] for role in roles}


def _join_copies(sketch: Sketch, copies: list[str]) -> None:
    """Badge-less coincidents between copy ends that meet (the chain's joints, cyclic for a loop; the crossings of
    a cleaned result; one copy's own two ends, the copy of a spline whose ends are joined to each other, F17)."""
    ends = [(ref, xy) for cid in copies for ref, xy in _end_points(sketch.entities[cid]).items()]
    for i, (ref_a, a) in enumerate(ends):
        for ref_b, b in ends[i + 1:]:
            if math.dist(a, b) <= MEET_TOLERANCE:
                sketch.add_constraint("coincident", [ref_a, ref_b], badge=False)


def offset_entities(sketch: Sketch, entity_id: str, distance: float, side: int, allocate=None, expr: str = "", dimension: bool = True) -> OffsetResult:
    """Offset the chain of ``entity_id`` by ``distance`` (millimetres, more than zero) to ``side`` (+1: the right
    of the chain's travel, -1: the left): the copies, their joints, the ``offset`` link with its badge and, unless
    ``dimension`` is False, the offset dimension (its d-number from ``allocate``, its expression ``expr``)."""
    if distance <= 0:
        raise SketchError("The offset distance must be more than zero; the side chooses the direction")
    chain = chain_from(sketch, entity_id)
    pieces = pieces_of(sketch, chain)
    d = distance if side > 0 else -distance
    raw = raw_offset(sketch, chain, pieces, d)
    kept = clean(pieces, raw, chain.closed, distance)
    copies = [_entity_of_piece(sketch, p).id for p in kept]
    _join_copies(sketch, copies)
    params = {"sources": len(chain.ids), "of": [p.source for p in kept], "reversed": list(chain.reversed), "closed": chain.closed,
              "side": 1 if side > 0 else -1, "distance": float(distance)}
    link = sketch.add_constraint("offset", [*chain.ids, *copies], params=params)
    made = add_offset_dimension(sketch, link.id, distance, expr, allocate) if dimension else None
    return OffsetResult(link.id, copies, made.id if made is not None else "", chain)


def add_offset_dimension(sketch: Sketch, link_id: str, value: float | None = None, expr: str = "", allocate=None):
    """The offset dimension of a link: a ``distance`` dimension on the link driving its shared distance (6.5:
    right-click the badge, Add Offset Dimension puts it back); refused when the link has one."""
    link = sketch.constraints.get(link_id)
    if link is None or link.type != "offset":
        raise SketchError("Select an offset badge to add its dimension")
    if dimension_of(sketch, link_id) is not None:
        raise SketchError("This offset already has its dimension")
    if value is None:
        value = float(link.params.get("distance", measure(sketch, link)))
    made = sketch.add_dimension("distance", [link_id], float(value), expr=expr.strip(), dimension_id=allocate() if allocate is not None else None)
    made.text_offset = (0.0, 0.0)  # on the dimension line, midway between the chains
    return made


def dimension_of(sketch: Sketch, link_id: str):
    return next((d for d in sketch.dimensions.values() if d.refs == [link_id]), None)


def preview_entities(sketch: Sketch, entity_id: str, distance: float, side: int) -> list[Entity]:
    """The copies an offset would make, as free-standing entities for the preview; the sketch is not changed."""
    if distance <= 0:
        return []
    chain = chain_from(sketch, entity_id)
    pieces = pieces_of(sketch, chain)
    raw = raw_offset(sketch, chain, pieces, distance if side > 0 else -distance)
    return [_entity_of_piece(None, p, f"?{k}") for k, p in enumerate(clean(pieces, raw, chain.closed, distance))]


def side_of(sketch: Sketch, chain: Chain, point: tuple[float, float]) -> int:
    """+1 when ``point`` lies to the right of the chain's travel at its nearest piece, else -1 (the cursor's side)."""
    best = None
    for p in pieces_of(sketch, chain):
        for k in range(33):
            u = k / 32
            xy = p.point_at(u)
            d = math.dist(xy, point)
            if best is None or d < best[0]:
                best = (d, xy, p.direction(u))
    if best is None:
        return 1
    _d, (x, y), (ux, uy) = best
    cross = ux * (point[1] - y) - uy * (point[0] - x)
    return -1 if cross > 0 else 1


# -- the link: its sources and copies, the dimension's points, the badge, the measure, the re-fit ---------------


def members(link: Constraint) -> tuple[list[str], list[str], list[int]]:
    """(source IDs, copy IDs, each copy's source index) of an ``offset`` link."""
    n = int(link.params.get("sources", len(link.refs) // 2))
    sources, copies = list(link.refs[:n]), list(link.refs[n:])
    of = [int(i) for i in link.params.get("of", range(len(copies)))]
    return sources, copies, of


def _pair(sketch: Sketch, link: Constraint, which: str = "first") -> tuple[Entity, Entity] | None:
    """A (source, copy) pair to measure or mark: the first line pair, else the first round pair, else the first
    pair; ``which == "middle"`` starts from the chain's middle source."""
    sources, copies, of = members(link)
    if not copies:
        return None
    order = list(range(len(sources)))
    if which == "middle":
        order = order[len(order) // 2:] + order[: len(order) // 2]
    candidates = []
    for i in order:
        for k, copy in enumerate(copies):
            if of[k] == i and sources[i] in sketch.entities and copy in sketch.entities:
                candidates.append((sketch.entities[sources[i]], sketch.entities[copy]))
    for kinds in ((Line,), (Arc, Circle), (Entity,)):
        for source, copy in candidates:
            if isinstance(source, kinds) and isinstance(copy, kinds) and (kinds != (Line,) or isinstance(copy, Line)):
                return source, copy
    return candidates[0] if candidates else None


def _foot(source: Entity, copy: Entity, at: tuple[float, float]) -> tuple[float, float]:
    """The point of the copy that stands for ``at`` on the source: the perpendicular foot on a line copy, the
    radial point on a round copy, the nearest point on a curve copy."""
    if isinstance(copy, Line):
        (x0, y0), (x1, y1) = copy.start, copy.end
        dx, dy = x1 - x0, y1 - y0
        t = ((at[0] - x0) * dx + (at[1] - y0) * dy) / (dx * dx + dy * dy)
        return (x0 + t * dx, y0 + t * dy)
    if isinstance(copy, (Arc, Circle)):
        cx, cy = copy.center
        d = math.hypot(at[0] - cx, at[1] - cy) or 1.0
        return (cx + (at[0] - cx) * copy.radius / d, cy + (at[1] - cy) * copy.radius / d)
    from OCP.Geom2dAPI import Geom2dAPI_ProjectPointOnCurve
    from OCP.gp import gp_Pnt2d

    projector = Geom2dAPI_ProjectPointOnCurve(gp_Pnt2d(*at), spec_of(copy).curve2d(copy))
    if projector.NbPoints():
        p = projector.NearestPoint()
        return (p.X(), p.Y())
    return at


def _source_point(source: Entity, u: float) -> tuple[tuple[float, float], tuple[float, float]]:
    """A point at the fraction ``u`` along a source curve and the travel direction there."""
    p = _source_piece(source)
    return p.point_at(u), p.direction(u)


def _source_piece(source: Entity) -> _Piece:
    """A source curve on its own as a piece, in its own direction."""
    return _piece_of(_holder(source), source.id, 0, False)


class _holder:
    """A one-entity stand-in for a sketch, for ``_piece_of``."""

    def __init__(self, entity: Entity) -> None:
        self.entities = {entity.id: entity}


def measured_points(sketch: Sketch, link: Constraint) -> tuple[tuple[float, float], tuple[float, float]]:
    """The two points the offset dimension runs between: a point on the first measurable source and the point of
    its copy that stands for it, the distance apart."""
    pair = _pair(sketch, link)
    if pair is None:
        raise SketchError("The offset has no copy left to measure")
    source, copy = pair
    at, _direction = _source_point(source, 0.5)
    return at, _foot(source, copy, at)


def measure(sketch: Sketch, link: Constraint) -> float:
    a, b = measured_points(sketch, link)
    return math.dist(a, b)


def badge_anchor(sketch: Sketch, link: Constraint) -> tuple[tuple[float, float], tuple[float, float]]:
    """Where the offset badge sits: midway between the chains at the middle source (a quarter along a lone
    curve, clear of the dimension), turned along the source."""
    pair = _pair(sketch, link, "middle")
    if pair is None:
        raise SketchError("The offset has no copy left")
    source, copy = pair
    at, direction = _source_point(source, _badge_fraction(link))
    foot = _foot(source, copy, at)
    return ((at[0] + foot[0]) / 2, (at[1] + foot[1]) / 2), direction


def _badge_fraction(link: Constraint) -> float:
    """How far along its source the offset badge sits: the middle, a quarter along a lone curve (U54)."""
    return 0.5 if len(members(link)[0]) > 1 else 0.25


def badge_reach(sketch: Sketch, link: Constraint) -> tuple[float, float] | None:
    """How far the offset badge may move along its source to stand clear of its dimension's text (chunk 6b item
    F21, decision 282): the source's length behind its place and ahead of it, in millimetres, so the badge stays
    beside its own curve (a line's length, an arc's, a spline's)."""
    pair = _pair(sketch, link, "middle")
    if pair is None:
        return None
    source = pair[0]
    length = _source_piece(source).length()
    u = _badge_fraction(link)
    return (u * length, (1.0 - u) * length)


def dimensions_of(sketch: Sketch, link_id: str) -> tuple[str, ...]:
    """The IDs of the offset dimensions of a link (none once its dimension is deleted, 6.5)."""
    return tuple(d.id for d in sketch.dimensions.values() if d.type == "distance" and list(d.refs) == [link_id])


def constant_copies(sketch: Sketch, link: Constraint) -> list[tuple[str, str]]:
    """(copy, source) for the copies the solver holds as constants and ``refit`` recomputes: the fit-point spline
    copies of an ellipse, an elliptical arc, a spline or a B-spline."""
    sources, copies, of = members(link)
    out = []
    for k, copy in enumerate(copies):
        source = sources[of[k]] if of[k] < len(sources) else None
        if source in sketch.entities and isinstance(sketch.entities[copy], Spline) and isinstance(sketch.entities[source], (Ellipse, EllipseArc, Spline, BSpline)):
            out.append((copy, source))
    return out


def refit(sketch: Sketch, link: Constraint) -> bool:
    """Recompute the constant copies of a link from its sources as they are now (after a solve), at the link's
    distance and side; True when a fit point moved."""
    held = constant_copies(sketch, link)
    if not held:
        return False
    sources, copies, of = members(link)
    if any(s not in sketch.entities for s in sources):
        return False
    chain = Chain(sources, [bool(r) for r in link.params.get("reversed", [False] * len(sources))], bool(link.params.get("closed", False)))
    pieces = pieces_of(sketch, chain)
    distance = float(link.params.get("distance", 0.0))
    if distance <= 0:
        return False
    try:
        raw = raw_offset(sketch, chain, pieces, distance if int(link.params.get("side", 1)) > 0 else -distance)
    except SketchError:
        return False
    moved = False
    for k, copy in enumerate(copies):
        if not any(c == copy for c, _s in held):
            continue
        piece = raw[of[k]]
        fit = piece.samples(SAMPLES)
        spline = sketch.entities[copy]
        if len(fit) == len(spline.fit) and all(math.dist(a, b) <= 1e-9 for a, b in zip(fit, spline.fit)):
            continue
        try:
            made = splines.interpolate(fit, piece.closed)
        except ValueError:
            continue
        spline.fit, spline.closed, spline.params = list(fit), piece.closed, made.params
        spline.knots, spline.mults, spline.poles, spline.degree = made.knots, made.mults, made.poles, made.degree
        moved = True
    return moved


def _apply_piece(entity: Entity, piece: _Piece) -> None:
    """Put a copy entity exactly where a recomputed piece says."""
    if isinstance(entity, Line):
        entity.start, entity.end = (float(piece.a[0]), float(piece.a[1])), (float(piece.b[0]), float(piece.b[1]))
    elif isinstance(entity, Circle):
        entity.center, entity.radius = (float(piece.c[0]), float(piece.c[1])), float(piece.r)
    elif isinstance(entity, Arc):
        t0, t1 = (piece.t0, piece.t1) if piece.ccw else (piece.t1, piece.t0)
        entity.set_geometry(piece.c, piece.r, t0, t1)
    elif isinstance(entity, Spline):
        fit = piece.samples(SAMPLES)
        made = splines.interpolate(fit, piece.closed)
        entity.fit, entity.closed, entity.params = list(fit), piece.closed, made.params
        entity.knots, entity.mults, entity.poles, entity.degree = made.knots, made.mults, made.poles, made.degree


def one_to_one(link: Constraint) -> bool:
    """Each source has its one copy: not a cleaned result, whose pieces were cut or merged."""
    sources, copies, of = members(link)
    return len(copies) == len(sources) and sorted(of) == list(range(len(sources)))


def _pieces_at(sketch: Sketch, link: Constraint, distance: float) -> list[_Piece] | None:
    """A link's sources as they are, offset ``distance`` on the link's side; None when they cannot be."""
    sources, _copies, _of = members(link)
    side = 1 if int(link.params.get("side", 1)) > 0 else -1
    chain = Chain(sources, [bool(r) for r in link.params.get("reversed", [False] * len(sources))], bool(link.params.get("closed", False)))
    try:
        return raw_offset(sketch, chain, pieces_of(sketch, chain), distance * side)
    except SketchError:
        return None


def _across(line: Line, point: Any) -> float:
    """Which side of ``line`` the point lies on, by its sign."""
    (x0, y0), (x1, y1) = line.start, line.end
    return (x1 - x0) * (point[1] - y0) - (y1 - y0) * (point[0] - x0)


def on_its_side(sketch: Sketch, link: Constraint) -> bool:
    """Whether a one-to-one link's line and arc copies lie on the side of their sources the link was made on. The solver
    holds a distance, which has no side, so a source carried past its copy meets the link from the far side and the
    solve reads ok (S35). A cleaned link, or one that cannot be offset now, has nothing to compare."""
    if not one_to_one(link):
        return True
    sources, copies, of = members(link)
    raw = _pieces_at(sketch, link, float(link.params.get("distance", 0.0)))
    if raw is None:
        return True
    for k, copy in enumerate(copies):
        entity, source, piece = sketch.entities[copy], sketch.entities[sources[of[k]]], raw[of[k]]
        if isinstance(entity, Line) and isinstance(source, Line):
            if _across(source, entity.start) * _across(source, piece.a) < 0:
                return False
        elif isinstance(entity, (Arc, Circle)) and isinstance(source, (Arc, Circle)) and (entity.radius - source.radius) * (piece.r - source.radius) < 0:
            return False
    return True


def seat_copies(sketch: Sketch, link: Constraint, distance: float, keep: Collection[str] = (), whole: bool = False) -> bool:
    """A one-to-one link's copies, those not in ``keep``, put exactly ``distance`` from its sources as they are; False,
    nothing changed, when the sources cannot be offset that far (the solver reports what it can do). A copy collapsed to
    a radius of zero or less is written for ``seat``, whose solve reports the collapse; with ``whole`` it is False too."""
    _sources, copies, of = members(link)
    raw = _pieces_at(sketch, link, distance)
    if raw is None:
        return False
    if whole and any(isinstance(sketch.entities[copy], (Arc, Circle)) and raw[of[k]].r <= 0 for k, copy in enumerate(copies)):
        return False
    for k, copy in enumerate(copies):
        if copy not in keep:
            _apply_piece(sketch.entities[copy], raw[of[k]])
    return True


def seat(sketch: Sketch) -> None:
    """Before a solve: a link whose dimension asks for a new distance has its copies put at that distance from
    the sources as they are (the move made before the solve, as a slot's sweep is, KB A9), so the solver finds
    nothing to spread over a free source: the copy moves, the source stays. A cleaned result (pieces cut or
    merged) is shifted along the normals instead and the solver finishes its corners."""
    for link in sketch.constraints.values():
        if link.type != "offset":
            continue
        dimension = dimension_of(sketch, link.id)
        current = float(link.params.get("distance", 0.0))
        target = float(dimension.value) if dimension is not None and not dimension.driven else current
        if target <= 0 or abs(target - current) <= 1e-12:
            continue
        sources, copies, of = members(link)
        if any(e not in sketch.entities for e in (*sources, *copies)):
            continue
        if one_to_one(link):
            if not seat_copies(sketch, link, target):
                continue
        else:
            delta = target - current
            for k, copy in enumerate(copies):
                entity, source = sketch.entities[copy], sketch.entities[sources[of[k]]]
                if isinstance(entity, Line) and isinstance(source, Line):
                    (x0, y0), (x1, y1) = source.start, source.end
                    n = math.hypot(x1 - x0, y1 - y0) or 1.0
                    nx, ny = (y1 - y0) / n, -(x1 - x0) / n
                    sign = 1.0 if (entity.start[0] - x0) * nx + (entity.start[1] - y0) * ny >= 0 else -1.0
                    entity.start = (entity.start[0] + sign * delta * nx, entity.start[1] + sign * delta * ny)
                    entity.end = (entity.end[0] + sign * delta * nx, entity.end[1] + sign * delta * ny)
                elif isinstance(entity, (Arc, Circle)) and isinstance(source, (Arc, Circle)):
                    entity.radius = entity.radius + (delta if entity.radius >= source.radius else -delta)
        link.params["distance"] = target
        refit(sketch, link)


def after_solve(sketch: Sketch, backend: Any, constraints: Any = None) -> bool:
    """After the geometry is written back: each link's distance follows the solver's shared parameter, and its
    constant copies are re-fitted; True when a copy changed (the caller solves once more to seat the joints).
    ``constraints``: those of the pieces the backend holds, where it holds part of the sketch (item E14c)."""
    changed = False
    reader = getattr(backend, "offset_distance", None)
    for link in list(sketch.constraints.values() if constraints is None else constraints):
        if link.type != "offset":
            continue
        if callable(reader):
            try:
                link.params["distance"] = abs(float(reader(link.id)))
            except Exception:  # noqa: BLE001 - a backend without the link (a case built another way) keeps its distance
                pass
        if refit(sketch, link):
            changed = True
    return changed


def inherit_flags(sketch: Sketch, constrained: dict[str, bool]) -> None:
    """A constant copy is as constrained as its source (it follows the source, it holds nothing of its own)."""
    for link in sketch.constraints.values():
        if link.type == "offset":
            for copy, source in constant_copies(sketch, link):
                if source in constrained:
                    constrained[copy] = constrained[source]
