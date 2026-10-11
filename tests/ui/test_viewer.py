"""The OCCT viewer: canvas region, navigation, ViewCube, navigation bar,
renderer readout. Every test here needs an OpenGL window; see the guard in
``tests/conftest.py``."""

from __future__ import annotations

import math

import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import QApplication, QLabel

from jjcad.core.sample import sample_document
from jjcad.ui.viewer.scene import BACKGROUND, VIEWS
from tests.ui.conftest import add_box, logical_point, move_mouse, png_to_image

BG = tuple(round(c * 255) for c in BACKGROUND)


def _direction(canvas):
    return canvas.scene.camera_direction()


def _assert_direction(canvas, expected):
    actual = _direction(canvas)
    assert actual == pytest.approx(expected, abs=1e-6), actual


def _foreground_fraction(image) -> float:
    total = image.width() * image.height()
    foreground = 0
    for y in range(image.height()):
        for x in range(image.width()):
            colour = image.pixelColor(x, y)
            if max(abs(colour.red() - BG[0]), abs(colour.green() - BG[1]), abs(colour.blue() - BG[2])) > 24:
                foreground += 1
    return foreground / total


# -- canvas and renderer ----------------------------------------------------


def test_canvas_shows_renderer_and_logs_it(canvas, window, caplog):
    info = canvas.renderer_info()
    assert info["renderer"] and info["vendor"] and info["version"], info
    label = window.statusBar().findChild(QLabel, "status:renderer")
    assert label is not None and label.text() == info["renderer"]
    # the native window has the physical size of the widget
    ratio = canvas.devicePixelRatioF()
    assert canvas.scene.size() == (round(canvas.width() * ratio), round(canvas.height() * ratio))


def test_first_frame_shows_the_model(canvas, session):
    add_box(session)
    assert canvas.scene.body_count() == 1
    image = png_to_image(canvas.scene.dump(160, 120))
    fraction = _foreground_fraction(image)
    assert 0.08 < fraction < 0.95, fraction  # box visible, background visible


def test_empty_document_renders_background_only(canvas):
    image = png_to_image(canvas.scene.dump(80, 60, decorations=False))
    assert _foreground_fraction(image) == 0.0


def test_sample_document_shows_one_body_with_the_fillet(canvas, session):
    session.set_document(sample_document(session.registry))
    assert canvas.scene.body_count() == 1
    assert "F:Fillet1:Box1:front+Box1:top" in session.document.bodies["Body1"].names


# -- view commands ----------------------------------------------------------


@pytest.mark.parametrize(
    "command, expected",
    [
        ("view.top", (0, 0, -1)),
        ("view.bottom", (0, 0, 1)),
        ("view.front", (0, 1, 0)),
        ("view.back", (0, -1, 0)),
        ("view.left", (1, 0, 0)),
        ("view.right", (-1, 0, 0)),
    ],
)
def test_standard_view_commands_set_the_camera(canvas, session, command, expected):
    add_box(session)
    session.run(command)
    _assert_direction(canvas, expected)


def test_iso_and_home_are_isometric(canvas, session):
    add_box(session)
    session.run("view.top")
    session.run("view.iso")
    x, y, z = _direction(canvas)
    assert abs(x) == pytest.approx(abs(y)) == pytest.approx(abs(z)) == pytest.approx(1 / math.sqrt(3))
    assert z < 0  # looking down
    session.run("view.top")
    session.run("view.home")
    assert _direction(canvas) == pytest.approx((x, y, z))


def test_fit_frames_the_model(canvas, session):
    add_box(session)
    session.run("view.top")
    canvas.scene.zoom(4.0)
    before = canvas.scene.camera_scale()
    session.run("view.fit")
    after = canvas.scene.camera_scale()
    assert after > before  # zoomed back out to the model
    # the model centre projects to the centre of the area above the
    # navigation bar (the host reserves that strip), and the whole box
    # stays clear of it
    w, h = canvas.scene.size()
    reserve = canvas._reserve_px()
    assert reserve > 0
    px, py = canvas.scene.project(20, 10, 10)
    assert abs(px - w / 2) <= 2 and abs(py - (h - reserve) / 2) <= 2
    corners = [canvas.scene.project(x, y, z) for x in (0, 40) for y in (0, 20) for z in (0, 10)]
    assert all(0 < cx < w and 0 < cy < h - reserve for cx, cy in corners), corners


