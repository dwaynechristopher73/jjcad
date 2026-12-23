"""Sketch mode in the window: Create Sketch's plane pick, entering and
leaving the mode, the active sketch's display on the topmost layer, the
tools on the canvas, the DOF label and the status messages.

One ``SketchController`` per session (``controller(session)``). Core keeps
the model and the editor; this module is the Qt-side glue the sketch
plugin's commands call. Plane pick: ``Create Sketch`` installs
``PlanePick`` on the canvas and shows the three origin planes; a click on
one of them or on a flat body face creates the ``SketchFeature`` (an empty
sketch, pushed at once so it is undoable), remembers the camera, turns to
the plane when Auto look at sketch is on (U1) and enters sketch mode. A
sketch tool key pressed outside a sketch starts the pick with that tool
pending (reference section 1). Finish Sketch keeps an empty sketch (U5),
restores the camera when the preference is on, and puts the sketch back on
the depth-tested layer.
"""

from __future__ import annotations

import logging
import math
from typing import Any

from OCP.GeomAbs import GeomAbs_Plane
from PySide6.QtCore import QPointF
from PySide6.QtWidgets import QWidget

from jjcad.core.errors import Fix, fixes_of, worded_error
from jjcad.core.selection import kind_of_id
from jjcad.core.sketch import grid
from jjcad.core.sketch.badges import pick_badge
from jjcad.core.sketch.dimension_display import pick_dimension
from jjcad.core.sketch.display import point_groups, style_groups
from jjcad.core.sketch.editor import SketchEditor
from jjcad.core.sketch.grid import GRID_MIN_PIXELS, GRID_SPACING, GRID_STEPS  # noqa: F401 - the tests read them here
from jjcad.core.sketch.hittest import PICK_PIXELS, box_select, grid_pixels_per_mm, pick, pixels_per_mm
from jjcad.core.sketch.model import SketchError
from jjcad.core.sketch.profiles import make_edge
from jjcad.core.sketch.regions import pick_region
from jjcad.core.sketch.solve import joined, short_words
from jjcad.kernel import topo
from jjcad.plugins.sketch.dimension_box import DimensionValueBox
from jjcad.plugins.sketch.feature import SketchFeature
from jjcad.plugins.sketch.text_tools import EDIT_DIALOG
from jjcad.plugins.sketch.tool_boxes import ToolValueBoxHost
from jjcad.plugins.sketch.tools import CLICK_SLOP

log = logging.getLogger(__name__)

PLANE_PROMPT = "Select a plane for the sketch: an origin plane or a flat face"
# Fusion's own words (item E9): the dialog "Over-constrained sketch", "This dimension would over-constrain the sketch.
# Create a Driven dimension instead?" (Autodesk support, "Over-constrained sketch warning in Fusion"; Confirm rows U118, U119)
OVER_CONSTRAINED_TITLE = "Over-constrained sketch"
OVER_CONSTRAINED_TEXT = "This dimension would over-constrain the sketch. Create a Driven dimension instead?"
NOT_FLAT = "That is not a flat face. Pick one of the origin planes or a flat face of a body"
GRID_EXTENT = 100.0
GRID_LINES = 60  # lines each side of the origin
# the grid's spacing, Adaptive or Grid Settings' Fixed (chunk 6b item N20): ``jjcad.core.sketch.grid``
STATUS_KEY = "sketch"
_controllers: dict[int, SketchController] = {}
# Tests replace this with a callable answering the over-constraint question (True: Create driven) so a
# test that reaches the dialog by surprise never blocks the suite on a modal box; None shows the dialog.
DIALOG_ANSWER: Any = None


def controller(session) -> SketchController:
    ctl = _controllers.get(id(session))
    if ctl is None or ctl.session is not session:  # a new session can reuse a dead one's id
        ctl = SketchController(session)
        _controllers[id(session)] = ctl
    return ctl


def counting_words(name: str) -> str:
    """The status bar's words while the person's count of sketch ``name`` runs in a worker (item E14)."""
    return f"Counting the degrees of freedom of {name}..."


def _status(session, text: str, ms: int | None = None) -> None:
    """A sketch message in the status bar. With no ``ms`` it stays until the next message replaces it or the next
    command starts, never on a timer (decision 57: Rotate's 37 words were gone in the old 4 s, Dwayne's finding F5)."""
    bar = getattr(session.ui, "statusBar", None)
    if not callable(bar):
        return
    until_command = getattr(bar(), "show_until_next_command", None)
    if ms is None and callable(until_command):
        until_command(text)
    else:
        bar().showMessage(text, ms or 0)
    fixes, offer = fixes_of(text), getattr(bar(), "offer", None)
    if fixes and callable(offer):  # a refusal with its fix: the fix offered beside the sentence (item E6b)
        fix = fixes[0]
        offer(f"Fix: {fix.label}", lambda: run_fix(session, fix))


def judged_in_the_window(session, command_id: str) -> bool:
    """Whether ``command_id`` adds what is judged by a piece's own count past the bound (item E14, decision 481): a
    sketch constraint (a built-in's or an add-on's, registered under any id: API 1.7), a dimension or Toggle Driving,
    which the window hands to ``judging.run_judged`` first."""
    if command_id in ("sketch.dimension", "sketch.toggle_driven"):
        return True
    return any(spec.command_id == command_id for spec in session.registry.sketch_constraints())


