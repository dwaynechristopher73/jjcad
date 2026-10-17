"""The unsaved-changes prompt driven by a real sketch edit (chunk 1): a line
drawn by clicks dirties the document, so Ctrl+N asks "Save changes to ...?"
and each of the three buttons is clicked for real inside the modal box
(the sketch-driven variant of the Phase 1 test; carried over from the
chunk 4 hands-on list)."""

from __future__ import annotations

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox

from jjcad.core.fileformat import load
from tests.ui.sketch.conftest import CTRL, draw_lines, editor, key, start_sketch_on_xy
from tests.ui.test_unsaved import _click_in_prompt


@pytest.mark.parametrize("button", [QMessageBox.StandardButton.Save, QMessageBox.StandardButton.Discard, QMessageBox.StandardButton.Cancel])
def test_a_drawn_line_raises_the_prompt_on_ctrl_n(window, canvas, session, qtbot, tmp_path, button):
    path = tmp_path / "work.jjcad"
    session.run("file.save", str(path))
    assert not session.dirty
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-40, -10), (-10, 5)], window=window)
    assert session.dirty and session.title == "work.jjcad*" and list(editor(session).sketch.entities) == ["L1"]
    seen: list = []
    _click_in_prompt(qtbot, button, seen)
    key(qtbot, window, Qt.Key.Key_N, CTRL)
    assert seen == [("Save changes to work.jjcad?", "Don't Save")]
    if button == QMessageBox.StandardButton.Cancel:
        assert session.dirty and session.mode == "sketch" and [f.name for f in session.document.features][-1] == "Sketch1"
        assert [f.type_name for f in load(path).features] == ["Box", "Fillet"]  # nothing written
    else:
        assert session.document.features == [] and session.mode == "" and session.active_sketch is None
        saved = load(path).features
        if button == QMessageBox.StandardButton.Save:
            assert [f.name for f in saved] == ["Box1", "Fillet1", "Sketch1"] and len(saved[2].params["entities"]) == 1
        else:
            assert [f.name for f in saved] == ["Box1", "Fillet1"]
