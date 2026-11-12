"""The constraint tools' rules (reference 9.1, 9.2, 14.10, 14.11; no Qt).

A ``ConstraintSpec`` says what a constraint tool accepts at each pick,
how a selection is turned into the constraint's references
(``resolve``), and how the geometry is moved *before* the solve so the
result is the one Fusion gives (``prepare``): Equal copies the **first**
pick's size onto the second, Coincident and Concentric move the second
pick onto the first, Midpoint moves the point to the middle. The solver
then has nothing to split between the two.

Pick kinds: ``point`` (an endpoint, a centre or a point entity), ``line``,
``circle``, ``arc``; ``curve`` means line, circle or arc. Horizontal/Vertical
is one tool: a line or two points, the nearer axis decides (14.10).

The built-in specs are registered through the plugin API
(``register_sketch_constraint``, API 1.7) like any add-on's.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field

from jjcad.core.sketch.entity_types import spec_of
from jjcad.core.sketch.model import Arc, BSpline, Circle, Line, Point, Sketch, SketchError, Spline

CURVE = ("line", "circle", "arc")
ROUND = ("circle", "arc")


def kind_of(sketch: Sketch, item: str) -> str | None:
    """``point``, ``line``, ``circle``, ``arc``; None for a constraint ID or an unknown item."""
    if item in sketch.constraints:
        return None
    if "." in item or sketch.is_origin(item):  # the sketch origin is a point every sketch has (P20)
        return "point" if sketch.is_point_ref(item) else None
    entity = sketch.entities.get(item)
    if entity is None:
        return None
    return "point" if isinstance(entity, Point) else entity.type


@dataclass(frozen=True)
class ConstraintSpec:
    type: str  # the constraint type written to the sketch (``symmetric``, ``horizontal``...)
    label: str  # the tool's label ("Horizontal/Vertical")
    icon: str
    badge: str  # the badge pictogram name (chunk 2 item 7), "" for none
    steps: tuple[tuple[str, ...], ...]  # accepted kinds per pick
    tooltip: str = ""
    # ``validate(sketch, items) -> list[str] | None``: the references to write, or None when
    # the items are not a valid selection for this constraint
    validate: Callable[[Sketch, list[str]], list[str] | None] | None = None
    # ``prepare(sketch, refs)`` moves the geometry so the solve lands where Fusion's would
    prepare: Callable[[Sketch, list[str]], None] | None = None
    # ``resolve_type(sketch, refs) -> str``: the type to write (Horizontal/Vertical picks the axis)
    resolve_type: Callable[[Sketch, list[str]], str] | None = None
    repeats_with_first: bool = False  # 2+ picks: every further pick pairs with the first (Equal, Concentric, Collinear)
    min_picks: int = 0  # 0: every step is needed; Horizontal/Vertical applies after one line
    owner: str = ""
    # ``explain(sketch, items) -> str``: why a full set of picks is refused, in plain English (default: the kinds)
    explain: Callable[[Sketch, list[str]], str] | None = None

    @property
    def picks(self) -> int:
        return len(self.steps)

    @property
    def fewest(self) -> int:
        return self.min_picks or self.picks

    def accepts(self, step: int, kind: str | None) -> bool:
        if kind is None or step >= len(self.steps):
            return False
        return kind in self.steps[step]

    def refs_for(self, sketch: Sketch, items: list[str]) -> list[str] | None:
        """The constraint's references for a full set of picks, or None when invalid."""
        if not (self.fewest <= len(items) <= self.picks):
            return None
        for step, item in enumerate(items):
            if not self.accepts(step, kind_of(sketch, item)):
                return None
        if len(set(items)) != len(items):
            return None
        if self.validate is not None:
            return self.validate(sketch, items)
        return list(items)


# -- helpers ---------------------------------------------------------------------------------


def _ends(sketch: Sketch, line_id: str) -> tuple[tuple[float, float], tuple[float, float]]:
    line = sketch.entities[line_id]
    return line.start, line.end


def nearer_axis(sketch: Sketch, refs: list[str]) -> str:
    """``horizontal`` or ``vertical`` for a line or a pair of points, whichever is nearer (14.10)."""
    if len(refs) == 1:
        (x0, y0), (x1, y1) = _ends(sketch, refs[0])
    else:
        (x0, y0), (x1, y1) = sketch.point(refs[0]), sketch.point(refs[1])
    return "horizontal" if abs(x1 - x0) >= abs(y1 - y0) else "vertical"


def _entity_of_pick(sketch: Sketch, item: str) -> str:
    return sketch.entity_of(item)


