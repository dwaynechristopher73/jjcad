"""The typed records of the sketch plugin's commands (Phase 2.5 item E1a; API 1.18): each command's permission class,
its kind and what it needs, in one table the plugin's ``activate`` hands to ``PluginContext.describe_commands``. The
classes are ``jjcad.core.registry.PERMISSIONS``' (read: nothing but the view, the selection and the window's layout
changes; edit: the open design or JJ CAD's own preferences change, and Undo or the same dialog takes it back;
destructive: Undo cannot bring it back; external: a file outside JJ CAD's own folder is written); item E4 enforces
them. ``operation``: the command does work of its own; ``ui``: a switch, a dialog's shell or a key that acts inside a
running tool. A parameter schema is added to a row by the item that gives the command its ``execute`` (E3a, E5a to
E5f)."""

from __future__ import annotations

from typing import Any

from jjcad.api import command_record as record
from jjcad.api import overwrites
from jjcad.plugins.sketch import constraint_ops as cops
from jjcad.plugins.sketch import edit_ops as eops
from jjcad.plugins.sketch import file_ops as fops
from jjcad.plugins.sketch import spline_tools
from jjcad.plugins.sketch import modify_ops as mops
from jjcad.plugins.sketch.create_ops import OPERATIONS, RESULT, TEXT_PARAMS

# The canvas tools: each gathers its points and values on the canvas and ends in one edit of the sketch.
_TOOLS = (
    "arc", "arc.center", "arc.tangent", "circle", "circle.2point", "circle.2tangent", "circle.3point", "circle.3tangent", "ellipse", "line",
    "point", "polygon", "polygon.edge", "polygon.inscribed", "rectangle", "rectangle.3point", "rectangle.center", "slot", "slot.3point_arc",
    "slot.center_point", "slot.center_point_arc", "slot.overall", "spline", "spline.insert_fit_point", "text",
    "break", "extend", "fillet", "mirror", "move", "offset", "pattern.circular", "pattern.rectangular", "scale", "trim",
    "dimension",
)  # fmt: skip
_CONSTRAINTS = (
    "coincident",
    "collinear",
    "concentric",
    "curvature",
    "equal",
    "fix",
    "horizontal_vertical",
    "midpoint",
    "parallel",
    "perpendicular",
    "symmetric",
    "tangent",
)
# One edit of the sketch being edited, with nothing to gather but the selection.
_EDITS = (
    "delete_coincident",
    "toggle_construction",
    "toggle_driven",
    "text.explode",
    "offset.add_dimension",
    "spline.open_close",
    "spline.curvature_handle",
)
# A dialog's shell, opened by its tool: the dialog gathers the values, the tool's command does the work.
_DIALOGS = (
    "mirror.dialog",
    "move.dialog",
    "offset.dialog",
    "pattern.circular.dialog",
    "pattern.rectangular.dialog",
    "scale.dialog",
    "text.dialog",
    "text.edit",
    "spline.comb_setup",
)
# The Dimension tool's right-click choices and the keys that act inside a running tool.
_WITHIN = ("dimension.center_tangent", "dimension.diametral", "dimension.driven", "dimension.lock_aligned", "dimension.lock_horizontal", "dimension.lock_vertical",
           "dimension.radius_diameter", "accept", "cancel_tool", "ok_tool")  # fmt: skip

def _object(properties: dict[str, Any], required: list[str]) -> dict[str, Any]:
    return {"type": "object", "properties": properties, "required": required, "additionalProperties": False}


