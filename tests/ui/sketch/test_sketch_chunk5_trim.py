"""Phase 2 chunk 5 item 3 on the real window: Trim (T), Extend and Break
(reference 6.2 to 6.4, 14.15; decisions 6 to 10 of 2026-10-24; departure 39,
the trim highlight in the theme's conflict red). QTest presses, moves,
releases and key clicks on the canvas and the Modify panel's buttons
(scrolled into view by real clicks on the row's scroll bar on a small
screen), never the real pointer; the verdicts from screen grabs. The
outcomes in detail are ``tests/unit/sketch/test_modify_tools.py``'s."""

from __future__ import annotations

import math

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from jjcad.ui import theme
from tests.ui.sketch.conftest import (
    LEFT,
    at,
    click,
    drag,
    editor,
    grab_canvas,
    has_colour_near,
    is_background,
    is_sketch_blue,
    key,
    move_to,
    settle,
    start_sketch_on_xy,
)


def is_trim_red(rgb) -> bool:
    r, g, b = rgb
    want = theme.SKETCH_TRIM_HIGHLIGHT
    return r >= want[0] - 60 and r > g + 70 and r > b + 70


def is_marker_cyan(rgb) -> bool:
    r, g, b = rgb
    return g >= 150 and b >= 160 and r < g - 60


def modify_button(window, command_id: str):
    """The Modify panel's button, scrolled into view first by real clicks on the row's scroll bar when the
    Sketch tab's row overflows a small screen (as ``constraint_button`` does; run 152)."""
    row = window.region("toolbar").panel_row("sketch")
    button = row.button(command_id)
    assert button is not None, f"{command_id} is not on the Sketch tab"
    bar = row.scroll.horizontalScrollBar()
    viewport = row.scroll.viewport()
    for _ in range(40):
        left = button.mapTo(viewport, QPoint(0, 0)).x()
        if 0 <= left and left + button.width() <= viewport.width():
            break
        step = QPoint(bar.width() - 3, bar.height() // 2) if left + button.width() > viewport.width() else QPoint(3, bar.height() // 2)
        QTest.mouseClick(bar, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, step)
        QApplication.instance().processEvents()
    return button


def add_lines(ed, lines) -> None:
    for a, b in lines:
        ed.sketch.add_line(a, b)
    ed.commit("Test geometry")


def blue_or_red(rgb) -> bool:
    return is_sketch_blue(rgb) or is_trim_red(rgb)


def test_trim_highlights_the_hovered_piece_a_click_removes_it_and_the_tool_stays(window, canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, canvas, session)
    add_lines(ed, [((-40, 2.5), (40, 2.5)), ((0, -17.5), (0, 22.5)), ((20, -17.5), (20, 22.5))])
    settle(qtbot, canvas, 3)
    key(qtbot, window, Qt.Key.Key_T)
    assert ed.tool_id == "trim"
    move_to(canvas, at(canvas, session, 10, 2.5))  # the piece of the long line between the two crossings
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, at(canvas, session, 7.5, 2.5), is_trim_red, 1)
    assert has_colour_near(image, ratio, at(canvas, session, 12.5, 2.5), is_trim_red, 1)
    assert not has_colour_near(image, ratio, at(canvas, session, -20, 2.5), is_trim_red, 2)  # only that piece
    assert has_colour_near(image, ratio, at(canvas, session, -20, 2.5), is_sketch_blue, 2)
    click(qtbot, canvas, at(canvas, session, 10, 2.5))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    for x in (5, 10, 15):  # gone there
        assert not has_colour_near(image, ratio, at(canvas, session, x, 2.5), blue_or_red, 1), x
    for x in (-20, -7.5, 30):  # kept elsewhere
        assert has_colour_near(image, ratio, at(canvas, session, x, 2.5), is_sketch_blue, 2), x
    assert ed.tool_id == "trim"  # Trim stays active (U20)
    key(qtbot, window, Qt.Key.Key_Escape)
    assert ed.tool is None


