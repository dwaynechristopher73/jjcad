"""The S-key command search (chunk 5), driven by real key presses and clicks.

S opens the box over the canvas with the focus in its field; typing filters
every visible command (the View menu's holder command is hidden); Enter
runs the highlighted row, Up and Down move it, a click on a row runs it,
Esc closes, the focus leaving the field closes. Grey rows are commands that
do not apply now: running one shows the reason in the status bar. Inside a
text field S types an s, as every printable key does (chunk 4 guard).
"""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest

from jjcad.plugins.shell.file_commands import DELETE_LATER
from jjcad.ui.command_search import NO_MATCH
from tests.ui.conftest import add_box, png_to_image

L, W, H = 40, 20, 10


@pytest.fixture
def box(canvas, session):
    add_box(session, size=(L, W, H))
    session.run("view.iso")
    return canvas


def open_search(window, qtbot, where=None):
    QTest.keyClick(where or window, Qt.Key.Key_S)
    search = window.command_search
    assert search is not None and search.isVisible(), "the command search did not open"
    qtbot.waitUntil(lambda: search.field.hasFocus(), timeout=3000)
    return search


def box_in_view(canvas) -> bool:
    w, h = canvas.scene.size()
    reserve = canvas._reserve_px()
    corners = [canvas.scene.project(x, y, z) for x in (0, L) for y in (0, W) for z in (0, H)]
    return all(0 < cx < w and 0 < cy < h - reserve for cx, cy in corners)


def test_s_opens_the_search_over_the_canvas_listing_every_visible_command(box, session, window, qtbot):
    search = open_search(window, qtbot)
    host = window.canvas_host()
    assert search.parentWidget() is host and host.rect().contains(search.geometry())
    assert not search.isWindow() and not search.testAttribute(Qt.WidgetAttribute.WA_NativeWindow)
    listed = [cid for cid, _enabled in search.rows()]
    visible = sorted((s for s in session.registry.commands() if not s.hidden), key=lambda s: (s.label.lower(), s.id))
    assert listed == [s.id for s in visible]
    assert "view.layout_menu" not in listed and "help.search" in listed
    assert dict(search.rows())["edit.delete"] is False and dict(search.rows())["view.fit"] is True
    assert search.current_command() == listed[0]
    search.close_search()
    assert window.command_search is None


def test_typing_filters_and_enter_runs_the_top_match(box, session, window, qtbot):
    canvas = box
    canvas.scene.zoom(3.0)
    assert not box_in_view(canvas)
    search = open_search(window, qtbot)
    QTest.keyClicks(search.field, "fit")
    assert search.field.text() == "fit"
    assert [cid for cid, _e in search.rows()] == ["view.fit"]
    QTest.keyClick(search.field, Qt.Key.Key_Return)
    assert window.command_search is None and not search.is_open
    assert box_in_view(canvas)
    assert session.last_command == "view.fit"


def test_arrow_keys_choose_another_match(box, session, window, qtbot):
    canvas = box
    search = open_search(window, qtbot)
    QTest.keyClicks(search.field, "fr")
    assert [cid for cid, _e in search.rows()] == ["view.fps", "view.front"]  # "Frame rate" then "Front", both label prefixes
    assert search.current_command() == "view.fps"
    QTest.keyClick(search.field, Qt.Key.Key_Down)
    assert search.current_command() == "view.front"
    QTest.keyClick(search.field, Qt.Key.Key_Down)  # stays on the last row
    assert search.current_command() == "view.front"
    QTest.keyClick(search.field, Qt.Key.Key_Up)
    QTest.keyClick(search.field, Qt.Key.Key_Down)
    QTest.keyClick(search.field, Qt.Key.Key_Enter)
    assert window.command_search is None
    assert canvas.scene.camera_direction() == pytest.approx((0, 1, 0), abs=1e-6)  # the front view
    assert not canvas.fps_visible


def test_clicking_a_row_runs_it(box, session, window, qtbot):
    canvas = box
    search = open_search(window, qtbot)
    QTest.keyClicks(search.field, "top")
    rect = search.row_rect("view.top")
    assert rect is not None
    qtbot.mouseClick(search.tree.viewport(), Qt.MouseButton.LeftButton, pos=rect.center())
    assert window.command_search is None
    assert canvas.scene.camera_direction() == pytest.approx((0, 0, -1), abs=1e-6)


def test_escape_closes_without_running_and_no_match_keeps_it_open(box, session, window, qtbot):
    canvas = box
    direction = canvas.scene.camera_direction()
    search = open_search(window, qtbot)
    QTest.keyClicks(search.field, "zzz")
    assert search.rows() == []
    assert search.tree.topLevelItem(0).text(0) == f"{NO_MATCH} 'zzz'"
    QTest.keyClick(search.field, Qt.Key.Key_Return)  # nothing to run: stays open
    assert window.command_search is search and search.is_open
    QTest.keyClick(search.field, Qt.Key.Key_Escape)
    assert window.command_search is None
    assert canvas.scene.camera_direction() == pytest.approx(direction)
    assert session.last_command is None


