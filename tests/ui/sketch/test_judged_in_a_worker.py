"""Phase 2.5 item E14, decision 481 (queue row Q28; the ``hamilton`` subagent's FAIL of session PP40, row 1): on a sketch
piece too large to count at each change, the window's new constraint, new dimension and Toggle Driving are judged by
that piece's own count in a worker (the ``sketch.judge`` job on the Job class, architecture rule 12), the status bar
saying so with Cancel beside it; the window stays live (the view moves and redraws) and the sketch takes no other edit
meanwhile; the answer keeps, makes driven or refuses as below the bound; Cancel leaves the sketch as it was. The bound
is set to 1 so a free four-line outline stands for a large one. QTest input on the real window; what is seen is judged
on screen grabs of the status bar and the canvas."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QApplication

from jjcad.core.sketch import solve as solve_module
from jjcad.plugins.sketch import controller as ctl
from tests.ui.sketch.conftest import (
    LEFT,
    at,
    click,
    drag,
    full_status,
    grab_canvas,
    is_sketch_blue,
    key,
    move_to,
    pixel,
    settle,
    start_sketch_on_xy,
    toolbar_run,
    typed,
)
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


def driven_on_l2(session) -> str:
    """A driven distance dimension on L2, its text right of the line: its id."""
    return typed(session, "sketch.dimension", {"type": "distance", "refs": ["L2.start", "L2.end"], "driven": True, "text": [-15.0, -19.0]})["dimension"]


def toggle_from_its_menu(qtbot, window, canvas, dimension: str) -> None:
    """Toggle Driving from the dimension's right-click menu, its text right-clicked."""
    box = painter(window).dimension_boxes[dimension]
    menu = right_click(qtbot, canvas, window, QPoint(round(box.center().x()), round(box.center().y())))
    choose(qtbot, canvas, menu, "sketch.toggle_driven")


def is_text_light(rgb) -> bool:
    """``theme.SKETCH_DIMENSION_TEXT`` (216, 216, 216) on the dark canvas: light and neutral."""
    return min(rgb) >= 170 and max(rgb) - min(rgb) <= 30


def text_width(window, canvas, qtbot, dimension: str) -> int:
    """How wide the dimension's text is drawn on a canvas grab: the span of its light pixels inside its text box (0
    when none is drawn), polled for up to a second for a repaint."""
    width = 0
    for _ in range(11):
        box = painter(window).dimension_boxes.get(dimension)
        image, ratio = grab_canvas(window, canvas)
        xs = (
            [
                x
                for x in range(int(box.left()), int(box.right()) + 1)
                for y in range(int(box.top()), int(box.bottom()) + 1)
                if is_text_light(pixel(image, ratio, QPoint(x, y)))
            ]
            if box is not None
            else []
        )
        width = max(xs) - min(xs) + 1 if xs else 0
        if width:
            break
        qtbot.wait(100)
    return width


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
    move_to(canvas, at(canvas, session, 10.0, -45.0))  # the pointer off L1: drawn in its own colour, not the hover's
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
    key(qtbot, window, Qt.Key.Key_Escape)  # the value box opened over its text on placement: closed, the text read alone
    move_to(canvas, at(canvas, session, -10.0, -45.0))
    settle(qtbot, canvas, 3)
    assert not ctl.controller(session).dimension_box.is_open
    drawn = text_width(window, canvas, qtbot, "d1")
    # on the canvas, driving: drawn narrower than a driven twin of the same value, whose text holds its parentheses
    # (Mr. Hamilton's row 9, S219 (3): a driven text passed the width alone)
    twin = typed(session, "sketch.dimension", {"type": dimension.type, "refs": ["L2.start", "L2.end"], "driven": True, "text": [-12.0, -24.0]})["dimension"]
    settle(qtbot, canvas, 3)
    driven = text_width(window, canvas, qtbot, twin)
    assert 6 <= drawn <= driven - 4, f"the dimension's text is not drawn driving ({drawn} px of text in its box, its driven twin's {driven} px)"
    key(qtbot, window, Qt.Key.Key_Escape)


def test_toggle_driving_past_the_bound_is_checked_in_a_worker_and_allowed(window, canvas, session, qtbot, monkeypatch):
    """A driven dimension on L2, Toggle Driving from its right-click menu. Before: refused as over-constraining."""
    ed = opened(qtbot, window, canvas, session, monkeypatch)
    made = driven_on_l2(session)
    settle(qtbot, canvas, 3)
    driven_width = text_width(window, canvas, qtbot, made)
    toggle_from_its_menu(qtbot, window, canvas, made)
    assert full_status(window).startswith("Toggle Driving on d1: checking it against a piece of 4 curves"), full_status(window)
    offer_drawn(window, "Cancel")
    qtbot.waitUntil(lambda: not ed.sketch.dimensions[made].driven or "cannot be made driving" in full_status(window), timeout=90000)
    assert not ed.sketch.dimensions[made].driven, full_status(window)
    key(qtbot, window, Qt.Key.Key_Escape)  # the right-click selected it: drawn in its own colour once let go
    settle(qtbot, canvas, 3)
    driving_width = text_width(window, canvas, qtbot, made)
    # on the canvas: its parentheses gone, so its text is drawn narrower than the driven one's
    assert 6 <= driving_width <= driven_width - 4, (
        f"the dimension's text is not drawn without its parentheses ({driven_width} px driven, {driving_width} px now)"
    )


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
    before = at(canvas, session, -45.0, -30.0), at(canvas, session, -25.0, -28.0)  # L1's ends on the screen
    wheel(canvas, qtbot, at(canvas, session, -35.0, -21.0), 2)
    settle(qtbot, canvas, 3)
    after = at(canvas, session, -45.0, -30.0), at(canvas, session, -25.0, -28.0)
    assert (after[1] - after[0]).manhattanLength() > (before[1] - before[0]).manhattanLength() + 10, (before, after)  # zoomed in
    move_to(canvas, at(canvas, session, -10.0, -45.0))  # the pointer off L1: drawn in its own colour, not the hover's
    settle(qtbot, canvas, 3)
    # the view redrew while the check ran: L1 is drawn where the zoomed view puts it
    zoomed = drawn_share(window, canvas, session, qtbot, (-43.0, -29.8), (-27.0, -28.2), is_sketch_blue)
    assert zoomed >= 0.75, f"L1 is not drawn where the zoomed view puts it ({zoomed:.2f} of its samples in the sketch blue)"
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


