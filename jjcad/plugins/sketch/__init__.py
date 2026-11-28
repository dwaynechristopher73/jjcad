"""Built-in sketch plugin (Phase 2). Chunk 1: the ``Sketch`` feature with
regeneration, profiles and stable edge names; Create Sketch with the plane
pick; the contextual Sketch tab with Line (L), 2-Point Rectangle (R),
Center Diameter Circle (C) and Finish Sketch; Edit Sketch; the marking
menu's sketch wedges; the overlay painter. Chunk 2: the constraint tools,
the palette options. Chunk 3: the dimension types (API 1.8), Sketch
Dimension (D) with its right-click overrides, Toggle Driven / Driving.
Registered through the public API like any add-on (rule 2).
"""

from __future__ import annotations

from jjcad.api import AddFeature, ExecuteContext, Plugin, PluginContext, Session, coded
from jjcad.core.errors import worded_error
from jjcad.core.sketch.constraints import BUILTIN_SPECS, ConstraintSpec, kind_of
from jjcad.core.sketch.dimension_display import BUILTIN_DIMENSION_SPECS
from jjcad.core.sketch.editor import SketchEditor
from jjcad.core.sketch.entity_types import BUILTIN as BUILTIN_ENTITIES
from jjcad.core.sketch.model import Sketch, SketchError
from jjcad.core.sketch.profiles import ORIGIN_PLANES, plane_from_params
from jjcad.core.sketch.snaps import BUILTIN_FINDERS
from jjcad.plugins.sketch import (
    comb_dialog,
    constraint_ops,
    create_ops,
    edit_ops,
    export_tools,
    file_ops,
    insert_svg_tools,
    insert_tools,
    mirror_tools,
    modify_ops,
    move_tools,
    offset_tools,
    pattern_tools,
    scale_tools,
    spline_tools,
    text_tools,
)
from jjcad.plugins.sketch import controller as ctl
from jjcad.plugins.sketch.arc_tools import CenterPointArcTool, TangentArcTool, ThreePointArcTool
from jjcad.plugins.sketch.constraint_tools import constraint_tool_factory
from jjcad.plugins.sketch.dimension_tool import DimensionTool, active_dimension_tool
from jjcad.plugins.sketch.ellipse_tools import EllipseTool
from jjcad.plugins.sketch.feature import SketchFeature
from jjcad.plugins.sketch.modify_tools import BreakTool, ExtendTool, FilletTool, TrimTool
from jjcad.plugins.sketch.painter import SketchPainter
from jjcad.plugins.sketch.palette import SketchPalette
from jjcad.plugins.sketch.parameters_panel import ParametersPanel
from jjcad.plugins.sketch.polygon_tools import CircumscribedPolygonTool, EdgePolygonTool, InscribedPolygonTool
from jjcad.plugins.sketch.help import HELP
from jjcad.plugins.sketch.records import RECORDS
from jjcad.plugins.sketch.shape_tools import (
    CenterRectangleTool,
    PointTool,
    ThreePointCircleTool,
    ThreePointRectangleTool,
    ThreeTangentCircleTool,
    TwoPointCircleTool,
    TwoTangentCircleTool,
)
from jjcad.plugins.sketch.slot_tools import (
    CenterPointArcSlotTool,
    CenterPointSlotTool,
    CenterToCenterSlotTool,
    OverallSlotTool,
    ThreePointArcSlotTool,
)
from jjcad.plugins.sketch.tools import CircleTool, LineTool, RectangleTool, say_refusal
from jjcad.solver.backend import create_backend

NOT_IN_SKETCH = "Create or edit a sketch first"

# The Create panel's sub-type groups (reference 5.2, 5.3; API 1.9 ``register_tool_subtype``):
# (group, tool ID, command ID, label, icon, tooltip, tool class or None for one registered elsewhere)
# The command line's aliases (chunk 4 item 13, API 1.9; plan departure 1): AutoCAD's where it has one
# (LINE L, CIRCLE C, RECTANG REC, ARC A, POINT PO, POLYGON POL, ELLIPSE EL, SPLINE SPL), D for Sketch
# Dimension as the plan lists it, T for Text, SLOT spelled out (AutoCAD has no slot).
COMMAND_ALIASES = (
    ("L", "sketch.line"), ("C", "sketch.circle"), ("REC", "sketch.rectangle"), ("A", "sketch.arc"), ("D", "sketch.dimension"),
    ("PO", "sketch.point"), ("POL", "sketch.polygon"), ("EL", "sketch.ellipse"), ("SPL", "sketch.spline"), ("T", "sketch.text"),
    ("SLOT", "sketch.slot"),
    # the modify tools (chunk 5, plan departure 40): AutoCAD's FILLET F, TRIM TR, EXTEND EX, BREAK BR, OFFSET O, MIRROR MI, SCALE SC, MOVE M
    ("F", "sketch.fillet"), ("TR", "sketch.trim"), ("EX", "sketch.extend"), ("BR", "sketch.break"), ("O", "sketch.offset"),
    ("MI", "sketch.mirror"), ("SC", "sketch.scale"), ("M", "sketch.move"),
    # the patterns (chunk 5 item 7, departure 40): AutoCAD's ARRAY AR (rectangular) and ARRAYPOLAR ARP (circular)
    ("AR", "sketch.pattern.rectangular"), ("ARP", "sketch.pattern.circular"),
)

# The Constraints panel's order, on the row and in its drop-down: Fusion's Sketch tab (decision 263, Autodesk's
# picture of it in SKT-3D-SKETCH)
CONSTRAINT_ROW = (
    "horizontal_vertical", "coincident", "tangent", "equal", "parallel", "perpendicular",
    "fix", "midpoint", "concentric", "collinear", "symmetric", "curvature",
)

SUBTYPES = (
    ("rectangle", "rectangle", "sketch.rectangle", "2-Point Rectangle", "sketch-rectangle", "", None),
    ("rectangle", "rectangle.3point", "sketch.rectangle.3point", "3-Point Rectangle", "sketch-rectangle-3point", "Draw a rectangle from a corner, the next corner (its turn) and its height", ThreePointRectangleTool),
    ("rectangle", "rectangle.center", "sketch.rectangle.center", "Center Rectangle", "sketch-rectangle-center", "Draw a rectangle from its centre and a corner, with construction diagonals and a centre point", CenterRectangleTool),
    ("circle", "circle", "sketch.circle", "Center Diameter Circle", "sketch-circle", "", None),
    ("circle", "circle.2point", "sketch.circle.2point", "2-Point Circle", "sketch-circle-2point", "Draw a circle from the two ends of a diameter", TwoPointCircleTool),
    ("circle", "circle.3point", "sketch.circle.3point", "3-Point Circle", "sketch-circle-3point", "Draw a circle through three points", ThreePointCircleTool),
    ("circle", "circle.2tangent", "sketch.circle.2tangent", "2-Tangent Circle", "sketch-circle-2tangent", "Pick two lines, then a point or a radius: a circle touching both", TwoTangentCircleTool),
    ("circle", "circle.3tangent", "sketch.circle.3tangent", "3-Tangent Circle", "sketch-circle-3tangent", "Pick three lines: the circle touching all three nearest the picks", ThreeTangentCircleTool),
    ("arc", "arc.3point", "sketch.arc", "3-Point Arc", "sketch-arc-3point", "Draw an arc from its two ends and a point on it", ThreePointArcTool),
    ("arc", "arc.center", "sketch.arc.center", "Center Point Arc", "sketch-arc-center", "Draw an arc from its centre and first end; the sweep follows the cursor", CenterPointArcTool),
    ("arc", "arc.tangent", "sketch.arc.tangent", "Tangent Arc", "sketch-arc-tangent", "Draw an arc leaving the end of a line or an arc along it", TangentArcTool),
    ("polygon", "polygon.circumscribed", "sketch.polygon", "Circumscribed Polygon", "sketch-polygon-circumscribed", "Draw a regular polygon from its centre; the radius reaches the middle of a side", CircumscribedPolygonTool),
    ("polygon", "polygon.inscribed", "sketch.polygon.inscribed", "Inscribed Polygon", "sketch-polygon-inscribed", "Draw a regular polygon from its centre; the radius reaches a corner", InscribedPolygonTool),
    ("polygon", "polygon.edge", "sketch.polygon.edge", "Edge Polygon", "sketch-polygon-edge", "Draw a regular polygon from one side's two ends, then the side it goes", EdgePolygonTool),
    ("slot", "slot.center_to_center", "sketch.slot", "Center to Center Slot", "sketch-slot-center-to-center", "Draw a slot from its two arc centres, then its width", CenterToCenterSlotTool),
    ("slot", "slot.overall", "sketch.slot.overall", "Overall Slot", "sketch-slot-overall", "Draw a slot from its two outer ends, then its width", OverallSlotTool),
    ("slot", "slot.center_point", "sketch.slot.center_point", "Center Point Slot", "sketch-slot-center-point", "Draw a slot from its centre and one arc centre, then its width", CenterPointSlotTool),
    ("slot", "slot.3point_arc", "sketch.slot.3point_arc", "3-Point Arc Slot", "sketch-slot-3point-arc", "Draw a curved slot from its two end centres and a point on its arc, then its width", ThreePointArcSlotTool),
    ("slot", "slot.center_point_arc", "sketch.slot.center_point_arc", "Center Point Arc Slot", "sketch-slot-center-point-arc", "Draw a curved slot from its arc centre and two end centres, then its width", CenterPointArcSlotTool),
)
NO_TOOL = "No sketch tool is running"