def test_a_grey_row_shows_the_reason_instead_of_running(box, session, window, qtbot):
    search = open_search(window, qtbot)
    QTest.keyClicks(search.field, "delete")
    assert search.rows() == [("edit.delete", False)]
    QTest.keyClick(search.field, Qt.Key.Key_Return)
    assert window.command_search is None
    assert window.statusBar().currentMessage() == DELETE_LATER


def foreground(canvas) -> float:
    """The share of the view's pixels that are not the background (the decorations left out)."""
    image = png_to_image(canvas.scene.dump(160, 120, decorations=False))
    first = image.pixelColor(0, 0)
    differs = sum(
        max(abs(c.red() - first.red()), abs(c.green() - first.green()), abs(c.blue() - first.blue())) > 24
        for c in (image.pixelColor(x, y) for y in range(image.height()) for x in range(image.width()))
    )
    return differs / (image.width() * image.height())


def test_box_picked_in_the_search_makes_a_box_and_marks_the_design_changed(canvas, session, window, qtbot):
    """Phase 2.5 item E3a: Box has no dialog until Phase 4, and picked in the search it ran its Phase 0 callback
    with the session alone ("Command failed"). It now executes at once on its defaults, as one undo step."""
    assert foreground(canvas) == 0.0 and "*" not in window.windowTitle(), "an empty, unchanged design to start from"
    ready = window.statusBar().currentMessage()
    search = open_search(window, qtbot, canvas)
    QTest.keyClicks(search.field, "box")
    assert search.current_command() == "solid.box"
    QTest.keyClick(search.field, Qt.Key.Key_Return)
    assert window.command_search is None
    qtbot.waitUntil(lambda: foreground(canvas) > 0.02, timeout=1000)  # a box is drawn in the view
    assert canvas.scene.body_count() == 1 and [f.name for f in session.document.features] == ["Box1"]
    assert window.windowTitle().startswith("Untitled*"), "the title marks the design changed"
    assert window.statusBar().currentMessage() == ready and session.undo.labels() == (["Add Box1"], []), "no refusal was shown"
    # Fillet has values the search cannot give: its refusal is a sentence in the status bar, not a "Command failed" box
    search = open_search(window, qtbot, canvas)
    QTest.keyClicks(search.field, "fillet")
    assert search.current_command() == "solid.fillet"
    QTest.keyClick(search.field, Qt.Key.Key_Return)
    assert window.statusBar().currentMessage() == "Fillet: body is missing; edges is missing; radius is missing."
    assert canvas.scene.body_count() == 1 and session.undo.labels() == (["Add Box1"], [])
    QTest.keyClick(canvas, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    qtbot.waitUntil(lambda: foreground(canvas) == 0.0, timeout=1000)  # one Undo takes the box away


def test_the_focus_leaving_the_field_closes_the_box(box, session, window, qtbot):
    canvas = box
    search = open_search(window, qtbot)
    qtbot.mouseClick(canvas, Qt.MouseButton.LeftButton, pos=QPoint(3, 3))  # the canvas takes the focus
    qtbot.waitUntil(lambda: window.command_search is None, timeout=3000)
    assert not search.is_open


def test_s_inside_a_text_field_types_an_s(box, session, window, qtbot):
    QTest.keyClick(window, Qt.Key.Key_Slash, Qt.KeyboardModifier.ControlModifier)
    dialogs = window.region("command_dialogs")
    qtbot.waitUntil(lambda: dialogs.active_command == "help.shortcuts", timeout=3000)
    field = dialogs.active_widget.filter
    field.setFocus()
    qtbot.waitUntil(lambda: field.hasFocus(), timeout=3000)
    QTest.keyClick(field, Qt.Key.Key_S)
    assert field.text() == "s" and window.command_search is None
    rows = dict(dialogs.active_widget.rows())
    assert rows["help.search"] == "S"  # the key is listed with the others
    # and inside the search's own field, S is just another letter
    canvas = box
    canvas.setFocus()
    qtbot.waitUntil(lambda: canvas.hasFocus(), timeout=3000)
    search = open_search(window, qtbot, canvas)
    QTest.keyClicks(search.field, "s")
    assert search.field.text() == "s" and window.command_search is search


def test_opened_with_the_pointer_elsewhere_the_box_sits_in_the_middle_of_the_canvas(box, window, qtbot):
    host = window.canvas_host()
    search = window.show_command_search(host.mapToGlobal(QPoint(-500, -500)))
    assert host.rect().contains(search.geometry())
    assert abs(search.geometry().center().x() - host.rect().center().x()) <= 2
    search.close_search()
    # near the bottom-right corner it is pulled inside
    search = window.show_command_search(host.mapToGlobal(QPoint(host.width() - 10, host.height() - 10)))
    assert host.rect().contains(search.geometry())
    search.close_search()


def test_opening_one_popup_closes_the_other(box, window, qtbot):
    canvas = box
    search = open_search(window, qtbot)
    qtbot.mouseClick(canvas, Qt.MouseButton.RightButton, pos=QPoint(canvas.width() - 190, canvas.height() // 2))
    assert window.command_search is None and not search.is_open
    menu = window.marking_menu
    assert menu is not None and menu.is_open
    QTest.keyClick(canvas, Qt.Key.Key_S)
    assert not menu.is_open and window.marking_menu is None
    assert window.command_search is not None and window.command_search.is_open
