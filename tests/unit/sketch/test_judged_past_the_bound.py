"""Item E14, decision 481 (queue row Q28; the ``hamilton`` subagent's FAIL of session PP40, row 1): on a sketch piece too
large to count at each change (past ``COUNT_LIMIT``) a new constraint, a new dimension and Toggle Driving are judged by
that piece's own count, by the same rule and in the same sentence as below the bound, never by the freedoms an
uncounted piece leaves out of the report. The typed way (a script, the assistant, a test) judges at once in this process
with the job's own function; the window's way runs it in a worker (``tests/ui/sketch/test_judged_in_a_worker.py``).

Each case is run twice on a fresh session: with the bound below the free 40-segment outline (its diagnosis work 416,000)
and with the bound out of reach, and the two answers must be the same, word for word."""

from __future__ import annotations

import math
import re

import pytest

from jjcad.core.sketch import solve as solve_module
from tests.unit.sketch.test_pieces import outline

BOUND = 10_000  # below the free 40-segment outline's diagnosis work (416,000), above a lone dimensioned line's
OUT_OF_REACH = 10**15


@pytest.fixture
def make_session(monkeypatch):
    """A fresh session with an open sketch, the bound set to ``limit``. The names' search budget (``NAMING_BUDGET_S``,
    S156: past it none is named) is out of reach, so the two answers compared word for word name the same whatever the
    machine's speed: on the hosted runner the search below the bound spent its 0.3 s and named none, past it the
    worker's named the Vertical (run 1136)."""
    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import Registry
    from jjcad.core.session import Session
    from jjcad.core.sketch.editor import SketchEditor

    managers = []
    monkeypatch.setattr(SketchEditor, "NAMING_BUDGET_S", 120.0)

    def make(limit: int):
        monkeypatch.setattr(solve_module, "COUNT_LIMIT", limit)
        registry = Registry()
        manager = PluginManager(registry)
        manager.discover_builtin()
        managers.append(manager)
        session = Session(registry)
        assert session.execute("sketch.create", {"plane": "XY"}).ok
        return session

    yield make
    for manager in managers:
        manager.unload_all()


def free_outline(session) -> list[str]:
    """A free 40-segment outline, lines and semicircles in turn (L1 is a line), committed; past ``BOUND`` it is not
    counted at the change."""
    editor = session.active_sketch
    ids = outline(editor.sketch, 40, fixed=False)
    editor.commit("Edit sketch")
    return ids


UNCOUNTED = re.compile(r"\.? ?Degrees of freedom not counted: a piece of [\d,]+ curves is too large to count at each change")


def said(result) -> tuple:
    """What a command's answer says: done or not, its code, its words (a dimension's driven flag with them). A change
    done says what the sketch says after it, past the bound that its freedoms are not counted (true there, and the
    one sentence a change past the bound adds), so that sentence is left out of what is compared."""
    if not result.ok:
        return (False, result.error.code, result.error.message)
    value = result.value if isinstance(result.value, dict) else {}
    return (True, value.get("driven"), UNCOUNTED.sub("", value.get("message", "")))


def both(make_session, case) -> tuple[list, list]:
    """``case(session, ids)``'s answers past the bound and within it, each on a fresh session."""
    past = make_session(BOUND)
    ids = free_outline(past)
    assert past.active_sketch.report.uncounted == 40, "the outline is counted at the change: the bound is not below it"
    answers_past = case(past, ids)
    within = make_session(OUT_OF_REACH)
    ids = free_outline(within)
    assert not within.active_sketch.report.uncounted
    return answers_past, case(within, ids)


def test_horizontal_on_a_line_of_a_free_outline_past_the_bound_is_added(make_session):
    """Before: refused with "Already satisfied by the existing constraints, so nothing was added", which is untrue."""

    def case(session, ids):
        editor = session.active_sketch
        before = set(editor.sketch.constraints)
        out = [said(session.execute("sketch.constraint.horizontal_vertical", {"refs": [ids[0]]}))]
        added = [editor.sketch.constraints[c] for c in editor.sketch.constraints if c not in before]
        line = editor.sketch.entities[ids[0]]
        out.append([(c.type, c.refs) for c in added])
        out.append(round(abs(line.start[0] - line.end[0]) if added and added[0].type == "vertical" else abs(line.start[1] - line.end[1]), 9))
        return out

    past, within = both(make_session, case)
    assert past[0][0] and past[1] and past[2] == 0.0, past
    assert past == within, (past, within)


def test_a_distance_dimension_on_a_line_of_it_is_driving(make_session):
    """Before: made driven ("set by the other constraints and dimensions"), though nothing sets the line's length."""

    def case(session, ids):
        return [said(session.execute("sketch.dimension", {"type": "distance", "refs": [f"{ids[2]}.start", f"{ids[2]}.end"]}))]

    past, within = both(make_session, case)
    assert past[0][0] and past[0][1] is False, past
    assert past == within, (past, within)


def test_toggle_driving_on_it_is_allowed(make_session):
    """A dimension placed driven from the start, then Toggle Driving. Before: refused as over-constraining the sketch."""

    def case(session, ids):
        made = session.execute("sketch.dimension", {"type": "distance", "refs": [f"{ids[2]}.start", f"{ids[2]}.end"], "driven": True})
        assert made.ok, made.error
        return [said(session.execute("sketch.toggle_driven", {"dimension": made.value["dimension"]}))]

    past, within = both(make_session, case)
    assert past[0][0] and past[0][1] is False, past
    assert past == within, (past, within)


def test_a_truly_redundant_constraint_is_still_refused_after_a_count_too(make_session):
    """Horizontal (Vertical, by the line's slope) added, then the same again: refused with the same sentence as below the
    bound; then the person's own count (Count them), and the same again: still refused. Before: the first was refused,
    and after a count a redundant one went in unjudged (the count's freedoms against a report that leaves them out)."""

    def case(session, ids):
        editor = session.active_sketch
        out = [said(session.execute("sketch.constraint.horizontal_vertical", {"refs": [ids[0]]}))]
        out.append(said(session.execute("sketch.constraint.horizontal_vertical", {"refs": [ids[0]]})))
        assert session.execute("sketch.count_freedoms", {}).ok
        assert editor.report.counted and not editor.report.uncounted
        held = len(editor.sketch.constraints)
        out.append(said(session.execute("sketch.constraint.horizontal_vertical", {"refs": [ids[0]]})))
        out.append(len(editor.sketch.constraints) - held)
        return out

    past, within = both(make_session, case)
    assert past[0][0], past
    assert past[1][:2] == (False, "sketch.constraint.redundant") and past[2][:2] == (False, "sketch.constraint.redundant") and past[3] == 0, past
    assert past == within, (past, within)


def test_a_redundant_constraint_beside_a_counted_large_piece_is_refused(make_session, monkeypatch):
    """A line far from the outline, made horizontal, the sketch counted by the person (Count them), then Horizontal on the
    line again: refused, as below the bound. The judge is the degrees of freedom, not the id PlaneGCS names (it names one
    member of a dependent group, not always the new one: KB A3), so here the solver names none. Before: the count's
    freedoms (the outline's with the line's) against a report that leaves the uncounted outline out read a fall, so the
    second Horizontal went in unjudged."""
    from jjcad.solver.planegcs_backend import PlaneGCSBackend

    real = PlaneGCSBackend.solve

    def naming_none(self, *args, **kwargs):
        result = real(self, *args, **kwargs)
        result.redundant = []
        return result

    monkeypatch.setattr(PlaneGCSBackend, "solve", naming_none)

    def case(session, ids):
        editor = session.active_sketch
        line = editor.sketch.add_line((100.0, 0.0), (110.0, 0.0))
        editor.commit("Edit sketch")
        first = session.execute("sketch.constraint.horizontal_vertical", {"refs": [line.id]})
        assert first.ok, first.error
        assert session.execute("sketch.count_freedoms", {}).ok
        assert editor.report.counted and not editor.report.uncounted
        held = len(editor.sketch.constraints)
        return [said(session.execute("sketch.constraint.horizontal_vertical", {"refs": [line.id]})), len(editor.sketch.constraints) - held]

    past, within = both(make_session, case)
    assert past[0][:2] == (False, "sketch.constraint.redundant") and past[1] == 0, past
    assert past == within, (past, within)


