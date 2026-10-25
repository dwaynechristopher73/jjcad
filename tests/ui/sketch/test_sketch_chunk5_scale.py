"""Phase 2 chunk 5 item 8 on the real window: Scale (reference 6.6, 14.2; U21, U39; P20; departures 40 and 42).
QTest clicks on the Modify panel's button, the canvas, the dialog's selectors and OK, typing into the Scale
Factor field, never the real pointer; the verdicts from screen grabs. The model in detail is
``tests/unit/sketch/test_scale.py``'s."""

from __future__ import annotations

from PySide6.QtWidgets import QApplication, QFormLayout

from tests.ui.sketch.conftest import LEFT, at, click, grab_canvas, has_colour_near, is_sketch_blue, move_to, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk3_dimensions import painter
from tests.ui.sketch.test_sketch_chunk3_value_box import type_text
from tests.ui.sketch.test_sketch_chunk5_fillet import is_grip_amber
from tests.ui.sketch.test_sketch_chunk5_trim import modify_button
from tests.unit.sketch.conftest import rectangle

CORNER = (-30.0, -20.0)  # the square's bottom-left corner, the point scaled about
SIDE = 20.0


def dialogs(window):
    return window.region("command_dialogs")


def mids(side: float):
    """The midpoints of a square's four sides from CORNER, 2.5 mm off the grid lines (KB B6)."""
    x0, y0 = CORNER
    return [(x0 + side / 2 + 2.5, y0), (x0 + side, y0 + side / 2 + 2.5), (x0 + side / 2 + 2.5, y0 + side), (x0, y0 + side / 2 + 2.5)]


def test_scale_a_square_by_2_about_its_corner_by_real_input_draws_it_twice_the_size_and_closes_the_dialog(window, canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, canvas, session)
    rectangle(ed.sketch, CORNER[0], CORNER[1], SIDE, SIDE)  # L1 bottom, L2 right, L3 top, L4 left
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    assert all(has_colour_near(image, ratio, at(canvas, session, *m), is_sketch_blue, 1) for m in mids(SIDE))
    assert not any(has_colour_near(image, ratio, at(canvas, session, *m), is_sketch_blue, 1) for m in mids(2 * SIDE)[1:3])  # nothing at twice the size yet
    qtbot.mouseClick(modify_button(window, "sketch.scale"), LEFT)  # the Modify panel's Scale (no key, reference 11)
    QApplication.instance().processEvents()
    assert ed.tool_id == "scale"
    dialog = dialogs(window).active_widget
    assert dialog is not None and dialog.objectName() == "scale_dialog"
    labels = [dialog.form.itemAt(i, QFormLayout.ItemRole.LabelRole).widget().text() for i in range(dialog.form.rowCount())]
    assert labels == ["Entities", "Point", "Scale Factor"]  # U21's labels
    assert dialog.entities.isChecked() and dialog.factor.text() == "1"
    for m in mids(SIDE):
        click(qtbot, canvas, at(canvas, session, *m))
    assert sorted(ed.tool.entities) == ["L1", "L2", "L3", "L4"] and dialog.entities.text() == "4 selected"
    qtbot.mouseClick(dialog.point, LEFT)
    assert dialog.point.isChecked() and not dialog.entities.isChecked()
    click(qtbot, canvas, at(canvas, session, *CORNER))
    assert ed.tool.point_ref == "L1.start" and dialog.point.text() == "This line's start"
    qtbot.mouseClick(dialog.factor, LEFT)
    dialog.factor.selectAll()
    type_text(qtbot, "2")
    assert ed.tool.factor == 2.0 and len(ed.tool.preview) == 4
    settle(qtbot, canvas, 3)
    grip = painter(window).grip_rects.get("factor")
    assert grip is not None, "no factor grip drawn"
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, grip.center().toPoint(), is_grip_amber, 1), "the grip's pixels are not there"
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert ed.tool is None and dialogs(window).active_widget is None  # one-shot: OK closes the dialog and the tool (14.2)
    s = ed.sketch
    assert s.entities["L3"].start == (CORNER[0] + 2 * SIDE, CORNER[1] + 2 * SIDE) and s.entities["L1"].start == CORNER
    assert sorted(c.type for c in s.constraints.values()) == ["coincident"] * 4 + ["horizontal"] * 2 + ["vertical"] * 2
    move_to(canvas, at(canvas, session, -60.0, 40.0))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    for m in mids(2 * SIDE):
        assert has_colour_near(image, ratio, at(canvas, session, *m), is_sketch_blue, 1), f"no side drawn at {m}"
    assert not has_colour_near(image, ratio, at(canvas, session, CORNER[0] + SIDE / 2 + 2.5, CORNER[1] + SIDE), is_sketch_blue, 1), "the old top side is still drawn"
