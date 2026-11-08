"""Phase 2 chunk 4 item 14: the Parameters table's carry-overs (reference
10.5; plan departure 16).

Real QTest input, judged on screen grabs and the model: a model
parameter's Name cell is edited by real typing (double-click, Ctrl+A,
``side``, Tab to its Expression): the dimension keeps its ID and the
expression ``d1 / 2`` reads ``side / 2`` on screen; a name already used, or
one that is not a valid name, is refused in plain English and the cell
goes back. With a row clicked (no cell being edited), L starts nothing and no
cell editor opens: since chunk 6b item F10 the table is Fusion's Parameters
dialog, which holds the window while it is open (decision 230), so the
window's tool keys wait for it to close (the toolbar's pixels unchanged);
F2 and double-click still open a cell.
"""

from __future__ import annotations

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QLineEdit

from jjcad.plugins.sketch.parameters_panel import EXPR, NAME, ROLE_NAME
from tests.ui.sketch.conftest import CTRL, LEFT, NONE, editor, full_status, settle
from tests.ui.sketch.test_sketch_chunk3_parameters import cell_text, grab_cell, light_pixels, line_sketch, open_cell, panel, replace_cell, toolbar_button
from tests.ui.sketch.test_sketch_chunk3_value_box import focused_key, toolbar_pixels, type_text


def two_dimensions(qtbot, window, canvas, session):
    """d1 = 40 on L1 and d2 = d1 / 2 on a second line; the table open from the Sketch tab."""
    from tests.ui.sketch.conftest import draw_lines

    line_sketch(qtbot, window, canvas, session)
    draw_lines(qtbot, canvas, session, [(-50, 15), (-20, 15)], window=window)
    ed = editor(session)
    ed.add_dimension("distance", ["L2.start", "L2.end"], text_offset=(0.0, 8.0))
    assert ed.set_dimension_expression("d2", "d1 / 2")
    settle(qtbot, canvas)
    qtbot.mouseClick(toolbar_button(window, "sketch", "parameters.change"), LEFT)
    settle(qtbot, canvas)
    return ed


def editing_a_cell() -> bool:
    widget = QApplication.focusWidget()
    return isinstance(widget, QLineEdit) and widget.objectName() == "parameters_cell"


def click_cell(qtbot, window, kind: str, name: str, column: int) -> None:
    """One click on a cell, scrolled into view as the user would: the row is selected, no cell is edited."""
    p = panel(window)
    p.tree.scrollToItem(p.row(kind, name))
    QApplication.instance().processEvents()
    rect = p.cell_rect(kind, name, column)
    assert rect is not None and p.tree.viewport().rect().contains(rect.center()), (rect, p.tree.viewport().rect())
    qtbot.mouseClick(p.tree.viewport(), LEFT, NONE, rect.center())
    QApplication.instance().processEvents()


def test_a_model_parameter_is_renamed_by_typing_and_its_expressions_follow_on_screen(window, canvas, session, qtbot):
    two_dimensions(qtbot, window, canvas, session)
    p = panel(window)
    assert cell_text(window, "model", "d2", EXPR) == "d1 / 2"
    before, _ratio = grab_cell(window, "model", "d2", EXPR, qtbot)
    # the Name cell of d1: double-click, select all, type, Tab on to its Expression
    open_cell(qtbot, window, "model", "d1", NAME)
    focused_key(qtbot, Qt.Key.Key_A, CTRL)
    type_text(qtbot, "side")
    focused_key(qtbot, Qt.Key.Key_Tab)
    qtbot.waitUntil(lambda: p.tree.editing == ("model", "side", EXPR), timeout=2000)
    assert editing_a_cell() and QApplication.focusWidget().text() == "40"
    focused_key(qtbot, Qt.Key.Key_Escape)
    QApplication.instance().processEvents()
    # the ID stays, the name changes, the expression follows
    dims = editor(session).sketch.dimensions
    assert dims["d1"].name == "side" and dims["d1"].parameter_name == "side" and dims["d2"].expr == "side / 2"
    assert [m.name for m in session.document.model_parameters()] == ["side", "d2"]
    assert p.row("model", "d1") is None and cell_text(window, "model", "side", NAME) == "side"
    assert cell_text(window, "model", "d2", EXPR) == "side / 2"
    assert session.undo.labels()[0][-1] == "Rename d1 to side"
    after, _ratio = grab_cell(window, "model", "d2", EXPR, qtbot)
    assert after != before and len(light_pixels(after)) > len(light_pixels(before)), (len(light_pixels(before)), len(light_pixels(after)))  # "side / 2" on screen, wider than "d1 / 2"
    name_cell, _ratio = grab_cell(window, "model", "side", NAME, qtbot)
    assert len(light_pixels(name_cell)) >= 15
    # refused in plain English; the cell goes back
    replace_cell(qtbot, window, "model", "side", NAME, "W")  # a user parameter of the sample part
    assert full_status(window) == "A parameter named W already exists" and cell_text(window, "model", "side", NAME) == "side"
    replace_cell(qtbot, window, "model", "side", NAME, "2x")
    assert full_status(window).startswith("'2x' is not a valid name") and cell_text(window, "model", "side", NAME) == "side"
    assert editor(session).sketch.dimensions["d1"].name == "side" and editor(session).sketch.dimensions["d2"].expr == "side / 2"


