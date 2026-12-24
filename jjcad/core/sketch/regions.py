"""Closed regions of a sketch: the full planar region split (reference 2.1,
8; no Qt).

Fusion shades every closed region the profile curves bound, including the
regions that crossing curves cut out of each other (a centerline across a
rectangle gives two profiles), and a click inside a shaded region selects
the smallest one. This module computes those regions from the profile
edges (construction never bounds a profile, a centerline does, 2.1):

1. every pairwise intersection of the profile curves is found, for pairs
   whose bounding boxes overlap: lines, circles and arcs analytically (as in
   chunk 2), any pair involving another curve (an ellipse, a spline, a text
   letter's Bezier piece) by OCCT's ``Geom2dInt_GInter`` (chunk 4 item 4,
   the method spike D chose);
2. each curve is split at its endpoints and intersections into sub-edges
   between *nodes* (points clustered within ``NODE_TOLERANCE``);
3. the sub-edges form a planar graph whose faces are walked half-edge by
   half-edge, always taking the next edge counter-clockwise from the one
   arrived on, so every minimal cycle comes out once; edges that leave a
   node in the same direction (a circle touching a line, a tangent
   contact) are ordered by how they bend away from it;
4. a counter-clockwise cycle (positive area) is a bounded region; a
   clockwise one is the outer boundary of a connected part of the graph
   and becomes a hole of the smallest region that contains it, if any.

An entity enters the split through its spec (API 1.9): lines, arcs and
circles by their own geometry, any other curve by ``EntitySpec.pieces``
(text: its letters' lines and Bezier pieces, U18) or else its ``curve2d``.

``Region`` carries its boundary and holes as sub-edges (each a piece of one
entity, with the entity ID, so Phase 4 can name faces after sketch edges),
a sampled polygon for picking and its area. ``pick_region`` returns the
smallest region containing a point. Measured in the tests on 50 and 400
random entities (the limits come from that measurement).

The split's time follows the drawing's size (Phase 2.5 item E28): what is near
what (the curves whose boxes touch, the region round a hole, the side of an
outline a point's level crosses) is asked of ``Spans``, never of every other
curve, and a dangling chain is dropped from its ends inward once, not in a
pass of the whole sketch for each of its pieces. A text of 10,000 characters
drawn glyph by glyph (279,649 curves, 20,000 regions) is split in half a
minute where it took some twenty.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import Any

from jjcad.core.sketch.model import Arc, Circle, Line, Sketch
from jjcad.core.sketch.passes import walked

NODE_TOLERANCE = 1e-6  # mm: points this close are one node
PARAM_TOLERANCE = 1e-9
ARC_SAMPLES_PER_RADIAN = 6
CURVE_SAMPLES = 24  # per general curve piece, for the picking polygon and the area
INTERSECTION_TOLERANCE = 1e-7  # mm, OCCT's curve-curve intersection
ANGLE_TIE = 1e-6  # rad: edges leaving a node this close in direction leave it together (a tangent contact)
OUTLINE_SIDES = 64  # an outline of more sides than this is asked for a point by its sides' levels (``Outline``)


@dataclass
class SubEdge:
    entity_id: str
    kind: str  # "line", "arc" (a circle piece is an arc; a whole circle is an arc of 2 pi) or "curve" (a piece of a Geom2d curve)
    start: tuple[float, float]
    end: tuple[float, float]
    center: tuple[float, float] | None = None
    radius: float = 0.0
    a0: float = 0.0  # arc: start angle
    a1: float = 0.0  # arc: end angle (counter-clockwise from a0 when a1 > a0)
    index: int = 0  # the piece's order along its entity (for stable sub-edge names)
    curve: Any = None  # "curve": the Geom2d curve in sketch millimetres
    u0: float = 0.0  # "curve": the parameter at ``start``
    u1: float = 0.0  # "curve": the parameter at ``end``

    @property
    def is_full_circle(self) -> bool:
        return self.kind == "arc" and abs(abs(self.a1 - self.a0) - 2 * math.pi) < 1e-9

    @property
    def is_loop(self) -> bool:
        """A whole closed curve on its own (a circle, an uncut ellipse or closed spline)."""
        return self.is_full_circle or (self.kind == "curve" and self.start == self.end)

    def _value(self, u: float) -> tuple[float, float]:
        p = self.curve.Value(u)
        return (p.X(), p.Y())

    def points(self) -> list[tuple[float, float]]:
        """Sample points from start to end (ends included)."""
        if self.kind == "line":
            return [self.start, self.end]
        if self.kind == "curve":
            n = CURVE_SAMPLES
            inner = [self._value(self.u0 + (self.u1 - self.u0) * i / n) for i in range(1, n)]
            return [self.start, *inner, self.end]
        cx, cy = self.center
        sweep = self.a1 - self.a0
        n = max(4, int(abs(sweep) * ARC_SAMPLES_PER_RADIAN) + 1)
        return [(cx + self.radius * math.cos(self.a0 + sweep * i / n), cy + self.radius * math.sin(self.a0 + sweep * i / n)) for i in range(n + 1)]

    def direction_at_start(self) -> tuple[float, float]:
        if self.kind == "line":
            return _unit(self.end[0] - self.start[0], self.end[1] - self.start[1])
        if self.kind == "curve":
            from OCP.gp import gp_Pnt2d, gp_Vec2d

            p, v = gp_Pnt2d(), gp_Vec2d()
            self.curve.D1(self.u0, p, v)
            sign = 1.0 if self.u1 >= self.u0 else -1.0
            if math.hypot(v.X(), v.Y()) > 1e-12:
                return _unit(sign * v.X(), sign * v.Y())
            near = self._value(self.u0 + (self.u1 - self.u0) * 1e-3)  # a cusp: the chord to a point just along
            return _unit(near[0] - self.start[0], near[1] - self.start[1])
        sign = 1.0 if self.a1 >= self.a0 else -1.0
        return (-sign * math.sin(self.a0), sign * math.cos(self.a0))

    def curvature_at_start(self) -> float:
        """The signed curvature leaving ``start``, positive when the edge bends left: what orders edges that
        leave a node in the same direction (a circle touching a line there)."""
        if self.kind == "line":
            return 0.0
        if self.kind == "arc":
            return (1.0 if self.a1 >= self.a0 else -1.0) / self.radius if self.radius > 0 else 0.0
        from OCP.gp import gp_Pnt2d, gp_Vec2d

        p, d1, d2 = gp_Pnt2d(), gp_Vec2d(), gp_Vec2d()
        self.curve.D2(self.u0, p, d1, d2)
        speed = math.hypot(d1.X(), d1.Y())
        if speed < 1e-12:
            return 0.0
        k = (d1.X() * d2.Y() - d1.Y() * d2.X()) / speed**3
        return k if self.u1 >= self.u0 else -k  # walked backwards, the bend is the other way

    def reversed(self) -> SubEdge:
        return SubEdge(self.entity_id, self.kind, self.end, self.start, self.center, self.radius, self.a1, self.a0, self.index, self.curve, self.u1, self.u0)


@dataclass
class Region:
    boundary: list[SubEdge]
    holes: list[list[SubEdge]] = field(default_factory=list)
    polygon: list[tuple[float, float]] = field(default_factory=list)
    hole_polygons: list[list[tuple[float, float]]] = field(default_factory=list)
    area: float = 0.0

    @property
    def entity_ids(self) -> list[str]:
        """The curves round the region, each once, in the order the boundary first meets them (a search of the list
        for each piece took 115 ms a call on an 8,000-curve profile, twice a build: item E14c)."""
        return list(dict.fromkeys(edge.entity_id for edge in self.boundary))

    def contains(self, point: tuple[float, float]) -> bool:
        if not _point_in_polygon(point, self.polygon):
            return False
        return not any(_point_in_polygon(point, hole) for hole in self.hole_polygons)

    @property
    def centroid(self) -> tuple[float, float]:
        xs = [p[0] for p in self.polygon]
        ys = [p[1] for p in self.polygon]
        return (sum(xs) / len(xs), sum(ys) / len(ys))


# -- what is near what (item E28) ----------------------------------------------------------------


class Spans:
    """Stretches of a line by place, so that those meeting a stretch are found without asking each (item E28): a stretch
    stands in the cells of the size that just holds it, in two of them at most, and a question looks in each size's
    cells over its own reach. What it gives back holds every stretch that meets the one asked about and some beside it:
    the caller's own test decides, as it did when it was made of every stretch.

    A stretch shorter than ``LEVEL``, a level line's height among them (none, or a turned line's last digit), stands in the
    cells of that length, about the reach the split lets a question out by, and these are kept by the millimetre they lie in:
    a question a node wide looks in two or three of them, and one that reaches over many goes by the millimetres it covers,
    never through every level line of the sketch."""

    LEVEL = -19  # 2 ** -19 mm, about twice a node's tolerance
    CELLS: type[dict] = dict

    def __init__(self) -> None:
        self._sizes: dict[int, dict[float, list[int]]] = {}
        self._level: dict[float, dict[float, list[int]]] = {}  # millimetre -> the short stretches' cells in it
        self._everywhere: list[int] = []  # a stretch whose ends are no numbers a cell has (item E23): always given

    def add(self, item: int, lo: float, hi: float) -> None:
        length = hi - lo
        if not (math.isfinite(lo) and math.isfinite(hi) and math.isfinite(length)):
            self._everywhere.append(item)
            return
        size = math.frexp(length)[1] if length > 0 else self.LEVEL  # 2 ** size is longer than the stretch
        short = size <= self.LEVEL
        size = max(size, self.LEVEL)
        for place in {cell(lo, 2.0**size), cell(hi, 2.0**size)}:
            if short:
                cells = self._level.setdefault(cell(place, 2.0**-size), self.CELLS())
            else:
                cells = self._sizes.setdefault(size, self.CELLS())
            cells.setdefault(place, []).append(item)

    def near(self, lo: float, hi: float, stands: Callable[[int], bool] | None = None) -> set[int]:
        """The stretches that may meet ``lo`` to ``hi``. With ``stands``, one it says no to is taken out for good (the
        sweep has passed it), so it is looked at once and not at every question after."""
        found = set(self._everywhere)
        for size, cells in self._sizes.items():
            self._look(cells, cell(lo, 2.0**size), cell(hi, 2.0**size), stands, found)
        if self._level:
            first, last = cell(lo, 2.0**self.LEVEL), cell(hi, 2.0**self.LEVEL)
            for place in self._places(self._level, cell(first, 2.0**-self.LEVEL), cell(last, 2.0**-self.LEVEL)):
                cells = self._level.get(place)
                if cells is not None:
                    self._look(cells, first, last, stands, found)
                    if not cells:
                        del self._level[place]
        return found

    @staticmethod
    def _places(cells: dict, first: float, last: float) -> Any:
        """The places from ``first`` to ``last`` to look in: each of them, or those ``cells`` holds where that is fewer."""
        if first == last:
            return (first,)
        if last - first < len(cells):  # (a reach past any number compares false: every cell is looked in)
            return range(int(first), int(last) + 1)
        return [place for place in cells if first <= place <= last]

    def _look(self, cells: dict[float, list[int]], first: float, last: float, stands: Callable[[int], bool] | None, found: set[int]) -> None:
        for place in self._places(cells, first, last):
            held = cells.get(place)
            if held is None:
                continue
            if stands is not None:
                left = [item for item in held if stands(item)]
                if not left:
                    del cells[place]
                    continue
                if len(left) != len(held):
                    cells[place] = held = left
            found.update(held)


class Outline:
    """A closed polygon asked again and again whether it holds a point (item E28): the even-odd test of
    ``_point_in_polygon``, made of the sides that cross the point's level alone, found by ``Spans``."""

    def __init__(self, polygon: list[tuple[float, float]]) -> None:
        self.polygon = polygon
        self._sides: Spans | None = None

    def holds(self, point: tuple[float, float]) -> bool:
        polygon = self.polygon
        if len(polygon) <= OUTLINE_SIDES:
            return _point_in_polygon(point, polygon)
        if self._sides is None:
            self._sides = Spans()
            for i, (_x, y) in enumerate(polygon):
                other = polygon[(i + 1) % len(polygon)][1]
                self._sides.add(i, min(y, other), max(y, other))
        px, py = point
        inside = False
        for i in self._sides.near(py, py):
            if _side_passed(px, py, polygon[i], polygon[(i + 1) % len(polygon)]):
                inside = not inside
        return inside


