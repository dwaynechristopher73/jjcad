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
the line rather than on it). Several badges at one place on an entity are
stacked along the curve so they never overlap; several at one point (a
Center Rectangle's centre on both diagonals) stand in a row centred under
it with a gap between them (chunk 6b item N13). The hit boxes are generous
(``BADGE_HIT_PIXELS``) because users hit the dimension when aiming for a
badge (6.8). The overlay painter projects the anchors and draws the
pictograms; picking uses the same rectangles.

Chunk 6b item N21 (backlog P22 and P30, decisions 80, 127 and 212), each
badge near what it ties: a Tangent's two badges sit at the point where the
curves touch, found from the geometry where no joint marks it (a tangent
circle's on its lines, P22); a stack on a line that would run past the
line's end is centred on its middle and closed up to fit inside its length
(a Mirror's Symmetry badges on the mirror line, P30); two badges of
different places that would cover each other stand side by side; and a
badge that would cross the canvas's edge goes to the curve's other side
(a slot's Equal badge, decision 127).

Chunk 6b item F21 (decision 282, Confirm row U54): an offset's badge and
its dimension can take the same pair of curves (a chain with one line), so
the badge would lie under the dimension's text. Given the text rectangles
(``texts``), the offset badge keeps its curve and moves along it to the
nearest place clear of its own dimension's text, never further than its
curve's own length reaches either way.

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
CELL = 32.0  # the side of the cells the placed badges are sorted into, pixels
STEPS = (0, 1, -1, 2, -2, 3, -3, 4, -4)  # the places tried along the curve, in badge boxes, nearest first (N21)
# clear of a dimension's text the places are a quarter of a box apart, so the badge stands as near as it can (F21)
TEXT_STEPS = (0.0, *(sign * quarter / 4 for quarter in range(1, 33) for sign in (1.0, -1.0)))
GIVES_WAY = frozenset({"tangent", "curvature", "coincident"})  # the badges at a point: placed after the ones at a curve's middle (N21)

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
    count: int = 1  # how many badges are stacked at this place on the entity (N21)
    ends: tuple[tuple[float, float], tuple[float, float]] | None = None  # a line's two ends, for a stack at its middle (N21)
    place: str = ""  # the entity or point the badge is stacked on: with ``at``, its stack (N21)
    clear_of: tuple[str, ...] = ()  # the dimensions whose text the badge moves clear of: an offset's own (F21)
    reach: tuple[float, float] | None = None  # how far it may move for that: its curve's length behind and ahead of it, millimetres (F21)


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


def _touch_point(sketch: Sketch, a: str, b: str) -> tuple[float, float] | None:
    """Where two tangent curves touch, from their geometry (N21, P22: a tangent circle shares no point with its
    lines): a line and a circle or an arc at the foot of the perpendicular from the centre; two of circles and arcs on
    the line of their centres, on the side their radii say. None for any other pair, or two concentric ones."""
    one, other = sketch.entities[a], sketch.entities[b]
    if isinstance(one, Line) and isinstance(other, (Circle, Arc)):
        (x0, y0), (x1, y1) = one.start, one.end
        dx, dy = x1 - x0, y1 - y0
        length2 = dx * dx + dy * dy
        if length2 < 1e-24:
            return None
        t = ((other.center[0] - x0) * dx + (other.center[1] - y0) * dy) / length2
        return (x0 + t * dx, y0 + t * dy)
    if isinstance(one, (Circle, Arc)) and isinstance(other, Line):
        return _touch_point(sketch, b, a)
    if isinstance(one, (Circle, Arc)) and isinstance(other, (Circle, Arc)):
        (ax, ay), (bx, by) = one.center, other.center
        gap = math.hypot(bx - ax, by - ay)
        if gap < 1e-9:
            return None
        ux, uy = (bx - ax) / gap, (by - ay) / gap
        outer, inner = (ax + ux * one.radius, ay + uy * one.radius), (ax - ux * one.radius, ay - uy * one.radius)
        return min((outer, inner), key=lambda p: abs(math.dist(p, other.center) - other.radius))
    return None


def badge_anchors(sketch: Sketch) -> list[BadgeAnchor]:
    """Every badge of the sketch with its anchor, stacked per place on its entity."""
    out: list[BadgeAnchor] = []
    keys: list[str] = []
    places: list[tuple[str, float, float]] = []
    slots: dict[tuple[str, float, float], int] = {}  # (entity or point ref, where on it) -> badges placed there so far

    def place(cid: str, badge: str, key: str, at, direction, rotate: bool = False, clear_of: tuple[str, ...] = (), reach=None) -> None:
        where = (key, round(at[0], 6), round(at[1], 6))  # a line's Tangent badge at its end is not one of its middle's stack (N21)
        slot = slots.get(where, 0)
        slots[where] = slot + 1
        out.append(BadgeAnchor(cid, badge, at, direction, slot, rotate, place=key, clear_of=clear_of, reach=reach))
        keys.append(key)
        places.append(where)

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
            from jjcad.core.sketch.offset import badge_anchor, badge_reach, dimensions_of

            try:
                at, direction = badge_anchor(sketch, constraint)
            except SketchError:
                continue  # a link with no copy left shows nothing
            # the badge and the dimension can take the same pair of curves: it moves clear of the text (F21)
            place(constraint.id, badge, constraint.id, at, direction, clear_of=dimensions_of(sketch, constraint.id), reach=badge_reach(sketch, constraint))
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
        elif kind in ("tangent", "curvature"):  # one per curve at the shared point, or where the curves touch
            shared = _tangent_point(sketch, refs[0], refs[1])
            if shared is None and kind == "tangent":
                shared = _touch_point(sketch, refs[0], refs[1])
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
    placed = []
    for anchor, key, where, point in zip(out, keys, places, at_point, strict=True):
        count = slots[where]
        if point and count > 1 and anchor.direction == (1.0, 0.0):
            anchor = replace(anchor, row=count)
        else:
            entity = sketch.entities.get(key)
            ends = None
            if isinstance(entity, Line) and math.dist(anchor.at, ((entity.start[0] + entity.end[0]) / 2, (entity.start[1] + entity.end[1]) / 2)) < 1e-6:
                ends = (entity.start, entity.end)  # a badge at a line's middle: kept inside the line's length
            if count > 1 or ends is not None:
                anchor = replace(anchor, count=count, ends=ends)
        placed.append(anchor)
    return placed


def badge_pixel_centre(
    anchor: BadgeAnchor, screen_at: tuple[float, float], screen_direction: tuple[float, float], half_length: float | None = None, side: float = 1.0
) -> tuple[float, float]:
    """The badge's centre in pixels from its projected anchor and projected
    curve direction: offset to the left of the curve (screen y down; to its
    right with ``side`` -1) and stacked along it. A stack at a line's middle
    (``half_length``: the pixels from there to the line's end) that would run
    past the end is centred on the middle, and closed up where it is longer
    than the line, so it stays inside the line's length (N21, P30)."""
    dx, dy = _unit(*screen_direction)
    nx, ny = -dy * side, dx * side  # perpendicular
    if anchor.row > 1:
        along = (anchor.slot - (anchor.row - 1) / 2) * (BADGE_HIT_PIXELS + BADGE_GAP)
    else:
        along = anchor.slot * BADGE_STEP
        if half_length is not None and anchor.count > 1 and (anchor.count - 1) * BADGE_STEP + BADGE_HIT_PIXELS / 2 > half_length:
            step = min(BADGE_STEP, max(2 * half_length - BADGE_HIT_PIXELS, 0.0) / (anchor.count - 1))
            along = (anchor.slot - (anchor.count - 1) / 2) * step
    return (screen_at[0] + nx * BADGE_OFFSET + dx * along, screen_at[1] + ny * BADGE_OFFSET + dy * along)


def _screen_direction(project, at: tuple[float, float], direction: tuple[float, float]) -> tuple[float, float]:
    """A curve's direction at ``at`` on screen, read over a span at least 50 px long: over one millimetre a
    projection in whole pixels read (0, 0) below a pixel a millimetre, and the badge went to the wrong side (S54)."""
    ax, ay = project(*at)
    span = 1.0
    while True:
        bx, by = project(at[0] + direction[0] * span, at[1] + direction[1] * span)
        if math.hypot(bx - ax, by - ay) >= 50.0 or span >= 1e6:
            return (bx - ax, by - ay)
        span *= 10.0


def _covers(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> bool:
    """Two hit rectangles overlap by more than a pixel each way."""
    return min(a[2], b[2]) - max(a[0], b[0]) > 1.0 and min(a[3], b[3]) - max(a[1], b[1]) > 1.0


Rect = tuple[float, float, float, float]


def badge_rects(sketch: Sketch, project, bounds: Rect | None = None, texts: dict[str, Rect] | None = None) -> list[tuple[BadgeAnchor, Rect]]:
    """Every badge with its hit rectangle ``(x0, y0, x1, y1)`` in pixels,
    from the anchors projected with ``project(x, y) -> (px, py)``. Shared by
    the overlay painter (which draws the pictogram centred in it) and the
    picker, so a click lands where the badge is drawn. A badge that would
    cover one of another place (a Tangent's two at the touch point, a
    point-on-curve's under a Tangent's) takes the nearest place along its
    curve that stands clear; the badges at a curve's middle (Equal,
    Parallel, Horizontal/Vertical and the like) are placed first and keep
    theirs, the ones at a point (Tangent, Curvature, Coincident) give way.
    With ``bounds`` (the canvas, in the same pixels) a badge of a place on
    the canvas that would cross its edge goes to the curve's other side
    when it fits there (N21). With ``texts`` (the dimensions' text
    rectangles as drawn, by dimension ID, in the same pixels) an offset's
    badge takes the nearest place along its curve that is also clear of its
    own dimension's text, inside its curve's length; with no such place it
    keeps its own (F21)."""
    anchors = badge_anchors(sketch)
    rects: dict[int, tuple[float, float, float, float]] = {}
    stacks: dict[int, tuple[str, tuple[float, float]]] = {}  # each placed badge's stack: what it is stacked on, and where
    cells: dict[tuple[int, int], list[int]] = {}  # the placed badges by 32 px cell, so a badge is checked against its neighbours only (N21's review)
    half = BADGE_HIT_PIXELS / 2

    def inside(rect) -> bool:
        return bounds is None or (rect[0] >= bounds[0] and rect[1] >= bounds[1] and rect[2] <= bounds[2] and rect[3] <= bounds[3])

    def around(rect) -> list[tuple[int, int]]:
        return [(i, j) for i in range(int(rect[0] // CELL), int(rect[2] // CELL) + 1) for j in range(int(rect[1] // CELL), int(rect[3] // CELL) + 1)]

    def covered(rect, stack) -> bool:
        return any(stacks[i] != stack and _covers(rect, rects[i]) for cell in around(rect) for i in cells.get(cell, ()))

    # a line's column of several badges first (it must stay inside the line), then the other badges at a curve's middle, then those at a point
    order = sorted(range(len(anchors)), key=lambda i: (anchors[i].badge in GIVES_WAY, not (anchors[i].ends is not None and anchors[i].count > 1), i))
    for index in order:
        anchor = anchors[index]
        at = project(*anchor.at)
        direction = _screen_direction(project, anchor.at, anchor.direction)
        half_length = math.dist(at, project(*anchor.ends[1])) if anchor.ends is not None else None
        stack = (anchor.place, (round(at[0], 3), round(at[1], 3)))
        dx, dy = _unit(*direction)
        clear = BADGE_HIT_PIXELS / max(abs(dx), abs(dy))  # along a slanted curve two boxes stand clear only this far apart (16 px along it leaves them overlapping)
        rect = None
        avoid = [texts[d] for d in anchor.clear_of if d in texts] if texts else []  # its own dimension's text, as drawn (F21)
        reach = None
        if avoid and anchor.reach is not None:  # how far its curve reaches behind and ahead of its place, in pixels
            scale = math.dist(at, project(anchor.at[0] + anchor.direction[0] * 100.0, anchor.at[1] + anchor.direction[1] * 100.0)) / 100.0
            reach = (-anchor.reach[0] * scale, anchor.reach[1] * scale)
        for side in (1.0, -1.0):
            bx, by = badge_pixel_centre(anchor, at, direction, half_length, side)
            along = (bx - at[0]) * dx + (by - at[1]) * dy  # how far along the curve from its place the badge stands
            candidate = (bx - half, by - half, bx + half, by + half)
            for k in TEXT_STEPS if avoid else STEPS:  # the nearest place along its curve clear of the badges of other places
                if k and half_length is not None and abs(along + clear * k) > half_length - half:
                    continue  # never past its line's end (decision 212): it rather covers a badge than leaves the line
                if k and reach is not None and not reach[0] + half <= along + clear * k <= reach[1] - half:
                    continue  # nor further than the curve an offset's badge lies along reaches (F21)
                cx, cy = bx + dx * clear * k, by + dy * clear * k
                moved = (cx - half, cy - half, cx + half, cy + half)
                if not covered(moved, stack) and not any(_covers(moved, text) for text in avoid):
                    candidate = moved
                    break
            if rect is None:
                rect = candidate
            if inside(candidate):
                rect = candidate
                break
            if bounds is None or not (bounds[0] <= at[0] <= bounds[2] and bounds[1] <= at[1] <= bounds[3]):
                break  # a place off the canvas keeps its side
        rects[index] = rect
        stacks[index] = stack
        for cell in around(rect):
            cells.setdefault(cell, []).append(index)
    return [(anchor, rects[index]) for index, anchor in enumerate(anchors)]


def pick_badge(sketch: Sketch, screen: tuple[float, float], project, bounds: Rect | None = None, texts: dict[str, Rect] | None = None) -> str | None:
    """The constraint whose badge is under a screen point, nearest centre first; ``bounds`` and ``texts`` as the
    painter gave them to ``badge_rects``, so the badge is picked where it is drawn."""
    best: tuple[float, str] | None = None
    for anchor, (x0, y0, x1, y1) in badge_rects(sketch, project, bounds, texts):
        if x0 <= screen[0] <= x1 and y0 <= screen[1] <= y1:
            d = math.dist(screen, ((x0 + x1) / 2, (y0 + y1) / 2))
            if best is None or d < best[0]:
                best = (d, anchor.constraint_id)
    return best[1] if best else None
