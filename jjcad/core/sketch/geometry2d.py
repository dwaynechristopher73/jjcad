"""Curve geometry for the modify tools (Phase 2 chunk 5 item 2; no Qt).

Trim, Extend, Break and Fillet work on the curves *as extended*: a line
continued both ways, an arc completed to its circle, an elliptical arc to its
ellipse, a spline left as it is (reference 6.2, 6.3; plan chunk 5 item 2).
The methods are spike G's (``tools/spikes/sketch_trim.py``) and spike H's
(``tools/spikes/sketch_fillet.py``):

- crossings: analytic for lines and circles (as ``regions.py`` has them, but
  unbounded), OCCT's ``Geom2dInt_GInter`` for every other pair, each
  crossing with the place along the hovered curve (``parameter_on``) and
  whether it lies on the other curve as drawn;
- a crossing within ``END_TOLERANCE`` (1e-6 mm, the region split's node
  tolerance) of a curve's end is at the end: after a solve a joined end's
  crossing lies 0 to 7.8e-13 mm from it (spike G);
- two curves that only touch meet where one of them ends within the touch,
  if one does (``_meeting``; X20): a line drawn from a point on a circle and
  tangent to it within a micron meets it at its start, not at the foot of
  the centre on it, which lay off the line as drawn;
- ``CrossingCache``: a curve's list is made on its first hover after a commit
  and kept until the next (spike G at 400 entities: 1.4 ms for a line, an
  arc or a circle, 5.7 for an ellipse, 9.4 for a spline; a later hover a
  bisection, 0.1 us; every curve's list at once 1,078 ms, so never per
  commit);
- pieces: every type splits exactly (spike G, within 1.8e-14 mm): a line, an
  arc, a circle (an arc), an ellipse (an elliptical arc), an elliptical arc,
  a fit-point spline (OCCT's ``Segment``: its own poles and knots, its fit
  points inside the piece at their parameters, the cut points its new ends,
  never interpolated again, which moved it 0.126 mm), a B-spline;
- the fillet: the centre where the two curves offset by the radius cross
  (``Geom2d_OffsetCurve``, the curves as extended), of the candidates in the
  picked wedge (on the side of each curve where the other's picked part
  lies, X13) the one whose feet lie nearest the picks, then Newton steps on
  the two distances (touch
  points within 2.0e-12 mm of both curves, spike H); two parallel lines and a
  line through a full circle are refused before anything changes.

Parameters along a curve (``parameter_on``): a line's 0 at its start and 1 at
its end, beyond them as extended; an arc's angle from its start the way it
is drawn (clockwise for an arc turning right, a negative sweep, as the
tangent-arc tools keep it: ``angle_at``; X12), 0 to its sweep's size as
drawn, up to a full turn as extended; an elliptical arc's ellipse parameter
counter-clockwise from its start; a circle's or an ellipse's angle (or
parameter) from 0 to a full turn; a spline's or B-spline's own parameter.
So a piece, a cut-back or an extended end keeps the arc's way round, and the
start stays at 0 whichever way it turns.
"""

from __future__ import annotations

import bisect
import math
from typing import Any, NamedTuple

from jjcad.core.sketch.model import Arc, BSpline, Circle, Ellipse, EllipseArc, Entity, Line, Sketch, SketchError, Spline

TAU = 2 * math.pi
EXTENT = 1e4  # mm: a line continued both ways is cut here for OCCT (spike G)
FILLET_TOUCH = 1e-6  # mm: a fillet's circle touches each curve within this of its radius, or it is no fillet
END_TOLERANCE = 1e-6  # mm: a crossing this close to an end is at the end (the region split's NODE_TOLERANCE; spike G)
INTERSECTION_TOLERANCE = 1e-7  # mm, OCCT's curve-curve intersection (as regions.py)
PARALLEL_SIN = 1e-12  # two lines whose directions' sine is below this are parallel (spike H)


class Crossing(NamedTuple):
    """Where another curve, as extended, crosses the hovered curve as extended."""

    u: float  # the place along the hovered curve (``parameter_on``)
    point: tuple[float, float]
    other: str  # the other curve's entity ID
    on_other: bool  # the crossing lies on the other curve as drawn, not only on its extension
    touch: bool = False  # the curves only touch here, within END_TOLERANCE of each other either side: no crossing (X14)
    # Extend alone (chunk 6b item N28): "merge": ``other`` is a collinear line or an arc of the same circle ahead of the
    # end, and this is its far end, where the merged curve ends; "close": the arc's own other end, where it becomes a circle
    kind: str = ""


class Fillet(NamedTuple):
    """The rounding arc tangent to two curves (spike H)."""

    center: tuple[float, float]
    radius: float
    touch1: tuple[float, float]
    touch2: tuple[float, float]
    fits1: bool  # the touch point lies on the first curve as drawn (else on its extension)
    fits2: bool


# -- the curves as extended ------------------------------------------------------------------------------


def is_trimmable(entity: Entity) -> bool:
    """A curve the modify tools cut and that cuts others: not a point, not text (its letters are not sketch curves)."""
    from jjcad.core.sketch.entity_types import spec_of

    spec = spec_of(entity)
    return spec.is_curve and spec.curve2d is not None


