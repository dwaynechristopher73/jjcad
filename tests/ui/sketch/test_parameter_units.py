"""Chunk 6b item N7 (backlog row P36, decision 179; reference 10.5): a user parameter's own unit in Change Parameters, by
real input on the real window, the cells judged on their drawn pixels: a new row starts in the document's unit, its Value
reads in its own unit, the Unit cell's drop-down lists Fusion's units with Text and No unit, a Text row keeps what was typed
as quoted text, and "No unit" fits its column."""

from __future__ import annotations

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QComboBox

from jjcad.core.units import Unit
from jjcad.plugins.shell.document_settings import set_unit
from jjcad.plugins.sketch.parameters_panel import EXPR, UNIT, VALUE
from tests.ui.sketch.conftest import LEFT, NONE, settle
from tests.ui.sketch.test_sketch_chunk3_parameters import cell_text, grab_cell, line_sketch, panel, replace_cell, toolbar_button
from tests.ui.sketch.test_sketch_chunk3_value_box import focused_key, type_text

UNITS = ["mm", "cm", "m", "in", "ft", "yd", "mil", "micron", "deg", "rad", "grad", "Text", "No unit"]


def open_table(qtbot, window, canvas, session) -> None:
    line_sketch(qtbot, window, canvas, session)
    qtbot.mouseClick(toolbar_button(window, "sketch", "parameters.change"), LEFT)
    settle(qtbot, canvas)


def add_row(qtbot, window, name: str, expression: str) -> None:
    """Add, the name, Tab, the expression, Enter."""
    p = panel(window)
    qtbot.mouseClick(p.add_button, LEFT)
    type_text(qtbot, name)
    focused_key(qtbot, Qt.Key.Key_Tab)
    qtbot.waitUntil(lambda: p.tree.editing == ("draft", "", EXPR), timeout=2000)
    type_text(qtbot, expression)
    focused_key(qtbot, Qt.Key.Key_Return)
    QApplication.instance().processEvents()


def open_unit_list(qtbot, window, name: str, kind: str = "user") -> QComboBox:
    """A press and a double-click on the row's Unit cell open its drop-down."""
    p = panel(window)
    p.tree.scrollToItem(p.row(kind, name))
    rect = p.cell_rect(kind, name, UNIT)
    qtbot.mouseClick(p.tree.viewport(), LEFT, NONE, rect.center())
    qtbot.mouseDClick(p.tree.viewport(), LEFT, NONE, rect.center())
    QApplication.instance().processEvents()
    box = QApplication.focusWidget()
    assert isinstance(box, QComboBox) and box.objectName() == "parameters_unit", box
    qtbot.waitUntil(lambda: box.view().isVisible(), timeout=2000)
    return box


def choose_unit(qtbot, window, name: str, label: str, kind: str = "user") -> None:
    """The list's own line clicked: the row takes the unit at once, as a drop-down does."""
    box = open_unit_list(qtbot, window, name, kind)
    view = box.view()
    rect = view.visualRect(box.model().index(box.findText(label), 0))
    qtbot.mouseClick(view.viewport(), LEFT, NONE, rect.center())
    p = panel(window)
    qtbot.waitUntil(lambda: p.tree.state() != p.tree.State.EditingState, timeout=2000)
    qtbot.wait(50)
    QApplication.instance().processEvents()


def drawn_width(window, name: str, column: int, qtbot) -> float:
    """How wide the text drawn in the cell is, in pixels of the screen, with no row selected (a selected row's fill is
    light too)."""
    tree = panel(window).tree
    tree.clearSelection()
    tree.setCurrentItem(None)
    image, ratio = grab_cell(window, "user", name, column, qtbot)
    drawn = [x for x in range(image.width()) if any(image.pixelColor(x, y).lightness() >= 150 for y in range(image.height()))]
    return (drawn[-1] - drawn[0]) / ratio if drawn else 0.0


def draws(window, name: str, column: int, text: str, qtbot) -> None:
    """The cell holds ``text`` and the pixels drawn are as wide as it."""
    assert cell_text(window, "user", name, column) == text
    width = panel(window).tree.fontMetrics().horizontalAdvance(text)
    assert abs(drawn_width(window, name, column, qtbot) - width) <= 4, (text, width)


