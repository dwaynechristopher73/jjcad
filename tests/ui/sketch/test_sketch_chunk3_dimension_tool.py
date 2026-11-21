"""Phase 2 chunk 3 item 7: the Sketch Dimension tool (D), reference 10.1,
14.12, section 4.

Real QTest input on the window, judged on pixels and the model: one line
dimensioned by the cursor zone (aligned when the cursor is off the line,
the horizontal extent when it is straight above), the preview drawn while
placing, the tool repeating until Esc or Enter with nothing typed; two
lines giving an angle whose quadrant follows the text position, two
parallel lines a distance, a point and a line the perpendicular distance;
a circle a diameter and right-click Radius before placing a radius, with
no override offered after placement; Driven before placing; the
over-constraining dimension created driven with the warning and Toggle
Driving from the context list; a line to a circle's centre by default and
Pick Tangent to its edge; the Horizontal lock."""

from __future__ import annotations

import math

import pytest
from PySide6.QtCore import QPoint, Qt

from jjcad.ui import theme
from tests.ui.sketch.conftest import (
    full_status,
    NONE,
    RIGHT,
    at,
    click,
    draw_lines,
    editor,
    grab_canvas,
    has_colour_near,
    key,
    move_to,
    settle,
    start_sketch_on_xy,
    status_label,
    typed,
)
from tests.ui.sketch.conftest import pixel
from tests.ui.sketch.test_sketch_chunk3_dimensions import is_dimension_grey, painter, text_centre, text_pixels

DIMENSION_IDS = ("sketch.dimension.radius_diameter", "sketch.dimension.driven", "sketch.dimension.center_tangent", "sketch.dimension.lock_aligned", "sketch.dimension.lock_horizontal", "sketch.dimension.lock_vertical", "sketch.dimension.diametral")


def is_preview_blue(rgb) -> bool:
    r, g, b = rgb
    tr, tg, tb = theme.SKETCH_UNDER
    return abs(r - tr) <= 40 and abs(g - tg) <= 40 and abs(b - tb) <= 30 and b > r + 40


def right_click(qtbot, canvas, window, pos: QPoint):
    qtbot.mouseClick(canvas, RIGHT, NONE, pos)
    menu = window.marking_menu
    assert menu is not None and menu.isVisible()
    return menu


def choose(qtbot, canvas, menu, command_id: str) -> None:
    row = next(i for i in menu.list_items if i.spec.id == command_id)
    qtbot.mouseClick(menu, Qt.MouseButton.LeftButton, NONE, row.rect.center())
    settle(qtbot, canvas)


def listed(menu) -> list[str]:
    return [i.spec.id for i in menu.list_items]


