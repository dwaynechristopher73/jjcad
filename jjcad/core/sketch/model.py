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

from jjcad.solver.backend import AXES  # the sketch axes as dimension references (``Sketch.is_axis``)

LINETYPES = ("normal", "construction", "centerline")
PREFIXES = {"point": "P", "line": "L", "arc": "A", "circle": "C", "constraint": "K", "dimension": "d"}
DIMENSION_TYPES = ("distance", "distance_x", "distance_y", "angle", "radius", "diameter")
POINT_ROLES = {"point": ("",), "line": ("start", "end"), "arc": ("center", "start", "end"), "circle": ("center",)}
# Parameters the solver may change, per entity type (for the DOF count of an unconstrained sketch).
FREE_PARAMS = {"point": 2, "line": 4, "arc": 5, "circle": 3}


class SketchError(ValueError):
    """A sketch that cannot be used, said in plain English."""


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
        return self.linetype != "construction" and self.type != "point"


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

    def points(self) -> dict[str, tuple[float, float]]:
        return {"center": self.center, "start": self.start, "end": self.end}

    def set_point(self, role: str, x: float, y: float) -> None:
        if role == "center":
            self.center = (float(x), float(y))
            return
        # An endpoint moves the angle (and the radius) it stands for.
        dx, dy = x - self.center[0], y - self.center[1]
        self.radius = math.hypot(dx, dy)
        angle = math.atan2(dy, dx)
        if role == "start":
            self.start_angle = angle
        else:
            self.end_angle = angle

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


ENTITY_CLASSES: dict[str, type[Entity]] = {"point": Point, "line": Line, "arc": Arc, "circle": Circle}


