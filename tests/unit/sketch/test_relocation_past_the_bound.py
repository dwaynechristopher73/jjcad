"""Item E14d (decisions 534 and 541 (d); S244): a Move of any type or a Scale never solves or diagnoses a piece past
``COUNT_LIMIT`` on the window's thread.

Held pieces under the bound solve alone at once: ``settle``, ``fits()`` and ``seat_dragged`` solve only the pieces that
hold the selection, never a large free outline standing beside it (P100's row 2: a held-short translate solved the whole
working copy, the outline among it, up to 40 times in ``fits()`` and once more at each place in ``seat_dragged``).
A relocation whose held pieces include one past the bound runs whole in the ``sketch.judge`` worker (the operation, its
held selection and its rounds of dropped constraints); the window takes the answer and solves nothing of that piece
itself; the answer is in the same words as within the bound. Before any solve, a crossing constraint between two
constant sides that is unmet as they stand is dropped as a round's crossing constraint is (S244 (4) (b)): the held
solve of a line moved off a fixed arc it is joined to never reaches PlaneGCS's DogLeg on a system it cannot meet (more
than 600 s at 2,000 segments, S244).

The window's way here is ``run_judged``'s without a window: the look (``SketchEditor.probe``), the worker's judgement on
a thread of its own (the window runs it in a worker process), then the command with its answer. What is counted is what
runs on the calling thread."""

from __future__ import annotations

import math
import re
import threading

import pytest

from jjcad.core.sketch import solve as solve_module
from jjcad.solver.planegcs_backend import PlaneGCSBackend
from tests.unit.sketch.test_count_kept import beside_the_outline, numbers
from tests.unit.sketch.test_judged_past_the_bound import BOUND, OUT_OF_REACH
from tests.unit.sketch.test_pieces import outline


@pytest.fixture
def make_session(monkeypatch):
    """A fresh session with an open sketch, the bound set to ``limit`` (``test_judged_past_the_bound``'s, the names'
    search budget out of reach so two answers compared word for word name the same on any machine)."""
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


BESIDE = 100_000  # past the 40-segment outline's diagnosis work (416,000), short of the offset chain's beside it (18,125 held)
UNCOUNTED = re.compile(
    r"\.? ?Degrees of freedom not counted: (a piece of [\d,]+ curves is|[\d,]+ pieces of [\d,]+ curves in all are) too large to count at each change"
)


def said(result) -> tuple:
    """What a command's answer says: done or not, its code, its words; past the bound the sentence that its freedoms are
    not counted (true there, and the one sentence a change past the bound adds) is left out of what is compared."""
    if not result.ok:
        return (False, result.error.code, result.error.message)
    value = result.value if isinstance(result.value, dict) else {}
    return (True, UNCOUNTED.sub("", value.get("message", "")))


def window_way(session, command: str, params: dict):
    """The command as the window runs it: the look, then past the bound the worker's judgement on a thread of its own
    and the command with its answer. (the result, the look's trial or None)."""
    from jjcad.core.execute import ExecuteContext, with_defaults
    from jjcad.core.schema import empty
    from jjcad.core.sketch.judgement import judge

    editor = session.active_sketch
    spec = session.registry.command(command)
    values = with_defaults(dict(params), spec.params if spec.params is not None else empty())
    trial = editor.probe(lambda: spec.execute(ExecuteContext(session, "user", False), values))
    if trial is None:
        return session.execute(command, params), None
    answer: dict = {}
    worker = threading.Thread(target=lambda: answer.update(judge(trial.params)))
    worker.start()
    worker.join()
    assert answer, "the worker's judgement gave no answer"
    editor.judged = (trial.params, answer)
    try:
        return session.execute(command, params), trial
    finally:
        editor.judged = None


@pytest.fixture
def on_this_thread(monkeypatch):
    """Each solve and diagnosis made on the calling thread of a backend that holds any of ``watched`` (a set the test
    fills): ("solve" or "diagnose", how many of them it held, the caller in ``relocate``)."""
    import traceback

    watched: set[str] = set()
    made: list[tuple[str, int, str]] = []
    here = threading.get_ident()
    real_solve, real_diagnose = PlaneGCSBackend.solve, PlaneGCSBackend._diagnose

    def caller() -> str:
        names = [frame.name for frame in traceback.extract_stack()]
        return next((name for name in ("fits", "seat_dragged", "_held_pieces", "settle") if name in names), "elsewhere")

    def solve(self, *args, **kwargs):
        held = sum(1 for e in self._order if e in watched)
        if held and threading.get_ident() == here:
            made.append(("solve", held, caller()))
        return real_solve(self, *args, **kwargs)

    def diagnose(self):
        held = sum(1 for e in self._order if e in watched)
        if held and threading.get_ident() == here:
            made.append(("diagnose", held, caller()))
        return real_diagnose(self)

    monkeypatch.setattr(PlaneGCSBackend, "solve", solve)
    monkeypatch.setattr(PlaneGCSBackend, "_diagnose", diagnose)
    return watched, made


# -- the cases: each makes its sketch in the open sketch, commits it, and gives the command and its values ------------


def translate_held_short(session) -> tuple[list[str], str, dict]:
    """Beside the free outline: a chain from a fixed line, its links dimensioned, offset as a whole (the copies' link is
    what ``seat_dragged`` seats), and its last line A translated 30 mm, farther than the chain reaches: held short."""
    from jjcad.core.sketch.offset import offset_entities

    editor = session.active_sketch
    s = editor.sketch
    a = beside_the_outline(s)
    ring = list(s.entities)[:40]
    chain = [e for e in s.entities if e not in ring]
    offset_entities(s, chain[1], 2.0, 1, dimension=False)
    assert editor.commit("Edit sketch").ok
    return ring, "sketch.move", {"items": [a], "type": "translate", "dx": 30.0, "dy": 0.0}


def _joined_line(session, horizontal: bool, dimensioned: bool) -> tuple[list[str], str]:
    """The free outline and a line X from its first vertex straight out, X's start joined to L1's start; with
    ``horizontal`` X is held level, with ``dimensioned`` its length is a plain-number distance d1."""
    editor = session.active_sketch
    s = editor.sketch
    ring = outline(s, 40, fixed=False)
    start = s.point(f"{ring[0]}.start")
    x = s.add_line(start, (start[0] + 20.0, start[1]))
    s.add_constraint("coincident", [f"{ring[0]}.start", f"{x.id}.start"])
    if horizontal:
        s.add_constraint("horizontal", [x.id])
    if dimensioned:
        s.add_dimension("distance", [f"{x.id}.start", f"{x.id}.end"], 20.0, dimension_id="d1")
    assert editor.commit("Edit sketch").ok
    return ring, x.id


def rotate_dropping(session) -> tuple[list[str], str, dict]:
    """X held level and joined to the outline, turned 30 degrees about its far end: its Horizontal goes (the round of
    dropped constraints) and the free outline follows X's start (the held solve reaches the outline's piece)."""
    ring, x = _joined_line(session, horizontal=True, dimensioned=False)
    return ring, "sketch.move", {"items": [x], "type": "rotate", "angle": math.radians(30.0), "pivot": f"{x}.end"}


def scale_joined(session) -> tuple[list[str], str, dict]:
    """X, dimensioned and joined to the outline, scaled by 1.5 about its far end: d1 is rescaled and the free outline
    follows X's start."""
    ring, x = _joined_line(session, horizontal=False, dimensioned=True)
    return ring, "sketch.scale", {"items": [x], "point": f"{x}.end", "factor": 1.5}


CASES = {
    "a translate held short beside the outline (fits and seat_dragged)": translate_held_short,
    "a Rotate whose dropped rounds reach the outline": rotate_dropping,
    "a Scale of a line joined to the outline": scale_joined,
}


