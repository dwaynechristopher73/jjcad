"""Object snaps, tracking and the grid snap (Phase 2 chunk 4 item 5;
reference 2.3, 9.3, 14.7; no Qt).

Fusion has no OSNAP mode set: hovering near geometry shows a marker for the
endpoint, midpoint, centre, on-curve point or intersection under the
cursor, dashed tracking lines show alignment, and clicking while a marker
shows writes the matching constraint (2.3). Ctrl suppresses every snap for
that pick; Shift forces the midpoint of the line or arc under the cursor
(9.2: Midpoint takes a line or an arc; chunk 6b item N19) and, in
Line, makes the line tangent to a clicked circle (2.3, 11). Hovering a
curve for a moment adds it to the inference set, so parallel and
perpendicular hints appear for it (2.3; the 400 ms dwell is the UI's,
item 7). No quadrant snap (answer 3, departure 4).

Spike D decided the shape of this module (STATUS, chunk 4 spikes): the
finders work in sketch millimetres with the pixel tolerance converted by
the scale at the cursor (``SnapQuery.mm_per_px``), and everything that
depends only on the sketch (the points, the midpoints, the curves'
polylines and the intersection cache) is built once per commit into a
``SnapContext`` with grid buckets, so a cursor move only looks into a few
cells. Its measured figures (all finders 0.078 ms median at 400 entities,
the cache 8.2 ms) set the limits the tests keep in two tiers.

**Precedence** (departure 5): the *object* group first (points before
curves: endpoint, centre and concentric, the sketch origin after a point
of the geometry on it (departure 38), intersection, midpoint; then
tangent; then on-curve, each group's nearest), then *tracking* (horizontal
and vertical alignment with the inference points, the tangent continuing
from an arc, parallel and perpendicular to the inference curves), then the
*grid* (Snap to grid on). API 1.9 ``register_snap(snap_id, finder, group,
order)`` adds a finder to a group; the built-ins are registered the same
way by the sketch plugin and are also the fallback when no plugin is loaded.

A ``Snap`` says where the point goes, what it landed on, the dashed lines
to draw and the badge pictogram to show at the cursor (item 7), and
``snap_constraints`` turns it into the constraints the click writes.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import Any

from jjcad.core.sketch.model import ORIGIN, Arc, Circle, Line, Sketch

POINT_PIXELS = 8.0  # a point snap (the chunk 1 coincident snap's 8 px)
CURVE_PIXELS = 6.0  # on-curve and the Shift midpoint (the pick tolerance)
TRACK_PIXELS = 6.0  # alignment (the chunk 1 axis inference's 6 px)
GROUPS = ("object", "tracking", "grid")
CELL_MM = 10.0  # grid bucket size for the per-commit tables
MAX_CELL_SPAN = 6  # a query never looks further than this many cells each way (a far-zoomed-out view)
MOST_CELLS = 4096  # an item whose box covers more cells than this stands in none (item E29): a slanted line of some 0.6 m
ORIGIN_YIELD_MM = 1e-9  # the origin's distance is read this much longer: a point of the geometry on it wins the tie


Point2 = tuple[float, float]


@dataclass(frozen=True)
class Snap:
    """Where a pick lands and why."""

    kind: str  # endpoint, center, concentric, intersection, midpoint, tangent, on_curve, horizontal, vertical, tracking, parallel, perpendicular, grid, or a plugin's
    point: Point2  # sketch millimetres
    ref: str | None = None  # the point ("L1.end", "C1.center") or curve ("L1") it lands on
    refs: tuple[str, ...] = ()  # intersection: both curves; tracking: the aligned inference points (horizontal first); parallel: the line
    pixels: float = 0.0  # from the cursor
    group: str = "object"
    rank: int = 0  # within a group, lower wins before distance
    lines: tuple[tuple[Point2, Point2], ...] = ()  # dashed tracking lines (sketch mm)
    glyph: str = ""  # the badge pictogram shown beside the cursor (a name in badges.BADGE_NAMES; "hv" turns for a vertical snap)


@dataclass
class SnapQuery:
    """One cursor position and what the running tool knows."""

    point: Point2  # the cursor on the sketch plane
    mm_per_px: float  # the scale at the cursor
    ctrl: bool = False
    shift: bool = False
    exclude: frozenset[str] = frozenset()  # point refs and entity IDs never snapped to (the entity being drawn)
    anchor: Point2 | None = None  # the point the entity is drawn from (a line's start)
    anchor_ref: str | None = None
    continue_direction: Point2 | None = None  # the chain continues from an arc: its tangent at the anchor
    continue_from: str | None = None  # that arc's ID
    tangent_to_circles: bool = False  # Line: Shift over a circle or arc makes the line tangent to it
    placing: str = "point"  # "center" while a circle or arc centre is placed: a centre snap is concentric
    inference_points: tuple[tuple[str, Point2], ...] = ()  # (ref, position) for horizontal and vertical tracking
    inference_curves: tuple[str, ...] = ()  # line IDs hovered long enough (parallel and perpendicular)
    grid: float | None = None  # the grid spacing when Snap to grid is on


class _Grid:
    """Items bucketed by the cells their boxes cover. One that covers more than ``MOST_CELLS`` stands in no cell and is
    among every answer, the finder's own distance deciding as it does for the rest: a slanted line of 30 m stood in 9
    million cells, 4.3 s of every commit, and one at the sketch's reach asked for more than any memory holds (item E29)."""

    def __init__(self, cell: float = CELL_MM) -> None:
        self.cell = cell
        self.cells: dict[tuple[int, int], list[int]] = {}
        self.wide: list[int] = []

    def _key(self, x: float, y: float) -> tuple[int, int]:
        return (int(math.floor(x / self.cell)), int(math.floor(y / self.cell)))

    def add(self, index: int, x0: float, y0: float, x1: float, y1: float) -> None:
        (i0, j0), (i1, j1) = self._key(x0, y0), self._key(x1, y1)
        if (i1 - i0 + 1) * (j1 - j0 + 1) > MOST_CELLS:
            self.wide.append(index)
            return
        for i in range(i0, i1 + 1):
            for j in range(j0, j1 + 1):
                self.cells.setdefault((i, j), []).append(index)

    def near(self, point: Point2, radius: float) -> set[int]:
        span = min(MAX_CELL_SPAN, int(math.ceil(radius / self.cell)))
        ci, cj = self._key(*point)
        out: set[int] = set(self.wide)
        for i in range(ci - span, ci + span + 1):
            for j in range(cj - span, cj + span + 1):
                out.update(self.cells.get((i, j), ()))
        return out


