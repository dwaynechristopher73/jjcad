"""The sketch's modify tools as typed operations (Phase 2.5 item E5d; API 1.29).

Trim, Extend, Break, Fillet, Offset, Mirror, the two patterns, Scale, Move/Copy, the construction toggle, Delete
Coincident, Add Offset Dimension, the spline's edits (Close and Open, Insert Fit Point, the curvature handle) and the
text's edit and explode each have an ``execute``: given what the tool, its dialog or the right-click picked (the
curves, the points on them, the values as the dialog reads them), it calls the ``SketchEditor`` method the tool called
before, one commit and one undo step, so the same values give the same sketch with no window. The canvas tools, the
dialogs and the right-click entries are the collectors: they pick and hand what they found to ``invoke`` (the tool's
``SketchTool.run_typed``); a dialog's live preview stays the editor's cheap one. Delete (``edit.delete``) is the shell
plugin's, typed there.

A refusal carries a code: a name that is not in the sketch ``handle.gone``, a value that does not fit
``command.params.invalid`` (an expression that does not read ``expression.invalid``), and the editor's own plain
refusal, or a solve that would not take the edit, ``sketch.refused`` with the editor's words. A refused operation
leaves the open sketch's working copy and its words as they were, and a d-number it took is free again: the
transaction puts the design's counters back (Offset's two sides, S66; ``create_ops._working_copy_way_back``).

Angles are in radians, as the sketch holds them (a pattern's Total Angle, Move/Copy's turn); lengths in millimetres, or
an expression as typed in the design's unit where the tool's field takes one (Fillet's radius, Offset's distance)."""

from __future__ import annotations

import math
from typing import Any

from jjcad.api import ExecuteContext, coded
from jjcad.core.errors import carry, code_of
from jjcad.core.sketch.model import SketchError
from jjcad.plugins.sketch.create_ops import _working_copy_way_back
from jjcad.plugins.sketch.tools import DIMENSION_GAP_PIXELS, GIVEN_SCALE

ENTITY = {"type": "string", "format": "handle", "kinds": ["entity"]}
POINT_REF = {"type": "string", "format": "handle", "kinds": ["point", "origin"]}
ITEMS = {
    "type": "array",
    "items": {"type": "string", "format": "handle", "kinds": ["entity"]},
    "description": "The sketch entities the edit acts on, by id (L1, C2).",
}
PICK = {
    "type": "object",
    "properties": {
        "curve": {**ENTITY, "description": "The curve picked."},
        "at": {"type": "array", "format": "point", "description": "Where it was picked, in sketch millimetres; taken to the curve's nearest point."},
    },
    "required": ["curve", "at"],
    "additionalProperties": False,
}
LENGTH_TYPED = "a length in millimetres, or an expression as typed in the design's unit (it becomes the dimension's expression)"


def _object(properties: dict[str, Any], required: list[str]) -> dict[str, Any]:
    return {"type": "object", "properties": properties, "required": required, "additionalProperties": False}


