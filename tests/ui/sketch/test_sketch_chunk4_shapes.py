"""Phase 2 chunk 4 item 8: the Create panel's dropdowns, the palette's
Feature Options (API 1.9 sub-types), 3-Point and Center Rectangle, 2-Point,
3-Point, 2-Tangent and 3-Tangent Circle, and Point (reference 2.1, 5.2,
5.3, 5.10; U12, U13, U16; departures 13, 14, 15).

Real QTest input on the window (never the real pointer), judged on screen
grabs and the model: the Rectangle and Circle buttons' dropdown arrows
open menus of their types (drawn, read off the screen) and an entry starts
that tool; Feature Options switch the running tool and drop the picks so
far; a Center Rectangle shows dashed diagonals and a centre point while
placed and leaves them as construction with Horizontal, Parallel and
Perpendicular (no Symmetry), dof 4; a 3-Point Rectangle turns with its
first side, takes typed Distance 1 and 2 and writes only Perpendicular and
Parallel, dof 5; a 2-Point Circle's typed 20 reads Ø20; a 3-Point Circle
passes its three clicks; a 2-Tangent Circle with radius 8 touches both
lines with two tangent badges and refuses an arc pick in plain English; a
3-Tangent Circle picked inside a triangle is its incircle; Point places
construction points, one on a line with a coincident badge, and Esc ends it.
"""

from __future__ import annotations

import math

import pytest
from PySide6.QtCore import QPoint, QRectF, QTimer, Qt
from PySide6.QtGui import QGuiApplication, QImage
from PySide6.QtTest import QTest

from tests.ui.sketch.conftest import (
    at,
    click,
    coverage,
    draw_lines,
    editor,
    full_status,
    grab_canvas,
    has_colour_near,
    is_sketch_blue,
    key,
    move_to,
    pixel,
    settle,
    start_sketch_on_xy,
    status_label,
)
from tests.ui.sketch.test_sketch_chunk2_badges import is_badge_grey
from tests.ui.sketch.test_sketch_chunk3_dimensions import painter, text_pixels
from tests.ui.sketch.test_sketch_chunk3_tool_boxes import open_boxes
from tests.ui.sketch.test_sketch_chunk3_value_box import focused_key, type_text
from tests.ui.sketch.test_sketch_chunk4_inference import count_in


def create_button(window, command_id: str):
    return window.region("toolbar").panel_row("sketch").button(command_id)


def dof(window) -> int:
    text = status_label(window)
    if "Fully constrained" in text:
        return 0
    return int(text.split(":")[1].split()[0])


def constraints_of(session, kind: str) -> list:
    return [c for c in editor(session).sketch.constraints.values() if c.type == kind]


def lines_of(session) -> list:
    return [e for e in editor(session).sketch.entities.values() if e.type == "line"]


def pick_from_dropdown(qtbot, button, command_id: str) -> int:
    """Open the button's dropdown with a real click on its arrow, read the drawn entries off the
    screen, click ``command_id``'s entry; returns the drawn text pixels of that entry."""
    menu, action = button.menu(), button.action(command_id)
    assert menu is not None and action is not None
    drawn: list[int] = []

    def choose() -> None:
        if not menu.isVisible():
            QTimer.singleShot(50, choose)
            return
        QTest.qWait(150)
        screen = menu.screen() or QGuiApplication.primaryScreen()
        image = screen.grabWindow(menu.winId()).toImage().convertToFormat(QImage.Format.Format_RGB888)
        rect = menu.actionGeometry(action)
        ratio = menu.devicePixelRatioF()
        bright = 0
        for x in range(rect.left(), rect.right(), 1):
            for y in range(rect.top(), rect.bottom(), 1):
                c = image.pixelColor(round(x * ratio), round(y * ratio))
                if min(c.red(), c.green(), c.blue()) >= 150:
                    bright += 1
        drawn.append(bright)
        qtbot.mouseClick(menu, Qt.MouseButton.LeftButton, pos=rect.center())

    QTimer.singleShot(150, choose)
    qtbot.mouseClick(button, Qt.MouseButton.LeftButton, pos=button.arrow_rect().center())
    qtbot.waitUntil(lambda: bool(drawn) and not menu.isVisible(), timeout=8000)
    return drawn[0]


