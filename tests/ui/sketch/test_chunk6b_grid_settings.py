"""Item N20 (backlog P14; reference 2.2; Confirm row U101): Grid Settings from the navigation bar's Grids and Snaps menu
(Autodesk: "On the navigation toolbar ... select the Grids and Snaps menu", "Select Grid Settings", "Change from Adaptive or
Fixed"; Fixed sets "major grid spacing length, and the amount of subdivisions"). By real QTest clicks and keys on the
window: Fixed with 20 mm and 4 subdivisions draws the sketch grid's major lines 20 mm apart with fainter minor lines 5 mm
apart, judged on the canvas's pixels, and Snap to grid puts a click on the 5 mm step; a major spacing that is not a length
is refused in plain words, the dialog open, and so is one out of range; Cancel and Esc change nothing. From the item's review: a
Fixed grid's minor lines are built only round what the view shows and follow a pan, timed against the adaptive grid's;
and an orbited sketch's grid keeps its lines 24 px apart across the foreshortened axis (S189 note 2), on the grab.
"""

from __future__ import annotations

import math
import time

import pytest
from PySide6.QtCore import QPoint, QPointF, QTimer, Qt
from PySide6.QtGui import QColor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QWidget

from jjcad.core.sketch import grid
from jjcad.plugins.sketch import controller as ctl
from jjcad.ui import theme
from tests.ui.sketch.conftest import LEFT, MIDDLE, SHIFT, at, click, drag, editor, full_status, grab_canvas, has_colour_near, is_background, key, pixel, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk2_palette import tick, wheel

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
    retype(qtbot, dialog.major, "0")
    qtbot.mouseClick(dialog.ok, LEFT)
    QApplication.instance().processEvents()
    words = "Major Grid Spacing must be between 0.01 mm and 100000 mm"
    assert dialog.isVisible() and dialog.message.text() == words and full_status(window) == words, (dialog.message.text(), full_status(window))
    assert grid.settings(session.preferences) == (grid.ADAPTIVE, 10.0, 5)
    qtbot.mouseClick(dialog.cancel_button, LEFT)
    QApplication.instance().processEvents()
    assert not dialog.isVisible() and grid.settings(session.preferences) == (grid.ADAPTIVE, 10.0, 5)
    dialog = open_grid_settings(qtbot, window)
    qtbot.mouseClick(dialog.fixed, LEFT)
    retype(qtbot, dialog.major, "20")
    QTest.keyClick(dialog.major, Qt.Key.Key_Escape)  # Esc as Cancel: nothing set
    QApplication.instance().processEvents()
    assert not dialog.isVisible() and grid.settings(session.preferences) == (grid.ADAPTIVE, 10.0, 5)

def set_fixed(qtbot, window, major: str, subdivisions: str) -> None:
    dialog = open_grid_settings(qtbot, window)
    qtbot.mouseClick(dialog.fixed, LEFT)
    retype(qtbot, dialog.major, major)
    retype(qtbot, dialog.subdivisions, subdivisions)
    qtbot.mouseClick(dialog.ok, LEFT)
    assert not dialog.isVisible()


def scales(canvas, session) -> tuple[float, float]:
    """Screen pixels a millimetre along the sketch plane's x and y axes, read over 1000 mm."""
    o, x, y = at(canvas, session, 0, 0), at(canvas, session, 1000, 0), at(canvas, session, 0, 1000)
    return math.dist(o.toTuple(), x.toTuple()) / 1000, math.dist(o.toTuple(), y.toTuple()) / 1000


def zoom_in_to(qtbot, canvas, session, target: float) -> float:
    for _ in range(80):
        if scales(canvas, session)[0] >= target:
            break
        wheel(canvas, 1)
        settle(qtbot, canvas)
    settle(qtbot, canvas, 3)  # the regrid happens as a frame is painted; the next frames draw it
    assert scales(canvas, session)[0] >= target
    return scales(canvas, session)[0]


def faster_of_two(work) -> tuple[float, float]:
    """(the faster, the slower) of two timings of the same work, seconds (decision 168)."""
    samples = []
    for _ in range(2):
        start = time.perf_counter()
        work()
        samples.append(time.perf_counter() - start)
    return min(samples), max(samples)


