"""Dimensions measured from the geometry, and the solver's view of them
(Phase 2 chunk 3 item 4, reference section 10; no Qt, no solver).

Types (``DIMENSION_TYPES`` in the model):

    distance    two points (aligned); a point and a line; two lines (the
                distance between parallel lines, measured from the second
                line's start to the first); a point or a line and a
                circle or arc *entity* (to its edge, Pick Circle/Arc
                Tangent); a point or line and ``C1.center`` is simply the
                point form (Pick Circle/Arc Center); two circles or arcs
                (the gap between their edges)
    distance_x  two points: the horizontal extent (second minus first)
    distance_y  two points: the vertical extent
    angle       two lines, stored in degrees as displayed (0 to 180) with a
                ``quadrant`` code choosing which of the four angles the
                lines make (reference 10.1: the text position picks it)
    radius      a circle or arc
    diameter    a circle or arc
    text_height a text entity: its letters' height (chunk 4 item 12; the
                height as a model parameter, departure 9). It adds no
                equation: ``apply_setting_dimensions`` writes the value into
                the text's settings before every solve, and the canvas does
                not draw it (the Parameters table and the Text dialog show it)

Values are millimetres, angles degrees. ``measure`` reads the current value
off the geometry (what a driven dimension shows, and the value a new
dimension is created with); ``solver_value`` is what the backend gets (the
signed angle in radians, chosen by the quadrant); ``check_value`` is the
rule for a typed value: a distance or radius must be greater than zero, an
angle may be zero (parallel) but not negative (JJ CAD departure, no Fusion
source; a Confirm row).

The chunk 3 spike measured PlaneGCS's angle as signed from the first line's
direction to the second's (-180 to 180 degrees); reversing a line adds 180.
The four quadrants are therefore ``sign * display + 180 * flip``:

    quadrant 0   the angle from L1's direction to L2's, counter-clockwise
    quadrant 1   the same angle measured clockwise (sign -1)
    quadrant 2   to L2 reversed (flip), counter-clockwise
    quadrant 3   to L2 reversed, clockwise
"""

from __future__ import annotations

import math

from jjcad.core.sketch.model import AXES, Arc, Circle, Dimension, Line, Sketch, SketchError

ANGLE_TYPES = ("angle", "sweep")  # sweep: an arc's included angle (Center Point Arc's Angle box, chunk 4 spike C)


def _direction(sketch: Sketch, line_id: str) -> tuple[float, float]:
    if sketch.is_axis(line_id):
        return AXES[line_id]
    (x0, y0), (x1, y1) = sketch.point(f"{line_id}.start"), sketch.point(f"{line_id}.end")
    length = math.hypot(x1 - x0, y1 - y0)
    if length < 1e-12:
        raise SketchError(f"{line_id} has no length, so it has no direction")
    return ((x1 - x0) / length, (y1 - y0) / length)


def _point_line_distance(sketch: Sketch, point: tuple[float, float], line_id: str) -> float:
    (x0, y0) = sketch.point(f"{line_id}.start")
    dx, dy = _direction(sketch, line_id)
    return abs((point[0] - x0) * dy - (point[1] - y0) * dx)


def _round_of(sketch: Sketch, entity_id: str) -> tuple[tuple[float, float], float] | None:
    entity = sketch.entities.get(entity_id)
    if isinstance(entity, (Circle, Arc)):
        return entity.center, entity.radius
    return None


def wrap_degrees(value: float) -> float:
    """Into (-180, 180]."""
    value = math.fmod(value + 180.0, 360.0)
    if value <= 0:
        value += 360.0
    return value - 180.0


def raw_angle(sketch: Sketch, first: str, second: str) -> float:
    """The signed angle in degrees from the first line's direction to the second's, (-180, 180]."""
    (ax, ay), (bx, by) = _direction(sketch, first), _direction(sketch, second)
    return math.degrees(math.atan2(ax * by - ay * bx, ax * bx + ay * by))


def display_angle(raw: float, quadrant: int) -> float:
    """The displayed angle (0 to 180) for a raw signed angle and a quadrant
    code; never the reflex angle, so a driven angle whose lines swung past
    each other still reads the angle between them."""
    sign = -1.0 if quadrant % 2 else 1.0
    flip = 180.0 if quadrant >= 2 else 0.0
    return abs(wrap_degrees(sign * (raw - flip)))


