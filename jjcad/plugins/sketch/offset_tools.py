"""Offset (O) (Phase 2 chunk 5 item 5b; reference 6.5, 11, 14.2, 14.13; U21, U36, U41; departures 40 and 42).

**The tool:** the Offset dialog opens in the Command panel (the Text dialog's layout, departure 42: fields in
rows, OK and Cancel always in view, P19) and the cursor picks a curve, whose chain is selected whole (6.5:
"whole connected chain auto-selected"); a curve selected before the tool starts counts as the pick. The
preview follows the cursor: its side is the cursor's side of the chain and, until a distance is typed, its
distance is the cursor's; a round grip on the preview drags the distance (API 1.10 ``handles``). **The
dialog:** Sketch curves (how many are selected), Offset position (the distance: a value, a unit or an
expression, as every field takes), Direction (One Side, Two Sides, Symmetric), Flip (the other side), OK and
Cancel. OK makes the offset through the editor (one undo step) and closes the dialog and the tool, one-shot
(6, 14.2); Cancel, Esc or the panel's close button leave nothing. A negative distance flips the side (6.5).
Right-click an offset badge: Add Offset Dimension puts a deleted offset dimension back (6.5).
"""

from __future__ import annotations

import math
from typing import Any

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QComboBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

from jjcad.core.errors import said
from jjcad.core.expressions import number_text
from jjcad.core.sketch import offset as off
from jjcad.core.sketch.dimension_display import value_text
from jjcad.core.sketch.hittest import PICK_PIXELS, pick_kinds
from jjcad.core.sketch.model import SketchError
from jjcad.plugins.sketch.mirror_tools import ROW_SPACING, MessageLabel, RefusalLine
from jjcad.plugins.sketch.tools import SketchTool, say_refusal
from jjcad.ui.theme import COMPACT_ROWS_PROPERTY

DIALOG = "sketch.offset.dialog"
OFFSETTABLE = ("line", "arc", "circle", "ellipse", "ellipse_arc", "spline", "bspline")
DIRECTIONS = (("one", "One Side"), ("two", "Two Sides"), ("symmetric", "Symmetric"))
MIN_DISTANCE = 1e-3  # mm: the cursor on the chain itself previews nothing
ZERO_DISTANCE = "Type an offset distance greater than zero, or move the cursor off the chain"