# -- mouse navigation -------------------------------------------------------


def test_middle_drag_pans(canvas, session, qtbot):
    add_box(session)
    session.run("view.top")
    direction = _direction(canvas)
    eye = canvas.scene.camera_eye()
    start, end = QPoint(100, 100), QPoint(160, 130)
    px0, py0 = canvas.scene.project(20, 10, 10)
    qtbot.mousePress(canvas, Qt.MouseButton.MiddleButton, pos=start)
    move_mouse(canvas, end, Qt.MouseButton.MiddleButton)
    qtbot.mouseRelease(canvas, Qt.MouseButton.MiddleButton, pos=end)
    assert _direction(canvas) == pytest.approx(direction)
    assert canvas.scene.camera_eye() != pytest.approx(eye)
    # a model point moves on screen by the dragged pixel distance
    ratio = canvas.devicePixelRatioF()
    px, py = canvas.scene.project(20, 10, 10)
    assert px - px0 == pytest.approx(60 * ratio, abs=2) and py - py0 == pytest.approx(30 * ratio, abs=2)


def test_shift_middle_drag_orbits(canvas, session, qtbot):
    add_box(session)
    session.run("view.top")
    start, end = QPoint(100, 100), QPoint(180, 120)
    shift = Qt.KeyboardModifier.ShiftModifier
    qtbot.mousePress(canvas, Qt.MouseButton.MiddleButton, shift, start)
    move_mouse(canvas, end, Qt.MouseButton.MiddleButton, shift)
    qtbot.mouseRelease(canvas, Qt.MouseButton.MiddleButton, shift, end)
    x, y, z = _direction(canvas)
    assert (x, y, z) != pytest.approx((0, 0, -1))
    assert abs(x) + abs(y) > 0.1


def _wheel(widget, pos: QPoint, notches: int) -> None:
    event = QWheelEvent(
        QPointF(pos), QPointF(widget.mapToGlobal(pos)), QPoint(0, 0), QPoint(0, 120 * notches),
        Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False,
    )
    QApplication.sendEvent(widget, event)


def test_wheel_zooms_about_the_cursor(canvas, session):
    add_box(session)
    session.run("view.top")
    pos = logical_point(canvas, *canvas.scene.project(40, 20, 10))  # a box corner, off centre
    scale_before = canvas.scene.camera_scale()
    _wheel(canvas, pos, 3)
    assert canvas.scene.camera_scale() < scale_before  # zoomed in
    px, py = canvas.scene.project(40, 20, 10)
    corner = logical_point(canvas, px, py)
    assert abs(corner.x() - pos.x()) <= 2 and abs(corner.y() - pos.y()) <= 2  # point stayed under the cursor
    _wheel(canvas, pos, -3)
    assert canvas.scene.camera_scale() == pytest.approx(scale_before, rel=1e-3)


# -- navigation bar modes ---------------------------------------------------


def test_navbar_arms_modes_and_escape_clears(canvas, window, session, qtbot):
    add_box(session)
    navbar = window.region("navbar")
    orbit = navbar.buttons["view.orbit"]
    pan = navbar.buttons["view.pan"]
    assert canvas.mode is None and not orbit.isChecked()
    qtbot.mouseClick(orbit, Qt.MouseButton.LeftButton)
    assert canvas.mode == "orbit" and orbit.isChecked() and not pan.isChecked()
    qtbot.mouseClick(pan, Qt.MouseButton.LeftButton)
    assert canvas.mode == "pan" and pan.isChecked() and not orbit.isChecked()
    qtbot.mouseClick(pan, Qt.MouseButton.LeftButton)  # same button again disarms
    assert canvas.mode is None and not pan.isChecked()
    session.run("view.zoom")
    assert canvas.mode == "zoom" and navbar.buttons["view.zoom"].isChecked()
    qtbot.keyClick(canvas, Qt.Key.Key_Escape)
    assert canvas.mode is None and not navbar.buttons["view.zoom"].isChecked()


