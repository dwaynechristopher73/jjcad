"""The sketch's create tools as typed operations (Phase 2.5 item E5b; API 1.27).

Line, the rectangles, the circles, the arcs, the ellipse, the polygons, the slots, the spline, the point and the text
each have an ``execute``: given the clicks (``points``, each a place, ``PLACE``), the values typed in the tool's boxes
that become driving dimensions (``values``, by box, as typed), the linetype of the new geometry and the zoom it is
drawn at (``scale``), it adds the entity, its joints, constraints and dimensions to the sketch being edited and
commits them as one undo step, as the tool did by itself before. The canvas tool is the collector: it does the
snapping and the inference and hands what it found to ``invoke(command, values)`` (``SketchTool.operate``), one
execute for each entity; the operation snaps to nothing, so the same values give the same sketch anywhere, in the
window or in a replay with no window.

A place is where a click landed and what it landed on:

- ``{"at": [x, y]}``: a free point, in sketch millimetres;
- ``{"joins": "L1.end"}``: an existing point (``C1.center``, ``origin``), joined to it by a coincident with no badge,
  at its own place unless ``at`` is given;
- ``{"on": "L1", "at": [x, y]}``: on a curve, at that place (a point-on-curve coincident);
- ``{"at": [x, y], "snap": kind, "ref": ..., "refs": [...], "group": ...}``: what the tool's snap finders found there
  (``jjcad.core.sketch.snaps.Snap``): a midpoint, an intersection, a centre made concentric, a tangent, a
  horizontal, vertical or tracking alignment, a parallel or perpendicular line, the grid, or an add-on's kind; its
  constraints are written as a click on it writes them (``snap_constraints``).

The entity is built by the tool's own code on an instance of the tool that has no view and is never put on the canvas
(``SketchTool.given`` holds the values; each tool's ``build_given``): the same arithmetic as before, so what each tool
makes is unchanged. ``scale`` is the zoom the window drew at, which it passes: there an entity under 2 pixels across is
a stray click, too small to make, as the window refused it before. With no ``scale`` (a script, the AI server, a replay
of a call that gave none) only an entity whose defining places coincide is refused, so a 0.05 mm line is made (decision
327); they coincide closer than the solver's ``DEGENERATE_LENGTH`` (decision 338), and a typed value's dimension text stands 18 pixels off at ``GIVEN_SCALE``. The working copy of the open sketch is no
undo step's: a transaction taken back (a preview, a failed batch) reads it again from the sketch's params
(``Session.outside_undo``).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from jjcad.api import ExecuteContext, Session, coded
from jjcad.core.errors import carry, code_of
from jjcad.core.sketch.check import refusal_code
from jjcad.core.sketch.model import TEXT_DEFAULTS, SketchError
from jjcad.core.sketch.snaps import Snap
from jjcad.plugins.sketch.tools import ANCHOR, GIVEN_SCALE

Point2 = tuple[float, float]

LINETYPES = ["normal", "construction", "centerline"]
PLACE: dict[str, Any] = {
    "type": "object",
    "properties": {
        "at": {"type": "array", "format": "point", "description": "Where the click landed: x and y in sketch millimetres."},
        "joins": {
            "type": "string", "format": "handle", "kinds": ["point", "origin"],
            "description": "An existing point it lands on (L1.end, C1.center, origin): joined by a coincident with no badge, at that point's place unless at is given.",
        },
        "on": {"type": "string", "format": "handle", "kinds": ["entity"], "description": "A curve it lands on, at the place at (a point-on-curve coincident)."},
        "snap": {
            "type": "string",
            "description": "What the tool's snap finders found at the place: midpoint, intersection, concentric, tangent, horizontal, vertical, tracking, parallel, perpendicular, grid, or an add-on's kind; the constraints a click on it writes are written.",
        },
        "ref": {"type": "string", "description": "The point or curve the snap found."},
        "refs": {"type": "array", "items": {"type": "string"}, "description": "The snap's other references: an intersection's two curves, the points tracked, the line kept parallel or perpendicular (@anchor: the new line's own start)."},
        "group": {"type": "string", "enum": ["object", "tracking", "grid"], "description": "The snap's group: object (on geometry, the default), tracking (an alignment, a tangent leaving a curve's end) or grid."},
    },
    "required": [],
    "additionalProperties": False,
}  # fmt: skip

# What each typed box is, by key: its caption and the dimension it becomes (which unit and range it reads in).
VALUE_FIELDS: dict[str, tuple[str, str]] = {
    "length": ("Length", "distance"), "angle": ("Angle", "angle"), "width": ("Width", "distance"), "height": ("Height", "distance"),
    "diameter": ("Diameter", "diameter"), "radius": ("Radius", "radius"), "chord": ("Chord length", "distance"),
    "distance1": ("Distance 1", "distance"), "distance2": ("Distance 2", "distance"), "major": ("Major", "distance"),
    "minor": ("Minor", "distance"), "distance": ("Distance", "distance"), "overall": ("Overall length", "distance"),
    "half_length": ("Half-length", "distance"), "sweep": ("Angle", "sweep"),
}  # fmt: skip


def _values(*keys: str, sweep: tuple[str, ...] = ()) -> dict[str, Any]:
    """The ``values`` parameter: one text per box the tool shows, each as typed (a value in the design's unit, or an
    expression: ``40``, ``2 in``, ``w / 2``), which becomes a driving dimension with that text as its expression."""
    properties = {}
    for key in keys:
        label, kind = VALUE_FIELDS["sweep" if key in sweep else key]
        unit = "degrees" if kind in ("angle", "sweep") else "the design's length unit"
        properties[key] = {
            "type": "string",
            "description": f"{label} as typed in its box (a value in {unit}, or an expression); it becomes a driving dimension.",
        }
    return {"type": "object", "properties": properties, "required": [], "additionalProperties": False,
            "description": "The values typed in the tool's boxes, by the box; each becomes a driving dimension."}  # fmt: skip


def _params(points: str, values: dict[str, Any] | None = None, linetype: bool = True, **more: dict[str, Any]) -> dict[str, Any]:
    properties: dict[str, Any] = {"points": {"type": "array", "items": PLACE, "description": points}}
    if values is not None:
        properties["values"] = values
    properties.update(more)
    if linetype:
        properties["linetype"] = {
            "type": "string",
            "enum": LINETYPES,
            "default": "normal",
            "description": "The linetype of the new geometry (the palette's Linetype).",
        }
    properties["scale"] = {
        "type": "number", "minimum": 1e-09,
        "description": f"Millimetres per screen pixel where the window drew it (the window passes its zoom): there an entity under 2 pixels across is a stray click, too small to make, and a typed value's dimension text stands 18 pixels off the geometry. Left out, an entity is refused for its size only when its places coincide (decision 327), and the text stands 18 pixels off at {GIVEN_SCALE} mm a pixel.",
    }  # fmt: skip
    return {"type": "object", "properties": properties, "required": ["points"], "additionalProperties": False}


SWEEP = {
    "type": "number",
    "description": "The arc's sweep in degrees from its first end round the centre, positive counter-clockwise, as the cursor travelled.",
}
SIDES = {"type": "integer", "minimum": 3, "maximum": 64, "default": 6, "description": "The number of sides, 3 to 64."}
LINES = {
    "type": "array",
    "items": {"type": "string", "format": "handle", "kinds": ["entity"]},
    "description": "The lines the circle touches, in the order picked.",
}
RESULT = {
    "type": "object",
    "properties": {
        "sketch": {"type": "string"},
        "added": {"type": "array", "items": {"type": "string"}, "description": "The ids of the entities made, in order."},
        "message": {"type": "string", "description": "What the sketch says after the edit (its solve)."},
    },
    "required": ["sketch", "added", "message"],
    "additionalProperties": False,
}

# command id -> (the entity's name in a refusal, the parameters)
OPERATIONS: dict[str, tuple[str, dict[str, Any]]] = {
    "sketch.line": ("Line", _params("The line's start, then its end.", _values("length", "angle"))),
    "sketch.arc.tangent": ("Tangent arc", _params(
        "The end of a line or an arc it leaves from (joins), then where the arc ends.", _values("radius"),
        curve={"type": "string", "format": "handle", "kinds": ["entity"], "description": "The line or arc it is tangent to; by default the curve whose end the first place joins."},
        direction={"type": "array", "format": "point", "description": "The direction it leaves along (a vector); by default the curve's own at that end."},
    )),
    "sketch.rectangle": ("Rectangle", _params("A corner, then the opposite corner.", _values("width", "height"))),
    "sketch.rectangle.3point": ("Rectangle", _params("A corner, the next corner (the first side and its turn), then a place giving the height on its side.", _values("distance1", "distance2"))),
    "sketch.rectangle.center": ("Rectangle", _params("The centre, then a corner.", _values("width", "height"))),
    "sketch.circle": ("Circle", _params("The centre, then a place on the circle (not needed with a typed diameter).", _values("diameter"))),
    "sketch.circle.2point": ("Circle", _params("The two ends of a diameter.", _values("diameter"))),
    "sketch.circle.3point": ("Circle", _params("Three places on the circle.")),
    "sketch.circle.2tangent": ("Circle", _params("The place that chooses the side and, with no typed radius, the size.", _values("radius"), lines=LINES)),
    "sketch.circle.3tangent": ("Circle", _params("The places each line was picked at: the circle nearest them is made.", lines=LINES)),
    "sketch.arc": ("Arc", _params("One end, the other end, then a place on the arc.", _values("chord"))),
    "sketch.arc.center": ("Arc", _params("The centre, then the first end.", _values("angle", sweep=("angle",)), sweep=SWEEP)),
    "sketch.ellipse": ("Ellipse", _params("The centre, an end of the first axis, then a place on the ellipse.", _values("major", "angle", "minor"))),
    "sketch.polygon": ("Polygon", _params("The centre, then the middle of the first side.", _values("radius"), sides=SIDES)),
    "sketch.polygon.inscribed": ("Polygon", _params("The centre, then the first corner.", _values("radius"), sides=SIDES)),
    "sketch.polygon.edge": ("Polygon", _params("The two ends of the first side, then a place on the side the polygon goes.", _values("length", "angle"), sides=SIDES)),
    "sketch.slot": ("Slot", _params("The two arc centres, then a place giving the width.", _values("distance", "angle", "width"))),
    "sketch.slot.overall": ("Slot", _params("The two outer ends, then a place giving the width.", _values("overall", "angle", "width"))),
    "sketch.slot.center_point": ("Slot", _params("The centre, an arc centre, then a place giving the width.", _values("half_length", "angle", "width"))),
    "sketch.slot.3point_arc": ("Slot", _params("The two end centres, a place on the arc, then a place giving the width.", _values("distance", "width"))),
    "sketch.slot.center_point_arc": ("Slot", _params("The arc's centre, the first end centre, where the sweep ended, then a place giving the width.", _values("radius", "angle", "width", sweep=("angle",)), sweep=SWEEP)),
    "sketch.spline": ("Spline", _params(
        "The fit points, in order.", None,
        closed={"type": "boolean", "default": False, "description": "Whether the spline closes on its first fit point (three or more)."},
        tangent_to={"type": "string", "format": "handle", "kinds": ["entity"], "description": "The line or arc whose end the first fit point joins, which the spline leaves along (a press-drag start)."},
    )),
    "sketch.point": ("Point", _params("The point (a construction point).", linetype=False)),
}  # fmt: skip
TEXT_SETTINGS = {
    "font": {"type": "string", "description": "The font's name."}, "bold": {"type": "boolean", "description": "Bold letters."},
    "italic": {"type": "boolean", "description": "Italic letters."},
    "spacing": {"type": "number", "description": "The character spacing, in per cent of the height."},
    "flip_h": {"type": "boolean", "description": "Flipped left to right."}, "flip_v": {"type": "boolean", "description": "Flipped top to bottom."},
    "h_align": {"type": "string", "enum": ["left", "center", "right"], "description": "The horizontal alignment in the frame."},
    "v_align": {"type": "string", "enum": ["bottom", "middle", "top"], "description": "The vertical alignment in the frame."},
    "angle": {"type": "number", "description": "The frame's turn, in radians, as the sketch saves it."},
}  # fmt: skip
TEXT_PARAMS = _params(
    "The frame's two opposite corners.", None,
    text={"type": "string", "description": "The text; lines split by a new line."},
    height={"type": "string", "description": "The height as typed (a value in the design's length unit, or an expression); it becomes the text's height dimension."},
    settings={"type": "object", "properties": TEXT_SETTINGS, "required": [], "additionalProperties": False, "description": "The Text dialog's other settings; any left out keeps its default."},
)  # fmt: skip
TEXT_PARAMS["required"] = ["points", "text", "height"]


def place_of(sketch: Any, value: dict[str, Any], name: str) -> tuple[Point2, Snap | None]:
    """A place given to an operation as the point and the snap a click there took (the module's forms); a handle that
    names nothing in the sketch is refused with ``handle.gone``, a place with no point with ``command.params.invalid``."""
    at, joins, on, kind = value.get("at"), value.get("joins"), value.get("on"), value.get("snap")
    if joins:
        if not sketch.is_point_ref(joins):
            raise coded(SketchError(f"{name}: there is no point {joins} in this sketch to join"), "handle.gone", params=("points",), ids=(joins,))
        point = (float(at[0]), float(at[1])) if at is not None else tuple(sketch.point(joins))
        return point, Snap("center" if joins.endswith(".center") else "endpoint", point, joins)
    if at is None:
        raise coded(SketchError(f"{name} needs its place (at), or a point it joins (joins)"), "command.params.invalid", params=("points",))
    point = (float(at[0]), float(at[1]))
    if on:
        if on not in sketch.entities:
            raise coded(SketchError(f"{name}: there is no curve {on} in this sketch to lie on"), "handle.gone", params=("points",), ids=(on,))
        return point, Snap("on_curve", point, on)
    if kind:
        refs = [value.get("ref") or "", *(value.get("refs") or ())]
        for ref in refs:
            if ref and ref != ANCHOR and ref not in sketch.entities and not sketch.is_point_ref(ref):
                raise coded(
                    SketchError(f"{name}: there is nothing called {ref} in this sketch for its {kind} snap"), "handle.gone", params=("points",), ids=(ref,)
                )
        return point, Snap(str(kind), point, value.get("ref") or None, tuple(value.get("refs") or ()), group=str(value.get("group") or "object"))
    return point, None


def _working_copy_way_back(session: Session, editor: Any, keep_drag: bool = False) -> None:
    """The working copy is no undo step's: a transaction taken back (a preview, a failed batch) reads it again from the
    sketch's params, which the rollback has put back with the design's id counters, so the open sketch shows nothing
    the transaction made and numbers on from where the design stands; the sketch's message is put back with it (the
    E5b review's notes). A drag held while another edit starts (X or a right-click entry with the button down) is
    dropped first, its motion with it: the edit is made on the design as its record holds it, which no drag's motion is
    part of (item E5e's review, major 1); ``sketch.drag`` itself keeps it (``keep_drag``)."""
    if not keep_drag:
        editor.cancel_drag()
    message, words = editor.message, editor.tool_words

    def put_back() -> None:
        if editor.feature in session.document.features:
            editor.revert()
        editor.message, editor.tool_words = message, words
        editor.notify("message")

    session.outside_undo(put_back, design=False)


def _tool(ctx: ExecuteContext, command_id: str, params: dict[str, Any]) -> tuple[Any, Any]:
    """The open sketch's editor and an instance of the command's tool with no view, ``given`` the values; the
    selection a tool's start clears (the tangent circles') is the window's and is kept."""
    editor = ctx.session.active_sketch
    selection = list(editor.selection)
    tool = ctx.session.registry.sketch_tool_for_command(command_id).handler_factory(ctx.session, editor)
    tool.given = params
    if list(editor.selection) != selection:
        editor.set_selection(selection)
    return editor, tool


def operation(command_id: str) -> Callable[[ExecuteContext, dict[str, Any]], dict[str, Any]]:
    """The ``execute`` of a create tool's command: the tool's own build on an instance with no view, then one commit.
    A build that cannot be made of the places it was given is refused with ``command.params.invalid`` and the tool's
    own words; a solve that will not take the entity, with the sketch's words (``sketch.edit.unsolved``)."""
    label = OPERATIONS[command_id][0]

    def execute(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
        editor, tool = _tool(ctx, command_id, params)
        places = [place_of(editor.sketch, value, f"points[{i}]") for i, value in enumerate(params["points"])]
        before = set(editor.sketch.entities)
        _working_copy_way_back(ctx.session, editor)
        try:
            built = tool.build_given(places)
        except Exception:
            editor.revert()
            raise
        if not built:
            editor.revert()
            words = tool.refusal or f"{tool.label}: those places make no {label.lower()}"
            if code_of(words) is not None:  # a refusal the tool kept with its own code (said, item E6b)
                raise carry(SketchError(words), words)
            raise coded(SketchError(words), "command.params.invalid", params=("points",))
        report = editor.commit(built if isinstance(built, str) else label)
        if report.status in ("failed", "degenerate"):
            raise coded(SketchError(report.message), refusal_code(report.message, "sketch.edit.unsolved"))
        return {"sketch": editor.name, "added": [i for i in editor.sketch.entities if i not in before], "message": report.message}

    execute.__name__ = f"execute_{command_id.replace('.', '_')}"
    return execute


def execute_text(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """Text (reference 5.11): the text in its frame, its height a model parameter, the letters built once; refused in
    plain words for a missing font or letter, an empty string or a height that does not read (``place_text``)."""
    editor, tool = _tool(ctx, "sketch.text", params)
    if len(params["points"]) != 2:
        raise coded(SketchError("Text takes the frame's two opposite corners"), "command.params.invalid", params=("points",))
    (corner, snap0), (opposite, snap1) = (place_of(editor.sketch, value, f"points[{i}]") for i, value in enumerate(params["points"]))
    if abs(opposite[0] - corner[0]) < 1e-9 or abs(opposite[1] - corner[1]) < 1e-9:
        raise coded(
            SketchError("Text: the frame's opposite corner must lie away from the first in both directions"), "command.params.invalid", params=("points",)
        )

    def corners(text: Any) -> None:
        for snap, role in ((snap0, "corner"), (snap1, "opposite")):
            tool.apply_snap(snap, f"{text.id}.{role}")

    before = set(editor.sketch.entities)
    _working_copy_way_back(ctx.session, editor)
    settings = {key: value for key, value in TEXT_DEFAULTS.items() if key != "height"}
    settings.update(params.get("settings") or {})
    text = editor.place_text(corner, opposite, str(params["text"]), settings, str(params["height"]), on_made=corners, linetype=str(params["linetype"]))
    if text is None:  # an empty string, a missing font or letter, a height that does not read (or a refused solve)
        raise coded(SketchError(editor.message or "The text could not be made"), "sketch.text.invalid", params=("text", "height"))
    return {"sketch": editor.name, "added": [i for i in editor.sketch.entities if i not in before], "message": editor.report.message}


__all__ = ["OPERATIONS", "PLACE", "RESULT", "TEXT_PARAMS", "execute_text", "operation", "place_of"]