def test_one_line_by_cursor_zone_with_the_preview_and_the_tool_repeats_until_escape_or_enter(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-40, -10), (0, 20)], window=window)  # 50 long, 36.9 degrees
    ed = editor(session)
    assert ed.report.dof == 4
    key(qtbot, window, Qt.Key.Key_D)
    assert ed.tool_id == "dimension" and session.contexts() == ("sketch", "sketch_command")
    assert full_status(window) == "Pick a line, point, circle or arc to dimension"
    click(qtbot, canvas, at(canvas, session, -20, 5))  # the line's midpoint
    assert ed.tool.picks == ["L1"] and ed.selection == ["L1"]
    # the cursor off the line, roughly perpendicular: the aligned length, previewed in the sketch blue
    off = at(canvas, session, -29, 17)
    move_to(canvas, off)
    settle(qtbot, canvas)
    assert ed.tool.candidate is not None and ed.tool.candidate.type == "distance" and ed.tool.candidate.value == pytest.approx(50, abs=0.5)
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, off, is_preview_blue, radius=14), "no preview near the cursor"
    assert not painter(window).dimension_boxes  # nothing placed yet
    click(qtbot, canvas, off)
    ed = editor(session)
    d1 = ed.sketch.dimensions["d1"]
    assert d1.type == "distance" and d1.refs == ["L1.start", "L1.end"] and d1.value == pytest.approx(50, abs=0.5) and not d1.driven
    assert ed.report.dof == 3 and status_label(window) == "Sketch1: 3 degrees of freedom"
    assert ed.tool_id == "dimension" and ed.tool.picks == [] and ed.selection == []  # the tool stays for the next one
    image, ratio = grab_canvas(window, canvas)
    assert text_pixels(image, ratio, painter(window).dimension_boxes["d1"]) >= 20
    assert (text_centre(window, "d1") - off).manhattanLength() <= 3  # the text sits where the click was
    # the same line, the cursor straight above the midpoint: the horizontal extent
    click(qtbot, canvas, at(canvas, session, -20, 5))
    above = at(canvas, session, -20, 45)
    move_to(canvas, above)
    settle(qtbot, canvas)
    assert ed.tool.candidate.type == "distance_x"
    click(qtbot, canvas, above)
    ed = editor(session)
    d2 = ed.sketch.dimensions["d2"]
    assert d2.type == "distance_x" and d2.value == pytest.approx(40, abs=0.5) and ed.report.dof == 2
    # Esc ends the tool; D then Enter with nothing typed ends it too (section 4)
    key(qtbot, window, Qt.Key.Key_Escape)
    assert ed.tool is None and session.mode == "sketch" and len(ed.sketch.dimensions) == 2
    key(qtbot, window, Qt.Key.Key_D)
    assert ed.tool_id == "dimension"
    key(qtbot, window, Qt.Key.Key_Return)
    assert ed.tool is None and session.mode == "sketch" and len(ed.sketch.dimensions) == 2


def test_a_horizontal_line_never_offers_its_zero_vertical_extent_and_the_preview_label_has_no_fx(window, canvas, session, qtbot):
    """Dwayne's finding 2: with a horizontal line picked the side zone previewed "fx: 0"
    (the vertical extent) and the click was refused; the preview label carried "fx:"."""
    from PySide6.QtGui import QFontMetricsF

    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-50, -10), (-10, -10)], window=window)  # 40, horizontal by inference
    ed = editor(session)
    key(qtbot, window, Qt.Key.Key_D)
    click(qtbot, canvas, at(canvas, session, -30, -10))
    for where in ((-30, 10), (5, -8), (-30, -25), (5, 12)):  # above, beside, below, slanted
        move_to(canvas, at(canvas, session, *where))
        settle(qtbot, canvas)
        candidate = ed.tool.candidate
        assert candidate is not None and candidate.type in ("distance", "distance_x") and candidate.value == pytest.approx(40, abs=0.5), (where, candidate)
        # the preview label on screen is the value alone: its drawn width is that of "40", not of "fx: 40"
        box = painter(window).preview_box
        assert box is not None
        image, ratio = grab_canvas(window, canvas)
        # the glyphs inside the label's box (its edge columns left out: the lines meet the backing there)
        xs = [x for x in range(int(box.left()) + 3, int(box.right()) - 2) for y in range(int(box.top()) + 2, int(box.bottom()) - 1) if is_preview_blue(pixel(image, ratio, QPoint(x, y)))]
        assert xs, where
        drawn = max(xs) - min(xs) + 1
        from jjcad.core.sketch.dimension_display import value_text

        number = value_text(candidate.value, "mm", session.document.display_unit)  # the measured value as the label writes it (40.014 from whole-pixel clicks)
        metrics = QFontMetricsF(painter(window).font())
        plain, fx = metrics.horizontalAdvance(number), metrics.horizontalAdvance(f"fx: {number}")
        assert abs(drawn - plain) <= 6 and drawn < fx - 8, (where, drawn, plain, fx)
    click(qtbot, canvas, at(canvas, session, 5, -8))  # beside the line: placed, not refused
    ed = editor(session)
    assert list(ed.sketch.dimensions) == ["d1"] and ed.sketch.dimensions["d1"].value == pytest.approx(40, abs=0.5)
    assert "no distance" not in full_status(window)
    key(qtbot, window, Qt.Key.Key_Escape)


