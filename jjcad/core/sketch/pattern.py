"""The sketch patterns: the model operation (Phase 2 chunk 5 item 7; reference 7, 14.13; U36, U38, U55 to U57,
U60 to U63; decisions 2, 3, 18 to 21 and 26 to 31; departure 43; no Qt).

``pattern_entities`` adds the copies of every object: a **rectangular** pattern lays them out along Direction 1
and Direction 2 (the sketch's X and Y axes, or a picked line each; with a picked Direction 1 and no Direction 2
line, Direction 2 is perpendicular to Direction 1, decision 26), ``quantity`` instances per direction counting
the original, ``distance`` as the whole span (Extent) or the gap between neighbours (Spacing), One Direction
from the original or Symmetric about it (an even Quantity puts the extra copy on the positive side, decision
20; a negative Distance goes the other way, decision 31); a **circular** pattern turns them about a centre
point (any point, the sketch origin included, P20): Full spreads ``quantity`` instances over a full turn,
Angle spreads them over the Total Angle in one direction from the original, Symmetric centred on it, a
negative angle the other way (decision 27).

The copies are exact images (``core.sketch.transform``) with new IDs; the objects' point-to-point joints are
copied as each instance's badge-less joints (14.9), nothing else of the seed's constraints and dimensions
(reference 7, 14.13). One ``pattern`` constraint, ``[seeds..., copies..., the direction lines or the centre]``
with its settings in ``params``, ties every parameter of each copy to the seed's by the pattern's own fixed
steps (``planegcs_backend._c_pattern``; spike J), so a pattern adds no freedom of its own (decision 19, U56). A copy
dragged on the canvas stays where it is, with a message pointing to its seed (``drag_refusal``; decision 93, U77). A seed point lying on a circular pattern's centre
has each copy's point joined to it there by a badge-less coincident in place of the tie (decision 29, U61).

A pattern is capped at about ``MAX_COPIED_POINTS`` copied points (departure 43). Editing through the badge
keeps the IDs of the copies that stay, gives new IDs to copies added and removes copies that go with whatever
referred to them (decision 21); a suppressed instance's copies are removed and its index kept, so unticking
later brings it back (U38). Deleting any member, copy or seed, or the badge removes the pattern and leaves the
other copies free (U36).
"""

from __future__ import annotations

import math
from typing import Any, NamedTuple

from jjcad.core.errors import carry, said
from jjcad.core.sketch.model import Constraint, Entity, Line, Sketch, SketchError
from jjcad.core.sketch.transform import TRANSFORMABLE, Similarity, rotation_about, transformed, translation

KINDS = ("rectangular", "circular")
PATTERNABLE = TRANSFORMABLE
MAX_COPIED_POINTS = 800  # departure 43: spike J measured about half a second here for this many, whatever the seed
DEFAULT_QUANTITY = 3  # decision 28 (U60)
DEFAULT_DISTANCE_MM = 10.0
DEFAULT_DISTANCE_IN_MM = 12.7  # 0.5 in when the display unit is inches
DEFAULT_ANGLE = math.radians(90.0)  # the Total Angle once Angle or Symmetric is chosen
ON_CENTRE_MM = 1e-9  # a seed point this close to the circular centre is joined there (decision 29)
TAU = 2 * math.pi


class PatternResult(NamedTuple):
    constraint_id: str
    copies: list[list[str]]  # per instance, the copy IDs in seed order
    joints: list[str]  # the instances' joints (badge-less coincidents)


class EditResult(NamedTuple):
    kept: list[str]  # copy IDs kept (their places updated)
    added: list[str]  # new copy IDs
    removed: list[str]  # everything removed: copies that went and what referred to them


# -- settings ---------------------------------------------------------------------------------------------------


def default_params(kind: str, display_unit: str = "mm") -> dict[str, Any]:
    """What the dialogs open with (decision 28, U60)."""
    distance = DEFAULT_DISTANCE_IN_MM if display_unit in ("in", "ft") else DEFAULT_DISTANCE_MM  # a foot design takes the inch value (N26)
    if kind == "rectangular":
        direction = {"line": None, "quantity": DEFAULT_QUANTITY, "distance": distance, "symmetric": False}
        return {"kind": kind, "distance_type": "extent", "direction1": dict(direction), "direction2": dict(direction), "suppressed": []}
    if kind == "circular":  # the centre is picked, as Fusion's selector is empty until it is (any point, the sketch origin included)
        return {"kind": kind, "center": None, "spacing": "full", "quantity": DEFAULT_QUANTITY, "angle": DEFAULT_ANGLE, "suppressed": []}
    raise SketchError(f"There is no pattern called {kind}")


