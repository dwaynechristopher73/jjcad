"""Chunk 1 sketch tools as canvas interaction handlers (API 1.6): Line (L),
2-Point Rectangle (R), Center Diameter Circle (C).

Geometry is placed by clicks. A press that travels past ``CLICK_SLOP``
before release is a drag, otherwise a click, so a small wobble during a
click never leaves a stray segment (reference 5.1). Create tools keep
running for the next entity until Esc or Enter (section 4).

**Snapping** (reference 2.3, 9.3, 14.7; chunk 4 item 7): every pick goes
through the item 5 finders, ``find(editor.snap_context(), SnapQuery)`` per
move against the context built once per commit, and the click writes what
``snap_constraints`` names: a coincident on a point (no badge) or a curve,
a midpoint (Shift forces it), two coincidents at an intersection,
Concentric for a circle centred on a circle's centre, Tangent for Line's
Shift over a circle or for a line leaving an arc along it, Horizontal or
Vertical on the line when it aligns with its own start and between the
two points when it aligns with a tracked one, Parallel, Perpendicular; the
grid writes nothing. Ctrl held gives no snap for that pick. The marker,
the dashed tracking lines and the glyph of the constraint (the badge
pictogram, U25) are drawn while the cursor is there. Resting the cursor on
a point or a curve for ``DWELL_MS`` adds it to the tool's inference set:
its point gives tracking lines, its line parallel and perpendicular hints
(departure 5). Snap to grid (the palette) snaps to the adaptive step.

Line chains end four ways (5.1, 14.3): a click on the chain's first point
closes it; a click onto another existing point ends the chain there with
the tool kept for a new first point; the green check at the current end or
a double-click ends it and keeps Line; Esc leaves the tool, discarding the
rubber-band segment. Press-drag from the last endpoint makes a tangent arc
(tangent constraint to the previous curve, U12) and the chain goes on from
the arc's end. A first press on the inside of an existing line, dragged,
draws a line perpendicular to it from the press, and on an arc a line
tangent to it there: a point-on-curve coincident at the start and a
Perpendicular or Tangent (chunk 6b item N16, decision 210; Confirm row U98).

2-Point Rectangle: two corners, by clicks or by press-drag: four lines,
badge-less coincidents at the corners, two horizontal and two vertical
constraints (a perpendicular on top of those is redundant in the solver;
U13 is a hands-on confirm row). Center Diameter Circle: centre, then a
point on the circumference.

**Value boxes** (chunk 3 item 9, reference section 4, 5.1 to 5.4, 14.4;
API 1.8 ``ToolValueBoxes``): once the first point is placed, boxes appear
beside the cursor, Length and Angle for a line, Width and Height for a
rectangle, Diameter for a circle, Radius for the tangent arc while it is
dragged. The first box takes typed digits with no click; Tab locks a typed
value (never a cursor-derived one) and moves on, Shift+Tab moves back,
Enter commits the typed values and the rest follow the cursor until the
click; with every box locked Enter places the entity. A typed value is
honoured by the rubber band (snapping and inference stand aside for that
entity) and becomes a driving dimension on the new geometry, its expression
the typed text; a click without typing leaves none. A line's angle is
dimensioned to the sketch X axis (``axis:x``). Esc, typed entry or not,
exits the tool and discards the rubber-band entity (U9).
"""

from __future__ import annotations

import math
from typing import Any

from jjcad.core.errors import coded, plain_words, worded_error
from jjcad.core.sketch.dimension_display import value_text
from jjcad.core.sketch.dimensions import order_refs_for_extent
from jjcad.core.sketch.editor import SketchEditor
from jjcad.core.sketch.entity_types import end_direction
from jjcad.core.sketch.hittest import pixels_per_mm
from jjcad.core.sketch.model import Arc, Line, SketchError
from jjcad.core.sketch.profiles import JOIN_TOLERANCE
from jjcad.core.sketch.snaps import POINT_PIXELS, Snap, SnapQuery, find_points, snap_constraints
from jjcad.core.sketch.snaps import find as find_snap
from jjcad.core.sketch.snaps import finders as snap_finders
from jjcad.core.sketch.value_boxes import ToolValueBoxes, ValueField
from jjcad.solver.backend import DEGENERATE_LENGTH

LINE_LIMIT = max(DEGENERATE_LENGTH, JOIN_TOLERANCE)  # decision 342: a line's least length, each limit read from its one constant

CLICK_SLOP = 3.0
SNAP_PIXELS = POINT_PIXELS  # the press-drag tangent arc starts within this of the chain's end
CHECK_RADIUS = 9.0
MIN_SIZE_PIXELS = 2.0
DIMENSION_GAP_PIXELS = 18.0  # a typed value's dimension text sits this far off the geometry
X_AXIS = "axis:x"
ANCHOR = "@anchor"  # the query's anchor when a line starts at a free point: aligning with it writes Horizontal/Vertical on the line
DWELL_MS = 400  # hovering a point or a curve this long adds it to the inference set (reference 2.3, departure 5)
INFERENCE_KEEP = 4  # the inference set keeps the last few points and curves
POINT_KINDS = ("endpoint", "center")  # snaps onto an existing point reference
EXACT_MM = 1e-6  # a typed point lands on an existing point this close or not at all (departure 33 as changed on 2026-10-21)
HANDLE_PIXELS = 8.0  # a press this close to a tool's grip drags the grip (API 1.10; Fillet's radius handle, reference 6.1)
GIVEN_SCALE = 0.1  # item E5b: the millimetres per pixel that place a typed value's text when an operation is given no zoom

Point2 = tuple[float, float]


def say_refusal(session: Any, command_id: str, params: dict[str, Any]) -> dict[str, Any] | None:
    """A right-click entry's or a key's end (item E5d, as Toggle Driven's in E5c): what it collected handed to its
    command; a refusal's words stay in the status bar until the next command (decision 60), as the sketch's own did.
    Returns the operation's result, or None when it was refused."""
    from jjcad.core.errors import INTERNAL, KERNEL
    from jjcad.core.execute import CommandRefused

    editor = session.active_sketch
    try:
        result = session.invoke(command_id, params)
    except CommandRefused as exc:
        if exc.error.code in (INTERNAL, KERNEL) or editor is None:
            raise  # a fault: the window's own box
        editor.message = worded_error(exc.error)
        editor.notify("message")
        return None
    return result if isinstance(result, dict) else {}


def pick_param(pick: tuple[str, Point2]) -> dict[str, Any]:
    """A curve picked and the place on it as a modify operation's pick (item E5d; ``modify_ops.PICK``)."""
    curve, (x, y) = pick
    return {"curve": curve, "at": [float(x), float(y)]}


def place_param(point: Point2, snap: Snap | None = None, joins: str | None = None) -> dict[str, Any]:
    """A click as an operation's place (item E5b; ``create_ops.PLACE``): where it landed and what it landed on.
    ``joins`` (a chain's end, a corner on an existing point) or a point snap is ``joins``; an on-curve snap is ``on``;
    any other snap is written out (``snap``, ``ref``, ``refs``, ``group``) for ``snap_constraints`` to read again."""
    out: dict[str, Any] = {"at": [float(point[0]), float(point[1])]}
    if joins is None and snap is not None and snap.kind in POINT_KINDS and snap.ref and snap.group == "object":
        if snap.kind == ("center" if snap.ref.endswith(".center") else "endpoint"):
            joins = snap.ref
    if joins is not None:
        out["joins"] = joins
    elif snap is not None and snap.kind == "on_curve" and snap.ref and snap.group == "object" and not snap.refs:
        out["on"] = snap.ref
    elif snap is not None:
        out["snap"] = snap.kind
        if snap.ref:
            out["ref"] = snap.ref
        if snap.refs:
            out["refs"] = [str(ref) for ref in snap.refs]
        if snap.group != "object":
            out["group"] = snap.group
    return out


def need_places(label: str, places: list, count: int, what: str) -> None:
    """An operation's ``points`` hold ``count`` places, or it is refused with ``command.params.invalid`` (item E5b)."""
    if len(places) != count:
        raise coded(SketchError(f"{label} takes {count} places ({what}), not {len(places)}"), "command.params.invalid", params=("points",))