SKETCH = {"type": "string", "description": "The sketch's name, as the Browser and the timeline show it (Sketch1)."}
NAMED = _object({"name": {"type": "string", "description": "The sketch's name."}}, ["name"])
COUNT_PARAMS = _object(
    {"job": {"type": "string", "description": "A finished sketch.count job of this session (the window's own route): its count is taken; without it the count is made at once."}},
    [],
)
COUNTED = _object(
    {"status": {"type": "string", "description": "How the sketch solved: ok, failed or degenerate."},
     "dof": {"type": "integer", "description": "The sketch's degrees of freedom, every piece counted."}},
    ["status", "dof"],
)
CREATE_PARAMS = _object(
    {"plane": {"type": "string", "description": "The plane to sketch on: an origin plane, XY, XZ or YZ, or a flat face's handle (F:Box1:top)."}},
    ["plane"],
)
SHOW_PARAMS = _object(
    {"sketch": SKETCH, "shown": {"type": "boolean", "default": True, "description": "Whether the sketch's dimensions show outside it once it is finished."}},
    ["sketch"],
)
SHOW_RESULT = _object({"sketch": {"type": "string"}, "shown": {"type": "boolean"}}, ["sketch", "shown"])

RECORDS: dict[str, dict[str, Any]] = {
    **{f"sketch.{name}": record("operation", "edit", "design", "sketch") for name in _TOOLS},
    # item E5b: the create tools' typed operations (``create_ops``): the tool collects the places and the values
    **{command: record("operation", "edit", "design", "sketch", params=params, result=RESULT) for command, (_label, params) in OPERATIONS.items()},
    "sketch.text": record("operation", "edit", "design", "sketch", params=TEXT_PARAMS, result=RESULT),
    **{f"sketch.constraint.{name}": record("operation", "edit", "design", "sketch") for name in _CONSTRAINTS},
    **{f"sketch.{name}": record("operation", "edit", "design", "sketch") for name in _EDITS},
    # item E5c: the constraints and dimensions (``constraint_ops``): each tool collects its picks, the value box its text
    **{f"sketch.constraint.{name}": record("operation", "edit", "design", "sketch", params=cops.CONSTRAINT_PARAMS, result=cops.CONSTRAINT_RESULT) for name in _CONSTRAINTS},
    "sketch.constraints.apply": record("operation", "edit", "design", "sketch", params=cops.APPLY_PARAMS, result=cops.APPLY_RESULT),
    "sketch.dimension": record("operation", "edit", "design", "sketch", params=cops.DIMENSION_PARAMS, result=cops.DIMENSION_RESULT),
    "sketch.dimension.set": record("operation", "edit", "design", params=cops.SET_PARAMS, result=cops.DIMENSION_RESULT),
    "sketch.dimension.move": record("operation", "edit", "design", "sketch", params=cops.MOVE_PARAMS, result=cops.DIMENSION_RESULT),
    "sketch.toggle_driven": record("operation", "edit", "design", "sketch", params=cops.TOGGLE_PARAMS, result=cops.DIMENSION_RESULT, collects="selection"),
    **{f"sketch.{name}": record("ui", "edit", "sketch", "window") for name in _DIALOGS},
    # item E5d: the modify tools (``modify_ops``): each tool or dialog collects its picks and values; a right-click entry
    # and the X key collect the selection
    **{f"sketch.{name}": record("operation", "edit", "design", "sketch", params=params, result=mops.RESULT) for name, params in (
        ("trim", mops.TRIM_PARAMS), ("extend", mops.EXTEND_PARAMS), ("break", mops.BREAK_PARAMS), ("fillet", mops.FILLET_PARAMS),
        ("offset", mops.OFFSET_PARAMS), ("mirror", mops.MIRROR_PARAMS), ("pattern.rectangular", mops.RECTANGULAR_PARAMS),
        ("pattern.circular", mops.CIRCULAR_PARAMS), ("scale", mops.SCALE_PARAMS), ("move", mops.MOVE_PARAMS),
        ("spline.insert_fit_point", mops.INSERT_FIT_POINT_PARAMS),
        # the Edit Text dialog collects: its OK runs the command with what it read
        ("text.edit", mops.EDIT_TEXT_PARAMS),
    )},
    **{f"sketch.{name}": record("operation", "edit", "design", "sketch", params=params, result=mops.RESULT, collects="selection") for name, params in (
        ("offset.add_dimension", mops.ADD_OFFSET_DIMENSION_PARAMS), ("toggle_construction", mops.TOGGLE_CONSTRUCTION_PARAMS),
        ("delete_coincident", mops.DELETE_COINCIDENT_PARAMS), ("spline.open_close", mops.OPEN_CLOSE_PARAMS),
        ("spline.curvature_handle", mops.CURVATURE_HANDLE_PARAMS), ("text.explode", mops.EXPLODE_PARAMS),
    )},  # fmt: skip
    **{f"sketch.{name}": record("ui", "edit", "sketch", "window") for name in _WITHIN},
    # item E5e (``edit_ops``): the window's drag collects the path; the palette its Linetype with the selection, and its
    # check boxes (saved with the sketch, no undo step, as Show Dimensions)
    "sketch.drag": record("operation", "edit", "design", "sketch", params=eops.DRAG_PARAMS, result=eops.DRAG_RESULT),
    "sketch.linetype": record("operation", "edit", "design", "sketch", params=eops.LINETYPE_PARAMS, result=eops.LINETYPE_RESULT),
    "sketch.option": record("operation", "edit", "design", "sketch", params=eops.OPTION_PARAMS, result=eops.OPTION_RESULT),
    # item E5a: its plane is picked in the view, the collector; the typed form takes it by name
    "sketch.create": record("operation", "edit", "design", params=CREATE_PARAMS, result=NAMED, collects="view"),
    "sketch.edit": record("operation", "edit", "design", params=_object({"sketch": SKETCH}, ["sketch"]), result=NAMED, collects="selection"),
    "sketch.finish": record("operation", "edit", "design", "sketch", result=NAMED),
    # item E5f (``file_ops``): each dialog collects the file and the values; Insert reads a file and changes the design,
    # Export writes the file its path names (the class asks before one is written over, decision 307)
    "sketch.insert_dxf": record("operation", "edit", "design", params=fops.INSERT_DXF_PARAMS, result=fops.INSERT_RESULT, collects="window"),
    "sketch.insert_svg": record("operation", "edit", "design", params=fops.INSERT_SVG_PARAMS, result=fops.INSERT_RESULT, collects="window"),
    "sketch.export_dxf": record("operation", "external", "design", params=fops.EXPORT_DXF_PARAMS, result=fops.EXPORT_RESULT, collects="window", at_risk=overwrites("path", "drawing")),
    "sketch.export_svg": record("operation", "external", "design", params=fops.EXPORT_SVG_PARAMS, result=fops.EXPORT_RESULT, collects="window", at_risk=overwrites("path", "drawing")),
    "sketch.look_at": record("operation", "read", "sketch", "view", result=NAMED),
    # a large sketch's freedoms counted on the person's ask: the report and the colours change, nothing saved (item E14)
    "sketch.count_freedoms": record("operation", "read", "sketch", params=COUNT_PARAMS, result=COUNTED, collects="window"),
    # the comb is display state, saved nowhere: class read (item E5f, S99); the right-click entry collects the selection
    "sketch.spline.comb": record("operation", "read", "sketch", params=spline_tools.COMB_PARAMS, result=spline_tools.COMB_RESULT, collects="selection"),
    # saved with the sketch (show_dimensions_outside), and marks the design changed; Undo never sees it (item E5a)
    "sketch.show_dimensions": record("operation", "edit", "design", params=SHOW_PARAMS, result=SHOW_RESULT),
    "parameters.change": record("ui", "edit", "design", "window"),  # the Parameters dialog: its rows do the edits
    "view.sketch_palette": record("ui", "read", "sketch", "window", idempotent=False),
}

from jjcad.plugins.sketch.examples import EXAMPLES  # noqa: E402 - the examples name these records' commands


def _with_examples(records: dict[str, dict[str, Any]], examples: dict[str, dict[str, Any]]) -> None:
    """Each record given its example of valid values and the start it needs (item E5f, ``CommandSpec.example``)."""
    for command_id, given in examples.items():
        records[command_id] = {**records[command_id], "example": given}


_with_examples(RECORDS, EXAMPLES)