def indices(quantity: int, symmetric: bool) -> list[int]:
    """The instance indices one direction gives, the original's 0 among them: 0 to quantity - 1, or Symmetric
    centred on 0 with an even quantity's extra copy on the positive side (decision 20, U57)."""
    q = max(1, int(quantity))
    low = -((q - 1) // 2) if symmetric else 0
    return list(range(low, low + q))


def step_of(distance: float, quantity: int, distance_type: str) -> float:
    """The step between neighbours: Extent spreads the whole distance over the instances, Spacing is the gap."""
    q = max(1, int(quantity))
    if q < 2:
        return 0.0
    return float(distance) / (q - 1) if distance_type == "extent" else float(distance)


def rect_indices(params: dict[str, Any]) -> list[list[int]]:
    """Every instance a rectangular pattern's settings give, the original's [0, 0] left out, suppressed ones included."""
    d1, d2 = params["direction1"], params["direction2"]
    out = []
    for j in indices(d2["quantity"], bool(d2.get("symmetric"))):
        for i in indices(d1["quantity"], bool(d1.get("symmetric"))):
            if (i, j) != (0, 0):
                out.append([i, j])
    return out


def circular_indices(params: dict[str, Any]) -> list[int]:
    q = max(1, int(params["quantity"]))
    if params.get("spacing") == "symmetric":
        return [k for k in indices(q, True) if k != 0]
    return list(range(1, q))


def angle_step(params: dict[str, Any]) -> float:
    """The turn between neighbours: a full turn over the quantity, or the Total Angle over the quantity less one
    (decision 27); a negative Total Angle turns the other way."""
    q = max(1, int(params["quantity"]))
    if params.get("spacing") == "full":
        return TAU / q
    return float(params.get("angle", DEFAULT_ANGLE)) / (q - 1) if q > 1 else 0.0


def all_indices(params: dict[str, Any]) -> list:
    return rect_indices(params) if params["kind"] == "rectangular" else circular_indices(params)


def instance_count(params: dict[str, Any]) -> int:
    """How many copies the settings ask for, suppressed ones included, by arithmetic: listing them at a Quantity of a billion
    would hang the dialog on the keystroke that typed it."""
    if params["kind"] == "rectangular":
        return max(1, int(params["direction1"]["quantity"])) * max(1, int(params["direction2"]["quantity"])) - 1
    return max(1, int(params["quantity"])) - 1


def active_indices(params: dict[str, Any]) -> list:
    """The instances that have copies: every index less the suppressed ones."""
    suppressed = {_key(i) for i in params.get("suppressed", [])}
    return [i for i in all_indices(params) if _key(i) not in suppressed]


def _key(index) -> tuple:
    return tuple(index) if isinstance(index, (list, tuple)) else (index,)


def _unit(sketch: Sketch, line_id: str) -> tuple[float, float]:
    line = sketch.entities.get(line_id)
    if not isinstance(line, Line):
        raise SketchError("A pattern direction must be a straight line")
    (x0, y0), (x1, y1) = line.start, line.end
    n = math.hypot(x1 - x0, y1 - y0)
    if n < 1e-9:
        raise SketchError("The direction line has no length")
    return ((x1 - x0) / n, (y1 - y0) / n)


def direction_vectors(sketch: Sketch, params: dict[str, Any]) -> tuple[tuple[float, float], tuple[float, float]]:
    """Direction 1 and Direction 2 as unit vectors: the sketch axes, a picked line each, or with Direction 1 picked
    and no Direction 2 line, Direction 2 perpendicular to Direction 1 (decision 26)."""
    l1, l2 = params["direction1"].get("line"), params["direction2"].get("line")
    u1 = _unit(sketch, l1) if l1 else (1.0, 0.0)
    if l2:
        u2 = _unit(sketch, l2)
    elif l1:
        u2 = (-u1[1], u1[0])
    else:
        u2 = (0.0, 1.0)
    return u1, u2


def rect_offset(sketch: Sketch, params: dict[str, Any], index) -> tuple[float, float]:
    i, j = index
    u1, u2 = direction_vectors(sketch, params)
    s1 = step_of(params["direction1"]["distance"], params["direction1"]["quantity"], params["distance_type"])
    s2 = step_of(params["direction2"]["distance"], params["direction2"]["quantity"], params["distance_type"])
    return (i * s1 * u1[0] + j * s2 * u2[0], i * s1 * u1[1] + j * s2 * u2[1])


def similarity(sketch: Sketch, params: dict[str, Any], index) -> Similarity:
    """The map that puts the original at instance ``index``."""
    if params["kind"] == "rectangular":
        return translation(*rect_offset(sketch, params, index))
    return rotation_about(sketch.point(params["center"]), int(index) * angle_step(params))


def refusal(sketch: Sketch, kind: str, ids, params: dict[str, Any]) -> str:
    """Why the pattern cannot be made ("" when it can): nothing selected, a seed that cannot be copied, settings
    that place nothing or everything on top of the original, a missing centre, the cap (departure 43)."""
    objects = objects_of(sketch, ids, params)
    unknown = [i for i in dict.fromkeys(ids) if i in sketch.entities and i not in objects and i not in extras_of(params)]
    if unknown:
        return said(f"A {sketch.entities[unknown[0]].type} cannot be patterned", "sketch.pick.invalid")
    if not objects:
        return said("Select the objects to pattern", "sketch.pick.invalid")
    if kind == "rectangular":
        d1, d2 = params["direction1"], params["direction2"]
        if int(d1["quantity"]) < 1 or int(d2["quantity"]) < 1:
            return said("Quantity must be 1 or more", "sketch.pattern.invalid")
        if int(d1["quantity"]) < 2 and int(d2["quantity"]) < 2:
            return said("A pattern needs a Quantity of 2 or more in at least one direction", "sketch.pattern.invalid")
        for name, d in (("Direction 1", d1), ("Direction 2", d2)):
            if int(d["quantity"]) >= 2 and abs(float(d["distance"])) < 1e-9:
                return said(f"{name}'s Distance must not be zero: its copies would lie on the original", "sketch.pattern.invalid")
            if d.get("line") and d["line"] not in sketch.entities:
                return said(f"{name}'s line is not in the sketch", "sketch.pick.invalid")
            if d.get("line") and d["line"] in objects:
                return said(f"{name}'s line cannot be among the objects", "sketch.pick.invalid")
        try:
            direction_vectors(sketch, params)
        except SketchError as exc:
            return said(str(exc), "sketch.pattern.invalid")
    elif kind == "circular":
        if not params.get("center"):
            return said("Pick the centre point of the pattern", "sketch.pick.invalid")
        if not sketch.is_point_ref(params["center"]):
            return said("The centre must be a point: an end, a centre, a sketch point or the sketch origin", "sketch.pick.invalid")
        if int(params["quantity"]) < 2:
            return said("A circular pattern needs a Quantity of 2 or more", "sketch.pattern.invalid")
        if params.get("spacing") != "full" and abs(float(params.get("angle", 0.0))) < 1e-9:
            return said("The Total Angle must not be zero: the copies would lie on the original", "sketch.pattern.invalid")
    else:
        return said(f"There is no pattern called {kind}", "sketch.pattern.invalid")
    asked = instance_count(dict(params, kind=kind)) - len(params.get("suppressed", []))
    copies = asked if asked > MAX_COPIED_POINTS else len(active_indices(dict(params, kind=kind)))  # past the cap whatever a copy adds: no list
    if copies == 0:
        return said("Every copy is unticked: a pattern needs at least one copy", "sketch.pattern.invalid")
    points = copied_points(sketch, objects)
    if copies * points > MAX_COPIED_POINTS:
        from jjcad.core.sketch.describe import describe_entities

        allowed = max(1, MAX_COPIED_POINTS // max(1, points))
        what = describe_entities(sketch, objects, objects) if len(objects) == 1 else f"these {len(objects)} objects"  # the picked geometry (decision 77(d))
        return (said(f"A pattern of {copies} copies of {what} would add {copies * points} copied points; "
                f"JJ CAD allows about {MAX_COPIED_POINTS}, so at most {allowed} cop{'ies' if allowed != 1 else 'y'} of {what}", "sketch.pattern.invalid"))
    return ""


def copied_points(sketch: Sketch, ids) -> int:
    """How many points one instance's copies add (the cap counts these, departure 43)."""
    return sum(max(1, len(sketch.entities[i].points())) for i in ids if i in sketch.entities)


def extras_of(params: dict[str, Any]) -> list[str]:
    """The references a pattern keeps beside its seeds and copies: the direction lines, or the centre point."""
    if params["kind"] == "rectangular":
        return [d["line"] for d in (params["direction1"], params["direction2"]) if d.get("line")]
    return [params["center"]] if params.get("center") else []


def objects_of(sketch: Sketch, ids, params: dict[str, Any] | None = None) -> list[str]:
    """The entities among ``ids`` that can be patterned, in order, the direction lines left out."""
    extras = set(extras_of(params)) if params else set()
    return [i for i in dict.fromkeys(ids) if i not in extras and i in sketch.entities and sketch.entities[i].type in PATTERNABLE]


# -- what a pattern holds ------------------------------------------------------------------------------------------


def members(constraint: Constraint) -> tuple[list[str], list[tuple[Any, list[str]]], list[str]]:
    """(seed IDs, [(index, that instance's copy IDs)], the extra references) of a ``pattern`` constraint."""
    p = constraint.params
    n = int(p.get("seeds", 0))
    instances = list(p.get("instances", []))
    seeds = list(constraint.refs[:n])
    copies = [(instances[k], list(constraint.refs[n + k * n:n + (k + 1) * n])) for k in range(len(instances))]
    return seeds, copies, list(constraint.refs[n + n * len(instances):])


def pattern_copies(sketch: Sketch) -> dict[str, str]:
    """Every pattern copy in the sketch -> its pattern's constraint ID (decision 18: a dimension on one is driven)."""
    out: dict[str, str] = {}
    for constraint in sketch.constraints.values():
        if constraint.type == "pattern":
            for _index, ids in members(constraint)[1]:
                for copy in ids:
                    out[copy] = constraint.id
    return out


def drag_refusal(sketch: Sketch, item: str) -> str:
    """Why a drag on ``item`` leaves it where it is ("" when the drag may go): a pattern copy, or a point or a handle of one,
    changes only through its seed, as Scale and Move/Copy refuse it (decisions 79, 89 and 93, U77)."""
    from jjcad.core.sketch.describe import describe_entities

    owner = item.split("#", 1)[0] if "#" in item else sketch.entity_of(item)
    if owner not in pattern_copies(sketch):
        return ""
    noun = describe_entities(sketch, [owner], [owner])
    return said(f"{noun[0].upper()}{noun[1:]} is a pattern copy, driven by its seed: drag the seed to change every copy", "sketch.pattern.copy")


def seed_of(constraint: Constraint, copy_id: str) -> str | None:
    seeds, copies, _extras = members(constraint)
    for _index, ids in copies:
        if copy_id in ids:
            return seeds[ids.index(copy_id)]
    return None


# -- making, previewing and editing --------------------------------------------------------------------------------


def _seed_joints(sketch: Sketch, objects: list[str]) -> list[list[str]]:
    """The objects' point-to-point joints, as pairs of point references (copied to each instance, 14.9)."""
    out = []
    for constraint in sketch.constraints.values():
        refs = constraint.refs
        if constraint.type == "coincident" and len(refs) == 2 and all(sketch.is_point_ref(r) and not sketch.is_origin(r) and sketch.entity_of(r) in objects for r in refs):
            out.append(list(refs))
    return out


def _on_centre(sketch: Sketch, objects: list[str], params: dict[str, Any]) -> list[str]:
    """The seed points lying on a circular pattern's centre (decision 29)."""
    if params["kind"] != "circular":
        return []
    centre = sketch.point(params["center"])
    return [ref for ref in sketch.point_refs() if sketch.entity_of(ref) in objects and math.dist(sketch.point(ref), centre) <= ON_CENTRE_MM]


def preview_entities(sketch: Sketch, kind: str, ids, params: dict[str, Any]) -> list[Entity]:
    """The copies a pattern would make, free-standing, for the preview; [] when the settings place nothing."""
    objects = objects_of(sketch, ids, params)
    if refusal(sketch, kind, ids, params):
        return []
    out = []
    for index in active_indices(params):
        sim = similarity(sketch, params, index)
        out += [transformed(sketch.entities[i], sim, f"?{index}{k}") for k, i in enumerate(objects)]
    return out


def _make_instance(sketch: Sketch, objects: list[str], joints: list[list[str]], params: dict[str, Any], index, centred: list[str]) -> tuple[list[str], list[str]]:
    """One instance's copies and joints; returns (copy IDs in seed order, joint IDs)."""
    sim = similarity(sketch, params, index)
    copies: dict[str, str] = {}
    for eid in objects:
        entity = sketch.entities[eid]
        copy = transformed(entity, sim, sketch.new_id(entity.type))
        sketch.entities[copy.id] = copy
        copies[eid] = copy.id

    def image(ref: str) -> str:
        eid, sep, role = ref.partition(".")
        return f"{copies[eid]}.{role}" if sep else copies[eid]

    made = [sketch.add_constraint("coincident", [image(a), image(b)], badge=False).id for a, b in joints]
    for ref in centred:  # a seed point on the centre: its copy's point joined to it in place of the tie (decision 29)
        made.append(sketch.add_constraint("coincident", [ref, image(ref)], badge=False).id)
    return [copies[eid] for eid in objects], made


def pattern_entities(sketch: Sketch, kind: str, ids, params: dict[str, Any]) -> PatternResult:
    """Make the pattern: the copies of every instance, their joints, the ``pattern`` constraint."""
    params = dict(params, kind=kind)
    why = refusal(sketch, kind, ids, params)
    if why:
        raise carry(SketchError(why), why)
    objects = objects_of(sketch, ids, params)
    joints = _seed_joints(sketch, objects)
    centred = _on_centre(sketch, objects, params)
    instances = active_indices(params)
    copies: list[list[str]] = []
    made_joints: list[str] = []
    for index in instances:
        ids_made, joint_ids = _make_instance(sketch, objects, joints, params, index, centred)
        copies.append(ids_made)
        made_joints += joint_ids
    params = {**params, "seeds": len(objects), "instances": [list(i) if isinstance(i, (list, tuple)) else int(i) for i in instances]}
    constraint = sketch.add_constraint("pattern", [*objects, *(c for ids_made in copies for c in ids_made), *extras_of(params)], params=params)
    return PatternResult(constraint.id, copies, made_joints)


def edit_pattern(sketch: Sketch, constraint_id: str, params: dict[str, Any]) -> EditResult:
    """Change a pattern's settings (decision 21): the copies that stay keep their IDs and move to their new places,
    new instances get new copies, instances that go take their copies and whatever referred to them; a suppressed
    instance (``params['suppressed']``) goes the same way and comes back when unticked (U38)."""
    constraint = sketch.constraints.get(constraint_id)
    if constraint is None or constraint.type != "pattern":
        raise SketchError("Select a pattern badge to edit")
    seeds, old, _extras = members(constraint)
    params = {**params, "kind": constraint.params["kind"], "seeds": len(seeds)}
    why = refusal(sketch, params["kind"], seeds, params)
    if why:
        raise carry(SketchError(why), why)
    joints = _seed_joints(sketch, seeds)
    centred = _on_centre(sketch, seeds, params)
    wanted = active_indices(params)
    old_by_key = {_key(index): ids for index, ids in old}
    kept: list[str] = []
    added: list[str] = []
    copies: list[list[str]] = []
    for index in wanted:
        existing = old_by_key.pop(_key(index), None)
        if existing is not None and all(c in sketch.entities for c in existing):
            sim = similarity(sketch, params, index)
            for seed, copy in zip(seeds, existing):
                sketch.entities[copy] = transformed(sketch.entities[seed], sim, copy)
            kept += existing
            copies.append(existing)
        else:
            ids_made, _joint_ids = _make_instance(sketch, seeds, joints, params, index, centred)
            added += ids_made
            copies.append(ids_made)
    params = {**params, "instances": [list(i) if isinstance(i, (list, tuple)) else int(i) for i in wanted]}
    constraint.refs = [*seeds, *(c for ids_made in copies for c in ids_made), *extras_of(params)]
    constraint.params = params
    removed: list[str] = []
    for ids in old_by_key.values():  # the instances that went, with whatever referred to their copies
        for copy in ids:
            if copy in sketch.entities:
                removed += sketch.remove_entity(copy)
    return EditResult(kept, added, removed)


def badge_anchor(sketch: Sketch, constraint: Constraint) -> tuple[tuple[float, float], tuple[float, float]]:
    """Where the badge sits (decision 31, U63): beside the seed's first object (rectangular) or at the centre point
    (circular), with the direction the badge is offset from."""
    from jjcad.core.sketch.badges import _curve_anchor, _point_anchor

    seeds, _copies, _extras = members(constraint)
    if constraint.params["kind"] == "circular":
        return _point_anchor(sketch, constraint.params["center"])
    if not seeds or seeds[0] not in sketch.entities:
        raise SketchError("The pattern has no seed left")
    return _curve_anchor(sketch, seeds[0])

