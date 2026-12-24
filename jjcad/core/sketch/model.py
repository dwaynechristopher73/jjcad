"""Sketch entities, constraints and dimensions, and the ``Sketch`` container.

A sketch is stored whole in its feature's ``params`` (section 2.1 of the
plan), so the file format, undo and regeneration need nothing new:

    plane        {"kind": "origin", "name": "XY"} or {"kind": "face", "id": "F:Box1:top"}
    entities     [{"id": "L1", "type": "line", "start": [0, 0], "end": [40, 0], "linetype": "normal"}, ...]
    constraints  [{"id": "K1", "type": "coincident", "refs": ["L1.end", "L2.start"], "badge": false}, ...]
    dimensions   [{"id": "d1", "type": "distance", "refs": ["L1.start", "L1.end"], "expr": "40",
                   "value": 40.0, "driven": false, "text_offset": [0, -6]}, ...]
    options      {"show_profile": true, ...}
    next_ids     {"L": 3, "K": 2, ...}   per-kind counters that never reuse a number

Entities carry their own coordinates in sketch-plane millimetres; endpoints
belong to their entity and a *coincident* constraint joins two of them (a
chain's end-to-end coincidents carry ``badge: false``, reference section
14.9). References are ``"<entity id>"`` or ``"<entity id>.<role>"`` with the
roles ``start``, ``end`` and ``center``; a point entity is referenced by its
own ID. Angles are radians, counter-clockwise from the sketch X axis.
"""

from __future__ import annotations

import re

import math
from dataclasses import dataclass, field
from typing import Any

from jjcad.core.expressions import number_text
from jjcad.core.sketch.passes import walked
from jjcad.solver.backend import AXES  # the sketch axes as dimension references (``Sketch.is_axis``)
from jjcad.solver.backend import ORIGIN  # the sketch origin as a point reference (``Sketch.is_origin``)

LINETYPES = ("normal", "construction", "centerline")
# Constraint and dimension prefixes; an entity's prefix, point roles and free
# parameters come from its EntitySpec (core.sketch.entity_types, API 1.9).
PREFIXES = {"constraint": "K", "dimension": "d"}
DIMENSION_TYPES = ("distance", "distance_x", "distance_y", "angle", "radius", "diameter", "sweep", "text_height")


def _spec(type_name: str):
    from jjcad.core.sketch.entity_types import entity_spec  # the specs import this module

    return entity_spec(type_name)


TURN = 2 * math.pi
MOST_TURNS = 1000  # an arc stored with more turns than this is damage: no drag reaches it (item E29 (b)); ``Sketch.check`` refuses it


def unwound(start: float, end: float, was: tuple[float, float] | None = None, one_way: bool = False) -> tuple[float, float]:
    """An arc's two angles with the whole turns past one taken off: the arc its ends and its way round say (item E29 (e)).
    An arc of one whole turn stays one. PlaneGCS's angles have no turn, so a drag of an end on past the other wound the
    arc: 380 degrees, drawn as the whole circle, whose edge was another arc. The end that moved more from ``was``, the
    angles before, is the one taken back (``Arc.set_point`` moves the end it is given), without ``was`` the second.
    ``one_way``: an elliptical arc, which runs counter-clockwise alone, so one turned below nothing is the long way round."""
    sweep = end - start
    if not math.isfinite(sweep):  # a number past any a float holds went into it: ``Sketch.check``'s to name
        return start, end
    turns = math.floor(sweep / TURN) if one_way else math.copysign(max(0.0, math.floor((abs(sweep) - 1e-9) / TURN)), sweep)
    if not turns:
        return start, end
    if was is not None and abs(start - was[0]) > abs(end - was[1]):
        return start + turns * TURN, end
    return start, end - turns * TURN


def read_angles(backend: Any, entity_id: str, angles: tuple[float, float], was: tuple[float, float], one_way: bool = False) -> tuple[float, float]:
    """A solved arc's angles as its entity keeps them, ``unwound``; one that was wound is noted on the backend (``wound``),
    whose own angles stay as they are: a point it holds at the middle stands at the wound arc's (``solve._seat_middles``)."""
    kept = unwound(*angles, was, one_way)
    if kept != angles and hasattr(backend, "wound"):
        backend.wound.add(entity_id)
    return kept


class SketchError(ValueError):
    """A sketch that cannot be used, said in plain English."""

    code = "sketch.refused"


def has_point(entity: Entity, role: str) -> bool:
    """Whether ``entity`` has a point called ``role``: by its kind where the kind's points are the same for each, so that
    an arc of an angle that is not finite, which has no place for its end, is not asked for one (item E29)."""
    roles = _spec(entity.type).roles
    return role in (roles if roles else entity.points())