@pytest.mark.parametrize("case", list(CASES))
def test_a_relocation_past_the_bound_solves_and_diagnoses_none_of_the_outline_on_the_calling_thread(make_session, on_this_thread, case):
    """Decision 534: past the bound, the free outline is neither solved nor diagnosed on the calling thread. Beside it
    (the translate) the pieces holding the selection solve alone at once; where the held pieces include it (the Rotate,
    the Scale) the relocation is judged whole in the worker and the window takes its answer. Fails first today: the
    translate solved the whole working copy in ``fits()`` and ``seat_dragged`` (26 and 29 solves of the outline in the
    probe of session PP47); the Rotate and the Scale solved the outline's piece in ``settle`` on the calling thread."""
    watched, made = on_this_thread
    session = make_session(BESIDE if "beside" in case else BOUND)
    ring, command, params = CASES[case](session)
    watched.update(ring)
    assert session.active_sketch.report.uncounted >= 40, "the outline is counted at the change: the bound is not below it"
    made.clear()
    result, trial = window_way(session, command, params)
    assert result.ok, result.error
    assert not made, f"{case}: {len(made)} solves or diagnoses of the outline on the calling thread, the first {made[:4]}"
    assert (trial is not None) == (case != "a translate held short beside the outline (fits and seat_dragged)"), trial


def held_to_a_fixed_arc(session) -> tuple[list[str], str]:
    """S244's case at 40 segments: the free outline with its first arc A1 fixed; L1 (joined to A1) is what moves."""
    editor = session.active_sketch
    ring = outline(editor.sketch, 40, fixed=False)
    editor.sketch.add_constraint("fix", [ring[1]])
    assert editor.commit("Edit sketch").ok
    return ring, ring[0]


def s244_rotate(session):
    ring, line = held_to_a_fixed_arc(session)
    return ring, "sketch.move", {"items": [line], "type": "rotate", "angle": math.radians(20.0), "pivot": f"{line}.start"}


def s244_translate(session):
    ring, line = held_to_a_fixed_arc(session)
    return ring, "sketch.move", {"items": [line], "type": "translate", "dx": 5.0, "dy": 5.0}


def s244_scale(session):
    ring, line = held_to_a_fixed_arc(session)
    return ring, "sketch.scale", {"items": [line], "point": f"{line}.start", "factor": 1.5}


def s244_to_position(session):
    ring, line = held_to_a_fixed_arc(session)
    x, y = session.active_sketch.sketch.point(f"{line}.start")
    return ring, "sketch.move", {"items": [line], "type": "point_to_position", "from": f"{line}.start", "position": [x + 3.0, y]}


def s244_dimension(session):
    """S244's sketch with a driving distance d1 from L1's start to the fixed arc's far end; L1 turned about its end (on
    the arc): d1, between two constants and unmet once L1 turns, is dropped and named."""
    editor = session.active_sketch
    ring = outline(editor.sketch, 40, fixed=False)
    editor.sketch.add_constraint("fix", [ring[1]])
    s = editor.sketch
    s.add_dimension("distance", [f"{ring[0]}.start", f"{ring[1]}.end"], math.dist(s.point(f"{ring[0]}.start"), s.point(f"{ring[1]}.end")), dimension_id="d1")
    assert editor.commit("Edit sketch").ok
    return ring, "sketch.move", {"items": [ring[0]], "type": "rotate", "angle": math.radians(20.0), "pivot": f"{ring[0]}.end"}


ANSWERS = {
    **CASES,
    "S244's Rotate: L1 turned off the fixed arc it is joined to": s244_rotate,
    "S244's Translate: L1 moved off the fixed arc, refused": s244_translate,
    "S244's Scale: L1 scaled off the fixed arc": s244_scale,
    "S244's Point to Position: L1's start moved 3 mm, held by the fixed arc": s244_to_position,
    "S244's Rotate dropping a dimension to the fixed arc": s244_dimension,
}


@pytest.mark.parametrize("case", list(ANSWERS))
def test_a_relocation_judged_in_the_worker_answers_as_within_the_bound(make_session, case):
    """Decision 534: the answer past the bound, the worker's where the held pieces include the outline, is the answer
    within it, word for word and coordinate for coordinate: the move made, held short or refused, the constraints
    dropped named. Fails first today on the cases judged in the worker: the look finds no trial."""
    past = make_session(BESIDE if "beside" in case else BOUND)
    _ring, command, params = ANSWERS[case](past)
    result, trial = window_way(past, command, params)
    answer_past = (
        said(result),
        numbers(past.active_sketch.sketch),
        sorted(past.active_sketch.sketch.constraints),
        sorted(past.active_sketch.sketch.dimensions),
    )
    within = make_session(OUT_OF_REACH)
    _ring, command, params = ANSWERS[case](within)
    result_within = within.execute(command, params)
    answer_within = (
        said(result_within),
        numbers(within.active_sketch.sketch),
        sorted(within.active_sketch.sketch.constraints),
        sorted(within.active_sketch.sketch.dimensions),
    )
    assert (trial is not None) == ("beside" not in case), (case, trial)
    assert answer_past[0] == answer_within[0], (answer_past[0], answer_within[0])
    assert answer_past[2:] == answer_within[2:], (answer_past[2:], answer_within[2:])
    assert answer_past[1] == pytest.approx(answer_within[1], abs=1e-6)


def test_create_copy_past_the_bound_runs_at_once(make_session):
    """A copy moves no original and solves nothing held (its copies are free geometry), so it is made at once past the
    bound as within it: the look finds no trial."""
    session = make_session(BOUND)
    ring, line = held_to_a_fixed_arc(session)
    result, trial = window_way(session, "sketch.move", {"items": [line], "type": "translate", "dx": 5.0, "dy": 5.0, "copy": True})
    assert result.ok and trial is None, (result.error, trial)


def test_an_answer_for_another_relocation_is_refused_and_the_sketch_is_kept(make_session):
    """The worker's answer is taken only by the relocation it was made for: one given for another (the sketch changed
    while it was checked) is refused in one sentence, the sketch as it was, nothing judged here."""
    from jjcad.core.execute import ExecuteContext, with_defaults
    from jjcad.core.sketch.judgement import judge

    session = make_session(BOUND)
    _ring, command, params = s244_rotate(session)
    editor = session.active_sketch
    spec = session.registry.command(command)
    values = with_defaults(dict(params), spec.params)
    trial = editor.probe(lambda: spec.execute(ExecuteContext(session, "user", False), values))
    assert trial is not None
    kept = editor.sketch.to_params()
    editor.judged = ({**trial.params, "with": {**trial.params["with"], "entities": []}}, judge(trial.params))
    try:
        result = session.execute(command, params)
    finally:
        editor.judged = None
    assert not result.ok and "changed while it was checked" in result.error.message, result
    assert editor.sketch.to_params() == kept


# -- S244 (4) (b): a crossing constraint between two constant sides, unmet as they stand, goes before any solve ---------


@pytest.mark.parametrize("limit", [BOUND, OUT_OF_REACH], ids=["past the bound", "within it"])
def test_a_joint_between_a_held_line_and_a_fixed_arc_left_apart_is_dropped_before_any_solve(monkeypatch, limit):
    """S244 (4) (b): L1 moved 5 mm and held, its end joined to the fixed arc A1: the joint K1 cannot be met by any solve
    (both its sides are constants), so it is named and dropped before the held solve, which then meets every equation at
    its first try; the answer is the one before (K1 dropped). With nothing to drop (a Translate) the held solve is said to
    fail at once, and ``fits()`` is False, with no solve. Fails first today: the first held solve fails (at 2,000 segments
    past the bound it ran more than 600 s in PlaneGCS's DogLeg, S244)."""
    from jjcad.core.sketch import Sketch, relocate

    monkeypatch.setattr(solve_module, "COUNT_LIMIT", limit)
    solves: list[str] = []
    real = PlaneGCSBackend.solve

    def spied(self, *args, **kwargs):
        out = real(self, *args, **kwargs)
        if len(self._order) >= 40:  # the piece's held solves; S247's confirming solve of the joint alone is not one
            solves.append(out.status)
        return out

    def moved() -> tuple[Sketch, str]:
        sketch = Sketch()
        ids = outline(sketch, 40, fixed=False)
        sketch.add_constraint("fix", [ids[1]])
        assert solve_module.solve_sketch(sketch).ok
        line = sketch.entities[ids[0]]
        line.start, line.end = (line.start[0] + 5.0, line.start[1] + 5.0), (line.end[0] + 5.0, line.end[1] + 5.0)
        return sketch, ids[0]

    monkeypatch.setattr(PlaneGCSBackend, "solve", spied)
    sketch, line = moved()
    settled = relocate.settle(sketch, [line])
    assert settled.status == "ok" and settled.dropped == ["K1"], settled
    assert "failed" not in solves, f"the held solves' answers: {solves}"
    sketch, line = moved()
    solves.clear()
    assert relocate.settle(sketch, [line], drop=False).status == "failed"
    assert relocate.fits(sketch, [line]) is False
    assert not solves, f"held solves made for a joint no solve can meet: {solves}"


