"""Chunk 6b item F22 on the real window (decision 283; PL24's and PL25's findings; Confirm row U108): Insert DXF's
and Insert SVG's display is fitted to the view when its file is chosen, and drawn as fine as the curves OK inserts.

The view is fitted once, when the drawing first shows, and again only when another file is chosen; a distance typed
afterwards leaves the view alone; Cancel puts the view back where it was. A shown circle's edge is round at a close
zoom, where its own 32-sided polyline stood well inside the true circle.

QTest clicks and keys on the toolbar's Insert panels, the dialog's controls and the canvas (the XY origin plane),
never the real pointer; the file selection answered by a stub, as the other Insert tests answer it. Verdicts from
screen grabs (the preview's blue where the drawing's curves lie) and from where the sketch's points project.
"""

from __future__ import annotations

import math

import pytest
from PySide6.QtCore import QPoint

from tests.ui.sketch.conftest import LEFT, at, editor, grab_canvas, has_colour_near, settle, start_sketch_on_xy
from tests.ui.sketch.test_insert_dxf import BRACKET, INCH_PLATE, OUTLINE, answer_file_dialogs, retype
from tests.ui.sketch.test_insert_dxf import open_dialog as open_dxf
from tests.ui.sketch.test_insert_dxf_preview import blue_share, click_xy
from tests.ui.sketch.test_insert_svg import CENTRED, FLAG, DATA, is_preview_blue, share
from tests.ui.sketch.test_insert_svg import open_dialog as open_svg

FAR = 0.3  # pixels a millimetre: a new design's launch view, where a 60 mm drawing is a speck (PL24's finding)
CLOSE = 1250.0  # pixels a millimetre: a 2.5 mm circle's 32-sided polyline stands 15 px inside the circle


def scale(canvas, session) -> float:
    a, b = canvas.project_to_screen(*editor(session).plane.to_3d(0.0, 0.0)), canvas.project_to_screen(*editor(session).plane.to_3d(100.0, 0.0))
    return math.hypot(b.x() - a.x(), b.y() - a.y()) / 100.0


def view_of(canvas) -> list[tuple[float, float]]:
    """Where three model points stand on the canvas: the view's scale, place and turn."""
    points = [canvas.project_to_screen(*p) for p in ((0.0, 0.0, 0.0), (100.0, 0.0, 0.0), (0.0, 100.0, 0.0), (0.0, 0.0, 100.0))]
    return [(p.x(), p.y()) for p in points]


def same_view(a, b, within: float = 1.5) -> bool:
    return all(math.dist(p, q) <= within for p, q in zip(a, b))


def far_view(qtbot, canvas, session) -> None:
    canvas.scene.zoom(FAR / scale(canvas, session))
    settle(qtbot, canvas, 3)