class InferenceSet:
    """The points and curves the cursor rested on for ``DWELL_MS`` (reference
    2.3: "hovering over a curve for a moment adds it to the inference set").
    Their points give horizontal and vertical tracking lines, their lines
    parallel and perpendicular hints. Kept for the tool's life; a Qt
    single-shot timer fires the dwell, so a cursor held still still counts."""

    def __init__(self, on_change: Any = None) -> None:
        self.points: list[str] = []
        self.curves: list[str] = []
        self.candidate: tuple[str, str] | None = None  # (item, "point" or "curve") under the cursor now
        self.on_change = on_change
        self._timer: Any = None

    def _timer_object(self):
        if self._timer is None:
            from PySide6.QtCore import QTimer

            self._timer = QTimer()
            self._timer.setSingleShot(True)
            self._timer.timeout.connect(self._fire)
        return self._timer

    def hover(self, candidate: tuple[str, str] | None) -> None:
        if candidate == self.candidate:
            return
        self.candidate = candidate
        timer = self._timer_object()
        timer.stop()
        if candidate is not None and candidate[0] not in self.points and candidate[0] not in self.curves:
            timer.start(DWELL_MS)

    def _fire(self) -> None:
        if self.candidate is not None:
            self.add(*self.candidate)

    def add(self, item: str, kind: str) -> None:
        target = self.points if kind == "point" else self.curves
        if item in target:
            return
        target.append(item)
        del target[:-INFERENCE_KEEP]
        if self.on_change is not None:
            self.on_change()

    def clear(self) -> None:
        if self._timer is not None:
            self._timer.stop()
        self.points, self.curves, self.candidate = [], [], None

    def query_points(self, sketch) -> tuple[tuple[str, tuple[float, float]], ...]:
        return tuple((ref, sketch.point(ref)) for ref in self.points if sketch.is_point_ref(ref))

    def query_curves(self, sketch) -> tuple[str, ...]:
        return tuple(c for c in self.curves if c in sketch.entities)


def hover_candidate(snap: Snap | None) -> tuple[str, str] | None:
    """What a snap says is under the cursor, for the dwell: a point or a curve (tracking snaps have none)."""
    if snap is None or snap.group != "object" or not snap.ref:
        return None
    if snap.kind in POINT_KINDS:
        return (snap.ref, "point")
    if snap.kind == "concentric":
        return (f"{snap.ref}.center", "point")
    if snap.kind in ("midpoint", "on_curve", "tangent"):
        return (snap.ref, "curve")
    return None


