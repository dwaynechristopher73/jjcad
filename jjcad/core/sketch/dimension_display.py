"""How a dimension is drawn (Phase 2 chunk 3 item 6, reference 3 and 10;
no Qt). The screen geometry of a dimension's text, dimension line,
extension lines, arrow heads and angle arc, the text's place in sketch
coordinates, the label text, and the ``DimensionSpec`` a plugin registers
through API 1.8 ``register_sketch_dimension(type, spec)``.

Every dimension has an *anchor* in sketch millimetres (the midpoint of the
measured pair, the vertex of an angle, the centre of a circle) and sits its
text at ``anchor + text_offset``; dragging the text changes the offset and
the rest of the drawing follows. ``layout_dimension`` takes a projection
(sketch mm to canvas pixels) and gives everything in *pixels*, so the text
stays the same size at every zoom (plan 2.3) while the lines follow the
geometry. The label is the value only (reference 10.4): rounded to the
document's precision without a unit symbol, ``fx:`` before it when the
dimension carries an expression rather than a value, in parentheses when
it is driven (reference 3), and twice the measured value for a diametral
dimension to a centreline (reference 10.1).

The built-in six types are registered by the sketch plugin through the
same API an add-on would use (rule 2); the painter and the Dimension tool
look a type's spec up in the registry.
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable
from dataclasses import dataclass, field

from jjcad.core.sketch.dimensions import _direction, _intersection, raw_angle, wrap_degrees
from jjcad.core.sketch.model import Arc, Circle, Dimension, Line, Sketch, SketchError
from jjcad.core.units import Unit, from_mm

Project = Callable[[float, float], tuple[float, float]]
Point = tuple[float, float]

ARROW_LENGTH = 8.0  # pixels
ARROW_HALF_WIDTH = 2.8
EXTENSION_GAP = 2.0  # the extension line starts this far from the measured point
EXTENSION_OVERSHOOT = 4.0  # and runs this far past the dimension line
TEXT_PADDING = 3.0  # round the text inside its backing
_VALUE_WITH_UNIT = re.compile(r'^\s*[-+]?(\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?\s*(mm|cm|m|in|"|ft|deg|rad)?\s*$')


@dataclass
class DimensionLayout:
    """A dimension's drawing in canvas pixels."""

    text: Point  # where the label is centred
    lines: list[tuple[Point, Point]] = field(default_factory=list)  # dimension and extension lines
    arrows: list[tuple[Point, Point]] = field(default_factory=list)  # (tip, unit direction the head points in)
    arc: tuple[Point, float, float, float] | None = None  # (centre, radius px, start angle, end angle), angles in radians, y down
    marks: list[Point] = field(default_factory=list)  # an X at a tangent point (Pick Tangent, reference 10.1)


@dataclass(frozen=True)
class DimensionSpec:
    """A dimension type's rules (API 1.8): how it is drawn, where its text
    hangs from, what unit it carries. ``layout(sketch, dimension, project)``
    returns a ``DimensionLayout`` in pixels or None when the geometry gives
    nothing to draw; ``anchor(sketch, dimension)`` is the sketch point the
    text offset is measured from."""

    type: str
    label: str
    unit: str  # "mm" or "deg"
    layout: Callable[[Sketch, Dimension, Project], DimensionLayout | None]
    anchor: Callable[[Sketch, Dimension], Point]
    owner: str = ""


# -- the label ---------------------------------------------------------------------------------


def is_expression(expr: str) -> bool:
    """True for anything but a bare value with an optional unit (``40``, ``2 in``); an empty expression is the value itself."""
    if not expr:
        return False
    return not _VALUE_WITH_UNIT.match(expr)


def value_text(value: float, unit: str, display_unit: Unit = Unit.MM) -> str:
    """The number alone, in the document's display unit, trailing zeros dropped."""
    if unit == "deg":
        number = f"{value:.2f}"
    else:
        precision = 4 if display_unit is Unit.INCH else 3
        number = f"{from_mm(value, display_unit):.{precision}f}"
    if "." in number:
        number = number.rstrip("0").rstrip(".")
    return "0" if number in ("-0", "") else number


