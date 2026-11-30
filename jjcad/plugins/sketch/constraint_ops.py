"""The sketch's constraints and dimensions as typed operations (Phase 2.5 item E5c; API 1.28).

The twelve constraints (``sketch.constraint.<type>``) each take the geometry picked, in the order picked (``refs``),
and read it as their tool reads its picks (``ConstraintSpec.refs_for``): Fix on several items fixes them all in one
step, and on fixed geometry unfixes it. ``sketch.dimension`` takes the dimension's type, its references, where its
text goes (``text``, a place in sketch millimetres), its quadrant (an angle's), ``driven`` and ``diametral``, and a
value as typed (``value``, which becomes its expression); a dimension that would over-constrain the sketch is made
driven with the sketch's words, or with ``over_constrained: "refuse"`` it is not made and the refusal says why
(``sketch.dimension.over_constrained``: the window's tool asks its question then, and makes it driven on Create
driven). ``sketch.dimension.set`` is the value box's Enter, ``sketch.toggle_driven`` the right-click Toggle Driven
and Toggle Driving, ``sketch.dimension.move`` the text's drag let go. ``sketch.constraints.apply`` applies a proposed
set of constraints in one transaction, one undo step, and answers which it took and which it refused with each
refusal's error object; with ``all_or_nothing`` one refusal takes them all back (the AutoConstrain seam, P39).

The canvas tools, the value box and the drag are the collectors: they pick, resolve the cursor's zone and hand what
they found to ``invoke``, so the same values give the same sketch with no window. Each refusal carries a code: a
constraint that conflicts or collapses geometry ``sketch.constraint.conflict``, one already held
``sketch.constraint.redundant``, a driven dimension's value ``sketch.dimension.driven``, a solve that will not take a
value ``sketch.edit.unsolved``. A refused operation leaves the open sketch's working copy and its words as they were
(``create_ops._working_copy_way_back``).
"""

from __future__ import annotations

from typing import Any

from jjcad.api import ExecuteContext, coded
from jjcad.core.errors import INTERNAL, KERNEL, Fix, error_of, fixes_of
from jjcad.core.sketch.check import REACH, refusal_code
from jjcad.core.sketch.constraints import kind_of
from jjcad.core.sketch.dimension_display import anchor_for
from jjcad.core.sketch.dimensions import order_refs_for_extent
from jjcad.core.sketch.editor import SketchEditor
from jjcad.core.sketch.model import Dimension, SketchError
from jjcad.plugins.sketch.create_ops import _working_copy_way_back

