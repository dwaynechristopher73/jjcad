"""Phase 2 chunk 1: the sketch foundations on real input, judged on screen.

Create Sketch with the plane pick, the contextual Sketch tab, Line with its
chain endings, the tangent arc, the click slop, Rectangle, Circle, Ctrl
suppressing the snap, hollow endpoints, undo, Delete, Esc that never
leaves the sketch, the marking menu's sketch wedges, Finish Sketch with
the camera restored (or not), the sketch drawn after orbiting, an empty
sketch kept, save and reopen, Edit Sketch from the Browser and the
timeline, and Phase 1's navigation inside a sketch. Every action is a
``qtbot``/``QTest`` press, move, release or key on the real window; the
real pointer is never moved; verdicts come from screen grabs, the camera
and the solve report.
"""

from __future__ import annotations

import math

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLabel, QMenu

from jjcad.core.fileformat import load
from jjcad.core.sketch.hittest import PICK_PIXELS
from jjcad.plugins.sketch.controller import PLANE_PROMPT, controller
from jjcad.plugins.sketch.tools import CLICK_SLOP
from jjcad.ui import theme
from tests.ui.conftest import move_mouse
from tests.ui.sketch.conftest import (
    full_status,
    CTRL,
    MIDDLE,
    RIGHT,
    SHIFT,
    arc_point,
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
    status_label,
)

ZIGZAG = [(-50, -10), (-30, 8), (-10, -12), (10, 6)]  # off every axis, clear of the sample box


def _grab(window, canvas):
    return grab_canvas(window, canvas)


def _rgb(colour) -> tuple[int, int, int]:
    return (colour.red(), colour.green(), colour.blue())


def _line_drawn(window, canvas, session, a, b, threshold: float = 0.8) -> float:
    image, ratio = _grab(window, canvas)
    frac = coverage(image, ratio, at(canvas, session, *a), at(canvas, session, *b))
    return frac


def test_create_sketch_plane_pick_camera_and_sketch_tab(window, canvas, session, qtbot):
    toolbar = window.region("toolbar")
    assert toolbar.tabs.tabText(toolbar.tabs.currentIndex()) == "Solid" and toolbar.finish_button is None
    session.run("view.iso")
    before = canvas.scene.camera_direction()
    session.invoke("sketch.create")
    settle(qtbot, canvas)
    assert canvas.scene.origin_planes_shown and full_status(window) == PLANE_PROMPT
    assert session.mode == "" and controller(session).picking_plane
    # the three squares are on screen: the plane colour where the XY square sits
    px, py = canvas.scene.origin_plane_pixel("XY")
    pos = canvas.from_device(px, py).toPoint()
    image, ratio = _grab(window, canvas)
    assert not is_background(pixel(image, ratio, pos))
    click(qtbot, canvas, pos)
    assert session.mode == "sketch" and not canvas.scene.origin_planes_shown and not controller(session).picking_plane
    assert canvas.scene.camera_direction() == pytest.approx((0, 0, -1), abs=1e-6)  # looking down Z (U1, auto look at)
    assert before != pytest.approx(canvas.scene.camera_direction())
    assert [f.name for f in session.document.features][-1] == "Sketch1"
    # the Sketch tab replaced the Solid tab; Finish Sketch sits at its right end in the accent colour
    assert toolbar.tabs.count() == 1 and toolbar.tabs.tabText(0) == "Sketch"
    row = toolbar.panel_row("sketch")
    assert [b.command_id for b in row.panels[0].buttons] == ["sketch.line", "sketch.rectangle", "sketch.circle", "sketch.arc", "sketch.polygon", "sketch.ellipse", "sketch.slot", "sketch.spline", "sketch.point", "sketch.text", "sketch.mirror", "sketch.pattern.rectangular", "sketch.pattern.circular", "sketch.dimension"]  # Sketch Dimension joined Create in chunk 3, Point in chunk 4 item 8, Arc in item 9, Polygon, Ellipse and Slot in item 10, Spline in item 11, Text in item 12, Mirror in chunk 5 item 6, the patterns in item 7
    finish = toolbar.finish_button
    assert finish is not None and finish.isVisible() and finish.text() == "Finish Sketch"
    screen = window.screen()
    shot = screen.grabWindow(window.winId()).toImage()
    centre = finish.mapTo(window, finish.rect().center())
    r = shot.pixelColor(round(centre.x() * ratio), round(centre.y() * ratio))
    accent = tuple(int(theme.ACCENT[i:i + 2], 16) for i in (1, 3, 5))
    assert abs(r.blue() - accent[2]) < 60 and r.blue() > r.red() + 60, (r.red(), r.green(), r.blue())
    line_button = row.button("sketch.line")
    origin = line_button.mapTo(window, QPoint(0, 0))
    drawn = sum(
        1 for x in range(0, line_button.width(), 2) for y in range(0, line_button.height(), 2)
        if not is_background(_rgb(shot.pixelColor(round((origin.x() + x) * ratio), round((origin.y() + y) * ratio))))
    )
    assert drawn > 20  # the button's icon and label are drawn
    assert status_label(window) == "Sketch1: Fully constrained"  # an empty sketch counts as constrained
    assert canvas.scene.grid_shown and canvas.scene.sketch_is_active("Sketch1")


