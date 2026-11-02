"""``ValueBox``: the one on-canvas text box (Phase 2 chunk 3 item 8;
reference 10.1, 14.4, 14.18; U9, U10, U27).

An ordinary ``QLineEdit`` child of the canvas host, never a native child
window over the OpenGL surface. It opens over a point of the canvas with
its text pre-selected and takes the keyboard at once, so typed digits
replace the value with no click (14.4); its ``jjcad_text_entry`` property
keeps tool letters inside it (the Phase 1 text-entry guard, 14.18).

Keys: **Enter** commits (``accepted(text)``); **Esc** cancels
(``cancelled()``) and leaves the sketch alone (U9, U27); **Tab** moves on
(``tabbed(True)``) and, only when something was typed, locks the value,
drawing a padlock beside the box (14.4: Tab locks typed values only);
**Shift+Tab** moves back (``tabbed(False)``, U10); **Ctrl+Z** is the
field's own undo of the typing (the text-entry guard keeps it from the
document's Undo). ``insert_name`` puts a dimension's name at the caret
when the user clicks that dimension (10.1).

Nothing here knows what the value is for: the dimension value box (item 8)
and the create tools' value boxes (item 9) both drive this one widget.
"""

from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QLabel, QLineEdit, QWidget

from jjcad.ui import theme
from jjcad.ui.icons import pixmap

TEXT_ENTRY_PROPERTY = "jjcad_text_entry"
BOX_WIDTH = 96
PADLOCK_SIZE = 14
PADLOCK_GAP = 3
CAPTION_GAP = 4


class ValueBox(QLineEdit):
    accepted = Signal(str)  # Enter: the text as typed
    cancelled = Signal()  # Esc
    tabbed = Signal(bool)  # Tab (True) or Shift+Tab (False)
    closed = Signal()

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setObjectName("value_box")
        self.setProperty(TEXT_ENTRY_PROPERTY, True)
        self.setFixedWidth(BOX_WIDTH)
        font = QFont(self.font())
        font.setPixelSize(theme.SKETCH_DIMENSION_FONT_PX + 1)
        self.setFont(font)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.padlock = QLabel(parent)
        self.padlock.setObjectName("value_box_padlock")
        self.padlock.setPixmap(pixmap("sketch-locked", PADLOCK_SIZE))
        self.padlock.setFixedSize(PADLOCK_SIZE, PADLOCK_SIZE)
        self.padlock.hide()
        self.caption = QLabel(parent)  # the field's name to the left of the box ("Length"), for a tool's boxes
        self.caption.setObjectName("value_box_caption")
        # the caption covers the cursor's own column below it (left of the box): a click there is the canvas's (X9, p2c6)
        self.caption.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.caption.hide()
        self.locked = False
        self.typed = False  # something was typed since the box opened
        self.purpose: str = ""  # what the box edits ("dimension:d1", "tool:length"), for the probe and tests
        self.textEdited.connect(self._on_edited)
        self.hide()

    # -- opening and closing ---------------------------------------------------------------------
    def open_at(self, centre: QPoint, text: str, purpose: str = "", select: bool = True, caption: str = "", focus: bool = True) -> None:
        """Show the box centred on ``centre`` (parent coordinates), inside the
        parent, with ``text`` pre-selected, and take the keyboard (``focus``).
        ``caption`` names the field to the left of the box (a tool's boxes)."""
        self.purpose = purpose
        self.locked = False
        self.typed = False
        self.padlock.hide()
        self.setText(text)
        self.set_caption(caption)
        self.move_to(centre)
        self.show()
        self.raise_()
        if self.caption.text():
            self.caption.show()
            self.caption.raise_()
        if select:
            self.selectAll()
        else:
            self.end(False)
        if focus:
            self.take_focus()

    def take_focus(self) -> None:
        self.setFocus(Qt.FocusReason.OtherFocusReason)

    def set_caption(self, text: str) -> None:
        self.caption.setText(text)
        self.caption.adjustSize()
        if not text:
            self.caption.hide()

    def move_to(self, centre: QPoint) -> None:
        """Put the box (and its caption and padlock) centred on ``centre``, kept inside the parent."""
        parent = self.parentWidget()
        height = self.sizeHint().height()
        rect = QRect(centre.x() - BOX_WIDTH // 2, centre.y() - height // 2, BOX_WIDTH, height)
        caption_width = self.caption.width() + CAPTION_GAP if self.caption.text() else 0
        if parent is not None:
            area = parent.rect()
            rect.moveLeft(max(area.left() + caption_width, min(rect.left(), area.right() - rect.width() - PADLOCK_SIZE - PADLOCK_GAP)))
            rect.moveTop(max(area.top(), min(rect.top(), area.bottom() - rect.height())))
        self.setGeometry(rect)
        self.caption.move(rect.left() - caption_width, rect.center().y() - self.caption.height() // 2)
        if self.padlock.isVisible():
            self._place_padlock()

    def set_live_text(self, text: str) -> None:
        """A cursor-derived value while nothing was typed: shown pre-selected, so typing replaces it."""
        if self.typed:
            return
        if self.text() != text:
            self.setText(text)
        if self.selectedText() != self.text():
            self.selectAll()

    def close_box(self) -> None:
        if not self.isVisible() and not self.padlock.isVisible():
            return
        self.hide()
        self.padlock.hide()
        self.caption.hide()
        self.closed.emit()

    @property
    def is_open(self) -> bool:
        return self.isVisible()

    # -- typing --------------------------------------------------------------------------------
    def _on_edited(self, _text: str) -> None:
        self.typed = True

    def insert_name(self, name: str) -> None:
        """A clicked dimension's name goes in at the caret (reference 10.1)."""
        self.insert(name)
        self.typed = True
        self.setFocus(Qt.FocusReason.OtherFocusReason)

    def _place_padlock(self) -> None:
        self.padlock.move(self.geometry().right() + PADLOCK_GAP, self.geometry().center().y() - PADLOCK_SIZE // 2)

    def lock(self) -> None:
        """Tab on a typed value: the padlock appears beside the box."""
        self.locked = True
        self._place_padlock()
        self.padlock.show()
        self.padlock.raise_()

    def unlock(self) -> None:
        self.locked = False
        self.padlock.hide()

    def focusNextPrevChild(self, _next: bool) -> bool:  # noqa: N802 - Qt override
        return False  # Tab reaches keyPressEvent instead of moving the focus

    def keyPressEvent(self, event) -> None:  # noqa: N802 - Qt override
        key = event.key()
        modifiers = event.modifiers() & ~Qt.KeyboardModifier.KeypadModifier
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.accepted.emit(self.text())
            event.accept()
            return
        if key == Qt.Key.Key_Escape:
            self.cancelled.emit()
            event.accept()
            return
        if key == Qt.Key.Key_Backtab or (key == Qt.Key.Key_Tab and modifiers & Qt.KeyboardModifier.ShiftModifier):
            self.tabbed.emit(False)
            event.accept()
            return
        if key == Qt.Key.Key_Tab:
            if self.typed:
                self.lock()
            self.tabbed.emit(True)
            event.accept()
            return
        super().keyPressEvent(event)