REFS = {
    "type": "array",
    "items": {"type": "string", "format": "handle", "kinds": ["entity", "point"]},
    "description": "The geometry picked, in the order picked: entities (L1, C1) or points (L1.end, C1.center, origin), read as the constraint's tool reads its picks.",
}
CONSTRAINT_PARAMS: dict[str, Any] = {"type": "object", "properties": {"refs": REFS}, "required": ["refs"], "additionalProperties": False}
CONSTRAINT_RESULT: dict[str, Any] = {
    "type": "object",
    "properties": {
        "sketch": {"type": "string"},
        "added": {"type": "array", "items": {"type": "string"}, "description": "The constraints written, by id."},
        "removed": {"type": "array", "items": {"type": "string"}, "description": "The constraints taken away (Fix on fixed geometry unfixes it)."},
        "message": {"type": "string", "description": "What the sketch says after the edit (its solve)."},
    },
    "required": ["sketch", "added", "removed", "message"],
    "additionalProperties": False,
}
APPLY_PARAMS: dict[str, Any] = {
    "type": "object",
    "properties": {
        "constraints": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "type": {"type": "string", "description": "The constraint's type, as its command names it: horizontal_vertical, coincident, tangent, equal, parallel, perpendicular, fix, midpoint, concentric, collinear, curvature, symmetric, or an add-on's."},
                    "refs": REFS,
                },
                "required": ["type", "refs"],
                "additionalProperties": False,
            },
            "description": "The constraints proposed, applied in this order.",
        },
        "all_or_nothing": {"type": "boolean", "default": False, "description": "One refused takes every one back, and the command is refused with its error; otherwise the rest are applied and each refused one is reported."},
    },
    "required": ["constraints"],
    "additionalProperties": False,
}  # fmt: skip
_IDS = {"type": "array", "items": {"type": "string"}}
_PROPOSED = {"index": {"type": "integer", "description": "Its place in the list given, from 0."}, "type": {"type": "string"}, "refs": _IDS}
APPLY_RESULT: dict[str, Any] = {
    "type": "object",
    "properties": {
        "sketch": {"type": "string"},
        "taken": {"type": "array", "items": {"type": "object", "properties": {**_PROPOSED, "added": _IDS, "removed": _IDS}, "required": ["index", "type", "refs", "added", "removed"], "additionalProperties": False},
                  "description": "Each constraint applied: its index in the list, its type, its refs and the ids it added and removed."},
        "refused": {"type": "array", "items": {"type": "object", "properties": {**_PROPOSED, "error": {"type": "object", "format": "data", "description": "The refusal's error object."}}, "required": ["index", "type", "refs", "error"], "additionalProperties": False},
                    "description": "Each constraint refused: its index, its type, its refs and its error object."},
        "message": {"type": "string"},
    },
    "required": ["sketch", "taken", "refused", "message"],
    "additionalProperties": False,
}  # fmt: skip
DIMENSION_TYPES = ["distance", "distance_x", "distance_y", "angle", "radius", "diameter"]
DIMENSION_PARAMS: dict[str, Any] = {
    "type": "object",
    "properties": {
        "type": {"type": "string", "enum": DIMENSION_TYPES, "description": "Aligned (distance), Horizontal (distance_x), Vertical (distance_y), Angle, Radius or Diameter, as the Dimension tool's cursor zone picks it."},
        "refs": {"type": "array", "items": {"type": "string", "format": "handle", "kinds": ["entity", "point"]}, "description": "What it measures: two points (L1.start, L1.end), a point and a line, two lines, a circle or an arc (C1; C1.center to its centre)."},
        "text": {"type": "array", "format": "point", "description": "Where its text goes, in sketch millimetres (the placement click); left out, the text stands at its anchor."},
        "quadrant": {"type": "integer", "minimum": 0, "maximum": 3, "default": 0, "description": "An angle's quadrant between its two lines, as the cursor chose it."},
        "driven": {"type": "boolean", "default": False, "description": "Made driven from the start (right-click Driven before placing): it shows the measured value in parentheses."},
        "diametral": {"type": "boolean", "default": False, "description": "Diameter to a centreline: the value is twice the distance."},
        "value": {"type": "string", "description": "A value as typed in its box (a value in the design's unit, an expression, a parameter's name); it becomes its expression. Left out, it keeps the measured value."},
        "over_constrained": {"type": "string", "enum": ["driven", "refuse"], "default": "driven", "description": "A dimension that would over-constrain the sketch: made driven with the sketch's words (driven), or not made and refused with sketch.dimension.over_constrained (refuse)."},
    },
    "required": ["type", "refs"],
    "additionalProperties": False,
}  # fmt: skip
DIMENSION = {"type": "string", "format": "handle", "kinds": ["dimension"], "description": "The dimension: its id (d1) or its name."}
DIMENSION_RESULT: dict[str, Any] = {
    "type": "object",
    "properties": {
        "sketch": {"type": "string"},
        "dimension": {"type": "string", "description": "The dimension's id."},
        "driven": {"type": "boolean"},
        "message": {"type": "string", "description": "What the sketch says after the edit."},
    },
    "required": ["sketch", "dimension", "driven", "message"],
    "additionalProperties": False,
}
SET_PARAMS: dict[str, Any] = {
    "type": "object",
    "properties": {
        "dimension": DIMENSION,
        "value": {
            "type": "string",
            "description": "What is typed in the value box: a value, a unit, an expression or another dimension's name; it becomes the dimension's expression.",
        },
        "sketch": {
            "type": "string",
            "description": "The sketch it belongs to; left out, the sketch being edited (a finished sketch's shown dimension is set by naming its sketch).",
        },
    },
    "required": ["dimension", "value"],
    "additionalProperties": False,
}
TOGGLE_PARAMS: dict[str, Any] = {"type": "object", "properties": {"dimension": DIMENSION}, "required": ["dimension"], "additionalProperties": False}
MOVE_PARAMS: dict[str, Any] = {
    "type": "object",
    "properties": {
        "dimension": DIMENSION,
        "offset": {
            "type": "array",
            "format": "point",
            "description": "Where the text sits from the dimension's anchor, in sketch millimetres, as the sketch saves it.",
        },
    },
    "required": ["dimension", "offset"],
    "additionalProperties": False,
}

OVER_CONSTRAINED = (
    "The dimension would over-constrain the sketch: that measure is already set by the other constraints and dimensions, "
    "so it was not made. Make it driven, or delete or change one of them first."
)