def periodic(entity: Entity) -> float | None:
    """The period of a closed curve's parameter (a circle, an ellipse, a closed spline), else None."""
    if isinstance(entity, (Circle, Ellipse)):
        return TAU
    if isinstance(entity, Spline) and entity.closed:
        curve = _curve2d(entity)
        return curve.LastParameter() - curve.FirstParameter()
    return None


def _turn(entity: Entity) -> float:
    """1 for a curve whose parameter runs counter-clockwise, -1 for an arc turning right: the way ``Arc.span`` reads it."""
    return -1.0 if isinstance(entity, Arc) and entity.span[0] != entity.start_angle else 1.0


def angle_at(entity: Arc | Circle, u: float) -> float:
    """The angle at ``u`` along an arc (from its start the way it is drawn) or a circle (from 0, counter-clockwise)."""
    if isinstance(entity, Arc):
        return entity.start_angle + _turn(entity) * u
    return u


def drawn_range(entity: Entity) -> tuple[float, float]:
    """The parameters of the curve as drawn: (0, 1) for a line, (0, the sweep's size) for an arc, the whole turn for a closed curve."""
    if isinstance(entity, Line):
        return (0.0, 1.0)
    if isinstance(entity, Arc):
        return (0.0, _turn(entity) * (entity.end_angle - entity.start_angle) % TAU or TAU)
    if isinstance(entity, EllipseArc):
        return (0.0, entity.sweep)
    if isinstance(entity, (Circle, Ellipse)):
        return (0.0, TAU)
    curve = _curve2d(entity)
    return (curve.FirstParameter(), curve.LastParameter())


def end_points(entity: Entity) -> list[tuple[float, float]]:
    """The two ends of a curve as drawn; none for a closed curve."""
    if periodic(entity) is not None:
        return []
    lo, hi = drawn_range(entity)
    return [point_at(entity, lo), point_at(entity, hi)]


def _curve2d(entity: Entity) -> Any:
    from jjcad.core.sketch.entity_types import spec_of

    return spec_of(entity).curve2d(entity)


def _ellipse_parameter(center, major, minor, angle, xy) -> float:
    dx, dy = xy[0] - center[0], xy[1] - center[1]
    ux, uy = math.cos(angle), math.sin(angle)
    return math.atan2((dx * -uy + dy * ux) / minor, (dx * ux + dy * uy) / major)


def parameter_on(entity: Entity, xy: tuple[float, float]) -> float:
    """Where ``xy`` lies along ``entity`` as extended (the module note)."""
    if isinstance(entity, Line):
        (x0, y0), (x1, y1) = entity.start, entity.end
        dx, dy = x1 - x0, y1 - y0
        return ((xy[0] - x0) * dx + (xy[1] - y0) * dy) / (dx * dx + dy * dy)
    if isinstance(entity, (Arc, Circle)):
        angle = math.atan2(xy[1] - entity.center[1], xy[0] - entity.center[0])
        return _turn(entity) * (angle - angle_at(entity, 0.0)) % TAU
    if isinstance(entity, (Ellipse, EllipseArc)):
        t = _ellipse_parameter(entity.center, entity.major, entity.minor, entity.angle, xy)
        return (t - (entity.start_param if isinstance(entity, EllipseArc) else 0.0)) % TAU
    from OCP.Geom2dAPI import Geom2dAPI_ProjectPointOnCurve
    from OCP.gp import gp_Pnt2d

    projector = Geom2dAPI_ProjectPointOnCurve(gp_Pnt2d(*map(float, xy)), _curve2d(entity))
    if projector.NbPoints() == 0:
        raise SketchError(f"{entity.id}: the point is not on the curve")
    return float(projector.LowerDistanceParameter())


def point_at(entity: Entity, u: float) -> tuple[float, float]:
    """The point at ``u`` along ``entity`` as extended."""
    if isinstance(entity, Line):
        (x0, y0), (x1, y1) = entity.start, entity.end
        return (x0 + u * (x1 - x0), y0 + u * (y1 - y0))
    if isinstance(entity, (Arc, Circle)):
        a = angle_at(entity, u)
        return (entity.center[0] + entity.radius * math.cos(a), entity.center[1] + entity.radius * math.sin(a))
    if isinstance(entity, EllipseArc):
        return entity.at(entity.start_param + u)
    if isinstance(entity, Ellipse):
        return EllipseArc("", center=entity.center, major=entity.major, minor=entity.minor, angle=entity.angle).at(u)
    p = _curve2d(entity).Value(u)
    return (p.X(), p.Y())


def _length_scale(entity: Entity) -> float:
    """Millimetres per unit of ``u`` near the curve (to turn END_TOLERANCE into a parameter tolerance)."""
    if isinstance(entity, Line):
        return max(entity.length, 1e-12)
    if isinstance(entity, (Arc, Circle)):
        return entity.radius
    if isinstance(entity, (Ellipse, EllipseArc)):
        return entity.minor
    from OCP.gp import gp_Pnt2d, gp_Vec2d

    curve = _curve2d(entity)
    u0, u1 = curve.FirstParameter(), curve.LastParameter()
    p, v = gp_Pnt2d(), gp_Vec2d()
    curve.D1((u0 + u1) / 2, p, v)
    return max(math.hypot(v.X(), v.Y()), 1e-12)