def test_a_conflicting_constraint_past_the_bound_is_refused_in_the_same_sentence(make_session):
    """L1 and L3 each made Vertical (by their slope), then Perpendicular between them: refused as a conflict in the same
    words as below the bound (the second line would collapse), the sketch as it was; past the bound the judgement's own
    solve finds it."""

    def case(session, ids):
        editor = session.active_sketch
        out = [said(session.execute("sketch.constraint.horizontal_vertical", {"refs": [ids[0]]}))]
        out.append(said(session.execute("sketch.constraint.horizontal_vertical", {"refs": [ids[2]]})))
        held = editor.sketch.to_params()
        out.append(said(session.execute("sketch.constraint.perpendicular", {"refs": [ids[0], ids[2]]})))
        out.append(editor.sketch.to_params() == held)
        return out

    past, within = both(make_session, case)
    assert past[0][0] and past[1][0], past
    assert past[2][:2] == (False, "sketch.constraint.conflict") and past[2][2].startswith("Perpendicular cannot be added") and past[3], past
    assert past == within, (past, within)


def test_a_redundant_dimension_past_the_bound_is_made_driven_naming_what_sets_it(make_session):
    """L1 made Vertical (by its slope) and dimensioned, then a second aligned dimension on its ends: its length is set
    already, so it is made driven, the sketch's words naming what sets it, as below the bound."""

    def case(session, ids):
        refs = [f"{ids[0]}.start", f"{ids[0]}.end"]
        out = [said(session.execute("sketch.constraint.horizontal_vertical", {"refs": [ids[0]]}))]
        out.append(said(session.execute("sketch.dimension", {"type": "distance", "refs": refs})))
        out.append(said(session.execute("sketch.dimension", {"type": "distance", "refs": refs})))
        return out

    past, within = both(make_session, case)
    assert past[1][:2] == (True, False) and past[2][:2] == (True, True) and "d1" in past[2][2], past
    assert past == within, (past, within)


def test_an_answer_given_for_another_trial_is_refused_and_never_judged_here(make_session, monkeypatch, caplog):
    """The window hands the add the answer its worker gave (``SketchEditor.judged``); one given for another trial is
    refused in one sentence, nothing changed, and the piece is not counted on this thread instead; the log says so
    (session PP43's ledger, ``editor.py:449``)."""
    import logging

    from jjcad.core.sketch import judgement

    caplog.set_level(logging.WARNING, logger="jjcad.core.sketch.editor")
    session = make_session(BOUND)
    ids = free_outline(session)
    editor = session.active_sketch
    params = editor.sketch.to_params()
    counted: list[str] = []
    monkeypatch.setattr(judgement, "judge", lambda given, report=None: counted.append(str(given["item"])) or {})
    editor.judged = ({"with": {}, "without": {}, "item": "K999"}, {})
    result = session.execute("sketch.constraint.horizontal_vertical", {"refs": [ids[0]]})
    assert not result.ok and result.error.code == "sketch.edit.unsolved" and "changed while it was checked" in result.error.message, result
    # the whole sentence (session PP43's ledger, ``editor.py:450``)
    assert re.fullmatch(r"(Horizontal|Vertical) was not added: the sketch changed while it was checked, so nothing changed\. Try it again\.", result.error.message), result.error.message
    assert [m for m in caplog.messages if re.fullmatch(r"A check's answer was given for another change than (Horizontal|Vertical): refused", m)], caplog.messages
    assert not counted, f"the piece was counted on this thread: {counted}"
    assert editor.sketch.to_params() == params


def test_while_a_check_runs_the_design_takes_no_other_edit(make_session):
    """``Session.held`` set (a check in a worker that an edit waits on): an edit command and Undo are refused in its
    sentence with ``command.held``; a read still runs."""
    session = make_session(BOUND)
    ids = free_outline(session)
    editor = session.active_sketch
    params = editor.sketch.to_params()
    session.held = "Wait for the check of Horizontal to finish, or Cancel it: the sketch takes no other edit while it runs."
    edit = session.execute("sketch.constraint.horizontal_vertical", {"refs": [ids[2]]})
    undo = session.execute("edit.undo", {})
    read = session.execute("sketch.count_freedoms", {})
    assert not edit.ok and edit.error.code == "command.held" and edit.error.message == session.held, edit
    assert not undo.ok and undo.error.code == "command.held", undo
    assert read.ok, read.error
    assert editor.sketch.to_params() == params
    session.held = ""
    assert session.execute("sketch.constraint.horizontal_vertical", {"refs": [ids[2]]}).ok


def test_the_judge_job_answers_in_a_worker_as_it_answers_at_once(make_session):
    """The window's way: the ``sketch.judge`` job, run in a worker on the piece with the new constraint and without it,
    answers as the typed way's call in this process does (the same function): one freedom fewer with Vertical on L1,
    the line solved vertical."""
    session = make_session(BOUND)
    from jjcad.core.sketch import Sketch

    sketch = Sketch()
    ids = outline(sketch, 40, fixed=False)
    without = sketch.to_params()
    constraint = sketch.add_constraint("vertical", [ids[0]])
    params = {"with": sketch.to_params(), "without": without, "item": constraint.id, "naming": True}
    job = session.jobs.start("sketch.judge", params)
    assert job.wait(120.0) and job.result is not None, job.snapshot()
    from jjcad.core.sketch.judgement import judge

    assert job.result == judge(params), "the worker's answer is not the one the same function gives at once"
    assert job.result["status"] == "ok" and job.result["dof"] == job.result["dof_without"] - 1, job.result
    (line,) = [e for e in job.result["entities"] if e["id"] == ids[0]]
    assert abs(line["start"][0] - line["end"][0]) < 1e-9, line


def look(session, command_id: str, params: dict):
    """The window's look before an add (``SketchEditor.probe``), made as ``judging.run_judged`` makes it."""
    from jjcad.core.execute import ExecuteContext, with_defaults
    from jjcad.core.schema import empty

    spec = session.registry.command(command_id)
    values = with_defaults(dict(params), spec.params if spec.params is not None else empty())
    return session.active_sketch.probe(lambda: spec.execute(ExecuteContext(session, "user", False), values))


def adds(session, ids) -> dict[str, tuple[str, dict]]:
    """Each add the window looks before, on the outline: a new constraint, a new dimension, Toggle Driving (on a
    dimension placed driven first) and Fix."""
    made = session.execute("sketch.dimension", {"type": "distance", "refs": [f"{ids[2]}.start", f"{ids[2]}.end"], "driven": True})
    assert made.ok, made.error
    return {
        "constraint": ("sketch.constraint.horizontal_vertical", {"refs": [ids[0]]}),
        "dimension": ("sketch.dimension", {"type": "distance", "refs": [f"{ids[0]}.start", f"{ids[0]}.end"]}),
        "driving": ("sketch.toggle_driven", {"dimension": made.value["dimension"]}),
        "fix": ("sketch.constraint.fix", {"refs": [ids[0]]}),
        "fixes": ("sketch.constraint.fix", {"refs": [ids[0], ids[2]]}),  # Fix on several items, one commit
    }


