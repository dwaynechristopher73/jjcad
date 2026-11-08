"""End-to-end check of the real main window after the interactions that
broke the chunk 2 hands-on check on Windows: every navigation button is
clicked, faces are hovered with the real cursor, the docks are resized, the
timeline's title bar is dragged (it must stay put), the window is
maximized and restored. Then the on-screen pixels are inspected:

* the navigation bar on screen equals the widget's own clean rendering,
* the timeline dock spans the full window width at the bottom,
* the status bar is visible inside the window and inside the screen, with
  the renderer name and the selection count on the right and the hovered
  element ID on the left,
* a click on the hovered face selects it and the face turns blue on screen.

Chunk 5 added its three interactions to the same run, each on the real
window: the S key opens the command search over the canvas (grabbed from
the screen while open, ``e2e_command_search.png``) and Enter runs the top
match; a right click opens the marking menu, the hovered item is the accent
blue on screen (``e2e_marking_menu.png``) and clicking it runs Fit; a left
drag draws the rubber band on screen and selects everything inside it.

Dock drags are real press, move and release sequences on the title bars,
not ``setFloating`` calls: the second hands-on check found that a floated
dock would not re-dock by drag, which the API path never exercises.

The real-pointer hovers go through ``tests/ui/real_pointer.py``: the pointer
and the foreground are shared with whoever sits at the PC, so a hover the
canvas never sees fails saying what took the pointer (session 4d).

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
from jjcad.ui.main_window import STATUS_LABEL_MARGIN
from tests.ui.conftest import OUTPUT_DIR, logical_point, move_mouse
from tests.ui.real_pointer import check_still_seen, hover_with_real_cursor
from tests.ui.test_marking_menu import empty_point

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


def _drag_title(dock, to_global: QPoint, steps: int = 12) -> None:
    """Drag a dock by its title bar with press, moves and release, the way
    the user does. Each move is addressed in the title bar's own
    coordinates, which follow the dock while it floats. The moves are
    synthesized (``move_mouse``), never ``QTest.mouseMove``, which can move
    the real pointer, and only the end-to-end test may (decision 67)."""
    title = dock.titleBarWidget()
    start_local = QPoint(title.width() // 2, title.height() // 2)
    start_global = title.mapToGlobal(start_local)
    QTest.mousePress(title, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start_local)
    for i in range(1, steps + 1):
        point = start_global + (to_global - start_global) * i / steps
        QTest.qWait(25)
        move_mouse(title, title.mapFromGlobal(point), Qt.MouseButton.LeftButton)
    QTest.mouseRelease(title, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, title.mapFromGlobal(to_global), 25)


def _is_accent_blue(colour) -> bool:
    return colour.blue() > colour.red() + 60 and colour.blue() > colour.green()


def _pixel_in_window(shot: QImage, window, widget, local: QPoint):
    at = widget.mapTo(window, local)
    ratio = window.devicePixelRatioF()
    return shot.pixelColor(round(at.x() * ratio), round(at.y() * ratio))


def _timeline_rect(window) -> QRect:
    timeline = window.docks["timeline"]
    return QRect(timeline.mapTo(window, QPoint(0, 0)), timeline.size())


def _navigation_dock_and_resize_interactions(canvas, window, session, qtbot, qapp):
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

    # 2. hover with the real cursor: the face highlights and the status bar names no element ID (F7); a click selects it
    session.run("view.top")
    centre = QPoint(canvas.width() // 2, (canvas.height() - canvas.reserved_bottom) // 2)
    hover_with_real_cursor(canvas, centre, qtbot, until=lambda: canvas.hovered == "F:Box1:top", what="the top face hovered")
    assert window.statusBar().currentMessage() == ""  # the highlight is the feedback, as in Fusion: no F:Box1:top on the bar (F7)
    QTest.mouseClick(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, centre)
    assert session.selection == ["F:Box1:top"]
    selection_label = window.findChild(QLabel, "status:selection")
    assert selection_label is not None and selection_label.text() == "1 Face selected"
    corner = QPoint(4, 4)
    hover_with_real_cursor(canvas, corner, qtbot, until=lambda: canvas.hovered is None, what="nothing hovered")
    assert window.statusBar().currentMessage() == ""
    QTest.mouseClick(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, corner)  # empty space clears
    assert session.selection == [] and selection_label.text() == ""

    # 3. docks: widen the browser, try to drag the timeline away (it is locked)
    browser = window.docks["browser"]
    timeline = window.docks["timeline"]
    window.resizeDocks([browser], [360], Qt.Orientation.Horizontal)
    qapp.processEvents()
    _drag_title(timeline, window.mapToGlobal(QPoint(window.width() // 2, window.height() // 3)))
    qapp.processEvents()
    assert not timeline.isFloating()
    assert window.dockWidgetArea(timeline) == Qt.DockWidgetArea.BottomDockWidgetArea
    assert _timeline_rect(window).width() >= window.width() - 4
    window.resizeDocks([browser], [280], Qt.Orientation.Horizontal)
    qapp.processEvents()
    OUTPUT_DIR.mkdir(exist_ok=True)

    # 3b. the S key: the command search opens over the canvas; Enter runs the top match
    session.run("view.iso")
    QTest.keyClick(window, Qt.Key.Key_S)
    search = window.command_search
    assert search is not None and search.isVisible() and not search.isWindow()
    qtbot.waitUntil(lambda: search.field.hasFocus(), timeout=3000)
    QTest.keyClicks(search.field, "top")
    assert [cid for cid, _enabled in search.rows()] == ["view.top"]
    shot = _screenshot(window)
    shot.save(str(OUTPUT_DIR / "e2e_command_search.png"))
    row = search.row_rect("view.top")
    assert _is_accent_blue(_pixel_in_window(shot, window, search.tree.viewport(), row.center())), "the highlighted row is not on screen"
    QTest.keyClick(search.field, Qt.Key.Key_Return)
    assert window.command_search is None
    assert canvas.scene.camera_direction() == pytest.approx((0, 0, -1), abs=1e-6)

    # 3c. the marking menu: right-click empty canvas, the hovered item is blue on screen, Fit runs
    canvas.scene.zoom(0.5)
    canvas.scene.pan(canvas.scene.size()[0] // 2 + 40, 0)
    w, h = canvas.scene.size()
    corners = [canvas.scene.project(x, y, z) for x in (0, 40) for y in (0, 20) for z in (0, 10)]
    assert not all(0 < cx < w and 0 < cy < h - reserve for cx, cy in corners)
    qtbot.mouseClick(canvas, Qt.MouseButton.RightButton, pos=empty_point(canvas))
    menu = window.marking_menu
    assert menu is not None and menu.isVisible() and not menu.isWindow()
    assert {d: item.spec.id for d, item in menu.items.items()}["ne"] == "view.fit"
    move_mouse(menu, menu.item_rect("ne").center())
    assert menu.hovered == "ne"
    shot = _screenshot(window)
    shot.save(str(OUTPUT_DIR / "e2e_marking_menu.png"))
    assert _is_accent_blue(_pixel_in_window(shot, window, menu, menu.item_rect("ne").center())), "the hovered item is not on screen"
    home_pixel = _pixel_in_window(shot, window, menu, menu.item_rect("nw").center() - QPoint(menu.item_width // 2 - 3, 0))
    assert not _is_accent_blue(home_pixel)  # an item that is not hovered is drawn in the panel grey
    qtbot.mouseClick(menu, Qt.MouseButton.LeftButton, pos=menu.item_rect("ne").center())
    assert window.marking_menu is None
    corners = [canvas.scene.project(x, y, z) for x in (0, 40) for y in (0, 20) for z in (0, 10)]
    assert all(0 < cx < w and 0 < cy < h - reserve for cx, cy in corners), corners

    # 3d. box selection: a left drag draws the band on screen and selects everything inside
    projected = [logical_point(canvas, *c) for c in corners]
    start = QPoint(min(p.x() for p in projected) - 8, min(p.y() for p in projected) - 8)
    end = QPoint(max(p.x() for p in projected) + 8, max(p.y() for p in projected) + 8)
    QTest.mousePress(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start)
    move_mouse(canvas, QPoint((start.x() + end.x()) // 2, (start.y() + end.y()) // 2), Qt.MouseButton.LeftButton)
    move_mouse(canvas, end, Qt.MouseButton.LeftButton)
    band = canvas._band
    assert band is not None and band.isVisible() and not band.isWindow()
    shot = _screenshot(window)
    shot.save(str(OUTPUT_DIR / "e2e_rubber_band.png"))
    assert _is_accent_blue(_pixel_in_window(shot, window, canvas, QPoint(start.x(), (start.y() + end.y()) // 2))), "the band's frame is not on screen"
    QTest.mouseRelease(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, end)
    assert not band.isVisible()
    assert len(session.selection) == 32 and selection_label.text().endswith(" selected")  # 7 faces, 15 edges, 10 vertices of the filleted box
    QTest.mouseClick(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(4, 4))
    assert session.selection == []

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
    top_point = logical_point(canvas, *canvas.scene.project(20, 10, 10))
    top_target = hover_with_real_cursor(canvas, top_point, qtbot, until=lambda: canvas.hovered == "F:Box1:top", what="the top face hovered")
    QTest.mouseClick(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, top_point)
    assert session.selection == ["F:Box1:top"]  # the screenshot below shows the selected face
    qapp.processEvents()

    # 5. what is actually on screen
    shot = _screenshot(window)
    OUTPUT_DIR.mkdir(exist_ok=True)
    shot.save(str(OUTPUT_DIR / "e2e_window.png"))
    ratio = window.devicePixelRatioF()
    assert shot.width() >= window.width() * ratio - 2 and shot.height() >= window.height() * ratio - 2

    # the selected face is on screen in blue (checked on the final frame: under
    # Xvfb an earlier grab can precede the compositor's first GL blit)
    at = canvas.mapTo(window, top_point)
    colour = shot.pixelColor(round(at.x() * ratio), round(at.y() * ratio))
    assert colour.blue() > colour.red() + 60 and colour.blue() > colour.green(), colour.getRgb()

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

    # status bar visible inside the window and the screen, renderer on the right, no hover ID on the left (F7)
    assert status.isVisible() and status.height() > 10
    assert status_rect.bottom() <= window.height() and status_rect.width() >= window.width() - 2
    screen_rect = (window.screen() or QGuiApplication.primaryScreen()).availableGeometry()
    assert screen_rect.contains(window.frameGeometry()), (window.frameGeometry(), screen_rect)
    renderer = window.findChild(QLabel, "status:renderer")
    assert renderer is not None and renderer.isVisible() and renderer.text() == canvas.renderer_info()["renderer"]
    check_still_seen(canvas, top_target, lambda: canvas.hovered == "F:Box1:top" and "F:" not in status.currentMessage(), "the top face hovered with no ID on the status bar")
    assert selection_label.isVisible() and selection_label.text() == "1 Face selected"
    if sys.platform == "win32":
        assert "GDI" not in renderer.text()  # Microsoft's software fallback means no real OpenGL
    # the renderer text stops short of the window edge
    text_right = renderer.mapTo(window, QPoint(renderer.contentsRect().right(), 0)).x()
    assert text_right <= window.width() - STATUS_LABEL_MARGIN + 1, (text_right, window.width())


def test_window_survives_navigation_dock_and_resize_interactions(canvas, window, session, qtbot, qapp):
    """The interactions above, with the real pointer put back where the test found it when it ends, pass or
    fail (decision 59, 2026-10-27): left on the canvas, it rested over the next test window's canvas, the lead
    in session 7c's one unexplained local failure."""
    start = QCursor.pos()
    try:
        _navigation_dock_and_resize_interactions(canvas, window, session, qtbot, qapp)
    finally:
        QCursor.setPos(start)  # decision 59: where the test found it, pass or fail
    back = QCursor.pos()
    assert (back - start).manhattanLength() <= 1, f"the real pointer was left at {(back.x(), back.y())}, not put back at {(start.x(), start.y())}"