class _Carrier:
    """One curve as extended, for the crossing search: analytic data for a line or a circle, else its Geom2d curve (made once)."""

    __slots__ = ("entity", "kind", "data", "_geom")

    def __init__(self, entity: Entity) -> None:
        self.entity = entity
        self._geom = None
        if isinstance(entity, Line):
            self.kind, self.data = "line", (entity.start, entity.end)
        elif isinstance(entity, (Arc, Circle)):
            self.kind, self.data = "circle", (entity.center, entity.radius)
        else:
            self.kind, self.data = "curve", None

    def geom(self) -> Any:
        if self._geom is None:
            from OCP.GCE2d import GCE2d_MakeSegment
            from OCP.gp import gp_Pnt2d

            e = self.entity
            if self.kind == "line":
                (x0, y0), (x1, y1) = e.start, e.end
                n = math.dist(e.start, e.end)
                ux, uy = (x1 - x0) / n, (y1 - y0) / n
                self._geom = GCE2d_MakeSegment(gp_Pnt2d(x0 - EXTENT * ux, y0 - EXTENT * uy), gp_Pnt2d(x1 + EXTENT * ux, y1 + EXTENT * uy)).Value()
            elif self.kind == "circle":
                from jjcad.core.sketch.entity_types import _circle2d

                self._geom = _circle2d(e.center, e.radius)
            elif isinstance(e, EllipseArc):
                from jjcad.core.sketch.curve_types import _ellipse_curve

                self._geom = _ellipse_curve(e)  # completed to its ellipse
            else:
                self._geom = _curve2d(e)
        return self._geom


Contact = tuple[tuple[float, float], bool]  # a point where two curves meet, and whether they only touch there (X14)


def _line_line(a, b) -> list[Contact]:
    (x1, y1), (x2, y2) = a
    (x3, y3), (x4, y4) = b
    den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    scale = math.dist(a[0], a[1]) * math.dist(b[0], b[1])
    if abs(den) <= PARALLEL_SIN * scale:
        return []
    t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
    return [((x1 + t * (x2 - x1), y1 + t * (y2 - y1)), False)]


def _line_circle(a, c, r) -> list[Contact]:
    """A touching line (distance from the centre within END_TOLERANCE of the radius) meets the circle once, at the foot."""
    (x1, y1), (x2, y2) = a
    dx, dy = x2 - x1, y2 - y1
    qa = dx * dx + dy * dy
    foot = ((c[0] - x1) * dx + (c[1] - y1) * dy) / qa
    fx, fy = x1 + foot * dx, y1 + foot * dy
    d = math.hypot(fx - c[0], fy - c[1])
    if d > r + END_TOLERANCE:
        return []
    if d >= r - END_TOLERANCE:
        return [((fx, fy), True)]
    h = math.sqrt(r * r - d * d) / math.sqrt(qa)
    return [((fx - h * dx, fy - h * dy), False), ((fx + h * dx, fy + h * dy), False)]


def _circle_circle(c0, r0, c1, r1) -> list[Contact]:
    """Touching circles (their centres' distance within END_TOLERANCE of the radii's sum or difference, as a touching
    line's gap is judged) meet once, on the line of centres: judged by the chord, two R10 circles 4e-7 mm into each
    other made two crossings 0.002 mm either side of the touch (X14). Circles that lie on each other within it have
    no crossing."""
    d = math.dist(c0, c1)
    if d < 1e-12 or d > r0 + r1 + END_TOLERANCE or d < abs(r0 - r1) - END_TOLERANCE or (d <= END_TOLERANCE and abs(r0 - r1) <= END_TOLERANCE):
        return []
    k = (r0 * r0 - r1 * r1 + d * d) / (2 * d)
    h2 = r0 * r0 - k * k
    mx, my = c0[0] + k * (c1[0] - c0[0]) / d, c0[1] + k * (c1[1] - c0[1]) / d
    if d >= r0 + r1 - END_TOLERANCE or d <= abs(r0 - r1) + END_TOLERANCE or h2 <= 0.0:  # touching
        return [((mx, my), True)]
    h = math.sqrt(h2)
    return [((mx + h * (c1[1] - c0[1]) / d, my - h * (c1[0] - c0[0]) / d), False), ((mx - h * (c1[1] - c0[1]) / d, my + h * (c1[0] - c0[0]) / d), False)]


