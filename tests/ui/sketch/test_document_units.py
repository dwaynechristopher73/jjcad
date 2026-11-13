"""Phase 2 chunk 6 item X2: Document Settings > Units on the real window (backlog P23).

Fusion's way (Autodesk's support article "How to change units in Fusion", read 2026-10-31): hover Units under the
Browser's Document Settings to show the Change Active Units icon, click it, pick the Unit Type, OK. Real input on
the window (the hover as the enter event and move Qt sends, never the real pointer; the combo box by a press and the
arrow keys, KB B17), verdicts from screen grabs and the Qt controls' text: the dimension's label changes on screen to the
inch value, the model does not move, and Ctrl+Z puts millimetres back.
"""

from __future__ import annotations

import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, QRectF, Qt
from PySide6.QtGui import QEnterEvent, QMouseEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox

from jjcad.core.document import Document
from jjcad.core.sketch.model import Sketch
from jjcad.core.units import Unit
from jjcad.plugins.sketch.feature import SketchFeature
from tests.ui.sketch.conftest import LEFT, NONE, editor, grab_canvas, key, pixel, settle
from tests.ui.sketch.test_sketch_chunk3_dimensions import is_dimension_grey, painter
from tests.ui.test_unsaved import _click_in_prompt


def inch_line_document() -> Document:
    """One line 25.4 mm long, dimensioned ``25.4`` as typed in millimetres."""
    doc = Document()
    sketch = Sketch()
    line = sketch.add_line((-12.7, 0.0), (12.7, 0.0))
    sketch.add_constraint("horizontal", [line.id])
    sketch.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 25.4, expr="25.4", dimension_id="d1")
    doc.add_feature(SketchFeature("Sketch1", sketch.to_params()))
    doc.regenerate()
    return doc


def hover(widget) -> None:
    """The pointer entering ``widget`` and moving over it: the enter event and the move Qt sends a widget the
    pointer comes over, sent as the sketch tests send their moves (``move_to``), the real pointer still."""
    centre = QPointF(widget.rect().center())
    QApplication.sendEvent(
        widget, QEnterEvent(centre, QPointF(widget.mapTo(widget.window(), widget.rect().center())), QPointF(widget.mapToGlobal(widget.rect().center())))
    )
    QApplication.sendEvent(
        widget,
        QMouseEvent(QEvent.Type.MouseMove, centre, QPointF(widget.mapToGlobal(widget.rect().center())), Qt.MouseButton.NoButton, Qt.MouseButton.NoButton, NONE),
    )
    QApplication.instance().processEvents()


def screen_pixels(window, widget) -> list[tuple[int, int, int]]:
    """``widget``'s place on a screen grab of the window (what is shown there, not the widget's own paint)."""
    top_left = widget.mapTo(window, QPoint(0, 0))
    image = window.screen().grabWindow(window.winId(), top_left.x(), top_left.y(), widget.width(), widget.height()).toImage()
    return [(c.red(), c.green(), c.blue()) for c in (image.pixelColor(x, y) for x in range(image.width()) for y in range(image.height()))]


def lightest(pixels) -> int:
    """The lightest pixel's lightest channel: how strongly an empty box's outline is drawn on the dark panel (since
    F15 a live one's is light, a greyed one's fainter)."""
    return max(max(p) for p in pixels)


def icon_pixels(window, button) -> int:
    """Light pixels (the icon's strokes, drawn in the theme's text colour) at the button's place on screen; the row's
    hover shading is dark, so it adds none."""
    return sum(1 for r, g, b in screen_pixels(window, button) if min(r, g, b) >= 150)


def row_ink_columns(window, row) -> int:
    """Columns of light text pixels in a fixed rectangle, the Units row less its button, on a screen grab: shorter
    text, fewer; nothing drawn there, none (X2's review, round 2: compared by content, not by the label's own size)."""
    top_left = row.mapTo(window, QPoint(0, 0))
    width = row.width() - row.change.width() - 4
    image = window.screen().grabWindow(window.winId(), top_left.x(), top_left.y(), width, row.height()).toImage()
    return sum(
        1 for x in range(image.width()) if any(min(c.red(), c.green(), c.blue()) >= 150 for c in (image.pixelColor(x, y) for y in range(image.height())))
    )