def answer_held(job, monkeypatch=None):
    """The held job's answer, made here by the test (the same function the worker runs), then the job ended done."""
    from jjcad.core.sketch.judgement import judge

    answer = judge(job.params)
    job.result, job.state, job.done = answer, "done", True


def test_while_a_check_runs_a_drag_is_refused_and_the_answer_is_still_taken(window, canvas, session, qtbot, monkeypatch):
    """The review's round 1, blocker 1: drags were not held. Toggle Driving checked (no tool runs, so the canvas is the
    selection's): a drag of L3 and a drag of the dimension's text, by QTest input, each refused in the held sentence;
    L3 is still drawn where it was, the sketch is as it was, and the answer is then taken (d1 driving), never refused as
    a sketch that changed while it was checked."""
    ed = opened(qtbot, window, canvas, session, monkeypatch)
    made = driven_on_l2(session)
    settle(qtbot, canvas, 3)
    job = held_job(monkeypatch, session)
    toggle_from_its_menu(qtbot, window, canvas, made)
    assert job.kind == "sketch.judge", full_status(window)
    params = ed.sketch.to_params()
    drag(qtbot, canvas, at(canvas, session, -33.5, -13.0), at(canvas, session, -33.5, -4.0))  # L3's middle, up
    assert full_status(window).startswith("Wait for the check of Toggle Driving on d1"), full_status(window)
    assert ed.drag is None and ed.sketch.to_params() == params, "the drag moved the sketch while it was checked"
    still = drawn_share(window, canvas, session, qtbot, (-41.0, -13.7), (-26.0, -12.3), is_sketch_blue)
    assert still >= 0.75, f"L3 is not drawn where it was ({still:.2f} of its samples in the sketch blue)"
    box = painter(window).dimension_boxes[made]
    centre = QPoint(round(box.center().x()), round(box.center().y()))
    drag(qtbot, canvas, centre, centre + QPoint(0, 40))
    assert ed.sketch.to_params() == params, "the text's drag moved it while the sketch was checked"
    answer_held(job)
    qtbot.waitUntil(lambda: not ed.sketch.dimensions[made].driven or "changed while" in full_status(window), timeout=3000)
    assert not ed.sketch.dimensions[made].driven, full_status(window)


def test_leaving_the_sketch_while_a_check_runs_ends_the_check_and_its_hold(window, canvas, session, qtbot, monkeypatch):
    """The review's round 1, major 2: File > New during a check left the hold on, so the new design took no edit until
    the worker ended. The check held unfinished, then a new design (Ctrl+N's work, its question answered): the job is
    told to stop, the hold goes at once, the bar says so in one sentence, and an edit runs in the new design."""
    opened(qtbot, window, canvas, session, monkeypatch)
    job = held_job(monkeypatch, session)
    horizontal_on_l1(qtbot, window, canvas, session)
    assert session.held, full_status(window)
    session.new_document()
    qtbot.waitUntil(lambda: not session.held, timeout=2000)
    assert job.state == "cancelled", job.state
    assert full_status(window) == "Horizontal was not added: the sketch was closed while it was checked.", full_status(window)
    assert session.execute("sketch.create", {"plane": "XY"}).ok


def test_a_drag_held_as_toggle_driving_starts_is_dropped_and_the_toggle_commits_alone(window, canvas, session, qtbot):
    """The review's round 1, major 3 (below the bound, the judgement at once): a point dragged with the button still
    down when Toggle Driving starts. The window's look before it dropped the drag but kept its motion, so the toggle's
    commit carried a motion no line of the record holds. The design holds the toggle alone, the corner where it was."""
    ed = start_sketch_on_xy(qtbot, canvas, session)
    free_outline(session)
    made = driven_on_l2(session)
    settle(qtbot, canvas, 3)
    corner = at(canvas, session, -44.0, -14.0)  # L3's end, L4's start
    move_to(canvas, corner)
    qtbot.mousePress(canvas, LEFT, Qt.KeyboardModifier.NoModifier, corner)
    for dy in (-10, -20, -30):
        move_to(canvas, corner + QPoint(-10, dy), buttons=LEFT)
    assert ed.drag is not None, "no drag started"
    ed.set_selection([made])
    session.invoke("sketch.toggle_driven")
    qtbot.mouseRelease(canvas, LEFT, Qt.KeyboardModifier.NoModifier, corner + QPoint(-10, -30))
    settle(qtbot, canvas, 3)
    kept = {e["id"]: e for e in session.document.features[-1].params["entities"]}
    assert not ed.sketch.dimensions[made].driven, full_status(window)
    assert kept["L3"]["end"] == [-44.0, -14.0] or tuple(kept["L3"]["end"]) == (-44.0, -14.0), kept["L3"]


def test_the_answer_taken_solves_nothing_of_the_piece_on_the_windows_thread(window, canvas, session, qtbot, monkeypatch):
    """The review's round 1, major 4: the piece as the worker solved it is taken, so the solve that follows on the
    window's thread, the commit's included, finds every equation met and solves nothing of it (16 s at 2,000 segments
    otherwise). Horizontal checked, the answer handed over: no solve of the piece here."""
    from jjcad.solver.planegcs_backend import PlaneGCSBackend

    ed = opened(qtbot, window, canvas, session, monkeypatch)
    job = held_job(monkeypatch, session)
    horizontal_on_l1(qtbot, window, canvas, session)
    from jjcad.core.sketch.judgement import judge

    answer = judge(job.params)
    solved: list[int] = []
    real = PlaneGCSBackend.solve

    def counted(self, *args, **kwargs):
        solved.append(len(self._order))
        return real(self, *args, **kwargs)

    monkeypatch.setattr(PlaneGCSBackend, "solve", counted)
    job.result, job.state, job.done = answer, "done", True
    qtbot.waitUntil(lambda: any(c.type == "horizontal" for c in ed.sketch.constraints.values()), timeout=3000)
    settle(qtbot, canvas, 3)
    assert not solved, f"the piece was solved on the window's thread after its answer: {solved}"
    key(qtbot, window, Qt.Key.Key_Escape)