@pytest.mark.parametrize("add", ["constraint", "dimension", "driving", "fix", "fixes"])
def test_the_look_finds_the_trial_past_the_bound_and_keeps_nothing(make_session, add):
    """Mr. Hamilton's row 3 (S219 (2)), decision 514: the look (``probe``) runs the add's own execute on a copy of the
    working copy and stops where it would be judged: past the bound it gives the trial (its kind, the piece's 40
    curves, the new item with the piece cut with it and without it), and the working copy, its report and words, the
    d-number counter, the design and its undo steps are as they were, nothing told to the window; below the bound it
    gives none. Fix's trial (row 6) is solved with it, its freedoms not counted (``counted`` False)."""
    session = make_session(BOUND)
    ids = free_outline(session)
    editor = session.active_sketch
    kind = "fix" if add.startswith("fix") else add
    command_id, params = adds(session, ids)[add]
    told: list[str] = []
    editor.subscribe(told.append)
    held = (editor.sketch.to_params(), editor.report, editor.message, editor.tool_words, session.document.dimension_counter, session.undo.depth)
    feature = dict(session.document.features[-1].params)
    trial = look(session, command_id, params)
    assert trial is not None and trial.kind == kind and trial.curves == 40, trial
    assert trial.params["item"] in {i["id"] for i in (*trial.params["with"]["constraints"], *trial.params["with"].get("dimensions", []))}, trial.params["item"]
    assert trial.params["counted"] is (kind != "fix") and (trial.params["without"] is None) is (kind == "fix"), (trial.params["counted"], trial.params["without"] is None)
    after = (editor.sketch.to_params(), editor.report, editor.message, editor.tool_words, session.document.dimension_counter, session.undo.depth)
    assert after == held and session.document.features[-1].params == feature and not told, (told, after == held)
    below = make_session(OUT_OF_REACH)
    ids = free_outline(below)
    command_id, params = adds(below, ids)[add]
    assert look(below, command_id, params) is None


@pytest.mark.parametrize("kind", ["constraint", "fix"])
def test_a_matching_answer_is_taken_and_the_piece_never_judged_here(make_session, monkeypatch, kind):
    """Mr. Hamilton's row 3 (S219 (2)), decision 514: the window hands the add the answer its worker gave for the trial
    the look found (``SketchEditor.judged``): the add takes it, says what the typed way's own judgement says, word for
    word, and judges nothing on this thread."""
    from jjcad.core.sketch import judgement

    at_once = make_session(BOUND)
    command_id, params = adds(at_once, free_outline(at_once))[kind]
    expected = said(at_once.execute(command_id, params))
    session = make_session(BOUND)
    command_id, params = adds(session, free_outline(session))[kind]
    trial = look(session, command_id, params)
    answer = judgement.judge(trial.params)
    counted: list[str] = []
    monkeypatch.setattr(judgement, "judge", lambda given, report=None: counted.append(str(given["item"])) or {})
    session.active_sketch.judged = (trial.params, answer)
    assert said(session.execute(command_id, params)) == expected and expected[0], expected
    assert not counted, f"the piece was judged on this thread with an answer given: {counted}"


def test_a_failed_solve_is_answered_without_counting_the_piece_without_it(make_session, monkeypatch):
    """Mr. Hamilton's row 8 (S219 (3)): a trial whose piece does not solve with the new item is refused on that solve
    alone, so the judge answers without counting the piece without it (a count never read)."""
    from jjcad.core.sketch import judgement

    session = make_session(BOUND)
    ids = free_outline(session)
    for line in (ids[0], ids[2]):
        assert session.execute("sketch.constraint.horizontal_vertical", {"refs": [line]}).ok
    trial = look(session, "sketch.constraint.perpendicular", {"refs": [ids[0], ids[2]]})
    real = judgement.solve_sketch
    sides: list[bool] = []
    monkeypatch.setattr(judgement, "solve_sketch", lambda sketch, **kw: sides.append(kw.get("write", True)) or real(sketch, **kw))
    answer = judgement.judge(trial.params)
    assert answer["status"] in ("failed", "degenerate") and (answer["conflicting"] or answer["degenerate"]), answer
    assert sides == [True], f"the piece was solved or counted {len(sides)} times: {sides}"


def test_a_fix_naming_any_sketch_constraints_command_goes_through_the_look(make_session, monkeypatch):
    """The review's round 1 on ``534638d``, major 1: a fix the status bar offers whose command adds what is judged past
    the bound goes through the window's look (``judging.run_judged``), an add-on's constraint command too (API 1.7
    registers it under its own id; ``Fix`` is public since 1.19); a fix that adds nothing judged runs at once. Before:
    only the built-in ids by their text, so an add-on's Coincident fix ran at once."""
    from dataclasses import replace

    from jjcad.api import PluginContext
    from jjcad.core.errors import Fix
    from jjcad.core.sketch.constraints import spec_by_type
    from jjcad.plugins.sketch import controller, judging
    from jjcad.plugins.sketch.constraint_ops import CONSTRAINT_PARAMS, constraint_operation

    session = make_session(BOUND)
    ctx = PluginContext(session.registry, "joiner")
    ctx.register_command(
        "joiner.join", "Join", lambda s: None, "Sketch", kind="operation", permission="edit", needs=("design", "sketch"), params=CONSTRAINT_PARAMS,
        execute=constraint_operation("joiner_coincident"),
    )  # fmt: skip
    ctx.register_sketch_constraint("joiner_coincident", replace(spec_by_type("coincident"), type="joiner_coincident"), "joiner.join")
    looked: list[str] = []
    ran: list[str] = []
    monkeypatch.setattr(judging, "run_judged", lambda _session, command_id, _params, _go: looked.append(command_id) or False)
    monkeypatch.setattr(session, "invoke", lambda command_id, params=None: ran.append(command_id))
    for command in ("joiner.join", "sketch.constraint.coincident", "sketch.dimension", "sketch.toggle_driven", "edit.delete", "sketch.extend"):
        controller.run_fix(session, Fix(command, {}, "mend it"))
    assert looked == ["joiner.join", "sketch.constraint.coincident", "sketch.dimension", "sketch.toggle_driven"], looked
    assert ran == ["edit.delete", "sketch.extend"], ran


@pytest.mark.parametrize("window", [True, False])
def test_an_add_judged_at_once_with_a_window_open_is_said_and_fails_its_ui_test(make_session, window):
    """Mr. Hamilton's row 2 (S219 (2)), decision 514: with a window open (a stand-in for ``Session.ui``), an add past the
    bound judged at once on the window's thread says so in a warning naming its command, and the UI fixture's watcher
    (``tests/judged_at_once.py``) fails the test that makes it; with no window (a script, the assistant, a replay)
    nothing is said. Before: nothing was recorded."""
    from types import SimpleNamespace

    from tests import judged_at_once

    session = make_session(BOUND)
    ids = free_outline(session)
    if window:
        session.ui = SimpleNamespace()
    with judged_at_once.watching() as found:
        result = session.execute("sketch.constraint.horizontal_vertical", {"refs": [ids[0]]})
    assert result.ok, result.error
    if not window:
        assert found == [], found
        judged_at_once.fail_on(found)
        return
    assert len(found) == 1 and "by sketch.constraint.horizontal_vertical" in found[0] and "piece of 40 curves" in found[0], found
    # the whole sentence (session PP43's ledger, ``editor.py:73`` and ``:74``)
    assert re.fullmatch(
        r"(Horizontal|Vertical) on a piece of 40 curves was judged at once on the window's thread, by sketch\.constraint\.horizontal_vertical: "
        r"a window's add past the bound goes through its look first \(jjcad\.plugins\.sketch\.judging\.run_judged\)", found[0]), found[0]
    with pytest.raises(pytest.fail.Exception, match="sketch.constraint.horizontal_vertical"):
        judged_at_once.fail_on(found)