def choose_feature_type(qtbot, window, label: str) -> None:
    """Open the palette's Feature Options list with a real press on the selector, move to ``label`` with the
    arrow keys and press Enter (a QTest click on the open list's row is swallowed by the popup on Windows)."""
    combo = window.region("sketch_palette").feature_types
    assert combo.isVisible()
    window.region("sketch_palette").scroll.ensureWidgetVisible(combo)  # the user scrolls the palette to it
    QTest.qWait(50)
    qtbot.mousePress(combo, Qt.MouseButton.LeftButton)  # the press opens the list (a click's release would close it again)
    view = combo.view()
    qtbot.waitUntil(lambda: view.isVisible(), timeout=3000)
    QTest.qWait(250)
    target = next(i for i in range(combo.count()) if combo.itemText(i) == label)
    for _ in range(abs(target - combo.currentIndex())):
        QTest.keyClick(view, Qt.Key.Key_Down if target > combo.currentIndex() else Qt.Key.Key_Up)
    QTest.keyClick(view, Qt.Key.Key_Return)
    qtbot.waitUntil(lambda: not view.isVisible(), timeout=3000)


# -- the dropdowns and Feature Options -------------------------------------------------------------


def test_the_rectangle_and_circle_dropdowns_list_their_types_and_start_them(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    rectangle = create_button(window, "sketch.rectangle")
    assert [a.text() for a in rectangle.menu().actions()] == ["2-Point Rectangle", "3-Point Rectangle", "Center Rectangle"]
    assert pick_from_dropdown(qtbot, rectangle, "sketch.rectangle.center") >= 20  # the entry's label is drawn
    assert editor(session).tool_id == "rectangle.center"
    key(qtbot, window, Qt.Key.Key_Escape)
    circle = create_button(window, "sketch.circle")
    assert [a.text() for a in circle.menu().actions()] == ["Center Diameter Circle", "2-Point Circle", "3-Point Circle", "2-Tangent Circle", "3-Tangent Circle"]
    assert pick_from_dropdown(qtbot, circle, "sketch.circle.3tangent") >= 20
    assert editor(session).tool_id == "circle.3tangent"
    key(qtbot, window, Qt.Key.Key_Escape)
    assert editor(session).tool is None
    point = create_button(window, "sketch.point")
    assert point is not None and point.isVisible()


def test_feature_options_switch_the_running_tool_and_drop_the_picks_so_far(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    palette = window.region("sketch_palette")
    key(qtbot, window, Qt.Key.Key_R)
    settle(qtbot, canvas)
    combo = palette.feature_types
    assert combo.isVisible() and combo.currentText() == "2-Point Rectangle"
    assert [combo.itemText(i) for i in range(combo.count())] == ["2-Point Rectangle", "3-Point Rectangle", "Center Rectangle"]
    click(qtbot, canvas, at(canvas, session, -30, -20))  # a first corner: a pick in progress
    assert editor(session).tool.corner is not None
    choose_feature_type(qtbot, window, "Center Rectangle")
    settle(qtbot, canvas)
    ed = editor(session)
    assert ed.tool_id == "rectangle.center" and ed.tool.center is None  # departure 15: the picks are dropped
    assert combo.currentText() == "Center Rectangle"
    # the grab shows the selector reading the new type
    image = window.screen().grabWindow(window.winId()).toImage()
    top_left = combo.mapTo(window, QPoint(0, 0))
    ratio = canvas.devicePixelRatioF()
    bright = sum(1 for x in range(combo.width()) for y in range(combo.height())
                 if min(image.pixelColor(round((top_left.x() + x) * ratio), round((top_left.y() + y) * ratio)).getRgb()[:3]) >= 150)
    assert bright >= 20
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    assert not combo.isVisible() and palette.feature_options.isVisible()
    key(qtbot, window, Qt.Key.Key_C)
    settle(qtbot, canvas)
    assert combo.isVisible() and combo.currentText() == "Center Diameter Circle" and combo.count() == 5
    key(qtbot, window, Qt.Key.Key_Escape)


# -- rectangles ---------------------------------------------------------------------------------------


def test_center_rectangle_shows_dashed_diagonals_and_a_centre_point_and_has_no_symmetry(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    before = dof(window)
    pick_from_dropdown(qtbot, create_button(window, "sketch.rectangle"), "sketch.rectangle.center")
    centre = (-25.0, 5.0)
    click(qtbot, canvas, at(canvas, session, *centre))
    corner = at(canvas, session, -5, 20)
    move_to(canvas, corner)
    settle(qtbot, canvas)
    image, ratio = grab_canvas(window, canvas)
    band = editor(session).tool.preview_items()  # the rubber band as drawn (the corner is the plane point under the pixel)
    (d0, d1), (s0, s1) = next(i[1:] for i in band if i[0] == "dashed_line"), next(i[1:] for i in band if i[0] == "line")
    diagonal = coverage(image, ratio, at(canvas, session, *d0), at(canvas, session, *d1), is_sketch_blue, samples=40, radius=0)
    side = coverage(image, ratio, at(canvas, session, *s0), at(canvas, session, *s1), is_sketch_blue, samples=40, radius=0)  # a side, solid
    assert 0.3 <= diagonal <= side - 0.1, (diagonal, side)  # the rubber band's diagonal, dashed
    click(qtbot, canvas, corner)
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas, 3)
    sketch = editor(session).sketch
    construction = [e for e in sketch.entities.values() if e.linetype == "construction"]
    assert sorted(e.type for e in construction) == ["line", "line", "point"]
    point = next(e for e in construction if e.type == "point")
    c = sketch.entities["L3"].start
    a = sketch.entities["L1"].start
    assert math.dist(point.at, ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)) < 1e-6
    kinds = sorted(k.type for k in sketch.constraints.values() if k.type != "coincident")
    assert kinds == ["horizontal", "parallel", "parallel", "perpendicular"] and not constraints_of(session, "symmetric")
    assert dof(window) == before + 4
    image, ratio = grab_canvas(window, canvas)
    diag = sketch.entities["L5"]
    drawn = coverage(image, ratio, at(canvas, session, *diag.start), at(canvas, session, *diag.end), is_sketch_blue, samples=40, radius=0)
    top = sketch.entities["L3"]
    solid = coverage(image, ratio, at(canvas, session, *top.start), at(canvas, session, *top.end), is_sketch_blue, samples=40, radius=0)
    assert 0.3 <= drawn <= solid - 0.1, (drawn, solid)  # placed: construction, dashed


def test_center_rectangle_centre_point_shows_its_two_point_on_line_coincident_badges(window, canvas, session, qtbot):
    """Review finding (session 3, step 0): the centre point sits on both diagonals by two point-on-line
    coincidents, and a point-on-line coincident shows its badge (reference 9.2; Strater's set includes them)."""
    start_sketch_on_xy(qtbot, canvas, session)
    pick_from_dropdown(qtbot, create_button(window, "sketch.rectangle"), "sketch.rectangle.center")
    centre = (-20.0, 0.0)
    away = at(canvas, session, 60, 40)
    move_to(canvas, away)
    settle(qtbot, canvas)
    before, ratio = grab_canvas(window, canvas)
    click(qtbot, canvas, at(canvas, session, *centre))
    click(qtbot, canvas, at(canvas, session, 10, 20))
    key(qtbot, window, Qt.Key.Key_Escape)
    move_to(canvas, away)
    settle(qtbot, canvas, 3)
    sketch = editor(session).sketch
    point = next(e for e in sketch.entities.values() if e.type == "point")
    image, ratio = grab_canvas(window, canvas)
    centre_px = at(canvas, session, *point.at)
    around = QRectF(centre_px.x() - 40, centre_px.y() - 40, 80, 80)
    grey_before, grey_after = count_in(before, ratio, around, is_badge_grey), count_in(image, ratio, around, is_badge_grey)
    assert grey_after >= grey_before + 30, (grey_before, grey_after)  # badge pictograms drawn beside the centre point
    diagonals = {e.id for e in sketch.entities.values() if e.type == "line" and e.linetype == "construction"}
    on = [k for k in constraints_of(session, "coincident") if k.refs[0] == point.id and k.refs[1] in diagonals]
    assert len(on) == 2 and all(k.badge for k in on), [(k.refs, k.badge) for k in on]
    for k in on:
        boxes = painter(window).badge_boxes.get(k.id)
        assert boxes, (k.id, painter(window).badge_boxes)
        box = boxes[0].center().toPoint()
        assert math.dist((box.x(), box.y()), (centre_px.x(), centre_px.y())) <= 40, (box, centre_px)  # beside the centre point
        assert has_colour_near(image, ratio, box, is_badge_grey, radius=7), pixel(image, ratio, box)
        assert not has_colour_near(before, ratio, box, is_badge_grey, radius=7)  # background there before


def test_three_point_rectangle_turns_with_its_first_side_takes_typed_distances_and_writes_perpendicular_and_parallel(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    before = dof(window)
    pick_from_dropdown(qtbot, create_button(window, "sketch.rectangle"), "sketch.rectangle.3point")
    p0 = (-40.0, -20.0)
    click(qtbot, canvas, at(canvas, session, *p0))
    move_to(canvas, at(canvas, session, -15, -8))
    settle(qtbot, canvas)
    assert list(open_boxes(window)) == ["distance1"]
    type_text(qtbot, "30")
    focused_key(qtbot, Qt.Key.Key_Return)  # Distance 1 is the only box: Enter places the second corner along the cursor
    assert editor(session).tool.p1 is not None
    assert list(open_boxes(window)) == ["distance2"]
    move_to(canvas, at(canvas, session, -35, 5))
    type_text(qtbot, "15")
    focused_key(qtbot, Qt.Key.Key_Return)  # and Distance 2 places the rectangle
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas, 3)
    sketch = editor(session).sketch
    sides = lines_of(session)
    assert len(sides) == 4
    assert sides[0].length == sides[0].length and abs(sides[0].length - 30.0) < 1e-6 and abs(sides[1].length - 15.0) < 1e-6
    assert abs(sides[0].start[1] - sides[0].end[1]) > 1.0  # turned with the first side, not horizontal
    kinds = sorted(k.type for k in sketch.constraints.values() if k.type != "coincident")
    assert kinds == ["parallel", "parallel", "perpendicular"]  # U13: perpendicular and parallel only
    assert sorted(d.value for d in sketch.dimensions.values()) == [15.0, 30.0]
    assert dof(window) == before + 5 - 2
    image, ratio = grab_canvas(window, canvas)
    for side in sides:
        assert coverage(image, ratio, at(canvas, session, *side.start), at(canvas, session, *side.end)) >= 0.75, side.id


# -- circles --------------------------------------------------------------------------------------------


def test_two_point_circle_typed_20_reads_diameter_20(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    pick_from_dropdown(qtbot, create_button(window, "sketch.circle"), "sketch.circle.2point")
    click(qtbot, canvas, at(canvas, session, -40, 0))
    move_to(canvas, at(canvas, session, -15, 4))
    assert list(open_boxes(window)) == ["diameter"]
    type_text(qtbot, "20")
    click(qtbot, canvas, at(canvas, session, -15, 4))
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas, 3)
    sketch = editor(session).sketch
    (circle,) = [e for e in sketch.entities.values() if e.type == "circle"]
    assert abs(circle.radius - 10.0) < 1e-6
    (dimension,) = sketch.dimensions.values()
    assert dimension.type == "diameter" and painter(window).text_for(dimension) == "Ø20"
    image, ratio = grab_canvas(window, canvas)
    assert text_pixels(image, ratio, painter(window).dimension_boxes[dimension.id]) >= 15


def test_three_point_circle_passes_its_three_clicks(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    pick_from_dropdown(qtbot, create_button(window, "sketch.circle"), "sketch.circle.3point")
    centre, r = (-25.0, 0.0), 15.0
    clicked = []
    for angle in (0.3, 2.0, 4.2):
        p = at(canvas, session, centre[0] + r * math.cos(angle), centre[1] + r * math.sin(angle))
        clicked.append(canvas.plane_point_under_cursor(p, editor(session).plane))
        click(qtbot, canvas, p)
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas, 3)
    (circle,) = [e for e in editor(session).sketch.entities.values() if e.type == "circle"]
    for q in clicked:
        assert abs(math.dist(circle.center, q) - circle.radius) < 1e-6
    assert abs(circle.radius - r) < 0.6
    image, ratio = grab_canvas(window, canvas)
    hits = sum(1 for k in range(16) if has_colour_near(image, ratio, at(canvas, session, circle.center[0] + circle.radius * math.cos(k * math.pi / 8), circle.center[1] + circle.radius * math.sin(k * math.pi / 8)), is_sketch_blue, 2))
    assert hits >= 13, hits


def test_two_tangent_circle_with_radius_8_touches_both_lines_and_refuses_an_arc(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-45, 25), (-45, -20), (0, -20)], window=window)
    key(qtbot, window, Qt.Key.Key_C)
    click(qtbot, canvas, at(canvas, session, 25, 20))
    click(qtbot, canvas, at(canvas, session, 35, 20))
    key(qtbot, window, Qt.Key.Key_Escape)
    pick_from_dropdown(qtbot, create_button(window, "sketch.circle"), "sketch.circle.2tangent")
    click(qtbot, canvas, at(canvas, session, 35, 20))  # a circle: lines only (departure 13)
    assert "takes lines" in full_status(window) and not editor(session).tool.lines
    click(qtbot, canvas, at(canvas, session, -45, 5))
    click(qtbot, canvas, at(canvas, session, -20, -20))
    move_to(canvas, at(canvas, session, -30, -5))
    assert list(open_boxes(window)) == ["radius"]
    type_text(qtbot, "8")
    click(qtbot, canvas, at(canvas, session, -30, -5))
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas, 3)
    sketch = editor(session).sketch
    circle = [e for e in sketch.entities.values() if e.type == "circle"][-1]
    assert abs(circle.radius - 8.0) < 1e-6
    vertical, horizontal = sketch.entities["L1"], sketch.entities["L2"]
    for line in (vertical, horizontal):
        (x0, y0), (x1, y1) = line.start, line.end
        d = abs((x1 - x0) * (circle.center[1] - y0) - (y1 - y0) * (circle.center[0] - x0)) / line.length
        assert abs(d - 8.0) < 1e-6
    tangents = [k for k in constraints_of(session, "tangent") if circle.id in k.refs]
    assert len(tangents) == 2  # U12: tangent constraints
    image, ratio = grab_canvas(window, canvas)
    for k in tangents:
        boxes = painter(window).badge_boxes.get(k.id)
        assert boxes and all(count_in(image, ratio, b, is_badge_grey) >= 6 for b in boxes)