def test_the_bar_shows_the_checks_progress_and_a_check_that_did_not_finish(window, canvas, session, qtbot, monkeypatch):
    """The review's round 1, major 6: the check's progress on the bar, and a worker that ended with no answer: the bar's
    one sentence with its reason, the sketch as it was."""
    from types import SimpleNamespace as Error

    ed = opened(qtbot, window, canvas, session, monkeypatch)
    job = held_job(monkeypatch, session)
    params = ed.sketch.to_params()
    horizontal_on_l1(qtbot, window, canvas, session)
    job.progress = 0.5
    qtbot.waitUntil(lambda: full_status(window) == f"{CHECKING} (50% done)", timeout=2000)
    job.error = Error(message="The sketch.judge job stopped: its worker crashed with status 0xC0000005. JJ CAD itself was not affected.")
    job.state, job.done = "failed", True
    qtbot.waitUntil(lambda: not session.held, timeout=2000)
    words = "Horizontal was not added: its check did not finish. The sketch.judge job stopped: its worker crashed with status 0xC0000005. JJ CAD itself was not affected."
    assert full_status(window) == words, full_status(window)
    assert ed.sketch.to_params() == params
    key(qtbot, window, Qt.Key.Key_Escape)


def test_a_text_dragged_as_toggle_driving_starts_goes_back_and_the_toggle_commits_alone(window, canvas, session, qtbot, monkeypatch):
    """The review's round 2, major 1: a dimension's text dragged with the button still down when Toggle Driving starts
    was left moved in the working copy, so the toggle committed a text place no line of the record holds. Past the
    bound, the check answered: the design holds the toggle alone, the text where it was."""
    ed = opened(qtbot, window, canvas, session, monkeypatch)
    made = driven_on_l2(session)
    settle(qtbot, canvas, 3)
    offset = tuple(ed.sketch.dimensions[made].text_offset)
    job = held_job(monkeypatch, session)
    box = painter(window).dimension_boxes[made]
    centre = QPoint(round(box.center().x()), round(box.center().y()))
    move_to(canvas, centre)
    qtbot.mousePress(canvas, LEFT, Qt.KeyboardModifier.NoModifier, centre)
    for dy in (10, 20, 30):
        move_to(canvas, centre + QPoint(0, dy), buttons=LEFT)
    assert tuple(ed.sketch.dimensions[made].text_offset) != offset, "the text did not move"
    ed.set_selection([made])
    session.invoke("sketch.toggle_driven")
    qtbot.mouseRelease(canvas, LEFT, Qt.KeyboardModifier.NoModifier, centre + QPoint(0, 30))
    assert job.kind == "sketch.judge", full_status(window)
    answer_held(job)
    qtbot.waitUntil(lambda: not ed.sketch.dimensions[made].driven, timeout=3000)
    (kept,) = [d for d in session.document.features[-1].params["dimensions"] if d["id"] == made]
    assert tuple(kept.get("text_offset") or ()) == offset, (kept.get("text_offset"), offset)


def held_dimension(qtbot, window, canvas, session):
    """The Dimension tool by its key, L2 picked and the dimension placed right of it, its check held."""
    key(qtbot, window, Qt.Key.Key_D)
    click(qtbot, canvas, at(canvas, session, -24.0, -20.0))  # L2's middle
    off = at(canvas, session, -15.0, -19.0)
    move_to(canvas, off)
    settle(qtbot, canvas)
    click(qtbot, canvas, off)


@pytest.mark.parametrize("add", ["dimension", "toggle driving"])
def test_a_dimensions_answer_solves_nothing_of_the_piece_on_the_windows_thread(window, canvas, session, qtbot, monkeypatch, add):
    """The review's round 2, major 2: a dimension, or one made driving, holds at its measured value where the piece
    stands, so once its answer is in nothing of the piece is solved on the window's thread, the commit's solve
    included (16 s at 2,000 segments otherwise)."""
    from jjcad.core.sketch.judgement import judge
    from jjcad.solver.planegcs_backend import PlaneGCSBackend

    ed = opened(qtbot, window, canvas, session, monkeypatch)
    monkeypatch.setattr(ctl, "DIALOG_ANSWER", lambda: False)
    made = driven_on_l2(session) if add == "toggle driving" else ""
    settle(qtbot, canvas, 3)
    job = held_job(monkeypatch, session)
    if made:
        toggle_from_its_menu(qtbot, window, canvas, made)
    else:
        held_dimension(qtbot, window, canvas, session)
    assert job.kind == "sketch.judge", full_status(window)
    answer = judge(job.params)
    solved: list[int] = []
    real = PlaneGCSBackend.solve

    def counted(self, *args, **kwargs):
        solved.append(len(self._order))
        return real(self, *args, **kwargs)

    monkeypatch.setattr(PlaneGCSBackend, "solve", counted)
    job.result, job.state, job.done = answer, "done", True
    qtbot.waitUntil(lambda: (not ed.sketch.dimensions[made].driven) if made else bool(ed.sketch.dimensions), timeout=3000)
    settle(qtbot, canvas, 3)
    assert not solved, f"the piece was solved on the window's thread after its answer: {solved}"
    key(qtbot, window, Qt.Key.Key_Escape)


def test_a_pick_made_while_a_dimension_is_checked_is_kept_when_the_answer_comes(window, canvas, session, qtbot, monkeypatch):
    """The review's round 2, major 3 (a): the Dimension tool waits for its next pick while the placed one is checked; a
    pick made meanwhile (L1) stands once the answer comes, and the value box does not open over the person's next
    dimension."""
    ed = opened(qtbot, window, canvas, session, monkeypatch)
    job = held_job(monkeypatch, session)
    held_dimension(qtbot, window, canvas, session)
    assert job.kind == "sketch.judge", full_status(window)
    click(qtbot, canvas, at(canvas, session, -35.0, -29.0))  # L1's middle: the next dimension's first pick
    assert ed.tool.picks == ["L1"], ed.tool.picks
    answer_held(job)
    qtbot.waitUntil(lambda: bool(ed.sketch.dimensions), timeout=3000)
    settle(qtbot, canvas)
    assert ed.tool.picks == ["L1"] and not ctl.controller(session).dimension_box.is_open, (ed.tool.picks, ctl.controller(session).dimension_box.is_open)
    key(qtbot, window, Qt.Key.Key_Escape)
    key(qtbot, window, Qt.Key.Key_Escape)