def display_value(dimension: Dimension) -> float:
    """What the label shows: the stored value (a diametral dimension stores the doubled figure)."""
    return dimension.value


SYMBOLS = {"diameter": "Ø", "radius": "R"}  # as Fusion writes them (Dwayne's chunk 3 finding 3)


def label_text(dimension: Dimension, display_unit: Unit = Unit.MM) -> str:
    """``40``, ``fx: 25.4``, ``(40)``, ``90°``, ``Ø8``, ``R4``, ``(R4)``."""
    text = SYMBOLS.get(dimension.type, "") + value_text(display_value(dimension), dimension.unit, display_unit)
    if dimension.unit == "deg":
        text += "°"
    if dimension.driven:
        return f"({text})"
    if is_expression(dimension.expr):
        return f"fx: {text}"
    return text


# -- geometry helpers ------------------------------------------------------------------------------


def _unit(dx: float, dy: float) -> Point | None:
    length = math.hypot(dx, dy)
    return (dx / length, dy / length) if length > 1e-9 else None


def _screen_unit(project: Project, at_mm: Point, direction: Point) -> Point | None:
    """``direction``, a unit vector at ``at_mm`` in millimetres, as a unit vector on the screen, read over a span at least 100
    px long: the projection is in whole pixels, so one millimetre read nothing below a pixel per millimetre and the dimension
    was not drawn, and read a few degrees off above it (``hittest.pixels_per_mm`` is the same fault's fix for the scale)."""
    base = project(*at_mm)
    span = 1.0
    while True:
        p = project(at_mm[0] + direction[0] * span, at_mm[1] + direction[1] * span)
        dx, dy = p[0] - base[0], p[1] - base[1]
        if math.hypot(dx, dy) >= 100.0 or span >= 1e6:
            return _unit(dx, dy)
        span *= 10.0


def _foot(sketch: Sketch, point: Point, line_id: str) -> Point:
    """The perpendicular foot of ``point`` on a line (sketch coordinates)."""
    (x0, y0) = sketch.point(f"{line_id}.start")
    dx, dy = _direction(sketch, line_id)
    t = (point[0] - x0) * dx + (point[1] - y0) * dy
    return (x0 + t * dx, y0 + t * dy)


def _round_of(sketch: Sketch, entity_id: str):
    entity = sketch.entities.get(entity_id)
    return entity if isinstance(entity, (Circle, Arc)) else None


def measured_points(sketch: Sketch, dimension: Dimension) -> tuple[Point, Point]:
    """The two sketch points a linear dimension runs between (the point and
    its foot for a point-to-line distance, the edge points for circles)."""
    kind, refs = dimension.type, dimension.refs
    if kind in ("distance_x", "distance_y"):
        if len(refs) == 1 and isinstance(sketch.entities.get(refs[0]), Line):
            return sketch.point(f"{refs[0]}.start"), sketch.point(f"{refs[0]}.end")
        return sketch.point(refs[0]), sketch.point(refs[1])
    if kind == "distance" and len(refs) == 1 and refs[0] in sketch.constraints:  # the offset dimension, between the chains (6.5)
        from jjcad.core.sketch.offset import measured_points as offset_points

        return offset_points(sketch, sketch.constraints[refs[0]])
    if kind != "distance" or len(refs) != 2:
        raise SketchError(f"{dimension.id} is not a linear dimension")
    a, b = refs
    a_point, b_point = sketch.is_point_ref(a), sketch.is_point_ref(b)
    a_round, b_round = (None if a_point else _round_of(sketch, a)), (None if b_point else _round_of(sketch, b))
    a_line, b_line = isinstance(sketch.entities.get(a), Line), isinstance(sketch.entities.get(b), Line)
    if a_point and b_point:
        return sketch.point(a), sketch.point(b)
    if a_point and b_line:
        p = sketch.point(a)
        return p, _foot(sketch, p, b)
    if b_point and a_line:
        p = sketch.point(b)
        return _foot(sketch, p, a), p
    if a_line and b_line:
        p = sketch.point(f"{b}.start")
        return _foot(sketch, p, a), p
    if a_point and b_round is not None:
        return sketch.point(a), _edge_towards(b_round, sketch.point(a))
    if b_point and a_round is not None:
        return _edge_towards(a_round, sketch.point(b)), sketch.point(b)
    if a_line and b_round is not None:
        foot = _foot(sketch, b_round.center, a)
        return foot, _edge_towards(b_round, foot)
    if b_line and a_round is not None:
        foot = _foot(sketch, a_round.center, b)
        return _edge_towards(a_round, foot), foot
    if a_round is not None and b_round is not None:
        return _edge_towards(a_round, b_round.center), _edge_towards(b_round, a_round.center)
    raise SketchError(f"{dimension.id} has references a distance cannot be drawn between")


