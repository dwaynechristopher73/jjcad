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
"""

from __future__ import annotations

import math
from collections.abc import Callable

from jjcad.core.sketch.model import Arc, Circle, Line, Point, Sketch

PICK_PIXELS = 6.0  # how close the cursor must be to pick a curve
SNAP_PIXELS = 8.0  # how close the cursor must be to snap onto an existing point

Project = Callable[[float, float], tuple[float, float]]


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


def _arc_distance(p: tuple[float, float], sketch_center: tuple[float, float], radius: float, start: float, end: float, project: Project) -> float:
    """Distance from a screen point to an arc sampled into a polyline."""
    samples = max(8, int(abs(end - start) / (math.pi / 16)) + 1)
    best = math.inf
    previous = None
    for i in range(samples + 1):
        angle = start + (end - start) * i / samples
        current = project(sketch_center[0] + radius * math.cos(angle), sketch_center[1] + radius * math.sin(angle))
        if previous is not None:
            best = min(best, _segment_distance(p, previous, current))
        previous = current
    return best


def hit_test(sketch: Sketch, screen: tuple[float, float], project: Project, tolerance: float = PICK_PIXELS) -> str | None:
    """The entity under a screen point: the nearest point entity within
    ``tolerance``, else the nearest curve within it, else None."""
    best_point: tuple[float, str] | None = None
    for entity in sketch.entities.values():
        if isinstance(entity, Point):
            d = math.dist(screen, project(*entity.at))
            if d <= tolerance and (best_point is None or d < best_point[0]):
                best_point = (d, entity.id)
    if best_point is not None:
        return best_point[1]
    best: tuple[float, str] | None = None
    for entity in sketch.entities.values():
        if isinstance(entity, Line):
            d = _segment_distance(screen, project(*entity.start), project(*entity.end))
        elif isinstance(entity, Circle):
            d = _arc_distance(screen, entity.center, entity.radius, 0.0, 2 * math.pi, project)
        elif isinstance(entity, Arc):
            d = _arc_distance(screen, entity.center, entity.radius, entity.start_angle, entity.end_angle, project)
        else:
            continue
        if d <= tolerance and (best is None or d < best[0]):
            best = (d, entity.id)
    return best[1] if best else None


def pick(sketch: Sketch, screen: tuple[float, float], project: Project, tolerance: float = PICK_PIXELS) -> str | None:
    """What is under a screen point: the nearest point reference (``L1.end``,
    ``C1.center``, ``P1``) within ``tolerance``, else the nearest curve's ID,
    else None. Points come before curves (U23)."""
    best: tuple[float, str] | None = None
    for ref in sketch.point_refs():
        d = math.dist(screen, project(*sketch.point(ref)))
        if d <= tolerance and (best is None or d < best[0]):
            best = (d, ref)
    if best is not None:
        return best[1]
    return hit_test(sketch, screen, project, tolerance)


def pick_kinds(sketch: Sketch, screen: tuple[float, float], project: Project, kinds: tuple[str, ...], tolerance: float = PICK_PIXELS) -> str | None:
    """``pick`` restricted to the kinds a constraint tool accepts at this
    step: ``point`` (point references and point entities), ``line``,
    ``circle``, ``arc``. Points still come first when accepted."""
    if "point" in kinds:
        best: tuple[float, str] | None = None
        for ref in sketch.point_refs():
            d = math.dist(screen, project(*sketch.point(ref)))
            if d <= tolerance and (best is None or d < best[0]):
                best = (d, ref)
        if best is not None:
            return best[1]
    best_curve: tuple[float, str] | None = None
    for entity in sketch.entities.values():
        if entity.type not in kinds or isinstance(entity, Point):
            continue
        if isinstance(entity, Line):
            d = _segment_distance(screen, project(*entity.start), project(*entity.end))
        elif isinstance(entity, Circle):
            d = _arc_distance(screen, entity.center, entity.radius, 0.0, 2 * math.pi, project)
        else:
            d = _arc_distance(screen, entity.center, entity.radius, entity.start_angle, entity.end_angle, project)
        if d <= tolerance and (best_curve is None or d < best_curve[0]):
            best_curve = (d, entity.id)
    return best_curve[1] if best_curve else None


def _sample_points(entity, project: Project) -> list[tuple[float, float]]:
    """Projected points along an entity: the ends of a line, a polyline for arcs and circles."""
    if isinstance(entity, Point):
        return [project(*entity.at)]
    if isinstance(entity, Line):
        return [project(*entity.start), project(*entity.end)]
    if isinstance(entity, Circle):
        a0, a1 = 0.0, 2 * math.pi
    else:
        a0, a1 = entity.start_angle, entity.end_angle
    steps = max(8, int(abs(a1 - a0) / (math.pi / 16)) + 1)
    cx, cy = entity.center
    return [project(cx + entity.radius * math.cos(a0 + (a1 - a0) * i / steps), cy + entity.radius * math.sin(a0 + (a1 - a0) * i / steps)) for i in range(steps + 1)]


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
