"""Sketch entity types (API 1.9 ``register_sketch_entity``; Phase 2 chunk 4
item 2; no Qt).

Plan 2.5 put ``register_sketch_entity`` in API 1.7; chunk 2 never built it,
so every module switched on point, line, arc and circle by hand. An
``EntitySpec`` gathers what the core needs to know about one entity type:
its ID prefix and class, its point roles, the roles that end a curve (drawn
as hollow dots when joined to nothing, and joined into profile chains), its
free parameters, how it goes into the solver and comes back, a polyline in
sketch millimetres for picking, box selection and snapping, its OCCT edge
on the sketch plane and its ``Geom2d`` curve, the noun messages use, and
what a body drag moves.

``entity_spec(type)`` looks the global registry up first (a plugin's
registration, the sketch plugin's for the built-ins) and falls back to the
built-in table here, so headless code and file loading work without any
plugin loaded, as the dimension types do (chunk 3).
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from jjcad.core.sketch.model import MOST_TURNS, TURN, Arc, Circle, Entity, Line, Point, SketchError, read_angles, unwound

ARC_STEP = math.pi / 16  # the polyline step of an arc or circle (chunk 2's hit-test sampling, unchanged)


@dataclass(frozen=True)
class EntitySpec:
    type: str
    prefix: str  # ID prefix: "L" makes L1, L2...
    cls: type[Entity]
    roles: tuple[str, ...]  # point roles; ("",) for a point entity, referenced by its own ID; () when they vary per entity (a spline's p0, p1...)
    free_params: int | Callable[[Entity], int]  # degrees of freedom of the entity on its own (a callable when it depends on the entity)
    from_dict: Callable[[dict[str, Any]], Entity]
    add_to_solver: Callable[[Any, Entity], None]  # (backend, entity)
    read_from_solver: Callable[[Any, Entity], None]  # (backend, entity): the solved geometry back into the entity
    sample: Callable[[Entity], list[tuple[float, float]]]  # polyline in sketch millimetres, ends included
    make_edge: Callable[[Entity, Any], Any]  # (entity, SketchPlane) -> TopoDS_Shape (an edge, or a vertex for a point)
    curve2d: Callable[[Entity], Any] | None = None  # (entity) -> Geom2d_Curve in sketch millimetres; None for a point
    noun: str = ""  # "line", "arc": how messages name it
    end_roles: tuple[str, ...] = ()  # the roles that end the curve ("start", "end")
    is_curve: bool = True  # False for a point: never a profile edge, picked as a point
    closed: bool = False  # a whole closed curve: a profile loop on its own
    drag: Callable[[Entity], dict[str, tuple[float, float]] | None] | None = None  # body drag: point ref -> position; None: a radius drag
    role_names: dict[str, str] = field(default_factory=dict)  # "center" -> "centre"
    bounds_profiles: bool = True  # False: drawn and picked, but never part of a profile (text's frame)
    ends: Callable[[Entity], tuple[str, ...]] | None = None  # per-entity end roles (a spline's last fit point; none when closed)
    is_closed: Callable[[Entity], bool] | None = None  # per-entity closedness (a closed spline)
    pieces: Callable[[Entity], list[Any]] | None = None  # the Geom2d curves the region split cuts (text: its letters); None: [curve2d]

    def ref(self, entity_id: str, role: str) -> str:
        return entity_id if not role else f"{entity_id}.{role}"

    def end_roles_of(self, entity: Entity) -> tuple[str, ...]:
        return self.ends(entity) if self.ends is not None else self.end_roles

    def closed_of(self, entity: Entity) -> bool:
        return self.is_closed(entity) if self.is_closed is not None else self.closed

    def free_params_of(self, entity: Entity) -> int:
        return self.free_params(entity) if callable(self.free_params) else int(self.free_params)


# ---------------------------------------------------------------------------- polylines


def arc_polyline(center: tuple[float, float], radius: float, a0: float, a1: float) -> list[tuple[float, float]]:
    steps = max(8, int(abs(a1 - a0) / ARC_STEP) + 1)
    cx, cy = center
    return [(cx + radius * math.cos(a0 + (a1 - a0) * i / steps), cy + radius * math.sin(a0 + (a1 - a0) * i / steps)) for i in range(steps + 1)]


# ---------------------------------------------------------------------------- OCCT


def _occt():
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeVertex
    from OCP.GC import GC_MakeArcOfCircle
    from OCP.gp import gp_Ax2, gp_Circ, gp_Dir

    return BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeVertex, GC_MakeArcOfCircle, gp_Ax2, gp_Circ, gp_Dir


JOIN_TOLERANCE = 1e-6


def _point_edge(entity: Point, plane) -> Any:
    _edge, make_vertex, *_ = _occt()
    return make_vertex(plane.pnt(*entity.at)).Vertex()


def _line_edge(entity: Line, plane) -> Any:
    make_edge, *_ = _occt()
    if entity.length < JOIN_TOLERANCE:
        raise SketchError(f"{entity.id} has no length")
    return make_edge(plane.pnt(*entity.start), plane.pnt(*entity.end)).Edge()


def _circle_edge(entity: Circle, plane) -> Any:
    make_edge, _vertex, _arc, gp_Ax2, gp_Circ, gp_Dir = _occt()
    axis = gp_Ax2(plane.pnt(*entity.center), gp_Dir(*plane.normal), gp_Dir(*plane.x_dir))
    return make_edge(gp_Circ(axis, entity.radius)).Edge()


def _arc_edge(entity: Arc, plane) -> Any:
    make_edge, _vertex, make_arc, *_ = _occt()
    if abs(entity.sweep) < 1e-12:
        raise SketchError(f"{entity.id} has no sweep")
    mid_angle = (entity.start_angle + entity.end_angle) / 2
    mid = (entity.center[0] + entity.radius * math.cos(mid_angle), entity.center[1] + entity.radius * math.sin(mid_angle))
    return make_edge(make_arc(plane.pnt(*entity.start), plane.pnt(*mid), plane.pnt(*entity.end)).Value()).Edge()


def _line_curve(entity: Line) -> Any:
    from OCP.GCE2d import GCE2d_MakeSegment
    from OCP.gp import gp_Pnt2d

    return GCE2d_MakeSegment(gp_Pnt2d(*entity.start), gp_Pnt2d(*entity.end)).Value()


def _circle2d(center: tuple[float, float], radius: float) -> Any:
    from OCP.Geom2d import Geom2d_Circle
    from OCP.gp import gp_Ax2d, gp_Dir2d, gp_Pnt2d

    return Geom2d_Circle(gp_Ax2d(gp_Pnt2d(*center), gp_Dir2d(1.0, 0.0)), radius)


def _circle_curve(entity: Circle) -> Any:
    return _circle2d(entity.center, entity.radius)


def _arc_curve(entity: Arc) -> Any:
    from OCP.Geom2d import Geom2d_TrimmedCurve

    return Geom2d_TrimmedCurve(_circle2d(entity.center, entity.radius), *entity.span)


# ---------------------------------------------------------------------------- the solver


def _point_in(backend, e: Point) -> None:
    backend.add_point(e.id, *e.at)


def _point_out(backend, e: Point) -> None:
    e.at = backend.point(e.id)


def _line_in(backend, e: Line) -> None:
    backend.add_line(e.id, e.start, e.end)


def _line_out(backend, e: Line) -> None:
    e.start = backend.point(f"{e.id}.start")
    e.end = backend.point(f"{e.id}.end")


def _circle_in(backend, e: Circle) -> None:
    backend.add_circle(e.id, e.center, e.radius)


def _circle_out(backend, e: Circle) -> None:
    cx, cy, r = backend.circle(e.id)
    e.center, e.radius = (cx, cy), r


def _arc_in(backend, e: Arc) -> None:
    backend.add_arc(e.id, e.center, e.radius, e.start_angle, e.end_angle)


def _arc_out(backend, e: Arc) -> None:
    cx, cy, r, a0, a1 = backend.arc(e.id)
    e.set_geometry((cx, cy), r, *read_angles(backend, e.id, (a0, a1), (e.start_angle, e.end_angle)))


# ---------------------------------------------------------------------------- the built-ins


def _point_from(data: dict[str, Any]) -> Entity:
    return Point(data["id"], data.get("linetype", "normal"), at=tuple(data["at"]))


def _line_from(data: dict[str, Any]) -> Entity:
    return Line(data["id"], data.get("linetype", "normal"), start=tuple(data["start"]), end=tuple(data["end"]))


def _circle_from(data: dict[str, Any]) -> Entity:
    return Circle(data["id"], data.get("linetype", "normal"), center=tuple(data["center"]), radius=float(data["radius"]))


def _arc_from(data: dict[str, Any]) -> Entity:
    a0, a1 = float(data["start_angle"]), float(data["end_angle"])
    if abs(a1 - a0) <= MOST_TURNS * TURN:  # past it the angles stay as they are, for ``Sketch.check`` to refuse
        a0, a1 = unwound(a0, a1)
    return Arc(data["id"], data.get("linetype", "normal"), center=tuple(data["center"]), radius=float(data["radius"]), start_angle=a0, end_angle=a1)


CENTRE = {"center": "centre"}

BUILTIN: dict[str, EntitySpec] = {
    "point": EntitySpec(
        "point", "P", Point, ("",), 2, _point_from, _point_in, _point_out,
        sample=lambda e: [e.at], make_edge=_point_edge, curve2d=None, noun="point", is_curve=False,
        drag=lambda e: {e.id: e.at},
    ),
    "line": EntitySpec(
        "line", "L", Line, ("start", "end"), 4, _line_from, _line_in, _line_out,
        sample=lambda e: [e.start, e.end], make_edge=_line_edge, curve2d=_line_curve, noun="line", end_roles=("start", "end"),
        drag=lambda e: {f"{e.id}.start": e.start, f"{e.id}.end": e.end},
    ),
    "arc": EntitySpec(
        "arc", "A", Arc, ("center", "start", "end"), 5, _arc_from, _arc_in, _arc_out,
        sample=lambda e: arc_polyline(e.center, e.radius, e.start_angle, e.end_angle), make_edge=_arc_edge, curve2d=_arc_curve,
        noun="arc", end_roles=("start", "end"), role_names=CENTRE,
        drag=lambda e: {f"{e.id}.center": e.center, f"{e.id}.start": e.start, f"{e.id}.end": e.end},
    ),
    "circle": EntitySpec(
        "circle", "C", Circle, ("center",), 3, _circle_from, _circle_in, _circle_out,
        sample=lambda e: arc_polyline(e.center, e.radius, 0.0, 2 * math.pi), make_edge=_circle_edge, curve2d=_circle_curve,
        noun="circle", closed=True, role_names=CENTRE, drag=lambda e: None,
    ),
}


from jjcad.core.sketch.curve_types import CURVE_SPECS  # noqa: E402 - the chunk 4 types use EntitySpec above

BUILTIN.update(CURVE_SPECS)


def entity_spec(type_name: str) -> EntitySpec:
    """The spec for an entity type: a plugin's registration first (API 1.9),
    else the built-in table; a type nobody registered is refused in plain
    English (a file written with an add-on that is not loaded)."""
    from jjcad.core.registry import registry

    if registry.has_sketch_entity(type_name):
        return registry.sketch_entity(type_name).spec
    spec = BUILTIN.get(type_name)
    if spec is None:
        raise SketchError(f"The sketch entity type {type_name!r} is not known (the add-on that draws it is not loaded)")
    return spec


def spec_of(entity: Entity) -> EntitySpec:
    return entity_spec(entity.type)


def end_direction(entity: Entity, role: str) -> tuple[float, float] | None:
    """The unit direction leaving a curve at its end ``role``, away from the
    curve: the tangent a line started on that end continues along (9.3),
    from the spec's ``Geom2d`` curve, so every registered type with ends
    gives it (an arc, a spline, an exploded letter's B-spline). None for a
    role that ends nothing (a centre, a closed curve, a point)."""
    spec = spec_of(entity)
    if spec.curve2d is None or role not in spec.end_roles_of(entity):
        return None
    from OCP.gp import gp_Pnt2d, gp_Vec2d

    curve = spec.curve2d(entity)
    at = entity.points()[role]
    best = None
    for u, sign in ((curve.FirstParameter(), -1.0), (curve.LastParameter(), 1.0)):  # leaving the first end runs against the curve
        p, v = gp_Pnt2d(), gp_Vec2d()
        curve.D1(u, p, v)
        gap = math.dist((p.X(), p.Y()), at)
        if best is None or gap < best[0]:
            best = (gap, sign * v.X(), sign * v.Y())
    _gap, dx, dy = best
    length = math.hypot(dx, dy)
    return (dx / length, dy / length) if length > 1e-12 else None


def known_types() -> list[str]:
    from jjcad.core.registry import registry

    return list(dict.fromkeys([*BUILTIN, *(s.type for s in registry.sketch_entities())]))
