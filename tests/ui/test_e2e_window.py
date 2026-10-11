"""End-to-end check of the real main window after the interactions that
broke the chunk 2 hands-on check on Windows: every navigation button is
clicked, faces are hovered with the real cursor, the docks are resized and
the timeline is floated and re-docked (what a drag does), the window is
maximized and restored. Then the on-screen pixels are inspected:

* the navigation bar on screen equals the widget's own clean rendering,
* the timeline dock spans the full window width at the bottom,
* the status bar is visible inside the window and inside the screen, with
  the renderer name on the right and the hovered element ID on the left.

A screenshot of the whole window (``test-output/e2e_window.png``) is
written on every run; CI uploads ``test-output/`` as an artifact so the
result can be seen, not just trusted.
"""

from __future__ import annotations

import sys

import pytest
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QCursor, QGuiApplication, QImage
from PySide6.QtWidgets import QLabel
from PySide6.QtTest import QTest

from jjcad.core.sample import sample_document
from tests.ui.conftest import OUTPUT_DIR, logical_point

MAX_MEAN_DIFF = 6.0  # per channel, navbar on screen vs its own rendering
MAX_BAD_FRACTION = 0.02  # pixels differing by more than 32 in a channel


def _screenshot(window) -> QImage:
    QTest.qWait(250)  # let the compositor present the last frame
    screen = window.screen() or QGuiApplication.primaryScreen()
    pixmap = screen.grabWindow(window.winId())
    return pixmap.toImage().convertToFormat(QImage.Format.Format_RGB888)


def _crop(image: QImage, rect: QRect, ratio: float) -> QImage:
    return image.copy(
        round(rect.x() * ratio), round(rect.y() * ratio), round(rect.width() * ratio), round(rect.height() * ratio)
    )


def _compare(actual: QImage, expected: QImage) -> tuple[float, float]:
    """Mean per-channel difference and the fraction of pixels off by more than 32."""
    width = min(actual.width(), expected.width())
    height = min(actual.height(), expected.height())
    total = diff_sum = bad = 0
    for y in range(height):
        for x in range(width):
            a, e = actual.pixelColor(x, y), expected.pixelColor(x, y)
            d = (abs(a.red() - e.red()), abs(a.green() - e.green()), abs(a.blue() - e.blue()))
            diff_sum += sum(d)
            bad += max(d) > 32
            total += 1
    return diff_sum / (3 * total), bad / total


def _hover_with_real_cursor(canvas, point: QPoint, qtbot) -> None:
    """Move the real pointer: the event travels through the window system,
    the way it does for the user (``QTest.mouseMove`` does the same, but
    returns before the event arrives)."""
    QCursor.setPos(canvas.mapToGlobal(point))
    QTest.qWait(50)
    QCursor.setPos(canvas.mapToGlobal(point + QPoint(1, 0)))
    qtbot.waitUntil(lambda: canvas.underMouse() or canvas.hovered is not None, timeout=3000)


