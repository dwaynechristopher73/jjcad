"""Item F12 (decision 217 rule 1, S80): in a design with nothing in it, Home and Fit zoomed the view out a little further
each time, and so did each new document, which the canvas frames: OCCT's FitAll had nothing to frame and the navigation
bar's reserve still zoomed out. After a hands-on run's many new documents a sketch opened under 0.005 px a millimetre.
Home in an empty design gives the same view each time now, as Fusion's Home returns to its home view; the camera a new
design opens with stays N24's (P28). Real clicks on the navigation bar's Home and Fit and on Create Sketch, a real
Ctrl+N; the scale judged where the user meets it: Create Sketch's three 40 mm origin plane squares, their drawn area on
the screen, and where they stand (F12's review: the pan the reserve took drifted the view as well). A design whose only
geometry is one sketch point is a box with no extent, which FitAll cannot frame either (the review's first finding)."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, Qt

from tests.ui.sketch.conftest import LEFT, at, click, grab_canvas, is_background, key, pixel, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk3_parameters import toolbar_button
from tests.ui.sketch.test_toolbar_row_height import finish_sketch

CTRL = Qt.KeyboardModifier.ControlModifier


@pytest.fixture(autouse=True)
def empty(canvas, session, qtbot):
    """This folder's session opens on the sample; every test here starts from nothing."""
    session.new_document()
    settle(qtbot, canvas)


def press(window, canvas, qtbot, command_id: str) -> None:
    qtbot.mouseClick(window.region("navbar").buttons[command_id], LEFT)
    settle(qtbot, canvas)


def planes_drawn(window, canvas, qtbot) -> tuple[int, float, float]:
    """Create Sketch's origin plane squares, the canvas pixels not its background (every second pixel, the ViewCube's
    corner and the navigation bar's strip left out): how many and their centre; then Esc, no sketch made."""
    qtbot.mouseClick(toolbar_button(window, "solid", "sketch.create"), LEFT)
    settle(qtbot, canvas, 3)
    assert canvas.scene.origin_planes_shown
    image, ratio = grab_canvas(window, canvas)
    hits = [
        (x, y) for x in range(0, canvas.width() - 220, 2) for y in range(0, canvas.height() - 70, 2) if not is_background(pixel(image, ratio, QPoint(x, y)))
    ]
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    assert not canvas.scene.origin_planes_shown
    assert len(hits) > 200, len(hits)
    return len(hits), sum(x for x, _ in hits) / len(hits), sum(y for _, y in hits) / len(hits)


def same_view(again, first) -> None:
    """The squares as large and where they were, to a few pixels."""
    assert again[0] == pytest.approx(first[0], rel=0.03) and abs(again[1] - first[1]) <= 3 and abs(again[2] - first[2]) <= 3, (again, first)


def test_home_and_fit_in_an_empty_design_give_the_same_view_each_time(window, canvas, session, qtbot):
    press(window, canvas, qtbot, "view.home")
    first = planes_drawn(window, canvas, qtbot)
    for command_id in ("view.home", "view.home", "view.fit", "view.home"):
        press(window, canvas, qtbot, command_id)
    same_view(planes_drawn(window, canvas, qtbot), first)


def test_a_new_empty_design_keeps_the_scale_of_the_empty_one_before_it(window, canvas, session, qtbot):
    press(window, canvas, qtbot, "view.home")
    first = planes_drawn(window, canvas, qtbot)
    for _ in range(4):
        key(qtbot, window, Qt.Key.Key_N, CTRL)
        settle(qtbot, canvas)
    same_view(planes_drawn(window, canvas, qtbot), first)


def test_home_in_a_design_holding_one_point_keeps_its_view(window, canvas, session, qtbot):
    """A sketch with one point, finished: the design's bounds are that point, no extent to frame."""
    start_sketch_on_xy(qtbot, canvas, session, zoom=1.0)
    qtbot.mouseClick(toolbar_button(window, "sketch", "sketch.point"), LEFT)
    settle(qtbot, canvas)
    click(qtbot, canvas, at(canvas, session, 10, 10))
    key(qtbot, window, Qt.Key.Key_Escape)
    finish_sketch(window, canvas, qtbot)
    assert [e.type for e in session.document.sketches["Sketch1"].sketch.entities.values()] == ["point"]
    press(window, canvas, qtbot, "view.home")
    first = planes_drawn(window, canvas, qtbot)
    for command_id in ("view.home", "view.fit", "view.home", "view.home"):
        press(window, canvas, qtbot, command_id)
    same_view(planes_drawn(window, canvas, qtbot), first)
