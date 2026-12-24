"""The sketch Scale: the model operation (Phase 2 chunk 5 item 8; reference 6.6; U21, U39; P20; departure 41; no
Qt).

``scale_entities`` rewrites every selected entity as its image under a uniform scale about a point (any point, the
sketch origin included, P20), keeping its ID (``core.sketch.transform``: a line's ends, a circle's centre and
radius, an arc, an ellipse, a spline pole for pole, a text's frame and height). What refers to the selection
follows U39 (Dwayne's answer of 2026-10-24, correction C):

- the constraints among the selection are kept: every one holds under a similarity (a Fix at the entity's new
  place); a rectangular pattern's distances among the selection are scaled with the geometry, so its fixed
  steps stay in step (an offset link's distance is the solver's shared parameter and follows the held copies);
- the plain-number driving length dimensions among the selection (a distance, a radius, a diameter, a text
  height) are rescaled with the geometry: the number in the expression multiplied by the factor, its unit kept
  (``"1 in"`` becomes ``"2 in"``); an angle is unchanged; a driven dimension reads the new measurement;
- an expression-driven length dimension among the selection (a parameter, another dimension, a formula) makes
  Scale refuse before anything changes, naming it;
- a pattern copy selected without its seed makes Scale refuse, pointing to the seed: the pattern drives its copies
  from the seed (decision 18), so a copy is scaled through its seed (decision 79, U77);
- the constraints and dimensions between the selection and the rest are dropped as Rotate drops them
  (``core.sketch.relocate``, spike I's method): only those the solve cannot keep once the scaled selection is
  held in place, named in the status bar (departure 41); a Parallel to an outside line, or a joint the outside
  geometry can follow, stays; a driven dimension holds nothing and is never dropped. A reference to the sketch
  origin is a link to the rest unless the origin is the point scaled about (then it is a fixed point of the map).
"""

from __future__ import annotations

import math
import re
from typing import NamedTuple

from jjcad.core.errors import said
from jjcad.core.expressions import number_text
from jjcad.core.sketch.model import Entity, Sketch, SketchError
from jjcad.core.sketch.relocate import follow_offsets, kept_pieces, settle
from jjcad.core.sketch.transform import TRANSFORMABLE, scaling_about, transformed

SCALABLE = TRANSFORMABLE
LENGTH_TYPES = ("distance", "distance_x", "distance_y", "radius", "diameter", "text_height")
_PLAIN = re.compile(r"^\s*([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)\s*([A-Za-z]+)?\s*$")  # a number, an optional unit word


class ScaleResult(NamedTuple):
    scaled: list[str]  # the entities rewritten in place
    rescaled: list[str]  # the dimensions whose values followed the geometry
    removed: list[str]  # the constraints and dimensions dropped: links to the rest the solve could not keep


def plain_number(expr: str) -> tuple[float, str] | None:
    """A dimension expression that is a bare number with an optional unit word: (number, unit or ""); None otherwise."""
    match = _PLAIN.match(expr or "")
    return (float(match.group(1)), match.group(2) or "") if match else None


def rescaled_expr(expr: str, factor: float) -> str:
    """A plain-number expression after the scale: the number multiplied, the unit word kept."""
    parsed = plain_number(expr)
    if parsed is None:
        return expr
    number, unit = parsed
    return f"{number_text(number * factor)}{' ' + unit if unit else ''}"


def objects_of(sketch: Sketch, ids) -> list[str]:
    """The entities among ``ids`` that can be scaled, in order."""
    return [i for i in dict.fromkeys(ids) if i in sketch.entities and sketch.entities[i].type in SCALABLE]


def _inside(sketch: Sketch, ref: str, inside: set[str], point_ref: str) -> bool:
    """Whether a reference belongs to the selection: an axis is a direction (unchanged by a scale), the origin only
    when it is the point scaled about, an offset link when its members are, otherwise its entity."""
    if sketch.is_axis(ref):
        return True
    if sketch.is_origin(ref):
        return sketch.is_origin(point_ref)
    if ref in sketch.constraints:
        return all(_inside(sketch, r, inside, point_ref) for r in sketch.constraints[ref].refs)
    return sketch.entity_of(ref) in inside


def _among(sketch: Sketch, refs, inside: set[str], point_ref: str) -> bool:
    return all(_inside(sketch, r, inside, point_ref) for r in refs)