RESULT: dict[str, Any] = _object(
    {
        "sketch": {"type": "string"},
        "added": {"type": "array", "items": {"type": "string"}, "description": "The entities, constraints and dimensions the edit made, by id."},
        "removed": {"type": "array", "items": {"type": "string"}, "description": "Those it took away, by id."},
        "message": {"type": "string", "description": "What the sketch says after the edit: what was done and what it removed."},
    },
    ["sketch", "added", "removed", "message"],
)
TRIM_PARAMS = _object(
    {
        "picks": {
            "type": "array",
            "items": PICK,
            "description": "Each piece to remove: the curve and a place on the piece (a click, or each crossing of a press-drag stroke).",
        }
    },
    ["picks"],
)
EXTEND_PARAMS = _object(
    {
        "curve": {**ENTITY, "description": "The line or arc to lengthen."},
        "end": {"type": "string", "enum": ["start", "end"], "description": "The end that goes on: the one nearest the click."},
        "to": {
            **ENTITY,
            "description": "Another line: both lines go on to where they cross and are joined there (the fix Fillet offers for two lines that do not meet); without it, the end goes on to the next curve.",
        },
    },
    ["curve", "end"],
)
BREAK_PARAMS = _object({"curves": {"type": "array", "items": ENTITY, "description": "The curves split, each where other curves cross it."}}, ["curves"])
FILLET_PARAMS = _object(
    {
        "first": {**PICK, "description": "The first curve and a place on it near the corner."},
        "second": {**PICK, "description": "The second curve and a place on it near the corner."},
        "radius": {"type": "number", "format": "length", "description": f"The radius: {LENGTH_TYPED}."},
        "scale": {"type": "number", "minimum": 1e-9, "default": GIVEN_SCALE, "description": "The zoom the window drew at, millimetres a pixel: the radius dimension's text stands 18 pixels outside the arc at it."},
    },
    ["first", "second", "radius"],
)  # fmt: skip
OFFSET_PARAMS = _object(
    {
        "curve": {**ENTITY, "description": "A curve of the chain to offset; its chain is taken whole."},
        "distance": {"type": "number", "format": "length", "description": f"The distance, more than zero: {LENGTH_TYPED}."},
        "side": {"type": "integer", "enum": [1, -1], "default": 1, "description": "1: the right of the chain's travel; -1: its left (the tool takes the cursor's side)."},
        "mode": {"type": "string", "enum": ["one", "two", "symmetric"], "default": "one", "description": "One Side, Two Sides (a link each side at the distance) or Symmetric (each side at half of it)."},
    },
    ["curve", "distance"],
)  # fmt: skip
ADD_OFFSET_DIMENSION_PARAMS = _object(
    {"constraint": {"type": "string", "format": "handle", "kinds": ["constraint"], "description": "The offset link (its badge)."}}, ["constraint"]
)
MIRROR_PARAMS = _object({"items": ITEMS, "line": {**ENTITY, "description": "The straight line, normal or construction, to mirror about."}}, ["items", "line"])
SCALE_PARAMS = _object(
    {
        "items": ITEMS,
        "point": {**POINT_REF, "description": "The point to scale about: an end, a centre, a sketch point or the sketch origin."},
        "factor": {"type": "number", "minimum": 1e-6, "description": "The scale factor, a plain number."},
    },
    ["items", "point", "factor"],
)
MOVE_PARAMS = _object(
    {
        "items": ITEMS,
        "type": {"type": "string", "enum": ["free", "translate", "rotate", "point_to_point", "point_to_position"], "default": "free", "description": "Free Move, Translate, Rotate, Point to Point or Point to Position."},
        "dx": {"type": "number", "default": 0.0, "description": "The X Distance, sketch millimetres (Free Move and Translate)."},
        "dy": {"type": "number", "default": 0.0, "description": "The Y Distance, sketch millimetres."},
        "angle": {"type": "number", "default": 0.0, "description": "The turn, radians counter-clockwise (Free Move and Rotate)."},
        "pivot": {**POINT_REF, "description": "The point turned about; left out, the selection's centre."},
        "from": {**POINT_REF, "description": "Point to Point and Point to Position: the point that moves."},
        "to": {**POINT_REF, "description": "Point to Point: the point it moves onto."},
        "position": {"type": "array", "format": "point", "description": "Point to Position: where it moves to, sketch millimetres."},
        "copy": {"type": "boolean", "default": False, "description": "Create Copy: the originals stay and the copies move."},
    },
    ["items"],
)  # fmt: skip
DIRECTION = _object(
    {
        "line": {**ENTITY, "description": "The straight line it runs along; left out of a direction given, the sketch's axis."},
        "quantity": {"type": "integer", "description": "The instances along it, the original's included."},
        "distance": {"type": "number", "description": "Extent: the whole distance; Spacing: the gap; sketch millimetres."},
        "symmetric": {"type": "boolean", "description": "Symmetric: the instances on both sides of the original."},
    },
    [],
)
PATTERN = {
    "type": "string",
    "format": "handle",
    "kinds": ["constraint"],
    "description": "A pattern to change (its badge): the settings given replace its own, the rest kept (a direction given is taken whole: its line left out, the sketch's axis); items are then not needed.",
}
RECTANGULAR_PARAMS = _object(
    {
        "items": ITEMS, "pattern": PATTERN,
        "distance_type": {"type": "string", "enum": ["extent", "spacing"], "description": "Extent or Spacing."},
        "direction1": {**DIRECTION, "description": "Direction 1; any setting left out keeps its default (or the pattern's)."},
        "direction2": {**DIRECTION, "description": "Direction 2."},
        "suppressed": {"type": "array", "items": {"type": "array", "items": {"type": "integer"}}, "description": "The instances left out, each [i, j]."},
    },
    [],
)  # fmt: skip
CIRCULAR_PARAMS = _object(
    {
        "items": ITEMS, "pattern": PATTERN,
        "center": {**POINT_REF, "description": "The centre point: a point, a centre or the sketch origin."},
        "spacing": {"type": "string", "enum": ["full", "angle", "symmetric"], "description": "Full (a whole turn), Angle (over the Total Angle one way) or Symmetric (over it both ways)."},
        "quantity": {"type": "integer", "description": "The instances, the original's included."},
        "angle": {"type": "number", "description": "The Total Angle, radians."},
        "suppressed": {"type": "array", "items": {"type": "integer"}, "description": "The instances left out, by index."},
    },
    [],
)  # fmt: skip
TOGGLE_CONSTRUCTION_PARAMS = _object(
    {
        "items": {
            **ITEMS,
            "description": "The entities to make construction (a normal or centerline one) or normal (a construction one); none: the linetype for new geometry flips instead.",
        }
    },
    ["items"],
)
DELETE_COINCIDENT_PARAMS = _object({"point": {**POINT_REF, "description": "A point joined to another (L1.end): the joint comes apart."}}, ["point"])
SPLINE = {**ENTITY, "description": "The spline."}
OPEN_CLOSE_PARAMS = _object({"entity": SPLINE, "closed": {"type": "boolean", "description": "True closes it, false opens it."}}, ["entity", "closed"])
INSERT_FIT_POINT_PARAMS = _object(
    {"entity": SPLINE, "at": {"type": "array", "format": "point", "description": "Where on the spline the fit point goes, sketch millimetres."}},
    ["entity", "at"],
)
CURVATURE_HANDLE_PARAMS = _object(
    {
        "entity": SPLINE,
        "end": {"type": "integer", "enum": [0, 1], "description": "The start's handle (0) or the end's (1)."},
        "active": {"type": "boolean", "description": "True activates its curvature handle, false deactivates it."},
    },
    ["entity", "end", "active"],
)
TEXT = {**ENTITY, "description": "The text."}
EXPLODE_PARAMS = _object({"entity": TEXT}, ["entity"])