def test_a_cancel_clicked_as_the_answer_comes_is_still_a_cancel(window, canvas, session, qtbot, monkeypatch):
    """The review's round 2, major 3 (c): Cancel clicked, and the worker's answer in before the poll's next tick (a job
    that has ended ignores its cancel): nothing is added, and the bar says it was cancelled."""
    ed = opened(qtbot, window, canvas, session, monkeypatch)
    job = held_job(monkeypatch, session)
    params = ed.sketch.to_params()
    horizontal_on_l1(qtbot, window, canvas, session)
    from jjcad.core.sketch.judgement import judge

    answer = judge(job.params)
    check = ctl.controller(session).judging
    check.cancel()
    job.result, job.state, job.done = answer, "done", True  # the answer was in first: the job ended done
    check.poll()
    assert ed.sketch.to_params() == params and full_status(window) == "Horizontal was not added: its check was cancelled, so the sketch is as it was.", (
        full_status(window)
    )
    key(qtbot, window, Qt.Key.Key_Escape)


def test_fix_on_a_line_past_the_bound_is_checked_in_a_worker_and_added(window, canvas, session, qtbot, monkeypatch):
    """Mr. Hamilton's row 6 (S219 (2)), decision 514: Fix on a piece past the bound is judged in the worker like every
    other new constraint (decision 481 names no exception; architecture rule 12); Fix takes no judgement by the
    freedoms (9.3), so its worker solves the piece with it and only a conflict or a collapse refuses it. The Fix tool's
    pick on L1: the bar says it is checked with Cancel beside it, nothing of the piece is solved on this thread, and
    once the answer comes L1 is fixed and drawn green. Before: added at once, its piece solved on the window's thread."""
    from jjcad.solver.planegcs_backend import PlaneGCSBackend
    from tests.ui.sketch.test_chunk6b_fixed_point import is_fixed_green

    ed = opened(qtbot, window, canvas, session, monkeypatch)
    job = held_job(monkeypatch, session)
    solved: list[int] = []
    real = PlaneGCSBackend.solve

    def counted(self, *args, **kwargs):
        solved.append(len(self._order))
        return real(self, *args, **kwargs)

    monkeypatch.setattr(PlaneGCSBackend, "solve", counted)
    params = ed.sketch.to_params()
    toolbar_run(qtbot, window, "sketch.constraint.fix")
    QApplication.instance().processEvents()
    click(qtbot, canvas, at(canvas, session, -35.0, -29.0))  # L1's middle
    assert job.kind == "sketch.judge" and full_status(window).startswith("Checking Fix against a piece of 4 curves"), (job.kind, full_status(window))
    cancel_drawn(window, qtbot)
    assert not solved, f"the piece was solved on the window's thread when Fix was picked: {solved}"
    assert ed.sketch.to_params() == params, "Fix changed the sketch before its check's answer"
    answer_held(job)
    solved.clear()
    qtbot.waitUntil(lambda: any(c.type == "fix" and c.refs == ["L1"] for c in ed.sketch.constraints.values()), timeout=3000)
    assert not solved, f"the piece was solved on the window's thread after its answer: {solved}"
    key(qtbot, window, Qt.Key.Key_Escape)
    move_to(canvas, at(canvas, session, -10.0, -45.0))  # the pointer off L1: drawn in its own colour, not the hover's
    settle(qtbot, canvas, 3)
    line = ed.sketch.entities["L1"]
    green = drawn_share(window, canvas, session, qtbot, (line.start[0] + 2.0, line.start[1] + 0.2), (line.end[0] - 2.0, line.end[1] - 0.2), is_fixed_green)
    assert green >= 0.75, f"L1 is not drawn fixed after the check ({green:.2f} of its samples in the fixed green)"


@pytest.fixture
def smooth_tangent(manager):
    """An add-on's Tangent that takes a spline too (API 1.7: its constraint, tool and command, on the Constraints
    panel's drop-down), planted before the window builds its toolbar. It is the window's way to a Tangent refused
    because its two curves share no end, whose fix joins their nearest ends (``SketchEditor._no_shared_end``): the
    built-in Tangent takes lines, circles and arcs, which are tangent without sharing an end (session PP42, S220)."""
    from dataclasses import replace

    from jjcad.api import PluginContext
    from jjcad.core.sketch.constraints import spec_by_type
    from jjcad.plugins.sketch import _tool_command
    from jjcad.plugins.sketch.constraint_ops import CONSTRAINT_PARAMS, CONSTRAINT_RESULT, constraint_operation
    from jjcad.plugins.sketch.constraint_tools import constraint_tool_factory

    kinds = ("line", "circle", "arc", "spline")
    spec = replace(spec_by_type("tangent"), type="smooth_tangent", steps=(kinds, kinds), resolve_type=lambda _sketch, _refs: "tangent")
    ctx = PluginContext(manager.registry, "smooth")
    ctx.register_command(
        "smooth.tangent", "Tangent (any curve)", _tool_command("constraint.smooth_tangent"), "Sketch", kind="operation", permission="edit",
        needs=("design", "sketch"), params=CONSTRAINT_PARAMS, result=CONSTRAINT_RESULT, execute=constraint_operation("smooth_tangent"),
    )  # fmt: skip
    ctx.register_sketch_tool("constraint.smooth_tangent", "smooth.tangent", constraint_tool_factory(spec))
    ctx.register_sketch_constraint("smooth_tangent", spec, "smooth.tangent")
    ctx.add_to_panel("sketch.constraints", "smooth.tangent", 99)
    yield
    manager.registry.unregister_owner("smooth")


