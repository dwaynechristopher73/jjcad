"""Phase 2 chunk 5 item 6 on the real window: Mirror (reference 7, 9.2, 14.2, 14.13; departures 40 and 42). QTest
clicks on the Create panel's button, the canvas and the dialog's selectors and OK, never the real pointer; the
verdicts from screen grabs. The geometry in detail is ``tests/unit/sketch/test_mirror.py``'s."""

from __future__ import annotations

from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QApplication

from jjcad.core.sketch.badges import badge_rects
from tests.ui.sketch.conftest import LEFT, at, click, grab_canvas, has_colour_near, is_sketch_blue, move_to, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk3_dimensions import is_dimension_grey, painter
from tests.ui.sketch.test_sketch_chunk5_trim import modify_button

LINES = (((-25.0, -15.0), (-10.0, -15.0)), ((-25.0, -5.0), (-12.5, 5.0)), ((-20.0, 10.0), (-7.5, 15.0)))  # L1 to L3


def middle(a, b):
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


def test_three_lines_mirrored_about_a_vertical_construction_line_by_real_input_show_the_copies_and_their_symmetry_badges(window, canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, canvas, session)
    for a, b in LINES:
        ed.sketch.add_line(a, b)
    ed.sketch.add_line((0.0, -22.5), (0.0, 22.5), linetype="construction")  # L4, the mirror line
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    mirrored = [middle((-a[0], a[1]), (-b[0], b[1])) for a, b in LINES]
    image, ratio = grab_canvas(window, canvas)
    assert not any(has_colour_near(image, ratio, at(canvas, session, *m), is_sketch_blue, 1) for m in mirrored)  # nothing there yet
    qtbot.mouseClick(modify_button(window, "sketch.mirror"), LEFT)  # the Create panel's Mirror (it has no key, reference 11)
    QApplication.instance().processEvents()
    assert ed.tool_id == "mirror"
    dialog = window.region("command_dialogs").active_widget
    assert dialog is not None and dialog.objectName() == "mirror_dialog"
    assert dialog.objects.isChecked() and dialog.objects.text() == "Select"  # the Objects selector first (nothing was selected)
    for a, b in LINES:
        click(qtbot, canvas, at(canvas, session, *middle(a, b)))
    assert ed.tool.objects == ["L1", "L2", "L3"] and dialog.objects.text() == "3 selected"
    qtbot.mouseClick(dialog.line, LEFT)  # the Mirror Line selector
    assert dialog.line.isChecked() and not dialog.objects.isChecked()
    click(qtbot, canvas, at(canvas, session, 0.0, -20.0))
    assert ed.tool.line_id == "L4" and dialog.line.text() == "1 selected" and len(ed.tool.preview) == 3
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert ed.tool is None and window.region("command_dialogs").active_widget is None  # one-shot: OK closes the dialog and the tool (14.2)
    symmetries = [c for c in ed.sketch.constraints.values() if c.type == "symmetric"]
    assert sorted(c.refs[0] for c in symmetries) == ["L1", "L2", "L3"] and all(c.refs[2] == "L4" for c in symmetries)
    move_to(canvas, at(canvas, session, -40.0, 30.0))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    for m in mirrored:
        assert has_colour_near(image, ratio, at(canvas, session, *m), is_sketch_blue, 1), f"no mirrored line drawn at {m}"
    for a, b in LINES:
        assert has_colour_near(image, ratio, at(canvas, session, *middle(a, b)), is_sketch_blue, 1), "an original line is gone"
    rects = badge_rects(ed.sketch, painter(window)._project)
    for constraint in symmetries:
        copy = constraint.refs[1]
        anchor, rect = next((a, r) for a, r in rects if a.constraint_id == constraint.id and a.badge == "symmetric" and abs(a.at[0] - mirrored[int(constraint.refs[0][1:]) - 1][0]) < 1e-6)
        centre = QPoint(round((rect[0] + rect[2]) / 2), round((rect[1] + rect[3]) / 2))
        assert has_colour_near(image, ratio, centre, is_dimension_grey, 6), f"no Symmetry badge beside {copy}"