def solver_angle(display: float, quadrant: int) -> float:
    """The signed angle in degrees the solver constrains, from the displayed one."""
    sign = -1.0 if quadrant % 2 else 1.0
    flip = 180.0 if quadrant >= 2 else 0.0
    return wrap_degrees(sign * display + flip)


def quadrant_for(sketch: Sketch, first: str, second: str, text: tuple[float, float]) -> int:
    """The quadrant code of the angle that opens towards ``text`` (sketch
    coordinates) from the lines' intersection (reference 10.1: the text
    position picks which of the four angles is dimensioned). Opposite
    angles are the same measure, so two codes cover the four regions: the
    angle between the lines' directions and the angle to the second line
    reversed; the sense comes from the geometry so the display is 0 to
    180 at creation."""
    raw = raw_angle(sketch, first, second)
    (ax, ay) = _direction(sketch, first)
    vertex = _intersection(sketch, first, second)
    tx, ty = text[0] - vertex[0], text[1] - vertex[1]
    norm = math.hypot(tx, ty)
    if norm < 1e-9:
        return 0 if raw >= 0 else 1
    best, best_score = 0, -1.0
    for flip in (0, 1):
        r = wrap_degrees(raw - 180.0 * flip)
        quadrant = flip * 2 + (0 if r >= 0 else 1)
        half = math.radians(r / 2.0)  # the bisector: the first line's direction turned half way to the (flipped) second
        mx, my = ax * math.cos(half) - ay * math.sin(half), ax * math.sin(half) + ay * math.cos(half)
        score = abs(mx * tx + my * ty) / norm  # the opposite angle is the same angle
        if score > best_score:
            best, best_score = quadrant, score
    return best


def _intersection(sketch: Sketch, first: str, second: str) -> tuple[float, float]:
    # An axis is a direction only: the angle to it is drawn at the other line's start (chunk 3 item 9)
    if sketch.is_axis(first):
        return sketch.point(f"{second}.start")
    if sketch.is_axis(second):
        return sketch.point(f"{first}.start")
    (x0, y0) = sketch.point(f"{first}.start")
    (x1, y1) = sketch.point(f"{second}.start")
    (ax, ay), (bx, by) = _direction(sketch, first), _direction(sketch, second)
    denominator = ax * by - ay * bx
    if abs(denominator) < 1e-12:
        return (x1, y1)
    t = ((x1 - x0) * by - (y1 - y0) * bx) / denominator
    return (x0 + ax * t, y0 + ay * t)


def measure(sketch: Sketch, dimension: Dimension) -> float:
    """The dimension's current value read off the geometry (mm, or degrees)."""
    kind, refs = dimension.type, dimension.refs
    if kind == "radius":
        found = _round_of(sketch, refs[0])
        if found is None:
            raise SketchError(f"{dimension.id}: a radius needs a circle or arc")
        return found[1]
    if kind == "diameter":
        found = _round_of(sketch, refs[0])
        if found is None:
            raise SketchError(f"{dimension.id}: a diameter needs a circle or arc")
        return 2.0 * found[1]
    if kind in ("distance_x", "distance_y"):
        a, b = _two_points(sketch, dimension)
        return (b[0] - a[0]) if kind == "distance_x" else (b[1] - a[1])
    if kind == "angle":
        first, second = refs
        return display_angle(raw_angle(sketch, first, second), dimension.quadrant)
    if kind == "sweep":
        arc = sketch.entities.get(refs[0])
        if not isinstance(arc, Arc):
            raise SketchError(f"{dimension.id}: an arc's angle needs an arc")
        return math.degrees(abs(arc.sweep))
    if kind == "distance" and len(refs) == 1 and refs[0] in sketch.constraints:  # the offset dimension (chunk 5 item 5)
        from jjcad.core.sketch.offset import measure as measure_offset

        return measure_offset(sketch, sketch.constraints[refs[0]])
    if kind == "distance":
        distance = _measure_distance(sketch, dimension)
        return 2.0 * distance if dimension.diametral else distance  # Diameter mode to a centreline (reference 10.1)
    if kind == "text_height":
        text = sketch.entities.get(refs[0])
        if getattr(text, "type", "") != "text":
            raise SketchError(f"{dimension.id}: a text height needs a text")
        return float(text.settings["height"])
    raise SketchError(f"{dimension.id} has an unknown dimension type {kind!r}")


SETTING_DIMENSIONS = ("text_height",)  # dimensions that set a value of an entity instead of holding geometry