def _same_entity(sketch: Sketch, a: str, b: str) -> bool:
    return _entity_of_pick(sketch, a) == _entity_of_pick(sketch, b)


def validate_horizontal_vertical(sketch: Sketch, items: list[str]) -> list[str] | None:
    """One line, or two points of different entities (14.10)."""
    if len(items) == 1:
        return list(items) if kind_of(sketch, items[0]) == "line" else None
    if all(kind_of(sketch, i) == "point" for i in items) and not _same_entity(sketch, *items):
        return list(items)
    return None


def _own_ends_can_join(sketch: Sketch, a: str, b: str) -> bool:
    """Whether ``a`` and ``b`` are the two ends of one spline that can meet without the curve collapsing (chunk 6b
    item F17): a fit-point spline or a control-point curve of four poles or more.
    Autodesk's API, ``SketchFittedSpline.isClosed``: "the start and end points of an open curve are merged" leaves it
    "physically closed but ... not periodic". A line, an arc or an elliptical arc would have no length left."""
    if kind_of(sketch, a) != "point" or kind_of(sketch, b) != "point" or a == b:
        return False
    entity = sketch.entities[_entity_of_pick(sketch, a)]
    if not isinstance(entity, (Spline, BSpline)):
        return False
    # Three poles joined end to end are a line run out and back, which bounds nothing (measured 2026-11-12: no
    # region); a spline of three clicks is one such span, of two it is a line. Four poles or more keep a loop.
    enough = len(entity.poles) >= 4
    ends = {f"{entity.id}.{role}" for role in spec_of(entity).end_roles_of(entity)}
    return enough and {a, b} == ends


def validate_coincident(sketch: Sketch, items: list[str]) -> list[str] | None:
    a, b = items
    ka, kb = kind_of(sketch, a), kind_of(sketch, b)
    if ka != "point" and kb != "point":
        return None
    if ka != "point":
        a, b = b, a
    if _same_entity(sketch, a, b) and not _own_ends_can_join(sketch, a, b):
        return None  # a line's end onto its own line, or two points of one entity
    if sketch.is_origin(b):
        a, b = b, a  # the other point goes onto the sketch origin, which does not move (P20)
    return [a, b]


def validate_fix(sketch: Sketch, items: list[str]) -> list[str] | None:
    return None if sketch.is_origin(items[0]) else list(items)


def explain_fix(sketch: Sketch, items: list[str]) -> str:
    return "The sketch origin is fixed already; it cannot be fixed or unfixed" if sketch.is_origin(items[0]) else ""


def validate_distinct(sketch: Sketch, items: list[str]) -> list[str] | None:
    return None if any(_same_entity(sketch, a, b) for a, b in zip(items, items[1:])) else list(items)


def validate_midpoint(sketch: Sketch, items: list[str]) -> list[str] | None:
    """A point and a line or an arc (9.2; an arc since chunk 6b item N19)."""
    a, b = items
    if kind_of(sketch, a) != "point":
        a, b = b, a
    if kind_of(sketch, a) != "point" or kind_of(sketch, b) not in ("line", "arc") or _same_entity(sketch, a, b):
        return None
    return [a, b]


def validate_equal(sketch: Sketch, items: list[str]) -> list[str] | None:
    ka, kb = kind_of(sketch, items[0]), kind_of(sketch, items[1])
    if items[0] == items[1]:
        return None
    if ka == "line" and kb == "line":
        return list(items)
    if ka in ROUND and kb in ROUND:
        return list(items)
    return None


def validate_symmetric(sketch: Sketch, items: list[str]) -> list[str] | None:
    a, b, axis = items
    ka, kb, kaxis = kind_of(sketch, a), kind_of(sketch, b), kind_of(sketch, axis)
    if kaxis not in ("line", "point"):
        return None
    if _same_entity(sketch, a, b):
        return None
    if ka == kb == "point":
        return list(items)
    if ka == kb == "line" and _entity_of_pick(sketch, axis) not in (a, b):
        return list(items)
    if ka in ROUND and kb in ROUND and ka == kb:
        return list(items)
    return None


def validate_tangent(sketch: Sketch, items: list[str]) -> list[str] | None:
    ka, kb = kind_of(sketch, items[0]), kind_of(sketch, items[1])
    if items[0] == items[1] or (ka == "line" and kb == "line"):
        return None  # two lines cannot be tangent; Collinear is the tool for that
    return list(items)