# -- geometry helpers --------------------------------------------------------------------------


def _unit(dx: float, dy: float) -> tuple[float, float]:
    length = math.hypot(dx, dy)
    return (dx / length, dy / length) if length > 1e-15 else (1.0, 0.0)


def _norm_angle(a: float) -> float:
    """``a`` within a turn, from nothing. In one step (item E29): a turn taken off at a time never ended on a damaged
    arc's angle, 4294967296 among them, though its two angles were near each other."""
    a = math.fmod(a, 2 * math.pi) if math.isfinite(a) else 0.0
    if a < 0:
        a += 2 * math.pi
    return a if a < 2 * math.pi else 0.0


def _angle_in_arc(angle: float, a0: float, a1: float) -> bool:
    """Is ``angle`` within the arc from a0 to a1 (counter-clockwise, a1 > a0)?"""
    sweep = a1 - a0
    if sweep >= 2 * math.pi - 1e-9:
        return True
    rel = _norm_angle(angle - a0)
    return rel <= sweep + 1e-9


def _polygon_area(points: list[tuple[float, float]]) -> float:
    area = 0.0
    for i in range(len(points)):
        x0, y0 = points[i]
        x1, y1 = points[(i + 1) % len(points)]
        area += x0 * y1 - x1 * y0
    return area / 2


