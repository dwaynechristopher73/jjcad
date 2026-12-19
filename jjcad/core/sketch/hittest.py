"""Picking, snapping and box selection on the projected 2D geometry (no Qt).

Everything works in *screen pixels*: the caller projects sketch points to
the screen with one callable, so hit testing, snapping and box selection
share one code path and one tolerance (plan 2.3). ``pick`` returns the
point reference under the cursor before any curve (U23): an endpoint, a
centre or a point entity within ``PICK_PIXELS``, else the nearest curve.
``box_select`` follows Phase 1's rule: an enclosing box (left to right)
takes the entities whose every point lies inside, a crossing box (right to
left) every entity it touches, a line crossing the box with both ends
outside included. Measured on 400 entities: 2.2 ms a pick, 1.9 ms a box
(chunk 2 spike), so no vectorisation is needed.

The sketch origin (``origin``, backlog P20, chunk 5 decision 22; reference
2.3) is picked like any point wherever a point is accepted: by Select, the
Dimension tool, the constraint tools, the patterns' Center Point and
Scale's Point. A point of the geometry lying on it wins the tie (its
distance is read ``ORIGIN_YIELD_PX`` longer, as the snaps do, departure
38). A box never selects it.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable

from jjcad.core.sketch.entity_types import spec_of
from jjcad.core.sketch.model import ORIGIN, Arc, BSpline, Circle, Entity, Line, Sketch
from jjcad.core.sketch.regions import Spans

PICK_PIXELS = 6.0  # how close the cursor must be to pick a curve
SNAP_PIXELS = 8.0  # how close the cursor must be to snap onto an existing point
ORIGIN_YIELD_PX = 1e-6  # the origin's distance is read this much longer: a point of the geometry on it wins the tie

Project = Callable[[float, float], tuple[float, float]]


def pixels_per_mm(project: Project, axis: tuple[float, float] = (1.0, 0.0)) -> float:
    """Screen pixels per millimetre along the plane's x axis (or ``axis``), read over a span at least 100 px long: the
    projection is in whole pixels, so one millimetre read 0 or 1 below a pixel per millimetre, and the grid fell back to
    its 10 mm default and the snaps' reach shrank (X21)."""
    return math.hypot(*_axis_per_mm(project, axis))


def _axis_per_mm(project: Project, axis: tuple[float, float]) -> tuple[float, float]:
    """Where a millimetre along ``axis`` of the plane goes on screen, in pixels (x, y), read over a span at least 100 px long."""
    a = project(0.0, 0.0)
    span = 1.0
    while True:
        b = project(axis[0] * span, axis[1] * span)
        dx, dy = b[0] - a[0], b[1] - a[1]
        if math.hypot(dx, dy) >= 100.0 or span >= 1e6:
            return dx / span, dy / span
        span *= 10.0


FORESHORTENED = 0.98  # the grid's lines read this much closer than the plane's x axis or more: an orbited view


def grid_pixels_per_mm(project: Project) -> float:
    """The grid's scale: how far apart on screen two grid lines a millimetre apart stand, the closer of the two
    directions' (S189 note 2, chunk 6b item N20: read along x only, an orbited view drew the lines across the
    foreshortened axis bunched). A square millimetre of the plane covers ``area`` square pixels, so the lines x = const
    stand ``area`` over the y axis's length apart and the lines y = const ``area`` over the x axis's: in a view orbited
    about a screen axis that is the foreshortened axis's read, and in one orbited and turned in its plane, where the two
    axes no longer stand square on screen, it is less than either (N20's review). Square on, the read differs from the x
    axis's only by the projection's whole-pixel rounding, under 1 per cent over the 100 px span, and the x read keeps the
    grid it had."""
    ex, ey = _axis_per_mm(project, (1.0, 0.0)), _axis_per_mm(project, (0.0, 1.0))
    along_x, along_y = math.hypot(*ex), math.hypot(*ey)
    if along_x <= 0.0 or along_y <= 0.0:
        return along_x
    area = abs(ex[0] * ey[1] - ex[1] * ey[0])
    gap = min(area / along_y, area / along_x)
    return gap if gap < along_x * FORESHORTENED else along_x


def _reach_of(entity: Entity) -> tuple[float, float, float, float]:
    """A box that holds the whole of an entity, its drawn curve and its points: a spline's poles hold its curve."""
    if isinstance(entity, Line):
        points = [entity.start, entity.end]
    elif isinstance(entity, BSpline):
        points = entity.poles
    elif isinstance(entity, (Circle, Arc)):
        (x, y), r = entity.center, abs(entity.radius)
        points = [(x - r, y - r), (x + r, y + r)]
    else:
        points = [*spec_of(entity).sample(entity), *entity.points().values()]
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return (min(xs), min(ys), max(xs), max(ys))


