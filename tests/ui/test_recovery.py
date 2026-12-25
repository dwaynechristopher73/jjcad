"""Phase 2.5 item E13 at the window: a killed app's edit offered at the next launch and given back by Open, the timer that
writes the copies and what it waits for, Don't Save, Delete, the menu entry and the preference.

The app that is killed is a process of its own on the real launch path (``_recovery_app.py``), ended from outside. The
next launch is this test's window with the launch's own ``recovery_timer.install``; that the launch calls it is seen in
``test_relaunch.py``. Clicks and keys are real input on the window (QTest); what is seen is read from grabbed pixels.
"""

from __future__ import annotations

import dataclasses
import json
import os
import signal
import subprocess
import sys
import threading
from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtGui import QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from jjcad.core import fileformat, logging_setup, recovery
from jjcad.core.session import Session
from jjcad.ui import recovery_timer
from tests.ui.conftest import activate, add_box, discard_changes
from tests.ui.test_permission_box import answer
from tests.ui.test_save import _click_dropdown_entry, _save_button

SCRIPT = Path(__file__).with_name("_recovery_app.py")
LEFT = Qt.MouseButton.LeftButton


def grab(window) -> QImage:
    QTest.qWait(60)
    return window.screen().grabWindow(window.winId()).toImage().convertToFormat(QImage.Format.Format_RGB888)


def part(window, widget, image: QImage) -> QImage:
    """The widget's own place on a screen grab of the window."""
    ratio = image.width() / window.width()
    at = widget.mapTo(window, QPoint(0, 0))
    return image.copy(round(at.x() * ratio), round(at.y() * ratio), round(widget.width() * ratio), round(widget.height() * ratio))


def light(image: QImage, floor: int = 110) -> int:
    """Pixels of text or strokes: lighter than ``floor`` on the dark panel (the dim text's grey is past 110)."""
    return sum(1 for y in range(image.height()) for x in range(image.width()) if image.pixelColor(x, y).lightness() >= floor)


def ink(window, widget) -> int:
    return light(part(window, widget, grab(window)))


def row_rect(window, tree, index: int = 0) -> QImage:
    rect = tree.visualItemRect(tree.topLevelItem(index))
    whole = grab(window)
    ratio = whole.width() / window.width()
    at = tree.viewport().mapTo(window, rect.topLeft())
    return whole.copy(round(at.x() * ratio), round(at.y() * ratio), round(rect.width() * ratio), round(rect.height() * ratio))


def accent(image: QImage) -> int:
    """Pixels of the selection's blue."""
    return sum(1 for y in range(image.height()) for x in range(image.width()) if image.pixelColor(x, y).blue() > image.pixelColor(x, y).red() + 60)