def _text_params() -> dict[str, Any]:
    from jjcad.plugins.sketch.create_ops import TEXT_SETTINGS

    return _object(
        {
            "entity": TEXT,
            "text": {"type": "string", "description": "The text; lines split by a new line."},
            "height": {"type": "string", "description": "The height as typed (a value in the design's length unit, or an expression)."},
            "settings": {"type": "object", "properties": TEXT_SETTINGS, "required": [], "additionalProperties": False, "description": "The Text dialog's other settings; any left out is kept."},
        },
        ["entity", "text", "height"],
    )  # fmt: skip


EDIT_TEXT_PARAMS = _text_params()


def _ids(sketch: Any) -> list[str]:
    return [*sketch.entities, *sketch.constraints, *sketch.dimensions]


def _entity(sketch: Any, given: Any, name: str, types: tuple[str, ...] = ()) -> str:
    """An entity of the sketch by its id, or ``handle.gone``; one of the wrong type is ``command.params.invalid``."""
    entity_id = str(given)
    if entity_id not in sketch.entities:
        raise coded(SketchError(f"There is nothing called {entity_id} in this sketch"), "handle.gone", params=(name,), ids=(entity_id,))
    if types and sketch.entities[entity_id].type not in types:
        raise coded(SketchError(f"{entity_id} is a {sketch.entities[entity_id].type}, not a {' or a '.join(types)}"), "command.params.invalid", params=(name,))
    return entity_id


def _entities(sketch: Any, given: list[Any], name: str) -> list[str]:
    return [_entity(sketch, value, name) for value in given]


def _point(sketch: Any, given: Any, name: str) -> str:
    ref = str(given)
    if not sketch.is_point_ref(ref):
        raise coded(SketchError(f"There is no point called {ref} in this sketch"), "handle.gone", params=(name,), ids=(ref,))
    return ref