def test_a_new_row_starts_in_the_documents_unit_and_its_value_reads_there(window, canvas, session, qtbot):
    """P36's own example: 25 typed in an inch design read Value 635 mm under Unit mm (S175). Autodesk's
    ``UserParameters.add``: with no units "it will use the current default units specified for the current document"."""
    open_table(qtbot, window, canvas, session)
    set_unit(session, Unit.INCH)
    settle(qtbot, canvas)
    add_row(qtbot, window, "w", "25")
    draws(window, "w", UNIT, "in", qtbot)
    draws(window, "w", VALUE, "25 in", qtbot)
    assert session.document.parameters["w"]["value"] == pytest.approx(635.0)


def test_the_unit_list_holds_fusions_units_and_the_value_follows_the_rows_unit(window, canvas, session, qtbot):
    open_table(qtbot, window, canvas, session)
    add_row(qtbot, window, "w", "2 in")
    draws(window, "w", VALUE, "50.8 mm", qtbot)
    box = open_unit_list(qtbot, window, "w")
    assert [box.itemText(i) for i in range(box.count())] == UNITS
    focused_key(qtbot, Qt.Key.Key_Escape)
    qtbot.waitUntil(lambda: not box.view().isVisible(), timeout=2000)
    focused_key(qtbot, Qt.Key.Key_Escape)
    QApplication.instance().processEvents()
    choose_unit(qtbot, window, "w", "cm")
    draws(window, "w", UNIT, "cm", qtbot)
    draws(window, "w", VALUE, "5.08 cm", qtbot)
    choose_unit(qtbot, window, "w", "in")
    draws(window, "w", VALUE, "2 in", qtbot)
    assert session.document.parameters["w"]["value"] == pytest.approx(50.8)  # what the screen shows changed, never the model


def test_a_text_row_keeps_what_was_typed_as_quoted_text_and_a_number_cannot_take_it(window, canvas, session, qtbot):
    """Autodesk's help: "Expand the list of Unit types and select Text", "In the Expression box, enter the text"."""
    open_table(qtbot, window, canvas, session)
    add_row(qtbot, window, "t", "3")
    choose_unit(qtbot, window, "t", "Text")
    draws(window, "t", UNIT, "Text", qtbot)
    assert cell_text(window, "user", "t", EXPR) == "'3'"
    draws(window, "t", VALUE, "3", qtbot)
    choose_unit(qtbot, window, "t", "mm")  # text that reads as a number comes back as one
    assert cell_text(window, "user", "t", EXPR) == "3"
    draws(window, "t", VALUE, "3 mm", qtbot)
    choose_unit(qtbot, window, "t", "Text")
    replace_cell(qtbot, window, "user", "t", EXPR, "Hello there")
    draws(window, "t", EXPR, "'Hello there'", qtbot)
    draws(window, "t", VALUE, "Hello there", qtbot)
    choose_unit(qtbot, window, "t", "mm")  # refused in plain English, the row as it was
    assert panel(window).message.text() == "Text in quotes cannot be used in a number"
    draws(window, "t", UNIT, "Text", qtbot)


def test_text_picked_on_the_new_row_before_its_expression_in_autodesks_order(window, canvas, session, qtbot):
    """N7's review, major 3: the help's steps pick Text first and enter the text after, on the row being added."""
    open_table(qtbot, window, canvas, session)
    p = panel(window)
    qtbot.mouseClick(p.add_button, LEFT)
    type_text(qtbot, "title")
    focused_key(qtbot, Qt.Key.Key_Tab)
    qtbot.waitUntil(lambda: p.tree.editing == ("draft", "", EXPR), timeout=2000)
    focused_key(qtbot, Qt.Key.Key_Escape)
    QApplication.instance().processEvents()
    choose_unit(qtbot, window, "", "Text", kind="draft")
    replace_cell(qtbot, window, "draft", "", EXPR, "Hello there")
    draws(window, "title", UNIT, "Text", qtbot)
    draws(window, "title", EXPR, "'Hello there'", qtbot)
    draws(window, "title", VALUE, "Hello there", qtbot)


def test_no_unit_fits_its_column(window, canvas, session, qtbot):
    open_table(qtbot, window, canvas, session)
    add_row(qtbot, window, "n", "3")
    choose_unit(qtbot, window, "n", "No unit")
    draws(window, "n", UNIT, "No unit", qtbot)
    draws(window, "n", VALUE, "3", qtbot)
