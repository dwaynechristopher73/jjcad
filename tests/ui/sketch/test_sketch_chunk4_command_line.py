"""Phase 2 chunk 4 item 13: the command line on the real window (plan
departures 1 to 3 and 33 to 35; reference section 16).

Real QTest input (never the real pointer), verdicts on screen grabs: the
strip is hidden until the View menu's Command line entry turns it on (the
entry's tick read off the menu on screen), it sits above the timeline and
the choice lands in preferences.json; ``L``, Enter, ``0,0``, Enter,
``@40,0``, Enter, ``@30<90``, Enter, Esc draws a 40 mm line and a vertical
30 mm one (their projected lengths on screen) with no dimension and no Fix;
Enter on the empty strip repeats Line; Up and Down step through what was
typed; ``s`` typed in the strip is an s and opens no search box; a click on
the canvas gives the tool keys back; an unknown alias reads a plain message.
"""

from __future__ import annotations

import json
import math

from PySide6.QtCore import QPoint, QRectF, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from jjcad.core.preferences import Preferences
from tests.ui.sketch.conftest import CTRL, at, click, coverage, editor, grab_canvas, has_colour_near, is_sketch_blue, key, move_to, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk2_badges import is_badge_grey
from tests.ui.sketch.test_sketch_chunk2_profiles import median_inside
from tests.ui.sketch.test_sketch_chunk3_dimensions import painter
from tests.ui.sketch.test_sketch_chunk3_value_box import focused_key, toolbar_pixels, type_text
from tests.ui.sketch.test_sketch_chunk4_inference import count_in
from tests.ui.sketch.test_sketch_chunk4_polygon_slot_ellipse import away
from tests.ui.test_menu_ticks import MIN_TICK_PIXELS, _click_entry, menu_rows_on_screen

ENTRY = "action:view.command_line"


def strip(window):
    return window.region("command_line")


def grab(window, widget):
    """What is on screen over ``widget``'s rectangle."""
    screen = window.screen() or QGuiApplication.primaryScreen()
    top_left = widget.mapTo(window, QPoint(0, 0))
    return screen.grabWindow(window.winId(), top_left.x(), top_left.y(), widget.width(), widget.height()).toImage()


def changed(qtbot, window, widget, before, timeout_ms: int = 1000) -> bool:
    """Whether the screen over ``widget`` differs from ``before``, polled: a
    grab straight after a key press can come before the frame reaches the
    screen (the chunk 3 padlock test's lesson)."""
    try:
        qtbot.waitUntil(lambda: grab(window, widget) != before, timeout=timeout_ms)
    except Exception:  # noqa: BLE001 - pytest-qt's TimeoutError: still the same
        return False
    return True


