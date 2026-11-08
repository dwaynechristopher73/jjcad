"""Phase 2 chunk 3 item 10: Change Parameters (reference 10.4, 10.5).

Real QTest input, judged on pixels and the model: the Sketch tab's Modify
panel button opens the Parameters dialog over the canvas (the table's
text on screen; a window of its own since chunk 6b item F10); Add then real typing with Tab between cells makes a user
parameter whose Value cell reads 50.8 mm; a dimension set to ``width / 2``
from the Model Parameters row measures 25.4 mm on screen; changing
``width`` in the table grows the line on screen without touching the
sketch; rename updates the dimension's expression; Delete is refused in
plain English while referenced; a driven dimension's row is greyed with
its value in parentheses (pixels); Automatic Compute off batches edits
until Apply; the text-entry check on a cell; the Solid tab's Modify panel
has the same button; the unsaved-changes prompt after a table edit (plan
step 9)."""

from __future__ import annotations

import math

import pytest
from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLineEdit, QMessageBox

from jjcad.plugins.sketch.parameters_panel import COMMENT, EXPR, NAME, VALUE
from jjcad.ui import theme
from tests.ui.sketch.conftest import full_status, CTRL, LEFT, NONE, at, draw_lines, editor, key, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk3_dimensions import painter
from tests.ui.sketch.test_sketch_chunk3_tool_boxes import pixels_per_mm, projected_length
from tests.ui.sketch.test_sketch_chunk3_value_box import TOOL_LETTERS, focused_key, open_box, place_dimension, toolbar_pixels, type_text


def panel(window):
    return window.region("parameters")


def toolbar_button(window, tab_id: str, command_id: str):
    toolbar = window.region("toolbar")
    button = toolbar.panel_row(tab_id).button(command_id)
    assert button is not None, f"{command_id} is not on the {tab_id} tab"
    return button


def cell_editor() -> QLineEdit:
    widget = QApplication.focusWidget()
    assert isinstance(widget, QLineEdit) and widget.objectName() == "parameters_cell", widget
    return widget


def open_cell(qtbot, window, kind: str, name: str, column: int) -> QLineEdit:
    """A double-click on the cell opens its editor with the keyboard."""
    p = panel(window)
    p.tree.scrollToItem(p.row(kind, name))  # as the user would scroll a long table
    rect = p.cell_rect(kind, name, column)
    assert rect is not None and rect.isValid(), (kind, name, column)
    assert p.tree.viewport().rect().contains(rect.center()), (rect, p.tree.viewport().rect())
    qtbot.mouseClick(p.tree.viewport(), LEFT, NONE, rect.center())  # the press of a real double-click
    qtbot.mouseDClick(p.tree.viewport(), LEFT, NONE, rect.center())
    QApplication.instance().processEvents()
    return cell_editor()


def replace_cell(qtbot, window, kind: str, name: str, column: int, text: str) -> None:
    open_cell(qtbot, window, kind, name, column)
    focused_key(qtbot, Qt.Key.Key_A, CTRL)
    type_text(qtbot, text)
    focused_key(qtbot, Qt.Key.Key_Return)
    QApplication.instance().processEvents()


def user_row_names(window) -> list[str]:
    """The user parameter rows of the table, top to bottom."""
    from jjcad.plugins.sketch.parameters_panel import ROLE_KIND, ROLE_NAME

    tree = panel(window).tree
    return [item.data(0, ROLE_NAME) for item in tree.rows() if item.data(0, ROLE_KIND) == "user"]


def cell_text(window, kind: str, name: str, column: int) -> str:
    item = panel(window).row(kind, name)
    assert item is not None, (kind, name)
    return item.text(column)