GAUSS_4 = ((-0.8611363115940526, 0.3478548451374538), (-0.3399810435848563, 0.6521451548625461), (0.3399810435848563, 0.6521451548625461), (0.8611363115940526, 0.3478548451374538))
NON_POLYNOMIAL_SPANS = 16  # an ellipse piece: 16 spans of 4-point Gauss, error far below a node


def _spans(curve, lo: float, hi: float) -> list[tuple[float, float]]:
    """Parameter spans on which the curve is one polynomial of degree 3 or
    less (B-spline knot spans, halved for a higher degree; a Bezier whole),
    so 4-point Gauss integrates x dy - y dx exactly; a conic gets fixed spans."""
    from OCP.Geom2d import Geom2d_BezierCurve, Geom2d_BSplineCurve, Geom2d_TrimmedCurve

    basis = curve
    while isinstance(basis, Geom2d_TrimmedCurve):
        basis = basis.BasisCurve()
    if isinstance(basis, Geom2d_BSplineCurve):
        knots = [basis.Knot(i) for i in range(1, basis.NbKnots() + 1)]
        if basis.IsPeriodic():  # the knots repeat round the period; a piece may run past the last one
            period = basis.Period()
            knots = [k + n * period for k in knots for n in (-2, -1, 0, 1, 2)]
        cuts = [lo] + sorted({k for k in knots if lo < k < hi}) + [hi]
        split = 1 if basis.Degree() <= 3 else 4
    elif isinstance(basis, Geom2d_BezierCurve):
        cuts, split = [lo, hi], 1 if basis.Degree() <= 3 else 4
    else:  # a conic: fine fixed spans
        cuts, split = [lo, hi], NON_POLYNOMIAL_SPANS
    out = []
    for a, b in zip(cuts, cuts[1:]):
        for k in range(split):
            out.append((a + (b - a) * k / split, a + (b - a) * (k + 1) / split))
    return out


def _curve_chord_area(edge: SubEdge) -> float:
    """The signed area between a curve piece and its chord: half the integral
    of x dy - y dx along the piece (Green), less the chord's own share."""
    from OCP.gp import gp_Pnt2d, gp_Vec2d

    lo, hi = min(edge.u0, edge.u1), max(edge.u0, edge.u1)
    p, v = gp_Pnt2d(), gp_Vec2d()
    total = 0.0
    for a, b in _spans(edge.curve, lo, hi):
        half, mid = (b - a) / 2, (a + b) / 2
        for x, w in GAUSS_4:
            edge.curve.D1(mid + half * x, p, v)
            total += w * half * (p.X() * v.Y() - p.Y() * v.X())
    if edge.u1 < edge.u0:
        total = -total
    (xs, ys), (xe, ye) = edge.start, edge.end
    return total / 2 - (xs * ye - xe * ys) / 2


def _cycle_area(sub_edges: list[SubEdge]) -> float:
    """Signed area of a cycle: the polygon through the sub-edge ends plus the
    circular segment each arc bulges by and the area between each general
    curve piece and its chord (both exact); positive counter-clockwise."""
    area = _polygon_area([edge.start for edge in sub_edges])
    for edge in sub_edges:
        if edge.kind == "arc":
            sweep = edge.a1 - edge.a0
            area += edge.radius * edge.radius / 2 * (sweep - math.sin(sweep))
        elif edge.kind == "curve":
            area += _curve_chord_area(edge)
    return area


def _point_in_polygon(point: tuple[float, float], polygon: list[tuple[float, float]]) -> bool:
    inside = False
    px, py = point
    n = len(polygon)
    for i in range(n):
        if _side_passed(px, py, polygon[i], polygon[(i + 1) % n]):
            inside = not inside
    return inside


def _side_passed(px: float, py: float, a: tuple[float, float], b: tuple[float, float]) -> bool:
    """Whether the side from ``a`` to ``b`` is passed by the ray from the point towards greater x."""
    (x0, y0), (x1, y1) = a, b
    return (y0 > py) != (y1 > py) and x0 + (py - y0) * (x1 - x0) / (y1 - y0) > px


# -- the curves of the split ---------------------------------------------------------------------


@dataclass
class _Curve:
    """One curve of the split: a line, circle or arc held analytically, or a
    piece of a ``Geom2d`` curve (``kind`` "curve") between ``u0`` and ``u1``."""

    entity_id: str
    kind: str  # "line", "circle", "arc", "curve"
    start: tuple[float, float] = (0.0, 0.0)
    end: tuple[float, float] = (0.0, 0.0)
    center: tuple[float, float] = (0.0, 0.0)
    radius: float = 0.0
    a0: float = 0.0
    a1: float = 0.0  # arc: a1 > a0
    geom: Any = None  # "curve": the Geom2d curve; the others build theirs on demand for OCCT intersections
    u0: float = 0.0
    u1: float = 0.0
    periodic: bool = False
    box: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)
    cuts: list = field(default_factory=list)  # points (line, circle, arc) or parameters ("curve")

    def occt(self) -> Any:
        if self.geom is None:
            from OCP.GCE2d import GCE2d_MakeSegment
            from OCP.Geom2d import Geom2d_Circle, Geom2d_TrimmedCurve
            from OCP.gp import gp_Ax2d, gp_Dir2d, gp_Pnt2d

            if self.kind == "line":
                self.geom = GCE2d_MakeSegment(gp_Pnt2d(*self.start), gp_Pnt2d(*self.end)).Value()
            else:
                circle = Geom2d_Circle(gp_Ax2d(gp_Pnt2d(*self.center), gp_Dir2d(1.0, 0.0)), self.radius)
                self.geom = circle if self.kind == "circle" else Geom2d_TrimmedCurve(circle, self.a0, self.a1)
        return self.geom


def _analytic_box(c: _Curve) -> tuple[float, float, float, float]:
    if c.kind == "line":
        return (min(c.start[0], c.end[0]), min(c.start[1], c.end[1]), max(c.start[0], c.end[0]), max(c.start[1], c.end[1]))
    (cx, cy), r = c.center, c.radius
    return (cx - r, cy - r, cx + r, cy + r)


def _occt_box(geom, u0: float, u1: float) -> tuple[float, float, float, float]:
    from OCP.Bnd import Bnd_Box2d
    from OCP.BndLib import BndLib_Add2dCurve

    box = Bnd_Box2d()
    BndLib_Add2dCurve.Add_s(geom, u0, u1, 0.0, box)
    x0, y0, x1, y1 = box.Get()
    return (x0, y0, x1, y1)


