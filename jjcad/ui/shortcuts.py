"""Keyboard shortcuts bound from the command registry.

Every command with a ``shortcut`` gets a window-wide ``QAction`` on the main
window, so the key works wherever the focus is inside the window: the
canvas, the browser, a dock. The bindings are rebuilt whenever the registry
changes, so a plugin's shortcut is live when the plugin loads and gone when
it unloads. The first registration of a key wins; a later command asking
for the same key is logged and listed as a conflict in the shortcut list.

Text entry: when a text field has the focus, typing and the field's own
Ctrl+Z, Ctrl+Y and Esc must behave as in any editor and must not run app
commands. Qt asks the focused widget first with a ``ShortcutOverride``
event; ``TextEntryGuard`` accepts that event for text fields, so the key
reaches the field as an ordinary key press and no shortcut fires. (QLineEdit
claims its own editing keys, but not Esc, and not Ctrl+Y on every platform,
so the guard claims them for all text fields on all platforms.)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QAction, QKeyEvent, QKeySequence
from PySide6.QtWidgets import QAbstractSpinBox, QApplication, QLineEdit, QMainWindow, QPlainTextEdit, QTextEdit, QWidget

from jjcad.api.ui import run_safely
from jjcad.core.registry import CommandSpec
from jjcad.core.session import Session

log = logging.getLogger(__name__)

TEXT_ENTRY_TYPES = (QLineEdit, QTextEdit, QPlainTextEdit, QAbstractSpinBox)
TEXT_ENTRY_PROPERTY = "jjcad_text_entry"  # set to True on a custom widget that edits text
KEEPS_KEYBOARD_PROPERTY = "jjcad_keeps_keyboard"  # a field the app must not take the keyboard from (the command line)
# A field whose Ctrl+Z and Ctrl+Y undo and redo the document while it is empty, its own text once something is typed
# (the command line strip, decision 64; AutoCAD undoes from its command line, U74)
UNDO_WHEN_EMPTY_PROPERTY = "jjcad_undo_when_empty"
UNDO_KEYS = {
    (Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier),
    (Qt.Key.Key_Y, Qt.KeyboardModifier.ControlModifier),
    (Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier),
}
# Keys a text field keeps for itself even when a command is bound to them.
GUARDED_KEYS = {
    (Qt.Key.Key_Escape, Qt.KeyboardModifier.NoModifier),
    *UNDO_KEYS,
    (Qt.Key.Key_Return, Qt.KeyboardModifier.NoModifier),
    (Qt.Key.Key_Enter, Qt.KeyboardModifier.NoModifier),
    (Qt.Key.Key_Enter, Qt.KeyboardModifier.KeypadModifier),
}


def is_text_entry(widget: QObject | None) -> bool:
    if not isinstance(widget, QWidget):
        return False
    return isinstance(widget, TEXT_ENTRY_TYPES) or bool(widget.property(TEXT_ENTRY_PROPERTY))


def undoes_when_empty(widget: QObject | None) -> bool:
    """True for a line field that leaves Ctrl+Z and Ctrl+Y to the document while it is empty (decision 64)."""
    return isinstance(widget, QLineEdit) and bool(widget.property(UNDO_WHEN_EMPTY_PROPERTY))


def keeps_keyboard(widget: QObject | None) -> bool:
    """True while ``widget`` (the focus) is a field that keeps the keyboard
    until the user clicks elsewhere: the value boxes do not take it."""
    return isinstance(widget, QWidget) and bool(widget.property(KEEPS_KEYBOARD_PROPERTY))


@dataclass(frozen=True)
class Binding:
    spec: CommandSpec
    key: str  # as shown to the user (native text)
    conflict_with: str = ""  # command ID that holds the key when this one lost it

    @property
    def active(self) -> bool:
        return not self.conflict_with


class TextEntryGuard(QObject):
    """Application event filter: keeps typing and editing keys inside text fields."""

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802 - Qt override
        if event.type() == QEvent.Type.ShortcutOverride and is_text_entry(watched):
            key_event: QKeyEvent = event  # type: ignore[assignment]
            modifiers = key_event.modifiers() & ~Qt.KeyboardModifier.KeypadModifier
            plain = modifiers in (Qt.KeyboardModifier.NoModifier, Qt.KeyboardModifier.ShiftModifier)
            typing = plain and bool(key_event.text()) and key_event.text().isprintable()
            if (key_event.key(), modifiers) in UNDO_KEYS and undoes_when_empty(watched) and not watched.text():
                event.ignore()  # not the field's: the window's Undo or Redo takes the key (decision 64)
                return True
            if typing or (key_event.key(), modifiers) in GUARDED_KEYS:
                event.accept()
                return True
        return False


class ShortcutBinder(QObject):
    """Binds every registered command's shortcut to the window."""

    def __init__(self, window: QMainWindow, session: Session) -> None:
        super().__init__(window)
        self.window = window
        self.session = session
        self.actions: dict[str, QAction] = {}
        self.conflicts: dict[str, str] = {}  # losing command ID -> command ID that holds the key
        self._guard = TextEntryGuard(self)
        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self._guard)
        self.rebuild()

    def rebuild(self) -> None:
        for action in self.actions.values():
            self.window.removeAction(action)
            action.deleteLater()
        self.actions.clear()
        self.conflicts.clear()
        taken: dict[str, str] = {}
        for spec in self.session.registry.commands(registration_order=True):
            if not spec.shortcut:
                continue
            sequence = QKeySequence(spec.shortcut)
            if sequence.isEmpty():
                log.warning("Command %s has an unreadable shortcut %r", spec.id, spec.shortcut)
                continue
            key = sequence.toString(QKeySequence.SequenceFormat.PortableText)
            if key in taken:
                self.conflicts[spec.id] = taken[key]
                log.warning("Shortcut %s of %s is already used by %s", spec.shortcut, spec.id, taken[key])
                continue
            taken[key] = spec.id
            action = QAction(spec.label, self.window)
            action.setObjectName(f"shortcut:{spec.id}")
            action.setShortcut(sequence)
            action.setShortcutContext(Qt.ShortcutContext.WindowShortcut)
            action.triggered.connect(lambda _checked=False, cid=spec.id: run_safely(self.session, cid, self.window))
            self.window.addAction(action)
            self.actions[spec.id] = action

    def bindings(self) -> list[Binding]:
        """Every command with a shortcut, in registration order, with the
        key as the user sees it; a command that lost its key says to whom."""
        out: list[Binding] = []
        for spec in self.session.registry.commands(registration_order=True):
            if not spec.shortcut:
                continue
            key = QKeySequence(spec.shortcut).toString(QKeySequence.SequenceFormat.NativeText)
            out.append(Binding(spec, key, self.conflicts.get(spec.id, "")))
        return out

    def key_for(self, command_id: str) -> str:
        """The bound key of a command as shown to the user, or ''."""
        action = self.actions.get(command_id)
        return action.shortcut().toString(QKeySequence.SequenceFormat.NativeText) if action else ""

    def teardown(self) -> None:
        app = QApplication.instance()
        if app is not None:
            app.removeEventFilter(self._guard)
        for action in self.actions.values():
            self.window.removeAction(action)
        self.actions.clear()
