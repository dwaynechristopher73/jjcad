"""Decision 43 (Dwayne, 2026-10-25 and 2026-10-26; P19 as extended; Confirm row U71) on the real window: while a
command dialog needs more room than the Command panel has, the Sketch Palette collapses to its title bar and comes
back expanded when the dialog closes (a palette the user minimized stays minimized), and the six modify dialogs take
a tighter row pitch, so every row and OK and Cancel show at 1366 x 768 without scrolling. Decision 62 (2026-10-27)
makes that hold with the command line strip shown too: while a dialog is open the Command panel's own header folds
into the dock's title bar (the title reads the dialog's name), and the rows take 22 px controls, a 24 px pitch.

QTest clicks on the toolbar, the palette's title bar and the dialog's Cancel, never the real pointer; the verdicts
from screen grabs of the right column. On any screen OK and Cancel are whole and drawn and the form scrolls only when
the column cannot hold it: either every row is whole and drawn with no scroll bar, or the dialog took everything the
column could spare (the palette at its title bar) and the scroll bar holds the rest. Each run writes how many rows
are in view to ``test-output/dialog_fit.txt``, which the Actions run uploads (``screenshots-windows``), so the
runner's own 1024 x 728 count is kept too (pytest shows no print of a passing test).
"""

from __future__ import annotations

import pytest
import shiboken6
from PySide6.QtWidgets import QCheckBox, QFileDialog, QFormLayout, QStyle, QStyleOptionButton

from jjcad.ui.main_window import DOCK_TITLE_HEIGHT
from tests.ui.conftest import OUTPUT_DIR
from tests.ui.sketch.conftest import LEFT, settle, start_sketch_on_xy, toolbar_run
from tests.ui.sketch.test_sketch_chunk4_command_line import grab, lit, turn_on
from tests.ui.sketch.test_sketch_chunk5_pattern import retype
from tests.ui.sketch.test_sketch_window_fits_screen import assert_on_screen, drag_separator_below, shown_whole

MODIFY_DIALOGS = ["sketch.offset", "sketch.mirror", "sketch.pattern.rectangular", "sketch.pattern.circular", "sketch.scale", "sketch.move"]
ROW_SPACING = 2  # the compact 22 px controls 2 px apart: the 24 px pitch (decision 62)


def form_rows(dialog):
    """Each shown row of the dialog's form, top to bottom: its label (None for none) and its field (a row that is a
    layout, Offset's Flip, by its first widget)."""
    rows = []
    for form in dialog.findChildren(QFormLayout):
        for i in range(form.rowCount()):
            field, label = form.itemAt(i, QFormLayout.ItemRole.FieldRole), form.itemAt(i, QFormLayout.ItemRole.LabelRole)
            if field is None:
                continue
            widget = field.widget() or (field.layout().itemAt(0).widget() if field.layout() is not None and field.layout().count() else None)
            if widget is not None and widget.isVisible():
                rows.append((label.widget() if label is not None and label.widget() is not None and label.widget().text() else None, widget))
    return rows


def words_drawn(window, widget) -> bool:
    """A control's words are drawn on the screen: light ones, or for a control that is switched off the theme's dim
    ones (a disabled check box's words since F15, as a disabled field's). A check box's words alone, the style's
    rectangle for its text: its white square would pass for words (F15's review)."""
    image = grab(window, widget)
    if isinstance(widget, QCheckBox):
        option = QStyleOptionButton()
        widget.initStyleOption(option)
        words = widget.style().subElementRect(QStyle.SubElement.SE_CheckBoxContents, option, widget)
        image = image.copy(words)
    if widget.isEnabled():
        return lit(image) > 10
    return sum(1 for x in range(image.width()) for y in range(image.height()) if image.pixelColor(x, y).lightness() > 100) > 10


def collapsed(window, dock) -> bool:
    """A dock drawn as its title bar alone: its body has no height on screen and the title is drawn."""
    return dock.height() <= DOCK_TITLE_HEIGHT + 1 and dock.widget().height() == 0 and lit(grab(window, dock.titleBarWidget())) > 10


def wait_until(qtbot, condition, timeout: int = 1000) -> bool:
    try:
        qtbot.waitUntil(condition, timeout=timeout)
    except Exception:  # noqa: BLE001 - pytest-qt's TimeoutError: the condition never held
        return False
    return True


def a_circle_in_a_sketch(window, canvas, session, qtbot, strip: bool = False):
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_circle((-20.0, -10.0), 4.0)
    ed.commit("Test geometry")
    if strip:
        turn_on(window, qtbot)
    settle(qtbot, canvas, 3)
    qtbot.waitUntil(lambda: window.dock_visible("sketch_palette"))
    return ed


