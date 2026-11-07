"""Where constraint badges sit (reference 9.2, 6.8, 14.9; no Qt).

A badge is a small light-grey outline pictogram beside the geometry it
constrains: one per member for Equal, Parallel, Perpendicular, Collinear,
Tangent (near the tangent point) and Symmetry (plus one on the axis), one
at the point for a point-on-curve Coincident and a Midpoint, one near the
shared centre for Concentric. Point-to-point Coincident and Fix have none
(14.9, 9.2: fixed geometry turns green instead). Chunk 4 item 10: the
polygon composite has one badge at its centre point (U14; a hexagon
outline, departure 20), the curved slot's composite one on its path arc (a
slot outline, departure 21), and an ellipse's half-axis alignment shows the
point-on-curve coincident badge at the half-axis line's outer end
(departure 22).

``badge_anchors`` gives, for every badge, the sketch point it belongs to
and a pixel offset (perpendicular to the curve, so the badge sits beside
the line rather than on it). Several badges on one entity are stacked
along the curve so they never overlap; several at one point (a Center
Rectangle's centre on both diagonals) stand in a row centred under it with
a gap between them (chunk 6b item N13). The hit boxes are generous
(``BADGE_HIT_PIXELS``) because users hit the dimension when aiming for a
badge (6.8). The overlay painter projects the anchors and draws the
pictograms; picking uses the same rectangles.

Lines, circles and arcs are placed exactly as in chunk 2; every other
entity type is looked up in the registry (API 1.9, chunk 4 item 7) and its
badge sits half way along the spec's polyline, turned with the polyline
there. ``BADGE_NAMES`` lists the pictograms the painter draws, which the
snap glyphs (``core.sketch.snaps``) and the constraint tools' cursor
pictograms also use.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

from jjcad.core.sketch.model import Arc, Circle, Line, Point, Sketch, SketchError

BADGE_SIZE = 12.0  # the pictogram, pixels
BADGE_HIT_PIXELS = 16.0  # the hit box, generous (6.8)
BADGE_OFFSET = 14.0  # from the curve to the badge centre, pixels
BADGE_STEP = 16.0  # between stacked badges on one entity, pixels
BADGE_GAP = 4.0  # between the badges in a row at one point, pixels (chunk 6b item N13)

# the badge name per constraint type ("" for none)
BADGE_OF = {
    "horizontal": "hv",
    "vertical": "hv",
    "coincident": "coincident",
    "tangent": "tangent",
    "equal": "equal",
    "parallel": "parallel",
    "perpendicular": "perpendicular",
    "fix": "",
    "midpoint": "midpoint",
    "concentric": "concentric",
    "collinear": "collinear",
    "symmetric": "symmetric",
    "polygon": "polygon",
    "slot_arc": "slot",
    "ellipse_major": "coincident",
    "ellipse_minor": "coincident",
    "curvature": "curvature",
    "offset": "offset",  # chunk 5 item 5: two parallel strokes with a tie, midway between the chains (6.5)
    "pattern": "pattern",  # chunk 5 item 7: a grid of dots beside the seed, or dots on a ring at the centre (``pattern_circular``; 7, U63)
}
# every pictogram the painter draws: the badges, plus the padlock Fix shows at the cursor (9.1) and the circular pattern's ring
BADGE_NAMES = frozenset(name for name in BADGE_OF.values() if name) | {"fix", "pattern_circular"}


def tool_pictogram(constraint_type: str) -> str:
    """The pictogram a constraint tool shows beside the cursor (reference 9.1): its badge, the padlock for Fix."""
    if constraint_type == "fix":
        return "fix"
    if constraint_type == "horizontal_vertical":  # one tool for both (9.2, 14.10)
        return "hv"
    return BADGE_OF.get(constraint_type, "")


@dataclass(frozen=True)
class BadgeAnchor:
    constraint_id: str
    badge: str  # the pictogram name
    at: tuple[float, float]  # sketch coordinates the badge belongs to
    direction: tuple[float, float]  # the curve's unit tangent there (sketch coordinates), for the stacking and the offset
    slot: int  # 0, 1, 2... along the curve when several badges share an entity
    rotate: bool = False  # the Horizontal/Vertical comb turns for a vertical line
    row: int = 0  # how many badges stand in a row at this badge's point (two or more), else 0


def _unit(dx: float, dy: float) -> tuple[float, float]:
    length = math.hypot(dx, dy)
    return (dx / length, dy / length) if length > 1e-12 else (1.0, 0.0)


def _polyline_middle(poly: list[tuple[float, float]]) -> tuple[tuple[float, float], tuple[float, float]]:
    """Half way along a polyline by length, and the unit direction of the segment there."""
    lengths = [math.dist(a, b) for a, b in zip(poly, poly[1:])]
    total = sum(lengths)
    if total < 1e-12:
        return poly[0], (1.0, 0.0)
    half, run = total / 2, 0.0
    for (a, b), length in zip(zip(poly, poly[1:]), lengths):
        if run + length >= half and length > 1e-12:
            t = (half - run) / length
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), _unit(b[0] - a[0], b[1] - a[1])
        run += length
    a, b = poly[-2], poly[-1]
    return b, _unit(b[0] - a[0], b[1] - a[1])


def _polyline_direction_at(poly: list[tuple[float, float]], at: tuple[float, float]) -> tuple[float, float]:
    """The unit direction of the polyline segment nearest ``at``."""
    best = None
    for a, b in zip(poly, poly[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length2 = dx * dx + dy * dy
        if length2 < 1e-24:
            continue
        t = max(0.0, min(1.0, ((at[0] - a[0]) * dx + (at[1] - a[1]) * dy) / length2))
        d = math.dist(at, (a[0] + t * dx, a[1] + t * dy))
        if best is None or d < best[0]:
            best = (d, (dx, dy))
    return _unit(*best[1]) if best is not None else (1.0, 0.0)


def _curve_anchor(sketch: Sketch, entity_id: str) -> tuple[tuple[float, float], tuple[float, float]]:
    """The midpoint of a curve and its unit tangent there. Lines, circles and
    arcs exactly as chunk 2 placed them; any other registered curve (API 1.9:
    an ellipse, a spline, an add-on's) half way along its spec's polyline."""
    entity = sketch.entities[entity_id]
    if isinstance(entity, Line):
        (x0, y0), (x1, y1) = entity.start, entity.end
        return ((x0 + x1) / 2, (y0 + y1) / 2), _unit(x1 - x0, y1 - y0)
    if isinstance(entity, Circle):
        cx, cy = entity.center
        return (cx + entity.radius, cy), (0.0, 1.0)  # the rightmost point, tangent up
    if isinstance(entity, Arc):
        cx, cy = entity.center
        mid = (entity.start_angle + entity.end_angle) / 2
        return (cx + entity.radius * math.cos(mid), cy + entity.radius * math.sin(mid)), (-math.sin(mid), math.cos(mid))
    if isinstance(entity, Point):
        return entity.at, (1.0, 0.0)
    from jjcad.core.sketch.entity_types import spec_of

    spec = spec_of(entity)
    poly = spec.sample(entity)
    if not spec.is_curve or len(poly) < 2:
        return poly[0], (1.0, 0.0)
    return _polyline_middle(poly)


def _curve_direction_at(sketch: Sketch, entity_id: str, at: tuple[float, float]) -> tuple[float, float]:
    """A curve's unit tangent at a point on it (a tangent's shared point, a point on the curve)."""
    entity = sketch.entities[entity_id]
    if isinstance(entity, Line):
        (x0, y0), (x1, y1) = entity.start, entity.end
        return _unit(x1 - x0, y1 - y0)
    if isinstance(entity, (Circle, Arc)):
        cx, cy = entity.center
        return _unit(-(at[1] - cy), at[0] - cx)
    from jjcad.core.sketch.entity_types import spec_of

    spec = spec_of(entity)
    if not spec.is_curve:
        return (1.0, 0.0)
    return _polyline_direction_at(spec.sample(entity), at)


def _point_anchor(sketch: Sketch, ref: str) -> tuple[tuple[float, float], tuple[float, float]]:
    entity_id = sketch.entity_of(ref)
    at = sketch.point(ref)
    if ref.endswith(".center") or ref == entity_id:
        return at, (1.0, 0.0)  # a centre or a point entity
    return at, _curve_direction_at(sketch, entity_id, at)


def _tangent_point(sketch: Sketch, a: str, b: str) -> tuple[float, float] | None:
    """The point two tangent curves share (through a coincident), if any."""
    points_a = {r for r in sketch.point_refs() if sketch.entity_of(r) == a and not r.endswith(".center")}
    points_b = {r for r in sketch.point_refs() if sketch.entity_of(r) == b and not r.endswith(".center")}
    for constraint in sketch.constraints.values():
        if constraint.type != "coincident":
            continue
        refs = set(constraint.refs)
        if refs & points_a and (refs & points_b or b in refs):
            return sketch.point(next(iter(refs & points_a)))
        if refs & points_b and a in refs:
            return sketch.point(next(iter(refs & points_b)))
    for pa in points_a:
        for pb in points_b:
            if math.dist(sketch.point(pa), sketch.point(pb)) < 1e-6:
                return sketch.point(pa)
    return None


def badge_anchors(sketch: Sketch) -> list[BadgeAnchor]:
    """Every badge of the sketch with its anchor, stacked per entity."""
    out: list[BadgeAnchor] = []
    keys: list[str] = []
    slots: dict[str, int] = {}  # entity or point ref -> badges placed there so far

    def place(cid: str, badge: str, key: str, at, direction, rotate: bool = False) -> None:
        slot = slots.get(key, 0)
        slots[key] = slot + 1
        out.append(BadgeAnchor(cid, badge, at, direction, slot, rotate))
        keys.append(key)

    for constraint in sketch.constraints.values():
        badge = BADGE_OF.get(constraint.type, "")
        if not badge or not constraint.badge:
            continue
        refs = constraint.refs
        kind = constraint.type
        if kind in ("horizontal", "vertical"):
            if len(refs) == 1:
                at, direction = _curve_anchor(sketch, refs[0])
                place(constraint.id, badge, refs[0], at, direction, rotate=kind == "vertical")
            else:
                (x0, y0), (x1, y1) = sketch.point(refs[0]), sketch.point(refs[1])
                # drawn midway between the points, so slotted by itself, not with the badges at its first point (N13's review)
                place(constraint.id, badge, constraint.id, ((x0 + x1) / 2, (y0 + y1) / 2), _unit(x1 - x0, y1 - y0), rotate=kind == "vertical")
        elif kind == "coincident":
            if all(sketch.is_point_ref(r) for r in refs):
                continue  # a joint shows no badge (14.9)
            point = refs[0] if sketch.is_point_ref(refs[0]) else refs[1]
            at, direction = _point_anchor(sketch, point)
            place(constraint.id, badge, point, at, direction)
        elif kind == "polygon":  # one badge for the composite, at its centre point (U14)
            at, direction = _point_anchor(sketch, refs[0])
            place(constraint.id, badge, refs[0], at, direction)
        elif kind == "offset":  # one badge for the offset link, midway between the chains (6.5)
            from jjcad.core.sketch.offset import badge_anchor

            try:
                at, direction = badge_anchor(sketch, constraint)
            except SketchError:
                continue  # a link with no copy left shows nothing
            place(constraint.id, badge, constraint.id, at, direction)
        elif kind == "pattern":  # one badge beside the seed (rectangular) or at the centre point (circular): decision 31, U63
            from jjcad.core.sketch.pattern import badge_anchor as pattern_anchor

            try:
                at, direction = pattern_anchor(sketch, constraint)
            except SketchError:
                continue  # a pattern with no seed left shows nothing
            circular = constraint.params.get("kind") == "circular"
            place(constraint.id, "pattern_circular" if circular else badge, constraint.id, at, direction)
        elif kind == "slot_arc":  # one badge for the curved slot's composite, on its path arc
            at, direction = _curve_anchor(sketch, refs[0])
            place(constraint.id, badge, refs[0], at, direction)
        elif kind in ("ellipse_major", "ellipse_minor"):  # the half-axis end held on the ellipse
            at, direction = _point_anchor(sketch, refs[1])
            place(constraint.id, badge, refs[1], at, direction)
        elif kind == "midpoint":
            point = refs[0] if sketch.is_point_ref(refs[0]) else refs[1]
            line_id = refs[1] if point == refs[0] else refs[0]
            at, direction = _curve_anchor(sketch, line_id)
            place(constraint.id, badge, line_id, at, direction)
        elif kind in ("tangent", "curvature"):  # one per curve at the shared point
            shared = _tangent_point(sketch, refs[0], refs[1])
            for entity_id in refs:
                at, direction = _curve_anchor(sketch, entity_id)
                if shared is not None:
                    at = shared
                    direction = _curve_direction_at(sketch, entity_id, at)
                place(constraint.id, badge, entity_id, at, direction)
        elif kind == "concentric":
            at = sketch.point(f"{refs[0]}.center")
            place(constraint.id, badge, f"{refs[0]}.center", at, (1.0, 0.0))
        elif kind == "symmetric":
            for item in refs:
                if sketch.is_point_ref(item):
                    at, direction = _point_anchor(sketch, item)
                else:
                    at, direction = _curve_anchor(sketch, item)
                place(constraint.id, badge, item, at, direction)
        else:  # equal, parallel, perpendicular, collinear: one per member
            for entity_id in refs:
                at, direction = _curve_anchor(sketch, entity_id)
                place(constraint.id, badge, entity_id, at, direction)
    # several badges at one point with no curve to stack along (a point or a centre, direction (1, 0)) stand in a row
    # centred under it, not edge to edge from the point rightwards (N13)
    at_point = [key.endswith(".center") or sketch.is_point_ref(key) and sketch.entity_of(key) == key for key in keys]
    return [
        replace(anchor, row=slots[key]) if point and slots[key] > 1 and anchor.direction == (1.0, 0.0) else anchor
        for anchor, key, point in zip(out, keys, at_point, strict=True)
    ]


def badge_pixel_centre(anchor: BadgeAnchor, screen_at: tuple[float, float], screen_direction: tuple[float, float]) -> tuple[float, float]:
    """The badge's centre in pixels from its projected anchor and projected
    curve direction: offset to the left of the curve (screen y down) and
    stacked along it."""
    dx, dy = _unit(*screen_direction)
    nx, ny = -dy, dx  # perpendicular
    along = (anchor.slot - (anchor.row - 1) / 2) * (BADGE_HIT_PIXELS + BADGE_GAP) if anchor.row > 1 else anchor.slot * BADGE_STEP
    return (screen_at[0] + nx * BADGE_OFFSET + dx * along, screen_at[1] + ny * BADGE_OFFSET + dy * along)


def badge_rects(sketch: Sketch, project) -> list[tuple[BadgeAnchor, tuple[float, float, float, float]]]:
    """Every badge with its hit rectangle ``(x0, y0, x1, y1)`` in pixels,
    from the anchors projected with ``project(x, y) -> (px, py)``. Shared by
    the overlay painter (which draws the pictogram centred in it) and the
    picker, so a click lands where the badge is drawn."""
    out = []
    half = BADGE_HIT_PIXELS / 2
    for anchor in badge_anchors(sketch):
        ax, ay = project(*anchor.at)
        tx, ty = anchor.direction
        bx, by = project(anchor.at[0] + tx, anchor.at[1] + ty)
        cx, cy = badge_pixel_centre(anchor, (ax, ay), (bx - ax, by - ay))
        out.append((anchor, (cx - half, cy - half, cx + half, cy + half)))
    return out


def pick_badge(sketch: Sketch, screen: tuple[float, float], project) -> str | None:
    """The constraint whose badge is under a screen point, nearest centre first."""
    best: tuple[float, str] | None = None
    for anchor, (x0, y0, x1, y1) in badge_rects(sketch, project):
        if x0 <= screen[0] <= x1 and y0 <= screen[1] <= y1:
            d = math.dist(screen, ((x0 + x1) / 2, (y0 + y1) / 2))
            if best is None or d < best[0]:
                best = (d, anchor.constraint_id)
    return best[1] if best else None
