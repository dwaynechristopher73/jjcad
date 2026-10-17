"""Phase 2 chunk 2: sketch selection on real input, judged on screen.

Hover highlight, click, Ctrl toggles, Shift adds, a click on empty canvas
clears, Esc clears and never leaves the sketch, enclosing and crossing box
selection with the rubber band, a point picked before its curve, the two
Phase 1 carry-overs (a right click inside a sketch picks sketch items only;
entering a sketch clears the 3D selection and body elements are neither
hovered nor picked while it is open), the status bar's selection label for
sketch items, and Finish Sketch clearing the sketch selection. Every action
is a ``qtbot``/``QTest`` press, move, release or key on the real window
(the real pointer is never moved); verdicts come from screen grabs.
"""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QLabel

from jjcad.ui import theme
from tests.ui.sketch.conftest import (
    CTRL,
    RIGHT,
    SHIFT,
    at,
    click,
    coverage,
    drag,
    draw_lines,
    editor,
    grab_canvas,
    has_colour_near,
    is_background,
    is_sketch_blue,
    key,
    move_to,
    pixel,
    settle,
    start_sketch_on_xy,
)

ZIGZAG = [(-50, -10), (-30, 8), (-10, -12), (10, 6)]
RECT = ((20, -15), (50, 5))  # a 2-Point Rectangle clear of the zigzag


def is_accent(rgb) -> bool:
    # the accent (47, 143, 216) against the sketch blue (120, 170, 230): the red channel tells them apart
    r, g, b = rgb
    return r < 90 and b > 170 and b > r + 100


def is_hover(rgb) -> bool:
    # the hover colour (110, 190, 255) against the sketch blue (120, 170, 230): brighter in blue and green
    r, g, b = rgb
    return b >= 240 and g >= 180 and b > r + 100


def selection_label(window) -> str:
    label = window.findChild(QLabel, "status:selection")
    return label.text() if label is not None and label.isVisible() else ""


def line_colour(window, canvas, session, a, b, predicate) -> float:
    image, ratio = grab_canvas(window, canvas)
    return coverage(image, ratio, at(canvas, session, *a), at(canvas, session, *b), predicate)


def draw_zigzag_and_rectangle(qtbot, canvas, session, window) -> None:
    draw_lines(qtbot, canvas, session, ZIGZAG, window=window)
    key(qtbot, window, Qt.Key.Key_R)
    drag(qtbot, canvas, at(canvas, session, *RECT[0]), at(canvas, session, *RECT[1]))
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    assert list(editor(session).sketch.entities) == ["L1", "L2", "L3", "L4", "L5", "L6", "L7"]


def test_hover_highlights_the_line_under_the_cursor_and_leaves_it_on_moving_away(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, ZIGZAG, window=window)
    mid = ((ZIGZAG[1][0] + ZIGZAG[2][0]) / 2, (ZIGZAG[1][1] + ZIGZAG[2][1]) / 2)
    assert line_colour(window, canvas, session, ZIGZAG[1], ZIGZAG[2], is_hover) < 0.3
    move_to(canvas, at(canvas, session, *mid))
    settle(qtbot, canvas)
    assert editor(session).hover == "L2"
    assert line_colour(window, canvas, session, ZIGZAG[1], ZIGZAG[2], is_hover) >= 0.7
    assert line_colour(window, canvas, session, ZIGZAG[0], ZIGZAG[1], is_sketch_blue) >= 0.7  # the others unchanged
    move_to(canvas, at(canvas, session, 60, 40))
    settle(qtbot, canvas)
    assert editor(session).hover is None
    assert line_colour(window, canvas, session, ZIGZAG[1], ZIGZAG[2], is_sketch_blue) >= 0.7


