"""Phase 2 chunk 3 item 8: the one ``ValueBox`` as the dimension value box
(reference 10.1, 10.2, 10.4, 14.4, 14.18; U9, U10, U27).

Real QTest input, judged on pixels and the model: the box opens on
placement with the value selected and takes typed digits with no click,
Enter sets the dimension (the line grows on screen), Esc keeps the measured
value and never leaves the sketch; a unit, another dimension's name
(clicked in), an expression and ``Name=value`` making a user parameter;
an unknown name shows a plain message and keeps the box open; Tab locks a
typed value with a padlock, Shift+Tab goes back; Ctrl+Z inside the field
undoes the typing and leaves the sketch's undo stack alone; the Phase 1
text-entry check (s, l, c, d, x, t, o, m stay letters, no tool or search,
judged on toolbar pixels); double-click reopens the box inside the sketch
and from outside it with Show Dimensions on (the Browser's right-click
entry); the "Edit dimension when created" palette check box is a saved
preference."""

from __future__ import annotations

import json

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMenu

from jjcad.ui import theme
from tests.ui.sketch.conftest import (
    full_status,
    CTRL,
    SHIFT,
    at,
    click,
    coverage,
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
from tests.ui.sketch.test_sketch_chunk3_dimensions import painter, text_centre, text_pixels

TOOL_LETTERS = "slcdxtom"


def value_box(window):
    from jjcad.plugins.sketch.controller import controller

    return controller(window.session).dimension_box


def open_box(window):
    box = value_box(window).box
    assert box is not None and box.isVisible(), "the value box is not open"
    return box


def type_text(qtbot, text: str) -> None:
    """Type into whatever has the keyboard, as the user would (no click on the box)."""
    target = QApplication.focusWidget()
    assert target is not None, "nothing has the keyboard focus"
    QTest.keyClicks(target, text)
    QApplication.instance().processEvents()


def focused_key(qtbot, k, modifiers=Qt.KeyboardModifier.NoModifier) -> None:
    target = QApplication.focusWidget()
    assert target is not None
    QTest.keyClick(target, k, modifiers)
    QApplication.instance().processEvents()


def box_pixels(window, canvas, box) -> tuple[tuple[int, int, int], QPoint]:
    """The colour at the box's centre on screen (a grab of the canvas host area)."""
    host = window.canvas_host()
    shot = window.screen().grabWindow(window.winId()).toImage()
    centre = box.mapTo(window, box.rect().center())
    ratio = canvas.devicePixelRatioF()
    c = shot.pixelColor(round(centre.x() * ratio), round(centre.y() * ratio))
    assert host is not None
    return (c.red(), c.green(), c.blue()), centre


def is_box_background(rgb) -> bool:
    r, g, b = rgb
    raised = tuple(int(theme.BG_RAISED.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    return all(abs(c - t) <= 12 for c, t in zip(rgb, raised)) or (min(r, g, b) >= 150)  # the field's background or its text


def place_dimension(qtbot, window, canvas, session, on, place):
    key(qtbot, window, Qt.Key.Key_D)
    click(qtbot, canvas, at(canvas, session, *on))
    target = at(canvas, session, *place)
    move_to(canvas, target)
    settle(qtbot, canvas)
    click(qtbot, canvas, target)
    return editor(session)


def toolbar_pixels(window, canvas):
    toolbar = window.region("toolbar")
    shot = window.screen().grabWindow(window.winId()).toImage()
    top_left = toolbar.mapTo(window, QPoint(0, 0))
    ratio = canvas.devicePixelRatioF()
    return shot.copy(round(top_left.x() * ratio), round(top_left.y() * ratio), round(toolbar.width() * ratio), round(toolbar.height() * ratio))


def test_box_opens_on_placement_with_the_value_selected_and_enter_sets_the_dimension(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-50, -10), (-10, -10)], window=window)  # 40, horizontal
    ed = place_dimension(qtbot, window, canvas, session, (-30, -10), (-30, 5))
    box = open_box(window)
    assert box.property("jjcad_text_entry") is True and box.hasFocus() and QApplication.focusWidget() is box
    assert float(box.text()) == pytest.approx(40, abs=0.5), box.text()  # the measured value, as the label shows it
    assert box.selectedText() == box.text()  # the value is pre-selected (U27)
    rgb, centre = box_pixels(window, canvas, box)
    assert is_box_background(rgb), rgb  # the box is on screen over the canvas
    assert box.parentWidget() is window.canvas_host()  # an ordinary Qt child, never a native window
    settle(qtbot, canvas)
    text = canvas.mapTo(window, text_centre(window, "d1"))
    assert (centre - text).manhattanLength() <= 24, (centre, text)  # the box opened over the dimension's text, not in the middle of the canvas (p2c3 step 1)
    assert ed.tool_id == "dimension"
    type_text(qtbot, "50")  # typed digits replace the selected value, no click (14.4)
    assert box.text() == "50"
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas)
    ed = editor(session)
    assert not box.isVisible() and ed.sketch.dimensions["d1"].value == pytest.approx(50) and ed.sketch.entities["L1"].length == pytest.approx(50, abs=1e-6)
    assert ed.tool_id == "dimension"  # the tool stays for the next dimension
    image, ratio = grab_canvas(window, canvas)
    start, end = ed.sketch.point("L1.start"), ed.sketch.point("L1.end")
    assert coverage(image, ratio, at(canvas, session, *start), at(canvas, session, *end), is_sketch_blue) >= 0.7  # the longer line is drawn
    assert painter(window).text_for(ed.sketch.dimensions["d1"]) == "50"
    key(qtbot, window, Qt.Key.Key_Escape)
    assert ed.tool is None