def _occt(ga, gb) -> list[Contact]:
    """OCCT's crossings, each with its touch: a tangent transition, or two neighbouring crossings between which the
    curves stay within END_TOLERANCE of each other (a touch 4e-7 mm deep reads as two crossings 0.011 mm apart)."""
    from OCP.Geom2dAdaptor import Geom2dAdaptor_Curve
    from OCP.Geom2dInt import Geom2dInt_GInter

    found = Geom2dInt_GInter(Geom2dAdaptor_Curve(ga), Geom2dAdaptor_Curve(gb), INTERSECTION_TOLERANCE, INTERSECTION_TOLERANCE)
    points: list[tuple[float, tuple[float, float], bool]] = []
    if found.IsDone():
        for k in range(1, found.NbPoints() + 1):
            p = found.Point(k)
            v = p.Value()
            points.append((p.ParamOnFirst(), (v.X(), v.Y()), p.TransitionOfFirst().TransitionType().name == "IntRes2d_Touch"))
    points.sort()
    out: list[Contact] = []

    def touching(u0: float, u1: float) -> tuple[float, float] | None:  # the middle between two crossings, if the curves stay together there
        middle = ga.Value((u0 + u1) / 2)
        near = _project(gb, (middle.X(), middle.Y()))
        return (middle.X(), middle.Y()) if near is not None and near[1] <= END_TOLERANCE else None

    if ga.IsPeriodic() and len(points) >= 2 and not points[0][2] and not points[-1][2]:  # a touch across the seam (X14's review)
        seam = touching(points[-1][0], points[0][0] + ga.Period())
        if seam is not None:
            out.append((seam, True))
            points = points[1:-1]
    k = 0
    while k < len(points):
        u, xy, touch = points[k]
        if k + 1 < len(points) and not touch and not points[k + 1][2]:
            middle = touching(u, points[k + 1][0])
            if middle is not None:
                out.append((middle, True))
                k += 2
                continue
        out.append((xy, touch))
        k += 1
    return out


def _carrier_contacts(a: _Carrier, b: _Carrier) -> list[Contact]:
    if a.kind == "line" and b.kind == "line":
        return _line_line(a.data, b.data)
    if a.kind == "line" and b.kind == "circle":
        return _line_circle(a.data, *b.data)
    if a.kind == "circle" and b.kind == "line":
        return _line_circle(b.data, *a.data)
    if a.kind == "circle" and b.kind == "circle":
        return _circle_circle(a.data[0], a.data[1], b.data[0], b.data[1])
    return _occt(a.geom(), b.geom())


def _carrier_crossings(a: _Carrier, b: _Carrier) -> list[tuple[float, float]]:
    return [xy for xy, _touch in _carrier_contacts(a, b)]


def _gap(carrier: _Carrier, xy: tuple[float, float]) -> float:
    """How far ``xy`` lies from the curve as extended."""
    entity = carrier.entity
    if isinstance(entity, Line):
        (x0, y0), (x1, y1) = entity.start, entity.end
        return abs((x1 - x0) * (xy[1] - y0) - (y1 - y0) * (xy[0] - x0)) / max(entity.length, 1e-12)
    if isinstance(entity, (Arc, Circle)):
        return abs(math.dist(entity.center, xy) - entity.radius)
    found = _project(carrier.geom(), xy)
    return math.inf if found is None else found[1]


def _meeting(a: _Carrier, b: _Carrier, xy: tuple[float, float]) -> tuple[float, float]:
    """Where two curves that touch at ``xy`` meet (X20, S185): an end of either that lies on the other within
    END_TOLERANCE, the curves staying within it from that end to the touch, else ``xy``. A line drawn from a point on
    a circle and tangent to it within a micron ends there (a Coincident holds it), while the touch's one contact, the
    foot of the centre on the line, lay 0.000158 mm before its start, off the line as drawn (p2c6 step 16). Of two
    such ends, the one where the other curve is drawn, then the nearer."""
    found = []
    for owner, across in ((a, b), (b, a)):
        entity = owner.entity
        for u_end, p in zip(drawn_range(entity), end_points(entity)):
            try:
                if _gap(across, p) > END_TOLERANCE:
                    continue
                u = parameter_on(entity, xy)
                if isinstance(entity, (Arc, EllipseArc)):  # the touch's place the near way round from this end
                    u = min((u - TAU, u, u + TAU), key=lambda v: abs(v - u_end))
                if any(_gap(across, point_at(entity, u_end + (u - u_end) * k / 8)) > END_TOLERANCE for k in range(1, 8)):
                    continue
                found.append((not on_drawn(across.entity, parameter_on(across.entity, p)), math.dist(p, xy), p))
            except SketchError:  # a spline's end the projection cannot place
                continue
    return min(found)[2] if found else xy


def on_drawn(entity: Entity, u: float) -> bool:
    """Whether the place ``u`` (``parameter_on``) lies on the curve as drawn, within END_TOLERANCE."""
    if periodic(entity) is not None:
        return True
    lo, hi = drawn_range(entity)
    tol = END_TOLERANCE / _length_scale(entity)
    if isinstance(entity, (Arc, EllipseArc)):
        return u <= hi + tol or u >= TAU - tol
    return lo - tol <= u <= hi + tol


