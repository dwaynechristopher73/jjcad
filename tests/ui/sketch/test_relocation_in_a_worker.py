"""Phase 2.5 item E14d (decisions 534 and 541 (d)): a Move or a Scale whose held pieces include a sketch piece too large
to diagnose at each change runs whole in the ``sketch.judge`` worker, the status bar saying so with Cancel beside it (as
decisions 481 and 524 (c) set the words); the window stays live (the view moves and redraws) and the sketch takes no
other edit meanwhile; the answer makes the move as within the bound; Cancel leaves the sketch as it was. The bound is
set to 1 so a free four-line outline stands for a large one (``test_judged_in_a_worker``'s). QTest input on the real
window; what is seen is judged on screen grabs of the status bar and the canvas."""

from __future__ import annotations

from PySide6.QtCore import Qt

from tests.ui.sketch.conftest import LEFT, at, click, full_status, is_sketch_blue, key, move_to, settle
from tests.ui.sketch.test_chunk6b_empty_home import wheel
from tests.ui.sketch.test_count_freedoms import drawn_share
from tests.ui.sketch.test_judged_in_a_worker import cancel_drawn, held_job, opened
from tests.ui.sketch.test_sketch_chunk5_move import choose_move_type, dialogs, type_field

CHECKING = "Checking the move against a piece of 4 curves"
HELD = "Wait for the check of the move to finish, or Cancel it"


def move_l1_by_five(qtbot, window, canvas, session) -> None:
    """Move/Copy by its key, L1 picked at its middle, Translate, X Distance 5 typed, OK clicked."""
    key(qtbot, window, Qt.Key.Key_M)
    click(qtbot, canvas, at(canvas, session, -35.0, -29.0))
    dialog = dialogs(window).active_widget
    choose_move_type(qtbot, dialog, "Translate")
    type_field(qtbot, dialog, "dx", "5")
    settle(qtbot, canvas, 3)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas)


def counting(monkeypatch) -> list[tuple[str, int]]:
    """Each solve and diagnosis made of a backend of the outline's four lines (on this, the window's, thread)."""
    from jjcad.solver.planegcs_backend import PlaneGCSBackend

    made: list[tuple[str, int]] = []
    real_solve, real_diagnose = PlaneGCSBackend.solve, PlaneGCSBackend._diagnose

    def solve(self, *args, **kwargs):
        made.append(("solve", len(self._order)))
        return real_solve(self, *args, **kwargs)

    def diagnose(self):
        made.append(("diagnose", len(self._order)))
        return real_diagnose(self)

    monkeypatch.setattr(PlaneGCSBackend, "solve", solve)
    monkeypatch.setattr(PlaneGCSBackend, "_diagnose", diagnose)
    return made


def test_a_move_past_the_bound_is_checked_in_a_worker_while_the_window_answers_and_then_made(window, canvas, session, qtbot, monkeypatch):
    """The Move's OK on L1 of the outline past the bound: the bar says the move is checked, with Cancel drawn beside it;
    a turn of the wheel zooms the view, which redraws L1 where the zoomed view puts it; Ctrl+Z is refused in one sentence,
    the sketch as it was; nothing of the outline is solved or diagnosed on the window's thread. The worker's answer
    given (the function the worker runs): L1 moved 5 mm, the bar's words those of a move within the bound, and nothing
    of the outline solved here. Fails first today: the move is made at once on the window's thread, no check runs."""
    ed = opened(qtbot, window, canvas, session, monkeypatch)
    job = held_job(monkeypatch, session)
    made = counting(monkeypatch)
    params = ed.sketch.to_params()
    start = ed.sketch.point("L1.start")
    move_l1_by_five(qtbot, window, canvas, session)
    assert job.kind == "sketch.judge" and full_status(window).startswith(CHECKING), (job.kind, full_status(window))
    cancel_drawn(window, qtbot)
    before = at(canvas, session, -45.0, -30.0), at(canvas, session, -25.0, -28.0)  # L1's ends on the screen
    wheel(canvas, qtbot, at(canvas, session, -35.0, -21.0), 2)
    settle(qtbot, canvas, 3)
    after = at(canvas, session, -45.0, -30.0), at(canvas, session, -25.0, -28.0)
    assert (after[1] - after[0]).manhattanLength() > (before[1] - before[0]).manhattanLength() + 10, (before, after)  # zoomed in
    move_to(canvas, at(canvas, session, -10.0, -45.0))  # the pointer off L1: drawn in its own colour, not the hover's
    settle(qtbot, canvas, 3)
    zoomed = drawn_share(window, canvas, session, qtbot, (-43.0, -29.8), (-27.0, -28.2), is_sketch_blue)
    assert zoomed >= 0.75, f"L1 is not drawn where the zoomed view puts it ({zoomed:.2f} of its samples in the sketch blue)"
    key(qtbot, window, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    settle(qtbot, canvas)
    assert full_status(window).startswith(HELD), full_status(window)
    assert ed.sketch.to_params() == params and job.starts == 1
    assert not [m for m in made if m[1] >= 4], f"the outline was solved or diagnosed on the window's thread while it was checked: {made}"
    from jjcad.core.sketch.judgement import judge

    answer = judge(job.params)  # what the worker answers, made here by the test: its own solves are not the window's
    made.clear()
    job.result, job.state, job.done = answer, "done", True
    qtbot.waitUntil(lambda: ed.sketch.point("L1.start") != start, timeout=3000)
    settle(qtbot, canvas, 3)
    assert ed.sketch.point("L1.start") == (start[0] + 5.0, start[1]), ed.sketch.point("L1.start")
    assert full_status(window).startswith("Moved this line 5 mm along X and 0 mm along Y"), full_status(window)
    assert not [m for m in made if m[1] >= 4], f"the outline was solved or diagnosed on the window's thread when its answer was taken: {made}"
    key(qtbot, window, Qt.Key.Key_Escape)


def test_cancel_leaves_the_sketch_as_it_was_when_a_move_is_checked(window, canvas, session, qtbot, monkeypatch):
    """The Move's check held unfinished, its Cancel clicked on the status bar: nothing moved, the sketch as it was, the
    bar's one sentence. Fails first today: there was no check to cancel (the move was made at once)."""
    ed = opened(qtbot, window, canvas, session, monkeypatch)
    job = held_job(monkeypatch, session)
    params = ed.sketch.to_params()
    move_l1_by_five(qtbot, window, canvas, session)
    assert job.kind == "sketch.judge" and full_status(window).startswith(CHECKING), (job.kind, full_status(window))
    qtbot.mouseClick(cancel_drawn(window, qtbot), Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: "check was cancelled" in full_status(window), timeout=3000)
    assert full_status(window) == "The move was not made: its check was cancelled, so the sketch is as it was.", full_status(window)
    assert ed.sketch.to_params() == params and session.document.features[-1].params == params
    key(qtbot, window, Qt.Key.Key_Escape)


def scale_l1_by_two(qtbot, window, canvas, session):
    """Scale from the toolbar, L1 picked at its middle, Point: L1's start, Scale Factor 2 typed, OK clicked: the dialog."""
    from PySide6.QtWidgets import QApplication

    from tests.ui.sketch.conftest import toolbar_run
    from tests.ui.sketch.test_sketch_chunk3_value_box import type_text

    toolbar_run(qtbot, window, "sketch.scale")
    QApplication.instance().processEvents()
    dialog = dialogs(window).active_widget
    click(qtbot, canvas, at(canvas, session, -35.0, -29.0))
    qtbot.mouseClick(dialog.point, LEFT)
    click(qtbot, canvas, at(canvas, session, -45.0, -30.0))
    qtbot.mouseClick(dialog.factor, LEFT)
    dialog.factor.selectAll()
    type_text(qtbot, "2")
    settle(qtbot, canvas, 3)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas)
    return dialog