class SketchTool:
    """A tool on the sketch canvas (API 1.6). A create tool is the collector of its command's operation (Phase 2.5
    item E5b): on the canvas it gathers the clicks, their snaps and the values typed in its boxes and hands them to
    ``operate``, one execute for each entity; the operation (``create_ops``) builds the entity on an instance of the
    same tool that has no view, its ``given`` the values it was handed, so the arithmetic is the tool's own and the
    same values give the same sketch in the window and in a replay with no window. With ``given`` set the tool reads
    its zoom, its linetype and its boxes from it, says nothing on the canvas (``refusal`` keeps what it would have
    said) and leaves the commit to the operation."""

    tool_id = ""
    label = ""
    repeats = True
    LINETYPE = True  # the operation takes the palette's linetype (Point's are always construction)
    FIELDS: tuple[ValueField, ...] = ()  # the value boxes the tool shows while placing (chunk 3 item 9)
    typing_point: tuple[float, float] | None = None  # while a typed point is placed (the command line): only an exactly hit point snaps
    given: dict[str, Any] | None = None  # item E5b: the operation's values, on an instance of the tool with no view
    refusal = ""  # item E5b: with ``given`` set, what the tool would have said
    refused_code = ""  # the code of the last refusal ``operate`` heard (the window's tool)

    def __init__(self, session: Any, editor: SketchEditor) -> None:
        self.session = session
        self.editor = editor
        self.plane = editor.plane
        self.press_pos: tuple[float, float] | None = None
        self.cursor: tuple[float, float] | None = None
        self.cursor_raw: tuple[float, float] | None = None  # the last plane point under the pointer, before snapping
        self.cursor_xy: tuple[float, float] = (0.0, 0.0)  # the last pointer position in canvas pixels
        self.snap_hit: Snap | None = None  # the snap under the cursor now: its marker, tracking lines and glyph are drawn
        self.last_event: Any = None  # the last move, re-run when the dwell adds to the inference set
        self.inference = InferenceSet(self.resnap)
        self.dragging = False
        self.boxes: ToolValueBoxes | None = self.make_boxes(self.FIELDS) if self.FIELDS else None
        self.box_refusal = ""  # what a value box refused, until the box reads (decision 92)
        self.last_point: tuple[float, float] | None = None  # the last point a click or a typed coordinate placed (the command line's @)
        self.grabbed: str | None = None  # the grip a press-drag started on (API 1.10), until the tool's release lets go

    # the command line (chunk 4 item 13; API 1.9) ------------------------------------------------
    def prompt(self) -> str:
        """The line the command line shows while the tool runs."""
        return f"{self.label}: click, or type a point as x,y  @dx,dy  @r<angle; Enter ends, Esc cancels"

    def typed_point(self, point: tuple[float, float]) -> None:
        """A typed coordinate (sketch millimetres) places the tool's next point
        as a click there would, but exactly. A point that lands on an existing
        point (within ``EXACT_MM``) takes that point's snap, as a click on it
        would: a point-to-point coincident with no badge (Concentric for a
        centre on a circle's centre), and a Line chain typed back to its start
        closes and ends (5.1). Nothing else is snapped to (the pick is made
        with Ctrl held: no curve, midpoint, tracking, Horizontal or Vertical),
        and nothing typed makes a dimension or a Fix (departures 2 and 33 as
        changed on 2026-10-21)."""
        from PySide6.QtCore import QPointF, Qt

        from jjcad.ui.viewer.interaction import InteractionEvent

        exact = (float(point[0]), float(point[1]))
        pos = QPointF(*self.project(*exact))
        ctrl = Qt.KeyboardModifier.ControlModifier
        self.typing_point = exact
        pointer_move = self.last_event
        try:
            self.move(InteractionEvent(pos, pos, Qt.MouseButton.NoButton, ctrl, exact))
            click = InteractionEvent(pos, pos, Qt.MouseButton.LeftButton, ctrl, exact)
            self.press(click)
            self.release(click)
        finally:
            self.typing_point = None
            self.last_event = pointer_move  # the dwell re-runs the pointer's last move, never the typed point's
        self.last_point = exact

    def exact_hit(self, point: tuple[float, float], placing: str = "point", exclude=frozenset()) -> Snap | None:
        """The snap of an existing point within ``EXACT_MM`` of a typed point:
        the point finder (API 1.9 ``register_snap`` may replace it) asked with
        a tolerance of ``EXACT_MM``, so the snap is the one a click there takes."""
        finder = next((f.finder for f in snap_finders() if f.id == "endpoint"), find_points)
        query = SnapQuery(point, EXACT_MM / POINT_PIXELS, placing=placing, exclude=frozenset(exclude))
        found = finder(self.editor.snap_context(), query) or []
        hits = [s for s in ([found] if isinstance(found, Snap) else found) if s.kind in (*POINT_KINDS, "concentric") and math.dist(s.point, point) <= EXACT_MM]
        return hits[0] if hits else None

    # helpers -----------------------------------------------------------------
    def project(self, x: float, y: float) -> tuple[float, float]:
        view = self.session.view
        if view is None:
            return (x, y)
        p = view.plane_to_screen(self.plane, x, y)
        return (p.x(), p.y())

    def mm_per_pixel(self) -> float:
        if self.given is not None:  # the zoom the operation was given (the window passes its own; item E5b)
            return float(self.given.get("scale", GIVEN_SCALE))
        pixels = pixels_per_mm(self.project)  # read over a span: one millimetre in whole pixels shrank the snaps' reach far out (X21)
        return 1.0 / pixels if pixels > 1e-9 else 1.0

    # snapping (reference 2.3, 9.3, 14.7; chunk 4 item 7 on the item 5 finders) -------------------
    def grid_step(self) -> float | None:
        """The grid step while Snap to grid is on (the adaptive step, or a Fixed grid's minor spacing, chunk 6b item N20;
        the grid snaps even when hidden, 2.1)."""
        if not self.editor.option("snap_grid"):
            return None
        ctl = getattr(self, "ctl", None)
        return ctl.snap_step() if ctl is not None else None

    def find_snap(self, event, anchor=None, anchor_ref: str | None = None, placing: str = "point", tangent_to_circles: bool = False,
                  continue_direction=None, continue_from: str | None = None, exclude=frozenset()) -> tuple[tuple[float, float], Snap | None]:
        """Where a pick at ``event`` lands and the snap it takes: one query of
        the finders against the per-commit context (``build_context`` once per
        commit, ``find`` per move). Ctrl gives none (2.3); the dwell candidate
        is updated on the way."""
        point = event.plane_point
        if point is None:
            return (self.cursor or (0.0, 0.0)), None
        if self.typing_point is not None:  # a typed point: an exactly hit point or nothing (departure 33)
            hit = self.exact_hit(point, placing, exclude)
            return (hit.point if hit is not None else point), hit
        sketch = self.editor.sketch
        query = SnapQuery(
            point, self.mm_per_pixel(), ctrl=bool(event.ctrl), shift=bool(getattr(event, "shift", False)), exclude=frozenset(exclude),
            anchor=anchor, anchor_ref=(anchor_ref or ANCHOR) if anchor is not None else None,
            continue_direction=continue_direction, continue_from=continue_from, tangent_to_circles=tangent_to_circles, placing=placing,
            inference_points=self.inference.query_points(sketch), inference_curves=self.inference.query_curves(sketch), grid=self.grid_step(),
        )
        snap = find_snap(self.editor.snap_context(), query)
        self.inference.hover(hover_candidate(snap))
        return (snap.point if snap is not None else point), snap

    def resnap(self) -> None:
        """The inference set grew: run the last move again so its hints show at
        once. The last move, recorded by ``move``, not the last snapped event:
        a stage whose moves never snap (Center Point Arc's sweep, Line's
        press-drag arc) would otherwise re-run the previous stage's event and
        move the preview back to where the cursor was then (session 4e)."""
        if self.last_event is not None and self.editor.tool is self:
            self.move(self.last_event)

    def apply_snap(self, snap: Snap | None, point_ref: str, entity_id: str | None = None, anchor_ref: str | None = None,
                   anchor_point: str | None = None) -> None:
        """Write the constraints a placement on ``snap`` stands for (``snap_constraints``):
        a point-to-point coincident without a badge (14.9), the others with one.
        ``anchor_point`` is the point the query's free anchor (``ANCHOR``) became
        once placed, so alignment with it writes the two-point form."""
        if snap is None:
            return
        sketch = self.editor.sketch
        for kind, refs in snap_constraints(snap, point_ref, entity_id, anchor_ref):
            if anchor_point is not None:
                refs = [anchor_point if r == ANCHOR else r for r in refs]
            if not all(r and (r in sketch.entities or sketch.is_point_ref(r)) for r in refs):
                continue
            badge = not (kind == "coincident" and all(sketch.is_point_ref(r) for r in refs))
            sketch.add_constraint(kind, list(refs), badge=badge)

    @staticmethod
    def point_ref_of(snap: Snap | None) -> str | None:
        """The existing point a snap lands on, if it is one."""
        return snap.ref if snap is not None and snap.kind in POINT_KINDS else None

    def snap_items(self) -> list[tuple]:
        """The snap marker, the dashed tracking lines and the glyph beside the cursor (U25)."""
        snap = self.snap_hit
        if snap is None or self.cursor is None:
            return []
        items: list[tuple] = [("snap_marker", snap.kind, snap.point)]
        items += [("tracking", a, b) for a, b in snap.lines]
        if snap.glyph:
            items.append(("glyph", snap.glyph, snap.kind == "vertical", self.cursor_xy))
        return items

    def is_click(self, event) -> bool:
        return self.press_pos is not None and math.dist(self.press_pos, event.xy) <= CLICK_SLOP

    def too_small(self, a, b, typed: bool = False, limit: float = DEGENERATE_LENGTH) -> bool:
        """Whether ``a`` and ``b`` are too close to make anything of. The 2-pixel rule is the guard against a stray click
        and reads only places the pointer gave: a size the person typed (``typed``, ``typed_size``) is refused only when
        it is degenerate, under the model's own limit (decision 337; S70's typed Diameter of 20 was 1.95 pixels at 5.128
        mm a pixel, and the circle was refused). ``limit`` is that limit: the solver's for a radius, ``LINE_LIMIT`` for
        the length of a line, which the rebuild refuses under the profile graph's too (decision 342)."""
        if typed:  # the window hands a typed size on: the operation refuses a degenerate one, with its words
            return self.given is not None and math.dist(a, b) < limit
        if self.given is not None:  # an operation (item E5b): the window's 2-pixel rule at the zoom it passed
            if "scale" not in self.given:  # no zoom given: only places that coincide are refused (decision 327), closer
                return math.dist(a, b) < limit  # than the model's own limit (decisions 338 and 342)
            return math.dist(a, b) < max(MIN_SIZE_PIXELS * self.mm_per_pixel(), limit)  # never under the limit
        return math.dist(self.project(*a), self.project(*b)) < MIN_SIZE_PIXELS

    def changed(self) -> None:
        if self.given is None:  # an instance with no view draws nothing (item E5b)
            self.editor.notify("preview")

    def say(self, text: str) -> None:
        """The tool's own words, a prompt or a refusal: they go when the tool ends (P38, U88). With ``given`` set they
        are kept as the operation's refusal (item E5b)."""
        if self.given is not None:
            self.refusal = text
            return
        self.editor.tool_words = text
        self.tell(text)

    def tell(self, text: str) -> None:
        """Words that outlive the tool, what it did or why it closed: they stay until the next message or command (decision 57)."""
        if self.given is not None:
            return
        self.editor.message = text
        self.editor.notify("message")

    def run_typed(self, params: dict[str, Any], command: str | None = None) -> dict[str, Any] | None:
        """A modify tool's or a dialog's end (item E5d): what it picked and read handed to its command, one execute and
        one undo step. Returns the operation's result, or None when it was refused (its code kept in ``refused_code``):
        the refusal is said with the tool, which goes on, or the dialog that asked shows it. The edit's own words were
        said by the editor."""
        from jjcad.core.execute import CommandRefused

        self.refused_code = ""
        try:
            result = self.session.invoke(command or self.command_id, params)
        except CommandRefused as exc:
            self.refused_code = exc.error.code
            self.say(worded_error(exc.error))
            return None
        return result if isinstance(result, dict) else {}

    def run_judged_typed(self, params: dict[str, Any]) -> str:
        """A dialog's end through the window's look (item E14d, decision 534): ``run_typed``, at once below the bound;
        past it (a Move or a Scale whose held pieces include a piece too large to diagnose at each change) the operation
        is run whole in a worker first (``judging.run_judged``), with the bar's words and Cancel, and runs with its
        answer once it comes, its refusal then said in the bar, since the tool has ended. "done" or "refused" when it ran
        now; "waiting" while its check runs; "held" when another check runs and the edit was refused in its sentence."""
        from jjcad.core.execute import CommandRefused
        from jjcad.plugins.sketch.controller import controller
        from jjcad.plugins.sketch.judging import run_judged

        state: dict[str, Any] = {"later": False, "result": None}

        def go() -> None:
            if not state["later"]:
                state["result"] = self.run_typed(params)
                return
            try:
                self.session.invoke(self.command_id, params)
            except CommandRefused as exc:  # the tool ended when the check began: the words outlive it
                self.tell(worded_error(exc.error))

        if run_judged(self.session, self.command_id, params, go):
            return "done" if state["result"] is not None else "refused"
        state["later"] = True
        check = controller(self.session).judging
        return "waiting" if check is not None and check.go is go else "held"

    # the tool's operation (Phase 2.5 item E5b) -------------------------------------------------------------------
    @property
    def command_id(self) -> str:
        """The command the tool is registered under (``register_sketch_tool``)."""
        return self.session.registry.sketch_tool(self.tool_id).command_id

    @property
    def new_linetype(self) -> str:
        """The linetype new geometry takes: the palette's (2.1), or the one the operation was given."""
        return str(self.given.get("linetype", "normal")) if self.given is not None else self.editor.linetype

    def typed_texts(self, boxes: ToolValueBoxes | None = None) -> dict[str, str]:
        """The values typed in ``boxes`` (the shown ones by default) that become driving dimensions, by box, as typed."""
        boxes = self.boxes if boxes is None else boxes
        return dict(boxes.dimensioned()) if boxes is not None and boxes.shown else {}

    def load_given_boxes(self, boxes: ToolValueBoxes | None) -> None:
        """With ``given`` set: ``boxes`` shown with the operation's values typed in them, so the tool's own rules
        (``constrained``, ``add_box_dimensions``) read them as they read what a person typed. A value that does not
        read is refused with ``command.params.invalid``, naming its box."""
        self.boxes = boxes
        if boxes is None or self.given is None:
            return
        boxes.reset()
        boxes.show((0.0, 0.0))
        for key, text in (self.given.get("values") or {}).items():
            if key in boxes.keys:
                boxes.set_typed(key, str(text))
        try:
            boxes.check()
        except ValueError as exc:
            raise coded(SketchError(f"{self.label}: {exc}"), "command.params.invalid", params=("values",)) from None

    def operate(self, points: list[dict[str, Any]], values: dict[str, str] | None = None, command: str | None = None, **extras: Any) -> dict[str, Any] | None:
        """The window's end of a create tool (item E5b): what it collected (the clicks as places, the values typed in
        its boxes by box, any ``extras``) handed to its command with the palette's linetype and the zoom, so one
        execute makes the entity as one undo step. Returns the operation's result, or None when it was refused (its
        code kept in ``refused_code``): the refusal is said with the tool, which goes on (the Text dialog stays open
        on it). A tool that does not repeat ends once its entity is made."""
        from jjcad.core.execute import CommandRefused

        params: dict[str, Any] = {"points": points, **extras}
        if values:
            params["values"] = dict(values)
        if self.LINETYPE:
            params["linetype"] = self.editor.linetype
        params["scale"] = self.mm_per_pixel()
        self.refused_code = ""
        try:
            result = self.session.invoke(command or self.command_id, params)
        except CommandRefused as exc:
            self.refused_code = exc.error.code
            self.say(worded_error(exc.error))
            return None
        message = result.get("message", "") if isinstance(result, dict) else ""
        if message:
            self.tell(message)
        if not self.repeats:
            self.editor.set_tool(None)
        return result

    def preview_items(self) -> list[tuple]:
        return []

    # on-canvas grips (API 1.10; chunk 5 item 4, Fillet's radius handle, reference 6.1) ------------------------
    def handles(self) -> list[tuple[str, tuple[float, float]]]:
        """The tool's grips now, (name, point in sketch millimetres): the host draws each as a small round grip, and
        a press that lands on one (``HANDLE_PIXELS``) makes the drag the grip's, routed to ``drag_handle``."""
        return []

    def drag_handle(self, name: str, point: tuple[float, float]) -> None:
        """The grip ``name`` was dragged to ``point`` (sketch millimetres)."""

    def handle_at(self, xy: tuple[float, float]) -> str | None:
        """The grip under a canvas point, the nearest within ``HANDLE_PIXELS``."""
        best: tuple[float, str] | None = None
        for name, point in self.handles():
            d = math.dist(self.project(*point), xy)
            if d <= HANDLE_PIXELS and (best is None or d < best[0]):
                best = (d, name)
        return best[1] if best is not None else None

    def let_go(self) -> bool:
        """A release lets a held grip go: True when one was held. The caller reads its click first (``press_pos``
        set and ``dragging`` False: the press never moved past the 3 px click slop, ``CLICK_SLOP``), since this
        clears both; Move/Copy, Offset and Scale then treat that click as a pick (decisions 71 and 83, KB B20) and
        Fillet does nothing with it (decision 82). Past the slop the drag's moves have already changed the
        preview, and the release only clears the grip and the press."""
        held, self.grabbed = self.grabbed is not None, None
        if held:
            self.press_pos = None
            self.dragging = False
            self.changed()
        return held

    # value boxes (chunk 3 item 9) -------------------------------------------------
    def make_boxes(self, fields: tuple[ValueField, ...]) -> ToolValueBoxes:
        display_unit = self.session.document.display_unit

        def evaluate(text: str, field: ValueField) -> float:
            return self.editor.evaluate_box_text(text, field.dimension_type)

        return ToolValueBoxes(fields, evaluate=evaluate, format=lambda value, unit: value_text(value, unit, display_unit))

    def boxes_changed(self) -> None:
        if self.given is None:
            self.editor.notify("value_boxes")

    def show_boxes(self, boxes: ToolValueBoxes | None = None) -> None:
        """Show (fresh: nothing typed, the first field active) beside the cursor."""
        if boxes is not None:
            self.boxes = boxes
        if self.boxes is None:
            return
        self.boxes.reset()
        self.boxes.show(self.cursor_xy)
        self.boxes_changed()

    def move_boxes(self) -> None:
        if self.boxes is not None and self.boxes.shown:
            self.boxes.move(self.cursor_xy)
            self.boxes_changed()

    def hide_boxes(self) -> None:
        if self.boxes is not None and self.boxes.shown:
            self.boxes.hide()
            self.boxes.reset()
            self.boxes_changed()

    def constrained(self, key: str) -> float | None:
        return self.boxes.constrained(key) if self.boxes is not None and self.boxes.shown else None

    def typed_size(self, *keys: str) -> bool:
        """Whether every size ``keys`` names was typed in its box (decision 337: such a size is never refused by the
        2-pixel rule)."""
        return bool(keys) and all(self.constrained(key) is not None for key in keys)

    def any_constrained(self) -> bool:
        return self.boxes is not None and self.boxes.shown and any(self.boxes.constrained(k) is not None for k in self.boxes.keys)

    def box_typed(self, key: str, text: str) -> None:
        """The host: the text of a box changed; the rubber band follows a value that reads."""
        if self.boxes is None:
            return
        self.boxes.set_typed(key, text)
        self.refresh()
        self.boxes_changed()
        self._box_refusal_over()

    def _refuse_box(self, text: str) -> None:
        self.box_refusal = text
        self.say(text)

    def _box_refusal_over(self) -> None:
        """Every box reads again: what one refused goes from the status bar (decision 92)."""
        if not self.box_refusal or self.boxes is None:
            return
        try:
            self.boxes.check()
        except Exception:  # noqa: BLE001 - not yet
            return
        words, self.box_refusal = self.box_refusal, ""
        self.editor.take_back(words)

    def box_tab(self, forward: bool) -> None:
        if self.boxes is None:
            return
        try:
            self.boxes.tab(forward)
        except Exception as exc:  # noqa: BLE001 - a plain message, the box stays
            self._refuse_box(f"{self.boxes.field(self.boxes.active).label}: {plain_words(exc)}")
        self.boxes_changed()

    def box_enter(self) -> None:
        """Enter in a box: nothing typed and nothing locked ends the tool
        (section 4); otherwise the typed values are committed and, with
        every box locked, the entity is placed at once."""
        if self.boxes is None or not self.boxes.shown:
            return
        if not self.boxes.any_typed and not self.boxes.locked:
            self.editor.enter()
            return
        try:
            self.boxes.commit()
        except Exception as exc:  # noqa: BLE001 - the message names the box
            self._refuse_box(plain_words(exc))
            self.boxes_changed()
            return
        self.refresh()
        if self.boxes.all_locked:
            self.place_now()
        self.boxes_changed()

    def refresh(self) -> None:
        """Recompute the rubber band from the last cursor and the boxes (a typed value changed)."""
        self.changed()

    def place_now(self) -> None:
        """Every box locked and Enter pressed: place the entity without a click."""

    def check_boxes(self) -> bool:
        """Before placing: every typed box must read; else say so and keep placing."""
        if self.boxes is None or not self.boxes.shown:
            return True
        try:
            self.boxes.check()
        except Exception as exc:  # noqa: BLE001
            self._refuse_box(plain_words(exc))
            return False
        return True

    def add_box_dimensions(self, targets: dict[str, tuple[str, list[str], int, tuple[float, float]]]) -> None:
        """After the entity is in the working copy: one driving dimension per
        typed box, its expression the typed text (``targets``: key -> (type,
        refs, quadrant, text offset in sketch mm)). An angle past 180 is
        stored as the angle shown with the quadrant that puts the line on
        the right side of the axis."""
        if self.boxes is None or not self.boxes.shown:
            return
        self.add_typed_dimensions([(key, self.boxes.typed_value(key), text) for key, text in self.boxes.dimensioned()], targets)

    def add_typed_dimensions(self, typed: list[tuple[str, float, str]], targets: dict[str, tuple[str, list[str], int, tuple[float, float]]]) -> None:
        """``add_box_dimensions`` for values typed earlier (``typed``: key, value, text),
        such as a staged tool's first boxes, already hidden at placement."""
        sketch = self.editor.sketch
        for key, value, text in typed:
            if key not in targets:
                continue
            kind, refs, quadrant, offset = targets[key]
            expr = text.strip()
            if kind == "angle":
                value = value % 360.0
                if value > 180.0:
                    value, quadrant, expr = 360.0 - value, 1, ""
            if kind in ("distance_x", "distance_y"):
                refs = order_refs_for_extent(sketch, kind, refs)
            dimension = sketch.add_dimension(kind, refs, value, expr=expr, dimension_id=self.session.document.allocate_dimension_id(), quadrant=quadrant)
            dimension.text_offset = (float(offset[0]), float(offset[1]))

    # canvas callbacks -------------------------------------------------------------
    def track(self, event) -> None:
        self.cursor_xy = event.xy
        if event.plane_point is not None:
            self.cursor_raw = event.plane_point

    def press(self, event) -> bool:
        self.track(event)
        self.press_pos = event.xy
        self.dragging = False
        self.grabbed = self.handle_at(event.xy)
        return True

    def move(self, event) -> bool:
        self.track(event)
        self.last_event = event  # every tool's move calls this: what the dwell re-runs (``resnap``)
        if self.press_pos is not None and not self.dragging and math.dist(self.press_pos, event.xy) > CLICK_SLOP:
            self.dragging = True
        if self.grabbed is not None and self.dragging and event.plane_point is not None:
            self.drag_handle(self.grabbed, event.plane_point)  # the grip's drag (API 1.10), only past the click slop (decision 83)
        return True

    def release(self, event) -> bool:
        self.track(event)
        if self.is_click(event):
            self.last_point = self.cursor if self.cursor is not None else event.plane_point  # the point the click lands on, snapped
        return True

    def double_click(self, event) -> bool:
        return True

    def right_press(self, event) -> bool:
        """A right click while a tool runs opens the marking menu (Cancel, OK)
        without picking anything: body elements are not pickable inside a
        sketch (plan 1.2 departure)."""
        return True

    def escape(self) -> bool:
        """Esc from the canvas: the editor ends the tool (calling ``cancel``)."""
        self.editor.escape()
        return True

    def cancel(self) -> None:
        """Drop the rubber-band entity; the editor then removes the tool."""
        self.hide_boxes()
        self.press_pos = None
        self.cursor = None
        self.snap_hit = None
        self.inference.clear()
        self.changed()

    def accept(self) -> None:
        """Enter: end the tool, keeping what was drawn."""
        self.cancel()

    def stop(self) -> None:
        self.hide_boxes()
        self.cursor = None
        self.snap_hit = None
        self.inference.clear()
        self.changed()


