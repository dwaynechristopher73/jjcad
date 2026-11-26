"""Phase 2.5 item E27 (c) on the real window: the three sentences the status bar shows, read as words
(``full_status``) and on the bar's pixels (``text_shown``, the message area's light pixels against the bar before).

Delete Coincident where a Tangent holds a spline's end touching a line's end (S189 (5)); a Move of the line alone after
it, which would part the two ends (S191); a Coincident whose solution closes an arc into a full circle (S190 (2)).
QTest presses, releases and keys on the window, never the real pointer. The refusal of a Tangent between curves that
share no end (item E27 (b)) is never on the bar: the built-in Tangent tool takes no spline (its headless test)."""

from __future__ import annotations

from PySide6.QtCore import Qt

from tests.ui.sketch.conftest import LEFT, NONE, at, click, editor, full_status, key, move_to, settle, start_sketch_on_xy, toolbar_run, typed, typed_line
from tests.ui.sketch.test_sketch_chunk4_command_line import lit
from tests.ui.sketch.test_sketch_chunk5_move import choose_move_type, dialogs, type_field
from tests.ui.sketch.test_sketch_chunk5_status import message_area, text_shown

HELD = "These ends stay together: the Tangent constraint between the line and the spline holds them. Delete it to part the ends."
PARTED = (
    "The Tangent constraint between the line and the spline needs an end of each curve to meet, and they would not after this "
    "edit, so nothing changed. Delete the constraint first, or move both curves at once."
)
CLOSED = "Coincident cannot be added: with the existing constraints it would close this arc into a full circle"
AWAY = (-60.0, 40.0)


def line_and_spline(qtbot, window, canvas, session) -> None:
    """L1 from (-40, -10) to (-10, -10), and a spline from its end, tangent to it (the Spline tool's start on a line's
    end), typed (item E5f)."""
    start_sketch_on_xy(qtbot, canvas, session)
    typed_line(session, (-40.0, -10.0), (-10.0, -10.0))
    typed(session, "sketch.spline", {"points": [{"joins": "L1.end"}, {"at": [5.0, 0.0]}, {"at": [20.0, -5.0]}], "tangent_to": "L1"})
    settle(qtbot, canvas, 3)
    assert [c.type for c in editor(session).sketch.constraints.values()] == ["coincident", "tangent"]


def delete_coincident_at(qtbot, window, canvas, session, ref: str) -> None:
    place = at(canvas, session, *editor(session).sketch.point(ref))
    click(qtbot, canvas, place)
    qtbot.mouseClick(canvas, Qt.MouseButton.RightButton, NONE, place)
    menu = window.marking_menu
    row = next(i for i in menu.list_items if i.spec.id == "sketch.delete_coincident")
    qtbot.mouseClick(menu, LEFT, NONE, row.rect.center())
    move_to(canvas, at(canvas, session, *AWAY))
    settle(qtbot, canvas, 3)


def test_delete_coincidents_sentence_is_on_the_status_bar(window, canvas, session, qtbot):
    line_and_spline(qtbot, window, canvas, session)
    click(qtbot, canvas, at(canvas, session, *AWAY))
    empty = lit(message_area(window))
    assert full_status(window) != HELD
    delete_coincident_at(qtbot, window, canvas, session, "L1.end")
    assert full_status(window) == HELD, full_status(window)
    assert text_shown(window, qtbot, empty, True), "Delete Coincident's sentence is not drawn on the status bar"


def test_the_refusal_of_a_move_that_would_part_the_ends_is_on_the_status_bar(window, canvas, session, qtbot):
    line_and_spline(qtbot, window, canvas, session)
    typed(session, "sketch.delete_coincident", {"point": "L1.end"})  # its sentence stays on the bar until Move starts
    settle(qtbot, canvas, 3)
    click(qtbot, canvas, at(canvas, session, *AWAY))
    key(qtbot, window, Qt.Key.Key_M)
    click(qtbot, canvas, at(canvas, session, -25.0, -10.0))  # the line alone
    dialog = dialogs(window).active_widget
    choose_move_type(qtbot, dialog, "Translate")
    type_field(qtbot, dialog, "dy", "12.5")
    settle(qtbot, canvas, 3)
    assert full_status(window) != PARTED
    empty = lit(message_area(window))  # the bar as Move/Copy left it
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert full_status(window) == PARTED, full_status(window)
    assert text_shown(window, qtbot, empty, True), "the Move's refusal is not drawn on the status bar"
    assert editor(session).sketch.entities["L1"].start == (-40.0, -10.0), "nothing changed"


def test_the_sentence_of_a_coincident_that_would_close_an_arc_is_on_the_status_bar(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    typed_line(session, (20.0, 0.0), (60.0, 0.0))  # L1, drawn first: its start is the joint's pick
    typed(session, "sketch.arc.center", {"points": [{"at": [0.0, 0.0]}, {"joins": "L1.start"}], "sweep": 330.0})  # A1
    settle(qtbot, canvas, 3)
    end = editor(session).sketch.point("A1.end")
    click(qtbot, canvas, at(canvas, session, *AWAY))
    toolbar_run(qtbot, window, "sketch.constraint.coincident", "sketch")
    settle(qtbot, canvas, 3)
    empty = lit(message_area(window))  # the bar as the Coincident tool shows it (the review's note: the tool's own prompt)
    click(qtbot, canvas, at(canvas, session, *end))  # the arc's end, 10 mm short of its start
    click(qtbot, canvas, at(canvas, session, 20.0, 0.0))  # the joint: the line's start is moved onto the arc's end
    settle(qtbot, canvas, 3)
    assert full_status(window) == CLOSED, full_status(window)
    assert text_shown(window, qtbot, empty, True), "the closed arc's sentence is not drawn on the status bar"
    assert len(editor(session).sketch.constraints) == 1, "the Coincident was kept"