def test_a_fix_offered_for_a_piece_past_the_bound_is_checked_in_a_worker(smooth_tangent, window, canvas, session, qtbot, monkeypatch):
    """The ``hamilton`` subagent's FAIL in its check of ``33ec74a`` (S219 (1), decision 514): a fix the status bar offers
    ran through ``controller.run_fix``, which invoked its command at once, so a Coincident it added to a piece past the
    bound was judged on the window's thread (a solve and two counts of the piece, no progress, no Cancel, no hold). A
    Tangent between L1 of the free outline and a separate spline is refused (their ends do not meet); "Fix: join the
    nearest ends", clicked, is checked in a worker as the Coincident tool's pick is: the bar says so with Cancel beside
    it and nothing of the piece is diagnosed on this thread; the check's answer then joins the two ends. Before: the
    click judged the Coincident at once on this thread and the bar never said it was checking."""
    from jjcad.solver.planegcs_backend import PlaneGCSBackend

    ed = opened(qtbot, window, canvas, session, monkeypatch)
    typed(session, "sketch.spline", {"points": [{"at": [-40.0, -45.0]}, {"at": [-32.0, -40.0]}, {"at": [-24.0, -45.0]}]})
    settle(qtbot, canvas, 3)
    toolbar_run(qtbot, window, "smooth.tangent")
    QApplication.instance().processEvents()
    click(qtbot, canvas, at(canvas, session, -35.0, -29.0))  # L1's middle
    click(qtbot, canvas, at(canvas, session, -32.0, -40.0))  # the spline, at its middle fit point
    settle(qtbot, canvas, 3)
    assert full_status(window).startswith("Tangent cannot be added: this line and this spline can be tangent only where"), full_status(window)
    offer = offer_drawn(window, "Fix: join the nearest ends")
    job = held_job(monkeypatch, session)
    diagnosed: list[int] = []
    real = PlaneGCSBackend._diagnose

    def counted(self):
        diagnosed.append(len(self._order))
        return real(self)

    monkeypatch.setattr(PlaneGCSBackend, "_diagnose", counted)
    params = ed.sketch.to_params()
    qtbot.mouseClick(offer, Qt.MouseButton.LeftButton)
    settle(qtbot, canvas)
    assert job.kind == "sketch.judge" and full_status(window).startswith("Checking Coincident against a piece of 5 curves"), (job.kind, full_status(window))
    cancel_drawn(window, qtbot)
    assert not diagnosed, f"a piece was diagnosed on the window's thread when the fix was clicked: {diagnosed}"
    assert ed.sketch.to_params() == params, "the fix changed the sketch before its check's answer"
    answer_held(job)
    diagnosed.clear()
    qtbot.waitUntil(lambda: any(c.type == "coincident" and "S1.p0" in c.refs for c in ed.sketch.constraints.values()), timeout=3000)
    settle(qtbot, canvas, 3)  # a solve put on a timer after the take would show here too (the review's note 1 on 534638d)
    joined = ed.sketch.point("L1.start"), ed.sketch.point("S1.p0")
    assert abs(joined[0][0] - joined[1][0]) < 1e-6 and abs(joined[0][1] - joined[1][1]) < 1e-6, joined
    assert not diagnosed, f"a piece was diagnosed on the window's thread when the check's answer was taken: {diagnosed}"
    key(qtbot, window, Qt.Key.Key_Escape)


def lines_as_drawn(canvas, plane, sketch) -> list:
    """Each line of ``sketch`` as the canvas places of its two ends."""

    def place(point) -> tuple[float, float]:
        p = canvas.project_to_screen(*plane.to_3d(*point))
        return p.x(), p.y()

    return [(place(e.start), place(e.end)) for e in sketch.entities.values() if e.type == "line"]


def new_places(canvas, plane, line, stood: list, clear: float = 6.0) -> list[QPoint]:
    """The canvas pixels along ``line`` (clear of its ends' markers) that lie ``clear`` px or more from every line as it
    ``stood`` before: where the line is now and nothing was. A check read on the line's whole length passes on a canvas
    that never redrew wherever the new line lies along the old one (Mr. Hamilton's row 3 on item E14b, session PP45)."""
    import math

    def far(x: float, y: float) -> bool:
        for (ax, ay), (bx, by) in stood:
            t = max(0.0, min(1.0, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / (((bx - ax) ** 2 + (by - ay) ** 2) or 1.0)))
            if math.hypot(x - (ax + t * (bx - ax)), y - (ay + t * (by - ay))) < clear:
                return False
        return True

    (x0, y0), (x1, y1) = line.start, line.end
    out: list[QPoint] = []
    for k in range(4, 57):
        p = canvas.project_to_screen(*plane.to_3d(x0 + (x1 - x0) * k / 60.0, y0 + (y1 - y0) * k / 60.0))
        pixel_at = QPoint(math.floor(p.x()), math.floor(p.y()))
        if far(p.x(), p.y()) and pixel_at not in out:
            out.append(pixel_at)
    return out


def blue_at(image, ratio, place: QPoint) -> bool:
    """Whether the sketch blue is drawn on ``place`` or a pixel beside it."""
    return any(is_sketch_blue(pixel(image, ratio, place + QPoint(dx, dy))) for dx in (-1, 0, 1) for dy in (-1, 0, 1))


def drawn_blue(window, canvas, qtbot, places: list) -> int:
    """How many of ``places`` are drawn in the sketch blue on a canvas grab, polled for up to a second for three in four."""
    drawn = 0
    for _ in range(11):
        image, ratio = grab_canvas(window, canvas)
        drawn = sum(blue_at(image, ratio, p) for p in places)
        if drawn >= 0.75 * len(places):
            break
        qtbot.wait(100)
    return drawn


