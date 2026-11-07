"""Item N12, chunk 4's finding (b): the right column widened about 60 px when Change Parameters opened, for its five columns, and
kept that width for the rest of the session, the canvas narrower. It goes back when the table closes. Real clicks on the toolbar
button and the title bar's close button, judged on the picture of the window's middle band.
"""

from __future__ import annotations

from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QTreeWidget

from jjcad.plugins.sketch.parameters_panel import DOCK_WIDTH
from tests.ui.conftest import require_scene
from tests.ui.sketch.conftest import LEFT, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk3_parameters import toolbar_button
from tests.ui.test_layout import _drag_separator, _launch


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


def test_the_comments_header_reads_whole_with_the_table_open_in_a_sketch(window, canvas, session, qtbot):
    """Item N13, chunk 4's finding (d) (p2c4 step 15): the table's last column took what the four before it left of the
    narrow column, and its header read "Comme", later "Commen". The columns before it give way first, so the header's
    ink spans the whole word and ends inside the section, judged on the header's own picture."""
    start_sketch_on_xy(qtbot, canvas, session)
    settle(qtbot, canvas, 3)
    open_table(window, canvas, qtbot, "sketch")
    tree = window.docks["parameters"].findChild(QTreeWidget, "parameters_tree")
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


def test_a_column_the_user_dragged_keeps_the_width_they_gave_it(window, canvas, session, qtbot, qapp):
    """Only the width the table itself asked for goes back: the separator dragged while it was open is the user's."""
    settle(qtbot, canvas, 3)
    open_table(window, canvas, qtbot, "solid")
    dock = window.docks["parameters"]
    _drag_separator(window, qapp, dock, -30)
    settle(qtbot, canvas, 3)
    dragged = dock.width()
    assert dragged > DOCK_WIDTH
    close_table(window, canvas, qtbot)
    settle(qtbot, canvas, 3)
    assert window.docks["command_dialogs"].width() == dragged


def test_qts_own_toggle_of_the_dock_gives_the_width_back_too(window, canvas, session, qtbot):
    """N12's review, finding 3: the title bar's context menu hides the dock by this action, past the window's own road."""
    settle(qtbot, canvas, 3)
    width = canvas.width()
    open_table(window, canvas, qtbot, "solid")
    window.docks["parameters"].toggleViewAction().trigger()
    settle(qtbot, canvas, 3)
    qtbot.waitUntil(lambda: canvas.width() == width, timeout=1000)


def test_a_layout_saved_with_the_table_open_gives_the_width_back_when_it_closes(qtbot, qapp, session, tmp_path):
    """N12's review, finding 2: the width on record dies with the session, and the saved layout brings the table back open."""
    path = tmp_path / "layout.json"
    first = _launch(qtbot, qapp, session, path)
    canvas = require_scene(first)
    qtbot.waitUntil(lambda: canvas.scene.size() != (0, 0))
    settle(qtbot, canvas, 3)
    width = canvas.width()
    open_table(first, canvas, qtbot, "solid")
    assert first.close()
    second = _launch(qtbot, qapp, session, path)
    canvas = require_scene(second)
    qtbot.waitUntil(lambda: canvas.scene.size() != (0, 0))
    settle(qtbot, canvas, 3)
    assert second.docks["parameters"].isVisible() and canvas.width() < width
    close_table(second, canvas, qtbot)
    qtbot.waitUntil(lambda: canvas.width() == width, timeout=1000)
