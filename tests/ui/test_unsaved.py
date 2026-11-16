"""The unsaved-changes prompt (chunk 4, addition A).

Ctrl+N, Ctrl+O and closing the window are one key press away, so a dirty
document asks "Save changes to name.jjcad?" with Save, Don't Save and
Cancel. Each button is clicked for real inside the modal box (a timer finds
the box while it runs its own event loop). Save on a document that has a
file writes it; Don't Save goes ahead without writing; Cancel keeps the
document and, for the window, keeps it open. The Open file dialog is native
and is stubbed; the prompt itself is not.
"""

from __future__ import annotations

import pytest
from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from jjcad.core.fileformat import load
from tests.ui.conftest import add_box

CTRL = Qt.KeyboardModifier.ControlModifier


def _click_in_prompt(qtbot, button: QMessageBox.StandardButton, seen: list) -> None:
    """Schedule a real click on ``button`` of the unsaved-changes box once it is up."""

    def attempt(tries: int = 0) -> None:
        box = QApplication.activeModalWidget()
        if not isinstance(box, QMessageBox) or box.objectName() != "unsaved_changes":
            if tries < 200:
                QTimer.singleShot(25, lambda: attempt(tries + 1))
            return
        seen.append((box.text(), box.button(QMessageBox.StandardButton.Discard).text()))
        qtbot.mouseClick(box.button(button), Qt.MouseButton.LeftButton)

    QTimer.singleShot(0, attempt)


def _dirty_document(session, tmp_path):
    session.run("file.save", str(tmp_path / "work.jjcad"))
    add_box(session)
    assert session.dirty and session.title == "work.jjcad*"
    return tmp_path / "work.jjcad"


@pytest.mark.parametrize("button", [QMessageBox.StandardButton.Save, QMessageBox.StandardButton.Discard, QMessageBox.StandardButton.Cancel])
def test_new_document_prompt_buttons(window, session, qtbot, tmp_path, button):
    path = _dirty_document(session, tmp_path)
    seen: list = []
    _click_in_prompt(qtbot, button, seen)
    QTest.keyClick(window, Qt.Key.Key_N, CTRL)
    assert seen == [("Save changes to work.jjcad?", "Don't Save")]
    if button == QMessageBox.StandardButton.Cancel:
        assert session.dirty and [f.name for f in session.document.features] == ["Box1"]
        assert load(path).features == []  # nothing written
    else:
        assert session.document.features == [] and session.document.path is None  # the new document
        saved = [f.name for f in load(path).features]
        assert saved == (["Box1"] if button == QMessageBox.StandardButton.Save else [])


@pytest.mark.parametrize("button", [QMessageBox.StandardButton.Save, QMessageBox.StandardButton.Discard, QMessageBox.StandardButton.Cancel])
def test_open_prompt_buttons(window, session, qtbot, tmp_path, button, monkeypatch):
    path = _dirty_document(session, tmp_path)
    other = tmp_path / "other.jjcad"
    from jjcad.core.document import Document
    from jjcad.core.fileformat import save

    save(Document(), other)
    monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(lambda *a: (str(other), "")))
    seen: list = []
    _click_in_prompt(qtbot, button, seen)
    QTest.keyClick(window, Qt.Key.Key_O, CTRL)
    assert len(seen) == 1
    if button == QMessageBox.StandardButton.Cancel:
        assert session.dirty and session.document.path == str(path)
        assert load(path).features == []
    else:
        assert session.document.path == str(other) and not session.dirty
        assert [f.name for f in load(path).features] == (["Box1"] if button == QMessageBox.StandardButton.Save else [])


def test_a_design_file_that_cannot_be_opened_is_said_in_a_box_and_the_open_design_stays(window, session, qtbot, tmp_path, monkeypatch):
    """Item E5a's review, major 4: Ctrl+O on a .jjcad that is not there runs the typed Open, whose refusal the window
    says in its box "Cannot open file" with the plain sentence; the design open before stays open, unchanged."""
    from jjcad.plugins.shell import file_commands

    path = tmp_path / "work.jjcad"
    session.run("file.save", str(path))
    monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(lambda *a: (str(tmp_path / "gone.jjcad"), "")))
    shown: list = []
    monkeypatch.setattr(file_commands.QMessageBox, "warning", lambda _parent, title, text, *rest: shown.append((title, text)))
    QTest.keyClick(window, Qt.Key.Key_O, CTRL)
    assert shown == [("Cannot open file", "Could not open gone.jjcad: there is no such file.")]
    assert session.document.path == str(path) and not session.dirty


@pytest.mark.parametrize("button", [QMessageBox.StandardButton.Save, QMessageBox.StandardButton.Discard, QMessageBox.StandardButton.Cancel])
def test_close_window_prompt_buttons(window, session, qtbot, tmp_path, button):
    path = _dirty_document(session, tmp_path)
    seen: list = []
    _click_in_prompt(qtbot, button, seen)
    closed = window.close()
    assert len(seen) == 1
    if button == QMessageBox.StandardButton.Cancel:
        assert not closed and window.isVisible() and session.dirty
        assert load(path).features == []
        assert "canvas" in window.regions  # nothing was torn down
    else:
        assert closed and not window.isVisible()
        assert [f.name for f in load(path).features] == (["Box1"] if button == QMessageBox.StandardButton.Save else [])


def test_clean_document_never_prompts(window, session, qtbot, tmp_path):
    session.run("file.save", str(tmp_path / "clean.jjcad"))
    seen: list = []
    _click_in_prompt(qtbot, QMessageBox.StandardButton.Cancel, seen)
    QTest.keyClick(window, Qt.Key.Key_N, CTRL)
    assert session.document.path is None
    assert window.close() and seen == []


def test_save_as_cancelled_from_the_prompt_keeps_the_document(window, session, qtbot, monkeypatch):
    """A never-saved document: Save in the prompt opens Save As; cancelling
    that keeps the document and the window."""
    add_box(session)
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(lambda *a: ("", "")))
    seen: list = []
    _click_in_prompt(qtbot, QMessageBox.StandardButton.Save, seen)
    assert not window.close()
    assert seen == [("Save changes to Untitled?", "Don't Save")]
    assert window.isVisible() and session.dirty and len(session.document.features) == 1