@dataclass
class SnapContext:
    """What the finders need from a sketch, built once per commit."""

    sketch: Sketch
    points: list[tuple[str, str, Point2]] = field(default_factory=list)  # (ref, kind, position); kind "endpoint" or "center"
    midpoints: list[tuple[str, Point2]] = field(default_factory=list)  # (line or arc ID, position)
    middles: dict[str, Point2] = field(default_factory=dict)  # a line's or an arc's middle, by its ID (Shift's forced midpoint)
    segments: list[tuple[str, Point2, Point2]] = field(default_factory=list)  # every curve's polyline
    intersections: list[tuple[Point2, str, str]] = field(default_factory=list)  # (position, curve a, curve b)
    lines: dict[str, tuple[Point2, Point2]] = field(default_factory=dict)
    point_grid: _Grid = field(default_factory=_Grid)
    midpoint_grid: _Grid = field(default_factory=_Grid)
    segment_grid: _Grid = field(default_factory=_Grid)
    intersection_grid: _Grid = field(default_factory=_Grid)
    _curves: dict[str, Any] = field(default_factory=dict)  # entity ID -> Geom2d curve, made on demand

    def curve2d(self, entity_id: str):
        if entity_id not in self._curves:
            from jjcad.core.sketch.entity_types import spec_of

            entity = self.sketch.entities[entity_id]
            spec = spec_of(entity)
            self._curves[entity_id] = spec.curve2d(entity) if spec.curve2d is not None else None
        return self._curves[entity_id]


def _snappable_curves(sketch: Sketch) -> list:
    """Curves the snaps see: construction and centerlines too (2.4: usable
    for constraints); not text, whose letters are not constrainable."""
    from jjcad.core.sketch.entity_types import spec_of

    out = []
    for entity in sketch.entities.values():
        spec = spec_of(entity)
        if spec.is_curve and entity.type != "text":
            out.append(entity)
    return out