@pytest.mark.parametrize("way", ["counter-clockwise", "clockwise"])
def test_trim_highlights_and_removes_the_hovered_piece_of_an_arc_drawn_either_way_round(window, canvas, session, qtbot, way):
    """X12 (decision 174, S148): an arc turning right (a negative sweep, as the tangent-arc tools keep it) is cut where
    it is drawn, as its counter-clockwise twin is; before, Trim read its other side and refused it."""
    ed = start_sketch_on_xy(qtbot, canvas, session)
    centre, r = (0.0, -7.5), 20.0
    a0, a1 = math.radians(30), math.radians(150)
    ed.sketch.add_arc(centre, r, a1, a0) if way == "clockwise" else ed.sketch.add_arc(centre, r, a0, a1)
    add_lines(ed, [((0, -17.5), (0, 22.5))])  # crossing the arc's top at (0, 12.5)
    settle(qtbot, canvas, 3)

    def on_arc(degrees: float) -> tuple[float, float]:
        return (centre[0] + r * math.cos(math.radians(degrees)), centre[1] + r * math.sin(math.radians(degrees)))

    key(qtbot, window, Qt.Key.Key_T)
    move_to(canvas, at(canvas, session, *on_arc(120)))  # the arc's left-hand piece
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    for degrees in (105, 135):
        assert has_colour_near(image, ratio, at(canvas, session, *on_arc(degrees)), is_trim_red, 1), degrees
    for degrees in (45, 75):  # only that piece
        assert not has_colour_near(image, ratio, at(canvas, session, *on_arc(degrees)), is_trim_red, 2), degrees
    click(qtbot, canvas, at(canvas, session, *on_arc(120)))
    move_to(canvas, at(canvas, session, -35, 25))  # off every curve
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    for degrees in (105, 135):  # gone there
        assert not has_colour_near(image, ratio, at(canvas, session, *on_arc(degrees)), blue_or_red, 1), degrees
    for degrees in (45, 75):  # kept, still turning the way it was drawn
        assert has_colour_near(image, ratio, at(canvas, session, *on_arc(degrees)), is_sketch_blue, 2), degrees
    (arc,) = [e for e in ed.sketch.entities.values() if e.type == "arc"]
    assert (arc.sweep < 0) == (way == "clockwise")


def test_a_press_drag_stroke_across_two_crossing_lines_removes_both_pieces(window, canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, canvas, session)
    add_lines(ed, [((-40, 2.5), (40, 2.5)), ((-40, 22.5), (40, 22.5)), ((0, -12.5), (0, 32.5))])
    settle(qtbot, canvas, 3)
    key(qtbot, window, Qt.Key.Key_T)
    drag(qtbot, canvas, at(canvas, session, 22.5, -5), at(canvas, session, 22.5, 30), steps=6)
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    for y in (2.5, 22.5):
        assert not has_colour_near(image, ratio, at(canvas, session, 30, y), blue_or_red, 1), y  # both right-hand pieces gone
        assert has_colour_near(image, ratio, at(canvas, session, -20, y), is_sketch_blue, 2), y  # the left ones kept
    assert ed.tool_id == "trim"


def test_extend_previews_the_extension_and_a_click_reaches_the_crossing(window, canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, canvas, session)
    add_lines(ed, [((-40, 2.5), (-10, 2.5)), ((20, -17.5), (20, 22.5))])
    settle(qtbot, canvas, 3)
    qtbot.mouseClick(modify_button(window, "sketch.extend"), LEFT)
    QApplication.instance().processEvents()
    assert ed.tool_id == "extend"
    move_to(canvas, at(canvas, session, -14, 2.5))  # near the short line's right-hand end
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    for x in (-2.5, 5, 12.5):  # the extension previews up to the crossing
        assert has_colour_near(image, ratio, at(canvas, session, x, 2.5), is_trim_red, 1), x
    assert not has_colour_near(image, ratio, at(canvas, session, 27.5, 2.5), blue_or_red, 1)  # and stops there
    click(qtbot, canvas, at(canvas, session, -14, 2.5))
    move_to(canvas, at(canvas, session, -30, 30))  # off every curve: no preview
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    for x in (-2.5, 5, 12.5):  # the line now reaches it
        assert has_colour_near(image, ratio, at(canvas, session, x, 2.5), is_sketch_blue, 2), x
    assert ed.sketch.entities["L1"].end == (20.0, 2.5) or math.dist(ed.sketch.entities["L1"].end, (20, 2.5)) < 1e-6
    assert ed.tool_id == "extend"