def open_modify_dialog(window, canvas, qtbot, command_id: str):
    on_app_bar = window.region("app_bar").button(command_id)  # Export DXF is on the app bar
    if on_app_bar is not None:
        qtbot.mouseClick(on_app_bar, LEFT)
    else:
        toolbar_run(qtbot, window, command_id)  # the row's icon, or the panel's drop-down (chunk 6b item N22)
    settle(qtbot, canvas, 3)
    dialog = window.region("command_dialogs").active_widget
    assert dialog is not None, f"{command_id} opened no dialog"
    return dialog


@pytest.mark.parametrize(
    "command_id, strip",
    # chunk 6 items X4's Insert DXF, X5's Export DXF, X7's Insert SVG and X8's Export SVG dialogs are held to the same
    # rules (their filled-in fit: tests/ui/sketch/test_insert_dxf.py, test_export_dxf.py, test_insert_svg.py, test_export_svg.py)
    [(c, False) for c in [*MODIFY_DIALOGS, "sketch.insert_dxf", "sketch.export_dxf", "sketch.insert_svg", "sketch.export_svg"]]
    + [("sketch.pattern.rectangular", True), ("sketch.move", True)],
)
def test_a_modify_dialog_shows_its_rows_ok_and_cancel_and_scrolls_only_when_the_column_cannot_hold_it(window, canvas, session, qtbot, command_id, strip, monkeypatch):
    # Insert SVG opens the file selection first ([A6]): answered as cancelled, the dialog stays with its rows
    monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(lambda *_args, **_kwargs: ("", "")))
    a_circle_in_a_sketch(window, canvas, session, qtbot, strip)
    palette, command = window.docks["sketch_palette"], window.docks["command_dialogs"]
    assert not window.dock_minimized("sketch_palette")
    before = (command.height(), palette.height(), palette.widget().height())
    dialog = open_modify_dialog(window, canvas, qtbot, command_id)
    panel = window.region("command_dialogs")
    assert_on_screen(window, qtbot, f"the {command_id} dialog open")
    for button in (dialog.ok, dialog.cancel_button):
        assert shown_whole(window, button) and lit(grab(window, button)) > 20, f"{button.text()} is not wholly in view and drawn"
    # decision 62: the dialog carries one title, the dock's, and the panel's own header takes no room
    title = command.titleBarWidget()
    assert title.label.text() == session.registry.command(command_id).label and lit(grab(window, title.label)) > 10, f"the dock's title reads '{title.label.text()}'"
    assert not panel.header.isVisible(), "the panel's own header is still shown under the dock's title"
    rows = form_rows(dialog)
    whole = [shown_whole(window, field) and (label is None or shown_whole(window, label)) for label, field in rows]
    shown = whole.index(False) if False in whole else len(rows)
    assert not any(whole[shown:]), f"a row below one cut off is in view: {whole}"
    for label, field in rows[:shown]:
        texts = [words_drawn(window, w) for w in (label, field) if w is not None and (w is label or not isinstance(w, QCheckBox) or w.text())]
        assert texts and all(texts), f"the row {label.text() if label else ''} is in view but not drawn"  # a check box with no text: its label
    tops = [(field.mapTo(dialog, field.rect().topLeft()).y(), field.height()) for _label, field in rows]
    gaps = [below - (top + height) for (top, height), (below, _h) in zip(tops, tops[1:])]
    assert all(0 <= gap <= ROW_SPACING + 1 for gap in gaps), f"the rows are {gaps} px apart, not the 24 px pitch's {ROW_SPACING}"
    fields = [field for _label, field in rows if field.inherits("QLineEdit") or field.inherits("QComboBox") or field.inherits("QPushButton")]
    assert all(field.height() <= 22 for field in fields), f"the fields are {sorted({f.height() for f in fields})} px tall, not the compact 22 (decision 62)"
    area = window.available_geometry()
    line = (f"{command_id}{' with the command line strip' if strip else ''}: {shown} of {len(rows)} rows in view on a {area.width()} x {area.height()} screen, "
            f"the palette {'at its title bar' if collapsed(window, palette) else 'open'}")
    print(line)
    OUTPUT_DIR.mkdir(exist_ok=True)
    with open(OUTPUT_DIR / "dialog_fit.txt", "a", encoding="utf-8") as record:
        record.write(line + "\n")
    # the right column as drawn, kept for reading the 22 px rows' 12 px labels by eye (decision 62)
    grab(window, command).save(str(OUTPUT_DIR / f"dialog_fit_{command_id.replace('.', '_')}{'_strip' if strip else ''}.png"))
    scrolls = panel.scroll.verticalScrollBar().isVisible()
    if shown < len(rows):
        # the form scrolls only when the column cannot hold it: the dialog took all the palette could give
        assert scrolls and collapsed(window, palette), f"{shown} of {len(rows)} rows in view while the palette keeps its rows"
    else:
        assert not scrolls, "the form scrolls though every row is in view"
    if area.height() >= 720:  # Dwayne's 1366 x 768 and the runner's 1024 x 728, with the strip shown too (decision 62)
        assert shown == len(rows), f"{shown} of {len(rows)} rows in view at {area.width()} x {area.height()}{' with the command line strip' if strip else ''}"
        if command_id != "sketch.pattern.rectangular" and not strip:  # the one dialog the column holds only with the palette collapsed
            assert not collapsed(window, palette) and lit(grab(window, palette.widget())) > 50, "the palette collapsed for a dialog that fits beside it"
    assert window.capture_layout()["minimized_docks"] == [], "a dock collapsed for a dialog is saved as minimized"
    qtbot.mouseClick(dialog.cancel_button, LEFT)
    settle(qtbot, canvas)
    assert panel.active_widget is None
    assert title.label.text() == "Command" and panel.header.isVisible(), "the dock's own title and the panel's header did not come back"
    back = wait_until(qtbot, lambda: abs(command.height() - before[0]) <= 2 and abs(palette.height() - before[1]) <= 2)
    assert back, f"the column did not come back: {(command.height(), palette.height())} against {before[:2]}"
    assert not window.dock_minimized("sketch_palette") and palette.widget().height() >= before[2] - 2 and lit(grab(window, palette.widget())) > 50, "the palette did not come back with its rows"


