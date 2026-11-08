"""Items F12 and N24 (decision 249, Confirm row U95): an empty design's Home and a new design show the default home view,
the view the app launches with: the isometric corner, the origin in the middle of the canvas above the navigation bar,
the launch scale, the same at every press. Before, Home, Fit and each new document zoomed an empty design out a little
further (OCCT's FitAll had nothing to frame and the navigation bar's reserve still zoomed out and panned, S80), Home
kept the zoom and the place the user or the last document left (V3d_View.SetProj keeps the origin where it stands on
the screen, S86), and a new design opened on the last design's camera (P28). A design whose only geometry is one sketch
point is a box with no extent, which FitAll cannot frame either (S85): its Home shows the default home view too.

Here the window launches on an empty design, so its first picture is the launch view. Real input: clicks on the
navigation bar's Home and Fit and on Create Sketch, the wheel, a middle-button pan, a real Ctrl+N. The view is judged
where the user meets it: Create Sketch's three origin plane squares, how many pixels they cover and where their middle
stands on the screen, the origin (the squares are centred on it)."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import QApplication

from jjcad.core.registry import registry as global_registry
from jjcad.core.session import Session
from tests.ui.conftest import move_mouse
from tests.ui.sketch.conftest import LEFT, MIDDLE, at, click, grab_canvas, is_background, key, pixel, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk3_parameters import toolbar_button
from tests.ui.sketch.test_toolbar_row_height import finish_sketch

CTRL = Qt.KeyboardModifier.ControlModifier


@pytest.fixture
def session(manager):
    """An empty design from the start: the window launches on it, so its first view is the launch view."""
    return Session(global_registry)


def press(window, canvas, qtbot, command_id: str) -> None:
    qtbot.mouseClick(window.region("navbar").buttons[command_id], LEFT)
    settle(qtbot, canvas)


def wheel(canvas, qtbot, pos: QPoint, notches: int) -> None:
    event = QWheelEvent(
        QPointF(pos),
        QPointF(canvas.mapToGlobal(pos)),
        QPoint(0, 0),
        QPoint(0, 120 * notches),
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
        Qt.ScrollPhase.NoScrollPhase,
        False,
    )
    QApplication.sendEvent(canvas, event)
    settle(qtbot, canvas)


def pan(canvas, qtbot, start: QPoint, end: QPoint) -> None:
    qtbot.mousePress(canvas, MIDDLE, pos=start)
    move_mouse(canvas, end, MIDDLE)
    qtbot.mouseRelease(canvas, MIDDLE, pos=end)
    settle(qtbot, canvas)


def planes_drawn(window, canvas, qtbot, skip: QPoint | None = None) -> tuple[int, float, float]:
    """Create Sketch's origin plane squares: the canvas pixels not its background (found on every second pixel, the
    ViewCube's corner and the navigation bar's strip left out, then counted on every pixel around them), how many and
    their middle in logical pixels; then Esc, no sketch made. ``skip``: a drawn point's place, its dot not counted."""
    qtbot.mouseClick(toolbar_button(window, "solid", "sketch.create"), LEFT)
    settle(qtbot, canvas, 3)
    assert canvas.scene.origin_planes_shown
    image, ratio = grab_canvas(window, canvas)
    width, height = canvas.width(), canvas.height() - 70

    def cube(x: int, y: int) -> bool:  # the ViewCube, 90 px in from the top right corner
        return x >= width - 150 and y <= 150

    coarse = [(x, y) for x in range(0, width, 2) for y in range(0, height, 2) if not cube(x, y) and not is_background(pixel(image, ratio, QPoint(x, y)))]
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    assert not canvas.scene.origin_planes_shown
    assert coarse, "no origin plane drawn above the navigation bar"
    x0, x1 = max(0, min(x for x, _ in coarse) - 3), min(width, max(x for x, _ in coarse) + 4)
    y0, y1 = max(0, min(y for _, y in coarse) - 3), min(height, max(y for _, y in coarse) + 4)
    hits = [(x, y) for x in range(x0, x1) for y in range(y0, y1) if not cube(x, y) and not is_background(pixel(image, ratio, QPoint(x, y)))]
    if skip is not None:
        hits = [(x, y) for x, y in hits if max(abs(x - skip.x()), abs(y - skip.y())) > 8]
    assert hits, f"nothing drawn round the origin planes but the point at {skip}"
    return len(hits), sum(x for x, _ in hits) / len(hits), sum(y for _, y in hits) / len(hits)


def same_view(again, first, rel: float = 0.03) -> None:
    """The squares as large and where they were, to a pixel or two."""
    assert again[0] == pytest.approx(first[0], rel=rel) and abs(again[1] - first[1]) <= 1.5 and abs(again[2] - first[2]) <= 1.5, (again, first)