def test_three_tangent_circle_picked_inside_a_triangle_is_its_incircle(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-45, -20), (-5, -20), (-45, 10), (-45, -20)], window=window)
    sketch = editor(session).sketch
    corners = [sketch.entities[i].start for i in ("L1", "L2", "L3")]
    pick_from_dropdown(qtbot, create_button(window, "sketch.circle"), "sketch.circle.3tangent")
    for line_id, t in (("L1", 0.5), ("L2", 0.5), ("L3", 0.5)):
        line = sketch.entities[line_id]
        click(qtbot, canvas, at(canvas, session, line.start[0] + (line.end[0] - line.start[0]) * t, line.start[1] + (line.end[1] - line.start[1]) * t))
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas, 3)
    sketch = editor(session).sketch
    (circle,) = [e for e in sketch.entities.values() if e.type == "circle"]
    a, b, c = (math.dist(corners[1], corners[2]), math.dist(corners[2], corners[0]), math.dist(corners[0], corners[1]))
    incentre = ((a * corners[0][0] + b * corners[1][0] + c * corners[2][0]) / (a + b + c), (a * corners[0][1] + b * corners[1][1] + c * corners[2][1]) / (a + b + c))
    assert math.dist(circle.center, incentre) < 1e-4
    assert len([k for k in constraints_of(session, "tangent") if circle.id in k.refs]) == 3
    image, ratio = grab_canvas(window, canvas)
    hits = sum(1 for k in range(16) if has_colour_near(image, ratio, at(canvas, session, circle.center[0] + circle.radius * math.cos(k * math.pi / 8), circle.center[1] + circle.radius * math.sin(k * math.pi / 8)), is_sketch_blue, 2))
    assert hits >= 12, hits