# ---------------------------------------------------------------------------- Line


def tangent_arc(start, direction, target):
    """Centre, radius, start and end angles of the arc tangent to
    ``direction`` at ``start`` through ``target``; None when the target lies
    on the tangent line (no arc)."""
    dx, dy = direction
    length = math.hypot(dx, dy)
    if length < 1e-12:
        return None
    dx, dy = dx / length, dy / length
    nx, ny = -dy, dx
    qx, qy = target[0] - start[0], target[1] - start[1]
    dot = qx * nx + qy * ny
    if abs(dot) < 1e-9:
        return None
    r = (qx * qx + qy * qy) / (2 * dot)
    cx, cy = start[0] + nx * r, start[1] + ny * r
    a0 = math.atan2(start[1] - cy, start[0] - cx)
    a1 = math.atan2(target[1] - cy, target[0] - cx)
    sweep = a1 - a0
    while sweep <= -math.pi:
        sweep += 2 * math.pi
    while sweep > math.pi:
        sweep -= 2 * math.pi
    if r > 0 and sweep < 0:
        sweep += 2 * math.pi
    if r < 0 and sweep > 0:
        sweep -= 2 * math.pi
    return (cx, cy), abs(r), a0, a0 + sweep


def tangent_arc_with_radius(start, direction, target, radius: float):
    """The tangent arc of a typed radius: the cursor picks the side of the
    tangent line and how far round the arc goes; None without a direction."""
    dx, dy = direction
    length = math.hypot(dx, dy)
    if length < 1e-12 or radius <= 0:
        return None
    dx, dy = dx / length, dy / length
    nx, ny = -dy, dx
    qx, qy = target[0] - start[0], target[1] - start[1]
    side = 1.0 if qx * nx + qy * ny >= 0 else -1.0
    cx, cy = start[0] + nx * radius * side, start[1] + ny * radius * side
    a0 = math.atan2(start[1] - cy, start[0] - cx)
    a1 = math.atan2(target[1] - cy, target[0] - cx)
    sweep = (a1 - a0) % (2 * math.pi)
    if side < 0:
        sweep = sweep - 2 * math.pi  # clockwise
    if abs(sweep) < 1e-6:
        return None
    return (cx, cy), radius, a0, a0 + sweep


