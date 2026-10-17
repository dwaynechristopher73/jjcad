"""Helper run by ``test_picking_scale.py`` in a subprocess with
``QT_SCALE_FACTOR`` set. It builds the real host window with the built-in
plugins, hovers and clicks known positions in logical coordinates, and
prints the picked and selected element IDs as JSON on the last line.

Not a test module itself (leading underscore)."""

from __future__ import annotations

import json
import os
import sys

from PySide6.QtCore import QEvent, QPoint, QPointF, Qt, qInstallMessageHandler
from PySide6.QtGui import QMouseEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from jjcad.core.commands import AddFeature
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry
from jjcad.core.session import Session
from jjcad.plugins.solid.features import BoxFeature
from jjcad.ui.app import apply_theme
from jjcad.ui.main_window import MainWindow
from jjcad.ui.viewer import configure_surface_format

L, W, H = 40, 20, 10


def main() -> int:
    expected_scale = float(os.environ.get("QT_SCALE_FACTOR", "1"))
    warnings: list[str] = []
    qInstallMessageHandler(lambda _mode, _ctx, message: warnings.append(message))
    configure_surface_format()
    app = QApplication(sys.argv)
    apply_theme(app)
    manager = PluginManager(registry)
    manager.load_all()
    session = Session(registry)
    window = MainWindow(session)
    for dock in window.docks.values():
        dock.hide()  # give the canvas the room on a small runner display
    window.show()
    app.processEvents()
    QTest.qWaitForWindowExposed(window)
    canvas = window.region("canvas")
    result: dict = {"scale": expected_scale, "ratio": canvas.devicePixelRatioF(), "warnings": warnings}
    if canvas.scene is None or not canvas.scene.is_attached:
        result["skip"] = canvas.error or "scene not attached"
        print(json.dumps(result))
        return 0
    session.push(AddFeature(session.document, BoxFeature("Box1", {"length": L, "width": W, "height": H})))
    picks: dict[str, str | None] = {}

    def hover(name: str, point: QPoint) -> None:
        # a synchronous move event (QTest.mouseMove delivers through the window system, later)
        event = QMouseEvent(
            QEvent.Type.MouseMove, QPointF(point), QPointF(canvas.mapToGlobal(point)),
            Qt.MouseButton.NoButton, Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier,
        )
        app.sendEvent(canvas, event)
        picks[name] = canvas.hovered

    def at(x: float, y: float, z: float) -> QPoint:
        px, py = canvas.scene.project(x, y, z)
        point = canvas.from_device(px, py)
        return QPoint(round(point.x()), round(point.y()))

    session.run("view.top")
    hover("top-centre", QPoint(canvas.width() // 2, canvas.height() // 2))
    hover("top-corner", QPoint(3, canvas.height() - 3))
    session.run("view.front")
    hover("front-centre", QPoint(canvas.width() // 2, canvas.height() // 2))
    session.run("view.iso")
    hover("iso-top", at(L / 2, W / 2, H))
    hover("iso-front", at(L, W / 2, H / 2))
    hover("iso-left", at(L / 2, 0, H / 2))
    # clicks: select a face, add an edge with Ctrl, click empty space to clear
    QTest.mouseClick(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, at(L / 2, W / 2, H))
    selected = {"face": list(session.selection)}
    QTest.mouseClick(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.ControlModifier, at(L, W / 2, H))
    selected["face+edge"] = sorted(session.selection)
    QTest.mouseClick(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(3, 3))
    selected["cleared"] = list(session.selection)
    # box selection: a left drag around the whole part in the top view
    session.run("view.top")
    corners = [at(x, y, z) for x in (0, L) for y in (0, W) for z in (0, H)]
    start = QPoint(min(p.x() for p in corners) - 6, min(p.y() for p in corners) - 6)
    end = QPoint(max(p.x() for p in corners) + 6, max(p.y() for p in corners) + 6)
    QTest.mousePress(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start)
    for point in (QPoint((start.x() + end.x()) // 2, (start.y() + end.y()) // 2), end):
        event = QMouseEvent(
            QEvent.Type.MouseMove, QPointF(point), QPointF(canvas.mapToGlobal(point)),
            Qt.MouseButton.NoButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
        )
        app.sendEvent(canvas, event)
    QTest.mouseRelease(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, end)
    selected["box"] = sorted(session.selection)
    result["picks"] = picks
    result["selected"] = selected
    result["canvas_logical"] = [canvas.width(), canvas.height()]
    result["canvas_physical"] = list(canvas.scene.size())
    session.dirty = False  # a dirty document would raise the save prompt, with nobody to answer it
    window.close()
    manager.unload_all()
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
