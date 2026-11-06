"""Chunk 6b item N10 (decisions 136 and 145; STATUS.md's open issue): the toolbar row keeps one height through a sketch, and
Finish Sketch restores the camera on today's canvas. The row asked for a scroll bar's room at launch, when the window was
still narrow, and kept it until the first sketch: the canvas grew 10 px there and stayed so. And ``restore_camera`` copied
the camera whole, the saved canvas's aspect with it, so the part was drawn taller and no wider until the next resize. Both
are judged on the part's silhouette in the window's own pixels."""

from __future__ import annotations

from PySide6.QtCore import QPoint

from tests.ui.sketch.conftest import grab_canvas, is_background, settle, start_sketch_on_xy


def part_box(window, canvas) -> tuple[int, int, int, int]:
    """Left, top, right and bottom of the sample's part in window pixels. The view cube's corner, 250 by 160 px, and the
    navigation bar, 46 px off the foot, are left out: each stays put while the part changes."""
    image, ratio = grab_canvas(window, canvas)
    width, height = image.width(), image.height()
    cube_x, cube_y = width - int(250 * ratio), int(160 * ratio)
    hits = [
        (x, y)
        for y in range(0, height - int(50 * ratio), 2)
        for x in range(0, width, 2)
        if not (x >= cube_x and y < cube_y) and not is_background(image.pixelColor(x, y).getRgb()[:3])
    ]
    assert hits, "no part on the canvas"
    origin = canvas.mapTo(window, QPoint(0, 0))
    xs, ys = [p[0] / ratio + origin.x() for p in hits], [p[1] / ratio + origin.y() for p in hits]
    return round(min(xs)), round(min(ys)), round(max(xs)), round(max(ys))


def test_the_part_stands_where_it_stood_after_a_sketch(window, canvas, session, qtbot):
    """Into a sketch and out: the row, the canvas and so the part are where they were at launch, to the pixel grid's step."""
    settle(qtbot, canvas)
    height, before = canvas.height(), part_box(window, canvas)
    start_sketch_on_xy(qtbot, canvas, session)
    assert canvas.height() == height, "the canvas changed height on entering a sketch"
    session.invoke("sketch.finish")
    settle(qtbot, canvas, 4)
    assert canvas.height() == height, "the canvas changed height after the sketch"
    after = part_box(window, canvas)
    assert max(abs(a - b) for a, b in zip(after, before)) <= 2, (before, after)


def test_the_app_bar_row_keeps_its_height(window, canvas, qtbot):
    """N10's first try took the scroll bar's room off every row, and the app bar's shrank with it, moving every view in the
    window 10 px: the rule is the toolbar's rows' alone (S37)."""
    settle(qtbot, canvas)
    assert window.region("app_bar").height() == 49


def test_finish_sketch_restores_the_camera_on_the_canvas_it_finds(window, canvas, session, qtbot):
    """The window made shorter during the sketch: the restored camera takes today's canvas, so the part keeps its proportions."""
    settle(qtbot, canvas)
    left, top, right, bottom = part_box(window, canvas)
    shape = (right - left) / (bottom - top)
    start_sketch_on_xy(qtbot, canvas, session)
    window.resize(window.width(), window.height() - 60)
    settle(qtbot, canvas, 4)
    session.invoke("sketch.finish")
    settle(qtbot, canvas, 4)
    left, top, right, bottom = part_box(window, canvas)
    assert abs((right - left) / (bottom - top) - shape) / shape < 0.02, (shape, (right - left) / (bottom - top))
