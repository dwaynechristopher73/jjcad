"""No sketch command shows a dialog for a missing selection (Dwayne's chunk
2 check, finding 3): the refusal goes the Phase 1 way, a 4 s status bar
message from the command's ``enabled`` check. X with nothing selected
flips the Linetype for new geometry instead of refusing (a Confirm row).
Real key presses; the palette and the drawn line are judged on screen."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox

from tests.ui.sketch.conftest import at, draw_lines, editor, grab_canvas, is_sketch_blue, key, move_to, pixel, settle, start_sketch_on_xy


def open_dialogs() -> list[QMessageBox]:
    return [w for w in QApplication.topLevelWidgets() if isinstance(w, QMessageBox) and w.isVisible()]


def test_x_with_nothing_selected_flips_the_linetype_and_shows_no_dialog(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    qtbot.waitUntil(lambda: window.dock_visible("sketch_palette"))
    ed = editor(session)
    assert ed.selection == [] and ed.linetype == "normal"
    key(qtbot, window, Qt.Key.Key_X)
    settle(qtbot, canvas)
    assert open_dialogs() == [], "no Command failed dialog"
    assert ed.linetype == "construction"
    assert window.statusBar().currentMessage() == "New geometry will be construction; select geometry first to convert it"
    palette = window.region("sketch_palette")
    assert palette.linetype.currentData() == "construction"  # the palette followed
    draw_lines(qtbot, canvas, session, [(-50, -10), (-20, -10)], window=window)
    move_to(canvas, at(canvas, session, 60, 35))
    settle(qtbot, canvas)
    ed = editor(session)
    assert ed.sketch.entities["L1"].linetype == "construction"
    image, ratio = grab_canvas(window, canvas)
    bare = sum(1 for i in range(1, 24) if is_sketch_blue(pixel(image, ratio, at(canvas, session, -50 + 30 * i / 24, -10)))) / 23
    assert 0.1 <= bare <= 0.85, bare  # dashed on screen
    key(qtbot, window, Qt.Key.Key_X)
    settle(qtbot, canvas)
    assert ed.linetype == "normal" and palette.linetype.currentData() == "normal" and open_dialogs() == []


def test_missing_selection_refusals_reach_the_status_bar_not_a_dialog(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-50, -10), (-20, -10)], window=window)
    ed = editor(session)
    assert ed.selection == []
    # Delete Coincident with nothing selected, through the key path the marking menu and search use
    session_invoke = window.shortcuts
    from jjcad.api.ui import run_safely

    run_safely(session, "sketch.delete_coincident", window)
    QApplication.processEvents()
    assert open_dialogs() == []
    assert window.statusBar().currentMessage() == "Select one chain joint (a point joined to another) to delete its coincident"
    run_safely(session, "sketch.edit", window)
    QApplication.processEvents()
    assert open_dialogs() == []
    assert window.statusBar().currentMessage() == "Select one sketch in the Browser to edit it"
    key(qtbot, window, Qt.Key.Key_Delete)  # Del with nothing selected: Phase 1's own reason
    QApplication.processEvents()
    assert open_dialogs() == [] and window.statusBar().currentMessage() == "Select a sketch line, arc, circle or point to delete"
    assert session_invoke is not None