def grab_cell(window, kind: str, name: str, column: int, qtbot=None):
    """Screen pixels of a cell (device pixels) and the ratio."""
    p = panel(window)
    p.tree.scrollToItem(p.row(kind, name))
    QApplication.instance().processEvents()
    if qtbot is not None:
        qtbot.wait(80)  # the scrolled table must reach the screen before the grab
    QApplication.instance().processEvents()
    rect = p.cell_rect(kind, name, column)
    assert rect is not None and p.tree.viewport().rect().contains(rect), (rect, p.tree.viewport().rect())
    host = p.window()  # the Parameters dialog (F10)
    top_left = p.tree.viewport().mapTo(host, rect.topLeft())
    ratio = p.devicePixelRatioF()
    image = host.screen().grabWindow(host.winId(), top_left.x(), top_left.y(), rect.width(), rect.height()).toImage()
    return image, ratio


def light_pixels(image, lower: int = 150) -> list[tuple[int, int, int]]:
    out = []
    for y in range(image.height()):
        for x in range(image.width()):
            c = image.pixelColor(x, y)
            if max(c.red(), c.green(), c.blue()) >= lower:
                out.append((c.red(), c.green(), c.blue()))
    return out


def dim_pixels(image) -> int:
    """Pixels in the TEXT_DIM grey of a driven row (between the background and bright text)."""
    r0, g0, b0 = (int(theme.TEXT_DIM.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    n = 0
    for y in range(image.height()):
        for x in range(image.width()):
            c = image.pixelColor(x, y)
            if all(abs(v - t) <= 18 for v, t in zip((c.red(), c.green(), c.blue()), (r0, g0, b0))):
                n += 1
    return n


def line_sketch(qtbot, window, canvas, session):
    """A sketch with one 40 mm line and its length dimension d1 (driving, 40)."""
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-50, -10), (-10, -10)], window=window)
    ed = editor(session)
    ed.add_dimension("distance", ["L1.start", "L1.end"], text_offset=(0.0, 8.0))
    assert ed.set_dimension_expression("d1", "40")
    settle(qtbot, canvas)
    return ed