def _snap_to_ends(entity: Entity, u: float) -> float:
    """A crossing within END_TOLERANCE of an end is at the end (spike G)."""
    if periodic(entity) is not None:
        return 0.0 if TAU - u < END_TOLERANCE / _length_scale(entity) and isinstance(entity, (Circle, Ellipse)) else u
    lo, hi = drawn_range(entity)
    tol = END_TOLERANCE / _length_scale(entity)
    if abs(u - lo) <= tol or (isinstance(entity, (Arc, EllipseArc)) and TAU - u <= tol):
        return lo
    if abs(u - hi) <= tol:
        return hi
    return u


def crossings(sketch: Sketch, entity_id: str, carriers: dict[str, _Carrier] | None = None) -> list[Crossing]:
    """Every crossing of ``entity_id`` with every other curve of the sketch, both as extended, sorted along it."""
    entity = sketch.entities[entity_id]
    if not is_trimmable(entity):
        return []
    carriers = carriers if carriers is not None else {}
    own = carriers.get(entity_id) or carriers.setdefault(entity_id, _Carrier(entity))
    out: list[Crossing] = []
    for other_id, other in sketch.entities.items():
        if other_id == entity_id or not is_trimmable(other):
            continue
        theirs = carriers.get(other_id) or carriers.setdefault(other_id, _Carrier(other))
        for xy, touch in _carrier_contacts(own, theirs):
            if touch:  # the curves meet where one of them ends within the touch (X20)
                xy = _meeting(own, theirs, xy)
            u = _snap_to_ends(entity, parameter_on(entity, xy))
            out.append(Crossing(u, xy, other_id, on_drawn(other, parameter_on(other, xy)), touch))
    out.sort()
    return out


def nearest_crossings(entity: Entity, found: list[Crossing], u: float) -> tuple[Crossing | None, Crossing | None]:
    """The crossings on the curve as drawn nearest ``u`` before and after it (None: none, the piece runs to that end).
    On a closed curve they are the cyclic neighbours; a single crossing is both."""
    lo, hi = drawn_range(entity)
    tol = END_TOLERANCE / _length_scale(entity)
    inside = [c for c in found if lo - tol <= c.u <= hi + tol]
    keys = [c.u for c in inside]
    i = bisect.bisect_left(keys, u)
    below = inside[i - 1] if i else None
    above = inside[i] if i < len(inside) else None
    if periodic(entity) is not None and inside:
        below = below or inside[-1]
        above = above or inside[0]
    return below, above


def extension(entity: Entity, found: list[Crossing], role: str) -> Crossing | None:
    """The nearest crossing beyond the end ``role`` on the curve as extended (Extend, reference 6.3), or None: a line
    continues straight on, an arc or an elliptical arc round its circle or ellipse; other curves are not extended."""
    tol = END_TOLERANCE / _length_scale(entity)
    if isinstance(entity, Line):
        ahead = [c for c in found if c.u > 1 + tol] if role == "end" else [c for c in found if c.u < -tol]
        return (min(ahead) if role == "end" else max(ahead)) if ahead else None
    if isinstance(entity, (Arc, EllipseArc)):
        _lo, sweep = drawn_range(entity)
        beyond = [c for c in found if sweep + tol < c.u < TAU - tol]
        if not beyond:
            return None
        return min(beyond) if role == "end" else max(beyond)
    return None


def join_ahead(sketch: Sketch, entity: Entity, role: str) -> tuple[float, Crossing] | None:
    """The curve the end ``role`` would join if extended (chunk 6b item N28; the Fusion API: "If the extend joins a
    curve to another, the two original curves are deleted and a new curve is returned"): the nearest line on the same
    infinite line, or arc on the same circle, lying wholly ahead of the end (it may begin at the end itself, unjoined),
    as (the place its near end, a "merge" crossing at its far end). Elliptical arcs are not joined, nor a curve of the
    other line type (Confirm row U106)."""
    tol = END_TOLERANCE / _length_scale(entity)
    best: tuple[float, Crossing] | None = None
    for other_id, other in sketch.entities.items():
        if other_id == entity.id or other.linetype != entity.linetype:
            continue  # itself, or of the other line type: a construction line and a normal one stay two curves
        if isinstance(entity, Line) and isinstance(other, Line) and entity.length > END_TOLERANCE:
            (x0, y0), (x1, y1) = entity.start, entity.end
            if any(abs((x1 - x0) * (p[1] - y0) - (y1 - y0) * (p[0] - x0)) / entity.length > END_TOLERANCE for p in (other.start, other.end)):
                continue  # not on this line continued
            ends = sorted((parameter_on(entity, p), p) for p in (other.start, other.end))
            if role == "end" and ends[0][0] >= 1 - tol:
                (near, _p), (far, far_xy) = ends
            elif role == "start" and ends[1][0] <= tol:
                (far, far_xy), (near, _p) = ends
            else:
                continue  # behind the end, or overlapping the line
        elif isinstance(entity, Arc) and isinstance(other, Arc):
            if math.dist(entity.center, other.center) > END_TOLERANCE or abs(entity.radius - other.radius) > END_TOLERANCE:
                continue  # not on this arc's circle
            _lo, sweep = drawn_range(entity)
            _lo, theirs = drawn_range(other)
            middle = parameter_on(entity, point_at(other, theirs / 2))
            if not sweep + tol < middle < TAU - tol:
                continue  # it runs over this arc, not through the gap
            ends = []
            for p in end_points(other):
                u = parameter_on(entity, p)
                ends.append((TAU if u <= tol else u, p))  # an end at this arc's start is the far side of the gap
            ends.sort()
            if ends[0][0] < sweep - tol:
                continue  # one of its ends lies on this arc: they overlap
            if role == "end":
                (near, _p), (far, far_xy) = ends
            else:
                (far, far_xy), (near, _p) = ends
        else:
            continue
        if best is None or (near < best[0] if role == "end" else near > best[0]):
            best = (near, Crossing(far, far_xy, other_id, True, False, "merge"))
    return best


