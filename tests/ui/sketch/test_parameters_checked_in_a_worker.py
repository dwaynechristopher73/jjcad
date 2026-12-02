"""Phase 2.5 item E14e, decision 541 (b): a value typed in Change Parameters that moves a sketch piece too large to
count at each change is never solved or diagnosed on the window's thread. The command's own run stops where the
regeneration would solve the piece, a worker solves it (the ``sketch.judge`` job) while the dialog's own line and the
status bar say what is checked, each with a Cancel, and the command runs again with the answer given: a value the piece
cannot meet is refused in the regeneration's own words, one it can meet is built as the worker solved it, and Cancel
leaves the value and the design as they were. The bound is set to 1 so a free four-line outline stands for a large one.
QTest input on the real window and the real dialog; what is seen is judged on screen grabs."""

from __future__ import annotations

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from jjcad.core.sketch import solve as solve_module
from jjcad.plugins.sketch.parameters_panel import EXPR
from tests.ui.sketch.conftest import LEFT, at, full_status, grab_canvas, is_sketch_blue, key, move_to, settle
from tests.ui.sketch.test_chunk6b_empty_home import wheel
from tests.ui.sketch.test_chunk6b_parameters_dialog import open_dialog
from tests.ui.sketch.test_count_freedoms import drawn_share
from tests.ui.sketch.test_judged_in_a_worker import blue_at, cancel_drawn, dimensioned, drawn_blue, held_job, lines_as_drawn, new_places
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
