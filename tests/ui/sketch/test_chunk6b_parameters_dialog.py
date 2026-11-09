"""Item F10, decision 230: Change Parameters opens as Fusion's Parameters dialog, a window of its own over the canvas, not
docked in the right column; the design updates behind it as a parameter is edited (Automatic Compute, on by default); it is
closed before other design work goes on (modal); OK applies what waits and closes it. Real clicks on the toolbar button, the
table and OK, judged on the screen's pixels and the model. Before F10 (chunk 6b item N12) the right column opened out for the
table and went back when it closed; the column now stays as it is.
"""

from __future__ import annotations

import ctypes
import math

import pytest
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QTreeWidget
from pytestqt.exceptions import TimeoutError as QtTimeoutError

from jjcad.api import SetParameterExpression
from jjcad.plugins.sketch.parameters_panel import EXPR, VALUE
from tests.ui.sketch.conftest import CTRL, LEFT, NONE, at, draw_lines, editor, full_status, is_sketch_blue, settle, start_sketch_on_xy
from tests.ui.sketch.test_chunk6b_status_words import grab
from tests.ui.sketch.test_sketch_chunk3_parameters import cell_text, grab_cell, line_sketch, open_cell, panel, replace_cell, toolbar_button
from tests.ui.sketch.test_sketch_chunk3_value_box import focused_key, type_text


def screen_at(widget, rect: QRect):
    """The screen's pixels over ``rect`` of ``widget`` (whatever window stands there)."""
    top_left = widget.mapToGlobal(rect.topLeft())
    return QGuiApplication.primaryScreen().grabWindow(0, top_left.x(), top_left.y(), rect.width(), rect.height()).toImage()


def open_dialog(window, canvas, qtbot, tab: str):
    qtbot.mouseClick(toolbar_button(window, tab, "parameters.change"), LEFT)
    settle(qtbot, canvas, 3)
    qtbot.waitUntil(lambda: window.dialog_visible("parameters"), timeout=2000)
    dialog = window.dialogs["parameters"]
    qtbot.waitExposed(dialog)
    return dialog


def click_ok(window, canvas, qtbot) -> None:
    qtbot.mouseClick(panel(window).ok_button, LEFT)
    settle(qtbot, canvas, 3)