def test_a_dimensions_new_value_past_the_bound_is_checked_in_a_worker_with_cancel(window, canvas, session, qtbot, monkeypatch):
    """Item E14b (decision 524 (c)): a new value typed in a dimension's value box on a piece past the bound is solved by
    the piece's own solve in a worker (the ``sketch.judge`` job), the status bar saying so with Cancel drawn beside it,
    and nothing of the piece is solved on the window's thread, before the answer or after it; Cancel leaves the sketch as
    it was and says so; the answer sets the value and L2 is drawn at its new length. Before: the value was solved on the
    window's thread (a value a 2,000-segment piece cannot meet held it 241 s, session PP44)."""
    from jjcad.core.sketch.judgement import judge
    from jjcad.solver.planegcs_backend import PlaneGCSBackend
    from tests.ui.sketch.test_sketch_chunk3_dimensions import text_centre
    from tests.ui.sketch.test_sketch_chunk3_value_box import focused_key, open_box, type_text

    ed = opened(qtbot, window, canvas, session, monkeypatch)
    monkeypatch.setattr(ctl, "DIALOG_ANSWER", lambda: False)
    job = held_job(monkeypatch, session)
    held_dimension(qtbot, window, canvas, session)
    answer_held(job)
    qtbot.waitUntil(lambda: bool(ed.sketch.dimensions), timeout=3000)
    (made,) = ed.sketch.dimensions
    key(qtbot, window, Qt.Key.Key_Escape)  # the value box opened over its text on placement: closed
    move_to(canvas, at(canvas, session, -10.0, -45.0))
    settle(qtbot, canvas, 3)
    params = ed.sketch.to_params()
    solved: list[int] = []
    real = PlaneGCSBackend.solve

    def counted(self, *args, **kwargs):
        solved.append(len(self._order))
        return real(self, *args, **kwargs)

    monkeypatch.setattr(PlaneGCSBackend, "solve", counted)

    def enter(text: str) -> None:
        qtbot.mouseDClick(canvas, LEFT, Qt.KeyboardModifier.NoModifier, text_centre(window, made))
        settle(qtbot, canvas)
        open_box(window)
        type_text(qtbot, text)
        focused_key(qtbot, Qt.Key.Key_Return)
        settle(qtbot, canvas)

    job = held_job(monkeypatch, session)
    enter("25")
    assert job.kind == "sketch.judge" and full_status(window).startswith(f"Checking {made} = 25 against a piece of 4 curves"), (job.kind, full_status(window))
    qtbot.mouseClick(cancel_drawn(window, qtbot), Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: "check was cancelled" in full_status(window), timeout=3000)
    assert full_status(window) == f"{made} was not changed: its check was cancelled, so the sketch is as it was.", full_status(window)
    assert ed.sketch.to_params() == params and session.document.features[-1].params == params
    stood = lines_as_drawn(canvas, ed.plane, ed.sketch)
    before, before_ratio = grab_canvas(window, canvas)
    job = held_job(monkeypatch, session)
    enter("30")
    assert job.kind == "sketch.judge" and full_status(window).startswith(f"Checking {made} = 30 against a piece of 4 curves"), (job.kind, full_status(window))
    cancel_drawn(window, qtbot)
    assert not solved, f"the piece was solved on the window's thread while its value was checked: {solved}"
    answer = judge(job.params)  # what the worker answers, made here by the test: its own solves are not the window's
    solved.clear()
    job.result, job.state, job.done = answer, "done", True
    from jjcad.core.sketch.dimensions import measure

    # the dimension placed right of L2 measures its vertical span: set, the geometry now at 30
    qtbot.waitUntil(lambda: abs(measure(ed.sketch, ed.sketch.dimensions[made]) - 30.0) < 1e-6, timeout=3000)
    settle(qtbot, canvas, 3)
    assert not solved, f"the piece was solved on the window's thread after its answer: {solved}"
    # read where L2 is now and no line stood before: its whole length passed on a canvas that never redrew
    fresh = new_places(canvas, ed.plane, ed.sketch.entities["L2"], stood)
    assert len(fresh) >= 8, f"L2 at its new length lies where the lines stood before ({len(fresh)} of its places clear of them)"
    assert not any(blue_at(before, before_ratio, p) for p in fresh), "a curve was drawn before where L2 now runs"
    drawn = drawn_blue(window, canvas, qtbot, fresh)
    assert drawn >= 0.75 * len(fresh), f"L2 is not drawn at its new length ({drawn} of {len(fresh)} of its new places in the sketch blue)"


# -- session PP45: the review's round 1 on item E14b (S232) ------------------------------------------------------------


def dimensioned(qtbot, window, canvas, session, monkeypatch, fixed: bool = False, past: bool = True):
    """The sketch open with the free outline and a driving distance dimension on L2, its text right of the line (with
    ``fixed`` L2's two ends are fixed after it, so no other length can be met), all made within the bound; then, with
    ``past``, the bound at 1, every piece past it. The editor and the dimension's id."""
    ed = start_sketch_on_xy(qtbot, canvas, session)
    free_outline(session)
    made = typed(session, "sketch.dimension", {"type": "distance", "refs": ["L2.start", "L2.end"], "text": [-15.0, -19.0]})["dimension"]
    if fixed:
        typed(session, "sketch.constraint.fix", {"refs": ["L2.start", "L2.end"]})
    if past:
        monkeypatch.setattr(solve_module, "COUNT_LIMIT", 1)
    settle(qtbot, canvas, 3)
    return ed, made


def enter_value(qtbot, window, canvas, centre: QPoint, text: str) -> None:
    """A double-click on a dimension's text at ``centre``, ``text`` typed in the value box that opens, then Enter."""
    from tests.ui.sketch.test_sketch_chunk3_value_box import focused_key, open_box, type_text

    qtbot.mouseDClick(canvas, LEFT, Qt.KeyboardModifier.NoModifier, centre)
    settle(qtbot, canvas)
    open_box(window)
    type_text(qtbot, text)
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas)


def editors_listening(session) -> list:
    """The sketch editors still subscribed to the session's events: one made for a single edit of a finished sketch
    (the value box's own, the one ``run_judged`` lends the command) is left when that edit ends, so none listens then."""
    from jjcad.core.sketch.editor import SketchEditor

    return [c.__self__ for c in session._listeners if isinstance(getattr(c, "__self__", None), SketchEditor)]


def shown_outside(qtbot, window, canvas, session, monkeypatch, past: bool = True):
    """``dimensioned``, then the sketch finished, its Browser Show Dimensions on and the view from the top, zoomed out, so
    the dimension's text is drawn outside the sketch: the editor that was open, the dimension's id, the sketch's feature
    and the text's box on the canvas."""
    ed, made = dimensioned(qtbot, window, canvas, session, monkeypatch, past=past)
    session.invoke("sketch.finish")
    settle(qtbot, canvas)
    typed(session, "sketch.show_dimensions", {"sketch": ed.name, "shown": True})
    session.run("view.top")  # Finish restored the saved camera; look down on the plane so the text is on screen
    canvas.scene.zoom(0.5)
    settle(qtbot, canvas, 3)
    feature = next(f for f in session.document.features if f.name == ed.name)
    return ed, made, feature, painter(window).external_boxes[(ed.name, made)]