@pytest.mark.timing
def test_a_modify_commands_answer_lists_what_it_added_and_removed_in_one_pass():
    """Item E14d's figures (session PP47): a modify command's answer (``modify_ops._answer``, every Move, Scale, Trim and
    the rest) built the set of the ids before the edit once for each id after it, 20.4 s of its own time beside the
    8,000-segment import on the window's thread (cProfile of a Rotate's run with its answer). Here 15,000 ids: the
    answer's added and removed ids, the faster of two timings under its tier's limit. Fails first today (about 2 s)."""
    import os
    import time
    from types import SimpleNamespace

    from jjcad.core.sketch import Sketch
    from jjcad.plugins.sketch.modify_ops import _answer

    sketch = Sketch()
    for k in range(15000):
        sketch.add_line((float(k), 0.0), (float(k), 1.0))
    before = [*sketch.entities][1:] + ["L0gone"]
    editor = SimpleNamespace(sketch=sketch, name="Sketch1", message="")
    timings = []
    for _ in range(2):
        t0 = time.perf_counter()
        answer = _answer(editor, before, True)
        timings.append(time.perf_counter() - t0)
    limit = 1.0 if (os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI")) else 0.2
    print(
        f"\nthe answer of a modify command over 15,000 ids: {min(timings) * 1000:.1f} ms, the slower {max(timings) * 1000:.1f} ms (limit {limit * 1000:.0f} ms)"
    )
    assert answer["added"] == ["L1"] and answer["removed"] == ["L0gone"], answer
    assert min(timings) <= limit, f"the answer took {min(timings) * 1000:.1f} ms over 15,000 ids (limit {limit * 1000:.0f} ms)"


# -- the mutation step's survivors on E14d's lines, killed (S246) ------------------------------------------------------


@pytest.mark.parametrize(
    ("params", "what"),
    [
        ({"type": "translate", "dx": 5.0, "dy": 5.0}, "the move"),
        ({"type": "rotate", "angle": 0.3, "pivot": "L1.start"}, "the rotation"),
        (None, "the scale"),
    ],
    ids=["translate", "rotate", "scale"],
)
def test_a_relocations_check_names_the_move_the_rotation_or_the_scale(make_session, params, what):
    """``editor.py:1159``, ``:1234`` and ``:1237``, ``judgement.py:107`` and ``:132``: the look's trial is a relocation's,
    and the bar's words name what is checked and what was not made; the worker's first report says what it does."""
    from jjcad.core.execute import ExecuteContext, with_defaults
    from jjcad.core.sketch.judgement import judge
    from jjcad.plugins.sketch.judging import cancelled_words, checking_words, held_words

    session = make_session(BOUND)
    ring, line = held_to_a_fixed_arc(session)
    if params is None:
        command, values = "sketch.scale", {"items": [line], "point": f"{line}.start", "factor": 1.5}
    else:
        command, values = "sketch.move", {"items": [line], **params}
    spec = session.registry.command(command)
    trial = session.active_sketch.probe(lambda: spec.execute(ExecuteContext(session, "user", False), with_defaults(dict(values), spec.params)))
    assert trial is not None and trial.kind == "relocate", trial
    assert checking_words(trial, None) == f"Checking {what} against a piece of 40 curves"
    assert held_words(trial) == f"Wait for the check of {what} to finish, or Cancel it: the sketch takes no other edit while it runs."
    assert cancelled_words(trial) == f"{what[0].upper()}{what[1:]} was not made: its check was cancelled, so the sketch is as it was."
    told: list = []
    judge(trial.params, lambda fraction, message: told.append((fraction, message)))
    assert told[0] == (None, "Settling the sketch round the moved selection"), told


def test_a_refusal_or_parted_ends_from_the_worker_raise_as_the_operation_raises_them(make_session, monkeypatch):
    """``editor.py:1305`` to ``:1313``, ``judgement.py:117``, ``:145`` and ``:147``: a refusal the worker met comes back
    as JSON and is raised in the window with its words, code, what is at fault and its fix; a Tangent's parted ends come
    back as the solver's error naming the constraint (the window words it, ``_ends_apart``); any other solver error
    fails the job."""
    import json

    from jjcad.core.errors import Fix, code_of, coded
    from jjcad.core.execute import ExecuteContext, with_defaults
    from jjcad.core.sketch import judgement
    from jjcad.core.sketch import move as move_module
    from jjcad.core.sketch.model import SketchError
    from jjcad.solver.backend import SolverError, apart_of, ends_apart

    session = make_session(BOUND)
    _ring, command, params = s244_rotate(session)
    editor = session.active_sketch
    spec = session.registry.command(command)
    trial = editor.probe(lambda: spec.execute(ExecuteContext(session, "user", False), with_defaults(dict(params), spec.params)))
    fix = Fix("sketch.toggle_driven", {"dimension": "d1"}, "Make d1 driven")
    refused = coded(SketchError("The rotation cannot be made: d1 cannot be kept"), "sketch.pick.invalid", params=("items",), ids=("L1", "d1"), fixes=[fix])
    error = json.loads(json.dumps(judgement._refusal(refused)))
    with pytest.raises(SketchError) as raised:
        editor._take_relocation(editor.sketch.copy(), trial, {"status": "refused", "error": error})
    exc = raised.value
    said_back = (str(exc), code_of(exc), exc.error_params, exc.error_ids, exc.error_fixes)
    assert said_back == ("The rotation cannot be made: d1 cannot be kept", "sketch.pick.invalid", ("items",), ("L1", "d1"), (fix,)), said_back

    def parted(*_args, **_kwargs):
        raise ends_apart("L1 and A1 do not meet at a point", "K2")

    monkeypatch.setattr(move_module, "move_entities", parted)
    answer = json.loads(json.dumps(judgement.relocate(trial.params)))
    assert answer["status"] == "apart" and answer["error"]["constraint"] == "K2", answer
    with pytest.raises(SolverError) as apart:
        editor._take_relocation(editor.sketch.copy(), trial, answer)
    assert apart_of(apart.value) == "K2" and str(apart.value) == "L1 and A1 do not meet at a point"

    def broken(*_args, **_kwargs):
        raise SolverError("a constraint the backend cannot build")

    monkeypatch.setattr(move_module, "move_entities", broken)
    with pytest.raises(SolverError, match="cannot build"):
        judgement.relocate(trial.params)


def _corner():
    """F fixed (0, 0) to (10, 0); L joined at its start to F's end, held level, d1 a driving distance from L's end to F's
    start (20), d2 a driven one from L's end to F's end (10). (sketch, L, Horizontal's id)."""
    from jjcad.core.sketch import Sketch

    s = Sketch()
    f = s.add_line((0.0, 0.0), (10.0, 0.0))
    s.add_constraint("fix", [f.id])
    line = s.add_line((10.0, 0.0), (20.0, 0.0))
    s.add_constraint("coincident", [f"{f.id}.end", f"{line.id}.start"])
    level = s.add_constraint("horizontal", [line.id])
    s.add_dimension("distance", [f"{line.id}.end", f"{f.id}.start"], 20.0, dimension_id="d1")
    s.add_dimension("distance", [f"{line.id}.end", f"{f.id}.end"], 10.0, driven=True, dimension_id="d2")
    assert solve_module.solve_sketch(s).ok
    return s, line.id, level.id


def test_every_crossing_item_between_constants_goes_in_one_round_and_a_driven_dimension_stays():
    """``relocate.py:309``, ``:317`` and ``:360``: L turned 30 degrees about its start, its Horizontal and d1 (both between
    constants, both unmet) are dropped in the same round, the dimension by its own table; d2, driven, holds nothing and
    stays (it is loaded into no solve, so it has no residual to read)."""
    from jjcad.core.sketch.move import MoveSpec, move_entities

    s, line, level = _corner()
    result = move_entities(s, [line], MoveSpec("rotate", angle=math.radians(30.0), pivot_ref=f"{line}.start"))
    assert result.removed == [level, "d1"], result.removed
    assert "d1" not in s.dimensions and "d2" in s.dimensions and level not in s.constraints


def test_a_rounds_dropped_items_add_to_those_dropped_before_it():
    """``relocate.py:309``: a round's crossing items are added to those dropped before it. L, joined at its start to the
    fixed F and held level, is joined at its end to M, 10 long and fixed at its far end; L turned 30 degrees about its
    start: its Horizontal, between constants, goes before any solve, and the joint to M, which M cannot reach, goes in
    the next round, named by that round's solve; both are named."""
    from jjcad.core.sketch import Sketch
    from jjcad.core.sketch.move import MoveSpec, move_entities

    s = Sketch()
    f = s.add_line((0.0, 0.0), (10.0, 0.0))
    s.add_constraint("fix", [f.id])
    line = s.add_line((10.0, 0.0), (20.0, 0.0))
    s.add_constraint("coincident", [f"{f.id}.end", f"{line.id}.start"])
    level = s.add_constraint("horizontal", [line.id])
    m = s.add_line((20.0, 0.0), (20.0, 10.0))
    joint = s.add_constraint("coincident", [f"{line.id}.end", f"{m.id}.start"])
    s.add_constraint("fix", [f"{m.id}.end"])
    s.add_dimension("distance", [f"{m.id}.start", f"{m.id}.end"], 10.0, dimension_id="d1")
    assert solve_module.solve_sketch(s).ok
    result = move_entities(s, [line.id], MoveSpec("rotate", angle=math.radians(30.0), pivot_ref=f"{line.id}.start"))
    assert result.removed == [level.id, joint.id], result.removed


def test_a_line_moved_off_the_origin_it_is_joined_to_reads_unmet_with_no_solve(monkeypatch):
    """``relocate.py:350``: the origin is a constant, so a held line whose start is joined to it and moved off it reads
    unmet (the held solve's own word where every side is held, the origin or an axis) with no held solve made (the joint's
    own small confirming solve, S247, is not one: it makes no diagnosis)."""
    from jjcad.core.sketch import Sketch, relocate

    s = Sketch()
    line = s.add_line((0.0, 0.0), (10.0, 0.0))
    s.add_constraint("coincident", ["origin", f"{line.id}.start"])
    assert solve_module.solve_sketch(s).ok
    moved = s.entities[line.id]
    moved.start, moved.end = (5.0, 5.0), (15.0, 5.0)
    solves: list[str] = []
    real = PlaneGCSBackend.solve
    monkeypatch.setattr(PlaneGCSBackend, "solve", lambda self, *a, **k: (k.get("diagnose", True) and solves.append("solve")) or real(self, *a, **k))
    assert relocate.settle(s, [line.id], drop=False).status == "unmet"
    assert not solves, solves


def test_the_bound_check_finds_every_piece_the_selection_holds_and_reads_the_bound_as_the_solve_does(monkeypatch):
    """``relocate.py:373``, ``:376`` and ``:384``: a lone line first (holding nothing), then the free outline and two more
    lone lines, all three holding the selection: the outline is past the bound, and the cut takes every held piece, the
    ones after it too, not the first line; a piece whose diagnosis work equals the bound is not past it (the solve's own
    ``>``)."""
    from jjcad.core.sketch import Sketch
    from jjcad.core.sketch.relocate import held_past_bound
    from jjcad.core.sketch.solve import _split, build_backend

    s = Sketch()
    first = s.add_line((-90.0, -90.0), (-80.0, -90.0))
    ring = outline(s, 40, fixed=False)
    last = s.add_line((90.0, 90.0), (95.0, 90.0))
    after = s.add_line((90.0, 95.0), (95.0, 95.0))
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", BOUND)
    found = held_past_bound(s, [ring[0], last.id, after.id])
    assert found is not None and set(found) == {*ring, last.id, after.id} and first.id not in found, found
    piece = next(p for p in _split(s) if ring[0] in p.entities)
    part = Sketch(dict(s.plane))
    part.entities.update((e, s.entities[e]) for e in piece.entities)
    part.constraints.update((c.id, c) for c in piece.constraints)
    backend = build_backend(part, held=[ring[0]])
    backend.hold_entity(ring[0])
    work = backend.diagnosis_work()
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", work)
    assert held_past_bound(s, [ring[0]]) is None
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", work - 1)
    assert held_past_bound(s, [ring[0]]) is not None


def test_a_held_short_translates_trials_colour_nothing(monkeypatch):
    """``relocate.py:158`` and ``:191``: ``fits()``'s and ``seat_dragged``'s trial solves read the status and the
    residuals only, so they run no constrained probe (up to 50 ms of diagnoses each, at every share of a held-short
    translate): the chain beside the outline, offset as a whole, translated past its reach."""
    from jjcad.core.sketch import Sketch
    from jjcad.core.sketch.move import MoveSpec, move_entities
    from jjcad.core.sketch.offset import offset_entities

    s = Sketch()
    a = beside_the_outline(s)
    ring = list(s.entities)[:40]
    chain = [e for e in s.entities if e not in ring]
    offset_entities(s, chain[1], 2.0, 1, dimension=False)
    assert solve_module.solve_sketch(s).ok
    probes: list[int] = []
    real = PlaneGCSBackend._probe_constrained
    monkeypatch.setattr(PlaneGCSBackend, "_probe_constrained", lambda self, *args, **kw: probes.append(len(self._order)) or real(self, *args, **kw))
    result = move_entities(s, [a], MoveSpec("translate", dx=30.0))
    assert result.slid, "the move was not held short"
    assert probes == [], f"probes of backends of these curves: {probes}"


@pytest.mark.parametrize("rise", [60.0, -25.0])
def test_a_source_dragged_by_its_corner_with_its_far_end_fixed_takes_its_copy_on_its_side(rise):
    """``relocate.py:148`` and ``:154`` (``seat_dragged``): L1, its start fixed, its end joined to L0's start; the chain
    offset 2 mm. L0 moved alone drags L1's end with it, L1 turning about its fixed start (no rigid follow can take it, so
    ``follow_joints`` cannot); its copy is seated 2 mm out on its own side and the move is made whole. Without the seat
    the copy stood 22.3 mm off at a rise of 60, and at -25 the move was held short at -17.2 (session PP47's probe)."""
    from jjcad.core.sketch import Sketch
    from jjcad.core.sketch.move import MoveSpec, move_entities
    from jjcad.core.sketch.offset import offset_entities

    s = Sketch()
    l1 = s.add_line((0.0, 0.0), (20.0, 0.0))
    l0 = s.add_line((20.0, 0.0), (20.0, 10.0))
    s.add_constraint("coincident", [f"{l1.id}.end", f"{l0.id}.start"])
    s.add_constraint("fix", [f"{l1.id}.start"])
    copy = offset_entities(s, l1.id, 2.0, 1, dimension=False).copies[0]
    assert solve_module.solve_sketch(s).ok
    result = move_entities(s, [l0.id], MoveSpec("translate", 0.0, rise))
    assert not result.slid and s.entities[l1.id].end == pytest.approx((20.0, rise), abs=1e-9), (result, s.entities[l1.id].end)
    a, b, c = s.entities[l1.id].start, s.entities[l1.id].end, s.entities[copy].start
    side = ((c[0] - a[0]) * (b[1] - a[1]) - (c[1] - a[1]) * (b[0] - a[0])) / math.dist(a, b)
    assert side == pytest.approx(2.0, abs=1e-6), side


# -- item-check's round 1 (S247): Mr. Hamilton's FAIL row 1 and the reviewer's blocker ------------------------------------


def test_an_offset_link_with_no_driving_dimension_follows_a_translate_of_its_copy():
    """Mr. Hamilton's FAIL (row 1) and the reviewer's blocker (row 2): an offset link with no driving dimension carries a
    free distance of its own, so a copy moved away from its fixed source keeps the link at the new distance, as before
    item E14d. L1 fixed, L2 its copy 2 mm off with no dimension, L2 translated 1 mm farther: the move is made whole and
    the link holds 3 mm. Fails first on 81a3feb: the link read as unmet between two constants, the move refused."""
    from jjcad.core.sketch import Sketch
    from jjcad.core.sketch.move import MoveSpec, move_entities
    from jjcad.core.sketch.offset import offset_entities

    s = Sketch()
    l1 = s.add_line((0.0, 0.0), (20.0, 0.0))
    s.add_constraint("fix", [l1.id])
    made = offset_entities(s, l1.id, 2.0, 1, dimension=False)
    copy = made.copies[0]
    assert solve_module.solve_sketch(s).ok
    away = 1.0 if s.entities[copy].start[1] > 0 else -1.0
    result = move_entities(s, [copy], MoveSpec("translate", 0.0, away))
    assert not result.slid and not result.removed, result
    assert abs(s.entities[copy].start[1]) == pytest.approx(3.0, abs=1e-6), s.entities[copy].start
    assert s.constraints[made.constraint_id].params["distance"] == pytest.approx(3.0, abs=1e-6)


def test_a_scaled_offset_copy_of_a_fixed_circle_keeps_its_link():
    """The blocker's second case: C1 fixed, C2 its offset copy with no dimension, C2 scaled 1.5 about its own centre: the
    link's free distance follows (the radii's difference), so nothing is dropped. Fails first on 81a3feb: the link was
    dropped and named."""
    from jjcad.core.sketch import Sketch
    from jjcad.core.sketch.offset import offset_entities
    from jjcad.core.sketch.scale import scale_entities

    s = Sketch()
    c1 = s.add_circle((0.0, 0.0), 10.0)
    s.add_constraint("fix", [c1.id])
    made = offset_entities(s, c1.id, 2.0, 1, dimension=False)
    copy = made.copies[0]
    assert solve_module.solve_sketch(s).ok
    result = scale_entities(s, [copy], f"{copy}.center", 1.5)
    assert result.removed == [] and made.constraint_id in s.constraints, result


def test_the_worker_runs_the_relocation_on_the_whole_sketch_and_answers_with_its_held_pieces(make_session):
    """Mr. Hamilton's FLAG (row 5): a refusal the worker raises names entities by their place in the sketch it runs on
    ("the first arc"), so the worker runs on the whole sketch, as within the bound, and answers with the held pieces
    only. A lone arc before S244's outline: the job's sketch holds it, the answer's does not. Fails first on 81a3feb: the
    job held the cut alone, so the outline's first arc was the worker's first arc, the sketch's second."""
    from jjcad.core.execute import ExecuteContext, with_defaults
    from jjcad.core.sketch.judgement import judge

    session = make_session(BOUND)
    editor = session.active_sketch
    lone = editor.sketch.add_arc((-90.0, -90.0), 3.0, 0.0, 1.0)
    _ring, command, params = s244_rotate(session)
    spec = session.registry.command(command)
    trial = editor.probe(lambda: spec.execute(ExecuteContext(session, "user", False), with_defaults(dict(params), spec.params)))
    assert trial is not None
    assert {row["id"] for row in trial.params["with"]["entities"]} == set(editor.sketch.entities), "the job's sketch is not the whole sketch"
    answer = judge(trial.params)
    assert answer["status"] == "ok" and lone.id not in {row["id"] for row in answer["after"]["entities"]}, answer["status"]


def test_a_refusals_detail_comes_back_from_the_worker():
    """The reviewer's note and Mr. Hamilton's (rows 18 and 24): a refusal's detail, which ``carry`` and ``worded`` keep at
    once, is carried through the worker's JSON. Fails first on 81a3feb: the detail was left out."""
    import json

    from jjcad.core.errors import coded
    from jjcad.core.sketch import judgement
    from jjcad.core.sketch.model import SketchError

    refused = coded(SketchError("The scale cannot be made"), "sketch.refused", detail="dof -1")
    assert json.loads(json.dumps(judgement._refusal(refused)))["detail"] == "dof -1"


def beyond_reach(session):
    """The free outline; X from L1's start straight out, joined there; M from X's end up 10, joined to it, its far end
    fixed and its length d1 10; X turned 30 degrees about its start: M cannot reach X's end, a joint between free
    geometry, so the held solve fails and its diagnosis names the joint, which crosses the selection's edge."""
    editor = session.active_sketch
    s = editor.sketch
    ring = outline(s, 40, fixed=False)
    start = s.point(f"{ring[0]}.start")
    x = s.add_line(start, (start[0] + 20.0, start[1]))
    s.add_constraint("coincident", [f"{ring[0]}.start", f"{x.id}.start"])
    m = s.add_line((start[0] + 20.0, start[1]), (start[0] + 20.0, start[1] + 10.0))
    s.add_constraint("coincident", [f"{x.id}.end", f"{m.id}.start"])
    s.add_constraint("fix", [f"{m.id}.end"])
    s.add_dimension("distance", [f"{m.id}.start", f"{m.id}.end"], 10.0, dimension_id="d1")
    assert editor.commit("Edit sketch").ok
    return ring, "sketch.move", {"items": [x.id], "type": "rotate", "angle": math.radians(30.0), "pivot": f"{x.id}.start"}


def test_a_held_solve_that_fails_past_the_bound_is_diagnosed_in_the_worker_and_answers_as_within(make_session, monkeypatch):
    """Mr. Hamilton's FLAG (row 10): a failed held solve past the bound that no constant decides (S244 (4) (b) catches
    only those) is reached: in the worker the piece's quick solve fails, the piece is diagnosed, the joint it names is
    dropped, and the answer is the one within the bound, word for word."""
    from jjcad.core.sketch import judgement

    seen: list[tuple[bool, str]] = []
    real_judge = judgement.judge
    real = PlaneGCSBackend.solve

    def spied(self, *args, **kwargs):
        out = real(self, *args, **kwargs)
        if len(self._order) >= 40:
            seen.append((bool(kwargs.get("diagnose", True)), out.status))
        return out

    def judged(params, report=None):
        monkeypatch.setattr(PlaneGCSBackend, "solve", spied)
        try:
            return real_judge(params, report)
        finally:
            monkeypatch.setattr(PlaneGCSBackend, "solve", real)

    monkeypatch.setattr(judgement, "judge", judged)
    past = make_session(BOUND)
    _ring, command, params = beyond_reach(past)
    result, trial = window_way(past, command, params)
    assert trial is not None and seen[:2] == [(False, "failed"), (True, "failed")], (trial, seen)
    within = make_session(OUT_OF_REACH)
    _ring, command, params = beyond_reach(within)
    result_within = within.execute(command, params)
    assert said(result) == said(result_within) and result.ok, (said(result), said(result_within))
    assert numbers(past.active_sketch.sketch) == pytest.approx(numbers(within.active_sketch.sketch), abs=1e-6)


def test_a_held_short_translate_copies_and_splits_only_what_it_holds(monkeypatch):
    """Mr. Hamilton's FLAG (row 9) and the reviewer's note (row 20): beside an 8,000-segment import a held-short translate
    held the window's thread 8,961.0 ms at once, its own work: every share put the whole sketch back by a deep copy of
    each entity (6.5 s under cProfile) and split the whole sketch at each held solve (63 splits, 2.9 s). Beside the free
    outline: no entity of the outline is copied, and the sketch is split once for the relocation, again only when a
    dropped constraint changes it. Fails first on 81a3feb."""
    from types import SimpleNamespace

    from jjcad.core.sketch import Sketch
    from jjcad.core.sketch import move as move_module
    from jjcad.core.sketch.move import MoveSpec, move_entities

    s = Sketch()
    a = beside_the_outline(s)
    ring = set(list(s.entities)[:40])
    assert solve_module.solve_sketch(s).ok
    copied: list[str] = []
    real_copy = move_module.copy.deepcopy
    monkeypatch.setattr(move_module, "copy", SimpleNamespace(deepcopy=lambda x: copied.append(getattr(x, "id", "")) or real_copy(x)))
    splits: list[int] = []
    real_split = solve_module._split
    monkeypatch.setattr(solve_module, "_split", lambda sketch: splits.append(1) or real_split(sketch))
    result = move_entities(s, [a], MoveSpec("translate", dx=30.0))
    assert result.slid, "the move was not held short"
    assert not ring.intersection(copied), f"the outline's entities were copied {sum(c in ring for c in copied)} times"
    assert len(splits) <= 2, f"the sketch was split {len(splits)} times"


# -- item-check's round 2 (S248): the round-1 fix's blocker and major -------------------------------------------------


def _curvature_joined():
    """L1 fixed (0, 0) to (10, 0); S1 a spline from L1's end, its first point joined there, a Curvature between them."""
    from jjcad.core.sketch import Sketch
    from jjcad.core.sketch.curve_types import make_spline

    s = Sketch()
    line = s.add_line((0.0, 0.0), (10.0, 0.0))
    s.add_constraint("fix", [line.id])
    make_spline(s, [(10.0, 0.0), (15.0, 3.0), (20.0, 0.0)])
    joint = s.add_constraint("coincident", [f"{line.id}.end", "S1.p0"])
    curvature = s.add_constraint("curvature", ["S1", line.id])
    assert solve_module.solve_sketch(s).ok
    return s, joint.id, curvature.id


def test_a_curvature_between_a_turned_spline_and_a_fixed_line_is_dropped_with_its_joint():
    """The round-1 fix's blocker (item-check's round 2, S248): the Curvature's own form needs the joint it does not load
    alone, so its confirming solve raised the solver's parted-ends error out of the Rotate. A Curvature that cannot be
    loaded alone is not kept: S1 turned 30 degrees about its middle fit point drops the joint and the Curvature, both
    named, as on 81a3feb and before E14d. Fails first on 7cdc3f2 (the solver's error)."""
    from jjcad.core.sketch.move import MoveSpec, move_entities

    s, joint, curvature = _curvature_joined()
    result = move_entities(s, ["S1"], MoveSpec("rotate", angle=math.radians(30.0), pivot_ref="S1.p1"))
    assert set(result.removed) == {joint, curvature}, result.removed


def test_a_dimensioned_offset_link_moved_off_its_fixed_source_is_refused_with_no_held_solve(monkeypatch):
    """The round-1 fix's major (item-check's round 2, S248), its asserts made what its name says by round 3 (Mr.
    Hamilton's row 4, the reviewer's note 10, S249): a link held by its driving offset dimension cannot follow its copy,
    so the confirming solve loads that dimension and the link goes before any held solve of the piece. L2, the copy
    2 mm off the fixed L1 with its dimension: translated 1 mm away, ``settle`` without drops reads failed and ``fits()``
    is False with no solve but the confirming ones, and the move is refused in the held words; turned 10 degrees about
    its start, the Rotate drops the link and its dimension with no held solve that fails. Seen failing with the
    dimension left out of the confirming solve."""
    import traceback

    from jjcad.core.sketch import Sketch, relocate
    from jjcad.core.sketch.move import MoveSpec, move_entities
    from jjcad.core.sketch.model import SketchError
    from jjcad.core.sketch.offset import offset_entities

    def made():
        s = Sketch()
        l1 = s.add_line((0.0, 0.0), (20.0, 0.0))
        s.add_constraint("fix", [l1.id])
        offset = offset_entities(s, l1.id, 2.0, 1, dimension=True)
        assert solve_module.solve_sketch(s).ok and offset.dimension_id in s.dimensions, s.dimensions
        return s, offset.copies[0], offset

    solves: list[str] = []  # each solve but the confirming solves of an item alone, by its status
    real = PlaneGCSBackend.solve

    def spied(self, *args, **kwargs):
        out = real(self, *args, **kwargs)
        if "_kept_alone" not in [frame.name for frame in traceback.extract_stack()]:
            solves.append(out.status)
        return out

    s, copy, _offset = made()
    away = 1.0 if s.entities[copy].start[1] > 0 else -1.0
    line = s.entities[copy]
    line.start, line.end = (line.start[0], line.start[1] + away), (line.end[0], line.end[1] + away)
    monkeypatch.setattr(PlaneGCSBackend, "solve", spied)
    assert relocate.settle(s, [copy], drop=False).status == "failed"
    assert relocate.fits(s, [copy]) is False
    assert not solves, f"held solves of the piece: {solves}"
    s, copy, _offset = made()
    with pytest.raises(SketchError, match="cannot move that way"):
        move_entities(s, [copy], MoveSpec("translate", 0.0, away))
    s, copy, offset = made()
    solves.clear()
    result = move_entities(s, [copy], MoveSpec("rotate", angle=math.radians(10.0), pivot_ref=f"{copy}.start"))
    assert {offset.constraint_id, offset.dimension_id} <= set(result.removed), result.removed
    assert "failed" not in solves, f"the held solves' answers: {solves}"


# -- item-check's round 3 and S248's FLAGs (session PP48, S249) --------------------------------------------------------


@pytest.mark.parametrize("how", ["scale", "translate"])
def test_a_curvature_between_a_scaled_or_moved_spline_and_a_fixed_line_answers_as_its_rule_says(how):
    """Round 2's blocker, its other two cases (item-check's round 3, Mr. Hamilton's rows 1 and 3, the reviewer's notes 7
    and 9, S249). S1 moved 1 mm across L1 is refused in the held words: a Translate's path, ``fits()`` and ``settle``
    without drops, reaches the confirming solve's parted ends, read as not kept. S1 scaled 1.5 about its middle fit point
    keeps the Curvature met (a similarity keeps the end's angle and the line's zero curvature), so only the joint is
    unmet and dropped, and the next round's load parts the Curvature's ends: the Scale is refused as Confirm row U132
    has it (decision 353), the solver's parted ends that the window words, as before E14d, where the residual judge read
    the same; the round-2 reviewer's reading that both are dropped holds for the Rotate alone. Whether a Move or a Scale
    should drop such a Curvature instead is U132's question, for the planner chat (S249). Seen failing with the parted
    ends raised again in the confirming solve (the Translate) and with them dropped in ``settle``'s round (the Scale)."""
    from jjcad.core.sketch.model import SketchError
    from jjcad.core.sketch.move import MoveSpec, move_entities
    from jjcad.core.sketch.scale import scale_entities
    from jjcad.solver.backend import SolverError, apart_of

    s, _joint, curvature = _curvature_joined()
    if how == "scale":
        with pytest.raises(SolverError) as raised:
            scale_entities(s, ["S1"], "S1.p1", 1.5)
        assert apart_of(raised.value) == curvature, raised.value
    else:
        with pytest.raises(SketchError, match="^This spline cannot move that way"):
            move_entities(s, ["S1"], MoveSpec("translate", 0.0, 1.0))


def test_a_refusals_detail_from_the_worker_is_raised_with_it_by_the_window(make_session):
    """S248 (9) (Mr. Hamilton's FLAG and the reviewer's note 15 of round 2): the window's half of carrying a refusal's
    detail: ``_take_relocation`` raises the worker's refusal with the detail it carried, its words and code, as the
    operation raises it at once. Seen failing with the detail left out of the window's ``coded``."""
    from jjcad.core.errors import code_of, coded
    from jjcad.core.sketch import judgement
    from jjcad.core.sketch.model import SketchError

    session = make_session(BOUND)
    editor = session.active_sketch
    refused = coded(SketchError("The scale cannot be made"), "sketch.refused", detail="dof -1")
    answer = {"status": "refused", "error": judgement._refusal(refused)}
    trial = judgement.Trial("relocate", "the scale", "The scale was not made", {"cut": {"entities": [], "constraints": [], "dimensions": []}}, 40)
    with pytest.raises(SketchError) as raised:
        editor._take_relocation(editor.sketch, trial, answer)
    assert str(raised.value) == "The scale cannot be made" and code_of(raised.value) == "sketch.refused", raised.value
    assert getattr(raised.value, "detail", "") == "dof -1", "the refusal's detail was lost in the window"


@pytest.mark.timing
def test_the_workers_answer_takes_its_held_pieces_in_one_pass(monkeypatch):
    """S248 (4) (Mr. Hamilton's FLAG and the reviewer's note 12 of round 2): the worker's answer made the set of the cut's
    ids again for every entity, constraint and dimension of the whole sketch, as ``modify_ops._answer`` did (S245 (5)).
    Here 12,000 lines, every one in the cut, the operation itself left out: the answer, the faster of two timings under
    its tier's limit, every line in it. Fails first today."""
    import os
    import time

    from jjcad.core.sketch import Sketch, judgement
    from jjcad.core.sketch import move as move_module
    from jjcad.core.sketch.move import MoveResult

    sketch = Sketch()
    for k in range(12000):
        sketch.add_line((float(k), 0.0), (float(k), 1.0))
    ids = list(sketch.entities)
    monkeypatch.setattr(move_module, "move_entities", lambda s, chosen, spec: MoveResult(list(chosen), {}, [], [], [], False, (0.0, 0.0)))
    params = {
        "relocate": {"kind": "move", "items": ids[:1], "spec": {"move_type": "translate", "dx": 1.0}},
        "with": sketch.to_params(),
        "cut": {"entities": ids, "constraints": [], "dimensions": []},
    }
    timings = []
    for _ in range(2):
        t0 = time.perf_counter()
        answer = judgement.relocate(params)
        timings.append(time.perf_counter() - t0)
    limit = 1.5 if (os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI")) else 0.5
    print(f"\nthe worker's answer over 12,000 lines: {min(timings) * 1000:.1f} ms, the slower {max(timings) * 1000:.1f} ms (limit {limit * 1000:.0f} ms)")
    assert answer["status"] == "ok" and [row["id"] for row in answer["after"]["entities"]] == ids, answer["status"]
    assert min(timings) <= limit, f"the worker's answer took {min(timings) * 1000:.1f} ms over 12,000 lines (limit {limit * 1000:.0f} ms)"


def _offset_of_a_fixed_outline(segments: int, moved: bool = True):
    """A fixed outline of ``segments`` and its offset copy, no dimension; with ``moved`` the whole copy moved 0.7 mm each
    way: its link, between the fixed source and the held copy, is unmet where they stand and no solve of it alone keeps
    it."""
    from jjcad.core.sketch import Sketch
    from jjcad.core.sketch.offset import offset_entities
    from jjcad.core.sketch.transform import transformed, translation

    s = Sketch()
    outline(s, segments, fixed=True)
    copies = list(offset_entities(s, next(iter(s.entities)), 2.0, 1, dimension=False).copies)
    assert solve_module.solve_sketch(s).ok
    for eid in copies if moved else ():
        s.entities[eid] = transformed(s.entities[eid], translation(0.7, 0.7), eid)
    return s, copies


def test_a_held_short_search_tries_no_share_it_could_not_take(monkeypatch):
    """S249 (S248 (5)'s measurement, `.gate/pp48-e14d-confirm-b-profile.log`): a translate held short halved the move
    twenty times, though a share of at most ``HELD_LEAST`` is refused whatever it reads; under ``RESIDUAL`` the offset
    link of a fixed outline's whole copy reads met, so the piece's held solve ran there and failed in PlaneGCS's DogLeg,
    3.6 s twice at 80 segments on the window's thread (the piece within the bound), more than 900 s at 500 in the
    worker. The whole copy of a fixed 80-segment outline translated 0.7 mm each way: refused in the held words, with no
    failed held solve of the piece. Fails first today."""
    import time
    import traceback

    from jjcad.core.sketch.model import SketchError
    from jjcad.core.sketch.move import MoveSpec, move_entities

    failed: list[int] = []  # the entities of each failed held solve but the confirming solves of an item alone
    real = PlaneGCSBackend.solve

    def spied(self, *args, **kwargs):
        out = real(self, *args, **kwargs)
        if out.status != "ok" and "_kept_alone" not in [frame.name for frame in traceback.extract_stack()]:
            failed.append(len(self._order))
        return out

    s, copies = _offset_of_a_fixed_outline(80, moved=False)
    monkeypatch.setattr(PlaneGCSBackend, "solve", spied)
    t0 = time.perf_counter()
    with pytest.raises(SketchError, match="^40 objects cannot move that way: their constraints hold them where they are"):
        move_entities(s, copies, MoveSpec("translate", 0.7, 0.7))
    print(f"\na held-short translate of a fixed 80-segment outline's whole copy, refused: {(time.perf_counter() - t0) * 1000:.1f} ms")
    assert not failed, f"failed held solves of the piece ({len(failed)}), of {failed[:2]} entities"


@pytest.mark.timing
def test_the_confirming_solve_holds_a_fixed_source_as_the_pieces_solve_does():
    """S248 (5) (Mr. Hamilton's FLAG of round 2): the confirming solve loaded a fixed entity free under its Fix's
    equations, so the offset link of a fixed outline's whole copy moved off it was a solve of every source parameter,
    which PlaneGCS could not meet: 3.7 s a solve at 80 segments, at each of a held-short translate's 40 shares, the piece
    within the bound (147.4 s of the window's thread, `.gate/pp48-e14d-confirm-b-phases.log`). Held as the piece's own
    solve holds it, only the link's own distance is free. The copy of a fixed 80-segment outline moved and held:
    ``fits()`` reads False, the faster of two timings under its tier's limit. Fails first today."""
    import os
    import time

    from jjcad.core.sketch import relocate

    timings, answers = [], []
    for _ in range(2):
        s, copies = _offset_of_a_fixed_outline(80)
        t0 = time.perf_counter()
        answers.append(relocate.fits(s, copies))
        timings.append(time.perf_counter() - t0)
    limit = 2.5 if (os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI")) else 1.0
    print(f"\nfits() of a fixed 80-segment outline's moved copy: {min(timings) * 1000:.1f} ms, the slower {max(timings) * 1000:.1f} ms (limit {limit * 1000:.0f} ms)")
    assert answers == [False, False], answers
    assert min(timings) <= limit, f"fits() took {min(timings) * 1000:.1f} ms (limit {limit * 1000:.0f} ms)"


def _staircase(lines: int):
    """A chain of ``lines`` lines joined end to end, each held level or plumb in turn."""
    from jjcad.core.sketch import Sketch

    s = Sketch()
    ids: list[str] = []
    x = y = 0.0
    for k in range(lines):
        end = (x + 2.0, y) if k % 2 == 0 else (x, y + 2.0)
        line = s.add_line((x, y), end)
        s.add_constraint("horizontal" if k % 2 == 0 else "vertical", [line.id], badge=False)
        if ids:
            s.add_constraint("coincident", [f"{ids[-1]}.end", f"{line.id}.start"], badge=False)
        ids.append(line.id)
        x, y = end
    assert solve_module.solve_sketch(s).ok
    return s, ids


@pytest.mark.timing
def test_the_confirming_solves_read_the_sketch_once(monkeypatch):
    """S248 (5), the reviewer's notes 13 and 19 of round 2: ``_kept_alone`` read the whole sketch again for each
    candidate (its items, every constraint and dimension, its entities), so a Rotate of a chain whose every line is held
    level or plumb spent time growing with the square of the chain (47.0 ms at 500 lines, 156.3 ms at 1,000,
    `.gate/pp48-e14d-confirm-cost.log`). A chain of 2,000 lines rotated whole 30 degrees: every Horizontal and Vertical
    dropped, and ``stuck``'s time, the faster of two moves, under its tier's limit. Fails first today."""
    import os
    import time

    from jjcad.core.sketch import relocate
    from jjcad.core.sketch.move import MoveSpec, move_entities

    real = relocate.stuck
    spent: list[float] = []

    def timed(*args):
        t0 = time.perf_counter()
        try:
            return real(*args)
        finally:
            spent[-1] += time.perf_counter() - t0

    monkeypatch.setattr(relocate, "stuck", timed)
    for _ in range(2):
        s, ids = _staircase(2000)
        frames = {c.id for c in s.constraints.values() if c.type in ("horizontal", "vertical")}
        spent.append(0.0)
        result = move_entities(s, ids, MoveSpec("rotate", angle=math.radians(30.0), pivot_ref=f"{ids[0]}.start"))
        assert frames <= set(result.removed), sorted(frames - set(result.removed))[:4]
    limit = 1.2 if (os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI")) else 0.4
    print(f"\nstuck() over a 2,000-line chain rotated whole: {min(spent) * 1000:.1f} ms, the slower {max(spent) * 1000:.1f} ms (limit {limit * 1000:.0f} ms)")
    assert min(spent) <= limit, f"stuck() took {min(spent) * 1000:.1f} ms (limit {limit * 1000:.0f} ms)"


# -- the mutation step's survivors on the fixes' lines, killed (session PP48, S250) ------------------------------------


def _failed_held_solves(monkeypatch) -> list[int]:
    """The entities of each failed solve but the confirming solves of an item alone (``_kept_alone``)."""
    import traceback

    failed: list[int] = []
    real = PlaneGCSBackend.solve

    def spied(self, *args, **kwargs):
        out = real(self, *args, **kwargs)
        if out.status != "ok" and "_kept_alone" not in [frame.name for frame in traceback.extract_stack()]:
            failed.append(len(self._order))
        return out

    monkeypatch.setattr(PlaneGCSBackend, "solve", spied)
    return failed


def test_kept_pieces_gives_an_outer_relocation_its_split_back(monkeypatch):
    """The mutation step's survivors (``kept_pieces``' restore, S250): a relocation run inside another keeps its own split
    while it runs and gives the outer one's back when it ends; none is kept once the outer ends. The outer sketch is split
    once while both run, the inner once, and again only after the outer ends."""
    from jjcad.core.sketch import Sketch, relocate

    splits: list[str] = []
    real = solve_module._split
    outer, inner = Sketch(), Sketch()
    monkeypatch.setattr(solve_module, "_split", lambda sketch: splits.append("outer" if sketch is outer else "inner") or real(sketch))
    a, b = outer.add_line((0.0, 0.0), (1.0, 0.0)), inner.add_line((0.0, 0.0), (1.0, 0.0))
    with relocate.kept_pieces(outer):
        relocate.holding(outer, [a.id])
        with relocate.kept_pieces(inner):
            relocate.holding(inner, [b.id])
        relocate.holding(outer, [a.id])
    relocate.holding(outer, [a.id])
    assert splits == ["outer", "inner", "outer"], splits


def test_only_what_the_piece_reads_unmet_is_confirmed_alone(monkeypatch):
    """The mutation step's survivor (``stuck``'s unmet, S250): an item between constants that the piece's backend does
    not read unmet (one it does not load reports no residual) is neither confirmed alone nor dropped. S244's joint K1,
    L1 moved apart from the fixed arc: read with the piece's residuals empty, nothing is confirmed and nothing is stuck;
    read as they are, K1 is confirmed and stuck."""
    from jjcad.core.sketch import Sketch, relocate
    from jjcad.core.sketch.solve import build_backend

    sketch = Sketch()
    ids = outline(sketch, 40, fixed=False)
    sketch.add_constraint("fix", [ids[1]])
    assert solve_module.solve_sketch(sketch).ok
    line = sketch.entities[ids[0]]
    line.start, line.end = (line.start[0] + 5.0, line.start[1] + 5.0), (line.end[0] + 5.0, line.end[1] + 5.0)
    backend = build_backend(sketch, held=[ids[0]])
    backend.hold_entity(ids[0])
    confirmed: list[str] = []
    real = relocate._kept_alone
    monkeypatch.setattr(relocate, "_kept_alone", lambda *a: confirmed.append(a[1]) or real(*a))
    assert relocate.stuck(sketch, [ids[0]], backend) == ["K1"] and confirmed == ["K1"], confirmed
    confirmed.clear()
    monkeypatch.setattr(backend, "residuals", lambda: {})
    assert relocate.stuck(sketch, [ids[0]], backend) == [] and not confirmed, confirmed


def test_a_joint_to_a_point_a_fix_holds_is_confirmed_with_that_fix(monkeypatch):
    """The mutation step's survivor (``_AloneIndex``'s Fixes, S250): the confirming solve loads a Fix on a point of an
    entity the item names, not only one that holds an entity whole. L1 joined at its end to L2's start, a Fix on that point
    alone; L1 moved 5 mm up and held: the joint is confirmed not kept and dropped before the piece's held solve, so no held
    solve fails."""
    from jjcad.core.sketch import Sketch, relocate

    s = Sketch()
    l1, l2 = s.add_line((0.0, 0.0), (10.0, 0.0)), s.add_line((10.0, 0.0), (10.0, 10.0))
    joint = s.add_constraint("coincident", [f"{l1.id}.end", f"{l2.id}.start"])
    s.add_constraint("fix", [f"{l2.id}.start"])
    assert solve_module.solve_sketch(s).ok
    l1.start, l1.end = (0.0, 5.0), (10.0, 5.0)
    failed = _failed_held_solves(monkeypatch)
    settled = relocate.settle(s, [l1.id])
    assert settled.status == "ok" and settled.dropped == [joint.id], settled
    assert not failed, f"failed held solves, of {failed} entities"


def test_a_patterns_held_copies_are_loaded_with_their_ties_in_the_confirming_solve(monkeypatch):
    """The mutation step's survivor (``_kept_alone``'s held copies, S250): a pattern's copies the relocation holds keep
    their instances' ties in the confirming solve, as in the piece's (decision 19, session PP38's blocker 3), so the
    pattern of a fixed line with both copies moved 1 mm off their steps is confirmed not kept: ``settle`` without drops
    reads failed and ``fits()`` False, with no held solve that fails."""
    from jjcad.core.sketch import Sketch, relocate
    from jjcad.core.sketch.pattern import pattern_entities
    from jjcad.core.sketch.transform import transformed, translation
    from tests.unit.sketch.test_pattern import rect

    s = Sketch()
    l1 = s.add_line((0.0, 0.0), (5.0, 0.0))
    s.add_constraint("fix", [l1.id])
    made = pattern_entities(s, "rectangular", [l1.id], rect(3, 1))
    copies = [c for instance in made.copies for c in instance]
    assert solve_module.solve_sketch(s).ok and len(copies) == 2, copies
    for eid in copies:
        s.entities[eid] = transformed(s.entities[eid], translation(0.0, 1.0), eid)
    failed = _failed_held_solves(monkeypatch)
    assert relocate.settle(s, copies, drop=False).status == "failed"
    assert relocate.fits(s, copies) is False
    assert not failed, f"failed held solves, of {failed} entities"
