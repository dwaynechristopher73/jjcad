"""The marking menu stays whole inside the canvas when the canvas is narrow
(Phase 1 rule: the whole ring inside the canvas). With the Sketch Palette
open the canvas is narrower; on the Actions runner's 440 px canvas a right
click near the right edge must still show every wedge, E included, drawn
on screen. Real right click; verdicts from a screen grab."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, Qt

from tests.ui.conftest import activate, discard_changes, require_scene, simulated_screen
from tests.ui.sketch.conftest import RIGHT, is_background, settle, start_sketch_on_xy
from jjcad.ui.app import apply_theme
from jjcad.ui.main_window import MainWindow


def _rgb(c) -> tuple[int, int, int]:
    return (c.red(), c.green(), c.blue())


@pytest.mark.parametrize("width", [1024, 880])  # the Actions runner, and a canvas narrower than the ring's natural width
def test_marking_menu_is_whole_inside_a_narrow_canvas_with_the_palette_open(qtbot, qapp, session, width):
    screen = simulated_screen(width, 728)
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
    qtbot.waitUntil(lambda: window.dock_visible("sketch_palette"))
    settle(qtbot, canvas)
    host = window.canvas_host()
    for corner in (QPoint(canvas.width() - 8, canvas.height() // 2), QPoint(8, 12), QPoint(canvas.width() - 8, canvas.height() - 12)):
        qtbot.mouseClick(canvas, RIGHT, Qt.KeyboardModifier.NoModifier, corner)
        menu = window.marking_menu
        assert menu is not None and menu.is_open
        settle(qtbot, canvas)
        geometry = menu.geometry()  # in the canvas host's coordinates
        assert host.rect().contains(geometry), (corner, geometry, host.rect())
        if width < 1000:
            assert host.width() < 394 and menu.item_width < 96 and menu.width() <= host.width(), (host.width(), menu.item_width)  # the ring shrank to fit
        ratio = window.devicePixelRatioF()
        shot = window.screen().grabWindow(window.winId()).toImage()
        for direction, item in menu.items.items():
            centre = menu.mapTo(window, item.rect.center())
            assert 0 <= centre.x() < window.width() and 0 <= centre.y() < window.height(), direction
            assert not is_background(_rgb(shot.pixelColor(round(centre.x() * ratio), round(centre.y() * ratio)))), f"the {direction} wedge is drawn at {corner}"
        # the E wedge's right edge lies inside the canvas, not under the palette
        e_right = menu.mapTo(window, menu.items["e"].rect.topRight()).x()
        canvas_right = canvas.mapTo(window, QPoint(canvas.width(), 0)).x()
        assert e_right <= canvas_right, (e_right, canvas_right)
        qtbot.keyClick(window, Qt.Key.Key_Escape)
        qapp.processEvents()
        assert window.marking_menu is None