def test_fix_on_many_items_of_one_piece_loads_that_piece_once(make_session, monkeypatch):
    """The review's round on the final code ``4cbf66c``, blocker 1: Fix on several items (a box round everything, then
    Fix) made its trial by loading the piece of each new Fix alone, nothing kept, so the window's look and the run each
    loaded one piece as many times as there were Fixes, on the window's thread. The look of Fix on 20 lines of the
    outline loads that piece once."""
    session = make_session(BOUND)
    ids = free_outline(session)
    loads: list[int] = []
    real = solve_module._load
    monkeypatch.setattr(solve_module, "_load", lambda *a, **k: loads.append(1) or real(*a, **k))
    lines = [i for i in ids if i.startswith("L")][:20]
    trial = look(session, "sketch.constraint.fix", {"refs": lines})
    assert trial is not None and trial.kind == "fix" and trial.curves == 40, trial
    assert len(loads) == 1, f"the look loaded the piece {len(loads)} times for 20 Fixes"


def test_fix_on_items_of_several_pieces_cuts_every_piece_past_the_bound_and_none_below_it(make_session, monkeypatch):
    """The review's round on blocker 1's fix, major 1: Fix on several items whose picks lie in several pieces (a lone line
    below the bound picked first, then a line of each of two separate outlines past it) makes one trial of the two
    large pieces, each loaded once, the lone line's piece loaded and left out; the lone line alone makes none."""
    session = make_session(BOUND)
    editor = session.active_sketch
    first = outline(editor.sketch, 40, fixed=False)
    second = outline(editor.sketch, 40, fixed=False)
    lone = editor.sketch.add_line((300.0, 0.0), (310.0, 4.0)).id
    editor.commit("Edit sketch")
    loads: list[int] = []
    real = solve_module._load
    monkeypatch.setattr(solve_module, "_load", lambda *a, **k: loads.append(1) or real(*a, **k))
    trial = look(session, "sketch.constraint.fix", {"refs": [lone, first[0], second[0]]})
    assert trial is not None and trial.kind == "fix" and trial.curves == 80, trial
    cut = {e["id"] for e in trial.params["with"]["entities"]}
    assert lone not in cut and set(first) <= cut and set(second) <= cut, sorted(cut)[:6]
    assert len(loads) == 3, f"the look loaded {len(loads)} pieces for picks in 3"
    assert look(session, "sketch.constraint.fix", {"refs": [lone, f"{lone}.start"]}) is None


def test_fix_on_several_items_given_an_answer_for_another_trial_is_refused_in_its_own_code(make_session, monkeypatch):
    """The review's round on ``4cbf66c``, major 2: Fix on several items refused because the window's answer was for
    another trial keeps its code (``sketch.edit.unsolved``), as one constraint's and a dimension's do, never the
    values' ``command.params.invalid`` that blames the person's picks."""
    from jjcad.core.sketch import judgement

    session = make_session(BOUND)
    ids = free_outline(session)
    editor = session.active_sketch
    params = editor.sketch.to_params()
    monkeypatch.setattr(judgement, "judge", lambda given, report=None: {})
    editor.judged = ({"with": {}, "without": None, "item": "K999"}, {})
    result = session.execute("sketch.constraint.fix", {"refs": [ids[0], ids[2]]})
    assert not result.ok and result.error.code == "sketch.edit.unsolved" and "changed while it was checked" in result.error.message, result
    assert editor.sketch.to_params() == params


def test_fix_refused_past_the_bound_says_what_it_conflicts_with_as_below_it(make_session, monkeypatch):
    """The review's round on ``4cbf66c``, major 3: Fix's one judgement (reference 9.3) is its refusal. L1's start fixed,
    L1 made level (or upright) and dimensioned, its end pulled off its place, then Fix on that end: refused, "Fix cannot
    be added: it conflicts with ...", past the bound in the same words as below it; and with the window's answer given
    for that trial, nothing of the piece is judged or diagnosed on this thread."""
    from jjcad.core.sketch import judgement
    from jjcad.core.sketch.constraints import spec_by_type
    from jjcad.solver.planegcs_backend import PlaneGCSBackend

    fix = spec_by_type("fix")

    def pulled(session, ids):
        editor = session.active_sketch
        line = editor.sketch.entities[ids[0]]
        editor.add_constraint(fix, [f"{ids[0]}.start"])
        editor.add_constraint(spec_by_type("horizontal_vertical"), [ids[0]])
        length = math.dist(line.start, line.end)
        editor.sketch.add_dimension("distance", [f"{ids[0]}.start", f"{ids[0]}.end"], length, dimension_id="d1")
        editor.commit("Add d1")
        x, y = editor.sketch.entities[ids[0]].end
        editor.sketch.set_point(f"{ids[0]}.end", x + 5.0, y + 3.0)  # off its determined place, then pinned there
        return editor

    def case(session, ids):
        editor = pulled(session, ids)
        return [editor.add_constraint(fix, [f"{ids[0]}.end"]), editor.message]

    past, within = both(make_session, case)
    assert past[0] is False and past[1].startswith("Fix cannot be added: it conflicts with "), past
    assert past == within, (past, within)
    session = make_session(BOUND)
    ids = free_outline(session)
    editor = pulled(session, ids)
    end = f"{ids[0]}.end"
    trial = editor.probe(lambda: editor.add_constraint(fix, [end]))
    assert trial is not None and trial.kind == "fix", trial
    answer = judgement.judge(trial.params)
    judged: list[str] = []
    real = PlaneGCSBackend._diagnose
    monkeypatch.setattr(judgement, "judge", lambda given, report=None: judged.append("judge") or {})
    monkeypatch.setattr(PlaneGCSBackend, "_diagnose", lambda self: judged.append("diagnose") or real(self))
    editor.judged = (trial.params, answer)
    refused = editor.add_constraint(fix, [end])
    assert refused is False and editor.message == past[1], editor.message
    assert not judged, f"the piece was judged or diagnosed on this thread with the answer given: {judged}"


def test_a_dimension_given_an_answer_for_another_trial_is_refused_in_its_own_code(make_session, monkeypatch):
    """The review's round 2, major 3 (b): the dimension's refusal of an answer the window gave for another trial keeps
    its code (``sketch.edit.unsolved``), as the constraint's does, never the values' ``command.params.invalid``."""
    from jjcad.core.sketch import judgement

    session = make_session(BOUND)
    ids = free_outline(session)
    editor = session.active_sketch
    params = editor.sketch.to_params()
    monkeypatch.setattr(judgement, "judge", lambda given, report=None: {})
    editor.judged = ({"with": {}, "without": {}, "item": "d999"}, {})
    result = session.execute("sketch.dimension", {"type": "distance", "refs": [f"{ids[2]}.start", f"{ids[2]}.end"]})
    assert not result.ok and result.error.code == "sketch.edit.unsolved" and "changed while it was checked" in result.error.message, result
    assert editor.sketch.to_params() == params


# -- session PP43's ledger of the mutation run on ``31079a8`` (decision 469 (b)) ---------------------------------------


def test_a_trials_job_holds_its_own_piece_alone(make_session):
    """``judgement.py:77`` and ``:78``: the job a trial makes for the worker is the piece that holds the new item, its
    entities, constraints and dimensions alone (decision 104: the pieces share no equation); a line apart, level and
    dimensioned, is sent neither with the new item nor without it."""
    session = make_session(BOUND)
    editor = session.active_sketch
    ids = outline(editor.sketch, 40, fixed=False)
    line = editor.sketch.add_line((300.0, 0.0), (310.0, 0.0))
    editor.sketch.add_constraint("horizontal", [line.id])
    editor.sketch.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 10.0, dimension_id="d1")
    editor.commit("Edit sketch")
    trial = look(session, "sketch.constraint.horizontal_vertical", {"refs": [ids[0]]})
    assert trial is not None and trial.curves == 40, trial
    mine = set(ids)
    for side in ("with", "without"):
        job = trial.params[side]
        assert {e["id"] for e in job["entities"]} == mine, side
        others = [c["id"] for c in job["constraints"] if not {r.split(".")[0] for r in c["refs"]} <= mine]
        assert others == [] and job.get("dimensions", []) == [], (side, others, job.get("dimensions"))