def _edge_towards(entity, target: Point) -> Point:
    cx, cy = entity.center
    direction = _unit(target[0] - cx, target[1] - cy) or (1.0, 0.0)
    return (cx + direction[0] * entity.radius, cy + direction[1] * entity.radius)


def _angle_rays(sketch: Sketch, dimension: Dimension, text: Point) -> tuple[Point, Point, Point] | None:
    """The vertex and the two unit rays (sketch coordinates) of the angle
    the dimension shows, opening towards ``text`` (reference 10.1)."""
    first, second = dimension.refs
    d1, d2 = _direction(sketch, first), _direction(sketch, second)
    vertex = _intersection(sketch, first, second)
    if dimension.quadrant >= 2:
        d2 = (-d2[0], -d2[1])
    tx, ty = text[0] - vertex[0], text[1] - vertex[1]
    best = None
    for sign in (1.0, -1.0):
        r1, r2 = (sign * d1[0], sign * d1[1]), (sign * d2[0], sign * d2[1])
        bx, by = r1[0] + r2[0], r1[1] + r2[1]
        if math.hypot(bx, by) < 1e-9:  # a straight angle: either side
            bx, by = -r1[1], r1[0]
        score = bx * tx + by * ty
        if best is None or score > best[0]:
            best = (score, r1, r2)
    if best is None:
        return None
    return vertex, best[1], best[2]


# -- anchors -------------------------------------------------------------------------------------


def anchor_linear(sketch: Sketch, dimension: Dimension) -> Point:
    a, b = measured_points(sketch, dimension)
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


def anchor_angle(sketch: Sketch, dimension: Dimension) -> Point:
    return _intersection(sketch, dimension.refs[0], dimension.refs[1])


def anchor_round(sketch: Sketch, dimension: Dimension) -> Point:
    entity = _round_of(sketch, dimension.refs[0])
    if entity is None:
        raise SketchError(f"{dimension.id} needs a circle or arc")
    return entity.center


def text_position(sketch: Sketch, dimension: Dimension, anchor: Callable[[Sketch, Dimension], Point] | None = None) -> Point:
    """Where the text sits, in sketch coordinates."""
    at = (anchor or anchor_for(dimension.type))(sketch, dimension)
    return (at[0] + dimension.text_offset[0], at[1] + dimension.text_offset[1])


def offset_for_text(sketch: Sketch, dimension: Dimension, text: Point) -> Point:
    """The ``text_offset`` that puts the text at ``text`` (sketch coordinates)."""
    at = anchor_for(dimension.type)(sketch, dimension)
    return (text[0] - at[0], text[1] - at[1])


def anchor_sweep(sketch: Sketch, dimension: Dimension) -> Point:
    """An arc's angle hangs its text from the arc's centre."""
    arc = sketch.entities.get(dimension.refs[0])
    if not isinstance(arc, Arc):
        raise SketchError(f"{dimension.id} needs an arc")
    return arc.center


