"""Built-in sketch plugin (Phase 2). Chunk 1: the ``Sketch`` feature with
regeneration, profiles and stable edge names; Create Sketch with the plane
pick; the contextual Sketch tab with Line (L), 2-Point Rectangle (R),
Center Diameter Circle (C) and Finish Sketch; Edit Sketch; the marking
menu's sketch wedges; the overlay painter. Registered through the public
API like any add-on (rule 2).
"""

from __future__ import annotations

from jjcad.api import Plugin, PluginContext, Session
from jjcad.core.sketch.constraints import BUILTIN_SPECS, ConstraintSpec, kind_of
from jjcad.core.sketch.dimension_display import BUILTIN_DIMENSION_SPECS
from jjcad.core.sketch.model import SketchError
from jjcad.plugins.sketch import controller as ctl
from jjcad.plugins.sketch.constraint_tools import constraint_tool_factory
from jjcad.plugins.sketch.feature import SketchFeature
from jjcad.plugins.sketch.painter import SketchPainter
from jjcad.plugins.sketch.palette import SketchPalette
from jjcad.plugins.sketch.tools import CircleTool, LineTool, RectangleTool

NOT_IN_SKETCH = "Create or edit a sketch first"
NO_TOOL = "No sketch tool is running"


def in_sketch(session: Session):
    return True if session.mode == "sketch" else NOT_IN_SKETCH


def tool_running(session: Session):
    editor = session.active_sketch
    return True if session.mode == "sketch" and editor is not None and editor.tool is not None else NO_TOOL


def create_sketch(session: Session) -> None:
    ctl.controller(session).start_plane_pick()


def finish_sketch(session: Session) -> None:
    if session.mode != "sketch":
        raise SketchError(NOT_IN_SKETCH)
    ctl.controller(session).finish()


def edit_sketch(session: Session, feature_name: str | None = None) -> None:
    """Edit Sketch from the Browser or the timeline (``feature_name``), or
    the one sketch selected in the Browser."""
    document = session.document
    if feature_name is None:
        candidates = [s[len("sketch:"):] for s in session.selection if s.startswith("sketch:")]
        if len(candidates) != 1:
            raise SketchError("Select one sketch in the Browser to edit it")  # unreachable from the UI: can_edit_sketch says it first
        feature_name = candidates[0]
    for feature in document.features:
        if feature.name == feature_name and isinstance(feature, SketchFeature):
            ctl.controller(session).enter(feature)
            return
    raise SketchError(f"There is no sketch called {feature_name}")


def _tool_command(tool_id: str):
    def run(session: Session) -> None:
        c = ctl.controller(session)
        if session.mode != "sketch":
            c.start_plane_pick(pending_tool=tool_id)  # the tool key outside a sketch starts Create Sketch first
            return
        c.start_tool(tool_id)

    run.__name__ = f"sketch_{tool_id.replace('.', '_')}"
    return run


def cancel_tool(session: Session) -> None:
    ctl.controller(session).cancel_tool()


def ok_tool(session: Session) -> None:
    ctl.controller(session).ok_tool()


def accept(session: Session) -> None:
    """Enter: ends the running tool (section 4); nothing otherwise."""
    if session.mode == "sketch" and session.active_sketch is not None:
        session.active_sketch.enter()


def delete_coincident(session: Session) -> None:
    """Right-click Delete Coincident on a chain joint (reference 6.8, 14.9)."""
    if session.mode != "sketch" or session.active_sketch is None:
        raise SketchError(NOT_IN_SKETCH)
    session.active_sketch.delete_coincident()


def toggle_construction(session: Session) -> None:
    """X: Normal / Construction on the selection (reference 2.4)."""
    if session.mode != "sketch" or session.active_sketch is None:
        raise SketchError(NOT_IN_SKETCH)
    session.active_sketch.toggle_construction()


def look_at(session: Session) -> None:
    """The palette's Look At: the camera faces the sketch plane (reference 2.1)."""
    if session.mode != "sketch" or session.active_sketch is None:
        raise SketchError(NOT_IN_SKETCH)
    ctl.controller(session).look_at(session.active_sketch)


def _sketch_option(key: str):
    def get(session: Session) -> bool:
        editor = session.active_sketch
        return bool(editor.option(key)) if editor is not None else False

    def set_(session: Session, value: bool) -> None:
        editor = session.active_sketch
        if session.mode != "sketch" or editor is None:
            raise SketchError(NOT_IN_SKETCH)
        editor.set_option(key, bool(value))

    return get, set_