def apply_setting_dimensions(sketch: Sketch) -> None:
    """Before a solve: each driving ``text_height`` sets its text's height."""
    for dimension in sketch.dimensions.values():
        if dimension.type == "text_height" and not dimension.driven:
            text = sketch.entities.get(dimension.refs[0])
            if getattr(text, "type", "") == "text":
                text.settings["height"] = float(dimension.value)


def _two_points(sketch: Sketch, dimension: Dimension) -> tuple[tuple[float, float], tuple[float, float]]:
    refs = dimension.refs
    if len(refs) == 1 and isinstance(sketch.entities.get(refs[0]), Line):
        return sketch.point(f"{refs[0]}.start"), sketch.point(f"{refs[0]}.end")
    if len(refs) != 2 or not all(sketch.is_point_ref(r) for r in refs):
        raise SketchError(f"{dimension.id}: a {dimension.type} needs two points")
    return sketch.point(refs[0]), sketch.point(refs[1])


def _measure_distance(sketch: Sketch, dimension: Dimension) -> float:
    refs = dimension.refs
    if len(refs) != 2:
        raise SketchError(f"{dimension.id}: a distance needs two references")
    a, b = refs
    a_point, b_point = sketch.is_point_ref(a), sketch.is_point_ref(b)
    a_round, b_round = _round_of(sketch, a) if not a_point else None, _round_of(sketch, b) if not b_point else None
    a_line, b_line = isinstance(sketch.entities.get(a), Line), isinstance(sketch.entities.get(b), Line)
    if a_point and b_point:
        return math.dist(sketch.point(a), sketch.point(b))
    if a_point and b_line:
        return _point_line_distance(sketch, sketch.point(a), b)
    if b_point and a_line:
        return _point_line_distance(sketch, sketch.point(b), a)
    if a_line and b_line:
        return _point_line_distance(sketch, sketch.point(f"{b}.start"), a)
    if a_point and b_round is not None:
        return abs(math.dist(sketch.point(a), b_round[0]) - b_round[1])
    if b_point and a_round is not None:
        return abs(math.dist(sketch.point(b), a_round[0]) - a_round[1])
    if a_line and b_round is not None:
        return abs(_point_line_distance(sketch, b_round[0], a) - b_round[1])
    if b_line and a_round is not None:
        return abs(_point_line_distance(sketch, a_round[0], b) - a_round[1])
    if a_round is not None and b_round is not None:
        return abs(math.dist(a_round[0], b_round[0]) - a_round[1] - b_round[1])
    raise SketchError(f"{dimension.id}: a distance needs two points, a point and a line, two lines, or a point or line and a circle or arc")


def solver_value(dimension: Dimension) -> float:
    """What the backend constrains: millimetres, or the signed angle in radians."""
    if dimension.type == "angle":
        return math.radians(solver_angle(dimension.value, dimension.quadrant))
    if dimension.type == "sweep":
        return math.radians(float(dimension.value))
    if dimension.diametral:
        return float(dimension.value) / 2.0  # the solver holds the distance; the user sees and types the diameter
    return float(dimension.value)


def check_value(dimension_type: str, value: float) -> None:
    """The rule for a typed value (a JJ CAD departure: Confirm row)."""
    if dimension_type == "sweep":
        if not 0 < value < 360:
            raise SketchError("An arc's angle must be more than 0 and less than 360 degrees")
        return
    if dimension_type == "angle":
        if value < 0:
            raise SketchError("An angle cannot be negative; the quadrant is chosen by where the text sits")
        if value > 360:
            raise SketchError("An angle cannot be more than 360 degrees")
        return
    if dimension_type == "text_height":
        if value <= 0:
            raise SketchError("The text height must be more than zero")
        return
    if value <= 0:
        what = "A radius" if dimension_type == "radius" else "A diameter" if dimension_type == "diameter" else "A distance"
        raise SketchError(f"{what} must be greater than zero")


def unit_of(dimension_type: str) -> str:
    return "deg" if dimension_type in ANGLE_TYPES else "mm"


def order_refs_for_extent(sketch: Sketch, kind: str, refs: list[str]) -> list[str]:
    """Order two point references so a horizontal or vertical extent reads positive now."""
    a, b = sketch.point(refs[0]), sketch.point(refs[1])
    axis = 0 if kind == "distance_x" else 1
    return list(refs) if b[axis] >= a[axis] else [refs[1], refs[0]]
