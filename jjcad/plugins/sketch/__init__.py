"""Built-in sketch plugin (Phase 2). Chunk 1: the ``Sketch`` feature with
regeneration, profiles and stable edge names; Create Sketch with the plane
pick; the contextual Sketch tab with Line (L), 2-Point Rectangle (R),
Center Diameter Circle (C) and Finish Sketch; Edit Sketch; the marking
menu's sketch wedges; the overlay painter. Registered through the public
API like any add-on (rule 2).
"""

from __future__ import annotations

from jjcad.api import Plugin, PluginContext, Session
from jjcad.core.sketch.model import SketchError
from jjcad.plugins.sketch import controller as ctl
from jjcad.plugins.sketch.feature import SketchFeature
from jjcad.plugins.sketch.painter import SketchPainter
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
            raise SketchError("Select one sketch in the Browser to edit it")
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

    run.__name__ = f"sketch_{tool_id}"
    return run


def cancel_tool(session: Session) -> None:
    ctl.controller(session).cancel_tool()


def ok_tool(session: Session) -> None:
    ctl.controller(session).ok_tool()


def accept(session: Session) -> None:
    """Enter: ends the running tool (section 4); nothing otherwise."""
    if session.mode == "sketch" and session.active_sketch is not None:
        session.active_sketch.enter()


class SketchPlugin(Plugin):
    name = "sketch"
    version = "0.1.0"

    def activate(self, ctx: PluginContext) -> None:
        ctx.register_feature(SketchFeature)
        ctx.register_command("sketch.create", "Create Sketch", create_sketch, "Sketch", icon="sketch", tooltip="Start a sketch on an origin plane or a flat face")
        ctx.register_command("sketch.finish", "Finish Sketch", finish_sketch, "Sketch", icon="check", tooltip="Leave the sketch and keep it", enabled=in_sketch, repeatable=False)
        ctx.register_command("sketch.edit", "Edit Sketch", edit_sketch, "Sketch", icon="sketch", tooltip="Edit the selected sketch", repeatable=False)
        ctx.register_command("sketch.line", "Line", _tool_command("line"), "Sketch", icon="sketch-line", tooltip="Draw lines; click points, press-drag for a tangent arc", shortcut="L")
        ctx.register_command("sketch.rectangle", "2-Point Rectangle", _tool_command("rectangle"), "Sketch", icon="sketch-rectangle", tooltip="Draw a rectangle from two corners", shortcut="R")
        ctx.register_command("sketch.circle", "Center Diameter Circle", _tool_command("circle"), "Sketch", icon="sketch-circle", tooltip="Draw a circle from its centre and a point on it", shortcut="C")
        ctx.register_command("sketch.cancel_tool", "Cancel", cancel_tool, "Sketch", icon="x", tooltip="Stop the running tool and drop the entity in progress", enabled=tool_running, repeatable=False)
        ctx.register_command("sketch.ok_tool", "OK", ok_tool, "Sketch", icon="check", tooltip="End the running tool", enabled=tool_running, repeatable=False)
        ctx.register_command("sketch.accept", "Accept", accept, "Sketch", hidden=True, repeatable=False, shortcut="Return", enabled=in_sketch)
        ctx.register_sketch_tool("line", "sketch.line", LineTool)
        ctx.register_sketch_tool("rectangle", "sketch.rectangle", RectangleTool)
        ctx.register_sketch_tool("circle", "sketch.circle", CircleTool)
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
        ctx.register_marking_menu_item("w", "sketch.cancel_tool", context="sketch_command")
        ctx.register_marking_menu_item("e", "sketch.ok_tool", context="sketch_command")
        ctx.register_canvas_overlay("sketch", SketchPainter, order=0)