def test_a_scale_past_the_bound_is_checked_in_a_worker_and_then_made(window, canvas, session, qtbot, monkeypatch):
    """The reviewer's major (item-check row 3): Scale's OK on L1 of the outline past the bound: the bar says the scale is
    checked, Cancel drawn beside it, the dialog closed, nothing of the outline solved here; the worker's answer given:
    L1 twice as long, the bar's words those of a scale within the bound. Fails first with Scale's OK on ``run_typed``:
    the scale was made at once on the window's thread, no check ran."""
    import math

    ed = opened(qtbot, window, canvas, session, monkeypatch)
    job = held_job(monkeypatch, session)
    made = counting(monkeypatch)
    scale_l1_by_two(qtbot, window, canvas, session)
    assert job.kind == "sketch.judge" and full_status(window).startswith("Checking the scale against a piece of 4 curves"), (job.kind, full_status(window))
    cancel_drawn(window, qtbot)
    assert dialogs(window).active_widget is None
    assert not [m for m in made if m[1] >= 4], f"the outline was solved or diagnosed on the window's thread while it was checked: {made}"
    from jjcad.core.sketch.judgement import judge

    answer = judge(job.params)
    made.clear()
    job.result, job.state, job.done = answer, "done", True
    qtbot.waitUntil(lambda: math.dist(ed.sketch.point("L1.start"), ed.sketch.point("L1.end")) > 30.0, timeout=3000)
    settle(qtbot, canvas, 3)
    assert full_status(window).startswith("Scaled this line by 2 about"), full_status(window)
    assert not [m for m in made if m[1] >= 4], f"the outline was solved or diagnosed on the window's thread when its answer was taken: {made}"
    key(qtbot, window, Qt.Key.Key_Escape)


def test_a_second_ok_while_a_check_runs_is_refused_and_its_dialog_stays(window, canvas, session, qtbot, monkeypatch):
    """The reviewer's major, the tools' held branch: while a Move's check runs, Scale's OK and then another Move's OK are
    each refused in the held sentence, their dialog left open with what was picked, one job started, the sketch as it
    was. Fails first with the held branch closing the dialog as if the check were its own."""
    from tests.ui.sketch.test_sketch_chunk5_move import choose_move_type, type_field

    ed = opened(qtbot, window, canvas, session, monkeypatch)
    job = held_job(monkeypatch, session)
    params = ed.sketch.to_params()
    move_l1_by_five(qtbot, window, canvas, session)
    assert full_status(window).startswith(CHECKING), full_status(window)
    dialog = scale_l1_by_two(qtbot, window, canvas, session)
    assert full_status(window).startswith(HELD) and dialogs(window).active_widget is dialog and job.starts == 1, (full_status(window), job.starts)
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    key(qtbot, window, Qt.Key.Key_M)
    click(qtbot, canvas, at(canvas, session, -33.5, -13.0))  # L3
    move = dialogs(window).active_widget
    choose_move_type(qtbot, move, "Translate")
    type_field(qtbot, move, "dx", "5")
    settle(qtbot, canvas, 3)
    qtbot.mouseClick(move.ok, LEFT)
    settle(qtbot, canvas)
    assert full_status(window).startswith(HELD) and dialogs(window).active_widget is move and job.starts == 1, (full_status(window), job.starts)
    assert ed.sketch.to_params() == params
    key(qtbot, window, Qt.Key.Key_Escape)
