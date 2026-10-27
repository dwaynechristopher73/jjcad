"""Phase 2 chunk 5, Dwayne's finding F2 and decision 53 (session 7b, item D): where the keyboard goes.

F2: with the command line strip shown from the preferences, S pressed on the canvas typed an "s" into the strip
instead of opening the search box (at launch, after Offset's and Mirror's OK), and after Move/Copy's OK Ctrl+Z went
to the strip's own text and left the rotate in place; reproduced by real input in session 7b's item A. Three causes,
measured: Qt gave the window's first focus to the strip (the first control in the Tab order); a click on a toolbar
button gave it to the toolbar row's scroll area, which Qt passed to the strip when the tool started; and a dialog's OK
or Cancel, hidden as the dialog closed, passed it down the Tab order to the strip.

Decision 53: at launch the canvas holds the keyboard; a command typed in the strip that opens no dialog keeps the
strip's keyboard; a command that opens a dialog gives the dialog the keyboard while it is open; when it closes the
keyboard goes back where the command was started, the strip if it was typed there, else the canvas.

Every key here goes to the widget that holds the keyboard (``focused_key``, ``type_text``), as a user's key would,
not to the window, which the suite's ``key`` helper uses and which is why no test met F2; every verdict is a screen
grab: the search box drawn over the canvas, text drawn in the strip's field, geometry drawn or gone.
"""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QApplication

from jjcad.core.registry import registry as global_registry
from jjcad.core.sample import sample_document
from jjcad.core.session import Session
from tests.ui.sketch.conftest import LEFT, at, click, coverage, grab_canvas, has_colour_near, is_sketch_blue, move_to, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk3_value_box import focused_key, type_text
from tests.ui.sketch.test_sketch_chunk4_command_line import grab, lit, strip
from tests.ui.sketch.test_sketch_chunk5_trim import modify_button

CTRL = Qt.KeyboardModifier.ControlModifier
CENTRE, RADIUS = (-25.0, -10.0), 4.0  # C1
COPY_RIM = (25.0 + RADIUS, -10.0)  # C1's mirror image about L1
LINE = ((0.0, -20.0), (0.0, 20.0))  # L1, the mirror line
ON_LINE = (0.0, 7.5)


@pytest.fixture
def session(manager):
    """The sketch UI session with the command line strip shown from the preferences, as Dwayne's file has it."""
    session = Session(global_registry)
    session.preferences.set("show_command_line", True)
    session.set_document(sample_document(global_registry))
    session.undo.clear()
    return session


def search_box_drawn(window, qtbot) -> bool:
    """The S search box is open and drawn: the screen over its rectangle changes when it closes (Esc closes it)."""
    search = window.command_search
    if search is None or not search.isVisible():
        return False
    host = window.canvas_host()
    rect = search.geometry().translated(host.mapTo(window, QPoint(0, 0)))
    screen = window.screen()
    before = screen.grabWindow(window.winId(), rect.x(), rect.y(), rect.width(), rect.height()).toImage()
    focused_key(qtbot, Qt.Key.Key_Escape)
    qtbot.waitUntil(lambda: window.command_search is None, timeout=2000)
    QApplication.instance().processEvents()
    try:
        qtbot.waitUntil(lambda: screen.grabWindow(window.winId(), rect.x(), rect.y(), rect.width(), rect.height()).toImage() != before, timeout=1000)
    except Exception:  # noqa: BLE001 - pytest-qt's TimeoutError: the screen did not change
        return False
    return True


def strip_text_pixels(window) -> int:
    """Light pixels of typed text in the strip's field (the placeholder is drawn dim, below the threshold)."""
    return lit(grab(window, strip(window).field))


def strip_text_appears(window, qtbot, empty: int, timeout_ms: int) -> bool:
    """Whether typed text shows in the strip's field within ``timeout_ms``, polled: a grab straight after a key can
    come before the frame reaches the screen (KB B8)."""
    try:
        qtbot.waitUntil(lambda: strip_text_pixels(window) > empty, timeout=timeout_ms)
    except Exception:  # noqa: BLE001 - pytest-qt's TimeoutError: nothing appeared
        return False
    return True


def make_line_and_circle(qtbot, canvas, session):
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_line(*LINE)  # L1
    ed.commit("Test line")
    ed.sketch.add_circle(CENTRE, RADIUS)  # C1
    ed.commit("Test circle")
    settle(qtbot, canvas, 3)
    return ed


def test_at_launch_with_the_strip_shown_s_on_the_canvas_opens_the_search_box(window, canvas, qtbot):
    assert strip(window).isVisible()
    empty = strip_text_pixels(window)
    focused_key(qtbot, Qt.Key.Key_S)
    assert not strip_text_appears(window, qtbot, empty, 600), "the s went into the command line strip"
    assert search_box_drawn(window, qtbot), "S on the canvas at launch did not open the search box"


