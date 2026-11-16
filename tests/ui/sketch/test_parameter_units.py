"""Chunk 6b item N7 (backlog row P36, decision 179; reference 10.5): a user parameter's own unit in Change Parameters, by
real input on the real window, the cells judged on their drawn pixels: a new row starts in the document's unit, its Value
reads in the design's unit (item F16, decision 278; in its own unit until then), the Unit cell's drop-down lists Fusion's units with Text and No unit, a Text row keeps what was typed
as quoted text, and "No unit" fits its column. Chunk 6b item F2 (decision 201): a bare number typed in a numeric row's
Expression takes the row's own unit, the table writing it after the number."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QApplication, QComboBox

from jjcad.core.units import Unit
from jjcad.plugins.shell.document_settings import set_unit
from jjcad.plugins.sketch.parameters_panel import COMMENT, EXPR, NAME, UNIT, VALUE
from tests.ui.sketch.conftest import LEFT, NONE, settle, start_sketch_on_xy, toolbar_run
from tests.ui.sketch.test_sketch_chunk3_parameters import cell_text, grab_cell, line_sketch, panel, replace_cell
from tests.ui.sketch.test_sketch_chunk3_value_box import focused_key, type_text

UNITS = ["mm", "cm", "m", "in", "ft", "yd", "mil", "micron", "deg", "rad", "grad", "Text", "No unit"]


def open_table(qtbot, window, canvas, session, line: bool = False) -> None:
    """Change Parameters from the Sketch tab, in a sketch on XY: with ``line`` the sketch holds the 40 mm line and its
    dimension d1, the one model row; without, it is empty, every step of the test a typed operation, so the replay
    of its record is compared with the window (Phase 2.5 item E5a)."""
    if line:
        line_sketch(qtbot, window, canvas, session)
    else:
        start_sketch_on_xy(qtbot, canvas, session)
    toolbar_run(qtbot, window, "parameters.change", "sketch")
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


def new_row_in(qtbot, window, name: str, label: str, expression: str) -> None:
    """Autodesk's order: Add, the name, the new row's Unit list, then the expression."""
    p = panel(window)
    qtbot.mouseClick(p.add_button, LEFT)
    type_text(qtbot, name)
    focused_key(qtbot, Qt.Key.Key_Tab)
    qtbot.waitUntil(lambda: p.tree.editing == ("draft", "", EXPR), timeout=2000)
    focused_key(qtbot, Qt.Key.Key_Escape)
    QApplication.instance().processEvents()
    choose_unit(qtbot, window, "", label, kind="draft")
    replace_cell(qtbot, window, "draft", "", EXPR, expression)


def open_unit_list(qtbot, window, name: str, kind: str = "user") -> QComboBox:
    """A press and a double-click on the row's Unit cell open its drop-down."""
    p = panel(window)
    p.tree.scrollToItem(p.row(kind, name))
    rect = p.cell_rect(kind, name, UNIT)
    qtbot.mouseClick(p.tree.viewport(), LEFT, NONE, rect.center())
    qtbot.mouseDClick(p.tree.viewport(), LEFT, NONE, rect.center())
    QApplication.instance().processEvents()

    def open_box() -> QComboBox | None:
        """The table's open Unit editor (a closed one may wait for its deletion beside it)."""
        return next((b for b in p.tree.findChildren(QComboBox, "parameters_unit") if b.isVisible()), None)

    qtbot.waitUntil(lambda: open_box() is not None and open_box().view().isVisible(), timeout=2000)
    box = open_box()
    # the keyboard is with the drop-down or its open list, whichever the system's timing gave it (run 666: the list)
    assert QApplication.focusWidget() in (box, box.view()), QApplication.focusWidget()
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


def drawn_width(window, name: str, column: int, qtbot, kind: str = "user") -> float:
    """How wide the text drawn in the cell is, in pixels of the screen, with no row selected (a selected row's fill is
    light too)."""
    tree = panel(window).tree
    tree.clearSelection()
    tree.setCurrentItem(None)
    image, ratio = grab_cell(window, kind, name, column, qtbot)
    drawn = [x for x in range(image.width()) if any(image.pixelColor(x, y).lightness() >= 150 for y in range(image.height()))]
    return (drawn[-1] - drawn[0]) / ratio if drawn else 0.0


