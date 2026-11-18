"""A drag let go, the palette's Linetype and its check boxes as typed operations (Phase 2.5 item E5e; API 1.30).

``sketch.drag`` is a drag of the sketch's geometry let go (reference 6.9): the item pressed (a curve, a point such as
``L1.end``, or a selected spline's handle end such as ``S1#t0``), where it was pressed (``start``) and the path's
sampled points (``path``), the last where it was let go. Its ``execute`` replays the path, one solve a point as the
window's frames made them, and ends in one commit and one undo step, so the same values give the same sketch with no
window; a point let go on another point within a drawing tool's snap distance at the given zoom (``scale``, the
millimetres per pixel) is joined to it in the same step (chunk 6b item F24), unless ``join`` is false (Ctrl held). The
window's drag is the collector: it moves the working copy frame by frame with the editor's cheap solve and hands the
path it went along to ``invoke``, whose ``execute`` finishes the drag in progress when its path is the one given (the
same solves, already made) and replays the path otherwise. A spline's handle is a grip: its drag is this operation's.

``sketch.linetype`` is the palette's Linetype (2.1): the linetype new geometry takes, and the entities given (the
selection the palette read) converted to it in one undo step. ``sketch.option`` is one of the palette's check boxes,
saved with the sketch with no undo step, as Show Dimensions is (item E5a). The linetype for new geometry and an option
are each put back when the transaction they were set in is taken back (``Session.outside_undo``).

A refusal carries a code: a name not in the sketch ``handle.gone``, a value that does not fit
``command.params.invalid``, a drag the sketch will not start (a pattern's lone copy, the origin) ``sketch.refused``, and
one whose result will not solve (a join that conflicts) ``sketch.edit.unsolved``, each with the sketch's words; a
refused drag leaves the working copy as the design holds it."""

from __future__ import annotations

from typing import Any

from jjcad.api import ExecuteContext, coded
from jjcad.core.sketch.model import LINETYPES, SketchError
from jjcad.plugins.sketch.create_ops import _working_copy_way_back

PALETTE_KEYS = ["grid", "snap_grid", "show_profile", "show_points", "show_dimensions", "show_constraints", "show_construction"]
POINT = {"type": "array", "format": "point"}


def _object(properties: dict[str, Any], required: list[str]) -> dict[str, Any]:
    return {"type": "object", "properties": properties, "required": required, "additionalProperties": False}


DRAG_PARAMS = _object(
    {
        "item": {
            "type": "string",
            "format": "handle",
            "kinds": ["entity", "point", "spline_handle"],
            "description": "What was pressed: a curve (L1), a point (L1.end, C1.center, a sketch point) or a selected spline's handle end (S1#t0).",
        },
        "start": {**POINT, "description": "Where it was pressed, in sketch millimetres."},
        "path": {
            "type": "array",
            "items": POINT,
            "description": "The places the drag went through, in sketch millimetres and in order, one solve each; the last is where it was let go.",
        },
        "scale": {
            "type": "number",
            "description": "The millimetres per pixel at the last place: a point let go this near another point (a drawing tool's snap distance) is joined to it. Left out, nothing is joined.",
        },
        "join": {
            "type": "boolean",
            "default": True,
            "description": "False when Ctrl was held at the last move or at the release: the point stays where it was let go, joined to nothing.",
        },
    },
    ["item", "start", "path"],
)
DRAG_RESULT = _object(
    {
        "sketch": {"type": "string"},
        "item": {"type": "string"},
        "moved": {"type": "boolean", "description": "False when nothing moved: no step is taken."},
        "joined": {"type": "string", "description": "The point the dragged point was joined to, or empty."},
        "message": {"type": "string", "description": "What the sketch says after the drag (its solve)."},
    },
    ["sketch", "item", "moved", "joined", "message"],
)
LINETYPE_PARAMS = _object(
    {
        "linetype": {"type": "string", "enum": list(LINETYPES), "description": "Normal, Construction or Centerline: what new geometry is drawn as."},
        "entities": {
            "type": "array",
            "items": {"type": "string", "format": "handle", "kinds": ["entity"]},
            "default": [],
            "description": "The entities converted to it in one undo step (the palette hands its selection); left out, only new geometry's linetype changes.",
        },
    },
    ["linetype"],
)
LINETYPE_RESULT = _object(
    {
        "sketch": {"type": "string"},
        "linetype": {"type": "string"},
        "changed": {"type": "array", "items": {"type": "string"}, "description": "The entities converted, by id."},
    },
    ["sketch", "linetype", "changed"],
)
OPTION_PARAMS = _object(
    {
        "option": {"type": "string", "enum": PALETTE_KEYS, "description": "The palette's check box: Sketch Grid, Snap to grid, Show Profile, Show Points, Show Dimensions, Show Constraints or Show Construction Geometries."},
        "value": {"type": "boolean", "description": "Ticked or not."},
    },
    ["option", "value"],
)  # fmt: skip
OPTION_RESULT = _object({"sketch": {"type": "string"}, "option": {"type": "string"}, "value": {"type": "boolean"}}, ["sketch", "option", "value"])


