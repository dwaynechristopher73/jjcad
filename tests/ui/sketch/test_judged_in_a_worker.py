"""Phase 2.5 item E14, decision 481 (queue row Q28; the ``hamilton`` subagent's FAIL of session PP40, row 1): on a sketch
piece too large to count at each change, the window's new constraint, new dimension and Toggle Driving are judged by
that piece's own count in a worker (the ``sketch.judge`` job on the Job class, architecture rule 12), the status bar
saying so with Cancel beside it; the window stays live (the view moves and redraws) and the sketch takes no other edit
meanwhile; the answer keeps, makes driven or refuses as below the bound; Cancel leaves the sketch as it was. The bound
is set to 1 so a free four-line outline stands for a large one. QTest input on the real window; what is seen is judged
on screen grabs of the status bar and the canvas."""

from __future__ import annotations

from types import SimpleNamespace

from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QApplication

from jjcad.core.sketch import solve as solve_module
from jjcad.plugins.sketch import controller as ctl
from tests.ui.sketch.conftest import at, click, full_status, grab_canvas, is_sketch_blue, key, move_to, settle, start_sketch_on_xy, toolbar_run, typed
from tests.ui.sketch.test_chunk6b_empty_home import wheel
from tests.ui.sketch.test_count_freedoms import drawn_share, offer_drawn
from tests.ui.sketch.test_sketch_chunk3_dimension_tool import choose, right_click
from tests.ui.sketch.test_sketch_chunk3_dimensions import painter

CHECKING = "Checking Horizontal against a piece of 4 curves"
HELD = "Wait for the check of Horizontal to finish, or Cancel it"


def free_outline(session) -> None:
    """A free closed outline of four lines, none level or upright, left of and below the origin (clear of the sample
    body the sketch fixture opens on): L1 from (-45, -30) to (-25, -28), then L2, L3 and L4 back to L1's start."""
    typed(session, "sketch.line", {"points": [{"at": [-45.0, -30.0]}, {"at": [-25.0, -28.0]}]})
    typed(session, "sketch.line", {"points": [{"at": [-25.0, -28.0], "joins": "L1.end"}, {"at": [-23.0, -12.0]}]})
    typed(session, "sketch.line", {"points": [{"at": [-23.0, -12.0], "joins": "L2.end"}, {"at": [-44.0, -14.0]}]})
    typed(session, "sketch.line", {"points": [{"at": [-44.0, -14.0], "joins": "L3.end"}, {"at": [-45.0, -30.0], "joins": "L1.start"}]})


def opened(qtbot, window, canvas, session, monkeypatch):
    """The bound at 1, the sketch open with the free outline, every piece of it past the bound."""
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", 1)
    ed = start_sketch_on_xy(qtbot, canvas, session)
    free_outline(session)
    settle(qtbot, canvas, 3)
    assert ed.report.uncounted == 4, ed.report.uncounted
    return ed


def held_job(monkeypatch, session) -> SimpleNamespace:
    """``session.jobs.start`` answering a job that stays unfinished until the test ends it (its kind and params kept)."""
    job = SimpleNamespace(id="held", kind="", params={}, done=False, result=None, message="", state="running", progress=None, error=None, starts=0)

    def cancel() -> None:
        job.done, job.state, job.message = True, "cancelled", "The sketch.judge job was cancelled."

    job.cancel = cancel

    def start(kind, params=None, **_options):
        job.kind, job.params = kind, dict(params or {})
        job.starts += 1
        return job

    monkeypatch.setattr(session.jobs, "start", start)
    return job


def cancel_drawn(window, qtbot):
    """The status bar's Cancel, drawn beside its sentence, polled for up to a second: the check's poll offers it again
    on its next tick once a refusal's sentence took it (a grab is polled for a change, the UI rules)."""
    for _ in range(10):
        try:
            return offer_drawn(window, "Cancel")
        except AssertionError:
            qtbot.wait(100)
    return offer_drawn(window, "Cancel")