def minor_line_at_the_middle(window, canvas, session) -> tuple[int, int]:
    """(how light the canvas is on a 0.1 mm minor line near its middle, how light half way to the next one); 90 px
    left of the middle and 60 px up: clear of the origin's marker and the axes while the origin stands there, and of the
    sample's box, which fills the quarter right of the origin and above it."""
    middle = QPointF(canvas.width() / 2 - 90, canvas.height() / 2 - 60)
    cx, cy = canvas.plane_point_under_cursor(middle, editor(session).plane)
    k = round(cx / 0.1)
    k += 1 if k % 100 == 0 else 0  # not the major line
    x, y = k * 0.1, (round(cy / 0.1) + 0.5) * 0.1  # between two horizontal lines
    image, ratio = grab_canvas(window, canvas)
    return brightest(image, ratio, at(canvas, session, x, y)), brightest(image, ratio, at(canvas, session, x + 0.05, y), 0)


@pytest.mark.timing
def test_fixed_minor_lines_are_built_round_the_view_only_in_time_and_follow_a_pan(window, canvas, session, qtbot, adaptive_after):
    """N20's review, major 1: 10 mm and 100 subdivisions built 24 000 minor edges over the major lines' whole extent at
    every regrid, on the UI thread. They are built round what the view shows: drawing the grid again takes a small
    multiple of the adaptive grid's time (measured in the same run, the faster of two each), and after a pan of more
    than twice the view's width the minor lines stand under the canvas's middle again."""
    start_sketch_on_xy(qtbot, canvas, session)
    control = ctl.controller(session)
    adaptive, adaptive_slow = faster_of_two(lambda: control.update_grid(force=True))
    set_fixed(qtbot, window, "10", "100")
    ppm = zoom_in_to(qtbot, canvas, session, 44.0)  # the 0.1 mm lines just past 4 px apart: the most of them a view holds
    qtbot.waitUntil(lambda: (control.grid_spacing, control.grid_minor) == (10.0, pytest.approx(0.1)), timeout=2000)
    fixed, fixed_slow = faster_of_two(lambda: control.update_grid(force=True))
    x0, y0, x1, y1 = control.grid_window
    lines = round((x1 - x0) / 0.1) + round((y1 - y0) / 0.1)
    print(f"\ngrid redraw: adaptive {adaptive * 1000:.1f} ms, Fixed 10 mm / 100 at {ppm:.1f} px/mm {fixed * 1000:.1f} ms ({lines} minor lines), "
          f"the faster of 2 each (slowest single sample {max(adaptive_slow, fixed_slow) * 1000:.1f} ms); limit 12 x the adaptive grid's")
    assert fixed <= 12 * adaptive, f"a Fixed grid's redraw took {fixed * 1000:.1f} ms, the adaptive grid's {adaptive * 1000:.1f} ms ({lines} minor lines)"
    zoom_in_to(qtbot, canvas, session, 80.0)
    line, between = minor_line_at_the_middle(window, canvas, session)
    assert line >= between + 4, (line, between)
    middle = QPoint(canvas.width() // 2, canvas.height() // 2)
    before = canvas.plane_point_under_cursor(QPointF(middle), editor(session).plane)
    for _ in range(6):  # a pan of more than twice the view's width, past the lines built at the start, by real middle-button drags
        drag(qtbot, canvas, middle - QPoint(200, 0), middle + QPoint(200, 0), steps=6, button=MIDDLE)  # towards the plane's left, away from the box
    settle(qtbot, canvas, 3)
    after = canvas.plane_point_under_cursor(QPointF(middle), editor(session).plane)
    assert math.dist(before, after) * 80.0 > 2 * canvas.width(), (before, after)
    line, between = minor_line_at_the_middle(window, canvas, session)
    assert line >= between + 4, f"no minor line under the canvas's middle after the pan ({line} on it, {between} beside it)"


def test_an_orbited_sketch_keeps_its_grid_lines_apart_across_the_foreshortened_axis(window, canvas, session, qtbot):
    """S189 note 2 (N20's review, major 2): the grid's scale was read along the plane's x axis only, so a sketch orbited
    by Shift+middle-drag until its y axis stood short on screen drew the lines across that axis bunched, under the 24 px
    the adaptive grid keeps (reference 2.2). The lines stand 24 px apart or more, and are drawn there, on the grab."""
    start_sketch_on_xy(qtbot, canvas, session)
    control = ctl.controller(session)
    middle = QPoint(canvas.width() // 2, canvas.height() // 2)
    for _ in range(40):  # tilt the plane away by real Shift+middle drags until its y axis reads a third of its x axis
        along_x, along_y = scales(canvas, session)
        if along_y <= 0.34 * along_x:
            break
        drag(qtbot, canvas, middle, middle - QPoint(0, 15), steps=3, button=MIDDLE, modifiers=SHIFT)
    along_x, along_y = scales(canvas, session)
    assert 0.05 * along_x < along_y <= 0.34 * along_x, (along_x, along_y)
    settle(qtbot, canvas, 3)
    step = control.grid_spacing
    gap = math.dist(at(canvas, session, 0, 0).toTuple(), at(canvas, session, 0, step).toTuple())
    assert gap >= ctl.GRID_MIN_PIXELS - 1, f"the grid's lines stand {gap:.1f} px apart across the foreshortened axis ({step:g} mm at {along_y:.2f} px/mm)"
    image, ratio = grab_canvas(window, canvas)
    on_line, off_line = at(canvas, session, -step / 2, step), at(canvas, session, -step / 2, step / 2)
    assert has_colour_near(image, ratio, on_line, lambda rgb: not is_background(rgb), radius=1), pixel(image, ratio, on_line)
    assert is_background(pixel(image, ratio, off_line)), pixel(image, ratio, off_line)

def mark_pixels(window, button) -> int:
    """How many pixels of the theme's accent blue the screen shows in the left 22 px of a choice's row: its round mark."""
    host = button.window()
    screen = host.screen() or QApplication.primaryScreen()
    top_left = button.mapTo(host, QPoint(0, 0))
    image = screen.grabWindow(host.winId(), top_left.x(), top_left.y(), 22, button.height()).toImage()
    accent = QColor(theme.ACCENT)
    count = 0
    for x in range(image.width()):
        for y in range(image.height()):
            c = image.pixelColor(x, y)
            if abs(c.red() - accent.red()) <= 30 and abs(c.green() - accent.green()) <= 30 and abs(c.blue() - accent.blue()) <= 30:
                count += 1
    return count


def test_the_chosen_mode_shows_its_mark(window, canvas, session, qtbot, adaptive_after):
    """p2c6b step 24's first whole run, read: the chosen mode's round mark was not drawn at all (the Windows style's
    checked radio button on the dark theme), so the dialog did not show which of Adaptive and Fixed was set. The chosen
    one carries a blue ring round a white dot, the other none of the blue, on the screen."""
    start_sketch_on_xy(qtbot, canvas, session)
    dialog = open_grid_settings(qtbot, window)
    qtbot.waitUntil(lambda: mark_pixels(window, dialog.adaptive) >= 30, timeout=1000)
    assert mark_pixels(window, dialog.fixed) == 0
    qtbot.mouseClick(dialog.fixed, LEFT, Qt.KeyboardModifier.NoModifier, QPoint(8, dialog.fixed.height() // 2))
    qtbot.waitUntil(lambda: mark_pixels(window, dialog.fixed) >= 30, timeout=1000)
    assert mark_pixels(window, dialog.adaptive) == 0
    qtbot.mouseClick(dialog.cancel_button, LEFT)

def lightest(window, widget) -> int:
    """The lightest pixel the screen shows inside ``widget``, 3 px in from its edges: its text."""
    host = widget.window()
    screen = host.screen() or QApplication.primaryScreen()
    top_left = widget.mapTo(host, QPoint(3, 3))
    image = screen.grabWindow(host.winId(), top_left.x(), top_left.y(), widget.width() - 6, widget.height() - 6).toImage()
    return max(max(c.red(), c.green(), c.blue()) for c in (image.pixelColor(x, y) for x in range(image.width()) for y in range(image.height())))


def test_fixeds_two_fields_are_drawn_dim_while_adaptive_is_chosen(window, canvas, session, qtbot, adaptive_after):
    """p2c6b step 24's second whole run, read: with Adaptive chosen the two fields took no input but were drawn exactly
    as fields that do (the theme had no look for a field that is switched off), so nothing showed they belong to Fixed.
    Their text is drawn dim while Adaptive is chosen and light once Fixed is, on the screen."""
    start_sketch_on_xy(qtbot, canvas, session)
    dialog = open_grid_settings(qtbot, window)
    for field in (dialog.major, dialog.subdivisions):
        qtbot.waitUntil(lambda field=field: 100 <= lightest(window, field) <= 160, timeout=1000)
    qtbot.mouseClick(dialog.fixed, LEFT, Qt.KeyboardModifier.NoModifier, QPoint(8, dialog.fixed.height() // 2))
    for field in (dialog.major, dialog.subdivisions):
        qtbot.waitUntil(lambda field=field: lightest(window, field) >= 200, timeout=1000)
    qtbot.mouseClick(dialog.cancel_button, LEFT)