def launch_view(window, canvas, qtbot) -> tuple[int, float, float]:
    """The view the window launched with on an empty design: the origin in the middle of the canvas above the
    navigation bar."""
    first = planes_drawn(window, canvas, qtbot)
    assert abs(first[1] - canvas.width() / 2) <= 1.5 and abs(first[2] - (canvas.height() - canvas.reserved_bottom) / 2) <= 1.5, (
        first,
        canvas.width(),
        canvas.height(),
        canvas.reserved_bottom,
    )
    return first


def move_the_view(canvas, qtbot) -> None:
    """Zoom in about a point off the middle and pan, as a user does."""
    off = QPoint(canvas.width() // 3, canvas.height() // 3)
    wheel(canvas, qtbot, off, 4)
    pan(canvas, qtbot, QPoint(canvas.width() // 2, canvas.height() // 2), QPoint(canvas.width() // 2 + 60, canvas.height() // 2 + 25))


def test_home_in_an_empty_design_returns_to_the_launch_view_each_time(window, canvas, session, qtbot):
    first = launch_view(window, canvas, qtbot)
    move_the_view(canvas, qtbot)
    press(window, canvas, qtbot, "view.home")
    same_view(planes_drawn(window, canvas, qtbot), first)
    for command_id in ("view.home", "view.home", "view.fit", "view.home"):
        press(window, canvas, qtbot, command_id)
    same_view(planes_drawn(window, canvas, qtbot), first)


def test_fit_in_an_empty_design_leaves_the_view(window, canvas, session, qtbot):
    """Nothing to frame: Fit neither zooms out nor moves the view (it zoomed out by the reserve at each press)."""
    move_the_view(canvas, qtbot)
    moved = planes_drawn(window, canvas, qtbot)
    for _ in range(3):
        press(window, canvas, qtbot, "view.fit")
    same_view(planes_drawn(window, canvas, qtbot), moved)


def test_a_new_design_opens_on_the_launch_view(window, canvas, session, qtbot):
    """Ctrl+N after a design holding a body, framed, zoomed and panned; then after an empty one moved the same way."""
    from jjcad.api import AddFeature

    first = launch_view(window, canvas, qtbot)
    box = session.registry.feature_type("Box")("Box1", {"length": 40.0, "width": 20.0, "height": 10.0})
    session.push(AddFeature(session.document, box))  # the first body: the view frames it
    settle(qtbot, canvas, 3)
    assert canvas.scene.body_count() == 1
    move_the_view(canvas, qtbot)
    session.dirty = False  # Ctrl+N asks nothing
    key(qtbot, window, Qt.Key.Key_N, CTRL)
    settle(qtbot, canvas)
    assert session.document.features == [] and canvas.scene.body_count() == 0
    same_view(planes_drawn(window, canvas, qtbot), first)
    move_the_view(canvas, qtbot)
    for _ in range(3):
        key(qtbot, window, Qt.Key.Key_N, CTRL)
        settle(qtbot, canvas)
    same_view(planes_drawn(window, canvas, qtbot), first)


def test_home_in_a_design_holding_one_point_shows_the_launch_view(window, canvas, session, qtbot):
    """A sketch with one point, finished, the view then moved: the design's bounds are that point, no extent to frame,
    and Home shows the launch view (not the view left, F12's review). The point's dot, clear of the squares, is left
    out of the count where (100, -60) mm stands in the launch view; the count is held to 10 per cent, as the point
    changes the depth range ZFitAll sets and the squares' edges, which cross at the axes, fight over a few pixels (a
    drift's zoom-out by the navigation bar's reserve takes a quarter of them away)."""
    launch_view(window, canvas, qtbot)
    dot = canvas.project_to_screen(100.0, -60.0, 0.0).toPoint()
    first = planes_drawn(window, canvas, qtbot, dot)
    start_sketch_on_xy(qtbot, canvas, session, zoom=1.0)
    canvas.scene.zoom(5.0)  # in a little, the point clicked well clear of the origin and of the ViewCube
    settle(qtbot, canvas)
    qtbot.mouseClick(toolbar_button(window, "sketch", "sketch.point"), LEFT)
    settle(qtbot, canvas)
    click(qtbot, canvas, at(canvas, session, 100, -60))
    key(qtbot, window, Qt.Key.Key_Escape)
    finish_sketch(window, canvas, qtbot)
    points = [e for e in session.document.sketches["Sketch1"].sketch.entities.values()]
    assert [e.type for e in points] == ["point"] and points[0].at == pytest.approx((100.0, -60.0), abs=1.0), points
    move_the_view(canvas, qtbot)  # Finish Sketch put back the camera the sketch started from, the launch view
    press(window, canvas, qtbot, "view.home")
    same_view(planes_drawn(window, canvas, qtbot, dot), first, rel=0.1)
    for command_id in ("view.home", "view.fit", "view.home"):
        press(window, canvas, qtbot, command_id)
    same_view(planes_drawn(window, canvas, qtbot, dot), first, rel=0.1)
