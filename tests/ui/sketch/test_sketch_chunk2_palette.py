"""Phase 2 chunk 2: the Sketch Palette (reference 2.1, plan 1.1 palette
row, U6 defaults, answer 9) on real input: the dock shows in a sketch with
the U6 defaults and hides on Finish; each check box is clicked for real and
judged on pixels (badges, hollow dots, the fill, construction geometry and
the grid vanish and return); the Linetype selector sets the linetype of new
geometry and converts the selection; Look At turns the camera back to the
plane; Auto look at sketch writes the preference; the grid spacing follows
the zoom. ``qtbot``/``QTest`` input only; verdicts from screen grabs."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from jjcad.plugins.sketch import controller as ctl
from tests.ui.sketch.conftest import (
    MIDDLE,
    SHIFT,
    at,
    click,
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
from tests.ui.sketch.test_sketch_chunk2_badges import badge_centre, is_badge_grey
from tests.ui.sketch.test_sketch_chunk2_profiles import brightness, circle_coverage, draw_rectangle, fill_median

RECT = ((-55, -20), (-5, 20))
U6_DEFAULTS = {"auto_look_at_sketch": True, "grid": True, "snap_grid": False, "show_profile": True, "show_points": True, "show_dimensions": True, "show_constraints": True, "show_construction": True}


def palette(window):
    return window.region("sketch_palette")


def tick(qtbot, window, canvas, option_id: str) -> None:
    """A real click on the box's indicator."""
    box = palette(window).box(option_id)
    assert box.isVisible()
    qtbot.mouseClick(box, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(8, box.height() // 2))
    move_to(canvas, at(canvas, session_of(canvas), 60, 35))
    settle(qtbot, canvas)


def session_of(canvas):
    return canvas.session


def wheel(canvas, notches: int) -> None:
    centre = QPoint(canvas.width() // 2, canvas.height() // 2)
    event = QWheelEvent(centre, canvas.mapToGlobal(centre), QPoint(), QPoint(0, 120 * notches), Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False)
    QApplication.sendEvent(canvas, event)


def test_palette_shows_in_a_sketch_with_the_u6_defaults_and_hides_on_finish(window, canvas, session, qtbot):
    assert not window.dock_visible("sketch_palette")
    start_sketch_on_xy(qtbot, canvas, session)
    qtbot.waitUntil(lambda: window.dock_visible("sketch_palette"))
    pal = palette(window)
    assert pal.isVisible() and pal.linetype.currentData() == "normal" and pal.look_at.isVisible()
    assert {k: pal.box(k).isChecked() for k in U6_DEFAULTS} == U6_DEFAULTS
    assert [b.text() for b in pal.boxes.values()] == ["Auto look at sketch", "Edit dimension when created", "Sketch Grid", "Snap to grid", "Show Profile", "Show Points", "Show Dimensions", "Show Constraints", "Show Construction Geometries"]
    assert "Feature Options" in pal.feature_options.text()
    key(qtbot, window, Qt.Key.Key_L)
    settle(qtbot, canvas)
    assert pal.feature_options.text() == "Line has no other types" and not pal.feature_types.isVisible()  # chunk 4 item 8: Line has no sub-types
    key(qtbot, window, Qt.Key.Key_Escape)
    session.invoke("sketch.finish")
    settle(qtbot, canvas)
    qtbot.waitUntil(lambda: not window.dock_visible("sketch_palette"))


def test_a_palette_closed_with_its_x_stays_closed_until_the_view_menu_and_finish_says_nothing_about_it(window, canvas, session, qtbot):
    """Session 4d Fix D (``p2c4``, Dwayne's decision of 2026-10-22; departure
    36): a tool starting or ending reopened a palette closed with its X; the
    View menu had no entry for it; Finish Sketch showed "Sketch Palette
    hidden. Show it again from the View menu." though the palette hid
    itself. The automatic show on entering a sketch and hide on Finish stay."""
    from PySide6.QtCore import QRect
    from PySide6.QtGui import QGuiApplication

    from tests.ui.sketch.conftest import full_status
    from tests.ui.sketch.test_sketch_chunk4_command_line import grab, lit
    from tests.ui.test_menu_ticks import MIN_TICK_PIXELS, _click_entry, menu_rows_on_screen

    entry = "action:view.sketch_palette"
    start_sketch_on_xy(qtbot, canvas, session)
    qtbot.waitUntil(lambda: window.dock_visible("sketch_palette"))
    pal = palette(window)
    where = QRect(pal.mapTo(window, QPoint(0, 0)), pal.size())
    screen = window.screen() or QGuiApplication.primaryScreen()
    on_screen = lambda: screen.grabWindow(window.winId(), where.x(), where.y(), where.width(), where.height()).toImage()  # noqa: E731
    shown = on_screen()
    assert lit(shown) > 50  # the palette's rows on screen
    qtbot.mouseClick(window.docks["sketch_palette"].titleBarWidget().close_button, Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    assert not window.dock_visible("sketch_palette") and on_screen() != shown
    # a tool starting and ending leaves it closed
    key(qtbot, window, Qt.Key.Key_L)
    settle(qtbot, canvas)
    assert editor(session).tool_id == "line"
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    assert editor(session).tool is None and not window.dock_visible("sketch_palette") and not pal.isVisible()
    assert on_screen() != shown
    # the View menu's Sketch Palette entry: no tick, a click brings it back, then the tick
    button = window.region("app_bar").button("view.layout_menu")
    assert menu_rows_on_screen(qtbot, button, "view_sketch_palette_off")[entry] == 0
    _click_entry(qtbot, button, "view.sketch_palette")
    settle(qtbot, canvas)
    assert window.dock_visible("sketch_palette") and pal.isVisible() and lit(grab(window, pal)) > 50
    assert menu_rows_on_screen(qtbot, button, "view_sketch_palette_on")[entry] >= MIN_TICK_PIXELS
    # Finish Sketch hides it and says nothing about it
    qtbot.mouseClick(window.region("toolbar").finish_button, Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    assert session.mode != "sketch" and not window.dock_visible("sketch_palette")
    assert "Sketch Palette" not in full_status(window), full_status(window)


def test_show_boxes_act_on_the_screen_and_are_saved_with_the_sketch(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    qtbot.waitUntil(lambda: window.dock_visible("sketch_palette"))
    image, ratio = grab_canvas(window, canvas)
    empty = fill_median(image, ratio, canvas, session, -45, -15, -15, 15)
    draw_rectangle(qtbot, window, canvas, session, *RECT)  # the fill
    draw_lines(qtbot, canvas, session, [(-45, 30), (-25, 30)], window=window)  # a horizontal line with free ends (dots)
    ed = editor(session)
    row = window.region("toolbar").panel_row("sketch")
    qtbot.mouseClick(row.button("sketch.constraint.horizontal_vertical"), Qt.MouseButton.LeftButton)
    click(qtbot, canvas, at(canvas, session, -35, 30))  # a badge (already horizontal by inference: the tool refuses as redundant)
    key(qtbot, window, Qt.Key.Key_Escape)
    ed = editor(session)
    kid = next(c.id for c in ed.sketch.constraints.values() if c.type == "horizontal" and c.refs == ["L5"])
    key(qtbot, window, Qt.Key.Key_C)  # a construction circle
    click(qtbot, canvas, at(canvas, session, 30, 25))
    click(qtbot, canvas, at(canvas, session, 38, 25))
    key(qtbot, window, Qt.Key.Key_Escape)
    click(qtbot, canvas, at(canvas, session, 38, 25))
    key(qtbot, window, Qt.Key.Key_X)
    move_to(canvas, at(canvas, session, 60, 35))
    settle(qtbot, canvas)
    ed = editor(session)
    assert ed.sketch.entities["C1"].linetype == "construction"
    image, ratio = grab_canvas(window, canvas)
    badge = badge_centre(window, kid)
    dot = at(canvas, session, -45, 30) + QPoint(0, -4)
    assert has_colour_near(image, ratio, badge, is_badge_grey, radius=7)
    assert has_colour_near(image, ratio, dot, is_sketch_blue, 1)
    assert fill_median(image, ratio, canvas, session, -45, -15, -15, 15) >= empty + 10
    assert circle_coverage(image, ratio, canvas, session, (30, 25), 8, 1) >= 0.3
    # each box off: the thing vanishes; on again: it returns
    for option, gone, back in (
        ("show_constraints", lambda img, r: not has_colour_near(img, r, badge, is_badge_grey, radius=7), lambda img, r: has_colour_near(img, r, badge, is_badge_grey, radius=7)),
        ("show_points", lambda img, r: not has_colour_near(img, r, dot, is_sketch_blue, 1), lambda img, r: has_colour_near(img, r, dot, is_sketch_blue, 1)),
        ("show_profile", lambda img, r: abs(fill_median(img, r, canvas, session, -45, -15, -15, 15) - empty) <= 3, lambda img, r: fill_median(img, r, canvas, session, -45, -15, -15, 15) >= empty + 10),
        ("show_construction", lambda img, r: circle_coverage(img, r, canvas, session, (30, 25), 8, 1) == 0, lambda img, r: circle_coverage(img, r, canvas, session, (30, 25), 8, 1) >= 0.3),
    ):
        tick(qtbot, window, canvas, option)
        assert ed.option(option) is False and ed.feature.params["options"][option] is False, option
        image, ratio = grab_canvas(window, canvas)
        assert gone(image, ratio), option
        tick(qtbot, window, canvas, option)
        assert ed.option(option) is True
        image, ratio = grab_canvas(window, canvas)
        assert back(image, ratio), option
    # hidden construction geometry is not picked either
    tick(qtbot, window, canvas, "show_construction")
    click(qtbot, canvas, at(canvas, session, 38, 25))
    assert editor(session).selection == []
    tick(qtbot, window, canvas, "show_construction")
    click(qtbot, canvas, at(canvas, session, 38, 25))
    assert editor(session).selection == ["C1"]
    key(qtbot, window, Qt.Key.Key_Escape)
    # Snap to grid and Show Dimensions are saved though nothing shows yet
    tick(qtbot, window, canvas, "snap_grid")
    tick(qtbot, window, canvas, "show_dimensions")
    assert ed.feature.params["options"]["snap_grid"] is True and ed.feature.params["options"]["show_dimensions"] is False and session.dirty


def test_linetype_selector_sets_new_geometry_and_converts_the_selection(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    qtbot.waitUntil(lambda: window.dock_visible("sketch_palette"))
    pal = palette(window)
    draw_lines(qtbot, canvas, session, [(-50, -10), (-20, -10)], window=window)
    pal.linetype.setFocus()
    QTest.keyClick(pal.linetype, Qt.Key.Key_Down)  # Construction
    QTest.keyClick(pal.linetype, Qt.Key.Key_Down)  # Centerline
    QApplication.processEvents()
    ed = editor(session)
    assert pal.linetype.currentData() == "centerline" and ed.linetype == "centerline"
    draw_lines(qtbot, canvas, session, [(-50, 10), (-20, 10)], window=window)
    move_to(canvas, at(canvas, session, 60, 35))
    settle(qtbot, canvas)
    ed = editor(session)
    assert ed.sketch.entities["L2"].linetype == "centerline" and ed.sketch.entities["L1"].linetype == "normal"
    image, ratio = grab_canvas(window, canvas)
    solid = sum(1 for i in range(1, 24) if is_sketch_blue(pixel(image, ratio, at(canvas, session, -50 + 30 * i / 24, -10)))) / 23
    dashed = sum(1 for i in range(1, 24) if is_sketch_blue(pixel(image, ratio, at(canvas, session, -50 + 30 * i / 24, 10)))) / 23
    assert solid >= 0.9 and 0.1 <= dashed <= 0.85, (solid, dashed)
    # select the solid line and choose Construction: it converts, in one undo step
    click(qtbot, canvas, at(canvas, session, -35, -10))
    assert editor(session).selection == ["L1"]
    QTest.keyClick(pal.linetype, Qt.Key.Key_Up)  # Construction
    QApplication.processEvents()
    move_to(canvas, at(canvas, session, 60, 35))
    settle(qtbot, canvas)
    ed = editor(session)
    assert ed.sketch.entities["L1"].linetype == "construction" and ed.linetype == "construction"
    image, ratio = grab_canvas(window, canvas)
    converted = sum(1 for i in range(1, 24) if is_sketch_blue(pixel(image, ratio, at(canvas, session, -50 + 30 * i / 24, -10)))) / 23
    assert converted <= 0.85
    key(qtbot, window, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    settle(qtbot, canvas)
    assert editor(session).sketch.entities["L1"].linetype == "normal"


def test_look_at_turns_the_camera_back_and_auto_look_at_is_a_preference(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    qtbot.waitUntil(lambda: window.dock_visible("sketch_palette"))
    pal = palette(window)
    centre = QPoint(canvas.width() // 2, canvas.height() // 2)
    drag(qtbot, canvas, centre, centre + QPoint(60, 40), steps=4, button=MIDDLE, modifiers=SHIFT)
    assert canvas.scene.camera_direction() != pytest.approx((0, 0, -1), abs=1e-3)
    qtbot.mouseClick(pal.look_at, Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    assert canvas.scene.camera_direction() == pytest.approx((0, 0, -1), abs=1e-6)
    assert session.preferences.get("auto_look_at_sketch") is True
    tick(qtbot, window, canvas, "auto_look_at_sketch")
    assert session.preferences.get("auto_look_at_sketch") is False and not pal.box("auto_look_at_sketch").isChecked()
    tick(qtbot, window, canvas, "auto_look_at_sketch")
    assert session.preferences.get("auto_look_at_sketch") is True


def test_grid_spacing_follows_the_zoom(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    controller = ctl.controller(session)
    before = controller.grid_spacing
    assert before in ctl.GRID_STEPS and controller.pixels_per_mm() * before >= ctl.GRID_MIN_PIXELS
    for _ in range(6):
        wheel(canvas, 1)
        settle(qtbot, canvas)
    after = controller.grid_spacing
    assert after < before and controller.pixels_per_mm() * after >= ctl.GRID_MIN_PIXELS
    settle(qtbot, canvas, frames=3)  # the regrid happens as a frame is painted; the next frames draw it
    image, ratio = grab_canvas(window, canvas)
    line = at(canvas, session, -after, after / 2)  # a vertical line of the finer grid, between horizontal ones (the empty left side)
    between = at(canvas, session, -after / 2, after / 2)
    assert not is_background(pixel(image, ratio, line)) and brightness(pixel(image, ratio, line)) < 80, pixel(image, ratio, line)
    assert is_background(pixel(image, ratio, between)), pixel(image, ratio, between)
    for _ in range(6):
        wheel(canvas, -1)
        settle(qtbot, canvas)
    assert controller.grid_spacing == before
    settle(qtbot, canvas, frames=3)
    # Sketch Grid off hides the lines, on draws them again at the adaptive step
    line = at(canvas, session, -before, before / 2)
    image, ratio = grab_canvas(window, canvas)
    assert not is_background(pixel(image, ratio, line))
    tick(qtbot, window, canvas, "grid")
    assert controller.grid_spacing == 0 and not canvas.scene.grid_shown and editor(session).feature.params["options"]["grid"] is False
    image, ratio = grab_canvas(window, canvas)
    assert is_background(pixel(image, ratio, line)), pixel(image, ratio, line)
    tick(qtbot, window, canvas, "grid")
    assert controller.grid_spacing == before and canvas.scene.grid_shown
    image, ratio = grab_canvas(window, canvas)
    assert not is_background(pixel(image, ratio, line))