def test_a_value_typed_outside_the_sketch_past_the_bound_is_checked_in_a_worker(window, canvas, session, qtbot, monkeypatch):
    """The review's round 1 on item E14b, blocker 1 (S232): the value box over a shown dimension outside its sketch
    (reference 10.2: the sketch finished, its Browser Show Dimensions on, the text double-clicked) solved the piece on
    the window's thread, the look reaching only the box inside an open sketch. A new value typed there on a piece past
    the bound is solved in a worker, the bar saying so with Cancel drawn beside it, the sketch still closed and nothing
    of the piece solved on the window's thread before the answer or after it; the answer sets the value, one undo step
    named as below the bound, and L2 is drawn at its new length: the part of it that lies clear of where any line stood
    before, background then, is drawn now. Fails first today: no job started (the value was set at once, judged on the
    window's thread)."""
    from jjcad.core.sketch.judgement import judge
    from jjcad.solver.planegcs_backend import PlaneGCSBackend
    from tests.ui.sketch.conftest import is_background

    ed, made, feature, rect = shown_outside(qtbot, window, canvas, session, monkeypatch)
    name, params = ed.name, feature.params
    before, ratio = grab_canvas(window, canvas)
    stood = lines_as_drawn(canvas, ed.plane, session.document.sketches[name].sketch)
    solved: list[int] = []
    real = PlaneGCSBackend.solve
    monkeypatch.setattr(PlaneGCSBackend, "solve", lambda self, *args, **kwargs: solved.append(len(self._order)) or real(self, *args, **kwargs))
    job = held_job(monkeypatch, session)
    enter_value(qtbot, window, canvas, rect.center().toPoint(), "40")
    assert job.kind == "sketch.judge" and full_status(window).startswith(f"Checking {made} = 40 against a piece of 4 curves"), (job.kind, full_status(window))
    cancel_drawn(window, qtbot)
    assert session.mode == "" and feature.params == params, "the value was set, or the sketch opened, before its check's answer"
    assert not solved, f"the piece was solved on the window's thread while its value was checked: {solved}"
    answer = judge(job.params)  # what the worker answers, made here by the test: its own solves are not the window's
    solved.clear()
    job.result, job.state, job.done = answer, "done", True
    qtbot.waitUntil(lambda: feature.params["dimensions"][0]["value"] == pytest.approx(40.0), timeout=3000)
    settle(qtbot, canvas, 3)
    assert not solved, f"the piece was solved on the window's thread after its answer: {solved}"
    assert session.mode == "" and session.sketch_on_loan is None and not session.held
    assert not editors_listening(session), "the editor made for the edit still listens to the session after its answer was taken"
    assert session.undo.labels()[0][-1] == f"Set {made} ({name})", session.undo.labels()[0][-3:]
    line = session.document.sketches[name].sketch.entities["L2"]
    assert line.length == pytest.approx(40.0, abs=1e-6)
    fresh = new_places(canvas, ed.plane, line, stood)
    assert len(fresh) >= 8, f"L2 at its new length lies where the lines stood before ({len(fresh)} of its places clear of them)"
    assert all(is_background(pixel(before, ratio, p)) for p in fresh), "the canvas was not bare where L2 now runs"
    # the line's own colour: the profile's fill beside it is drawn there too, and is not the line (seen passing on the
    # fill alone with the curves drawn blank)
    drawn = drawn_blue(window, canvas, qtbot, fresh)
    assert drawn >= 0.75 * len(fresh), f"L2 is not drawn at its new length outside the sketch ({drawn} of {len(fresh)} of its new places in the sketch blue)"


def test_a_name_value_parameter_is_taken_back_when_its_check_is_cancelled(window, canvas, session, qtbot, monkeypatch):
    """The review's major 3 on item E14b (S232): ``Name=value`` typed in the box makes its parameter before the set, and
    on a piece past the bound the set waits on a check: Cancel left the parameter in the design, though nothing was set
    to it (a refusal takes it back). ``w=25`` typed, the check held, Cancel clicked: the bar says so, the design holds
    no ``w`` and no undo step more than before. Fails first today: ``w`` stayed."""
    from tests.ui.sketch.test_sketch_chunk3_dimensions import text_centre

    ed, made = dimensioned(qtbot, window, canvas, session, monkeypatch)
    params, depth = ed.sketch.to_params(), session.undo.depth
    job = held_job(monkeypatch, session)
    enter_value(qtbot, window, canvas, text_centre(window, made), "w=25")
    assert job.kind == "sketch.judge" and full_status(window).startswith(f"Checking {made} = w against a piece of 4 curves"), (job.kind, full_status(window))
    assert "w" in session.document.parameters  # made for the set, before its check
    qtbot.mouseClick(cancel_drawn(window, qtbot), Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: not session.held, timeout=3000)
    settle(qtbot, canvas)
    assert full_status(window) == f"{made} was not changed: its check was cancelled, so the sketch is as it was.", full_status(window)
    assert "w" not in session.document.parameters, "the parameter made for a set that was cancelled is still in the design"
    assert session.undo.depth == depth and ed.sketch.to_params() == params


def test_a_value_the_piece_cannot_meet_is_refused_on_the_bar_when_its_answer_comes(window, canvas, session, qtbot, monkeypatch):
    """The review's major 4 on item E14b (S232): the later refusal was reached by no test. L2's two ends fixed and its
    length dimensioned, ``w=30`` typed in the box: the check's answer is that the piece cannot meet it, so the bar
    says so in the words used below the bound, naming the Fix constraints; the parameter made for it is taken back,
    the sketch is as it was, and the words are the bar's, not the closed box's own to drop. Seen failing with the
    later refusal stubbed out."""
    from tests.ui.sketch.test_sketch_chunk3_dimensions import text_centre
    from tests.ui.sketch.test_sketch_chunk3_value_box import value_box

    ed, made = dimensioned(qtbot, window, canvas, session, monkeypatch, fixed=True)
    params, depth = ed.sketch.to_params(), session.undo.depth
    job = held_job(monkeypatch, session)
    enter_value(qtbot, window, canvas, text_centre(window, made), "w=30")
    assert job.kind == "sketch.judge" and "w" in session.document.parameters, (job.kind, full_status(window))
    answer_held(job)
    assert job.result["status"] == "failed", job.result["status"]
    qtbot.waitUntil(lambda: not session.held, timeout=3000)
    settle(qtbot, canvas)
    said = full_status(window)
    assert said.startswith(f"{made} cannot be w: ") and "conflicts with the Fix constraints" in said, said
    assert "w" not in session.document.parameters, "the parameter made for a refused set is still in the design"
    assert session.undo.depth == depth and ed.sketch.to_params() == params
    box = value_box(window)
    assert not box.is_open and box.refusal == "", box.refusal