def test_change_parameters_opens_its_own_window_over_the_canvas_and_the_column_stays(window, canvas, session, qtbot):
    """The dialog on the screen over the middle of the canvas (the screen's pixels there change, and change again when
    OK takes it away); the right column and the canvas keep their places and widths (their geometry: a band of the
    screen's pixels beside the dialog changed with the run, the window's layout and the shadow Windows draws round it)."""
    settle(qtbot, canvas, 3)
    width = canvas.width()
    column = window.docks["command_dialogs"].geometry()
    middle = QRect(canvas.width() // 2 - 30, canvas.height() // 2 - 30, 60, 60)
    under = screen_at(canvas, middle)
    dialog = open_dialog(window, canvas, qtbot, "solid")
    assert dialog.isWindow() and dialog.windowTitle() == "Parameters" and panel(window).window() is dialog
    assert "parameters" not in window.docks, "the table is still docked in the right column"
    # over the canvas: the dialog's frame inside the canvas's span, its middle on the canvas's middle
    frame = dialog.frameGeometry()
    host = QRect(canvas.mapToGlobal(QPoint(0, 0)), canvas.size())
    assert host.contains(frame.center(), True) and abs(frame.center().x() - host.center().x()) <= 2, (frame, host)
    qtbot.waitUntil(lambda: screen_at(canvas, middle) != under, timeout=1000)  # the screen shows the dialog over the canvas
    over = screen_at(canvas, middle)
    assert canvas.width() == width and window.docks["command_dialogs"].geometry() == column, "the right column moved for the table"
    click_ok(window, canvas, qtbot)
    assert not window.dialog_visible("parameters") and canvas.width() == width and window.docks["command_dialogs"].geometry() == column
    qtbot.waitUntil(lambda: screen_at(canvas, middle) != over, timeout=1000)  # the dialog gone from the screen


def test_the_dialog_takes_the_window_until_it_closes(window, canvas, session, qtbot):
    """Decision 230: "it cannot be up at the same time" as other design work: a click on the window's toolbar starts
    nothing while the dialog is open; after OK the same click does."""
    line_sketch(qtbot, window, canvas, session)
    session.invoke("sketch.finish")
    settle(qtbot, canvas)
    open_dialog(window, canvas, qtbot, "solid")
    create = toolbar_button(window, "solid", "sketch.create")
    at = create.mapTo(window, create.rect().center())
    # through the window's own input path, as the system's clicks come (QTest's widget overload hands the event to the
    # button itself, past any dialog); Windows also holds the window disabled, so no real click or key reaches it
    QTest.mouseClick(window.windowHandle(), LEFT, NONE, at)
    settle(qtbot, canvas, 3)
    assert not canvas.scene.origin_planes_shown and window.dialog_visible("parameters"), "a toolbar click went past the open dialog"
    assert QApplication.activeModalWidget() is window.dialogs["parameters"]
    assert not ctypes.windll.user32.IsWindowEnabled(int(window.winId())), "the window takes input while the dialog is open"
    click_ok(window, canvas, qtbot)
    assert ctypes.windll.user32.IsWindowEnabled(int(window.winId()))
    QTest.mouseClick(window.windowHandle(), LEFT, NONE, at)
    settle(qtbot, canvas, 3)
    qtbot.waitUntil(lambda: canvas.scene.origin_planes_shown, timeout=1000)  # Create Sketch's planes, the dialog closed


def sketch_blue_on_screen(canvas, session, x: float, y: float) -> bool:
    """The screen shows the sketch's blue within 3 px of the sketch point (x, y) mm, whatever window stands there."""
    g = canvas.mapToGlobal(at(canvas, session, x, y))
    image = QGuiApplication.primaryScreen().grabWindow(0, g.x() - 3, g.y() - 3, 7, 7).toImage()
    return any(is_sketch_blue(image.pixelColor(i, j).getRgb()[:3]) for i in range(image.width()) for j in range(image.height()))


def along(a, b, t: float) -> tuple[float, float]:
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t


def off_segment(p, a, b) -> float:
    """Millimetres from point p to the segment a-b."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.dist(p, along(a, b, t))


def test_the_design_updates_behind_the_dialog_as_a_parameter_is_edited(window, canvas, session, qtbot):
    """Automatic Compute, on by default: d1 typed as 25 in its Model Parameters row redraws the line 25 mm long on the
    screen while the dialog is still open. The dialog is moved clear of the line first (where it stands is not what this
    tests): the line's old far stretch turns to background and its new length stays drawn, judged on the screen's pixels."""
    line_sketch(qtbot, window, canvas, session)
    dialog = open_dialog(window, canvas, qtbot, "sketch")
    assert panel(window).auto.isChecked() and panel(window).auto.text() == "Automatic Compute"
    right = canvas.mapToGlobal(QPoint(canvas.width(), 0))
    dialog.move(right.x() - 40, dialog.frameGeometry().y())
    settle(qtbot, canvas, 3)
    line = editor(session).sketch.entities["L1"]
    a0, b0 = tuple(line.start), tuple(line.end)
    assert all(sketch_blue_on_screen(canvas, session, *along(a0, b0, t)) for t in (0.1, 0.5, 0.9)), "the line is not on the screen beside the dialog"
    replace_cell(qtbot, window, "model", "d1", EXPR, "25")
    settle(qtbot, canvas, 3)
    line = editor(session).sketch.entities["L1"]
    assert dialog.isVisible() and line.length == pytest.approx(25, abs=1e-6)
    a1, b1 = tuple(line.start), tuple(line.end)
    gone = [p for p in (along(a0, b0, t / 20) for t in range(1, 20)) if off_segment(p, a1, b1) > 4]
    assert len(gone) >= 3, (a0, b0, a1, b1)
    qtbot.waitUntil(lambda: not any(sketch_blue_on_screen(canvas, session, *p) for p in gone), timeout=1000)  # redrawn behind the open dialog
    assert sketch_blue_on_screen(canvas, session, *along(a1, b1, 0.5)), "the 25 mm line is not drawn"
    click_ok(window, canvas, qtbot)


def differing(a, b, step: int = 40) -> int:
    """Pixels of two same-sized images that differ by more than ``step`` in a channel (a size mismatch counts all)."""
    if a.size() != b.size():
        return max(a.width() * a.height(), b.width() * b.height())
    return sum(
        1
        for y in range(a.height())
        for x in range(a.width())
        if max(abs(u - v) for u, v in zip(a.pixelColor(x, y).getRgb()[:3], b.pixelColor(x, y).getRgb()[:3])) > step
    )


def test_a_driven_row_reads_the_design_as_it_now_stands_after_each_automatic_update(window, canvas, session, qtbot):
    """Item F13 (S96, p2c3 step 5; decision 230: Automatic Update "automatically updates the design in the background as
    you edit parameters"): ``width`` typed as 3 in, ``d1 = width / 2`` grows the side to 38.1 mm behind the dialog and the
    driven ``d2``, the same side's length, reads (38.1 mm) on the screen with it, not the (25.4 mm) it read before. Judged
    on the screen's pixels against the Value cell of a driven row that measures 38.1 mm from the start (``d4`` on a second
    line that ``d3`` holds at 38.1): the two cells match, and did not before the edit."""
    ed = line_sketch(qtbot, window, canvas, session)  # L1, 40 mm, with d1 driving
    session.push(SetParameterExpression(session.document, "width", "2 in", unit="mm"))
    ed = editor(session)
    assert ed.set_dimension_expression("d1", "width / 2")
    ed.add_dimension("distance", ["L1.start", "L1.end"], text_offset=(0.0, -8.0), driven=True)  # d2, the same side
    draw_lines(qtbot, canvas, session, [(-50, 15), (-20, 15)], window=window)
    ed = editor(session)
    ed.add_dimension("distance", ["L2.start", "L2.end"], text_offset=(0.0, 8.0))
    assert ed.set_dimension_expression("d3", "38.1")
    ed.add_dimension("distance", ["L2.start", "L2.end"], text_offset=(0.0, 16.0), driven=True)  # d4: (38.1 mm) from the start
    settle(qtbot, canvas)
    ed = editor(session)
    assert ed.sketch.dimensions["d2"].driven and ed.sketch.dimensions["d4"].driven and not ed.sketch.dimensions["d3"].driven
    dialog = open_dialog(window, canvas, qtbot, "sketch")
    assert panel(window).auto.isChecked()
    reference, _ratio = grab_cell(window, "model", "d4", VALUE, qtbot)
    before, _ratio = grab_cell(window, "model", "d2", VALUE, qtbot)
    assert differing(before, reference) >= 10, "the driven side's (25.4 mm) reads the same as (38.1 mm) on the screen"
    replace_cell(qtbot, window, "user", "width", EXPR, "3 in")
    settle(qtbot, canvas, 3)
    assert dialog.isVisible() and editor(session).sketch.entities["L1"].length == pytest.approx(38.1, abs=1e-6)
    assert cell_text(window, "model", "d1", VALUE) == "38.1 mm"
    try:
        qtbot.waitUntil(lambda: differing(grab_cell(window, "model", "d2", VALUE, qtbot)[0], reference) <= 2, timeout=1000)
    except QtTimeoutError:
        pytest.fail(f"the driven d2 reads {cell_text(window, 'model', 'd2', VALUE)!r} beside the side drawn 38.1 mm long")
    click_ok(window, canvas, qtbot)


def test_ok_on_a_cell_being_edited_with_a_refused_value_keeps_the_dialog_and_its_words(window, canvas, session, qtbot):
    """The review's major 1: OK takes the open cell first; refused, the dialog stays open with the refusal under the table
    and on the status bar, as a refused value keeps any dialog (F4), and d1 keeps 40."""
    line_sketch(qtbot, window, canvas, session)
    open_dialog(window, canvas, qtbot, "sketch")
    p = panel(window)
    quiet = grab(window, p.message)
    open_cell(qtbot, window, "model", "d1", EXPR)
    focused_key(qtbot, Qt.Key.Key_A, CTRL)
    type_text(qtbot, "nothing")
    click_ok(window, canvas, qtbot)
    assert window.dialog_visible("parameters"), "OK closed the dialog on a refused value"
    assert full_status(window) == "nothing is not a parameter or dimension name", full_status(window)
    qtbot.waitUntil(lambda: grab(window, p.message) != quiet, timeout=1000)  # the words drawn under the table
    assert editor(session).sketch.dimensions["d1"].expr == "40" and cell_text(window, "model", "d1", EXPR) == "40"
    click_ok(window, canvas, qtbot)  # nothing refused now: OK closes
    assert not window.dialog_visible("parameters")


def test_ok_with_a_refused_waiting_edit_keeps_the_dialog_and_the_edit_waiting(window, canvas, session, qtbot):
    """The review's major 3: Automatic Compute off, `nothing` waits in d1; OK applies it, it is refused, and the dialog
    stays open with the refusal under the table and the edit still waiting in italics."""
    line_sketch(qtbot, window, canvas, session)
    open_dialog(window, canvas, qtbot, "sketch")
    p = panel(window)
    qtbot.mouseClick(p.auto, LEFT, NONE, QPoint(8, p.auto.height() // 2))
    replace_cell(qtbot, window, "model", "d1", EXPR, "nothing")
    assert p.pending
    quiet = grab(window, p.message)
    click_ok(window, canvas, qtbot)
    assert window.dialog_visible("parameters"), "OK closed the dialog on a refused waiting edit"
    assert full_status(window) == "nothing is not a parameter or dimension name", full_status(window)
    qtbot.waitUntil(lambda: grab(window, p.message) != quiet, timeout=1000)  # the refusal drawn under the table
    assert p.pending and p.row("model", "d1").font(EXPR).italic() and editor(session).sketch.dimensions["d1"].expr == "40"


def test_ok_applies_the_edits_that_wait_and_esc_closes_keeping_them(window, canvas, session, qtbot):
    """Automatic Compute off: an edit waits in italics; Esc closes the dialog with it still waiting; OK applies it and
    closes ("Click OK.", Autodesk's "Create or edit parameters")."""
    line_sketch(qtbot, window, canvas, session)
    open_dialog(window, canvas, qtbot, "sketch")
    p = panel(window)
    qtbot.mouseClick(p.auto, LEFT, NONE, QPoint(8, p.auto.height() // 2))
    assert not p.auto.isChecked()
    replace_cell(qtbot, window, "model", "d1", EXPR, "30")
    assert p.pending and editor(session).sketch.dimensions["d1"].expr == "40"
    qtbot.keyClick(p.tree, Qt.Key.Key_Escape)
    settle(qtbot, canvas, 3)
    assert not window.dialog_visible("parameters") and editor(session).sketch.dimensions["d1"].expr == "40"
    open_dialog(window, canvas, qtbot, "sketch")
    assert cell_text(window, "model", "d1", EXPR) == "30" and p.row("model", "d1").font(EXPR).italic()
    click_ok(window, canvas, qtbot)
    assert not window.dialog_visible("parameters") and not p.pending
    assert editor(session).sketch.entities["L1"].length == pytest.approx(30, abs=1e-6)


def test_the_comments_header_reads_whole_with_the_dialog_open_in_a_sketch(window, canvas, session, qtbot):
    """Item N13, chunk 4's finding (d) (p2c4 step 15): the table's last column took what the four before it left of the
    narrow column, and its header read "Comme", later "Commen". The columns before it give way first, so the header's
    ink spans the whole word and ends inside the section, judged on the header's own picture."""
    start_sketch_on_xy(qtbot, canvas, session)
    settle(qtbot, canvas, 3)
    dialog = open_dialog(window, canvas, qtbot, "sketch")
    tree = dialog.findChild(QTreeWidget, "parameters_tree")
    header = tree.header()
    last = header.count() - 1
    image = header.grab().toImage()
    ratio = image.devicePixelRatio()
    x0 = header.sectionViewportPosition(last)
    x1 = min(x0 + header.sectionSize(last), header.width())
    assert x0 < x1 <= header.width(), "the Comments column is off the table"
    ground = image.pixelColor(int((x1 - 1) * ratio), 1).lightness()
    ink = [x for x in range(x0, x1) if any(abs(image.pixelColor(int(x * ratio), int(y * ratio)).lightness() - ground) > 60 for y in range(header.height()))]
    assert ink, "no header text drawn in the Comments column"
    advance = header.fontMetrics().horizontalAdvance(tree.headerItem().text(last))
    assert ink[-1] - ink[0] + 1 >= advance - 3, (ink[0], ink[-1], advance, x0, x1)  # the whole word, not "Commen"
    assert ink[-1] <= x1 - 3, (ink[-1], x1)  # ending inside its section, not cut at its edge
    click_ok(window, canvas, qtbot)