def run_fix(session, fix: Fix) -> None:
    """An offered fix clicked: its command run on its values, one execute and one undo step; a refusal of the fix
    itself is said in the status bar as any refusal is. A constraint, a dimension or Toggle Driving goes through the
    window's look first, as its tool's pick does (item E14, decision 514; the ``hamilton`` subagent's FAIL, S219 (1)):
    on a piece past the bound it is checked in a worker and runs with the answer, never judged on this thread."""
    from jjcad.core.execute import CommandRefused

    from jjcad.core.errors import INTERNAL, KERNEL
    from jjcad.plugins.sketch.judging import run_judged

    params = dict(fix.params)

    def go() -> None:
        try:
            session.invoke(fix.command, params)
        except CommandRefused as exc:
            if exc.error.code in (INTERNAL, KERNEL):
                raise  # a fault, not a refusal: the window's own box, as say_refusal sends one
            _status(session, worded_error(exc.error))

    if judged_in_the_window(session, fix.command):
        run_judged(session, fix.command, params, go)
    else:
        go()


class PlanePick:
    """Interaction while Create Sketch waits for a plane."""

    plane = None

    def __init__(self, session, ctl: SketchController, pending_tool: str = "") -> None:
        self.session = session
        self.ctl = ctl
        self.pending_tool = pending_tool
        self.press_pos: tuple[float, float] | None = None

    def press(self, event) -> bool:
        self.press_pos = event.xy
        return True

    def move(self, event) -> bool:
        return False  # the canvas keeps its hover picking (faces highlight)

    def release(self, event) -> bool:
        if self.press_pos is None or math.dist(self.press_pos, event.xy) > CLICK_SLOP:
            self.press_pos = None
            return True
        self.press_pos = None
        canvas = self.session.view
        px, py = canvas.to_device(event.pos)
        name = canvas.scene.pick_origin_plane(px, py)
        if name is not None:
            self.chosen({"kind": "origin", "name": name})
            return True
        element = canvas.scene.pick(px, py)
        if element is not None and kind_of_id(element) == "face":
            for body in self.session.document.bodies.values():
                if element in body.names and topo.face_surface_type(body.names.shape_of(element)) == GeomAbs_Plane:
                    self.chosen({"kind": "face", "id": element})
                    return True
            _status(self.session, NOT_FLAT)
            return True
        if element is not None:
            _status(self.session, NOT_FLAT)
        return True

    def chosen(self, plane: dict) -> None:
        """A plane or planar face was clicked: Create Sketch makes the sketch on it (Insert DXF's selector takes it)."""
        self.ctl.create_on(plane, self.pending_tool)

    def take_plane(self, plane: dict) -> bool:
        """A plane picked outside the canvas, an origin plane's row in the Browser (API 1.16; chunk 6b item N27,
        backlog P34): taken as a click on the plane in the canvas is."""
        self.press_pos = None
        self.chosen(plane)
        return True

    def escape(self) -> bool:
        self.ctl.cancel_plane_pick()
        return True

    def stop(self) -> None:
        pass