def plain_copy(value: Any) -> Any:
    """A copy of a constraint's params all the way down (dicts and lists; numbers and strings are shared), so the
    working copy, the committed feature and the undo history never share a pattern's nested direction settings
    or its instance lists (session 7, item B: the pattern dialog's Quantity wrote into the committed sketch)."""
    if isinstance(value, dict):
        return {k: plain_copy(v) for k, v in value.items()}
    if isinstance(value, list):
        return [plain_copy(v) for v in value]
    return value


# ---------------------------------------------------------------------------
# Entities
# ---------------------------------------------------------------------------


@dataclass
class Entity:
    id: str
    linetype: str = "normal"
    type: str = ""

    def points(self) -> dict[str, tuple[float, float]]:
        """Role -> coordinates of every point the entity owns."""
        raise NotImplementedError

    def set_point(self, role: str, x: float, y: float) -> None:
        raise NotImplementedError

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "type": self.type, "linetype": self.linetype}

    @property
    def is_profile_edge(self) -> bool:
        """Construction geometry never bounds a profile; a centerline does (reference section 2.1)."""
        spec = _spec(self.type)
        return self.linetype != "construction" and spec.is_curve and spec.bounds_profiles


@dataclass
class Point(Entity):
    at: tuple[float, float] = (0.0, 0.0)
    type: str = "point"

    def points(self) -> dict[str, tuple[float, float]]:
        return {"": self.at}

    def set_point(self, role: str, x: float, y: float) -> None:
        self.at = (float(x), float(y))

    def to_dict(self) -> dict[str, Any]:
        return {**super().to_dict(), "at": list(self.at)}


@dataclass
class Line(Entity):
    start: tuple[float, float] = (0.0, 0.0)
    end: tuple[float, float] = (0.0, 0.0)
    type: str = "line"

    def points(self) -> dict[str, tuple[float, float]]:
        return {"start": self.start, "end": self.end}

    def set_point(self, role: str, x: float, y: float) -> None:
        setattr(self, role, (float(x), float(y)))

    @property
    def length(self) -> float:
        return math.dist(self.start, self.end)

    def to_dict(self) -> dict[str, Any]:
        return {**super().to_dict(), "start": list(self.start), "end": list(self.end)}


@dataclass
class Circle(Entity):
    center: tuple[float, float] = (0.0, 0.0)
    radius: float = 1.0
    type: str = "circle"

    def points(self) -> dict[str, tuple[float, float]]:
        return {"center": self.center}

    def set_point(self, role: str, x: float, y: float) -> None:
        self.center = (float(x), float(y))

    def to_dict(self) -> dict[str, Any]:
        return {**super().to_dict(), "center": list(self.center), "radius": self.radius}


@dataclass
class Arc(Entity):
    """Centre, radius and angles; ``start`` and ``end`` follow from them.
    The sweep from ``start_angle`` to ``end_angle`` is counter-clockwise when
    positive."""

    center: tuple[float, float] = (0.0, 0.0)
    radius: float = 1.0
    start_angle: float = 0.0
    end_angle: float = math.pi / 2
    type: str = "arc"

    @property
    def start(self) -> tuple[float, float]:
        return (self.center[0] + self.radius * math.cos(self.start_angle), self.center[1] + self.radius * math.sin(self.start_angle))

    @property
    def end(self) -> tuple[float, float]:
        return (self.center[0] + self.radius * math.cos(self.end_angle), self.center[1] + self.radius * math.sin(self.end_angle))

    @property
    def sweep(self) -> float:
        return self.end_angle - self.start_angle

    @property
    def span(self) -> tuple[float, float]:
        """The angles the drawn arc covers, counter-clockwise from the first to the second: start to end for a
        positive sweep, end to start for a negative one (an arc turning right, as the tangent-arc tools keep it),
        as the drawn edge reads it (X11, decision 170)."""
        return (self.start_angle, self.end_angle) if self.sweep >= 0 else (self.end_angle, self.start_angle)

    def points(self) -> dict[str, tuple[float, float]]:
        return {"center": self.center, "start": self.start, "end": self.end}

    def set_point(self, role: str, x: float, y: float) -> None:
        if role == "center":
            self.center = (float(x), float(y))
            return
        # An endpoint moves the angle (and the radius) it stands for, as near the old angle as it can, so the arc keeps
        # the way round it is drawn (a bare atan2 turned an arc past a half turn to its other side, X12), and within a
        # turn of its other end.
        dx, dy = x - self.center[0], y - self.center[1]
        self.radius = math.hypot(dx, dy)
        angle = math.atan2(dy, dx)
        angle += 2 * math.pi * round(((self.start_angle if role == "start" else self.end_angle) - angle) / (2 * math.pi))
        if role == "start":
            self.start_angle = angle
            if abs(self.sweep) >= 2 * math.pi:
                self.start_angle += math.copysign(2 * math.pi, self.sweep)
        else:
            self.end_angle = angle
            if abs(self.sweep) >= 2 * math.pi:
                self.end_angle -= math.copysign(2 * math.pi, self.sweep)

    def set_geometry(self, center: tuple[float, float], radius: float, start_angle: float, end_angle: float) -> None:
        self.center = (float(center[0]), float(center[1]))
        self.radius = float(radius)
        self.start_angle = float(start_angle)
        self.end_angle = float(end_angle)

    def to_dict(self) -> dict[str, Any]:
        return {
            **super().to_dict(), "center": list(self.center), "radius": self.radius,
            "start_angle": self.start_angle, "end_angle": self.end_angle,
        }


