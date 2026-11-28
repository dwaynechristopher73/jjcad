"""Phase 2.5 item E14: a sketch too large to count at each change says so in the status bar in one sentence and offers
the count beside it; a click counts its degrees of freedom in a worker (the ``sketch.count`` job) while the window
stays live, and the status bar shows the count. The bound is set low so two joined lines stand for a large sketch.
QTest clicks on the real window; what is seen is judged on screen grabs of the status bar and the canvas."""

from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QToolButton

from jjcad.core.sketch import solve as solve_module
from tests.ui.sketch.conftest import at, click, coverage, drag, full_status, grab_canvas, is_sketch_blue, key, settle, start_sketch_on_xy, toolbar_run
from tests.ui.sketch.test_refusal_offer import FIX_LABEL, bar_shot, bright

SENTENCE = "Degrees of freedom not counted: a piece of 2 curves is too large to count at each change"
OUT = Path(__file__).resolve().parents[3] / "test-output"


def offer_drawn(window, label: str = "Count them") -> QToolButton:
    """The status bar's offer, asserted shown, reading ``label`` and drawn beside the sentence on a grab of the bar."""
    offer = window.statusBar().findChild(QToolButton, "status_offer")
    assert offer is not None and offer.isVisible() and offer.text() == label, (offer, offer and offer.text())
    shot, _bar = bar_shot(window)
    left, right = offer.x(), offer.x() + offer.width()
    lit = sum(bright(shot.pixelColor(x, y)) for x in range(max(0, left), min(shot.width(), right)) for y in range(shot.height()))
    assert lit >= 40, f"no offer drawn beside the sentence ({lit} light pixels where the button stands, x {left} to {right})"
    return offer


def test_a_sketch_too_large_to_count_says_so_and_a_click_on_the_offer_counts_it_in_a_worker(window, canvas, session, qtbot, monkeypatch):
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", 1)
    ed = start_sketch_on_xy(qtbot, canvas, session)
    assert session.execute("sketch.line", {"points": [{"at": [0.0, 0.0]}, {"at": [20.0, 0.0]}]}).ok
    assert session.execute("sketch.line", {"points": [{"at": [20.0, 0.0], "joins": "L1.end"}, {"at": [20.0, 15.0]}]}).ok
    settle(qtbot, canvas, 3)
    assert ed.report.uncounted == 2 and full_status(window) == SENTENCE, full_status(window)
    offer = offer_drawn(window)
    qtbot.mouseClick(offer, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: full_status(window) == "Sketch1: 6 degrees of freedom", timeout=30000)
    assert ed.report.dof == 6 and not ed.report.uncounted and not offer.isVisible()
    # the bound stays low through the replay-parity check (Mr. Hamilton's row 2 of session PP38): a count is a read with
    # no line in the record of commands, so the replay does not count, and the check leaves out what a count changes


PARTIAL = "Constraint colours not complete: the check of which curves are fixed ran out of time at this change"


def is_constrained_white(rgb) -> bool:
    """``theme.SKETCH_CONSTRAINED`` (225, 225, 225): a fully constrained curve, light and neutral."""
    return min(rgb) >= 185 and max(rgb) - min(rgb) <= 30


def drawn_share(window, canvas, session, qtbot, a, b, predicate, want: float = 0.75) -> float:
    """The share of the segment a-b (sketch places) drawn in ``predicate``'s colour on a canvas grab, polled for up to a
    second until it reaches ``want``."""
    pa, pb = at(canvas, session, *a), at(canvas, session, *b)
    share = 0.0
    for _ in range(11):
        image, ratio = grab_canvas(window, canvas)
        share = coverage(image, ratio, pa, pb, predicate)
        if share >= want:
            break
        qtbot.wait(100)
    else:  # kept for the reading of a failure
        OUT.mkdir(parents=True, exist_ok=True)
        image.save(str(OUT / f"count_freedoms_{predicate.__name__}.png"))
    return share