def test_tangent_circles_shade_their_discs_and_the_regions_round_them(window, canvas, session, qtbot):
    """Session 4f fix 2 (session 4e review, `step_06_three_tangent`): a
    circle held tangent to lines bounds profiles as any closed curve does
    (reference 2.1): a 3-Tangent incircle shades its disc and the triangle's
    three corners round it, a 2-Tangent circle in an L its disc and the
    corner between it and the lines. Judged on the region list and on the
    fill drawn (the translucent fill lightens the canvas, as in the chunk 2
    profile test); the squares sampled stay clear of the grid lines."""
    from tests.ui.sketch.test_sketch_chunk2_profiles import fill_median

    start_sketch_on_xy(qtbot, canvas, session)
    squares = {  # sketch mm (x0, x1, y0, y1)
        "the incircle": (-39.0, -36.0, -14.0, -12.0),
        "the triangle's corner at (-5, -20)": (-17.0, -13.0, -18.0, -16.0),
        "the 2-Tangent disc": (21.0, 24.0, -9.0, -7.0),
        "the L's corner": (12.0, 14.0, -18.0, -16.0),
    }
    blank, ratio = grab_canvas(window, canvas)
    empty = {name: fill_median(blank, ratio, canvas, session, *sq) for name, sq in squares.items()}
    triangle = [(-45.0, -20.0), (-5.0, -20.0), (-45.0, 10.0)]  # legs 40 and 30: the incircle's radius is 10
    draw_lines(qtbot, canvas, session, [*triangle, triangle[0]], window=window)
    pick_from_dropdown(qtbot, create_button(window, "sketch.circle"), "sketch.circle.3tangent")
    for a, b in zip(triangle, triangle[1:] + triangle[:1]):
        click(qtbot, canvas, at(canvas, session, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2))
    key(qtbot, window, Qt.Key.Key_Escape)
    draw_lines(qtbot, canvas, session, [(10.0, 15.0), (10.0, -20.0), (50.0, -20.0)], window=window)
    pick_from_dropdown(qtbot, create_button(window, "sketch.circle"), "sketch.circle.2tangent")
    click(qtbot, canvas, at(canvas, session, 10.0, 5.0))
    click(qtbot, canvas, at(canvas, session, 30.0, -20.0))
    move_to(canvas, at(canvas, session, 25.0, -5.0))
    type_text(qtbot, "15")
    click(qtbot, canvas, at(canvas, session, 25.0, -5.0))
    key(qtbot, window, Qt.Key.Key_Escape)
    move_to(canvas, at(canvas, session, 60, 35))
    settle(qtbot, canvas, 3)
    ed = editor(session)
    incircle, disc = (e for e in ed.sketch.entities.values() if e.type == "circle")
    assert abs(disc.radius - 15.0) < 1e-6
    # the region list: each disc whole, the triangle's three corners round the incircle (with its disc, the
    # whole triangle), the L's corner between its two lines and the 2-Tangent circle
    corners = [ed.sketch.entities[i].start for i in ("L1", "L2", "L3")]
    triangle_area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(corners, corners[1:] + corners[:1]))) / 2
    by_entities = {}
    for region in ed.regions:
        by_entities.setdefault(frozenset(region.entity_ids), []).append(region.area)
    assert len(ed.regions) == 6, by_entities
    assert by_entities.get(frozenset({incircle.id})) == [pytest.approx(math.pi * incircle.radius**2, abs=1e-6)], by_entities
    assert by_entities.get(frozenset({disc.id})) == [pytest.approx(math.pi * 225.0, abs=1e-6)], by_entities
    round_incircle = [a for ids, areas in by_entities.items() if incircle.id in ids and len(ids) == 3 for a in areas]
    assert len(round_incircle) == 3 and sum(round_incircle) + math.pi * incircle.radius**2 == pytest.approx(triangle_area, abs=1e-6), by_entities
    assert len(by_entities.get(frozenset({"L4", "L5", disc.id}), [])) == 1, by_entities
    assert canvas.scene.sketch_fills(ed.name) == ["plain"]
    # the fill on screen, inside each disc and each corner
    image, ratio = grab_canvas(window, canvas)
    for name, sq in squares.items():
        filled = fill_median(image, ratio, canvas, session, *sq)
        assert filled >= empty[name] + 10, (name, empty[name], filled)


