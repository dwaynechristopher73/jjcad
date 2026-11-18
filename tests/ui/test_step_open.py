"""Opening a STEP file from the app: the bodies show in the canvas with
pickable faces, the browser lists them, the title says view only, Save is
disabled, and the window keeps responding while the worker reads the file.

The Open button's native file dialog cannot be driven by test input, so
``file.open`` is run with the path (the same command the button runs after
the dialog returns), and the dialog function is stubbed once to prove the
button reaches it with the combined filter.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import shutil

from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QFileDialog, QLabel, QToolButton

from jjcad.plugins.shell import file_commands
from tests.ui.conftest import logical_point, move_mouse

DATA = Path(__file__).resolve().parents[1] / "data"
INCH_BOX = DATA / "inch_box.step"
INCH = 25.4


def _wait_import(session, qtbot):
    qtbot.waitUntil(lambda: not file_commands.import_running(session), timeout=60000)


def test_open_step_shows_bodies_view_only(canvas, window, session, qtbot):
    session.run("file.open", str(INCH_BOX))
    assert file_commands.import_running(session)
    _wait_import(session, qtbot)
    doc = session.document
    assert doc.view_only and list(doc.bodies) == ["Body1"]
    assert canvas.scene.body_count() == 1
    assert window.windowTitle().startswith("inch_box.step (view only)")
    app_bar = window.region("app_bar")
    assert app_bar.title.text() == "inch_box.step (view only)"
    save = app_bar.panels.button("file.save")
    assert not save.isEnabled()
    assert not save.action("file.save").isEnabled() and not save.action("file.save_as").isEnabled()
    assert [i.text(0) for i in window.region("browser").body_items()] == ["Body1"]
    message = window.statusBar().currentMessage()
    assert message.startswith("inch_box.step: 1 body in") and message.endswith("(view only)")
    # the body is 1 x 2 x 0.5 inch in mm, fitted: hover its top face and select it
    session.run("view.top")
    centre = QPoint(canvas.width() // 2, (canvas.height() - canvas.reserved_bottom) // 2)
    move_mouse(canvas, centre)
    assert canvas.hovered is not None and canvas.hovered.startswith("F:inch_box:f")
    qtbot.mouseClick(canvas, Qt.MouseButton.LeftButton, pos=centre)
    assert session.selection == [canvas.hovered]
    # at the true size: the top face spans 25.4 x 50.8 mm
    corners = [canvas.scene.project(x, y, 0.5 * INCH) for x in (0, INCH) for y in (0, 2 * INCH)]
    xs = sorted(c[0] for c in corners)
    ys = sorted(c[1] for c in corners)
    assert (ys[-1] - ys[0]) / (xs[-1] - xs[0]) == pytest.approx(2.0, abs=0.05)
    # new document leaves view-only mode and re-enables Save
    session.run("file.new")
    assert save.isEnabled() and save.action("file.save_as").isEnabled() and not session.document.view_only


def test_window_responds_while_the_worker_reads(canvas, window, session, qtbot, monkeypatch):
    monkeypatch.setenv("JJCAD_STEP_WORKER_FAULT", "slow")
    monkeypatch.setenv("JJCAD_STEP_WORKER_SLOW_S", "4")
    session.run("file.open", str(INCH_BOX))
    assert file_commands.import_running(session)
    assert window.statusBar().currentMessage() == "Reading inch_box.step..."
    navbar = window.region("navbar")
    # real clicks and a wheel while the import runs
    qtbot.mouseClick(navbar.buttons["view.orbit"], Qt.MouseButton.LeftButton)
    assert canvas.mode == "orbit" and file_commands.import_running(session)
    qtbot.mouseClick(navbar.buttons["view.orbit"], Qt.MouseButton.LeftButton)
    assert canvas.mode is None
    before = canvas.scene.camera_direction()
    session.run("view.front")
    assert canvas.scene.camera_direction() != pytest.approx(before)
    assert file_commands.import_running(session)  # still reading, still responsive
    _wait_import(session, qtbot)
    assert session.document.view_only and canvas.scene.body_count() == 1


def test_bad_step_file_shows_a_message_and_keeps_the_document(canvas, window, session, qtbot, tmp_path, monkeypatch):
    from tests.ui.conftest import add_box, discard_changes

    add_box(session)
    bad = tmp_path / "bad.step"
    bad.write_text("not a step file at all\n")
    shown: list[str] = []
    monkeypatch.setattr(file_commands.QMessageBox, "warning", lambda *args: shown.append(args[2]))
    discard_changes(window)  # nothing to ask about: the changed mark cleared by hand, said to the replay check
    session.run("file.open", str(bad))
    _wait_import(session, qtbot)
    assert shown and "bad.step" in shown[0]
    assert "IFSelect" not in shown[0] and "status" not in shown[0], shown[0]  # plain English only
    assert not session.document.view_only and canvas.scene.body_count() == 1
    assert window.statusBar().currentMessage() == ""


def test_worker_crash_leaves_the_app_running(canvas, window, session, qtbot, monkeypatch):
    monkeypatch.setenv("JJCAD_STEP_WORKER_FAULT", "crash")
    shown: list[str] = []
    monkeypatch.setattr(file_commands.QMessageBox, "warning", lambda *args: shown.append(args[2]))
    session.run("file.open", str(INCH_BOX))
    _wait_import(session, qtbot)
    assert shown and "reader crashed" in shown[0]
    assert window.isVisible() and canvas.scene.is_attached


def test_cancel_button_stops_a_long_read(canvas, window, session, qtbot, monkeypatch):
    """A Cancel button sits in the status bar while a file is read; a real
    click on it kills the worker, keeps the document and says so."""
    from tests.ui.conftest import add_box

    add_box(session)
    session.dirty = False
    monkeypatch.setenv("JJCAD_STEP_WORKER_FAULT", "hang")  # a read that would never end
    shown: list[str] = []
    monkeypatch.setattr(file_commands.QMessageBox, "warning", lambda *args: shown.append(args[2]))
    session.run("file.open", str(INCH_BOX))
    job = file_commands._jobs[id(session)][0]
    button = window.findChild(QToolButton, "status_button:import_cancel")
    assert button is not None and button.isVisible() and button.text() == "Cancel"
    assert window.statusBar().currentMessage() == "Reading inch_box.step..."
    qtbot.waitUntil(lambda: job.process is not None, timeout=20000)
    qtbot.mouseClick(button, Qt.MouseButton.LeftButton)
    _wait_import(session, qtbot)
    assert job.cancelled and job.process.poll() is not None  # the worker is gone
    assert window.statusBar().currentMessage() == "Import of inch_box.step cancelled"
    assert window.findChild(QToolButton, "status_button:import_cancel") is None
    assert shown == []  # no error box for a cancel
    assert not session.document.view_only and canvas.scene.body_count() == 1  # the document is untouched
    # a normal read still works afterwards
    monkeypatch.delenv("JJCAD_STEP_WORKER_FAULT")
    session.run("file.open", str(INCH_BOX))
    _wait_import(session, qtbot)
    assert session.document.view_only and canvas.scene.body_count() == 1


def test_capital_step_extension_opens_like_lowercase(canvas, window, session, qtbot, tmp_path):
    """Chunk 4 carried-over item d: BOX.STEP and box.STP open the same way as .step."""
    from jjcad.ui.app import open_path

    upper = tmp_path / "BOX.STEP"
    shutil.copy(INCH_BOX, upper)
    session.run("file.open", str(upper))
    _wait_import(session, qtbot)
    assert session.document.view_only and canvas.scene.body_count() == 1
    assert window.windowTitle().startswith("BOX.STEP (view only)")
    stp = tmp_path / "box.STP"
    shutil.copy(INCH_BOX, stp)
    session.run("file.new")
    open_path(session, str(stp))  # the launch path: python -m jjcad box.STP
    assert session.document.view_only and session.document.source == str(stp)
    assert "*.STEP" in file_commands.OPEN_FILTER and "*.STP" in file_commands.OPEN_FILTER


def test_open_button_uses_the_combined_filter(window, session, qtbot, monkeypatch):
    calls: list[tuple] = []

    def fake_dialog(*args):
        calls.append(args)
        return "", ""

    monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(fake_dialog))
    qtbot.mouseClick(window.region("app_bar").panels.button("file.open"), Qt.MouseButton.LeftButton)
    assert len(calls) == 1
    assert "*.step" in calls[0][3] and "*.jjcad" in calls[0][3]