@pytest.mark.parametrize("add", ["dimension", "driving"])
@pytest.mark.parametrize("limit", [OUT_OF_REACH, BOUND])
def test_a_new_dimension_or_toggle_driving_solves_the_working_copy_once_before_its_commit(make_session, monkeypatch, add, limit):
    """``editor.py:1657``, ``:1798`` and ``:1799``: a new dimension and Toggle Driving solve the working copy once
    before their commit, below the bound to judge it and past it where its piece stands with the answer taken (the
    judgement's own counts are the judge's); a second solve, or none, is a whole sketch's load and solve on the window's
    thread, or a report the commit was never given."""
    from jjcad.core.sketch import editor as editor_module

    session = make_session(limit)
    ids = free_outline(session)
    command_id, params = adds(session, ids)[add]
    calls: list[str] = []
    solve = editor_module.solve_sketch
    commit = editor_module.SketchEditor.commit
    monkeypatch.setattr(editor_module, "solve_sketch", lambda *a, **k: calls.append("solve") or solve(*a, **k))
    monkeypatch.setattr(editor_module.SketchEditor, "commit", lambda self, *a, **k: calls.append("commit") or commit(self, *a, **k))
    result = session.execute(command_id, params)
    assert result.ok and "commit" in calls, (result.error, calls)
    assert calls[: calls.index("commit")] == ["solve"], calls


def test_the_trial_the_look_found_cannot_be_changed():
    """``judgement.py:35``: the trial the window's look found is the record its worker's answer is matched against when
    the add runs (``SketchEditor._judged``), so nothing may change it in between: it is frozen."""
    import dataclasses

    from jjcad.core.sketch.judgement import Trial

    trial = Trial("constraint", "Horizontal", "Horizontal was not added", {"item": "K1"}, 40)
    with pytest.raises(dataclasses.FrozenInstanceError):
        trial.params = {"item": "K2"}  # type: ignore[misc]


def judged_twice() -> tuple[dict, str]:
    """A judge's job, as ``judgement.trial`` makes it: the free 40-segment outline with a Horizontal on L1, and a second
    Horizontal on L1, which the first already sets. The first's id."""
    from jjcad.core.sketch import Sketch

    sketch = Sketch()
    ids = outline(sketch, 40, fixed=False)
    first = sketch.add_constraint("horizontal", [ids[0]])
    without = sketch.to_params()
    again = sketch.add_constraint("horizontal", [ids[0]])
    return {"with": sketch.to_params(), "without": without, "item": again.id, "counted": True, "naming": True}, first.id


def test_the_judge_names_what_sets_the_item_only_within_its_jobs_own_budget():
    """``judgement.py:98``: the names' search spends the budget the trial gives the job (the editor's own
    ``NAMING_BUDGET_S``), never the module's default: a job whose budget is spent before the search names none, one with
    time to spare names the Horizontal that already sets the new one."""
    from jjcad.core.sketch.judgement import judge

    params, first = judged_twice()
    assert judge({**params, "budget": 120.0})["named"] == [first]
    spent = judge({**params, "budget": -1.0})
    assert spent["status"] == "ok" and spent["named"] == [] and spent["dof"] >= spent["dof_without"], spent


@pytest.mark.parametrize("counted", [True, False])
def test_the_judge_tells_its_job_each_step_as_it_starts_it(counted):
    """``judgement.py:100`` and ``:105``: the ``sketch.judge`` job tells the Job class each step as it starts it, the
    window's bar showing the words and the share done: at the start the count with the new item, halfway the count
    without it; a Fix's trial (``counted`` False) is its solve alone."""
    from jjcad.core.sketch import Sketch
    from jjcad.core.sketch.judgement import judge

    if counted:
        params, _first = judged_twice()
    else:
        sketch = Sketch()
        ids = outline(sketch, 40, fixed=False)
        fix = sketch.add_constraint("fix", [ids[0]])
        params = {"with": sketch.to_params(), "without": None, "item": fix.id, "counted": False, "naming": False}
    told: list[tuple] = []
    judge({**params, "budget": 120.0}, lambda fraction, message: told.append((fraction, message)))
    if counted:
        assert told == [(0.0, "Counting the piece's degrees of freedom with it"), (0.5, "Counting them without it")], told
    else:
        assert told == [(0.0, "Solving the piece with it")], told


def test_the_judge_and_its_names_search_colour_nothing(monkeypatch):
    """``judgement.py:102``: the judge's answer carries no colours, so none of its solves runs the constrained probe,
    whose budget in a count is ten minutes (``COUNT_PROBE_BUDGET_S``: a large anchored piece's probe is one 31.9 s
    diagnosis a split at 2,000 segments), the names' search's solves among them; and only its first solve, whose
    geometry the answer carries, writes it (``judgement.py:218``: a check's write-back, marks and seat come out of the
    names' 0.3 s budget, the ``hamilton`` subagent's reading of session PP43)."""
    from jjcad.core.sketch import judgement

    params, first = judged_twice()
    real = judgement.solve_sketch
    probes: list[bool] = []
    writes: list[bool] = []

    def spied(sketch, **kw):
        probes.append(kw.get("probe", True))
        writes.append(kw.get("write", True))
        return real(sketch, **kw)

    monkeypatch.setattr(judgement, "solve_sketch", spied)
    assert judgement.judge({**params, "budget": 120.0})["named"] == [first]
    assert len(probes) > 2 and not any(probes), probes
    assert writes[0] and not any(writes[1:]), writes


def triangle() -> tuple:
    """A triangle whose base is fixed whole and whose other two sides are dimensioned, with a new length on the base:
    the base's Fix sets it."""
    from jjcad.core.sketch import Sketch

    s = Sketch()
    corners = [(0.0, 0.0), (10.0, 0.0), (4.0, 7.0)]
    sides = [s.add_line(corners[i], corners[(i + 1) % 3]).id for i in range(3)]
    for i in range(3):
        s.add_constraint("coincident", [f"{sides[i]}.end", f"{sides[(i + 1) % 3]}.start"], badge=False)
    fix = s.add_constraint("fix", [sides[0]])
    s.add_dimension("distance", [f"{sides[1]}.start", f"{sides[1]}.end"], math.dist(corners[1], corners[2]))
    s.add_dimension("distance", [f"{sides[2]}.start", f"{sides[2]}.end"], math.dist(corners[2], corners[0]))
    new = s.add_dimension("distance", [f"{sides[0]}.start", f"{sides[0]}.end"], 10.0)
    return s, new.id, fix.id