def polar_degrees(dx: float, dy: float) -> float:
    """The direction's angle from the sketch X axis, 0 to 360 counter-clockwise."""
    return math.degrees(math.atan2(dy, dx)) % 360.0


LINE_FIELDS = (ValueField("length", "Length", "mm", "distance"), ValueField("angle", "Angle", "deg", "angle"))
ARC_FIELDS = (ValueField("radius", "Radius", "mm", "radius"),)


class LineTool(SketchTool):
    tool_id = "line"
    label = "Line"
    FIELDS = LINE_FIELDS

    def __init__(self, session, editor) -> None:
        super().__init__(session, editor)
        self.start: tuple[float, float] | None = None
        self.start_ref: str | None = None  # the point reference the chain continues from (or the existing point the first click snapped to)
        self.start_snap: Snap | None = None  # the first click's snap when it is not onto a point (on a curve, a midpoint, tracking)
        self.chain_entities: list[str] = []
        self.previous: str | None = None  # the previous curve of the chain (for tangency)
        self.direction: tuple[float, float] | None = None  # tangent direction at the current end
        self.arc_preview = None
        self.fresh_start = False  # the press just placed the first point: its release adds nothing
        self.press_curve: tuple[str, str, tuple[float, float]] | None = None  # the first press's line or arc a press-drag leaves (N16)
        self.line_boxes = self.boxes
        self.arc_boxes = self.make_boxes(ARC_FIELDS)

    def chain_active(self) -> bool:
        return self.start is not None and bool(self.chain_entities)

    def check_point(self):
        return self.start if self.chain_active() else None

    def _on_check(self, event) -> bool:
        p = self.check_point()
        return p is not None and math.dist(self.project(*p), event.xy) <= CHECK_RADIUS

    def end_chain(self) -> None:
        self.start = self.start_ref = self.start_snap = None
        self.press_curve = None
        self.snap_hit = None
        self.chain_entities = []
        self.previous = None
        self.direction = None
        self.arc_preview = None
        self.hide_boxes()
        self.changed()

    # -- the end of the segment being placed --------------------------------------------------------
    def _constrained_end(self, raw: tuple[float, float] | None) -> tuple[float, float] | None:
        """The end the typed length and angle give (None when neither is typed)."""
        if self.start is None:
            return None
        length, angle = self.constrained("length"), self.constrained("angle")
        if length is None and angle is None:
            return None
        sx, sy = self.start
        rx, ry = (raw[0] - sx, raw[1] - sy) if raw is not None else (1.0, 0.0)
        if angle is not None:
            ux, uy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
            if length is None:
                length = max(rx * ux + ry * uy, 0.0)
        else:
            norm = math.hypot(rx, ry)
            ux, uy = (rx / norm, ry / norm) if norm > 1e-12 else (1.0, 0.0)
        return (sx + ux * length, sy + uy * length)

    def _target(self, event):
        """The segment's end for the cursor and its snap: an object snap, a
        tracking line from the start or the inference set (horizontal,
        vertical, parallel, perpendicular, the tangent leaving an arc), the
        grid, or the end the boxes set."""
        constrained = self._constrained_end(event.plane_point if event is not None else self.cursor_raw)
        if constrained is not None:
            return constrained, None  # a typed value: no snap, no inference for this segment
        previous = self.editor.sketch.entities.get(self.previous) if self.previous else None
        from_curve = previous is not None and not isinstance(previous, Line) and self.direction is not None
        return self.find_snap(
            event, anchor=self.start, anchor_ref=self.start_ref, tangent_to_circles=True,
            continue_direction=self.direction if from_curve else None, continue_from=self.previous if from_curve else None,
        )

    def _update_live(self) -> None:
        if self.boxes is self.line_boxes and self.boxes is not None and self.boxes.shown and self.start is not None and self.cursor is not None:
            dx, dy = self.cursor[0] - self.start[0], self.cursor[1] - self.start[1]
            self.boxes.set_live("length", math.hypot(dx, dy))
            self.boxes.set_live("angle", polar_degrees(dx, dy) if math.hypot(dx, dy) > 1e-12 else 0.0)

    def refresh(self) -> None:
        if self.start is None:
            return
        if self.arc_preview is not None and self.boxes is self.arc_boxes:
            self._update_arc_preview(self.cursor_raw)
        else:
            constrained = self._constrained_end(self.cursor_raw)
            if constrained is not None:
                self.cursor, self.snap_hit = constrained, None
            self._update_live()
        self.changed()

    def press(self, event) -> bool:
        super().press(event)
        if self.start is None:
            point, snap = self.find_snap(event)
            self.start, self.start_ref = point, self.point_ref_of(snap)
            self.start_snap = snap if self.start_ref is None else None
            self.press_curve = self._press_curve(snap)
            self._continue_from_curve_end()
            self.snap_hit = None
            self.cursor = point
            self.fresh_start = True
            self.changed()
        return True

    def _continue_from_curve_end(self) -> None:
        """A line started on an existing curve's end (an arc, a spline) takes
        the tangent leaving it, as a chain's line does after a tangent arc
        (9.3, U25): the finders offer it, with its glyph and the Tangent."""
        sketch = self.editor.sketch
        entity = sketch.entities.get(sketch.entity_of(self.start_ref)) if self.start_ref else None
        if entity is None or isinstance(entity, Line):
            return
        direction = end_direction(entity, self.start_ref.partition(".")[2])
        if direction is not None:
            self.previous, self.direction = entity.id, direction

    def _press_curve(self, snap: Snap | None) -> tuple[str, str, tuple[float, float]] | None:
        """N16 (backlog P1 as decision 210 reworded it; Confirm row U98): a first press that lands on the inside of a
        line or on an arc (an on-curve snap) and is dragged draws the line perpendicular to that line, or tangent to
        that arc, at the press: the constraint, the curve and the unit direction the drag runs along. A line's or an
        arc's midpoint is inside it too (the midpoint snap wins near the middle, and anywhere with Shift; S104, and on
        an arc since N19): the drag starts there, held by a Midpoint. A crossing of two curves, Ctrl (no snap), a
        circle, an ellipse or a spline: as before."""
        if snap is None or snap.kind not in ("on_curve", "midpoint") or not snap.ref:
            return None
        entity = self.editor.sketch.entities.get(snap.ref)
        if isinstance(entity, Line):
            dx, dy = entity.end[0] - entity.start[0], entity.end[1] - entity.start[1]
            kind, (ux, uy) = "perpendicular", (-dy, dx)
        elif isinstance(entity, Arc):
            rx, ry = snap.point[0] - entity.center[0], snap.point[1] - entity.center[1]
            kind, (ux, uy) = "tangent", (-ry, rx)
        else:
            return None
        norm = math.hypot(ux, uy)
        return (kind, entity.id, (ux / norm, uy / norm)) if norm > 1e-12 else None

    def _along_press_curve(self, raw: tuple[float, float]) -> tuple[tuple[float, float], Snap]:
        """The press-drag's end: the cursor projected on the press curve's normal or tangent through the start, and the
        snap it stands for (the Perpendicular or Tangent glyph beside the cursor; the constraint when placed)."""
        assert self.press_curve is not None and self.start is not None
        kind, curve, (ux, uy) = self.press_curve
        sx, sy = self.start
        t = (raw[0] - sx) * ux + (raw[1] - sy) * uy
        end = (sx + t * ux, sy + t * uy)
        if kind == "tangent":  # snap_constraints: a tracking tangent writes Tangent between the arc and the new line
            return end, Snap("tangent", end, curve, group="tracking", lines=((self.start, end),), glyph="tangent")
        return end, Snap("perpendicular", end, refs=(curve,), group="tracking", lines=((self.start, end),), glyph="perpendicular")

    def _update_arc_preview(self, target) -> None:
        if self.start is None or self.direction is None or target is None:
            return
        radius = self.constrained("radius")
        if radius is not None:
            self.arc_preview = tangent_arc_with_radius(self.start, self.direction, target, radius)
        else:
            self.arc_preview = tangent_arc(self.start, self.direction, target)
        if self.arc_preview is not None and self.boxes is self.arc_boxes and self.boxes.shown:
            self.boxes.set_live("radius", self.arc_preview[1])
        self.cursor = target

    def move(self, event) -> bool:
        super().move(event)
        if self.start is None:
            self.cursor, self.snap_hit = self.find_snap(event)
            self.changed()
            return True
        if self.fresh_start and self.dragging and self.press_curve is not None and event.plane_point is not None:
            self.cursor, self.snap_hit = self._along_press_curve(event.plane_point)  # N16: along the normal or the tangent
            self.changed()
            return True
        if self.dragging and self.press_pos is not None and self.chain_active() and self.direction is not None and event.plane_point is not None:
            if math.dist(self.project(*self.start), self.press_pos) <= SNAP_PIXELS:
                if self.boxes is not self.arc_boxes:
                    self.show_boxes(self.arc_boxes)  # the radius box, typed during the drag (5.4)
                self.snap_hit = None
                self._update_arc_preview(event.plane_point)
                self.move_boxes()
                self.changed()
                return True
        self.cursor, self.snap_hit = self._target(event)
        self._update_live()
        self.move_boxes()
        self.changed()
        return True

    def release(self, event) -> bool:
        super().release(event)
        if self.press_pos is None or self.start is None:
            self.press_pos = None
            return True
        click = self.is_click(event)
        self.press_pos = None
        if self.fresh_start:
            self.fresh_start = False
            press_curve, self.press_curve = self.press_curve, None
            if not click and press_curve is not None and (event.plane_point or self.cursor_raw) is not None:
                self.press_curve = press_curve
                end, snap = self._along_press_curve(event.plane_point or self.cursor_raw)
                self.press_curve = None
                if not self.too_small(self.start, end):
                    self._add_line_to(end, snap)  # N16: the coincident on the curve at the start, Perpendicular or Tangent
                    return True
                self.cursor, self.snap_hit = self._target(event)  # too short: the first point alone, no N16 band or glyph left
            if click or self.arc_preview is None:
                self.show_boxes(self.line_boxes)  # the first point is in: Length and Angle beside the cursor (5.1)
                return True
        if self.arc_preview is not None and not click:
            self._add_arc(event)
            return True
        self.arc_preview = None
        if not click:
            self.cursor, self.snap_hit = self._target(event)  # a plain drag ends where it was released
        if self.chain_active() and self._on_check(event):
            self.end_chain()
            return True
        if self.cursor is None or self.too_small(self.start, self.cursor, typed=self.typed_size("length")):
            return True  # the press that placed the first point, or a click on the current end
        if not self.check_boxes():
            return True
        end, snap = self._target(event)
        self._add_line_to(end, snap)
        return True

    def place_now(self) -> None:
        end = self._constrained_end(self.cursor_raw)
        if end is not None and self.start is not None and not self.too_small(self.start, end, typed=self.typed_size("length")):
            self._add_line_to(end, None)

    def _add_line_to(self, end, snap: Snap | None) -> None:
        """One segment from the current start to ``end``, made by the Line operation (item E5b; ``build_given``): the
        chain's joint (no badge), the first click's snap, what the end's snap stands for and the typed values. The
        chain then goes on from the new line's end."""
        if self.start is None or self.too_small(self.start, end, typed=self.boxes is self.line_boxes and self.typed_size("length")):
            return
        values = self.typed_texts() if self.boxes is self.line_boxes else {}
        result = self.operate([place_param(self.start, self.start_snap, self.start_ref), place_param(end, snap)], values)
        if result is None:
            self.changed()  # refused (the typed values cannot be met): nothing placed
            return
        line_id = result["added"][0]
        self.chain_entities.append(line_id)
        self.start_snap = None
        if snap is not None and snap.group == "object":
            self.end_chain()  # closed onto the chain's start, or snapped onto existing geometry: the chain ends (5.1)
            return
        placed = self.editor.sketch.entities[line_id]
        self.snap_hit = None
        self.start, self.start_ref = placed.end, f"{line_id}.end"
        self.previous = line_id
        self.direction = (placed.end[0] - placed.start[0], placed.end[1] - placed.start[1])
        self.cursor = placed.end
        self.show_boxes(self.line_boxes)  # fresh boxes for the next segment
        self.changed()

    def build_given(self, places: list[tuple[Point2, Snap | None]]) -> str | bool:
        """The Line operation (item E5b): the segment from the first place to the second; a joint (no badge) or the
        first place's snap at its start, what the second's snap stands for at its end (a Horizontal or Vertical on the
        line itself when it aligns with its own start), and the typed Length and Angle as driving dimensions."""
        need_places(self.label, places, 2, "its start and its end")
        (start, start_snap), (end, end_snap) = places
        self.start, self.start_ref = start, self.point_ref_of(start_snap)
        self.start_snap = start_snap if self.start_ref is None else None
        self.load_given_boxes(self.line_boxes)
        length = self.constrained("length")  # a typed Length drives the line after its places (S139 (1), decision 342)
        if self.too_small(start, end, typed=self.typed_size("length"), limit=LINE_LIMIT) or (length is not None and length < LINE_LIMIT):
            self.say("Line: its two ends are too close together")
            return False
        sketch = self.editor.sketch
        line = sketch.add_line(start, end, self.new_linetype)
        if self.start_ref is not None:
            sketch.add_constraint("coincident", [self.start_ref, f"{line.id}.start"], badge=False)
        elif self.start_snap is not None:
            self.apply_snap(self.start_snap, f"{line.id}.start")
        self.apply_snap(end_snap, f"{line.id}.end", line.id, self.start_ref or ANCHOR)
        self._add_line_dimensions(line.id, start, end)
        return "Line"

    def _add_line_dimensions(self, line_id: str, start, end) -> None:
        dx, dy = end[0] - start[0], end[1] - start[1]
        length = math.hypot(dx, dy)
        gap = DIMENSION_GAP_PIXELS * self.mm_per_pixel()
        normal = (-dy / length * gap, dx / length * gap) if length > 1e-12 else (0.0, gap)
        angle = self.constrained("angle")
        theta = (angle if angle is not None else polar_degrees(dx, dy)) % 360.0
        bisector = math.radians(theta / 2.0 if theta <= 180.0 else theta / 2.0 + 180.0)
        reach = (DIMENSION_GAP_PIXELS + 6.0) * self.mm_per_pixel()
        self.add_box_dimensions({
            "length": ("distance", [f"{line_id}.start", f"{line_id}.end"], 0, normal),
            "angle": ("angle", [X_AXIS, line_id], 0, (reach * math.cos(bisector), reach * math.sin(bisector))),
        })

    def _add_arc(self, event) -> None:
        arc_def = self.arc_preview
        self.arc_preview = None
        if arc_def is None or self.start is None or self.previous is None:
            self.show_boxes(self.line_boxes)
            return
        (cx, cy), r, a0, a1 = arc_def
        end = event.plane_point if self.constrained("radius") is None else (cx + r * math.cos(a1), cy + r * math.sin(a1))
        if end is None or self.too_small(self.start, end, typed=self.boxes is self.arc_boxes and self.typed_size("radius")) or r <= 0 or not self.check_boxes() or self.start_ref is None or self.cursor is None or self.direction is None:
            self.show_boxes(self.line_boxes)
            self.changed()
            return
        # the Tangent Arc operation (item E5b) leaving the chain's end along its direction, through the point the
        # preview was drawn to (``_update_arc_preview``): the same arc, its joint and its Tangent to the previous curve
        values = self.typed_texts() if self.boxes is self.arc_boxes else {}
        result = self.operate(
            [place_param(self.start, None, self.start_ref), place_param(self.cursor, None)], values, "sketch.arc.tangent",
            curve=self.previous, direction=[float(self.direction[0]), float(self.direction[1])],
        )
        if result is None:
            self.show_boxes(self.line_boxes)
            self.changed()
            return
        arc_id = result["added"][0]
        self.chain_entities.append(arc_id)
        arc = self.editor.sketch.entities[arc_id]
        self.start, self.start_ref = arc.end, f"{arc_id}.end"
        self.previous = arc_id
        sign = 1.0 if (a1 - a0) > 0 else -1.0
        self.direction = (-math.sin(a1) * sign, math.cos(a1) * sign)
        self.cursor = self.start
        self.show_boxes(self.line_boxes)
        self.changed()

    def double_click(self, event) -> bool:
        self.press_pos = None
        if self.chain_active():
            self.end_chain()
        return True

    def cancel(self) -> None:
        self.end_chain()
        super().cancel()

    def accept(self) -> None:
        self.end_chain()
        super().accept()

    def preview_items(self) -> list[tuple]:
        items: list[tuple] = []
        if self.start is not None and self.cursor is not None:
            if self.arc_preview is not None:
                (cx, cy), r, a0, a1 = self.arc_preview
                items.append(("arc", (cx, cy), r, a0, a1))
            elif self.cursor != self.start:
                items.append(("line", self.start, self.cursor))
        items += self.snap_items()
        check = self.check_point()
        if check is not None:
            items.append(("check", check))
        return items