def snap_points(sketch: Sketch) -> list[tuple[str, str, Point2]]:
    """The points the point snap lands on, as (ref, kind, position): the sketch origin first, a point of every sketch
    (session 4g fix 6: a click or a typed point on it joins it), then every point of the geometry but a text's."""
    out: list[tuple[str, str, Point2]] = [(ORIGIN, "endpoint", (0.0, 0.0))]
    for ref in sketch.point_refs():
        entity = sketch.entities[sketch.entity_of(ref)]
        if entity.type == "text":
            continue
        out.append((ref, "center" if ref.partition(".")[2] == "center" else "endpoint", sketch.point(ref)))
    return out


def find_drop_point(sketch: Sketch, point: Point2, mm_per_px: float, exclude: frozenset[str] = frozenset()) -> Snap | None:
    """The point a dragged point let go at ``point`` lands on (chunk 6b item F24): the point a drawing tool's pick
    there would snap to (``find_points``: the same points, the same reach, the origin yielding a tie), read from the
    sketch itself. A drag moves the geometry on every move, so the per-commit tables would be built again each time
    (23 ms at 400 entities, spike D); this walk is one distance per point. ``exclude`` holds the dragged point and
    the points already joined to it, which lie under it all the way."""
    tol = POINT_PIXELS * mm_per_px
    best = None
    for ref, kind, xy in snap_points(sketch):
        if ref in exclude:
            continue
        d = math.dist(xy, point) + (ORIGIN_YIELD_MM if ref == ORIGIN else 0.0)
        if d <= tol and (best is None or d < best[2]):
            best = (ref, kind, d, xy)
    if best is None:
        return None
    ref, kind, d, xy = best
    return Snap(kind, xy, ref, pixels=d / mm_per_px if mm_per_px > 0 else 0.0, glyph="coincident")


def build_context(sketch: Sketch) -> SnapContext:
    """The per-commit tables: points, midpoints, polylines and the intersection cache (spike D: 23 ms at 400 entities)."""
    from jjcad.core.sketch.entity_types import spec_of
    from jjcad.core.sketch.regions import _Curve, _cut_pairs, _piece_curve

    context = SnapContext(sketch)
    for ref, kind, xy in snap_points(sketch):
        context.points.append((ref, kind, xy))
        context.point_grid.add(len(context.points) - 1, xy[0], xy[1], xy[0], xy[1])
    curves = _snappable_curves(sketch)
    occt_curves: list[_Curve] = []
    for entity in curves:
        spec = spec_of(entity)
        if isinstance(entity, (Line, Arc)):
            mid = arc_middle(entity) if isinstance(entity, Arc) else ((entity.start[0] + entity.end[0]) / 2, (entity.start[1] + entity.end[1]) / 2)
            context.midpoints.append((entity.id, mid))
            context.midpoint_grid.add(len(context.midpoints) - 1, mid[0], mid[1], mid[0], mid[1])
            context.middles[entity.id] = mid
        if isinstance(entity, Line):
            context.lines[entity.id] = (entity.start, entity.end)
        poly = spec.sample(entity)
        for a, b in zip(poly, poly[1:]):
            context.segments.append((entity.id, a, b))
            context.segment_grid.add(len(context.segments) - 1, min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))
        if isinstance(entity, Line):
            c = _Curve(entity.id, "line", start=entity.start, end=entity.end)
        elif isinstance(entity, Circle):
            c = _Curve(entity.id, "circle", center=entity.center, radius=entity.radius, a0=0.0, a1=2 * math.pi)
        elif isinstance(entity, Arc):
            a0, a1 = entity.span  # an arc of negative sweep covers end to start (X11)
            c = _Curve(entity.id, "arc", center=entity.center, radius=entity.radius, a0=a0, a1=a1)
        elif spec.curve2d is not None:
            c = _piece_curve(entity.id, spec.curve2d(entity))
        else:
            continue
        if c.kind != "curve":
            from jjcad.core.sketch.regions import _analytic_box

            c.box = _analytic_box(c)
        occt_curves.append(c)
    seen: set[tuple[float, float, str, str]] = set()
    for point, a, b in _cut_pairs(occt_curves):
        if a == b:
            continue
        key = (round(point[0], 6), round(point[1], 6), *sorted((a, b)))
        if key in seen:
            continue
        seen.add(key)
        context.intersections.append((point, a, b))
        context.intersection_grid.add(len(context.intersections) - 1, point[0], point[1], point[0], point[1])
    return context