def test_two_lines_angle_by_text_position_parallel_lines_and_point_to_line(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-40, -20), (0, -20)], window=window)  # L1 horizontal
    draw_lines(qtbot, canvas, session, [(-40, -20), (-20, 10)], window=window)  # L2 from L1's start, 56.3 degrees
    draw_lines(qtbot, canvas, session, [(-40, 30), (0, 30)], window=window)  # L3 parallel to L1, 50 above
    ed = editor(session)
    key(qtbot, window, Qt.Key.Key_D)
    click(qtbot, canvas, at(canvas, session, -20, -20))
    click(qtbot, canvas, at(canvas, session, -30, -5))
    assert ed.tool.picks == ["L1", "L2"]
    inside = at(canvas, session, -18, -12)  # inside the acute angle
    move_to(canvas, inside)
    settle(qtbot, canvas)
    assert ed.tool.candidate.type == "angle" and ed.tool.candidate.value == pytest.approx(56.31, abs=0.6)
    click(qtbot, canvas, inside)
    ed = editor(session)
    acute = ed.sketch.dimensions["d1"]
    assert acute.type == "angle" and acute.value == pytest.approx(56.31, abs=0.6)
    assert painter(window).layouts["d1"].arc is not None
    image, ratio = grab_canvas(window, canvas)
    (cx, cy), radius, a0, a1 = painter(window).layouts["d1"].arc
    mid = (a0 + a1) / 2
    assert has_colour_near(image, ratio, QPoint(round(cx + radius * math.cos(mid)), round(cy + radius * math.sin(mid))), lambda c: min(c) >= 105 and max(c) - min(c) <= 25, radius=2)
    # the same two lines with the text on the other side of L2: the obtuse angle
    click(qtbot, canvas, at(canvas, session, -10, -20))
    click(qtbot, canvas, at(canvas, session, -30, -5))
    outside = at(canvas, session, -48, -8)
    move_to(canvas, outside)
    settle(qtbot, canvas)
    assert ed.tool.candidate.type == "angle" and ed.tool.candidate.value == pytest.approx(123.69, abs=0.6)
    click(qtbot, canvas, outside)
    ed = editor(session)
    assert ed.sketch.dimensions["d2"].value == pytest.approx(123.69, abs=0.6) and ed.sketch.dimensions["d2"].quadrant != acute.quadrant
    # two parallel lines: the distance between them
    click(qtbot, canvas, at(canvas, session, -20, -20))
    click(qtbot, canvas, at(canvas, session, -20, 30))
    place = at(canvas, session, 10, 5)
    move_to(canvas, place)
    settle(qtbot, canvas)
    assert ed.tool.candidate.type == "distance" and ed.tool.candidate.value == pytest.approx(50, abs=0.5)
    click(qtbot, canvas, place)
    ed = editor(session)
    assert ed.sketch.dimensions["d3"].refs == ["L1", "L3"] and ed.sketch.dimensions["d3"].value == pytest.approx(50, abs=0.5)
    # a point and a line: the perpendicular distance
    click(qtbot, canvas, at(canvas, session, 0, 30))  # L3's end
    assert ed.tool.picks == ["L3.end"]
    click(qtbot, canvas, at(canvas, session, -30, -5))  # L2
    place = at(canvas, session, -5, 20)
    move_to(canvas, place)
    settle(qtbot, canvas)
    assert ed.tool.candidate.type == "distance" and ed.tool.candidate.refs == ["L3.end", "L2"]
    click(qtbot, canvas, place)
    ed = editor(session)
    d4 = ed.sketch.dimensions["d4"]
    expected = abs((0 + 40) * 30 - (30 + 20) * 20) / math.hypot(20, 30)  # point (0, 30) to the line through (-40, -20) and (-20, 10)
    assert d4.refs == ["L3.end", "L2"] and d4.value == pytest.approx(expected, abs=0.6)
    key(qtbot, window, Qt.Key.Key_Escape)