def in_sketch(session: Session):
    return True if session.mode == "sketch" else NOT_IN_SKETCH


def tool_running(session: Session):
    editor = session.active_sketch
    return True if session.mode == "sketch" and editor is not None and editor.tool is not None else NO_TOOL


def no_tool_running(session: Session) -> bool:
    """What lights the Select panel's icon (decision 268): a sketch is open and no sketch tool runs in it."""
    return session.mode == "sketch" and session.active_sketch is not None and session.active_sketch.tool is None


def create_sketch(session: Session, plane: str | None = None) -> None:
    """Create Sketch's collector (item E5a): the plane pick on the canvas, whose pick goes to the typed
    ``sketch.create`` (``SketchController.create_on``). With ``plane`` (``Session.run``'s old form) the typed run."""
    if plane is not None:
        session.invoke("sketch.create", {"plane": plane})
        return
    ctl.controller(session).start_plane_pick()


def finish_sketch(session: Session) -> None:
    """Finish Sketch by its old name (``Session.run``): the typed operation."""
    session.invoke("sketch.finish", {})


def edit_sketch(session: Session, sketch: str | None = None) -> None:
    """Edit Sketch's collector (item E5a): the one sketch selected in the Browser, handed to the typed
    ``sketch.edit``; the Browser and the timeline name their sketch and invoke it directly. ``sketch`` is
    ``Session.run``'s old form, under the typed parameter's name, so its check reads it."""
    if sketch is None:
        candidates = [s[len("sketch:"):] for s in session.selection if s.startswith("sketch:")]
        if len(candidates) != 1:
            raise SketchError("Select one sketch in the Browser to edit it")  # unreachable from the UI: can_edit_sketch says it first
        sketch = candidates[0]
    session.invoke("sketch.edit", {"sketch": sketch})


def plane_of(text: str) -> dict:
    """A sketch's plane from its name: an origin plane (XY, XZ, YZ) or a planar face's handle (``F:Box1:top``)."""
    if text in ORIGIN_PLANES:
        return {"kind": "origin", "name": text}
    if text.startswith("F:"):
        return {"kind": "face", "id": text}
    raise coded(SketchError(f"{text!r} is not a plane to sketch on: XY, XZ, YZ or a flat face's handle (F:Box1:top)"), "handle.invalid", params=("plane",))


def plane_text(plane: dict) -> str:
    """The plane a picked or saved plane dict names, as ``sketch.create`` takes it."""
    return str(plane.get("name", "XY")) if plane.get("kind") == "origin" else str(plane.get("id", ""))


def _sketch_feature(session: Session, name: str) -> SketchFeature:
    for feature in session.document.features:
        if feature.name == name and isinstance(feature, SketchFeature):
            return feature
    raise coded(SketchError(f"There is no sketch called {name}"), "handle.gone", params=("sketch",))


def _open_feature(session: Session) -> SketchFeature | None:
    editor = session.active_sketch if session.mode == "sketch" else None
    return getattr(editor, "feature", None)


def _keep_way_back(session: Session, preview: bool = False) -> None:
    """The open sketch as it stands, put back if the transaction this runs in is taken back (the item's review,
    blocker 1): Create, Edit and Finish Sketch change which sketch is open, which no undo step holds, so a preview or a
    failed batch would otherwise leave the window in a sketch that is gone, or out of one it was in.

    A ``preview`` opens and leaves sketches at the session alone (``_enter_bare``, ``_leave_bare``), so the steps after
    it see the sketch its commit would see open (the review's round 3, decision 323); its way back puts the very
    editor that was open back as the session's, silently, since the window never heard of the preview (its events are
    dropped), and leaves the editor the preview opened, which stops hearing the session."""
    if session.active_transaction is None:
        return
    before = _open_feature(session)
    mode, editor = session.mode, session.active_sketch
    # the view as it stands, and the camera the open sketch keeps for its Finish: a sketch left and opened again through
    # the controller would otherwise come back on the camera from before it was first opened (the round 3 review's note)
    scene = getattr(session.view, "scene", None) if not preview else None
    camera, kept_camera = (scene.save_camera() if scene is not None else None), getattr(editor, "saved_camera", None)

    def put_back() -> None:
        if preview:
            now = session.active_sketch
            if now is not None and now is not editor:
                now.leave()  # a bare editor of the preview's own: nobody but the session hears it
            session.mode, session.active_sketch = mode, editor
            return
        now = _open_feature(session)
        if now is not before:
            if now is not None:
                _leave(session)
            if before is not None and before in session.document.features:
                _enter(session, before)
                if kept_camera is not None:
                    session.active_sketch.saved_camera = kept_camera
        # every way back puts its own view back, a step that changed no sketch too: they run newest first, so the
        # first step's, the view the transaction started on, is the last put back (the review's round 4, blocker)
        if scene is not None and camera is not None:
            scene.restore_camera(camera)

    session.outside_undo(put_back, design=False)


def _enter_bare(session: Session, feature: SketchFeature) -> None:
    """A preview's Create or Edit Sketch: ``feature`` opened in a bare editor at the session alone, the window's own
    editor, camera and canvas left as they are (the preview's way back puts the session's editor back). The sketch
    already open keeps its editor, as the controller keeps it (the review's round 4, a note)."""
    if session.mode == "sketch" and getattr(session.active_sketch, "feature", None) is feature:
        return
    if session.mode == "sketch":
        _leave_bare(session)
    session.set_selection([])
    session.set_mode("sketch", SketchEditor(session, feature))


def _leave_bare(session: Session) -> None:
    """A preview's Finish Sketch: the session leaves the sketch; the editor stays whole, for the way back."""
    session.set_mode("")


def _enter(session: Session, feature: SketchFeature) -> None:
    """Open ``feature`` for editing: in the window by its sketch controller (the camera, the grid, the canvas's
    interaction); with no view a bare editor, the session in sketch mode. Either way another open sketch is finished
    first and the 3D selection is cleared (chunk 2's Confirm row); the sketch already open keeps its editor and is left
    as it is, the selection with it (the E5a review, round 5, a note)."""
    if session.view is not None:
        ctl.controller(session).enter(feature)
        return
    if session.mode == "sketch" and getattr(session.active_sketch, "feature", None) is feature:
        return  # the sketch already open keeps its editor, as the controller keeps it (the E5a review, round 4)
    if session.mode == "sketch":
        _leave(session)
    editor = SketchEditor(session, feature)
    session.set_selection([])
    session.set_mode("sketch", editor)


def _leave(session: Session) -> None:
    controller = ctl.controller(session)
    if session.view is not None and controller.editor is not None:
        controller.finish()
        return
    editor = session.active_sketch
    if editor is not None:
        editor.leave()
    session.set_mode("")


