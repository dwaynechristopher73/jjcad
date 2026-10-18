"""Phase 2 chunk 2: profile shading, X and profile picking on screen
(reference 2.1, 2.4, 8; theme answer 4: white at 8 percent).

Measured before the limits were written (this PC, RTX 3060 Ti, the test
zoom): the canvas background reads (40, 40, 40), a filled profile (57, 57,
57), a grid line (58, 58, 58) under the fill too, a selected profile
(44, 87, 115); a solid circle covers 0.96 of 48 sample points with a 1 px
neighbourhood, a dashed one 0.71 (0.54 with no neighbourhood). The fill is
judged by the median over a 1 mm lattice of samples, so the grid lines (5 mm
apart at the test zoom, adaptive) under a minority of them do not matter. ``qtbot``/``QTest``
input only; verdicts from screen grabs.
"""

from __future__ import annotations

import math
import statistics

from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QLabel

from tests.ui.sketch.conftest import (
    at,
    click,
    drag,
    draw_lines,
    editor,
    grab_canvas,
    is_background,
    is_sketch_blue,
    key,
    move_to,
    pixel,
    settle,
    start_sketch_on_xy,
)

RECT = ((-55, -20), (-5, 20))  # on the empty left of the canvas (the sample body sits on the right)
INSIDE = [(-45, -15), (-15, 15)]  # the lattice's corners, inside the rectangle
CIRCLE = ((-30, 30), 8)


def brightness(rgb) -> float:
    return sum(rgb) / 3


def fill_median(image, ratio, canvas, session, x0: float, x1: float, y0: float, y1: float) -> float:
    """Median brightness over a 1 mm lattice: the grid lines (5 mm apart at
    the test zoom, adaptive) under a minority of the samples do not move it."""
    values = []
    x = x0
    while x <= x1:
        y = y0
        while y <= y1:
            values.append(brightness(pixel(image, ratio, at(canvas, session, x, y))))
            y += 1.0
        x += 1.0
    return statistics.median(values)


def median_inside(image, ratio, canvas, session, points) -> float:
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return fill_median(image, ratio, canvas, session, min(xs), max(xs), min(ys), max(ys))


def is_selected_fill(rgb) -> bool:
    r, g, b = rgb
    return b >= 95 and b > r + 40 and g > r + 20


def circle_coverage(image, ratio, canvas, session, centre, radius: float, neighbourhood: int) -> float:
    hits = 0
    n = 48
    for i in range(n):
        a = 2 * math.pi * i / n
        p = at(canvas, session, centre[0] + radius * math.cos(a), centre[1] + radius * math.sin(a))
        if any(is_sketch_blue(pixel(image, ratio, p + QPoint(dx, dy))) for dx in range(-neighbourhood, neighbourhood + 1) for dy in range(-neighbourhood, neighbourhood + 1)):
            hits += 1
    return hits / n


def selection_label(window) -> str:
    label = window.findChild(QLabel, "status:selection")
    return label.text() if label is not None and label.isVisible() else ""


def draw_rectangle(qtbot, window, canvas, session, corner, opposite) -> None:
    key(qtbot, window, Qt.Key.Key_R)
    drag(qtbot, canvas, at(canvas, session, *corner), at(canvas, session, *opposite))
    key(qtbot, window, Qt.Key.Key_Escape)
    move_to(canvas, at(canvas, session, 60, 35))
    settle(qtbot, canvas)