def _piece_curve(entity_id: str, geom) -> _Curve:
    """A Geom2d piece: a straight one becomes a line (analytic intersections), any other a "curve"."""
    from OCP.Geom2dAdaptor import Geom2dAdaptor_Curve
    from OCP.GeomAbs import GeomAbs_CurveType

    adaptor = Geom2dAdaptor_Curve(geom)
    u0, u1 = adaptor.FirstParameter(), adaptor.LastParameter()
    if adaptor.GetType() == GeomAbs_CurveType.GeomAbs_Line:
        p0, p1 = geom.Value(u0), geom.Value(u1)
        c = _Curve(entity_id, "line", start=(p0.X(), p0.Y()), end=(p1.X(), p1.Y()))
        c.box = _analytic_box(c)
        return c
    periodic = bool(geom.IsPeriodic()) and abs((u1 - u0) - geom.Period()) < 1e-9
    p0, p1 = geom.Value(u0), geom.Value(u1)
    c = _Curve(entity_id, "curve", start=(p0.X(), p0.Y()), end=(p1.X(), p1.Y()), geom=geom, u0=u0, u1=u1, periodic=periodic)
    c.box = _occt_box(geom, u0, u1)
    return c


def _profile_curves(sketch: Sketch) -> list[_Curve]:
    from jjcad.core.sketch.entity_types import spec_of

    out: list[_Curve] = []
    for entity in sketch.entities.values():
        if not entity.is_profile_edge:
            continue
        if isinstance(entity, Line):
            c = _Curve(entity.id, "line", start=entity.start, end=entity.end)
        elif isinstance(entity, Circle):
            c = _Curve(entity.id, "circle", center=entity.center, radius=entity.radius, a0=0.0, a1=2 * math.pi)
        elif isinstance(entity, Arc):
            a0, a1 = entity.span  # an arc of negative sweep covers end to start, never its complement (X11)
            c = _Curve(entity.id, "arc", center=entity.center, radius=entity.radius, a0=a0, a1=a1)
        else:
            spec = spec_of(entity)
            if spec.pieces is not None:
                geoms = spec.pieces(entity)
            elif spec.curve2d is not None:
                geoms = [spec.curve2d(entity)]
            else:
                geoms = []
            out.extend(_piece_curve(entity.id, g) for g in geoms)
            continue
        c.box = _analytic_box(c)
        out.append(c)
    return out


# -- intersections -----------------------------------------------------------------------------


def _circle_params(entity) -> tuple[tuple[float, float], float, float, float]:
    if isinstance(entity, _Curve):
        return entity.center, entity.radius, entity.a0, entity.a1
    if isinstance(entity, Circle):
        return entity.center, entity.radius, 0.0, 2 * math.pi
    return (entity.center, entity.radius, *entity.span)


def _line_line(a, b) -> list[tuple[float, float]]:
    (x1, y1), (x2, y2) = a.start, a.end
    (x3, y3), (x4, y4) = b.start, b.end
    denom = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(denom) < 1e-12:
        return []
    t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / denom
    u = -((x1 - x2) * (y1 - y3) - (y1 - y2) * (x1 - x3)) / denom
    if -PARAM_TOLERANCE <= t <= 1 + PARAM_TOLERANCE and -PARAM_TOLERANCE <= u <= 1 + PARAM_TOLERANCE:
        return [(x1 + t * (x2 - x1), y1 + t * (y2 - y1))]
    return []


def _line_circle(line, curve) -> list[tuple[float, float]]:
    """Where a line meets a circle or an arc. A line whose distance from the centre is the radius within
    ``NODE_TOLERANCE`` touches it at one point, the foot of the centre on the line: a Tangent leaves the
    line 1e-14 mm in or out, which read as two points a hair apart (a loop shorter than a node) or as none
    (session 4f fix 2)."""
    (cx, cy), r, a0, a1 = _circle_params(curve)
    (x1, y1), (x2, y2) = line.start, line.end
    dx, dy = x2 - x1, y2 - y1
    qa = dx * dx + dy * dy
    if qa < 1e-18:
        return []
    foot = ((cx - x1) * dx + (cy - y1) * dy) / qa
    d = math.hypot(x1 + foot * dx - cx, y1 + foot * dy - cy)
    if d > r + NODE_TOLERANCE:
        return []
    if d >= r - NODE_TOLERANCE:
        params = [foot]  # touching
    else:
        half = math.sqrt(r * r - d * d) / math.sqrt(qa)
        params = [foot - half, foot + half]
    out = []
    for t in params:
        if -PARAM_TOLERANCE <= t <= 1 + PARAM_TOLERANCE:
            px, py = x1 + t * dx, y1 + t * dy
            if _angle_in_arc(math.atan2(py - cy, px - cx), a0, a1):
                out.append((px, py))
    return out


def _circle_circle(a, b) -> list[tuple[float, float]]:
    (x0, y0), r0, a00, a01 = _circle_params(a)
    (x1, y1), r1, b00, b01 = _circle_params(b)
    d = math.hypot(x1 - x0, y1 - y0)
    if d < 1e-12 or d > r0 + r1 + 1e-9 or d < abs(r0 - r1) - 1e-9:
        return []
    k = (r0 * r0 - r1 * r1 + d * d) / (2 * d)
    h2 = r0 * r0 - k * k
    h = math.sqrt(max(h2, 0.0))
    mx, my = x0 + k * (x1 - x0) / d, y0 + k * (y1 - y0) / d
    candidates = {(mx + h * (y1 - y0) / d, my - h * (x1 - x0) / d), (mx - h * (y1 - y0) / d, my + h * (x1 - x0) / d)}
    out = []
    for px, py in candidates:
        if _angle_in_arc(math.atan2(py - y0, px - x0), a00, a01) and _angle_in_arc(math.atan2(py - y1, px - x1), b00, b01):
            out.append((px, py))
    return out


def _is_line(c) -> bool:
    return c.kind == "line" if isinstance(c, _Curve) else isinstance(c, Line)


def intersections(a, b) -> list[tuple[float, float]]:
    """Points where two lines, circles or arcs meet (ends included when they touch)."""
    if _is_line(a) and _is_line(b):
        return _line_line(a, b)
    if _is_line(a):
        return _line_circle(a, b)
    if _is_line(b):
        return _line_circle(b, a)
    return _circle_circle(a, b)


