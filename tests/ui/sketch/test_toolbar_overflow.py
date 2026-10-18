"""The Sketch tab's row is wider than a 1024 px screen (Create plus eleven
Constraints buttons plus Finish Sketch): found by the Windows Actions
runner, whose display is smaller than Dwayne's. The panels scroll inside
the row and Finish Sketch stays outside the scroll area, so the window
never grows past the screen edge and Finish Sketch is always on screen
(standing rule: tests must not assume a screen larger than the real
display). Real clicks on the scroll bar; verdicts from the screen."""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QGuiApplication

from jjcad.ui import theme
from jjcad.ui.app import apply_theme
from jjcad.ui.main_window import MainWindow
from tests.ui.conftest import activate, discard_changes, require_scene, simulated_screen
from tests.ui.sketch.conftest import is_background, settle, start_sketch_on_xy


def _rgb(c) -> tuple[int, int, int]:
    return (c.red(), c.green(), c.blue())


def is_accent(rgb) -> bool:
    r, g, b = rgb
    return r < 90 and b > 170 and b > r + 100


def test_sketch_tab_row_scrolls_on_a_1024_screen_and_finish_stays_on_screen(qtbot, qapp, session):
    screen = simulated_screen(1024, 768 - 40)
    apply_theme(qapp)
    window = MainWindow(session, available_geometry=screen)
    qtbot.addWidget(window, before_close_func=discard_changes)
    window.show()
    qtbot.waitExposed(window)
    qapp.processEvents()
    activate(window, qtbot)
    canvas = require_scene(window)
    qtbot.waitUntil(lambda: canvas.scene.size() != (0, 0))
    start_sketch_on_xy(qtbot, canvas, session)
    settle(qtbot, canvas)
    frame = window.frameGeometry()
    assert screen.contains(frame), f"the window grew past the simulated screen: {frame} outside {screen}"
    toolbar = window.region("toolbar")
    row = toolbar.panel_row("sketch")
    finish = toolbar.finish_button
    assert finish is not None and finish.isVisible()
    centre = finish.mapTo(window, finish.rect().center())
    assert 0 <= centre.x() < window.width() and 0 <= centre.y() < window.height()
    ratio = window.devicePixelRatioF()
    shot = window.screen().grabWindow(window.winId()).toImage()
    assert is_accent(_rgb(shot.pixelColor(round(centre.x() * ratio), round(centre.y() * ratio)))), "Finish Sketch is drawn in the accent colour"
    # the row overflows: its scroll bar shows and the last constraint button is reachable by a real click on the bar
    bar = row.scroll.horizontalScrollBar()
    assert bar.isVisible() and bar.maximum() > 0, "the panels overflow the row, so the bar shows"
    last = row.button("sketch.constraint.symmetric")
    assert last is not None
    right_edge = last.mapTo(window, QPoint(last.width(), 0)).x()
    assert right_edge > row.scroll.viewport().mapTo(window, QPoint(row.scroll.viewport().width(), 0)).x(), "the last button starts out clipped"
    for _ in range(40):
        qtbot.mouseClick(bar, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(bar.width() - 3, bar.height() // 2))  # the right arrow / page right
        if bar.value() >= bar.maximum():
            break
    qapp.processEvents()
    settle(qtbot, canvas)
    assert bar.value() == bar.maximum()
    origin = last.mapTo(window, QPoint(0, 0))
    assert 0 <= origin.x() and origin.x() + last.width() <= window.width(), "after scrolling the last button lies inside the window"
    shot = window.screen().grabWindow(window.winId()).toImage()
    drawn = sum(
        1 for x in range(0, last.width(), 2) for y in range(0, last.height(), 2)
        if not is_background(_rgb(shot.pixelColor(round((origin.x() + x) * ratio), round((origin.y() + y) * ratio))))
    )
    assert drawn > 20, "the Symmetry button's icon and label are drawn on screen"
    centre = finish.mapTo(window, finish.rect().center())
    assert is_accent(_rgb(shot.pixelColor(round(centre.x() * ratio), round(centre.y() * ratio)))), "Finish Sketch stayed put"
    _ = (QGuiApplication, theme)