def horizontal_on_l1(qtbot, window, canvas, session) -> None:
    """The Horizontal/Vertical tool from the toolbar, then a click on L1's middle."""
    toolbar_run(qtbot, window, "sketch.constraint.horizontal_vertical")
    QApplication.instance().processEvents()
    click(qtbot, canvas, at(canvas, session, -35.0, -29.0))


def test_horizontal_picked_on_a_line_past_the_bound_is_checked_in_a_worker_and_added(window, canvas, session, qtbot, monkeypatch):
    """Before: refused at once with "Already satisfied by the existing constraints, so nothing was added", untrue."""
    ed = opened(qtbot, window, canvas, session, monkeypatch)
    before = set(ed.sketch.constraints)
    horizontal_on_l1(qtbot, window, canvas, session)
    assert full_status(window).startswith(CHECKING), full_status(window)
    offer_drawn(window, "Cancel")
    qtbot.waitUntil(lambda: bool(set(ed.sketch.constraints) - before), timeout=90000)
    (added,) = set(ed.sketch.constraints) - before
    line = ed.sketch.entities["L1"]
    assert ed.sketch.constraints[added].type == "horizontal" and abs(line.start[1] - line.end[1]) < 1e-6, (ed.sketch.constraints[added], line)
    settle(qtbot, canvas, 3)
    y = line.start[1]
    level = drawn_share(window, canvas, session, qtbot, (line.start[0] + 2.0, y), (line.end[0] - 2.0, y), is_sketch_blue)
    assert level >= 0.75, f"L1 is not drawn level after the check ({level:.2f} of its samples in the sketch blue)"
    assert not full_status(window).startswith("Checking"), full_status(window)
    key(qtbot, window, Qt.Key.Key_Escape)


def test_a_dimension_placed_past_the_bound_is_checked_in_a_worker_and_driving(window, canvas, session, qtbot, monkeypatch):
    """Before: judged over-constraining, so the window asked whether to create it driven (and here, answered Cancel,
    made nothing). The question is never asked: nothing sets L2's length."""
    ed = opened(qtbot, window, canvas, session, monkeypatch)
    asked: list[bool] = []
    monkeypatch.setattr(ctl, "DIALOG_ANSWER", lambda: asked.append(True) or False)
    key(qtbot, window, Qt.Key.Key_D)
    click(qtbot, canvas, at(canvas, session, -24.0, -20.0))  # L2's middle
    off = at(canvas, session, -15.0, -19.0)
    move_to(canvas, off)
    settle(qtbot, canvas)
    click(qtbot, canvas, off)
    assert full_status(window).startswith("Checking the dimension d1 against a piece of 4 curves"), full_status(window)
    offer_drawn(window, "Cancel")
    qtbot.waitUntil(lambda: bool(ed.sketch.dimensions) or bool(asked), timeout=90000)
    assert not asked, "the window asked whether to create the dimension driven"
    (dimension,) = ed.sketch.dimensions.values()
    assert dimension.refs == ["L2.start", "L2.end"] and not dimension.driven, dimension
    settle(qtbot, canvas, 3)
    assert "d1" in painter(window).dimension_boxes, "the dimension is not drawn"
    key(qtbot, window, Qt.Key.Key_Escape)


def test_toggle_driving_past_the_bound_is_checked_in_a_worker_and_allowed(window, canvas, session, qtbot, monkeypatch):
    """A driven dimension on L2, Toggle Driving from its right-click menu. Before: refused as over-constraining."""
    ed = opened(qtbot, window, canvas, session, monkeypatch)
    made = typed(session, "sketch.dimension", {"type": "distance", "refs": ["L2.start", "L2.end"], "driven": True, "text": [-15.0, -19.0]})
    settle(qtbot, canvas, 3)
    box = painter(window).dimension_boxes[made["dimension"]]
    menu = right_click(qtbot, canvas, window, QPoint(round(box.center().x()), round(box.center().y())))
    choose(qtbot, canvas, menu, "sketch.toggle_driven")
    assert full_status(window).startswith("Toggle Driving on d1: checking it against a piece of 4 curves"), full_status(window)
    offer_drawn(window, "Cancel")
    qtbot.waitUntil(lambda: not ed.sketch.dimensions[made["dimension"]].driven or "cannot be made driving" in full_status(window), timeout=90000)
    assert not ed.sketch.dimensions[made["dimension"]].driven, full_status(window)