def _point(given: Any, name: str) -> tuple[float, float]:
    try:
        x, y = given
        return float(x), float(y)
    except (TypeError, ValueError):
        raise coded(SketchError(f"{name} is not a place: give it as [x, y] in millimetres"), "command.params.invalid", params=(name,)) from None


def _known(sketch: Any, item: str) -> None:
    """``handle.gone`` for a name the sketch does not hold: an entity, a point of one, or a spline's handle end."""
    owner = item.split("#", 1)[0] if "#" in item else item
    if owner in sketch.entities or sketch.is_origin(item) or ("#" not in item and sketch.is_point_ref(item)):
        return
    raise coded(SketchError(f"There is nothing called {item} in this sketch to drag"), "handle.gone", params=("item",), ids=(item,))


def execute_drag(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """A drag let go (reference 6.9): the path's solves, then one commit and one undo step, the join with it (F24)."""
    editor = ctx.session.active_sketch
    item = str(params["item"])
    start = _point(params["start"], "start")
    path = [_point(place, f"path[{i}]") for i, place in enumerate(params["path"])]
    if not path:
        raise coded(SketchError("Give the places the drag went through: at least the one where it was let go"), "command.params.invalid", params=("path",))
    scale = float(params["scale"]) if params.get("scale") is not None else None
    join = bool(params.get("join", True))
    live = editor.drag
    # the window's drag in progress, its path the one given: its solves are made already, as a replay would make them
    taken = live is not None and live.item == item and tuple(live.start) == start and list(editor.drag_path) == path
    _working_copy_way_back(ctx.session, editor)
    if not taken:
        if live is not None:
            editor.cancel_drag()
        _known(editor.sketch, item)
        try:
            editor.begin_drag(item, start)
        except SketchError as exc:
            raise coded(exc, "sketch.refused", params=("item",), ids=(item,)) from None
        last = len(path) - 1
        for i, place in enumerate(path):
            editor.drag_to(place, scale if i == last else None, ctrl=not join)
    drop = editor.drop.ref if join and editor.drop is not None and editor.drop.ref is not None else ""
    report = editor.end_drag(join=join)
    if report is None:
        return {"sketch": editor.name, "item": item, "moved": False, "joined": "", "message": editor.message}
    if report.status in ("failed", "degenerate"):
        raise coded(SketchError(report.message or editor.message or "The sketch refused the drag"), "sketch.edit.unsolved", ids=(item,))
    return {"sketch": editor.name, "item": item, "moved": True, "joined": drop, "message": report.message or ""}


def execute_linetype(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """The palette's Linetype (reference 2.1): new geometry's, and the entities given converted in one undo step."""
    editor = ctx.session.active_sketch
    linetype = str(params["linetype"])
    entities = [str(e) for e in params.get("entities", [])]
    for i, entity in enumerate(entities):
        if entity not in editor.sketch.entities:
            raise coded(SketchError(f"There is no entity called {entity} in this sketch"), "handle.gone", params=(f"entities[{i}]",), ids=(entity,))
    _working_copy_way_back(ctx.session, editor)
    changed = [e for e in entities if editor.sketch.entities[e].linetype != linetype]
    report = editor.set_linetype(linetype, entities)
    if report is not None and report.status in ("failed", "degenerate"):
        raise coded(SketchError(report.message or "The sketch refused the linetype"), "sketch.edit.unsolved", ids=tuple(changed))
    return {"sketch": editor.name, "linetype": linetype, "changed": changed}


def execute_option(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """A palette check box (reference 2.1): saved with the sketch, no undo step; a transaction taken back puts it back."""
    editor = ctx.session.active_sketch
    key, value = str(params["option"]), bool(params["value"])
    editor.set_option(key, value)
    return {"sketch": editor.name, "option": key, "value": value}


__all__ = [
    "DRAG_PARAMS", "DRAG_RESULT", "LINETYPE_PARAMS", "LINETYPE_RESULT", "OPTION_PARAMS", "OPTION_RESULT", "PALETTE_KEYS",
    "execute_drag", "execute_linetype", "execute_option",
]  # fmt: skip