def fixed_joined_and_free(session) -> None:
    """L1 fixed; L2 from its end, vertical and dimensioned (fully determined, drawn constrained once the probe reaches
    it); L3 from L2's end, free (two freedoms, so the probe has work). Left of and below the origin, on the canvas's dark
    background, clear of the sample body the sketch fixture opens on."""
    assert session.execute("sketch.line", {"points": [{"at": [-40.0, -5.0]}, {"at": [-20.0, -5.0]}]}).ok
    assert session.execute("sketch.constraint.fix", {"refs": ["L1"]}).ok
    assert session.execute("sketch.line", {"points": [{"at": [-20.0, -5.0], "joins": "L1.end"}, {"at": [-20.0, -20.0]}]}).ok
    assert session.execute("sketch.constraint.horizontal_vertical", {"refs": ["L2"]}).ok
    assert session.execute("sketch.dimension", {"type": "distance", "refs": ["L2.start", "L2.end"]}).ok
    (dimension,) = session.active_sketch.sketch.dimensions  # its line off L2, which it was drawn along
    assert session.execute("sketch.dimension.move", {"dimension": dimension, "offset": [-8.0, 0.0]}).ok
    assert session.execute("sketch.line", {"points": [{"at": [-20.0, -20.0], "joins": "L2.end"}, {"at": [-5.0, -20.0]}]}).ok


def test_a_probe_cut_short_shows_nothing_fixed_says_so_and_a_click_on_the_offer_finishes_it(window, canvas, session, qtbot, monkeypatch):
    """Decision 444: a colour the probe did not finish is never shown as a settled reading. The probe's budget set to
    nothing: L2, fully determined, is drawn free on the canvas (not yet reached), the status bar says in one sentence
    that the colours are not complete and offers "Count them"; a click finishes the check in a worker and L2 is drawn
    constrained, the sentence and the offer gone, the editor's message the count's."""
    monkeypatch.setattr(solve_module, "DEFAULT_PROBE_BUDGET_S", 0.0)
    ed = start_sketch_on_xy(qtbot, canvas, session)
    fixed_joined_and_free(session)
    settle(qtbot, canvas, 3)
    assert not ed.report.probe_complete and not ed.report.constrained["L2"], (ed.report.probe_complete, ed.report.constrained)
    free = drawn_share(window, canvas, session, qtbot, (-20.0, -7.0), (-20.0, -18.0), is_sketch_blue)
    assert free >= 0.75, f"L2 is not drawn free while its colour is not known ({free:.2f} of its samples in the sketch blue)"
    assert full_status(window) == PARTIAL, full_status(window)
    offer = offer_drawn(window)
    qtbot.mouseClick(offer, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: full_status(window) == "Sketch1: 2 degrees of freedom", timeout=30000)
    assert ed.report.probe_complete and ed.report.constrained["L2"] and not ed.report.constrained["L3"] and not offer.isVisible()
    assert ed.message == ed.report.message == "", (ed.message, ed.report.message)
    fixed = drawn_share(window, canvas, session, qtbot, (-20.0, -7.0), (-20.0, -18.0), is_constrained_white)
    assert fixed >= 0.75, f"L2 is not drawn constrained after the count ({fixed:.2f} of its samples in the constrained colour)"