def held_two_ways() -> tuple:
    """The same triangle, its base's start fixed and on the origin, its base's end joined to the second side's fixed
    start, the second side fixed whole and dimensioned, the third side's start fixed; a new length on the base (a case
    of session PP43's random search, seed 4343): the base's start Fix, the joint and the second side's start Fix set it."""
    from jjcad.core.sketch import Sketch

    s = Sketch()
    corners = [(0.0, 0.0), (10.0, 0.0), (4.0, 7.0)]
    l1, l2, l3 = (s.add_line(corners[i], corners[(i + 1) % 3]).id for i in range(3))
    s.add_constraint("coincident", [f"{l2}.end", f"{l3}.start"], badge=False)
    named = [s.add_constraint("fix", [f"{l1}.start"]).id]
    named.append(s.add_constraint("coincident", [f"{l1}.end", f"{l2}.start"], badge=False).id)
    named.append(s.add_constraint("fix", [f"{l2}.start"]).id)
    s.add_constraint("fix", [l2])
    s.add_constraint("coincident", [f"{l3}.end", f"{l1}.start"], badge=False)
    s.add_constraint("fix", [f"{l3}.start"])
    s.add_constraint("coincident", [f"{l1}.start", "origin"], badge=False)
    s.add_dimension("distance", [f"{l2}.start", f"{l2}.end"], math.dist(corners[1], corners[2]))
    new = s.add_dimension("distance", [f"{l1}.start", f"{l1}.end"], 10.0)
    return s, new.id, named


@pytest.mark.parametrize("case, checks_made", [("the base fixed whole", 3), ("held two ways", 12)])
def test_the_names_search_tries_the_new_items_neighbours_first_and_stops_at_the_set_it_finds(monkeypatch, case, checks_made):
    """``judgement.py:140``, ``:156``, ``:166``, ``:168`` and ``:169``: what already sets a new item is searched among
    its neighbours first (what shares an entity with it, read from its point references too); the set found is tried
    alone each time a candidate is kept and once the last neighbour is dropped, the search ending there. Past the bound
    each check is a count of seconds within the search's 0.3 s budget (S156), so a search that tries the far candidates
    first, tries its set alone at other times or never stops early names none there. The triangle's base length fixed
    whole: its Fix named after three checks (the new length alone, the Fix dropped, the Fix alone); held two ways,
    the base's start Fix, the joint and the second side's start Fix, after twelve."""
    from jjcad.core.sketch import Sketch, judgement

    if case == "the base fixed whole":
        sketch, new, fix = triangle()
        named = [fix]
    else:
        sketch, new, named = held_two_ways()
    real = judgement.redundant_without
    checks: list[int] = []
    monkeypatch.setattr(judgement, "redundant_without", lambda *a, **k: checks.append(1) or real(*a, **k))
    assert judgement.already_setting(Sketch.from_params(sketch.to_params()), new, 120.0) == named
    assert len(checks) == checks_made, f"{len(checks)} checks"


def test_the_names_search_reads_the_new_items_piece_alone():
    """``judgement.py:187``: the search counts only the piece that holds the new item (decision 104), its entities, its
    constraints and its dimensions; a line apart, level and dimensioned, adds no unknown to each of its counts."""
    from jjcad.core.sketch import Sketch
    from jjcad.core.sketch.judgement import piece_params

    sketch, new, _fix = triangle()
    apart = sketch.add_line((100.0, 0.0), (110.0, 0.0))
    sketch.add_constraint("horizontal", [apart.id])
    sketch.add_dimension("distance", [f"{apart.id}.start", f"{apart.id}.end"], 10.0)
    params = piece_params(Sketch.from_params(sketch.to_params()), new)
    assert {e["id"] for e in params["entities"]} == {"L1", "L2", "L3"}, [e["id"] for e in params["entities"]]
    assert all(apart.id not in {r.split(".")[0] for r in row["refs"]} for row in (*params["constraints"], *params["dimensions"])), params


@pytest.mark.parametrize("fixed", [False, True], ids=["a value the piece meets", "a value the piece cannot meet"])
def test_a_dimensions_new_value_past_the_bound_is_judged_by_its_pieces_own_solve(make_session, monkeypatch, fixed):
    """Item E14b (decision 524 (c)): a driving dimension's new value on a piece past the bound is judged by the piece's
    own solve (``judgement.judge``, the job the window runs in a worker), in the same words as within the bound: a value
    the piece meets is set, the line at its length; one it cannot meet (the line's two ends fixed) is refused naming what
    it conflicts with, the sketch as it was. Fails first today: the value is solved by the whole sketch's solve on the
    calling thread, never by the piece's own (judged 0 times), which held the window 241 s at 2,000 segments."""
    from jjcad.core.sketch import judgement

    judged: list[str] = []
    real = judgement.judge
    monkeypatch.setattr(judgement, "judge", lambda params, report=None: judged.append(str(params["item"])) or real(params, report))

    def case(session, ids):
        judged.clear()
        editor = session.active_sketch
        s = editor.sketch
        line = ids[0]
        if fixed:
            s.add_constraint("fix", [f"{line}.start"])
            s.add_constraint("fix", [f"{line}.end"])
        length = math.dist(s.point(f"{line}.start"), s.point(f"{line}.end"))
        s.add_dimension("distance", [f"{line}.start", f"{line}.end"], length, driven=True, dimension_id="d1")
        assert editor.commit("Edit sketch").ok
        editor.sketch.dimensions["d1"].driven = False
        assert editor.commit("Edit sketch").ok
        kept = editor.sketch.to_params()
        value = round(length + 1.0 if fixed else length * 1.5, 6)
        out = [said(session.execute("sketch.dimension.set", {"dimension": "d1", "value": f"{value}"}))]
        out.append(round(math.dist(editor.sketch.point(f"{line}.start"), editor.sketch.point(f"{line}.end")), 6))
        out.append(round(value, 6) if not fixed else round(length, 6))
        out.append(editor.sketch.to_params() == kept)
        out.append(list(judged))
        return out

    past, within = both(make_session, case)
    assert past[4] == ["d1"] and within[4] == [], (past[4], within[4])
    assert past[:4] == within[:4], (past, within)
    if fixed:
        assert not past[0][0] and "conflicts with the Fix constraints" in past[0][2] and past[3], past
    else:
        assert past[0][0] and past[1] == past[2] and not past[3], past


def test_a_move_whose_held_solve_fails_past_the_bound_is_diagnosed_and_named_as_within_it(monkeypatch):
    """Item E14b (decision 524 (c)): ``relocate.settle``'s failed quick solve past the bound, reached. A free 40-segment
    outline with A1 fixed; L1, joined to A1, moved 5 mm and held: the joint that crosses the selection's edge (K1) is
    dropped, as within the bound, in the same two rounds. Since item E14d (S244 (4) (b)) K1, between two constants and
    unmet as they stand, is dropped before any solve, so the piece's quick solve meets every equation at once (it failed,
    and was diagnosed to name K1, before); the window runs this relocation in its worker (decision 534)."""
    from jjcad.core.sketch import Sketch, relocate
    from jjcad.solver.planegcs_backend import PlaneGCSBackend

    real = PlaneGCSBackend.solve
    solves: list[tuple[bool, str]] = []

    def spied(self, *args, **kwargs):
        out = real(self, *args, **kwargs)
        if len(self._order) >= 40:  # the piece's solves; S247's confirming solve of K1 alone is not one
            solves.append((bool(kwargs.get("diagnose", True)), out.status))
        return out

    monkeypatch.setattr(PlaneGCSBackend, "solve", spied)
    answers = []
    for limit in (BOUND, OUT_OF_REACH):
        monkeypatch.setattr(solve_module, "COUNT_LIMIT", limit)
        sketch = Sketch()
        ids = outline(sketch, 40, fixed=False)
        sketch.add_constraint("fix", [ids[1]])
        assert solve_module.solve_sketch(sketch).ok
        line = sketch.entities[ids[0]]
        line.start, line.end = (line.start[0] + 5.0, line.start[1] + 5.0), (line.end[0] + 5.0, line.end[1] + 5.0)
        solves.clear()
        answers.append((relocate.settle(sketch, [ids[0]]), list(solves)))
    (past, past_solves), (within, _within_solves) = answers
    assert past == within and past.status == "ok" and past.dropped == ["K1"] and past.rounds == 2, (past, within)
    # past the bound: K1 dropped before any solve, the quick solve without a diagnosis met every equation
    assert past_solves == [(False, "ok")], past_solves