def _numbers(value):
    """Every number in an entity's saved form, booleans aside."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _numbers(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _numbers(item)


def refusal(sketch: Sketch, ids, point_ref: str | None, factor: float) -> str:
    """Why the scale cannot be made ("" when it can): nothing selected, an entity that cannot be scaled, a pattern
    copy without its seed (U77), no point, a factor of zero or less, an expression-driven length dimension among the
    selection (U39)."""
    from jjcad.core.sketch.describe import describe_entities
    from jjcad.core.sketch.pattern import pattern_copies, seed_of

    objects = objects_of(sketch, ids)
    unknown = [i for i in dict.fromkeys(ids) if i in sketch.entities and i not in objects]
    if unknown:
        return said(f"A {sketch.entities[unknown[0]].type} cannot be scaled", "sketch.pick.invalid")
    if not objects:
        return said("Select the entities to scale", "sketch.pick.invalid")
    copies = pattern_copies(sketch)
    lone = [i for i in objects if i in copies and seed_of(sketch.constraints[copies[i]], i) not in objects]
    if lone:  # decision 79 (U77): the pattern drives its copies from the seed
        noun = describe_entities(sketch, lone[:1], objects)
        return said(f"{noun[0].upper()}{noun[1:]} is a pattern copy, driven by its seed: scale the seed to change every copy", "sketch.pattern.copy")
    if not point_ref:
        return said("Pick the point to scale about", "sketch.pick.invalid")
    if not sketch.is_point_ref(point_ref):
        return said("The point must be a point: an end, a centre, a sketch point or the sketch origin", "sketch.pick.invalid")
    if not float(factor) > 0:
        return said("The scale factor must be more than zero", "sketch.scale.invalid")
    # item E23: a factor that takes a number of the selection (or the point) past what a float holds, with room for
    # the differences the solve takes, would write infinity into the design
    reach = max([abs(n) for i in objects for n in _numbers(sketch.entities[i].to_dict())] + [abs(c) for c in sketch.point(point_ref)] + [1.0])
    if not math.isfinite(reach * float(factor) * 4):
        return said("The scale factor takes the geometry beyond the numbers a sketch can hold", "sketch.scale.invalid")
    inside = set(objects)
    for dimension in sketch.dimensions.values():
        if dimension.driven or dimension.type not in LENGTH_TYPES or not _among(sketch, dimension.refs, inside, point_ref):
            continue
        if dimension.expr and plain_number(dimension.expr) is None:
            return said(f"{dimension.parameter_name} is driven by the expression {dimension.expr!r}; make it a number or delete it before scaling", "sketch.scale.invalid")
    return ""


def preview_entities(sketch: Sketch, ids, point_ref: str | None, factor: float) -> list[Entity]:
    """The scaled images, free-standing, for the preview; [] when the scale cannot be made."""
    if refusal(sketch, ids, point_ref, factor):
        return []
    sim = scaling_about(sketch.point(point_ref), float(factor))
    return [transformed(sketch.entities[i], sim, f"?{k}") for k, i in enumerate(objects_of(sketch, ids))]


def scale_entities(sketch: Sketch, ids, point_ref: str, factor: float) -> ScaleResult:
    """Scale the entities ``ids`` by ``factor`` about ``point_ref`` in place, then settle the rest (U39)."""
    why = refusal(sketch, ids, point_ref, factor)
    if why:
        raise SketchError(why)
    factor = float(factor)
    objects = objects_of(sketch, ids)
    inside = set(objects)
    sim = scaling_about(sketch.point(point_ref), factor)
    for eid in objects:
        sketch.entities[eid] = transformed(sketch.entities[eid], sim, eid)
    rescaled: list[str] = []
    for dimension in sketch.dimensions.values():
        if dimension.driven or dimension.type not in LENGTH_TYPES or not _among(sketch, dimension.refs, inside, point_ref):
            continue
        dimension.value = float(dimension.value) * factor
        dimension.expr = rescaled_expr(dimension.expr, factor)
        rescaled.append(dimension.id)
    for constraint in sketch.constraints.values():  # a rectangular pattern among the selection keeps its steps in step
        if constraint.type == "pattern" and constraint.params.get("kind") == "rectangular" and _among(sketch, constraint.refs, inside, point_ref):
            params = dict(constraint.params)
            for which in ("direction1", "direction2"):
                params[which] = {**params[which], "distance": float(params[which]["distance"]) * factor}
            constraint.params = params
    followed = follow_offsets(sketch, objects, sim)  # an offset partner left behind would be read as cut from its link (X15)
    with kept_pieces(sketch):
        settled = settle(sketch, objects, drop=True, what="scale", followed=followed)
    return ScaleResult(objects, rescaled, settled.dropped)


__all__ = ["LENGTH_TYPES", "SCALABLE", "ScaleResult", "objects_of", "plain_number", "preview_entities", "refusal", "rescaled_expr", "scale_entities"]
