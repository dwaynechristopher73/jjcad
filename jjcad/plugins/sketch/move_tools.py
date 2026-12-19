"""Move/Copy (Phase 2 chunk 5 item 9; reference 6.7, 14.2, 14.14; U40, U64; P20; decision 39; departures 40 to 42).

**The tool:** the Move/Copy dialog opens in the Command panel (the Text dialog's layout, departure 42: fields in
rows, OK and Cancel always in view, P19) with Fusion's rows (6.7): Move Object (the sketch objects to move; a click
adds or removes one), Move Type (Free Move, Translate, Rotate, Point to Point, Point to Position), Set Pivot (the
point turned about: any point, the sketch origin included, P20; the centre of the selection until one is picked),
X Distance, Y Distance and Angle (typed, or driven by the manipulator's drags), Origin Point and Target Point
(Point to Point), Origin Point, X Position and Y Position (Point to Position), Create Copy, OK, Cancel; the rows a
move type does not use are hidden. The Move Object selector is active first; with objects selected before the tool
starts they are the objects. The manipulator sits on the selection at the pivot's image: two arrows along the
sketch axes whose tips drag the X and Y distances (Free Move, Translate) and a ring whose drag turns the selection
about the pivot, grabbed anywhere on it (Free Move, Rotate); the overlay draws it as ordinary Qt painting (the
``manipulator`` preview item) with the amber grips at the tips and on the ring. While the objects and a move are
set the result is previewed. OK moves through the editor (one undo step; Translate honours the constraints, Rotate
and a Free Move with a turn drop the links that forbid it and name them (decision 40, U65), a Fix among the
selection goes with it, Create Copy leaves the originals) and closes the dialog and the tool, one-shot (14.2); Enter is OK, and with nothing picked and nothing typed that does not read it ends the tool as it ends any (chunk 6b item F8); Cancel, Esc or the panel's close
button leave nothing. A move OK refuses is no longer previewed: the selection and the manipulator stand where the
document holds them and the dialog keeps what was typed, until the move changes (P37, U87).
"""

from __future__ import annotations

import math
from typing import Any

from PySide6.QtWidgets import QCheckBox, QComboBox, QLineEdit

from jjcad.core.sketch import move as mv
from jjcad.core.sketch.describe import describe_ref
from jjcad.core.sketch.dimension_display import value_text
from jjcad.core.sketch.hittest import PICK_PIXELS, pick_kinds
from jjcad.core.sketch.model import SketchError
from jjcad.plugins.sketch.mirror_tools import SelectionDialog, enter_is_ok, object_at
from jjcad.plugins.sketch.tools import HANDLE_PIXELS, SketchTool

DIALOG = "sketch.move.dialog"
ARROW_PIXELS = 60.0  # the manipulator's arrows, from the hub to a tip
RING_PIXELS = 44.0  # the ring's radius
RING_GRIP_ANGLE = math.pi / 4  # where the ring's grip sits before any turn
MOVE_TYPES = tuple((key, mv.MOVE_LABELS[key]) for key in mv.MOVE_TYPES)
LENGTH_FIELDS = ("dx", "dy", "x", "y")
FIELDS = (*LENGTH_FIELDS, "angle")
PICKERS = {"pivot": "pivot_ref", "from": "from_ref", "to": "to_ref"}


def move_params(objects: list[str], spec: mv.MoveSpec) -> dict[str, Any]:
    """The dialog's move as ``sketch.move``'s parameters (item E5d; ``modify_ops.MOVE_PARAMS``): a pick left empty is
    left out."""
    params: dict[str, Any] = {"items": list(objects), "type": spec.move_type, "dx": float(spec.dx), "dy": float(spec.dy), "angle": float(spec.angle), "copy": bool(spec.copy)}
    for name, ref in (("pivot", spec.pivot_ref), ("from", spec.from_ref), ("to", spec.to_ref)):
        if ref:
            params[name] = ref
    if spec.position is not None:
        params["position"] = [float(spec.position[0]), float(spec.position[1])]
    return params


