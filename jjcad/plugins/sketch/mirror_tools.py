"""Mirror (Phase 2 chunk 5 item 6; reference 7, 9.2, 14.2, 14.13; U36, U37; departures 40 and 42).

**The tool:** the Mirror dialog opens in the Command panel (the Text dialog's layout, departure 42: fields in
rows, OK and Cancel always in view, P19) with two selectors, as Fusion's dialog has them: Objects (the curves,
points and texts to mirror; a click adds or removes one) and Mirror Line (a straight line, normal or
construction; a curve is refused with a message, reference 7). The Objects selector is active first; with
objects selected before the tool starts they are the Objects and the Mirror Line selector is active, so the
next click picks the line. A selector is made active by its button. While both are set the copies are
previewed. OK mirrors through the editor (one undo step: the copies, a Symmetry constraint per pair with its
badges) and closes the dialog and the tool, one-shot (6, 14.2); Cancel, Esc or the panel's close button leave
nothing; Enter is OK.
"""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFormLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from jjcad.core.errors import said
from jjcad.core.sketch.describe import describe_entities
from jjcad.core.sketch.hittest import PICK_PIXELS, pick_kinds
from jjcad.core.sketch.mirror import LINE_MESSAGE, MIRRORABLE, mirror_line_refusal, objects_of
from jjcad.plugins.sketch.tools import SketchTool
from jjcad.ui.theme import COMPACT_ROWS_PROPERTY

DIALOG = "sketch.mirror.dialog"
CURVES = tuple(t for t in MIRRORABLE if t != "point")
# The six modify dialogs' rows: the theme's compact 22 px controls (COMPACT_ROWS_PROPERTY) 2 px apart, a 24 px pitch, so
# the Rectangular Pattern's ten rows fit the Command panel at 1366 x 768 with the command line strip shown (decision 62;
# 28 px with the theme's 26 px controls by decision 43, U71, which fitted it without the strip; 32 px before that)
ROW_SPACING = 2


class MessageLabel(QLabel):
    """A dialog's message line, beside OK and Cancel (decision 63), hidden while it has no text, so an empty line takes
    no room from the form. A line that shows, or whose words change while it shows, makes the dialog taller: the column
    gives the dialog its room again, the Sketch Palette down to its title bar where the column cannot hold both (decision
    43), as it does when a dialog opens. Without that the form scrolled under the line wherever the dialog had opened
    with no room to spare: the Rectangular Pattern's last row, cut, at 1366 x 768 with the command line strip shown
    (chunk 6b item N22's whole run, p2c5 step 15)."""

    def __init__(self, parent=None) -> None:
        super().__init__("", parent)
        self.setWordWrap(True)
        self.hide()

    def setText(self, text: str) -> None:  # noqa: N802 - Qt override
        changed = text != self.text()
        super().setText(text)
        self.setVisible(bool(text))
        if text and changed:
            refit = getattr(self.window(), "refit_command_dialog", None)
            if callable(refit):
                refit()


class RefusalLine:
    """A refused OK on a dialog's message line and the status bar (decisions 63, 65 and 92). Its words stand until the field
    that caused them holds a valid value (``reads``), a pick or a grip changes what OK would act on (``asked``, the tool's
    ``asked()``), or the sketch changes under the dialog; a half-typed value says why on the line alone, and a change that
    leaves OK saying the same (``stands``, the tool's ``refusal()``) did not answer them."""

    refusal = ""  # OK's words, while they stand
    refused: Any = None  # what OK acted on
    reading = ""  # OK's words on a field that does not read, apart: they stand while any field does not read

    def unread(self, tool) -> str:
        """Why a field does not read ("" when all do): OK acts on what the fields say, never on the last value that read."""
        return ""

    def refuse(self, words: str, tool) -> None:
        self.refusal, self.refused = words, tool.asked()
        self.message.setText(words)

    def stands(self, tool) -> bool:
        """OK would say the same again: what it refused is still missing, whatever else changed."""
        said = getattr(tool, "refusal", None)
        return callable(said) and said() == self.refusal

    def reads(self, why: str) -> None:
        """A field's reading: why it does not read, or "" for a valid value, and what OK refused goes unless it still stands."""
        tool = self._tool()
        if tool is not None:
            self.reading_checked(tool)
        if not why and self.reading:
            self.message.setText(self.reading)
            return
        if not why and self.refusal and tool is not None and self.stands(tool):
            self.message.setText(self.refusal)
            return
        self.message.setText(why)
        if not why:
            self.refusal_over()

    def asked(self, tool) -> None:
        self.reading_checked(tool)
        if self.refusal and tool.asked() != self.refused and not self.stands(tool):
            self.refusal_over()

    def refuse_reading(self, words: str, tool) -> None:
        """OK on a field that does not read: the words stand apart from what OK refused before, which comes back after them."""
        self.reading = words
        tool.say(words)
        self.message.setText(words)

    def reading_checked(self, tool) -> None:
        """Every field reads again, typed right or put back by the dialog: OK's words on them go, and what it refused before
        them, if that stands, is said again."""
        if not self.reading or self.unread(tool):
            return
        words, self.reading = self.reading, ""
        editor = self.session.active_sketch
        if self.message.text() == words:
            self.message.setText(self.refusal)
        if editor is not None:
            editor.take_back(words)
        if self.refusal:
            tool.say(self.refusal)

    def refusal_over(self) -> None:
        words, self.refusal, self.refused = self.refusal, "", None
        if words:
            if self.message.text() == words:
                self.message.setText("")
            editor = self.session.active_sketch
            if editor is not None:
                editor.take_back(words)