def entity_from_dict(data: dict[str, Any]) -> Entity:
    kind = data.get("type")
    cls = ENTITY_CLASSES.get(kind)
    if cls is None:
        raise SketchError(f"Entity {data.get('id', '?')} has the unknown type {kind!r}")
    linetype = data.get("linetype", "normal")
    if linetype not in LINETYPES:
        raise SketchError(f"Entity {data['id']} has the unknown linetype {linetype!r}")
    try:
        if kind == "point":
            return Point(data["id"], linetype, at=tuple(data["at"]))
        if kind == "line":
            return Line(data["id"], linetype, start=tuple(data["start"]), end=tuple(data["end"]))
        if kind == "circle":
            return Circle(data["id"], linetype, center=tuple(data["center"]), radius=float(data["radius"]))
        return Arc(
            data["id"], linetype, center=tuple(data["center"]), radius=float(data["radius"]),
            start_angle=float(data["start_angle"]), end_angle=float(data["end_angle"]),
        )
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

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {"id": self.id, "type": self.type, "refs": list(self.refs)}
        if not self.badge:
            data["badge"] = False
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Constraint:
        try:
            return cls(data["id"], data["type"], list(data["refs"]), bool(data.get("badge", True)))
        except (KeyError, TypeError) as exc:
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

    @property
    def unit(self) -> str:
        return "deg" if self.type == "angle" else "mm"

    def to_dict(self) -> dict[str, Any]:
        out = {
            "id": self.id, "type": self.type, "refs": list(self.refs), "value": self.value,
            "expr": self.expr or repr(float(self.value)), "driven": self.driven,
            "text_offset": list(self.text_offset), "comment": self.comment,
        }
        if self.type == "angle":
            out["quadrant"] = int(self.quadrant)
        if self.diametral:
            out["diametral"] = True
        return out

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Dimension:
        try:
            return cls(
                data["id"], data["type"], list(data["refs"]), float(data["value"]), str(data.get("expr", "")),
                bool(data.get("driven", False)), tuple(data.get("text_offset", (0.0, -6.0))), str(data.get("comment", "")),
                int(data.get("quadrant", 0)), bool(data.get("diametral", False)),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise SketchError(f"Dimension {data.get('id', '?')} is missing or has a bad value: {exc}") from None


# ---------------------------------------------------------------------------
# The sketch
# ---------------------------------------------------------------------------

DEFAULT_OPTIONS = {
    "show_profile": True, "show_points": True, "show_dimensions": True,
    "show_constraints": True, "show_construction": True, "grid": True, "snap_grid": False,
}


class Sketch:
    def __init__(self, plane: dict[str, Any] | None = None) -> None:
        self.plane: dict[str, Any] = dict(plane or {"kind": "origin", "name": "XY"})
        self.entities: dict[str, Entity] = {}
        self.constraints: dict[str, Constraint] = {}
        self.dimensions: dict[str, Dimension] = {}
        self.options: dict[str, Any] = dict(DEFAULT_OPTIONS)
        self.next_ids: dict[str, int] = {}

    # -- IDs --------------------------------------------------------------
    def new_id(self, kind: str) -> str:
        prefix = PREFIXES[kind]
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
        return self._add(Arc(self.new_id("arc"), linetype, center=(float(center[0]), float(center[1])), radius=float(radius), start_angle=float(start_angle), end_angle=float(end_angle)))  # type: ignore[return-value]

    def remove_entity(self, entity_id: str) -> list[str]:
        """Remove an entity with every constraint and dimension that refers to
        it (reference section 6.8). Returns the IDs removed."""
        if entity_id not in self.entities:
            raise SketchError(f"{entity_id} is not in the sketch")
        removed = [entity_id]
        del self.entities[entity_id]
        for table in (self.constraints, self.dimensions):
            for cid, item in list(table.items()):
                if any(self.entity_of(ref) == entity_id for ref in item.refs):
                    del table[cid]
                    removed.append(cid)
        return removed

    # -- constraints and dimensions ------------------------------------------
    def add_constraint(self, type: str, refs: list[str], badge: bool = True) -> Constraint:
        constraint = Constraint(self.new_id("constraint"), type, list(refs), badge)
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
        dimension = Dimension(dimension_id, type, list(refs), float(value), expr or repr(float(value)), driven, comment=comment, quadrant=int(quadrant), diametral=bool(diametral))
        self._check_refs(dimension.id, dimension.refs)
        self.dimensions[dimension.id] = dimension
        return dimension

    def remove_constraint(self, constraint_id: str) -> None:
        if constraint_id in self.constraints:
            del self.constraints[constraint_id]
        elif constraint_id in self.dimensions:
            del self.dimensions[constraint_id]
        else:
            raise SketchError(f"{constraint_id} is not a constraint or dimension of the sketch")

    # -- references -----------------------------------------------------------
    @staticmethod
    def entity_of(ref: str) -> str:
        return ref.split(".", 1)[0]

    def point(self, ref: str) -> tuple[float, float]:
        entity_id, _sep, role = ref.partition(".")
        entity = self.entities.get(entity_id)
        if entity is None:
            raise SketchError(f"{ref} refers to {entity_id}, which is not in the sketch")
        points = entity.points()
        if role not in points:
            raise SketchError(f"{entity_id} has no point called {role!r}")
        return points[role]

    def set_point(self, ref: str, x: float, y: float) -> None:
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

    def _check_refs(self, owner: str, refs: list[str]) -> None:
        for ref in refs:
            if self.is_axis(ref):
                continue
            entity_id, sep, role = ref.partition(".")
            entity = self.entities.get(entity_id)
            if entity is None:
                raise SketchError(f"{owner} refers to {entity_id}, which is not in the sketch")
            if sep and role not in entity.points():
                raise SketchError(f"{owner} refers to {ref}, but {entity_id} has no point called {role!r}")

    def validate(self) -> None:
        """Refuse dangling references and bad values (run on load)."""
        for table in (self.constraints, self.dimensions):
            for item in table.values():
                self._check_refs(item.id, item.refs)
        if self.plane.get("kind") not in ("origin", "face"):
            raise SketchError(f"The sketch plane {self.plane!r} is neither an origin plane nor a face")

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
            if entity.type == "circle":
                continue
            for role in entity.points():
                if role == "center":
                    continue
                ref = entity.id if not role else f"{entity.id}.{role}"
                if ref not in joined:
                    out.append(ref)
        return out

    def unconstrained_dof(self) -> int:
        return sum(FREE_PARAMS[e.type] for e in self.entities.values())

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
        return sketch

    def copy(self) -> Sketch:
        return Sketch.from_params(self.to_params())

    def __len__(self) -> int:
        return len(self.entities)