def _occt_intersections(a: _Curve, b: _Curve) -> list[tuple[tuple[float, float], float, float]]:
    """(point, parameter on a, parameter on b) where two curves meet, by OCCT."""
    from OCP.Geom2dAdaptor import Geom2dAdaptor_Curve
    from OCP.Geom2dInt import Geom2dInt_GInter

    found = Geom2dInt_GInter(Geom2dAdaptor_Curve(a.occt()), Geom2dAdaptor_Curve(b.occt()), INTERSECTION_TOLERANCE, INTERSECTION_TOLERANCE)
    out = []
    if not found.IsDone():
        return out
    for k in range(1, found.NbPoints() + 1):
        point = found.Point(k)
        value = point.Value()
        out.append(((value.X(), value.Y()), point.ParamOnFirst(), point.ParamOnSecond()))
    for k in range(1, found.NbSegments() + 1):  # an overlap: its two ends cut both curves
        segment = found.Segment(k)
        for has, get in ((segment.HasFirstPoint, segment.FirstPoint), (segment.HasLastPoint, segment.LastPoint)):
            if has():
                point = get()
                value = point.Value()
                out.append(((value.X(), value.Y()), point.ParamOnFirst(), point.ParamOnSecond()))
    return out


def _boxes_touch(a: _Curve, b: _Curve) -> bool:
    t = NODE_TOLERANCE
    return a.box[0] <= b.box[2] + t and b.box[0] <= a.box[2] + t and a.box[1] <= b.box[3] + t and b.box[1] <= a.box[3] + t


def _touching_pairs(curves: list[_Curve]) -> Iterator[tuple[_Curve, _Curve]]:
    """Pairs whose bounding boxes touch, by a sweep over the boxes' x ranges: each curve with those the sweep has met and
    not passed, in the order it met them. Which of them are level with the curve is asked of their heights (``Spans``,
    item E28): the sweep compared each curve with every one it had not passed, the whole of a page's column."""
    order = sorted(curves, key=lambda c: c.box[0])
    heights = Spans()
    for at, a in enumerate(order):
        start = a.box[0]

        def stands(j: int, start: float = start) -> bool:
            return order[j].box[2] + NODE_TOLERANCE >= start

        for j in sorted(heights.near(a.box[1] - NODE_TOLERANCE, a.box[3] + NODE_TOLERANCE, stands)):
            if _boxes_touch(a, order[j]):
                yield a, order[j]
        heights.add(at, a.box[1], a.box[3])


def _cut_all(curves: list[_Curve]) -> None:
    """Record every intersection on both curves."""
    for a, b in _touching_pairs(curves):
        if a.kind != "curve" and b.kind != "curve":
            for point in intersections(a, b):
                a.cuts.append(point)
                b.cuts.append(point)
            continue
        for point, ua, ub in _occt_intersections(a, b):
            a.cuts.append(ua if a.kind == "curve" else point)
            b.cuts.append(ub if b.kind == "curve" else point)


def _cut_pairs(curves: list[_Curve]) -> list[tuple[tuple[float, float], str, str]]:
    """Every intersection point with the two curves' entity IDs (the snap cache, chunk 4 item 5)."""
    out = []
    for a, b in _touching_pairs(curves):
        if a.kind != "curve" and b.kind != "curve":
            out.extend((point, a.entity_id, b.entity_id) for point in intersections(a, b))
        else:
            out.extend((point, a.entity_id, b.entity_id) for point, _ua, _ub in _occt_intersections(a, b))
    return out


# -- the planar graph ---------------------------------------------------------------------------


def cell(x: float, size: float) -> float:
    """A grid cell's index along one axis: ``floor(x / size)`` as an int key always gave it, so a tie between two
    nodes goes as before; a quotient past any int (a point 1e308 mm out, item E23) is its own key, never a raise."""
    q = x / size
    return math.floor(q) if math.isfinite(q) else q


class _Nodes:
    """Points clustered within ``NODE_TOLERANCE``, found through a hash grid
    of cells that size (a linear search took 11 s of a 400-entity split)."""

    def __init__(self) -> None:
        self.points: list[tuple[float, float]] = []
        self._cells: dict[tuple[float, float], list[int]] = {}

    def get(self, point: tuple[float, float]) -> int:
        cx, cy = cell(point[0], NODE_TOLERANCE), cell(point[1], NODE_TOLERANCE)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for i in self._cells.get((cx + dx, cy + dy), ()):
                    p = self.points[i]
                    if abs(p[0] - point[0]) <= NODE_TOLERANCE and abs(p[1] - point[1]) <= NODE_TOLERANCE:
                        return i
        self.points.append(point)
        index = len(self.points) - 1
        self._cells.setdefault((cx, cy), []).append(index)
        return index


def _split_line(curve: _Curve, nodes: _Nodes, first_index: int) -> list[SubEdge]:
    (x0, y0), (x1, y1) = curve.start, curve.end
    length2 = (x1 - x0) ** 2 + (y1 - y0) ** 2
    params = {0.0, 1.0}
    for px, py in curve.cuts:
        t = ((px - x0) * (x1 - x0) + (py - y0) * (y1 - y0)) / length2 if length2 else 0.0
        params.add(min(1.0, max(0.0, t)))
    ordered = sorted(params)
    pieces = [(ordered[i], ordered[i + 1]) for i in range(len(ordered) - 1) if ordered[i + 1] - ordered[i] > PARAM_TOLERANCE]
    out = []
    for index, (t0, t1) in enumerate(pieces):
        p0 = (x0 + t0 * (x1 - x0), y0 + t0 * (y1 - y0))
        p1 = (x0 + t1 * (x1 - x0), y0 + t1 * (y1 - y0))
        p0, p1 = nodes.points[nodes.get(p0)], nodes.points[nodes.get(p1)]
        if math.dist(p0, p1) > NODE_TOLERANCE:
            out.append(SubEdge(curve.entity_id, "line", p0, p1, index=first_index + index))
    return out


def _split_circular(curve: _Curve, nodes: _Nodes, first_index: int) -> list[SubEdge]:
    (cx, cy), r, a0, a1 = curve.center, curve.radius, curve.a0, curve.a1
    full = curve.kind == "circle"
    angles = set()
    for px, py in curve.cuts:
        angle = math.atan2(py - cy, px - cx)
        if full:
            angles.add(_norm_angle(angle))
        else:
            rel = _norm_angle(angle - a0)
            if rel <= a1 - a0 + 1e-9:
                angles.add(a0 + min(rel, a1 - a0))
    if full:
        if not angles:
            node = nodes.points[nodes.get((cx + r, cy))]
            return [SubEdge(curve.entity_id, "arc", node, node, (cx, cy), r, 0.0, 2 * math.pi, first_index)]
        ordered = sorted(angles)
    else:
        angles.update({a0, a1})
        ordered = sorted(angles)
    # Crossings that land on one node are one crossing, as a line's are: two circles held tangent cross a hair deep
    # (1e-14 mm), which reads as two crossings 3e-7 mm either side of the touch point, and the pieces kept between
    # them by angle began and ended on that one node, which no arc can join (fault 3, decision 50).
    node_of = [nodes.get((cx + r * math.cos(b), cy + r * math.sin(b))) for b in ordered]
    kept, kept_nodes = [ordered[0]], [node_of[0]]
    for b, node in zip(ordered[1:], node_of[1:]):
        if node != kept_nodes[-1]:
            kept.append(b)
            kept_nodes.append(node)
    if full:
        if len(kept) > 1 and kept_nodes[-1] == kept_nodes[0]:  # the last and the first a hair apart across angle 0
            kept.pop()
        kept.append(kept[0] + 2 * math.pi)  # one crossing left: the whole circle, a loop at it, as with a tangent line
    ordered = kept
    out = []
    index = first_index
    for k in range(len(ordered) - 1):
        b0, b1 = ordered[k], ordered[k + 1]
        if b1 - b0 <= 1e-9:
            continue
        p0 = nodes.points[nodes.get((cx + r * math.cos(b0), cy + r * math.sin(b0)))]
        p1 = nodes.points[nodes.get((cx + r * math.cos(b1), cy + r * math.sin(b1)))]
        out.append(SubEdge(curve.entity_id, "arc", p0, p1, (cx, cy), r, b0, b1, index))
        index += 1
    return out


