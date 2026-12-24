"""The sketch Move/Copy: the model operation (Phase 2 chunk 5 item 9; reference 6.7, 14.14; U40, U64, U65; P20;
departure 41; decisions 39 and 40; no Qt).

``move_entities`` rewrites every selected entity as its image under a rigid move (``core.sketch.transform``: a
translation, a turn about a pivot, or both), keeping its ID, and then settles the rest of the sketch by the move
type (Fusion's five, 6.7):

- **Translate**, **Point to Point** (the shift between two picked points) and **Point to Position** (the shift
  that puts a picked point at typed coordinates) honour the constraints (6.7, 14.14): the moved selection is held
  in the solver and the rest solved (``relocate.settle`` with ``drop`` False); when that solve fails the selection
  moves whole as far along the move as its constraints allow (the furthest share of it the held solve still meets,
  found by halving), or not at all with a plain refusal, never stretched or turned and nothing dropped (X15: a
  plain solve from the moved places, a drag's fallback, turned and stretched a line whose start a dimension held);
  each offset partner of the selection goes with it before the solve (``relocate.follow_offsets``);
- **Free Move** (a shift and a turn about the pivot together, from the manipulator) honours the constraints the
  same way when it has no turn (X and Y only); with a turn it drops the constraints that forbid the turn and keeps
  those among the selection, as Rotate does, the dropped ones named (decision 40, U65: Jeff Strater of Autodesk,
  "Rotate is the outlier", Translate and drag are constrained; he does not name Free Move);
- **Rotate** (a turn about the pivot: any point, the sketch origin included, P20; the selection's centre when
  none is picked) drops the constraints that would forbid it and keeps those among the selection (6.7, 14.14;
  spike I's method in ``relocate.settle`` with ``drop`` True), the dropped ones named for the status bar
  (departure 41, U40).

A Fix among the selection is kept and the fixed entity goes with the selection, holding its new place (decision
39, U64): the solver's Fix pins the coordinates as they are when the backend is built. A Fix on an entity outside
the selection belongs to the rest and follows the drop rules. A reference to the sketch origin is a link to the
rest.

**Create Copy** leaves the originals where they are and makes the moved copies with new IDs: the constraints
among the selection are copied onto the copies (a joint without its badge as the original has it; a Fix too,
decision 39; an offset link or a pattern only when everything it names, its direction line or centre included,
is among the selection), the plain-number dimensions among the selection are copied with new d-numbers (the
document's allocator, as ``add_offset_dimension`` takes one), and the links to the rest are not; a dimension
driven by an expression is left on the original only and named. A move that moves nothing (no distance and no
angle, two picks at one place) is refused in plain English.

A pattern copy selected without its seed is refused for every move type, pointing to the seed: the pattern drives
its copies from the seed (decision 18), as Scale refuses it (decision 79); with Create Copy on it goes ahead, the
copy made being free geometry outside the pattern (decision 89, U77).
"""

from __future__ import annotations

import copy
import math
from typing import Any, Callable, NamedTuple

from jjcad.core.errors import carry, said
from jjcad.core.sketch.describe import describe_entities
from jjcad.core.sketch.model import Entity, Sketch, SketchError
from jjcad.core.sketch.relocate import fits, follow_joints, follow_offsets, holding, kept_pieces, links_off_their_side, seat_dragged, settle
from jjcad.core.sketch.scale import plain_number
from jjcad.core.sketch.transform import TRANSFORMABLE, Similarity, mapped_role, rotation_about, transformed, translation

MOVABLE = TRANSFORMABLE
MOVE_TYPES = ("free", "translate", "rotate", "point_to_point", "point_to_position")
MOVE_LABELS = {"free": "Free Move", "translate": "Translate", "rotate": "Rotate", "point_to_point": "Point to Point", "point_to_position": "Point to Position"}
COMPOSITE_TYPES = ("offset", "pattern")
PARAM_REFS = (("direction1", "line"), ("direction2", "line"), ("center",))  # where a composite's params name geometry
TINY = 1e-9
HELD_STEPS = 20  # a move held short: halvings of the move to find how far the selection may go whole (X15)
HELD_LEAST = 1e-4  # mm: less than this is no move (the held solve's tolerance lets a hair through, RESIDUAL)


class MoveSpec(NamedTuple):
    """What the Move/Copy dialog holds: the move type and the values it uses."""

    move_type: str = "free"
    dx: float = 0.0  # Free Move and Translate: the shift, sketch millimetres
    dy: float = 0.0
    angle: float = 0.0  # Free Move and Rotate: the turn about the pivot, radians counter-clockwise
    pivot_ref: str | None = None  # the point turned about (any point reference, the origin included); None: the selection's centre
    from_ref: str | None = None  # Point to Point and Point to Position: the point that moves
    to_ref: str | None = None  # Point to Point: the point it moves onto
    position: tuple[float, float] | None = None  # Point to Position: where it moves to, sketch millimetres
    copy: bool = False  # Create Copy