def anchor_for(dimension_type: str) -> Callable[[Sketch, Dimension], Point]:
    if dimension_type == "angle":
        return anchor_angle
    if dimension_type == "sweep":
        return anchor_sweep
    if dimension_type in ("radius", "diameter"):
        return anchor_round
    return anchor_linear


# -- layouts ---------------------------------------------------------------------------------------


def _extension(a: Point, e: Point) -> tuple[Point, Point] | None:
    """An extension line from the measured point ``a`` to ``e`` on the dimension line, with the gap and the overshoot."""
    direction = _unit(e[0] - a[0], e[1] - a[1])
    if direction is None:
        return None
    return ((a[0] + direction[0] * EXTENSION_GAP, a[1] + direction[1] * EXTENSION_GAP), (e[0] + direction[0] * EXTENSION_OVERSHOOT, e[1] + direction[1] * EXTENSION_OVERSHOOT))


def layout_linear(sketch: Sketch, dimension: Dimension, project: Project) -> DimensionLayout | None:
    a_mm, b_mm = measured_points(sketch, dimension)
    if dimension.type == "distance_x":
        u_mm: Point | None = (1.0, 0.0)
    elif dimension.type == "distance_y":
        u_mm = (0.0, 1.0)
    else:
        u_mm = _unit(b_mm[0] - a_mm[0], b_mm[1] - a_mm[1])
    if u_mm is None:
        return None
    a, b = project(*a_mm), project(*b_mm)
    t = project(*text_position(sketch, dimension, anchor_linear))
    u = _screen_unit(project, a_mm, u_mm)
    if u is None:
        return None
    n = (-u[1], u[0])
    # the dimension line through the text, parallel to u; the measured points drop onto it
    shift = (t[0] - a[0]) * n[0] + (t[1] - a[1]) * n[1]
    e1 = (a[0] + n[0] * shift, a[1] + n[1] * shift)
    shift_b = (t[0] - b[0]) * n[0] + (t[1] - b[1]) * n[1]
    e2 = (b[0] + n[0] * shift_b, b[1] + n[1] * shift_b)
    out = DimensionLayout(text=t)
    for measured, end in ((a, e1), (b, e2)):
        ext = _extension(measured, end)
        if ext is not None:
            out.lines.append(ext)
    out.lines.append((e1, e2))
    # the text may sit past an end: the dimension line reaches it
    s1 = (t[0] - e1[0]) * u[0] + (t[1] - e1[1]) * u[1]
    s2 = (t[0] - e2[0]) * u[0] + (t[1] - e2[1]) * u[1]
    if s1 * s2 > 0:  # the text is outside the two ends
        nearer = e1 if abs(s1) < abs(s2) else e2
        out.lines.append((nearer, t))
    direction_ab = _unit(e2[0] - e1[0], e2[1] - e1[1]) or u
    out.arrows.append((e1, (-direction_ab[0], -direction_ab[1])))
    out.arrows.append((e2, direction_ab))
    if any(isinstance(sketch.entities.get(sketch.entity_of(r)), (Circle, Arc)) and not sketch.is_point_ref(r) for r in dimension.refs):
        # Pick Tangent: an X at the edge point(s) (reference 10.1)
        for ref, point in zip(dimension.refs, (a, b)):
            if not sketch.is_point_ref(ref) and isinstance(sketch.entities.get(ref), (Circle, Arc)):
                out.marks.append(point)
    return out