# ---------------------------------------------------------------------------- Rectangle


class RectangleTool(SketchTool):
    tool_id = "rectangle"
    label = "2-Point Rectangle"
    FIELDS = (ValueField("width", "Width", "mm", "distance"), ValueField("height", "Height", "mm", "distance"))

    def __init__(self, session, editor) -> None:
        super().__init__(session, editor)
        self.corner: tuple[float, float] | None = None
        self.corner_ref: str | None = None
        self.corner_snap: Snap | None = None  # the first corner's snap when it is not onto a point

    def _opposite(self, raw: tuple[float, float] | None) -> tuple[float, float] | None:
        """The opposite corner the typed width and height give (None when neither is typed)."""
        if self.corner is None:
            return None
        width, height = self.constrained("width"), self.constrained("height")
        if width is None and height is None:
            return None
        x0, y0 = self.corner
        rx, ry = (raw[0] - x0, raw[1] - y0) if raw is not None else (1.0, 1.0)
        dx = (width if width is not None else abs(rx)) * (1.0 if rx >= 0 else -1.0)
        dy = (height if height is not None else abs(ry)) * (1.0 if ry >= 0 else -1.0)
        return (x0 + dx, y0 + dy)

    def _update_live(self) -> None:
        if self.boxes is not None and self.boxes.shown and self.corner is not None and self.cursor is not None:
            self.boxes.set_live("width", abs(self.cursor[0] - self.corner[0]))
            self.boxes.set_live("height", abs(self.cursor[1] - self.corner[1]))

    def refresh(self) -> None:
        opposite = self._opposite(self.cursor_raw)
        if opposite is not None:
            self.cursor, self.snap_hit = opposite, None
        self._update_live()
        self.changed()

    def press(self, event) -> bool:
        super().press(event)
        if self.corner is None:
            self.corner, snap = self.find_snap(event)
            self.corner_ref = self.point_ref_of(snap)
            self.corner_snap = snap if self.corner_ref is None else None
            self.snap_hit = None
            self.cursor = self.corner
            self.changed()
        return True

    def move(self, event) -> bool:
        super().move(event)
        opposite = self._opposite(event.plane_point)
        if opposite is not None:
            self.cursor, self.snap_hit = opposite, None
        else:
            self.cursor, self.snap_hit = self.find_snap(event)
        self._update_live()
        self.move_boxes()
        self.changed()
        return True

    def release(self, event) -> bool:
        super().release(event)
        if self.press_pos is None:
            return True
        click = self.is_click(event)
        self.press_pos = None
        if self.corner is None:
            return True
        if click and self.cursor is not None and self.too_small(self.corner, self.cursor) and not self.typed_size("width", "height"):
            if self.boxes is not None and not self.boxes.shown:
                self.show_boxes()  # the first corner is in: Width and Height beside the cursor (5.2)
            return True  # the click that placed the first corner
        if not self.check_boxes():
            return True
        opposite = self._opposite(event.plane_point)
        point, snap = (opposite, None) if opposite is not None else self.find_snap(event)
        self._add_rectangle(point, snap)
        return True

    def place_now(self) -> None:
        opposite = self._opposite(self.cursor_raw)
        if opposite is not None:
            self._add_rectangle(opposite, None)

    def _add_rectangle(self, point, snap: Snap | None) -> None:
        """The rectangle by its operation (item E5b; ``build_given``); the tool then waits for the next one."""
        if self.corner is None:
            return
        (x0, y0), (x1, y1) = self.corner, point
        if abs(x1 - x0) < 1e-9 or abs(y1 - y0) < 1e-9 or self.too_small(self.corner, point, typed=self.typed_size("width", "height")):
            return
        values, corner = self.typed_texts(), place_param(self.corner, self.corner_snap, self.corner_ref)
        self.corner = self.corner_ref = self.corner_snap = None
        self.snap_hit = None
        self.hide_boxes()
        self.operate([corner, place_param(point, snap)], values)
        self.changed()

    def build_given(self, places: list[tuple[Point2, Snap | None]]) -> str | bool:
        """The 2-Point Rectangle operation (item E5b): four lines from the first corner to the opposite one, badge-less
        joints, Horizontal and Vertical on the sides, each corner's snap, the typed Width and Height."""
        need_places(self.label, places, 2, "a corner and the opposite corner")
        (corner, corner_snap), (point, snap) = places
        self.corner_ref = self.point_ref_of(corner_snap)
        self.corner_snap = corner_snap if self.corner_ref is None else None
        self.load_given_boxes(self.boxes)
        (x0, y0), (x1, y1) = corner, point
        if abs(x1 - x0) < LINE_LIMIT or abs(y1 - y0) < LINE_LIMIT or self.too_small(corner, point, typed=self.typed_size("width", "height")):  # decisions 337, 338, 342
            self.say(f"{self.label}: the opposite corner must lie away from the first in both directions")
            return False
        sketch = self.editor.sketch
        linetype = self.new_linetype
        a = sketch.add_line((x0, y0), (x1, y0), linetype)
        b = sketch.add_line((x1, y0), (x1, y1), linetype)
        c = sketch.add_line((x1, y1), (x0, y1), linetype)
        d = sketch.add_line((x0, y1), (x0, y0), linetype)
        for p, q in ((a, b), (b, c), (c, d), (d, a)):
            sketch.add_constraint("coincident", [f"{p.id}.end", f"{q.id}.start"], badge=False)
        sketch.add_constraint("horizontal", [a.id])
        sketch.add_constraint("vertical", [b.id])
        sketch.add_constraint("horizontal", [c.id])
        sketch.add_constraint("vertical", [d.id])
        if self.corner_ref is not None:
            sketch.add_constraint("coincident", [self.corner_ref, f"{a.id}.start"], badge=False)
        elif self.corner_snap is not None:
            self.apply_snap(self.corner_snap, f"{a.id}.start")
        self.apply_snap(snap, f"{c.id}.start")
        gap = DIMENSION_GAP_PIXELS * self.mm_per_pixel()
        self.add_box_dimensions({
            "width": ("distance_x", [f"{a.id}.start", f"{a.id}.end"], 0, (0.0, -gap if y1 >= y0 else gap)),  # outside the bottom side
            "height": ("distance_y", [f"{b.id}.start", f"{b.id}.end"], 0, (gap if x1 >= x0 else -gap, 0.0)),  # outside the right side
        })
        return "Rectangle"

    def cancel(self) -> None:
        self.corner = self.corner_ref = self.corner_snap = None
        super().cancel()

    def preview_items(self) -> list[tuple]:
        items: list[tuple] = []
        if self.corner is not None and self.cursor is not None and self.cursor != self.corner:
            (x0, y0), (x1, y1) = self.corner, self.cursor
            items += [("line", (x0, y0), (x1, y0)), ("line", (x1, y0), (x1, y1)), ("line", (x1, y1), (x0, y1)), ("line", (x0, y1), (x0, y0))]
        return items + self.snap_items()


