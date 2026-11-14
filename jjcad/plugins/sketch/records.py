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
    "spline.comb",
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

RECORDS: dict[str, dict[str, Any]] = {
    **{f"sketch.{name}": record("operation", "edit", "design", "sketch") for name in _TOOLS},
    **{f"sketch.constraint.{name}": record("operation", "edit", "design", "sketch") for name in _CONSTRAINTS},
    **{f"sketch.{name}": record("operation", "edit", "design", "sketch") for name in _EDITS},
    **{f"sketch.{name}": record("ui", "edit", "sketch", "window") for name in _DIALOGS},
    **{f"sketch.{name}": record("ui", "edit", "sketch", "window") for name in _WITHIN},
    "sketch.create": record("operation", "edit", "design", "view"),  # its plane is picked in the view
    "sketch.edit": record("operation", "edit", "design"),
    "sketch.finish": record("operation", "edit", "design", "sketch"),
    "sketch.insert_dxf": record("operation", "edit", "design"),  # reads a file, changes the design
    "sketch.insert_svg": record("operation", "edit", "design"),
    "sketch.export_dxf": record("operation", "external", "design"),
    "sketch.export_svg": record("operation", "external", "design"),
    "sketch.look_at": record("operation", "read", "sketch", "view"),
    "sketch.show_dimensions": record("operation", "edit", "design"),  # saved with the sketch (show_dimensions_outside), and marks the design changed
    "parameters.change": record("ui", "edit", "design", "window"),  # the Parameters dialog: its rows do the edits
    "view.sketch_palette": record("ui", "read", "sketch", "window", idempotent=False),
}