class MoveResult(NamedTuple):
    moved: list[str]  # the entities rewritten in place, or (Create Copy) the copies made
    copies: dict[str, str]  # original ID -> its copy's ID (Create Copy only)
    copied: list[str]  # the constraints and dimensions made on the copies (Create Copy only)
    skipped: list[str]  # the expression-driven dimensions among the selection left on the originals (Create Copy only)
    removed: list[str]  # the links to the rest Rotate dropped, with what went with them (departure 41)
    slid: bool  # a translation the constraints held short: the selection went as far as they allow
    shift: tuple[float, float]  # how far the selection's centre moved


def objects_of(sketch: Sketch, ids) -> list[str]:
    """The entities among ``ids`` that can be moved, in order."""
    return [i for i in dict.fromkeys(ids) if i in sketch.entities and sketch.entities[i].type in MOVABLE]


def centre_of(sketch: Sketch, ids) -> tuple[float, float]:
    """The default pivot and the manipulator's seat: the centre of the box round the selection's points."""
    points = [p for eid in objects_of(sketch, ids) for p in sketch.entities[eid].points().values()]
    if not points:
        raise SketchError("Select the objects to move")
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)


def pivot_of(sketch: Sketch, ids, spec: MoveSpec) -> tuple[float, float]:
    return sketch.point(spec.pivot_ref) if spec.pivot_ref else centre_of(sketch, ids)


def similarity(sketch: Sketch, ids, spec: MoveSpec) -> Similarity:
    """The rigid map the spec describes (``refusal`` must be empty first)."""
    kind = spec.move_type
    if kind == "translate":
        return translation(spec.dx, spec.dy)
    if kind == "rotate":
        return rotation_about(pivot_of(sketch, ids, spec), spec.angle)
    if kind == "free":
        turn = rotation_about(pivot_of(sketch, ids, spec), spec.angle)
        return turn._replace(shift=(turn.shift[0] + float(spec.dx), turn.shift[1] + float(spec.dy)))
    start = sketch.point(spec.from_ref)
    target = sketch.point(spec.to_ref) if kind == "point_to_point" else (float(spec.position[0]), float(spec.position[1]))
    return translation(target[0] - start[0], target[1] - start[1])


def _point_words(what: str) -> str:
    return f"{what} must be a point: an end, a centre, a sketch point or the sketch origin"


def refusal(sketch: Sketch, ids, spec: MoveSpec) -> str:
    """Why the move cannot be made ("" when it can): an entity that cannot be moved, nothing selected, a pattern copy
    without its seed unless copied (U77), an unknown move type, a pivot or a pick that is not a point, a missing pick
    or position, or a move that moves nothing."""
    from jjcad.core.sketch.describe import describe_entities
    from jjcad.core.sketch.pattern import pattern_copies, seed_of

    objects = objects_of(sketch, ids)
    unknown = [i for i in dict.fromkeys(ids) if i in sketch.entities and i not in objects]
    if unknown:
        return said(f"A {sketch.entities[unknown[0]].type} cannot be moved", "sketch.pick.invalid")
    if not objects:
        return said("Select the objects to move", "sketch.pick.invalid")
    copies = pattern_copies(sketch)
    lone = [i for i in objects if i in copies and seed_of(sketch.constraints[copies[i]], i) not in objects]
    if lone and not spec.copy:  # decision 89 (U77): the pattern drives its copies from the seed; Create Copy makes a free copy
        noun = describe_entities(sketch, lone[:1], objects)
        return said(f"{noun[0].upper()}{noun[1:]} is a pattern copy, driven by its seed: move the seed to move every copy", "sketch.pattern.copy")
    kind = spec.move_type
    if kind not in MOVE_TYPES:
        return said(f"There is no move type called {kind!r}", "sketch.move.invalid")
    if kind in ("free", "rotate") and spec.pivot_ref and not sketch.is_point_ref(spec.pivot_ref):
        return said(_point_words("The pivot"), "sketch.pick.invalid")
    if kind in ("point_to_point", "point_to_position"):
        if not spec.from_ref:
            return said("Pick the point to move", "sketch.pick.invalid")
        if not sketch.is_point_ref(spec.from_ref):
            return said(_point_words("The point to move"), "sketch.pick.invalid")
        if kind == "point_to_point":
            if not spec.to_ref:
                return said("Pick the point to move it onto", "sketch.pick.invalid")
            if not sketch.is_point_ref(spec.to_ref):
                return said(_point_words("The point to move onto"), "sketch.pick.invalid")
        elif spec.position is None:
            return said("Type the X and Y position to move the point to", "sketch.move.invalid")
    sim = similarity(sketch, objects, spec)
    if abs(sim.shift[0]) < TINY and abs(sim.shift[1]) < TINY and abs(sim.turn) < TINY:
        if kind == "rotate":
            return said("Nothing to rotate: type an angle or drag the ring", "sketch.move.invalid")
        if kind == "point_to_point":
            return said("The two points are at the same place; nothing to move", "sketch.move.invalid")
        if kind == "point_to_position":
            return said("The point is already at that position; nothing to move", "sketch.move.invalid")
        return said("Nothing to move: type a distance or an angle, or drag the manipulator", "sketch.move.invalid")
    return ""


