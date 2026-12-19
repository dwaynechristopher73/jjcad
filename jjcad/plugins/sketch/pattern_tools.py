"""Rectangular Pattern and Circular Pattern (Phase 2 chunk 5 item 7; reference 7, 14.2, 14.13; U36, U38, U55 to
U57, U60 to U63; decisions 18 to 21 and 26 to 31; departures 40, 42 and 43).

**The tools:** each opens its dialog in the Command panel (the Text dialog's layout, departure 42: fields in rows,
OK and Cancel always in view, P19) with Fusion's fields. Rectangular Pattern: Objects, Direction 1 and Direction 2
(a selector each taking a straight line; left empty the sketch's X and Y axes, and with Direction 1 picked alone
Direction 2 perpendicular to it, decision 26), Distance Type (Extent or Spacing), and per direction Quantity,
Distance and Direction Type (One Direction or Symmetric). Circular Pattern: Objects, Center Point (any point, the
sketch origin included, P20), Angular Spacing (Full, Angle or Symmetric), Quantity and, for Angle and Symmetric,
Total Angle (decision 27). The dialogs open with decision 28's values (U60). The Objects selector is active first;
with objects selected before the tool starts they are the Objects. A selector is made active by its button and
the canvas's next click answers it. While the objects and the settings give copies they are previewed, with a
check box at each copy over the canvas (an ordinary Qt widget, the standing rule): unticked, that copy is
suppressed (U38). OK makes the pattern through the editor (one undo step: the copies, their joints, the pattern
constraint with its badge) and closes the dialog and the tool, one-shot (14.2); Cancel, Esc or the panel's close
button leave nothing; Enter is OK. A double-click on a pattern badge reopens its dialog with the values (edit
mode, U38): OK changes the pattern, the copies that stay keeping their IDs (decision 21).
"""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QPoint, QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QCheckBox, QComboBox, QLineEdit

from jjcad.core.expressions import number_text
from jjcad.core.sketch.describe import describe_entities, describe_ref
from jjcad.core.sketch.dimension_display import value_text
from jjcad.core.sketch.hittest import PICK_PIXELS, pick_kinds
from jjcad.core.sketch.model import SketchError, plain_copy
from jjcad.core.sketch.pattern import PATTERNABLE, all_indices, default_params, extras_of, members, objects_of, similarity
from jjcad.core.units import Unit
from jjcad.plugins.sketch.mirror_tools import SelectionDialog, enter_is_ok, object_at
from jjcad.plugins.sketch.tools import SketchTool
from jjcad.ui.theme import SEE_THROUGH_PROPERTY

RECT_DIALOG = "sketch.pattern.rectangular.dialog"
CIRC_DIALOG = "sketch.pattern.circular.dialog"
DISTANCE_TYPES = (("extent", "Extent"), ("spacing", "Spacing"))
DIRECTION_TYPES = (("one", "One Direction"), ("symmetric", "Symmetric"))
SPACINGS = (("full", "Full"), ("angle", "Angle"), ("symmetric", "Symmetric"))
CHECK_OFFSET = (10, -10)  # the suppression check box sits this far (pixels, right and up) from the copy's anchor point
CURVES = tuple(t for t in PATTERNABLE if t != "point")


def _key(index) -> tuple:
    return tuple(index) if isinstance(index, (list, tuple)) else (index,)


class CopyCheckBox(QCheckBox):
    """A copy's check box over the canvas: its square and its tick drawn light on a dark edge, so the tick reads over
    the light shaded part as over the dark canvas (decision 127: the style's light tick vanished on a copy drawn over
    the part), and nothing else filled, so a copy under the box still shows (decision 73)."""

    def __init__(self, parent=None) -> None:
        super().__init__("", parent)
        self.setFixedSize(16, 16)

    def sizeHint(self) -> QSize:
        return QSize(16, 16)

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        box = QRectF(2.5, 2.5, 11.0, 11.0)
        for colour, width in ((QColor(20, 20, 20, 230), 4.0), (QColor(225, 225, 225), 1.2)):
            painter.setPen(QPen(colour, width))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(box)
        if self.isChecked():
            tick = [QPointF(4.8, 8.2), QPointF(7.0, 10.6), QPointF(11.4, 5.2)]
            for colour, width in ((QColor(20, 20, 20, 230), 4.2), (QColor(245, 245, 245), 1.8)):
                pen = QPen(colour, width)
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
                painter.setPen(pen)
                painter.drawPolyline(tick)
        painter.end()

    def hitButton(self, pos: QPoint) -> bool:
        return self.rect().contains(pos)