def _auto_look_at(session: Session) -> bool:
    return bool(session.preferences.get("auto_look_at_sketch"))


def _set_auto_look_at(session: Session, value: bool) -> None:
    session.preferences.set("auto_look_at_sketch", bool(value))


# The palette's check boxes (reference 2.1, defaults per U6), in their order.
PALETTE_OPTIONS = (
    ("grid", "Sketch Grid", "Show the grid on the sketch plane (spacing follows the zoom)"),
    ("snap_grid", "Snap to grid", "Snap the cursor to the grid (saved now, in use from chunk 4)"),
    ("show_profile", "Show Profile", "Shade closed profiles; off also skips profile picking"),
    ("show_points", "Show Points", "Show the hollow dots at free endpoints"),
    ("show_dimensions", "Show Dimensions", "Show sketch dimensions (nothing to show until chunk 3)"),
    ("show_constraints", "Show Constraints", "Show the constraint badges"),
    ("show_construction", "Show Construction Geometries", "Show construction geometry"),
)


def _has_entity_selected(session: Session) -> bool:
    editor = session.active_sketch
    return session.mode == "sketch" and editor is not None and any(i in editor.sketch.entities for i in editor.selection)


def can_edit_sketch(session: Session):
    """Edit Sketch from the Browser needs one sketch selected there (the key and the search say so in the status bar)."""
    candidates = [s for s in session.selection if s.startswith("sketch:")]
    return True if len(candidates) == 1 else "Select one sketch in the Browser to edit it"


def can_delete_coincident(session: Session):
    if session.mode != "sketch" or session.active_sketch is None:
        return NOT_IN_SKETCH
    return True if _has_joint_selected(session) else "Select one chain joint (a point joined to another) to delete its coincident"


def _has_joint_selected(session: Session) -> bool:
    editor = session.active_sketch
    if session.mode != "sketch" or editor is None:
        return False
    points = [i for i in editor.selection if "." in i]
    return len(points) == 1 and bool(editor.coincident_at(points[0]))


def _valid_for_selection(spec: ConstraintSpec):
    """The marking menu's context list shows only the constraints valid for
    the pre-selection (reference section 8)."""

    def when(session: Session) -> bool:
        editor = session.active_sketch
        if session.mode != "sketch" or editor is None or editor.tool is not None:
            return False
        items = [i for i in editor.selection if kind_of(editor.sketch, i) is not None]
        if not items or len(items) != len(editor.selection):
            return False
        return spec.refs_for(editor.sketch, items) is not None

    return when