def layout_angle(sketch: Sketch, dimension: Dimension, project: Project) -> DimensionLayout | None:
    text_mm = text_position(sketch, dimension, anchor_angle)
    rays = _angle_rays(sketch, dimension, text_mm)
    if rays is None:
        return None
    vertex_mm, r1, r2 = rays
    v = project(*vertex_mm)
    t = project(*text_mm)
    radius = math.hypot(t[0] - v[0], t[1] - v[1])
    if radius < 1e-6:
        return None
    u1, u2 = _screen_unit(project, vertex_mm, r1), _screen_unit(project, vertex_mm, r2)
    if u1 is None or u2 is None:
        return None
    a1, a2 = math.atan2(u1[1], u1[0]), math.atan2(u2[1], u2[0])
    sweep = math.radians(wrap_degrees(math.degrees(a2 - a1)))  # the short way round
    out = DimensionLayout(text=t, arc=(v, radius, a1, a1 + sweep))
    end1 = (v[0] + u1[0] * radius, v[1] + u1[1] * radius)
    end2 = (v[0] + u2[0] * radius, v[1] + u2[1] * radius)
    out.lines.append((v, end1))
    out.lines.append((v, end2))
    sign = 1.0 if sweep >= 0 else -1.0
    out.arrows.append((end1, (sign * u1[1], -sign * u1[0])))  # tangent to the arc, pointing away from the arc
    out.arrows.append((end2, (-sign * u2[1], sign * u2[0])))
    return out


def layout_sweep(sketch: Sketch, dimension: Dimension, project: Project) -> DimensionLayout | None:
    """An arc's included angle (chunk 4 item 9, Center Point Arc's Angle): an
    angle arc at the arc's centre from its start ray to its end ray, round
    the side the arc sweeps (not the short way: a sweep can pass 180
    degrees), at the text's distance, with the two rays and arrow heads."""
    arc = sketch.entities.get(dimension.refs[0])
    if not isinstance(arc, Arc):
        return None
    centre_mm = arc.center
    text_mm = text_position(sketch, dimension, anchor_sweep)
    c, t = project(*centre_mm), project(*text_mm)
    radius = math.hypot(t[0] - c[0], t[1] - c[1])
    if radius < 1e-6:
        return None
    lo, hi = arc.span
    rays = []
    for a in (lo, (lo + hi) / 2.0, hi):
        u = _screen_unit(project, centre_mm, (math.cos(a), math.sin(a)))
        if u is None:
            return None
        rays.append(u)
    a1, am, a2 = (math.atan2(u[1], u[0]) for u in rays)
    ccw = (a2 - a1) % (2 * math.pi)
    sweep = ccw if (am - a1) % (2 * math.pi) < ccw else ccw - 2 * math.pi  # through the middle ray, as the arc goes
    out = DimensionLayout(text=t, arc=(c, radius, a1, a1 + sweep))
    u1, u2 = rays[0], rays[2]
    end1 = (c[0] + u1[0] * radius, c[1] + u1[1] * radius)
    end2 = (c[0] + u2[0] * radius, c[1] + u2[1] * radius)
    out.lines.append((c, end1))
    out.lines.append((c, end2))
    sign = 1.0 if sweep >= 0 else -1.0
    out.arrows.append((end1, (sign * u1[1], -sign * u1[0])))
    out.arrows.append((end2, (-sign * u2[1], sign * u2[0])))
    return out


def layout_radius(sketch: Sketch, dimension: Dimension, project: Project) -> DimensionLayout | None:
    entity = _round_of(sketch, dimension.refs[0])
    if entity is None:
        return None
    centre_mm = entity.center
    text_mm = text_position(sketch, dimension, anchor_round)
    direction = _unit(text_mm[0] - centre_mm[0], text_mm[1] - centre_mm[1]) or (1.0, 0.0)
    edge_mm = (centre_mm[0] + direction[0] * entity.radius, centre_mm[1] + direction[1] * entity.radius)
    c, e, t = project(*centre_mm), project(*edge_mm), project(*text_mm)
    out = DimensionLayout(text=t)
    out.lines.append((c, e))
    head = _unit(e[0] - c[0], e[1] - c[1]) or (1.0, 0.0)
    out.arrows.append((e, head))
    if math.dist(centre_mm, text_mm) > entity.radius:
        out.lines.append((e, t))
    return out