class SketchSelect:
    """The interaction with no tool running (reference section 8). Hovering
    highlights the sketch item under the cursor, a point before a curve
    (U23). A click selects it, Ctrl toggles, Shift adds, a click on empty
    canvas clears. A left drag from empty canvas is a box selection with
    the Phase 1 rubber band: left to right encloses, right to left crosses.
    Esc clears and never leaves the sketch. A left drag from a point or a
    curve is a direct drag (section 6.9): the editor's ``DragSession`` moves
    the geometry with the live solver on every move and commits once on the
    release. Every left press and move is consumed, so no body face, edge or
    vertex is hovered or picked while a sketch is open (plan 1.2 departure
    until Phase 4's Project tool); a right click selects the sketch item
    under the cursor first, for the marking menu's context list (carry-over
    A)."""

    def __init__(self, session, editor: SketchEditor) -> None:
        self.session = session
        self.editor = editor
        self.plane = editor.plane
        self.press_pos: tuple[float, float] | None = None
        self.press_event = None
        self.hit: str | None = None
        self.boxing = False
        self.dragging = False
        self.text_dragging = False  # a dimension's text follows the pointer (reference 10.2)
        self._text_start: tuple[float, float] | None = None  # the text offset when the press landed

    def _project(self, x: float, y: float) -> tuple[float, float]:
        p = self.session.view.plane_to_screen(self.plane, x, y)
        return (p.x(), p.y())

    def _painter(self):
        overlay = getattr(self.session.ui, "canvas_overlay", None)
        if overlay is None:
            return None
        try:
            return overlay.painter("sketch")
        except KeyError:
            return None

    def _mm_per_pixel(self) -> float:
        pixels = pixels_per_mm(self._project)  # read over a span, as the drawing tools read it (X21)
        return 1.0 / pixels if pixels > 1e-9 else 1.0

    def _dimension_at(self, xy: tuple[float, float]) -> str | None:
        """The dimension whose text box is under the cursor (the painter's last frame), with Show Dimensions on."""
        if not self.editor.sketch.options.get("show_dimensions", True):
            return None
        painter = self._painter()
        if painter is None:
            return None
        boxes = {did: (r.left(), r.top(), r.right(), r.bottom()) for did, r in painter.dimension_boxes.items() if did in self.editor.sketch.dimensions}
        return pick_dimension(boxes, xy)

    def _visible(self, item: str | None) -> str | None:
        """Hidden construction geometry (Show Construction Geometries off) is not picked."""
        if item is None or item.startswith("profile:") or self.editor.sketch.options.get("show_construction", True):
            return item
        entity = self.editor.sketch.entities.get(self.editor.sketch.entity_of(item))
        return None if entity is not None and entity.linetype == "construction" else item

    def _pick(self, event, regions: bool = True) -> str | None:
        """A badge first (drawn on top, generous hit box, 6.8), then a point,
        then a curve, then (``regions``) the smallest shaded profile under the
        cursor as ``profile:<its boundary's id>`` (section 8), unless Show Profile is off."""
        sketch = self.editor.sketch
        handle = self._handle_at(event.xy)  # a selected spline's handle ends lie on top of everything
        if handle is not None:
            return handle
        if sketch.options.get("show_constraints", True):
            view = self.session.view
            painter = self._painter()
            texts = painter.offset_texts(self.editor) if painter is not None else None  # an offset's badge stands clear of its dimension's text (F21)
            badge = pick_badge(sketch, event.xy, self._project, (0.0, 0.0, float(view.width()), float(view.height())), texts)  # where the painter drew it
            if badge is not None:
                return badge
        dimension = self._dimension_at(event.xy)  # dimension text next: drawn over the geometry
        if dimension is not None:
            return dimension
        hit = self._visible(pick(sketch, event.xy, self._project, PICK_PIXELS, near=self.editor.nearby()))
        if hit is None and regions and event.plane_point is not None and self.editor.regions:
            index = pick_region(self.editor.regions, event.plane_point)
            if index is not None:
                return self.editor.profile_item(index)
        return hit

    def _handle_at(self, xy) -> str | None:
        """The end of a selected spline's handle under the cursor, as ``<spline>#<name>`` (reference 5.8)."""
        painter = self._painter()
        if painter is None:
            return None
        best = None
        for spline_id, name, _a, b in painter.handles(self.editor):
            d = math.dist(self._project(*b), xy)
            if d <= PICK_PIXELS and (best is None or d < best[0]):
                best = (d, f"{spline_id}#{name}")
        return best[1] if best else None

    def press(self, event) -> bool:
        self.hit = self._pick(event)
        self.press_pos = event.xy
        self.press_event = event
        self.boxing = False
        self.dragging = False
        self.held = False
        self.text_dragging = False
        self._text_start = self.editor.sketch.dimensions[self.hit].text_offset if self.hit in self.editor.sketch.dimensions else None
        return True

    def move(self, event) -> bool:
        if self.press_pos is None:
            self.editor.set_hover(self._pick(event, regions=False))
            return True
        if self.held:
            return True
        if (self.hit is None or self.hit.startswith("profile:")) and (self.boxing or math.dist(self.press_pos, event.xy) > CLICK_SLOP):
            self.boxing = True
            self.editor.set_hover(None)
            self.session.view.show_band(self.press_event.pos, event.pos, crossing=event.pos.x() < self.press_event.pos.x())
            return True
        if self.hit in self.editor.sketch.dimensions:
            if self.session.held and math.dist(self.press_pos, event.xy) > CLICK_SLOP:  # a check runs: no edit (item E14, decision 481)
                self.held = True
                _status(self.session, self.session.held)
                return True
            if not controller(self.session).dimension_box.is_open:  # a click while the value box is open inserts the name, never drags
                self._drag_text(event)
            return True
        if self.hit is not None and self.hit not in self.editor.sketch.constraints and not self.editor.sketch.is_origin(self.hit) and event.plane_point is not None:
            if not self.dragging and math.dist(self.press_pos, event.xy) > CLICK_SLOP and self.press_event.plane_point is not None:
                self.editor.set_hover(None)
                # while a check runs in a worker the sketch takes no other edit (item E14, decision 481): the drag never starts
                why = self.session.held or self.editor.drag_refusal(self.hit)
                if why:
                    self.held = True  # it stays where it is, as fully constrained geometry does (decision 93, U77)
                    _status(self.session, why)
                    return True
                self.dragging = True
                self.editor.begin_drag(self.hit, self.press_event.plane_point)
            if self.dragging:
                # a dragged point looks for the point it would be joined to, at a drawing tool's snap distance (F24)
                self.editor.drag_to(event.plane_point, self._mm_per_pixel(), bool(event.ctrl), event.xy)
        return True

    def release(self, event) -> bool:
        if self.press_pos is None:
            return True
        start, self.press_pos = self.press_pos, None
        if self.boxing:
            self.boxing = False
            self.session.view.hide_band()
            crossing = event.xy[0] < start[0]
            items = [i for i in box_select(self.editor.sketch, (*start, *event.xy), self._project, crossing) if self._visible(i) is not None]
            self._apply(items, event)
            return True
        if self.dragging:
            self.dragging = False
            self._let_go(join=not event.ctrl)  # Ctrl through the release joins nothing (F24)
            return True
        if self.text_dragging:
            self.text_dragging = False
            offset = self._text_offset_for(event)
            if offset is not None and self.hit in self.editor.sketch.dimensions:
                from jjcad.core.execute import CommandRefused

                try:  # one undo step for the whole drag, the typed edit (item E5c); the drag acts inside what runs
                    self.session.invoke("sketch.dimension.move", {"dimension": self.hit, "offset": [float(offset[0]), float(offset[1])]})
                except CommandRefused as exc:
                    _status(self.session, worded_error(exc.error))
            self._text_start = None
            return True
        if math.dist(start, event.xy) > CLICK_SLOP:
            return True
        if controller(self.session).dimension_box_click_at(event.xy):
            return True  # the click went into the open value box as a dimension's name
        if self.hit is not None and "#" in self.hit:
            return True  # a click on a handle keeps its spline selected
        self._apply([self.hit] if self.hit is not None else [], event)
        return True

    def double_click(self, event) -> bool:
        """A double-click on a dimension's text reopens its value box (reference
        10.2); on a text's frame or letters it opens Edit Text (5.11; departure
        32(h) as changed on 2026-10-21)."""
        hit = self._pick(event, regions=False)
        if hit in self.editor.sketch.dimensions:
            controller(self.session).open_dimension_box(hit)
            return True
        constraint = self.editor.sketch.constraints.get(hit) if hit is not None else None
        if constraint is not None and constraint.type == "pattern":  # a pattern badge reopens its dialog with the values (chunk 5 item 7, U38)
            self.editor.set_selection([hit])
            self.session.invoke("sketch.pattern.circular" if constraint.params.get("kind") == "circular" else "sketch.pattern.rectangular")
            return True
        text_id = self._text_at(event, hit)
        if text_id is not None:
            self.editor.set_selection([text_id])  # Edit Text works on the one selected text
            self.session.invoke(EDIT_DIALOG)
            return True
        return False

    def _text_at(self, event, hit: str | None) -> str | None:
        """The text whose frame is ``hit``, or inside one of whose letters the
        cursor is: a profile bounded by that text alone (exploded letters are
        lines and B-splines, so they name no text)."""
        sketch = self.editor.sketch
        if getattr(sketch.entities.get(hit), "type", "") == "text":
            return hit
        if hit is not None or event.plane_point is None or not self.editor.regions:
            return None
        index = pick_region(self.editor.regions, event.plane_point)
        ids = self.editor.regions[index].entity_ids if index is not None else []
        return ids[0] if len(ids) == 1 and getattr(sketch.entities.get(ids[0]), "type", "") == "text" else None

    def _text_offset_for(self, event) -> tuple[float, float] | None:
        """The text offset that keeps the grabbed point of the text under the pointer."""
        if self._text_start is None or event.plane_point is None or self.press_event is None or self.press_event.plane_point is None:
            return None
        dx = event.plane_point[0] - self.press_event.plane_point[0]
        dy = event.plane_point[1] - self.press_event.plane_point[1]
        return (self._text_start[0] + dx, self._text_start[1] + dy)

    def _drag_text(self, event) -> None:
        if not self.text_dragging:
            if math.dist(self.press_pos, event.xy) <= CLICK_SLOP:
                return
            self.text_dragging = True
            self.editor.set_hover(None)
        offset = self._text_offset_for(event)
        if offset is not None and self.hit in self.editor.sketch.dimensions:
            self.editor.preview_dimension_offset(self.hit, offset)

    def _let_go(self, join: bool) -> None:
        """The drag's release (item E5e): the path the drag went along, the zoom of its last move and whether it may
        join handed to ``sketch.drag``, whose ``execute`` finishes the drag in progress (the same solves a replay
        makes); its words in the status bar, a refusal's in the sketch's message too, as the sketch said them before."""
        from jjcad.core.errors import INTERNAL, KERNEL
        from jjcad.core.execute import CommandRefused

        editor = self.editor
        drag = editor.drag
        if drag is None:
            return
        if drag.sketch is not editor.sketch:
            # the working copy was read again under the drag (Ctrl+Z with the button down): the release writes nothing,
            # as F24 had it, and nothing is recorded, so the record replays to what the window shows (the E5e review)
            editor.cancel_drag()
            return
        params: dict = {
            "item": drag.item,
            "start": [float(drag.start[0]), float(drag.start[1])],
            "path": [[x, y] for x, y in editor.drag_path],
            "join": bool(join and not editor.drag_ctrl),  # Ctrl at the last move found no point to join to (F24)
        }
        if editor.drag_scale is not None:
            params["scale"] = float(editor.drag_scale)
        if not params["path"]:  # pressed past the slop with no move handed on: nothing moved, nothing to keep
            editor.cancel_drag()
            return
        try:
            result = self.session.invoke("sketch.drag", params)
        except CommandRefused as exc:
            if exc.error.code in (INTERNAL, KERNEL):
                raise  # a fault: the window's own box
            editor.message = worded_error(exc.error)
            editor.notify("message")
            _status(self.session, worded_error(exc.error))
            return
        if isinstance(result, dict) and result.get("moved") and result.get("message"):
            _status(self.session, result["message"])
            controller(self.session)._offer_count(str(result["message"]))  # a drag's words: a short report's sentence and offer kept (E14)

    def _apply(self, items: list[str], event) -> None:
        if event.ctrl:
            self.editor.toggle_each(items)
        elif event.shift:
            self.editor.add_selected(items)
        else:
            self.editor.set_selection(items)

    def right_press(self, event) -> bool:
        """Pre-select then right-click (section 8): an unselected sketch item
        under the cursor is selected first; a body element never is."""
        hit = self._pick(event)
        self.editor.handle_hit = None
        if hit is not None and "#" in hit:
            spline_id, name = hit.split("#", 1)
            self.editor.handle_hit = (spline_id, name)  # the list offers Activate/Deactivate Curvature Handle
            return True
        if hit is not None and hit not in self.editor.selection:
            self.editor.set_selection([hit])
        return True

    def escape(self) -> bool:
        return self.editor.escape()

    def stop(self) -> None:
        if self.boxing:
            self.session.view.hide_band()
        if self.dragging:
            self.dragging = False
            self._let_go(join=False)  # a drag cut short joins nothing
        if self.text_dragging:
            self.text_dragging = False
            self.editor.revert()  # an unfinished text drag goes back
        self.boxing = False
        self.press_pos = None
        self.editor.set_hover(None)

    def drop_text_drag(self) -> None:
        """A dimension's text dragged with the button still down when an add starts (item E14, decision 481; the review's
        round 2, major 1): it goes back and the drag ends, as ``stop`` ends it, so the add commits nothing of it."""
        if self.text_dragging:
            self.text_dragging = False
            self.press_pos = None
            self.editor.revert()