def test_window_survives_navigation_dock_and_resize_interactions(canvas, window, session, qtbot, qapp):
    session.set_document(sample_document(session.registry))
    navbar = window.region("navbar")
    window.activateWindow()
    window.raise_()
    qtbot.waitUntil(lambda: window.isActiveWindow(), timeout=5000)

    # 1. every navigation button
    before = canvas.scene.camera_direction()
    canvas.scene.set_view("top")
    for command_id in ("view.orbit", "view.pan", "view.zoom"):
        qtbot.mouseClick(navbar.buttons[command_id], Qt.MouseButton.LeftButton)
        assert canvas.mode == command_id.split(".")[1]
        qtbot.mouseClick(navbar.buttons[command_id], Qt.MouseButton.LeftButton)
        assert canvas.mode is None
    qtbot.mouseClick(navbar.buttons["view.home"], Qt.MouseButton.LeftButton)
    assert canvas.scene.camera_direction() == pytest.approx(before)
    canvas.scene.zoom(3.0)
    qtbot.mouseClick(navbar.buttons["view.fit"], Qt.MouseButton.LeftButton)
    w, h = canvas.scene.size()
    reserve = canvas._reserve_px()
    corners = [canvas.scene.project(x, y, z) for x in (0, 40) for y in (0, 20) for z in (0, 10)]
    assert all(0 < cx < w and 0 < cy < h - reserve for cx, cy in corners), corners

    # 2. hover with the real cursor: status bar shows the element ID
    session.run("view.top")
    centre = QPoint(canvas.width() // 2, (canvas.height() - canvas.reserved_bottom) // 2)
    _hover_with_real_cursor(canvas, centre, qtbot)
    qtbot.waitUntil(lambda: canvas.hovered == "F:Box1:top", timeout=3000)
    assert window.statusBar().currentMessage() == "F:Box1:top"
    corner = QPoint(4, 4)
    _hover_with_real_cursor(canvas, corner, qtbot)
    qtbot.waitUntil(lambda: canvas.hovered is None, timeout=3000)
    assert window.statusBar().currentMessage() == ""

    # 3. docks: widen the browser, float and re-dock the timeline (a drag)
    browser = window.docks["browser"]
    timeline = window.docks["timeline"]
    window.resizeDocks([browser], [360], Qt.Orientation.Horizontal)
    qapp.processEvents()
    timeline.setFloating(True)
    qtbot.waitUntil(lambda: timeline.isFloating())
    timeline.setFloating(False)
    qtbot.waitUntil(lambda: not timeline.isFloating())
    assert window.dockWidgetArea(timeline) == Qt.DockWidgetArea.BottomDockWidgetArea
    window.resizeDocks([browser], [280], Qt.Orientation.Horizontal)
    qapp.processEvents()

    # 4. maximize and restore
    normal = window.geometry()
    window.showMaximized()
    qtbot.waitUntil(lambda: window.isMaximized(), timeout=5000)
    qapp.processEvents()
    window.showNormal()
    qtbot.waitUntil(lambda: not window.isMaximized(), timeout=5000)
    window.setGeometry(normal)
    qapp.processEvents()
    session.run("view.iso")
    _hover_with_real_cursor(canvas, logical_point(canvas, *canvas.scene.project(20, 10, 10)), qtbot)
    qtbot.waitUntil(lambda: canvas.hovered == "F:Box1:top", timeout=3000)
    qapp.processEvents()

    # 5. what is actually on screen
    shot = _screenshot(window)
    OUTPUT_DIR.mkdir(exist_ok=True)
    shot.save(str(OUTPUT_DIR / "e2e_window.png"))
    ratio = window.devicePixelRatioF()
    assert shot.width() >= window.width() * ratio - 2 and shot.height() >= window.height() * ratio - 2

    # navigation bar pixels are clean: on screen equals the widget's own render
    navbar_rect = QRect(navbar.mapTo(window, QPoint(0, 0)), navbar.size())
    on_screen = _crop(shot, navbar_rect, ratio)
    clean = navbar.grab().toImage().convertToFormat(QImage.Format.Format_RGB888)
    on_screen.save(str(OUTPUT_DIR / "e2e_navbar_screen.png"))
    clean.save(str(OUTPUT_DIR / "e2e_navbar_clean.png"))
    mean_diff, bad_fraction = _compare(on_screen, clean)
    assert mean_diff <= MAX_MEAN_DIFF and bad_fraction <= MAX_BAD_FRACTION, (mean_diff, bad_fraction)
    assert all(not b.isChecked() for b in navbar.buttons.values())

    # timeline spans the full width at the bottom, above the status bar
    timeline_rect = QRect(timeline.mapTo(window, QPoint(0, 0)), timeline.size())
    assert timeline_rect.width() >= window.width() - 4, timeline_rect
    status = window.statusBar()
    status_rect = QRect(status.mapTo(window, QPoint(0, 0)), status.size())
    assert timeline_rect.bottom() <= status_rect.top() + 1, (timeline_rect, status_rect)

    # status bar visible inside the window and the screen, renderer on the right, hover ID on the left
    assert status.isVisible() and status.height() > 10
    assert status_rect.bottom() <= window.height() and status_rect.width() >= window.width() - 2
    screen_rect = (window.screen() or QGuiApplication.primaryScreen()).availableGeometry()
    assert screen_rect.contains(window.frameGeometry()), (window.frameGeometry(), screen_rect)
    renderer = window.findChild(QLabel, "status:renderer")
    assert renderer is not None and renderer.isVisible() and renderer.text() == canvas.renderer_info()["renderer"]
    assert status.currentMessage() == "F:Box1:top"
    if sys.platform == "win32":
        assert "GDI" not in renderer.text()  # Microsoft's software fallback means no real OpenGL