def cancel(window, canvas, qtbot, dialog) -> None:
    """Cancel by its button, and wait until the dialog is gone (it is deleted later, and its column given back then)."""
    qtbot.mouseClick(dialog.cancel_button, LEFT)
    settle(qtbot, canvas)
    assert window.region("command_dialogs").active_widget is None
    assert wait_until(qtbot, lambda: not shiboken6.isValid(dialog)), "the dialog was not deleted"
    settle(qtbot, canvas)


def test_a_palette_the_user_minimized_stays_minimized_and_a_panel_with_no_minimize_keeps_its_rows(window, canvas, session, qtbot):
    """With the command line strip shown (Dwayne's setup) and the window 60 px shorter than his screen gives it, where
    the Rectangular Pattern needs more room than the column has beside the palette's least height. At the screen's
    full height it has fitted there since chunk 6b item N22 (the toolbar row and the app bar 27 px lower: the palette
    is squeezed, not minimized), which is decision 43's rule too and would leave nothing here to minimize."""
    a_circle_in_a_sketch(window, canvas, session, qtbot, strip=True)
    window.resize(window.width(), window.height() - 60)
    settle(qtbot, canvas, 3)
    palette = window.docks["sketch_palette"]
    minimize = palette.titleBarWidget().minimize_button
    # a dialog's message line shows while it has a message and takes no room when it has none
    dialog = open_modify_dialog(window, canvas, qtbot, "sketch.pattern.circular")
    assert not dialog.message.isVisible()
    retype(qtbot, dialog.quantity, "0")
    settle(qtbot, canvas)
    assert dialog.message.text() == "Quantity must be 1 or more"
    assert shown_whole(window, dialog.message) and lit(grab(window, dialog.message)) > 20, "the dialog's message is not shown"
    retype(qtbot, dialog.quantity, "3")
    settle(qtbot, canvas)
    assert dialog.message.text() == "" and not dialog.message.isVisible(), "the empty message line still takes its room"
    cancel(window, canvas, qtbot, dialog)
    # minimized by the user before the dialog: still minimized after it
    qtbot.mouseClick(minimize, LEFT)
    settle(qtbot, canvas)
    assert collapsed(window, palette)
    cancel(window, canvas, qtbot, open_modify_dialog(window, canvas, qtbot, "sketch.pattern.rectangular"))
    assert collapsed(window, palette), "a palette the user minimized came back expanded after the dialog"
    # expanded by the user (Change Parameters, which shared the column until F10, is a dialog of its own now)
    qtbot.mouseClick(minimize, LEFT)
    settle(qtbot, canvas)
    assert not collapsed(window, palette)
    dialog = open_modify_dialog(window, canvas, qtbot, "sketch.pattern.rectangular")
    assert collapsed(window, palette)
    # the user's own clicks on the palette's button while the dialog is open make it the user's: expanded, minimized
    qtbot.mouseClick(minimize, LEFT)
    settle(qtbot, canvas)
    assert not collapsed(window, palette)
    qtbot.mouseClick(minimize, LEFT)
    settle(qtbot, canvas)
    assert collapsed(window, palette)
    cancel(window, canvas, qtbot, dialog)
    assert collapsed(window, palette), "the palette the user minimized while the dialog was open came back expanded"