def closing(entity: Arc, found: list[Crossing], role: str) -> Crossing | None:
    """An arc whose way round meets no crossing before its own other end, where another curve is (as drawn, or a line
    continued): the "close" crossing there, the arc becoming a circle (the Fusion API: "If an arc is extended so as to
    become a circle, the original arc is deleted and a new circle is returned"); None with no curve there (Autodesk's
    help: "If no intersection exists, you cannot extend the sketch geometry")."""
    _lo, sweep = drawn_range(entity)
    tol = END_TOLERANCE / _length_scale(entity)
    at = 0.0 if role == "end" else sweep  # the other end's place (a crossing there is snapped to it)
    there = next((c for c in found if abs(c.u - at) <= tol), None)
    if there is None:
        return None
    return Crossing(TAU if role == "end" else sweep, entity.points()["start" if role == "end" else "end"], there.other, there.on_other, there.touch, "close")


class CrossingCache:
    """Each curve's crossings, made on its first hover after a commit and kept until the next (spike G: never every
    curve's list per commit, which took 1,078 ms at 400 entities). The owner makes a new cache when the sketch changes;
    ``nearest`` is then a bisection of the kept list.

    Which crossings count (decision 7 of 2026-10-24): Trim and Break cut only where the other curve is drawn
    (``cuts``, ``nearest``); Extend reaches another curve as drawn or a line's infinite extension, a virtual
    intersection, never an arc's, a circle's, an ellipse's or a spline's (``extension``)."""

    def __init__(self, sketch: Sketch) -> None:
        self.sketch = sketch
        self._carriers: dict[str, _Carrier] = {}
        self._lists: dict[str, list[Crossing]] = {}
        self._cuts: dict[str, list[Crossing]] = {}

    def crossings(self, entity_id: str) -> list[Crossing]:
        """Every crossing, both curves as extended, each with ``on_other``."""
        found = self._lists.get(entity_id)
        if found is None:
            found = self._lists[entity_id] = crossings(self.sketch, entity_id, self._carriers)
        return found

    def cuts(self, entity_id: str) -> list[Crossing]:
        """The crossings with other curves as drawn: where Trim and Break cut."""
        found = self._cuts.get(entity_id)
        if found is None:
            found = self._cuts[entity_id] = [c for c in self.crossings(entity_id) if c.on_other]
        return found

    def nearest(self, entity_id: str, point: tuple[float, float]) -> tuple[float, Crossing | None, Crossing | None]:
        """(the place of ``point`` along the curve, the nearest cut before it, after it): Trim's piece."""
        entity = self.sketch.entities[entity_id]
        u = parameter_on(entity, point)
        return (u, *nearest_crossings(entity, self.cuts(entity_id), u))

    def extension(self, entity_id: str, role: str) -> Crossing | None:
        """The nearest crossing Extend reaches beyond the end ``role``: another curve as drawn, or a line continued.
        Since chunk 6b item N28 (the Fusion API's ``SketchCurve.extend``): a collinear line, or an arc of the same
        circle, that lies ahead of the end with nothing crossing before it is joined (``kind`` "merge", the place its
        far end); an arc whose way round meets nothing before a curve at its own other end closes there ("close")."""
        entity = self.sketch.entities[entity_id]
        reach = [c for c in self.crossings(entity_id) if c.on_other or isinstance(self.sketch.entities[c.other], Line)]
        target = extension(entity, reach, role)
        joined = join_ahead(self.sketch, entity, role)
        tol = END_TOLERANCE / _length_scale(entity)
        if joined is not None:
            near, crossing = joined
            if target is None or (near < target.u - tol if role == "end" else near > target.u + tol):
                return crossing  # a crossing at the very place the other curve begins is reached first, as before
        if target is None and isinstance(entity, Arc):
            return closing(entity, reach, role)
        return target


# -- pieces ------------------------------------------------------------------------------------------------


def _segment(curve, u0: float, u1: float):
    """OCCT's ``Segment`` of a copy of a B-spline: exact (spike G), its own poles and knots."""
    from OCP.Geom2d import Geom2d_BSplineCurve

    seg = Geom2d_BSplineCurve.DownCast(curve.Copy()) if hasattr(Geom2d_BSplineCurve, "DownCast") else curve.Copy()
    seg.Segment(u0, u1)
    poles = [(seg.Pole(i).X(), seg.Pole(i).Y()) for i in range(1, seg.NbPoles() + 1)]
    knots = [seg.Knot(i) for i in range(1, seg.NbKnots() + 1)]
    mults = [seg.Multiplicity(i) for i in range(1, seg.NbKnots() + 1)]
    return poles, knots, mults, seg.Degree()