def test_timeline_cannot_be_dragged_floated_or_closed(canvas, window, qapp):
    """Locked like Fusion's timeline: a drag on its title bar changes nothing."""
    timeline = window.docks["timeline"]
    before = _timeline_rect(window)
    assert not timeline.features()  # NoDockWidgetFeatures
    for target in (QPoint(window.width() // 2, window.height() // 3), QPoint(40, window.height() // 2), QPoint(window.width() - 40, window.height() // 2)):
        _drag_title(timeline, window.mapToGlobal(target))
        qapp.processEvents()
        assert not timeline.isFloating()
        assert window.dockWidgetArea(timeline) == Qt.DockWidgetArea.BottomDockWidgetArea
        assert timeline.isVisible()
    after = _timeline_rect(window)
    assert after == before, (before, after)
    assert after.width() >= window.width() - 4


@pytest.mark.parametrize(
    "region_id, home, far",
    [
        ("browser", Qt.DockWidgetArea.LeftDockWidgetArea, Qt.DockWidgetArea.RightDockWidgetArea),
        ("command_dialogs", Qt.DockWidgetArea.RightDockWidgetArea, Qt.DockWidgetArea.LeftDockWidgetArea),
    ],
)
def test_side_dock_floats_by_drag_and_redocks_by_drag(canvas, window, qtbot, qapp, region_id, home, far):
    """What the second hands-on check found broken: a dock floated by drag
    must dock again when dragged back onto its allowed side."""
    dock = window.docks[region_id]
    title = dock.titleBarWidget()
    assert title.objectName() == "dock_title"
    # drag out over the canvas: the dock floats and follows the pointer
    canvas_centre = canvas.mapToGlobal(QPoint(canvas.width() // 2, canvas.height() // 2))
    _drag_title(dock, canvas_centre)
    qtbot.waitUntil(lambda: dock.isFloating(), timeout=3000)
    assert dock.isWindow() and dock.titleBarWidget() is title  # the theme's title bar, no native frame
    # drag back onto the home side: it docks there
    edge_x = 24 if home == Qt.DockWidgetArea.LeftDockWidgetArea else window.width() - 24
    _drag_title(dock, window.mapToGlobal(QPoint(edge_x, window.height() // 2)))
    qtbot.waitUntil(lambda: not dock.isFloating(), timeout=3000)
    assert window.dockWidgetArea(dock) == home
    # and the other allowed side works the same way
    _drag_title(dock, canvas_centre)
    qtbot.waitUntil(lambda: dock.isFloating(), timeout=3000)
    other_x = window.width() - 24 if far == Qt.DockWidgetArea.RightDockWidgetArea else 24
    _drag_title(dock, window.mapToGlobal(QPoint(other_x, window.height() // 2)))
    qtbot.waitUntil(lambda: not dock.isFloating(), timeout=3000)
    assert window.dockWidgetArea(dock) == far
    # the timeline still spans the full width under both side docks
    assert _timeline_rect(window).width() >= window.width() - 4


def test_renderer_label_keeps_a_margin_from_the_window_edge(canvas, window):
    renderer = window.findChild(QLabel, "status:renderer")
    assert renderer is not None and renderer.text()
    label_right = renderer.mapTo(window, QPoint(renderer.width(), 0)).x()
    text_right = renderer.mapTo(window, QPoint(renderer.contentsRect().right(), 0)).x()
    assert label_right <= window.width()
    assert text_right <= label_right - STATUS_LABEL_MARGIN + 1
    assert text_right <= window.width() - STATUS_LABEL_MARGIN + 1