# -- session PP45: the review's round 1 on item E14b (S232) ------------------------------------------------------------


def dimensioned(session, ids, fixed: bool = False) -> float:
    """A driving distance dimension d1 on the outline's first line at its length (with ``fixed`` the line's two ends are
    fixed first), placed driven and then made driving on the working copy, so no judgement stands in its way: the
    line's length."""
    editor = session.active_sketch
    s = editor.sketch
    line = ids[0]
    if fixed:
        s.add_constraint("fix", [f"{line}.start"])
        s.add_constraint("fix", [f"{line}.end"])
    length = math.dist(s.point(f"{line}.start"), s.point(f"{line}.end"))
    s.add_dimension("distance", [f"{line}.start", f"{line}.end"], length, driven=True, dimension_id="d1")
    assert editor.commit("Edit sketch").ok
    editor.sketch.dimensions["d1"].driven = False
    assert editor.commit("Edit sketch").ok
    return length


def test_a_value_set_on_a_finished_sketch_is_looked_at_and_taken_by_the_editor_on_loan(make_session, monkeypatch):
    """The review's round 1 on item E14b, blocker 1 (S232): the value box over a shown dimension outside its sketch
    (reference 10.2) sets the value through ``sketch.dimension.set`` naming a finished sketch, which made an editor of
    its own for the edit: that editor neither looked nor was given the worker's answer, so the piece was judged on the
    window's thread (241 s at 2,000 segments for a value it cannot meet). The window lends the command the editor it
    made for the edit (``Session.sketch_on_loan``): the look on it stops at the trial with nothing set, and with the
    answer given to it the set takes the answer and judges nothing here. Fails first today: the look found no trial
    (the command's own editor set the value and judged the piece at once)."""
    from jjcad.core.execute import ExecuteContext, with_defaults
    from jjcad.core.schema import empty
    from jjcad.core.sketch import judgement
    from jjcad.core.sketch.editor import SketchEditor

    session = make_session(BOUND)
    ids = free_outline(session)
    length = dimensioned(session, ids)
    name = session.active_sketch.name
    assert session.execute("sketch.finish", {}).ok
    feature = next(f for f in session.document.features if f.name == name)
    kept, depth = feature.params, session.undo.depth
    judged: list[str] = []
    real = judgement.judge
    monkeypatch.setattr(judgement, "judge", lambda params, report=None: judged.append(str(params["item"])) or real(params, report))
    params = {"sketch": name, "dimension": "d1", "value": f"{round(length * 1.5, 6)}"}
    spec = session.registry.command("sketch.dimension.set")
    values = with_defaults(dict(params), spec.params if spec.params is not None else empty())
    lent = SketchEditor(session, feature)
    session.sketch_on_loan = lent
    try:
        trial = lent.probe(lambda: spec.execute(ExecuteContext(session, "user", False), values))
        assert trial is not None and trial.kind == "value" and trial.curves == 40, trial
        assert feature.params == kept and session.undo.depth == depth and not judged, (judged, session.undo.depth - depth)
        lent.judged = (trial.params, real(trial.params))
        result = session.execute("sketch.dimension.set", params)
    finally:
        session.sketch_on_loan = None
        lent.judged = None
        lent.leave()
    assert result.ok, result.error
    assert not judged, f"the piece was judged on this thread with the answer given to the editor on loan: {judged}"
    line = session.document.sketches[name].sketch.entities[ids[0]]
    assert math.dist(line.start, line.end) == pytest.approx(length * 1.5, abs=1e-6)
    # with no editor on loan (a script, the assistant) the command's own editor judges at once, as before
    again = session.execute("sketch.dimension.set", {**params, "value": f"{round(length * 1.2, 6)}"})
    assert again.ok and judged == ["d1"], (again.error, judged)


def test_an_editor_on_loan_serves_its_own_sketch_alone_and_never_beside_an_open_one(make_session):
    """The editor on loan is the command's only for the finished sketch it was made for, and only while no sketch is
    open: another name makes the command's own editor, and so does a sketch open at the time."""
    from types import SimpleNamespace

    from jjcad.core.execute import ExecuteContext
    from jjcad.core.sketch.editor import SketchEditor
    from jjcad.plugins.sketch.constraint_ops import _editor_for

    session = make_session(OUT_OF_REACH)
    first = session.active_sketch.name
    session.active_sketch.sketch.add_line((0.0, 0.0), (10.0, 0.0))
    session.active_sketch.commit("Edit sketch")
    assert session.execute("sketch.finish", {}).ok
    assert session.execute("sketch.create", {"plane": "XY"}).ok
    second = session.active_sketch.name
    assert session.execute("sketch.finish", {}).ok
    feature = next(f for f in session.document.features if f.name == first)
    lent = SketchEditor(session, feature)
    ctx = ExecuteContext(session, "user", False)
    try:
        session.sketch_on_loan = lent
        assert _editor_for(ctx, first) == (lent, False)
        other, temporary = _editor_for(ctx, second)
        assert other is not lent and temporary and other.name == second
        other.leave()
        session.sketch_on_loan = SimpleNamespace(name=first, feature=object())  # of a sketch no longer in the design
        gone, temporary = _editor_for(ctx, first)
        assert temporary and isinstance(gone, SketchEditor)
        gone.leave()
        session.sketch_on_loan = lent
        assert session.execute("sketch.edit", {"sketch": second}).ok
        own, temporary = _editor_for(ctx, first)
        assert own is not lent and temporary
        own.leave()
    finally:
        session.sketch_on_loan = None
        lent.leave()


def test_a_value_another_dimension_follows_into_a_second_piece_past_the_bound_cuts_that_piece_too(make_session, monkeypatch):
    """The review's note (f) on item E14b (S232): a dimension whose expression names the one set follows it, and where
    it lies in another piece past the bound that piece's solve was the window's thread's (the value's trial cut the set
    dimension's piece alone). Two separate 40-segment outlines, d2 on the second reading d1 on the first: the trial of
    d1's new value cuts both pieces, and with the worker's answer given nothing of either is solved here. Fails first
    today: a piece of 40 curves, the second solved on this thread."""
    from jjcad.core.sketch import judgement
    from jjcad.solver.planegcs_backend import PlaneGCSBackend

    session = make_session(BOUND)
    editor = session.active_sketch
    first = outline(editor.sketch, 40, fixed=False)
    second = outline(editor.sketch, 40, fixed=False)
    s = editor.sketch
    ends = {line: (f"{line}.start", f"{line}.end") for line in (first[0], second[0])}
    a, b = (math.dist(s.point(start), s.point(end)) for start, end in ends.values())
    s.add_dimension("distance", list(ends[first[0]]), a, driven=True, dimension_id="d1")
    s.add_dimension("distance", list(ends[second[0]]), b, driven=True, dimension_id="d2")
    assert editor.commit("Edit sketch").ok
    editor.sketch.dimensions["d1"].driven = False
    editor.sketch.dimensions["d2"].driven = False
    editor.sketch.dimensions["d2"].expr = f"d1 * {b / a!r}"
    assert editor.commit("Edit sketch").ok
    params = {"dimension": "d1", "value": f"{round(a * 1.5, 6)}"}
    trial = look(session, "sketch.dimension.set", params)
    assert trial is not None and trial.kind == "value" and trial.curves == 80, trial
    answer = judgement.judge(trial.params)
    solved: list[int] = []
    real = PlaneGCSBackend.solve
    monkeypatch.setattr(PlaneGCSBackend, "solve", lambda self, *args, **kwargs: solved.append(len(self._order)) or real(self, *args, **kwargs))
    editor.judged = (trial.params, answer)
    result = session.execute("sketch.dimension.set", params)
    editor.judged = None
    assert result.ok, result.error
    assert not solved, f"a piece was solved on this thread with the answer given: {solved}"
    now = editor.sketch
    lengths = [math.dist(now.point(start), now.point(end)) for start, end in ends.values()]
    assert lengths == pytest.approx([a * 1.5, b * 1.5], abs=1e-5), lengths


