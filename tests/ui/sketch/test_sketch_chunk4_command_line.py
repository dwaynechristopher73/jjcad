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

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication

from jjcad.core.preferences import Preferences
from tests.ui.sketch.conftest import at, click, coverage, editor, grab_canvas, has_colour_near, is_sketch_blue, key, move_to, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk3_value_box import focused_key, toolbar_pixels, type_text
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
    enter_line(qtbot, "XYZ")
    assert bar.prompt.text().startswith("There is no command 'XYZ'.") and "L (Line)" in bar.prompt.text()
    assert changed(qtbot, window, bar.prompt, idle)
    # a click on the canvas gives it the keyboard: L there starts Line, as before
    click(qtbot, canvas, away(canvas, session))
    assert QApplication.focusWidget() is canvas
    key(qtbot, window, Qt.Key.Key_L)
    assert editor(session).tool_id == "line"
    assert bar.prompt.text().startswith("Line:") and changed(qtbot, window, bar.prompt, idle)