def execute_create(ctx: ExecuteContext, params: dict) -> dict:
    """Create Sketch (item E5a): a new sketch on ``plane``, opened for editing; a face that is not there is refused
    before anything changes."""
    session = ctx.session
    document, plane = session.document, plane_of(str(params["plane"]))
    plane_from_params(plane, document.bodies, "The sketch")
    feature = SketchFeature(document.next_feature_name("Sketch"), Sketch(plane).to_params())
    _keep_way_back(session, ctx.preview)
    session.push(AddFeature(document, feature))
    # a preview opens it at the session alone, so a later step of the batch sees it open; the window stays as it is
    (_enter_bare if ctx.preview else _enter)(session, feature)
    return {"name": feature.name}


def execute_edit(ctx: ExecuteContext, params: dict) -> dict:
    """Edit Sketch (item E5a): the named sketch opened for editing; as a preview, at the session alone (the E5a
    review, rounds 2 and 3)."""
    feature = _sketch_feature(ctx.session, str(params["sketch"]))
    _keep_way_back(ctx.session, ctx.preview)
    (_enter_bare if ctx.preview else _enter)(ctx.session, feature)
    return {"name": feature.name}


def execute_finish(ctx: ExecuteContext, params: dict) -> dict:
    """Finish Sketch (item E5a): the open sketch kept and left; as a preview, at the session alone."""
    name = getattr(ctx.session.active_sketch, "name", "")
    _keep_way_back(ctx.session, ctx.preview)
    (_leave_bare if ctx.preview else _leave)(ctx.session)
    return {"name": name}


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
    """Right-click Delete Coincident on a chain joint (reference 6.8, 14.9); the collector (item E5d): the selected
    point handed to the typed operation."""
    if session.mode != "sketch" or session.active_sketch is None:
        raise SketchError(NOT_IN_SKETCH)
    points = [i for i in session.active_sketch.selection if "." in i]
    if len(points) != 1:
        raise coded(SketchError("Select one point whose coincident you want to delete"), "command.unavailable")
    say_refusal(session, "sketch.delete_coincident", {"point": points[0]})


def toggle_construction(session: Session) -> None:
    """X: Normal / Construction on the selection (reference 2.4); the collector (item E5d): the selected entities handed
    to the typed operation, none flipping the linetype for new geometry."""
    if session.mode != "sketch" or session.active_sketch is None:
        raise SketchError(NOT_IN_SKETCH)
    editor = session.active_sketch
    say_refusal(session, "sketch.toggle_construction", {"items": [i for i in editor.selection if i in editor.sketch.entities]})


def _given(check):
    """An ``enabled`` check that reads the selection, for a command typed in item E5d: started from a button, a key or
    the right-click list (no values) it judges the selection; run on given values, only that a sketch is being edited,
    the operation judging the values (``CommandSpec.availability`` hands them in)."""

    def when(session: Session, params: dict | None = None):
        return check(session) if params is None else in_sketch(session)

    when.__name__ = f"given_{getattr(check, '__name__', 'check')}"
    return when


PALETTE_OUTSIDE_SKETCH = "The Sketch Palette shows inside a sketch: create or edit a sketch first"


def toggle_palette(session: Session) -> None:
    """The View menu's Sketch Palette, a backup to its title bar (departure 36
    as changed): opens a minimized (or hidden) palette and minimizes an open
    one, while a sketch is open."""
    if session.mode != "sketch":
        raise SketchError(PALETTE_OUTSIDE_SKETCH)
    ui, rid = session.ui, SketchPalette.region_id
    if palette_open(session):
        ui.set_dock_minimized(rid, True)
    else:
        ui.set_dock_minimized(rid, False)
        ui.set_dock_visible(rid, True)


def palette_open(session: Session) -> bool:
    """Shown and not minimized: the View menu entry's tick."""
    ui = session.ui
    return bool(ui is not None and hasattr(ui, "dock_visible") and ui.dock_visible(SketchPalette.region_id) and not ui.dock_minimized(SketchPalette.region_id))


def look_at(session: Session) -> None:
    """The palette's Look At: the camera faces the sketch plane (reference 2.1)."""
    if session.mode != "sketch" or session.active_sketch is None:
        raise SketchError(NOT_IN_SKETCH)
    ctl.controller(session).look_at(session.active_sketch)


def execute_look_at(ctx: ExecuteContext, params: dict) -> dict:
    """The palette's Look At, typed (item E5f): it needs the sketch and the 3D view, and says so with neither."""
    look_at(ctx.session)
    return {"name": ctx.session.active_sketch.name}


def count_freedoms(session: Session) -> None:
    """Count Freedoms (item E14): a sketch too large to diagnose at each change has its degrees of freedom counted on
    the person's ask, in a worker (the ``sketch.count`` job, architecture rule 12) while the window stays live; the
    status bar says so while it runs and gives the count, and the colours follow, unless the sketch changed since. Only
    enabled in a sketch (``in_sketch``)."""
    ctl.controller(session).count_freedoms(session.active_sketch)


def execute_count_freedoms(ctx: ExecuteContext, params: dict) -> dict:
    """Count Freedoms, typed: with ``job`` (the window's own route, a finished ``sketch.count`` job of this session asked
    about the sketch as it stands) that job's count is taken; else the count is made at once, as a replay with no window
    and a typed call make it. The report is the editor's (the record's ``sketch`` need refuses the call outside one)."""
    from jjcad.core.sketch.solve import counted_report

    editor = ctx.session.active_sketch
    job = next((j for j in ctx.session.jobs.all() if j.id == params.get("job")), None) if params.get("job") else None
    if job is not None and job.kind == "sketch.count" and job.done and job.result is not None and (job.params or {}).get("sketch") == editor.sketch.to_params():
        report = editor.take_count(counted_report(job.result))
    else:
        report = editor.count_freedoms()
    return {"status": report.status, "dof": report.dof}


# -- the Dimension tool's right-click overrides (reference 10.1; before the placement click only, 14.12) --
NO_DIMENSION_TOOL = "The Sketch Dimension tool is not placing a dimension"


def _placing_tool(session: Session):
    tool = active_dimension_tool(session)
    if tool is None or not tool.placing:
        raise SketchError(NO_DIMENSION_TOOL)
    return tool


def _offers(check: str):
    def when(session: Session) -> bool:
        tool = active_dimension_tool(session)
        return tool is not None and tool.placing and bool(getattr(tool, check)())

    return when


def _candidate_type(session: Session) -> str:
    tool = active_dimension_tool(session)
    return tool.candidate.type if tool is not None and tool.candidate is not None else ""


def dimension_radius_diameter(session: Session) -> None:
    tool = _placing_tool(session)
    tool.set_radius(_candidate_type(session) != "radius")


def _radius_diameter_label(session: Session) -> str:
    return "Radius" if _candidate_type(session) == "diameter" else "Diameter"


def dimension_driven(session: Session) -> None:
    tool = _placing_tool(session)
    tool.set_driven(not tool.driven)


def _driven_label(session: Session) -> str:
    tool = active_dimension_tool(session)
    return "Driving" if tool is not None and tool.driven else "Driven"


def dimension_center_tangent(session: Session) -> None:
    tool = _placing_tool(session)
    tool.set_tangent(not tool.tangent)


def _center_tangent_label(session: Session) -> str:
    tool = active_dimension_tool(session)
    return "Pick Circle/Arc Center" if tool is not None and tool.tangent else "Pick Circle/Arc Tangent"


def _lock(kind: str):
    def run(session: Session) -> None:
        _placing_tool(session).set_lock(kind)

    run.__name__ = f"dimension_lock_{kind}"
    return run


def dimension_diametral(session: Session) -> None:
    tool = _placing_tool(session)
    tool.set_diametral(not tool.diametral)


def _diametral_label(session: Session) -> str:
    tool = active_dimension_tool(session)
    return "Distance to centreline" if tool is not None and tool.diametral else "Diameter to centreline"


def _selected_dimension(session: Session) -> str | None:
    editor = session.active_sketch
    if session.mode != "sketch" or editor is None or editor.tool is not None:
        return None
    ids = [i for i in editor.selection if i in editor.sketch.dimensions]
    return ids[0] if len(ids) == 1 and len(editor.selection) == 1 else None