def _split_general(curve: _Curve, nodes: _Nodes, first_index: int) -> list[SubEdge]:
    geom, u0, u1 = curve.geom, curve.u0, curve.u1

    def at(u: float) -> tuple[float, float]:
        p = geom.Value(u)
        return (p.X(), p.Y())

    if curve.periodic:
        period = u1 - u0
        params = sorted({u0 + ((u - u0) % period) for u in curve.cuts})
        if not params:
            node = nodes.points[nodes.get(curve.start)]
            return [SubEdge(curve.entity_id, "curve", node, node, index=first_index, curve=geom, u0=u0, u1=u1)]
        params.append(params[0] + period)
    else:
        params = sorted({u0, u1, *(min(u1, max(u0, u)) for u in curve.cuts)})
    kept = [params[0]]
    for u in params[1:-1]:  # cuts closer than a node are one cut
        if math.dist(at(u), at(kept[-1])) > NODE_TOLERANCE:
            kept.append(u)
    if len(kept) > 1 and math.dist(at(params[-1]), at(kept[-1])) <= NODE_TOLERANCE:
        kept[-1] = params[-1]  # a cut at the end is the end
    else:
        kept.append(params[-1])
    out = []
    index = first_index
    for b0, b1 in zip(kept, kept[1:]):
        if b1 - b0 <= PARAM_TOLERANCE:
            continue
        p0, p1 = nodes.points[nodes.get(at(b0))], nodes.points[nodes.get(at(b1))]
        if p0 == p1 and math.dist(at((b0 + b1) / 2), p0) <= NODE_TOLERANCE:
            continue  # no length
        out.append(SubEdge(curve.entity_id, "curve", p0, p1, index=index, curve=geom, u0=b0, u1=b1))
        index += 1
    return out


def _split(sketch: Sketch, nodes: _Nodes) -> list[SubEdge]:
    """Every profile curve cut at its intersections with the others."""
    curves = _profile_curves(sketch)
    _cut_all(curves)
    out: list[SubEdge] = []
    next_index: dict[str, int] = {}  # an entity with several curves (text) numbers its pieces on from one curve to the next
    for curve in curves:
        first = next_index.get(curve.entity_id, 0)
        if curve.kind == "line":
            pieces = _split_line(curve, nodes, first)
        elif curve.kind == "curve":
            pieces = _split_general(curve, nodes, first)
        else:
            pieces = _split_circular(curve, nodes, first)
        out.extend(pieces)
        next_index[curve.entity_id] = max([first - 1, *(p.index for p in pieces)]) + 1
    return out


def _prune(edges: list[SubEdge], nodes: _Nodes) -> list[SubEdge]:
    """Drop the sub-edges that end at a dead end, again and again, until every
    remaining sub-edge lies between nodes of degree two or more: a dangling
    piece bounds nothing, and left in it would appear twice (out and back)
    in the region it hangs into. Each dead end is followed inward as far as it
    goes, so a chain of any length costs its own pieces once (item E28: a pass
    of the whole sketch dropped one piece from each end, and an open contour
    of 4,000 lines took 9.5 s)."""
    ends = [(nodes.get(edge.start), nodes.get(edge.end)) for edge in edges]
    meeting: dict[int, list[int]] = {}
    for i, (a, b) in enumerate(ends):
        meeting.setdefault(a, []).append(i)
        meeting.setdefault(b, []).append(i)  # a loop stands twice at its node
    degree = {node: len(held) for node, held in meeting.items()}
    gone = [False] * len(edges)
    dead = [node for node, count in degree.items() if count < 2]
    while dead:
        for i in meeting[dead.pop()]:
            if gone[i]:
                continue
            gone[i] = True
            for node in ends[i]:
                degree[node] -= 1
                if degree[node] == 1:
                    dead.append(node)
    return [edge for edge, dropped in zip(edges, gone) if not dropped]


def _leaving_order(items: list[int], angle_of: list[float], curvature_of: list[float]) -> list[int]:
    """The half-edges leaving a node, counter-clockwise by direction. Edges that leave in the same direction
    (within ``ANGLE_TIE``: a circle touching a line, another circle or a curve there) are ordered by their
    curvature, the one bending right first: just past the node it lies clockwise of the others. By
    direction alone their order was whatever rounding gave, and the walk took the wrong edge on, so a
    tangent circle's disc and the regions round it came out as one invalid region (session 4f fix 2)."""
    def angle(i: int) -> float:
        a = angle_of[i]
        return a - 2 * math.pi if a > math.pi - ANGLE_TIE else a  # straight back along -x is one direction, either side of pi

    ordered = sorted(items, key=angle)
    out: list[int] = []
    group: list[int] = []
    for i in ordered:
        if group and angle(i) - angle(group[-1]) > ANGLE_TIE:
            out.extend(sorted(group, key=lambda j: (curvature_of[j], angle(j))))
            group = []
        group.append(i)
    out.extend(sorted(group, key=lambda j: (curvature_of[j], angle(j))))
    return out


@dataclass
class Cycle:
    """One closed walk of the split with an area: counter-clockwise it bounds a region, clockwise it is the outside of
    its island (a hole of the smallest region round it, or nothing). ``lead`` orders the cycles as the walk finds them:
    the first half-edge of the cycle by its curve's entity, its piece along the entity and its direction."""

    edges: list[SubEdge]
    polygon: list[tuple[float, float]]
    area: float  # signed: positive counter-clockwise
    lead: tuple[str, int, int]
    entities: frozenset[str]


def regions(sketch: Sketch) -> list[Region]:
    """The closed regions of the sketch's profile curves, smallest first."""
    return assemble(cycles(sketch))


