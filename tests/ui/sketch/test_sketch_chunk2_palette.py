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


def test_the_palette_minimizes_to_its_title_bar_and_comes_back_by_a_click_reset_layout_or_the_view_menu(window, canvas, session, qtbot):
    """Session 4e step 0(c), departure 36 as changed (Dwayne's review,
    2026-10-22; follow Fusion: its Sketch Palette is minimized rather than
    closed, and comes back by expanding it or with Reset to Default Layout).
    The title bar has a minimize control in place of the close X; minimized,
    only the title bar shows, and it stays so while a tool starts and ends;
    a click on the title bar expands it; View > Reset layout restores it
    expanded; the View menu's Sketch Palette entry (the backup) restores it,
    ticked only while the palette is open; Finish Sketch hides it and says
    nothing about it."""
    from PySide6.QtCore import QRect
    from PySide6.QtGui import QGuiApplication

    from tests.ui.sketch.conftest import full_status
    from tests.ui.sketch.test_sketch_chunk4_command_line import grab, lit
    from tests.ui.test_menu_ticks import MIN_TICK_PIXELS, _click_entry, menu_rows_on_screen

    entry = "action:view.sketch_palette"
    start_sketch_on_xy(qtbot, canvas, session)
    qtbot.waitUntil(lambda: window.dock_visible("sketch_palette"))
    pal = palette(window)
    dock = window.docks["sketch_palette"]
    title = dock.titleBarWidget()
    assert title.close_button is None and title.minimize_button is not None and title.minimize_button.isVisible()
    rows = QRect(pal.mapTo(window, QPoint(0, 0)), pal.size())  # where the open palette's rows are drawn
    width, open_height = dock.width(), dock.height()
    screen = window.screen() or QGuiApplication.primaryScreen()
    rows_lit = lambda: lit(screen.grabWindow(window.winId(), rows.x(), rows.y(), rows.width(), rows.height()).toImage())  # noqa: E731
    open_lit = rows_lit()
    assert open_lit > 200, open_lit  # the palette's rows on screen

    def minimized() -> bool:
        """Only the title bar, across the whole column: drawn with its label, and the rows gone from the screen."""
        return dock.height() == title.height() and title.width() == width and lit(grab(window, title)) > 20 and rows_lit() < open_lit // 4

    def opened() -> bool:
        return dock.height() > title.height() + 100 and lit(grab(window, dock.widget())) > 200

    qtbot.mouseClick(title.minimize_button, Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    assert window.dock_minimized("sketch_palette") and minimized(), (lit(grab(window, title)), rows_lit(), open_lit)
    # a tool starting and ending leaves it minimized
    key(qtbot, window, Qt.Key.Key_L)
    settle(qtbot, canvas)
    assert editor(session).tool_id == "line"
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    assert editor(session).tool is None and minimized()
    # a click on the title bar (its label, not the control) expands it, to the height it had
    qtbot.mouseClick(title, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(title.label.geometry().center()))
    settle(qtbot, canvas)
    assert not window.dock_minimized("sketch_palette") and opened() and abs(dock.height() - open_height) <= 2, (dock.height(), open_height)
    # minimized again, View > Reset layout restores it expanded
    button = window.region("app_bar").button("view.layout_menu")
    qtbot.mouseClick(title.minimize_button, Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    assert minimized()
    _click_entry(qtbot, button, "view.reset_layout")
    settle(qtbot, canvas)
    assert not window.dock_minimized("sketch_palette") and opened()
    # minimized again, the View menu's Sketch Palette entry (no tick while minimized) restores it, then its tick
    qtbot.mouseClick(title.minimize_button, Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    assert minimized()
    assert menu_rows_on_screen(qtbot, button, "view_sketch_palette_minimized")[entry] == 0
    _click_entry(qtbot, button, "view.sketch_palette")
    settle(qtbot, canvas)
    assert not window.dock_minimized("sketch_palette") and opened()
    assert menu_rows_on_screen(qtbot, button, "view_sketch_palette_open")[entry] >= MIN_TICK_PIXELS
    # Finish Sketch hides it and says nothing about it
    qtbot.mouseClick(window.region("toolbar").finish_button, Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    assert session.mode != "sketch" and not window.dock_visible("sketch_palette")
    assert "Sketch Palette" not in full_status(window), full_status(window)


def test_a_finished_sketch_shows_its_free_points_by_its_own_show_points(window, canvas, session, qtbot):
    """Session 4f fix 3 (the session 4e review's `step_16_finished`): Fusion
    keeps a finished sketch's unshared points in the design, and the
    sketch's own palette Show Points hides them there too (an Autodesk
    community manager's answer on the dots an inserted DXF leaves: the
    setting is per sketch, turned off in the palette). A free end's ring
    after Finish Sketch follows that option, read off the screen."""
    from PySide6.QtWidgets import QMenu

    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-40, -10), (-10, -10)], window=window)
    tick(qtbot, window, canvas, "show_points")  # off
    assert editor(session).sketch.options["show_points"] is False

    def finish_and_look() -> bool:
        """Finish Sketch from its button, look down on the plane; whether a ring is drawn above the free end."""
        qtbot.mouseClick(window.region("toolbar").finish_button, Qt.MouseButton.LeftButton)
        settle(qtbot, canvas)
        assert session.mode != "sketch"
        session.run("view.top")
        canvas.scene.zoom(0.5)
        settle(qtbot, canvas)
        plane = session.document.sketches["Sketch1"].plane
        p = canvas.plane_to_screen(plane, -40, -10)
        free = QPoint(round(p.x()), round(p.y()))
        assert canvas.rect().contains(free)
        image, ratio = grab_canvas(window, canvas)
        assert has_colour_near(image, ratio, free + QPoint(8, 0), is_sketch_blue, 1)  # the line itself is drawn there
        return has_colour_near(image, ratio, free + QPoint(0, -6), is_sketch_blue, 1)  # above a horizontal line's free end: only its ring (a 13 px sprite, its stroke 6 px up; S118)

    assert not finish_and_look(), "a free end's ring is drawn though the sketch's Show Points is off"
    # edit it again from the Browser, Show Points on: after Finish the ring is drawn
    browser = window.region("browser")
    row = browser.tree.visualItemRect(browser.sketch_item("Sketch1"))
    browser.tree.customContextMenuRequested.emit(row.center())
    menu = browser.context_menu
    assert isinstance(menu, QMenu)
    qtbot.waitUntil(lambda: menu.isVisible(), timeout=2000)
    qtbot.mouseClick(menu, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, menu.actionGeometry(menu.actions()[0]).center())  # Edit Sketch
    settle(qtbot, canvas)
    assert session.mode == "sketch"
    qtbot.waitUntil(lambda: window.dock_visible("sketch_palette"))
    tick(qtbot, window, canvas, "show_points")  # on
    assert editor(session).sketch.options["show_points"] is True
    assert finish_and_look(), "no ring at the free end of the finished sketch with Show Points on"


def test_a_minimized_palette_stays_minimized_after_a_restart_and_reset_layout_expands_it(window, canvas, session, qtbot, qapp, tmp_path):
    """Session 4f fix 5 (Dwayne's decision of 2026-10-22: departure 37
    dropped): a minimized Sketch Palette is remembered across restarts, as
    JJ CAD remembers its other panels, in the layout file; View > Reset
    layout expands it. The restart is a new window opened from the layout
    file the first one wrote on closing (as ``test_layout.py`` does), with
    real clicks on the minimize control and the View menu, judged on the
    screen."""
    from tests.ui.conftest import discard_changes, require_scene
    from tests.ui.sketch.test_sketch_chunk4_command_line import grab, lit
    from tests.ui.test_layout import _launch
    from tests.ui.test_menu_ticks import _click_entry
    from jjcad.ui.layout_store import read_layout

    path = tmp_path / "layout.json"
    window.enable_layout_persistence(path)
    start_sketch_on_xy(qtbot, canvas, session)
    qtbot.waitUntil(lambda: window.dock_visible("sketch_palette"))
    title = window.docks["sketch_palette"].titleBarWidget()
    qtbot.mouseClick(title.minimize_button, Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    assert window.dock_minimized("sketch_palette")
    qtbot.mouseClick(window.region("toolbar").finish_button, Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    discard_changes(window)
    assert window.close()
    assert read_layout(path)["minimized_docks"] == ["sketch_palette"]

    second = _launch(qtbot, qapp, session, path)
    assert second.layout_notes == [] and second.dock_minimized("sketch_palette")
    canvas2 = require_scene(second)
    qtbot.waitUntil(lambda: canvas2.scene.size() != (0, 0))
    start_sketch_on_xy(qtbot, canvas2, session)
    qtbot.waitUntil(lambda: second.dock_visible("sketch_palette"))
    settle(qtbot, canvas2)
    dock2 = second.docks["sketch_palette"]
    title2 = dock2.titleBarWidget()
    column = second.docks["command_dialogs"].width()
    # minimized on screen: only its title bar, across the column, drawn
    assert dock2.height() == title2.height() and title2.width() == column, (dock2.height(), title2.height(), title2.width(), column)
    assert lit(grab(second, title2)) > 20
    # View > Reset layout expands it: its rows drawn
    _click_entry(qtbot, second.region("app_bar").button("view.layout_menu"), "view.reset_layout")
    settle(qtbot, canvas2)
    assert not second.dock_minimized("sketch_palette") and dock2.height() > title2.height() + 100
    assert lit(grab(second, dock2.widget())) > 200
    discard_changes(second)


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
    dot = at(canvas, session, -45, 30) + QPoint(0, -6)  # the free end's ring, 6 px above the point (S118)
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


def screen_scale(canvas, session) -> float:
    """Pixels per millimetre on the sketch plane, read over a kilometre (whole pixels, so exact enough at any zoom)."""
    a, b = at(canvas, session, 0, 0), at(canvas, session, 1e6, 0)
    return (b.x() - a.x()) / 1e6


def zoom_out_below(qtbot, canvas, session, target: float) -> float:
    for _ in range(90):
        if screen_scale(canvas, session) < target:
            break
        wheel(canvas, -1)
        settle(qtbot, canvas)
    ppm = screen_scale(canvas, session)
    assert 0 < ppm < target, ppm
    settle(qtbot, canvas, frames=3)  # the regrid happens as a frame is painted; the next frames draw it
    return ppm


@pytest.mark.parametrize("target", [0.4, 0.003], ids=["a-millimetre-under-half-a-pixel", "a-metre-under-three-pixels"])
def test_the_grid_keeps_its_adaptive_step_zoomed_far_out(window, canvas, session, qtbot, target):
    """X21 (reference 2.2: the grid's spacing adapts to the zoom): zoomed out until a millimetre is under half a
    pixel, as an inch DXF of 1.3 m opened for editing is (p2c6 step 19), and on until a metre is under three, the grid
    keeps the step of the 1-2-5 series that zoom calls for: nothing drawn inside its first cell left of the origin, a
    line one step left of it. Before: the controller read one millimetre's projection in whole pixels, 0 there, and
    fell back to the 10 mm default, 60 lines a side drawn 2 to 3 px apart, a dense patch round the origin; and the
    series stopped at 1000 mm, so far enough out its lines bunched again (X21's review, the blocker)."""
    start_sketch_on_xy(qtbot, canvas, session)
    ppm = zoom_out_below(qtbot, canvas, session, target)
    series = sorted(m * 10.0**e for e in range(-1, 9) for m in (1, 2, 5))
    step = next(s for s in series if s * ppm >= ctl.GRID_MIN_PIXELS)
    image, ratio = grab_canvas(window, canvas)
    start, end = at(canvas, session, -0.75 * step, step / 2), at(canvas, session, -0.375 * step, step / 2)
    inside = [pixel(image, ratio, QPoint(x, start.y())) for x in range(start.x(), end.x() + 1)]
    drawn = [p for p in inside if not is_background(p)]
    assert not drawn, f"grid drawn inside a {step} mm cell at {ppm:.3f} px/mm: {len(drawn)} of {len(inside)} pixels, {drawn[:4]}"
    line = at(canvas, session, -step, step / 2)
    assert not is_background(pixel(image, ratio, line)), pixel(image, ratio, line)
    assert ctl.controller(session).grid_spacing == pytest.approx(step)


def test_a_point_snap_catches_within_its_pixels_zoomed_far_out(window, canvas, session, qtbot):
    """X21's review (major 2): the snaps' reach is pixels on screen at any zoom (POINT_PIXELS 8). Zoomed out until a
    millimetre is under half a pixel, a line started about 6 px off another line's end starts on that end. Before:
    the tools read one millimetre's projection in whole pixels too (0 or 1 there, so 1 mm a pixel), and the reach
    shrank to about 3 px: the new line started some 15 mm away."""
    start_sketch_on_xy(qtbot, canvas, session)
    ppm = zoom_out_below(qtbot, canvas, session, 0.4)
    draw_lines(qtbot, canvas, session, [(-1500.0, -500.0), (-500.0, -500.0)], window=window)
    end = editor(session).sketch.entities["L1"].end
    target = at(canvas, session, *end) + QPoint(4, -4)
    key(qtbot, window, Qt.Key.Key_L)
    click(qtbot, canvas, target)
    click(qtbot, canvas, at(canvas, session, 0.0, 500.0))
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    lines = [e for e in editor(session).sketch.entities.values() if e.type == "line" and e.id != "L1"]
    assert lines, "no line was drawn"
    start = lines[-1].start
    assert abs(start[0] - end[0]) < 1e-6 and abs(start[1] - end[1]) < 1e-6, f"started {start}, not on L1's end {end} ({ppm:.3f} px/mm)"
