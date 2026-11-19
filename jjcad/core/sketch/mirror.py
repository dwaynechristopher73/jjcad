"""The sketch Mirror: the model operation (Phase 2 chunk 5 item 6; reference 7, 9.2, 14.13; U36, U37; decision 1
of 2026-10-24; no Qt).

``mirror_entities`` adds the mirror image of every object about a straight line (a normal or construction line;
any other curve is refused, reference 7: "pick a straight line ... curves rejected") and ties each pair by one
``symmetric`` constraint about the line, drawn as Symmetry's badges (9.2: a bracket pair beside each mirrored
entity and one on the axis). The copy is exact (``core.sketch.transform``): a line, a point, a circle, an arc
(its ends swap: it stays counter-clockwise), an ellipse, an elliptical arc, a fit-point spline by its fit points
and poles (reference 7: "fit-point splines mirror best as points + handles"), a B-spline by its poles, a text as
a text with Flip H (U37).

The solver's forms (``planegcs_backend._c_symmetric``): points, lines and circles as chunk 2's; two arcs by their
centres, one end pair and a shared sweep (decision 1, clean at a half-turn); an ellipse by its centre, its focus
and an equal minor radius; an elliptical arc by its centre, its focus, one end pair and a shared sweep of its
parameter; a spline or a B-spline pole for pole; a text by its frame's corners. So the copies add no degrees of
freedom of their own, and dragging an original moves its mirror.

The objects' own joints (point-to-point coincidents between two of them) are copied as the copies' joints,
without badges (14.9), so the copy is a joined chain with no hollow free ends; the solver clears a copy's joint
while the Symmetry constraints imply it (``_clear_mirrored_joints``). No other constraint or dimension is copied:
the symmetry holds the copy whole. Deleting a copy removes its own Symmetry only (U36).
"""

from __future__ import annotations

from typing import NamedTuple

from jjcad.core.errors import carry, said
from jjcad.core.sketch.model import Entity, Line, Sketch, SketchError
from jjcad.core.sketch.transform import TRANSFORMABLE, Similarity, mapped_role, mirror_about, transformed

MIRRORABLE = TRANSFORMABLE
LINE_MESSAGE = "The mirror line must be a straight line, normal or construction; a curve cannot be a mirror line"


class MirrorResult(NamedTuple):
    copies: dict[str, str]  # object ID -> its copy's ID
    symmetries: list[str]  # the Symmetry constraints, one per pair
    joints: list[str]  # the copies' joints


def mirror_line_refusal(sketch: Sketch, line_id: str) -> str:
    """Why ``line_id`` cannot be the mirror line ("" when it can)."""
    entity = sketch.entities.get(line_id)
    if entity is None:
        return said("Pick a line to mirror about", "sketch.pick.invalid")
    if not isinstance(entity, Line):
        return said(LINE_MESSAGE, "sketch.pick.invalid")
    if entity.length < 1e-9:
        return said("The mirror line has no length", "sketch.mirror.invalid")
    return ""


def objects_of(sketch: Sketch, ids, line_id: str | None = None) -> list[str]:
    """The entities among ``ids`` that can be mirrored, in order, the mirror line left out."""
    return [i for i in dict.fromkeys(ids) if i != line_id and i in sketch.entities and sketch.entities[i].type in MIRRORABLE]


def _similarity(sketch: Sketch, line_id: str) -> Similarity:
    refusal = mirror_line_refusal(sketch, line_id)
    if refusal:
        raise carry(SketchError(refusal), refusal)
    line = sketch.entities[line_id]
    return mirror_about(line.start, line.end)


def preview_entities(sketch: Sketch, ids, line_id: str) -> list[Entity]:
    """The copies a mirror would make, free-standing, for the preview; the sketch is not changed."""
    sim = _similarity(sketch, line_id)
    return [transformed(sketch.entities[i], sim, f"?{k}") for k, i in enumerate(objects_of(sketch, ids, line_id))]


def mirror_entities(sketch: Sketch, ids, line_id: str) -> MirrorResult:
    """Mirror the entities ``ids`` about the line ``line_id``: the copies, a Symmetry per pair, the copies' joints."""
    sim = _similarity(sketch, line_id)
    objects = objects_of(sketch, ids, line_id)
    unknown = [i for i in dict.fromkeys(ids) if i != line_id and i in sketch.entities and i not in objects]
    if unknown:
        raise SketchError(f"A {sketch.entities[unknown[0]].type} cannot be mirrored")
    if not objects:
        raise SketchError("Select the objects to mirror")
    copies: dict[str, str] = {}
    for eid in objects:
        entity = sketch.entities[eid]
        copy = transformed(entity, sim, sketch.new_id(entity.type))
        sketch.entities[copy.id] = copy
        copies[eid] = copy.id
    symmetries = [sketch.add_constraint("symmetric", [eid, copies[eid], line_id]).id for eid in objects]

    def image(ref: str) -> str:
        eid, sep, role = ref.partition(".")
        return f"{copies[eid]}.{mapped_role(sketch.entities[eid], role, sim)}" if sep else copies[eid]

    joints = []
    for constraint in list(sketch.constraints.values()):
        refs = constraint.refs
        if constraint.type == "coincident" and len(refs) == 2 and all(sketch.is_point_ref(r) and sketch.entity_of(r) in copies for r in refs):
            joints.append(sketch.add_constraint("coincident", [image(r) for r in refs], badge=False).id)
    return MirrorResult(copies, symmetries, joints)