def test_click_ctrl_shift_empty_click_and_escape(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, ZIGZAG, window=window)
    ed = editor(session)
    mids = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(ZIGZAG, ZIGZAG[1:])]
    click(qtbot, canvas, at(canvas, session, *mids[0]))
    assert ed.selection == ["L1"] and selection_label(window) == "1 line selected"
    assert line_colour(window, canvas, session, ZIGZAG[0], ZIGZAG[1], is_accent) >= 0.7
    click(qtbot, canvas, at(canvas, session, *mids[1]), modifiers=CTRL)
    assert ed.selection == ["L1", "L2"] and selection_label(window) == "2 lines selected"
    assert line_colour(window, canvas, session, ZIGZAG[1], ZIGZAG[2], is_accent) >= 0.7
    click(qtbot, canvas, at(canvas, session, *mids[0]), modifiers=CTRL)  # Ctrl toggles off
    assert ed.selection == ["L2"]
    assert line_colour(window, canvas, session, ZIGZAG[0], ZIGZAG[1], is_sketch_blue) >= 0.7
    click(qtbot, canvas, at(canvas, session, *mids[0]), modifiers=SHIFT)  # Shift adds
    assert ed.selection == ["L2", "L1"]
    click(qtbot, canvas, at(canvas, session, *mids[1]), modifiers=SHIFT)  # Shift never removes
    assert ed.selection == ["L2", "L1"]
    click(qtbot, canvas, at(canvas, session, *mids[2]))  # a plain click replaces
    assert ed.selection == ["L3"]
    click(qtbot, canvas, at(canvas, session, 60, 40))  # empty canvas clears
    assert ed.selection == [] and selection_label(window) == ""
    click(qtbot, canvas, at(canvas, session, *mids[2]))
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    assert ed.selection == [] and session.mode == "sketch"
    toolbar = window.region("toolbar")
    assert toolbar.tabs.tabText(0) == "Sketch" and toolbar.finish_button is not None  # Esc never leaves the sketch
    assert line_colour(window, canvas, session, ZIGZAG[2], ZIGZAG[3], is_sketch_blue) >= 0.7


def test_enclosing_and_crossing_boxes_select_by_the_phase_1_rule(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_zigzag_and_rectangle(qtbot, canvas, session, window)
    ed = editor(session)
    # a box over the left half of the rectangle and the end of the last zigzag line
    top_left = at(canvas, session, 5, 10)
    bottom_right = at(canvas, session, 35, -20)
    seen = []
    drag(qtbot, canvas, bottom_right, top_left, steps=5, mid=lambda p: seen.append((canvas.band_visible(), canvas.band_crossing())))
    assert seen and all(visible for visible, _c in seen[1:]) and seen[-1][1] is True  # the dashed crossing band showed
    assert not canvas.band_visible()
    # right to left crosses: the rectangle's bottom, left and top sides, and the zigzag line it touches
    assert set(ed.selection) == {"L3", "L4", "L6", "L7"}, ed.selection
    image, ratio = grab_canvas(window, canvas)
    assert coverage(image, ratio, at(canvas, session, 20, -15), at(canvas, session, 20, 5), is_accent) >= 0.7  # left side selected
    assert coverage(image, ratio, at(canvas, session, 50, -15), at(canvas, session, 50, 5), is_sketch_blue) >= 0.7  # right side not
    assert coverage(image, ratio, at(canvas, session, *ZIGZAG[2]), at(canvas, session, *ZIGZAG[3]), is_accent) >= 0.6
    key(qtbot, window, Qt.Key.Key_Escape)
    seen.clear()
    drag(qtbot, canvas, top_left, bottom_right, steps=5, mid=lambda p: seen.append((canvas.band_visible(), canvas.band_crossing())))
    assert seen[-1] == (True, False)  # the solid enclosing band
    # left to right encloses: only the rectangle's left side lies fully inside
    assert ed.selection == ["L7"], ed.selection
    image, ratio = grab_canvas(window, canvas)
    assert coverage(image, ratio, at(canvas, session, 20, -15), at(canvas, session, 20, 5), is_accent) >= 0.7
    assert coverage(image, ratio, at(canvas, session, 20, -15), at(canvas, session, 50, -15), is_sketch_blue) >= 0.7  # bottom side not
    # Ctrl with a box toggles each: the same enclosing box again removes L7, a crossing box with Ctrl adds the rest
    drag(qtbot, canvas, top_left, bottom_right, steps=3, modifiers=CTRL)
    assert ed.selection == []
    drag(qtbot, canvas, bottom_right, top_left, steps=3, modifiers=CTRL)
    assert set(ed.selection) == {"L3", "L4", "L6", "L7"}


def test_a_point_is_picked_before_its_curve_and_shows_as_a_marked_dot(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, ZIGZAG, window=window)
    ed = editor(session)
    end = at(canvas, session, *ZIGZAG[0])
    move_to(canvas, end)
    settle(qtbot, canvas)
    assert ed.hover == "L1.start"
    click(qtbot, canvas, end)
    assert ed.selection == ["L1.start"] and selection_label(window) == "1 point selected"
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, end, is_accent, radius=5)  # the marked dot in the accent
    assert coverage(image, ratio, at(canvas, session, *ZIGZAG[0]), at(canvas, session, *ZIGZAG[1]), is_sketch_blue) >= 0.7  # the line itself not
    key(qtbot, window, Qt.Key.Key_Delete)
    assert window.statusBar().currentMessage().startswith("A line's end or a circle's centre cannot be deleted")
    assert list(ed.sketch.entities) == ["L1", "L2", "L3"]


