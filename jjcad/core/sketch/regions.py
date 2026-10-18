"""Closed regions of a sketch: the full planar region split (reference 2.1,
8; no Qt, no OCCT).

Fusion shades every closed region the profile curves bound, including the
regions that crossing curves cut out of each other (a centerline across a
rectangle gives two profiles), and a click inside a shaded region selects
the smallest one. This module computes those regions from the profile
edges (construction never bounds a profile, a centerline does, 2.1):

1. every pairwise intersection of lines, circles and arcs is found;
2. each curve is split at its endpoints and intersections into sub-edges
   between *nodes* (points clustered within ``NODE_TOLERANCE``);
3. the sub-edges form a planar graph whose faces are walked half-edge by
   half-edge, always taking the next edge counter-clockwise from the one
   arrived on, so every minimal cycle comes out once;
4. a counter-clockwise cycle (positive area) is a bounded region; a
   clockwise one is the outer boundary of a connected part of the graph
   and becomes a hole of the smallest region that contains it, if any.

``Region`` carries its boundary and holes as sub-edges (each a piece of one
entity, with the entity ID, so Phase 4 can name faces after sketch edges),
a sampled polygon for picking and its area. ``pick_region`` returns the
smallest region containing a point. Measured in the tests on 50 and 400
random entities (the limits come from that measurement).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from jjcad.core.sketch.model import Arc, Circle, Line, Sketch

NODE_TOLERANCE = 1e-6  # mm: points this close are one node
PARAM_TOLERANCE = 1e-9
ARC_SAMPLES_PER_RADIAN = 6


@dataclass
class SubEdge:
    entity_id: str
    kind: str  # "line" or "arc" (a circle piece is an arc; a whole circle is an arc of 2 pi)
    start: tuple[float, float]
    end: tuple[float, float]
    center: tuple[float, float] | None = None
    radius: float = 0.0
    a0: float = 0.0  # arc: start angle
    a1: float = 0.0  # arc: end angle (counter-clockwise from a0 when a1 > a0)
    index: int = 0  # the piece's order along its entity (for stable sub-edge names)

    @property
    def is_full_circle(self) -> bool:
        return self.kind == "arc" and abs(abs(self.a1 - self.a0) - 2 * math.pi) < 1e-9

    def points(self) -> list[tuple[float, float]]:
        """Sample points from start to end (ends included)."""
        if self.kind == "line":
            return [self.start, self.end]
        cx, cy = self.center
        sweep = self.a1 - self.a0
        n = max(4, int(abs(sweep) * ARC_SAMPLES_PER_RADIAN) + 1)
        return [(cx + self.radius * math.cos(self.a0 + sweep * i / n), cy + self.radius * math.sin(self.a0 + sweep * i / n)) for i in range(n + 1)]

    def direction_at_start(self) -> tuple[float, float]:
        if self.kind == "line":
            return _unit(self.end[0] - self.start[0], self.end[1] - self.start[1])
        sign = 1.0 if self.a1 >= self.a0 else -1.0
        return (-sign * math.sin(self.a0), sign * math.cos(self.a0))

    def reversed(self) -> SubEdge:
        return SubEdge(self.entity_id, self.kind, self.end, self.start, self.center, self.radius, self.a1, self.a0, self.index)


@dataclass
class Region:
    boundary: list[SubEdge]
    holes: list[list[SubEdge]] = field(default_factory=list)
    polygon: list[tuple[float, float]] = field(default_factory=list)
    hole_polygons: list[list[tuple[float, float]]] = field(default_factory=list)
    area: float = 0.0

    @property
    def entity_ids(self) -> list[str]:
        out: list[str] = []
        for edge in self.boundary:
            if edge.entity_id not in out:
                out.append(edge.entity_id)
        return out

    def contains(self, point: tuple[float, float]) -> bool:
        if not _point_in_polygon(point, self.polygon):
            return False
        return not any(_point_in_polygon(point, hole) for hole in self.hole_polygons)

    @property
    def centroid(self) -> tuple[float, float]:
        xs = [p[0] for p in self.polygon]
        ys = [p[1] for p in self.polygon]
        return (sum(xs) / len(xs), sum(ys) / len(ys))


# -- geometry helpers --------------------------------------------------------------------------


def _unit(dx: float, dy: float) -> tuple[float, float]:
    length = math.hypot(dx, dy)
    return (dx / length, dy / length) if length > 1e-15 else (1.0, 0.0)


def _norm_angle(a: float) -> float:
    while a < 0:
        a += 2 * math.pi
    while a >= 2 * math.pi:
        a -= 2 * math.pi
    return a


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


def _cycle_area(sub_edges: list[SubEdge]) -> float:
    """Exact signed area of a cycle: the polygon through the sub-edge ends
    plus the circular segment each arc bulges by (positive counter-clockwise)."""
    area = _polygon_area([edge.start for edge in sub_edges])
    for edge in sub_edges:
        if edge.kind == "arc":
            sweep = edge.a1 - edge.a0
            area += edge.radius * edge.radius / 2 * (sweep - math.sin(sweep))
    return area


def _point_in_polygon(point: tuple[float, float], polygon: list[tuple[float, float]]) -> bool:
    inside = False
    px, py = point
    n = len(polygon)
    for i in range(n):
        x0, y0 = polygon[i]
        x1, y1 = polygon[(i + 1) % n]
        if (y0 > py) != (y1 > py):
            x = x0 + (py - y0) * (x1 - x0) / (y1 - y0)
            if x > px:
                inside = not inside
    return inside


# -- intersections -----------------------------------------------------------------------------


def _circle_params(entity) -> tuple[tuple[float, float], float, float, float]:
    if isinstance(entity, Circle):
        return entity.center, entity.radius, 0.0, 2 * math.pi
    a0, a1 = entity.start_angle, entity.end_angle
    if a1 < a0:
        a1 += 2 * math.pi
    return entity.center, entity.radius, a0, a1


def _line_line(a: Line, b: Line) -> list[tuple[float, float]]:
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


def _line_circle(line: Line, curve) -> list[tuple[float, float]]:
    (cx, cy), r, a0, a1 = _circle_params(curve)
    (x1, y1), (x2, y2) = line.start, line.end
    dx, dy = x2 - x1, y2 - y1
    fx, fy = x1 - cx, y1 - cy
    qa = dx * dx + dy * dy
    if qa < 1e-18:
        return []
    qb = 2 * (fx * dx + fy * dy)
    qc = fx * fx + fy * fy - r * r
    disc = qb * qb - 4 * qa * qc
    if disc < -1e-9:
        return []
    disc = max(disc, 0.0)
    out = []
    for t in {(-qb - math.sqrt(disc)) / (2 * qa), (-qb + math.sqrt(disc)) / (2 * qa)}:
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


def intersections(a, b) -> list[tuple[float, float]]:
    """Points where two profile curves meet (ends included when they touch)."""
    if isinstance(a, Line) and isinstance(b, Line):
        return _line_line(a, b)
    if isinstance(a, Line):
        return _line_circle(a, b)
    if isinstance(b, Line):
        return _line_circle(b, a)
    return _circle_circle(a, b)


# -- the planar graph ---------------------------------------------------------------------------


class _Nodes:
    """Points clustered within ``NODE_TOLERANCE``, found through a hash grid
    of cells that size (a linear search took 11 s of a 400-entity split)."""

    def __init__(self) -> None:
        self.points: list[tuple[float, float]] = []
        self._cells: dict[tuple[int, int], list[int]] = {}

    def get(self, point: tuple[float, float]) -> int:
        cx, cy = int(math.floor(point[0] / NODE_TOLERANCE)), int(math.floor(point[1] / NODE_TOLERANCE))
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


def _split(sketch: Sketch, nodes: _Nodes) -> list[SubEdge]:
    """Every profile curve cut at its intersections with the others."""
    curves = [e for e in sketch.entities.values() if e.is_profile_edge and isinstance(e, (Line, Circle, Arc))]
    cuts: dict[str, list[tuple[float, float]]] = {c.id: [] for c in curves}
    for i, a in enumerate(curves):
        for b in curves[i + 1:]:
            for point in intersections(a, b):
                cuts[a.id].append(point)
                cuts[b.id].append(point)
    out: list[SubEdge] = []
    for curve in curves:
        if isinstance(curve, Line):
            (x0, y0), (x1, y1) = curve.start, curve.end
            length2 = (x1 - x0) ** 2 + (y1 - y0) ** 2
            params = {0.0, 1.0}
            for px, py in cuts[curve.id]:
                t = ((px - x0) * (x1 - x0) + (py - y0) * (y1 - y0)) / length2 if length2 else 0.0
                params.add(min(1.0, max(0.0, t)))
            ordered = sorted(params)
            pieces = [(ordered[i], ordered[i + 1]) for i in range(len(ordered) - 1) if ordered[i + 1] - ordered[i] > PARAM_TOLERANCE]
            for index, (t0, t1) in enumerate(pieces):
                p0 = (x0 + t0 * (x1 - x0), y0 + t0 * (y1 - y0))
                p1 = (x0 + t1 * (x1 - x0), y0 + t1 * (y1 - y0))
                p0, p1 = nodes.points[nodes.get(p0)], nodes.points[nodes.get(p1)]
                if math.dist(p0, p1) > NODE_TOLERANCE:
                    out.append(SubEdge(curve.id, "line", p0, p1, index=index))
            continue
        (cx, cy), r, a0, a1 = _circle_params(curve)
        angles = set()
        for px, py in cuts[curve.id]:
            angle = math.atan2(py - cy, px - cx)
            if isinstance(curve, Circle):
                angles.add(_norm_angle(angle))
            else:
                rel = _norm_angle(angle - a0)
                if rel <= a1 - a0 + 1e-9:
                    angles.add(a0 + min(rel, a1 - a0))
        if isinstance(curve, Circle):
            if not angles:
                start = (cx + r, cy)
                node = nodes.points[nodes.get(start)]
                out.append(SubEdge(curve.id, "arc", node, node, (cx, cy), r, 0.0, 2 * math.pi, 0))
                continue
            ordered = sorted(angles)
            ordered.append(ordered[0] + 2 * math.pi)
        else:
            angles.update({a0, a1})
            ordered = sorted(angles)
        for index in range(len(ordered) - 1):
            b0, b1 = ordered[index], ordered[index + 1]
            if b1 - b0 <= 1e-9:
                continue
            p0 = nodes.points[nodes.get((cx + r * math.cos(b0), cy + r * math.sin(b0)))]
            p1 = nodes.points[nodes.get((cx + r * math.cos(b1), cy + r * math.sin(b1)))]
            out.append(SubEdge(curve.id, "arc", p0, p1, (cx, cy), r, b0, b1, index))
    return out


def _prune(edges: list[SubEdge], nodes: _Nodes) -> list[SubEdge]:
    """Drop the sub-edges that end at a dead end, again and again, until every
    remaining sub-edge lies between nodes of degree two or more: a dangling
    piece bounds nothing, and left in it would appear twice (out and back)
    in the region it hangs into."""
    alive = list(edges)
    while True:
        degree: dict[int, int] = {}
        for edge in alive:
            a, b = nodes.get(edge.start), nodes.get(edge.end)
            degree[a] = degree.get(a, 0) + 1
            degree[b] = degree.get(b, 0) + 1
        kept = [e for e in alive if degree[nodes.get(e.start)] >= 2 and degree[nodes.get(e.end)] >= 2]
        if len(kept) == len(alive):
            return kept
        alive = kept


def regions(sketch: Sketch) -> list[Region]:
    """The closed regions of the sketch's profile curves, smallest first."""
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
    for node, items in outgoing.items():
        items.sort(key=lambda i: angle_of[i])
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
                position = options.index(back)
                nxt = options[(position - 1) % len(options)]  # the next edge clockwise from the one we came back along
            if nxt == start:
                break
            if used[nxt]:
                break  # should not happen in a consistent walk; stop rather than loop forever
            current = nxt
        cycles.append(cycle)
    bounded: list[Region] = []
    outer_cycles: list[tuple[list[tuple[float, float]], list[SubEdge]]] = []
    for cycle in cycles:
        sub_edges = [half[i][0] for i in cycle]
        if len(cycle) == 2 and twin[cycle[0]] == cycle[1] and not sub_edges[0].is_full_circle:
            continue  # out and back along one dangling edge: no area
        polygon: list[tuple[float, float]] = []
        for edge in sub_edges:
            polygon.extend(edge.points()[:-1])
        area = _cycle_area(sub_edges)
        if abs(area) < 1e-9:
            continue
        if area > 0:
            bounded.append(Region(sub_edges, [], polygon, [], area))
        else:
            outer_cycles.append((polygon, sub_edges))
    bounded.sort(key=lambda r: r.area)
    # a clockwise cycle lying inside a bounded region is a hole in the smallest region containing it
    for polygon, sub_edges in outer_cycles:
        probe = polygon[0]
        for region in bounded:
            if region.contains(probe) and not any(_point_in_polygon(p, polygon) for p in region.polygon[:1]) and region.area > abs(_cycle_area(sub_edges)):
                region.hole_polygons.append(polygon)
                region.holes.append(sub_edges)  # the clockwise walk round the hole, for the face's inner wire
                break
    return bounded


def regions_with_edges(sketch: Sketch) -> list[Region]:
    """Kept for callers of the first draft: ``regions`` fills in every hole's sub-edges itself."""
    return regions(sketch)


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