def test_after_a_toolbar_dialogs_ok_s_opens_the_search_box_and_ctrl_z_undoes_the_dialogs_step(window, canvas, session, qtbot):
    ed = make_line_and_circle(qtbot, canvas, session)
    click(qtbot, canvas, at(canvas, session, CENTRE[0] + RADIUS, CENTRE[1]))  # C1 selected
    qtbot.mouseClick(modify_button(window, "sketch.mirror"), LEFT)  # Mirror from the toolbar
    dialog = window.region("command_dialogs").active_widget
    assert dialog is not None and ed.tool_id == "mirror"
    click(qtbot, canvas, at(canvas, session, *ON_LINE))  # the mirror line
    qtbot.mouseClick(dialog.ok, LEFT)
    move_to(canvas, at(canvas, session, 30.0, 30.0))
    settle(qtbot, canvas, 3)
    assert ed.tool is None and window.region("command_dialogs").active_widget is None
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, at(canvas, session, *COPY_RIM), is_sketch_blue, 1), "no mirror copy drawn"
    empty = strip_text_pixels(window)
    focused_key(qtbot, Qt.Key.Key_S)
    assert not strip_text_appears(window, qtbot, empty, 600), "after OK the s went into the command line strip"
    assert search_box_drawn(window, qtbot), "after OK, S did not open the search box"
    focused_key(qtbot, Qt.Key.Key_Z, CTRL)  # Ctrl+Z: the mirror undone
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    assert not has_colour_near(image, ratio, at(canvas, session, *COPY_RIM), is_sketch_blue, 1), "after OK, Ctrl+Z did not undo the mirror"


def test_a_command_typed_in_the_strip_keeps_its_keyboard_unless_it_opens_a_dialog_which_gives_it_back_on_ok(window, canvas, session, qtbot):
    ed = make_line_and_circle(qtbot, canvas, session)
    bar = strip(window)
    qtbot.mouseClick(bar.field, LEFT)  # the strip takes the keyboard by a click in it
    empty = strip_text_pixels(window)
    # a draw command typed in the strip: the typed points go to the strip too (AutoCAD's way; departure 35, answer 1)
    for text in ("l", "-45,-25", "-30,-25"):  # the lower left: clear of the ViewCube and the value boxes on the runner's canvas
        type_text(qtbot, text)
        focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas, 2)
    image, ratio = grab_canvas(window, canvas)
    assert ed.tool_id == "line" and coverage(image, ratio, at(canvas, session, -45.0, -25.0), at(canvas, session, -30.0, -25.0)) >= 0.9, "the typed points drew no line"
    focused_key(qtbot, Qt.Key.Key_Escape)  # Esc in the strip ends the Line tool
    # a dialog command typed in the strip: the dialog takes the keyboard while it is open
    type_text(qtbot, "mi")
    focused_key(qtbot, Qt.Key.Key_Return)
    dialog = window.region("command_dialogs").active_widget
    assert dialog is not None and ed.tool_id == "mirror"
    type_text(qtbot, "5")
    assert not strip_text_appears(window, qtbot, empty, 600), "with the Mirror dialog open the typing still went into the strip"
    click(qtbot, canvas, at(canvas, session, CENTRE[0] + RADIUS, CENTRE[1]))  # Objects: C1
    qtbot.mouseClick(dialog.line, LEFT)
    click(qtbot, canvas, at(canvas, session, *ON_LINE))  # Mirror Line: L1
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert ed.tool is None and window.region("command_dialogs").active_widget is None
    # after OK the keyboard is back in the strip: the next alias typed shows there, and Enter runs it
    type_text(qtbot, "l")
    assert strip_text_appears(window, qtbot, empty, 2000), "after the strip's dialog command's OK, the typed alias did not go to the strip"
    focused_key(qtbot, Qt.Key.Key_Return)
    assert ed.tool_id == "line"


def test_a_tool_with_no_dialog_started_from_the_toolbar_leaves_the_keyboard_on_the_canvas(window, canvas, session, qtbot):
    """Break from the toolbar (no dialog) in a new document, as Dwayne's check had it: S still opens the search box, as on
    the canvas, and types nothing into the strip (item A: the toolbar row took the keyboard on the click and Qt passed
    it down the Tab order, to the strip when the timeline is empty)."""
    focused_key(qtbot, Qt.Key.Key_N, CTRL)  # Ctrl+N: a new document, nothing on the timeline
    assert session.document.features == [] and QApplication.activeModalWidget() is None
    ed = make_line_and_circle(qtbot, canvas, session)
    click(qtbot, canvas, at(canvas, session, 40.0, 32.5))  # the canvas holds the keyboard
    qtbot.mouseClick(modify_button(window, "sketch.break"), LEFT)
    assert ed.tool_id == "break"
    # the click leaves the keyboard where it was; which control Qt passed it to when the row took it differs (the strip
    # on Dwayne's screen in item A, a timeline marker in this window), so the holder itself is the check here
    assert QApplication.focusWidget() is canvas, f"a toolbar click took the keyboard to {QApplication.focusWidget()}"
    empty = strip_text_pixels(window)
    focused_key(qtbot, Qt.Key.Key_S)
    assert not strip_text_appears(window, qtbot, empty, 600), "after a toolbar click the s went into the command line strip"
    assert search_box_drawn(window, qtbot), "after a toolbar click, S did not open the search box"