def filled(canvas, session, box) -> tuple[float, bool]:
    """How much of the canvas's width or height the box takes (the larger share), and whether it lies wholly on it."""
    x0, y0, x1, y1 = box
    corners = [canvas.project_to_screen(*editor(session).plane.to_3d(x, y)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    xs, ys = [p.x() for p in corners], [p.y() for p in corners]
    on_canvas = min(xs) >= 0 and min(ys) >= 0 and max(xs) <= canvas.width() and max(ys) <= canvas.height()
    return max((max(xs) - min(xs)) / canvas.width(), (max(ys) - min(ys)) / canvas.height()), on_canvas


def test_choosing_a_dxf_file_fits_the_view_to_the_drawing_once_and_cancel_puts_the_view_back(window, canvas, session, qtbot, monkeypatch):
    start_sketch_on_xy(qtbot, canvas, session)
    far_view(qtbot, canvas, session)
    before = view_of(canvas)
    answer_file_dialogs(monkeypatch, BRACKET)
    dialog = open_dxf(window, canvas, qtbot, "sketch")
    qtbot.mouseClick(dialog.file, LEFT)
    settle(qtbot, canvas, 3)
    box = editor(session).tool.display.box()  # the shown drawing's own box
    assert box is not None and box[2] - box[0] >= 60.0 and box[3] - box[1] >= 40.0, box  # the bracket: 60 x 40 mm at the least
    share_of, on_canvas = filled(canvas, session, box)
    assert on_canvas and share_of >= 0.6, f"the drawing takes {share_of:.2f} of the canvas (on it: {on_canvas}): the view was not fitted to it"
    qtbot.waitUntil(lambda: blue_share(window, canvas, session, OUTLINE) >= 0.7, timeout=2000)  # and is drawn there
    fitted = view_of(canvas)

    retype(qtbot, dialog.x, "10")  # a distance typed: the drawing moves, the view stays
    settle(qtbot, canvas, 3)
    assert same_view(view_of(canvas), fitted), "the view moved when X Distance was typed: it is fitted only when a file is chosen"

    answer_file_dialogs(monkeypatch, INCH_PLATE)  # another file: the view is fitted to that one
    qtbot.mouseClick(dialog.file, LEFT)
    settle(qtbot, canvas, 3)
    share_of, on_canvas = filled(canvas, session, editor(session).tool.display.box())
    assert on_canvas and share_of >= 0.6 and not same_view(view_of(canvas), fitted), f"the second file's drawing takes {share_of:.2f} of the canvas"

    qtbot.mouseClick(dialog.cancel_button, LEFT)
    settle(qtbot, canvas, 3)
    assert session.mode == "sketch" and same_view(view_of(canvas), before), "Cancel did not put the view back where it was"


def test_with_no_sketch_active_the_view_is_fitted_to_the_shown_dxf_and_cancel_puts_it_back(window, canvas, session, qtbot, monkeypatch):
    settle(qtbot, canvas)
    before = view_of(canvas)
    answer_file_dialogs(monkeypatch, BRACKET)
    dialog = open_dxf(window, canvas, qtbot, "solid")
    click_xy(qtbot, canvas)
    qtbot.mouseClick(dialog.file, LEFT)
    settle(qtbot, canvas, 3)
    assert session.mode == "sketch"
    box = editor(session).tool.display.box()  # the shown drawing's own box
    assert box is not None and box[2] - box[0] >= 60.0 and box[3] - box[1] >= 40.0, box  # the bracket: 60 x 40 mm at the least
    share_of, on_canvas = filled(canvas, session, box)
    assert on_canvas and share_of >= 0.6, f"the drawing takes {share_of:.2f} of the canvas (on it: {on_canvas}): the view was not fitted to it"
    qtbot.waitUntil(lambda: blue_share(window, canvas, session, OUTLINE) >= 0.7, timeout=2000)
    qtbot.mouseClick(dialog.cancel_button, LEFT)
    settle(qtbot, canvas, 3)
    assert session.mode == "" and same_view(view_of(canvas), before), "Cancel did not put the view back where it was before the plane was picked"


def test_choosing_an_svg_file_fits_the_view_to_the_drawing_and_cancel_puts_the_view_back(window, canvas, session, qtbot, monkeypatch):
    start_sketch_on_xy(qtbot, canvas, session)
    far_view(qtbot, canvas, session)
    before = view_of(canvas)
    answer_file_dialogs(monkeypatch, FLAG)
    dialog = open_svg(window, canvas, qtbot, "sketch")  # the file selection opens first
    settle(qtbot, canvas, 3)
    share_of, on_canvas = filled(canvas, session, (-20.0, -10.0, 20.0, 10.0))  # the flag, centred on the origin
    assert on_canvas and share_of >= 0.6, f"the drawing takes {share_of:.2f} of the canvas (on it: {on_canvas}): the view was not fitted to it"
    qtbot.waitUntil(lambda: share(window, canvas, session, CENTRED, is_preview_blue) >= 0.7, timeout=2000)
    fitted = view_of(canvas)
    retype(qtbot, dialog.fields["x"], "10")
    settle(qtbot, canvas, 3)
    assert same_view(view_of(canvas), fitted), "the view moved when X Distance was typed"
    qtbot.mouseClick(dialog.cancel_button, LEFT)
    settle(qtbot, canvas, 3)
    assert same_view(view_of(canvas), before), "Cancel did not put the view back where it was"


@pytest.mark.parametrize("kind", ["dxf", "svg"])
def test_a_shown_circle_is_round_at_a_close_zoom(window, canvas, session, qtbot, monkeypatch, kind):
    start_sketch_on_xy(qtbot, canvas, session)
    answer_file_dialogs(monkeypatch, BRACKET if kind == "dxf" else DATA / "inkscape_mm.svg")
    dialog = open_dxf(window, canvas, qtbot, "sketch") if kind == "dxf" else open_svg(window, canvas, qtbot, "sketch")
    if kind == "dxf":
        qtbot.mouseClick(dialog.file, LEFT)
    settle(qtbot, canvas, 3)
    display = editor(session).tool.display
    circle, polyline = next((e, p) for e, p in display.shown if e.type == "circle")
    (ax, ay), (bx, by) = polyline[0], polyline[1]  # one side of the circle's own polyline: its middle stands furthest inside the circle
    turn = math.atan2((ay + by) / 2 - circle.center[1], (ax + bx) / 2 - circle.center[0])
    on_circle = (circle.center[0] + circle.radius * math.cos(turn), circle.center[1] + circle.radius * math.sin(turn))
    inside = circle.radius - math.dist(((ax + bx) / 2, (ay + by) / 2), circle.center)  # how far the side's middle is from the true circle
    place = at(canvas, session, *on_circle)
    ratio = canvas.devicePixelRatioF()
    close = max(CLOSE, 15.0 / inside)  # the side's middle at least 15 px off the circle
    canvas.scene.zoom_at(round(place.x() * ratio), round(place.y() * ratio), close / (math.dist(view_of(canvas)[0], view_of(canvas)[1]) / 100.0))
    settle(qtbot, canvas, 3)
    place = at(canvas, session, *on_circle)  # a zoom of over a hundred times carries the place off by the half pixel it was read to:
    canvas.scene.pan(round((canvas.width() / 2 - place.x()) * ratio), round((canvas.height() / 2 - place.y()) * ratio))  # back to the canvas's middle
    settle(qtbot, canvas, 3)
    place = at(canvas, session, *on_circle)
    assert abs(place.x() - canvas.width() / 2) <= 2 and abs(place.y() - canvas.height() / 2) <= 2, place
    gap = inside * math.dist(view_of(canvas)[0], view_of(canvas)[1]) / 100.0
    assert gap >= 12.0, f"the zoom is not close enough to tell a side from the circle ({gap:.1f} px)"
    image, image_ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, image_ratio, QPoint(place.x(), place.y()), is_preview_blue, 2), (
        f"the shown circle is not drawn on the true circle at a close zoom: its side stands {gap:.0f} px inside (a many-sided circle)"
    )


def test_a_small_shown_circle_has_no_flat_sides(window, canvas, session, qtbot, monkeypatch):
    """Found reading p2c6's views: a shown circle 50 px across looked sixteen-sided, its points rounded to whole
    pixels (its stroke 0.65 px off the true circle at places). The stroke's middle lies within 0.55 px of the true circle all round now (0.37 px at 1366 x 768, 0.42 at 1024 x 728)."""
    start_sketch_on_xy(qtbot, canvas, session)
    answer_file_dialogs(monkeypatch, BRACKET)
    dialog = open_dxf(window, canvas, qtbot, "sketch")
    qtbot.mouseClick(dialog.file, LEFT)
    settle(qtbot, canvas, 3)
    circle = next(e for e, _p in editor(session).tool.display.shown if e.type == "circle")
    plane = editor(session).plane
    centre = canvas.project_to_screen(*plane.to_3d(*circle.center))
    edge = canvas.project_to_screen(*plane.to_3d(circle.center[0] + circle.radius, circle.center[1]))
    radius = math.hypot(edge.x() - centre.x(), edge.y() - centre.y())
    assert 15.0 <= radius <= 60.0, f"the circle is {radius:.1f} px in radius: not the small circle this test is about"
    image, ratio = grab_canvas(window, canvas)
    worst = 0.0
    for k in range(180):  # along each of 180 spokes: where the stroke's blue is, weighed by how blue it is
        a = 2 * math.pi * k / 180
        weights, total = 0.0, 0.0
        for step in range(-12, 13):  # a quarter pixel apart, three pixels either side of the true circle
            r = radius + step / 4
            x, y = centre.x() + r * math.cos(a), centre.y() + r * math.sin(a)
            rgb = image.pixelColor(int(x * ratio), int(y * ratio))
            blue = max(0, rgb.blue() - max(rgb.red(), 90))
            weights += blue
            total += blue * step / 4
        assert weights > 0, f"no stroke at {math.degrees(a):.0f} degrees"
        worst = max(worst, abs(total / weights))
    print(f"the shown circle of {radius:.1f} px radius: its stroke stands at most {worst:.2f} px off the true circle")
    assert worst <= 0.55, f"the shown circle's stroke stands {worst:.2f} px off the true circle somewhere: a flat side"