def _refused(editor: SketchEditor, label: str) -> Exception:
    """A constraint the editor refused, coded by what it said."""
    words = editor.message or f"{label} cannot be added"
    code = getattr(words, "code", "")  # by its code: since item E9 the words name the constraints
    if code == "sketch.constraint.redundant":
        return coded(SketchError(words), code, params=("refs",), ids=getattr(words, "error_ids", ()))
    if code in ("sketch.edit.unsolved", REACH, "design.check"):  # a commit's own refusal keeps its code (item E9), the reach's and the switch's too (E25)
        # and what is at fault with its fix, where the refusal names them (a Tangent whose touching ends the constraint would part, item E22)
        return coded(SketchError(words), code, params=("refs",), ids=getattr(words, "error_ids", ()), fixes=fixes_of(words))
    # the item it conflicts with, and the fix the editor found for it (item E6b)
    return coded(SketchError(words), "sketch.constraint.conflict", params=("refs",), ids=getattr(words, "error_ids", ()), fixes=fixes_of(words))


def _check_refs(sketch: Any, refs: list[str], name: str = "refs") -> None:
    for ref in refs:
        if ref not in sketch.entities and not sketch.is_point_ref(ref):
            raise coded(SketchError(f"There is nothing called {ref} in this sketch"), "handle.gone", params=(name,), ids=(ref,))