def test_enter_on_an_untouched_new_dimension_keeps_the_measured_value_in_an_inch_design(window, canvas, session, qtbot):
    """X16 (the explore pass's finding 14; S119, S120, U27): the box opens on the value rounded to four decimals of an
    inch; Enter with nothing typed keeps the measured value, as Esc does, so the line never moves."""
    from jjcad.core.commands import SetDocumentUnit
    from jjcad.core.units import Unit

    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-50, -10), (-12.3, -10)], window=window)
    session.push(SetDocumentUnit(session.document, Unit.INCH))
    measured = editor(session).sketch.entities["L1"].length
    place_dimension(qtbot, window, canvas, session, (-30, -10), (-30, 5))
    box = open_box(window)
    assert abs(float(box.text()) * 25.4 - measured) > 1e-6, (box.text(), measured)  # the box's text is rounded
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas)
    ed = editor(session)
    d1 = ed.sketch.dimensions["d1"]
    assert not box.isVisible() and ed.tool_id == "dimension"
    assert d1.value == pytest.approx(measured, abs=1e-9) and ed.sketch.entities["L1"].length == pytest.approx(measured, abs=1e-9)
    assert d1.expr.endswith(" mm") and float(d1.expr.split()[0]) == pytest.approx(measured, abs=1e-9), d1.expr
    key(qtbot, window, Qt.Key.Key_Escape)