def test_right_click_inside_a_sketch_picks_sketch_items_only(window, canvas, session, qtbot):
    """Carry-over A: a right click selects the sketch line under it (pre-select
    then right-click, section 8) and never a body element, so "1 edge selected"
    cannot appear inside a sketch."""
    start_sketch_on_xy(qtbot, canvas, session, zoom=1.0)
    draw_lines(qtbot, canvas, session, [(-40, 0), (-40, 25)], window=window)  # a line clear of the box
    ed = editor(session)
    mid = at(canvas, session, -40, 12.5)
    qtbot.mouseClick(canvas, RIGHT, Qt.KeyboardModifier.NoModifier, mid)
    settle(qtbot, canvas)
    menu = window.marking_menu
    assert menu is not None and menu.isVisible()
    assert ed.selection == ["L1"] and session.selection == [] and selection_label(window) == "1 line selected"
    assert menu.list_items and menu.list_items[0].spec.id == "edit.delete" and menu.list_items[0].enabled
    menu.close_menu()
    settle(qtbot, canvas)
    # a right click on the body's top edge inside the sketch: the marking menu opens, nothing 3D is selected
    edge = canvas.project_to_screen(20, 20, 10).toPoint()  # the top face's far edge (box 40 x 20 x 10)
    qtbot.mouseClick(canvas, RIGHT, Qt.KeyboardModifier.NoModifier, edge)
    settle(qtbot, canvas)
    assert window.marking_menu.isVisible()
    assert session.selection == [] and "edge" not in selection_label(window)
    window.marking_menu.close_menu()


def test_entering_a_sketch_clears_the_3d_selection_and_bodies_are_not_hovered(window, canvas, session, qtbot):
    """Carry-over B: the 3D selection made before Create Sketch is gone inside
    the sketch (Confirm row), and body faces neither highlight on hover nor
    pick (plan 1.2 departure until Phase 4's Project tool)."""
    session.run("view.top")
    settle(qtbot, canvas)
    top = canvas.project_to_screen(20, 10, 10).toPoint()
    click(qtbot, canvas, top)
    assert session.selection == ["F:Box1:top"]
    image, ratio = grab_canvas(window, canvas)
    before = pixel(image, ratio, top)
    assert before[2] > before[0] + 60  # the face is highlighted blue
    start_sketch_on_xy(qtbot, canvas, session, zoom=1.0)
    assert session.selection == [] and selection_label(window) == ""
    image, ratio = grab_canvas(window, canvas)
    after = pixel(image, ratio, top)
    assert not (after[2] > after[0] + 60), after  # the highlight is gone
    # hovering the face inside the sketch highlights nothing and names nothing
    move_to(canvas, top + QPoint(5, 5))
    settle(qtbot, canvas)
    image, ratio = grab_canvas(window, canvas)
    hovered = pixel(image, ratio, top + QPoint(5, 5))
    assert not (hovered[2] > hovered[0] + 60), hovered  # the body colour, not the hover highlight
    assert canvas.hovered is None and window.statusBar().currentMessage() == ""
    click(qtbot, canvas, top)
    assert session.selection == [] and editor(session).selection == []


def test_finish_sketch_clears_the_sketch_selection_and_its_label(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, ZIGZAG, window=window)
    ed = editor(session)
    mid = ((ZIGZAG[0][0] + ZIGZAG[1][0]) / 2, (ZIGZAG[0][1] + ZIGZAG[1][1]) / 2)
    click(qtbot, canvas, at(canvas, session, *mid))
    assert ed.selection == ["L1"] and selection_label(window) == "1 line selected"
    toolbar = window.region("toolbar")
    qtbot.mouseClick(toolbar.finish_button, Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    assert session.mode == "" and ed.selection == [] and selection_label(window) == ""
    # the finished sketch is drawn without a selection colour
    session.run("view.top")
    settle(qtbot, canvas)
    image, ratio = grab_canvas(window, canvas)
    a = canvas.project_to_screen(*ZIGZAG[0], 0).toPoint()
    b = canvas.project_to_screen(*ZIGZAG[1], 0).toPoint()
    assert coverage(image, ratio, a, b, is_accent) < 0.2
    # the 3D selection label is back in use after the sketch: a face pick names it
    top = canvas.project_to_screen(20, 10, 10).toPoint()
    click(qtbot, canvas, top)
    assert session.selection == ["F:Box1:top"] and selection_label(window) == "1 face selected"