def test_a_trimmed_end_shows_the_coincident_badge_where_a_user_made_one_shows_it(window, canvas, session, qtbot):
    """Decision 10 of 2026-10-24 (U42, U46): the join Trim leaves at the cut end is an ordinary point-on-curve
    coincident, so its badge's pixels sit where a user-made one's sit for the same shape (reference 9.2)."""
    from tests.ui.sketch.test_sketch_chunk2_badges import badge_centre, is_badge_grey

    ed = start_sketch_on_xy(qtbot, canvas, session)
    add_lines(ed, [((-40, 2.5), (-5, 2.5)), ((-30, -7.5), (-10, 12.5)),  # L1 crossing the slanted L2 at (-20, 2.5)
                   ((5, 2.5), (20, 2.5)), ((10, -7.5), (30, 12.5))])  # L3 ending on the slanted L4 at (20, 2.5)
    user = ed.sketch.add_constraint("coincident", ["L3.end", "L4"]).id  # the user's point-on-curve coincident
    ed.commit("Test coincident")
    move_to(canvas, at(canvas, session, -30, 30))
    settle(qtbot, canvas, 3)
    offset = badge_centre(window, user) - at(canvas, session, 20, 2.5)  # where the user's badge sits from its point
    where = at(canvas, session, -20, 2.5) + offset  # the same place from the cut end to be
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, badge_centre(window, user), is_badge_grey, radius=7)
    assert not has_colour_near(image, ratio, where, is_badge_grey, radius=7)  # nothing there before the trim
    key(qtbot, window, Qt.Key.Key_T)
    click(qtbot, canvas, at(canvas, session, -12.5, 2.5))  # L1's piece right of L2
    move_to(canvas, at(canvas, session, -30, 30))  # off every curve: no highlight
    settle(qtbot, canvas, 3)
    assert ed.sketch.entities["L1"].end == (-20.0, 2.5) or math.dist(ed.sketch.entities["L1"].end, (-20, 2.5)) < 1e-6
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, where, is_badge_grey, radius=7), "no coincident badge at the trimmed end"
    assert has_colour_near(image, ratio, badge_centre(window, user), is_badge_grey, radius=7)


def test_break_on_a_crossed_circle_shows_the_split_points_and_gives_two_arcs(window, canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_circle((2.5, 2.5), 15)
    ed.sketch.add_line((-27.5, 2.5), (32.5, 2.5))
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    qtbot.mouseClick(modify_button(window, "sketch.break"), LEFT)
    QApplication.instance().processEvents()
    assert ed.tool_id == "break"
    top = at(canvas, session, 2.5, 17.5)
    move_to(canvas, top)
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    for x in (-12.5, 17.5):  # the split points, where the line crosses it
        assert has_colour_near(image, ratio, at(canvas, session, x, 2.5) + QPoint(0, -4), is_marker_cyan, 4), x
    click(qtbot, canvas, top)
    move_to(canvas, at(canvas, session, -30, 30))
    settle(qtbot, canvas, 3)
    assert sorted(e.type for e in ed.sketch.entities.values()) == ["arc", "arc", "line"]
    image, ratio = grab_canvas(window, canvas)
    for angle in (45, 135, 225, 315):  # the whole circle is still drawn
        a = math.radians(angle)
        p = at(canvas, session, 2.5 + 15 * math.cos(a), 2.5 + 15 * math.sin(a))
        assert has_colour_near(image, ratio, p, is_sketch_blue, 2), angle