def test_escape_keeps_the_measured_value_a_unit_a_name_an_expression_and_name_equals_value(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-50, -10), (-10, -10)], window=window)  # L1, 40
    draw_lines(qtbot, canvas, session, [(-50, 20), (-30, 20)], window=window)  # L2, 20
    ed = place_dimension(qtbot, window, canvas, session, (-30, -10), (-30, 5))
    box = open_box(window)
    type_text(qtbot, "77")
    focused_key(qtbot, Qt.Key.Key_Escape)  # Esc: the measured value stays, the sketch stays open (U9, U27)
    settle(qtbot, canvas)
    ed = editor(session)
    assert not box.isVisible() and session.mode == "sketch" and ed.tool_id == "dimension"
    assert ed.sketch.dimensions["d1"].value == pytest.approx(40, abs=0.5) and ed.sketch.entities["L1"].length == pytest.approx(40, abs=0.5)
    key(qtbot, window, Qt.Key.Key_Escape)
    # Name=value makes a user parameter and the dimension reads fx:
    centre = text_centre(window, "d1")
    qtbot.mouseDClick(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, centre)
    settle(qtbot, canvas)
    box = open_box(window)
    type_text(qtbot, "width=2 in")
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas)
    ed = editor(session)
    assert "width" in session.document.parameters and session.document.parameters.value("width") == pytest.approx(50.8)
    assert ed.sketch.dimensions["d1"].expr == "width" and ed.sketch.entities["L1"].length == pytest.approx(50.8, abs=1e-6)
    assert painter(window).text_for(ed.sketch.dimensions["d1"]) == "fx: 50.8"
    # the second line: an unknown name keeps the box open with a plain message, then an expression over d1
    ed = place_dimension(qtbot, window, canvas, session, (-40, 20), (-40, 32))
    box = open_box(window)
    type_text(qtbot, "foo")
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas)
    assert box.isVisible(), "an unknown name must keep the box open"
    message = full_status(window)
    # the whole sentence, the box's own advice after the evaluator's words: the box knows the refusal by its code (E6a)
    assert message == "foo is not a parameter or dimension name. Type a value, a dimension's name or Name=value to make a parameter", message
    assert box.selectedText() == box.text()  # ready to be replaced
    # Name=value with an unknown name: the same whole sentence, and no parameter is made (E6a's review, blocker 2)
    type_text(qtbot, "Wide=foo")
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas)
    assert box.isVisible() and "Wide" not in session.document.parameters
    message = full_status(window)
    assert message == "foo is not a parameter or dimension name. Type a value, a dimension's name or Name=value to make a parameter", message
    type_text(qtbot, "d1 / 2")
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas)
    ed = editor(session)
    assert not box.isVisible() and ed.sketch.entities["L2"].length == pytest.approx(25.4, abs=1e-6) and ed.sketch.dimensions["d2"].expr == "d1 / 2"
    # clicking another dimension's text inserts its name
    key(qtbot, window, Qt.Key.Key_Escape)
    qtbot.mouseDClick(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, text_centre(window, "d2"))
    settle(qtbot, canvas)
    box = open_box(window)
    type_text(qtbot, "2 * ")
    click(qtbot, canvas, text_centre(window, "d1"))
    assert box.isVisible() and box.text() == "2 * d1", box.text()
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas)
    ed = editor(session)
    assert ed.sketch.entities["L2"].length == pytest.approx(101.6, abs=1e-6)
    # a unit alone
    qtbot.mouseDClick(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, text_centre(window, "d2"))
    settle(qtbot, canvas)
    box = open_box(window)
    type_text(qtbot, "1 in")
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas)
    assert editor(session).sketch.entities["L2"].length == pytest.approx(25.4, abs=1e-6)


