"""Helper run by ``test_relaunch.py`` in a subprocess: the real launch path
(``jjcad.ui.app.build``) with the layout file in ``JJCAD_DATA_DIR``.

``change``: change the layout with real input (drag the Browser to the
right side by its title bar, click the x on the Command panel, resize the
window), quit, and print what was set. ``report``: launch, print what came
back, quit. The test compares the two. ``units``: launch, print the empty
design's unit and the Browser's Units row as the screen shows it, quit.
``session``: launch, print what the session was made with, quit.

Not a test module itself (leading underscore)."""

from __future__ import annotations

import json
import sys

from PySide6.QtCore import QEvent, QPoint, QPointF, Qt, qInstallMessageHandler
from PySide6.QtGui import QMouseEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from jjcad.ui.app import build
from jjcad.ui.layout_store import layout_path


def drag_title(dock, to_global: QPoint, steps: int = 12) -> None:
    title = dock.titleBarWidget()
    start_local = QPoint(title.width() // 2, title.height() // 2)
    start_global = title.mapToGlobal(start_local)
    QTest.mousePress(title, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start_local)
    for i in range(1, steps + 1):
        point = start_global + (to_global - start_global) * i / steps
        QTest.qWait(25)
        # a synchronous move event, as tests/ui/conftest.py's move_mouse sends, never QTest.mouseMove, which can move the real pointer (decision 67)
        event = QMouseEvent(
            QEvent.Type.MouseMove, QPointF(title.mapFromGlobal(point)), QPointF(point),
            Qt.MouseButton.NoButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
        )
        QApplication.sendEvent(title, event)
    QTest.mouseRelease(title, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, title.mapFromGlobal(to_global), 25)


def state(window) -> dict:
    geometry = window.geometry()
    frame = window.frameGeometry()
    screen = window.screen().availableGeometry()
    return {
        "geometry": [geometry.x(), geometry.y(), geometry.width(), geometry.height()],
        "frame_inside_screen": screen.contains(frame),
        "browser_area": int(window.dockWidgetArea(window.docks["browser"]).value),
        "browser_width": window.docks["browser"].width(),
        "browser_floating": window.docks["browser"].isFloating(),
        "command_hidden": window.docks["command_dialogs"].isHidden(),
        "timeline_area": int(window.dockWidgetArea(window.docks["timeline"]).value),
        "status": window.statusBar().currentMessage(),
        "notes": list(getattr(window, "layout_notes", [])),
    }


def made_with(session) -> dict:
    """What a launch made its session with: the window's and the MCP server's are compared (item E8d)."""
    from jjcad.api import registry_json
    from jjcad.core import logging_setup
    from jjcad.core.document import reading_registry

    return {
        "reads_with_its_own_registry": session.registry is reading_registry(),
        "registry": session.registry.dumps(registry_json(session.registry)),
        "feature_owners": {name: session.registry.feature_owner(name) for name in sorted(session.registry.feature_types())},
        "preferences": session.preferences.to_dict(),
        "unit": session.document.display_unit.value,
        "crash_reports": [sys.excepthook is not sys.__excepthook__, logging_setup._native is not None],
    }


def main(argv: list[str]) -> int:
    mode = argv[0]
    warnings: list[str] = []
    qInstallMessageHandler(lambda _mode, _ctx, message: warnings.append(message))
    app, window, session = build([sys.argv[0]])
    window.layout_notes = []  # build() already showed any note in the status bar; keep it in "status"
    QTest.qWaitForWindowExposed(window)
    window.activateWindow()
    QTest.qWait(300)
    app.processEvents()
    result: dict = {"mode": mode, "warnings": warnings, "layout_file": str(layout_path())}
    if mode == "change":
        browser = window.docks["browser"]
        drag_title(browser, window.mapToGlobal(QPoint(window.width() - 24, window.height() // 2)))
        for _ in range(100):
            app.processEvents()
            QTest.qWait(20)
            if not browser.isFloating() and window.dockWidgetArea(browser) == Qt.DockWidgetArea.RightDockWidgetArea:
                break
        close_button = window.docks["command_dialogs"].titleBarWidget().close_button
        QTest.mouseClick(close_button, Qt.MouseButton.LeftButton)
        window.resize(window.width() - 80, window.height() - 60)
        app.processEvents()
        QTest.qWait(200)
        result["before_quit"] = state(window)
    elif mode == "units":
        # the launch's empty design and its Browser row, as the screen shows it (chunk 6b item N26's review)
        row = window.region("browser").units_row
        QTest.qWait(300)
        app.processEvents()
        top_left = row.mapTo(window, QPoint(0, 0))
        image = window.screen().grabWindow(window.winId(), top_left.x(), top_left.y(), row.width(), row.height()).toImage()
        result["offered"] = window.region("command_dialogs").active_command  # a recovery copy left by a crash (item E13)
        result["units"] = {
            "document": session.document.display_unit.value,
            "row": row.label.text(),
            "ink": [
                any(min(c.red(), c.green(), c.blue()) >= 150 for c in (image.pixelColor(x, y) for y in range(image.height())))
                for x in range(image.width())
            ],
        }
    elif mode == "session":
        result["session"] = made_with(session)
    else:
        result["after_launch"] = state(window)
    session.dirty = False
    closed = window.close()  # saves the layout
    result["closed"] = closed
    app.processEvents()
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