def preview_entities(sketch: Sketch, ids, spec: MoveSpec) -> list[Entity]:
    """The moved images, free-standing, for the preview; [] when the move cannot be made."""
    if refusal(sketch, ids, spec):
        return []
    sim = similarity(sketch, ids, spec)
    return [transformed(sketch.entities[i], sim, f"?{k}") for k, i in enumerate(objects_of(sketch, ids))]


def _inside(sketch: Sketch, ref: str, inside: set[str], copied: dict[str, str]) -> bool:
    """Whether a reference belongs to the selection: an entity or one of its points among it, or a constraint
    already copied; the origin and the axes are the rest."""
    if sketch.is_origin(ref) or sketch.is_axis(ref):
        return False
    if ref in sketch.constraints:
        return ref in copied
    return sketch.entity_of(ref) in inside


def _param_refs(params: dict[str, Any]) -> list[tuple[tuple[str, ...], str]]:
    """The geometry a composite's params name, as (key path, ref)."""
    out = []
    for path in PARAM_REFS:
        node: Any = params
        for key in path:
            node = node.get(key) if isinstance(node, dict) else None
        if isinstance(node, str) and node:
            out.append((path, node))
    return out


def _with_params(params: dict[str, Any], path: tuple[str, ...], value: str) -> dict[str, Any]:
    out = dict(params)
    if len(path) == 1:
        out[path[0]] = value
    else:
        out[path[0]] = {**out[path[0]], path[1]: value}
    return out


def _copy(sketch: Sketch, objects: list[str], sim: Similarity, allocate: Callable[[], str] | None) -> MoveResult:
    """Create Copy: the copies at the moved places with the constraints and plain-number dimensions among the
    selection copied onto them; the links to the rest not."""
    copies: dict[str, str] = {}
    for eid in objects:
        entity = sketch.entities[eid]
        copy = transformed(entity, sim, sketch.new_id(entity.type))
        sketch.entities[copy.id] = copy
        copies[eid] = copy.id
    inside = set(objects)
    copied_constraints: dict[str, str] = {}

    def image(ref: str) -> str:
        if ref in copied_constraints:
            return copied_constraints[ref]
        eid, sep, role = ref.partition(".")
        return f"{copies[eid]}.{mapped_role(sketch.entities[eid], role, sim)}" if sep else copies[eid]

    made: list[str] = []
    for constraint in list(sketch.constraints.values()):
        if not all(_inside(sketch, r, inside, copied_constraints) for r in constraint.refs):
            continue
        params = dict(constraint.params)
        if constraint.type in COMPOSITE_TYPES:
            named = _param_refs(params)
            if not all(_inside(sketch, r, inside, copied_constraints) for _path, r in named):
                continue  # a pattern about the origin or along an outside line is tied to the rest
            for path, r in named:
                params = _with_params(params, path, image(r))
        new = sketch.add_constraint(constraint.type, [image(r) for r in constraint.refs], badge=constraint.badge, params=params)
        copied_constraints[constraint.id] = new.id
        made.append(new.id)
    skipped: list[str] = []
    for dimension in list(sketch.dimensions.values()):
        if not all(_inside(sketch, r, inside, copied_constraints) for r in dimension.refs):
            continue
        if not dimension.driven and dimension.expr and plain_number(dimension.expr) is None:
            skipped.append(dimension.id)  # driven by an expression: the copy would share or break it; left on the original
            continue
        new = sketch.add_dimension(dimension.type, [image(r) for r in dimension.refs], dimension.value, driven=dimension.driven, expr=dimension.expr,
                                   dimension_id=allocate() if allocate is not None else None, comment=dimension.comment, quadrant=dimension.quadrant,
                                   diametral=dimension.diametral)
        new.text_offset = tuple(dimension.text_offset)
        made.append(new.id)
    return MoveResult(list(copies.values()), copies, made, skipped, [], False, sim.shift)