def layout_diameter(sketch: Sketch, dimension: Dimension, project: Project) -> DimensionLayout | None:
    entity = _round_of(sketch, dimension.refs[0])
    if entity is None:
        return None
    centre_mm = entity.center
    text_mm = text_position(sketch, dimension, anchor_round)
    direction = _unit(text_mm[0] - centre_mm[0], text_mm[1] - centre_mm[1]) or (1.0, 0.0)
    e1_mm = (centre_mm[0] + direction[0] * entity.radius, centre_mm[1] + direction[1] * entity.radius)
    e2_mm = (centre_mm[0] - direction[0] * entity.radius, centre_mm[1] - direction[1] * entity.radius)
    e1, e2, t = project(*e1_mm), project(*e2_mm), project(*text_mm)
    out = DimensionLayout(text=t)
    out.lines.append((e2, e1))
    head = _unit(e1[0] - e2[0], e1[1] - e2[1]) or (1.0, 0.0)
    out.arrows.append((e1, head))
    out.arrows.append((e2, (-head[0], -head[1])))
    if math.dist(centre_mm, text_mm) > entity.radius:
        out.lines.append((e1, t))
    return out


def layout_text_height(sketch: Sketch, dimension: Dimension, project: Project) -> DimensionLayout | None:
    """A text's height parameter is not drawn on the canvas: the Parameters table and the Text dialog show it (item 12)."""
    return None


def anchor_text_height(sketch: Sketch, dimension: Dimension) -> Point:
    return sketch.point(f"{dimension.refs[0]}.corner")


BUILTIN_DIMENSION_SPECS: tuple[DimensionSpec, ...] = (
    DimensionSpec("distance", "Aligned", "mm", layout_linear, anchor_linear),
    DimensionSpec("distance_x", "Horizontal", "mm", layout_linear, anchor_linear),
    DimensionSpec("distance_y", "Vertical", "mm", layout_linear, anchor_linear),
    DimensionSpec("angle", "Angle", "deg", layout_angle, anchor_angle),
    DimensionSpec("radius", "Radius", "mm", layout_radius, anchor_round),
    DimensionSpec("diameter", "Diameter", "mm", layout_diameter, anchor_round),
    DimensionSpec("sweep", "Arc angle", "deg", layout_sweep, anchor_sweep),
    DimensionSpec("text_height", "Text height", "mm", layout_text_height, anchor_text_height),
)


def builtin_spec(dimension_type: str) -> DimensionSpec:
    for spec in BUILTIN_DIMENSION_SPECS:
        if spec.type == dimension_type:
            return spec
    raise SketchError(f"There is no dimension type called {dimension_type}")


def layout_dimension(sketch: Sketch, dimension: Dimension, project: Project, spec: DimensionSpec | None = None) -> DimensionLayout | None:
    """The drawing of ``dimension`` in pixels, or None when there is nothing to draw."""
    spec = spec or builtin_spec(dimension.type)
    try:
        return spec.layout(sketch, dimension, project)
    except SketchError:
        return None


def pick_dimension(boxes: dict[str, tuple[float, float, float, float]], screen: Point) -> str | None:
    """The dimension whose text box ``(x0, y0, x1, y1)`` holds a screen point, the smallest when several do."""
    best: tuple[float, str] | None = None
    for dimension_id, (x0, y0, x1, y1) in boxes.items():
        if x0 <= screen[0] <= x1 and y0 <= screen[1] <= y1:
            area = (x1 - x0) * (y1 - y0)
            if best is None or area < best[0]:
                best = (area, dimension_id)
    return best[1] if best else None


__all__ = [
    "ARROW_HALF_WIDTH", "ARROW_LENGTH", "BUILTIN_DIMENSION_SPECS", "DimensionLayout", "DimensionSpec", "anchor_for",
    "builtin_spec", "display_value", "is_expression", "label_text", "layout_dimension", "measured_points",
    "offset_for_text", "pick_dimension", "raw_angle", "text_position", "value_text",
]
