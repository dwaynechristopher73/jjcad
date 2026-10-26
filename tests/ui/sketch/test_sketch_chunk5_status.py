"""Phase 2 chunk 5, Dwayne's finding F5 and decision 57 (session 7c, item 1): a sketch message stays readable.

F5: after Move/Copy Rotate's OK the message naming what turned and the constraints it removed (about 37 words, some
9 s to read) was gone between 3 and 5 s (session 7b's item A by real input): ``_status`` in
``jjcad/plugins/sketch/controller.py`` showed every sketch message for a fixed 4000 ms. Decision 57: a sketch message
stays until the next message replaces it or the next command starts (a tool or command started from the toolbar, a key,
the S search, the strip or the canvas); no timer clears it; the cut-off rest stays in the bar's tooltip (KB B15).

Keys go to the widget that holds the keyboard (``focused_key``, ``type_text``), as a user's key would; the verdicts
are screen grabs of the status bar's message area (light pixels of text on the dark bar).
"""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest

from tests.ui.sketch.conftest import LEFT, at, click, full_status, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk3_value_box import focused_key, type_text
from tests.ui.sketch.test_sketch_chunk4_command_line import lit
from tests.ui.sketch.test_sketch_chunk5_move import RECT, choose_move_type, side_mids
from tests.unit.sketch.conftest import rectangle

CTRL = Qt.KeyboardModifier.ControlModifier
EMPTY = (-60.0, 40.0)  # a click on nothing: the canvas takes the keyboard
READ_WAIT_MS = 8000  # twice the old 4 s timer: F5's message was gone by 5 s


def message_area(window):
    """What is on screen over the status bar's message area: its left half, or less where the permanent labels start
    sooner (the runner's narrower window)."""
    bar = window.statusBar()
    top_left = bar.mapTo(window, QPoint(0, 0))
    width = max(1, min(bar.width() // 2, bar.message_room()))
    return window.screen().grabWindow(window.winId(), top_left.x(), top_left.y(), width, bar.height()).toImage()


def text_shown(window, qtbot, empty: int, shown: bool, timeout_ms: int = 1000) -> bool:
    """Whether the message area shows text (``shown``) or none, polled: a grab straight after a key can come before the
    frame reaches the screen (KB B8)."""
    def check() -> bool:
        count = lit(message_area(window))
        return count > empty + 40 if shown else count <= empty + 10

    try:
        qtbot.waitUntil(check, timeout=timeout_ms)
    except Exception:  # noqa: BLE001 - pytest-qt's TimeoutError: not so within the time
        return False
    return True


def test_rotates_message_is_still_on_screen_8_s_after_ok_and_goes_when_l_starts_the_line_tool(window, canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, canvas, session)
    rectangle(ed.sketch, *RECT)  # L1 to L4 held by Horizontal and Vertical constraints
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    click(qtbot, canvas, at(canvas, session, *EMPTY))  # the canvas holds the keyboard
    empty = lit(message_area(window))
    focused_key(qtbot, Qt.Key.Key_M)  # Move/Copy by its key
    assert ed.tool_id == "move"
    dialog = window.region("command_dialogs").active_widget
    assert dialog is not None and dialog.objectName() == "move_dialog"
    for m in side_mids(*RECT):
        click(qtbot, canvas, at(canvas, session, *m))
    assert sorted(ed.tool.objects) == ["L1", "L2", "L3", "L4"]
    choose_move_type(qtbot, dialog, "Rotate")
    assert ed.tool.move_type == "rotate"
    qtbot.mouseClick(dialog.fields["angle"], LEFT)  # the Angle field takes the keyboard
    focused_key(qtbot, Qt.Key.Key_A, CTRL)
    type_text(qtbot, "30")
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert ed.tool is None and window.region("command_dialogs").active_widget is None
    message = full_status(window)
    assert message.startswith("Rotated 4 objects 30 degrees") and "removed the Horizontal constraints" in message, message
    assert text_shown(window, qtbot, empty, True), "no message drawn in the status bar after OK"
    QTest.qWait(READ_WAIT_MS)
    assert text_shown(window, qtbot, empty, True), f"Rotate's message is gone from the status bar {READ_WAIT_MS / 1000:.0f} s after OK"
    focused_key(qtbot, Qt.Key.Key_L)  # the next command: the Line tool by its key
    assert ed.tool_id == "line"
    assert text_shown(window, qtbot, empty, False), "Rotate's message stayed after L started the Line tool"