# -- helpers -------------------------------------------------------------------------------------


def _project_segment(p: Point2, a: Point2, b: Point2) -> tuple[Point2, float]:
    dx, dy = b[0] - a[0], b[1] - a[1]
    length2 = dx * dx + dy * dy
    t = 0.0 if length2 < 1e-24 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / length2))
    q = (a[0] + t * dx, a[1] + t * dy)
    return q, math.dist(p, q)


def _excluded(query: SnapQuery, ref: str) -> bool:
    return ref in query.exclude or ref.partition(".")[0] in query.exclude


def _exact_on_curve(context: SnapContext, entity_id: str, near: Point2) -> Point2:
    """The curve's own nearest point to ``near`` (the polyline found the curve)."""
    entity = context.sketch.entities[entity_id]
    if isinstance(entity, Line):
        return _project_segment(near, entity.start, entity.end)[0]
    if isinstance(entity, (Circle, Arc)):
        cx, cy = entity.center
        d = math.dist(near, entity.center)
        if d < 1e-12:
            return near
        return (cx + (near[0] - cx) * entity.radius / d, cy + (near[1] - cy) * entity.radius / d)
    curve = context.curve2d(entity_id)
    if curve is None:
        return near
    from OCP.Geom2dAPI import Geom2dAPI_ProjectPointOnCurve
    from OCP.gp import gp_Pnt2d

    projection = Geom2dAPI_ProjectPointOnCurve(gp_Pnt2d(*near), curve)
    if projection.NbPoints() == 0:
        return near
    p = projection.NearestPoint()
    return (p.X(), p.Y())


def _nearest_curve(context: SnapContext, query: SnapQuery, tolerance_mm: float) -> tuple[str, Point2, float] | None:
    best = None
    for index in context.segment_grid.near(query.point, tolerance_mm):
        entity_id, a, b = context.segments[index]
        if entity_id in query.exclude:
            continue
        q, d = _project_segment(query.point, a, b)
        if d <= tolerance_mm and (best is None or d < best[2]):
            best = (entity_id, q, d)
    return best


# -- the built-in finders --------------------------------------------------------------------------


def find_points(context: SnapContext, query: SnapQuery) -> list[Snap]:
    """Endpoint and centre (concentric while a centre is placed onto a circle's or arc's centre), the
    sketch origin among them; a point of the geometry on the origin is taken before the origin, so a
    curve's end there keeps its tangent and a chain its start (departure 38)."""
    tol = POINT_PIXELS * query.mm_per_px
    best = None
    for index in context.point_grid.near(query.point, tol):
        ref, kind, xy = context.points[index]
        d = math.dist(xy, query.point) + (ORIGIN_YIELD_MM if ref == ORIGIN else 0.0)
        if d <= tol and not _excluded(query, ref) and (best is None or d < best[2]):
            best = (ref, kind, d, xy)
    if best is None:
        return []
    ref, kind, d, xy = best
    if kind == "center":
        owner = context.sketch.entities[ref.partition(".")[0]]
        if query.placing == "center" and isinstance(owner, (Circle, Arc)):
            return [Snap("concentric", xy, owner.id, pixels=d / query.mm_per_px, glyph="concentric")]
        return [Snap("center", xy, ref, pixels=d / query.mm_per_px, glyph="coincident")]
    return [Snap("endpoint", xy, ref, pixels=d / query.mm_per_px, glyph="coincident")]


def find_intersections(context: SnapContext, query: SnapQuery) -> list[Snap]:
    tol = POINT_PIXELS * query.mm_per_px
    best = None
    for index in context.intersection_grid.near(query.point, tol):
        xy, a, b = context.intersections[index]
        if a in query.exclude or b in query.exclude:
            continue
        d = math.dist(xy, query.point)
        if d <= tol and (best is None or d < best[0]):
            best = (d, xy, a, b)
    if best is None:
        return []
    d, xy, a, b = best
    return [Snap("intersection", xy, refs=(a, b), pixels=d / query.mm_per_px, glyph="coincident")]


