"""Check marks in menus are visible on screen (chunk 4 hands-on fix).

Dwayne's Windows check found the View menu listing Browser, Command panel
and Reset layout with no tick anywhere, although ``isChecked()`` was right:
Qt's stylesheet renderer draws an entry's icon in the indicator column and
then never draws the check mark, and every entry carried its command's
icon. Now a checkable entry's icon *is* the tick (``set_check_mark``).

These tests open the menus with a real click and read the pixels off the
screen while the menu is up: the indicator column of a checked entry holds
tick pixels, that of an unchecked entry holds none. ``isChecked()`` alone
let the bug through, so it is not what is asserted here.
"""

from __future__ import annotations

from PySide6.QtCore import QRect, Qt, QTimer
from PySide6.QtGui import QGuiApplication, QImage
from PySide6.QtTest import QTest

from tests.ui.conftest import OUTPUT_DIR

INDICATOR_COLUMN = 30  # logical px at the left of a row that hold the tick (or an icon); text starts after it
MIN_TICK_PIXELS = 12  # a 16 px tick glyph is a few dozen pixels; an empty column is zero
CHANNEL_DIFF = 60  # a pixel this far from the row's background (in any channel) is drawn


def _drawn_pixels(image: QImage, rect: QRect, ratio: float) -> int:
    """Pixels in the row's indicator column that differ from the row's background."""
    sample_x = round((rect.right() - 4) * ratio)  # right padding of the row: background only
    y0, y1 = round((rect.top() + 2) * ratio), round((rect.bottom() - 2) * ratio)
    background = image.pixelColor(sample_x, round(rect.center().y() * ratio))
    count = 0
    for y in range(y0, y1 + 1):
        for x in range(round((rect.left() + 2) * ratio), round((rect.left() + INDICATOR_COLUMN) * ratio)):
            c = image.pixelColor(x, y)
            if max(abs(c.red() - background.red()), abs(c.green() - background.green()), abs(c.blue() - background.blue())) > CHANNEL_DIFF:
                count += 1
    return count


def menu_rows_on_screen(qtbot, button, name: str) -> dict[str, int]:
    """Open ``button``'s menu with a real click and, while it is up, grab it
    from the screen; return the drawn indicator pixels per action object
    name. The menu runs its own event loop, so the grab happens on a timer."""
    menu = button.menu()
    assert menu is not None
    rows: dict[str, int] = {}
    done: list[bool] = []

    def inspect() -> None:
        if not menu.isVisible():
            QTimer.singleShot(50, inspect)
            return
        QTest.qWait(200)  # let the compositor present the menu
        screen = menu.screen() or QGuiApplication.primaryScreen()
        image = screen.grabWindow(menu.winId()).toImage().convertToFormat(QImage.Format.Format_RGB888)
        OUTPUT_DIR.mkdir(exist_ok=True)
        image.save(str(OUTPUT_DIR / f"menu_{name}.png"))
        ratio = menu.devicePixelRatioF()
        for action in menu.actions():
            rows[action.objectName() or action.text()] = _drawn_pixels(image, menu.actionGeometry(action), ratio)
        done.append(True)
        menu.close()

    QTimer.singleShot(150, inspect)
    qtbot.mouseClick(button, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: bool(done) and not menu.isVisible(), timeout=8000)
    return rows


def _click_entry(qtbot, button, command_id: str) -> None:
    menu, action = button.menu(), button.action(command_id)
    clicked: list[str] = []

    def click_entry() -> None:
        if not menu.isVisible():
            QTimer.singleShot(50, click_entry)
            return
        clicked.append(command_id)
        qtbot.mouseClick(menu, Qt.MouseButton.LeftButton, pos=menu.actionGeometry(action).center())

    QTimer.singleShot(150, click_entry)
    qtbot.mouseClick(button, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: bool(clicked) and not menu.isVisible(), timeout=8000)


def test_view_menu_shows_a_tick_for_shown_panels_and_none_for_hidden(canvas, window, qtbot):
    button = window.region("app_bar").button("view.layout_menu")
    rows = menu_rows_on_screen(qtbot, button, "view_both_shown")
    assert rows["action:view.show_browser"] >= MIN_TICK_PIXELS, rows
    assert rows["action:view.show_command_panel"] >= MIN_TICK_PIXELS, rows
    assert rows["action:view.fps"] == 0, rows  # the frame-rate readout is off

    # hide the Command panel with the x on its title bar: its tick goes, the Browser's stays
    qtbot.mouseClick(window.docks["command_dialogs"].titleBarWidget().close_button, Qt.MouseButton.LeftButton)
    assert window.docks["command_dialogs"].isHidden()
    rows = menu_rows_on_screen(qtbot, button, "view_command_hidden")
    assert rows["action:view.show_browser"] >= MIN_TICK_PIXELS, rows
    assert rows["action:view.show_command_panel"] == 0, rows

    # the other checkable entry: Frame rate on, then off again
    _click_entry(qtbot, button, "view.fps")
    assert canvas.fps_visible
    rows = menu_rows_on_screen(qtbot, button, "view_fps_on")
    assert rows["action:view.fps"] >= MIN_TICK_PIXELS, rows
    _click_entry(qtbot, button, "view.fps")
    assert not canvas.fps_visible
    rows = menu_rows_on_screen(qtbot, button, "view_fps_off")
    assert rows["action:view.fps"] == 0 and rows["action:view.show_browser"] >= MIN_TICK_PIXELS, rows


def test_workspace_menu_ticks_only_the_active_workspace(window, qtbot, session):
    selector = window.region("workspace_selector")
    rows = menu_rows_on_screen(qtbot, selector.button, "workspace")
    by_label = {a.text(): rows[a.objectName() or a.text()] for a in selector.menu.actions()}
    assert by_label["Design"] >= MIN_TICK_PIXELS, by_label
    assert all(by_label[name] == 0 for name in ("Leather", "Manufacture", "Drawing", "Simulate")), by_label
    assert session.workspace == "design"