def _wrap(a: float) -> float:
    a = math.fmod(a, 2 * math.pi)
    if a <= -math.pi:
        a += 2 * math.pi
    elif a > math.pi:
        a -= 2 * math.pi
    return a


class MoveTool(SketchTool):
    tool_id = "move"
    label = "Move/Copy"
    repeats = False

    def __init__(self, session: Any, editor) -> None:
        super().__init__(session, editor)
        self.objects: list[str] = mv.objects_of(editor.sketch, editor.selection)
        self.move_type = "free"
        self.dx = 0.0
        self.dy = 0.0
        self.angle = 0.0  # radians
        self.pivot_ref: str | None = None
        self.from_ref: str | None = None
        self.to_ref: str | None = None
        self.position: tuple[float, float] | None = None
        self.values: dict[str, float | None] = {"x": None, "y": None}  # the Point to Position fields as they read
        self.texts: dict[str, str] = {"dx": "0", "dy": "0", "angle": "0", "x": "", "y": ""}
        self.copy = False
        self.selector = "objects"  # the selector a click answers: objects, pivot, from, to
        self.preview: list = []
        self.refused: tuple[list[str], mv.MoveSpec] | None = None  # the objects and the move OK refused
        self.dialog: MoveDialog | None = None
        self.drag_from: tuple[float, float] = (0.0, 0.0)  # the distances when an arrow was grabbed
        self.grab_point: tuple[float, float] | None = None
        self.ring_grab = 0.0
        editor.set_selection(list(self.objects))
        if session.ui is not None:
            self.dialog = session.invoke(DIALOG)  # through the one checked way in (item E1b)
        self._update()

    # -- state --------------------------------------------------------------------------------------------------------
    def spec(self) -> mv.MoveSpec:
        return mv.MoveSpec(self.move_type, self.dx, self.dy, self.angle, self.pivot_ref, self.from_ref, self.to_ref, self.position, self.copy)

    def prompt(self) -> str:
        if self.selector == "pivot":
            return "Move/Copy: click the point to turn about (an end, a centre or the sketch origin); OK"
        if self.selector == "from":
            return "Move/Copy: click the point to move; OK"
        if self.selector == "to":
            return "Move/Copy: click the point to move it onto; OK"
        return "Move/Copy: click the objects to move; pick the move type, type the distances or the angle or drag the arrows and the ring; OK"

    def set_selector(self, which: str) -> None:
        self.selector = which
        self._update()

    def set_move_type(self, key: str) -> None:
        self.move_type = key
        if key in ("point_to_point", "point_to_position") and self.from_ref is None:
            self.selector = "from"
        elif key == "point_to_point" and self.to_ref is None:
            self.selector = "to"
        elif self.selector in ("pivot", "from", "to"):
            self.selector = "objects"
        self._update()

    def set_copy(self, copy: bool) -> None:
        self.copy = bool(copy)
        self._update()

    def set_text(self, name: str, text: str) -> str:
        """A typed field (X Distance, Y Distance, Angle, X Position, Y Position): the value it gives, or the plain-English
        reason it does not read ("" when it does; the value then stays)."""
        self.texts[name] = text
        if not text.strip():
            if name in ("dx", "dy", "angle"):
                setattr(self, name, 0.0)
            else:
                self.values[name] = None
                self.position = None
            self._update()
            return ""
        try:
            value = self.editor.evaluate_text(text, "deg" if name == "angle" else "mm")
        except (SketchError, ValueError) as exc:
            self._update()
            return str(exc)
        if name == "angle":
            self.angle = math.radians(float(value))
        elif name in ("dx", "dy"):
            setattr(self, name, float(value))
        else:
            self.values[name] = float(value)
            x, y = self.values["x"], self.values["y"]
            self.position = (x, y) if x is not None and y is not None else None
        self._update()
        return ""

    def _texts_from_values(self) -> None:
        unit = self.session.document.display_unit
        self.texts["dx"] = value_text(self.dx, "mm", unit)
        self.texts["dy"] = value_text(self.dy, "mm", unit)
        self.texts["angle"] = value_text(math.degrees(self.angle), "deg", unit)

    def refusal(self) -> str:
        return self.editor.move_refusal(self.objects, self.spec())

    def held(self) -> bool:
        """The move as it stands is the one OK refused: nothing is previewed, the canvas shows where the document holds the
        selection (P37, U87)."""
        return self.refused == (self.objects, self.spec())

    def _refuse(self) -> bool:
        self.refused = (list(self.objects), self.spec())
        self._update()
        return False

    def _update(self, force: bool = False) -> None:
        if not self.held():
            self.refused = None  # the move changed: the same move typed again previews again, until OK refuses it again
        self.preview = self.editor.move_preview(self.objects, self.spec()) if self.objects and self.refused is None else []
        selection = list(self.objects)
        for ref in (self.pivot_ref, self.from_ref, self.to_ref):
            if ref and self.editor.is_selectable(ref) and ref not in selection:
                selection.append(ref)
        self.editor.set_selection(selection)
        if self.dialog is not None:
            self.dialog.sync(self, force)
            self.dialog.asked(self)
        self.changed()

    def asked(self) -> tuple:
        return list(self.objects), self.spec()

    def sketch_changed(self) -> None:
        """Undo, Redo or Delete changed the sketch under the open dialog (Dwayne's finding F1): what it took away
        leaves the Move Object selection, and the preview, the manipulator and the dialog follow; a pivot or a point
        taken away is left to its selector, which reads its empty text, and to OK's plain refusal."""
        self.objects = [i for i in self.objects if i in self.editor.sketch.entities]
        self.refused = None  # what held the move may be gone
        if self.dialog is not None:
            self.dialog.refusal_over()
        self._update()

    def make(self) -> bool:
        """OK: the move through the editor (one undo step); the tool then ends. False with a message when the objects,
        a pick or a value are missing or the move is refused."""
        why = self.refusal()
        if why:
            self.say(why)
            return self._refuse()
        # the typed operation (item E5d), through the window's look: past the bound it is run in a worker first (item E14d)
        outcome = self.run_judged_typed(move_params(self.objects, self.spec()))
        if outcome == "refused":
            return self._refuse()
        if outcome == "held":  # another check runs: refused in its sentence, the dialog stays
            return False
        self._close()  # done, or waiting on its check, the bar's words and Cancel carrying it
        self.editor.set_tool(None)
        self.editor.set_selection([])
        return True

    def _close(self) -> None:
        self.preview = []
        dialog, self.dialog = self.dialog, None
        if dialog is not None:
            dialog.close_quietly()

    # -- the manipulator (API 1.10 grips) -----------------------------------------------------------------------------
    def shows_arrows(self) -> bool:
        return bool(self.objects) and self.move_type in ("free", "translate")

    def shows_ring(self) -> bool:
        return bool(self.objects) and self.move_type in ("free", "rotate")

    def pivot(self) -> tuple[float, float] | None:
        sketch = self.editor.sketch
        if self.pivot_ref and sketch.is_point_ref(self.pivot_ref):
            return sketch.point(self.pivot_ref)
        return self.editor.move_centre(self.objects)

    def hub(self) -> tuple[float, float] | None:
        """Where the manipulator sits: the pivot's image under the move (the pivot shifted by the distances; a turn
        leaves it in place)."""
        pivot = self.pivot()
        if pivot is None:
            return None
        if self.move_type == "rotate" or self.held():
            return pivot
        return (pivot[0] + self.dx, pivot[1] + self.dy)

    def handles(self) -> list[tuple[str, tuple[float, float]]]:
        hub = self.hub() if self.shows_arrows() or self.shows_ring() else None
        if hub is None:
            return []
        mm = self.mm_per_pixel()
        out: list[tuple[str, tuple[float, float]]] = []
        if self.shows_arrows():
            reach = ARROW_PIXELS * mm
            out += [("x", (hub[0] + reach, hub[1])), ("y", (hub[0], hub[1] + reach))]
        if self.shows_ring():
            radius = RING_PIXELS * mm
            a = RING_GRIP_ANGLE + (0.0 if self.held() else self.angle)
            out.append(("ring", (hub[0] + radius * math.cos(a), hub[1] + radius * math.sin(a))))
        return out

    def handle_at(self, xy: tuple[float, float]) -> str | None:
        """A grip as any tool's, or the ring anywhere round it (``HANDLE_PIXELS`` either side)."""
        name = super().handle_at(xy)
        if name is not None:
            return name
        hub = self.hub() if self.shows_ring() else None
        if hub is not None and abs(math.dist(self.project(*hub), xy) - RING_PIXELS) <= HANDLE_PIXELS:
            return "ring"
        return None

    def press(self, event) -> bool:
        super().press(event)
        held = self.held()  # a grip grabbed after a refusal drags from where the selection stands
        if self.grabbed in ("x", "y") and event.plane_point is not None:
            self.drag_from = (0.0, 0.0) if held else (self.dx, self.dy)
            self.grab_point = event.plane_point
        elif self.grabbed == "ring" and event.plane_point is not None:
            hub = self.hub()
            if hub is not None:
                self.ring_grab = math.atan2(event.plane_point[1] - hub[1], event.plane_point[0] - hub[0]) - (0.0 if held else self.angle)
        return True

    def drag_handle(self, name: str, point: tuple[float, float]) -> None:
        if self.held():
            self.dx = self.dy = self.angle = 0.0
        if name == "x" and self.grab_point is not None:
            self.dx = self.drag_from[0] + (point[0] - self.grab_point[0])  # the tip follows the pointer's travel along X
        elif name == "y" and self.grab_point is not None:
            self.dy = self.drag_from[1] + (point[1] - self.grab_point[1])
        elif name == "ring":
            hub = self.hub()
            if hub is None:
                return
            self.angle = _wrap(math.atan2(point[1] - hub[1], point[0] - hub[0]) - self.ring_grab)
        else:
            return
        self._texts_from_values()
        self._update(force=True)
        if self.dialog is not None:
            self.dialog.reads("")  # the drag rewrote the fields: what a half-typed one said no longer stands

    def preview_items(self) -> list[tuple]:
        items: list[tuple] = [("entity", e) for e in self.preview]
        hub = self.hub() if self.shows_arrows() or self.shows_ring() else None
        if hub is not None:
            tips = [point for name, point in self.handles() if name in ("x", "y")]
            items.append(("manipulator", hub, tips, RING_PIXELS if self.shows_ring() else 0.0))
        return items

    # -- canvas callbacks ---------------------------------------------------------------------------------------------
    def _hovered(self, event) -> str | None:
        if self.selector in PICKERS:
            return pick_kinds(self.editor.sketch, event.xy, self.project, ("point",), PICK_PIXELS, near=self.editor.nearby())
        return object_at(self.editor, event.xy, self.project)

    def move(self, event) -> bool:
        super().move(event)
        if self.grabbed is None:
            self.editor.set_hover(self._hovered(event))
        return True

    def release(self, event) -> bool:
        super().release(event)
        click = self.press_pos is not None and not self.dragging
        if self.let_go() and not click:  # a grip or the ring dragged; a press on one let go without a drag is a click, and picks
            return True
        self.press_pos = None
        if not click:
            return True
        picked = self._hovered(event)
        if picked is None:
            return True
        if self.selector in PICKERS:
            setattr(self, PICKERS[self.selector], picked)
            what = {"pivot": "Pivot", "from": "Point to move", "to": "Move it onto"}[self.selector]
            self.say(f"{what}: {describe_ref(self.editor.sketch, picked, [picked])}")
            if self.selector == "from" and self.move_type == "point_to_point" and self.to_ref is None:
                self.selector = "to"
            else:
                self.selector = "objects"
        elif picked in self.objects:
            self.objects.remove(picked)
        else:
            self.objects.append(picked)
        self._update()
        return True

    def double_click(self, event) -> bool:
        self.press_pos = None
        return True

    def consume_enter(self) -> bool:
        # nothing picked is no refused value: Enter ends Move/Copy as it ends every other tool (chunk 6b item F8,
        # decision 208); with objects picked it is OK through the dialog, a refusal keeping the tool (U87, F4)
        return enter_is_ok(self, bool(self.objects))

    def cancel(self) -> None:
        self._close()
        self.editor.set_selection([])
        self.editor.set_hover(None)
        super().cancel()

    def stop(self) -> None:
        self._close()
        super().stop()