# ---------------------------------------------------------------------------- Circle


class CircleTool(SketchTool):
    tool_id = "circle"
    label = "Center Diameter Circle"
    FIELDS = (ValueField("diameter", "Diameter", "mm", "diameter"),)

    def __init__(self, session, editor) -> None:
        super().__init__(session, editor)
        self.center: tuple[float, float] | None = None
        self.center_ref: str | None = None
        self.center_snap: Snap | None = None  # the centre's snap when it is not onto a point (concentric, on a curve, tracking)

    def _radius(self, point) -> float:
        diameter = self.constrained("diameter")
        if diameter is not None:
            return diameter / 2.0
        return math.dist(self.center, point) if self.center is not None and point is not None else 0.0

    def _update_live(self) -> None:
        if self.boxes is not None and self.boxes.shown and self.center is not None and self.cursor is not None:
            self.boxes.set_live("diameter", 2.0 * math.dist(self.center, self.cursor))

    def refresh(self) -> None:
        self._update_live()
        self.changed()

    def press(self, event) -> bool:
        super().press(event)
        if self.center is None:
            self.center, snap = self.find_snap(event, placing="center")
            self.center_ref = self.point_ref_of(snap)
            self.center_snap = snap if self.center_ref is None else None
            self.snap_hit = None
            self.cursor = self.center
            self.changed()
        return True

    def move(self, event) -> bool:
        super().move(event)
        self.cursor, self.snap_hit = self.find_snap(event, placing="center" if self.center is None else "point")
        self._update_live()
        self.move_boxes()
        self.changed()
        return True

    def release(self, event) -> bool:
        super().release(event)
        if self.press_pos is None:
            return True
        click = self.is_click(event)
        self.press_pos = None
        if self.center is None:
            return True
        if click and self.cursor is not None and self.too_small(self.center, self.cursor) and self.constrained("diameter") is None:
            if self.boxes is not None and not self.boxes.shown:
                self.show_boxes()  # the centre is in: Diameter beside the cursor (5.3)
            return True
        if not self.check_boxes():
            return True
        point, snap = self.find_snap(event)
        self._add_circle(point, snap if self.constrained("diameter") is None else None)
        return True

    def place_now(self) -> None:
        self._add_circle(self.cursor_raw)

    def _add_circle(self, point: Point2 | None, edge_snap: Snap | None = None) -> None:
        """The circle through ``point`` (or of the typed diameter) by its operation (item E5b; ``build_given``)."""
        radius = self._radius(point)
        if self.center is None or radius <= 0 or self.too_small(self.center, (self.center[0] + radius, self.center[1]), typed=self.typed_size("diameter")):
            return
        places = [place_param(self.center, self.center_snap, self.center_ref)] + ([place_param(point, edge_snap)] if point is not None else [])
        values = self.typed_texts()
        self.center = self.center_ref = self.center_snap = None
        self.snap_hit = None
        self.hide_boxes()
        self.operate(places, values)
        self.changed()

    def build_given(self, places: list[tuple[Point2, Snap | None]]) -> str | bool:
        """The Center Diameter Circle operation (item E5b): the circle about the first place, through the second or of
        the typed Diameter; its centre's snap (a point: a badge-less coincident; a circle's centre: Concentric; a
        curve: on it) and, for the edge, an existing point it passes through (a point-on-circle coincident; other edge
        snaps only place the click)."""
        if len(places) not in (1, 2):
            raise coded(SketchError(f"{self.label} takes its centre and a place on the circle; with a typed Diameter the place may be left out"), "command.params.invalid", params=("points",))
        (center, center_snap), (point, edge_snap) = places[0], (places[1] if len(places) == 2 else (None, None))
        self.center, self.center_ref = center, self.point_ref_of(center_snap)
        self.center_snap = center_snap if self.center_ref is None else None
        self.load_given_boxes(self.boxes)
        if self.constrained("diameter") is not None:
            edge_snap = None  # a typed diameter: the click only chose where the boxes stood
        radius = self._radius(point)
        if radius <= 0 or self.too_small(center, (center[0] + radius, center[1]), typed=self.typed_size("diameter")):
            self.say(f"{self.label}: give a place on the circle away from its centre, or a Diameter")
            return False
        sketch = self.editor.sketch
        circle = sketch.add_circle(center, radius, self.new_linetype)
        if self.center_ref is not None:
            sketch.add_constraint("coincident", [self.center_ref, f"{circle.id}.center"], badge=False)
        elif self.center_snap is not None:
            self.apply_snap(self.center_snap, f"{circle.id}.center", circle.id)
        edge_ref = self.point_ref_of(edge_snap)
        if edge_ref is not None and sketch.entity_of(edge_ref) != circle.id:
            sketch.add_constraint("coincident", [edge_ref, circle.id])
        reach = (radius + (DIMENSION_GAP_PIXELS + 6.0) * self.mm_per_pixel()) / math.sqrt(2.0)
        self.add_box_dimensions({"diameter": ("diameter", [circle.id], 0, (reach, reach))})
        return "Circle"

    def cancel(self) -> None:
        self.center = self.center_ref = self.center_snap = None
        super().cancel()

    def preview_items(self) -> list[tuple]:
        items: list[tuple] = []
        if self.center is not None and self.cursor is not None and self.cursor != self.center:
            radius = self._radius(self.cursor)
            if radius > 0:
                items.append(("circle", self.center, radius))
        return items + self.snap_items()


TOOLS = {LineTool.tool_id: LineTool, RectangleTool.tool_id: RectangleTool, CircleTool.tool_id: CircleTool}