def body_pixels(window, canvas) -> int:
    """The part's own grey on the canvas: pixels of no hue, lighter than the canvas's background."""
    image = part(window, canvas, grab(window))
    count = 0
    for y in range(image.height() // 4, 3 * image.height() // 4, 2):
        for x in range(image.width() // 4, 3 * image.width() // 4, 2):
            c = image.pixelColor(x, y)
            rgb = (c.red(), c.green(), c.blue())
            count += max(rgb) - min(rgb) < 24 and 90 < max(rgb) < 235
    return count


def left_copy(session, name: str = "", length: float = 40.0) -> recovery.Copy:
    """A copy left as a crash leaves it, by another session of this process whose close asked nobody."""
    other = Session(session.registry)
    done = other.execute("solid.box", {"length": length, "width": 20.0, "height": 10.0})
    assert done.ok, done.error
    if name:
        other.document.path = name
    other.recovery.write()
    other.recovery.close(keep=True)
    return recovery.copies()[0]


@pytest.fixture
def timer(window, canvas, session):
    """The launch's recovery timer on the test's window, its minute a hundredth of a second and its looks close together."""
    timer = recovery_timer.install(window)
    timer.minute_s = 0.01
    timer.timer.setInterval(20)
    yield timer
    if window.recovery_timer is not None:
        timer.close(keep=False)


def listed(window, qtbot):
    """The list open in the Command panel."""
    dialogs = window.region("command_dialogs")
    qtbot.waitUntil(lambda: dialogs.active_command == "file.recover", timeout=3000)
    QTest.qWait(50)
    return dialogs, dialogs.active_widget


# -- a killed app -------------------------------------------------------------------------------------------------------
def test_a_killed_apps_edit_is_offered_at_the_next_launch_and_open_gives_it_back(window, canvas, session, qtbot, tmp_path, monkeypatch):
    proc = subprocess.Popen([sys.executable, str(SCRIPT)], env=dict(os.environ), stdout=subprocess.PIPE, text=True, cwd=SCRIPT.parents[2])
    watchdog = threading.Timer(120, proc.kill)  # a fault inside the launch shows a box nobody answers: fail, not hang
    watchdog.start()
    line = proc.stdout.readline()
    watchdog.cancel()
    assert line, f"the app ended before its copy was written (exit code {proc.wait(30)})"
    result = json.loads(line)
    os.kill(result["pid"], signal.SIGTERM)  # TerminateProcess: no close, no question, nothing saved
    proc.wait(30)
    proc.stdout.close()
    assert result["features"] == ["Box1"] and result["offered"] is None  # the first launch had nothing to offer
    copy = Path(result["copy"])
    assert copy.is_file() and copy.parent == logging_setup.recovery_dir()

    activate(window, qtbot)
    qtbot.waitUntil(lambda: body_pixels(window, canvas) < 50, timeout=5000)  # the new window: an empty design
    recovery_timer.install(window)
    dialogs, dialog = listed(window, qtbot)
    assert dialog.tree.topLevelItemCount() == 1 and dialog.tree.topLevelItem(0).text(0) == "Untitled"
    for widget in (dialog.caption, dialog.place, dialog.again, dialog.open_button, dialog.delete_button, dialog.close_button):
        assert widget.isVisible() and ink(window, widget) > 20, widget.objectName()
        assert widget.mapTo(window, QPoint(0, widget.height())).y() <= window.height(), widget.objectName()
    assert light(row_rect(window, dialog.tree), 200) > 40  # the design and when, drawn in white on the lit row

    qtbot.mouseClick(dialog.open_button, LEFT)
    qtbot.waitUntil(lambda: dialogs.active_command is None, timeout=3000)
    qtbot.waitUntil(lambda: body_pixels(window, canvas) > 1500, timeout=5000)  # the edit is back on the screen
    assert [f.name for f in session.document.features] == ["Box1"] and session.title == "Untitled*"
    assert copy.is_file()  # until the design is saved (decision 296)
    said = window.statusBar().currentMessage()
    assert said.startswith("Untitled as it was at ") and "Save makes it the design" in said

    target = tmp_path / "designs" / "bracket.jjcad"
    target.parent.mkdir()
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(lambda *a: (str(target), "")))
    QTest.keyClick(window, Qt.Key.Key_S, Qt.KeyboardModifier.ControlModifier)
    qtbot.waitUntil(lambda: not session.dirty, timeout=5000)
    assert [f.name for f in fileformat.load(target).features] == ["Box1"]
    assert not copy.exists() and recovery.copies() == [] and [p.name for p in target.parent.iterdir()] == ["bracket.jjcad"]


# -- the timer ----------------------------------------------------------------------------------------------------------
def test_the_timer_copies_unsaved_changes_and_writes_nothing_while_the_design_is_unchanged(timer, session, qtbot):
    assert not timer.timer.isActive()  # nothing unsaved: it does not run
    add_box(session)
    qtbot.waitUntil(lambda: session.recovery.file is not None, timeout=3000)
    copy = session.recovery.file
    written = copy.stat().st_mtime_ns
    looks: list[int] = []
    timer.timer.timeout.connect(lambda: looks.append(1))
    qtbot.waitUntil(lambda: len(looks) >= 12, timeout=5000)  # each past the interval
    assert copy.stat().st_mtime_ns == written
    add_box(session, "Box2", (15, 15, 15))
    qtbot.waitUntil(lambda: copy.stat().st_mtime_ns != written, timeout=3000)
    assert [f.name for f in fileformat.load(copy).features] == ["Box1", "Box2"]


def test_the_timer_keeps_its_interval_and_reads_the_preference_as_it_is(timer, session, qtbot):
    timer.minute_s = 60.0
    assert timer.interval_s == 300.0
    session.preferences.set("recovery_minutes", 10)
    assert timer.interval_s == 600.0
    add_box(session)
    QTest.qWait(200)
    assert timer.timer.isActive() and session.recovery.file is None  # ten minutes have not passed
    timer.minute_s = 0.01
    qtbot.waitUntil(lambda: session.recovery.file is not None, timeout=3000)


def test_the_timer_waits_while_a_dialog_of_the_design_is_open_and_not_for_the_shortcut_list(timer, window, session, qtbot):
    dialogs = window.region("command_dialogs")
    QTest.keyClick(window, Qt.Key.Key_S)  # the command search, by its key
    search = window.findChild(type(window.show_command_search()))
    QTest.keyClicks(QApplication.focusWidget(), "Change Active Units")
    QTest.keyClick(QApplication.focusWidget(), Qt.Key.Key_Return)
    qtbot.waitUntil(lambda: dialogs.active_command == "document.units", timeout=3000)
    assert search is not None
    add_box(session)
    looks: list[int] = []
    timer.timer.timeout.connect(lambda: looks.append(1))
    qtbot.waitUntil(lambda: len(looks) >= 12, timeout=5000)
    assert session.recovery.file is None  # it waits
    QTest.keyClick(dialogs.active_widget, Qt.Key.Key_Escape)
    qtbot.waitUntil(lambda: session.recovery.file is not None, timeout=3000)  # and is written once the dialog is gone

    QTest.keyClick(window, Qt.Key.Key_Slash, Qt.KeyboardModifier.ControlModifier)
    qtbot.waitUntil(lambda: dialogs.active_command == "help.shortcuts", timeout=3000)
    add_box(session, "Box2", (15, 15, 15))
    copy = session.recovery.file
    qtbot.waitUntil(lambda: len(fileformat.load(copy).features) == 2, timeout=3000)


def test_a_held_mouse_button_and_an_open_box_are_waited_for(timer, window, canvas, session, qtbot):
    QTest.mousePress(canvas, LEFT, Qt.KeyboardModifier.NoModifier, QPoint(8, 8))
    add_box(session)
    QTest.qWait(400)
    assert session.recovery.file is None
    QTest.mouseRelease(canvas, LEFT, Qt.KeyboardModifier.NoModifier, QPoint(8, 8))
    qtbot.waitUntil(lambda: session.recovery.file is not None, timeout=3000)
    copy = session.recovery.file
    timer.minute_s = 60.0
    add_box(session, "Box2", (15, 15, 15))
    held: list = []

    def while_the_box_is_open(tries: int = 0) -> None:
        box = QApplication.activeModalWidget()
        if not isinstance(box, QMessageBox):
            if tries < 200:
                QTimer.singleShot(25, lambda: while_the_box_is_open(tries + 1))
            return
        timer.minute_s = 0.01  # the interval has passed from here on
        QTest.qWait(400)
        held.append(len(fileformat.load(copy).features))
        qtbot.mouseClick(box.button(QMessageBox.StandardButton.Cancel), LEFT)

    QTimer.singleShot(0, while_the_box_is_open)
    QTest.keyClick(window, Qt.Key.Key_N, Qt.KeyboardModifier.ControlModifier)  # the unsaved-changes question
    assert held == [1]
    qtbot.waitUntil(lambda: len(fileformat.load(copy).features) == 2, timeout=3000)


def test_an_open_transaction_is_waited_for(timer, session, qtbot):
    add_box(session)
    qtbot.waitUntil(lambda: session.recovery.file is not None, timeout=3000)
    copy = session.recovery.file
    with session.transaction("Two boxes"):
        add_box(session, "Box2", (15, 15, 15))  # half of the step: the timer runs, its interval passed
        QTest.qWait(400)
        assert len(fileformat.load(copy).features) == 1
        add_box(session, "Box3", (5, 5, 5))
    qtbot.waitUntil(lambda: len(fileformat.load(copy).features) == 3, timeout=3000)


def test_a_copy_that_cannot_be_written_is_said_on_the_status_bar_and_tried_again_soon(timer, window, session, qtbot, monkeypatch):
    timer.minute_s = 60.0
    monkeypatch.setattr(recovery, "RETRY_S", 0.2)
    tries: list[int] = []

    def full(*_args):
        tries.append(1)
        raise OSError(28, "No space left on device")

    with monkeypatch.context() as fault:
        fault.setattr(fileformat, "write_copy", full)
        add_box(session)
        timer.schedule.since -= 301.0  # the five minutes have passed
        bar = window.statusBar()
        qtbot.waitUntil(lambda: bar.currentMessage() == "The recovery copy could not be written: No space left on device.", timeout=3000)
        assert ink(window, bar) > 300  # drawn on the bar
        qtbot.waitUntil(lambda: len(tries) >= 2, timeout=3000)  # not five minutes later
    qtbot.waitUntil(lambda: session.recovery.file is not None, timeout=3000)


def test_a_save_that_could_not_keep_the_previous_version_says_so_on_the_status_bar(window, canvas, session, qtbot, tmp_path, monkeypatch):
    add_box(session)
    session.save(tmp_path / "bracket.jjcad")
    add_box(session, "Box2", (15, 15, 15))

    def full():
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(logging_setup, "backup_dir", full)
    QTest.keyClick(window, Qt.Key.Key_S, Qt.KeyboardModifier.ControlModifier)
    bar = window.statusBar()
    words = "Saved bracket.jjcad; its previous version could not be kept (No space left on device)"
    qtbot.waitUntil(lambda: bar.currentMessage() == words, timeout=3000)
    assert ink(window, bar) > 300 and not session.dirty


# -- what becomes of a copy ---------------------------------------------------------------------------------------------
def test_dont_save_takes_the_designs_own_copy_and_a_crashs_copy_survives_the_close(timer, window, session, qtbot):
    crashed = left_copy(session)
    add_box(session)
    qtbot.waitUntil(lambda: session.recovery.file is not None, timeout=3000)
    own = session.recovery.file
    seen: list = []
    answer(qtbot, "unsaved_changes", "unsaved_changes_cancel", seen)
    assert not window.close() and own.exists()  # Cancel: the design stays, and its copy
    answer(qtbot, "unsaved_changes", "unsaved_changes_dont_save", seen)
    assert window.close() and len(seen) == 2
    assert not own.exists() and [c.file for c in recovery.copies()] == [crashed.file]
    assert sorted(p.name for p in logging_setup.recovery_dir().iterdir()) == [crashed.file.name]  # the lock went with the window
    discard_changes(window)


def test_a_close_whose_question_failed_keeps_the_copy(timer, window, session, qtbot, monkeypatch):
    add_box(session)
    qtbot.waitUntil(lambda: session.recovery.file is not None, timeout=3000)
    own = session.recovery.file

    def broken(_session):
        raise RuntimeError("no question could be asked")

    real = session.registry.close_checks()
    monkeypatch.setattr(session.registry, "close_checks", lambda: [dataclasses.replace(spec, callback=broken) for spec in real])
    assert window.close() and own.exists() and [c.file for c in recovery.copies()] == [own]
    discard_changes(window)


def test_a_close_with_no_question_to_ask_keeps_the_copy(timer, window, session, qtbot, monkeypatch):
    add_box(session)
    qtbot.waitUntil(lambda: session.recovery.file is not None, timeout=3000)
    own = session.recovery.file
    monkeypatch.setattr(session.registry, "close_checks", lambda: [])  # a JJ CAD whose shell did not load
    assert window.close() and own.exists()
    discard_changes(window)


def test_delete_asks_first_and_then_the_list_says_there_is_none(timer, window, session, qtbot):
    copy = left_copy(session, "C:/parts/bracket.jjcad")
    _click_dropdown_entry(qtbot, _save_button(window), "file.recover")  # the arrow beside Save, by real clicks
    dialogs, dialog = listed(window, qtbot)
    assert dialog.tree.topLevelItem(0).text(0) == "bracket.jjcad" and dialog.place.text() == "C:/parts/bracket.jjcad"
    seen: list = []
    answer(qtbot, "confirm_command", "confirm_command_cancel", seen)
    qtbot.mouseClick(dialog.delete_button, LEFT)
    assert seen[0]["more"].startswith("The recovery copy of bracket.jjcad of ") and seen[0]["drawn"] and copy.file.exists()
    before = ink(window, dialog.tree.viewport())
    answer(qtbot, "confirm_command", "confirm_command_go", seen)
    qtbot.mouseClick(dialog.delete_button, LEFT)
    qtbot.waitUntil(lambda: not copy.file.exists(), timeout=3000)
    assert dialog.tree.topLevelItemCount() == 0 and dialog.caption.text() == "There are no recovery copies."
    assert ink(window, dialog.tree.viewport()) < before / 4 and ink(window, dialog.caption) > 20  # on the screen too
    assert not dialog.open_button.isEnabled() and not dialog.delete_button.isEnabled()
    qtbot.mouseClick(dialog.close_button, LEFT)
    qtbot.waitUntil(lambda: dialogs.active_command is None, timeout=3000)


def test_open_with_unsaved_changes_asks_and_cancel_leaves_the_design_and_the_list(timer, window, canvas, session, qtbot):
    older = left_copy(session, "C:/parts/older.jjcad", 41.0)
    newer = left_copy(session, "C:/parts/newer.jjcad", 42.0)
    os.utime(older.file, (os.path.getmtime(newer.file) - 60,) * 2)
    add_box(session, size=(10, 10, 10))
    _click_dropdown_entry(qtbot, _save_button(window), "file.recover")
    dialogs, dialog = listed(window, qtbot)
    assert [dialog.tree.topLevelItem(i).text(0) for i in range(2)] == ["newer.jjcad", "older.jjcad"]
    assert accent(row_rect(window, dialog.tree, 1)) < 1000 < accent(row_rect(window, dialog.tree, 0))  # the first is selected
    qtbot.mouseClick(dialog.tree.viewport(), LEFT, pos=dialog.tree.visualItemRect(dialog.tree.topLevelItem(1)).center())
    assert dialog.place.text() == "C:/parts/older.jjcad"
    qtbot.waitUntil(lambda: accent(row_rect(window, dialog.tree, 1)) > 1000, timeout=1000)  # the clicked row is lit
    seen: list = []
    answer(qtbot, "unsaved_changes", "unsaved_changes_cancel", seen)
    qtbot.mouseClick(dialog.open_button, LEFT)
    assert len(seen) == 1 and dialogs.active_widget is dialog and [f.params["length"] for f in session.document.features] == [10.0]
    answer(qtbot, "unsaved_changes", "unsaved_changes_dont_save", seen)
    qtbot.mouseClick(dialog.open_button, LEFT)
    qtbot.waitUntil(lambda: dialogs.active_command is None, timeout=3000)
    assert [f.params["length"] for f in session.document.features] == [41.0] and session.title == "older.jjcad*"
    assert {c.file for c in recovery.copies()} == {older.file, newer.file}