def test_closed_profile_is_shaded_and_x_makes_a_circle_dashed_with_its_fill_gone(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    image, ratio = grab_canvas(window, canvas)
    empty = median_inside(image, ratio, canvas, session, INSIDE)
    assert is_background(pixel(image, ratio, at(canvas, session, -27.5, 7.5)))  # between the grid lines
    draw_rectangle(qtbot, window, canvas, session, *RECT)
    ed = editor(session)
    assert len(ed.regions) == 1 and canvas.scene.sketch_fills("Sketch1") == ["plain"]
    image, ratio = grab_canvas(window, canvas)
    filled = median_inside(image, ratio, canvas, session, INSIDE)
    assert filled >= empty + 10, (empty, filled)  # the translucent fill lightens the inside (57 against 40 measured)
    assert is_background(pixel(image, ratio, at(canvas, session, -27.5, 27.5)))  # nothing outside
    # a circle: shaded inside, solid outline
    (cx, cy), r = CIRCLE
    key(qtbot, window, Qt.Key.Key_C)
    click(qtbot, canvas, at(canvas, session, cx, cy))
    click(qtbot, canvas, at(canvas, session, cx + r, cy))
    key(qtbot, window, Qt.Key.Key_Escape)
    move_to(canvas, at(canvas, session, 60, 35))
    settle(qtbot, canvas)
    ed = editor(session)
    assert len(ed.regions) == 2 and ed.sketch.entities["C1"].linetype == "normal"
    image, ratio = grab_canvas(window, canvas)
    assert circle_coverage(image, ratio, canvas, session, (cx, cy), r, 1) >= 0.9
    assert brightness(pixel(image, ratio, at(canvas, session, cx + 3, cy + 3))) >= empty + 10
    # select the circle by its edge and press X: dashed, construction, no fill inside, the rectangle's fill stays
    click(qtbot, canvas, at(canvas, session, cx + r, cy))
    ed = editor(session)
    assert ed.selection == ["C1"]
    key(qtbot, window, Qt.Key.Key_X)
    move_to(canvas, at(canvas, session, 60, 35))
    settle(qtbot, canvas)
    ed = editor(session)
    assert ed.sketch.entities["C1"].linetype == "construction" and len(ed.regions) == 1
    image, ratio = grab_canvas(window, canvas)
    bare = circle_coverage(image, ratio, canvas, session, (cx, cy), r, 0)
    assert 0.2 <= bare <= 0.8, bare  # dashed (0.54 measured; a solid outline reads above 0.9)
    assert circle_coverage(image, ratio, canvas, session, (cx, cy), r, 1) <= 0.85
    assert is_background(pixel(image, ratio, at(canvas, session, cx + 3, cy + 3)))
    assert median_inside(image, ratio, canvas, session, INSIDE) >= empty + 10
    # X again: normal and shaded again; one undo step per toggle
    key(qtbot, window, Qt.Key.Key_X)
    move_to(canvas, at(canvas, session, 60, 35))
    settle(qtbot, canvas)
    ed = editor(session)
    assert ed.sketch.entities["C1"].linetype == "normal" and len(ed.regions) == 2
    image, ratio = grab_canvas(window, canvas)
    assert circle_coverage(image, ratio, canvas, session, (cx, cy), r, 1) >= 0.9
    assert brightness(pixel(image, ratio, at(canvas, session, cx + 3, cy + 3))) >= empty + 10
    key(qtbot, window, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    settle(qtbot, canvas)
    assert editor(session).sketch.entities["C1"].linetype == "construction"


def test_a_centerline_splits_the_fill_and_a_click_selects_the_smallest_profile(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_rectangle(qtbot, window, canvas, session, *RECT)
    ed = editor(session)
    ed.linetype = "centerline"  # the palette's Linetype selector (item 9) sets this
    draw_lines(qtbot, canvas, session, [(-30, -27), (-30, 27)], window=window)
    ed.linetype = "normal"
    move_to(canvas, at(canvas, session, 60, 35))
    settle(qtbot, canvas)
    ed = editor(session)
    line = ed.sketch.entities["L5"]
    assert line.linetype == "centerline" and len(ed.regions) == 2
    assert all(abs(region.area - 1000) < 100 for region in ed.regions)  # clicked pixels, not the nominal coordinates
    image, ratio = grab_canvas(window, canvas)
    bare = sum(1 for i in range(1, 12) if is_sketch_blue(pixel(image, ratio, at(canvas, session, -30, -20 + 40 * i / 12)))) / 11
    assert 0.1 <= bare <= 0.85, bare  # the centerline is dashed
    # hovering inside a region highlights nothing; a click selects the region under the cursor
    move_to(canvas, at(canvas, session, -45, 5))
    settle(qtbot, canvas)
    assert editor(session).hover is None
    click(qtbot, canvas, at(canvas, session, -45, 5))
    ed = editor(session)
    assert len(ed.selection) == 1 and ed.selection[0].startswith("profile:") and selection_label(window) == "1 profile selected"
    assert canvas.scene.sketch_fills("Sketch1") == ["plain", "selected"]
    image, ratio = grab_canvas(window, canvas)
    left = [(x, y) for x in (-47.5, -37.5) for y in (-17.5, -7.5, 2.5, 12.5)]  # between the grid lines
    right = [(x, y) for x in (-22.5, -12.5) for y in (-17.5, -7.5, 2.5, 12.5)]
    assert all(is_selected_fill(pixel(image, ratio, at(canvas, session, x, y))) for x, y in left)
    assert not any(is_selected_fill(pixel(image, ratio, at(canvas, session, x, y))) for x, y in right)
    assert median_inside(image, ratio, canvas, session, right) >= 50  # the right half keeps the plain fill
    # a smaller rectangle inside the right half: a click in it selects the smallest region
    draw_rectangle(qtbot, window, canvas, session, (-25, -10), (-10, 10))
    click(qtbot, canvas, at(canvas, session, -15, 5))
    ed = editor(session)
    index = int(ed.selection[0].split(":")[1])
    assert abs(ed.regions[index].area - 300) < 60 and len(ed.regions) == 3 and index == 0  # the smallest region
    image, ratio = grab_canvas(window, canvas)
    assert is_selected_fill(pixel(image, ratio, at(canvas, session, -17.5, 7.5)))
    assert not is_selected_fill(pixel(image, ratio, at(canvas, session, -27.5, 17.5)))
    # Esc clears, Del on a profile says what to do instead
    key(qtbot, window, Qt.Key.Key_Escape)
    assert editor(session).selection == [] and canvas.scene.sketch_fills("Sketch1") == ["plain"]


def test_show_profile_off_removes_the_fill_and_the_pick(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    image, ratio = grab_canvas(window, canvas)
    empty = median_inside(image, ratio, canvas, session, INSIDE)
    draw_rectangle(qtbot, window, canvas, session, *RECT)
    ed = editor(session)
    image, ratio = grab_canvas(window, canvas)
    assert median_inside(image, ratio, canvas, session, INSIDE) >= empty + 10
    ed.set_option("show_profile", False)  # the palette's Show Profile box (item 9) calls this
    settle(qtbot, canvas)
    assert ed.regions == [] and canvas.scene.sketch_fills("Sketch1") == [] and session.dirty
    image, ratio = grab_canvas(window, canvas)
    assert abs(median_inside(image, ratio, canvas, session, INSIDE) - empty) <= 3
    click(qtbot, canvas, at(canvas, session, -25, 5))
    assert editor(session).selection == []  # nothing to pick
    ed.set_option("show_profile", True)
    settle(qtbot, canvas)
    assert len(ed.regions) == 1 and canvas.scene.sketch_fills("Sketch1") == ["plain"]
    image, ratio = grab_canvas(window, canvas)
    assert median_inside(image, ratio, canvas, session, INSIDE) >= empty + 10
    click(qtbot, canvas, at(canvas, session, -25, 5))
    assert editor(session).selection == ["profile:0"]
    # the option is saved with the sketch
    assert ed.feature.params["options"]["show_profile"] is True