class OffsetTool(SketchTool):
    tool_id = "offset"
    label = "Offset"
    repeats = False

    def __init__(self, session: Any, editor) -> None:
        super().__init__(session, editor)
        self.chain_id: str | None = None  # the picked curve
        self.chain: off.Chain | None = None
        self.cursor_side = 1  # the cursor's side of the chain (+1: the right of its travel)
        self.flip = 1  # Flip, and a negative typed distance, turn the side round
        self.distance: float | None = None  # typed or dragged; None: the cursor's distance
        self.expr = ""  # the typed text, the dimension's expression
        self.mode = "one"
        self.preview: list = []
        self.dialog: OffsetDialog | None = None
        picked = [i for i in editor.selection if i in editor.sketch.entities and editor.sketch.entities[i].type in OFFSETTABLE]
        editor.set_selection([])
        if len(picked) == 1:
            self._pick(picked[0])
        if session.ui is not None:
            self.dialog = session.invoke(DIALOG)  # through the one checked way in (item E1b)
            self._sync()

    # -- state -------------------------------------------------------------------------------------------------------
    @property
    def side(self) -> int:
        return self.cursor_side * self.flip

    def prompt(self) -> str:
        if self.chain_id is None:
            return "Offset: click a curve; its chain is selected whole"
        return "Offset: type the distance or drag its handle, the cursor picks the side, then OK; Esc cancels"

    def _pick(self, entity_id: str) -> None:
        self.chain_id = entity_id
        self.chain = self.editor.offset_chain(entity_id)
        self.editor.set_selection(list(self.chain.ids))
        self.editor.set_hover(None)
        self._update_preview()

    def _sync(self) -> None:
        if self.dialog is not None:
            self.dialog.sync(self)
            self.dialog.asked(self)

    def asked(self) -> tuple:
        return self.chain_id, self.mode, self.flip, self.distance

    def sketch_changed(self) -> None:
        """Undo, Redo or Delete changed the sketch under the open dialog (Dwayne's finding F1): a picked curve the
        change took away is dropped (click a curve again), one that stays has its chain read again, and the preview
        and the dialog follow."""
        if self.chain_id is not None and self.chain_id not in self.editor.sketch.entities:
            self.chain_id, self.chain = None, None
            self.editor.set_selection([])
        elif self.chain_id is not None:
            self.chain = self.editor.offset_chain(self.chain_id)  # the chain may have lost or gained a curve
            self.editor.set_selection(list(self.chain.ids))
        if self.dialog is not None:
            self.dialog.refusal_over()  # what held it may be gone
        self._update_preview()

    def _cursor_distance(self, xy: tuple[float, float]) -> float:
        """How far the cursor is from the chain (its nearest sampled point)."""
        best = float("inf")
        for piece in off.pieces_of(self.editor.sketch, self.chain):
            for k in range(33):
                best = min(best, math.dist(piece.point_at(k / 32), xy))
        return best

    def current_distance(self) -> float | None:
        if self.distance is not None:
            return self.distance
        if self.cursor is None or self.chain is None:
            return None
        return self._cursor_distance(self.cursor)

    def _update_preview(self) -> None:
        self.preview = []
        distance = self.current_distance()
        if self.chain_id is not None and distance is not None and distance > MIN_DISTANCE:
            if self.mode == "symmetric":
                half = distance / 2
                self.preview = self.editor.offset_preview(self.chain_id, half, self.side) + self.editor.offset_preview(self.chain_id, half, -self.side)
            else:
                self.preview = self.editor.offset_preview(self.chain_id, distance, self.side)
                if self.mode == "two":
                    self.preview += self.editor.offset_preview(self.chain_id, distance, -self.side)
        self._sync()
        self.changed()

    # -- the dialog's answers --------------------------------------------------------------------------------------
    def set_distance_text(self, text: str) -> str:
        """The Offset position field as typed: a value sets the distance (a negative one flips the side, 6.5); text
        that does not read yet leaves the cursor's distance. Returns the plain-English reason the text does not make
        an offset, the one OK gives, at once ("" when it does), as the other modify dialogs do (decision 65)."""
        text = text.strip()
        self.expr = text
        if not text:
            self.distance = None
            self._update_preview()
            return ""
        try:
            value = self.editor.evaluate_text(text, "mm")
        except (SketchError, ValueError) as exc:  # ValueError: the expression's own error (ExpressionError), "d" half-typed
            self._update_preview()
            return str(exc)
        if value < 0:
            self.flip = -self.flip
            self.expr = text.lstrip("-").strip() or text
            value = -value
        self.distance = value if value > 0 else None
        self._update_preview()
        return "" if self.distance is not None else ZERO_DISTANCE

    def set_mode(self, mode: str) -> None:
        self.mode = mode
        self._update_preview()

    def flip_side(self) -> None:
        self.flip = -self.flip
        self._update_preview()

    def refusal(self) -> str:
        return said("Click a curve to offset; its chain is selected whole", "sketch.pick.invalid") if self.chain_id is None else ""

    def make(self, text: str) -> bool:
        """OK: the offset through the editor (one undo step); the tool then ends. False with the editor's message
        when nothing is picked, the distance does not read, or the offset is refused."""
        why = self.refusal()
        if why:
            self.say(why)
            return False
        text = text.strip()
        if text:
            try:
                value = self.editor.evaluate_text(text, "mm")
            except (SketchError, ValueError) as exc:  # ValueError: the expression's own error (ExpressionError)
                self.say(str(exc))
                return False
            if value < 0:
                self.flip = -self.flip if self.distance is None or self.expr != text.lstrip("-").strip() else self.flip
                value, text = -value, text.lstrip("-").strip()
            distance, expr = value, text
        else:
            distance, expr = self.current_distance(), ""
        if distance is None or distance <= 0:
            self.say(ZERO_DISTANCE)
            return False
        chain_id, side, mode = self.chain_id, self.side, self.mode
        # the typed operation (item E5d): the typed text when there is one, which becomes the dimension's expression
        if self.run_typed({"curve": chain_id, "distance": expr or float(distance), "side": int(side), "mode": mode}) is None:
            return False
        self.preview = []
        dialog, self.dialog = self.dialog, None
        if dialog is not None:
            dialog.close_quietly()
        self.editor.set_tool(None)
        self.editor.set_selection([])
        return True

    # -- canvas callbacks -------------------------------------------------------------------------------------------
    def _curve_at(self, event) -> str | None:
        return pick_kinds(self.editor.sketch, event.xy, self.project, OFFSETTABLE, PICK_PIXELS, near=self.editor.nearby())

    def move(self, event) -> bool:
        super().move(event)  # a held grip's drag goes to ``drag_handle``
        if self.grabbed is not None:
            return True
        if self.chain_id is None:
            self.editor.set_hover(self._curve_at(event))
            return True
        if event.plane_point is not None:
            self.cursor = event.plane_point
            self.cursor_side = self.editor.offset_side(self.chain_id, event.plane_point)
        self._update_preview()
        return True

    def release(self, event) -> bool:
        super().release(event)
        click = self.press_pos is not None and not self.dragging
        if self.let_go() and not click:  # the grip dragged; a press on it let go without a drag is a click, and picks (KB B20)
            return True
        self.press_pos = None
        if not click or event.plane_point is None:
            return True
        curve = self._curve_at(event)
        if curve is not None and (self.chain_id is None or curve not in self.chain.ids):
            self._pick(curve)
            if self.dialog is not None:
                self.dialog.focus_distance()
        return True

    def double_click(self, event) -> bool:
        self.press_pos = None
        return True

    def handles(self) -> list[tuple[str, tuple[float, float]]]:
        """One grip on the preview, half way along the chain's first curve (its offset at the distance)."""
        distance = self.current_distance()
        if self.chain is None or not self.preview or distance is None:
            return []
        piece = off.pieces_of(self.editor.sketch, self.chain)[0]
        (mx, my), (ux, uy) = piece.point_at(0.5), piece.direction(0.5)
        d = distance / 2 if self.mode == "symmetric" else distance
        return [("distance", (mx + self.side * d * uy, my - self.side * d * ux))]

    def drag_handle(self, name: str, point: tuple[float, float]) -> None:
        if name != "distance" or self.chain_id is None:
            return
        distance = self._cursor_distance(point)
        if self.mode == "symmetric":
            distance *= 2
        self.cursor_side = self.editor.offset_side(self.chain_id, point)
        self.flip = 1
        self.distance = distance if distance > MIN_DISTANCE else None
        self.expr = ""
        if self.dialog is not None:
            self.dialog.typed = False
        self._update_preview()
        if self.dialog is not None:
            self.dialog.reads("")  # the drag rewrote the field: what a half-typed one said no longer stands

    def consume_enter(self) -> bool:
        """Enter from the canvas with a chain picked: OK through the dialog, so a refusal keeps the tool and the dialog and goes
        on its line (decision 205); with nothing picked and nothing typed that does not read Enter ends the tool, as it ends any."""
        if self.chain_id is None and not (self.dialog is not None and self.dialog.unread(self)):
            return False
        if self.dialog is not None:
            self.dialog.accept()
        else:
            self.make(self.expr)
        return True

    def preview_items(self) -> list[tuple]:
        return [("entity", e) for e in self.preview]

    def cancel(self) -> None:
        self.preview = []
        self.chain_id = self.chain = None
        dialog, self.dialog = self.dialog, None
        if dialog is not None:
            dialog.close_quietly()
        self.editor.set_selection([])
        self.editor.set_hover(None)
        super().cancel()

    def stop(self) -> None:
        self.preview = []
        dialog, self.dialog = self.dialog, None
        if dialog is not None:
            dialog.close_quietly()
        super().stop()