def draws(window, name: str, column: int, text: str, qtbot, kind: str = "user") -> None:
    """The cell holds ``text`` and the pixels drawn are as wide as it."""
    assert cell_text(window, kind, name, column) == text
    width = panel(window).tree.fontMetrics().horizontalAdvance(text)
    assert abs(drawn_width(window, name, column, qtbot, kind) - width) <= 4, (text, width)


def test_a_parameter_a_feature_reads_is_refused_in_the_table_and_the_body_stays(window, canvas, session, qtbot):
    """F3 (decision 203): the sample's Box reads L by name, which no check before the regeneration sees: Delete and a new
    name went to the crash box with the row gone and the body with it. Each is refused on the panel's message line, the
    row as it was, no step added."""
    open_table(qtbot, window, canvas, session)
    document = session.document
    p = panel(window)
    rows, labels, bodies = list(document.parameters), session.undo.labels(), set(document.bodies)
    assert rows[0] == "L" and bodies
    qtbot.mouseClick(p.tree.viewport(), LEFT, NONE, p.cell_rect("user", "L", COMMENT).center())
    qtbot.mouseClick(p.delete_button, LEFT)
    settle(qtbot, canvas)
    assert p.message.text() == "L cannot be deleted: it is used by Box1"
    assert list(document.parameters) == rows and set(document.bodies) == bodies and session.undo.labels() == labels
    draws(window, "L", NAME, "L", qtbot)
    replace_cell(qtbot, window, "user", "L", NAME, "M")
    settle(qtbot, canvas)
    assert p.message.text() == "L cannot be renamed to M: Box1 reads it by that name"
    assert list(document.parameters) == rows and set(document.bodies) == bodies and session.undo.labels() == labels
    draws(window, "L", NAME, "L", qtbot)


def test_a_new_row_starts_in_the_documents_unit_and_its_value_reads_there(window, canvas, session, qtbot):
    """P36's own example: 25 typed in an inch design read Value 635 mm under Unit mm (S175). Autodesk's
    ``UserParameters.add``: with no units "it will use the current default units specified for the current document"."""
    open_table(qtbot, window, canvas, session)
    set_unit(session, Unit.INCH)
    settle(qtbot, canvas)
    add_row(qtbot, window, "w", "25")
    draws(window, "w", UNIT, "in", qtbot)
    draws(window, "w", VALUE, "25", qtbot)
    assert session.document.parameters["w"]["value"] == pytest.approx(635.0)


def test_the_value_column_reads_in_the_designs_unit_whatever_the_rows_own_unit(window, canvas, session, qtbot):
    """F16 (decision 278): Autodesk's API guide has the Value column "shown in the current document default unit". A
    length row reads in the design's unit and an angle row in degrees, the number alone as a dimension's label is
    (Confirm row U110); after the design's unit goes from inch to millimetre a 1 in row reads 25.4."""
    open_table(qtbot, window, canvas, session, line=True)
    set_unit(session, Unit.INCH)
    settle(qtbot, canvas)
    add_row(qtbot, window, "w", "1")
    draws(window, "w", EXPR, "1 in", qtbot)
    draws(window, "w", VALUE, "1", qtbot)
    new_row_in(qtbot, window, "c", "cm", "25")
    draws(window, "c", EXPR, "25 cm", qtbot)
    draws(window, "c", VALUE, "9.8425", qtbot)  # 250 mm in inches, not "25 cm"
    add_row(qtbot, window, "a", "45")
    choose_unit(qtbot, window, "a", "deg")
    choose_unit(qtbot, window, "a", "rad")  # U83: the expression stays 45 deg
    draws(window, "a", UNIT, "rad", qtbot)
    draws(window, "a", VALUE, "45", qtbot)  # degrees, not 0.7854 rad
    draws(window, "d1", VALUE, "1.5748", qtbot, kind="model")  # the 40 mm dimension
    qtbot.mouseClick(panel(window).ok_button, LEFT)
    settle(qtbot, canvas)
    assert not window.dialog_visible("parameters")
    set_unit(session, Unit.MM)
    settle(qtbot, canvas)
    toolbar_run(qtbot, window, "parameters.change", "sketch")
    settle(qtbot, canvas)
    draws(window, "w", EXPR, "1 in", qtbot)
    draws(window, "w", VALUE, "25.4", qtbot)
    draws(window, "c", VALUE, "250", qtbot)
    draws(window, "a", VALUE, "45", qtbot)
    draws(window, "d1", VALUE, "40", qtbot, kind="model")


