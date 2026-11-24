"""Chunk 6b item N26 (decision 270, backlog P33 and A1): Preferences from the profile button at the app bar's right end.

Autodesk's words (the support article "How to change units in Autodesk Fusion"): "Click the profile in the upper right
corner of Fusion. Select Preferences from the drop-down menu. Click Design under Default Units. Change the Default
units for a new design to the desired unit. Choose Apply. Click OK." Real input on the window (the menu's entry by a
click on the open menu, the combo box by a press and the arrow keys, KB B17); verdicts from screen grabs and the Qt
controls' text: the button is drawn at the bar's right end, Apply keeps the dialog and a new design then starts in the
chosen unit (the Browser's Units row on screen), Cancel keeps what was last applied, OK writes and closes.
"""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from jjcad.core.units import Unit
from tests.ui.sketch.conftest import LEFT, choose_in_list, key, settle
from tests.ui.sketch.test_document_units import icon_pixels, row_ink_columns, screen_pixels
from tests.ui.test_menu_ticks import _click_entry


def pick(qtbot, combo, steps: int, expected: str) -> None:
    """Open the list by a press and move ``steps`` entries down (up when negative), Enter (B17, ``choose_in_list``)."""
    assert combo.itemText(combo.currentIndex() + steps) == expected
    choose_in_list(qtbot, combo, expected)


def open_preferences(qtbot, window):
    bar = window.region("app_bar")
    _click_entry(qtbot, bar.button("app.profile_menu"), "app.preferences")
    dialogs = window.region("command_dialogs")
    qtbot.waitUntil(lambda: dialogs.active_command == "app.preferences", timeout=3000)
    return dialogs, dialogs.active_widget


def test_the_profile_button_at_the_app_bars_right_end_opens_preferences_on_default_units(window, canvas, session, qtbot):
    settle(qtbot, canvas)
    bar = window.region("app_bar")
    button = bar.button("app.profile_menu")
    assert button is not None, "no profile button on the app bar"
    right_edge = button.mapTo(window, QPoint(button.width(), 0)).x()
    for other in ("help.shortcuts", "view.layout_menu"):  # the last button of the bar, at the window's right edge
        assert bar.button(other).mapTo(window, QPoint(0, 0)).x() < button.mapTo(window, QPoint(0, 0)).x()
    assert window.width() - 16 <= right_edge <= window.width(), (right_edge, window.width())
    qtbot.waitUntil(lambda: icon_pixels(window, button) >= 20, timeout=1000)  # its icon drawn on screen
    assert [a.text() for a in button.menu().actions()] == ["Preferences"]  # no account entries: JJ CAD has no account

    session.preferences.set("default_design_unit", "cm")  # what Change Active Units' Set as Default writes
    try:
        dialogs, dialog = open_preferences(qtbot, window)
        assert dialog.page_title.text() == "Default Units: Design"
        assert dialog.default_units.currentText() == "Centimeter"  # the same preference, read at the dialog's open
        assert [dialog.default_units.itemText(i) for i in range(dialog.default_units.count())] == ["Centimeter", "Millimeter", "Meter", "Inch", "Foot"]
        for widget in (dialog.page_title, dialog.default_units, dialog.apply_button, dialog.ok, dialog.cancel_button):
            assert widget.isVisible() and row_or_widget_ink(window, widget) > 0, widget.objectName()  # each drawn on screen, none scrolled away
            assert widget.mapTo(window, QPoint(0, widget.height())).y() <= window.height()
    finally:
        session.preferences.set("default_design_unit", "mm")


def row_or_widget_ink(window, widget) -> int:
    """Light pixels (text or strokes) at the widget's place on a screen grab of the window."""
    return icon_pixels(window, widget)