def test_a_design_replaced_while_a_value_outside_the_sketch_is_checked_ends_the_check_and_says_so(window, canvas, session, qtbot, monkeypatch):
    """Blocker 1's check on a finished sketch has no open sketch to be left, so it ends when its design is replaced: a
    new design while the value is checked stops the job, lifts the hold at once, leaves the editor made for the edit,
    and the bar says in one sentence that nothing changed; the new design takes an edit. Seen failing with the check
    never reading a finished sketch's design as left."""
    _ed, made, _feature, rect = shown_outside(qtbot, window, canvas, session, monkeypatch)
    job = held_job(monkeypatch, session)
    enter_value(qtbot, window, canvas, rect.center().toPoint(), "40")
    assert job.kind == "sketch.judge" and session.held, (job.kind, full_status(window))
    session.new_document()
    qtbot.waitUntil(lambda: not session.held, timeout=2000)
    assert job.state == "cancelled", job.state
    assert full_status(window) == f"{made} was not changed: the design changed while it was checked.", full_status(window)
    assert session.sketch_on_loan is None
    assert not editors_listening(session), "the editor made for the edit still listens to the session after its check ended"
    assert session.execute("sketch.create", {"plane": "XY"}).ok


def test_a_name_value_checked_as_the_design_is_replaced_undoes_nothing_in_the_new_design(window, canvas, session, qtbot, monkeypatch):
    """The parameter a ``Name=value`` made is taken back by an undo only in the design it was made in: with a new design
    opened while the value is checked, the check ends in its sentence and no undo runs (the new design's steps are not
    this edit's). Seen failing with the take-back run whatever the design."""
    from tests.ui.sketch.test_sketch_chunk3_dimensions import text_centre

    _ed, made = dimensioned(qtbot, window, canvas, session, monkeypatch)
    job = held_job(monkeypatch, session)
    enter_value(qtbot, window, canvas, text_centre(window, made), "w=25")
    assert job.kind == "sketch.judge" and "w" in session.document.parameters, (job.kind, full_status(window))
    undone: list[int] = []
    real = session.do_undo
    monkeypatch.setattr(session, "do_undo", lambda: undone.append(1) or real())
    session.new_document()
    qtbot.waitUntil(lambda: not session.held, timeout=2000)
    assert full_status(window) == f"{made} was not changed: the sketch was closed while it was checked.", full_status(window)
    assert not undone, "an undo ran in the new design for a parameter made in the one before"


def test_a_value_typed_outside_the_sketch_below_the_bound_is_set_at_once_on_the_editor_that_looked(window, canvas, session, qtbot, monkeypatch):
    """Below the bound the look finds no trial and the value is set at once, as before, on the editor the look was made
    on: Enter makes one editor for the finished sketch, not one for the look and another for the set (each is a solve
    of the whole sketch on the window's thread: 0.2 s beside an 8,000-segment import). Fails first with the set left
    to an editor of its own: two made."""
    from jjcad.core.sketch.editor import SketchEditor

    ed, made, feature, rect = shown_outside(qtbot, window, canvas, session, monkeypatch, past=False)
    job = held_job(monkeypatch, session)
    qtbot.mouseDClick(canvas, LEFT, Qt.KeyboardModifier.NoModifier, rect.center().toPoint())
    settle(qtbot, canvas)
    made_editors: list[str] = []
    real = SketchEditor.__init__
    monkeypatch.setattr(SketchEditor, "__init__", lambda self, *args, **kwargs: made_editors.append(args[1].name) or real(self, *args, **kwargs))
    from tests.ui.sketch.test_sketch_chunk3_value_box import focused_key, open_box, type_text

    open_box(window)
    type_text(qtbot, "40")
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas)
    assert job.kind == "" and not session.held, (job.kind, full_status(window))
    assert feature.params["dimensions"][0]["value"] == pytest.approx(40.0), full_status(window)
    assert made_editors == [ed.name], f"Enter made {len(made_editors)} editors for the finished sketch"
    assert session.sketch_on_loan is None and session.mode == ""
    assert not editors_listening(session), "the editor made for the edit still listens to the session after the set"


def test_a_check_that_cannot_start_says_so_and_holds_nothing(window, canvas, session, qtbot, monkeypatch, caplog):
    """The reviewer's round 2, note 4: a check whose job could not start (the worker's process refused) left the window
    waiting on a check that did not exist: every later add was refused in an empty held sentence. Horizontal picked past
    the bound with the job's start failing: the bar says in one plain sentence that nothing was added, the cause goes
    to the log with its traceback (Mr. Hamilton's row 4), nothing is held, and the next add is checked as ever. Fails
    first today: the failure escaped the click and the check stayed."""
    import logging

    caplog.set_level(logging.ERROR, logger="jjcad.plugins.sketch.judging")
    ed = opened(qtbot, window, canvas, session, monkeypatch)
    params = ed.sketch.to_params()

    def refused(kind, params=None, **_options):
        raise OSError("no worker could be started")

    monkeypatch.setattr(session.jobs, "start", refused)
    horizontal_on_l1(qtbot, window, canvas, session)
    settle(qtbot, canvas)
    said = full_status(window)
    assert said in ("Horizontal was not added: its check could not start, so the sketch is as it was. Try it again.", "Vertical was not added: its check could not start, so the sketch is as it was. Try it again."), said
    logged = [r for r in caplog.records if "could not start" in r.getMessage()]
    assert len(logged) == 1 and logged[0].exc_info is not None and "no worker could be started" in str(logged[0].exc_info[1]), caplog.messages
    assert not session.held and ctl.controller(session).judging is None and ed.sketch.to_params() == params
    job = held_job(monkeypatch, session)
    click(qtbot, canvas, at(canvas, session, -35.0, -29.0))  # the tool still runs: L1 picked again
    assert job.kind == "sketch.judge" and full_status(window).startswith("Checking "), (job.kind, full_status(window))
    job.cancel()
    qtbot.waitUntil(lambda: not session.held, timeout=3000)
    key(qtbot, window, Qt.Key.Key_Escape)
