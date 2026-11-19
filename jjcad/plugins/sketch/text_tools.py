"""Text (Phase 2 chunk 4 item 12; reference 5.11, U18; departures 9, 10
and 32).

**The tool:** two clicks place the frame's opposite corners (not a drag),
each taking its snap's constraint like a rectangle's corner; the frame
follows the cursor as a dashed rubber band, then the Text dialog opens in
the Command panel. **The dialog:** String (several lines), Font (the
system's fonts through OCCT's font manager, typed or picked), Bold,
Italic, Height (a value or an expression in the display unit; it becomes
the text's model parameter, departure 9), Spacing (Fusion's character
spacing in percent, here of the height), Flip horizontal and vertical,
horizontal and vertical alignment, Angle (degrees; the frame turns by it).
The letters are built once, on OK (spike A: 3 ms for "JJ CAD 42", but
never per keystroke); a missing font or letter, an empty string or a
height that does not read keeps the dialog open with the plain message.
Cancel, the panel's close button or Esc in the dialog drops the text.

**Right-click on a selected text:** Edit Text opens the same dialog with
its settings; Explode Text turns the letters into fixed lines and
B-splines (departure 10). A double-click on a text's frame or letters
opens Edit Text too (Fusion; departure 32(h) as changed on 2026-10-21; the
sketch controller's ``SketchSelect.double_click``).
"""

from __future__ import annotations

import math

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QCompleter,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from jjcad.core.errors import worded_error
from jjcad.core.expressions import number_text
from jjcad.core.sketch.dimension_display import value_text
from jjcad.core.sketch.model import TEXT_DEFAULTS, SketchError
from jjcad.core.sketch.snaps import Snap
from jjcad.plugins.sketch.tools import SketchTool, place_param, say_refusal

Point2 = tuple[float, float]

NEW_DIALOG = "sketch.text.dialog"
EDIT_DIALOG = "sketch.text.edit"
H_ALIGN = (("left", "Left"), ("center", "Center"), ("right", "Right"))
V_ALIGN = (("bottom", "Bottom"), ("middle", "Middle"), ("top", "Top"))
FONT_BOX_CHARACTERS = 12  # the Font box's width in characters; its list shows whole names


def height_box_text(editor, text_id: str) -> str:
    """Edit Text's Height box: the height dimension's expression; for a text with none (a Mirror or pattern copy, or
    its dimension deleted) the height written as the app writes any length it measured, bare in a millimetre document
    and with "mm" in another, so OK with nothing typed keeps it (chunk 6 item X2's review, round 2)."""
    dimension = editor.text_height_dimension(text_id)
    if dimension is not None and dimension.expr:
        return dimension.expr
    height = dimension.value if dimension is not None else editor.sketch.entities[text_id].settings["height"]
    return editor.sketch.plain_expr("text_height", number_text(height))


def _frame(a: Point2, b: Point2) -> list[Point2]:
    return [a, (b[0], a[1]), b, (a[0], b[1])]


class TextTool(SketchTool):
    tool_id = "text"
    label = "Text"
    repeats = False

    def __init__(self, session, editor) -> None:
        super().__init__(session, editor)
        self.corner: Point2 | None = None
        self.opposite: Point2 | None = None
        self.snaps: list[Snap | None] = []
        self.dialog: TextDialog | None = None

    # -- canvas callbacks -----------------------------------------------------------------------
    def move(self, event) -> bool:
        super().move(event)
        if self.opposite is None:
            self.cursor, self.snap_hit = self.find_snap(event)
            self.changed()
        return True

    def release(self, event) -> bool:
        super().release(event)
        if self.press_pos is None:
            return True
        click = self.is_click(event)
        self.press_pos = None
        if not click or self.opposite is not None:
            return True  # the frame is placed: the dialog has the rest
        point, snap = self.find_snap(event)
        if self.corner is None:
            self.corner, self.snaps = point, [snap]
        elif self.too_small(self.corner, point) or abs(point[0] - self.corner[0]) < 1e-9 or abs(point[1] - self.corner[1]) < 1e-9:
            self.say("Click the frame's opposite corner away from the first")
            return True
        else:
            self.opposite = point
            self.snaps.append(snap)
            self.snap_hit = None
            self.dialog = self.session.invoke(NEW_DIALOG) if self.session.ui is not None else None  # the one checked way in (item E1b)
        self.changed()
        return True

    def double_click(self, event) -> bool:
        self.press_pos = None
        return True

    # -- the dialog's answers ---------------------------------------------------------------------
    def make(self, string: str, settings: dict, height_text: str) -> bool:
        """OK: the text through the editor (one undo step); the tool then ends."""
        if self.corner is None or self.opposite is None:
            return False

        # the Text operation (item E5b; ``create_ops.execute_text``): the frame's corners as places, the dialog's values
        places = [place_param(point, snap) for point, snap in zip((self.corner, self.opposite), self.snaps)]
        if self.operate(places, None, text=string, height=height_text, settings=dict(settings)) is None:
            return False  # refused: the dialog stays open on the words
        self.dialog = None
        self.editor.set_tool(None)  # the text is made: the tool ends (it is registered repeating, yet Text ends here)
        self.editor.set_selection([])
        return True

    def cancel(self) -> None:
        self.corner = self.opposite = None
        self.snaps = []
        dialog, self.dialog = self.dialog, None
        if dialog is not None:
            dialog.close_quietly()
        super().cancel()

    def preview_items(self) -> list[tuple]:
        items: list[tuple] = []
        end = self.opposite or self.cursor
        if self.corner is not None and end is not None:
            corners = _frame(self.corner, end)
            items += [("dashed_line", a, b) for a, b in zip(corners, corners[1:] + corners[:1])]
            items.append(("point", self.corner))
        if self.opposite is None:
            items += self.snap_items()
        return items