def _constraint(sketch: Any, given: Any, name: str, kind: str) -> str:
    constraint_id = str(given)
    constraint = sketch.constraints.get(constraint_id)
    if constraint is None:
        raise coded(SketchError(f"There is no constraint {constraint_id} in this sketch"), "handle.gone", params=(name,), ids=(constraint_id,))
    if constraint.type != kind:
        raise coded(
            SketchError(f"{constraint_id} is a {constraint.type} constraint, not {'an' if kind[0] in 'aeiou' else 'a'} {kind} one"),
            "command.params.invalid",
            params=(name,),
        )
    return constraint_id


def _curve(sketch: Any, given: Any, name: str, words: Any = None) -> str:
    """A curve of the sketch, what Trim, Break and Fillet pick: ``handle.gone`` for a name not in it, and an entity
    that is not a curve (a point, a text) ``command.params.invalid`` with ``words(sketch, id)`` or plain ones, never a
    fault (the review's major 1)."""
    from jjcad.core.sketch import geometry2d as g2

    curve = _entity(sketch, given, name)
    entity = sketch.entities[curve]
    if not g2.is_trimmable(entity):
        why = words(sketch, curve) if words is not None else ""
        raise _empty(name, why or f"{curve} is a {g2._noun(entity)}, not a curve: pick a line, an arc, a circle, an ellipse or a spline")
    return curve


def _pick(sketch: Any, given: dict[str, Any], name: str, words: Any = None) -> tuple[str, tuple[float, float]]:
    """A curve and a place on it, the place taken to the curve's nearest point (as the tool's click is)."""
    from jjcad.plugins.sketch.modify_tools import _foot

    curve = _curve(sketch, given["curve"], name, words)
    foot = _foot(sketch.entities[curve], (float(given["at"][0]), float(given["at"][1])))
    return curve, (float(foot[0]), float(foot[1]))


def _length(editor: Any, given: Any, name: str) -> tuple[float, str]:
    """A length as given: a number in millimetres (no expression), or an expression as typed in the design's unit,
    read now (it becomes the dimension's expression)."""
    if not isinstance(given, str):
        return float(given), ""
    text = given.strip()
    try:
        return float(editor.evaluate_text(text, "mm")), text
    except (SketchError, ValueError) as exc:  # ValueError: the expression's own error
        raise coded(SketchError(str(exc)), "expression.invalid", params=(name,)) from None


def _refused(editor: Any, words: str = "") -> Exception:
    """The editor's refusal as the command's: its own code and fixes when the refusal carries them (item E6b)."""
    text = words or editor.message or "The sketch refused the edit"
    if code_of(text) is not None:
        return carry(SketchError(text), text)
    return coded(SketchError(text), "sketch.refused")


def _answer(editor: Any, before: list[str], done: bool) -> dict[str, Any]:
    """The edit's result, or its refusal with the editor's words."""
    if not done:
        raise _refused(editor)
    after = _ids(editor.sketch)
    kept, was = set(after), set(before)  # each made once: made for every id, 20.4 s beside an 8,000-segment import (E14d)
    return {
        "sketch": editor.name,
        "added": [i for i in after if i not in was],
        "removed": [i for i in before if i not in kept],
        "message": editor.message,
    }


def _empty(name: str, words: str) -> Exception:
    return coded(SketchError(words), "command.params.invalid", params=(name,))


