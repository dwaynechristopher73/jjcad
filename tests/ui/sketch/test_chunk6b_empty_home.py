"""Item F12 (decision 217 rule 1, S80): in a design with nothing in it, Home and Fit zoomed the view out a little further
each time, and so did each new document, which the canvas frames: OCCT's FitAll had nothing to frame and the navigation
bar's reserve still zoomed out. After a hands-on run's many new documents a sketch opened under 0.005 px a millimetre.
Home in an empty design gives the same view each time now, as Fusion's Home returns to its home view; the camera a new
design opens with stays N24's (P28). Real clicks on the navigation bar's Home and Fit and on Create Sketch, a real
Ctrl+N; the scale judged where the user meets it: Create Sketch's three 40 mm origin plane squares, their drawn area on
the screen."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, Qt

from tests.ui.sketch.conftest import LEFT, grab_canvas, is_background, key, pixel, settle
from tests.ui.sketch.test_sketch_chunk3_parameters import toolbar_button

CTRL = Qt.KeyboardModifier.ControlModifier


@pytest.fixture(autouse=True)
def empty(canvas, session, qtbot):
    """This folder's session opens on the sample; every test here starts from nothing."""
    session.new_document()
    settle(qtbot, canvas)


def press(window, canvas, qtbot, command_id: str) -> None:
    qtbot.mouseClick(window.region("navbar").buttons[command_id], LEFT)
    settle(qtbot, canvas)


def planes_drawn(window, canvas, qtbot) -> int:
    """Create Sketch's origin plane squares, the canvas pixels not its background (every second pixel, the ViewCube's
    corner and the navigation bar's strip left out), then Esc: no sketch made."""
    qtbot.mouseClick(toolbar_button(window, "solid", "sketch.create"), LEFT)
    settle(qtbot, canvas, 3)
    assert canvas.scene.origin_planes_shown
    image, ratio = grab_canvas(window, canvas)
    drawn = sum(not is_background(pixel(image, ratio, QPoint(x, y))) for x in range(0, canvas.width() - 220, 2) for y in range(0, canvas.height() - 70, 2))
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    assert not canvas.scene.origin_planes_shown
    return drawn


def test_home_and_fit_in_an_empty_design_give_the_same_view_each_time(window, canvas, session, qtbot):
    press(window, canvas, qtbot, "view.home")
    first = planes_drawn(window, canvas, qtbot)
    assert first > 200, first
    for command_id in ("view.home", "view.home", "view.fit", "view.home"):
        press(window, canvas, qtbot, command_id)
    assert planes_drawn(window, canvas, qtbot) == pytest.approx(first, rel=0.03)


def test_a_new_empty_design_keeps_the_scale_of_the_empty_one_before_it(window, canvas, session, qtbot):
    press(window, canvas, qtbot, "view.home")
    first = planes_drawn(window, canvas, qtbot)
    for _ in range(4):
        key(qtbot, window, Qt.Key.Key_N, CTRL)
        settle(qtbot, canvas)
    assert planes_drawn(window, canvas, qtbot) == pytest.approx(first, rel=0.03)
