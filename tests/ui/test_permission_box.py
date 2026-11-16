"""The permission classes at the window (Phase 2.5 item E4): New with unsaved changes asks first, in its own box,
through the class's check; a destructive command with no question of its own asks in the window's box, which names
who asks; a machine command is refused in the status bar with its code. Every box is answered by a real click on its
button while it runs its own event loop, and what the person sees is read from the grabbed pixels."""

from __future__ import annotations

import pytest
from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QAbstractButton, QApplication, QMessageBox

from jjcad.api import PluginContext
from tests.ui.conftest import add_box

CTRL_ALT = Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier


def colours(image) -> int:
    """How many different colours a grab holds, sampled every third pixel: a drawn box holds many, a blank one few."""
    return len({image.pixel(x, y) for x in range(0, image.width(), 3) for y in range(0, image.height(), 3)})


def answer(qtbot, box_name: str, button_name: str, seen: list, escape: bool = False) -> None:
    """Schedule a real click on the button named ``button_name`` of the box named ``box_name`` once it is up; what
    the box shows (its words, and whether its picture and the button's are drawn) goes to ``seen``."""

    def attempt(tries: int = 0) -> None:
        box = QApplication.activeModalWidget()
        if not isinstance(box, QMessageBox) or box.objectName() != box_name:
            if tries < 200:
                QTimer.singleShot(25, lambda: attempt(tries + 1))
            return
        button = box.findChild(QAbstractButton, button_name)
        picture = box.grab().toImage()
        seen.append(
            {
                "text": box.text(),
                "more": box.informativeText(),
                "drawn": colours(picture) > 20,
                "button": colours(button.grab().toImage()) > 3,
                "default": box.defaultButton().text(),
            }
        )
        if escape:
            QTest.keyClick(box, Qt.Key.Key_Escape)  # Esc answers as Cancel does
        else:
            qtbot.mouseClick(button, Qt.MouseButton.LeftButton)

    QTimer.singleShot(0, attempt)


@pytest.fixture
def planted(manager):
    """A destructive command with no question of its own and a machine command, each on a key, registered before
    the window binds its keys."""
    ran: list = []
    ctx = PluginContext(manager.registry, "planted")
    ctx.register_command(
        "planted.wipe",
        "Wipe Notes",
        lambda session: ran.append("callback"),
        shortcut="Ctrl+Alt+W",
        kind="operation",
        permission="destructive",
        execute=lambda ctx, params: ran.append(ctx.source) or "wiped",
    )
    ctx.register_command("planted.jog", "Jog Spindle", lambda session: ran.append("jog"), shortcut="Ctrl+Alt+J", kind="operation", permission="machine")
    yield ran
    manager.registry.unregister_owner("planted")


def test_new_with_unsaved_changes_asks_first_and_cancel_keeps_the_design(window, canvas, session, qtbot):
    add_box(session)
    qtbot.wait(150)
    before = canvas.grab().toImage()
    assert colours(before) > 20, "the box is drawn in the view"
    seen: list = []
    answer(qtbot, "unsaved_changes", "unsaved_changes_cancel", seen)
    QTest.keyClick(window, Qt.Key.Key_N, Qt.KeyboardModifier.ControlModifier)
    assert seen == [
        {"text": "Save changes to Untitled?", "more": "Your changes will be lost if you don't save them.", "drawn": True, "button": True, "default": "Save"}
    ]
    assert session.dirty and [f.name for f in session.document.features] == ["Box1"]
    qtbot.wait(150)
    assert canvas.grab().toImage() == before, "Cancel keeps the design: the view shows the same box"
    answer(qtbot, "unsaved_changes", "unsaved_changes_dont_save", seen)
    QTest.keyClick(window, Qt.Key.Key_N, Qt.KeyboardModifier.ControlModifier)
    assert len(seen) == 2 and session.document.features == [] and not session.dirty
    qtbot.waitUntil(lambda: canvas.grab().toImage() != before, timeout=1000)  # the box is gone from the view


def test_a_destructive_command_asks_in_the_windows_box_and_names_who_asks(window, session, qtbot, planted):
    seen: list = []
    resting = window.statusBar().currentMessage()
    answer(qtbot, "confirm_command", "confirm_command_cancel", seen)
    QTest.keyClick(window, Qt.Key.Key_W, CTRL_ALT)
    assert seen == [{"text": "Run Wipe Notes?", "more": "Undo cannot bring back what it does.", "drawn": True, "button": True, "default": "Cancel"}]
    assert planted == [], "Cancel: nothing ran"
    assert window.statusBar().currentMessage() == resting, "the person's own Cancel is no failure and says nothing"
    answer(qtbot, "confirm_command", "confirm_command_go", seen, escape=True)
    QTest.keyClick(window, Qt.Key.Key_W, CTRL_ALT)
    assert planted == [] and len(seen) == 2, "Esc is Cancel: nothing ran"
    del seen[1]
    answer(qtbot, "confirm_command", "confirm_command_go", seen)
    QTest.keyClick(window, Qt.Key.Key_W, CTRL_ALT)
    assert planted == ["user"] and len(seen) == 2
    answer(qtbot, "confirm_command", "confirm_command_cancel", seen)
    declined = session.execute("planted.wipe", source="mcp:claude")
    assert seen[2]["text"] == "The MCP client claude asks to run Wipe Notes." and seen[2]["drawn"]
    assert declined.error.code == "permission.declined" and planted == ["user"]
    answer(qtbot, "confirm_command", "confirm_command_go", seen)
    assert session.execute("planted.wipe", source="script").ok and seen[3]["text"] == "A script asks to run Wipe Notes."
    assert planted == ["user", "script"]


def test_a_machine_command_is_refused_in_the_status_bar_with_its_code(window, session, qtbot, planted):
    bar = window.statusBar()
    quiet = bar.grab().toImage()
    QTest.keyClick(window, Qt.Key.Key_J, CTRL_ALT)
    assert planted == []
    assert bar.currentMessage() == "Jog Spindle moves a machine, and JJ CAD moves none: it runs from JJ Control's own window. (permission.machine_refused)"
    qtbot.waitUntil(lambda: bar.grab().toImage() != quiet, timeout=1000)  # the words are on the screen
    assert QApplication.activeModalWidget() is None, "no box: a machine command is never asked about"