def field_span(window, bar) -> int:
    """The field's width on screen: the run of its own background along a row just inside its top edge, above its text,
    in a picture of the whole strip (chunk 6b item N13)."""
    image = grab(window, bar)
    y = bar.field.mapTo(bar, QPoint(0, 0)).y() + 4
    x = bar.field.mapTo(bar, QPoint(bar.field.width() // 2, 0)).x()
    ground = image.pixelColor(x, y)

    def same(px: int) -> bool:
        c = image.pixelColor(px, y)
        return abs(c.red() - ground.red()) + abs(c.green() - ground.green()) + abs(c.blue() - ground.blue()) <= 12

    left, right = x, x
    while left > 0 and same(left - 1):
        left -= 1
    while right < image.width() - 1 and same(right + 1):
        right += 1
    return right - left + 1


def lit(image) -> int:
    """Pixels of text on the dark strip (light ones)."""
    return sum(1 for x in range(image.width()) for y in range(image.height()) if image.pixelColor(x, y).lightness() > 140)


def enter_line(qtbot, text: str) -> None:
    """Type a line into the strip (it has the keyboard) and press Enter."""
    if text:
        type_text(qtbot, text)
    focused_key(qtbot, Qt.Key.Key_Return)


def turn_on(window, qtbot) -> None:
    button = window.region("app_bar").button("view.layout_menu")
    _click_entry(qtbot, button, "view.command_line")


def strip_in_a_new_document(window, canvas, session, qtbot):
    """Ctrl+N, a sketch on XY and the strip on with the keyboard: no body
    behind the geometry, so a profile's fill reads against the background
    (40 grey; the sample body behind the first quadrant reads 198)."""
    QTest.keyClick(window, Qt.Key.Key_N, CTRL)
    QApplication.instance().processEvents()
    assert session.document.features == [] and QApplication.activeModalWidget() is None
    start_sketch_on_xy(qtbot, canvas, session, zoom=0.4)
    turn_on(window, qtbot)
    settle(qtbot, canvas)
    bar = strip(window)
    qtbot.waitUntil(lambda: QApplication.focusWidget() is bar.field, timeout=1000)
    return bar


def lines_of(ed) -> list:
    return sorted((e for e in ed.sketch.entities.values() if e.type == "line"), key=lambda e: int(e.id[1:]))


def coincident(ed, a: str, b: str):
    return next((c for c in ed.sketch.constraints.values() if c.type == "coincident" and set(c.refs) == {a, b}), None)


def test_the_command_line_turns_on_from_the_view_menu_and_typed_points_draw_lines(window, canvas, session, qtbot, tmp_path):
    session.preferences = Preferences(tmp_path / "preferences.json")
    start_sketch_on_xy(qtbot, canvas, session, zoom=0.25)  # the lines keep clear of the ViewCube on the runner's small canvas
    button = window.region("app_bar").button("view.layout_menu")
    # hidden by default: no strip, no tick
    assert window.docks["command_line"].isHidden()
    rows = menu_rows_on_screen(qtbot, button, "view_command_line_off")
    assert rows[ENTRY] == 0, rows
    turn_on(window, qtbot)
    settle(qtbot, canvas)
    bar = strip(window)
    qtbot.waitUntil(lambda: QApplication.focusWidget() is bar.field, timeout=1000)
    assert not window.docks["command_line"].isHidden() and bar.isVisible()
    # above the timeline, on screen, with its prompt drawn; the choice is in preferences.json
    strip_box, timeline_box = window.docks["command_line"].geometry(), window.docks["timeline"].geometry()
    assert strip_box.bottom() < timeline_box.top() + 2 and strip_box.left() == timeline_box.left(), (strip_box, timeline_box)
    assert lit(grab(window, bar.prompt)) > 20
    assert json.loads((tmp_path / "preferences.json").read_text(encoding="utf-8"))["show_command_line"] is True
    assert QApplication.focusWidget() is bar.field  # turned on, it has the keyboard
    idle = grab(window, bar.prompt)
    # L, Enter: Line runs and the strip shows its prompt
    enter_line(qtbot, "L")
    ed = editor(session)
    assert ed.tool_id == "line" and QApplication.focusWidget() is bar.field
    assert changed(qtbot, window, bar.prompt, idle) and bar.prompt.text().startswith("Line:")
    enter_line(qtbot, "0,0")
    move_to(canvas, at(canvas, session, 20, 20))  # the pointer passes over the canvas: the Length box shows, the strip keeps the keys (answer 1)
    settle(qtbot, canvas)
    assert QApplication.focusWidget() is bar.field
    enter_line(qtbot, "@40,0")
    enter_line(qtbot, "@30<90")
    focused_key(qtbot, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    assert ed.tool is None
    lines = sorted((e for e in ed.sketch.entities.values() if e.type == "line"), key=lambda e: e.id)
    assert len(lines) == 2
    assert math.dist(lines[0].start, (0.0, 0.0)) < 1e-9 and math.dist(lines[0].end, (40.0, 0.0)) < 1e-9
    assert math.dist(lines[1].start, (40.0, 0.0)) < 1e-9 and math.dist(lines[1].end, (40.0, 30.0)) < 1e-9
    assert not ed.sketch.dimensions  # typed coordinates make no dimension (departure 2)
    assert {c.type for c in ed.sketch.constraints.values()} == {"coincident"}  # the chain's joint only: no Fix, no Horizontal (departure 33)
    # on screen: 40 mm and 30 mm long (their projected lengths), nothing beyond their ends
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    px_per_mm = math.dist(at(canvas, session, 0, 0).toPointF().toTuple(), at(canvas, session, 10, 0).toPointF().toTuple()) / 10.0
    beyond = 8.0 / px_per_mm  # 8 px past an end
    assert coverage(image, ratio, at(canvas, session, 2, 0), at(canvas, session, 38, 0)) >= 0.9
    assert coverage(image, ratio, at(canvas, session, 40, 2), at(canvas, session, 40, 28)) >= 0.9
    for x, y in ((-beyond, 0.0), (40.0 + beyond, 0.0), (40.0, 30.0 + beyond)):
        assert not has_colour_near(image, ratio, at(canvas, session, x, y), is_sketch_blue, radius=1), (x, y)
    # Enter on the empty strip repeats Line
    assert QApplication.focusWidget() is bar.field
    enter_line(qtbot, "")
    assert ed.tool_id == "line" and bar.prompt.text().startswith("Line:")
    # Up and Down step through what was typed
    before = grab(window, bar.field)
    focused_key(qtbot, Qt.Key.Key_Up)
    assert bar.field.text() == "@30<90"
    focused_key(qtbot, Qt.Key.Key_Up)
    assert bar.field.text() == "@40,0"
    assert changed(qtbot, window, bar.field, before)
    focused_key(qtbot, Qt.Key.Key_Down)
    assert bar.field.text() == "@30<90"
    focused_key(qtbot, Qt.Key.Key_Down)
    assert bar.field.text() == ""
    focused_key(qtbot, Qt.Key.Key_Escape)
    assert ed.tool is None
    # the View menu's entry carries its tick now (read off the menu on screen)
    rows = menu_rows_on_screen(qtbot, button, "view_command_line_on")
    assert rows[ENTRY] >= MIN_TICK_PIXELS, rows


def test_the_strip_keeps_typed_letters_the_canvas_keeps_the_tool_keys_and_an_unknown_alias_is_named(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    turn_on(window, qtbot)
    settle(qtbot, canvas)
    bar = strip(window)
    qtbot.waitUntil(lambda: QApplication.focusWidget() is bar.field, timeout=1000)
    canvas_before, _ratio = grab_canvas(window, canvas)
    toolbar_before = toolbar_pixels(window, canvas)
    field_before = grab(window, bar.field)
    type_text(qtbot, "s")  # an s in the strip: no search box, no tool
    assert bar.field.text() == "s" and window.command_search is None and editor(session).tool is None
    assert changed(qtbot, window, bar.field, field_before), "the s is drawn in the strip"
    assert toolbar_pixels(window, canvas) == toolbar_before
    canvas_after, _ratio = grab_canvas(window, canvas)
    assert canvas_after == canvas_before, "the canvas changed: a search box or a tool opened"
    # an unknown alias: a plain message in place of the prompt
    focused_key(qtbot, Qt.Key.Key_Backspace)
    idle = grab(window, bar.prompt)
    span = field_span(window, bar)
    enter_line(qtbot, "XYZ")
    assert bar.prompt.text().startswith("There is no command 'XYZ'.") and "L (Line)" in bar.prompt.text()
    assert changed(qtbot, window, bar.prompt, idle)
    # chunk 6b item N13 (chunk 4 finding (d), p2c4 step 14): the field keeps its width while a message shows (it shrank to
    # its least, 240 px, the message taking the rest), judged on the strip's picture
    assert abs(field_span(window, bar) - span) <= 2, (span, field_span(window, bar))
    # a click on the canvas gives it the keyboard: L there starts Line, as before
    click(qtbot, canvas, away(canvas, session))
    assert QApplication.focusWidget() is canvas
    key(qtbot, window, Qt.Key.Key_L)
    assert editor(session).tool_id == "line"
    assert bar.prompt.text().startswith("Line:") and changed(qtbot, window, bar.prompt, idle)
    assert abs(field_span(window, bar) - span) <= 2, "the field narrowed for the tool's prompt"
    # and the tools' prompts read whole in the room the strip gives them (N13's review: a one-to-two share cut Center
    # Diameter Circle's at 1366 px, Line's at 1024): the label paints its whole text, no shortening
    key(qtbot, window, Qt.Key.Key_Escape)
    key(qtbot, window, Qt.Key.Key_C)
    assert editor(session).tool_id == "circle" and bar.prompt.text().startswith("Center Diameter Circle")
    assert bar.prompt.shown_text() == bar.prompt.text(), bar.prompt.shown_text()


def test_polar_points_without_at_are_from_the_origin(window, canvas, session, qtbot):
    """Session 4 step 0(b), departure 34 as changed on 2026-10-21 (AutoCAD's
    absolute polar): ``L``, ``30<0``, ``30<90`` draws a line from (30, 0) to
    (0, 30); ``@30<90`` after it is still from the last point."""
    bar = strip_in_a_new_document(window, canvas, session, qtbot)
    for text in ("L", "30<0", "30<90"):
        enter_line(qtbot, text)
    ed = editor(session)
    (line,) = lines_of(ed)
    assert math.dist(line.start, (30.0, 0.0)) < 1e-9 and math.dist(line.end, (0.0, 30.0)) < 1e-9, (line.start, line.end)
    enter_line(qtbot, "@30<90")  # relative: from (0, 30) up to (0, 60)
    second = lines_of(ed)[1]
    assert math.dist(second.start, (0.0, 30.0)) < 1e-9 and math.dist(second.end, (0.0, 60.0)) < 1e-9, (second.start, second.end)
    focused_key(qtbot, Qt.Key.Key_Escape)
    assert ed.tool is None and not ed.sketch.dimensions and {c.type for c in ed.sketch.constraints.values()} == {"coincident"}
    canvas.scene.zoom(0.75)  # (0, 60) mm on the canvas: a new empty design no longer zooms out by itself (F12)
    far = at(canvas, session, -30, -20)
    move_to(canvas, far)
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    assert canvas.rect().contains(at(canvas, session, 0, 60)), at(canvas, session, 0, 60)
    assert coverage(image, ratio, at(canvas, session, 30, 0), at(canvas, session, 0, 30)) >= 0.9  # on screen from (30, 0) to (0, 30)
    assert coverage(image, ratio, at(canvas, session, 0, 30), at(canvas, session, 0, 60)) >= 0.9
    assert not has_colour_near(image, ratio, at(canvas, session, 30, 15), is_sketch_blue)  # not from the last point: no line from (30, 0) up to (30, 30)
    assert bar.prompt.text().startswith("Command:")


def ring_beyond(image, ratio, canvas, session, end, inward) -> bool:
    """Sketch blue 4 px beyond a line's end, away from the line (``inward``
    points along the line from the end): only a free end's ring is drawn there."""
    a, b = at(canvas, session, *end), at(canvas, session, end[0] + inward[0], end[1] + inward[1])
    dx, dy = a.x() - b.x(), a.y() - b.y()
    norm = math.hypot(dx, dy)
    return has_colour_near(image, ratio, QPoint(round(a.x() + 4 * dx / norm), round(a.y() + 4 * dy / norm)), is_sketch_blue, 1)


def test_a_click_on_the_origin_and_a_typed_0_0_join_the_sketch_origin(window, canvas, session, qtbot):
    """Session 4g fix 6 (the session 4e review's finding (b): the line typed
    from 0,0 in `p2c4` step 14 showed a free-end ring at the origin). The
    sketch origin is a point of every sketch: a click on it snaps there and
    joins the line's start to it by a badge-less coincident (an Autodesk
    engineering director's forum answer; reference 2.3, 6.9), so the start is
    fixed and shows no free-end ring; a typed 0,0 lands on it exactly and
    joins it with the same constraint (departure 33 as changed). Judged on
    the screen grab: no ring beyond the start at the origin, a ring beyond
    the far, free end."""
    bar = strip_in_a_new_document(window, canvas, session, qtbot)
    ed = editor(session)
    enter_line(qtbot, "L")
    origin = at(canvas, session, 0, 0)
    click(qtbot, canvas, origin + QPoint(3, 2))  # within the point snap's 8 px
    click(qtbot, canvas, at(canvas, session, -30, -12))
    key(qtbot, window, Qt.Key.Key_Escape)
    assert ed.tool is None
    (clicked,) = lines_of(ed)
    joint = coincident(ed, "origin", f"{clicked.id}.start")
    assert joint is not None and not joint.badge and clicked.start == (0.0, 0.0)
    assert ed.sketch.free_endpoints() == [f"{clicked.id}.end"] and ed.report.dof == 2
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    assert coverage(image, ratio, at(canvas, session, -2, -0.8), at(canvas, session, -28, -11.2)) >= 0.9  # the line is drawn
    assert not ring_beyond(image, ratio, canvas, session, (0, 0), (-30, -12)), "a free-end ring at the origin after a click on it"
    assert ring_beyond(image, ratio, canvas, session, (-30, -12), (30, 12)), "no ring at the line's free end"
    # Ctrl+Z, then the same line typed from 0,0 in the strip
    key(qtbot, window, Qt.Key.Key_Z, CTRL)
    assert not lines_of(ed)
    qtbot.mouseClick(bar.field, Qt.MouseButton.LeftButton)
    for text in ("L", "0,0", "@30,12"):
        enter_line(qtbot, text)
    focused_key(qtbot, Qt.Key.Key_Escape)
    assert ed.tool is None
    (typed,) = lines_of(ed)
    joint = coincident(ed, "origin", f"{typed.id}.start")
    assert joint is not None and not joint.badge and joint.refs == ["origin", f"{typed.id}.start"]  # what the click wrote
    assert {c.type for c in ed.sketch.constraints.values()} == {"coincident"} and not ed.sketch.dimensions  # typed: no Fix, no dimension
    assert ed.sketch.free_endpoints() == [f"{typed.id}.end"] and ed.report.dof == 2
    move_to(canvas, away(canvas, session))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    assert coverage(image, ratio, at(canvas, session, 2, 0.8), at(canvas, session, 28, 11.2)) >= 0.9
    assert not ring_beyond(image, ratio, canvas, session, (0, 0), (30, 12)), "a free-end ring at the origin after a typed 0,0"
    assert ring_beyond(image, ratio, canvas, session, (30, 12), (-30, -12)), "no ring at the typed line's free end"


def test_a_rectangle_typed_back_to_its_start_closes_without_a_badge_and_only_exact_hits_join(window, canvas, session, qtbot):
    """Session 4 step 0(a), departure 33 as changed on 2026-10-21: a typed
    point exactly on an existing point joins it as a click on its snap would
    (point to point, no badge); a Line chain typed back to its start closes
    and ends with Line still running (reference 5.1); 0.01 mm off joins
    nothing; no dimension and no Fix in any case. Measured before the limits
    (this PC, both screen sizes): the inside reads 40 before and 57 after,
    and no badge-grey pixel lies within 30 px of the corner either time."""
    bar = strip_in_a_new_document(window, canvas, session, qtbot)
    far = at(canvas, session, -30, -20)  # where the pointer rests: the rubber band of a chain still running would cross the canvas to it
    move_to(canvas, far)
    settle(qtbot, canvas, 3)
    before, ratio = grab_canvas(window, canvas)
    for text in ("L", "0,0", "@40,0", "@0,25", "@-40,0", "0,0"):
        enter_line(qtbot, text)
    ed = editor(session)
    tool = ed.tool
    assert ed.tool_id == "line" and bar.prompt.text().startswith("Line:")  # Line still runs
    assert tool.start is None and not tool.chain_active()  # the chain closed on its start and ended (5.1)
    ends = [(line.start, line.end) for line in lines_of(ed)]
    expected = [((0, 0), (40, 0)), ((40, 0), (40, 25)), ((40, 25), (0, 25)), ((0, 25), (0, 0))]
    assert len(ends) == 4 and all(math.dist(a, p) < 1e-9 and math.dist(b, q) < 1e-9 for (a, b), (p, q) in zip(ends, expected)), ends
    closing = coincident(ed, "L1.start", "L4.end")
    assert closing is not None and not closing.badge  # point to point: no badge (14.9)
    assert coincident(ed, "origin", "L1.start") is not None  # the first typed 0,0 joined the sketch origin (session 4g fix 6)
    assert {c.type for c in ed.sketch.constraints.values()} == {"coincident"} and len(ed.sketch.constraints) == 5 and not ed.sketch.dimensions
    assert len(ed.regions) == 1 and canvas.scene.sketch_fills("Sketch1") == ["plain"]
    move_to(canvas, far)
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    inside = [(5, 5), (35, 20)]
    assert median_inside(image, ratio, canvas, session, inside) >= median_inside(before, ratio, canvas, session, inside) + 10  # the closed profile's fill
    corner = at(canvas, session, 0, 0)
    near_corner = QRectF(corner.x() - 30, corner.y() - 30, 60, 60)
    assert closing.id not in painter(window).badge_boxes
    assert count_in(image, ratio, near_corner, is_badge_grey) == count_in(before, ratio, near_corner, is_badge_grey)  # no badge at the joint
    assert not has_colour_near(image, ratio, at(canvas, session, -15, -10), is_sketch_blue)  # no rubber band from the corner to the pointer: the chain ended
    # 0.01 mm off the start of a second chain (above it, touching nothing): no joint, the chain goes on from the typed point
    for text in ("-60,0", "@20,0", "@0,20", "@-20,0", "-60,0.01"):
        enter_line(qtbot, text)
    second = lines_of(ed)[4:]
    assert len(second) == 4 and math.dist(second[-1].end, (-60.0, 0.01)) < 1e-9
    assert coincident(ed, f"{second[0].id}.start", f"{second[-1].id}.end") is None and len(ed.regions) == 1
    assert tool.chain_active() and math.dist(tool.start, (-60.0, 0.01)) < 1e-9
    focused_key(qtbot, Qt.Key.Key_Escape)  # the strip: Esc ends Line
    assert ed.tool is None
    # points of other geometry: the start on the rectangle's corner (40, 25), the end on its corner (0, 25)
    for text in ("L", "40,25", "@0,15", "0,25"):
        enter_line(qtbot, text)
    a, b = lines_of(ed)[8:]
    assert any(coincident(ed, ref, f"{a.id}.start") for ref in ("L2.end", "L3.start"))
    assert any(coincident(ed, ref, f"{b.id}.end") for ref in ("L3.end", "L4.start"))
    joints = [k for k in ed.sketch.constraints.values() if f"{a.id}.start" in k.refs or f"{b.id}.end" in k.refs]
    assert len(joints) == 2 and not any(k.badge for k in joints)
    assert ed.tool is not None and ed.tool.start is None  # the end on existing geometry ended the chain, Line runs
    assert {c.type for c in ed.sketch.constraints.values()} == {"coincident"} and not ed.sketch.dimensions  # never a Fix, a Horizontal or a dimension