def test_tab_locks_a_typed_value_with_a_padlock_shift_tab_goes_back_and_ctrl_z_undoes_the_typing_only(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-50, -10), (-10, -10)], window=window)
    ed = place_dimension(qtbot, window, canvas, session, (-30, -10), (-30, 5))
    box = open_box(window)
    history = session.undo.labels()
    original = box.text()
    focused_key(qtbot, Qt.Key.Key_Tab)  # nothing typed: no lock
    assert not box.locked and not box.padlock.isVisible() and box.isVisible()
    type_text(qtbot, "55")
    focused_key(qtbot, Qt.Key.Key_Tab)
    assert box.locked and box.padlock.isVisible()

    def padlock_reds() -> set[int]:
        shot = window.screen().grabWindow(window.winId()).toImage()
        ratio = canvas.devicePixelRatioF()
        centre = box.padlock.mapTo(window, box.padlock.rect().center())
        return {(shot.pixelColor(round((centre.x() + dx) * ratio), round((centre.y() + dy) * ratio)).red()) for dx in range(-5, 6) for dy in range(-5, 6)}

    # the screen shows the padlock once the window's next frame lands: a grab at once read the box
    # without it in 3 runs of 4 at JJCAD_TEST_SCREEN=1024x728 (session 3c), so wait up to a second
    try:
        qtbot.waitUntil(lambda: len(padlock_reds()) >= 3, timeout=1000)
    except qtbot.TimeoutError:
        pass  # the assertion below says what is missing
    assert len(padlock_reds()) >= 3, "the padlock glyph is drawn beside the box"
    tabs = []
    box.tabbed.connect(tabs.append)
    focused_key(qtbot, Qt.Key.Key_Backtab)  # Shift+Tab goes back (U10)
    assert tabs == [False]
    focused_key(qtbot, Qt.Key.Key_Z, CTRL)  # the field's own undo: the typing goes, the sketch's stack is untouched
    assert box.text() == original and session.undo.labels() == history
    assert box.isVisible() and session.mode == "sketch"
    type_text(qtbot, "55")
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas)
    ed = editor(session)
    assert ed.sketch.entities["L1"].length == pytest.approx(55, abs=1e-6) and not box.padlock.isVisible()
    key(qtbot, window, Qt.Key.Key_Escape)


def test_tool_letters_typed_into_the_box_stay_letters_and_open_no_tool_or_search(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-50, -10), (-10, -10)], window=window)
    ed = place_dimension(qtbot, window, canvas, session, (-30, -10), (-30, 5))
    box = open_box(window)
    before = toolbar_pixels(window, canvas)
    type_text(qtbot, TOOL_LETTERS)
    assert box.text() == TOOL_LETTERS and box.isVisible()
    assert window.command_search is None and ed.tool_id == "dimension" and ed.linetype == "normal"
    after = toolbar_pixels(window, canvas)
    assert after == before, "the toolbar changed: a tool letter was taken as a command"
    focused_key(qtbot, Qt.Key.Key_Escape)
    assert not box.isVisible() and session.mode == "sketch" and ed.tool_id == "dimension"
    key(qtbot, window, Qt.Key.Key_Escape)