def move_entities(sketch: Sketch, ids, spec: MoveSpec, allocate: Callable[[], str] | None = None) -> MoveResult:
    """Move (or copy) the entities ``ids`` as ``spec`` says, in place, then settle the rest (6.7, 14.14)."""
    why = refusal(sketch, ids, spec)
    if why:
        raise carry(SketchError(why), why)
    objects = objects_of(sketch, ids)
    sim = similarity(sketch, objects, spec)
    if spec.copy:
        return _copy(sketch, objects, sim, allocate)
    with kept_pieces(sketch):
        return _relocated(sketch, objects, spec, sim)


def _relocated(sketch: Sketch, objects: list[str], spec: MoveSpec, sim: Similarity) -> MoveResult:
    """``move_entities`` past its copy: the selection moved and the rest settled, every split of the sketch kept for it
    (``relocate.kept_pieces``)."""
    before = centre_of(sketch, objects)
    # only the pieces holding the selection change (item E14d): each share puts back their entities alone (every one of
    # the sketch's was copied back at each share, 6.5 s beside an 8,000-segment import; item-check's row 9, S247)
    start = {eid: copy.deepcopy(e) for eid, e in holding(sketch, objects).entities.items()}
    off_side = links_off_their_side(sketch)  # already so: the move answers only for what it changes

    def place(step: Similarity, joined: bool = False) -> dict[str, Entity]:
        """The selection and its offset partners where ``step`` takes them (X15), with ``joined`` what they are joined to, then the copies of what they drag along (S166)."""
        for eid, entity in start.items():
            sketch.entities[eid] = copy.deepcopy(entity)
        for eid in objects:
            sketch.entities[eid] = transformed(sketch.entities[eid], step, eid)
        followed = follow_offsets(sketch, objects, step)
        moved = [*objects, *followed]
        if joined:
            follow_joints(sketch, moved, step)
        if abs(step.turn) < TINY:
            seat_dragged(sketch, objects, moved, start)
        return followed

    followed = place(sim)
    if spec.move_type == "rotate" or (spec.move_type == "free" and abs(sim.turn) >= TINY):  # a Free Move with a turn drops as Rotate does (decision 40, U65)
        settled = settle(sketch, objects, drop=True, what="rotation" if spec.move_type == "rotate" else "move", followed=followed)
        after = centre_of(sketch, objects)
        return MoveResult(objects, {}, [], [], settled.dropped, False, (after[0] - before[0], after[1] - before[1]))

    def landed() -> bool:  # every constraint met, and no offset copy put off its side, which a solve cannot say (S35)
        return settle(sketch, objects, drop=False, what="move").status == "ok" and links_off_their_side(sketch) <= off_side

    slid = not landed()
    if slid:  # from where it stood the rest may not reach: a second start, what is joined moved along (S166)
        place(sim, joined=True)
        slid = not landed()
    if slid:  # held short: the selection moves whole as far along the move as its constraints allow, or not at all (X15)
        lo, hi, along = 0.0, 1.0, False
        for _ in range(HELD_STEPS):
            # no share up to the least move can be taken (it is refused below), so none is tried: under RESIDUAL a
            # crossing link reads met, and the piece's held solve of a fixed outline's whole offset copy failed there in
            # PlaneGCS's DogLeg, 3.6 s at 80 segments on the window's thread, more than 900 s at 500 (S248 (5), S249)
            if math.hypot(*sim.shift) * hi <= HELD_LEAST:
                break
            mid = (lo + hi) / 2
            step = translation(sim.shift[0] * mid, sim.shift[1] * mid)
            for joined in (False, True):  # each share from either start, as the whole move was
                place(step, joined)
                if fits(sketch, objects, off_side):
                    lo, along = mid, joined
                    break
            else:
                hi = mid
        place(translation(sim.shift[0] * lo, sim.shift[1] * lo), along)
        if math.hypot(*sim.shift) * lo <= HELD_LEAST or not landed():
            for eid, entity in start.items():
                sketch.entities[eid] = entity
            what = describe_entities(sketch, objects, objects) if len(objects) == 1 else f"{len(objects)} objects"
            held = "its constraints hold it where it is" if len(objects) == 1 else "their constraints hold them where they are"
            raise SketchError(f"{what[0].upper()}{what[1:]} cannot move that way: {held}")
    after = centre_of(sketch, objects)
    return MoveResult(objects, {}, [], [], [], slid, (after[0] - before[0], after[1] - before[1]))


def degrees_text(angle: float) -> str:
    """An angle in radians as degrees for a message, three decimals at most."""
    from jjcad.core.expressions import number_text

    value = round(math.degrees(angle), 3)
    return number_text(value if value != 0 else 0.0)


__all__ = ["COMPOSITE_TYPES", "MOVABLE", "MOVE_LABELS", "MOVE_TYPES", "MoveResult", "MoveSpec", "centre_of", "degrees_text", "move_entities",
           "objects_of", "pivot_of", "preview_entities", "refusal", "similarity"]