def constraint_operation(type_name: str):
    """The ``execute`` of ``sketch.constraint.<type_name>``: one constraint written from the picks as its tool writes
    it (Fix on several items fixes them all in one commit), or a coded refusal; the editor commits it."""

    def execute(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
        editor = ctx.session.active_sketch
        spec = ctx.registry.sketch_constraint(type_name).spec
        picks = [str(r) for r in params["refs"]]
        sketch = editor.sketch
        _check_refs(sketch, picks)
        _working_copy_way_back(ctx.session, editor)
        before = set(sketch.constraints)
        if spec.type == "fix" and len(picks) > 1:  # Fix on a selection of several items: all of them, one commit
            try:
                done = editor.fix_items(picks)
            except SketchError as exc:
                if "code" in vars(exc):  # a refusal with its own code (an answer given for another trial): kept, never the picks'
                    raise
                raise coded(exc, "command.params.invalid", params=("refs",)) from None
        else:
            refs = spec.refs_for(sketch, picks)
            if refs is None:
                explained = spec.explain(sketch, picks) if spec.explain is not None and len(picks) == spec.picks else ""
                kinds = ", ".join(k or "?" for k in (kind_of(sketch, i) for i in picks))
                raise coded(SketchError(explained or f"{spec.label} does not apply to {kinds}"), "command.params.invalid", params=("refs",))
            done = editor.add_constraint(spec, refs)
        if not done:
            raise _refused(editor, spec.label)
        after = set(editor.sketch.constraints)
        return {
            "sketch": editor.name,
            "added": [i for i in editor.sketch.constraints if i not in before],
            "removed": sorted(before - after),
            "message": editor.message,
        }

    execute.__name__ = f"execute_constraint_{type_name}"
    return execute


def execute_apply(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """A proposed set of constraints in one transaction: each applied in turn, a refused one reported with its error
    object; with ``all_or_nothing`` the first refusal is the command's and takes back every one applied before it."""
    editor = ctx.session.active_sketch
    _working_copy_way_back(ctx.session, editor)
    proposals = list(params["constraints"])
    taken: list[dict[str, Any]] = []
    refused: list[dict[str, Any]] = []
    for index, proposal in enumerate(proposals):
        type_name, refs = str(proposal["type"]), [str(r) for r in proposal["refs"]]
        try:
            try:
                command = ctx.registry.command(ctx.registry.sketch_constraint(type_name).command_id)
            except KeyError:
                raise coded(SketchError(f"There is no constraint type {type_name!r}"), "command.params.invalid", params=("constraints",)) from None
            if command.execute is None:
                raise coded(SketchError(f"{command.label} has no typed form"), "command.not_executable", params=("constraints",))
            done = command.execute(ctx, {"refs": refs})  # the constraint's own operation, inside this one transaction
        except Exception as exc:  # noqa: BLE001 - each refusal is reported with its error object
            error = error_of(exc)
            if error.code in (INTERNAL, KERNEL):
                raise  # a fault, not a refusal: the whole command fails and is taken back
            if params["all_or_nothing"]:
                words = f"Constraint {index + 1} of {len(proposals)} ({type_name}) was refused, so none was applied: {error.message}"
                raise coded(SketchError(words), error.code, params=("constraints",), ids=error.ids) from None
            refused.append({"index": index, "type": type_name, "refs": refs, "error": error.to_dict()})
            continue
        taken.append({"index": index, "type": type_name, "refs": refs, "added": done["added"], "removed": done["removed"]})
    return {"sketch": editor.name, "taken": taken, "refused": refused, "message": editor.report.message}


def execute_dimension(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """The Dimension tool's placement click: the dimension of that type on those references, its text where the
    click was, created at the measured value (reference 10.1); then the value typed, if any."""
    editor = ctx.session.active_sketch
    sketch = editor.sketch
    kind, refs = str(params["type"]), [str(r) for r in params["refs"]]
    if not refs or len(refs) > 2:
        raise coded(SketchError("A dimension measures one or two picks"), "command.params.invalid", params=("refs",))
    _check_refs(sketch, refs)
    quadrant, diametral, driven = int(params["quadrant"]), bool(params["diametral"]), bool(params["driven"])
    offset = None
    try:  # references that do not fit the type (a circle's ends) are the caller's values refused
        if kind in ("distance_x", "distance_y"):  # as ``add_dimension`` orders them, so the text's anchor is the one it draws
            if len(refs) == 1:
                refs = [f"{refs[0]}.start", f"{refs[0]}.end"]
            refs = order_refs_for_extent(sketch, kind, refs)
        if params.get("text") is not None:
            anchor = anchor_for(kind)(sketch, Dimension("new", kind, refs, 0.0, quadrant=quadrant, diametral=diametral))
            offset = (float(params["text"][0]) - anchor[0], float(params["text"][1]) - anchor[1])
    except SketchError as exc:
        raise coded(exc, "command.params.invalid", params=("refs",)) from None
    asked: list[bool] = []

    def refuse() -> bool:  # the question a window would ask, answered no: nothing is made
        asked.append(True)
        return False

    _working_copy_way_back(ctx.session, editor)
    try:
        dimension = editor.add_dimension(
            kind, refs, quadrant=quadrant, text_offset=offset, driven=driven, diametral=diametral,
            confirm_driven=refuse if params["over_constrained"] == "refuse" else None,
        )  # fmt: skip
    except SketchError as exc:  # nothing between the picks to measure; a refusal with its own code keeps it (item E14)
        if vars(exc).get("code"):  # given at its raise (``coded``), not the class's general one
            raise
        raise coded(exc, "command.params.invalid", params=("refs",)) from None
    if dimension is None:
        if asked:
            driven_one = Fix("sketch.dimension", {**{k: v for k, v in params.items() if k != "value"}, "driven": True}, "create it driven")
            by = tuple(editor.over_constrained_by)  # item E9: what already sets the measure, named
            words = OVER_CONSTRAINED.replace("the other constraints and dimensions", editor.words_for(by, refs)) if by else OVER_CONSTRAINED
            raise coded(SketchError(words), "sketch.dimension.over_constrained", params=("refs",), ids=by, fixes=(driven_one,))
        raise coded(SketchError(editor.message or "The dimension could not be added"), refusal_code(editor.message, "sketch.edit.unsolved"))
    words = editor.message  # a dimension made driven says so
    if params.get("value") is not None:  # the value typed, as the value box's Enter sets it; one made driven refuses it
        set_words = str(execute_set(ctx, {"dimension": dimension.id, "value": str(params["value"])})["message"])
        words = words or set_words
    made = editor.sketch.dimensions[dimension.id]
    return {"sketch": editor.name, "dimension": made.id, "driven": bool(made.driven), "message": words}


def dimension_of(editor: SketchEditor, given: str) -> str:
    """A dimension of the sketch by its id or its name, or ``handle.gone``."""
    dimensions = editor.sketch.dimensions
    if given in dimensions:
        return given
    named = [d.id for d in dimensions.values() if d.parameter_name == given]
    if len(named) == 1:
        return named[0]
    raise coded(SketchError(f"There is no dimension {given} in {editor.name}"), "handle.gone", params=("dimension",), ids=(given,))


def _editor_for(ctx: ExecuteContext, name: str | None) -> tuple[SketchEditor, bool]:
    """The open sketch's editor, or for a finished sketch named ``name`` an editor made for this edit alone (the
    value box over a shown dimension outside the sketch, reference 10.2), which the caller leaves afterwards. With no
    sketch open, the editor the window made for that sketch and lends for this edit (``Session.sketch_on_loan``, item
    E14b) is the one: its look and its worker's answer are that editor's, and the window leaves it."""
    from jjcad.plugins.sketch.feature import SketchFeature

    session = ctx.session
    active = session.active_sketch if session.mode == "sketch" else None
    if name is None or (active is not None and active.name == name):
        if active is None:
            raise coded(
                SketchError("Name the sketch the dimension belongs to (sketch), or edit that sketch first"), "command.params.invalid", params=("sketch",)
            )
        return active, False
    lent = getattr(session, "sketch_on_loan", None)
    if lent is not None and active is None and lent.name == name and any(f is lent.feature for f in session.document.features):
        return lent, False
    feature = next((f for f in session.document.features if f.name == name and isinstance(f, SketchFeature)), None)
    if feature is None:
        raise coded(SketchError(f"There is no sketch called {name}"), "handle.gone", params=("sketch",), ids=(name,))
    return SketchEditor(session, feature), True


def execute_set(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """The value box's Enter (reference 10.1, 10.4): a driving dimension given a value, a unit, an expression or
    another dimension's name; one undo step."""
    editor, temporary = _editor_for(ctx, params.get("sketch"))
    try:
        dimension_id = dimension_of(editor, str(params["dimension"]))
        if not temporary:
            _working_copy_way_back(ctx.session, editor)
        try:
            done = editor.set_dimension_expression(dimension_id, str(params["value"]))
        except SketchError as exc:
            if editor.sketch.dimensions[dimension_id].driven:  # a driven dimension shows the measured value
                raise coded(exc, "sketch.dimension.driven", params=("value",), ids=(dimension_id,)) from None
            raise
        except (KeyError, ValueError) as exc:  # a value out of the dimension's range, a name that does not read
            if getattr(exc, "code", None) is not None:
                raise
            raise coded(SketchError(str(exc)), "expression.invalid", params=("value",)) from None
        if not done:
            words = editor.message or f"{dimension_id} could not be set"
            code = "sketch.dimension.flips" if getattr(words, "code", "") == "sketch.dimension.flips" else refusal_code(words, "sketch.edit.unsolved")  # E10, E25
            raise coded(SketchError(words), code, params=("value",), ids=(dimension_id,))
        made = editor.sketch.dimensions[dimension_id]
        return {"sketch": editor.name, "dimension": dimension_id, "driven": bool(made.driven), "message": editor.message}
    finally:
        if temporary:
            editor.leave()


def execute_toggle_driven(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """Toggle Driven and Toggle Driving (reference 10.3): driving to driven flattens the expression to the value;
    driven to driving is refused when the sketch would be over-constrained."""
    editor = ctx.session.active_sketch
    dimension_id = dimension_of(editor, str(params["dimension"]))
    _working_copy_way_back(ctx.session, editor)
    if not editor.toggle_driven(dimension_id):
        raise coded(SketchError(editor.message), "sketch.dimension.over_constrained", params=("dimension",), ids=(dimension_id,))
    made = editor.sketch.dimensions[dimension_id]
    return {"sketch": editor.name, "dimension": dimension_id, "driven": bool(made.driven), "message": editor.message}


def execute_move(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """A dimension's text dragged and let go (reference 10.2): where it sits from its anchor; one undo step."""
    editor = ctx.session.active_sketch
    dimension_id = dimension_of(editor, str(params["dimension"]))
    offset = (float(params["offset"][0]), float(params["offset"][1]))
    _working_copy_way_back(ctx.session, editor)
    editor.set_dimension_offset(dimension_id, offset)
    if tuple(editor.sketch.dimensions[dimension_id].text_offset or ()) != offset:  # the commit was refused
        raise coded(SketchError(editor.message or f"{dimension_id}'s text could not be moved"), refusal_code(editor.message, "sketch.edit.unsolved"), ids=(dimension_id,))
    made = editor.sketch.dimensions[dimension_id]
    return {"sketch": editor.name, "dimension": dimension_id, "driven": bool(made.driven), "message": editor.message}


__all__ = [
    "APPLY_PARAMS", "APPLY_RESULT", "CONSTRAINT_PARAMS", "CONSTRAINT_RESULT", "DIMENSION_PARAMS", "DIMENSION_RESULT", "MOVE_PARAMS",
    "SET_PARAMS", "TOGGLE_PARAMS", "constraint_operation", "dimension_of", "execute_apply", "execute_dimension",
    "execute_move", "execute_set", "execute_toggle_driven",
]  # fmt: skip