def test_tool_key_outside_a_sketch_starts_create_sketch_then_the_tool(window, canvas, session, qtbot):
    key(qtbot, window, Qt.Key.Key_L)
    settle(qtbot, canvas)
    assert session.mode == "" and canvas.scene.origin_planes_shown and controller(session).pick.pending_tool == "line"
    px, py = canvas.scene.origin_plane_pixel("XZ")
    click(qtbot, canvas, canvas.from_device(px, py).toPoint())
    assert session.mode == "sketch" and editor(session).tool_id == "line"
    assert editor(session).plane.normal == pytest.approx((0, -1, 0))
    assert canvas.scene.camera_direction() == pytest.approx((0, 1, 0), abs=1e-6)
    # Esc leaves the tool, not the sketch
    key(qtbot, window, Qt.Key.Key_Escape)
    assert editor(session).tool is None and session.mode == "sketch"
    key(qtbot, window, Qt.Key.Key_Escape)
    assert session.mode == "sketch"


def test_three_lines_then_escape_leaves_the_lines_and_ends_the_tool(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    toolbar = window.region("toolbar")
    key(qtbot, window, Qt.Key.Key_L)
    assert editor(session).tool_id == "line" and session.contexts() == ("sketch", "sketch_command")
    for x, y in ZIGZAG:
        click(qtbot, canvas, at(canvas, session, x, y))
    assert list(editor(session).sketch.entities) == ["L1", "L2", "L3"]
    assert editor(session).tool is not None  # a chain is in progress
    key(qtbot, window, Qt.Key.Key_Escape)
    assert editor(session).tool is None and session.mode == "sketch"
    assert list(editor(session).sketch.entities) == ["L1", "L2", "L3"]
    assert status_label(window) == "Sketch1: 8 degrees of freedom"  # 12 minus two coincidents
    assert editor(session).report.dof == 8
    for a, b in zip(ZIGZAG, ZIGZAG[1:]):
        assert _line_drawn(window, canvas, session, a, b) >= 0.8, (a, b)
    # nowhere else: the closing side of the zigzag is empty canvas
    assert _line_drawn(window, canvas, session, ZIGZAG[0], ZIGZAG[-1]) <= 0.2
    assert toolbar.panel_row("sketch").button("sketch.line").isChecked() is False


def test_chain_closed_on_its_start_ends_with_a_coincident_and_keeps_the_tool(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    key(qtbot, window, Qt.Key.Key_L)
    for x, y in ((-40, -10), (-12, -6), (-25, 10), (-40, -10)):
        click(qtbot, canvas, at(canvas, session, x, y))
    ed = editor(session)
    assert list(ed.sketch.entities) == ["L1", "L2", "L3"]
    joins = [c for c in ed.sketch.constraints.values() if c.type == "coincident"]
    assert len(joins) == 3 and any(set(c.refs) == {"L3.end", "L1.start"} for c in joins)
    assert ed.tool is not None and not ed.tool.chain_active()  # the tool stays for a new first point
    assert ed.sketch.free_endpoints() == [] and ed.report.dof == 6
    assert _line_drawn(window, canvas, session, (-25, 10), (-40, -10)) >= 0.8


def test_double_click_ends_a_chain_and_the_next_click_starts_a_new_one(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    key(qtbot, window, Qt.Key.Key_L)
    click(qtbot, canvas, at(canvas, session, -40, 0))
    end = at(canvas, session, -10, 0)
    click(qtbot, canvas, end)  # the first click of a double-click places the point
    qtbot.mouseDClick(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, end)
    settle(qtbot, canvas)
    ed = editor(session)
    assert list(ed.sketch.entities) == ["L1"] and ed.tool is not None and not ed.tool.chain_active()
    click(qtbot, canvas, at(canvas, session, -40, 12))
    click(qtbot, canvas, at(canvas, session, -10, 15))
    assert list(ed.sketch.entities) == ["L1", "L2"]
    assert not any(set(c.refs) & {"L1.end", "L2.start"} for c in ed.sketch.constraints.values() if c.type == "coincident")
    key(qtbot, window, Qt.Key.Key_Escape)


def test_press_drag_from_the_last_endpoint_draws_a_tangent_arc(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    key(qtbot, window, Qt.Key.Key_L)
    click(qtbot, canvas, at(canvas, session, -50, -5))
    end = at(canvas, session, -20, -5)
    click(qtbot, canvas, end)
    drag(qtbot, canvas, end, at(canvas, session, -5, 10), steps=5)
    ed = editor(session)
    arcs = [e for e in ed.sketch.entities.values() if e.type == "arc"]
    assert len(arcs) == 1 and list(ed.sketch.entities) == ["L1", "A1"]
    arc = arcs[0]
    assert arc.start == pytest.approx(ed.sketch.entities["L1"].end, abs=1e-6)
    tangents = [c for c in ed.sketch.constraints.values() if c.type == "tangent"]
    assert len(tangents) == 1 and set(tangents[0].refs) == {"L1", "A1"}
    assert ed.report.ok and ed.report.redundant == []
    # the arc leaves the line smoothly: its first pixels continue the line's direction (+X)
    image, ratio = _grab(window, canvas)
    a0 = arc.start_angle
    step = 0.08 if arc.sweep > 0 else -0.08
    first = arc_point(canvas, session, arc.center, arc.radius, a0 + step)
    assert has_colour_near(image, ratio, first, is_sketch_blue, 2)
    assert abs(first.y() - end.y()) <= 3 and first.x() > end.x()  # continuing the line, not turning back
    assert ed.tool.chain_active() and ed.tool.start == pytest.approx(arc.end)  # the chain goes on from the arc end
    key(qtbot, window, Qt.Key.Key_Escape)


def test_a_small_wobble_during_a_click_draws_no_segment(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    key(qtbot, window, Qt.Key.Key_L)
    first = at(canvas, session, -40, 0)
    qtbot.mousePress(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, first)
    move_to(canvas, first + QPoint(1, 1), Qt.MouseButton.LeftButton)
    move_to(canvas, first + QPoint(2, 0), Qt.MouseButton.LeftButton)
    qtbot.mouseRelease(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, first + QPoint(2, 0))
    settle(qtbot, canvas)
    ed = editor(session)
    assert ed.sketch.entities == {} and ed.tool.start is not None
    second = at(canvas, session, -10, 0)
    qtbot.mousePress(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, second)
    move_to(canvas, second + QPoint(2, 1), Qt.MouseButton.LeftButton)
    qtbot.mouseRelease(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, second + QPoint(2, 1))
    settle(qtbot, canvas)
    assert list(ed.sketch.entities) == ["L1"] and ed.sketch.entities["L1"].length == pytest.approx(30, abs=1.5)  # the release was 2 px off the point; the runner canvas is small
    assert math.dist((1, 1), (2, 0)) < CLICK_SLOP
    key(qtbot, window, Qt.Key.Key_Escape)


def test_rectangle_by_press_drag_has_horizontal_and_vertical_sides_and_the_dof_label_matches(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    key(qtbot, window, Qt.Key.Key_R)
    assert editor(session).tool_id == "rectangle"
    a, b = (-50, -12), (-15, 10)
    drag(qtbot, canvas, at(canvas, session, *a), at(canvas, session, *b), steps=4)
    ed = editor(session)
    assert [e.type for e in ed.sketch.entities.values()] == ["line"] * 4
    kinds = sorted(c.type for c in ed.sketch.constraints.values())
    assert kinds == ["coincident"] * 4 + ["horizontal"] * 2 + ["vertical"] * 2
    assert ed.report.dof == 4 and status_label(window) == "Sketch1: 4 degrees of freedom" == ed.report.label("Sketch1")
    image, ratio = _grab(window, canvas)
    corners = [at(canvas, session, x, y) for x, y in ((a[0], a[1]), (b[0], a[1]), (b[0], b[1]), (a[0], b[1]))]
    for p, q in zip(corners, corners[1:] + corners[:1]):
        assert p.x() == q.x() or p.y() == q.y()  # screen-axis aligned
        assert coverage(image, ratio, p, q) >= 0.8, (p, q)
    assert ed.tool is not None and ed.tool_id == "rectangle"  # stays active for the next rectangle
    drag(qtbot, canvas, at(canvas, session, 20, -12), at(canvas, session, 45, 10), steps=4)
    assert len(ed.sketch.entities) == 8 and ed.report.dof == 8
    key(qtbot, window, Qt.Key.Key_Return)  # Enter ends the tool too
    assert ed.tool is None and session.mode == "sketch"


def test_circle_by_two_clicks_and_the_tool_repeats(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    key(qtbot, window, Qt.Key.Key_C)
    centre, radius = (-33, 3), 10  # off the grid lines, so the hollow middle is plain canvas
    click(qtbot, canvas, at(canvas, session, *centre))
    click(qtbot, canvas, at(canvas, session, centre[0] + radius, centre[1]))
    ed = editor(session)
    circle = ed.sketch.entities["C1"]
    assert circle.center == pytest.approx(centre, abs=0.3) and circle.radius == pytest.approx(radius, abs=0.3)
    image, ratio = _grab(window, canvas)
    for angle in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
        assert has_colour_near(image, ratio, arc_point(canvas, session, centre, radius, angle), is_sketch_blue, 2), angle
    assert not is_sketch_blue(pixel(image, ratio, at(canvas, session, *centre)))  # hollow in the middle
    click(qtbot, canvas, at(canvas, session, 25, 0))
    click(qtbot, canvas, at(canvas, session, 31, 0))
    assert list(ed.sketch.entities) == ["C1", "C2"] and ed.report.dof == 6 and ed.tool_id == "circle"
    key(qtbot, window, Qt.Key.Key_Escape)
    assert ed.tool is None


def test_snap_writes_a_coincident_and_ctrl_suppresses_it(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-40, -10), (-10, 5)], window=window)
    ed = editor(session)
    key(qtbot, window, Qt.Key.Key_L)
    click(qtbot, canvas, at(canvas, session, -40, 12))
    click(qtbot, canvas, at(canvas, session, -10, 5) + QPoint(3, -3))  # near L1.end: snaps
    joins = [c for c in ed.sketch.constraints.values() if c.type == "coincident"]
    assert len(joins) == 1 and set(joins[0].refs) == {"L2.end", "L1.end"}
    assert ed.sketch.entities["L2"].end == pytest.approx(ed.sketch.entities["L1"].end)
    assert ed.tool is not None and not ed.tool.chain_active()  # snapping onto geometry ends the chain
    click(qtbot, canvas, at(canvas, session, -40, -16))
    click(qtbot, canvas, at(canvas, session, -40, -10) + QPoint(3, -3), CTRL)  # Ctrl: no snap, no coincident
    assert list(ed.sketch.entities) == ["L1", "L2", "L3"]
    assert len([c for c in ed.sketch.constraints.values() if c.type == "coincident"]) == 1
    assert ed.sketch.entities["L3"].end != pytest.approx(ed.sketch.entities["L1"].start)
    key(qtbot, window, Qt.Key.Key_Escape)


def test_horizontal_and_vertical_inference(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    key(qtbot, window, Qt.Key.Key_L)
    click(qtbot, canvas, at(canvas, session, -40, 0))
    click(qtbot, canvas, at(canvas, session, -10, 0) + QPoint(0, 2))  # 2 px off the horizontal: inferred
    click(qtbot, canvas, at(canvas, session, -10, 15) + QPoint(2, 0))  # 2 px off the vertical
    click(qtbot, canvas, at(canvas, session, 20, 10), CTRL)  # Ctrl: nothing inferred even if close
    ed = editor(session)
    types = [c.type for c in ed.sketch.constraints.values()]
    assert types.count("horizontal") == 1 and types.count("vertical") == 1
    assert ed.sketch.entities["L1"].end[1] == pytest.approx(ed.sketch.entities["L1"].start[1])
    assert ed.sketch.entities["L2"].end[0] == pytest.approx(ed.sketch.entities["L2"].start[0])
    key(qtbot, window, Qt.Key.Key_Escape)


def test_free_endpoints_are_hollow_dots_and_joints_are_not(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-40, -10), (-10, -10), (-10, 10)], window=window)
    ed = editor(session)
    assert ed.sketch.free_endpoints() == ["L1.start", "L2.end"]
    image, ratio = _grab(window, canvas)
    # a free end: ring pixels around it in the direction no line takes
    free = at(canvas, session, -40, -10)
    probe = free + QPoint(0, -4)  # above a horizontal line's free end: only the ring can be there
    assert has_colour_near(image, ratio, probe, is_sketch_blue, 1), pixel(image, ratio, probe)
    # the joint at (-10, -10) of a horizontal and a vertical line: the outer corner shows nothing
    joint = at(canvas, session, -10, -10)
    outer = joint + QPoint(4, 4)  # away from both lines
    assert not has_colour_near(image, ratio, outer, is_sketch_blue, 1), pixel(image, ratio, outer)
    # the free end at the top of the vertical line: ring to the right of it
    top = at(canvas, session, -10, 10)
    assert has_colour_near(image, ratio, top + QPoint(4, 0), is_sketch_blue, 1)


def test_undo_removes_the_last_line_and_redo_brings_it_back(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, ZIGZAG, window=window)
    ed = editor(session)
    assert ed.report.dof == 8
    key(qtbot, window, Qt.Key.Key_Z, CTRL)
    settle(qtbot, canvas)
    ed = editor(session)
    assert list(ed.sketch.entities) == ["L1", "L2"] and ed.report.dof == 6 and status_label(window) == "Sketch1: 6 degrees of freedom"
    assert _line_drawn(window, canvas, session, ZIGZAG[2], ZIGZAG[3]) <= 0.2
    assert _line_drawn(window, canvas, session, ZIGZAG[0], ZIGZAG[1]) >= 0.8
    key(qtbot, window, Qt.Key.Key_Y, CTRL)
    settle(qtbot, canvas)
    assert list(editor(session).sketch.entities) == ["L1", "L2", "L3"]
    assert _line_drawn(window, canvas, session, ZIGZAG[2], ZIGZAG[3]) >= 0.8
    assert session.mode == "sketch"


def test_click_selects_an_entity_and_delete_removes_it(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, ZIGZAG, window=window)
    ed = editor(session)
    mid = ((ZIGZAG[1][0] + ZIGZAG[2][0]) / 2, (ZIGZAG[1][1] + ZIGZAG[2][1]) / 2)
    click(qtbot, canvas, at(canvas, session, *mid))
    assert ed.selection == ["L2"]
    image, ratio = _grab(window, canvas)
    accent = tuple(int(theme.ACCENT[i:i + 2], 16) for i in (1, 3, 5))
    assert coverage(image, ratio, at(canvas, session, *ZIGZAG[1]), at(canvas, session, *ZIGZAG[2]), lambda c: abs(c[2] - accent[2]) < 40 and c[2] > c[0] + 80) >= 0.7
    key(qtbot, window, Qt.Key.Key_Delete)
    settle(qtbot, canvas)
    ed = editor(session)
    assert "L2" not in ed.sketch.entities and list(ed.sketch.entities) == ["L1", "L3"]
    assert ed.report.dof == 8 and status_label(window) == "Sketch1: 8 degrees of freedom"
    assert _line_drawn(window, canvas, session, ZIGZAG[1], ZIGZAG[2]) <= 0.2
    # Esc with nothing to clear and no tool: still in the sketch
    key(qtbot, window, Qt.Key.Key_Escape)
    assert session.mode == "sketch"
    key(qtbot, window, Qt.Key.Key_Delete)
    assert full_status(window) == "Select a sketch line, arc, circle or point to delete"


def test_marking_menu_in_a_sketch_and_during_a_tool(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    empty = at(canvas, session, 40, -15)
    qtbot.mouseClick(canvas, RIGHT, Qt.KeyboardModifier.NoModifier, empty)
    menu = window.marking_menu
    assert menu is not None and menu.isVisible()
    assert menu.items["s"].spec.id == "sketch.finish" and menu.items["s"].label == "Finish Sketch" and menu.items["s"].enabled
    assert menu.items["n"].label.startswith("Repeat")
    assert [i.spec.id for i in menu.list_items] == ["edit.delete"] and not menu.list_items[0].enabled
    assert window.canvas_host().rect().contains(menu.geometry())
    menu.close_menu()
    key(qtbot, window, Qt.Key.Key_L)
    click(qtbot, canvas, at(canvas, session, -40, 0))
    qtbot.mouseClick(canvas, RIGHT, Qt.KeyboardModifier.NoModifier, empty)
    menu = window.marking_menu
    assert (menu.items["w"].label, menu.items["e"].label, menu.items["n"].label) == ("Cancel", "OK", "Repeat Line")
    qtbot.mouseClick(menu, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, menu.item_rect("w").center())  # Cancel
    settle(qtbot, canvas)
    ed = editor(session)
    assert ed.tool is None and ed.sketch.entities == {} and session.mode == "sketch"
    qtbot.mouseClick(canvas, RIGHT, Qt.KeyboardModifier.NoModifier, empty)
    menu = window.marking_menu
    qtbot.mouseClick(menu, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, menu.item_rect("s").center())  # Finish Sketch
    settle(qtbot, canvas)
    assert session.mode == ""
    qtbot.mouseClick(canvas, RIGHT, Qt.KeyboardModifier.NoModifier, empty)
    assert window.marking_menu.items["s"].label == "Delete" and window.marking_menu.list_items == []
    window.marking_menu.close_menu()


def test_finish_restores_the_camera_when_auto_look_at_is_on_and_not_when_off(window, canvas, session, qtbot, tmp_path):
    session.run("view.iso")
    before = canvas.scene.camera_direction()
    start_sketch_on_xy(qtbot, canvas, session, zoom=1.0)
    draw_lines(qtbot, canvas, session, [(-40, -10), (-10, 5)], window=window)
    assert canvas.scene.camera_direction() == pytest.approx((0, 0, -1), abs=1e-6)
    toolbar = window.region("toolbar")
    qtbot.mouseClick(toolbar.finish_button, Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    assert session.mode == "" and session.active_sketch is None
    assert canvas.scene.camera_direction() == pytest.approx(before, abs=1e-6)
    assert toolbar.tabs.tabText(toolbar.tabs.currentIndex()) == "Solid" and toolbar.finish_button is None
    assert status_label(window) == "" and not canvas.scene.grid_shown and not canvas.scene.sketch_is_active("Sketch1")
    # the sketch stays on screen after finishing (depth-tested now, in the isometric view)
    canvas.scene.zoom(0.4)  # the restored camera framed the box alone; bring the sketch into view
    settle(qtbot, canvas)
    result = session.document.sketches["Sketch1"]
    a, b = result.plane.to_3d(-40, -10), result.plane.to_3d(-10, 5)
    image, ratio = grab_canvas(window, canvas)
    assert coverage(image, ratio, canvas.project_to_screen(*a).toPoint(), canvas.project_to_screen(*b).toPoint()) >= 0.7
    # with the preference off the camera is left looking at the plane
    session.preferences.set("auto_look_at_sketch", False)
    assert (tmp_path / "preferences.json").exists() is False  # the test session's preferences have no file
    session.run("view.iso")
    session.invoke("sketch.create")
    settle(qtbot, canvas)
    px, py = canvas.scene.origin_plane_pixel("XY")
    click(qtbot, canvas, canvas.from_device(px, py).toPoint())
    assert canvas.scene.camera_direction() == pytest.approx(before, abs=1e-6)  # no turn
    canvas.scene.set_view("top", fit=False)
    settle(qtbot, canvas)
    session.invoke("sketch.finish")
    settle(qtbot, canvas)
    assert canvas.scene.camera_direction() == pytest.approx((0, 0, -1), abs=1e-6)  # left where it was


def test_sketch_is_still_drawn_after_orbiting_with_shift_middle_drag(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session, zoom=1.0)
    draw_lines(qtbot, canvas, session, [(-40, -10), (-10, 5), (-10, -14)], window=window)
    session.invoke("sketch.finish")
    settle(qtbot, canvas)
    canvas.scene.zoom(0.4)
    settle(qtbot, canvas)
    before = canvas.scene.camera_direction()
    centre = QPoint(canvas.width() // 2, canvas.height() // 2)
    drag(qtbot, canvas, centre, centre + QPoint(90, 40), steps=6, button=MIDDLE, modifiers=SHIFT)
    assert canvas.scene.camera_direction() != pytest.approx(before, abs=1e-3)
    result = session.document.sketches["Sketch1"]
    image, ratio = grab_canvas(window, canvas)
    for a, b in (((-40, -10), (-10, 5)), ((-10, 5), (-10, -14))):
        p = canvas.project_to_screen(*result.plane.to_3d(*a)).toPoint()
        q = canvas.project_to_screen(*result.plane.to_3d(*b)).toPoint()
        assert coverage(image, ratio, p, q) >= 0.7, (a, b)


def test_finish_on_an_empty_sketch_keeps_the_feature(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    session.invoke("sketch.finish")
    settle(qtbot, canvas)
    assert [f.name for f in session.document.features][-1] == "Sketch1" and session.mode == ""
    timeline = window.region("timeline")
    marker = timeline.marker("Sketch1")
    assert marker is not None and marker.isVisible()
    browser = window.region("browser")
    item = browser.sketch_item("Sketch1")
    assert item is not None and item.text(0) == "Sketch1"
    assert session.document.sketches["Sketch1"].report.fully_constrained
    # the padlock icon: a constrained sketch and an unconstrained one get different icons
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-40, -10), (-10, 5)], window=window)
    session.invoke("sketch.finish")
    settle(qtbot, canvas)
    locked = browser.sketch_item("Sketch1").icon(0).pixmap(16).toImage()
    free = browser.sketch_item("Sketch2").icon(0).pixmap(16).toImage()
    assert locked != free
    assert "fully constrained" in browser.sketch_item("Sketch1").toolTip(0) and "4 degrees" in browser.sketch_item("Sketch2").toolTip(0)


def test_save_reopen_gives_the_same_pixels(window, canvas, session, qtbot, tmp_path):
    start_sketch_on_xy(qtbot, canvas, session, zoom=1.0)
    draw_lines(qtbot, canvas, session, [(-40, -10), (-10, 5), (-10, -14), (-40, -10)], window=window)
    session.invoke("sketch.finish")
    settle(qtbot, canvas)
    canvas.home()
    settle(qtbot, canvas)
    before, ratio = grab_canvas(window, canvas)
    path = tmp_path / "sketch.jjcad"
    session.run("file.save", str(path))
    assert not session.dirty
    session.new_document()
    settle(qtbot, canvas)
    assert canvas.scene.sketch_names() == []
    session.run("file.open", str(path))
    settle(qtbot, canvas)
    canvas.home()
    settle(qtbot, canvas)
    assert [f.name for f in session.document.features] == ["Box1", "Fillet1", "Sketch1"]
    after, _ratio = grab_canvas(window, canvas)
    result = session.document.sketches["Sketch1"]
    for a, b in (((-40, -10), (-10, 5)), ((-10, 5), (-10, -14)), ((-10, -14), (-40, -10))):
        p = canvas.project_to_screen(*result.plane.to_3d(*a)).toPoint()
        q = canvas.project_to_screen(*result.plane.to_3d(*b)).toPoint()
        assert coverage(before, ratio, p, q) >= 0.7 and coverage(after, ratio, p, q) >= 0.7, (a, b)
    assert load(path).features[2].params == session.document.features[2].params


def test_edit_sketch_from_the_browser_and_the_timeline(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-40, -10), (-10, 5)], window=window)
    session.invoke("sketch.finish")
    settle(qtbot, canvas)
    session.run("view.iso")
    browser = window.region("browser")
    item = browser.sketch_item("Sketch1")
    rect = browser.tree.visualItemRect(item)
    # a double-click is a click and then the double-click event (an item view only reports it on a pressed row)
    qtbot.mouseClick(browser.tree.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, rect.center())
    qtbot.mouseDClick(browser.tree.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, rect.center())
    settle(qtbot, canvas)
    assert session.mode == "sketch" and editor(session).name == "Sketch1"
    assert canvas.scene.camera_direction() == pytest.approx((0, 0, -1), abs=1e-6)
    assert list(editor(session).sketch.entities) == ["L1"]
    session.invoke("sketch.finish")
    settle(qtbot, canvas)
    # the timeline marker: double-click
    timeline = window.region("timeline")
    marker = timeline.marker("Sketch1")
    qtbot.mouseDClick(marker, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, marker.rect().center())
    settle(qtbot, canvas)
    assert session.mode == "sketch" and editor(session).name == "Sketch1"
    session.invoke("sketch.finish")
    settle(qtbot, canvas)
    # right-click menus offer Edit Sketch
    browser.tree.customContextMenuRequested.emit(rect.center())
    menu = browser.context_menu
    assert isinstance(menu, QMenu) and [a.text() for a in menu.actions()] == ["Edit Sketch", "Show Dimensions", "Export DXF"]  # chunk 3's, chunk 6's (X5)
    qtbot.waitUntil(lambda: menu.isVisible(), timeout=2000)
    qtbot.mouseClick(menu, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, menu.actionGeometry(menu.actions()[0]).center())
    settle(qtbot, canvas)
    assert session.mode == "sketch"
    session.invoke("sketch.finish")
    settle(qtbot, canvas)
    marker.customContextMenuRequested.emit(marker.rect().center())
    tmenu = timeline.context_menu
    qtbot.waitUntil(lambda: tmenu.isVisible(), timeout=2000)
    qtbot.mouseClick(tmenu, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, tmenu.actionGeometry(tmenu.actions()[0]).center())
    settle(qtbot, canvas)
    assert session.mode == "sketch"


def test_phase_1_navigation_and_selection_keep_working_inside_a_sketch(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    key(qtbot, window, Qt.Key.Key_L)
    click(qtbot, canvas, at(canvas, session, -40, 0))
    scene = canvas.scene
    scale = scene.camera_scale()
    centre = QPoint(canvas.width() // 2, canvas.height() // 2)
    move_mouse(canvas, centre)  # not needed for the wheel event below; positions only (decision 67: no real pointer)
    from PySide6.QtGui import QWheelEvent
    from PySide6.QtWidgets import QApplication

    wheel = QWheelEvent(centre, canvas.mapToGlobal(centre), QPoint(), QPoint(0, 120), Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False)
    QApplication.sendEvent(canvas, wheel)
    settle(qtbot, canvas)
    assert scene.camera_scale() != pytest.approx(scale)  # the wheel zoomed, the tool kept running
    assert editor(session).tool_id == "line" and editor(session).tool.start is not None
    eye = scene.camera_eye()
    drag(qtbot, canvas, centre, centre + QPoint(60, 0), steps=3, button=MIDDLE)
    assert scene.camera_eye() != pytest.approx(eye)  # middle drag panned
    direction = scene.camera_direction()
    drag(qtbot, canvas, centre, centre + QPoint(40, 30), steps=3, button=MIDDLE, modifiers=SHIFT)
    assert scene.camera_direction() != pytest.approx(direction, abs=1e-3)  # Shift + middle orbited
    assert session.mode == "sketch" and editor(session).tool_id == "line"
    key(qtbot, window, Qt.Key.Key_Escape)
    session.run("view.top")
    settle(qtbot, canvas)
    # body elements are not pickable inside a sketch (chunk 2, plan 1.2 departure until
    # Phase 4's Project tool): a click on the body's top face selects nothing. view.top
    # leaves the body about 10 px wide on the runner's canvas, with the top-face point
    # 5.8 px from the sketch origin, which P20 (chunk 5 decision 22) made pickable: runs
    # 265 to 267 selected the origin here. Zoom in on the origin first, so the click lands
    # on the face, clear of the origin, and say so.
    origin_px = canvas.to_device(canvas.project_to_screen(0, 0, 0))
    canvas.scene.zoom_at(origin_px[0], origin_px[1], 8.0)
    settle(qtbot, canvas)
    top = canvas.project_to_screen(20, 10, 10).toPoint()
    clearance = math.dist(top.toTuple(), canvas.project_to_screen(0, 0, 0).toTuple())
    assert clearance > 4 * PICK_PIXELS, f"the top-face click is {clearance:.1f} px from the sketch origin"
    click(qtbot, canvas, top)
    assert session.selection == [] and editor(session).selection == [] and session.mode == "sketch"
    key(qtbot, window, Qt.Key.Key_Escape)
    assert session.selection == [] and session.mode == "sketch"


def test_undoing_the_sketch_itself_closes_the_sketch(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    key(qtbot, window, Qt.Key.Key_Z, CTRL)
    settle(qtbot, canvas)
    assert session.mode == "" and "Sketch1" not in [f.name for f in session.document.features]
    assert "closed" in full_status(window)
    assert window.region("toolbar").finish_button is None


def test_status_label_sits_in_the_status_bar_without_overlap(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, ZIGZAG, window=window)
    labels = [window.findChild(QLabel, name) for name in ("status:selection", "status:sketch", "status:renderer")]
    assert labels[1].text() == "Sketch1: 8 degrees of freedom" and labels[1].isVisible()
    rects = sorted((label.mapTo(window, QPoint(0, 0)).x(), label.width()) for label in labels if label is not None and label.isVisible())
    for (x0, w0), (x1, _w1) in zip(rects, rects[1:]):
        assert x0 + w0 <= x1
    assert rects[-1][0] + rects[-1][1] <= window.width()
    assert labels[1].fontMetrics().horizontalAdvance(labels[1].text()) <= labels[1].contentsRect().width()  # not clipped