def test_finish_hides_the_dimensions_until_the_browser_shows_them_and_a_double_click_reopens_one_outside_the_sketch(window, canvas, session, qtbot):
    """Reference 1 and 10.2 (session 4f fix 3, the session 4e review's
    `step_16_finished`): a finished sketch shows no dimensions until its
    Browser right-click Show Dimensions turns them on, saved with the file;
    then a double-click on one reopens its value box from the model
    workspace, and the same entry hides them again. The palette's own Show
    Dimensions (inside the sketch) is apart from it."""
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-50, -10), (-10, -10)], window=window)
    ed = place_dimension(qtbot, window, canvas, session, (-30, -10), (-30, 5))
    box = open_box(window)
    focused_key(qtbot, Qt.Key.Key_Escape)
    key(qtbot, window, Qt.Key.Key_Escape)
    assert ed.tool is None
    session.invoke("sketch.finish")
    settle(qtbot, canvas)
    assert session.mode == ""
    session.run("view.top")  # Finish restored the saved camera; look down on the plane so the text is on screen
    canvas.scene.zoom(0.5)
    settle(qtbot, canvas)
    # finished: no dimension drawn outside the sketch
    assert not painter(window).external_boxes
    finished, ratio = grab_canvas(window, canvas)
    feature = next(f for f in session.document.features if f.name == "Sketch1")
    assert feature.params["options"]["show_dimensions"] is True  # the palette's own, inside the sketch
    # the Browser's right-click menu: Show Dimensions, unchecked; on draws the text outside the sketch
    browser = window.region("browser")
    item = browser.sketch_item("Sketch1")
    row = browser.tree.visualItemRect(item)
    browser.tree.customContextMenuRequested.emit(row.center())
    menu = browser.context_menu
    assert isinstance(menu, QMenu) and [a.text() for a in menu.actions()] == ["Edit Sketch", "Show Dimensions", "Export DXF"]  # Export DXF: chunk 6 X5
    show = menu.actions()[1]
    assert show.isCheckable() and not show.isChecked()
    qtbot.waitUntil(lambda: menu.isVisible(), timeout=2000)
    qtbot.mouseClick(menu, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, menu.actionGeometry(show).center())
    settle(qtbot, canvas)
    assert feature.params["options"]["show_dimensions_outside"] is True and session.dirty
    boxes = painter(window).external_boxes
    assert ("Sketch1", "d1") in boxes, boxes
    rect = boxes[("Sketch1", "d1")]
    assert canvas.rect().contains(rect.toRect()), (rect, canvas.rect())
    image, ratio = grab_canvas(window, canvas)
    assert text_pixels(image, ratio, rect) >= 20 and text_pixels(finished, ratio, rect) == 0
    centre = rect.center().toPoint()
    qtbot.mouseDClick(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, centre)
    settle(qtbot, canvas)
    box = open_box(window)
    assert session.mode == ""  # editing from the model workspace, the sketch stays closed (10.2)
    type_text(qtbot, "45")
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas)
    assert not box.isVisible(), full_status(window)
    assert feature.params["dimensions"][0]["value"] == pytest.approx(45)
    assert session.document.sketches["Sketch1"].sketch.entities["L1"].length == pytest.approx(45, abs=1e-6)
    assert session.undo.labels()[0][-1] == "Set d1 (Sketch1)"
    # the same entry, checked now; off hides the text outside the sketch
    browser.tree.customContextMenuRequested.emit(row.center())
    menu = browser.context_menu
    show = menu.actions()[1]
    assert show.isCheckable() and show.isChecked()
    qtbot.waitUntil(lambda: menu.isVisible(), timeout=2000)
    qtbot.mouseClick(menu, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, menu.actionGeometry(show).center())
    settle(qtbot, canvas)
    assert feature.params["options"]["show_dimensions_outside"] is False and session.dirty
    assert not painter(window).external_boxes
    image, ratio = grab_canvas(window, canvas)
    assert text_pixels(image, ratio, rect) == 0
    browser.tree.customContextMenuRequested.emit(row.center())
    menu = browser.context_menu
    assert not menu.actions()[1].isChecked()
    menu.close()


def test_the_keyboard_goes_back_to_the_canvas_when_the_box_closes_so_a_tool_key_still_works_with_the_parameters_table_open(window, canvas, session, qtbot):
    """p2c3 step 10: with the Change Parameters dock open, Enter in the dimension box
    left the keyboard on the table, so the next D went into a cell instead of starting
    the Dimension tool. Since F10 the table is a dialog that holds the window while it is
    open, so it is closed (OK) before the dimension, a row still current in it."""
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-50, -10), (-10, -10)], window=window)
    session.invoke("parameters.change")
    qtbot.waitUntil(lambda: window.dialog_visible("parameters"))
    table = window.region("parameters").tree
    table.setCurrentItem(table.topLevelItem(0))  # a row the table remembers, as after an edit
    qtbot.mouseClick(window.region("parameters").ok_button, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: not window.dialog_visible("parameters"))
    ed = place_dimension(qtbot, window, canvas, session, (-30, -10), (-30, 5))
    box = open_box(window)
    type_text(qtbot, "45")
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas)
    assert not box.isVisible() and ed.sketch.entities["L1"].length == pytest.approx(45, abs=1e-6)
    assert QApplication.focusWidget() is canvas, QApplication.focusWidget()
    key(qtbot, window, Qt.Key.Key_Escape)  # the Dimension tool that stayed after the placement
    assert ed.tool is None
    key(qtbot, window, Qt.Key.Key_D)
    assert ed.tool_id == "dimension", (ed.tool_id, QApplication.focusWidget())  # the key reached the sketch, not the table
    assert table.state() != table.State.EditingState
    key(qtbot, window, Qt.Key.Key_Escape)
    # Esc in the box: the same
    qtbot.mouseDClick(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, text_centre(window, "d1"))
    settle(qtbot, canvas)
    box = open_box(window)
    table.setCurrentItem(table.topLevelItem(0))
    box.setFocus()
    focused_key(qtbot, Qt.Key.Key_Escape)
    assert not box.isVisible() and QApplication.focusWidget() is canvas


