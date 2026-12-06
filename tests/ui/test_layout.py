"""Saved window and dock layout (chunk 4).

The real window is driven by real input: docks dragged by their title
bars, hidden with the x on the title bar or the View menu, the dock
separator dragged to resize. The window is closed and a new one opened from
the same layout file to stand in for a relaunch (``test_relaunch.py`` does
it with real processes). Misfit cases simulate monitors as parts of the
real display: a monitor that is gone, a smaller screen, a layout file that
is corrupt, truncated or of another version. The window and any floating
dock must land fully inside a monitor that exists, or the default is used
with a status bar message.
"""

from __future__ import annotations

import base64
import json
import sys
import time

import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, Qt, QTimer
from PySide6.QtGui import QGuiApplication, QMouseEvent
from PySide6.QtWidgets import QApplication

from jjcad.ui.app import apply_theme
from jjcad.ui.layout_store import FALLBACK_MESSAGE, ScreenInfo, read_layout, write_json
from jjcad.ui.main_window import MainWindow
from tests.ui.conftest import activate, discard_changes
from tests.ui.test_e2e_window import _drag_title


def _launch(qtbot, qapp, session, path, screens=None):
    """A window with layout persistence on ``path``: what ``app.build`` does."""
    apply_theme(qapp)
    window = MainWindow(session)
    qtbot.addWidget(window, before_close_func=discard_changes)
    window.layout_notes = window.enable_layout_persistence(path, screens)
    window.show()
    qtbot.waitExposed(window)
    qapp.processEvents()
    activate(window, qtbot)
    qapp.processEvents()
    return window


def _real() -> QRect:
    return QGuiApplication.primaryScreen().availableGeometry()


def _sub(x: int, y: int, w: int, h: int, name: str = "sim") -> ScreenInfo:
    """A simulated monitor: a part of the real display, so every window stays
    where the window manager allows it."""
    real = _real()
    rect = QRect(real.x() + x, real.y() + y, w, h).intersected(real)
    return ScreenInfo(name, rect)


def _click_menu_entry(qtbot, window, command_id) -> None:
    """Click the View button (it only opens its menu) and then ``command_id`` in the menu."""
    button = window.region("app_bar").button("view.layout_menu")
    menu, action = button.menu(), button.action(command_id)
    assert menu is not None and action is not None
    clicked: list[str] = []

    def click_entry() -> None:
        if not menu.isVisible():
            QTimer.singleShot(50, click_entry)
            return
        clicked.append(action.text())
        qtbot.mouseClick(menu, Qt.MouseButton.LeftButton, pos=menu.actionGeometry(action).center())

    QTimer.singleShot(150, click_entry)
    qtbot.mouseClick(button, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: bool(clicked) and not menu.isVisible(), timeout=5000)


def _checks(window) -> dict[str, bool]:
    button = window.region("app_bar").button("view.layout_menu")
    button.refresh_checks()
    return {cid: button.action(cid).isChecked() for cid in ("view.show_browser", "view.show_command_panel")}


def _frame_inside(window, area: QRect) -> bool:
    return area.contains(window.frameGeometry())