class CopyCheckBoxes:
    """The check box at each copy while a pattern dialog is open (U38): ordinary Qt widgets on the canvas host,
    moved with every painted frame; unticked, the copy is suppressed and ticked again it comes back."""

    def __init__(self, tool: PatternTool) -> None:
        self.tool = tool
        self.widgets: dict[tuple, QCheckBox] = {}

    def _host(self):
        getter = getattr(self.tool.session.ui, "canvas_host", None)
        return getter() if callable(getter) else None

    def anchors(self) -> list[tuple[Any, tuple[float, float]]]:
        """(index, the copy's anchor point in sketch coordinates) for every instance the settings give, suppressed ones too."""
        tool = self.tool
        sketch = tool.editor.sketch
        if not tool.objects or tool.refusal(ignore_suppressed=True):
            return []
        first = sketch.entities[tool.objects[0]]
        anchor = next(iter(first.points().values()))
        out = []
        for index in all_indices(tool.params):
            try:
                out.append((index, similarity(sketch, tool.params, index).point(anchor)))
            except SketchError:
                return []
        return out

    def sync(self) -> None:
        host = self._host()
        canvas = self.tool.session.view
        if host is None or canvas is None:
            return
        suppressed = {_key(i) for i in self.tool.params.get("suppressed", [])}
        wanted = {}
        for index, (x, y) in self.anchors() if self.tool.suppress else []:  # Suppress unticked: no check box on the canvas (P29)
            key = _key(index)
            sx, sy = self.tool.project(x, y)
            wanted[key] = (index, canvas.mapTo(host, QPoint(round(sx) + CHECK_OFFSET[0], round(sy) + CHECK_OFFSET[1])))
        for key, (index, at) in wanted.items():
            box = self.widgets.get(key)
            if box is None:
                box = CopyCheckBox(host)
                box.setProperty(SEE_THROUGH_PROPERTY, True)  # a copy under the box still shows (decision 73)
                box.setObjectName("pattern_copy_check")
                box.setToolTip("Untick to leave this copy out of the pattern")
                box.setFocusPolicy(Qt.FocusPolicy.NoFocus)
                box.setChecked(key not in suppressed)
                box.toggled.connect(lambda checked, i=index: self.tool.set_suppressed(i, not checked))
                box.adjustSize()
                self.widgets[key] = box
            if box.isChecked() == (key in suppressed):
                box.blockSignals(True)
                box.setChecked(key not in suppressed)
                box.blockSignals(False)
            box.move(at.x() - box.width() // 2, at.y() - box.height() // 2)
            box.show()
            box.raise_()
        for key, box in list(self.widgets.items()):
            if key not in wanted:
                box.hide()
                box.deleteLater()
                del self.widgets[key]

    def hide(self) -> None:
        for box in self.widgets.values():
            box.hide()
            box.deleteLater()
        self.widgets = {}


def pattern_params(objects: list[str], settings: dict[str, Any], editing: str | None) -> dict[str, Any]:
    """The dialog's pattern as ``sketch.pattern.<kind>``'s parameters (item E5d; ``modify_ops``): the objects, or the
    pattern being changed, and each setting; a direction on the sketch's axis and an unpicked centre are left out."""
    params: dict[str, Any] = {"pattern": editing} if editing else {"items": list(objects)}
    if settings.get("kind") == "rectangular":
        params["distance_type"] = str(settings["distance_type"])
        for name in ("direction1", "direction2"):
            direction = settings[name]
            params[name] = {"quantity": int(direction["quantity"]), "distance": float(direction["distance"]), "symmetric": bool(direction.get("symmetric", False))}
            if direction.get("line"):
                params[name]["line"] = direction["line"]
        params["suppressed"] = [[int(k) for k in index] for index in settings.get("suppressed", [])]
    else:
        params.update(spacing=str(settings["spacing"]), quantity=int(settings["quantity"]), angle=float(settings["angle"]))
        if settings.get("center"):
            params["center"] = settings["center"]
        params["suppressed"] = [int(index) for index in settings.get("suppressed", [])]
    return params


class PatternTool(SketchTool):
    kind = ""
    dialog_id = ""
    repeats = False

    def __init__(self, session: Any, editor) -> None:
        super().__init__(session, editor)
        sketch = editor.sketch
        unit = Unit(getattr(session.document, "display_unit", Unit.MM)).value
        self.editing: str | None = next((i for i in editor.selection if i in sketch.constraints and sketch.constraints[i].type == "pattern"
                                         and sketch.constraints[i].params.get("kind") == self.kind), None)
        if self.editing is not None:
            constraint = sketch.constraints[self.editing]
            self.objects: list[str] = list(members(constraint)[0])
            # a copy all the way down: the Direction fields write into direction1 and direction2, which must not be the
            # working copy's (a Cancel would leave the changed quantity in the sketch; session 7, item B)
            self.params: dict[str, Any] = plain_copy({k: v for k, v in constraint.params.items() if k not in ("seeds", "instances")})
            self.params["suppressed"] = [list(i) if isinstance(i, (list, tuple)) else int(i) for i in constraint.params.get("suppressed", [])]
        else:
            self.params = default_params(self.kind, unit)
            self.objects = objects_of(sketch, editor.selection, self.params)
        # The dialog's Suppress setting (backlog P29): on when the dialog opens, a check box at each copy; unticked, the
        # check boxes leave the canvas and no copy is suppressed ("Uncheck the Suppress setting to turn off suppression
        # for the pattern. The check boxes are removed from the canvas.", SKT-CREATE-RECTANGULAR-PATTERN, Tips). Its
        # default is Confirm row U103. The copies unticked before stay listed, so ticking it again brings their boxes
        # back unticked; OK with it off makes every copy.
        self.suppress = True
        self.selector = "objects"  # the selector a click answers
        self.preview: list = []
        self.dialog: PatternDialog | None = None
        self.checks = CopyCheckBoxes(self)
        self._canvas = session.view
        self._frame_connected = False
        signal = getattr(self._canvas, "frame_painted", None)
        if signal is not None:
            signal.connect(self._on_frame)
            self._frame_connected = True
        if session.ui is not None:
            self.dialog = session.invoke(self.dialog_id)  # through the one checked way in (item E1b)
        self._update()

    # -- state --------------------------------------------------------------------------------------------------------
    def prompt(self) -> str:
        name = "Rectangular Pattern" if self.kind == "rectangular" else "Circular Pattern"
        if self.selector == "objects":
            return f"{name}: click the objects to copy, set the dialog's values; OK makes the pattern, Esc cancels"
        if self.selector == "center":
            return f"{name}: click the centre point (a point, a centre or the sketch origin); OK makes the pattern"
        return f"{name}: click a straight line for {self.selector.replace('direction', 'Direction ')}, or the same line again for the sketch axis; OK makes the pattern"

    def set_selector(self, which: str) -> None:
        self.selector = which
        self._update()

    def set_params(self, **changes: Any) -> None:
        self.params.update(changes)
        self._update()

    def set_direction(self, which: int, **changes: Any) -> None:
        self.params[f"direction{which}"].update(changes)
        self._update()

    def set_suppressed(self, index, suppressed: bool) -> None:
        key = _key(index)
        kept = [i for i in self.params.get("suppressed", []) if _key(i) != key]
        if suppressed:
            kept.append(list(index) if isinstance(index, (list, tuple)) else int(index))
        self.params["suppressed"] = kept
        self._update()

    def set_suppress(self, on: bool) -> None:
        self.suppress = bool(on)
        self._update()

    def effective(self) -> dict[str, Any]:
        """The parameters the preview and OK use: with Suppress off, no copy is suppressed."""
        return self.params if self.suppress else dict(self.params, suppressed=[])

    def refusal(self, ignore_suppressed: bool = False) -> str:
        params = dict(self.params, suppressed=[]) if ignore_suppressed else self.effective()
        return self.editor.pattern_refusal(self.kind, self.objects, params)

    def _update(self) -> None:
        self.preview = self.editor.pattern_preview(self.kind, self.objects, self.effective()) if self.objects else []
        extras = [e for e in extras_of(dict(self.params, kind=self.kind)) if self.editor.is_selectable(e)]
        self.editor.set_selection([*self.objects, *extras] + ([self.editing] if self.editing else []))
        if self.dialog is not None:
            self.dialog.sync(self)
            self.dialog.asked(self)
        self.checks.sync()
        self.changed()

    def asked(self) -> tuple:
        """What OK would be asked to make: the Suppress setting included, so a refusal it answers goes (N25's review)."""
        return list(self.objects), plain_copy(self.effective())

    def _on_frame(self) -> None:
        if self.editor.tool is self:
            self.checks.sync()

    def sketch_changed(self) -> None:
        """Undo, Redo or Delete changed the sketch under the open dialog (Dwayne's finding F1: the check boxes read a
        copied circle Ctrl+Z had taken away, ``KeyError`` on every frame): what it took away leaves the Objects and
        the direction lines (a direction goes back to its sketch axis, as its selector then reads), and the preview,
        the check boxes and the dialog follow. A centre point taken away is left to the selector, which reads Select,
        and to OK's plain refusal. A pattern being edited that the change removed closes the dialog with a plain
        message."""
        sketch = self.editor.sketch
        if self.editing is not None and self.editing not in sketch.constraints:
            self.tell("The pattern this dialog was editing is gone (undone or deleted), so the dialog closed")
            self.editor.escape()
            return
        self.objects = [i for i in self.objects if i in sketch.entities]
        for name in ("direction1", "direction2"):
            direction = self.params.get(name)
            if isinstance(direction, dict) and direction.get("line") and direction["line"] not in sketch.entities:
                direction["line"] = None  # back to the sketch axis
        if self.dialog is not None:
            self.dialog.refusal_over()  # what held it may be gone
        self._update()

    def make(self) -> bool:
        """OK: the pattern (or the edit) through the editor, one undo step; the tool then ends. False with a
        message when something is missing or the pattern is refused (the cap of departure 43 among the reasons)."""
        if not self.objects:
            self.say("Select the objects to pattern")
            return False
        why = self.refusal()
        if why:
            self.say(why)
            return False
        if self.run_typed(pattern_params(self.objects, self.effective(), self.editing)) is None:  # the typed operation (item E5d)
            return False
        self._close()
        self.editor.set_tool(None)
        self.editor.set_selection([])
        return True

    def _close(self) -> None:
        self.preview = []
        self.checks.hide()
        if self._frame_connected:  # once: ``make`` closes, then ``set_tool(None)`` stops the tool
            self._frame_connected = False
            self._canvas.frame_painted.disconnect(self._on_frame)
        dialog, self.dialog = self.dialog, None
        if dialog is not None:
            dialog.close_quietly()

    # -- canvas callbacks ---------------------------------------------------------------------------------------------
    def _hovered(self, event) -> str | None:
        sketch = self.editor.sketch
        if self.selector == "center":
            return pick_kinds(sketch, event.xy, self.project, ("point",), PICK_PIXELS, near=self.editor.nearby())
        if self.selector.startswith("direction"):
            return pick_kinds(sketch, event.xy, self.project, ("line",), PICK_PIXELS, near=self.editor.nearby())
        return object_at(self.editor, event.xy, self.project)

    def move(self, event) -> bool:
        super().move(event)
        self.editor.set_hover(self._hovered(event))
        return True

    def release(self, event) -> bool:
        super().release(event)
        click = self.press_pos is not None and not self.dragging
        self.press_pos = None
        if not click:
            return True
        picked = self._hovered(event)
        if picked is None:
            return True
        sketch = self.editor.sketch
        if self.selector == "center":
            self.params["center"] = picked
            self.say(f"Center Point: {describe_ref(sketch, picked, [picked])}")
        elif self.selector.startswith("direction"):
            direction = self.params[self.selector]
            if direction.get("line") == picked:
                direction["line"] = None  # the same line again: back to the sketch axis
                self.say(f"{self.selector.replace('direction', 'Direction ')}: the sketch axis")
            else:
                direction["line"] = picked
                self.objects = [i for i in self.objects if i != picked]
                self.say(f"{self.selector.replace('direction', 'Direction ')}: {describe_entities(sketch, [picked], [picked])}")
        elif self.editing is None:
            if picked in self.objects:
                self.objects.remove(picked)
            elif picked not in extras_of(dict(self.params, kind=self.kind)):
                self.objects.append(picked)
        self._update()
        return True

    def double_click(self, event) -> bool:
        self.press_pos = None
        return True

    def consume_enter(self) -> bool:
        return enter_is_ok(self, bool(self.objects))

    def preview_items(self) -> list[tuple]:
        return [("entity", e) for e in self.preview]

    def cancel(self) -> None:
        self._close()
        self.editor.set_selection([])
        self.editor.set_hover(None)
        super().cancel()

    def stop(self) -> None:
        self._close()
        super().stop()


class RectangularPatternTool(PatternTool):
    tool_id = "pattern.rectangular"
    label = "Rectangular Pattern"
    kind = "rectangular"
    dialog_id = RECT_DIALOG


class CircularPatternTool(PatternTool):
    tool_id = "pattern.circular"
    label = "Circular Pattern"
    kind = "circular"
    dialog_id = CIRC_DIALOG


# -- the dialogs ------------------------------------------------------------------------------------------------------


class PatternDialog(SelectionDialog):
    """The shared part: the Objects selector, a numeric field helper and a list helper (departure 42)."""

    def __init__(self, session, parent=None) -> None:
        super().__init__(session, parent)
        self.objects = self.selector_button("objects", "The curves, points and texts to copy: click one to add or remove it")
        self.objects.clicked.connect(lambda: self._choose("objects"))
        self.form.addRow("Objects", self.objects)

    def _choose(self, which: str) -> None:
        tool = self._tool()
        if tool is not None:
            tool.set_selector(which)

    def field(self, name: str, tooltip: str, on_edit) -> QLineEdit:
        edit = QLineEdit("", self)
        edit.setObjectName(f"{self.name}_{name}")
        edit.setToolTip(tooltip)
        edit.textEdited.connect(on_edit)
        edit.returnPressed.connect(self.accept)
        return edit

    def choice(self, name: str, options, tooltip: str, on_change) -> QComboBox:
        combo = QComboBox(self)
        combo.setObjectName(f"{self.name}_{name}")
        combo.setToolTip(tooltip)
        for key, label in options:
            combo.addItem(label, key)
        combo.currentIndexChanged.connect(lambda _index: on_change(combo.currentData()))
        return combo

    @staticmethod
    def select(combo: QComboBox, key: str) -> None:
        index = combo.findData(key)
        if index >= 0 and combo.currentIndex() != index:
            combo.blockSignals(True)
            combo.setCurrentIndex(index)
            combo.blockSignals(False)

    @staticmethod
    def show_text(edit: QLineEdit, text: str) -> None:
        if not edit.hasFocus() and edit.text() != text:
            edit.setText(text)

    @staticmethod
    def read_count(text: str) -> tuple[int | None, str]:
        """A Quantity field's text: the number, or None and why it does not read."""
        try:
            value = int(round(float(text.strip())))
        except (ValueError, OverflowError):
            return None, "Quantity must be a whole number"
        return (value, "") if value >= 1 else (None, "Quantity must be 1 or more")

    def why_not(self, text: str, unit: str) -> str:
        """Why a Distance or a Total Angle does not read ("" when it does)."""
        try:
            self.session.active_sketch.evaluate_text(text, unit)
        except (SketchError, ValueError) as exc:
            return str(exc)
        return ""

    def _count(self, text: str) -> int | None:
        value, why = self.read_count(text)
        if value is None:
            self.message.setText(why)
            return None
        self.reads("")
        return value

    def _length(self, text: str) -> float | None:
        editor = self.session.active_sketch
        try:
            value = editor.evaluate_text(text, "mm")
        except (SketchError, ValueError) as exc:
            self.message.setText(str(exc) if text.strip() else self.reading or self.refusal)  # an empty field is no value: OK's words stand
            return None
        self.reads("")
        return float(value)

    def _angle(self, text: str) -> float | None:
        import math

        editor = self.session.active_sketch
        try:
            value = editor.evaluate_text(text, "deg")
        except (SketchError, ValueError) as exc:
            self.message.setText(str(exc) if text.strip() else self.reading or self.refusal)  # an empty field is no value: OK's words stand
            return None
        self.reads("")
        return math.radians(float(value))

    def add_suppress(self) -> None:
        """The last row: Suppress, a check box (backlog P29; the help's Tips: unticked, the copies' check boxes leave
        the canvas and the pattern suppresses none)."""
        self.suppress = QCheckBox("", self)
        self.suppress.setObjectName(f"{self.name}_suppress")
        self.suppress.setToolTip("Show a check box at each copy on the canvas to leave copies out; untick to turn suppression off and make every copy")
        self.suppress.toggled.connect(lambda on: self._tool_call(lambda t: t.set_suppress(on)))
        self.form.addRow("Suppress", self.suppress)

    def _tool_call(self, call) -> None:
        tool = self._tool()
        if tool is not None:
            call(tool)

    def sync_suppress(self, tool: PatternTool) -> None:
        if self.suppress.isChecked() != tool.suppress:
            self.suppress.blockSignals(True)
            self.suppress.setChecked(tool.suppress)
            self.suppress.blockSignals(False)

    def sync_objects(self, tool: PatternTool) -> None:
        n = len(tool.objects)
        self.objects.setText(f"{n} selected" if n else "Select")
        self.objects.setChecked(tool.selector == "objects")
        self.objects.setEnabled(tool.editing is None)  # an edit keeps its seeds


class RectangularPatternDialog(PatternDialog):
    """Objects, Direction 1, Distance Type, Quantity, Distance, Direction Type, Direction 2 and its three fields, OK, Cancel."""

    tool_class = RectangularPatternTool
    name = "pattern_rectangular"

    def __init__(self, session, parent=None) -> None:
        super().__init__(session, parent)
        self.distance_type = self.choice("distance_type", DISTANCE_TYPES, "Extent: the distance is the whole span; Spacing: the gap between neighbours",
                                         lambda key: self._tool_call(lambda t: t.set_params(distance_type=key)))
        self.form.addRow("Distance Type", self.distance_type)
        self.direction: dict[int, Any] = {}
        self.quantity: dict[int, QLineEdit] = {}
        self.distance: dict[int, QLineEdit] = {}
        self.direction_type: dict[int, QComboBox] = {}
        for which, axis in ((1, "X"), (2, "Y")):
            button = self.selector_button(f"direction{which}", f"A straight line for Direction {which}; left empty, the sketch's {axis} axis")
            button.clicked.connect(lambda _checked=False, w=which: self._choose(f"direction{w}"))
            self.direction[which] = button
            self.form.addRow(f"Direction {which}", button)
            self.quantity[which] = self.field(f"quantity{which}", f"How many instances along Direction {which}, the original included", lambda text, w=which: self._quantity_edited(w, text))
            self.form.addRow(f"Quantity {which}", self.quantity[which])
            self.distance[which] = self.field(f"distance{which}", f"The distance along Direction {which}: the whole span (Extent) or the gap (Spacing); negative goes the other way", lambda text, w=which: self._distance_edited(w, text))
            self.form.addRow(f"Distance {which}", self.distance[which])
            self.direction_type[which] = self.choice(f"direction_type{which}", DIRECTION_TYPES, "One Direction from the original, or Symmetric about it",
                                                     lambda key, w=which: self._tool_call(lambda t: t.set_direction(w, symmetric=key == "symmetric")))
            self.form.addRow(f"Direction Type {which}", self.direction_type[which])
        self.add_suppress()

    def unread(self, tool: PatternTool) -> str:
        for which in (1, 2):
            why = self.read_count(self.quantity[which].text())[1] or self.why_not(self.distance[which].text(), "mm")
            if why:
                return why
        return ""

    def _quantity_edited(self, which: int, text: str) -> None:
        value = self._count(text)
        if value is not None:
            self._tool_call(lambda t: t.set_direction(which, quantity=value))

    def _distance_edited(self, which: int, text: str) -> None:
        value = self._length(text)
        if value is not None:
            self._tool_call(lambda t: t.set_direction(which, distance=value))

    def sync(self, tool: PatternTool) -> None:
        self.sync_objects(tool)
        self.sync_suppress(tool)
        unit = self.session.document.display_unit
        self.select(self.distance_type, tool.params.get("distance_type", "extent"))
        for which in (1, 2):
            d = tool.params[f"direction{which}"]
            line = d.get("line")
            self.direction[which].setText(describe_entities(tool.editor.sketch, [line], [line]).capitalize() if line and line in tool.editor.sketch.entities else ("X axis" if which == 1 else ("Perpendicular" if tool.params["direction1"].get("line") else "Y axis")))
            self.direction[which].setChecked(tool.selector == f"direction{which}")
            self.show_text(self.quantity[which], number_text(d["quantity"]))
            self.show_text(self.distance[which], value_text(float(d["distance"]), "mm", unit))
            self.select(self.direction_type[which], "symmetric" if d.get("symmetric") else "one")


class CircularPatternDialog(PatternDialog):
    """Objects, Center Point, Angular Spacing, Quantity, Total Angle (for Angle and Symmetric), OK, Cancel."""

    tool_class = CircularPatternTool
    name = "pattern_circular"

    def __init__(self, session, parent=None) -> None:
        super().__init__(session, parent)
        self.center = self.selector_button("center", "The centre of the pattern: a point, a centre or the sketch origin")
        self.center.clicked.connect(lambda: self._choose("center"))
        self.form.addRow("Center Point", self.center)
        self.spacing = self.choice("spacing", SPACINGS, "Full: the copies spread over a full turn; Angle: over the Total Angle one way; Symmetric: over it both ways",
                                   lambda key: self._tool_call(lambda t: t.set_params(spacing=key)))
        self.form.addRow("Angular Spacing", self.spacing)
        self.quantity = self.field("quantity", "How many instances, the original included", self._quantity_edited)
        self.form.addRow("Quantity", self.quantity)
        self.angle = self.field("angle", "The whole span of the pattern in degrees; negative turns the other way", self._angle_edited)
        self.angle_label = self.form.labelForField(self.angle) if False else None
        self.form.addRow("Total Angle", self.angle)
        self.angle_label = self.form.labelForField(self.angle)
        self.add_suppress()

    def unread(self, tool: PatternTool) -> str:
        why = self.read_count(self.quantity.text())[1]
        return why or (self.why_not(self.angle.text(), "deg") if tool.params.get("spacing", "full") != "full" else "")

    def _quantity_edited(self, text: str) -> None:
        value = self._count(text)
        if value is not None:
            self._tool_call(lambda t: t.set_params(quantity=value))

    def _angle_edited(self, text: str) -> None:
        value = self._angle(text)
        if value is not None:
            self._tool_call(lambda t: t.set_params(angle=value))

    def sync(self, tool: PatternTool) -> None:
        import math

        self.sync_objects(tool)
        self.sync_suppress(tool)
        centre = tool.params.get("center")
        sketch = tool.editor.sketch
        if centre and sketch.is_point_ref(centre):
            self.center.setText("The sketch origin" if sketch.is_origin(centre) else describe_ref(sketch, centre, [centre]).capitalize())
        else:
            self.center.setText("Select")
        self.center.setChecked(tool.selector == "center")
        self.select(self.spacing, tool.params.get("spacing", "full"))
        self.show_text(self.quantity, number_text(tool.params["quantity"]))
        self.show_text(self.angle, value_text(math.degrees(float(tool.params.get("angle", 0.0))), "deg"))
        full = tool.params.get("spacing", "full") == "full"
        self.angle.setVisible(not full)
        if self.angle_label is not None:
            self.angle_label.setVisible(not full)


def rectangular_dialog(session, parent=None) -> RectangularPatternDialog:
    return RectangularPatternDialog(session, parent)


def circular_dialog(session, parent=None) -> CircularPatternDialog:
    return CircularPatternDialog(session, parent)


def open_dialog(session) -> None:
    """The dialog commands run through their registered dialogs; called directly, nothing to do."""


__all__ = ["CIRC_DIALOG", "RECT_DIALOG", "CircularPatternDialog", "CircularPatternTool", "RectangularPatternDialog", "RectangularPatternTool",
           "circular_dialog", "open_dialog", "rectangular_dialog"]
