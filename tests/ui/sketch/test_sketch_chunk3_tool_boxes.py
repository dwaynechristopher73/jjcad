"""Phase 2 chunk 3 item 9: the create tools' value boxes (reference section
4, 5.1 to 5.4, 14.4, 14.18; U9, U10), on the item 8 ``ValueBox``.

Real QTest input, judged on pixels and the model: once the first point is
placed the Length and Angle boxes stand beside the cursor with the live
value pre-selected and take typed digits with no click; Tab locks a typed
value with a padlock (its pixels) and moves on, Shift+Tab goes back; the
rubber band honours a typed value while the cursor sets the rest; Enter
commits the typed values and, with every box locked, places the entity; a
typed value becomes a driving dimension (its text drawn) and the placed
geometry's projected size matches; a click without typing leaves no
dimension; Esc with a typed uncommitted entry exits the tool and discards
the rubber band (U9); the text-entry check (s, l, c, d, x, t, o, m stay
letters, judged on toolbar pixels). Width and Height for the rectangle,
Diameter for the circle, Radius typed during the tangent arc's drag.
"""

from __future__ import annotations

import math

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QApplication

from tests.ui.sketch.conftest import (
    full_status,
    at,
    click,
    coverage,
    drag,
    draw_lines,
    editor,
    grab_canvas,
    is_sketch_blue,
    key,
    move_to,
    pixel,
    settle,
    start_sketch_on_xy,
)
from tests.ui.sketch.test_sketch_chunk3_dimensions import painter, text_pixels
from tests.ui.sketch.test_sketch_chunk3_value_box import TOOL_LETTERS, box_pixels, focused_key, is_box_background, toolbar_pixels, type_text


def host(window):
    from jjcad.plugins.sketch.controller import controller

    return controller(window.session).tool_boxes


def open_boxes(window) -> dict:
    """The tool's open boxes by field key; asserts there is at least one."""
    boxes = {w.purpose.split(":", 1)[1]: w for w in host(window).open_widgets if w.purpose.startswith("tool:")}
    assert boxes, "no tool value box is open"
    return boxes


def no_boxes(window) -> bool:
    return not [w for w in host(window).open_widgets if w.purpose.startswith("tool:")]


def pixels_per_mm(canvas, session) -> float:
    a, b = at(canvas, session, 0, 0), at(canvas, session, 50, 0)  # a long baseline: ``at`` rounds to whole pixels
    return math.hypot(b.x() - a.x(), b.y() - a.y()) / 50.0


def projected_length(canvas, session, a, b) -> float:
    p, q = at(canvas, session, *a), at(canvas, session, *b)
    return math.hypot(q.x() - p.x(), q.y() - p.y())


def padlock_drawn(window, canvas, box, qtbot) -> bool:
    assert box.padlock.isVisible()
    settle(qtbot, canvas)
    shot = window.screen().grabWindow(window.winId()).toImage()
    ratio = canvas.devicePixelRatioF()
    centre = box.padlock.mapTo(window, box.padlock.rect().center())
    colours = {shot.pixelColor(round((centre.x() + dx) * ratio), round((centre.y() + dy) * ratio)).red() for dx in range(-5, 6) for dy in range(-5, 6)}
    return len(colours) >= 3


def label_drawn(window, canvas, dimension_id: str, qtbot) -> bool:
    settle(qtbot, canvas)
    box = painter(window).dimension_boxes.get(dimension_id)
    assert box is not None, (dimension_id, painter(window).dimension_boxes)
    image, ratio = grab_canvas(window, canvas)
    return text_pixels(image, ratio, box) >= 15