@dataclass
class Ellipse(Entity):
    """Centre, the semi-major and semi-minor radii and the major axis's angle
    (radians from the sketch X axis); ``major >= minor`` (chunk 4). The tool
    adds two construction half-axis lines whose outer ends an
    ``ellipse_major`` and an ``ellipse_minor`` constraint hold on the
    ellipse (spike C); they carry the ellipse's dimensions."""

    center: tuple[float, float] = (0.0, 0.0)
    major: float = 2.0
    minor: float = 1.0
    angle: float = 0.0
    type: str = "ellipse"

    def points(self) -> dict[str, tuple[float, float]]:
        return {"center": self.center}

    def set_point(self, role: str, x: float, y: float) -> None:
        self.center = (float(x), float(y))

    def axis_end(self, which: str) -> tuple[float, float]:
        """The positive end of the major or minor axis."""
        if which == "major":
            r, a = self.major, self.angle
        else:
            r, a = self.minor, self.angle + math.pi / 2
        return (self.center[0] + r * math.cos(a), self.center[1] + r * math.sin(a))

    def to_dict(self) -> dict[str, Any]:
        return {**super().to_dict(), "center": list(self.center), "major": self.major, "minor": self.minor, "angle": self.angle}


@dataclass
class EllipseArc(Entity):
    """A piece of an ellipse, what Trim and Break leave of one (chunk 5 item
    2, spike G): the ellipse's centre, semi-axes and major axis angle as
    ``Ellipse`` has them, and the arc from ``start_param`` to ``end_param``
    counter-clockwise in the ellipse's own parameter (the eccentric anomaly,
    radians from the major axis). In the solver it is PlaneGCS's arc of
    ellipse, 7 degrees of freedom."""

    center: tuple[float, float] = (0.0, 0.0)
    major: float = 2.0
    minor: float = 1.0
    angle: float = 0.0
    start_param: float = 0.0
    end_param: float = math.pi / 2
    type: str = "ellipse_arc"

    def at(self, t: float) -> tuple[float, float]:
        """The point at the ellipse's parameter ``t``."""
        ux, uy = math.cos(self.angle), math.sin(self.angle)
        a, b = self.major * math.cos(t), self.minor * math.sin(t)
        return (self.center[0] + a * ux - b * uy, self.center[1] + a * uy + b * ux)

    def parameter_of(self, x: float, y: float) -> float:
        """The ellipse's parameter of the point (x, y), read through the axes."""
        dx, dy = x - self.center[0], y - self.center[1]
        ux, uy = math.cos(self.angle), math.sin(self.angle)
        return math.atan2((dx * -uy + dy * ux) / self.minor, (dx * ux + dy * uy) / self.major)

    @property
    def start(self) -> tuple[float, float]:
        return self.at(self.start_param)

    @property
    def end(self) -> tuple[float, float]:
        return self.at(self.end_param)

    @property
    def sweep(self) -> float:
        return self.end_param - self.start_param

    def points(self) -> dict[str, tuple[float, float]]:
        return {"center": self.center, "start": self.start, "end": self.end}

    def set_point(self, role: str, x: float, y: float) -> None:
        if role == "center":
            self.center = (float(x), float(y))
            return
        # an end moves along the ellipse to the parameter it stands for, as near the old one as it can
        was = (self.start_param, self.end_param)
        old = was[0] if role == "start" else was[1]
        t = self.parameter_of(x, y)
        t += 2 * math.pi * round((old - t) / (2 * math.pi))
        self.start_param, self.end_param = unwound(t, was[1], (math.inf, was[1]), True) if role == "start" else unwound(was[0], t, None, True)

    def to_dict(self) -> dict[str, Any]:
        return {**super().to_dict(), "center": list(self.center), "major": self.major, "minor": self.minor, "angle": self.angle,
                "start_param": self.start_param, "end_param": self.end_param}


