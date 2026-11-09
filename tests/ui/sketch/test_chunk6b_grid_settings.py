"""Item N20 (backlog P14; reference 2.2; Confirm row U101): Grid Settings from the navigation bar's Grids and Snaps menu
(Autodesk: "On the navigation toolbar ... select the Grids and Snaps menu", "Select Grid Settings", "Change from Adaptive or
Fixed"; Fixed sets "major grid spacing length, and the amount of subdivisions"). By real QTest clicks and keys on the
window: Fixed with 20 mm and 4 subdivisions draws the sketch grid's major lines 20 mm apart with fainter minor lines 5 mm
apart, judged on the canvas's pixels, and Snap to grid puts a click on the 5 mm step; a major spacing that is not a length
is refused in plain words, the dialog open; Cancel changes nothing.
"""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, QTimer, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QWidget

from jjcad.core.sketch import grid
from jjcad.plugins.sketch import controller as ctl
from tests.ui.sketch.conftest import LEFT, at, click, editor, full_status, grab_canvas, key, pixel, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk2_palette import tick

COMMAND = "view.grid_settings"


@pytest.fixture
def adaptive_after(session):
    """The preference is the session's: put Adaptive back for the tests after this one."""
    yield
    for key_name, value in (("grid_mode", "adaptive"), ("grid_major_mm", 10.0), ("grid_subdivisions", 5)):
        session.preferences.set(key_name, value)


def open_grid_settings(qtbot, window) -> QWidget:
    """The navigation bar's Grids and Snaps button clicked, Grid Settings clicked in its menu (KB B17: the menu's entry
    from a timer, the menu running its own loop)."""
    button = window.region("navbar").grids
    menu = button.menu()
    assert menu.objectName() == "menu:view.grids_menu"  # the name the hands-on step finds Grid Settings' entry inside (p2c6b step 24)
    action = next(a for a in menu.actions() if a.objectName() == f"action:{COMMAND}")
    seen: list[str] = []

    def choose() -> None:
        if not menu.isVisible():
            QTimer.singleShot(50, choose)
            return
        QTest.qWait(150)
        seen.append(action.text())
        qtbot.mouseClick(menu, LEFT, pos=menu.actionGeometry(action).center())

    QTimer.singleShot(150, choose)
    qtbot.mouseClick(button, LEFT)
    qtbot.waitUntil(lambda: bool(seen) and not menu.isVisible(), timeout=8000)
    assert seen == ["Grid Settings"], seen
    dialog = window.findChild(QWidget, "grid_dialog")
    qtbot.waitUntil(lambda: dialog is not None and dialog.isVisible(), timeout=2000)
    return dialog


def retype(qtbot, field, text: str) -> None:
    qtbot.mouseClick(field, LEFT)
    QTest.keyClick(field, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
    QTest.keyClicks(field, text)


def brightest(image, ratio, pos: QPoint, radius: int = 1) -> int:
    return max(pixel(image, ratio, pos + QPoint(dx, dy))[0] for dx in range(-radius, radius + 1) for dy in range(-radius, radius + 1))


def test_fixed_grid_draws_major_lines_and_fainter_minor_ones_and_snaps_to_the_minor_step(window, canvas, session, qtbot, adaptive_after):
    start_sketch_on_xy(qtbot, canvas, session)
    dialog = open_grid_settings(qtbot, window)
    assert dialog.adaptive.isChecked() and not dialog.major.isEnabled()  # Adaptive by default, Fixed's fields idle
    qtbot.mouseClick(dialog.fixed, LEFT)
    assert dialog.major.isEnabled() and dialog.subdivisions.isEnabled()
    retype(qtbot, dialog.major, "20")
    retype(qtbot, dialog.subdivisions, "4")
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert not dialog.isVisible()
    assert grid.settings(session.preferences) == (grid.FIXED, 20.0, 4)
    control = ctl.controller(session)
    qtbot.waitUntil(lambda: (control.grid_spacing, control.grid_minor) == (20.0, 5.0), timeout=2000)
    image, ratio = grab_canvas(window, canvas)
    background = brightest(image, ratio, at(canvas, session, 22.5, -12.5), 0)  # between every line (40 on this PC)
    minor = brightest(image, ratio, at(canvas, session, 25.0, -12.5))  # on the minor line x = 25 mm (48)
    major = brightest(image, ratio, at(canvas, session, 20.0, -12.5))  # on the major line x = 20 mm (58)
    assert minor >= background + 4 and major >= minor + 4, (background, minor, major)
    tick(qtbot, window, canvas, "snap_grid")
    key(qtbot, window, Qt.Key.Key_L)
    click(qtbot, canvas, at(canvas, session, 7.3, -21.8))
    click(qtbot, canvas, at(canvas, session, 23.6, 13.1))
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    line = next(e for e in editor(session).sketch.entities.values() if e.type == "line")
    assert line.start == pytest.approx((5.0, -20.0)) and line.end == pytest.approx((25.0, 15.0)), (line.start, line.end)
    tick(qtbot, window, canvas, "snap_grid")


def test_a_major_spacing_that_is_not_a_length_is_refused_and_cancel_changes_nothing(window, canvas, session, qtbot, adaptive_after):
    start_sketch_on_xy(qtbot, canvas, session)
    dialog = open_grid_settings(qtbot, window)
    qtbot.mouseClick(dialog.fixed, LEFT)
    retype(qtbot, dialog.major, "wide")
    qtbot.mouseClick(dialog.ok, LEFT)
    QApplication.instance().processEvents()
    words = "Major Grid Spacing must be a length, such as 10 mm"
    assert dialog.isVisible() and dialog.message.text() == words and full_status(window) == words, (dialog.message.text(), full_status(window))
    assert grid.settings(session.preferences) == (grid.ADAPTIVE, 10.0, 5)
    qtbot.mouseClick(dialog.cancel_button, LEFT)
    QApplication.instance().processEvents()
    assert not dialog.isVisible() and grid.settings(session.preferences) == (grid.ADAPTIVE, 10.0, 5)