def enter_is_ok(tool, picked: bool) -> bool:  # ``picked`` has no default: its old True put Move/Copy on the OK road (F8)
    """Enter from the canvas, the marking menu's OK or an empty line in the strip: OK through the dialog, so a refusal keeps the
    tool and the dialog and goes on its line (decision 205). With nothing ``picked`` and nothing typed that does not read there is
    no refused value: Enter ends the tool, as it ends any (reference, the mechanics shared by every tool), what ``make`` says
    staying to be read (S31)."""
    if not picked and not (tool.dialog is not None and tool.dialog.unread(tool)):
        return tool.make()
    if tool.dialog is not None:
        tool.dialog.accept()
    else:
        tool.make()
    return True


def object_at(editor, xy, project) -> str | None:
    """The entity under a canvas point that a selection tool takes: a curve or a text, else a point entity."""
    curve = pick_kinds(editor.sketch, xy, project, CURVES, PICK_PIXELS, near=editor.nearby())
    if curve is not None:
        return curve
    point = pick_kinds(editor.sketch, xy, project, ("point",), PICK_PIXELS, near=editor.nearby())
    return point if point is not None and point in editor.sketch.entities else None


class MirrorTool(SketchTool):
    tool_id = "mirror"
    label = "Mirror"
    repeats = False

    def __init__(self, session: Any, editor) -> None:
        super().__init__(session, editor)
        self.objects: list[str] = objects_of(editor.sketch, editor.selection)
        self.line_id: str | None = None
        self.selector = "line" if self.objects else "objects"  # the selector a click answers
        self.preview: list = []
        self.dialog: MirrorDialog | None = None
        editor.set_selection(list(self.objects))
        if session.ui is not None:
            self.dialog = session.invoke(DIALOG)  # through the one checked way in (item E1b)
            self._update()

    def prompt(self) -> str:
        if self.selector == "objects":
            return "Mirror: click the objects to mirror, then the Mirror Line selector and a straight line; OK"
        return "Mirror: click a straight line, normal or construction, to mirror about; OK, or Esc to cancel"

    def set_selector(self, which: str) -> None:
        self.selector = which
        self._update()

    def _update(self) -> None:
        self.preview = self.editor.mirror_preview(self.objects, self.line_id) if self.objects and self.line_id else []
        self.editor.set_selection([*self.objects, *([self.line_id] if self.line_id else [])])
        if self.dialog is not None:
            self.dialog.sync(self)
            self.dialog.asked(self)
        self.changed()

    def asked(self) -> tuple:
        return list(self.objects), self.line_id

    def sketch_changed(self) -> None:
        """Undo, Redo or Delete changed the sketch under the open dialog (Dwayne's finding F1): what it took away
        leaves the Objects and the Mirror Line, and the preview and the dialog follow."""
        entities = self.editor.sketch.entities
        self.objects = [i for i in self.objects if i in entities]
        if self.line_id is not None and self.line_id not in entities:
            self.line_id = None
        if self.dialog is not None:
            self.dialog.refusal_over()  # what held it may be gone
        self._update()

    def refusal(self) -> str:
        if not self.objects:
            return said("Select the objects to mirror", "sketch.pick.invalid")
        return said("Pick the mirror line: a straight line, normal or construction", "sketch.pick.invalid") if self.line_id is None else ""

    def make(self) -> bool:
        """OK: the mirror through the editor (one undo step); the tool then ends. False with a message when the
        objects or the line are missing or the mirror is refused."""
        why = self.refusal()
        if why:
            self.say(why)
            return False
        if self.run_typed({"items": list(self.objects), "line": self.line_id}) is None:  # the typed operation (item E5d)
            return False
        self.preview = []
        dialog, self.dialog = self.dialog, None
        if dialog is not None:
            dialog.close_quietly()
        self.editor.set_tool(None)
        self.editor.set_selection([])
        return True

    # -- canvas callbacks -------------------------------------------------------------------------------------------
    def move(self, event) -> bool:
        super().move(event)
        self.editor.set_hover(object_at(self.editor, event.xy, self.project))
        return True

    def release(self, event) -> bool:
        super().release(event)
        click = self.press_pos is not None and not self.dragging
        self.press_pos = None
        if not click:
            return True
        picked = object_at(self.editor, event.xy, self.project)
        if picked is None:
            return True
        if self.selector == "line":
            refusal = mirror_line_refusal(self.editor.sketch, picked)
            if refusal:
                self.say(refusal)  # a curve: LINE_MESSAGE (reference 7, "curves rejected")
                return True
            self.line_id = picked
            self.objects = [i for i in self.objects if i != picked]
            self.say(f"Mirror line: {describe_entities(self.editor.sketch, [picked], [picked])}; OK mirrors {len(self.objects)} object{'s' if len(self.objects) != 1 else ''}")
        elif picked in self.objects:
            self.objects.remove(picked)
        elif picked != self.line_id:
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
        self.preview = []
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


