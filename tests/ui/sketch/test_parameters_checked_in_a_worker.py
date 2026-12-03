"""Phase 2.5 item E14e, decision 541 (b): a value typed in Change Parameters that moves a sketch piece too large to
count at each change is never solved or diagnosed on the window's thread. The command's own run stops where the
regeneration would solve the piece, a worker solves it (the ``sketch.judge`` job) while the dialog's own line and the
status bar say what is checked, each with a Cancel, and the command runs again with the answer given: a value the piece
cannot meet is refused in the regeneration's own words, one it can meet is built as the worker solved it, and Cancel
leaves the value and the design as they were. The bound is set to 1 so a free four-line outline stands for a large one.
QTest input on the real window and the real dialog; what is seen is judged on screen grabs."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QApplication

from jjcad.core.sketch import solve as solve_module
from jjcad.plugins.sketch.parameters_panel import EXPR
from tests.ui.sketch.conftest import LEFT, at, full_status, grab_canvas, is_sketch_blue, key, move_to, settle, typed
from tests.ui.sketch.test_chunk6b_empty_home import wheel
from tests.ui.sketch.test_chunk6b_parameters_dialog import open_dialog
from tests.ui.sketch.test_count_freedoms import drawn_share
from tests.ui.sketch.test_judged_in_a_worker import blue_at, cancel_drawn, dimensioned, drawn_blue, enter_value, free_outline, held_job, lines_as_drawn, new_places
from tests.ui.sketch.test_sketch_chunk3_parameters import cell_text, panel, replace_cell


@pytest.fixture
def heavy(monkeypatch):
    """Each solve and each diagnosis of a piece past the bound on this thread, by its diagnosis work."""
    from jjcad.solver.planegcs_backend import PlaneGCSBackend

    calls: list[tuple[str, int]] = []

    def counting(name):
        real = getattr(PlaneGCSBackend, name)

        def counted(self, *args, **kwargs):
            if self.diagnosis_work() > solve_module.COUNT_LIMIT:
                calls.append((name, self.diagnosis_work()))
            return real(self, *args, **kwargs)

        return counted

    for name in ("solve", "diagnose"):
        monkeypatch.setattr(PlaneGCSBackend, name, counting(name))
    return calls


def answer(job, heavy) -> None:
    """The held job's answer, made here by the test (the function the worker runs: its solves are not the window's)."""
    from jjcad.core.sketch.judgement import judge

    result = judge(job.params)
    heavy.clear()
    job.result, job.state, job.done = result, "done", True


def cancel_in_the_dialog(window, qtbot):
    """The dialog's own Cancel, shown and drawn: its label's light pixels on a grab of the screen where it stands."""
    button = panel(window).cancel_button
    assert button.isVisible() and button.text() == "Cancel", (button.isVisible(), button.text())
    lit = 0
    for _ in range(10):
        host = button.window()
        top_left = button.mapTo(host, button.rect().topLeft())
        image = host.screen().grabWindow(host.winId(), top_left.x(), top_left.y(), button.width(), button.height()).toImage()
        lit = sum(min(image.pixelColor(x, y).getRgb()[:3]) >= 150 for x in range(image.width()) for y in range(image.height()))
        if lit >= 30:
            break
        qtbot.wait(100)
    assert lit >= 30, f"no Cancel drawn in the dialog while the value is checked ({lit} light pixels where the button stands)"
    return button


def test_a_value_the_piece_cannot_meet_is_checked_in_a_worker_and_refused_in_the_regenerations_own_words(window, canvas, session, qtbot, monkeypatch, heavy):
    """L2's length dimensioned and its two ends fixed, the sketch finished, 30 typed in the dimension's row of Change
    Parameters. Before: the regeneration solved the piece four times and diagnosed it twice on the window's thread
    (249,702.0 ms at 2,000 segments, S234 (2))."""
    ed, made = dimensioned(qtbot, window, canvas, session, monkeypatch, fixed=True, past=False)
    session.invoke("sketch.finish")
    settle(qtbot, canvas)
    feature = next(f for f in session.document.features if f.name == ed.name)
    today = session.execute("parameters.set", {"name": made, "expression": "30"})  # within the bound: the regeneration's words
    assert not today.ok and ed.name in today.error.message, today
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", 1)
    params, depth, old = feature.params, session.undo.depth, None
    job = held_job(monkeypatch, session)
    heavy.clear()
    open_dialog(window, canvas, qtbot, "solid")
    old = cell_text(window, "model", made, EXPR)
    replace_cell(qtbot, window, "model", made, EXPR, "30")
    checking = f"Checking {made} = 30 against a piece of 4 curves"
    assert job.kind == "sketch.judge" and job.starts == 1, (job.kind, job.starts, panel(window).message.text())
    assert panel(window).message.text().startswith(checking) and full_status(window).startswith(checking), (panel(window).message.text(), full_status(window))
    cancel_in_the_dialog(window, qtbot)
    assert session.held.startswith(f"Wait for the check of {made} = 30 to finish, or Cancel it"), session.held
    assert not heavy, f"the piece was solved or diagnosed on the window's thread while its value was checked: {heavy}"
    assert feature.params == params and cell_text(window, "model", made, EXPR) == old, "the value changed before its check ended"
    answer(job, heavy)
    assert job.result["status"] == "failed", job.result["status"]
    qtbot.waitUntil(lambda: not session.held, timeout=3000)
    QApplication.instance().processEvents()
    assert not heavy, f"the piece was solved or diagnosed on the window's thread when its answer was read: {heavy}"
    assert panel(window).message.text() == today.error.message == full_status(window), (panel(window).message.text(), today.error.message, full_status(window))
    assert not panel(window).cancel_button.isVisible()
    assert feature.params == params and session.undo.depth == depth and cell_text(window, "model", made, EXPR) == old
    assert window.dialog_visible("parameters"), "the dialog closed on a refused value"
    qtbot.mouseClick(panel(window).ok_button, LEFT)
    settle(qtbot, canvas, 3)


def test_cancel_in_the_dialog_leaves_the_value_and_the_design_as_they_were(window, canvas, session, qtbot, monkeypatch, heavy):
    ed, made = dimensioned(qtbot, window, canvas, session, monkeypatch)
    session.invoke("sketch.finish")
    settle(qtbot, canvas)
    feature = next(f for f in session.document.features if f.name == ed.name)
    params, depth = feature.params, session.undo.depth
    built = {eid: e.to_dict() for eid, e in session.document.sketches[ed.name].sketch.entities.items()}
    job = held_job(monkeypatch, session)
    heavy.clear()
    open_dialog(window, canvas, qtbot, "solid")
    old = cell_text(window, "model", made, EXPR)
    replace_cell(qtbot, window, "model", made, EXPR, "20")
    assert job.kind == "sketch.judge" and session.held, (job.kind, panel(window).message.text())
    qtbot.mouseClick(cancel_in_the_dialog(window, qtbot), LEFT)
    qtbot.waitUntil(lambda: not session.held, timeout=3000)
    QApplication.instance().processEvents()
    words = f"{made} was not changed: its check was cancelled, so the design is as it was."
    assert panel(window).message.text() == words == full_status(window), (panel(window).message.text(), full_status(window))
    assert not panel(window).cancel_button.isVisible() and job.starts == 1
    assert feature.params == params and session.undo.depth == depth and cell_text(window, "model", made, EXPR) == old
    assert {eid: e.to_dict() for eid, e in session.document.sketches[ed.name].sketch.entities.items()} == built
    assert not heavy, f"the piece was solved or diagnosed on the window's thread: {heavy}"
    qtbot.mouseClick(panel(window).ok_button, LEFT)
    settle(qtbot, canvas, 3)


def test_the_window_answers_input_while_the_value_is_checked_and_the_answer_is_built(window, canvas, session, qtbot, monkeypatch, heavy):
    """The sketch open, 30 typed for L2's length in Change Parameters, the check held unfinished: Esc closes the dialog,
    a turn of the wheel zooms the view, which redraws; Ctrl+Z is refused in the held sentence; the status bar's Cancel
    is drawn. The answer then given: the value is set and L2 drawn at its new length, nothing of the piece solved on
    this thread, by the regeneration or by the open sketch's own read of it."""
    from jjcad.core.sketch.dimensions import measure

    ed, made = dimensioned(qtbot, window, canvas, session, monkeypatch)
    params = ed.sketch.to_params()
    job = held_job(monkeypatch, session)
    heavy.clear()
    dialog = open_dialog(window, canvas, qtbot, "sketch")
    replace_cell(qtbot, window, "model", made, EXPR, "30")
    checking = f"Checking {made} = 30 against a piece of 4 curves"
    assert job.kind == "sketch.judge" and full_status(window).startswith(checking), (job.kind, full_status(window))
    qtbot.keyClick(dialog, Qt.Key.Key_Escape)
    qtbot.waitUntil(lambda: not window.dialog_visible("parameters"), timeout=2000)
    settle(qtbot, canvas, 3)
    assert session.held and full_status(window).startswith(checking), (session.held, full_status(window))
    before = at(canvas, session, -45.0, -30.0), at(canvas, session, -25.0, -28.0)  # L1's ends on the screen
    wheel(canvas, qtbot, at(canvas, session, -35.0, -21.0), 2)
    settle(qtbot, canvas, 3)
    after = at(canvas, session, -45.0, -30.0), at(canvas, session, -25.0, -28.0)
    assert (after[1] - after[0]).manhattanLength() > (before[1] - before[0]).manhattanLength() + 10, (before, after)  # zoomed in
    move_to(canvas, at(canvas, session, -10.0, -45.0))
    settle(qtbot, canvas, 3)
    zoomed = drawn_share(window, canvas, session, qtbot, (-43.0, -29.8), (-27.0, -28.2), is_sketch_blue)
    assert zoomed >= 0.75, f"L1 is not drawn where the zoomed view puts it ({zoomed:.2f} of its samples in the sketch blue)"
    key(qtbot, window, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    settle(qtbot, canvas)
    assert full_status(window).startswith(f"Wait for the check of {made} = 30 to finish, or Cancel it"), full_status(window)
    assert ed.sketch.to_params() == params
    cancel_drawn(window, qtbot)
    assert not heavy, f"the piece was solved or diagnosed on the window's thread while its value was checked: {heavy}"
    stood = lines_as_drawn(canvas, ed.plane, ed.sketch)
    shot, ratio = grab_canvas(window, canvas)
    answer(job, heavy)
    qtbot.waitUntil(lambda: abs(measure(ed.sketch, ed.sketch.dimensions[made]) - 30.0) < 1e-6, timeout=3000)
    settle(qtbot, canvas, 3)
    assert not session.held and job.starts == 1
    assert not heavy, f"the piece was solved or diagnosed on the window's thread after its answer: {heavy}"
    built = session.document.sketches[ed.name].sketch
    assert abs(measure(built, built.dimensions[made]) - 30.0) < 1e-6, "the regeneration did not build the worker's geometry"
    fresh = new_places(canvas, ed.plane, ed.sketch.entities["L2"], stood)
    assert len(fresh) >= 8, f"L2 at its new length lies where the lines stood before ({len(fresh)} of its places clear of them)"
    assert not any(blue_at(shot, ratio, p) for p in fresh), "a curve was drawn before where L2 now runs"
    drawn = drawn_blue(window, canvas, qtbot, fresh)
    assert drawn >= 0.75 * len(fresh), f"L2 is not drawn at its new length ({drawn} of {len(fresh)} of its new places in the sketch blue)"


# -- item-check round 1 (S262): the other routes to a parameter's value, and the check's other ends -------------------


def fresh_jobs(monkeypatch, session) -> list:
    """``session.jobs.start`` answering a new job each time, unfinished until the test ends it; the jobs in order."""
    from types import SimpleNamespace

    jobs: list = []

    def start(kind, params=None, **_options):
        job = SimpleNamespace(id=f"job{len(jobs)}", kind=kind, params=dict(params or {}), done=False, result=None, message="", state="running", progress=None, error=None)

        def cancel(job=job) -> None:
            job.done, job.state, job.message = True, "cancelled", "The sketch.judge job was cancelled."

        job.cancel = cancel
        jobs.append(job)
        return job

    monkeypatch.setattr(session.jobs, "start", start)
    return jobs


def answer_each(qtbot, session, jobs, heavy, most: int = 6) -> int:
    """Each job the window starts answered as the worker answers it (``judge``, made here: its own solves are taken off
    ``heavy``, which keeps the window's), until the hold ends; how many were answered."""
    from jjcad.core.sketch.judgement import judge

    answered = 0
    while answered < most:
        qtbot.waitUntil(lambda: any(not job.done for job in jobs) or not session.held, timeout=5000)
        waiting = [job for job in jobs if not job.done]
        if not waiting:
            break
        job = waiting[0]
        before = len(heavy)
        result = judge(job.params)
        del heavy[before:]
        job.result, job.state, job.done = result, "done", True
        answered += 1
    QApplication.instance().processEvents()
    return answered


def driven_by_w(qtbot, window, canvas, session, monkeypatch, finished: bool = False):
    """The outline with L2's length dimensioned, the user parameter w holding that length and the dimension reading w,
    all made within the bound; then the bound at 1. The editor, the dimension's id and the length."""
    from jjcad.core.sketch.dimensions import measure

    ed, made = dimensioned(qtbot, window, canvas, session, monkeypatch, past=False)
    length = measure(ed.sketch, ed.sketch.dimensions[made])
    typed(session, "parameters.set", {"name": "w", "expression": f"{round(length, 6)} mm"})
    typed(session, "parameters.set", {"name": made, "expression": "w"})
    if finished:
        session.invoke("sketch.finish")
    settle(qtbot, canvas, 3)
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", 1)
    return ed, made, length


def test_a_name_value_typed_in_a_dimensions_box_for_an_existing_parameter_is_checked_in_a_worker(window, canvas, session, qtbot, monkeypatch, heavy):
    """The reviewer's blocker (row 4) and Mr. Hamilton's FAIL (row 2) of item-check round 1: w=30 typed in the value box
    of a dimension, w an existing parameter moving a piece past the bound, set w at once and solved the piece on the
    window's thread. It is checked in the worker first, then w is set and the dimension reads it."""
    from jjcad.core.sketch.dimensions import measure
    from tests.ui.sketch.test_sketch_chunk3_dimensions import text_centre

    ed, made, length = driven_by_w(qtbot, window, canvas, session, monkeypatch)
    jobs = fresh_jobs(monkeypatch, session)
    heavy.clear()
    enter_value(qtbot, window, canvas, text_centre(window, made), "w=30")
    assert jobs and jobs[0].kind == "sketch.judge" and session.held, (len(jobs), full_status(window))
    assert session.document.parameters["w"]["expr"] == f"{round(length, 6)} mm", "w was set before its check ended"
    assert not heavy, f"the piece was solved on the window's thread while w was checked: {heavy}"
    answer_each(qtbot, session, jobs, heavy)
    qtbot.waitUntil(lambda: abs(measure(ed.sketch, ed.sketch.dimensions[made]) - 30.0) < 1e-6, timeout=3000)
    assert session.document.parameters.value("w") == pytest.approx(30.0) and not session.held
    assert not heavy, f"the piece was solved on the window's thread: {heavy}"
    key(qtbot, window, Qt.Key.Key_Escape)


def test_an_add_row_named_after_an_existing_parameter_is_checked_in_a_worker(window, canvas, session, qtbot, monkeypatch, heavy):
    """The reviewer's blocker (row 4): Change Parameters' Add row named w, an existing parameter, set w at once."""
    from jjcad.core.sketch.dimensions import measure
    from tests.ui.sketch.test_sketch_chunk3_parameters import cell_editor
    from tests.ui.sketch.test_sketch_chunk3_value_box import focused_key, type_text

    ed, made, _length = driven_by_w(qtbot, window, canvas, session, monkeypatch)
    jobs = fresh_jobs(monkeypatch, session)
    open_dialog(window, canvas, qtbot, "sketch")
    p = panel(window)
    heavy.clear()
    qtbot.mouseClick(p.add_button, LEFT)
    QApplication.instance().processEvents()
    cell_editor()
    type_text(qtbot, "w")
    focused_key(qtbot, Qt.Key.Key_Tab)
    qtbot.waitUntil(lambda: p.tree.editing == ("draft", "", EXPR), timeout=2000)
    type_text(qtbot, "30")
    focused_key(qtbot, Qt.Key.Key_Return)
    QApplication.instance().processEvents()
    assert jobs and session.held and p.checking is not None, (len(jobs), p.message.text())
    assert not heavy, f"the piece was solved on the window's thread while w was checked: {heavy}"
    answer_each(qtbot, session, jobs, heavy)
    qtbot.waitUntil(lambda: abs(measure(ed.sketch, ed.sketch.dimensions[made]) - 30.0) < 1e-6, timeout=3000)
    assert session.document.parameters.value("w") == pytest.approx(30.0) and p.draft is None and not heavy, (p.draft, heavy)
    qtbot.mouseClick(p.ok_button, LEFT)
    settle(qtbot, canvas, 3)


def checked_in_the_dialog(qtbot, window, canvas, session, monkeypatch):
    """The finished sketch's d on L2 past the bound, 20 typed in its Change Parameters row with the jobs held: the
    feature, its params as they stood, the dimension's id and the jobs."""
    ed, made = dimensioned(qtbot, window, canvas, session, monkeypatch)
    session.invoke("sketch.finish")
    settle(qtbot, canvas)
    feature = next(f for f in session.document.features if f.name == ed.name)
    jobs = fresh_jobs(monkeypatch, session)
    open_dialog(window, canvas, qtbot, "solid")
    replace_cell(qtbot, window, "model", made, EXPR, "20")
    assert jobs and session.held, (len(jobs), panel(window).message.text())
    return feature, feature.params, made, jobs


def check_over(window, session) -> None:
    from jjcad.plugins.sketch.controller import controller

    p = panel(window)
    assert not session.held and controller(session).judging is None and p.checking is None and not p.cancel_button.isVisible()


def test_a_design_replaced_while_a_value_is_checked_ends_the_check_and_says_so(window, canvas, session, qtbot, monkeypatch):
    """The reviewer's major (row 5): the check's end when its design is replaced had no test (E14b's twin has one)."""
    _feature, _params, made, jobs = checked_in_the_dialog(qtbot, window, canvas, session, monkeypatch)
    session.new_document()
    qtbot.waitUntil(lambda: not session.held, timeout=2000)
    words = f"{made} was not changed: the design changed while it was checked."
    assert jobs[0].state == "cancelled" and full_status(window) == words and panel(window).message.text() == words, (jobs[0].state, full_status(window))
    check_over(window, session)
    assert session.execute("sketch.create", {"plane": "XY"}).ok


def test_a_check_that_did_not_finish_says_so_and_changes_nothing(window, canvas, session, qtbot, monkeypatch):
    feature, params, made, jobs = checked_in_the_dialog(qtbot, window, canvas, session, monkeypatch)
    jobs[0].done, jobs[0].state, jobs[0].message = True, "failed", "The worker stopped."
    qtbot.waitUntil(lambda: not session.held, timeout=2000)
    words = f"{made} was not changed: its check did not finish. The worker stopped."
    assert full_status(window) == words and panel(window).message.text() == words, full_status(window)
    check_over(window, session)
    assert feature.params == params
    qtbot.mouseClick(panel(window).ok_button, LEFT)


def test_a_check_that_cannot_start_says_so_and_holds_nothing(window, canvas, session, qtbot, monkeypatch, caplog):
    ed, made = dimensioned(qtbot, window, canvas, session, monkeypatch)
    session.invoke("sketch.finish")
    settle(qtbot, canvas)
    feature = next(f for f in session.document.features if f.name == ed.name)
    params = feature.params

    def refused(kind, params=None, **_options):
        raise RuntimeError("no worker process could be made")

    monkeypatch.setattr(session.jobs, "start", refused)
    open_dialog(window, canvas, qtbot, "solid")
    replace_cell(qtbot, window, "model", made, EXPR, "20")
    words = f"{made} was not changed: its check could not start, so the design is as it was. Try it again."
    assert panel(window).message.text() == words and full_status(window) == words, (panel(window).message.text(), full_status(window))
    check_over(window, session)
    assert feature.params == params and "could not start" in caplog.text
    qtbot.mouseClick(panel(window).ok_button, LEFT)


def test_the_status_bars_cancel_once_the_dialog_is_closed_leaves_the_value_and_the_design_as_they_were(window, canvas, session, qtbot, monkeypatch):
    feature, params, made, jobs = checked_in_the_dialog(qtbot, window, canvas, session, monkeypatch)
    qtbot.keyClick(window.dialogs["parameters"], Qt.Key.Key_Escape)
    qtbot.waitUntil(lambda: not window.dialog_visible("parameters"), timeout=2000)
    qtbot.mouseClick(cancel_drawn(window, qtbot), LEFT)
    qtbot.waitUntil(lambda: not session.held, timeout=3000)
    words = f"{made} was not changed: its check was cancelled, so the design is as it was."
    assert full_status(window) == words and jobs[0].state == "cancelled", full_status(window)
    check_over(window, session)
    assert feature.params == params


def test_a_parameter_moving_two_sketches_past_the_bound_checks_each_and_sets_the_value_once(window, canvas, session, qtbot, monkeypatch, heavy):
    """The reviewer's major (row 5): a user parameter moving pieces past the bound in two sketches, the second asked
    for by the run that the first's answer let through."""
    from jjcad.core.sketch.dimensions import measure
    from tests.ui.sketch.conftest import start_sketch_on_xy

    first, made_one = dimensioned(qtbot, window, canvas, session, monkeypatch, past=False)
    session.invoke("sketch.finish")
    settle(qtbot, canvas)
    second = start_sketch_on_xy(qtbot, canvas, session)
    free_outline(session)
    made_two = typed(session, "sketch.dimension", {"type": "distance", "refs": ["L2.start", "L2.end"], "text": [-15.0, -19.0]})["dimension"]
    session.invoke("sketch.finish")
    settle(qtbot, canvas)
    length = measure(first.sketch, first.sketch.dimensions[made_one])
    typed(session, "parameters.set", {"name": "w", "expression": f"{round(length, 6)} mm"})
    for made in (made_one, made_two):
        typed(session, "parameters.set", {"name": made, "expression": "w"})
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", 1)
    depth = session.undo.depth
    jobs = fresh_jobs(monkeypatch, session)
    open_dialog(window, canvas, qtbot, "solid")
    heavy.clear()
    replace_cell(qtbot, window, "user", "w", EXPR, "30")
    assert answer_each(qtbot, session, jobs, heavy) == 2, [job.kind for job in jobs]
    built = session.document.sketches
    for name, made in ((first.name, made_one), (second.name, made_two)):
        assert measure(built[name].sketch, built[name].sketch.dimensions[made]) == pytest.approx(30.0, abs=1e-6), name
    assert session.undo.depth == depth + 1 and not heavy, (session.undo.depth, depth, heavy)
    qtbot.mouseClick(panel(window).ok_button, LEFT)


def test_with_automatic_compute_off_the_answer_applies_only_what_apply_took(window, canvas, session, qtbot, monkeypatch, heavy):
    """Mr. Hamilton's FLAG (row 8): the answer applied every waiting cell, those typed during the check too, and dropped
    the checked cell by its key alone, so the same cell typed again while it was checked was lost."""
    from jjcad.plugins.sketch.parameters_panel import COMMENT
    from tests.ui.sketch.conftest import NONE

    ed, made = dimensioned(qtbot, window, canvas, session, monkeypatch)
    session.invoke("sketch.finish")
    settle(qtbot, canvas)
    jobs = fresh_jobs(monkeypatch, session)
    open_dialog(window, canvas, qtbot, "solid")
    p = panel(window)
    qtbot.mouseClick(p.auto, LEFT, NONE, QPoint(8, p.auto.height() // 2))
    assert not p.auto.isChecked()
    replace_cell(qtbot, window, "model", made, EXPR, "20")
    qtbot.mouseClick(p.apply_button, LEFT)
    QApplication.instance().processEvents()
    assert jobs and session.held, p.message.text()
    replace_cell(qtbot, window, "model", made, COMMENT, "typed while checked")
    replace_cell(qtbot, window, "model", made, EXPR, "25")
    answer_each(qtbot, session, jobs, heavy)
    qtbot.waitUntil(lambda: not session.held, timeout=3000)
    value = next(m for m in session.document.model_parameters() if m.name == made)
    assert value.value == pytest.approx(20.0) and value.comment == "", (value.value, value.comment)
    assert p.pending.get(("model", made, EXPR)) == "25" and p.pending.get(("model", made, COMMENT)) == "typed while checked", p.pending
    assert p.apply_button.isEnabled()
    qtbot.keyClick(window.dialogs["parameters"], Qt.Key.Key_Escape)  # closed, what waits kept for the next time


# -- item-check round 2 (S263): the check's ends no test reached ---------------------------------------------------------


def test_an_answer_its_run_does_not_read_ends_the_check_and_says_so(window, canvas, session, qtbot, monkeypatch):
    """An answer filed for a piece that is not the one asked for (here, one that holds none of its curves) is never read:
    the check ends in its sentence rather than asking for the same piece again."""
    feature, params, made, jobs = checked_in_the_dialog(qtbot, window, canvas, session, monkeypatch)
    jobs[0].result, jobs[0].state, jobs[0].done = {"status": "ok", "entities": [], "holding": {}}, "done", True
    qtbot.waitUntil(lambda: not session.held, timeout=3000)
    words = f"{made} was not changed: its check did not finish. Try it again."
    assert full_status(window) == words and panel(window).message.text() == words, (full_status(window), panel(window).message.text())
    check_over(window, session)
    assert feature.params == params and len(jobs) == 1
    qtbot.mouseClick(panel(window).ok_button, LEFT)


def two_sketches_by_w(qtbot, window, canvas, session, monkeypatch):
    """Two finished sketches, each the free outline with L2's length dimensioned, both dimensions reading w, made within
    the bound; then the bound at 1. The two sketches' features."""
    from jjcad.core.sketch.dimensions import measure
    from tests.ui.sketch.conftest import start_sketch_on_xy

    first, made_one = dimensioned(qtbot, window, canvas, session, monkeypatch, past=False)
    session.invoke("sketch.finish")
    settle(qtbot, canvas)
    start_sketch_on_xy(qtbot, canvas, session)
    free_outline(session)
    made_two = typed(session, "sketch.dimension", {"type": "distance", "refs": ["L2.start", "L2.end"], "text": [-15.0, -19.0]})["dimension"]
    session.invoke("sketch.finish")
    settle(qtbot, canvas)
    length = measure(first.sketch, first.sketch.dimensions[made_one])
    typed(session, "parameters.set", {"name": "w", "expression": f"{round(length, 6)} mm"})
    for made in (made_one, made_two):
        typed(session, "parameters.set", {"name": made, "expression": "w"})
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", 1)
    return [f for f in session.document.features if f.type_name == "Sketch"][-2:]


def test_a_later_runs_check_that_cannot_start_says_so_and_changes_nothing(window, canvas, session, qtbot, monkeypatch, heavy, caplog):
    """The first sketch's piece answered, the run that answer lets through asks for the second sketch's, and that job
    cannot start: the check ends in its sentence with the hold lifted and w as it was."""
    features = two_sketches_by_w(qtbot, window, canvas, session, monkeypatch)
    before = [f.params for f in features]
    jobs = fresh_jobs(monkeypatch, session)
    real_start = session.jobs.start

    def start(kind, params=None, **options):
        if jobs:
            raise RuntimeError("no worker process could be made")
        return real_start(kind, params, **options)

    monkeypatch.setattr(session.jobs, "start", start)
    open_dialog(window, canvas, qtbot, "solid")
    expr = session.document.parameters["w"]["expr"]
    replace_cell(qtbot, window, "user", "w", EXPR, "20")
    assert len(jobs) == 1 and session.held, (len(jobs), panel(window).message.text())
    answer_each(qtbot, session, jobs, heavy)
    qtbot.waitUntil(lambda: not session.held, timeout=3000)
    words = "w was not changed: its check could not start, so the design is as it was. Try it again."
    assert full_status(window) == words and panel(window).message.text() == words, (full_status(window), panel(window).message.text())
    check_over(window, session)
    assert session.document.parameters["w"]["expr"] == expr and [f.params for f in features] == before and "could not start" in caplog.text
    qtbot.mouseClick(panel(window).ok_button, LEFT)


def box_with_fixed_ends(qtbot, window, canvas, session, monkeypatch):
    """The outline open with L2's length dimensioned and its two ends fixed (no other length can be met), the bound at 1,
    then the dimension reading w. The editor, the dimension's id and w's expression."""
    from jjcad.core.sketch.dimensions import measure

    ed, made = dimensioned(qtbot, window, canvas, session, monkeypatch, fixed=True)  # the bound at 1 first, as the replay has it
    length = measure(ed.sketch, ed.sketch.dimensions[made])
    typed(session, "parameters.set", {"name": "w", "expression": f"{round(length, 6)} mm"})
    typed(session, "parameters.set", {"name": made, "expression": "w"})
    settle(qtbot, canvas, 3)
    return ed, made, session.document.parameters["w"]["expr"]


def test_a_name_value_the_piece_cannot_meet_is_refused_on_the_bar_after_its_check(window, canvas, session, qtbot, monkeypatch, heavy):
    """The value box's w=30 checked in the worker (w existing, L2's ends fixed): the answer refuses it, so the bar says
    the regeneration's refusal of w and w is as it was; the dimension's own set never runs."""
    from tests.ui.sketch.test_sketch_chunk3_dimensions import text_centre

    ed, made, expr = box_with_fixed_ends(qtbot, window, canvas, session, monkeypatch)
    params = ed.sketch.to_params()
    jobs = fresh_jobs(monkeypatch, session)
    heavy.clear()
    enter_value(qtbot, window, canvas, text_centre(window, made), "w=30")
    assert len(jobs) == 1 and session.held, (len(jobs), full_status(window))
    answer_each(qtbot, session, jobs, heavy)
    qtbot.waitUntil(lambda: not session.held, timeout=3000)
    said_now = full_status(window)
    assert said_now.startswith("w cannot be 30") and "conflicts with the Fix constraints" in said_now, said_now
    assert session.document.parameters["w"]["expr"] == expr and ed.sketch.to_params() == params and len(jobs) == 1
    assert not heavy, heavy


def test_a_name_value_check_cancelled_on_the_bar_leaves_w_and_the_sketch_as_they_were(window, canvas, session, qtbot, monkeypatch):
    from tests.ui.sketch.test_sketch_chunk3_dimensions import text_centre

    ed, made, expr = box_with_fixed_ends(qtbot, window, canvas, session, monkeypatch)
    params = ed.sketch.to_params()
    jobs = fresh_jobs(monkeypatch, session)
    enter_value(qtbot, window, canvas, text_centre(window, made), "w=30")
    assert len(jobs) == 1 and session.held, (len(jobs), full_status(window))
    qtbot.mouseClick(cancel_drawn(window, qtbot), LEFT)
    qtbot.waitUntil(lambda: not session.held, timeout=3000)
    assert full_status(window) == "w was not changed: its check was cancelled, so the design is as it was.", full_status(window)
    assert session.document.parameters["w"]["expr"] == expr and ed.sketch.to_params() == params and len(jobs) == 1