def test_a_tools_words_keep_the_partial_colours_sentence_and_its_offer_after_them(window, canvas, session, qtbot, monkeypatch):
    """Session PP38's review, blocker 2: decision 444's sentence and offer were shown on the "sketch" event, and a modify
    tool's own words, said after its commit on the "message" event, replaced the sentence and took the offer for good.
    Trim by real input with the probe cut short (the round 2 review's major 2: by the tool, as the person meets it): the
    status bar holds Trim's words, then the sentence, and "Count them" beside."""
    monkeypatch.setattr(solve_module, "DEFAULT_PROBE_BUDGET_S", 0.0)
    ed = start_sketch_on_xy(qtbot, canvas, session)
    fixed_joined_and_free(session)
    assert session.execute("sketch.line", {"points": [{"at": [-12.0, -25.0]}, {"at": [-12.0, -15.0]}]}).ok  # crossing L3
    settle(qtbot, canvas, 3)
    toolbar_run(qtbot, window, "sketch.trim")
    QApplication.instance().processEvents()
    click(qtbot, canvas, at(canvas, session, -12.0, -23.0))  # the piece of L4 below L3
    settle(qtbot, canvas, 3)
    assert not ed.report.probe_complete and ed.message, (ed.report.probe_complete, ed.message)
    words = ed.message.rstrip()
    assert full_status(window) == f"{words}{'' if words.endswith('.') else '.'} {PARTIAL}", (full_status(window), ed.message)
    offer_drawn(window)
    key(qtbot, window, Qt.Key.Key_Escape)  # Trim ends


COUNT_PARTIAL = "Constraint colours not complete: the count's check of which curves are fixed did not finish in its 10 minutes"


def test_a_count_whose_probe_ran_out_says_so_in_its_own_words_and_offers_nothing_again(window, canvas, session, qtbot, monkeypatch):
    """Mr. Hamilton's row 4 of session PP38: a count the person asked for whose own probe did not finish (one 31.9 s
    diagnosis a split of a 2,000-segment anchored piece) brought back the change's sentence and the offer, untrue after
    a count. The count's probe budget set to nothing, counted as typed (at once, in this process): its own sentence,
    and no offer."""
    monkeypatch.setattr(solve_module, "DEFAULT_PROBE_BUDGET_S", 0.0)
    monkeypatch.setattr(solve_module, "COUNT_PROBE_BUDGET_S", 0.0)
    ed = start_sketch_on_xy(qtbot, canvas, session)
    fixed_joined_and_free(session)
    settle(qtbot, canvas, 3)
    assert full_status(window) == PARTIAL, full_status(window)
    assert session.execute("sketch.count_freedoms", {}).ok
    settle(qtbot, canvas, 3)
    assert ed.report.counted and not ed.report.probe_complete, (ed.report.counted, ed.report.probe_complete)
    assert full_status(window) == COUNT_PARTIAL, full_status(window)
    offer = window.statusBar().findChild(QToolButton, "status_offer")
    assert offer is None or not offer.isVisible(), "the count was offered again after the person's own count"


def test_a_refusals_fix_and_a_tools_prompt_keep_their_own_rules_while_the_count_is_short(window, canvas, session, qtbot, monkeypatch):
    """Session PP39's review round 2, blocker 1: with a short report every message was said again with the sentence after
    it, so a refusal's offered fix gave way to "Count them" (item E6b) and a tool's prompt stayed after the tool ended
    (P38, U88). With a piece not counted, by real input: Fillet refused for two lines that do not meet still offers its
    fix, and when Escape ends the tool its words go from the bar."""
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", 1)
    ed = start_sketch_on_xy(qtbot, canvas, session)
    assert session.execute("sketch.line", {"points": [{"at": [-45.0, -30.0]}, {"at": [-35.0, -30.0]}]}).ok
    assert session.execute("sketch.line", {"points": [{"at": [-35.0, -30.0], "joins": "L1.end"}, {"at": [-35.0, -20.0]}]}).ok
    for a, b in (((0.0, -20.0), (20.0, -20.0)), ((30.0, -15.0), (30.0, 10.0))):
        assert session.execute("sketch.line", {"points": [{"at": list(a)}, {"at": list(b)}]}).ok
    settle(qtbot, canvas, 3)
    assert ed.report.uncounted == 2, ed.report.uncounted
    toolbar_run(qtbot, window, "sketch.fillet")
    QApplication.instance().processEvents()
    click(qtbot, canvas, at(canvas, session, 15, -20))  # the first line
    click(qtbot, canvas, at(canvas, session, 30, 0))  # the second: they do not meet, so the fillet is refused
    settle(qtbot, canvas, 3)
    assert full_status(window).startswith("The lines do not meet: the fillet would touch"), full_status(window)
    offer_drawn(window, FIX_LABEL)  # on the bar's pixels (round 3's note: it was judged on the widget's state)
    words = ed.tool_words
    assert words, "the refusal is the tool's own words"
    key(qtbot, window, Qt.Key.Key_Escape)  # Fillet ends: its own words go with it
    settle(qtbot, canvas, 3)
    assert ed.tool is None and words not in full_status(window), full_status(window)