class Nearby:
    """A large sketch's entities by place (Phase 2.5 item E28): a hover over a sketch of 11,165 curves measured every one
    of them, 1.2 s a move. ``around`` gives those whose box comes within a few pixels of a screen point, in the sketch's
    own order, and the caller's own test decides among them, as it did among all. Made of the sketch as it stands:
    the editor drops it when the sketch changes (``SketchEditor.nearby``)."""

    MARGIN = 3.0  # pixels: the projection rounds a place to the pixel grid

    def __init__(self, sketch: Sketch, step: Callable[[], None] | None = None) -> None:
        self.sketch = sketch
        self.entities = list(sketch.entities.values())
        self._x, self._y = Spans(), Spans()
        for at, entity in enumerate(self.entities):
            x0, y0, x1, y1 = _reach_of(entity)
            self._x.add(at, x0, x1)
            self._y.add(at, y0, y1)
            if step is not None and at % 1000 == 999:
                step()

    def around(self, screen: tuple[float, float], project: Project, tolerance: float) -> list[Entity]:
        (ax, bx), (ay, by) = _axis_per_mm(project, (1.0, 0.0)), _axis_per_mm(project, (0.0, 1.0))
        det = ax * by - bx * ay
        if not abs(det) > 1e-12:  # the plane seen edge on: no place in it stands under the pointer
            return self.entities
        x = y = 0.0
        for _turn in range(8):  # the scale is read off whole pixels: each turn takes the place a hundred times nearer
            at = project(x, y)
            dx, dy = screen[0] - at[0], screen[1] - at[1]
            x, y = x + (dx * by - dy * ay) / det, y + (dy * ax - dx * bx) / det
            if math.hypot(dx, dy) <= 1.0:
                break
        else:
            return self.entities
        reach = tolerance + self.MARGIN
        rx, ry = reach * (abs(by) + abs(ay)) / abs(det), reach * (abs(ax) + abs(bx)) / abs(det)
        return [self.entities[at] for at in sorted(self._x.near(x - rx, x + rx) & self._y.near(y - ry, y + ry))]


def _asked(sketch: Sketch, screen: tuple[float, float], project: Project, tolerance: float, near: Nearby | None) -> Iterable[Entity]:
    """The entities a pick measures: those near the pointer where the caller has them by place, else every one."""
    return sketch.entities.values() if near is None else near.around(screen, project, tolerance)


def _segment_distance(p: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
    ax, ay = a
    bx, by = b
    px, py = p
    dx, dy = bx - ax, by - ay
    length2 = dx * dx + dy * dy
    if length2 == 0:
        return math.dist(p, a)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / length2))
    return math.dist(p, (ax + t * dx, ay + t * dy))


def _curve_distance(p: tuple[float, float], entity, project: Project) -> float:
    """Distance from a screen point to a curve: its spec's polyline projected
    (a line's two ends; an arc or circle every pi/16, as chunk 2 measured)."""
    best = math.inf
    previous = None
    for x, y in spec_of(entity).sample(entity):
        current = project(x, y)
        if previous is not None:
            best = min(best, _segment_distance(p, previous, current))
        previous = current
    return best


def _is_curve(entity) -> bool:
    return spec_of(entity).is_curve


def hit_test(sketch: Sketch, screen: tuple[float, float], project: Project, tolerance: float = PICK_PIXELS, near: Nearby | None = None) -> str | None:
    """The entity under a screen point: the nearest point entity within
    ``tolerance``, else the nearest curve within it, else None."""
    best_point: tuple[float, str] | None = None
    asked = list(_asked(sketch, screen, project, tolerance, near))
    for entity in asked:
        if not _is_curve(entity):
            for x, y in spec_of(entity).sample(entity):
                d = math.dist(screen, project(x, y))
                if d <= tolerance and (best_point is None or d < best_point[0]):
                    best_point = (d, entity.id)
    if best_point is not None:
        return best_point[1]
    best: tuple[float, str] | None = None
    for entity in asked:
        if not _is_curve(entity):
            continue
        d = _curve_distance(screen, entity, project)
        if d <= tolerance and (best is None or d < best[0]):
            best = (d, entity.id)
    return best[1] if best else None