def ink_columns(window, canvas, box) -> int:
    """How many pixel columns of ``box`` (a fixed rectangle on the canvas) hold label glyphs: shorter text, fewer."""
    image, ratio = grab_canvas(window, canvas)
    return sum(
        1
        for x in range(int(box.left()), int(box.right()))
        if any(is_dimension_grey(pixel(image, ratio, QPoint(x, y))) for y in range(int(box.top()), int(box.bottom())))
    )


def test_change_active_units_from_the_browser_shows_lengths_in_inches_and_ctrl_z_puts_millimetres_back(window, canvas, session, qtbot):
    session.set_document(inch_line_document())
    session.undo.clear()
    settle(qtbot, canvas)
    browser = window.region("browser")
    item = browser.sketch_item("Sketch1")
    rect = browser.tree.visualItemRect(item)
    qtbot.mouseClick(browser.tree.viewport(), LEFT, NONE, rect.center())
    qtbot.mouseDClick(browser.tree.viewport(), LEFT, NONE, rect.center())
    settle(qtbot, canvas)
    ed = editor(session)
    dimension = ed.sketch.dimensions["d1"]
    assert painter(window).text_for(dimension) == "25.4"
    box = QRectF(painter(window).dimension_boxes["d1"]).adjusted(-20, 0, 20, 0)  # a fixed rectangle round the label
    wide = ink_columns(window, canvas, box)
    row = browser.units_row
    assert row.label.text() == "Units: mm" and not row.change.isVisible()  # the icon shows on hover only
    point = row.mapTo(browser.tree.viewport(), row.rect().center())
    under = browser.tree.viewport().childAt(point)
    assert under is row or row.isAncestorOf(under), under  # the row is what the pointer meets at its place
    mm_text = row_ink_columns(window, row)
    assert mm_text > 0
    assert icon_pixels(window, row.change) == 0  # no icon drawn before the hover

    hover(row)
    qtbot.waitUntil(lambda: icon_pixels(window, row.change) >= 10, timeout=1000)  # the icon drawn on screen
    qtbot.mouseClick(row.change, LEFT)
    dialogs = window.region("command_dialogs")
    assert dialogs.active_command == "document.units"
    dialog = dialogs.active_widget
    assert dialog.unit_type.currentText() == "Millimeter"
    assert [dialog.unit_type.itemText(i) for i in range(dialog.unit_type.count())] == ["Centimeter", "Millimeter", "Meter", "Inch", "Foot"]  # Fusion's list (N26)
    assert not dialog.set_default.isChecked()  # Set as Default starts unticked: this design only
    # Millimeter is the default already: the box is greyed, as Autodesk's picture has it (Confirm row U104), and a click leaves it empty
    qtbot.waitUntil(lambda: len(set(screen_pixels(window, dialog.set_default))) > 1, timeout=1000)  # the box is drawn
    greyed = screen_pixels(window, dialog.set_default)
    qtbot.mouseClick(dialog.set_default, LEFT, NONE, QPoint(8, dialog.set_default.height() // 2))
    assert not dialog.set_default.isChecked() and screen_pixels(window, dialog.set_default) == greyed
    qtbot.mouseClick(dialog.unit_type, LEFT)  # the list opens; Down twice and Enter pick Inch (B17)
    for _ in range(2):  # Millimeter, Meter, Inch: Fusion's order (N26)
        QTest.keyClick(QApplication.focusWidget() or dialog.unit_type, Qt.Key.Key_Down)
    QTest.keyClick(QApplication.focusWidget() or dialog.unit_type, Qt.Key.Key_Return)
    qtbot.waitUntil(lambda: dialog.unit_type.currentText() == "Inch", timeout=2000)
    # another unit chosen: the box is live, its outline drawn stronger than the greyed one's (a light line on the dark panel since F15), and still empty
    qtbot.waitUntil(lambda: lightest(screen_pixels(window, dialog.set_default)) > lightest(greyed) + 30, timeout=1000)
    assert not dialog.set_default.isChecked()
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas)

    assert dialogs.active_command is None  # OK closed it
    assert session.preferences.get("default_design_unit") == "mm"  # the box unticked: new designs start as before
    assert session.document.display_unit is Unit.INCH
    row = browser.units_row  # the Browser rebuilt its rows
    assert row.label.text() == "Units: in"
    qtbot.waitUntil(lambda: 0 < row_ink_columns(window, row) < mm_text, timeout=1000)  # "Units: in", shorter, drawn in its place
    ed = editor(session)
    dimension = ed.sketch.dimensions["d1"]
    assert dimension.value == pytest.approx(25.4, abs=1e-12) and dimension.expr == "25.4 mm"  # the model as it was
    assert painter(window).text_for(dimension) == "1"
    qtbot.waitUntil(lambda: 0 < ink_columns(window, canvas, box) < wide, timeout=1000)  # "1" drawn where "25.4" was, on screen
    assert session.undo.undo_label() == "Change Active Units to in"

    key(qtbot, window, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    settle(qtbot, canvas)
    assert session.document.display_unit is Unit.MM and browser.units_row.label.text() == "Units: mm"
    assert painter(window).text_for(editor(session).sketch.dimensions["d1"]) == "25.4"
    assert editor(session).sketch.dimensions["d1"].expr == "25.4"
    qtbot.waitUntil(lambda: ink_columns(window, canvas, box) == wide, timeout=1000)  # "25.4" back on screen


@pytest.mark.parametrize("where", ["dialog", "canvas", "sketch"])
def test_esc_closes_change_active_units_wherever_the_keyboard_is_and_changes_nothing(window, canvas, session, qtbot, where):
    """X17 (the explore pass's finding 8; KB 06-user-manual-b 12.1 Common mistakes: "Cancel, Esc or the panel's x
    close the dialog and change nothing"; FUSION-REFERENCE section 11, Esc ends the command): Inch picked, then Esc
    with the keyboard on the dialog's list, on the canvas, or on the canvas of an open sketch, which Esc never leaves."""
    session.set_document(inch_line_document())
    session.undo.clear()
    settle(qtbot, canvas)
    browser = window.region("browser")
    if where == "sketch":
        rect = browser.tree.visualItemRect(browser.sketch_item("Sketch1"))
        qtbot.mouseClick(browser.tree.viewport(), LEFT, NONE, rect.center())
        qtbot.mouseDClick(browser.tree.viewport(), LEFT, NONE, rect.center())
        settle(qtbot, canvas)
        assert session.mode == "sketch"
    row = browser.units_row
    mm_text = row_ink_columns(window, row)
    hover(row)
    qtbot.waitUntil(lambda: row.change.isVisible(), timeout=1000)
    qtbot.mouseClick(row.change, LEFT)
    dialogs = window.region("command_dialogs")
    assert dialogs.active_command == "document.units"
    dialog = dialogs.active_widget
    qtbot.mouseClick(dialog.unit_type, LEFT)  # the list opens; Down twice and Enter pick Inch (B17)
    for _ in range(2):  # Millimeter, Meter, Inch: Fusion's order (N26)
        QTest.keyClick(QApplication.focusWidget() or dialog.unit_type, Qt.Key.Key_Down)
    QTest.keyClick(QApplication.focusWidget() or dialog.unit_type, Qt.Key.Key_Return)
    qtbot.waitUntil(lambda: dialog.unit_type.currentText() == "Inch", timeout=2000)
    if where != "dialog":
        qtbot.mouseClick(canvas, LEFT, NONE, QPoint(30, 30))  # the canvas takes the keyboard, away from the geometry
        settle(qtbot, canvas)
    QTest.keyClick(QApplication.focusWidget() or window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    assert dialogs.active_command is None, f"the dialog stayed open (Esc on {QApplication.focusWidget()})"
    assert session.document.display_unit is Unit.MM and session.undo.labels() == ([], [])
    assert browser.units_row.label.text() == "Units: mm" and row_ink_columns(window, browser.units_row) == mm_text  # "Units: mm" still on screen
    assert session.mode == ("sketch" if where == "sketch" else "")


def test_centimetres_with_set_as_default_show_lengths_in_cm_and_a_new_design_starts_in_cm(window, canvas, session, qtbot):
    """Chunk 6b item N26 (backlog P33): Fusion's Unit Type list and its Set as Default box. Centimeter picked with Set as
    Default ticked: the 25.4 mm line's dimension reads 2.54 on screen, the Browser's row 'Units: cm'; Ctrl+N: the new
    design starts in centimetres (the preference ``default_design_unit``)."""
    session.set_document(inch_line_document())
    session.undo.clear()
    settle(qtbot, canvas)
    browser = window.region("browser")
    rect = browser.tree.visualItemRect(browser.sketch_item("Sketch1"))
    qtbot.mouseClick(browser.tree.viewport(), LEFT, NONE, rect.center())
    qtbot.mouseDClick(browser.tree.viewport(), LEFT, NONE, rect.center())
    settle(qtbot, canvas)
    box = QRectF(painter(window).dimension_boxes["d1"]).adjusted(-20, 0, 20, 0)

    def ink_pattern() -> tuple[bool, ...]:
        """Which columns of the label's box hold glyphs: "2.54" has as many characters as "25.4", so its pattern, not its width, tells them apart."""
        image, ratio = grab_canvas(window, canvas)
        return tuple(
            any(is_dimension_grey(pixel(image, ratio, QPoint(x, y))) for y in range(int(box.top()), int(box.bottom())))
            for x in range(int(box.left()), int(box.right()))
        )

    before = ink_pattern()
    assert any(before)
    try:
        row = browser.units_row
        hover(row)
        qtbot.waitUntil(lambda: row.change.isVisible(), timeout=1000)
        qtbot.mouseClick(row.change, LEFT)
        dialog = window.region("command_dialogs").active_widget
        qtbot.mouseClick(dialog.unit_type, LEFT)  # the list opens; Up and Enter pick Centimeter, first in Fusion's list
        QTest.keyClick(QApplication.focusWidget() or dialog.unit_type, Qt.Key.Key_Up)
        QTest.keyClick(QApplication.focusWidget() or dialog.unit_type, Qt.Key.Key_Return)
        qtbot.waitUntil(lambda: dialog.unit_type.currentText() == "Centimeter", timeout=2000)
        qtbot.mouseClick(dialog.set_default, LEFT, NONE, QPoint(8, dialog.set_default.height() // 2))
        assert dialog.set_default.isChecked()
        qtbot.mouseClick(dialog.ok, LEFT)
        settle(qtbot, canvas)
        assert session.document.display_unit is Unit.CM and session.preferences.get("default_design_unit") == "cm"
        assert painter(window).text_for(editor(session).sketch.dimensions["d1"]) == "2.54"
        qtbot.waitUntil(lambda: browser.units_row.label.text() == "Units: cm", timeout=1000)
        qtbot.waitUntil(lambda: any(ink_pattern()) and ink_pattern() != before, timeout=1000)  # "2.54" drawn where "25.4" was
        cm_text = row_ink_columns(window, browser.units_row)
        assert cm_text > 0
        key(qtbot, window, Qt.Key.Key_Escape)  # out of the sketch
        settle(qtbot, canvas)
        seen: list = []
        _click_in_prompt(qtbot, QMessageBox.StandardButton.Discard, seen)  # the changed design asks first: Don't Save
        key(qtbot, window, Qt.Key.Key_N, Qt.KeyboardModifier.ControlModifier)  # a new design
        settle(qtbot, canvas)
        assert seen and seen[0][1] == "Don't Save"
        assert session.document.display_unit is Unit.CM
        qtbot.waitUntil(lambda: browser.units_row.label.text() == "Units: cm" and row_ink_columns(window, browser.units_row) == cm_text, timeout=1000)
    finally:
        session.preferences.set("default_design_unit", "mm")  # as it was