def test_a_drag_after_a_count_says_the_sentence_and_no_count_that_no_longer_holds(window, canvas, session, qtbot, monkeypatch):
    """Session PP39's review round 2, blocker 1 (c): after a count the bar held its label, and the next drag, which
    leaves the piece uncounted again, said that label back before the sentence ("6 degrees of freedom. Degrees of
    freedom not counted: ..."). Counted by a click on the offer, then a free end dragged by real input: the sentence
    alone, and the offer."""
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", 1)
    ed = start_sketch_on_xy(qtbot, canvas, session)
    assert session.execute("sketch.line", {"points": [{"at": [0.0, 0.0]}, {"at": [20.0, 0.0]}]}).ok
    assert session.execute("sketch.line", {"points": [{"at": [20.0, 0.0], "joins": "L1.end"}, {"at": [20.0, 15.0]}]}).ok
    settle(qtbot, canvas, 3)
    qtbot.mouseClick(offer_drawn(window), Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: full_status(window) == "Sketch1: 6 degrees of freedom", timeout=30000)
    drag(qtbot, canvas, at(canvas, session, 20.0, 15.0), at(canvas, session, 24.0, 18.0))
    settle(qtbot, canvas, 3)
    assert ed.report.uncounted == 2 and full_status(window) == SENTENCE, full_status(window)
    offer_drawn(window)


def low_end_of_the_crossing_line(ed) -> float:
    """The lower end of the line at x -12 (L4, crossing L3), in the sketch's millimetres."""
    (line,) = [e for e in ed.sketch.entities.values() if e.type == "line" and abs(e.start[0] + 12.0) < 1e-6 and abs(e.end[0] + 12.0) < 1e-6]
    return min(line.start[1], line.end[1])