def test_left_drag_performs_the_armed_mode(canvas, session, qtbot):
    add_box(session)
    session.run("view.top")
    session.run("view.orbit")
    qtbot.mousePress(canvas, Qt.MouseButton.LeftButton, pos=QPoint(100, 100))
    move_mouse(canvas, QPoint(170, 110), Qt.MouseButton.LeftButton)
    qtbot.mouseRelease(canvas, Qt.MouseButton.LeftButton, pos=QPoint(170, 110))
    assert _direction(canvas) != pytest.approx((0, 0, -1))
    session.run("view.top")
    session.run("view.zoom")
    scale = canvas.scene.camera_scale()
    qtbot.mousePress(canvas, Qt.MouseButton.LeftButton, pos=QPoint(100, 150))
    move_mouse(canvas, QPoint(100, 90), Qt.MouseButton.LeftButton)
    qtbot.mouseRelease(canvas, Qt.MouseButton.LeftButton, pos=QPoint(100, 90))
    assert canvas.scene.camera_scale() < scale  # dragging up zooms in
    assert _direction(canvas) == pytest.approx((0, 0, -1))


def test_navbar_view_menu_lists_standard_views(window):
    navbar = window.region("navbar")
    names = [a.objectName() for a in navbar.views.menu().actions()]
    assert names == [f"action:view.{n}" for n in ("top", "bottom", "front", "back", "left", "right", "iso")]
    assert set(navbar.buttons) == {"view.orbit", "view.pan", "view.zoom", "view.fit", "view.home"}


# -- ViewCube ---------------------------------------------------------------


def find_viewcube_pixel(canvas):
    """Scan the top-right quarter for a pixel where the ViewCube is detected."""
    from OCP.AIS import AIS_ViewCube

    w, h = canvas.scene.size()
    for px in range(w - 4, w // 2, -6):
        for py in range(4, h // 2, 6):
            _element, detected = canvas.scene.detect(px, py)
            if isinstance(detected, AIS_ViewCube):
                return px, py
    return None


def test_viewcube_is_drawn_top_right_and_click_changes_the_view(canvas, session, qtbot):
    add_box(session)
    session.run("view.iso")
    before = _direction(canvas)
    cube = canvas.scene.decoration("viewcube")
    cube.set_duration(0.0)  # no animation in tests
    pixel = find_viewcube_pixel(canvas)
    assert pixel is not None, "ViewCube not detected in the top-right quarter"
    w, h = canvas.scene.size()
    assert pixel[0] > w * 0.6 and pixel[1] < h * 0.45
    canvas.repaint()  # a painted frame between hover and click, as in use
    qtbot.mouseClick(canvas, Qt.MouseButton.LeftButton, pos=logical_point(canvas, *pixel))
    qtbot.waitUntil(lambda: not cube.animating())  # frames advance the animation
    after = _direction(canvas)
    assert after != pytest.approx(before)
    # a ViewCube click lands on a side, edge or corner: a direction built from 0, ±1 components, normalised
    components = sorted(abs(c) for c in after)
    nonzero = [c for c in components if c > 1e-6]
    assert all(c == pytest.approx(nonzero[0]) for c in nonzero), after


def test_viewcube_not_in_screenshot_when_decorations_hidden(canvas, session):
    add_box(session)
    with_cube = png_to_image(canvas.scene.dump(200, 150))
    without = png_to_image(canvas.scene.dump(200, 150, decorations=False))
    assert _foreground_fraction(with_cube) > _foreground_fraction(without)


# -- lifecycle --------------------------------------------------------------


def test_resize_keeps_the_native_window_in_step(canvas, window, qtbot, qapp):
    add_box(session=canvas.session)
    size = window.size()
    window.resize(size.width() - 120, size.height() - 80)
    qapp.processEvents()
    qtbot.waitUntil(lambda: canvas.scene.size() == (round(canvas.width() * canvas.devicePixelRatioF()), round(canvas.height() * canvas.devicePixelRatioF())))
    assert _foreground_fraction(png_to_image(canvas.scene.dump(80, 60))) > 0.05
    window.resize(size)
    qapp.processEvents()


def test_unloading_the_viewer_plugin_restores_the_placeholder(canvas, window, session, manager, qtbot):
    manager.unload("viewer")
    qtbot.waitUntil(lambda: "canvas" not in window.regions)
    assert session.view is None
    assert window.canvas_host().findChild(QLabel, "canvas_placeholder") is not None
    assert "navbar" not in window.regions
    with pytest.raises(Exception, match="Unknown command"):
        session.run("view.fit")


def test_views_table_matches_commands(session):
    assert set(VIEWS) == {"top", "bottom", "front", "back", "left", "right", "iso"}
    for name in VIEWS:
        assert session.registry.has_command(f"view.{name}")
