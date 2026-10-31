"""Phase 2 chunk 6 item X2: Document Settings > Units on the real window (backlog P23).

Fusion's way (Autodesk's support article "How to change units in Fusion", read 2026-10-31): hover Units under the
Browser's Document Settings to show the Change Active Units icon, click it, pick the Unit Type, OK. Real input on
the window (the hover as the enter event and move Qt sends, never the real pointer; the combo box by a press and the
arrow keys, KB B17), verdicts from screen grabs and the Qt controls' text: the dimension's label changes on screen to the
inch value, the model does not move, and Ctrl+Z puts millimetres back.
"""

from __future__ import annotations

import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QEnterEvent, QMouseEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from jjcad.core.document import Document
from jjcad.core.sketch.model import Sketch
from jjcad.core.units import Unit
from jjcad.plugins.sketch.feature import SketchFeature
from tests.ui.sketch.conftest import LEFT, NONE, editor, grab_canvas, key, pixel, settle
from tests.ui.sketch.test_sketch_chunk3_dimensions import painter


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


def label_image(window, canvas, dimension_id: str) -> list[tuple[int, int, int]]:
    image, ratio = grab_canvas(window, canvas)
    box = painter(window).dimension_boxes[dimension_id]
    return [pixel(image, ratio, QPoint(x, y)) for x in range(int(box.left()), int(box.right())) for y in range(int(box.top()), int(box.bottom()))]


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
    before = label_image(window, canvas, "d1")
    row = browser.units_row
    assert row.label.text() == "Units: mm" and not row.change.isVisible()  # the icon shows on hover only

    hover(row)
    qtbot.waitUntil(row.change.isVisible, timeout=2000)
    qtbot.mouseClick(row.change, LEFT)
    dialogs = window.region("command_dialogs")
    assert dialogs.active_command == "document.units"
    dialog = dialogs.active_widget
    assert dialog.unit_type.currentText() == "Millimeter"
    assert [dialog.unit_type.itemText(i) for i in range(dialog.unit_type.count())] == ["Millimeter", "Inch"]
    qtbot.mouseClick(dialog.unit_type, LEFT)  # the list opens; Down and Enter pick Inch (B17)
    QTest.keyClick(QApplication.focusWidget() or dialog.unit_type, Qt.Key.Key_Down)
    QTest.keyClick(QApplication.focusWidget() or dialog.unit_type, Qt.Key.Key_Return)
    qtbot.waitUntil(lambda: dialog.unit_type.currentText() == "Inch", timeout=2000)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas)

    assert dialogs.active_command is None  # OK closed it
    assert session.document.display_unit is Unit.INCH
    row = browser.units_row  # the Browser rebuilt its rows
    assert row.label.text() == "Units: in"
    ed = editor(session)
    dimension = ed.sketch.dimensions["d1"]
    assert dimension.value == pytest.approx(25.4, abs=1e-12) and dimension.expr == "25.4 mm"  # the model as it was
    assert painter(window).text_for(dimension) == "1"
    after = label_image(window, canvas, "d1")
    assert after != before  # the label on screen changed with the unit
    assert session.undo.undo_label() == "Change Active Units to in"

    key(qtbot, window, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    settle(qtbot, canvas)
    assert session.document.display_unit is Unit.MM and browser.units_row.label.text() == "Units: mm"
    assert painter(window).text_for(editor(session).sketch.dimensions["d1"]) == "25.4"
    assert editor(session).sketch.dimensions["d1"].expr == "25.4"
