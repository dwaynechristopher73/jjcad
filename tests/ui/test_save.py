"""Saving from the interface: the Save button with its dropdown (Save, Save
As), the status bar feedback, failure messages, and a thumbnail that has
no selection highlight while the screen keeps it.

Real clicks on the button, its arrow and the menu entries; the native file
dialog alone is stubbed (it cannot be driven by test input). The dropdown's
menu runs a nested event loop while open, so the click on its entry is
scheduled with a timer before the arrow is pressed."""

from __future__ import annotations

import shutil

import pytest
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QFileDialog

from jjcad.core import fileformat, thumbnail
from jjcad.plugins.shell import file_commands
from tests.ui.conftest import add_box, logical_point, move_mouse, png_to_image
from tests.ui.test_selection import TOP, _is_blue, _is_grey, _park_cursor, _pixel, _screen


def _save_button(window):
    return window.region("app_bar").panels.button("file.save")


def _click_dropdown_entry(qtbot, button, command_id) -> None:
    """Press the arrow beside the button and click ``command_id`` in the menu."""
    menu = button.menu()
    action = button.action(command_id)
    assert menu is not None and action is not None
    clicked = []

    def click_entry() -> None:
        if not menu.isVisible():
            QTimer.singleShot(50, click_entry)
            return
        qtbot.mouseClick(menu, Qt.MouseButton.LeftButton, pos=menu.actionGeometry(action).center())
        clicked.append(command_id)

    QTimer.singleShot(150, click_entry)
    arrow = button.arrow_rect()
    assert arrow.width() > 6 and arrow.right() <= button.width()
    qtbot.mouseClick(button, Qt.MouseButton.LeftButton, pos=arrow.center())
    qtbot.waitUntil(lambda: clicked == [command_id] and not menu.isVisible(), timeout=5000)


def _stub_save_dialog(monkeypatch, answer: str):
    calls = []

    def fake(*args):
        calls.append(args)
        return answer, file_commands.FILTER

    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(fake))
    return calls


def test_save_button_has_a_dropdown_with_save_and_save_as(window):
    button = _save_button(window)
    assert button is not None and button.menu() is not None
    assert [a.objectName() for a in button.menu().actions()] == ["action:file.save", "action:file.save_as", "action:file.recover"]  # item E13
    assert button.arrow_rect().width() > 6


def test_dropdown_save_as_switches_the_document_to_the_new_file(canvas, window, session, qtbot, tmp_path, monkeypatch):
    add_box(session)
    first = tmp_path / "first.jjcad"
    session.document.path = str(first)
    qtbot.mouseClick(_save_button(window), Qt.MouseButton.LeftButton)
    assert first.is_file()
    first_bytes = first.read_bytes()

    second = tmp_path / "second.jjcad"
    calls = _stub_save_dialog(monkeypatch, str(second))
    _click_dropdown_entry(qtbot, _save_button(window), "file.save_as")
    assert len(calls) == 1
    assert second.is_file()
    assert session.document.path == str(second)
    assert window.region("app_bar").title.text() == "second.jjcad"
    assert window.windowTitle().startswith("second.jjcad - ")
    assert window.statusBar().currentMessage() == "Saved second.jjcad"

    # the next plain Save writes to the new file and leaves the first alone
    add_box(session, name="Box2", size=(5, 5, 5))
    qtbot.mouseClick(_save_button(window), Qt.MouseButton.LeftButton)
    assert len(calls) == 1  # no dialog this time
    assert first.read_bytes() == first_bytes
    reloaded = fileformat.load(second)
    assert [f.name for f in reloaded.features] == ["Box1", "Box2"]
    assert not session.dirty


def test_dropdown_save_entry_saves_in_place(canvas, window, session, qtbot, tmp_path, monkeypatch):
    add_box(session)
    path = tmp_path / "part.jjcad"
    session.document.path = str(path)
    calls = _stub_save_dialog(monkeypatch, "")
    _click_dropdown_entry(qtbot, _save_button(window), "file.save")
    assert path.is_file() and calls == []


def test_save_on_a_never_saved_document_opens_save_as(canvas, window, session, qtbot, tmp_path, monkeypatch):
    add_box(session)
    assert session.document.path is None
    target = tmp_path / "new.jjcad"
    calls = _stub_save_dialog(monkeypatch, str(target))
    qtbot.mouseClick(_save_button(window), Qt.MouseButton.LeftButton)
    assert len(calls) == 1 and calls[0][1] == "Save project as"
    assert target.is_file() and session.document.path == str(target)
    # cancelling the dialog saves nothing and changes nothing
    session.document.path = None
    _stub_save_dialog(monkeypatch, "")
    qtbot.mouseClick(_save_button(window), Qt.MouseButton.LeftButton)
    assert session.document.path is None


def test_save_shows_a_status_message_that_times_out(canvas, window, session, qtbot, tmp_path):
    add_box(session)
    session.document.path = str(tmp_path / "part.jjcad")
    qtbot.mouseClick(_save_button(window), Qt.MouseButton.LeftButton)
    assert window.statusBar().currentMessage() == "Saved part.jjcad"
    qtbot.waitUntil(lambda: window.statusBar().currentMessage() == "", timeout=file_commands.SAVED_MESSAGE_MS + 3000)