def test_a_bare_number_typed_in_a_rows_expression_takes_the_rows_own_unit(window, canvas, session, qtbot):
    """Decision 201's example, 25 in a cm row of an inch design: "25 cm", Value 9.8425, the 25 cm in inches (F16; Autodesk's ``UserParameters.add``;
    an existing row is Confirm row U84). An expression of anything else stays as typed, its bare numbers in the document's
    unit."""
    open_table(qtbot, window, canvas, session)
    set_unit(session, Unit.INCH)
    settle(qtbot, canvas)
    add_row(qtbot, window, "w", "25")
    draws(window, "w", EXPR, "25 in", qtbot)
    draws(window, "w", VALUE, "25", qtbot)
    choose_unit(qtbot, window, "w", "cm")
    draws(window, "w", EXPR, "25 in", qtbot)  # U83: a Unit changed keeps the expression
    draws(window, "w", VALUE, "25", qtbot)
    replace_cell(qtbot, window, "user", "w", EXPR, "25")
    draws(window, "w", EXPR, "25 cm", qtbot)
    draws(window, "w", VALUE, "9.8425", qtbot)
    assert session.document.parameters["w"]["value"] == pytest.approx(250.0)
    replace_cell(qtbot, window, "user", "w", EXPR, "-2.5")
    draws(window, "w", EXPR, "-2.5 cm", qtbot)
    replace_cell(qtbot, window, "user", "w", EXPR, "2 * 3")
    draws(window, "w", EXPR, "2 * 3", qtbot)
    draws(window, "w", VALUE, "6", qtbot)
    new_row_in(qtbot, window, "c", "cm", "4")
    draws(window, "c", EXPR, "4 cm", qtbot)
    draws(window, "c", VALUE, "1.5748", qtbot)


