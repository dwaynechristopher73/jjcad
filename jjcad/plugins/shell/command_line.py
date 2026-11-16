"""The command line (Phase 2 chunk 4 item 13; plan departures 1 to 3 and 33
to 35; reference section 16: an AutoCAD-style addition, Fusion has only the
S search box, which stays as it is).

A strip in the bottom dock above the timeline, hidden until the View
menu's Command line entry turns it on; the choice is kept in
``preferences.json`` (``show_command_line``, answer 6). On its left the
running tool's prompt (or a message), on its right the field. The field
takes keys only while it has the keyboard (answer 1): typing there is
text, so ``s`` is an s and opens no search box; a click on the canvas
gives the canvas the keys again and the tool keys work there as before.

Enter reads the line (``jjcad.core.command_line``): a command alias runs
its command (API 1.9 ``register_command_alias``); a point in the display
unit (``x,y``, ``@dx,dy``, ``r<angle`` from the origin, ``@r<angle``, an
expression per part) goes to
the running sketch tool's ``typed_point`` (a point it lands on exactly is
joined as a click on it would join it, nothing else is snapped to, no
dimension, no Fix: departures 2 and 33 as changed on 2026-10-21); an empty line is Enter inside a running tool, or
runs the last command again. ``@`` is taken from the last point placed,
clicked or typed (departure 34). Up and Down step through what was typed;
Esc clears the field and ends a running tool.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QHBoxLayout, QLineEdit, QSizePolicy, QWidget

from jjcad.api import Session
from jjcad.api.ui import run_safely
from jjcad.core.command_line import CommandLineError, parse
from jjcad.ui.elided_label import ElidedLabel
from jjcad.ui.shortcuts import KEEPS_KEYBOARD_PROPERTY, UNDO_WHEN_EMPTY_PROPERTY

PREFERENCE = "show_command_line"
REGION_ID = "command_line"
IDLE_PROMPT = "Command:"
STRIP_HEIGHT = 30
FIELD_MIN_WIDTH = 240
PROMPT_SHARE, FIELD_SHARE = 2, 1  # the strip's width between the prompt and the field: the tools' prompts read whole at 1366 and 1024 px (N13)
MESSAGE_MS = 6000


class CommandLineField(QLineEdit):
    """The strip's field: Enter, Esc, Up and Down are the strip's; the rest is typing."""

    def __init__(self, strip: CommandLine) -> None:
        super().__init__(strip)
        self.strip = strip
        self.setObjectName("command_line_input")
        self.setProperty(KEEPS_KEYBOARD_PROPERTY, True)  # the value boxes leave the keyboard here (answer 1)
        self.setProperty(UNDO_WHEN_EMPTY_PROPERTY, True)  # empty, Ctrl+Z and Ctrl+Y undo and redo the sketch (decision 64)
        self.setPlaceholderText("Type a command (L, C, REC, A, D...) or a point (x,y  @dx,dy  @r<angle)")

    def keyPressEvent(self, event) -> None:  # noqa: N802 - Qt override
        key = event.key()
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.strip.submit()
        elif key == Qt.Key.Key_Escape:
            self.strip.escape()
        elif key == Qt.Key.Key_Up:
            self.strip.step_history(-1)
        elif key == Qt.Key.Key_Down:
            self.strip.step_history(1)
        else:
            super().keyPressEvent(event)


class CommandLine(QWidget):
    def __init__(self, session: Session, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.session = session
        self.history: list[str] = []
        self._history_at: int | None = None  # None: below the newest line
        self.last_point: tuple[float, float] | None = None  # the last point placed, kept after its tool ends (AutoCAD's last point)
        self._tool = None
        self.setFixedHeight(STRIP_HEIGHT)
        row = QHBoxLayout(self)
        row.setContentsMargins(8, 2, 8, 2)
        row.setSpacing(8)
        # the prompt or a message, shortened to the room it has with the whole text in its tooltip (as the
        # status bar does): a long message never widens the window (session 4c Fix B; it made the window 1406 px)
        self.prompt = ElidedLabel(IDLE_PROMPT, self)
        self.prompt.setObjectName("command_line_prompt")
        # the prompt and the field share the strip two to one whatever the prompt says: sized by its text, a message or
        # a tool's prompt took the strip and the field shrank to its least (chunk 4 finding (d), chunk 6b item N13)
        self.prompt.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        row.addWidget(self.prompt, PROMPT_SHARE)
        self.field = CommandLineField(self)
        self.field.setMinimumWidth(FIELD_MIN_WIDTH)  # the prompt gives way first; the field stays wide enough to type in
        row.addWidget(self.field, FIELD_SHARE)
        session.subscribe(self._on_session_event)
        self.refresh()

    # -- the host ----------------------------------------------------------------------------------
    def dock_wanted(self) -> bool:
        return bool(self.session.preferences.get(PREFERENCE))

    def teardown(self) -> None:
        self.session.unsubscribe(self._on_session_event)

    def take_keyboard(self, later: bool = False) -> None:
        """Give the field the keyboard; ``later``: once the event that asked
        is over (a menu that closes hands the keyboard back to where it was)."""
        if later:
            QTimer.singleShot(0, self.take_keyboard)
            return
        if self.isVisible():
            self.field.setFocus(Qt.FocusReason.OtherFocusReason)

    def _on_session_event(self, event: str) -> None:
        if event == "mode":  # a sketch opened or closed, or a tool started or ended
            self.refresh()

    # -- what the strip shows -------------------------------------------------------------------------
    def _editor(self):
        return self.session.active_sketch if self.session.mode == "sketch" else None

    def _running_tool(self):
        editor = self._editor()
        return getattr(editor, "tool", None) if editor is not None else None

    def refresh(self) -> None:
        """The running tool's prompt, or the idle prompt; a tool that ended leaves its last point."""
        tool = self._running_tool()
        if tool is not self._tool:
            last = getattr(self._tool, "last_point", None)
            if last is not None:
                self.last_point = last
            self._tool = tool
        prompt = getattr(tool, "prompt", None)
        self.prompt.setText(prompt() if callable(prompt) else (f"{getattr(tool, 'label', 'Tool')}:" if tool is not None else IDLE_PROMPT))

    def say(self, text: str) -> None:
        """A plain message in place of the prompt, and in the status bar."""
        self.prompt.setText(text)
        bar = getattr(self.window(), "statusBar", None)
        if callable(bar):
            bar().showMessage(text, MESSAGE_MS)

    # -- input ---------------------------------------------------------------------------------------------
    def _base_point(self) -> tuple[float, float]:
        tool_point = getattr(self._running_tool(), "last_point", None)
        point = tool_point if tool_point is not None else self.last_point
        return point if point is not None else (0.0, 0.0)

    def submit(self) -> None:
        text = self.field.text()
        if text.strip():
            self.history.append(text.strip())
        self._history_at = None
        self.field.clear()
        editor = self._editor()
        aliases = self.session.registry.command_aliases()
        length = (lambda t: editor.evaluate_text(t, "mm")) if editor is not None else None  # noqa: E731
        angle = (lambda t: editor.evaluate_text(t, "deg")) if editor is not None else None  # noqa: E731
        labels = {c: self._label(c) for c in aliases.values()}
        try:
            typed = parse(text, aliases, length, angle, self._base_point(), labels)
        except CommandLineError as exc:
            self.say(str(exc))
            return
        tool = self._running_tool()
        if typed.kind == "empty":
            if tool is not None:
                run_safely(self.session, "sketch.accept", self)  # Enter inside the running tool, through the one way in (item E1b)
            elif self.session.last_command:
                self._run(self.session.last_command)
            else:
                self.say("No command to repeat yet: type one, for example L for Line")
                return
        elif typed.kind == "command":
            self._run(typed.command_id)
        else:
            if tool is None:
                self.say("No tool is waiting for a point: start one first, for example L for Line")
                return
            place = getattr(tool, "typed_point", None)
            if not callable(place):
                self.say(f"{getattr(tool, 'label', 'This tool')} does not take typed points; click instead")
                return
            place(typed.point)
            self.last_point = typed.point
        self.refresh()
        if not self._dialog_open():  # a command dialog that opened keeps the keyboard until it closes (decision 53)
            self.take_keyboard()

    def _label(self, command_id: str) -> str:
        try:
            return self.session.registry.command(command_id).label
        except KeyError:
            return command_id

    def _dialog_open(self) -> bool:
        is_open = getattr(self.window(), "command_dialog_open", None)
        return bool(is_open()) if callable(is_open) else False

    def _run(self, command_id: str) -> None:
        # decision 53 (Dwayne's finding F2): a command typed here that opens no dialog (a draw tool) leaves the typing
        # here (answer 1); one that opens a dialog gives the dialog the keyboard, and the dialog gives it back here
        # when it closes (the window keeps where the command came from)
        started = getattr(self.window(), "command_started_from", None)
        if callable(started):
            started("strip")
        try:
            run_safely(self.session, command_id, self)
        finally:
            if callable(started):
                started("")
        self.refresh()
        if not self._dialog_open():  # a tool with no dialog leaves the typing here
            self.take_keyboard()

    def escape(self) -> None:
        self.field.clear()
        self._history_at = None
        editor = self._editor()
        if editor is not None and editor.tool is not None:
            editor.escape()
        else:  # no tool: a command's dialog is cancelled, as Esc anywhere else in the window cancels it (X17's review)
            cancel = getattr(self.session.ui, "cancel_command_dialog", None)
            if callable(cancel):
                cancel()
        self.refresh()

    def step_history(self, step: int) -> None:
        """Up (-1) and Down (+1) through what was typed; below the newest, an empty field."""
        if not self.history:
            return
        if self._history_at is None:
            if step > 0:
                return
            self._history_at = len(self.history) - 1
        else:
            self._history_at += step
        if self._history_at < 0:
            self._history_at = 0
        if self._history_at >= len(self.history):
            self._history_at = None
            self.field.clear()
            return
        self.field.setText(self.history[self._history_at])