def spline_end_joined(sketch: Sketch, spline_id: str, other: str) -> str | None:
    """The end of an open spline (``<id>.p0`` or its last fit point) joined
    to an end of ``other`` by a coincident or lying on it; None otherwise."""
    spline = sketch.entities[spline_id]
    if spline.closed:
        return None
    ends = [f"{spline_id}.p0", f"{spline_id}.p{len(spline.fit) - 1}"]
    others = [r for r in sketch.point_refs() if sketch.entity_of(r) == other and not r.endswith(".center")]
    for constraint in sketch.constraints.values():
        if constraint.type == "coincident":
            refs = set(constraint.refs)
            for end in ends:
                if end in refs and (refs & set(others) or other in refs):
                    return end
    for end in ends:
        if any(math.dist(sketch.point(end), sketch.point(r)) < 1e-6 for r in others):
            return end
    return None


def _spline_and_other(sketch: Sketch, items: list[str]) -> tuple[str, str] | None:
    kinds = [kind_of(sketch, i) for i in items]
    if sorted(kinds) not in (["line", "spline"], ["arc", "spline"]):
        return None
    return (items[0], items[1]) if kinds[0] == "spline" else (items[1], items[0])


def validate_curvature(sketch: Sketch, items: list[str]) -> list[str] | None:
    pair = _spline_and_other(sketch, items)
    if pair is None or spline_end_joined(sketch, *pair) is None:
        return None
    return list(pair)


def explain_curvature(sketch: Sketch, items: list[str]) -> str:
    pair = _spline_and_other(sketch, items)
    if pair is None:
        return "Curvature joins a spline to a line or an arc; pick a spline and a line or an arc"
    if sketch.entities[pair[0]].closed:
        return "A closed spline has no end for Curvature; pick an open spline"
    return "Curvature joins the spline's end to the end of the line or arc; join them at a point first"


def prepare_curvature(sketch: Sketch, refs: list[str]) -> None:
    """Curvature holds the tangency too (G2 includes G1), so a Tangent
    between the same two curves goes (departure 30)."""
    for cid, constraint in list(sketch.constraints.items()):
        if constraint.type == "tangent" and set(constraint.refs) == set(refs):
            sketch.remove_constraint(cid)


def prepare_coincident(sketch: Sketch, refs: list[str]) -> None:
    """Move the second pick onto the first: a point onto a point, or project it onto the curve."""
    a, b = refs
    if sketch.is_point_ref(b) or sketch.entities.get(b, None) is not None and isinstance(sketch.entities[b], Point):
        x, y = sketch.point(a)
        sketch.set_point(b, x, y)
        return
    if sketch.is_origin(a):
        return  # the sketch origin does not move: the solve brings the curve to it
    curve = sketch.entities[b]
    px, py = sketch.point(a)
    if isinstance(curve, Line):
        (x0, y0), (x1, y1) = curve.start, curve.end
        dx, dy = x1 - x0, y1 - y0
        length2 = dx * dx + dy * dy
        if length2 > 0:
            t = ((px - x0) * dx + (py - y0) * dy) / length2
            sketch.set_point(a, x0 + t * dx, y0 + t * dy)
    elif isinstance(curve, (Circle, Arc)):
        cx, cy = curve.center
        d = math.hypot(px - cx, py - cy)
        if d > 0:
            sketch.set_point(a, cx + (px - cx) / d * curve.radius, cy + (py - cy) / d * curve.radius)


def prepare_concentric(sketch: Sketch, refs: list[str]) -> None:
    x, y = sketch.point(f"{refs[0]}.center")
    sketch.set_point(f"{refs[1]}.center", x, y)


def prepare_midpoint(sketch: Sketch, refs: list[str]) -> None:
    point, line_id = refs
    curve = sketch.entities[line_id]
    if isinstance(curve, Arc):  # half way round its sweep (``snaps.arc_middle``, the solver's angle)
        # The Midpoint holds the point on the arc, so a point-on-curve coincident between them goes, as Curvature takes a
        # Tangent's place (N19's review, major 2: the arc form's point-on-arc equation is a tag of its own, which the
        # diagnosis named redundant, so the Midpoint was refused as already satisfied).
        for cid, constraint in list(sketch.constraints.items()):
            if constraint.type == "coincident" and set(constraint.refs) == {point, line_id}:
                sketch.remove_constraint(cid)
        middle = (curve.start_angle + curve.end_angle) / 2
        mx, my = curve.center[0] + curve.radius * math.cos(middle), curve.center[1] + curve.radius * math.sin(middle)
        if sketch.is_origin(point):  # the origin does not move: the arc is shifted onto it
            curve.set_geometry((curve.center[0] - mx, curve.center[1] - my), curve.radius, curve.start_angle, curve.end_angle)
            return
        sketch.set_point(point, mx, my)
        return
    (x0, y0), (x1, y1) = _ends(sketch, line_id)
    if sketch.is_origin(point):  # the origin does not move: the line is shifted onto it
        dx, dy = -(x0 + x1) / 2, -(y0 + y1) / 2
        sketch.set_point(f"{line_id}.start", x0 + dx, y0 + dy)
        sketch.set_point(f"{line_id}.end", x1 + dx, y1 + dy)
        return
    sketch.set_point(point, (x0 + x1) / 2, (y0 + y1) / 2)