def _drag_separator(window, qapp, dock, dx: int) -> None:
    """Drag the separator between the canvas and a side dock by ``dx``
    pixels: press, moves and release delivered to the main window, which
    owns the separator (QTest's moves would go to the widget under the
    pointer once it is over the canvas)."""
    rect = QRect(dock.mapTo(window, QPoint(0, 0)), dock.size())
    on_left = window.dockWidgetArea(dock) == Qt.DockWidgetArea.LeftDockWidgetArea
    x = rect.right() + 3 if on_left else rect.left() - 3
    start = QPoint(x, rect.center().y())
    assert window.childAt(start) is None, "not on the separator"

    def send(kind, pos, buttons, button=Qt.MouseButton.LeftButton):
        event = QMouseEvent(kind, QPointF(pos), QPointF(window.mapToGlobal(pos)), button, buttons, Qt.KeyboardModifier.NoModifier)
        QApplication.sendEvent(window, event)
        qapp.processEvents()

    send(QEvent.Type.MouseButtonPress, start, Qt.MouseButton.LeftButton)
    for i in range(1, 9):
        send(QEvent.Type.MouseMove, start + QPoint(dx * i // 8, 0), Qt.MouseButton.LeftButton)
    send(QEvent.Type.MouseButtonRelease, start + QPoint(dx, 0), Qt.MouseButton.NoButton)


def test_layout_comes_back_after_close_and_relaunch_and_reset_returns_to_default(qtbot, qapp, session, tmp_path):
    path = tmp_path / "layout.json"
    first = _launch(qtbot, qapp, session, path)
    assert first.layout_notes == [] and not path.exists()
    default_browser_width = first.docks["browser"].width()

    # hide the Command panel from the View menu, move the Browser to the right
    # side by its title bar, widen it by dragging the separator, resize the window
    _click_menu_entry(qtbot, first, "view.show_command_panel")
    assert first.docks["command_dialogs"].isHidden()
    assert first.statusBar().currentMessage() == "Command hidden. Show it again from the View menu."
    browser = first.docks["browser"]
    _drag_title(browser, first.mapToGlobal(QPoint(first.width() - 24, first.height() // 2)))
    qtbot.waitUntil(lambda: not browser.isFloating() and first.dockWidgetArea(browser) == Qt.DockWidgetArea.RightDockWidgetArea, timeout=5000)
    qapp.processEvents()
    width_before = browser.width()
    _drag_separator(first, qapp, browser, -60)
    qtbot.waitUntil(lambda: browser.width() >= width_before + 40, timeout=3000)
    first.resize(first.width() - 60, first.height() - 40)
    qapp.processEvents()
    expected_client = QRect(first.geometry())
    expected_browser_width = browser.width()
    assert _checks(first) == {"view.show_browser": True, "view.show_command_panel": False}
    assert first.close()
    saved = read_layout(path)
    assert saved["hidden_docks"] == ["command_line", "command_dialogs"] and saved["client"][2:] == [expected_client.width(), expected_client.height()]

    second = _launch(qtbot, qapp, session, path)
    assert second.layout_notes == []
    assert second.geometry() == expected_client, (second.geometry(), expected_client)
    browser2 = second.docks["browser"]
    assert second.dockWidgetArea(browser2) == Qt.DockWidgetArea.RightDockWidgetArea and not browser2.isFloating()
    assert abs(browser2.width() - expected_browser_width) <= 2, (browser2.width(), expected_browser_width)
    assert second.docks["command_dialogs"].isHidden() and not browser2.isHidden()
    assert _checks(second) == {"view.show_browser": True, "view.show_command_panel": False}
    assert _frame_inside(second, _real())

    # Reset layout from the View menu: default sides, everything shown, window fitted
    _click_menu_entry(qtbot, second, "view.reset_layout")
    qapp.processEvents()
    assert second.statusBar().currentMessage() == "Layout reset to the default"
    assert second.dockWidgetArea(browser2) == Qt.DockWidgetArea.LeftDockWidgetArea
    assert not second.docks["command_dialogs"].isHidden() and not browser2.isHidden()
    assert abs(browser2.width() - default_browser_width) <= 2
    assert second.dockWidgetArea(second.docks["command_dialogs"]) == Qt.DockWidgetArea.RightDockWidgetArea
    assert _frame_inside(second, _real()) and second.geometry() != expected_client
    # the delayed save wrote the reset; the command line stays hidden until the View menu turns it on (chunk 4 item 13, answer 6)
    qtbot.waitUntil(lambda: read_layout(path)["hidden_docks"] == ["command_line"], timeout=4000)
    assert _checks(second) == {"view.show_browser": True, "view.show_command_panel": True}


@pytest.mark.timing
def test_layout_is_written_shortly_after_a_change_so_a_crash_loses_nothing(qtbot, qapp, session, tmp_path):
    path = tmp_path / "layout.json"
    window = _launch(qtbot, qapp, session, path)
    title = window.docks["browser"].titleBarWidget()
    assert title.close_button is not None and title.close_button.isVisible()
    qtbot.mouseClick(title.close_button, Qt.MouseButton.LeftButton)
    assert window.docks["browser"].isHidden()
    assert window.statusBar().currentMessage() == "Browser hidden. Show it again from the View menu."
    started = time.perf_counter()
    qtbot.waitUntil(lambda: path.exists() and read_layout(path)["hidden_docks"] == ["command_line", "browser"], timeout=5000)  # the command line: hidden by default
    assert time.perf_counter() - started < 4.0
    assert window.docks["timeline"].titleBarWidget().close_button is None  # the timeline stays locked

    # "crash": no save on close, then relaunch
    window.layout_path = None
    window._layout_timer.stop()
    window.close()
    again = _launch(qtbot, qapp, session, path)
    assert again.docks["browser"].isHidden() and again.layout_notes == []
    _click_menu_entry(qtbot, again, "view.show_browser")
    assert not again.docks["browser"].isHidden() and _checks(again)["view.show_browser"]


def test_maximized_window_comes_back_maximized_with_its_normal_size(qtbot, qapp, session, tmp_path):
    path = tmp_path / "layout.json"
    window = _launch(qtbot, qapp, session, path)
    window.resize(window.width() - 100, window.height() - 80)
    qapp.processEvents()
    normal = QRect(window.geometry())
    window.showMaximized()
    qtbot.waitUntil(lambda: window.isMaximized(), timeout=5000)
    qapp.processEvents()
    assert window.close()
    assert read_layout(path)["maximized"] is True

    again = _launch(qtbot, qapp, session, path)
    qtbot.waitUntil(lambda: again.isMaximized(), timeout=5000)
    assert again.layout_notes == []
    again.showNormal()
    qtbot.waitUntil(lambda: not again.isMaximized(), timeout=5000)
    qapp.processEvents()
    assert _frame_inside(again, _real())
    if sys.platform == "win32":  # the window manager keeps the normal geometry; Xvfb has none
        assert again.geometry().size() == normal.size()


def _write(path, **overrides):
    data = {
        "schema_version": 1,
        "frame": [5000, 5000, 800, 600],
        "client": [5008, 5040, 784, 552],
        "maximized": False,
        "screen": {"name": "GONE", "geometry": [4000, 4000, 1920, 1080]},
        "dock_state": "",
        "hidden_docks": [],
        "floating_docks": {},
    }
    data.update(overrides)
    write_json(path, data)


def test_monitor_gone_brings_window_and_floating_dock_back_on_screen(qtbot, qapp, session, tmp_path):
    path = tmp_path / "layout.json"
    a, b = _sub(0, 0, 500, 450, "A"), _sub(500, 0, 500, 450, "B")
    assert b.available.width() >= 300, "the display is too narrow for two simulated monitors"
    first = _launch(qtbot, qapp, session, path, screens=[a, b])
    first.resize(380, 300)
    first.move(b.available.x() + 20, b.available.y() + 20)
    qapp.processEvents()
    browser = first.docks["browser"]
    _drag_title(browser, QPoint(b.available.x() + b.available.width() - 120, b.available.y() + 220))
    qtbot.waitUntil(lambda: browser.isFloating(), timeout=5000)
    qapp.processEvents()
    assert b.available.contains(first.frameGeometry().center()) and b.contains_centre(browser.frameGeometry())
    assert first.close()
    saved = read_layout(path)
    assert saved["screen"]["name"] and "browser" in saved["floating_docks"]

    second = _launch(qtbot, qapp, session, path, screens=[a])  # monitor B is gone
    assert second.layout_notes == []
    assert _frame_inside(second, a.available), (second.frameGeometry(), a.available)
    browser2 = second.docks["browser"]
    qtbot.waitUntil(lambda: browser2.isFloating(), timeout=5000)
    qtbot.waitUntil(lambda: a.available.contains(browser2.frameGeometry()), timeout=5000)
    assert second.geometry().size() == QRect(*saved["client"]).size()  # same size, new place


def test_smaller_screen_shrinks_the_window_to_fit(qtbot, qapp, session, tmp_path):
    path = tmp_path / "layout.json"
    big = _sub(0, 0, 1000, 650)
    first = _launch(qtbot, qapp, session, path, screens=[big])
    first.resize(900, 560)
    first.move(big.available.x() + 30, big.available.y() + 20)
    qapp.processEvents()
    assert first.close()
    small = _sub(0, 0, 700, 500)
    second = _launch(qtbot, qapp, session, path, screens=[small])
    assert second.layout_notes == []
    assert _frame_inside(second, small.available), (second.frameGeometry(), small.available)
    assert second.width() <= 700 and second.height() <= 500


def test_saved_place_far_off_any_monitor_lands_on_the_primary(qtbot, qapp, session, tmp_path):
    path = tmp_path / "layout.json"
    _write(path)
    screen = _sub(0, 0, 900, 600)
    window = _launch(qtbot, qapp, session, path, screens=[screen])
    assert window.layout_notes == []
    assert _frame_inside(window, screen.available), (window.frameGeometry(), screen.available)
    assert window.geometry().size() == QRect(5008, 5040, 784, 552).size()


@pytest.mark.parametrize(
    "corruption",
    ["not json{", json.dumps({"schema_version": 99}), "TRUNCATED_STATE", "WRONG_TYPES"],
)
def test_bad_layout_file_falls_back_to_the_default_with_a_message(qtbot, qapp, session, tmp_path, corruption):
    path = tmp_path / "layout.json"
    if corruption == "TRUNCATED_STATE":
        _write(path, frame=[40, 40, 800, 600], client=[48, 80, 784, 552], dock_state=base64.b64encode(b"\xff\x00garbage").decode())
    elif corruption == "WRONG_TYPES":
        _write(path, frame="wide", maximized="no")
    else:
        path.write_text(corruption)
    screen = _sub(0, 0, 900, 600)
    window = _launch(qtbot, qapp, session, path, screens=[screen])
    assert window.layout_notes == [FALLBACK_MESSAGE]
    assert window.statusBar().currentMessage() == FALLBACK_MESSAGE
    assert _frame_inside(window, screen.available), (window.frameGeometry(), screen.available)
    assert window.dockWidgetArea(window.docks["browser"]) == Qt.DockWidgetArea.LeftDockWidgetArea
    assert window.dockWidgetArea(window.docks["command_dialogs"]) == Qt.DockWidgetArea.RightDockWidgetArea
    assert all(not d.isHidden() and not d.isFloating() for rid, d in window.docks.items() if rid != "command_line")
    assert window.docks["command_line"].isHidden()  # hidden until the View menu turns it on (chunk 4 item 13, answer 6)
    if corruption == "TRUNCATED_STATE":
        assert window.geometry().size() == QRect(48, 80, 784, 552).size()  # the geometry part was fine
    assert window.close()
    assert read_layout(path)["schema_version"] == 1  # a good file replaced the bad one
    again = _launch(qtbot, qapp, session, path, screens=[screen])
    assert again.layout_notes == []


def test_layout_survives_a_plugin_loading(qtbot, qapp, session, manager, tmp_path):
    """A rebuild of the regions (a plugin loads) keeps the dock arrangement."""
    import types

    from PySide6.QtWidgets import QWidget

    from jjcad.api import Plugin

    path = tmp_path / "layout.json"
    window = _launch(qtbot, qapp, session, path)
    _click_menu_entry(qtbot, window, "view.show_command_panel")
    browser = window.docks["browser"]
    _drag_title(browser, window.mapToGlobal(QPoint(window.width() - 24, window.height() // 2)))
    qtbot.waitUntil(lambda: not browser.isFloating() and window.dockWidgetArea(browser) == Qt.DockWidgetArea.RightDockWidgetArea, timeout=5000)

    module = types.ModuleType("layout_plugin")

    class LayoutPlugin(Plugin):
        name = "layout_plugin"

        def activate(self, ctx):
            ctx.register_region("extra.dock", "left_dock", lambda s, p: QWidget(p), "Extra")

    module.PLUGIN = LayoutPlugin()
    manager.load_module(module)
    qtbot.waitUntil(lambda: "extra.dock" in window.docks, timeout=5000)
    assert window.dockWidgetArea(window.docks["browser"]) == Qt.DockWidgetArea.RightDockWidgetArea
    assert window.docks["command_dialogs"].isHidden()
    assert window.dockWidgetArea(window.docks["extra.dock"]) == Qt.DockWidgetArea.LeftDockWidgetArea
    manager.unload("layout_plugin")
    qtbot.waitUntil(lambda: "extra.dock" not in window.docks, timeout=5000)
    assert window.dockWidgetArea(window.docks["browser"]) == Qt.DockWidgetArea.RightDockWidgetArea
    assert window.docks["command_dialogs"].isHidden()