def test_circle_diameter_right_click_radius_before_placing_only_and_driven(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    key(qtbot, window, Qt.Key.Key_C)
    click(qtbot, canvas, at(canvas, session, 30, 0))
    click(qtbot, canvas, at(canvas, session, 40, 0))
    key(qtbot, window, Qt.Key.Key_Escape)
    ed = editor(session)
    key(qtbot, window, Qt.Key.Key_D)
    click(qtbot, canvas, at(canvas, session, 40, 0))  # the circle's edge
    assert ed.tool.picks == ["C1"]
    place = at(canvas, session, 45, 15)
    move_to(canvas, place)
    settle(qtbot, canvas)
    assert ed.tool.candidate.type == "diameter" and ed.tool.candidate.value == pytest.approx(20, abs=0.6)
    # right-click before the placement click: Radius/Diameter and Driven/Driving are offered, the locks are not
    menu = right_click(qtbot, canvas, window, place)
    ids = listed(menu)
    assert "sketch.dimension.radius_diameter" in ids and "sketch.dimension.driven" in ids
    assert not any(i.startswith("sketch.dimension.lock_") for i in ids) and "sketch.dimension.diametral" not in ids
    assert next(i for i in menu.list_items if i.spec.id == "sketch.dimension.radius_diameter").label == "Radius"
    choose(qtbot, canvas, menu, "sketch.dimension.radius_diameter")
    assert ed.tool.candidate.type == "radius" and ed.tool.candidate.value == pytest.approx(10, abs=0.3)
    click(qtbot, canvas, place)
    ed = editor(session)
    d1 = ed.sketch.dimensions["d1"]
    assert d1.type == "radius" and d1.value == pytest.approx(10, abs=0.3) and not d1.driven
    shown = painter(window).text_for(d1)  # the R of a radius (finding 3), then the value the two clicks gave, a pixel either way
    assert shown.startswith("R") and float(shown[1:]) == pytest.approx(10, abs=0.3), shown
    # after placement no override is offered (14.12)
    menu = right_click(qtbot, canvas, window, at(canvas, session, 60, 40))
    assert not any(i in listed(menu) for i in DIMENSION_IDS), listed(menu)
    assert (menu.items["w"].label, menu.items["e"].label) == ("Cancel", "OK")
    menu.close_menu()
    # Driven before placing: a second dimension on the circle is created driven, in parentheses
    click(qtbot, canvas, at(canvas, session, 20, 0))
    place2 = at(canvas, session, 15, -15)
    move_to(canvas, place2)
    settle(qtbot, canvas)
    menu = right_click(qtbot, canvas, window, place2)
    assert next(i for i in menu.list_items if i.spec.id == "sketch.dimension.driven").label == "Driven"
    choose(qtbot, canvas, menu, "sketch.dimension.driven")
    assert ed.tool.driven is True and ed.tool.candidate.driven is True
    click(qtbot, canvas, place2)
    ed = editor(session)
    d2 = ed.sketch.dimensions["d2"]
    text = painter(window).text_for(d2)
    drawn = 2 * ed.sketch.entities["C1"].radius  # the clicks landed on whole pixels: 20.03 here, 20.23 on the runner's smaller canvas
    assert d2.driven is True and d2.type == "diameter" and text.startswith("(Ø") and text.endswith(")") and float(text[2:-1]) == pytest.approx(drawn, abs=0.001), (text, drawn)  # the diameter symbol (finding 3)
    assert "would over-constrain" not in full_status(window)  # chosen driven, not downgraded
    image, ratio = grab_canvas(window, canvas)
    assert text_pixels(image, ratio, painter(window).dimension_boxes["d2"]) >= 20
    key(qtbot, window, Qt.Key.Key_Escape)


# Fusion's own words (item E9; Autodesk support, "Over-constrained sketch warning in Fusion"; Confirm rows U118, U119)
OVER_CONSTRAINED_TITLE = "Over-constrained sketch"
OVER_CONSTRAINED_TEXT = "This dimension would over-constrain the sketch. Create a Driven dimension instead?"


def _screen(rect):
    """The screen's own pixels in ``rect`` (global): the box's frame, its title drawn by Windows, and its body."""
    from PySide6.QtGui import QGuiApplication

    return QGuiApplication.primaryScreen().grabWindow(0, rect.x(), rect.y(), rect.width(), rect.height()).toImage()


def _changed(before, after) -> float:
    """The share of pixels that differ by more than 24 in a channel, over the larger of the two pictures."""
    from PySide6.QtGui import QColor

    width, height = max(before.width(), after.width()), max(before.height(), after.height())
    found = 0
    for y in range(0, height, 2):
        for x in range(0, width, 2):
            inside = x < min(before.width(), after.width()) and y < min(before.height(), after.height())
            a, b = (QColor(before.pixel(x, y)), QColor(after.pixel(x, y))) if inside else (None, None)
            found += not inside or max(abs(a.red() - b.red()), abs(a.green() - b.green()), abs(a.blue() - b.blue())) > 24
    return found / max(1, ((width + 1) // 2) * ((height + 1) // 2))


def _click_in_over_constrained(qtbot, button_text: str, seen: list, shots: list | None = None) -> None:
    """Schedule a real click on the named button of the over-constraint dialog once it is up; with ``shots``, the box
    as the screen shows it (its frame's place and pixels) is kept first."""
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication, QMessageBox

    def answer(box) -> None:
        if shots is not None:  # the frame's place, the title bar's height and the screen's pixels
            shots.append((box.frameGeometry(), box.geometry().top() - box.frameGeometry().top(), _screen(box.frameGeometry())))
        seen.append((box.windowTitle(), box.text(), [b.text() for b in box.buttons()]))
        target = next(b for b in box.buttons() if b.text() == button_text)
        qtbot.mouseClick(target, Qt.MouseButton.LeftButton)

    def attempt(tries: int = 0) -> None:
        box = QApplication.activeModalWidget()
        if not isinstance(box, QMessageBox) or box.objectName() != "over_constrained":
            if tries < 200:
                QTimer.singleShot(25, lambda: attempt(tries + 1))
            return
        QTimer.singleShot(400 if shots is not None else 0, lambda: answer(box))  # drawn on the screen first

    QTimer.singleShot(0, attempt)


def _fusion_box_on_screen(window, qtbot, place):
    """A box carrying Fusion's title and question, the dialog's icon and buttons, shown where the dialog stood: what the
    screen should show if the dialog speaks Fusion's words."""
    from PySide6.QtWidgets import QMessageBox

    box = QMessageBox(window)
    box.setIcon(QMessageBox.Icon.Warning)
    box.setWindowTitle(OVER_CONSTRAINED_TITLE)
    box.setText(OVER_CONSTRAINED_TEXT)
    create = box.addButton("Create driven", QMessageBox.ButtonRole.AcceptRole)
    box.addButton("Cancel", QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(create)
    box.show()
    qtbot.waitExposed(box)
    box.move(place.topLeft())
    box.activateWindow()
    qtbot.wait(400)
    shot = _screen(box.frameGeometry())
    box.close()
    box.deleteLater()
    return shot


@pytest.mark.real_dialog  # this test clicks the real over-constraint dialog (the fixture clears the auto-answer first)
def test_over_constraining_dimension_is_created_driven_with_the_warning_and_toggle_driving_from_the_list(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-40, -10), (0, -10)], window=window)  # horizontal by inference
    typed(session, "sketch.constraint.fix", {"refs": ["L1.start", "L1.end"]})  # both ends, one step
    ed = editor(session)
    settle(qtbot, canvas)
    assert ed.report.dof == 0
    key(qtbot, window, Qt.Key.Key_D)
    click(qtbot, canvas, at(canvas, session, -20, -10))
    place = at(canvas, session, -20, 5)
    move_to(canvas, place)
    settle(qtbot, canvas)
    seen: list = []
    shots: list = []
    _click_in_over_constrained(qtbot, "Create driven", seen, shots)  # a real click on the button inside the open dialog
    click(qtbot, canvas, place)
    settle(qtbot, canvas)
    ed = editor(session)
    d1 = ed.sketch.dimensions["d1"]
    assert d1.driven is True and d1.value == pytest.approx(40, abs=0.5)
    # Dwayne's finding 1: the warning is a modal dialog (reference 9.3), not a status-bar message he missed three times;
    # item E9: its title and question are Fusion's, on the screen's pixels against a box drawn with Fusion's words
    place, bar, drawn = shots[0]
    fusion = _fusion_box_on_screen(window, qtbot, place)
    title = _changed(drawn.copy(0, 0, drawn.width(), bar), fusion.copy(0, 0, fusion.width(), bar))  # Windows draws the title
    body = _changed(drawn.copy(0, bar, drawn.width(), drawn.height() - bar), fusion.copy(0, bar, fusion.width(), fusion.height() - bar))
    print(f"\nthe over-constraint question at {place.getRect()}: {title:.4f} of its title bar ({bar} px) and {body:.4f} of its body differ from Fusion's words")
    assert title < 0.005, f"the title on the screen is not Fusion's: {title:.4f} of the title bar differs"
    assert body < 0.01, f"the question on the screen is not Fusion's words: {body:.4f} of the box differs"
    assert seen == [(OVER_CONSTRAINED_TITLE, OVER_CONSTRAINED_TEXT, ["Create driven", "Cancel"])], seen
    assert "over-constrain" not in full_status(window)
    assert painter(window).text_for(d1).startswith("(") and painter(window).text_for(d1).endswith(")")
    assert ed.tool_id == "dimension"
    # the same placement again, Cancel this time: nothing is created and the tool stays
    seen.clear()
    _click_in_over_constrained(qtbot, "Cancel", seen)
    click(qtbot, canvas, at(canvas, session, -20, -10))
    place2 = at(canvas, session, -20, 12)
    move_to(canvas, place2)
    settle(qtbot, canvas)
    click(qtbot, canvas, place2)
    settle(qtbot, canvas)
    assert len(seen) == 1 and list(ed.sketch.dimensions) == ["d1"] and ed.tool_id == "dimension" and ed.tool.picks == []
    assert session.undo.labels()[0][-1] == "Add d1 (Sketch1)"  # nothing pushed for the cancelled one
    key(qtbot, window, Qt.Key.Key_Escape)
    assert ed.tool is None
    # remove one Fix, select the dimension's text and Toggle Driving from the context list
    fixes = [c.id for c in ed.sketch.constraints.values() if c.type == "fix"]
    typed(session, "edit.delete", {"items": [fixes[1]]})
    settle(qtbot, canvas)
    centre = text_centre(window, "d1")
    click(qtbot, canvas, centre)
    assert ed.selection == ["d1"]
    menu = right_click(qtbot, canvas, window, centre)
    assert "sketch.toggle_driven" in listed(menu)
    assert next(i for i in menu.list_items if i.spec.id == "sketch.toggle_driven").label == "Toggle Driving"
    choose(qtbot, canvas, menu, "sketch.toggle_driven")
    ed = editor(session)
    assert ed.sketch.dimensions["d1"].driven is False and ed.report.dof == 0
    assert not painter(window).text_for(ed.sketch.dimensions["d1"]).startswith("(")
    menu = right_click(qtbot, canvas, window, text_centre(window, "d1"))
    assert next(i for i in menu.list_items if i.spec.id == "sketch.toggle_driven").label == "Toggle Driven"
    menu.close_menu()


def test_toggle_driving_refused_from_the_list_says_why_and_the_dimension_stays_driven(window, canvas, session, qtbot):
    """Item E5c's review, major 2: Toggle Driving chosen from the right-click list on a dimension the sketch already
    sets is refused; its words stay on the status bar until the next command (decision 60), though the typed
    operation's way back puts the sketch's earlier words back, and the dimension stays driven with no undo step."""
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-40, -10), (0, -10)], window=window)  # horizontal by inference
    typed(session, "sketch.constraint.fix", {"refs": ["L1.start", "L1.end"]})  # both ends, one step
    ed = editor(session)
    settle(qtbot, canvas)
    key(qtbot, window, Qt.Key.Key_D)
    click(qtbot, canvas, at(canvas, session, -20, -10))
    place = at(canvas, session, -20, 5)
    move_to(canvas, place)
    settle(qtbot, canvas)
    click(qtbot, canvas, place)  # over-constraining: the fixture's answer is Create driven
    settle(qtbot, canvas)
    key(qtbot, window, Qt.Key.Key_Escape)
    ed = editor(session)
    assert ed.sketch.dimensions["d1"].driven is True and ed.tool is None
    depth = session.undo.depth
    centre = text_centre(window, "d1")
    click(qtbot, canvas, centre)
    assert ed.selection == ["d1"]
    menu = right_click(qtbot, canvas, window, centre)
    assert next(i for i in menu.list_items if i.spec.id == "sketch.toggle_driven").label == "Toggle Driving"
    choose(qtbot, canvas, menu, "sketch.toggle_driven")
    settle(qtbot, canvas)
    ed = editor(session)
    assert ed.sketch.dimensions["d1"].driven is True and session.undo.depth == depth
    assert full_status(window).startswith("d1 cannot be made driving: that measure is already set"), full_status(window)