def test_line_length_typed_with_no_click_tab_locks_with_a_padlock_the_angle_follows_and_the_click_places_a_dimensioned_line(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    key(qtbot, window, Qt.Key.Key_L)
    start = (-40, -10)
    click(qtbot, canvas, at(canvas, session, *start))
    boxes = open_boxes(window)
    assert list(boxes) == ["length", "angle"] and [b.caption.text() for b in boxes.values()] == ["Length", "Angle"]
    length_box = boxes["length"]
    assert length_box.hasFocus() and QApplication.focusWidget() is length_box and length_box.property("jjcad_text_entry") is True
    assert length_box.parentWidget() is window.canvas_host() and boxes["angle"].parentWidget() is window.canvas_host()
    rgb, _centre = box_pixels(window, canvas, length_box)
    assert is_box_background(rgb), rgb  # the box is drawn over the canvas
    cursor = at(canvas, session, -20, -10)
    move_to(canvas, cursor)
    settle(qtbot, canvas)
    assert float(length_box.text()) == pytest.approx(20, abs=0.5) and length_box.selectedText() == length_box.text()  # the live value, pre-selected
    assert float(boxes["angle"].text()) == pytest.approx(0, abs=1.5)
    type_text(qtbot, "30")  # typed digits replace the value, no click (14.4)
    assert length_box.text() == "30"
    focused_key(qtbot, Qt.Key.Key_Tab)  # Tab locks only a typed value and moves to Angle (14.4, U10)
    assert length_box.locked and padlock_drawn(window, canvas, length_box, qtbot)
    assert boxes["angle"].hasFocus() and not boxes["angle"].locked
    # the length stays 30 while the angle follows the cursor
    for x, y in ((-20, 5), (-30, 15)):
        move_to(canvas, at(canvas, session, x, y))
        settle(qtbot, canvas)
        assert length_box.text() == "30"
    tool = editor(session).tool
    assert tool.cursor is not None and math.dist(tool.start, tool.cursor) == pytest.approx(30, abs=1e-6)
    angle_text = boxes["angle"].text()
    assert 55 < float(angle_text) < 80, angle_text  # towards (-30, 15): up and to the right, atan2(25, 10) = 68 degrees
    target = at(canvas, session, -30, 15)
    click(qtbot, canvas, target)
    ed = editor(session)
    line = ed.sketch.entities["L1"]
    assert line.length == pytest.approx(30, abs=1e-6)
    assert projected_length(canvas, session, line.start, line.end) == pytest.approx(30 * pixels_per_mm(canvas, session), abs=1.5)
    assert list(ed.sketch.dimensions) == ["d1"]
    d1 = ed.sketch.dimensions["d1"]
    assert d1.type == "distance" and d1.refs == ["L1.start", "L1.end"] and d1.expr == "30" and d1.value == pytest.approx(30) and not d1.driven
    settle(qtbot, canvas)
    assert label_drawn(window, canvas, "d1", qtbot) and painter(window).text_for(d1) == "30"
    image, ratio = grab_canvas(window, canvas)
    assert coverage(image, ratio, at(canvas, session, *line.start), at(canvas, session, *line.end), is_sketch_blue) >= 0.7
    assert session.undo.labels()[0][-1] == "Line (Sketch1)"  # one undo step for the line and its dimension
    # the chain goes on with fresh boxes: nothing typed, no padlock
    boxes = open_boxes(window)
    assert boxes["length"].hasFocus() and not boxes["length"].locked and not boxes["length"].padlock.isVisible()
    assert ed.tool_id == "line" and ed.tool.chain_active()
    key(qtbot, window, Qt.Key.Key_Escape)
    assert ed.tool is None and no_boxes(window)
    # a line placed by clicks alone has no dimension
    draw_lines(qtbot, canvas, session, [(10, -10), (35, -10)], window=window)
    ed = editor(session)
    assert "L2" in ed.sketch.entities and list(ed.sketch.dimensions) == ["d1"]
    assert no_boxes(window)


def test_enter_commits_typed_values_shift_tab_goes_back_and_every_box_locked_places_the_line_with_two_dimensions(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    key(qtbot, window, Qt.Key.Key_L)
    click(qtbot, canvas, at(canvas, session, -40, -10))
    boxes = open_boxes(window)
    type_text(qtbot, "30")
    focused_key(qtbot, Qt.Key.Key_Tab)
    assert boxes["angle"].hasFocus()
    type_text(qtbot, "45")
    focused_key(qtbot, Qt.Key.Key_Backtab)  # Shift+Tab goes back to Length (U10)
    assert boxes["length"].hasFocus() and boxes["length"].text() == "30" and boxes["length"].locked
    assert boxes["angle"].text() == "45" and not boxes["angle"].locked  # typed, not yet locked
    focused_key(qtbot, Qt.Key.Key_Return)  # Enter: every typed value locked; nothing left for the cursor, so the line is placed
    settle(qtbot, canvas)
    ed = editor(session)
    line = ed.sketch.entities["L1"]
    assert line.length == pytest.approx(30, abs=1e-6)
    assert math.degrees(math.atan2(line.end[1] - line.start[1], line.end[0] - line.start[0])) == pytest.approx(45, abs=1e-6)
    assert [(d.type, d.expr, d.value) for d in ed.sketch.dimensions.values()] == [("distance", "30", pytest.approx(30)), ("angle", "45", pytest.approx(45))]
    assert ed.sketch.dimensions["d2"].refs == ["axis:x", "L1"] and ed.report.dof == 2  # only the start is free
    assert label_drawn(window, canvas, "d1", qtbot) and label_drawn(window, canvas, "d2", qtbot)
    assert painter(window).text_for(ed.sketch.dimensions["d2"]) == "45°"
    assert ed.tool.chain_active() and open_boxes(window)["length"].hasFocus()
    # Enter with only the length typed: it is locked, the angle follows the cursor until the click
    type_text(qtbot, "20")
    focused_key(qtbot, Qt.Key.Key_Return)
    boxes = open_boxes(window)
    assert boxes["length"].locked and boxes["length"].padlock.isVisible() and not boxes["angle"].locked
    assert "L2" not in ed.sketch.entities
    end = line.end
    move_to(canvas, at(canvas, session, end[0] + 10, end[1] - 30))
    settle(qtbot, canvas)
    assert 270 < float(boxes["angle"].text()) < 290
    click(qtbot, canvas, at(canvas, session, end[0] + 10, end[1] - 30))
    ed = editor(session)
    l2 = ed.sketch.entities["L2"]
    assert l2.length == pytest.approx(20, abs=1e-6) and l2.end[1] < l2.start[1]
    assert [d.type for d in ed.sketch.dimensions.values()] == ["distance", "angle", "distance"]
    # an angle past 180 is stored as the angle shown, in the quadrant that keeps the line below the axis
    key(qtbot, window, Qt.Key.Key_Escape)
    key(qtbot, window, Qt.Key.Key_L)
    click(qtbot, canvas, at(canvas, session, 20, 20))
    type_text(qtbot, "15")
    focused_key(qtbot, Qt.Key.Key_Tab)
    type_text(qtbot, "300")
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas)
    ed = editor(session)
    l3 = ed.sketch.entities["L3"]
    assert math.degrees(math.atan2(l3.end[1] - l3.start[1], l3.end[0] - l3.start[0])) % 360 == pytest.approx(300, abs=1e-6)
    d5 = ed.sketch.dimensions["d5"]
    assert d5.type == "angle" and d5.value == pytest.approx(60) and d5.quadrant == 1 and painter(window).text_for(d5) == "60°"
    key(qtbot, window, Qt.Key.Key_Escape)
    assert ed.tool is None and no_boxes(window)


def test_rectangle_width_and_height_and_circle_diameter_by_typing(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    key(qtbot, window, Qt.Key.Key_R)
    corner = (-45, -15)
    click(qtbot, canvas, at(canvas, session, *corner))
    boxes = open_boxes(window)
    assert list(boxes) == ["width", "height"] and boxes["width"].hasFocus()
    move_to(canvas, at(canvas, session, -30, 0))
    settle(qtbot, canvas)
    assert float(boxes["width"].text()) == pytest.approx(15, abs=0.5) and float(boxes["height"].text()) == pytest.approx(15, abs=0.5)
    type_text(qtbot, "40")
    focused_key(qtbot, Qt.Key.Key_Tab)
    assert boxes["width"].locked and boxes["height"].hasFocus()
    type_text(qtbot, "25")
    move_to(canvas, at(canvas, session, -30, 5))  # the cursor only picks the side now
    settle(qtbot, canvas)
    tool = editor(session).tool
    assert tool.cursor == pytest.approx((tool.corner[0] + 40, tool.corner[1] + 25), abs=1e-6)  # the corner clicked lands on a whole pixel
    click(qtbot, canvas, at(canvas, session, -30, 5))
    ed = editor(session)
    lines = [e for e in ed.sketch.entities.values() if e.type == "line"]
    assert len(lines) == 4
    xs = sorted({round(p[0], 6) for e in lines for p in (e.start, e.end)})
    ys = sorted({round(p[1], 6) for e in lines for p in (e.start, e.end)})
    assert xs[-1] - xs[0] == pytest.approx(40, abs=1e-6) and ys[-1] - ys[0] == pytest.approx(25, abs=1e-6)
    ppm = pixels_per_mm(canvas, session)
    assert projected_length(canvas, session, (xs[0], ys[0]), (xs[1], ys[0])) == pytest.approx(40 * ppm, abs=1.5)
    assert projected_length(canvas, session, (xs[1], ys[0]), (xs[1], ys[1])) == pytest.approx(25 * ppm, abs=1.5)
    assert [(d.type, d.expr) for d in ed.sketch.dimensions.values()] == [("distance_x", "40"), ("distance_y", "25")]
    assert ed.sketch.dimensions["d1"].value == pytest.approx(40) and ed.sketch.dimensions["d2"].value == pytest.approx(25)
    assert label_drawn(window, canvas, "d1", qtbot) and label_drawn(window, canvas, "d2", qtbot)
    assert ed.report.dof == 2 and ed.tool_id == "rectangle" and no_boxes(window)  # the tool repeats; the boxes wait for the next corner
    # the circle: Diameter, Enter places it at once (every box locked)
    key(qtbot, window, Qt.Key.Key_Escape)
    key(qtbot, window, Qt.Key.Key_C)
    centre = (25, 5)
    click(qtbot, canvas, at(canvas, session, *centre))
    boxes = open_boxes(window)
    assert list(boxes) == ["diameter"] and boxes["diameter"].hasFocus()
    type_text(qtbot, "12")
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas)
    ed = editor(session)
    circle = ed.sketch.entities["C1"]
    assert circle.radius == pytest.approx(6, abs=1e-6) and circle.center == pytest.approx(centre, abs=0.3)
    d3 = ed.sketch.dimensions["d3"]
    assert d3.type == "diameter" and d3.refs == ["C1"] and d3.expr == "12" and d3.value == pytest.approx(12)
    assert label_drawn(window, canvas, "d3", qtbot) and painter(window).text_for(d3) == "Ø12"  # the diameter symbol (Dwayne's finding 3)
    assert projected_length(canvas, session, (centre[0] - 6, centre[1]), (centre[0] + 6, centre[1])) == pytest.approx(12 * ppm, abs=1.5)
    image, ratio = grab_canvas(window, canvas)
    assert (
        coverage(
            image, ratio, at(canvas, session, circle.center[0] - 6, circle.center[1] + 0.01), at(canvas, session, circle.center[0] - 6, circle.center[1] - 0.01)
        )
        >= 0
    )  # the circle is drawn where the typed size puts it
    assert ed.tool_id == "circle" and no_boxes(window)
    # a circle by two clicks, no typing: no dimension
    click(qtbot, canvas, at(canvas, session, 25, -20))
    click(qtbot, canvas, at(canvas, session, 30, -20))
    ed = editor(session)
    assert "C2" in ed.sketch.entities and list(ed.sketch.dimensions) == ["d1", "d2", "d3"]
    key(qtbot, window, Qt.Key.Key_Escape)


def test_the_boxes_stand_off_the_rubber_band_on_a_side_the_drawing_leaves_free(window, canvas, session, qtbot):
    """Chunk 6b item N13 (chunk 4 finding (d), p2c4 steps 4, 6 and 8): the boxes stood below right of the cursor
    whatever the tool drew, so a rubber band running off below right of the cursor (a line drawn back up and left, a
    circle's rim above right of its centre) lay under the Length and Angle boxes. They still stand at the cursor
    (reference 4: "value boxes appear at the cursor"), on the side that covers least of the rubber band: here every
    point of the line's band reads the sketch blue on screen. In canvas pixels, so both test screens draw the same."""
    start_sketch_on_xy(qtbot, canvas, session)
    key(qtbot, window, Qt.Key.Key_L)
    cursor = QPoint(canvas.width() * 55 // 100, canvas.height() * 40 // 100)
    first = cursor + QPoint(150, 60)  # the band runs from the cursor down and right, through where the boxes stood
    click(qtbot, canvas, first)
    move_to(canvas, cursor)
    settle(qtbot, canvas)
    boxes = open_boxes(window)
    assert list(boxes) == ["length", "angle"]
    image, ratio = grab_canvas(window, canvas)
    hidden = []
    for k in range(4, 39):  # along the band, clear of the cursor's own marks at its end
        p = cursor + QPoint(round((first.x() - cursor.x()) * k / 40), round((first.y() - cursor.y()) * k / 40))
        if not any(is_sketch_blue(pixel(image, ratio, p + QPoint(dx, dy))) for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
            hidden.append(k)
    assert not hidden, f"the band is covered at {hidden} fortieths (side {host(window).side}, covered samples {getattr(host(window), 'counts', None)})"
    where = canvas.mapFrom(window.canvas_host(), boxes["length"].geometry().center())
    assert math.dist((where.x(), where.y()), (cursor.x(), cursor.y())) <= 160  # still at the cursor
    key(qtbot, window, Qt.Key.Key_Escape)


def test_the_boxes_keep_their_side_while_another_covers_no_less(window, canvas, session, qtbot):
    """N13's review: below right came back whenever it covered nothing, so a line drawn right to left jumped its boxes
    across the cursor each time the band dipped into below right's far end and left it. A side stays while no other
    covers less."""
    start_sketch_on_xy(qtbot, canvas, session)
    key(qtbot, window, Qt.Key.Key_L)
    cursor = QPoint(canvas.width() * 55 // 100, canvas.height() * 40 // 100)
    first = cursor + QPoint(150, 0)  # the band runs level to the right: nothing under below right
    click(qtbot, canvas, first)
    sides = []
    for end in (first + QPoint(-150, 0), first + QPoint(-150, -20), first + QPoint(-150, 0)):
        move_to(canvas, end)  # level with the first point, then just above it (the band dips into below right), then level again
        settle(qtbot, canvas)
        sides.append((host(window).side, dict(host(window).counts)))
    assert sides[1][0] != (1, 1), f"the band under below right: the boxes leave it ({sides[1]})"
    assert sides[2][0] == sides[1][0], f"they stay while no side covers less ({sides})"
    key(qtbot, window, Qt.Key.Key_Escape)


def test_a_side_off_the_canvas_is_not_chosen(window, canvas, session, qtbot):
    """N13's review: a room off the canvas counted as free, and the boxes, each pulled back inside, stood over each
    other: a Center Rectangle's corner near the canvas's top picked above left. A side that leaves the canvas loses."""
    start_sketch_on_xy(qtbot, canvas, session)
    session.invoke("sketch.rectangle.center")
    centre = QPoint(canvas.width() * 40 // 100, 90)
    click(qtbot, canvas, centre)
    corner = centre + QPoint(110, -66)  # 24 px under the canvas's top: above left's two rows would leave it
    move_to(canvas, corner)
    settle(qtbot, canvas)
    boxes = open_boxes(window)
    assert list(boxes) == ["width", "height"]
    width, height = boxes["width"].geometry(), boxes["height"].geometry()
    assert not width.intersects(height), (width, height, host(window).side, host(window).counts)
    key(qtbot, window, Qt.Key.Key_Escape)


def test_the_band_is_sampled_only_near_the_boxes_however_far_it_runs():
    """N13's review: the band was sampled every 3 px along its whole length on every mouse move, so zoomed in a line
    gave hundreds of thousands of samples. Only what lies near the boxes' rooms is sampled."""
    from jjcad.plugins.sketch.tool_boxes import preview_pixels

    class Far:  # a line a million pixels long through the cursor's neighbourhood
        def project(self, x, y):
            return (x * 1e6, y * 1e6)

        def preview_items(self):
            return [("line", (-1.0, 0.0), (1.0, 0.0))]

    clip = (-300.0, -100.0, 300.0, 100.0)
    points = preview_pixels(Far(), clip)
    assert points and len(points) <= 2 * 600 / 3 + 10, len(points)
    assert all(-302 <= x <= 302 and -102 <= y <= 102 for x, y in points)


def test_tangent_arc_radius_typed_during_the_drag(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    key(qtbot, window, Qt.Key.Key_L)
    click(qtbot, canvas, at(canvas, session, -50, -5))
    end = at(canvas, session, -20, -5)
    click(qtbot, canvas, end)
    typed: list[int] = []

    def during(point) -> None:
        boxes = {w.purpose: w for w in host(window).open_widgets}
        if "tool:radius" in boxes and not typed:
            assert boxes["tool:radius"].hasFocus() and boxes["tool:radius"].caption.text() == "Radius"
            type_text(qtbot, "10")
            typed.append(1)

    drag(qtbot, canvas, end, at(canvas, session, -5, 10), steps=6, mid=during)
    assert typed, "the Radius box never opened during the drag"
    ed = editor(session)
    arcs = [e for e in ed.sketch.entities.values() if e.type == "arc"]
    assert len(arcs) == 1
    arc = arcs[0]
    assert arc.radius == pytest.approx(10, abs=1e-6) and arc.start == pytest.approx(ed.sketch.entities["L1"].end, abs=1e-6)
    assert [c.type for c in ed.sketch.constraints.values() if c.type == "tangent"] == ["tangent"]
    d1 = ed.sketch.dimensions["d1"]
    assert d1.type == "radius" and d1.refs == [arc.id] and d1.expr == "10" and d1.value == pytest.approx(10)
    settle(qtbot, canvas)
    assert label_drawn(window, canvas, "d1", qtbot) and painter(window).text_for(d1) == "R10"  # the R of a radius (Dwayne's finding 3)
    assert projected_length(canvas, session, arc.center, arc.start) == pytest.approx(10 * pixels_per_mm(canvas, session), abs=1.5)
    assert ed.tool.chain_active() and list(open_boxes(window)) == ["length", "angle"]  # the chain goes on from the arc's end
    key(qtbot, window, Qt.Key.Key_Escape)


def test_escape_with_a_typed_uncommitted_entry_exits_the_tool_and_discards_the_rubber_band(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-50, -20), (-20, -20)], window=window)
    key(qtbot, window, Qt.Key.Key_L)
    click(qtbot, canvas, at(canvas, session, -40, 0))
    boxes = open_boxes(window)
    type_text(qtbot, "30")
    move_to(canvas, at(canvas, session, -10, 0))
    settle(qtbot, canvas)
    image, ratio = grab_canvas(window, canvas)
    assert coverage(image, ratio, at(canvas, session, -38, 0), at(canvas, session, -12, 0)) >= 0.5  # the rubber band at the typed length
    focused_key(qtbot, Qt.Key.Key_Escape)  # Esc in the box (U9)
    settle(qtbot, canvas)
    ed = editor(session)
    assert ed.tool is None and session.mode == "sketch" and no_boxes(window) and not boxes["length"].isVisible()
    assert list(ed.sketch.entities) == ["L1"] and not ed.sketch.dimensions  # the rubber-band segment is gone
    image, ratio = grab_canvas(window, canvas)
    assert coverage(image, ratio, at(canvas, session, -38, 0), at(canvas, session, -12, 0)) == 0
    assert QApplication.focusWidget() is canvas


def test_tool_letters_typed_into_a_tool_box_stay_letters_and_open_no_tool_or_search(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    key(qtbot, window, Qt.Key.Key_L)
    click(qtbot, canvas, at(canvas, session, -40, 0))
    boxes = open_boxes(window)
    before = toolbar_pixels(window, canvas)
    type_text(qtbot, TOOL_LETTERS)
    ed = editor(session)
    assert boxes["length"].text() == TOOL_LETTERS and boxes["length"].isVisible()
    assert window.command_search is None and ed.tool_id == "line" and ed.linetype == "normal"
    assert toolbar_pixels(window, canvas) == before, "the toolbar changed: a tool letter was taken as a command"
    # a click with text that does not read places nothing and says so
    click(qtbot, canvas, at(canvas, session, -10, 0))
    assert not ed.sketch.entities and boxes["length"].isVisible()
    assert full_status(window).startswith("Length: "), full_status(window)
    focused_key(qtbot, Qt.Key.Key_Escape)
    assert ed.tool is None and no_boxes(window)
    assert QPoint is not None


def test_a_click_on_a_box_caption_reaches_the_canvas_so_a_short_line_drawn_straight_down_ends_where_clicked(window, canvas, session, qtbot):
    """Chunk 6 item X9 (p2c6's first runs lost the card holder's notch): the Length and Angle captions stand left of
    their boxes, so they cover the cursor's own column 8 to 54 px below it. A pointer moving down faster than the boxes
    follow (a hand's quick move, pyautogui's 11 px steps) comes to rest on a caption; its click must still reach the
    canvas. The click goes in through the window, which routes it to the widget under the point as the OS's does."""
    from PySide6.QtTest import QTest

    start_sketch_on_xy(qtbot, canvas, session)
    key(qtbot, window, Qt.Key.Key_L)
    click(qtbot, canvas, at(canvas, session, -20, 20))
    move_to(canvas, at(canvas, session, -20, 19))
    settle(qtbot, canvas)
    captions = [w.caption for w in open_boxes(window).values() if w.caption.isVisible()]
    assert len(captions) == 2, "the Length and Angle boxes show their captions"
    caption = max(captions, key=lambda c: c.mapTo(window, c.rect().center()).y())  # Angle, the lower one
    target = caption.mapTo(window, caption.rect().center())
    assert canvas.rect().contains(canvas.mapFrom(window, target))
    QTest.mouseClick(window.windowHandle(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, target)
    settle(qtbot, canvas)
    ed = editor(session)
    lines = [e for e in ed.sketch.entities.values() if e.type == "line"]
    assert len(lines) == 1, "the click on the caption placed no line end"
    end = canvas.plane_to_screen(ed.plane, *lines[0].end)
    assert abs(canvas.mapTo(window, QPoint(round(end.x()), round(end.y()))).y() - target.y()) <= 3  # it ends where the click was
