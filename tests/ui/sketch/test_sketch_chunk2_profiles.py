"""Phase 2 chunk 2: profile shading, X and profile picking on screen
(reference 2.1, 2.4, 8; theme answer 4: white at 8 percent).

Measured before the limits were written (this PC, RTX 3060 Ti, the test
zoom): the canvas background reads (40, 40, 40), a filled profile (57, 57,
57), a grid line (58, 58, 58) under the fill too (until chunk 6b item N13: the fill now tints it), a selected profile
(44, 87, 115); a solid circle covers 0.96 of 48 sample points with a 1 px
neighbourhood, a dashed one 0.71 (0.54 with no neighbourhood). The fill is
judged by the median over a 1 mm lattice of samples, so the grid lines (5 mm
apart at the test zoom, adaptive) under a minority of them do not matter. ``qtbot``/``QTest``
input only; verdicts from screen grabs.
"""

from __future__ import annotations

import math
import statistics

import pytest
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
    typed,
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
        if any(
            is_sketch_blue(pixel(image, ratio, p + QPoint(dx, dy)))
            for dx in range(-neighbourhood, neighbourhood + 1)
            for dy in range(-neighbourhood, neighbourhood + 1)
        ):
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
    drawn = ed.sketch.entities["C1"]  # the circle the two clicks gave, a pixel either way from (cx, cy) and r
    assert math.dist(drawn.center, (cx, cy)) < 0.4 and abs(drawn.radius - r) < 0.4, (drawn.center, drawn.radius)
    assert circle_coverage(image, ratio, canvas, session, drawn.center, drawn.radius, 1) >= 0.9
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
    assert len(ed.selection) == 1 and ed.selection[0].startswith("profile:") and selection_label(window) == "1 Sketch Profile selected"
    assert canvas.scene.sketch_fills("Sketch1") == ["plain", "selected"]
    image, ratio = grab_canvas(window, canvas)
    left = [(x, y) for x in (-47.5, -37.5) for y in (-17.5, -7.5, 2.5, 12.5)]  # between the grid lines
    right = [(x, y) for x in (-22.5, -12.5) for y in (-17.5, -7.5, 2.5, 12.5)]
    assert all(is_selected_fill(pixel(image, ratio, at(canvas, session, x, y))) for x, y in left)
    assert not any(is_selected_fill(pixel(image, ratio, at(canvas, session, x, y))) for x, y in right)
    assert median_inside(image, ratio, canvas, session, right) >= 50  # the right half keeps the plain fill
    # chunk 6b item N13 (chunk 4 finding (d)): the grid is seen through the selected fill, tinted by it, never drawn
    # over it in its own grey (the grid and the fill shared a layer, and OCCT's offset for faces let the grid's lines win)
    for (x0, y0), (x1, y1) in (((-43, -12.5), (-37, -12.5)), ((-42.5, -13), (-42.5, -7))):  # across x = -40, across y = -10
        a, b = at(canvas, session, x0, y0), at(canvas, session, x1, y1)
        run = [pixel(image, ratio, QPoint(round(a.x() + (b.x() - a.x()) * k / 40), round(a.y() + (b.y() - a.y()) * k / 40))) for k in range(41)]
        assert all(is_selected_fill(rgb) for rgb in run), [rgb for rgb in run if not is_selected_fill(rgb)]
        assert max(map(brightness, run)) >= statistics.median(map(brightness, run)) + 4, run  # the grid line still shows through
    # a smaller rectangle inside the right half: a click in it selects the smallest region
    draw_rectangle(qtbot, window, canvas, session, (-25, -10), (-10, 10))
    click(qtbot, canvas, at(canvas, session, -15, 5))
    ed = editor(session)
    index = ed.selected_profiles()[0]  # its place in the list; the selection names it by its boundary (item E2)
    assert ed.selection == [ed.profile_item(index)] == ["profile:L6+L7+L8+L9"]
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
    typed(session, "sketch.option", {"option": "show_profile", "value": False})  # the palette's Show Profile box (item 9)
    settle(qtbot, canvas)
    assert ed.regions == [] and canvas.scene.sketch_fills("Sketch1") == [] and session.dirty
    image, ratio = grab_canvas(window, canvas)
    assert abs(median_inside(image, ratio, canvas, session, INSIDE) - empty) <= 3
    click(qtbot, canvas, at(canvas, session, -25, 5))
    assert editor(session).selection == []  # nothing to pick
    typed(session, "sketch.option", {"option": "show_profile", "value": True})
    settle(qtbot, canvas)
    assert len(ed.regions) == 1 and canvas.scene.sketch_fills("Sketch1") == ["plain"]
    image, ratio = grab_canvas(window, canvas)
    assert median_inside(image, ratio, canvas, session, INSIDE) >= empty + 10
    click(qtbot, canvas, at(canvas, session, -25, 5))
    assert editor(session).selection == ["profile:L1+L2+L3+L4"]  # the profile by its boundary, not its place in a list (item E2)
    # the option is saved with the sketch
    assert ed.feature.params["options"]["show_profile"] is True