def test_a_row_clicked_then_a_tool_letter_starts_nothing_and_f2_still_edits(window, canvas, session, qtbot):
    two_dimensions(qtbot, window, canvas, session)
    p = panel(window)
    click_cell(qtbot, window, "model", "d1", NAME)  # a row clicked: selected, no cell being edited
    assert QApplication.focusWidget() is p.tree and not editing_a_cell() and p.tree.currentItem().data(0, ROLE_NAME) == "d1"
    qtbot.wait(80)
    toolbar_before = toolbar_pixels(window, canvas)
    focused_key(qtbot, Qt.Key.Key_L)
    ed = editor(session)
    assert ed.tool_id == "", ed.tool_id  # L started nothing: the dialog holds the window (decision 230)
    assert not editing_a_cell() and p.tree.editing is None and window.dialog_visible("parameters")
    qtbot.wait(80)
    assert toolbar_pixels(window, canvas) == toolbar_before, "the toolbar changed: a tool letter was taken as a command"
    assert cell_text(window, "model", "d1", NAME) == "d1" and ed.sketch.dimensions["d1"].name == ""  # no letter typed into the cell
    assert session.mode == "sketch"
    # a key that is no command's key opens no cell editor either (the table edits on double-click and F2 only)
    click_cell(qtbot, window, "model", "d1", NAME)
    qtbot.wait(80)
    table_before, _ratio = grab_cell(window, "model", "d1", NAME, qtbot)
    focused_key(qtbot, Qt.Key.Key_5)
    assert not editing_a_cell() and p.tree.editing is None and cell_text(window, "model", "d1", NAME) == "d1"
    qtbot.wait(80)
    table_after, _ratio = grab_cell(window, "model", "d1", NAME, qtbot)
    assert table_after == table_before
    # F2 still opens the current cell; Esc cancels it
    p.tree.setFocus()
    mode = getattr(canvas, "mode", None)
    focused_key(qtbot, Qt.Key.Key_F2)  # F2 is the window's Pan key; the table keeps it while it has the keyboard
    qtbot.waitUntil(editing_a_cell, timeout=2000)
    assert p.tree.editing == ("model", "d1", NAME) and getattr(canvas, "mode", None) == mode  # the cell opened, the canvas did not switch to Pan
    focused_key(qtbot, Qt.Key.Key_Escape)
    QApplication.instance().processEvents()
    assert not editing_a_cell() and cell_text(window, "model", "d1", NAME) == "d1"
    # and a double-click
    field = open_cell(qtbot, window, "model", "d2", EXPR)
    assert field.text() == "d1 / 2"
    focused_key(qtbot, Qt.Key.Key_Escape)


@pytest.mark.parametrize("letter", [Qt.Key.Key_C, Qt.Key.Key_R])
def test_other_tool_letters_with_a_row_clicked_start_nothing(window, canvas, session, qtbot, letter):
    two_dimensions(qtbot, window, canvas, session)
    p = panel(window)
    click_cell(qtbot, window, "model", "d2", EXPR)
    assert QApplication.focusWidget() is p.tree and p.tree.currentItem().data(0, ROLE_NAME) == "d2" and not editing_a_cell()
    focused_key(qtbot, letter)
    assert editor(session).tool_id == "" and not editing_a_cell()  # the dialog holds the window (decision 230)
    assert cell_text(window, "model", "d2", EXPR) == "d1 / 2"