def toggle_driven(session: Session) -> None:
    """Right-click Toggle Driven / Toggle Driving on one selected dimension (reference 10.3)."""
    if session.mode != "sketch" or session.active_sketch is None:
        raise SketchError(NOT_IN_SKETCH)
    dimension_id = _selected_dimension(session)
    if dimension_id is None:
        raise SketchError("Select one dimension to toggle it between driven and driving")
    from jjcad.core.execute import CommandRefused
    from jjcad.plugins.sketch.judging import run_judged

    editor = session.active_sketch
    params = {"dimension": dimension_id}

    def go() -> None:
        try:  # the collector (item E5c): the selected dimension, handed to the typed operation
            session.invoke("sketch.toggle_driven", params)
        except CommandRefused as exc:  # its words stay until the next command (decision 60), as the sketch's own did
            editor.message = worded_error(exc.error)
            editor.notify("message")

    # on a piece past the bound, driving is judged by the piece's own count in a worker first (item E14, decision 481)
    run_judged(session, "sketch.toggle_driven", params, go)


def _typed(command_id: str):
    """A typed command's callback: the run with the values given by keyword (item E5c's value box, text drag and
    proposed constraints, which the window hands over with their values)."""

    def callback(session: Session, **params) -> object:
        return session.execute(command_id, params).unwrap()

    callback.__name__ = f"typed_{command_id.replace('.', '_')}"
    return callback


def _toggle_driven_label(session: Session) -> str:
    dimension_id = _selected_dimension(session)
    editor = session.active_sketch
    if dimension_id is not None and editor is not None and editor.sketch.dimensions[dimension_id].driven:
        return "Toggle Driving"
    return "Toggle Driven"


def _has_dimension_selected(session: Session) -> bool:
    return _selected_dimension(session) is not None


def _sketch_option(key: str):
    def get(session: Session) -> bool:
        editor = session.active_sketch
        return bool(editor.option(key)) if editor is not None else False

    def set_(session: Session, value: bool) -> None:
        """The check box's collector (item E5e): its tick handed to ``sketch.option``."""
        editor = session.active_sketch
        if session.mode != "sketch" or editor is None:
            raise SketchError(NOT_IN_SKETCH)
        session.invoke("sketch.option", {"option": key, "value": bool(value)})

    return get, set_


def _auto_look_at(session: Session) -> bool:
    return bool(session.preferences.get("auto_look_at_sketch"))


def _set_auto_look_at(session: Session, value: bool) -> None:
    session.invoke("app.preferences.set", {"auto_look_at_sketch": bool(value)})  # a preference, typed (item E5e)


def _edit_dimension_when_created(session: Session) -> bool:
    return bool(session.preferences.get("edit_dimension_when_created"))


def _set_edit_dimension_when_created(session: Session, value: bool) -> None:
    session.invoke("app.preferences.set", {"edit_dimension_when_created": bool(value)})


def change_parameters(session: Session) -> None:
    """Modify > Change Parameters (reference 10.5): Fusion's Parameters dialog over the canvas, modal (decision 230)."""
    ui = session.ui
    regions = getattr(ui, "regions", {})
    panel = regions.get("parameters") if isinstance(regions, dict) else None
    if panel is None:
        raise SketchError("The Parameters panel is not available in this window")
    panel.show_panel()


def show_dimensions(session: Session, feature_name: str, shown: bool = True) -> None:
    """Show Dimensions by its old name (``Session.run``): the typed operation."""
    session.invoke("sketch.show_dimensions", {"sketch": feature_name, "shown": bool(shown)})


def execute_show_dimensions(ctx: ExecuteContext, params: dict) -> dict:
    """The Browser's right-click Show Dimensions on a sketch row (reference 1, 10.2; item E5a): the dimensions shown
    outside the sketch once it is finished, the sketch's option, saved with the file, with or without the sketch
    open; the palette's Show Dimensions inside the sketch is apart from it (session 4f fix 3). Undo never sees it, as
    before; a transaction that is taken back puts it back (``Session.outside_undo``)."""
    session, name, shown = ctx.session, str(params["sketch"]), bool(params["shown"])
    editor = session.active_sketch if session.mode == "sketch" else None
    if editor is not None and editor.name == name:
        editor.set_option("show_dimensions_outside", shown)
        return {"sketch": name, "shown": shown}
    feature = _sketch_feature(session, name)
    options = dict(feature.params.get("options", {}))
    if options.get("show_dimensions_outside", False) == shown:
        return {"sketch": name, "shown": shown}
    had = "show_dimensions_outside" in options
    old = options.get("show_dimensions_outside")
    options["show_dimensions_outside"] = shown
    feature.params = {**feature.params, "options": options}

    def put_back() -> None:  # the one option, on the params as the rollback left them (the review, blocker 2)
        restored = dict(feature.params.get("options", {}))
        if had:
            restored["show_dimensions_outside"] = old
        else:
            restored.pop("show_dimensions_outside", None)
        feature.params = {**feature.params, "options": restored}
        session.notify("sketch_options")

    session.outside_undo(put_back)
    session.notify("sketch_options")
    return {"sketch": name, "shown": shown}


# The palette's check boxes (reference 2.1, defaults per U6), in their order.
PALETTE_OPTIONS = (
    ("grid", "Sketch Grid", "Show the grid on the sketch plane (spacing follows the zoom)"),
    ("snap_grid", "Snap to grid", "Snap picks to the grid's step (also with the grid hidden); object snaps come first"),
    ("show_profile", "Show Profile", "Shade closed profiles; off also skips profile picking"),
    ("show_points", "Show Points", "Show the hollow dots at free endpoints"),
    ("show_dimensions", "Show Dimensions", "Show sketch dimensions"),
    ("show_constraints", "Show Constraints", "Show the constraint badges"),
    ("show_construction", "Show Construction Geometries", "Show construction geometry"),
)


def _has_entity_selected(session: Session) -> bool:
    editor = session.active_sketch
    return session.mode == "sketch" and editor is not None and any(i in editor.sketch.entities for i in editor.selection)