def arc_middle(arc: Arc) -> Point2:
    """An arc's midpoint: half way round its sweep, whichever way it turns (the solver's Midpoint holds the same angle)."""
    middle = (arc.start_angle + arc.end_angle) / 2
    return (arc.center[0] + arc.radius * math.cos(middle), arc.center[1] + arc.radius * math.sin(middle))


def find_midpoints(context: SnapContext, query: SnapQuery) -> list[Snap]:
    """A line's or an arc's midpoint near the cursor; with Shift, the midpoint of the line or arc under the cursor
    wherever it is along it (9.2, chunk 6b item N19). Where Shift offers Line's tangent to an arc (2.3, 11:
    ``find_tangent_to_circle``, once Line has its start outside the arc's circle), that arc offers no midpoint, near or
    forced (Confirm row U100); anywhere else Shift forces the middle (N19's review, major 1)."""
    tangent_to: str | None = None
    if query.shift:
        hit = _nearest_curve(context, query, CURVE_PIXELS * query.mm_per_px)
        if hit is not None and find_tangent_to_circle(context, query):
            tangent_to = hit[0]
        elif hit is not None and hit[0] in context.middles:
            mid = context.middles[hit[0]]
            return [Snap("midpoint", mid, hit[0], pixels=math.dist(mid, query.point) / query.mm_per_px, rank=-1, glyph="midpoint")]
    tol = POINT_PIXELS * query.mm_per_px
    best = None
    for index in context.midpoint_grid.near(query.point, tol):
        entity_id, xy = context.midpoints[index]
        d = math.dist(xy, query.point)
        if d <= tol and entity_id not in query.exclude and entity_id != tangent_to and (best is None or d < best[0]):
            best = (d, xy, entity_id)
    if best is None:
        return []
    d, xy, entity_id = best
    return [Snap("midpoint", xy, entity_id, pixels=d / query.mm_per_px, glyph="midpoint")]


def find_tangent_to_circle(context: SnapContext, query: SnapQuery) -> list[Snap]:
    """Line with Shift over a circle or arc: the end goes to the tangent point from the line's start (2.3, 11)."""
    if not (query.shift and query.tangent_to_circles and query.anchor is not None):
        return []
    hit = _nearest_curve(context, query, CURVE_PIXELS * query.mm_per_px)
    if hit is None:
        return []
    entity = context.sketch.entities[hit[0]]
    if not isinstance(entity, (Circle, Arc)):
        return []
    (cx, cy), r = entity.center, entity.radius
    ax, ay = query.anchor
    d = math.hypot(ax - cx, ay - cy)
    if d <= r + 1e-9:
        return []  # the start is on or inside the circle: no tangent line from it
    base = math.atan2(ay - cy, ax - cx)
    spread = math.acos(r / d)
    candidates = [(cx + r * math.cos(base + s * spread), cy + r * math.sin(base + s * spread)) for s in (1.0, -1.0)]
    if isinstance(entity, Arc):
        from jjcad.core.sketch.regions import _angle_in_arc

        candidates = [p for p in candidates if _angle_in_arc(math.atan2(p[1] - cy, p[0] - cx), *entity.span)]
    if not candidates:
        return []
    point = min(candidates, key=lambda p: math.dist(p, query.point))
    return [Snap("tangent", point, entity.id, pixels=math.dist(point, query.point) / query.mm_per_px, rank=1, glyph="tangent")]


def find_on_curve(context: SnapContext, query: SnapQuery) -> list[Snap]:
    hit = _nearest_curve(context, query, CURVE_PIXELS * query.mm_per_px)
    if hit is None:
        return []
    point = _exact_on_curve(context, hit[0], hit[1])
    return [Snap("on_curve", point, hit[0], pixels=math.dist(point, query.point) / query.mm_per_px, rank=2, glyph="coincident")]