def test_apply_keeps_the_dialog_and_a_new_design_starts_in_the_unit_cancel_keeps_it_ok_writes_and_closes(window, canvas, session, qtbot):
    settle(qtbot, canvas)
    browser = window.region("browser")
    assert browser.units_row.label.text() == "Units: mm"
    mm_text = row_ink_columns(window, browser.units_row)
    try:
        dialogs, dialog = open_preferences(qtbot, window)
        assert dialog.default_units.currentText() == "Millimeter"
        pick(qtbot, dialog.default_units, 2, "Inch")  # Millimeter, Meter, Inch
        assert session.preferences.get("default_design_unit") == "mm"  # nothing written before Apply
        qtbot.mouseClick(dialog.apply_button, LEFT)
        assert session.preferences.get("default_design_unit") == "in"
        assert dialogs.active_command == "app.preferences" and dialogs.active_widget is dialog  # Apply leaves it open
        assert session.document.display_unit is Unit.MM and browser.units_row.label.text() == "Units: mm"  # this design as it was

        pick(qtbot, dialog.default_units, 1, "Foot")
        qtbot.mouseClick(dialog.cancel_button, LEFT)
        assert dialogs.active_command is None
        assert session.preferences.get("default_design_unit") == "in"  # Cancel keeps what was last applied

        key(qtbot, window, Qt.Key.Key_N, Qt.KeyboardModifier.ControlModifier)  # a new design: in inches
        settle(qtbot, canvas)
        assert session.document.display_unit is Unit.INCH
        qtbot.waitUntil(lambda: browser.units_row.label.text() == "Units: in" and 0 < row_ink_columns(window, browser.units_row) < mm_text, timeout=1000)

        dialogs, dialog = open_preferences(qtbot, window)
        assert dialog.default_units.currentText() == "Inch"
        pick(qtbot, dialog.default_units, -2, "Millimeter")
        qtbot.mouseClick(dialog.ok, LEFT)
        assert dialogs.active_command is None and session.preferences.get("default_design_unit") == "mm"  # OK writes and closes
        assert session.document.display_unit is Unit.INCH  # the open design keeps its own unit

        dialogs, dialog = open_preferences(qtbot, window)
        pick(qtbot, dialog.default_units, 3, "Foot")
        QTest.keyClick(QApplication.focusWidget() or window, Qt.Key.Key_Escape)  # Esc closes and writes nothing
        qtbot.waitUntil(lambda: dialogs.active_command is None, timeout=2000)
        assert session.preferences.get("default_design_unit") == "mm"
    finally:
        session.preferences.set("default_design_unit", "mm")


def test_the_recovery_interval_is_drawn_under_general_and_ok_writes_it(window, canvas, session, qtbot):
    """Item E13 (Confirm row U121): Fusion's words, its range of 5 to 120 minutes, its steps of 5; Cancel keeps it."""
    settle(qtbot, canvas)
    dialogs, dialog = open_preferences(qtbot, window)
    spin = dialog.recovery_minutes
    assert dialog.recovery_label.text() == "Automatic recovery backup interval (minutes)" and spin.value() == 5
    for widget in (dialog.recovery_label, spin):
        assert widget.isVisible() and row_or_widget_ink(window, widget) > 0, widget.objectName()
        assert widget.mapTo(window, QPoint(0, widget.height())).y() <= window.height()
    QTest.keyClick(spin, Qt.Key.Key_Up)
    QTest.keyClick(spin, Qt.Key.Key_Up)
    assert spin.value() == 15
    qtbot.mouseClick(dialog.cancel_button, LEFT)
    assert session.preferences.get("recovery_minutes") == 5
    dialogs, dialog = open_preferences(qtbot, window)
    QTest.keyClick(dialog.recovery_minutes, Qt.Key.Key_Up)
    qtbot.mouseClick(dialog.ok, LEFT)
    assert dialogs.active_command is None and session.preferences.get("recovery_minutes") == 10
    for value, kept in (("1", 10), ("900", 90)):  # under the range: back to what it was; past it: the digit is not taken
        dialogs, dialog = open_preferences(qtbot, window)
        dialog.recovery_minutes.selectAll()
        QTest.keyClicks(dialog.recovery_minutes, value)
        qtbot.mouseClick(dialog.ok, LEFT)
        assert session.preferences.get("recovery_minutes") == kept


def test_a_default_unit_the_file_refuses_is_said_on_the_status_bar_and_ok_keeps_the_dialog(window, canvas, session, qtbot, tmp_path):
    """The preferences file cannot be written (its path is a folder): Apply and OK say so in plain words on the
    status bar and the dialog stays, so the choice is not lost without a word at the next launch (N26's review)."""
    settle(qtbot, canvas)
    session.preferences.path = tmp_path  # a folder where the file should be: every write fails
    bar = window.statusBar()
    quiet = sum(1 for r, g, b in screen_pixels(window, bar) if min(r, g, b) >= 150)
    try:
        dialogs, dialog = open_preferences(qtbot, window)
        pick(qtbot, dialog.default_units, 2, "Inch")
        qtbot.mouseClick(dialog.ok, LEFT)
        assert dialogs.active_command == "app.preferences" and dialogs.active_widget is dialog  # OK did not close it
        assert bar.currentMessage().startswith("The preferences were not saved: ") and "could not be written" in bar.currentMessage(), bar.currentMessage()
        qtbot.waitUntil(lambda: sum(1 for r, g, b in screen_pixels(window, bar) if min(r, g, b) >= 150) > quiet + 40, timeout=1000)  # the words drawn on the status bar
        session.preferences.path = tmp_path / "preferences.json"  # a file again: OK writes and closes
        qtbot.mouseClick(dialog.ok, LEFT)
        assert dialogs.active_command is None and session.preferences.save_error == ""
        assert "\"default_design_unit\": \"in\"" in (tmp_path / "preferences.json").read_text(encoding="utf-8")
    finally:
        session.preferences.path = None
        session.preferences.set("default_design_unit", "mm")