def test_a_click_elsewhere_closes_the_search_box_and_the_clicked_field_keeps_the_keyboard(window, canvas, qtbot):
    """The box gives the keyboard back only when it closes by its own keys; a click on the strip's field leaves it there."""
    focused_key(qtbot, Qt.Key.Key_S)
    assert window.command_search is not None and window.command_search.isVisible()
    empty = strip_text_pixels(window)
    qtbot.mouseClick(strip(window).field, LEFT)  # the box closes as the field takes the keyboard
    qtbot.waitUntil(lambda: window.command_search is None, timeout=2000)
    type_text(qtbot, "l")
    assert strip_text_appears(window, qtbot, empty, 2000), "the clicked strip lost the keyboard when the search box closed"


def test_ctrl_z_and_ctrl_y_in_an_empty_strip_undo_and_redo_the_sketch_and_with_text_typed_the_text(window, canvas, session, qtbot):
    """Decision 64 (Dwayne, 2026-10-27; Confirm row U74): with the command line strip's field empty, Ctrl+Z and Ctrl+Y
    undo and redo the sketch; with text typed in it, they undo and redo the text (the text-entry guard, KB B3). MI typed
    in the strip and the Mirror dialog's OK: the keyboard is back in the strip (decision 53); text typed there and
    Ctrl+Z take the text and leave the mirror copy; then, the field empty, Ctrl+Z takes the copy off the canvas and
    Ctrl+Y puts it back. Every key goes to the widget that holds the keyboard; the verdicts are screen grabs."""
    ed = make_line_and_circle(qtbot, canvas, session)
    bar = strip(window)
    qtbot.mouseClick(bar.field, LEFT)  # the strip takes the keyboard by a click in it
    empty = strip_text_pixels(window)
    type_text(qtbot, "mi")
    focused_key(qtbot, Qt.Key.Key_Return)
    dialog = window.region("command_dialogs").active_widget
    assert dialog is not None and ed.tool_id == "mirror"
    click(qtbot, canvas, at(canvas, session, CENTRE[0] + RADIUS, CENTRE[1]))  # Objects: C1
    qtbot.mouseClick(dialog.line, LEFT)
    click(qtbot, canvas, at(canvas, session, *ON_LINE))  # Mirror Line: L1
    qtbot.mouseClick(dialog.ok, LEFT)
    move_to(canvas, at(canvas, session, 30.0, 30.0))
    settle(qtbot, canvas, 3)
    assert ed.tool is None and window.region("command_dialogs").active_widget is None

    def copy_drawn() -> bool:
        image, ratio = grab_canvas(window, canvas)
        return has_colour_near(image, ratio, at(canvas, session, *COPY_RIM), is_sketch_blue, 1)

    def strip_empty() -> bool:
        try:
            qtbot.waitUntil(lambda: strip_text_pixels(window) <= empty, timeout=2000)
        except Exception:  # noqa: BLE001 - pytest-qt's TimeoutError: the text stayed
            return False
        return True

    assert copy_drawn(), "no mirror copy drawn"
    # text typed in the strip: Ctrl+Z takes the text and leaves the sketch
    type_text(qtbot, "ab")
    assert strip_text_appears(window, qtbot, empty, 2000), "after the strip's dialog command's OK the typing did not go to the strip"
    focused_key(qtbot, Qt.Key.Key_Z, CTRL)
    settle(qtbot, canvas, 3)
    assert strip_empty(), "Ctrl+Z with text typed in the strip did not take the text"
    assert copy_drawn(), "Ctrl+Z with text typed in the strip undid the sketch"
    # the field empty: Ctrl+Z undoes the sketch, Ctrl+Y redoes it, and the strip keeps the keyboard
    focused_key(qtbot, Qt.Key.Key_Z, CTRL)
    settle(qtbot, canvas, 3)
    assert not copy_drawn(), "Ctrl+Z in the empty strip did not take the mirror copy off the canvas"
    focused_key(qtbot, Qt.Key.Key_Y, CTRL)
    settle(qtbot, canvas, 3)
    assert copy_drawn(), "Ctrl+Y in the empty strip did not put the mirror copy back"
    assert QApplication.focusWidget() is bar.field, f"the strip lost the keyboard to {QApplication.focusWidget()}"