def test_a_number_waiting_for_apply_takes_the_unit_the_row_shows_whichever_cell_was_typed_first(window, canvas, session, qtbot):
    """F2's review, major 1: with Automatic Compute off the row reads Unit cm, Expression 25 before Apply, decision 201's
    own example, so Apply gives 25 cm; a number waiting beside a waiting No unit goes with it, where the Unit alone would
    be refused."""
    open_table(qtbot, window, canvas, session)
    set_unit(session, Unit.INCH)
    settle(qtbot, canvas)
    add_row(qtbot, window, "w", "10")
    add_row(qtbot, window, "k", "2 * 3 mm")
    p = panel(window)
    qtbot.mouseClick(p.auto, LEFT, NONE, QPoint(8, p.auto.height() // 2))
    replace_cell(qtbot, window, "user", "w", EXPR, "25")
    choose_unit(qtbot, window, "w", "cm")
    qtbot.mouseClick(p.apply_button, LEFT)
    settle(qtbot, canvas)
    draws(window, "w", EXPR, "25 cm", qtbot)
    draws(window, "w", VALUE, "9.8425", qtbot)
    choose_unit(qtbot, window, "w", "in")
    replace_cell(qtbot, window, "user", "w", EXPR, "4")
    qtbot.mouseClick(p.apply_button, LEFT)
    settle(qtbot, canvas)
    draws(window, "w", EXPR, "4 in", qtbot)
    choose_unit(qtbot, window, "k", "No unit")
    replace_cell(qtbot, window, "user", "k", EXPR, "3")
    qtbot.mouseClick(p.apply_button, LEFT)
    settle(qtbot, canvas)
    draws(window, "k", UNIT, "No unit", qtbot)
    draws(window, "k", EXPR, "3", qtbot)
    draws(window, "k", VALUE, "3", qtbot)
    assert not p.pending


def test_a_rows_bare_expression_from_the_api_stays_as_it_is_when_its_unit_changes(window, canvas, session, qtbot):
    """Decision 201: an expression set through the API keeps the document's default units; U83: the Unit list keeps a row's
    expression, so its value stays."""
    open_table(qtbot, window, canvas, session)
    set_unit(session, Unit.INCH)
    settle(qtbot, canvas)
    session.execute("parameters.set", {"name": "w", "expression": "25"}, source="script").unwrap()  # the API: the typed way (item E5a)
    settle(qtbot, canvas)
    draws(window, "w", EXPR, "25", qtbot)
    choose_unit(qtbot, window, "w", "cm")
    draws(window, "w", EXPR, "25", qtbot)
    draws(window, "w", VALUE, "25", qtbot)


def test_the_unit_list_holds_fusions_units_and_the_value_stays_in_the_designs_unit(window, canvas, session, qtbot):
    """F16 (decision 278): a row's Unit changes what its expression is written in, never the Value, which is the
    design's millimetres here."""
    open_table(qtbot, window, canvas, session)
    add_row(qtbot, window, "w", "2 in")
    draws(window, "w", VALUE, "50.8", qtbot)
    box = open_unit_list(qtbot, window, "w")
    assert [box.itemText(i) for i in range(box.count())] == UNITS
    focused_key(qtbot, Qt.Key.Key_Escape)
    qtbot.waitUntil(lambda: not box.view().isVisible(), timeout=2000)
    if panel(window).tree.state() == panel(window).tree.State.EditingState:
        focused_key(qtbot, Qt.Key.Key_Escape)  # the editor still open: Esc closes it (a second Esc would close the dialog, F10)
    QApplication.instance().processEvents()
    assert window.dialog_visible("parameters"), "Esc closed the Parameters dialog"
    choose_unit(qtbot, window, "w", "cm")
    draws(window, "w", UNIT, "cm", qtbot)
    draws(window, "w", VALUE, "50.8", qtbot)
    choose_unit(qtbot, window, "w", "in")
    draws(window, "w", VALUE, "50.8", qtbot)
    assert session.document.parameters["w"]["value"] == pytest.approx(50.8)  # what the screen shows changed, never the model


def test_a_text_row_keeps_what_was_typed_as_quoted_text_and_a_number_cannot_take_it(window, canvas, session, qtbot):
    """Autodesk's help: "Expand the list of Unit types and select Text", "In the Expression box, enter the text"."""
    open_table(qtbot, window, canvas, session)
    add_row(qtbot, window, "t", "3")
    choose_unit(qtbot, window, "t", "Text")
    draws(window, "t", UNIT, "Text", qtbot)
    assert cell_text(window, "user", "t", EXPR) == "'3 mm'"
    draws(window, "t", VALUE, "3 mm", qtbot)
    choose_unit(qtbot, window, "t", "mm")  # text that reads as a number comes back as one
    assert cell_text(window, "user", "t", EXPR) == "3 mm"
    draws(window, "t", VALUE, "3", qtbot)
    choose_unit(qtbot, window, "t", "Text")
    replace_cell(qtbot, window, "user", "t", EXPR, "4")
    assert cell_text(window, "user", "t", EXPR) == "'4'"
    choose_unit(qtbot, window, "t", "cm")  # text that is a bare number takes the row's unit, as if typed there
    draws(window, "t", EXPR, "4 cm", qtbot)
    draws(window, "t", VALUE, "40", qtbot)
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


def test_no_unit_fits_its_column_and_a_row_added_with_a_number_changes_kind_by_its_unit_list(window, canvas, session, qtbot):
    """F2's review, note 1: Add, a, Tab, 45, Enter, then deg was refused once the table wrote 45 mm, and retyping 45 could
    not get out. A number keeps the number and takes a unit of another kind; anything else is refused, as U83 says."""
    open_table(qtbot, window, canvas, session)
    add_row(qtbot, window, "n", "3")
    draws(window, "n", EXPR, "3 mm", qtbot)
    choose_unit(qtbot, window, "n", "No unit")
    draws(window, "n", UNIT, "No unit", qtbot)
    draws(window, "n", EXPR, "3", qtbot)
    draws(window, "n", VALUE, "3", qtbot)
    choose_unit(qtbot, window, "n", "cm")
    draws(window, "n", EXPR, "3 cm", qtbot)
    draws(window, "n", VALUE, "30", qtbot)
    add_row(qtbot, window, "a", "45")
    choose_unit(qtbot, window, "a", "deg")
    draws(window, "a", EXPR, "45 deg", qtbot)
    draws(window, "a", VALUE, "45", qtbot)
    new_row_in(qtbot, window, "c", "No unit", "7")
    draws(window, "c", EXPR, "7", qtbot)  # no unit to write
    add_row(qtbot, window, "k", "2 * 3 mm")
    choose_unit(qtbot, window, "k", "No unit")
    assert panel(window).message.text() == "k has no unit, but its expression gives a length"
    draws(window, "k", UNIT, "mm", qtbot)