def test_the_rectangular_pattern_keeps_every_row_in_view_when_its_message_line_shows(window, canvas, session, qtbot):
    """Decision 43 with decision 63's message line, with the command line strip shown (Dwayne's setup). Since chunk 6b
    item N22 the Rectangular Pattern's ten rows (eleven since N25's Suppress) fit beside the Sketch Palette's least height with nothing to spare, so
    when a refusal's line showed the form scrolled and its last row was cut (the item's whole run, p2c5 step 15). The
    line's showing gives the dialog its room again: every row whole and no scroll bar, the message, OK and Cancel in
    view; the column comes back when the dialog closes. Real keys in Quantity 1; the verdict from screen grabs."""
    a_circle_in_a_sketch(window, canvas, session, qtbot, strip=True)
    palette, command = window.docks["sketch_palette"], window.docks["command_dialogs"]
    before = (command.height(), palette.height())
    dialog = open_modify_dialog(window, canvas, qtbot, "sketch.pattern.rectangular")
    panel = window.region("command_dialogs")
    retype(qtbot, dialog.quantity[1], "x")
    settle(qtbot, canvas, 3)
    assert dialog.message.text() == "Quantity must be a whole number"
    assert shown_whole(window, dialog.message) and lit(grab(window, dialog.message)) > 20, "the refusal is not in view"
    for button in (dialog.ok, dialog.cancel_button):
        assert shown_whole(window, button) and lit(grab(window, button)) > 20, f"{button.text()} is not wholly in view and drawn with the message shown"
    area = window.available_geometry()
    if area.height() >= 720:  # Dwayne's 1366 x 768 and the runner's 1024 x 728 (decision 62)
        cut = [label.text() if label is not None else "(no label)" for label, field in form_rows(dialog) if not shown_whole(window, field)]
        assert not cut, f"with the message line shown these rows are not wholly in view: {cut}"
        assert not panel.scroll.verticalScrollBar().isVisible(), "the form scrolls once the message line shows"
    retype(qtbot, dialog.quantity[1], "3")
    settle(qtbot, canvas, 3)
    assert dialog.message.text() == "" and not dialog.message.isVisible()
    cancel(window, canvas, qtbot, dialog)
    back = wait_until(qtbot, lambda: abs(command.height() - before[0]) <= 2 and abs(palette.height() - before[1]) <= 2)
    assert back, f"the column did not come back: {(command.height(), palette.height())} against {before}"
    assert not window.dock_minimized("sketch_palette"), "the palette collapsed for the message stayed minimized after the dialog"


@pytest.mark.parametrize("command_id", ["sketch.pattern.rectangular", "sketch.offset"])
def test_a_refusal_shown_while_the_form_is_scrolled_is_in_view_beside_ok_and_cancel(window, canvas, session, qtbot, command_id):
    """Decision 63 (Dwayne, 2026-10-27): a modify dialog's message line sits with OK and Cancel, out of the scrolling
    form, so a refusal is in view however the form is scrolled. The Command panel is made short by a real drag of the
    separator under it, so the form scrolls; the refusal is "Quantity must be a whole number" typed into the
    Rectangular Pattern's Quantity 1 near the form's top, or Offset's OK with no curve picked (Offset's own form, the
    other dialog class); the verdict from a screen grab of the message line."""
    a_circle_in_a_sketch(window, canvas, session, qtbot)
    command = window.docks["command_dialogs"]
    dialog = open_modify_dialog(window, canvas, qtbot, command_id)
    panel = window.region("command_dialogs")
    drag_separator_below(window, command, -240)  # the palette under it takes the room: the panel at its least height, the form scrolls
    settle(qtbot, canvas)
    assert wait_until(qtbot, lambda: panel.scroll.verticalScrollBar().isVisible()), "the form does not scroll after the drag"
    _last_label, last_field = form_rows(dialog)[-1]
    assert not shown_whole(window, last_field), "the form's last row is still wholly in view: the form is not scrolled"
    if command_id == "sketch.offset":
        qtbot.mouseClick(dialog.ok, LEFT)
        expected = "Click a curve to offset; its chain is selected whole"
    else:
        retype(qtbot, dialog.quantity[1], "x")
        expected = "Quantity must be a whole number"
    settle(qtbot, canvas)
    assert dialog.message.text() == expected
    assert shown_whole(window, dialog.message) and lit(grab(window, dialog.message)) > 20, "the refusal is not in view while the form scrolls"
    for button in (dialog.ok, dialog.cancel_button):
        assert shown_whole(window, button), f"{button.text()} went out of view with the message shown"
    cancel(window, canvas, qtbot, dialog)