class SelectionDialog(RefusalLine, QWidget):
    """A Command panel dialog with OK and Cancel under the scrolling part (API 1.9 ``button_row``, P19) for a
    one-shot tool of class ``tool_class``: Mirror's here, the patterns' and Scale's alike (departure 42)."""

    tool_class: type = SketchTool
    name = ""

    def __init__(self, session, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName(f"{self.name}_dialog")
        self.setProperty(COMPACT_ROWS_PROPERTY, True)  # the 24 px pitch (decision 62)
        self.session = session
        self.region = parent
        self._done = False
        self.column = QVBoxLayout(self)
        self.column.setContentsMargins(8, 8, 8, 8)
        self.form = QFormLayout()
        self.form.setVerticalSpacing(ROW_SPACING)
        self.column.addLayout(self.form)
        self.button_row = QWidget(self)
        self.button_row.setObjectName(f"{self.name}_buttons")
        footer = QVBoxLayout(self.button_row)
        footer.setContentsMargins(8, 6, 8, 8)
        # decision 63: the message line sits with OK and Cancel, out of the scrolling form, so a refusal is always in view
        self.message = MessageLabel(self.button_row)
        self.message.setObjectName(f"{self.name}_message")
        footer.addWidget(self.message)
        buttons = QHBoxLayout()
        footer.addLayout(buttons)
        buttons.addStretch(1)
        self.ok = QPushButton("OK", self.button_row)
        self.ok.setObjectName(f"{self.name}_ok")
        self.ok.clicked.connect(self.accept)
        self.cancel_button = QPushButton("Cancel", self.button_row)
        self.cancel_button.setObjectName(f"{self.name}_cancel")
        self.cancel_button.clicked.connect(self.reject)
        buttons.addWidget(self.ok)
        buttons.addWidget(self.cancel_button)
        self.column.addWidget(self.button_row)
        self.column.addStretch(1)
        close = getattr(parent, "close_button", None)
        if close is not None:
            close.clicked.connect(self._closed_by_panel)  # the panel's x: the same as Cancel

    def selector_button(self, name: str, tooltip: str) -> QPushButton:
        """A selector: a checkable button showing what it holds; pressed, the canvas's next clicks answer it."""
        button = QPushButton("Select", self)
        button.setObjectName(f"{self.name}_{name}")
        button.setCheckable(True)
        button.setToolTip(tooltip)
        return button

    def _tool(self):
        editor = self.session.active_sketch
        tool = editor.tool if editor is not None else None
        return tool if isinstance(tool, self.tool_class) else None

    def accept(self) -> None:
        tool = self._tool()
        if tool is None:
            return
        why = self.unread(tool)
        if why:
            self.refuse_reading(why, tool)
        elif not tool.make():
            editor = self.session.active_sketch
            self.refuse(editor.message if editor is not None else "Nothing was made", tool)

    def reject(self) -> None:
        editor = self.session.active_sketch
        self.close_quietly()
        if editor is not None and isinstance(editor.tool, self.tool_class):
            editor.escape()  # the tool goes; nothing is made

    def _closed_by_panel(self) -> None:
        if not self._done:
            self._done = True
            editor = self.session.active_sketch
            if editor is not None and isinstance(editor.tool, self.tool_class):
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


class MirrorDialog(SelectionDialog):
    """The Mirror dialog in the Command panel (reference 7; departure 42): Objects, Mirror Line, OK, Cancel."""

    tool_class = MirrorTool
    name = "mirror"

    def __init__(self, session, parent=None) -> None:
        super().__init__(session, parent)
        self.objects = self.selector_button("objects", "The curves, points and texts to mirror: click one to add or remove it")
        self.objects.clicked.connect(lambda: self._choose("objects"))
        self.form.addRow("Objects", self.objects)
        self.line = self.selector_button("line", "The mirror line: a straight line, normal or construction")
        self.line.clicked.connect(lambda: self._choose("line"))
        self.form.addRow("Mirror Line", self.line)

    def _choose(self, which: str) -> None:
        tool = self._tool()
        if tool is not None:
            tool.set_selector(which)

    def sync(self, tool: MirrorTool) -> None:
        n = len(tool.objects)
        self.objects.setText(f"{n} selected" if n else "Select")
        self.line.setText("1 selected" if tool.line_id else "Select")
        self.objects.setChecked(tool.selector == "objects")
        self.line.setChecked(tool.selector == "line")


def mirror_dialog(session, parent=None) -> MirrorDialog:
    return MirrorDialog(session, parent)


def open_dialog(session) -> None:
    """The dialog command runs through its registered dialog; called directly, nothing to do."""


__all__ = ["DIALOG", "ROW_SPACING", "MessageLabel", "MirrorDialog", "MirrorTool", "RefusalLine", "SelectionDialog", "enter_is_ok", "mirror_dialog", "object_at", "open_dialog"]