@dataclass
class Spline(Entity):
    """A fit-point spline (reference 5.8): the curve passes through the fit
    points ``p0, p1...``. In the solver it is a PlaneGCS cubic B-spline whose
    knots and poles came from OCCT's interpolation of the fit points when it
    was made, each fit point held on it at its chord-length parameter
    (spike B, form 2): an open spline has 2N + 4 degrees of freedom (the
    free tangent at each end), a closed one 2N + 2. ``poles`` is the solved
    curve; the knots and parameters stay as made, except that a curvature
    handle or a dragged fit point handle adds a knot (two more degrees of
    freedom each; departures 26 and 31)."""

    fit: list[tuple[float, float]] = field(default_factory=list)
    closed: bool = False
    params: list[float] = field(default_factory=list)
    knots: list[float] = field(default_factory=list)
    mults: list[int] = field(default_factory=list)
    poles: list[tuple[float, float]] = field(default_factory=list)
    degree: int = 3
    type: str = "spline"

    def points(self) -> dict[str, tuple[float, float]]:
        return {f"p{i}": p for i, p in enumerate(self.fit)}

    def set_point(self, role: str, x: float, y: float) -> None:
        self.fit[int(role[1:])] = (float(x), float(y))

    def to_dict(self) -> dict[str, Any]:
        return {
            **super().to_dict(), "fit": [list(p) for p in self.fit], "closed": self.closed, "params": list(self.params),
            "knots": list(self.knots), "mults": list(self.mults), "poles": [list(p) for p in self.poles], "degree": self.degree,
        }


@dataclass
class BSpline(Entity):
    """A control-point B-spline with no create tool: what Explode Text leaves
    (TrueType outlines are quadratic Beziers, spike A). Its poles are solver
    points; ``start`` and ``end`` are the clamped ends (the first and last
    pole)."""

    poles: list[tuple[float, float]] = field(default_factory=list)
    knots: list[float] = field(default_factory=list)
    mults: list[int] = field(default_factory=list)
    degree: int = 2
    type: str = "bspline"

    def points(self) -> dict[str, tuple[float, float]]:
        return {"start": self.poles[0], "end": self.poles[-1]}

    def set_point(self, role: str, x: float, y: float) -> None:
        self.poles[0 if role == "start" else -1] = (float(x), float(y))

    def to_dict(self) -> dict[str, Any]:
        return {**super().to_dict(), "poles": [list(p) for p in self.poles], "knots": list(self.knots), "mults": list(self.mults), "degree": self.degree}


TEXT_DEFAULTS: dict[str, Any] = {
    "font": "Arial", "height": 5.0, "bold": False, "italic": False, "spacing": 0.0,
    "flip_h": False, "flip_v": False, "h_align": "left", "v_align": "bottom", "angle": 0.0,
}


@dataclass
class Text(Entity):
    """Text in a frame (reference 5.11): the frame's two opposite corners are
    its points (dimensioned and constrained like any points), the letters are
    laid out in it from the string and the settings (the Text dialog, chunk 4
    item 12). The string is literal (departure 9); the frame turns by
    ``angle`` (radians), set in the dialog."""

    corner: tuple[float, float] = (0.0, 0.0)
    opposite: tuple[float, float] = (10.0, 5.0)
    string: str = ""
    settings: dict[str, Any] = field(default_factory=lambda: dict(TEXT_DEFAULTS))
    type: str = "text"

    def points(self) -> dict[str, tuple[float, float]]:
        return {"corner": self.corner, "opposite": self.opposite}

    def set_point(self, role: str, x: float, y: float) -> None:
        setattr(self, role, (float(x), float(y)))

    def frame(self) -> list[tuple[float, float]]:
        """The frame's four corners, counter-clockwise from ``corner``, in the frame's own rotation."""
        a = float(self.settings.get("angle", 0.0))
        ux, uy = math.cos(a), math.sin(a)
        vx, vy = -uy, ux
        dx, dy = self.opposite[0] - self.corner[0], self.opposite[1] - self.corner[1]
        w, h = dx * ux + dy * uy, dx * vx + dy * vy
        c = self.corner
        return [c, (c[0] + w * ux, c[1] + w * uy), self.opposite, (c[0] + h * vx, c[1] + h * vy)]

    def to_dict(self) -> dict[str, Any]:
        return {**super().to_dict(), "corner": list(self.corner), "opposite": list(self.opposite), "string": self.string, "settings": dict(self.settings)}


def entity_from_dict(data: dict[str, Any]) -> Entity:
    kind = data.get("type")
    try:
        spec = _spec(kind)
    except SketchError:
        raise SketchError(f"Entity {data.get('id', '?')} has the type {kind!r}, which is not known (the add-on that draws it is not loaded)") from None
    linetype = data.get("linetype", "normal")
    if linetype not in LINETYPES:
        raise SketchError(f"Entity {data['id']} has the unknown linetype {linetype!r}")
    try:
        return spec.from_dict({**data, "linetype": linetype})
    except (KeyError, TypeError, ValueError) as exc:
        raise SketchError(f"Entity {data['id']} ({kind}) is missing or has a bad value: {exc}") from None


# ---------------------------------------------------------------------------
# Constraints and dimensions
# ---------------------------------------------------------------------------