def nearest_point(sketch: Sketch, screen: tuple[float, float], project: Project, tolerance: float = PICK_PIXELS, near: Nearby | None = None) -> str | None:
    """The nearest point reference within ``tolerance`` pixels, the sketch origin among them (P20); a point of
    the geometry on the origin is taken before it."""
    best: tuple[float, str] | None = None
    for entity in _asked(sketch, screen, project, tolerance, near):
        for role, at in entity.points().items():
            d = math.dist(screen, project(*at))
            if d <= tolerance and (best is None or d < best[0]):
                best = (d, entity.id if not role else f"{entity.id}.{role}")
    d = math.dist(screen, project(0.0, 0.0)) + ORIGIN_YIELD_PX
    if d <= tolerance and (best is None or d < best[0]):
        best = (d, ORIGIN)
    return best[1] if best is not None else None


def pick(sketch: Sketch, screen: tuple[float, float], project: Project, tolerance: float = PICK_PIXELS, near: Nearby | None = None) -> str | None:
    """What is under a screen point: the nearest point reference (``L1.end``,
    ``C1.center``, ``P1``, the sketch origin) within ``tolerance``, else the
    nearest curve's ID, else None. Points come before curves (U23). ``near``:
    a large sketch's entities by place (``SketchEditor.nearby``)."""
    point = nearest_point(sketch, screen, project, tolerance, near)
    if point is not None:
        return point
    return hit_test(sketch, screen, project, tolerance, near)


def pick_kinds(sketch: Sketch, screen: tuple[float, float], project: Project, kinds: tuple[str, ...], tolerance: float = PICK_PIXELS, near: Nearby | None = None) -> str | None:
    """``pick`` restricted to the kinds a constraint tool accepts at this
    step: ``point`` (point references and point entities), ``line``,
    ``circle``, ``arc``. Points still come first when accepted."""
    if "point" in kinds:
        point = nearest_point(sketch, screen, project, tolerance, near)
        if point is not None:
            return point
    best_curve: tuple[float, str] | None = None
    for entity in _asked(sketch, screen, project, tolerance, near):
        if entity.type not in kinds or not _is_curve(entity):
            continue
        d = _curve_distance(screen, entity, project)
        if d <= tolerance and (best_curve is None or d < best_curve[0]):
            best_curve = (d, entity.id)
    return best_curve[1] if best_curve else None


def _sample_points(entity, project: Project) -> list[tuple[float, float]]:
    """Projected points along an entity: its spec's polyline."""
    return [project(x, y) for x, y in spec_of(entity).sample(entity)]


def _inside(p: tuple[float, float], rect: tuple[float, float, float, float]) -> bool:
    x0, y0, x1, y1 = rect
    return x0 <= p[0] <= x1 and y0 <= p[1] <= y1


def segment_crosses_rect(a: tuple[float, float], b: tuple[float, float], rect: tuple[float, float, float, float]) -> bool:
    """Does the segment a-b touch the axis-aligned rectangle (Liang-Barsky clipping)?"""
    x0, y0, x1, y1 = rect
    dx, dy = b[0] - a[0], b[1] - a[1]
    t_in, t_out = 0.0, 1.0
    for p, q in ((-dx, a[0] - x0), (dx, x1 - a[0]), (-dy, a[1] - y0), (dy, y1 - a[1])):
        if p == 0:
            if q < 0:
                return False
            continue
        t = q / p
        if p < 0:
            if t > t_out:
                return False
            t_in = max(t_in, t)
        else:
            if t < t_in:
                return False
            t_out = min(t_out, t)
    return t_in <= t_out


def box_select(sketch: Sketch, rect: tuple[float, float, float, float], project: Project, crossing: bool) -> list[str]:
    """Entity IDs inside a screen rectangle ``(x0, y0, x1, y1)`` (any corner
    order): fully enclosed, or touched when ``crossing``."""
    x0, y0, x1, y1 = rect
    rect = (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
    out: list[str] = []
    for entity in sketch.entities.values():
        points = _sample_points(entity, project)
        if not crossing:
            if all(_inside(p, rect) for p in points):
                out.append(entity.id)
            continue
        if any(_inside(p, rect) for p in points) or any(segment_crosses_rect(p, q, rect) for p, q in zip(points, points[1:])):
            out.append(entity.id)
    return out


def snap_point(sketch: Sketch, screen: tuple[float, float], project: Project, exclude: set[str] = frozenset(), tolerance: float = SNAP_PIXELS) -> str | None:
    """The nearest existing point reference within ``tolerance`` pixels
    (endpoints, centres and point entities), skipping ``exclude``."""
    best: tuple[float, str] | None = None
    for ref in sketch.point_refs():
        if ref in exclude or sketch.entity_of(ref) in exclude:
            continue
        d = math.dist(screen, project(*sketch.point(ref)))
        if d <= tolerance and (best is None or d < best[0]):
            best = (d, ref)
    return best[1] if best else None