def can_edit_sketch(session: Session, params=None):
    """Edit Sketch on the sketch it is given (the Browser's and the timeline's double-click and menu name it:
    ``sketch``) needs that sketch to be in the design; from the key and the search it needs one sketch
    selected in the Browser. Either way the reason goes to the status bar (item E1b: checked on every way in)."""
    name = (params or {}).get("sketch")
    if name is not None:
        if any(feature.name == name and isinstance(feature, SketchFeature) for feature in session.document.features):
            return True
        return f"There is no sketch called {name}"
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
        # Entity types (API 1.9): the four built-ins registered like an add-on's (rule 2).
        for spec in BUILTIN_ENTITIES.values():
            ctx.register_sketch_entity(spec.type, spec)
        # Snap finders (API 1.9): the built-ins registered the same way.
        for finder in BUILTIN_FINDERS:
            ctx.register_snap(finder.id, finder.finder, finder.group, finder.order)
        # Item E5a: typed operations; the plane pick and the Browser's selection are their collectors (``collects``)
        ctx.register_command(
            "sketch.create", "Create Sketch", create_sketch, "Sketch", icon="sketch", tooltip="Start a sketch on an origin plane or a flat face", execute=execute_create,
        )
        ctx.register_command(
            "sketch.finish", "Finish Sketch", finish_sketch, "Sketch", icon="check", tooltip="Leave the sketch and keep it", enabled=in_sketch, repeatable=False,
            execute=execute_finish,
        )
        ctx.register_command(
            "sketch.edit", "Edit Sketch", edit_sketch, "Sketch", icon="sketch", tooltip="Edit the selected sketch", repeatable=False, enabled=can_edit_sketch,
            execute=execute_edit,
        )
        # Item E5b: each create tool is the collector of its command's typed operation (``create_ops``)
        ctx.register_command("sketch.line", "Line", _tool_command("line"), "Sketch", icon="sketch-line", tooltip="Draw lines; click points, press-drag for a tangent arc", shortcut="L",
                             execute=create_ops.operation("sketch.line"))
        ctx.register_command("sketch.rectangle", "2-Point Rectangle", _tool_command("rectangle"), "Sketch", icon="sketch-rectangle", tooltip="Draw a rectangle from two corners", shortcut="R",
                             execute=create_ops.operation("sketch.rectangle"))
        ctx.register_command("sketch.circle", "Center Diameter Circle", _tool_command("circle"), "Sketch", icon="sketch-circle", tooltip="Draw a circle from its centre and a point on it", shortcut="C",
                             execute=create_ops.operation("sketch.circle"))
        # The marking menu's Cancel and OK end the running tool from inside it, as Esc and Enter do: no new command (decision 85)
        ctx.register_command("sketch.cancel_tool", "Cancel", cancel_tool, "Sketch", icon="x", tooltip="Stop the running tool and drop the entity in progress", enabled=tool_running, repeatable=False,
                             within_command=True)
        ctx.register_command("sketch.ok_tool", "OK", ok_tool, "Sketch", icon="check", tooltip="End the running tool", enabled=tool_running, repeatable=False,
                             within_command=True)
        ctx.register_command("sketch.accept", "Accept", accept, "Sketch", hidden=True, repeatable=False, shortcut="Return", enabled=in_sketch,
                             within_command=True)  # Enter ends or answers the running tool: no new command (decision 77(c))
        ctx.register_sketch_tool("line", "sketch.line", LineTool)
        ctx.register_sketch_tool("rectangle", "sketch.rectangle", RectangleTool)
        ctx.register_sketch_tool("circle", "sketch.circle", CircleTool)
        # The other rectangles and circles (chunk 4 item 8): one command and tool each, grouped
        # for the Create panel's dropdowns and the palette's Feature Options (API 1.9).
        for order, (group, tool_id, command_id, label, icon_name, tooltip, cls) in enumerate(SUBTYPES):
            if cls is not None:
                ctx.register_command(command_id, label, _tool_command(tool_id), "Sketch", icon=icon_name, tooltip=tooltip, execute=create_ops.operation(command_id))
                ctx.register_sketch_tool(tool_id, command_id, cls)
            ctx.register_tool_subtype(group, tool_id, label, order)
        ctx.register_command("sketch.point", "Point", _tool_command("point"), "Sketch", icon="sketch-point", tooltip="Place sketch points; each click places one, Esc ends",
                             execute=create_ops.operation("sketch.point"))
        ctx.register_command("sketch.ellipse", "Ellipse", _tool_command("ellipse"), "Sketch", icon="sketch-ellipse", tooltip="Draw an ellipse from its centre, an axis end and a point on it",
                             execute=create_ops.operation("sketch.ellipse"))
        ctx.register_sketch_tool("ellipse", "sketch.ellipse", EllipseTool)
        ctx.register_command("sketch.spline", "Fit Point Spline", _tool_command("spline"), "Sketch", icon="sketch-spline", tooltip="Draw a spline through points; click its start to close it or the green check to finish, Enter ends",
                             execute=create_ops.operation("sketch.spline"))
        ctx.register_sketch_tool("spline", "sketch.spline", spline_tools.SplineTool)
        ctx.register_command("sketch.spline.insert_fit_point", "Insert Fit Point", _tool_command("spline_insert"), "Sketch", hidden=True, repeatable=False, enabled=_given(spline_tools.has_one_spline),
                             execute=modify_ops.execute_insert_fit_point)
        ctx.register_sketch_tool("spline_insert", "sketch.spline.insert_fit_point", spline_tools.InsertFitPointTool)
        ctx.register_command("sketch.spline.open_close", "Close Spline", spline_tools.open_close_spline, "Sketch", hidden=True, repeatable=False, dynamic_label=spline_tools.open_close_label,
                             execute=modify_ops.execute_open_close)
        ctx.register_command("sketch.spline.comb", "Toggle Curvature Display", spline_tools.toggle_comb, "Sketch", hidden=True, repeatable=False,
                             execute=spline_tools.execute_comb)
        # Setup Curvature Display (chunk 6b item N17): opened by Toggle Curvature Display turning a comb on
        ctx.register_command(comb_dialog.COMMAND, comb_dialog.TITLE, comb_dialog.comb_setup, "Sketch", hidden=True, repeatable=False)
        ctx.register_command_dialog(comb_dialog.COMMAND, comb_dialog.comb_dialog)
        ctx.register_command("sketch.spline.curvature_handle", "Activate Curvature Handle", spline_tools.curvature_handle, "Sketch", hidden=True, repeatable=False, dynamic_label=spline_tools.curvature_handle_label,
                             execute=modify_ops.execute_curvature_handle)
        ctx.register_sketch_tool("point", "sketch.point", PointTool)
        # Text (chunk 4 item 12; reference 5.11): the tool places the frame, the dialog sits in the
        # Command panel; Edit Text and Explode Text on a selected text's right-click list.
        ctx.register_command("sketch.text", "Text", _tool_command("text"), "Sketch", icon="sketch-text", tooltip="Place text: click two opposite corners of its frame, then type it in the dialog",
                             execute=create_ops.execute_text)
        ctx.register_sketch_tool("text", "sketch.text", text_tools.TextTool)
        ctx.register_command(text_tools.NEW_DIALOG, "Text", text_tools.open_dialog, "Sketch", hidden=True, repeatable=False, within_command=True)
        ctx.register_command_dialog(text_tools.NEW_DIALOG, text_tools.new_dialog)
        ctx.register_command(text_tools.EDIT_DIALOG, "Edit Text", text_tools.open_dialog, "Sketch", hidden=True, repeatable=False, enabled=_given(text_tools.has_one_text),
                             execute=modify_ops.execute_edit_text)  # the dialog collects; its OK runs the edit (item E5d)
        ctx.register_command_dialog(text_tools.EDIT_DIALOG, text_tools.edit_dialog)
        ctx.register_command("sketch.text.explode", "Explode Text", text_tools.explode, "Sketch", hidden=True, repeatable=False, enabled=_given(text_tools.has_one_text),
                             execute=modify_ops.execute_explode_text)
        # Sketch Dimension (D), reference 10.1: one smart tool; its overrides live in the
        # marking menu's context list while it is placing a dimension, and nowhere after (14.12).
        ctx.register_command("sketch.dimension", "Sketch Dimension", _tool_command("dimension"), "Sketch", icon="sketch-dimension", tooltip="Dimension a line, two points, two lines, a circle or an arc; the cursor zone picks the type", shortcut="D",
                             execute=constraint_ops.execute_dimension)
        # item E5c: a dimension's value box, its text's drag and a proposed set of constraints, each one typed edit;
        # the value box and the drag act inside what is running, so no command starts (API 1.10)
        ctx.register_command("sketch.dimension.set", "Set Dimension", _typed("sketch.dimension.set"), "Sketch", hidden=True, repeatable=False, within_command=True,
                             tooltip="Give a dimension a value, an expression or another dimension's name (its value box)", execute=constraint_ops.execute_set)
        ctx.register_command("sketch.dimension.move", "Move Dimension Text", _typed("sketch.dimension.move"), "Sketch", hidden=True, repeatable=False, within_command=True,
                             tooltip="Put a dimension's text where it was dragged", execute=constraint_ops.execute_move)
        # item E5e: a drag let go, the palette's Linetype and its check boxes (``edit_ops``): the window collects
        ctx.register_command("sketch.drag", "Drag", _typed("sketch.drag"), "Sketch", hidden=True, repeatable=False, within_command=True,
                             tooltip="Move sketch geometry or a spline's handle along a path and let it go: one undo step", execute=edit_ops.execute_drag)
        ctx.register_command("sketch.linetype", "Linetype", _typed("sketch.linetype"), "Sketch", hidden=True, repeatable=False, within_command=True,
                             tooltip="Set the linetype new geometry takes and convert the entities given to it", execute=edit_ops.execute_linetype)
        ctx.register_command("sketch.option", "Sketch Palette Option", _typed("sketch.option"), "Sketch", hidden=True, repeatable=False, within_command=True,
                             tooltip="Tick or clear one of the Sketch Palette's check boxes, saved with the sketch", execute=edit_ops.execute_option)
        ctx.register_command("sketch.constraints.apply", "Apply Constraints", _typed("sketch.constraints.apply"), "Sketch", hidden=True, repeatable=False,
                             tooltip="Apply a proposed set of constraints as one undo step, reporting each one refused", execute=constraint_ops.execute_apply)
        ctx.register_sketch_tool("dimension", "sketch.dimension", DimensionTool)
        ctx.register_command("sketch.dimension.radius_diameter", "Radius/Diameter", dimension_radius_diameter, "Sketch", hidden=True, repeatable=False, dynamic_label=_radius_diameter_label)
        ctx.register_command("sketch.dimension.driven", "Driven/Driving", dimension_driven, "Sketch", hidden=True, repeatable=False, dynamic_label=_driven_label)
        ctx.register_command("sketch.dimension.center_tangent", "Pick Circle/Arc Center/Tangent", dimension_center_tangent, "Sketch", hidden=True, repeatable=False, dynamic_label=_center_tangent_label)
        ctx.register_command("sketch.dimension.lock_aligned", "Aligned", _lock("distance"), "Sketch", hidden=True, repeatable=False)
        ctx.register_command("sketch.dimension.lock_horizontal", "Horizontal", _lock("distance_x"), "Sketch", hidden=True, repeatable=False)
        ctx.register_command("sketch.dimension.lock_vertical", "Vertical", _lock("distance_y"), "Sketch", hidden=True, repeatable=False)
        ctx.register_command("sketch.dimension.diametral", "Diameter to centreline", dimension_diametral, "Sketch", hidden=True, repeatable=False, dynamic_label=_diametral_label)
        ctx.register_marking_menu_item("list", "sketch.dimension.radius_diameter", context="sketch_command", when=_offers("offers_radius_diameter"))
        ctx.register_marking_menu_item("list", "sketch.dimension.driven", context="sketch_command", when=_offers("is_placing"))
        ctx.register_marking_menu_item("list", "sketch.dimension.center_tangent", context="sketch_command", when=_offers("offers_center_tangent"))
        for kind in ("aligned", "horizontal", "vertical"):
            ctx.register_marking_menu_item("list", f"sketch.dimension.lock_{kind}", context="sketch_command", when=_offers("offers_lock"))
        ctx.register_marking_menu_item("list", "sketch.dimension.diametral", context="sketch_command", when=_offers("offers_diametral"))
        ctx.register_command("sketch.toggle_driven", "Toggle Driven", toggle_driven, "Sketch", icon="sketch-dimension", tooltip="Make the selected dimension driven (reference only, in parentheses) or driving again", enabled=in_sketch, repeatable=False, dynamic_label=_toggle_driven_label,
                             execute=constraint_ops.execute_toggle_driven)
        ctx.register_marking_menu_item("list", "sketch.toggle_driven", context="sketch", when=_has_dimension_selected)
        # The Constraints panel (reference 9.1, 9.2): one tool per spec, no keys, each
        # registered through the API like an add-on's (rule 2); the marking menu's
        # context list offers the ones valid for the selection (section 8).
        ctx.register_panel("sketch.constraints", "Constraints", tab="sketch", order=2)
        for spec in BUILTIN_SPECS:
            order = CONSTRAINT_ROW.index(spec.type)
            command_id = f"sketch.constraint.{spec.type}"
            tool_id = f"constraint.{spec.type}"
            ctx.register_command(command_id, spec.label, _tool_command(tool_id), "Sketch", icon=spec.icon, tooltip=spec.tooltip, enabled=in_sketch,
                                 execute=constraint_ops.constraint_operation(spec.type))
            ctx.register_sketch_tool(tool_id, command_id, constraint_tool_factory(spec))
            ctx.register_sketch_constraint(spec.type, spec, command_id)
            ctx.add_to_panel("sketch.constraints", command_id, order)
        # Dimension types (API 1.8): the six built-in types registered like an add-on's (rule 2).
        for spec in BUILTIN_DIMENSION_SPECS:
            ctx.register_sketch_dimension(spec.type, spec)
        ctx.register_command("sketch.delete_coincident", "Delete Coincident", delete_coincident, "Sketch", icon="x", tooltip="Take a chain joint apart", enabled=_given(can_delete_coincident), repeatable=False,
                             execute=modify_ops.execute_delete_coincident)
        ctx.register_command("sketch.look_at", "Look At", look_at, "Sketch", icon="sketch", tooltip="Turn the camera to face the sketch plane", enabled=in_sketch, repeatable=False,
                             execute=execute_look_at)
        ctx.register_command("sketch.count_freedoms", "Count Freedoms", count_freedoms, "Sketch", icon="sketch",
                             tooltip="Count the degrees of freedom of a sketch too large to count at each change", enabled=in_sketch, repeatable=False,
                             execute=execute_count_freedoms)
        ctx.register_command("sketch.toggle_construction", "Normal / Construction", toggle_construction, "Sketch", icon="vector", tooltip="Make the selected geometry construction (dashed, bounds no profile) or normal again; with nothing selected, flip the linetype for new geometry", shortcut="X", enabled=in_sketch, repeatable=False,
                             execute=modify_ops.execute_toggle_construction)
        # Solid tab: Create Sketch is the first button of Create (reference section 1).
        ctx.add_to_panel("solid.create", "sketch.create", 0)
        # The contextual Sketch tab, shown alone while a sketch is open.
        ctx.register_toolbar_tab("sketch", "Sketch", workspace="design", order=0, context="sketch", finish_command="sketch.finish")
        # Fusion's panels (chunk 6b item N22, decisions 44 and 263): the row carries Fusion's default icons (Create:
        # Line, 2-Point Rectangle, Center Diameter Circle, Fit Point Spline, Mirror, Sketch Dimension; Modify: Fillet,
        # Trim, Offset; the twelve constraints) and each panel's name opens the drop-down of all its tools, in the
        # order of the help's Create pages, a family's variants a submenu (Autodesk's "Create > Rectangle > Center
        # Rectangle", SKT-CREATE-RECTANGLES; "Create > Arc > Tangent Arc", SKT-CREATE-ARCS)
        ctx.register_panel("sketch.create", "Create", tab="sketch", order=0)

        def variants(group: str) -> tuple[str, ...]:
            return tuple(command for family, _tool, command, *_ in SUBTYPES if family == group)

        ctx.add_to_panel("sketch.create", "sketch.line", 0)
        ctx.add_to_panel("sketch.create", "sketch.rectangle", 1, dropdown=variants("rectangle"), group_label="Rectangle")
        ctx.add_to_panel("sketch.create", "sketch.circle", 2, dropdown=variants("circle"), group_label="Circle")
        ctx.add_to_panel("sketch.create", "sketch.arc", 3, dropdown=variants("arc"), group_label="Arc", on_row=False)
        ctx.add_to_panel("sketch.create", "sketch.polygon", 4, dropdown=variants("polygon"), group_label="Polygon", on_row=False)
        ctx.add_to_panel("sketch.create", "sketch.ellipse", 5, on_row=False)
        ctx.add_to_panel("sketch.create", "sketch.slot", 6, dropdown=variants("slot"), group_label="Slot", on_row=False)
        ctx.add_to_panel("sketch.create", "sketch.spline", 7)
        ctx.add_to_panel("sketch.create", "sketch.point", 8, on_row=False)
        ctx.add_to_panel("sketch.create", "sketch.text", 9, on_row=False)
        # Mirror, then the patterns, then Sketch Dimension (reference 7; chunk 5 items 6 and 7): one-shot dialogs
        # in the Command panel (departure 42)
        ctx.register_command("sketch.mirror", "Mirror", _tool_command("mirror"), "Sketch", icon="sketch-mirror",
                             tooltip="Copy curves mirrored about a straight line, each copy tied to its original by a Symmetry constraint", execute=modify_ops.execute_mirror)
        ctx.register_sketch_tool("mirror", "sketch.mirror", mirror_tools.MirrorTool)
        ctx.register_command(mirror_tools.DIALOG, "Mirror", mirror_tools.open_dialog, "Sketch", hidden=True, repeatable=False, within_command=True)
        ctx.register_command_dialog(mirror_tools.DIALOG, mirror_tools.mirror_dialog)
        ctx.add_to_panel("sketch.create", "sketch.mirror", 10, separator_before=True)
        # Rectangular Pattern and Circular Pattern (chunk 5 item 7; reference 7): one-shot dialogs in the Command panel
        # with the copies tied to the seed by a pattern constraint; a double-click on the badge reopens the dialog (U38)
        ctx.register_command("sketch.pattern.rectangular", "Rectangular Pattern", _tool_command("pattern.rectangular"), "Sketch", icon="sketch-pattern-rectangular",
                             tooltip="Copy objects along one or two directions, each copy tied to the original by a pattern constraint",
                             execute=modify_ops.pattern_operation("rectangular"))
        ctx.register_sketch_tool("pattern.rectangular", "sketch.pattern.rectangular", pattern_tools.RectangularPatternTool)
        ctx.register_command(pattern_tools.RECT_DIALOG, "Rectangular Pattern", pattern_tools.open_dialog, "Sketch", hidden=True, repeatable=False, within_command=True)
        ctx.register_command_dialog(pattern_tools.RECT_DIALOG, pattern_tools.rectangular_dialog)
        ctx.add_to_panel("sketch.create", "sketch.pattern.rectangular", 12, on_row=False)  # after Circular Pattern, as the help lists them
        ctx.register_command("sketch.pattern.circular", "Circular Pattern", _tool_command("pattern.circular"), "Sketch", icon="sketch-pattern-circular",
                             tooltip="Copy objects round a centre point, each copy tied to the original by a pattern constraint",
                             execute=modify_ops.pattern_operation("circular"))
        ctx.register_sketch_tool("pattern.circular", "sketch.pattern.circular", pattern_tools.CircularPatternTool)
        ctx.register_command(pattern_tools.CIRC_DIALOG, "Circular Pattern", pattern_tools.open_dialog, "Sketch", hidden=True, repeatable=False, within_command=True)
        ctx.register_command_dialog(pattern_tools.CIRC_DIALOG, pattern_tools.circular_dialog)
        ctx.add_to_panel("sketch.create", "sketch.pattern.circular", 11, on_row=False)
        ctx.add_to_panel("sketch.create", "sketch.dimension", 13, separator_before=True)
        # Change Parameters (reference 10.5): the Sketch tab's Modify panel and the Solid tab's
        # Modify panel, since parameters belong to the document; a modeless right-dock region.
        ctx.register_command("parameters.change", "Change Parameters", change_parameters, "Modify", icon="parameters", tooltip="User and model parameters in a table: add, rename, edit expressions and comments", repeatable=False)
        ctx.register_panel("sketch.modify", "Modify", tab="sketch", order=1)
        # The modify tools (chunk 5, reference 6): Fillet, Trim, Extend, Break, Offset, Scale, Move/Copy, then
        # Change Parameters at the end; Fillet, Trim, Extend and Break repeat until Enter or Esc (U20, U35).
        ctx.register_command("sketch.fillet", "Fillet", _tool_command("fillet"), "Sketch", icon="sketch-fillet",
                             tooltip="Round the corner between two curves: click both, type the radius or drag its handle, Enter; the radius carries to the next pair",
                             execute=modify_ops.execute_fillet)
        ctx.register_sketch_tool("fillet", "sketch.fillet", FilletTool)
        ctx.register_command("sketch.trim", "Trim", _tool_command("trim"), "Sketch", icon="sketch-trim", shortcut="T",
                             tooltip="Remove the piece of a curve up to the nearest curves crossing it; press-drag across several pieces", execute=modify_ops.execute_trim)
        ctx.register_sketch_tool("trim", "sketch.trim", TrimTool)
        ctx.register_command("sketch.extend", "Extend", _tool_command("extend"), "Sketch", icon="sketch-extend",
                             tooltip="Lengthen a line or an arc from the end nearest the cursor to the next curve; click again to go on", execute=modify_ops.execute_extend)
        ctx.register_sketch_tool("extend", "sketch.extend", ExtendTool)
        ctx.register_command("sketch.break", "Break", _tool_command("break"), "Sketch", icon="sketch-break",
                             tooltip="Split a curve where other curves cross it; Shift-click to add more curves", execute=modify_ops.execute_break)
        ctx.register_sketch_tool("break", "sketch.break", BreakTool)
        # Offset (chunk 5 item 5; reference 6.5, 11): key O, a one-shot dialog in the Command panel (departure 42)
        ctx.register_command("sketch.offset", "Offset", _tool_command("offset"), "Sketch", icon="sketch-offset", shortcut="O",
                             tooltip="Copy a chain of curves a distance to one side: click a curve, type the distance or drag its handle, OK",
                             execute=modify_ops.execute_offset)
        ctx.register_sketch_tool("offset", "sketch.offset", offset_tools.OffsetTool)
        ctx.register_command(offset_tools.DIALOG, "Offset", offset_tools.open_dialog, "Sketch", hidden=True, repeatable=False, within_command=True)
        ctx.register_command_dialog(offset_tools.DIALOG, offset_tools.offset_dialog)
        ctx.register_command("sketch.offset.add_dimension", "Add Offset Dimension", offset_tools.add_offset_dimension, "Sketch", hidden=True, repeatable=False,
                             enabled=_given(offset_tools.has_offset_badge), tooltip="Put a deleted offset dimension back on the selected offset badge",
                             execute=modify_ops.execute_add_offset_dimension)
        # Scale (chunk 5 item 8; reference 6.6; U21, U39): a one-shot dialog in the Command panel (departure 42), the
        # sketch origin pickable as its Point (P20), the factor typed or dragged by the grip
        ctx.register_command("sketch.scale", "Scale", _tool_command("scale"), "Sketch", icon="sketch-scale",
                             tooltip="Scale the selected entities about a point by a factor; plain-number dimensions among them follow", execute=modify_ops.execute_scale)
        ctx.register_sketch_tool("scale", "sketch.scale", scale_tools.ScaleTool)
        ctx.register_command(scale_tools.DIALOG, "Scale", scale_tools.open_dialog, "Sketch", hidden=True, repeatable=False, within_command=True)
        ctx.register_command_dialog(scale_tools.DIALOG, scale_tools.scale_dialog)
        # Move/Copy (chunk 5 item 9; reference 6.7, 14.14; U40, U64; decision 39): key M, a one-shot dialog in the
        # Command panel (departure 42) with Fusion's five move types, the manipulator's arrows and ring on the selection
        ctx.register_command("sketch.move", "Move/Copy", _tool_command("move"), "Sketch", icon="sketch-move", shortcut="M",
                             tooltip="Move or copy the selected entities: translate, rotate about a pivot, point to point or to a position; drag the arrows or the ring, or type the values",
                             execute=modify_ops.execute_move)
        ctx.register_sketch_tool("move", "sketch.move", move_tools.MoveTool)
        ctx.register_command(move_tools.DIALOG, "Move/Copy", move_tools.open_dialog, "Sketch", hidden=True, repeatable=False, within_command=True)
        ctx.register_command_dialog(move_tools.DIALOG, move_tools.move_dialog)
        # the row: Fillet, Trim, Offset; the drop-down in the order of the help's "Sketch modification tools" list
        # (Fillet, Chamfer, Trim, Extend, Break, Sketch Scale, Offset, Blend Curve, Move/Copy, Change Parameters; the
        # ones built), decision 263
        ctx.add_to_panel("sketch.modify", "sketch.fillet", 0)
        ctx.add_to_panel("sketch.modify", "sketch.trim", 2)
        ctx.add_to_panel("sketch.modify", "sketch.extend", 3, on_row=False)
        ctx.add_to_panel("sketch.modify", "sketch.break", 4, on_row=False)
        ctx.add_to_panel("sketch.modify", "sketch.scale", 5, on_row=False)
        ctx.add_to_panel("sketch.modify", "sketch.offset", 6)
        ctx.add_to_panel("sketch.modify", "sketch.move", 8, on_row=False)
        ctx.add_to_panel("sketch.modify", "parameters.change", 20, on_row=False, separator_before=True)
        ctx.add_to_panel("solid.modify", "parameters.change", 9)
        # Insert DXF (chunk 6 item X4; [A1] to [A5]): the Sketch tab's Insert panel after Constraints, as Fusion's sketch
        # tab has it, and the Solid tab's Insert panel, where no sketch is active and a plane is picked; File > Open
        # takes a .dxf (a new document with a sketch on XY, DX1)
        ctx.register_command(insert_tools.COMMAND, "Insert DXF", insert_tools.insert_dxf, "Insert", icon="file-import", execute=file_ops.execute_insert_dxf,
                             tooltip="Insert the curves of a DXF file into the active sketch, or a new sketch on a plane, as fixed geometry")
        ctx.register_command_dialog(insert_tools.COMMAND, insert_tools.insert_dxf_dialog)
        ctx.register_panel("sketch.insert", "Insert", tab="sketch", order=3)
        ctx.add_to_panel("sketch.insert", insert_tools.COMMAND, 0, on_row=False)  # the row's icon is Canvas (P41), not built
        ctx.add_to_panel("solid.insert", insert_tools.COMMAND, 0)
        ctx.register_file_opener(insert_tools.OPENER, "DXF", ("*.dxf",), insert_tools.open_dxf)
        # Insert SVG (chunk 6 item X7; [A6] [A7]): beside Insert DXF on both Insert panels, the file chosen first, the
        # manipulator on the canvas; File > Open takes an .svg (a new document with a sketch on XY, DX22)
        ctx.register_command(insert_svg_tools.COMMAND, "Insert SVG", insert_svg_tools.insert_svg, "Insert", icon="vector", execute=file_ops.execute_insert_svg,
                             tooltip="Insert the curves of an SVG file into the active sketch, or a new sketch on a plane, centred on the sketch origin as fixed geometry")
        ctx.register_command_dialog(insert_svg_tools.COMMAND, insert_svg_tools.insert_svg_dialog)
        ctx.add_to_panel("sketch.insert", insert_svg_tools.COMMAND, 1, on_row=False)
        ctx.add_to_panel("solid.insert", insert_svg_tools.COMMAND, 1)
        ctx.register_file_opener(insert_svg_tools.OPENER, "SVG", ("*.svg",), insert_svg_tools.open_svg)
        # Fusion's SELECT panel, the row's last (decision 268): Select's icon, lit while no tool runs, and under its name
        # Select and Window Selection (the viewer plugin's commands); the Solid tab's waits for Phase 4 (S121)
        ctx.register_panel("sketch.select", "Select", tab="sketch", order=4)
        ctx.add_to_panel("sketch.select", "select.select", 0, lit=no_tool_running)
        ctx.add_to_panel("sketch.select", "select.window", 1, on_row=False)
        # Export DXF (chunk 6 item X5; [A8] [A9]): the Browser's right-click on a sketch, Fusion's route, and File >
        # Export DXF on the app bar beside Save (a JJ CAD addition, the SPEC's section 5)
        ctx.register_command(export_tools.COMMAND, "Export DXF", export_tools.export_dxf, "File", icon="file-export", execute=file_ops.execute_export_dxf,
                             tooltip="Export a sketch's curves as a DXF file", enabled=export_tools.can_export, repeatable=False)
        ctx.register_command_dialog(export_tools.COMMAND, export_tools.export_dxf_dialog)
        ctx.add_to_panel("app.file", export_tools.COMMAND, 3)
        # Export SVG (chunk 6 item X8, a JJ CAD addition: Fusion has none [A10]): File > Export SVG beside Export DXF
        ctx.register_command(export_tools.SVG_COMMAND, "Export SVG", export_tools.export_svg, "File", icon="file-export", execute=file_ops.execute_export_svg,
                             tooltip="Export a sketch's curves as an SVG file in millimetres, at its true size", enabled=export_tools.can_export, repeatable=False)
        ctx.register_command_dialog(export_tools.SVG_COMMAND, export_tools.export_svg_dialog)
        ctx.add_to_panel("app.file", export_tools.SVG_COMMAND, 4)
        for alias, command_id in COMMAND_ALIASES:
            ctx.register_command_alias(alias, command_id)
        ctx.register_region("parameters", "dialog", ParametersPanel, "Parameters", order=0)  # Fusion's Parameters dialog (decision 230)
        # Marking menu (plan 1.2, answer 14): Finish Sketch on S while a sketch is
        # open, Delete in the list under the ring; Cancel and OK on W and E while a tool runs.
        ctx.register_marking_menu_item("s", "sketch.finish", context="sketch")
        ctx.register_marking_menu_item("list", "edit.delete", context="sketch")
        ctx.register_marking_menu_item("list", "sketch.delete_coincident", context="sketch", when=_has_joint_selected)
        ctx.register_marking_menu_item("list", "sketch.offset.add_dimension", context="sketch", when=offset_tools.has_offset_badge)
        ctx.register_marking_menu_item("list", "sketch.toggle_construction", context="sketch", when=_has_entity_selected)
        ctx.register_marking_menu_item("list", "sketch.spline.open_close", context="sketch", when=spline_tools.has_one_spline)
        ctx.register_marking_menu_item("list", "sketch.spline.insert_fit_point", context="sketch", when=spline_tools.has_one_spline)
        ctx.register_marking_menu_item("list", "sketch.spline.comb", context="sketch", when=spline_tools.has_one_spline)
        ctx.register_marking_menu_item("list", "sketch.spline.curvature_handle", context="sketch", when=spline_tools.on_handle)
        ctx.register_marking_menu_item("list", text_tools.EDIT_DIALOG, context="sketch", when=text_tools.has_one_text)
        ctx.register_marking_menu_item("list", "sketch.text.explode", context="sketch", when=text_tools.has_one_text)
        for spec in BUILTIN_SPECS:  # after Delete: the constraints valid for the pre-selection (section 8)
            ctx.register_marking_menu_item("list", f"sketch.constraint.{spec.type}", context="sketch", when=_valid_for_selection(spec))
        ctx.register_marking_menu_item("w", "sketch.cancel_tool", context="sketch_command")
        ctx.register_marking_menu_item("e", "sketch.ok_tool", context="sketch_command")
        ctx.register_canvas_overlay("sketch", SketchPainter, order=0)
        # The Sketch Palette (reference 2.1, answer 9): a right-docked region whose
        # check boxes are registered through the API like an add-on's (rule 2).
        ctx.register_region("sketch_palette", "right_dock", SketchPalette, "Sketch Palette", order=1)
        # The View menu's entry for it (departure 36; the shell lists it in its View dropdown)
        ctx.register_command("view.sketch_palette", "Sketch Palette", toggle_palette, "View", icon="layout-sidebar", tooltip="Open or minimize the Sketch Palette while a sketch is open",
                             checked=palette_open, enabled=lambda session: True if session.mode == "sketch" else PALETTE_OUTSIDE_SKETCH, repeatable=False)
        ctx.register_palette_option("auto_look_at_sketch", "Auto look at sketch", _auto_look_at, _set_auto_look_at, order=0, tooltip="Face the plane on entering a sketch and restore the camera on Finish (a preference)")
        ctx.register_palette_option("edit_dimension_when_created", "Edit dimension when created", _edit_dimension_when_created, _set_edit_dimension_when_created, order=0, tooltip="Open the value box as soon as a dimension is placed (a preference, reference 10.1)")
        ctx.register_command(
            "sketch.show_dimensions", "Show Dimensions", show_dimensions, "Sketch", hidden=True, repeatable=False,
            tooltip="Show a sketch's dimensions outside the sketch (the Browser's right-click entry)", execute=execute_show_dimensions,
        )
        for order, (key, label, tooltip) in enumerate(PALETTE_OPTIONS, start=1):
            getter, setter = _sketch_option(key)
            ctx.register_palette_option(key, label, getter, setter, order=order, tooltip=tooltip)
        ctx.register_engine("sketch_solver", "planegcs", create_backend)  # the first named engine (API 1.18)
        ctx.describe_commands(RECORDS)  # every command's typed record (API 1.18)
        ctx.describe_commands(HELP)  # every command's help record (item E17, decision 238; API 1.33)