def test_failed_save_shows_a_plain_english_message(canvas, window, session, qtbot, tmp_path, monkeypatch):
    add_box(session)
    missing_folder = tmp_path / "no-such-folder" / "part.jjcad"
    missing_folder.parent.mkdir()
    assert session.execute("file.save_as", {"path": str(missing_folder)}).ok  # the design's file, typed (item E5f)
    shutil.rmtree(missing_folder.parent)  # then its folder goes
    add_box(session, name="Box2")  # a change to save
    shown: list[tuple[str, str]] = []
    monkeypatch.setattr(file_commands.QMessageBox, "warning", lambda _parent, title, text, *rest: shown.append((title, text)))
    qtbot.mouseClick(_save_button(window), Qt.MouseButton.LeftButton)
    assert shown == [("Save failed", "Could not save part.jjcad.\n\nThe folder does not exist.")]
    assert not missing_folder.exists() and session.dirty
    assert not window.statusBar().currentMessage().startswith("Saved")


def test_save_failure_texts():
    assert "read-only" in file_commands.save_failure_text("a.jjcad", PermissionError(13, "denied"))
    assert "folder does not exist" in file_commands.save_failure_text("a.jjcad", FileNotFoundError(2, "missing"))
    assert "disk is full" in file_commands.save_failure_text("a.jjcad", OSError(28, "No space left on device"))
    assert file_commands.save_failure_text("x/a.jjcad", ValueError("bad")).startswith("Could not save a.jjcad.")


def test_thumbnail_has_no_selection_highlight_and_the_screen_keeps_it(canvas, window, session, qtbot, qapp, tmp_path):
    add_box(session)
    session.run("view.iso")
    path = tmp_path / "selected.jjcad"
    session.document.path = str(path)
    # select the top face with a real click and leave the cursor hovering it
    top_point = logical_point(canvas, *canvas.scene.project(*TOP))
    qtbot.mouseClick(canvas, Qt.MouseButton.LeftButton, pos=top_point)
    assert session.selection == ["F:Box1:top"]
    move_mouse(canvas, top_point)
    qapp.processEvents()
    camera_before = (*canvas.scene.camera_eye(), *canvas.scene.camera_direction(), canvas.scene.camera_scale())
    frame_before = canvas.grabFramebuffer().convertToFormat(QImage.Format.Format_RGB888)
    assert _is_blue(_pixel(canvas, _screen(canvas), TOP))  # highlighted on screen

    qtbot.mouseClick(_save_button(window), Qt.MouseButton.LeftButton)
    qapp.processEvents()

    image = png_to_image(fileformat.read_thumbnail(path))
    assert not thumbnail.is_placeholder(fileformat.read_thumbnail(path))
    blues = [(x, y) for x in range(image.width()) for y in range(image.height()) if _is_blue(image.pixelColor(x, y).getRgb()[:3])]
    assert blues == [], f"{len(blues)} selection-blue pixels in the thumbnail, first {blues[:3]}"
    # the screen is as it was: selection, hover, camera and pixels
    assert session.selection == ["F:Box1:top"] and canvas.scene.selected_ids() == ["F:Box1:top"]
    assert canvas.hovered == "F:Box1:top"
    assert (*canvas.scene.camera_eye(), *canvas.scene.camera_direction(), canvas.scene.camera_scale()) == pytest.approx(camera_before, abs=1e-9)
    frame_after = canvas.grabFramebuffer().convertToFormat(QImage.Format.Format_RGB888)
    assert frame_after == frame_before
    assert _is_blue(_pixel(canvas, _screen(canvas), TOP))
    _park_cursor(canvas)
    assert _is_blue(_pixel(canvas, _screen(canvas), TOP))  # selected, not just hovered
    session.run("select.clear")
    _park_cursor(canvas)
    assert _is_grey(_pixel(canvas, _screen(canvas), TOP))


def test_hovered_unselected_face_keeps_its_hover_highlight_through_a_save(canvas, window, session, qtbot, qapp, tmp_path):
    add_box(session)
    session.run("view.iso")
    session.document.path = str(tmp_path / "hover.jjcad")
    move_mouse(canvas, logical_point(canvas, *canvas.scene.project(*TOP)))
    qapp.processEvents()
    assert canvas.hovered == "F:Box1:top" and session.selection == []
    before = canvas.grabFramebuffer().convertToFormat(QImage.Format.Format_RGB888)
    qtbot.mouseClick(_save_button(window), Qt.MouseButton.LeftButton)
    qapp.processEvents()
    assert canvas.grabFramebuffer().convertToFormat(QImage.Format.Format_RGB888) == before
    image = png_to_image(fileformat.read_thumbnail(tmp_path / "hover.jjcad"))
    assert not any(_is_blue(image.pixelColor(x, y).getRgb()[:3]) for x in range(0, 256, 2) for y in range(0, 256, 2))