class SketchPlugin(Plugin):
    name = "sketch"
    version = "0.1.0"

    def activate(self, ctx: PluginContext) -> None:
        ctx.register_feature(SketchFeature)
        ctx.register_command("sketch.create", "Create Sketch", create_sketch, "Sketch", icon="sketch", tooltip="Start a sketch on an origin plane or a flat face")
        ctx.register_command("sketch.finish", "Finish Sketch", finish_sketch, "Sketch", icon="check", tooltip="Leave the sketch and keep it", enabled=in_sketch, repeatable=False)
        ctx.register_command("sketch.edit", "Edit Sketch", edit_sketch, "Sketch", icon="sketch", tooltip="Edit the selected sketch", repeatable=False, enabled=can_edit_sketch)
        ctx.register_command("sketch.line", "Line", _tool_command("line"), "Sketch", icon="sketch-line", tooltip="Draw lines; click points, press-drag for a tangent arc", shortcut="L")
        ctx.register_command("sketch.rectangle", "2-Point Rectangle", _tool_command("rectangle"), "Sketch", icon="sketch-rectangle", tooltip="Draw a rectangle from two corners", shortcut="R")
        ctx.register_command("sketch.circle", "Center Diameter Circle", _tool_command("circle"), "Sketch", icon="sketch-circle", tooltip="Draw a circle from its centre and a point on it", shortcut="C")
        ctx.register_command("sketch.cancel_tool", "Cancel", cancel_tool, "Sketch", icon="x", tooltip="Stop the running tool and drop the entity in progress", enabled=tool_running, repeatable=False)
        ctx.register_command("sketch.ok_tool", "OK", ok_tool, "Sketch", icon="check", tooltip="End the running tool", enabled=tool_running, repeatable=False)
        ctx.register_command("sketch.accept", "Accept", accept, "Sketch", hidden=True, repeatable=False, shortcut="Return", enabled=in_sketch)
        ctx.register_sketch_tool("line", "sketch.line", LineTool)
        ctx.register_sketch_tool("rectangle", "sketch.rectangle", RectangleTool)
        ctx.register_sketch_tool("circle", "sketch.circle", CircleTool)
        # The Constraints panel (reference 9.1, 9.2): one tool per spec, no keys, each
        # registered through the API like an add-on's (rule 2); the marking menu's
        # context list offers the ones valid for the selection (section 8).
        ctx.register_panel("sketch.constraints", "Constraints", tab="sketch", order=2)
        for order, spec in enumerate(BUILTIN_SPECS):
            command_id = f"sketch.constraint.{spec.type}"
            tool_id = f"constraint.{spec.type}"
            ctx.register_command(command_id, spec.label, _tool_command(tool_id), "Sketch", icon=spec.icon, tooltip=spec.tooltip, enabled=in_sketch)
            ctx.register_sketch_tool(tool_id, command_id, constraint_tool_factory(spec))
            ctx.register_sketch_constraint(spec.type, spec, command_id)
            ctx.add_to_panel("sketch.constraints", command_id, order)
        # Dimension types (API 1.8): the six built-in types registered like an add-on's (rule 2).
        for spec in BUILTIN_DIMENSION_SPECS:
            ctx.register_sketch_dimension(spec.type, spec)
        ctx.register_command("sketch.delete_coincident", "Delete Coincident", delete_coincident, "Sketch", icon="x", tooltip="Take a chain joint apart", enabled=can_delete_coincident, repeatable=False)
        ctx.register_command("sketch.look_at", "Look At", look_at, "Sketch", icon="sketch", tooltip="Turn the camera to face the sketch plane", enabled=in_sketch, repeatable=False)
        ctx.register_command("sketch.toggle_construction", "Normal / Construction", toggle_construction, "Sketch", icon="vector", tooltip="Make the selected geometry construction (dashed, bounds no profile) or normal again; with nothing selected, flip the linetype for new geometry", shortcut="X", enabled=in_sketch, repeatable=False)
        # Solid tab: Create Sketch is the first button of Create (reference section 1).
        ctx.add_to_panel("solid.create", "sketch.create", 0)
        # The contextual Sketch tab, shown alone while a sketch is open.
        ctx.register_toolbar_tab("sketch", "Sketch", workspace="design", order=0, context="sketch", finish_command="sketch.finish")
        ctx.register_panel("sketch.create", "Create", tab="sketch", order=0)
        for order, command_id in enumerate(("sketch.line", "sketch.rectangle", "sketch.circle")):
            ctx.add_to_panel("sketch.create", command_id, order)
        # Marking menu (plan 1.2, answer 14): Finish Sketch on S while a sketch is
        # open, Delete in the list under the ring; Cancel and OK on W and E while a tool runs.
        ctx.register_marking_menu_item("s", "sketch.finish", context="sketch")
        ctx.register_marking_menu_item("list", "edit.delete", context="sketch")
        ctx.register_marking_menu_item("list", "sketch.delete_coincident", context="sketch", when=_has_joint_selected)
        ctx.register_marking_menu_item("list", "sketch.toggle_construction", context="sketch", when=_has_entity_selected)
        for spec in BUILTIN_SPECS:  # after Delete: the constraints valid for the pre-selection (section 8)
            ctx.register_marking_menu_item("list", f"sketch.constraint.{spec.type}", context="sketch", when=_valid_for_selection(spec))
        ctx.register_marking_menu_item("w", "sketch.cancel_tool", context="sketch_command")
        ctx.register_marking_menu_item("e", "sketch.ok_tool", context="sketch_command")
        ctx.register_canvas_overlay("sketch", SketchPainter, order=0)
        # The Sketch Palette (reference 2.1, answer 9): a right-docked region whose
        # check boxes are registered through the API like an add-on's (rule 2).
        ctx.register_region("sketch_palette", "right_dock", SketchPalette, "Sketch Palette", order=1)
        ctx.register_palette_option("auto_look_at_sketch", "Auto look at sketch", _auto_look_at, _set_auto_look_at, order=0, tooltip="Face the plane on entering a sketch and restore the camera on Finish (a preference)")
        for order, (key, label, tooltip) in enumerate(PALETTE_OPTIONS, start=1):
            getter, setter = _sketch_option(key)
            ctx.register_palette_option(key, label, getter, setter, order=order, tooltip=tooltip)