class MoveDialog(SelectionDialog):
    """The Move/Copy dialog in the Command panel (reference 6.7; departure 42): Move Object, Move Type, Set Pivot, X
    Distance, Y Distance, Angle, Origin Point, Target Point, X Position, Y Position, Create Copy, OK, Cancel; the rows
    the move type does not use are hidden."""

    tool_class = MoveTool
    name = "move"
    ROWS = {  # which rows each move type shows, besides Move Object, Move Type and Create Copy
        "free": ("pivot", "dx", "dy", "angle"), "translate": ("dx", "dy"), "rotate": ("pivot", "angle"),
        "point_to_point": ("from", "to"), "point_to_position": ("from", "x", "y"),
    }

    def __init__(self, session, parent=None) -> None:
        super().__init__(session, parent)
        self.objects = self.selector_button("objects", "The sketch objects to move or copy: click one to add or remove it")
        self.objects.clicked.connect(lambda: self._choose("objects"))
        self.form.addRow("Move Object", self.objects)
        self.move_type = QComboBox(self)
        self.move_type.setObjectName("move_type")
        self.move_type.setToolTip("How the selection moves: freely by the arrows and the ring, along the axes, turned about a pivot, from one point onto another, or a point to typed coordinates")
        for key, label in MOVE_TYPES:
            self.move_type.addItem(label, key)
        self.move_type.currentIndexChanged.connect(lambda _index: self._move_type_chosen(self.move_type.currentData()))
        self.form.addRow("Move Type", self.move_type)
        self.pivot = self.selector_button("pivot", "The point to turn about: an end, a centre, a sketch point or the sketch origin; the centre of the selection until one is picked")
        self.pivot.clicked.connect(lambda: self._choose("pivot"))
        self.form.addRow("Set Pivot", self.pivot)
        self.fields: dict[str, QLineEdit] = {}
        for name, label, tooltip in (("dx", "X Distance", "How far along X; a length or an expression, or drag the X arrow"),
                                     ("dy", "Y Distance", "How far along Y; a length or an expression, or drag the Y arrow"),
                                     ("angle", "Angle", "The turn about the pivot in degrees, counter-clockwise; an angle or an expression, or drag the ring")):
            self.fields[name] = self._field(name, label, tooltip)
        self.origin_point = self.selector_button("from", "The point that moves: an end, a centre, a sketch point or the sketch origin")
        self.origin_point.clicked.connect(lambda: self._choose("from"))
        self.form.addRow("Origin Point", self.origin_point)
        self.target_point = self.selector_button("to", "The point it moves onto: an end, a centre, a sketch point or the sketch origin")
        self.target_point.clicked.connect(lambda: self._choose("to"))
        self.form.addRow("Target Point", self.target_point)
        for name, label, tooltip in (("x", "X Position", "Where the point goes along X; a length or an expression"),
                                     ("y", "Y Position", "Where the point goes along Y; a length or an expression")):
            self.fields[name] = self._field(name, label, tooltip)
        self.copy_box = QCheckBox("", self)
        self.copy_box.setObjectName("move_copy")
        self.copy_box.setToolTip("Leave the originals where they are and move a copy, with the constraints and plain-number dimensions among the selection")
        self.copy_box.toggled.connect(self._copy_toggled)
        self.form.addRow("Create Copy", self.copy_box)
        self.rows = {"pivot": self.pivot, "dx": self.fields["dx"], "dy": self.fields["dy"], "angle": self.fields["angle"],
                     "from": self.origin_point, "to": self.target_point, "x": self.fields["x"], "y": self.fields["y"]}
        self._show_rows("free")

    def _field(self, name: str, label: str, tooltip: str) -> QLineEdit:
        edit = QLineEdit("0" if name in ("dx", "dy", "angle") else "", self)
        edit.setObjectName(f"move_{name}")
        edit.setToolTip(tooltip)
        edit.textEdited.connect(lambda text, name=name: self._edited(name, text))
        edit.returnPressed.connect(self.accept)
        self.form.addRow(label, edit)
        return edit

    def _choose(self, which: str) -> None:
        tool = self._tool()
        if tool is not None:
            tool.set_selector(which)

    def _move_type_chosen(self, key: str) -> None:
        tool = self._tool()
        if tool is not None:
            tool.set_move_type(key)
        else:
            self._show_rows(key)

    def _copy_toggled(self, checked: bool) -> None:
        tool = self._tool()
        if tool is not None:
            tool.set_copy(checked)

    def unread(self, tool: MoveTool) -> str:
        for name in self.ROWS.get(tool.move_type, ()):
            edit = self.fields.get(name)
            if edit is not None and edit.text().strip():
                try:
                    tool.editor.evaluate_text(edit.text(), "deg" if name == "angle" else "mm")
                except (SketchError, ValueError) as exc:
                    return str(exc)
        return ""

    def _edited(self, name: str, text: str) -> None:
        tool = self._tool()
        if tool is not None:
            why = tool.set_text(name, text)
            if why or not tool.held():
                self.reads(why)
            else:
                self.reading_checked(tool)
                self.message.setText(self.reading or self.refusal)  # the same move typed again stays refused, OK's words on its line

    def _show_rows(self, key: str) -> None:
        shown = self.ROWS.get(key, ())
        for name, widget in self.rows.items():
            self.form.setRowVisible(widget, name in shown)

    def sync(self, tool: MoveTool, force: bool = False) -> None:
        n = len(tool.objects)
        self.objects.setText(f"{n} selected" if n else "Select")
        self.objects.setChecked(tool.selector == "objects")
        if self.move_type.currentData() != tool.move_type:
            self.move_type.blockSignals(True)
            self.move_type.setCurrentIndex(self.move_type.findData(tool.move_type))
            self.move_type.blockSignals(False)
        self._show_rows(tool.move_type)
        sketch = tool.editor.sketch
        for button, ref, empty in ((self.pivot, tool.pivot_ref, "The centre of the selection"), (self.origin_point, tool.from_ref, "Select"), (self.target_point, tool.to_ref, "Select")):
            if ref and sketch.is_point_ref(ref):
                button.setText("The sketch origin" if sketch.is_origin(ref) else describe_ref(sketch, ref, [ref]).capitalize())
            else:
                button.setText(empty)
        self.pivot.setChecked(tool.selector == "pivot")
        self.origin_point.setChecked(tool.selector == "from")
        self.target_point.setChecked(tool.selector == "to")
        for name, edit in self.fields.items():
            if edit.text() != tool.texts[name] and (force or not edit.hasFocus()):
                edit.setText(tool.texts[name])
        if self.copy_box.isChecked() != tool.copy:
            self.copy_box.blockSignals(True)
            self.copy_box.setChecked(tool.copy)
            self.copy_box.blockSignals(False)


def move_dialog(session, parent=None) -> MoveDialog:
    return MoveDialog(session, parent)


def open_dialog(session) -> None:
    """The dialog command runs through its registered dialog; called directly, nothing to do."""


__all__ = ["ARROW_PIXELS", "DIALOG", "MOVE_TYPES", "RING_GRIP_ANGLE", "RING_PIXELS", "MoveDialog", "MoveTool", "move_dialog", "open_dialog"]