class SketchController:
    def __init__(self, session) -> None:
        self.session = session
        self.editor: SketchEditor | None = None
        self.pick: PlanePick | None = None
        self.pending_tool = ""
        self.grid_spacing: float = 0.0  # the grid's major step as drawn (0 while hidden)
        self.grid_minor: float = 0.0  # a Fixed grid's minor step as drawn (0: none)
        self.grid_window: grid.Box | None = None  # the part of the plane the minor lines are built over (``grid.minor_window``)
        self.dimension_box = DimensionValueBox(session)  # the one value box, over a dimension's text (item 8)
        self.tool_boxes = ToolValueBoxHost(session)  # the create tools' boxes beside the cursor (item 9)
        self._double_click_canvas = None  # the canvas whose double_clicked signal is connected
        self.judging: Any = None  # the new constraint, dimension or Toggle Driving checked in a worker (``judging.Check``)
        session.subscribe(self._on_session_event)
        self._connect_canvas()

    # -- the dimension value box (reference 10.1, 10.2; chunk 3 item 8) -------------------------------
    def _connect_canvas(self) -> None:
        canvas = self.session.view
        if canvas is None or canvas is self._double_click_canvas:
            return
        signal = getattr(canvas, "double_clicked", None)
        if signal is not None:
            signal.connect(self._on_canvas_double_click)
            self._double_click_canvas = canvas

    def _painter(self):
        overlay = getattr(self.session.ui, "canvas_overlay", None)
        if overlay is None:
            return None
        try:
            return overlay.painter("sketch")
        except KeyError:
            return None

    def _host_point(self, canvas_point) -> Any:
        canvas = self.session.view
        host_getter = getattr(self.session.ui, "canvas_host", None)
        host = host_getter() if callable(host_getter) else None
        if canvas is None or host is None:
            return None
        return canvas.mapTo(host, canvas_point.toPoint() if hasattr(canvas_point, "toPoint") else canvas_point)

    def open_dimension_box(self, dimension_id: str, editor: SketchEditor | None = None, temporary: bool = False) -> bool:
        """Open the value box over a dimension's text (the active sketch's, or ``editor``'s)."""
        editor = editor or self.editor
        if editor is None:
            return False
        painter = self._painter()
        centre = None
        if painter is not None:
            rect = painter.dimension_boxes.get(dimension_id) if editor is self.editor else painter.external_boxes.get((editor.name, dimension_id))
            if rect is not None:
                centre = self._host_point(rect.center())
            elif editor is self.editor:
                # just placed, not yet painted (p2c3 step 1 opened the box in the middle of the canvas): lay the text out now
                dimension = editor.sketch.dimensions.get(dimension_id)
                layout = painter.layout_for(editor.sketch, dimension) if dimension is not None else None
                if layout is not None:
                    centre = self._host_point(QPointF(*layout.text))
        return self.dimension_box.open_for(editor, dimension_id, centre, temporary=temporary)

    def dimension_box_click_at(self, xy: tuple[float, float]) -> bool:
        """A canvas click while the value box is open: on a dimension's text
        it inserts that name and is consumed; anywhere else it closes the
        box (the measured value stays) and is not."""
        if not self.dimension_box.is_open:
            return False
        painter = self._painter()
        if painter is not None and self.editor is not None and self.editor.sketch.options.get("show_dimensions", True):
            boxes = {did: (r.left(), r.top(), r.right(), r.bottom()) for did, r in painter.dimension_boxes.items() if did in self.editor.sketch.dimensions}
            hit = pick_dimension(boxes, xy)
            if hit is not None and self.dimension_box.insert_name(hit):
                return True
        self.dimension_box.close(keep=True)
        return False

    def confirm_driven(self) -> bool:
        """The over-constraint question (reference 9.3; Dwayne's chunk 3 finding
        1: the status-bar warning went unnoticed): a modal dialog in plain
        English; "Create driven" makes the parenthesised dimension, "Cancel"
        makes nothing and leaves the Dimension tool active."""
        from PySide6.QtWidgets import QMessageBox

        if DIALOG_ANSWER is not None:
            return bool(DIALOG_ANSWER())
        parent = self.session.ui if isinstance(self.session.ui, QWidget) else None
        box = QMessageBox(parent)
        box.setObjectName("over_constrained")
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle(OVER_CONSTRAINED_TITLE)
        box.setText(OVER_CONSTRAINED_TEXT)
        create = box.addButton("Create driven", QMessageBox.ButtonRole.AcceptRole)
        cancel = box.addButton("Cancel", QMessageBox.ButtonRole.RejectRole)
        create.setObjectName("over_constrained_create_driven")  # found by name by the hands-on scripts (chunk 6 item T3)
        cancel.setObjectName("over_constrained_cancel")
        box.setDefaultButton(create)
        box.setEscapeButton(cancel)
        box.exec()
        return box.clickedButton() is create

    def _on_dimension_placed(self, dimension) -> None:
        # A dimension created driven (the downgrade, or Driven chosen) has nothing to type into
        if self.session.preferences.get("edit_dimension_when_created") and not dimension.driven:
            self.open_dimension_box(dimension.id)

    def _on_canvas_double_click(self, pos) -> None:
        """Outside a sketch: a double-click on a shown dimension's text edits it
        on a sketch editor made for the edit alone (reference 10.2)."""
        if self.session.mode == "sketch":
            return
        painter = self._painter()
        if painter is None:
            return
        found = painter.external_dimension_at((pos.x(), pos.y()))
        if found is None:
            return
        sketch_name, dimension_id = found
        feature = next((f for f in self.session.document.features if f.name == sketch_name and isinstance(f, SketchFeature)), None)
        if feature is None:
            return
        editor = SketchEditor(self.session, feature)
        if not self.open_dimension_box(dimension_id, editor=editor, temporary=True):
            editor.leave()

    # -- plane pick ----------------------------------------------------------------------
    def start_plane_pick(self, pending_tool: str = "") -> None:
        canvas = self.session.view
        if canvas is None or canvas.scene is None or not canvas.scene.is_attached:
            raise SketchError("A sketch needs the 3D view, which is not available")
        if self.session.mode == "sketch":  # the open sketch is finished first, the typed way (the E5a review's note 6)
            self.session.invoke("sketch.finish", {})
        self.pick = PlanePick(self.session, self, pending_tool)
        canvas.scene.show_origin_planes()
        canvas.set_interaction(self.pick)
        _status(self.session, PLANE_PROMPT, 0)

    def cancel_plane_pick(self) -> None:
        canvas = self.session.view
        if self.pick is not None and canvas is not None:
            if canvas.interaction is self.pick:
                canvas.set_interaction(None)
            canvas.scene.hide_origin_planes()
        self.pick = None
        _status(self.session, "", 0)

    @property
    def picking_plane(self) -> bool:
        return self.pick is not None

    def create_on(self, plane: dict, pending_tool: str = "") -> None:
        """The plane pick's end (item E5a): the picked plane handed to the typed ``sketch.create``, which adds the
        sketch and opens it through ``enter``; then the tool whose key started the pick."""
        canvas = self.session.view
        canvas.scene.hide_origin_planes()
        canvas.set_interaction(None)
        self.pick = None
        from jjcad.plugins.sketch import plane_text  # the plugin's own module, which imports this one

        self.session.invoke("sketch.create", {"plane": plane_text(plane)})
        if pending_tool:
            self.start_tool(pending_tool)

    # -- entering and leaving ----------------------------------------------------------------
    def enter(self, feature: SketchFeature) -> SketchEditor:
        canvas = self.session.view
        scene = canvas.scene
        if self.session.mode == "sketch" and self.editor is not None and self.editor.feature is feature:
            return self.editor
        if self.session.mode == "sketch":
            self.finish()
        editor = SketchEditor(self.session, feature)
        editor.saved_camera = scene.save_camera()
        if self.session.preferences.get("auto_look_at_sketch"):
            self.look_at(editor)
        self.editor = editor
        editor.subscribe(self._on_editor_event)
        # Entering a sketch clears the 3D selection (chunk 2 Confirm row): the Sketch
        # tab's tools act on sketch items only, and a highlighted face under the
        # sketch would read as part of it.
        self.session.set_selection([])
        scene.clear_hover()
        self.session.set_mode("sketch", editor)
        self.update_grid(force=True)
        self.show_active_sketch()
        canvas.set_interaction(SketchSelect(self.session, editor))
        signal = getattr(canvas, "frame_painted", None)
        if signal is not None:
            signal.connect(self._on_frame_painted)
        self._update_label()
        self._update_selection_label()
        _status(self.session, "", 0)
        return editor

    def look_at(self, editor: SketchEditor) -> None:
        plane = editor.plane
        centre = plane.origin
        if editor.sketch.plane.get("kind") == "face":
            face_id = editor.sketch.plane.get("id", "")
            for body in self.session.document.bodies.values():
                if face_id in body.names:
                    centre = topo.face_centroid(body.names.shape_of(face_id))
        self.session.view.scene.look_at(centre, plane.normal)

    def finish(self) -> None:
        editor = self.editor
        canvas = self.session.view
        if editor is None:
            return
        self.dimension_box.close(keep=True)
        self.tool_boxes.hide()
        scene = canvas.scene if canvas is not None else None
        editor.unsubscribe(self._on_editor_event)
        editor.leave()
        self.editor = None
        if canvas is not None:
            canvas.set_interaction(None)
            signal = getattr(canvas, "frame_painted", None)
            if signal is not None:
                try:
                    signal.disconnect(self._on_frame_painted)
                except (RuntimeError, TypeError):
                    pass
        self.session.set_mode("")
        if scene is not None:
            scene.hide_sketch_grid()
            self.grid_spacing, self.grid_minor, self.grid_window = 0.0, 0.0, None
            result = self.session.document.sketches.get(editor.name)
            if result is not None:
                scene.remove_sketch(editor.name)
                scene.show_sketch_result(result)
            else:
                scene.remove_sketch(editor.name)
            if editor.saved_camera is not None and self.session.preferences.get("auto_look_at_sketch"):
                scene.restore_camera(editor.saved_camera)
        setter = getattr(self.session.ui, "set_status", None)
        if callable(setter):
            setter(STATUS_KEY, "")
        self._update_selection_label()

    # -- tools -------------------------------------------------------------------------------
    def start_tool(self, tool_id: str) -> None:
        editor = self.editor
        if editor is None or self.session.mode != "sketch":
            raise SketchError("Start a sketch first")
        spec = self.session.registry.sketch_tool(tool_id)
        handler = spec.handler_factory(self.session, editor)
        handler.repeats = spec.repeats
        if hasattr(handler, "on_placed"):
            handler.on_placed = self._on_dimension_placed  # the Dimension tool: the value box on placement
        if hasattr(handler, "confirm_driven"):
            handler.confirm_driven = self.confirm_driven
        handler.ctl = self
        editor.set_tool(handler, tool_id)
        self.session.view.set_interaction(handler)

    def cancel_tool(self) -> None:
        if self.editor is not None and self.editor.tool is not None:
            self.editor.escape()

    def ok_tool(self) -> None:
        if self.editor is not None and self.editor.tool is not None:
            self.editor.enter()

    # -- the grid (reference 2.2: Adaptive, or Grid Settings' Fixed, chunk 6b item N20) ------------
    def _project(self):
        editor, canvas = self.editor, self.session.view
        if editor is None or canvas is None:
            return None

        def project(x: float, y: float) -> tuple[float, float]:
            p = canvas.plane_to_screen(editor.plane, x, y)
            return (p.x(), p.y())

        return project

    def pixels_per_mm(self) -> float:
        project = self._project()
        return pixels_per_mm(project) if project is not None else 0.0  # read over a span, not one millimetre in whole pixels (X21)

    def grid_pixels_per_mm(self) -> float:
        """The grid's scale, along the plane's foreshortened axis in an orbited view (S189 note 2)."""
        project = self._project()
        return grid_pixels_per_mm(project) if project is not None else 0.0

    def adaptive_spacing(self) -> float:
        """The adaptive grid's step at the zoom (``grid.adaptive_step``)."""
        return grid.adaptive_step(self.grid_pixels_per_mm())

    def grid_lines(self) -> tuple[float, float]:
        """(the major lines' spacing, the minor lines' or 0) by Grid Settings (``grid.grid_lines``)."""
        return grid.grid_lines(*grid.settings(self.session.preferences), self.grid_pixels_per_mm())

    def snap_step(self) -> float:
        """What Snap to grid rounds a pick to: Fixed's minor spacing, else the adaptive step (``grid.snap_step``)."""
        return grid.snap_step(*grid.settings(self.session.preferences), self.grid_pixels_per_mm())

    def update_grid(self, force: bool = False) -> None:
        """Show the grid by Grid Settings (Sketch Grid on) or hide it; drawn again only when its spacing changes."""
        editor, canvas = self.editor, self.session.view
        if editor is None or canvas is None or canvas.scene is None or not canvas.scene.is_attached:
            return
        if not editor.sketch.options.get("grid", True):
            if canvas.scene.grid_shown:
                canvas.scene.hide_sketch_grid()
            self.grid_spacing, self.grid_minor, self.grid_window = 0.0, 0.0, None
            return
        spacing, minor = self.grid_lines()
        extent = spacing * GRID_LINES
        window = self.grid_window if minor else None
        if minor:  # the minor lines stand only round what the view shows, and follow it (N20's review, major 1)
            visible = self.visible_plane()
            if visible is None:
                window = None
            elif not grid.window_covers(window, visible, extent):
                window = grid.minor_window(visible, minor, extent)
            if window is None:
                minor = 0.0
        if force or spacing != self.grid_spacing or minor != self.grid_minor or window != self.grid_window or not canvas.scene.grid_shown:
            self.grid_spacing, self.grid_minor, self.grid_window = spacing, minor, window
            canvas.scene.show_sketch_grid(editor.plane, extent, spacing, active=True, minor=minor, minor_window=window)

    def visible_plane(self) -> grid.Box | None:
        """The canvas's four corners on the sketch plane as a box in plane millimetres: what the view shows of it
        (None where a corner's eye ray never meets the plane)."""
        editor, canvas = self.editor, self.session.view
        if editor is None or canvas is None:
            return None
        w, h = canvas.width(), canvas.height()
        corners = [canvas.plane_point_under_cursor(QPointF(x, y), editor.plane) for x, y in ((0, 0), (w, 0), (0, h), (w, h))]
        if any(p is None for p in corners):
            return None
        xs, ys = [p[0] for p in corners], [p[1] for p in corners]
        return (min(xs), min(ys), max(xs), max(ys))

    def _on_frame_painted(self) -> None:
        if self.editor is not None and self.session.mode == "sketch":
            self.update_grid()

    # -- display --------------------------------------------------------------------------------
    def show_active_sketch(self) -> None:
        editor = self.editor
        canvas = self.session.view
        if editor is None or canvas is None or canvas.scene is None:
            return
        sketch, plane = editor.sketch, editor.plane
        arrays = editor.arrays()
        if arrays is not None:  # a large sketch (item E28): all of it from its arrays, what is picked or hovered over it
            self._show_over(canvas.scene, editor, arrays)
            return
        faces = editor.region_faces if editor.drag is None else []  # the fill waits for the release (measured split cost)
        selected_faces = [faces[i] for i in editor.selected_profiles() if i < len(faces)]
        faces = [f for i, f in enumerate(faces) if i not in editor.selected_profiles()]
        show_construction = sketch.options.get("show_construction", True)
        groups = style_groups(sketch, editor.report, editor.selection, editor.hover)
        styled: dict[str, list] = {}
        for style, ids in groups.items():
            for eid in ids:
                if not show_construction and sketch.entities[eid].linetype == "construction":
                    continue  # Show Construction Geometries off
                try:
                    styled.setdefault(style, []).append(make_edge(sketch.entities[eid], plane))
                except SketchError:
                    continue
        free = [plane.to_3d(*sketch.point(ref)) for ref in sketch.free_endpoints()] if sketch.options.get("show_points", True) else []
        marked = {style: [plane.to_3d(*sketch.point(ref)) for ref in refs] for style, refs in point_groups(sketch, editor.selection, editor.hover).items()}
        canvas.scene.show_sketch(editor.name, styled, free, active=True, marked_points=marked, faces=faces, selected_faces=selected_faces)

    @staticmethod
    def _show_over(scene, editor, arrays) -> None:
        """A large open sketch: ``arrays`` show it, and only what is selected or hovered is made here."""
        sketch, plane = editor.sketch, editor.plane
        show_construction = sketch.options.get("show_construction", True)
        styled: dict[str, list] = {}
        picked = [(item, "selected") for item in editor.selection] + [(editor.hover, "hover")]
        for item, style in picked:
            entity = sketch.entities.get(item)
            if entity is None or (style == "hover" and item in editor.selection):
                continue
            if not show_construction and entity.linetype == "construction":
                continue  # Show Construction Geometries off: selected before it was, it is hidden with the rest
            dashed = "_dashed" if entity.linetype in ("construction", "centerline") else ""
            try:
                styled.setdefault(style + dashed, []).append(make_edge(entity, plane))
            except SketchError:
                continue
        chosen = editor.selected_profiles()
        marked = {style: [plane.to_3d(*sketch.point(ref)) for ref in refs] for style, refs in point_groups(sketch, editor.selection, editor.hover, fixed=False).items()}
        selected = [editor.region_faces[i] for i in chosen if i < len(editor.region_faces)]
        scene.show_sketch(editor.name, styled, [], active=True, marked_points=marked, selected_faces=selected, arrays=arrays)

    def _update_label(self) -> None:
        setter = getattr(self.session.ui, "set_status", None)
        if callable(setter) and self.editor is not None:
            setter(STATUS_KEY, self.editor.label())
            self._offer_count()

    def _offer_count(self, words: str = "") -> None:
        """A sketch whose freedoms were not counted (item E14), or whose colours the probe did not finish (decision 444):
        the status bar says so in its one sentence (``short_words``) and offers the count beside it, once for each such
        report on the "sketch" event; after ``words``, a tool's own said on the "message" event, every time, the sentence
        following them (session PP38's review, blocker 2: the tool's words replaced it and took the offer for good). A
        count the person asked for whose probe still did not finish says so in its own words and offers nothing. While
        an add is checked in a worker (item E14, decision 481) the bar holds the check's words and its Cancel instead."""
        if self.judging is not None:
            return
        report = self.editor.report if self.editor is not None else None
        short = short_words(report)
        if short is None or (not words and getattr(self, "_count_offered", None) is report):
            return
        self._count_offered = report
        sentence, offered = short
        bar = getattr(self.session.ui, "statusBar", None)
        said = getattr(bar(), "said", None) if callable(bar) else None
        if words or sentence not in (said() if callable(said) else ""):
            # a later report of the same reading (the history event's) leaves the words the sentence follows; any other
            # time the sentence is said alone, never after words that no longer hold (session PP39's review round 2)
            _status(self.session, joined(words, sentence))
        offer = getattr(bar(), "offer", None) if callable(bar) else None
        if offered and callable(offer):  # the command, as a typed or scripted count runs it (a read: no line in the record)
            offer("Count them", lambda: self.session.invoke("sketch.count_freedoms"))

    def count_freedoms(self, editor) -> None:
        """Count Freedoms in the window (item E14): the ``sketch.count`` job in a worker, polled while the window stays
        live; its count is taken only while the sketch is the one asked about, else the status bar says why not."""
        from PySide6.QtCore import QTimer

        params = editor.sketch.to_params()
        job = self.session.jobs.start("sketch.count", {"sketch": params})
        _status(self.session, counting_words(editor.name))
        timer = QTimer()
        timer.setInterval(100)

        def poll() -> None:
            if not job.done:
                return
            timer.stop()
            if getattr(self, "_count_timer", None) is timer:  # a later count's own marker stays while that count runs
                self._count_timer = self._count_editor = None
            if job.result is None:
                _status(self.session, f"The degrees of freedom of {editor.name} could not be counted: {job.message or job.state}")
            elif editor is not self.editor or editor.sketch.to_params() != params:
                _status(self.session, f"{editor.name} changed while its degrees of freedom were counted: count them again")
            else:  # the command takes the job's count, as a typed count does (a read: no line in the record of commands)
                self.session.invoke("sketch.count_freedoms", {"job": job.id})
                short = short_words(editor.report)  # a count whose probe still did not finish says so, not its label alone
                _status(self.session, short[0] if short else editor.label())

        timer.timeout.connect(poll)
        timer.start()
        self._count_timer, self._count_editor = timer, editor  # kept alive while it runs; whose count it is

    def _update_selection_label(self) -> None:
        """The status bar's selection label describes sketch items while a sketch is open."""
        setter = getattr(self.session.ui, "set_permanent_status", None)  # the canvas's own label, kept visible
        if callable(setter):
            text = self.editor.describe_selection() if self.editor is not None else ""
            setter("selection", text)

    def _drop_tool_words(self) -> None:
        """A tool ended: its own last prompt or refusal goes from the status bar; what it did stays (P38, U88; decision 57)."""
        words, self.editor.tool_words = self.editor.tool_words, ""
        bar = getattr(self.session.ui, "statusBar", None)
        ended = getattr(bar(), "command_ended", None) if callable(bar) else None
        if words and callable(ended):
            ended(words)
            said = getattr(bar(), "said", None)
            if callable(said) and not said():
                # the bar empty (the tool's words gone, or cleared before): a short report's sentence and offer, which the
                # tool's words had taken (item E14), are said again (session PP39's review round 3, its note); while the
                # person's own count of this sketch runs, its words, and no second offer (session PP40's round 4, major 2)
                if self.judging is not None:  # an add checked in a worker: its words and Cancel (decision 481)
                    self.judging.show(force=True)
                elif getattr(self, "_count_timer", None) is not None and getattr(self, "_count_editor", None) is self.editor:
                    _status(self.session, counting_words(self.editor.name))
                else:
                    self._count_offered = None
                    self._offer_count()

    def _on_editor_event(self, event: str) -> None:
        if self.editor is None:
            return
        if event in ("sketch", "selection", "hover"):
            self.show_active_sketch()
            if event != "hover":
                self._update_label()
            if event == "selection":
                self._update_selection_label()
        elif event in ("dialog_closed", "refusal_over"):
            self._drop_tool_words()
        elif event == "tool":
            self.tool_boxes.sync(self.editor.tool)  # a new tool shows no boxes yet; an ended one takes its boxes away
            if self.editor.tool is None:
                self._drop_tool_words()
            if self.editor.tool is None and self.session.view is not None and self.session.mode == "sketch":
                self.session.view.set_interaction(SketchSelect(self.session, self.editor))
        elif event == "value_boxes":
            self.tool_boxes.sync(self.editor.tool)
        elif event == "message" and self.editor.message:
            _status(self.session, self.editor.message)
            words = self.editor.message
            if words != self.editor.tool_words and not getattr(words, "error_fixes", None):
                # a commit's own words: a short report's sentence and offer after them; a tool's prompt or refusal keeps
                # its own rules (it goes when the tool ends, P38) and a refusal its offered fix (item E6b)
                self._offer_count(words)
        elif event == "options":
            self.update_grid()
            self.show_active_sketch()

    def _on_session_event(self, event: str) -> None:
        if event == "view":
            self._connect_canvas()
        if event == "history" and self.editor is not None:
            if self.editor.feature not in self.session.document.features:
                name = self.editor.name
                self.finish()
                _status(self.session, f"{name} was undone, so the sketch was closed")
        elif event == "mode" and self.session.mode == "" and self.editor is not None and self.session.active_sketch is None:
            # the mode was left from outside (another document opened): tidy the view
            self.finish()