def test_cancel_leaves_the_sketch_as_it_was_and_says_so(window, canvas, session, qtbot, monkeypatch):
    """The check held unfinished, its Cancel clicked on the status bar: nothing added, the sketch as it was, the bar's
    one sentence. Before: there was no check to cancel (the constraint was refused at once)."""
    ed = opened(qtbot, window, canvas, session, monkeypatch)
    job = held_job(monkeypatch, session)
    params = ed.sketch.to_params()
    horizontal_on_l1(qtbot, window, canvas, session)
    assert job.kind == "sketch.judge" and full_status(window).startswith(CHECKING), (job.kind, full_status(window))
    qtbot.mouseClick(offer_drawn(window, "Cancel"), Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: "check was cancelled" in full_status(window), timeout=3000)
    assert full_status(window) == "Horizontal was not added: its check was cancelled, so the sketch is as it was.", full_status(window)
    assert ed.sketch.to_params() == params and session.document.features[-1].params == params
    key(qtbot, window, Qt.Key.Key_Escape)


def test_the_window_answers_input_while_the_check_runs_and_the_sketch_takes_no_other_edit(window, canvas, session, qtbot, monkeypatch):
    """The check held unfinished: a turn of the wheel zooms the view, which redraws; Ctrl+Z is refused in one sentence
    and the sketch is as it was, Cancel still offered; no piece is diagnosed on this thread. The check's answer then
    given (the same function the worker runs): Horizontal added. Before: there was no check (refused at once)."""
    from jjcad.solver.planegcs_backend import PlaneGCSBackend

    ed = opened(qtbot, window, canvas, session, monkeypatch)
    job = held_job(monkeypatch, session)
    diagnosed: list[int] = []
    real = PlaneGCSBackend._diagnose

    def counted(self):
        diagnosed.append(len(self._order))
        return real(self)

    monkeypatch.setattr(PlaneGCSBackend, "_diagnose", counted)
    params = ed.sketch.to_params()
    horizontal_on_l1(qtbot, window, canvas, session)
    assert full_status(window).startswith(CHECKING), full_status(window)
    shot, _ratio = grab_canvas(window, canvas)
    wheel(canvas, qtbot, at(canvas, session, -35.0, -21.0), 2)
    settle(qtbot, canvas, 3)
    after, _ratio = grab_canvas(window, canvas)
    moved = sum(1 for y in range(0, shot.height(), 4) for x in range(0, shot.width(), 4) if shot.pixelColor(x, y) != after.pixelColor(x, y))
    assert moved >= 200, f"the view did not redraw zoomed while the check ran ({moved} sampled pixels changed)"
    key(qtbot, window, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    settle(qtbot, canvas)
    assert full_status(window).startswith(HELD), full_status(window)
    assert ed.sketch.to_params() == params
    cancel_drawn(window, qtbot)
    click(qtbot, canvas, at(canvas, session, -33.5, -13.0))  # the tool still runs: Horizontal picked on L3 too
    assert full_status(window).startswith(HELD) and job.starts == 1, (full_status(window), job.starts)
    assert ed.sketch.to_params() == params
    assert not diagnosed, f"a piece was diagnosed on the window's thread while it was checked: {diagnosed}"
    from jjcad.core.sketch.judgement import judge

    answer = judge(job.params)  # what the worker answers, made here by the test: its own diagnoses are not the window's
    diagnosed.clear()
    job.result, job.state, job.done = answer, "done", True
    qtbot.waitUntil(lambda: any(c.type == "horizontal" for c in ed.sketch.constraints.values()), timeout=3000)
    assert not diagnosed, f"a piece was diagnosed on the window's thread when the check's answer was taken: {diagnosed}"
    key(qtbot, window, Qt.Key.Key_Escape)