def piece(entity: Entity, u0: float, u1: float, new_id: str) -> Entity:
    """The piece of ``entity`` from ``u0`` to ``u1`` (``u1 > u0``, both on the curve as drawn, or across the seam of
    a closed curve with ``u1`` beyond the period) as a new entity of the right type, not yet in a sketch: a line, an
    arc (also of a circle), an elliptical arc (also of an ellipse), a fit-point spline that keeps its own poles and
    knots (spike G), or a B-spline."""
    if not u1 > u0:
        raise SketchError(f"{entity.id}: a piece needs its end after its start")
    lt = entity.linetype
    if isinstance(entity, Line):
        return Line(new_id, lt, start=point_at(entity, u0), end=point_at(entity, u1))
    if isinstance(entity, (Arc, Circle)):  # an arc's piece turns the way it does (X12)
        return Arc(new_id, lt, center=entity.center, radius=entity.radius, start_angle=angle_at(entity, u0), end_angle=angle_at(entity, u1))
    if isinstance(entity, (Ellipse, EllipseArc)):
        base = entity.start_param if isinstance(entity, EllipseArc) else 0.0
        return EllipseArc(new_id, lt, center=entity.center, major=entity.major, minor=entity.minor, angle=entity.angle,
                          start_param=base + u0, end_param=base + u1)
    curve = _curve2d(entity)
    poles, knots, mults, degree = _segment(curve, u0, u1)
    if isinstance(entity, BSpline):
        return BSpline(new_id, lt, poles=poles, knots=knots, mults=mults, degree=degree)
    if isinstance(entity, Spline):
        period = periodic(entity)
        tol = END_TOLERANCE / _length_scale(entity)
        inside = []
        for p, u in zip(entity.fit, entity.params):
            for shifted in ((u, u + period) if period else (u,)):
                if u0 + tol < shifted < u1 - tol:
                    inside.append((shifted, p))
        inside.sort()
        first, last = point_at(entity, u0), point_at(entity, u1 if not period else u1 - period * (u1 > curve.LastParameter()))
        fit = [first, *(p for _u, p in inside), last]
        params = [u0, *(u for u, _p in inside), u1]
        return Spline(new_id, lt, fit=fit, closed=False, params=params, knots=knots, mults=mults, poles=poles, degree=degree)
    raise SketchError(f"{entity.id} cannot be cut")


def extended_to(entity: Entity, role: str, point: tuple[float, float]) -> None:
    """Move the end ``role`` of a line, an arc or an elliptical arc along the curve as extended to ``point`` (Extend)."""
    if isinstance(entity, Line):
        entity.set_point(role, *point)
        return
    if isinstance(entity, (Arc, EllipseArc)):
        u = parameter_on(entity, point)
        if isinstance(entity, Arc):  # on round the way it turns (X12)
            if role == "end":
                entity.end_angle = angle_at(entity, u)
            else:
                entity.start_angle = angle_at(entity, u - TAU)
            return
        if role == "end":
            entity.end_param = entity.start_param + u
        else:
            entity.start_param = entity.start_param + u - TAU
        return
    raise SketchError(f"{entity.id} cannot be extended: only a line, an arc and an elliptical arc can")


# -- the fillet ---------------------------------------------------------------------------------------------


def _extended_curve(entity: Entity) -> Any:
    return _Carrier(entity).geom()


def _project(curve, xy):
    """The point of a curve nearest ``xy``: (the point, its distance, its parameter), or None."""
    from OCP.Geom2dAPI import Geom2dAPI_ProjectPointOnCurve
    from OCP.gp import gp_Pnt2d

    projector = Geom2dAPI_ProjectPointOnCurve(gp_Pnt2d(*map(float, xy)), curve)
    if not projector.NbPoints():
        return None
    p = projector.NearestPoint()
    return (p.X(), p.Y()), projector.LowerDistance(), projector.LowerDistanceParameter()


def _foot(curve, xy):
    found = _project(curve, xy)
    return None if found is None else found[:2]


def _side(curve, xy) -> int:
    """Which side of a curve as extended ``xy`` lies on: 1 left of its parameter's way, -1 right, 0 on it."""
    found = _project(curve, xy)
    if found is None or found[1] <= END_TOLERANCE:
        return 0
    (px, py), _gap, u = found
    first, last = curve.FirstParameter(), curve.LastParameter()
    h = 1e-6 * (last - first)
    ahead, behind = curve.Value(min(u + h, last)), curve.Value(max(u - h, first))
    cross = (ahead.X() - behind.X()) * (xy[1] - py) - (ahead.Y() - behind.Y()) * (xy[0] - px)
    return 0 if cross == 0 else (1 if cross > 0 else -1)