def test_edit_dimension_when_created_is_a_palette_check_box_saved_in_preferences(window, canvas, session, qtbot, tmp_path):
    from jjcad.core.preferences import Preferences

    session.preferences = Preferences(tmp_path / "preferences.json")
    assert session.preferences.get("edit_dimension_when_created") is True
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-50, -10), (-10, -10)], window=window)
    palette = window.region("sketch_palette")
    qtbot.waitUntil(lambda: window.dock_visible("sketch_palette"))
    check = palette.box("edit_dimension_when_created")
    assert check.isChecked() and check.text() == "Edit dimension when created"
    qtbot.mouseClick(check, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(8, check.height() // 2))
    assert not check.isChecked() and session.preferences.get("edit_dimension_when_created") is False
    saved = json.loads((tmp_path / "preferences.json").read_text(encoding="utf-8"))
    assert saved["edit_dimension_when_created"] is False
    ed = place_dimension(qtbot, window, canvas, session, (-30, -10), (-30, 5))
    assert "d1" in ed.sketch.dimensions and not value_box(window).is_open  # placed, no box
    key(qtbot, window, Qt.Key.Key_Escape)
    qtbot.mouseClick(check, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(8, check.height() // 2))
    assert check.isChecked() and session.preferences.get("edit_dimension_when_created") is True
    assert is_background((0, 0, 0)) is not None and pixel is not None and has_colour_near is not None  # helpers kept for readers


def test_name_equals_value_naming_another_dimension_is_refused_and_changes_nothing(window, canvas, session, qtbot):
    """Item E5c's review, major 1: d1=5 typed in d2's box names a dimension, not a new parameter. The box refuses it
    with the words the parameter's own check gave (S84), stays open with its text ready to be replaced, and neither
    dimension, the parameters nor the undo list changes (Set Parameter, which the box runs for Name=value, would set
    d1 itself)."""
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-50, -10), (-10, -10)], window=window)  # L1, 40
    draw_lines(qtbot, canvas, session, [(-50, 20), (-30, 20)], window=window)  # L2, 20
    place_dimension(qtbot, window, canvas, session, (-30, -10), (-30, 5))
    open_box(window)
    focused_key(qtbot, Qt.Key.Key_Escape)  # d1 keeps its measured value
    settle(qtbot, canvas)
    place_dimension(qtbot, window, canvas, session, (-40, 20), (-40, 32))  # d2 on L2
    box = open_box(window)
    ed = editor(session)
    depth, d1_expr, lengths = session.undo.depth, ed.sketch.dimensions["d1"].expr, [ed.sketch.entities[i].length for i in ("L1", "L2")]
    type_text(qtbot, "d1=5")
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas)
    assert box.isVisible() and box.selectedText() == box.text(), "a refused Name=value keeps the box open"
    assert full_status(window) == "A parameter named d1 already exists (it is a dimension)", full_status(window)
    ed = editor(session)
    assert ed.sketch.dimensions["d1"].expr == d1_expr and "d1" not in session.document.parameters
    assert [ed.sketch.entities[i].length for i in ("L1", "L2")] == pytest.approx(lengths) and session.undo.depth == depth
    focused_key(qtbot, Qt.Key.Key_Escape)
    key(qtbot, window, Qt.Key.Key_Escape)