def _on_ray(query: SnapQuery, origin: Point2, direction: Point2) -> tuple[Point2, float] | None:
    """The cursor projected onto the ray from ``origin`` along ``direction`` (forward only), and its distance in pixels."""
    length = math.hypot(*direction)
    if length < 1e-12:
        return None
    ux, uy = direction[0] / length, direction[1] / length
    t = (query.point[0] - origin[0]) * ux + (query.point[1] - origin[1]) * uy
    if t / query.mm_per_px <= TRACK_PIXELS:
        return None  # too close to the origin for a direction to mean anything
    q = (origin[0] + t * ux, origin[1] + t * uy)
    return q, math.dist(q, query.point) / query.mm_per_px


def find_alignment(context: SnapContext, query: SnapQuery) -> list[Snap]:
    """Horizontal and vertical tracking from the inference points (the anchor among them): a point level
    with one and plumb with another lands where the two tracking lines cross."""
    tol = TRACK_PIXELS * query.mm_per_px
    sources = list(query.inference_points)
    if query.anchor is not None and not any(ref == query.anchor_ref and ref for ref, _p in sources):
        sources.append((query.anchor_ref or "", query.anchor))
    best_h = best_v = None
    px, py = query.point
    for ref, (qx, qy) in sources:
        dy, dx = abs(py - qy), abs(px - qx)
        if dy <= tol and dx > tol and (best_h is None or dy < best_h[0]):
            best_h = (dy, ref, (qx, qy))
        if dx <= tol and dy > tol and (best_v is None or dx < best_v[0]):
            best_v = (dx, ref, (qx, qy))
    if best_h is not None and best_v is not None and best_h[1] != best_v[1]:
        point = (best_v[2][0], best_h[2][1])
        return [Snap("tracking", point, refs=(best_h[1], best_v[1]), pixels=math.dist(point, query.point) / query.mm_per_px, group="tracking",
                     lines=((best_h[2], point), (best_v[2], point)), glyph="hv")]
    if best_h is not None:
        point = (px, best_h[2][1])
        return [Snap("horizontal", point, refs=(best_h[1],), pixels=best_h[0] / query.mm_per_px, group="tracking", lines=((best_h[2], point),), glyph="hv")]
    if best_v is not None:
        point = (best_v[2][0], py)
        return [Snap("vertical", point, refs=(best_v[1],), pixels=best_v[0] / query.mm_per_px, group="tracking", lines=((best_v[2], point),), glyph="hv")]
    return []


def find_tangent_continuation(context: SnapContext, query: SnapQuery) -> list[Snap]:
    """A line leaving an arc's end along the arc's tangent (9.3, U25)."""
    if query.anchor is None or query.continue_direction is None:
        return []
    hit = _on_ray(query, query.anchor, query.continue_direction)
    if hit is None or hit[1] > TRACK_PIXELS:
        return []
    point, pixels = hit
    return [Snap("tangent", point, query.continue_from, pixels=pixels, group="tracking", rank=-1, lines=((query.anchor, point),), glyph="tangent")]


def find_parallel_perpendicular(context: SnapContext, query: SnapQuery) -> list[Snap]:
    """The line being drawn parallel or perpendicular to a line in the inference set."""
    if query.anchor is None:
        return []
    best = None
    for line_id in query.inference_curves:
        if line_id not in context.lines or line_id in query.exclude:
            continue
        (x0, y0), (x1, y1) = context.lines[line_id]
        u = (x1 - x0, y1 - y0)
        for kind, direction in (("parallel", u), ("parallel", (-u[0], -u[1])), ("perpendicular", (-u[1], u[0])), ("perpendicular", (u[1], -u[0]))):
            hit = _on_ray(query, query.anchor, direction)
            if hit is not None and hit[1] <= TRACK_PIXELS and (best is None or hit[1] < best[0]):
                best = (hit[1], kind, hit[0], line_id)
    if best is None:
        return []
    pixels, kind, point, line_id = best
    return [Snap(kind, point, refs=(line_id,), pixels=pixels, group="tracking", lines=((query.anchor, point),), glyph=kind)]


def find_grid(context: SnapContext, query: SnapQuery) -> list[Snap]:
    if not query.grid or query.grid <= 0:
        return []
    g = query.grid
    point = (round(query.point[0] / g) * g, round(query.point[1] / g) * g)
    return [Snap("grid", point, pixels=math.dist(point, query.point) / query.mm_per_px, group="grid")]