def _fillet_touches(c1, c2, c, radius: float):
    """A fillet's centre refined from the offsets' crossing ``c``, and where its circle touches each curve: ``(centre,
    touch1, touch2)``, or None when the circle found does not touch both curves at its radius, which is no fillet.
    The offsets also cross where a circle of this radius would enclose a smaller arc and touch its far side; there the
    nearest point is not the contact, the two normals lie along one line and the step goes anywhere (the random-order
    deep step's seed 187868, item E20: a TypeError before, the tool's refusal now)."""
    for _ in range(8):  # Newton on |c - foot1| = r and |c - foot2| = r (spike H: one pass reaches 2e-12 mm)
        f1, f2 = _foot(c1, c), _foot(c2, c)
        if f1 is None or f2 is None:  # the step left for where a curve has no nearest point: judged below
            break
        (p1, d1), (p2, d2) = f1, f2
        g = (d1 - radius, d2 - radius)
        n1 = ((c[0] - p1[0]) / max(d1, 1e-300), (c[1] - p1[1]) / max(d1, 1e-300))
        n2 = ((c[0] - p2[0]) / max(d2, 1e-300), (c[1] - p2[1]) / max(d2, 1e-300))
        det = n1[0] * n2[1] - n1[1] * n2[0]
        if abs(det) < 1e-15:
            break
        dx, dy = (g[0] * n2[1] - g[1] * n1[1]) / det, (n1[0] * g[1] - n2[0] * g[0]) / det
        c = (c[0] - dx, c[1] - dy)
        if math.hypot(dx, dy) < 1e-15:
            break
    f1, f2 = _foot(c1, c), _foot(c2, c)
    if f1 is None or f2 is None or abs(f1[1] - radius) > FILLET_TOUCH or abs(f2[1] - radius) > FILLET_TOUCH:
        return None
    return c, f1[0], f2[0]


def fillet(e1: Entity, pick1: tuple[float, float], e2: Entity, pick2: tuple[float, float], radius: float) -> Fillet:
    """The arc of ``radius`` tangent to both curves near the picks (spike H's method, the module note). Refused in plain
    English before anything changes: two parallel lines, a line through a full circle, a radius that fits nowhere."""
    from OCP.Geom2d import Geom2d_OffsetCurve
    from OCP.Geom2dAdaptor import Geom2dAdaptor_Curve
    from OCP.Geom2dInt import Geom2dInt_GInter

    if radius <= 0:
        raise SketchError(f"A fillet needs a positive radius, not {radius:g}")
    if isinstance(e1, Line) and isinstance(e2, Line):
        d1 = (e1.end[0] - e1.start[0], e1.end[1] - e1.start[1])
        d2 = (e2.end[0] - e2.start[0], e2.end[1] - e2.start[1])
        if abs(d1[0] * d2[1] - d1[1] * d2[0]) <= PARALLEL_SIN * e1.length * e2.length:
            raise SketchError("Two parallel lines cannot be filleted")
    for line, other in ((e1, e2), (e2, e1)):
        if isinstance(line, Line) and periodic(other) is not None:
            hits = [c for c in _carrier_crossings(_Carrier(line), _Carrier(other)) if on_drawn(line, parameter_on(line, c))]
            if len(hits) >= 2:
                raise SketchError(f"The line crosses the {_noun(other)}: trim it first")
    c1, c2 = _extended_curve(e1), _extended_curve(e2)
    candidates = []
    for s1 in (radius, -radius):
        for s2 in (radius, -radius):
            found = Geom2dInt_GInter(Geom2dAdaptor_Curve(Geom2d_OffsetCurve(c1, s1)), Geom2dAdaptor_Curve(Geom2d_OffsetCurve(c2, s2)), 1e-9, 1e-9)
            if found.IsDone():
                for k in range(1, found.NbPoints() + 1):
                    v = found.Point(k).Value()
                    candidates.append((v.X(), v.Y()))
    # the picks choose the corner: the arc lies on the side of each curve where the other's picked part is, never in a
    # neighbouring wedge (finding 1, X13); a picked part on the other curve itself chooses no side
    q1, q2 = _foot(c1, pick1), _foot(c2, pick2)
    side1 = _side(c1, q2[0]) if q2 is not None else 0
    side2 = _side(c2, q1[0]) if q1 is not None else 0
    best, score = None, math.inf
    for c in candidates:
        f1, f2 = _foot(c1, c), _foot(c2, c)
        if f1 is None or f2 is None:
            continue
        if (side1 and _side(c1, c) != side1) or (side2 and _side(c2, c) != side2):
            continue
        sc = math.dist(f1[0], pick1) + math.dist(f2[0], pick2)
        if sc < score:
            best, score = c, sc
    touch = _fillet_touches(c1, c2, best, radius) if best is not None else None
    if touch is None:
        raise SketchError(f"No fillet of radius {radius:g} mm fits between these curves")
    c, t1, t2 = touch
    return Fillet(c, radius, t1, t2, on_drawn(e1, parameter_on(e1, t1)), on_drawn(e2, parameter_on(e2, t2)))


def _noun(entity: Entity) -> str:
    from jjcad.core.sketch.entity_types import spec_of

    return spec_of(entity).noun