def test_line_to_circle_centre_by_default_pick_tangent_to_the_edge_and_the_horizontal_lock(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-40, -20), (0, -20)], window=window)  # L1 horizontal
    key(qtbot, window, Qt.Key.Key_C)
    click(qtbot, canvas, at(canvas, session, 20, 10))
    click(qtbot, canvas, at(canvas, session, 26, 10))
    key(qtbot, window, Qt.Key.Key_Escape)
    draw_lines(qtbot, canvas, session, [(10, -40), (40, -20)], window=window)  # L2 slanted
    ed = editor(session)
    key(qtbot, window, Qt.Key.Key_D)
    click(qtbot, canvas, at(canvas, session, -20, -20))
    click(qtbot, canvas, at(canvas, session, 26, 10))  # the circle's edge
    place = at(canvas, session, 40, -5)
    move_to(canvas, place)
    settle(qtbot, canvas)
    assert ed.tool.candidate.refs == ["C1.center", "L1"] and ed.tool.candidate.value == pytest.approx(30, abs=0.6)  # to the centre by default
    menu = right_click(qtbot, canvas, window, place)
    assert next(i for i in menu.list_items if i.spec.id == "sketch.dimension.center_tangent").label == "Pick Circle/Arc Tangent"
    choose(qtbot, canvas, menu, "sketch.dimension.center_tangent")
    assert ed.tool.candidate.refs == ["L1", "C1"] and ed.tool.candidate.value == pytest.approx(24, abs=0.7)
    click(qtbot, canvas, place)
    ed = editor(session)
    d1 = ed.sketch.dimensions["d1"]
    assert d1.refs == ["L1", "C1"] and d1.value == pytest.approx(24, abs=0.7)
    assert painter(window).layouts["d1"].marks  # the X at the tangent point
    # the Horizontal lock on the slanted line: the horizontal extent whatever the cursor zone
    click(qtbot, canvas, at(canvas, session, 25, -30))
    assert ed.tool.picks == ["L2"]
    perpendicular = at(canvas, session, 17, -18)  # off the line: the aligned zone
    move_to(canvas, perpendicular)
    settle(qtbot, canvas)
    assert ed.tool.candidate.type == "distance"
    menu = right_click(qtbot, canvas, window, perpendicular)
    assert {"sketch.dimension.lock_aligned", "sketch.dimension.lock_horizontal", "sketch.dimension.lock_vertical"} <= set(listed(menu))
    choose(qtbot, canvas, menu, "sketch.dimension.lock_horizontal")
    assert ed.tool.candidate.type == "distance_x" and ed.tool.candidate.value == pytest.approx(30, abs=0.6)
    click(qtbot, canvas, perpendicular)
    ed = editor(session)
    assert ed.sketch.dimensions["d2"].type == "distance_x" and ed.sketch.dimensions["d2"].value == pytest.approx(30, abs=0.6)
    assert ed.tool.lock is None  # the lock does not carry over to the next dimension
    key(qtbot, window, Qt.Key.Key_Escape)