def cycles(sketch: Sketch) -> list[Cycle]:
    """Every cycle of the split that has an area, in the order the walk finds them."""
    walked("regions", len(sketch.entities))
    nodes = _Nodes()
    edges = _prune(_split(sketch, nodes), nodes)
    if not edges:
        return []
    # half-edges: each sub-edge both ways, keyed by the node it leaves
    half: list[tuple[SubEdge, int, int]] = []  # (edge, from node, to node)
    for edge in edges:
        a, b = nodes.get(edge.start), nodes.get(edge.end)
        half.append((edge, a, b))
        half.append((edge.reversed(), b, a))
    outgoing: dict[int, list[int]] = {}
    for i, (edge, a, _b) in enumerate(half):
        outgoing.setdefault(a, []).append(i)
    angle_of = [math.atan2(*reversed(h[0].direction_at_start())) for h in half]
    curvature_of = [h[0].curvature_at_start() for h in half]
    position = [0] * len(half)  # each half-edge's place among those leaving its node
    for node, items in outgoing.items():
        outgoing[node] = _leaving_order(items, angle_of, curvature_of)
        for place, i in enumerate(outgoing[node]):
            position[i] = place
    twin = {i: (i + 1 if i % 2 == 0 else i - 1) for i in range(len(half))}
    used = [False] * len(half)
    cycles: list[list[int]] = []
    for start in range(len(half)):
        if used[start]:
            continue
        cycle = []
        current = start
        while True:
            used[current] = True
            cycle.append(current)
            _edge, _a, b = half[current]
            back = twin[current]
            options = outgoing[b]
            if len(options) == 1:
                nxt = options[0]  # a dead end: turn around
            else:
                nxt = options[(position[back] - 1) % len(options)]  # the next edge clockwise from the one we came back along
            if nxt == start:
                break
            if used[nxt]:
                break  # should not happen in a consistent walk; stop rather than loop forever
            current = nxt
        cycles.append(cycle)
    found: list[Cycle] = []
    for cycle in cycles:
        sub_edges = [half[i][0] for i in cycle]
        if len(cycle) == 2 and twin[cycle[0]] == cycle[1] and not sub_edges[0].is_loop:
            continue  # out and back along one dangling edge: no area
        polygon: list[tuple[float, float]] = []
        for edge in sub_edges:
            polygon.extend(edge.points()[:-1])
        area = _cycle_area(sub_edges)
        if abs(area) < 1e-9:
            continue
        first = edges[cycle[0] // 2]  # the walk starts each cycle at its lowest half-edge
        found.append(Cycle(sub_edges, polygon, area, (first.entity_id, first.index, cycle[0] % 2), frozenset(e.entity_id for e in sub_edges)))
    return found


def assemble(found: list[Cycle]) -> list[Region]:
    """The regions of ``found`` (the cycles in the walk's order), smallest first, each hole in the smallest region round it."""
    bounded: list[Region] = []
    outer_cycles: list[tuple[list[tuple[float, float]], list[SubEdge], float]] = []
    for cycle in found:
        if cycle.area > 0:
            bounded.append(Region(cycle.edges, [], cycle.polygon, [], cycle.area))
        else:
            outer_cycles.append((cycle.polygon, cycle.edges, -cycle.area))
    bounded.sort(key=lambda r: r.area)
    # a clockwise cycle lying inside a bounded region is a hole in the smallest region containing it;
    # the region it is the other side of has the same area (up to rounding), so "larger" has a margin.
    # A region holds a point only inside its own box: the holes are taken from left to right, and each is tried in the
    # regions the sweep stands in whose heights reach its point, the smallest first (item E28: each hole was tried in
    # every region smaller than its own, 9.6 s for 1,400 of them).
    boxes = [_polygon_box(region.polygon) for region in bounded]
    outlines = [Outline(region.polygon) for region in bounded]
    arriving = sorted(range(len(bounded)), key=lambda i: boxes[i][0])
    round_hole: list[int | None] = [None] * len(outer_cycles)
    heights, met = Spans(), 0
    for h in sorted(range(len(outer_cycles)), key=lambda h: outer_cycles[h][0][0][0]):
        polygon, _sub_edges, hole_area = outer_cycles[h]
        probe = polygon[0]
        while met < len(arriving) and boxes[arriving[met]][0] <= probe[0]:
            heights.add(arriving[met], boxes[arriving[met]][1], boxes[arriving[met]][3])
            met += 1

        def stands(i: int, x: float = probe[0]) -> bool:
            return boxes[i][2] >= x

        larger = hole_area * (1 + 1e-9) + 1e-9
        tried = [i for i in heights.near(probe[1], probe[1], stands) if bounded[i].area > larger]
        while tried:
            smallest = min(tried)  # ``bounded`` runs from the smallest
            if outlines[smallest].holds(probe) and not _point_in_polygon(bounded[smallest].polygon[0], polygon):
                round_hole[h] = smallest
                break
            tried.remove(smallest)
    # The holes go in by the walk's order, as they always stood. One that starts inside a hole its region has already (two
    # islands that meet at a point, where curves lie on each other) is that region's no more, and the next larger one
    # that holds it is sought as it always was.
    placed: dict[int, _Holes] = {}
    for (polygon, sub_edges, hole_area), i in zip(outer_cycles, round_hole):
        while i is not None and i in placed and placed[i].hold(polygon[0]):
            i = next((j for j in range(i + 1, len(bounded)) if outlines[j].holds(polygon[0]) and not _point_in_polygon(bounded[j].polygon[0], polygon)), None)
        if i is None:
            continue
        bounded[i].hole_polygons.append(polygon)
        bounded[i].holes.append(sub_edges)  # the clockwise walk round the hole, for the face's inner wire
        placed.setdefault(i, _Holes()).add(polygon)
    return bounded


class _Holes:
    """The holes one region has been given so far, asked whether a point lies in any of them."""

    def __init__(self) -> None:
        self._holes: list[tuple[float, float, Outline]] = []
        self._heights = Spans()

    def add(self, polygon: list[tuple[float, float]]) -> None:
        x0, y0, x1, y1 = _polygon_box(polygon)
        self._heights.add(len(self._holes), y0, y1)
        self._holes.append((x0, x1, Outline(polygon)))

    def hold(self, point: tuple[float, float]) -> bool:
        for i in self._heights.near(point[1], point[1]):
            x0, x1, outline = self._holes[i]
            if x0 <= point[0] <= x1 and outline.holds(point):
                return True
        return False


def _polygon_box(polygon: list[tuple[float, float]]) -> tuple[float, float, float, float]:
    """A box a point must lie in for ``_point_in_polygon`` to find it inside: the polygon's own, let out by more than a
    side's crossing is rounded by."""
    xs, ys = [p[0] for p in polygon], [p[1] for p in polygon]
    out = 1e-12 * max(map(abs, (min(xs), max(xs))))
    return (min(xs) - out, min(ys), max(xs) + out, max(ys))


BOX_MARGIN = 1e-3  # mm: boxes this close count as touching (a thousand node tolerances)
# The changed curves' boxes, as they were and as they are, past which the kept split gives no answer: each unchanged
# curve inside their box is judged against every one of them, so 8,000 curves changed inside 8,000 unchanged cost
# 3,292.9 ms where the whole split costs 247.2 ms (Mr. Hamilton's FAIL on item E14c, session PP49). 64 boxes are 32
# curves moved: an edit beside an import, not a piece of it relocated.
BOX_LIMIT = 64


def _box(entity: Any) -> tuple[float, float, float, float] | None:
    """A box that holds a line, a circle or an arc (an arc's is its circle's); None for any other curve, whose reach
    this does not judge."""
    if isinstance(entity, Line):
        (x0, y0), (x1, y1) = entity.start, entity.end
        return (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
    if isinstance(entity, (Circle, Arc)):
        (cx, cy), r = entity.center, abs(entity.radius)
        return (cx - r, cy - r, cx + r, cy + r)
    return None


def cycles_keeping(sketch: Sketch, before: Sketch, kept: list[Cycle], unchanged: frozenset[str]) -> list[Cycle] | None:
    """``cycles(sketch)`` from the last split's (item E14c, decision 533): ``kept`` are the cycles of ``before``, and
    ``unchanged`` the entities of ``sketch`` that are in ``before`` as they stand. Where no changed profile curve, as it
    was or as it is, comes within ``BOX_MARGIN`` of an unchanged one's box, the split of the unchanged curves is the one
    made then: their cycles are kept, the changed curves are split among themselves, and the two are put in the walk's
    order. None where that cannot be said (a box touched, a curve that is not a line, a circle or an arc in the
    sketch, the unchanged curves in another order, or more than ``BOX_LIMIT`` changed boxes): the caller splits the
    whole sketch.

    The one pass over the whole sketch left is the boxes' (a comparison of numbers for each unchanged curve)."""
    moved = [e for e in sketch.entities.values() if e.id not in unchanged and e.is_profile_edge]
    moved += [e for e in before.entities.values() if e.id not in unchanged and e.is_profile_edge]
    boxes = [box for box in map(_box, moved) if box is not None]
    if len(boxes) != len(moved):
        return None
    if len(boxes) > BOX_LIMIT:
        walked("box_tests", 0)  # too many to judge each unchanged curve against: the whole split is the cheaper
        return None
    if [i for i in before.entities if i in unchanged] != [i for i in sketch.entities if i in unchanged]:
        return None  # the unchanged curves stand in another order: the walk would find their cycles in another
    walked("boxes", len(unchanged))
    x0 = min((b[0] for b in boxes), default=0.0) - BOX_MARGIN
    y0 = min((b[1] for b in boxes), default=0.0) - BOX_MARGIN
    x1 = max((b[2] for b in boxes), default=0.0) + BOX_MARGIN
    y1 = max((b[3] for b in boxes), default=0.0) + BOX_MARGIN
    entities = sketch.entities
    tests = 0  # the comparisons made, at most BOX_LIMIT for each unchanged curve
    for entity in entities.values():  # in the sketch's order, never a set's
        if entity.id not in unchanged or not entity.is_profile_edge:
            continue
        box = _box(entity)
        if box is None:
            walked("box_tests", tests)
            return None
        if boxes and box[2] >= x0 and box[0] <= x1 and box[3] >= y0 and box[1] <= y1:
            # inside the changed curves' own box: judged against each of them
            for other in boxes:
                tests += 1
                if box[2] >= other[0] - BOX_MARGIN and box[0] <= other[2] + BOX_MARGIN and box[3] >= other[1] - BOX_MARGIN and box[1] <= other[3] + BOX_MARGIN:
                    walked("box_tests", tests)
                    return None
    walked("box_tests", tests)
    part = Sketch(dict(sketch.plane))
    part.entities.update((e.id, e) for e in sketch.entities.values() if e.id not in unchanged and e.is_profile_edge)
    found = [cycle for cycle in kept if cycle.entities <= unchanged] + (cycles(part) if part.entities else [])
    place = {entity_id: i for i, entity_id in enumerate(entities)}
    found.sort(key=lambda cycle: (place[cycle.lead[0]], cycle.lead[1], cycle.lead[2]))
    return found


def regions_with_edges(sketch: Sketch) -> list[Region]:
    """Kept for callers of the first draft: ``regions`` fills in every hole's sub-edges itself."""
    return regions(sketch)


def profile_keys(found: list[Region]) -> list[str]:
    """An id for each region made from its boundary, not from its place in the list (item E2): the names of the
    curves round it and round its holes, sorted and joined with ``+`` (``L1+L2+L3+L4``). A curve is named by its
    entity's id alone where the region holds every piece of that entity that bounds any region, so a line that meets the
    rectangle's edge from outside, cutting the edge in two, leaves the rectangle's id as it was; only where a region
    holds part of an entity is the piece named, ``<entity>/k`` for its k-th (a circle's two halves either side of a
    chord are ``C1/1+L1`` and ``C1/2+L1``; not the edges' ``#``, which the sketch selection reads as a spline's
    handle). Two bounded regions never share every piece, so the key is the region's own; a drawing elsewhere in the
    sketch, which moves the region's place in the list, leaves it as it was."""

    def round_it(region: Region) -> list[SubEdge]:
        return list(region.boundary) + [e for hole in region.holes for e in hole]

    bounding: dict[str, set[int]] = {}  # entity -> its pieces that bound any region
    for region in found:
        for edge in round_it(region):
            bounding.setdefault(edge.entity_id, set()).add(edge.index)
    keys: list[str] = []
    given: dict[str, int] = {}  # how many regions had a key already: counted, never sought among the keys (item E28)
    for region in found:
        held: dict[str, set[int]] = {}
        for edge in round_it(region):
            held.setdefault(edge.entity_id, set()).add(edge.index)
        names = [entity for entity, own in held.items() if own == bounding[entity]]
        names += [f"{entity}/{index + 1}" for entity, own in held.items() if own != bounding[entity] for index in own]
        key = "+".join(sorted(names))
        given[key] = same = given.get(key, 0) + 1
        keys.append(key if same == 1 else f"{key}~{same}")  # never met; kept so that two ids cannot be one
    return keys


def pick_region(found: list[Region], point: tuple[float, float]) -> int | None:
    """Index of the smallest region containing ``point`` (``found`` is smallest first)."""
    for index, region in enumerate(found):
        if region.contains(point):
            return index
    return None


def entity_ids_in_regions(found: list[Region]) -> set[str]:
    out: set[str] = set()
    for region in found:
        out.update(region.entity_ids)
    return out