def test_a_value_only_the_mirror_solves_is_refused_past_the_bound_as_within_it(make_session, monkeypatch):
    """The review's major 5 on item E14b (S232): a value that would turn the sketch over (item E10's four-bar, its crank
    to 340 degrees) is refused past the bound by the piece's own solve in the same words and code as within it, the
    sketch as it was. Seen failing with ``flipped`` left out of the judge's answer."""
    from jjcad.core.sketch import judgement
    from tests.unit.sketch.test_flip_guard import FLIP_WORDS, four_bar

    judged: list[str] = []
    real = judgement.judge
    monkeypatch.setattr(judgement, "judge", lambda params, report=None: judged.append(str(params["item"])) or real(params, report))
    answers = []
    for limit in (1, OUT_OF_REACH):
        session = make_session(limit)
        editor = session.active_sketch
        editor.feature.params = {**four_bar().to_params(), "plane": editor.feature.params["plane"]}
        session.document.regenerate()
        editor.revert()
        before = editor.sketch.to_params()
        judged.clear()
        result = session.execute("sketch.dimension.set", {"dimension": "d1", "value": "340"})
        answers.append((said(result), editor.sketch.to_params() == before, list(judged)))
    past, within = answers
    assert past[2] == ["d1"] and within[2] == [], (past[2], within[2])
    assert past[0] == (False, "sketch.dimension.flips", f"d1 cannot be 340: {FLIP_WORDS}") and past[1], past
    assert past[:2] == within[:2], (past, within)


@pytest.mark.parametrize("limit", [OUT_OF_REACH, 1], ids=["within the bound", "past the bound"])
def test_an_offset_distances_new_value_reaches_its_solve_as_a_changing_value(monkeypatch, limit):
    """The review's note (g) on item E14b (S232): the value's trial read whether the piece is past the bound on the
    working copy itself, seating the offset's copies at the new distance before the solve, so the solve that keeps the
    sketch's sides (item E10) found no value changing and an offset distance's edit went unguarded, within the bound
    too. The trial of a value seats nothing: the solve is given the change (5 to 8), the copies go out to 8 and the
    source stays where it is; past the bound the answer's link distance is taken with its geometry. Fails first today:
    the guard was given no changing value."""
    from tests.unit.sketch.test_offset import SOURCE, offset_rectangle, the_link, xs_ys

    editor, _session = offset_rectangle()
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", limit)
    (dimension,) = editor.sketch.dimensions.values()
    source = {line: (editor.sketch.entities[line].start, editor.sketch.entities[line].end) for line in SOURCE}
    seen: list[dict] = []
    real = solve_module._solve_keeping_sides

    def spied(sketch, probe, previous, values, proven=None, given=None):
        seen.append(dict(values))
        return real(sketch, probe, previous, values, proven, given)

    monkeypatch.setattr(solve_module, "_solve_keeping_sides", spied)
    assert editor.set_dimension_expression(dimension.id, "8"), editor.message
    assert seen and seen[0] == {dimension.id: (5.0, 8.0)}, seen
    s = editor.sketch
    assert xs_ys(s) == ([-8.0, 48.0], [-8.0, 28.0]) and the_link(s).params["distance"] == pytest.approx(8.0)
    assert {line: (s.entities[line].start, s.entities[line].end) for line in SOURCE} == source


def test_a_cleaned_offsets_new_distance_past_the_bound_is_taken_with_its_link_distance_as_within_it(monkeypatch):
    """Session PP45's ledger of the mutation step (``editor.py:94`` to ``:96``, ``judgement.py:122``): the answer's
    offset link distances are taken with its geometry. A cleaned offset (the dumbbell's, eight copies of twelve
    sources, not one copy a source) is seated by a shift along its normals from the distance its link holds, so with
    the solved copies taken and the link's distance left at the old one the next solve shifted them a second time.
    The new distance past the bound leaves every curve, source and copy, where the same edit leaves it within the
    bound."""
    from tests.golden.sketch.offset_shapes import dumbbell
    from tests.unit.sketch.test_constraints import make
    from tests.unit.sketch.test_offset import the_link

    from jjcad.core.sketch import Sketch
    from jjcad.core.sketch import offset as off

    results = []
    for limit in (OUT_OF_REACH, 1):
        monkeypatch.setattr(solve_module, "COUNT_LIMIT", OUT_OF_REACH)
        s = Sketch()
        ids = dumbbell(s)
        editor, _session = make(s)
        assert editor.offset(ids[0], 1.5, -1), editor.message
        assert not off.one_to_one(the_link(editor.sketch))
        monkeypatch.setattr(solve_module, "COUNT_LIMIT", limit)
        (dimension,) = editor.sketch.dimensions.values()
        assert editor.set_dimension_expression(dimension.id, "1.2"), editor.message
        now = editor.sketch
        results.append(({e.id: {role: tuple(round(v, 6) for v in p) for role, p in e.points().items()} for e in now.entities.values()}, the_link(now).params["distance"]))
    (within, within_distance), (past, past_distance) = results
    assert past_distance == pytest.approx(1.2) and within_distance == pytest.approx(1.2)
    assert past == within, {e: (past[e], within[e]) for e in past if past[e] != within.get(e)}


@pytest.mark.parametrize("source, copy, radius", [("C1", "C2", 3.0), ("A1", "A2", 5.0)])
def test_an_offset_distance_that_collapses_the_copy_is_refused_past_the_bound_in_the_words_within_it(monkeypatch, source, copy, radius):
    """The reviewer's round 2, note 1: since a value's look seats nothing, an offset distance that would collapse its
    copy (a circle of radius 3, an arc of radius 5, offset 1 inward, the distance set to 5) is no longer refused before
    any trial past the bound: its piece's own solve names the collapse, in the words used within the bound, and
    nothing changes. Seen failing with the collapse left out of the judge's answer."""
    from jjcad.core.sketch import Sketch, judgement
    from tests.unit.sketch.test_constraints import make

    judged: list[str] = []
    real = judgement.judge
    monkeypatch.setattr(judgement, "judge", lambda params, report=None: judged.append(str(params["item"])) or real(params, report))
    answers = []
    for limit in (OUT_OF_REACH, 1):
        monkeypatch.setattr(solve_module, "COUNT_LIMIT", OUT_OF_REACH)
        s = Sketch()
        if source == "C1":
            s.add_circle((0.0, 0.0), radius)
        else:
            s.add_arc((0.0, 0.0), radius, 0.0, 1.0)
        editor, session = make(s)
        assert editor.offset(source, 1.0, -1, "one"), editor.message
        monkeypatch.setattr(solve_module, "COUNT_LIMIT", limit)
        (dimension,) = editor.sketch.dimensions.values()
        before, pushed = editor.feature.params, len(session.pushed)
        judged.clear()
        done = editor.set_dimension_expression(dimension.id, "5")
        kept = editor.feature.params == before and len(session.pushed) == pushed and editor.sketch.dimensions[dimension.id].value == 1.0
        answers.append((done, str(editor.message), kept, editor.sketch.entities[copy].radius, bool(judged)))
    within, past = answers
    assert within[4] is False and past[4] is True, (within[4], past[4])
    assert past[0] is False and "cannot be 5: The solution would collapse" in past[1] and "to nothing" in past[1] and past[2], past
    assert past[:4] == within[:4], (past, within)