@pytest.mark.parametrize("then", ["undo", "delete"])
def test_a_commits_words_cleared_by_the_next_command_never_come_back_before_the_sentence(window, canvas, session, qtbot, monkeypatch, then):
    """Session PP39's review round 3, blocker 1: the bar's whole text (``said()``) outlived a message Qt cleared, so after
    Trim's words and Escape, Undo or Delete by key (each clears the bar as it starts and says nothing of its own) brought
    "Trimmed this line. <sentence>" back, no longer true and kept past the next command (decision 57). By real input with
    the probe cut short: the bar holds the sentence alone, and "Count them" beside it."""
    monkeypatch.setattr(solve_module, "DEFAULT_PROBE_BUDGET_S", 0.0)
    ed = start_sketch_on_xy(qtbot, canvas, session)
    fixed_joined_and_free(session)
    assert session.execute("sketch.line", {"points": [{"at": [-12.0, -25.0]}, {"at": [-12.0, -15.0]}]}).ok  # crossing L3
    settle(qtbot, canvas, 3)
    toolbar_run(qtbot, window, "sketch.trim")
    QApplication.instance().processEvents()
    click(qtbot, canvas, at(canvas, session, -12.0, -23.0))  # the piece of L4 below L3
    settle(qtbot, canvas, 3)
    words = ed.message.rstrip()
    assert words and low_end_of_the_crossing_line(ed) > -21.0 and full_status(window).startswith(words), (full_status(window), ed.message)
    key(qtbot, window, Qt.Key.Key_Escape)  # Trim ends; what it did stays to be read (decision 57)
    settle(qtbot, canvas, 3)
    assert ed.tool is None and full_status(window).startswith(words), full_status(window)
    if then == "undo":
        key(qtbot, window, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
        settle(qtbot, canvas, 3)
        assert low_end_of_the_crossing_line(ed) == pytest.approx(-25.0), "the trim was not undone"
    else:
        click(qtbot, canvas, at(canvas, session, -12.0, -17.0))  # what Trim left of L4
        (picked,) = ed.selection
        key(qtbot, window, Qt.Key.Key_Delete)
        settle(qtbot, canvas, 3)
        assert picked not in ed.sketch.entities, f"{picked} was not deleted"
    assert not ed.report.probe_complete, (ed.report.probe_complete, ed.report.status)
    assert full_status(window) == PARTIAL, full_status(window)
    offer_drawn(window)


def test_a_message_shortened_to_nothing_is_cleared_with_the_next_command_too(window, canvas, session, qtbot, monkeypatch):
    """Session PP40's review round 4, major 1: where the bar has no room the message is shortened to nothing and its
    whole text kept (its tooltip), and Qt's clear of an empty message says nothing, so the next command left the whole
    text standing: after Trim's words, Escape and Ctrl+Z by key the tooltip still read "Trimmed this line. <sentence>",
    past the next command (decision 57). With the bar's room at 0: the tooltip holds the sentence alone."""
    from jjcad.ui.main_window import StatusBar

    monkeypatch.setattr(solve_module, "DEFAULT_PROBE_BUDGET_S", 0.0)
    monkeypatch.setattr(StatusBar, "message_room", lambda self: 0)
    ed = start_sketch_on_xy(qtbot, canvas, session)
    fixed_joined_and_free(session)
    assert session.execute("sketch.line", {"points": [{"at": [-12.0, -25.0]}, {"at": [-12.0, -15.0]}]}).ok  # crossing L3
    settle(qtbot, canvas, 3)
    toolbar_run(qtbot, window, "sketch.trim")
    QApplication.instance().processEvents()
    click(qtbot, canvas, at(canvas, session, -12.0, -23.0))  # the piece of L4 below L3
    settle(qtbot, canvas, 3)
    bar = window.statusBar()
    words = ed.message.rstrip()
    assert words and not bar.currentMessage() and bar.toolTip().startswith(words), (bar.currentMessage(), bar.toolTip())
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas, 3)
    key(qtbot, window, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    settle(qtbot, canvas, 3)
    assert low_end_of_the_crossing_line(ed) == pytest.approx(-25.0), "the trim was not undone"
    assert bar.toolTip() == PARTIAL, bar.toolTip()


def test_a_timed_message_shortened_to_nothing_goes_on_its_timer(window, qtbot, monkeypatch):
    """Session PP40's review round 4, major 1: a message on a timer, shortened to nothing where the bar has no room,
    kept its whole text and tooltip for good, since Qt's timer clears an empty message without a word. Its own timer
    takes them."""
    from jjcad.ui.main_window import StatusBar

    monkeypatch.setattr(StatusBar, "message_room", lambda self: 0)
    bar = window.statusBar()
    bar.showMessage("Saved Bracket.jjcad", 150)
    assert not bar.currentMessage() and bar.toolTip() == bar.said() == "Saved Bracket.jjcad", (bar.currentMessage(), bar.toolTip())
    qtbot.waitUntil(lambda: bar.toolTip() == "", timeout=3000)
    assert bar.said() == ""


def test_a_message_shown_again_outlives_the_first_showings_timer(window, qtbot, monkeypatch):
    """Session PP40's review round 5, a note: the timer of a message shown as nothing cleared the whole text of a later
    showing of the same words with no timer. Shown on a timer, then again with none: it stands past the first's time."""
    from jjcad.ui.main_window import StatusBar

    monkeypatch.setattr(StatusBar, "message_room", lambda self: 0)
    bar = window.statusBar()
    bar.showMessage("Saved Bracket.jjcad", 100)
    bar.showMessage("Saved Bracket.jjcad", 0)
    qtbot.wait(400)
    assert bar.toolTip() == bar.said() == "Saved Bracket.jjcad", (bar.toolTip(), bar.said())


def test_a_second_count_still_running_when_the_first_ends_offers_no_count(window, canvas, session, qtbot, monkeypatch):
    """Session PP40's review round 5, a note: the first count's end cleared the running count's marker, so a tool ended
    during the second count offered "Count them" again. Two counts held unfinished, the first then ended: Sketch
    Dimension by its key, Escape; the bar says the second count is running, and offers nothing."""
    from types import SimpleNamespace

    monkeypatch.setattr(solve_module, "COUNT_LIMIT", 1)
    ed = start_sketch_on_xy(qtbot, canvas, session)
    assert session.execute("sketch.line", {"points": [{"at": [0.0, 0.0]}, {"at": [20.0, 0.0]}]}).ok
    assert session.execute("sketch.line", {"points": [{"at": [20.0, 0.0], "joins": "L1.end"}, {"at": [20.0, 15.0]}]}).ok
    settle(qtbot, canvas, 3)
    jobs = [SimpleNamespace(id=f"held{n}", done=False, result=None, message="stopped by the test", state="cancelled") for n in (1, 2)]
    queue = list(jobs)
    monkeypatch.setattr(session.jobs, "start", lambda kind, params: queue.pop(0))
    counting = "Counting the degrees of freedom of Sketch1..."
    try:
        qtbot.mouseClick(offer_drawn(window), Qt.MouseButton.LeftButton)
        session.invoke("sketch.count_freedoms")  # the second, from the command, while the first runs
        jobs[0].done = True
        qtbot.waitUntil(lambda: "could not be counted" in full_status(window), timeout=3000)  # the first one's end
        key(qtbot, window, Qt.Key.Key_D)
        settle(qtbot, canvas, 3)
        key(qtbot, window, Qt.Key.Key_Escape)
        settle(qtbot, canvas, 3)
        offer = window.statusBar().findChild(QToolButton, "status_offer")
        assert ed.tool is None and full_status(window) == counting, full_status(window)
        assert offer is None or not offer.isVisible(), "the count was offered again while the second count ran"
    finally:
        jobs[1].done = True
        qtbot.waitUntil(lambda: "could not be counted" in full_status(window), timeout=3000)


def test_a_tool_ended_while_the_persons_count_runs_offers_no_second_count(window, canvas, session, qtbot, monkeypatch):
    """Session PP40's review round 4, major 2: the bar's sentence said again when a tool ends offered "Count them" while
    the person's own count was still running (the tool's start had cleared "Counting..."), so a second click started a
    second worker. The count held unfinished: a click on the offer, Sketch Dimension by its key, Escape; the bar says
    the count is running again, and offers nothing."""
    from types import SimpleNamespace

    monkeypatch.setattr(solve_module, "COUNT_LIMIT", 1)
    ed = start_sketch_on_xy(qtbot, canvas, session)
    assert session.execute("sketch.line", {"points": [{"at": [0.0, 0.0]}, {"at": [20.0, 0.0]}]}).ok
    assert session.execute("sketch.line", {"points": [{"at": [20.0, 0.0], "joins": "L1.end"}, {"at": [20.0, 15.0]}]}).ok
    settle(qtbot, canvas, 3)
    held = SimpleNamespace(id="held", done=False, result=None, message="stopped by the test", state="cancelled")
    started = []
    monkeypatch.setattr(session.jobs, "start", lambda kind, params: started.append(kind) or held)
    counting = "Counting the degrees of freedom of Sketch1..."
    try:
        qtbot.mouseClick(offer_drawn(window), Qt.MouseButton.LeftButton)
        assert started == ["sketch.count"] and full_status(window) == counting, (started, full_status(window))
        key(qtbot, window, Qt.Key.Key_D)
        settle(qtbot, canvas, 3)
        assert ed.tool is not None and full_status(window) == ed.tool_words, full_status(window)
        key(qtbot, window, Qt.Key.Key_Escape)
        settle(qtbot, canvas, 3)
        offer = window.statusBar().findChild(QToolButton, "status_offer")
        assert ed.tool is None and full_status(window) == counting, full_status(window)
        assert offer is None or not offer.isVisible(), "the count was offered again while the person's own count ran"
    finally:
        held.done = True  # the poll ends ("could not be counted") and stops its timer
        qtbot.waitUntil(lambda: "could not be counted" in full_status(window), timeout=3000)


def test_a_drag_after_a_count_with_the_colours_cut_short_says_the_sentence_alone(window, canvas, session, qtbot, monkeypatch):
    """Session PP39's review round 3, major 2: the drag test above passed against round 2's old code too, since a drag's
    own message is the sentence there and wrote over the joined words. With the probe cut short a drag says nothing of
    its own, so only a later report's rule is left: counted by a click on the offer, then L3's free end dragged by real
    input, the bar holds the sentence alone, never the count's label before it, and "Count them" beside it."""
    monkeypatch.setattr(solve_module, "DEFAULT_PROBE_BUDGET_S", 0.0)
    ed = start_sketch_on_xy(qtbot, canvas, session)
    fixed_joined_and_free(session)
    settle(qtbot, canvas, 3)
    qtbot.mouseClick(offer_drawn(window), Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: full_status(window) == "Sketch1: 2 degrees of freedom", timeout=30000)
    drag(qtbot, canvas, at(canvas, session, -5.0, -20.0), at(canvas, session, -3.0, -24.0))
    settle(qtbot, canvas, 3)
    free_end = ed.sketch.entities["L3"].end
    assert free_end[1] < -22.0 and not ed.report.probe_complete and not ed.report.counted, (free_end, ed.report.probe_complete, ed.report.counted)
    assert full_status(window) == PARTIAL, full_status(window)
    offer_drawn(window)


def test_a_tools_prompt_goes_when_it_ends_and_the_sentence_comes_back_with_its_offer(window, canvas, session, qtbot, monkeypatch):
    """Session PP39's review round 3, major 3 and its note: no test failed without the guard that keeps a tool's prompt
    out of the sentence's join (the Fillet refusal carries a fix, so the fixes guard alone skipped it), and a tool's
    prompt took the sentence and the offer away for the rest of that report. With a piece not counted, Sketch Dimension
    started by its key: its prompt stands alone; Escape ends it, the prompt goes and the sentence is back, "Count them"
    beside it."""
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", 1)
    ed = start_sketch_on_xy(qtbot, canvas, session)
    assert session.execute("sketch.line", {"points": [{"at": [0.0, 0.0]}, {"at": [20.0, 0.0]}]}).ok
    assert session.execute("sketch.line", {"points": [{"at": [20.0, 0.0], "joins": "L1.end"}, {"at": [20.0, 15.0]}]}).ok
    settle(qtbot, canvas, 3)
    assert full_status(window) == SENTENCE, full_status(window)
    key(qtbot, window, Qt.Key.Key_D)
    settle(qtbot, canvas, 3)
    prompt = ed.tool_words
    assert ed.tool is not None and prompt and full_status(window) == prompt, (full_status(window), prompt)
    key(qtbot, window, Qt.Key.Key_Escape)  # the tool ends: its prompt goes
    settle(qtbot, canvas, 3)
    assert ed.tool is None and full_status(window) == SENTENCE, full_status(window)
    offer_drawn(window)