def execute_trim(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """Trim (reference 6.2): each picked piece goes, or the whole curve when nothing crosses it; one undo step for a
    click or a press-drag stroke."""
    editor = ctx.session.active_sketch
    picks = [_pick(editor.sketch, pick, f"picks[{i}]") for i, pick in enumerate(params["picks"])]
    if not picks:
        raise _empty("picks", "Pick the piece to trim")
    before = _ids(editor.sketch)
    _working_copy_way_back(ctx.session, editor)
    return _answer(editor, before, editor.trim(picks))


def execute_extend(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """Extend (reference 6.3): the end goes on to the next curve, joined there."""
    editor = ctx.session.active_sketch
    curve = _entity(editor.sketch, params["curve"], "curve")
    if params["end"] not in editor.sketch.entities[curve].points():
        raise _empty("end", f"{curve} has no {params['end']} to extend")
    before = _ids(editor.sketch)
    if params.get("to") is not None:  # to the corner with another line (item E6b)
        other = _entity(editor.sketch, params["to"], "to")
        _working_copy_way_back(ctx.session, editor)
        return _answer(editor, before, editor.extend_to_corner(curve, other))
    _working_copy_way_back(ctx.session, editor)
    return _answer(editor, before, editor.extend(curve, str(params["end"])))


def execute_break(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """Break (reference 6.4): each curve split where other curves cross it; one undo step for the set."""
    editor = ctx.session.active_sketch
    curves = list(dict.fromkeys(_curve(editor.sketch, curve, "curves") for curve in params["curves"]))
    if not curves:
        raise _empty("curves", "Pick the curve to break")
    before = _ids(editor.sketch)
    _working_copy_way_back(ctx.session, editor)
    return _answer(editor, before, editor.break_at(curves))


def execute_fillet(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """Fillet (reference 6.1): the corner between the two curves rounded at the radius, its radius dimension's text
    18 pixels outside the arc at the zoom given."""
    editor = ctx.session.active_sketch
    from jjcad.core.sketch.modify import fillet_pick_refusal  # the tool's own words for a pick that is not a curve

    first, second = _pick(editor.sketch, params["first"], "first", fillet_pick_refusal), _pick(editor.sketch, params["second"], "second", fillet_pick_refusal)
    radius, expr = _length(editor, params["radius"], "radius")
    gap = DIMENSION_GAP_PIXELS * float(params["scale"])
    if not math.isfinite(gap):  # item E23: a zoom past what a float holds would put the radius's text at infinity
        raise coded(SketchError("Fillet: the zoom given (scale) is too large to place the radius's text"), "command.params.invalid", params=("scale",))
    before = _ids(editor.sketch)
    _working_copy_way_back(ctx.session, editor)
    return _answer(editor, before, editor.fillet(first, second, radius, expr, text_gap=gap))


def execute_offset(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """Offset (reference 6.5): the chain of the curve at the distance to the side, in the mode."""
    from jjcad.plugins.sketch.offset_tools import OFFSETTABLE, ZERO_DISTANCE

    editor = ctx.session.active_sketch
    curve = _entity(editor.sketch, params["curve"], "curve", OFFSETTABLE)
    distance, expr = _length(editor, params["distance"], "distance")
    if not distance > 0:
        raise _empty("distance", ZERO_DISTANCE)
    before = _ids(editor.sketch)
    _working_copy_way_back(ctx.session, editor)
    return _answer(editor, before, editor.offset(curve, distance, int(params["side"]), str(params["mode"]), expr))


def execute_add_offset_dimension(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """Add Offset Dimension (reference 6.5): the offset link's dimension back at its distance."""
    editor = ctx.session.active_sketch
    link = _constraint(editor.sketch, params["constraint"], "constraint", "offset")
    before = _ids(editor.sketch)
    _working_copy_way_back(ctx.session, editor)
    return _answer(editor, before, editor.add_offset_dimension(link))


def execute_mirror(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """Mirror (reference 7): a copy of each entity about the line, each pair tied by a Symmetry."""
    editor = ctx.session.active_sketch
    items = _entities(editor.sketch, params["items"], "items")
    line = _entity(editor.sketch, params["line"], "line")
    if not items:
        raise _empty("items", "Select the objects to mirror")
    before = _ids(editor.sketch)
    _working_copy_way_back(ctx.session, editor)
    return _answer(editor, before, editor.mirror(items, line))


_SETTINGS = {
    "rectangular": ("distance_type", "direction1", "direction2", "suppressed"),
    "circular": ("center", "spacing", "quantity", "angle", "suppressed"),
}


def _pattern_settings(editor: Any, kind: str, params: dict[str, Any], editing: str | None) -> dict[str, Any]:
    """The pattern's settings: those given over the pattern's own (editing) or the dialog's defaults (decision 28)."""
    from jjcad.core.sketch.model import plain_copy
    from jjcad.core.sketch.pattern import default_params
    from jjcad.core.units import Unit

    if editing is not None:
        constraint = editor.sketch.constraints[editing]
        settings = plain_copy({k: v for k, v in constraint.params.items() if k not in ("seeds", "instances")})
    else:
        settings = default_params(kind, Unit(getattr(editor.session.document, "display_unit", Unit.MM)).value)
    for key in _SETTINGS[kind]:
        if key not in params:
            continue
        value = params[key]
        if key.startswith("direction"):
            direction = dict(settings.get(key) or {})
            direction.update(value)
            direction["line"] = value.get("line")  # a direction given with no line runs along the sketch's axis
            if direction["line"] is not None:
                _entity(editor.sketch, direction["line"], f"{key}.line")
            settings[key] = direction
        elif key == "center":
            settings[key] = _point(editor.sketch, value, "center")
        else:
            settings[key] = [list(i) for i in value] if key == "suppressed" and kind == "rectangular" else value
    settings["kind"] = kind
    return settings


def pattern_operation(kind: str):
    """The ``execute`` of ``sketch.pattern.<kind>``: a new pattern of the items, or with ``pattern`` the pattern's
    settings changed (its badge's dialog, U38); refused with the dialog's own words (the cap of departure 43 among
    them)."""

    def execute(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
        editor = ctx.session.active_sketch
        sketch = editor.sketch
        editing = _constraint(sketch, params["pattern"], "pattern", "pattern") if "pattern" in params else None
        if editing is not None and sketch.constraints[editing].params.get("kind") != kind:
            raise _empty("pattern", f"{editing} is not a {kind} pattern")
        items = _entities(sketch, params.get("items", []), "items")
        settings = _pattern_settings(editor, kind, params, editing)
        if editing is None:
            why = editor.pattern_refusal(kind, items, settings)
            if why:
                raise _refused(editor, why)
        before = _ids(sketch)
        _working_copy_way_back(ctx.session, editor)
        done = editor.edit_pattern(editing, settings) if editing is not None else editor.pattern(kind, items, settings)
        return _answer(editor, before, done)

    execute.__name__ = f"execute_pattern_{kind}"
    return execute


def execute_scale(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """Scale (reference 6.6): the entities about the point by the factor, keeping their ids."""
    editor = ctx.session.active_sketch
    items = _entities(editor.sketch, params["items"], "items")
    point = _point(editor.sketch, params["point"], "point")
    factor = float(params["factor"])
    why = editor.scale_refusal(items, point, factor)
    if why:
        raise _refused(editor, why)
    before = _ids(editor.sketch)
    _working_copy_way_back(ctx.session, editor)
    return _answer(editor, before, editor.scale(items, point, factor))


def execute_move(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """Move/Copy (reference 6.7): the entities moved, or copied, by the move type's values."""
    from jjcad.core.sketch.move import MoveSpec

    editor = ctx.session.active_sketch
    sketch = editor.sketch
    items = _entities(sketch, params["items"], "items")
    refs = {name: _point(sketch, params[name], name) if name in params else None for name in ("pivot", "from", "to")}
    position = (float(params["position"][0]), float(params["position"][1])) if "position" in params else None
    spec = MoveSpec(
        str(params["type"]),
        float(params["dx"]),
        float(params["dy"]),
        float(params["angle"]),
        refs["pivot"],
        refs["from"],
        refs["to"],
        position,
        bool(params["copy"]),
    )
    why = editor.move_refusal(items, spec)
    if why:
        raise _refused(editor, why)
    before = _ids(sketch)
    _working_copy_way_back(ctx.session, editor)
    return _answer(editor, before, editor.move(items, spec))


def execute_toggle_construction(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """Normal / Construction (reference 2.4): the entities flip between normal and construction, a centerline to
    normal, one undo step; with none, the linetype for new geometry flips (no undo step, put back with a transaction
    taken back)."""
    session = ctx.session
    editor = session.active_sketch
    items = list(dict.fromkeys(_entities(editor.sketch, params["items"], "items")))
    before = _ids(editor.sketch)
    if not items:
        linetype = editor.linetype

        def put_back() -> None:
            editor.linetype = linetype
            editor.notify("options")

        session.outside_undo(put_back, design=False)
        editor.toggle_construction(items)
        return {"sketch": editor.name, "added": [], "removed": [], "message": editor.message}
    saved = editor.feature.params
    _working_copy_way_back(session, editor)
    editor.toggle_construction(items)
    return _answer(editor, before, editor.feature.params is not saved)


def execute_delete_coincident(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """Delete Coincident (reference 6.8, 14.9): the joint at the point comes apart."""
    editor = ctx.session.active_sketch
    point = _point(editor.sketch, params["point"], "point")
    before, saved = _ids(editor.sketch), editor.feature.params
    _working_copy_way_back(ctx.session, editor)
    try:
        editor.delete_coincident(point)
    except SketchError as exc:
        raise _refused(editor, str(exc)) from None
    return _answer(editor, before, editor.feature.params is not saved)


def execute_open_close(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """Close Spline and Open Spline (reference 5.8)."""
    editor = ctx.session.active_sketch
    spline = _entity(editor.sketch, params["entity"], "entity", ("spline",))
    before = _ids(editor.sketch)
    _working_copy_way_back(ctx.session, editor)
    return _answer(editor, before, editor.set_spline_closed(spline, bool(params["closed"])))


def execute_insert_fit_point(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """Insert Spline Fit Point (reference 5.8): a fit point put on the spline at the place."""
    editor = ctx.session.active_sketch
    spline = _entity(editor.sketch, params["entity"], "entity", ("spline",))
    before = _ids(editor.sketch)
    _working_copy_way_back(ctx.session, editor)
    return _answer(editor, before, editor.insert_fit_point(spline, (float(params["at"][0]), float(params["at"][1]))))


def execute_curvature_handle(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """Activate and Deactivate Curvature Handle on an open spline's end handle (reference 5.8)."""
    editor = ctx.session.active_sketch
    spline = _entity(editor.sketch, params["entity"], "entity", ("spline",))
    if editor.sketch.entities[spline].closed:
        raise _empty("entity", f"{spline} is closed: a closed spline's handles have no curvature handle")
    before = _ids(editor.sketch)
    _working_copy_way_back(ctx.session, editor)
    return _answer(editor, before, editor.set_curvature_handle(spline, int(params["end"]), bool(params["active"])))


def execute_edit_text(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """OK in the Text dialog opened by Edit Text (reference 5.11): the new text, its height and settings; refused in
    plain words for an empty text, a missing font or letter or a height that does not read."""
    editor = ctx.session.active_sketch
    text = _entity(editor.sketch, params["entity"], "entity", ("text",))
    before = _ids(editor.sketch)
    _working_copy_way_back(ctx.session, editor)
    done = editor.edit_text(text, str(params["text"]), dict(params.get("settings") or {}), str(params["height"]))
    if not done:
        raise coded(SketchError(editor.message or "The text could not be changed"), "sketch.text.invalid", params=("text", "height"))
    return _answer(editor, before, done)


def execute_explode_text(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """Explode Text (reference 5.11; departure 10): fixed lines and B-splines, one undo step."""
    editor = ctx.session.active_sketch
    text = _entity(editor.sketch, params["entity"], "entity", ("text",))
    before = _ids(editor.sketch)
    _working_copy_way_back(ctx.session, editor)
    return _answer(editor, before, editor.explode_text(text))


__all__ = [
    "ADD_OFFSET_DIMENSION_PARAMS", "BREAK_PARAMS", "CIRCULAR_PARAMS", "CURVATURE_HANDLE_PARAMS", "DELETE_COINCIDENT_PARAMS", "EDIT_TEXT_PARAMS",
    "EXPLODE_PARAMS", "EXTEND_PARAMS", "FILLET_PARAMS", "INSERT_FIT_POINT_PARAMS", "MIRROR_PARAMS", "MOVE_PARAMS", "OFFSET_PARAMS",
    "OPEN_CLOSE_PARAMS", "RECTANGULAR_PARAMS", "RESULT", "SCALE_PARAMS", "TOGGLE_CONSTRUCTION_PARAMS", "TRIM_PARAMS", "execute_add_offset_dimension",
    "execute_break", "execute_curvature_handle", "execute_delete_coincident", "execute_edit_text", "execute_explode_text", "execute_extend",
    "execute_fillet", "execute_insert_fit_point", "execute_mirror", "execute_move", "execute_offset", "execute_open_close", "execute_scale",
    "execute_toggle_construction", "execute_trim", "pattern_operation",
]  # fmt: skip