class TextDialog(QWidget):
    """The Text dialog in the Command panel (reference 5.11)."""

    def __init__(self, session, parent=None, mode: str = "new") -> None:
        super().__init__(parent)
        self.setObjectName("text_dialog")
        self.session = session
        self.region = parent
        self.mode = mode
        self._done = False
        editor = session.active_sketch
        self.text_id = None
        settings = dict(TEXT_DEFAULTS)
        string, height_text = "", value_text(TEXT_DEFAULTS["height"], "mm", session.document.display_unit)
        if mode == "edit" and editor is not None and len(editor.selected_texts()) == 1:
            self.text_id = editor.selected_texts()[0]
            text = editor.sketch.entities[self.text_id]
            settings, string = {**settings, **text.settings}, text.string
            height_text = height_box_text(editor, self.text_id)
        column = QVBoxLayout(self)
        column.setContentsMargins(8, 8, 8, 8)
        form = QFormLayout()
        self.string = QPlainTextEdit(self)
        self.string.setObjectName("text_string")
        self.string.setPlainText(string)
        self.string.setFixedHeight(64)
        self.string.setTabChangesFocus(True)
        form.addRow("String", self.string)
        self.font_box = QComboBox(self)
        self.font_box.setObjectName("text_font")
        self.font_box.setEditable(True)  # typed into like a text field (the text-entry guard covers its line edit)
        self.font_box.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.font_box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)  # the longest font name never widens the dialog past the panel
        self.font_box.setMinimumContentsLength(FONT_BOX_CHARACTERS)
        self.font_box.addItems(list(_fonts()))
        self.font_box.completer().setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        self.font_box.setCurrentText(str(settings["font"]))
        form.addRow("Font", self.font_box)
        style = QHBoxLayout()
        self.bold = QCheckBox("Bold", self)
        self.bold.setObjectName("text_bold")  # the hands-on scripts find each control by name (chunk 6 item T3)
        self.bold.setChecked(bool(settings["bold"]))
        self.italic = QCheckBox("Italic", self)
        self.italic.setObjectName("text_italic")
        self.italic.setChecked(bool(settings["italic"]))
        style.addWidget(self.bold)
        style.addWidget(self.italic)
        style.addStretch(1)
        form.addRow("Style", style)
        self.height_field = QLineEdit(height_text, self)
        self.height_field.setObjectName("text_height")
        self.height_field.setToolTip("The letters' height (the em height); a value or an expression. It becomes the text's model parameter")
        form.addRow("Height", self.height_field)
        self.spacing = QLineEdit(number_text(float(settings["spacing"])), self)
        self.spacing.setObjectName("text_spacing")
        self.spacing.setToolTip("Character spacing, in percent of the height")
        form.addRow("Spacing %", self.spacing)
        flips = QHBoxLayout()
        self.flip_h = QCheckBox("Flip H", self)
        self.flip_h.setObjectName("text_flip_h")
        self.flip_h.setChecked(bool(settings["flip_h"]))
        self.flip_v = QCheckBox("Flip V", self)
        self.flip_v.setObjectName("text_flip_v")
        self.flip_v.setChecked(bool(settings["flip_v"]))
        flips.addWidget(self.flip_h)
        flips.addWidget(self.flip_v)
        flips.addStretch(1)
        form.addRow("Flip", flips)
        self.h_align = QComboBox(self)
        self.h_align.setObjectName("text_align_h")
        for key, label in H_ALIGN:
            self.h_align.addItem(label, key)
        self.h_align.setCurrentIndex(max(0, self.h_align.findData(settings["h_align"])))
        form.addRow("Horizontal", self.h_align)
        self.v_align = QComboBox(self)
        self.v_align.setObjectName("text_align_v")
        for key, label in V_ALIGN:
            self.v_align.addItem(label, key)
        self.v_align.setCurrentIndex(max(0, self.v_align.findData(settings["v_align"])))
        form.addRow("Vertical", self.v_align)
        self.angle = QLineEdit(number_text(round(math.degrees(float(settings["angle"])), 9)), self)
        self.angle.setObjectName("text_angle")
        self.angle.setToolTip("The frame's angle, degrees")
        form.addRow("Angle", self.angle)
        column.addLayout(form)
        self.message = QLabel("", self)
        self.message.setObjectName("text_message")
        self.message.setWordWrap(True)
        column.addWidget(self.message)
        # OK and Cancel in their own row, which the Command panel shows under the scrolling part,
        # always in view (API 1.9 ``button_row``; session 4f fix 1, backlog P19)
        self.button_row = QWidget(self)
        self.button_row.setObjectName("text_buttons")
        buttons = QHBoxLayout(self.button_row)
        buttons.setContentsMargins(8, 6, 8, 8)
        buttons.addStretch(1)
        self.ok = QPushButton("OK", self.button_row)
        self.ok.setObjectName("text_ok")
        self.ok.clicked.connect(self.accept)
        self.cancel_button = QPushButton("Cancel", self.button_row)
        self.cancel_button.setObjectName("text_cancel")
        self.cancel_button.clicked.connect(self.reject)
        buttons.addWidget(self.ok)
        buttons.addWidget(self.cancel_button)
        column.addWidget(self.button_row)
        column.addStretch(1)
        close = getattr(parent, "close_button", None)
        if close is not None:
            close.clicked.connect(self._closed_by_panel)  # the panel's x: the same as Cancel
        if mode == "edit" and self.text_id is None:
            self.message.setText("Select one text to edit it")
            self.ok.setEnabled(False)
        QTimer.singleShot(0, self._focus_string)

    def _focus_string(self) -> None:
        if not self._done:
            self.string.setFocus(Qt.FocusReason.OtherFocusReason)

    # -- what the fields say ----------------------------------------------------------------------
    def settings(self) -> dict:
        try:
            spacing = float(self.spacing.text().strip() or "0")
        except ValueError:
            raise SketchError("Spacing takes a number (percent of the height)") from None
        try:
            angle = float(self.angle.text().strip() or "0")
        except ValueError:
            raise SketchError("Angle takes a number of degrees") from None
        return {
            "font": self.font_box.currentText().strip(), "bold": self.bold.isChecked(), "italic": self.italic.isChecked(), "spacing": spacing,
            "flip_h": self.flip_h.isChecked(), "flip_v": self.flip_v.isChecked(), "h_align": self.h_align.currentData(),
            "v_align": self.v_align.currentData(), "angle": math.radians(angle),
        }

    def accept(self) -> None:
        editor = self.session.active_sketch
        if editor is None:
            return
        try:
            settings = self.settings()
        except SketchError as exc:
            self.message.setText(str(exc))
            return
        if self.mode == "edit":
            if self.text_id is None:
                return
            from jjcad.core.execute import CommandRefused

            try:  # the typed operation (item E5d): the dialog collects, its OK runs Edit Text with what it read
                self.session.invoke(EDIT_DIALOG, {"entity": self.text_id, "text": self.string.toPlainText(), "height": self.height_field.text(), "settings": settings})
            except CommandRefused as exc:  # said in the dialog and the status bar, and gone with the dialog (U88)
                editor.message = editor.tool_words = worded_error(exc.error)
                editor.notify("message")
                self.message.setText(exc.error.message)
                return
            self.close_quietly()
            return
        tool = editor.tool if isinstance(editor.tool, TextTool) else None
        ok = tool is not None and tool.make(self.string.toPlainText(), settings, self.height_field.text())
        if not ok:
            self.message.setText(editor.message or "The text could not be made")
            return
        self.close_quietly()

    def reject(self) -> None:
        editor = self.session.active_sketch
        self.close_quietly()
        if self.mode == "new" and editor is not None and isinstance(editor.tool, TextTool):
            editor.escape()  # the tool goes and drops its frame
        elif editor is not None:
            editor.notify("dialog_closed")  # Edit Text has no tool: its refusal goes with the dialog (U88)

    def _closed_by_panel(self) -> None:
        if not self._done:
            self._done = True
            editor = self.session.active_sketch
            if self.mode == "new" and editor is not None and isinstance(editor.tool, TextTool):
                editor.tool.dialog = None
                editor.escape()

    def close_quietly(self) -> None:
        """Close the dialog without cancelling anything again."""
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


def _fonts() -> tuple[str, ...]:
    from jjcad.kernel.text import available_fonts

    return available_fonts()


def new_dialog(session, parent=None) -> TextDialog:
    return TextDialog(session, parent, "new")


def edit_dialog(session, parent=None) -> TextDialog:
    return TextDialog(session, parent, "edit")


# -- the right-click entries (5.11) ----------------------------------------------------------------
def _one_text(session):
    editor = session.active_sketch
    if session.mode != "sketch" or editor is None or editor.tool is not None:
        return None
    selected = editor.selected_texts()
    return (editor, selected[0]) if len(selected) == 1 and len(editor.selection) == 1 else None


def has_one_text(session) -> bool:
    return _one_text(session) is not None


def open_dialog(session) -> None:
    """The dialog commands run through their registered dialogs; called directly, nothing to do."""


def explode(session) -> None:
    found = _one_text(session)
    if found is None:
        raise SketchError("Select one text to explode it")
    _editor, text_id = found
    say_refusal(session, "sketch.text.explode", {"entity": text_id})  # the typed operation (item E5d)
