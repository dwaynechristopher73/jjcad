"""Item N12, chunk 4's finding (b): the right column widened about 60 px when Change Parameters opened, for its five columns, and
kept that width for the rest of the session, the canvas narrower. It goes back when the table closes. Real clicks on the toolbar
button and the title bar's close button, judged on the picture of the window's middle band.
"""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt

from jjcad.plugins.sketch.parameters_panel import DOCK_WIDTH
from tests.ui.sketch.conftest import LEFT, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk3_parameters import toolbar_button


def band(window, canvas):
    """The whole width of the window at the canvas's middle rows: the canvas, the columns, and where each ends."""
    y = canvas.mapTo(window, QPoint(0, canvas.height() // 2)).y()
    return window.screen().grabWindow(window.winId(), 0, y - 20, window.width(), 40).toImage()


def open_table(window, canvas, qtbot, tab: str) -> None:
    qtbot.mouseClick(toolbar_button(window, tab, "parameters.change"), LEFT)
    settle(qtbot, canvas, 3)
    assert window.docks["parameters"].isVisible()


def close_table(window, canvas, qtbot) -> None:
    qtbot.mouseClick(window.docks["parameters"].titleBarWidget().close_button, LEFT)
    settle(qtbot, canvas, 3)


def test_closing_change_parameters_gives_the_canvas_its_width_back(window, canvas, session, qtbot):
    settle(qtbot, canvas, 3)
    width, before = canvas.width(), band(window, canvas)
    open_table(window, canvas, qtbot, "solid")
    assert canvas.width() < width, "the table's column did not open out"
    close_table(window, canvas, qtbot)
    qtbot.waitUntil(lambda: canvas.width() == width, timeout=1000)
    qtbot.waitUntil(lambda: band(window, canvas) == before, timeout=1000)
    open_table(window, canvas, qtbot, "solid")  # and again: it opens out as it did
    assert window.docks["parameters"].width() == DOCK_WIDTH
    close_table(window, canvas, qtbot)
    qtbot.waitUntil(lambda: canvas.width() == width, timeout=1000)


def test_closing_it_inside_a_sketch_gives_the_width_back_too(window, canvas, session, qtbot):
    """The column there holds the Sketch Palette as well."""
    start_sketch_on_xy(qtbot, canvas, session)
    settle(qtbot, canvas, 3)
    width = canvas.width()
    open_table(window, canvas, qtbot, "sketch")
    assert canvas.width() < width
    close_table(window, canvas, qtbot)
    qtbot.waitUntil(lambda: canvas.width() == width, timeout=1000)


def test_a_column_the_user_dragged_keeps_the_width_they_gave_it(window, canvas, session, qtbot):
    """Only the width the table itself asked for goes back: the separator dragged while it was open is the user's."""
    settle(qtbot, canvas, 3)
    open_table(window, canvas, qtbot, "solid")
    dock = window.docks["parameters"]
    window.resizeDocks([dock], [DOCK_WIDTH + 30], Qt.Orientation.Horizontal)  # what a dragged separator leaves: QTest's input does not reach Qt's own grip
    settle(qtbot, canvas, 3)
    dragged = dock.width()
    assert dragged > DOCK_WIDTH
    close_table(window, canvas, qtbot)
    assert window.docks["command_dialogs"].width() == dragged