# -- point ----------------------------------------------------------------------------------------------


def test_point_places_construction_points_one_on_a_line_with_a_badge_and_esc_ends_it(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-45, -20), (-5, -20)], window=window)
    qtbot.mouseClick(create_button(window, "sketch.point"), Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    assert editor(session).tool_id == "point"
    click(qtbot, canvas, at(canvas, session, 15, 10))
    click(qtbot, canvas, at(canvas, session, -35, -20) + QPoint(0, 2))  # on the line, away from its ends and middle
    sketch = editor(session).sketch
    points = [e for e in sketch.entities.values() if e.type == "point"]
    assert len(points) == 2 and all(p.linetype == "construction" for p in points)
    on = [k for k in constraints_of(session, "coincident") if k.refs == [points[1].id, "L1"]]
    assert len(on) == 1 and on[0].badge
    assert abs(sketch.entities[points[1].id].at[1] - sketch.entities["L1"].start[1]) < 1e-6
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas, 3)
    assert editor(session).tool is None  # U16: Esc exits the tool
    image, ratio = grab_canvas(window, canvas)
    assert painter(window).badge_boxes.get(on[0].id)
    free = at(canvas, session, *sketch.entities[points[0].id].at)
    assert has_colour_near(image, ratio, free, lambda rgb: max(rgb) >= 110 and not (abs(rgb[0] - 40) < 12 and abs(rgb[1] - 40) < 12), 3)
    _ = pixel