class OffsetDialog(RefusalLine, QWidget):
    """The Offset dialog in the Command panel (reference 6.5; departure 42)."""

    def __init__(self, session, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("offset_dialog")
        self.setProperty(COMPACT_ROWS_PROPERTY, True)  # the 24 px pitch (decision 62)
        self.session = session
        self.region = parent
        self._done = False
        self.typed = False  # the user typed a distance: the field no longer follows the cursor
        column = QVBoxLayout(self)
        column.setContentsMargins(8, 8, 8, 8)
        form = QFormLayout()
        form.setVerticalSpacing(ROW_SPACING)  # the modify dialogs' 24 px pitch (decisions 43 and 62)
        self.curves = QLabel("Select a curve", self)
        self.curves.setObjectName("offset_curves")
        form.addRow("Sketch curves", self.curves)
        self.distance = QLineEdit("", self)
        self.distance.setObjectName("offset_distance")
        self.distance.setToolTip("The offset distance: a value, a unit or an expression; a negative value offsets the other way")
        self.distance.textEdited.connect(self._distance_edited)
        self.distance.returnPressed.connect(self.accept)
        form.addRow("Offset position", self.distance)
        self.direction = QComboBox(self)
        self.direction.setObjectName("offset_direction")
        for key, label in DIRECTIONS:
            self.direction.addItem(label, key)
        self.direction.currentIndexChanged.connect(self._direction_changed)
        form.addRow("Direction", self.direction)
        self.flip = QPushButton("Flip", self)
        self.flip.setObjectName("offset_flip")
        self.flip.setToolTip("Offset to the other side of the chain")
        self.flip.clicked.connect(self._flip)
        flip_row = QHBoxLayout()
        flip_row.addWidget(self.flip)
        flip_row.addStretch(1)
        form.addRow("", flip_row)
        column.addLayout(form)
        # OK and Cancel in their own row, shown under the scrolling part, always in view (API 1.9 ``button_row``, P19),
        # with the message line above them, out of the scrolling form (decision 63)
        self.button_row = QWidget(self)
        self.button_row.setObjectName("offset_buttons")
        footer = QVBoxLayout(self.button_row)
        footer.setContentsMargins(8, 6, 8, 8)
        self.message = MessageLabel(self.button_row)
        self.message.setObjectName("offset_message")
        footer.addWidget(self.message)
        buttons = QHBoxLayout()
        footer.addLayout(buttons)
        buttons.addStretch(1)
        self.ok = QPushButton("OK", self.button_row)
        self.ok.setObjectName("offset_ok")
        self.ok.clicked.connect(self.accept)
        self.cancel_button = QPushButton("Cancel", self.button_row)
        self.cancel_button.setObjectName("offset_cancel")
        self.cancel_button.clicked.connect(self.reject)
        buttons.addWidget(self.ok)
        buttons.addWidget(self.cancel_button)
        column.addWidget(self.button_row)
        column.addStretch(1)
        close = getattr(parent, "close_button", None)
        if close is not None:
            close.clicked.connect(self._closed_by_panel)  # the panel's x: the same as Cancel

    def _tool(self) -> OffsetTool | None:
        editor = self.session.active_sketch
        tool = editor.tool if editor is not None else None
        return tool if isinstance(tool, OffsetTool) else None

    def sync(self, tool: OffsetTool) -> None:
        """What the fields say, from the tool: the chain's size, the cursor's distance until one is typed."""
        if tool.chain is None:
            self.curves.setText("Select a curve")
        else:
            n = len(tool.chain.ids)
            self.curves.setText(f"{n} curve{'s' if n != 1 else ''} ({'a closed chain' if tool.chain.closed else 'an open chain'})" if n > 1 else "1 curve")
        if not self.typed and not self.distance.hasFocus() or (not self.typed and tool.distance is None):
            distance = tool.current_distance()
            text = value_text(distance, "mm", self.session.document.display_unit) if distance is not None and distance > MIN_DISTANCE else ""
            if self.distance.text() != text:
                self.distance.setText(text)
                if self.distance.hasFocus():
                    self.distance.selectAll()  # the followed value is replaced by what is typed, as Fusion's field is

    def focus_distance(self) -> None:
        """The Offset position field takes the keyboard with its text selected: typing replaces the cursor's distance."""

        def take() -> None:
            if not self._done:
                self.distance.setFocus(Qt.FocusReason.OtherFocusReason)
                self.distance.selectAll()

        QTimer.singleShot(0, take)

    def _distance_edited(self, text: str) -> None:
        self.typed = bool(text.strip())
        tool = self._tool()
        if tool is not None:
            self.reads(tool.set_distance_text(text))  # a half-typed value says why at once (decision 65)

    def _direction_changed(self, _index: int) -> None:
        tool = self._tool()
        if tool is not None:
            tool.set_mode(self.direction.currentData())

    def _flip(self) -> None:
        tool = self._tool()
        if tool is not None:
            tool.flip_side()

    def unread(self, tool: OffsetTool) -> str:
        """Why the typed distance does not read, the words OK gives ("" when it reads, or the field follows the cursor)."""
        if not self.typed or not self.distance.text().strip():
            return ""
        try:
            value = tool.editor.evaluate_text(self.distance.text(), "mm")
        except (SketchError, ValueError) as exc:
            return str(exc)
        return "" if value else ZERO_DISTANCE

    def accept(self) -> None:
        tool = self._tool()
        if tool is None:
            return
        why = self.unread(tool)
        if why:
            self.refuse_reading(why, tool)
        elif not tool.make(self.distance.text()):
            editor = self.session.active_sketch
            self.refuse(editor.message if editor is not None else "The offset could not be made", tool)

    def reject(self) -> None:
        editor = self.session.active_sketch
        self.close_quietly()
        if editor is not None and isinstance(editor.tool, OffsetTool):
            editor.escape()  # the tool goes; nothing is made

    def _closed_by_panel(self) -> None:
        if not self._done:
            self._done = True
            editor = self.session.active_sketch
            if editor is not None and isinstance(editor.tool, OffsetTool):
                editor.tool.dialog = None
                editor.escape()

    def close_quietly(self) -> None:
        if self._done:
            return
        self._done = True
        close = getattr(self.region, "close_command", None)
        if callable(close) and getattr(self.region, "active_widget", None) is self:
            close()

    def keyPressEvent(self, event) -> None:  # noqa: N802 - Qt override
        if event.key() == Qt.Key.Key_Escape:
            self.reject()
            return
        super().keyPressEvent(event)


def offset_dialog(session, parent=None) -> OffsetDialog:
    return OffsetDialog(session, parent)


def open_dialog(session) -> None:
    """The dialog command runs through its registered dialog; called directly, nothing to do."""


# -- Add Offset Dimension (6.5): right-click an offset badge ---------------------------------------------------------
def _selected_link(session) -> str | None:
    editor = session.active_sketch
    if session.mode != "sketch" or editor is None or editor.tool is not None or len(editor.selection) != 1:
        return None
    item = editor.selection[0]
    link = editor.sketch.constraints.get(item)
    return item if link is not None and link.type == "offset" else None


def has_offset_badge(session) -> bool:
    link = _selected_link(session)
    return link is not None and off.dimension_of(session.active_sketch.sketch, link) is None


def add_offset_dimension(session) -> None:
    """The collector (item E5d): the selected offset badge handed to the typed operation; a refusal's words stay until
    the next command (decision 60), as the sketch's own did."""
    link = _selected_link(session)
    if link is None:
        raise SketchError("Select an offset badge to add its dimension")
    say_refusal(session, "sketch.offset.add_dimension", {"constraint": link})


def dimension_label(session) -> str:
    return "Add Offset Dimension"


__all__ = ["DIALOG", "OffsetDialog", "OffsetTool", "add_offset_dimension", "has_offset_badge", "offset_dialog", "open_dialog", "number_text"]