def prepare_equal(sketch: Sketch, refs: list[str]) -> None:
    """The second takes the first's size (14.11): a line keeps its start and direction."""
    first, second = sketch.entities[refs[0]], sketch.entities[refs[1]]
    if isinstance(first, Line) and isinstance(second, Line):
        length = math.dist(first.start, first.end)
        (x0, y0), (x1, y1) = second.start, second.end
        current = math.hypot(x1 - x0, y1 - y0)
        if current > 0 and length > 0:
            second.end = (x0 + (x1 - x0) / current * length, y0 + (y1 - y0) / current * length)
    elif isinstance(first, (Circle, Arc)) and isinstance(second, (Circle, Arc)):
        if isinstance(second, Arc):
            second.set_geometry(second.center, first.radius, second.start_angle, second.end_angle)
        else:
            second.radius = first.radius


BUILTIN_SPECS: tuple[ConstraintSpec, ...] = (
    ConstraintSpec("horizontal_vertical", "Horizontal/Vertical", "constraint-hv", "hv", (("line", "point"), ("point",)),
                   "Make a line, or two points, horizontal or vertical, whichever is nearer",
                   validate=validate_horizontal_vertical, resolve_type=nearer_axis, min_picks=1),
    ConstraintSpec("coincident", "Coincident", "constraint-coincident", "coincident", (("point", *CURVE), ("point", *CURVE)),
                   "Join two points, or put a point on a curve", validate=validate_coincident, prepare=prepare_coincident),
    ConstraintSpec("tangent", "Tangent", "constraint-tangent", "tangent", (CURVE, CURVE),
                   "Make a curve tangent to a line or another curve", validate=validate_tangent),
    ConstraintSpec("equal", "Equal", "constraint-equal", "equal", (CURVE, CURVE),
                   "Give the second entity the first one's length or radius", validate=validate_equal, prepare=prepare_equal, repeats_with_first=True),
    ConstraintSpec("parallel", "Parallel", "constraint-parallel", "parallel", (("line",), ("line",)),
                   "Make two lines parallel", validate=validate_distinct),
    ConstraintSpec("perpendicular", "Perpendicular", "constraint-perpendicular", "perpendicular", (("line",), ("line",)),
                   "Make two lines perpendicular", validate=validate_distinct),
    ConstraintSpec("fix", "Fix/UnFix", "sketch-locked", "", (("point", *CURVE),),
                   "Pin a point or a curve where it is; the same tool on fixed geometry unpins it", validate=validate_fix, explain=explain_fix),
    ConstraintSpec("midpoint", "Midpoint", "constraint-midpoint", "midpoint", (("point", "line", "arc"), ("point", "line", "arc")),
                   "Put a point at the middle of a line or an arc", validate=validate_midpoint, prepare=prepare_midpoint),
    ConstraintSpec("concentric", "Concentric", "constraint-concentric", "concentric", (ROUND, ROUND),
                   "Give two circles or arcs one centre", validate=validate_distinct, prepare=prepare_concentric, repeats_with_first=True),
    ConstraintSpec("collinear", "Collinear", "constraint-collinear", "collinear", (("line",), ("line",)),
                   "Put two lines in one line", validate=validate_distinct, repeats_with_first=True),
    ConstraintSpec("curvature", "Curvature", "constraint-curvature", "curvature", (("spline", "line", "arc"), ("spline", "line", "arc")),
                   "Make a spline's end continue a line or an arc smoothly (curvature, G2); they must meet end to end",
                   validate=validate_curvature, prepare=prepare_curvature, explain=explain_curvature),
    ConstraintSpec("symmetric", "Symmetry", "constraint-symmetric", "symmetric", (("point", "line", *ROUND), ("point", "line", *ROUND), ("line", "point")),
                   "Mirror two entities about a line or a point: pick both, then the axis", validate=validate_symmetric),
)


def spec_by_type(type_name: str) -> ConstraintSpec:
    for spec in BUILTIN_SPECS:
        if spec.type == type_name:
            return spec
    raise SketchError(f"There is no constraint tool called {type_name}")


def horizontal_vertical_names(type_name: str) -> str:
    return {"horizontal": "Horizontal", "vertical": "Vertical"}.get(type_name, type_name.capitalize())