# A 40 x 30 card with a thumb notch 12 wide and 6 deep: two clicked sides and a press-drag tangent arc of R6 about
# (-30, 4) between them. Round the card counter-clockwise the arc turns right (kept with a negative sweep), the
# other way round it turns left.
NOTCH_TURNING_RIGHT = ([(-50, -20), (-10, -20), (-10, 10), (-24, 10), (-24, 4)], (-36, 4), [(-36, 10), (-50, 10), (-50, -20)])
NOTCH_TURNING_LEFT = ([(-50, -20), (-50, 10), (-36, 10), (-36, 4)], (-24, 4), [(-24, 10), (-10, 10), (-10, -20), (-50, -20)])
NOTCH_SQUARES = {"the lower half disc": (-32.0, -28.0, 0.0, 3.0), "the upper half disc": (-32.0, -28.0, 5.0, 8.0)}
CARD_BODY = (-46.0, -40.0, -15.0, -10.0)


@pytest.mark.parametrize("before, arc_end, after", [NOTCH_TURNING_RIGHT, NOTCH_TURNING_LEFT], ids=["the arc turning right", "the arc turning left"])
def test_a_notch_s_half_turn_tangent_arc_leaves_its_circle_unshaded_drawn_either_way_round(window, canvas, session, qtbot, before, arc_end, after):
    """X11 (decision 170, p2c6's `step_04_drawn`): a card's thumb notch drawn with Line's press-drag tangent arc
    shaded the whole circle of its half-turn arc, the half disc above the arc's ends and the one cut out below them,
    when the arc turned right (an arc of negative sweep, which the region split read as the circle's other half). The
    card is shaded, the notch's circle is not, whichever way round the outline is drawn."""
    start_sketch_on_xy(qtbot, canvas, session)
    blank, ratio = grab_canvas(window, canvas)
    empty = {name: fill_median(blank, ratio, canvas, session, *sq) for name, sq in {**NOTCH_SQUARES, "the card": CARD_BODY}.items()}
    key(qtbot, window, Qt.Key.Key_L)
    for x, y in before:
        click(qtbot, canvas, at(canvas, session, x, y))
    drag(qtbot, canvas, at(canvas, session, *before[-1]), at(canvas, session, *arc_end), steps=6)
    for x, y in after:
        click(qtbot, canvas, at(canvas, session, x, y))
    key(qtbot, window, Qt.Key.Key_Escape)
    move_to(canvas, at(canvas, session, 60, 35))
    settle(qtbot, canvas, 3)
    ed = editor(session)
    (arc,) = [e for e in ed.sketch.entities.values() if e.type == "arc"]
    assert (arc.sweep < 0) == (before == NOTCH_TURNING_RIGHT[0]) and abs(abs(arc.sweep) - math.pi) < 0.05, arc
    image, ratio = grab_canvas(window, canvas)
    filled = {name: fill_median(image, ratio, canvas, session, *sq) for name, sq in {**NOTCH_SQUARES, "the card": CARD_BODY}.items()}
    assert filled["the card"] >= empty["the card"] + 10, (empty, filled)
    for name in NOTCH_SQUARES:
        assert abs(filled[name] - empty[name]) <= 3, (name, empty, filled)
    # the clicks land on whole pixels (about 0.1 mm off the round figures); the circle's other half would add 113 mm2
    assert len(ed.regions) == 1 and abs(ed.regions[0].area - (1200 - 72 - 18 * math.pi)) < 10.0, [r.area for r in ed.regions]
    assert not any(ed.regions[0].contains((-30, y)) for y in (1.0, 7.0)) and ed.regions[0].contains((-43, -12))
