"""Picking and snapping on the projected 2D geometry (no Qt).

Both work in *screen pixels*: the caller projects sketch points to the
screen with one callable, so hit testing, snapping and later box selection
share one code path and one tolerance (plan 2.3). Points are picked before
curves (U23).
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
