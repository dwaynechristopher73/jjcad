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


ANSWERS = {
    **CASES,
    "S244's Rotate: L1 turned off the fixed arc it is joined to": s244_rotate,
    "S244's Translate: L1 moved off the fixed arc, refused": s244_translate,
    "S244's Scale: L1 scaled off the fixed arc": s244_scale,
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