@dataclass
class Constraint:
    id: str
    type: str
    refs: list[str]
    badge: bool = True  # a chain's end-to-end coincident shows no badge (section 14.9)
    # settings of a composite (schema 6, chunk 5: a pattern's counts and spacing, an offset's side);
    # empty for every constraint type before chunk 5, and then not written
    params: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {"id": self.id, "type": self.type, "refs": list(self.refs)}
        if not self.badge:
            data["badge"] = False
        if self.params:
            data["params"] = plain_copy(self.params)
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Constraint:
        try:
            return cls(data["id"], data["type"], list(data["refs"]), bool(data.get("badge", True)), plain_copy(dict(data.get("params") or {})))
        except (KeyError, TypeError, ValueError) as exc:
            raise SketchError(f"Constraint {data.get('id', '?')} is missing a value: {exc}") from None


@dataclass
class Dimension:
    id: str
    type: str
    refs: list[str]
    value: float
    expr: str = ""
    driven: bool = False
    text_offset: tuple[float, float] = (0.0, -6.0)
    comment: str = ""
    quadrant: int = 0  # angles: which of the four angles between the lines (core.sketch.dimensions)
    diametral: bool = False  # a distance to a centreline shown as the diameter: value is twice the measured distance (reference 10.1)
    name: str = ""  # the parameter name when renamed (reference 10.5; chunk 4 item 14); empty: the ID. The ID never changes.

    @property
    def unit(self) -> str:
        return "deg" if self.type in ("angle", "sweep") else "mm"

    @property
    def parameter_name(self) -> str:
        """What expressions, labels and the Parameters table call it: the name, else the d-number."""
        return self.name or self.id

    def to_dict(self) -> dict[str, Any]:
        out = {
            "id": self.id, "type": self.type, "refs": list(self.refs), "value": self.value,
            "expr": self.expr or number_text(self.value), "driven": self.driven,
            "text_offset": list(self.text_offset), "comment": self.comment,
        }
        if self.type == "angle":
            out["quadrant"] = int(self.quadrant)
        if self.diametral:
            out["diametral"] = True
        if self.name and self.name != self.id:
            out["name"] = self.name
        return out

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Dimension:
        try:
            return cls(
                data["id"], data["type"], list(data["refs"]), float(data["value"]), str(data.get("expr", "")),
                bool(data.get("driven", False)), tuple(data.get("text_offset", (0.0, -6.0))), str(data.get("comment", "")),
                int(data.get("quadrant", 0)), bool(data.get("diametral", False)), str(data.get("name", "")),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise SketchError(f"Dimension {data.get('id', '?')} is missing or has a bad value: {exc}") from None


# ---------------------------------------------------------------------------
# The sketch
# ---------------------------------------------------------------------------

DEFAULT_OPTIONS = {
    "show_profile": True, "show_points": True, "show_dimensions": True,
    "show_constraints": True, "show_construction": True, "grid": True, "snap_grid": False,
    # the Browser's right-click Show Dimensions: the dimensions shown once the sketch is finished, off
    # until turned on there, apart from the palette's Show Dimensions inside the sketch (reference 1,
    # 10.2; session 4f fix 3)
    "show_dimensions_outside": False,
}


class Sketch:
    def __init__(self, plane: dict[str, Any] | None = None) -> None:
        self.plane: dict[str, Any] = dict(plane or {"kind": "origin", "name": "XY"})
        self.entities: dict[str, Entity] = {}
        self.constraints: dict[str, Constraint] = {}
        self.dimensions: dict[str, Dimension] = {}
        self.options: dict[str, Any] = dict(DEFAULT_OPTIONS)
        self.next_ids: dict[str, int] = {}
        # the document's unit while this sketch is edited (not saved): a plain number in an expression is read in it,
        # so a number the app writes from millimetres carries "mm" in any other (chunk 6 item X2, its review's blocker)
        self.length_unit: str = "mm"

    def plain_expr(self, dimension_type: str, number: str) -> str:
        """A number the app writes as a dimension's expression (millimetres, or degrees for an angle): bare in a
        millimetre document, with ``mm`` written after it in another, so the next regeneration reads it unchanged."""
        if dimension_type in ("angle", "sweep") or self.length_unit == "mm":
            return number
        return f"{number} mm"

    # -- IDs --------------------------------------------------------------
    def new_id(self, kind: str) -> str:
        prefix = PREFIXES[kind] if kind in PREFIXES else _spec(kind).prefix
        n = self.next_ids.get(prefix, 0) + 1
        self.next_ids[prefix] = n
        return f"{prefix}{n}"

    def note_id(self, item_id: str) -> None:
        """Keep the counter ahead of an ID allocated elsewhere (the document's d-numbers)."""
        match = re.match(r"^([A-Za-z]+)(\d+)$", item_id)
        if match:
            prefix, n = match.group(1), int(match.group(2))
            self.next_ids[prefix] = max(self.next_ids.get(prefix, 0), n)

    # -- entities -----------------------------------------------------------
    def _add(self, entity: Entity) -> Entity:
        if entity.id in self.entities:
            raise SketchError(f"{entity.id} is already in the sketch")
        self.entities[entity.id] = entity
        return entity

    def add_point(self, at: tuple[float, float], linetype: str = "construction") -> Point:
        return self._add(Point(self.new_id("point"), linetype, at=(float(at[0]), float(at[1]))))  # type: ignore[return-value]

    def add_line(self, start: tuple[float, float], end: tuple[float, float], linetype: str = "normal") -> Line:
        return self._add(Line(self.new_id("line"), linetype, start=(float(start[0]), float(start[1])), end=(float(end[0]), float(end[1]))))  # type: ignore[return-value]

    def add_circle(self, center: tuple[float, float], radius: float, linetype: str = "normal") -> Circle:
        if radius <= 0:
            raise SketchError(f"A circle needs a positive radius, not {radius}")
        return self._add(Circle(self.new_id("circle"), linetype, center=(float(center[0]), float(center[1])), radius=float(radius)))  # type: ignore[return-value]

    def add_arc(self, center: tuple[float, float], radius: float, start_angle: float, end_angle: float, linetype: str = "normal") -> Arc:
        if radius <= 0:
            raise SketchError(f"An arc needs a positive radius, not {radius}")
        if abs(end_angle - start_angle) < 1e-12:
            raise SketchError("An arc needs a non-zero sweep")
        a0, a1 = unwound(float(start_angle), float(end_angle))
        return self._add(Arc(self.new_id("arc"), linetype, center=(float(center[0]), float(center[1])), radius=float(radius), start_angle=a0, end_angle=a1))  # type: ignore[return-value]

    def add_ellipse(self, center: tuple[float, float], major: float, minor: float, angle: float, linetype: str = "normal") -> Ellipse:
        """An ellipse (chunk 4 item 10): semi-axes with ``major >= minor > 0``, the major axis at ``angle`` radians."""
        if not major >= minor > 0:
            raise SketchError(f"An ellipse needs semi-axes with major >= minor > 0, not {major} and {minor}")
        return self._add(Ellipse(self.new_id("ellipse"), linetype, center=(float(center[0]), float(center[1])), major=float(major), minor=float(minor), angle=float(angle)))  # type: ignore[return-value]

    def add_ellipse_arc(self, center: tuple[float, float], major: float, minor: float, angle: float, start_param: float, end_param: float, linetype: str = "normal") -> EllipseArc:
        """An elliptical arc (chunk 5 item 2): an ellipse's semi-axes with ``major >= minor > 0``, the major axis at
        ``angle`` radians, from ``start_param`` to ``end_param`` counter-clockwise in the ellipse's parameter."""
        if not major >= minor > 0:
            raise SketchError(f"An elliptical arc needs semi-axes with major >= minor > 0, not {major} and {minor}")
        if not 1e-12 < end_param - start_param < 2 * math.pi:
            raise SketchError("An elliptical arc needs a sweep between nothing and a full turn")
        return self._add(EllipseArc(self.new_id("ellipse_arc"), linetype, center=(float(center[0]), float(center[1])), major=float(major), minor=float(minor),  # type: ignore[return-value]
                                    angle=float(angle), start_param=float(start_param), end_param=float(end_param)))

    def add_text(self, corner: tuple[float, float], opposite: tuple[float, float], string: str, settings: dict[str, Any] | None = None, linetype: str = "normal") -> Text:
        """Text in the frame from ``corner`` to ``opposite`` (chunk 4 item 12; reference 5.11)."""
        unknown = set(settings or {}) - set(TEXT_DEFAULTS)
        if unknown:
            raise SketchError(f"Unknown text settings {sorted(unknown)}")
        return self._add(Text(self.new_id("text"), linetype, corner=(float(corner[0]), float(corner[1])), opposite=(float(opposite[0]), float(opposite[1])),
                              string=str(string), settings={**TEXT_DEFAULTS, **(settings or {})}))  # type: ignore[return-value]

    def add_bspline(self, poles: list[tuple[float, float]], knots: list[float], mults: list[int], degree: int, linetype: str = "normal") -> BSpline:
        """A control-point B-spline (Explode Text's curved pieces, departure 10)."""
        if len(poles) < 2:
            raise SketchError("A B-spline needs at least two poles")
        from jjcad.kernel.bspline2d import clamp

        points, ends, counts = clamp([(float(x), float(y)) for x, y in poles], [float(k) for k in knots], [int(m) for m in mults], int(degree))
        return self._add(BSpline(self.new_id("bspline"), linetype, poles=points, knots=ends, mults=counts, degree=int(degree)))  # type: ignore[return-value]

    def remove_entity(self, entity_id: str) -> list[str]:
        """Remove an entity with every constraint and dimension that refers to
        it (reference section 6.8). Returns the IDs removed."""
        if entity_id not in self.entities:
            raise SketchError(f"{entity_id} is not in the sketch")
        removed = [entity_id]
        del self.entities[entity_id]
        for cid, item in list(self.constraints.items()):
            if any(self.entity_of(ref) == entity_id for ref in item.refs):
                removed += self.drop_constraint(cid)  # an offset link takes its dimension with it (U36)
        for did, item in list(self.dimensions.items()):
            if did in self.dimensions and any(self.entity_of(ref) == entity_id for ref in item.refs):
                del self.dimensions[did]
                removed.append(did)
        return removed

    def drop_constraint(self, constraint_id: str) -> list[str]:
        """Remove a constraint and every dimension that refers to it (the offset distance on an offset link,
        reference 6.5: delete the badge and the dimension goes too). Returns the IDs removed."""
        removed = [constraint_id]
        del self.constraints[constraint_id]
        for did, dimension in list(self.dimensions.items()):
            if constraint_id in dimension.refs:
                del self.dimensions[did]
                removed.append(did)
        return removed

    # -- the modify operations (chunk 5 item 2; core.sketch.modify says what survives) ------------
    def split_entity(self, entity_id: str, points: list[tuple[float, float]]):
        """Split a curve at points on it (Break); returns the pieces and the constraints and dimensions removed."""
        from jjcad.core.sketch.modify import split_entity

        return split_entity(self, entity_id, points)

    def trim_entity(self, entity_id: str, below: tuple[float, float] | None, above: tuple[float, float] | None):
        """Remove the piece from ``below`` to ``above`` (None: to that end), or the whole curve with nothing to trim to (Trim)."""
        from jjcad.core.sketch.modify import trim_entity

        return trim_entity(self, entity_id, below, above)

    def extend_entity(self, entity_id: str, role: str, point: tuple[float, float]):
        """Move a free end of a line, an arc or an elliptical arc along the curve as extended to ``point`` (Extend)."""
        from jjcad.core.sketch.modify import extend_entity

        return extend_entity(self, entity_id, role, point)

    # -- constraints and dimensions ------------------------------------------
    def add_constraint(self, type: str, refs: list[str], badge: bool = True, params: dict[str, Any] | None = None) -> Constraint:
        constraint = Constraint(self.new_id("constraint"), type, list(refs), badge, dict(params or {}))
        self._check_refs(constraint.id, constraint.refs)
        self.constraints[constraint.id] = constraint
        return constraint

    def add_dimension(self, type: str, refs: list[str], value: float, driven: bool = False, expr: str = "", dimension_id: str | None = None, comment: str = "", quadrant: int = 0, diametral: bool = False) -> Dimension:
        """``dimension_id`` is the document's next d-number (unique across
        every sketch, chunk 3); without one the sketch numbers its own."""
        if type not in DIMENSION_TYPES:
            raise SketchError(f"Unknown dimension type {type!r}")
        if dimension_id is None:
            dimension_id = self.new_id("dimension")
        else:
            if dimension_id in self.dimensions or dimension_id in self.constraints or dimension_id in self.entities:
                raise SketchError(f"{dimension_id} is already in the sketch")
            self.note_id(dimension_id)
        dimension = Dimension(dimension_id, type, list(refs), float(value), expr or self.plain_expr(type, number_text(value)), driven, comment=comment, quadrant=int(quadrant), diametral=bool(diametral))
        self._check_refs(dimension.id, dimension.refs)
        self.dimensions[dimension.id] = dimension
        return dimension

    def remove_constraint(self, constraint_id: str) -> None:
        if constraint_id in self.constraints:
            self.drop_constraint(constraint_id)
        elif constraint_id in self.dimensions:
            del self.dimensions[constraint_id]
        else:
            raise SketchError(f"{constraint_id} is not a constraint or dimension of the sketch")

    # -- references -----------------------------------------------------------
    @staticmethod
    def entity_of(ref: str) -> str:
        return ref.split(".", 1)[0]

    def point(self, ref: str) -> tuple[float, float]:
        if ref == ORIGIN:
            return (0.0, 0.0)
        entity_id, _sep, role = ref.partition(".")
        entity = self.entities.get(entity_id)
        if entity is None:
            raise SketchError(f"{ref} refers to {entity_id}, which is not in the sketch")
        points = entity.points()
        if role not in points:
            raise SketchError(f"{entity_id} has no point called {role!r}")
        return points[role]

    def set_point(self, ref: str, x: float, y: float) -> None:
        if ref == ORIGIN:
            raise SketchError("The sketch origin does not move")
        entity_id, _sep, role = ref.partition(".")
        self.point(ref)  # validates
        self.entities[entity_id].set_point(role, x, y)

    def point_refs(self) -> list[str]:
        """Every point reference of the sketch, in entity order."""
        out: list[str] = []
        for entity in self.entities.values():
            for role in entity.points():
                out.append(entity.id if not role else f"{entity.id}.{role}")
        return out

    def is_point_ref(self, ref: str) -> bool:
        if ref == ORIGIN:
            return True
        entity_id, sep, role = ref.partition(".")
        entity = self.entities.get(entity_id)
        if entity is None:
            return False
        return (role in entity.points()) if sep else (entity.type == "point")

    @staticmethod
    def is_axis(ref: str) -> bool:
        """The sketch's own X or Y axis as a reference (``axis:x``, ``axis:y``):
        a direction through the origin an angle dimension can be measured
        from (a line's typed angle, chunk 3 item 9). Never an entity."""
        return ref in AXES

    @staticmethod
    def is_origin(ref: str) -> bool:
        """The sketch origin as a point reference (``origin``, session 4g
        fix 6): in every sketch, at (0, 0), never moved and never an entity;
        a point snapped or typed onto it is joined to it by a badge-less
        coincident, so that point is fixed there (reference 2.3, 6.9)."""
        return ref == ORIGIN

    def _check_refs(self, owner: str, refs: list[str]) -> None:
        for ref in refs:
            if self.is_axis(ref) or self.is_origin(ref):
                continue
            if ref in self.constraints and self.constraints[ref].type == "offset":
                continue  # the offset distance names its link (schema 7; the only constraint a dimension may name)
            entity_id, sep, role = ref.partition(".")
            entity = self.entities.get(entity_id)
            if entity is None:
                raise SketchError(f"{owner} refers to {entity_id}, which is not in the sketch")
            if sep and not has_point(entity, role):
                raise SketchError(f"{owner} refers to {ref}, but {entity_id} has no point called {role!r}")

    def validate(self) -> None:
        """Refuse dangling references and bad values (run on load)."""
        for table in (self.constraints, self.dimensions):
            for item in table.values():
                self._check_refs(item.id, item.refs)
        if self.plane.get("kind") not in ("origin", "face"):
            raise SketchError(f"The sketch plane {self.plane!r} is neither an origin plane nor a face")

    def check(self) -> list[str]:
        """What is wrong inside the sketch, one plain sentence each, empty when nothing is (item E25): a reference
        that names nothing, an id past its counter or given twice, a number that is not finite, a constraint or a
        dimension with the wrong count of members, a place or a size past the sketch's reach (``core.sketch.check``).
        It changes nothing."""
        from jjcad.core.sketch.check import problems

        return problems(self)

    # -- coincidence groups ------------------------------------------------------
    def joined_points(self) -> dict[str, int]:
        """Point reference -> group number for every point joined to another
        by a coincident constraint (hollow free endpoints are the ones not here)."""
        parent: dict[str, str] = {}

        def find(x: str) -> str:
            while parent.get(x, x) != x:
                x = parent[x]
            return x

        for constraint in self.constraints.values():
            if constraint.type == "coincident" and len(constraint.refs) == 2 and all(self.is_point_ref(r) for r in constraint.refs):
                a, b = constraint.refs
                parent.setdefault(a, a)
                parent.setdefault(b, b)
                ra, rb = find(a), find(b)
                if ra != rb:
                    parent[ra] = rb
        roots: dict[str, int] = {}
        return {ref: roots.setdefault(find(ref), len(roots)) for ref in parent}

    def free_endpoints(self) -> list[str]:
        """Endpoints (not centres) joined to nothing: drawn as hollow dots (section 14.9)."""
        joined = self.joined_points()
        out: list[str] = []
        for entity in self.entities.values():
            spec = _spec(entity.type)
            roles = spec.end_roles_of(entity) if spec.is_curve else spec.roles  # a point entity is its own end
            for role in roles:
                ref = entity.id if not role else f"{entity.id}.{role}"
                if ref not in joined:
                    out.append(ref)
        return out

    def unconstrained_dof(self) -> int:
        return sum(_spec(e.type).free_params_of(e) for e in self.entities.values())

    # -- (de)serialisation -------------------------------------------------------
    def to_params(self) -> dict[str, Any]:
        return {
            "plane": dict(self.plane),
            "entities": [e.to_dict() for e in self.entities.values()],
            "constraints": [c.to_dict() for c in self.constraints.values()],
            "dimensions": [d.to_dict() for d in self.dimensions.values()],
            "options": dict(self.options),
            "next_ids": dict(self.next_ids),
        }

    @classmethod
    def from_params(cls, params: dict[str, Any]) -> Sketch:
        sketch = cls(params.get("plane"))
        for data in params.get("entities", []):
            sketch._add(entity_from_dict(data))
        for data in params.get("constraints", []):
            constraint = Constraint.from_dict(data)
            sketch.constraints[constraint.id] = constraint
        for data in params.get("dimensions", []):
            dimension = Dimension.from_dict(data)
            sketch.dimensions[dimension.id] = dimension
        sketch.options.update(params.get("options", {}))
        sketch.next_ids = {k: int(v) for k, v in params.get("next_ids", {}).items()}
        sketch.validate()
        walked("from_params", len(sketch.entities))
        return sketch

    def copy(self) -> Sketch:
        return Sketch.from_params(self.to_params())

    def __len__(self) -> int:
        return len(self.entities)