@dataclass(frozen=True)
class SnapFinder:
    id: str
    finder: Callable[[SnapContext, SnapQuery], list[Snap] | Snap | None]
    group: str = "object"
    order: int = 0


BUILTIN_FINDERS: tuple[SnapFinder, ...] = (
    SnapFinder("endpoint", find_points, "object", 10),
    SnapFinder("intersection", find_intersections, "object", 20),
    SnapFinder("midpoint", find_midpoints, "object", 30),
    SnapFinder("tangent", find_tangent_to_circle, "object", 40),
    SnapFinder("on_curve", find_on_curve, "object", 50),
    SnapFinder("tangent_continuation", find_tangent_continuation, "tracking", 10),
    SnapFinder("alignment", find_alignment, "tracking", 20),
    SnapFinder("parallel", find_parallel_perpendicular, "tracking", 30),
    SnapFinder("grid", find_grid, "grid", 10),
)


def finders() -> list[SnapFinder]:
    """The registered finders (API 1.9 ``register_snap``) and the built-ins nobody replaced, in group and order."""
    from jjcad.core.registry import registry

    registered = {s.id: s.finder for s in registry.snaps()}
    out = {f.id: f for f in BUILTIN_FINDERS}
    out.update(registered)
    return sorted(out.values(), key=lambda f: (GROUPS.index(f.group) if f.group in GROUPS else len(GROUPS), f.order, f.id))


def find_all(context: SnapContext, query: SnapQuery) -> list[Snap]:
    """Every candidate, best first (group, then rank, then distance); Ctrl gives none."""
    if query.ctrl:
        return []
    out: list[Snap] = []
    for finder in finders():
        found = finder.finder(context, query)
        if found is None:
            continue
        for snap in [found] if isinstance(found, Snap) else found:
            out.append(snap if snap.group == finder.group else replace(snap, group=finder.group))
    out.sort(key=lambda s: (GROUPS.index(s.group) if s.group in GROUPS else len(GROUPS), s.rank, s.pixels))
    return out


def find(context: SnapContext, query: SnapQuery) -> Snap | None:
    """The snap a click here would take: object before tracking before grid."""
    found = find_all(context, query)
    return found[0] if found else None


def snap_constraints(snap: Snap, point_ref: str, entity_id: str | None = None, line_anchor_ref: str | None = None) -> list[tuple[str, list[str]]]:
    """The constraints a pick on ``snap`` writes for the new point
    ``point_ref`` (of the new entity ``entity_id``, a line from
    ``line_anchor_ref`` when there is one): coincident on a point or curve,
    midpoint, two coincidents at an intersection, concentric, tangent,
    horizontal or vertical (on the new line itself when it aligns with its
    own start, else between the two points), parallel, perpendicular;
    the grid writes nothing."""
    kind = snap.kind
    if kind in ("endpoint", "center"):
        return [("coincident", [snap.ref, point_ref])]
    if kind == "on_curve":
        return [("coincident", [point_ref, snap.ref])]
    if kind == "intersection":
        return [("coincident", [point_ref, snap.refs[0]]), ("coincident", [point_ref, snap.refs[1]])]
    if kind == "midpoint":
        return [("midpoint", [point_ref, snap.ref])]
    if kind == "concentric" and entity_id is not None:
        return [("concentric", [snap.ref, entity_id])]
    if kind == "tangent" and entity_id is not None and snap.ref:
        if snap.group == "object":  # Shift onto a circle: the end lies on it and the line touches it
            return [("coincident", [point_ref, snap.ref]), ("tangent", [entity_id, snap.ref])]
        return [("tangent", [snap.ref, entity_id])]  # continuing from an arc: the joint's coincident is the chain's
    if kind in ("horizontal", "vertical", "tracking"):
        axes = ("horizontal",) if kind == "horizontal" else ("vertical",) if kind == "vertical" else ("horizontal", "vertical")
        out = []
        for axis, source in zip(axes, snap.refs):
            if entity_id is not None and line_anchor_ref is not None and source == line_anchor_ref:
                out.append((axis, [entity_id]))
            elif source:
                out.append((axis, [source, point_ref]))
        return out
    if kind in ("parallel", "perpendicular") and entity_id is not None:
        return [(kind, [entity_id, snap.refs[0]])]
    return []
