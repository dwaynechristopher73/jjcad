"""Item F10, decision 230: Change Parameters opens as Fusion's Parameters dialog, a window of its own over the canvas, not
docked in the right column; the design updates behind it as a parameter is edited (Automatic Compute, on by default); it is
closed before other design work goes on (modal); OK applies what waits and closes it. Real clicks on the toolbar button, the
table and OK, judged on the screen's pixels and the model. Before F10 (chunk 6b item N12) the right column opened out for the
table and went back when it closed; the column now stays as it is.
"""

from __future__ import annotations

import ctypes

import pytest
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QTreeWidget

from jjcad.plugins.sketch.parameters_panel import EXPR
from tests.ui.sketch.conftest import LEFT, NONE, editor, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk3_parameters import cell_text, line_sketch, panel, replace_cell, toolbar_button


def band(window, canvas):
    """The whole width of the window at the canvas's middle rows, as the screen shows it: the canvas, the columns, and
    where each ends (whatever window stands over them)."""
    y = canvas.mapToGlobal(QPoint(0, canvas.height() // 2)).y()
    left = window.mapToGlobal(QPoint(0, 0)).x()
    return QGuiApplication.primaryScreen().grabWindow(0, left, y - 20, window.width(), 40).toImage()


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
    settle(qtbot, canvas, 3)
    width, before = canvas.width(), band(window, canvas)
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
    # the right column and the canvas keep their width: the canvas right of the dialog is on the screen as it was, to its
    # edge (the columns' words take the window's inactive colours while the dialog has the keyboard, so they are not read)
    assert canvas.width() == width, "the right column opened out for the table"
    now = band(window, canvas)
    left = window.mapToGlobal(QPoint(0, 0)).x()
    x1, edge = frame.right() - left, canvas.mapToGlobal(QPoint(canvas.width(), 0)).x() - left
    # 20 px clear of the dialog's shadow and of the canvas's edge, which Windows and the inactive window shade; on the
    # runner's 1024 px screen the canvas is narrower than the dialog, which then stands over all of it
    right_of = [(x, y) for x in range(x1 + 20, edge - 40) for y in range(0, before.height(), 4)]
    changed = [(x, y) for x, y in right_of if now.pixelColor(x, y) != before.pixelColor(x, y)]
    assert not changed, f"the canvas right of the dialog changed at {changed[:3]} of x {x1 + 20} to {edge - 40}"
    click_ok(window, canvas, qtbot)
    assert not window.dialog_visible("parameters") and canvas.width() == width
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


def test_the_design_updates_behind_the_dialog_as_a_parameter_is_edited(window, canvas, session, qtbot):
    """Automatic Compute, on by default: d1 typed as 25 in its Model Parameters row draws the line 25 mm long while the
    dialog is still open (the canvas's own picture, under the dialog)."""
    line_sketch(qtbot, window, canvas, session)
    dialog = open_dialog(window, canvas, qtbot, "sketch")
    assert panel(window).auto.isChecked() and panel(window).auto.text() == "Automatic Compute"
    replace_cell(qtbot, window, "model", "d1", EXPR, "25")
    settle(qtbot, canvas, 3)
    assert dialog.isVisible() and editor(session).sketch.entities["L1"].length == pytest.approx(25, abs=1e-6)
    from tests.ui.sketch.test_sketch_chunk3_tool_boxes import pixels_per_mm, projected_length

    line = editor(session).sketch.entities["L1"]
    assert projected_length(canvas, session, line.start, line.end) == pytest.approx(25 * pixels_per_mm(canvas, session), abs=1.5)
    click_ok(window, canvas, qtbot)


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