def test_the_table_opens_from_the_sketch_tab_add_row_by_typing_expressions_rename_delete_and_automatic_compute(window, canvas, session, qtbot):
    ed = line_sketch(qtbot, window, canvas, session)
    assert not window.dialog_visible("parameters")
    button = toolbar_button(window, "sketch", "parameters.change")
    qtbot.mouseClick(button, LEFT)
    settle(qtbot, canvas)
    p = panel(window)
    assert window.dialog_visible("parameters") and p.isVisible() and session.mode == "sketch"  # the sketch stays open behind the dialog
    assert p.row("group", "User Parameters") is not None and p.row("model", "d1") is not None
    # the group label spans the row: its text runs past the narrow Name column instead of being cut to "User Par..." (p2c3 step 4)
    group = p.row("group", "User Parameters")
    row_rect = p.tree.visualItemRect(group)
    top_left = p.tree.viewport().mapTo(p.window(), row_rect.topLeft())
    row_image = p.window().screen().grabWindow(p.window().winId(), top_left.x(), top_left.y(), p.tree.viewport().width(), row_rect.height()).toImage()
    light_xs = [x for y in range(row_image.height()) for x in range(row_image.width()) if max(row_image.pixelColor(x, y).red(), row_image.pixelColor(x, y).green(), row_image.pixelColor(x, y).blue()) >= 150]
    assert light_xs and max(light_xs) > p.tree.columnWidth(NAME) + 4, (max(light_xs) if light_xs else None, p.tree.columnWidth(NAME))
    assert cell_text(window, "model", "d1", EXPR) == "40" and cell_text(window, "model", "d1", VALUE) == "40 mm"
    image, _ratio = grab_cell(window, "model", "d1", VALUE, qtbot)
    assert len(light_pixels(image)) >= 20  # the value is on screen
    # Add: a name, Tab, an expression, Enter (the hands-on step 4)
    qtbot.mouseClick(p.add_button, LEFT)
    QApplication.instance().processEvents()
    editor_widget = cell_editor()
    assert editor_widget.property("jjcad_text_entry") in (True, None) and p.tree.editing == ("draft", "", NAME)
    type_text(qtbot, "width")
    focused_key(qtbot, Qt.Key.Key_Tab)
    qtbot.waitUntil(lambda: p.tree.editing == ("draft", "", EXPR), timeout=2000)
    assert cell_editor() is not editor_widget
    type_text(qtbot, "2 in")
    focused_key(qtbot, Qt.Key.Key_Return)
    QApplication.instance().processEvents()
    assert "width" in session.document.parameters and session.document.parameters.value("width") == pytest.approx(50.8)
    assert session.document.parameters["width"]["expr"] == "2 in"
    assert cell_text(window, "user", "width", VALUE) == "50.8 mm" and p.draft is None
    image, _ratio = grab_cell(window, "user", "width", VALUE, qtbot)
    assert len(light_pixels(image)) >= 20
    assert session.undo.labels()[0][-1] == "Set width"
    # the dimension from its Model Parameters row: width / 2
    replace_cell(qtbot, window, "model", "d1", EXPR, "width / 2")
    settle(qtbot, canvas)
    ed = editor(session)
    assert ed.sketch.dimensions["d1"].expr == "width / 2" and ed.sketch.entities["L1"].length == pytest.approx(25.4, abs=1e-6)
    assert cell_text(window, "model", "d1", VALUE) == "25.4 mm" and painter(window).text_for(ed.sketch.dimensions["d1"]) == "fx: 25.4"
    line = ed.sketch.entities["L1"]
    assert projected_length(canvas, session, line.start, line.end) == pytest.approx(25.4 * pixels_per_mm(canvas, session), abs=1.5)
    # width to 3 in: the sketch follows on screen, the sketch untouched by hand
    replace_cell(qtbot, window, "user", "width", EXPR, "3 in")
    settle(qtbot, canvas)
    ed = editor(session)
    line = ed.sketch.entities["L1"]
    assert line.length == pytest.approx(38.1, abs=1e-6) and session.mode == "sketch"
    assert projected_length(canvas, session, line.start, line.end) == pytest.approx(38.1 * pixels_per_mm(canvas, session), abs=1.5)
    assert cell_text(window, "user", "width", VALUE) == "76.2 mm" and cell_text(window, "model", "d1", VALUE) == "38.1 mm"
    # a comment
    replace_cell(qtbot, window, "user", "width", COMMENT, "the overall width")
    assert session.document.parameters["width"]["comment"] == "the overall width"
    # rename: every expression follows
    replace_cell(qtbot, window, "user", "width", NAME, "w")
    settle(qtbot, canvas)
    assert "w" in session.document.parameters and "width" not in session.document.parameters
    assert editor(session).sketch.dimensions["d1"].expr == "w / 2" and cell_text(window, "model", "d1", EXPR) == "w / 2"
    # a refused expression: the message, the cell goes back
    replace_cell(qtbot, window, "user", "w", EXPR, "nothing + 1")
    assert full_status(window) == "nothing is not a parameter or dimension name"
    assert cell_text(window, "user", "w", EXPR) == "3 in" and session.document.parameters["w"]["expr"] == "3 in"
    # Delete refused while referenced, in plain English
    row = p.row("user", "w")
    p.tree.setCurrentItem(row, NAME)
    qtbot.mouseClick(p.delete_button, LEFT)
    assert full_status(window) == "w cannot be deleted: it is used by d1"
    assert "w" in session.document.parameters and p.row("user", "w") is not None
    # Automatic Compute off: the edit waits (italic), Apply applies it
    qtbot.mouseClick(p.auto, LEFT, NONE, QPoint(8, p.auto.height() // 2))
    assert not p.auto.isChecked()
    replace_cell(qtbot, window, "user", "w", EXPR, "4 in")
    settle(qtbot, canvas)
    assert editor(session).sketch.entities["L1"].length == pytest.approx(38.1, abs=1e-6)  # nothing applied yet
    assert p.row("user", "w").font(EXPR).italic() and cell_text(window, "user", "w", EXPR) == "4 in" and p.apply_button.isEnabled()
    qtbot.mouseClick(p.apply_button, LEFT)
    settle(qtbot, canvas)
    assert editor(session).sketch.entities["L1"].length == pytest.approx(50.8, abs=1e-6) and not p.pending and not p.apply_button.isEnabled()
    assert not p.row("user", "w").font(EXPR).italic()
    qtbot.mouseClick(p.auto, LEFT, NONE, QPoint(8, p.auto.height() // 2))
    assert p.auto.isChecked()
    # a driven dimension: greyed, in parentheses, its expression not editable; the line is drawn with the dialog closed,
    # which holds the window while it is open (F10), and the dialog opened again
    qtbot.mouseClick(p.ok_button, LEFT)
    settle(qtbot, canvas)
    assert not window.dialog_visible("parameters")
    draw_lines(qtbot, canvas, session, [(-50, 15), (-20, 15)], window=window)
    ed = editor(session)
    ed.add_dimension("distance", ["L2.start", "L2.end"], text_offset=(0.0, 8.0), driven=True)
    settle(qtbot, canvas)
    qtbot.mouseClick(button, LEFT)
    settle(qtbot, canvas)
    assert window.dialog_visible("parameters")
    assert ed.sketch.dimensions["d2"].driven
    assert cell_text(window, "model", "d2", VALUE).startswith("(") and cell_text(window, "model", "d2", VALUE).endswith(" mm)")
    image, _ratio = grab_cell(window, "model", "d2", VALUE, qtbot)
    assert dim_pixels(image) >= 10 and len(light_pixels(image, 200)) == 0  # grey, never bright
    replace_cell(qtbot, window, "model", "d2", EXPR, "12")
    assert full_status(window).startswith("d2 is a driven dimension"), full_status(window)
    assert editor(session).sketch.dimensions["d2"].driven and cell_text(window, "model", "d2", EXPR) == ""
    # Tab from Expression goes to Comments, then round to Name, which a model row can edit since chunk 4 item 14
    open_cell(qtbot, window, "model", "d1", EXPR)
    focused_key(qtbot, Qt.Key.Key_Tab)
    qtbot.waitUntil(lambda: p.tree.editing == ("model", "d1", COMMENT), timeout=2000)
    focused_key(qtbot, Qt.Key.Key_Tab)
    qtbot.waitUntil(lambda: p.tree.editing == ("model", "d1", NAME), timeout=2000)
    focused_key(qtbot, Qt.Key.Key_Escape)
    QApplication.instance().processEvents()
    assert p.tree.editing is None
    # delete once nothing uses it
    replace_cell(qtbot, window, "model", "d1", EXPR, "30")
    settle(qtbot, canvas)
    assert editor(session).sketch.entities["L1"].length == pytest.approx(30, abs=1e-6)
    p.tree.setCurrentItem(p.row("user", "w"), NAME)
    qtbot.mouseClick(p.delete_button, LEFT)
    assert "w" not in session.document.parameters and p.row("user", "w") is None
    assert session.undo.labels()[0][-1] == "Delete w"


def test_tool_letters_typed_into_a_cell_stay_letters_and_escape_cancels_the_edit(window, canvas, session, qtbot):
    line_sketch(qtbot, window, canvas, session)
    qtbot.mouseClick(toolbar_button(window, "sketch", "parameters.change"), LEFT)
    settle(qtbot, canvas)
    before = toolbar_pixels(window, canvas)
    field = open_cell(qtbot, window, "model", "d1", EXPR)
    focused_key(qtbot, Qt.Key.Key_A, CTRL)
    type_text(qtbot, TOOL_LETTERS)
    ed = editor(session)
    assert field.text() == TOOL_LETTERS and window.command_search is None and ed.tool is None and ed.linetype == "normal"
    assert toolbar_pixels(window, canvas) == before, "the toolbar changed: a tool letter was taken as a command"
    focused_key(qtbot, Qt.Key.Key_Z, CTRL)  # the field's own undo
    assert field.text() != TOOL_LETTERS
    focused_key(qtbot, Qt.Key.Key_Escape)  # Esc cancels the edit, never leaves the sketch
    QApplication.instance().processEvents()
    assert cell_text(window, "model", "d1", EXPR) == "40" and session.mode == "sketch" and ed.sketch.dimensions["d1"].expr == "40"


def test_the_solid_tab_has_the_button_and_the_table_works_with_no_sketch_open(window, canvas, session, qtbot):
    ed = line_sketch(qtbot, window, canvas, session)
    session.invoke("sketch.finish")
    settle(qtbot, canvas)
    assert session.mode == "" and not window.dialog_visible("parameters")
    qtbot.mouseClick(toolbar_button(window, "solid", "parameters.change"), LEFT)
    settle(qtbot, canvas)
    assert window.dialog_visible("parameters") and session.mode == ""
    p = panel(window)
    assert p.row("group", "Sketch1") is not None and cell_text(window, "model", "d1", VALUE) == "40 mm"
    replace_cell(qtbot, window, "model", "d1", EXPR, "55")
    settle(qtbot, canvas)
    feature = next(f for f in session.document.features if f.name == "Sketch1")
    assert feature.params["dimensions"][0]["expr"] == "55" and session.document.sketches["Sketch1"].sketch.entities["L1"].length == pytest.approx(55, abs=1e-6)
    assert session.undo.labels()[0][-1] == "Set d1" and session.dirty
    assert ed is not None


def _click_in_prompt(qtbot, button, seen: list) -> None:
    def attempt(tries: int = 0) -> None:
        box = QApplication.activeModalWidget()
        if not isinstance(box, QMessageBox) or box.objectName() != "unsaved_changes":
            if tries < 200:
                QTimer.singleShot(25, lambda: attempt(tries + 1))
            return
        seen.append(box.text())
        qtbot.mouseClick(box.button(button), Qt.MouseButton.LeftButton)

    QTimer.singleShot(0, attempt)


def test_unsaved_changes_prompt_after_a_table_edit(window, canvas, session, qtbot, tmp_path):
    line_sketch(qtbot, window, canvas, session)
    session.invoke("sketch.finish")
    settle(qtbot, canvas)
    session.run("file.save", str(tmp_path / "params.jjcad"))
    assert not session.dirty
    QTest.keyClick(window, Qt.Key.Key_N, CTRL)  # nothing changed since the save: no prompt, a new document
    QApplication.instance().processEvents()
    assert session.document.features == [] and QApplication.activeModalWidget() is None
    session.run("file.open", str(tmp_path / "params.jjcad"))
    settle(qtbot, canvas)
    qtbot.mouseClick(toolbar_button(window, "solid", "parameters.change"), LEFT)
    settle(qtbot, canvas)
    # Dwayne's finding 5: the user parameters keep their creation order through save and reopen, in the table too
    assert list(session.document.parameters) == ["L", "W", "H", "R"]
    assert user_row_names(window) == ["L", "W", "H", "R"]
    replace_cell(qtbot, window, "model", "d1", EXPR, "45")
    assert session.dirty
    qtbot.mouseClick(panel(window).ok_button, LEFT)  # the dialog holds the window until it closes (F10)
    settle(qtbot, canvas)
    seen: list = []
    _click_in_prompt(qtbot, QMessageBox.StandardButton.Discard, seen)
    QTest.keyClick(window, Qt.Key.Key_N, CTRL)
    QApplication.instance().processEvents()
    assert seen == ["Save changes to params.jjcad?"]
    assert session.document.features == [] and session.document.path is None  # Don't Save: a new document
    assert math.isfinite(1.0)


def test_each_value_reads_in_its_row_s_unit_after_change_active_units_to_inch(window, canvas, session, qtbot):
    """X17 (the explore pass's finding 13; Autodesk's Parameters dialog: Unit "Displays the unit type", Value
    "Displays the calculated value based on the expression"): w typed 25 in a millimetre design, and d1, keep the
    Unit mm and read their Value in millimetres once the design is in inches, the Value cell's text on screen as it was."""
    from jjcad.api import SetParameterExpression
    from jjcad.core.units import Unit
    from jjcad.plugins.shell.document_settings import set_unit
    from jjcad.plugins.sketch.parameters_panel import UNIT

    line_sketch(qtbot, window, canvas, session)
    qtbot.mouseClick(toolbar_button(window, "sketch", "parameters.change"), LEFT)
    settle(qtbot, canvas)
    p = panel(window)
    qtbot.mouseClick(p.add_button, LEFT)
    QApplication.instance().processEvents()
    type_text(qtbot, "w")
    focused_key(qtbot, Qt.Key.Key_Tab)
    qtbot.waitUntil(lambda: p.tree.editing == ("draft", "", EXPR), timeout=2000)
    type_text(qtbot, "25")
    focused_key(qtbot, Qt.Key.Key_Return)
    QApplication.instance().processEvents()
    assert (cell_text(window, "user", "w", UNIT), cell_text(window, "user", "w", VALUE)) == ("mm", "25 mm")
    session.push(SetParameterExpression(session.document, "n", "3", unit=""))  # a count, no unit
    p.refresh()
    image, _ratio = grab_cell(window, "user", "w", VALUE, qtbot)
    in_mm = len(light_pixels(image))
    set_unit(session, Unit.INCH)  # Change Active Units (its dialog on the window: test_document_units.py)
    settle(qtbot, canvas)
    assert session.document.display_unit is Unit.INCH and session.document.parameters["w"]["expr"] == "25 mm"
    assert (cell_text(window, "user", "w", UNIT), cell_text(window, "user", "w", VALUE)) == ("mm", "25 mm")
    assert (cell_text(window, "model", "d1", UNIT), cell_text(window, "model", "d1", VALUE)) == ("mm", "40 mm")
    assert (cell_text(window, "user", "n", UNIT), cell_text(window, "user", "n", VALUE)) == ("No unit", "3")  # never read as millimetres
    image, _ratio = grab_cell(window, "user", "w", VALUE, qtbot)
    assert abs(len(light_pixels(image)) - in_mm) <= max(4, in_mm // 10), (len(light_pixels(image)), in_mm)  # "25 mm" still drawn, not "0.9843 in"


def test_enter_on_an_untouched_dimension_of_a_whole_length_draws_the_shortest_number_in_the_expression_cell(window, canvas, session, qtbot):
    """F1 (N1's reading of p2c4's step 15): since X16 Enter on an untouched box keeps what the dimension was made with, and
    that was ``repr(float)``, so Change Parameters read 40.0 where it read 40. Judged on the cell's pixels: the text drawn
    is as wide as 40, where 40.0 overruns it."""
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_line((-50.0, -10.0), (-10.0, -10.0))
    ed.commit("Test geometry")
    settle(qtbot, canvas)
    place_dimension(qtbot, window, canvas, session, (-30, -10), (-30, 5))
    open_box(window)
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas)
    key(qtbot, window, Qt.Key.Key_Escape)
    qtbot.mouseClick(toolbar_button(window, "sketch", "parameters.change"), LEFT)
    settle(qtbot, canvas)
    image, ratio = grab_cell(window, "model", "d1", EXPR, qtbot)
    drawn = [x for x in range(image.width()) if any(image.pixelColor(x, y).lightness() >= 150 for y in range(image.height()))]
    metrics = panel(window).tree.fontMetrics()
    assert drawn and (drawn[-1] - drawn[0]) / ratio <= metrics.horizontalAdvance("40"), (drawn[0], drawn[-1], metrics.horizontalAdvance("40"), metrics.horizontalAdvance("40.0"))
