"""Item E14e, decision 541 (b): a parameter command whose new value moves a sketch piece past ``COUNT_LIMIT`` never
solves or diagnoses that piece on the window's thread. The window runs the command with a ``GivenPieces`` handed to the
design's sketch features: the regeneration's solve stops where it would solve such a piece (``PiecesWanted``, the command
then refused and the design as it was), a worker solves the piece (``judgement.judge``, kind "value"), and the answer is
given to the feature for the run that follows, which reads it, failed or solved, in place of solving the piece; an
answer is read only where the piece's content key is the one it was made for.

The window's own way (the bar's words, Cancel, the worker) is ``tests/ui/sketch/test_parameters_checked_in_a_worker.py``;
here the regeneration's side, with the bound below a free 40-segment outline, and each answer held to the one the
regeneration gives with the bound out of reach."""

from __future__ import annotations

import math

import pytest

from jjcad.core.sketch import solve as solve_module
from tests.unit.sketch.test_pieces import outline

BOUND = 10_000  # below the free 40-segment outline's diagnosis work (416,000), above a lone dimensioned line's
OUT_OF_REACH = 10**15


@pytest.fixture
def make_session(monkeypatch):
    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import Registry
    from jjcad.core.session import Session

    managers = []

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


@pytest.fixture
def heavy(monkeypatch):
    """Each solve and each diagnosis of a piece past the bound in this process, by its diagnosis work."""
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


def outline_with_d1(session, fixed_ends: bool) -> tuple[str, float]:
    """The open sketch given a free 40-segment outline, its first line's length the driving dimension d1 (with
    ``fixed_ends`` both its ends fixed too, so no other value can be met), and finished. The sketch's name and d1."""
    editor = session.active_sketch
    s = editor.sketch
    ids = outline(s, 40, fixed=False)
    if fixed_ends:
        s.add_constraint("fix", [f"{ids[0]}.start"])
        s.add_constraint("fix", [f"{ids[0]}.end"])
    length = math.dist(s.point(f"{ids[0]}.start"), s.point(f"{ids[0]}.end"))
    made = s.add_dimension("distance", [f"{ids[0]}.start", f"{ids[0]}.end"], length, dimension_id=session.document.allocate_dimension_id(), driven=True)
    assert editor.commit("Edit sketch").ok
    editor.sketch.dimensions[made.id].driven = False
    editor.commit("Edit sketch")
    assert session.execute("sketch.finish", {}).ok
    return editor.name, length


def feature_of(session, name: str):
    return next(f for f in session.document.features if f.name == name)


def first_length(session, name: str) -> float:
    built = session.document.sketches[name].sketch
    line = next(iter(built.entities.values()))
    return math.dist(line.start, line.end)


def answered(given) -> None:
    """Each piece the run asked for, solved as the worker solves it, its answer given under its key."""
    from jjcad.core.sketch import judgement

    for wanted in list(given.wanted):
        given.answers[wanted.key] = judgement.judge(judgement.wanted_trial(wanted, "d1", "d1 was not changed").params)
    given.wanted.clear()


def said(result) -> tuple:
    return (result.ok, None, None) if result.ok else (False, result.error.code, result.error.message)


def test_a_value_the_piece_cannot_meet_is_refused_in_the_regenerations_own_words_with_nothing_of_it_solved_here(make_session, heavy):
    """Before: ``parameters.set`` solved the piece four times and diagnosed it twice on the calling thread (249,702.0 ms
    at 2,000 segments, S234 (2))."""
    from jjcad.core.sketch.solve import GivenPieces
    from jjcad.plugins.sketch.feature import pieces_given

    within = make_session(OUT_OF_REACH)
    name, length = outline_with_d1(within, fixed_ends=True)
    value = f"{round(length + 1.0, 3)} mm"
    today = said(within.execute("parameters.set", {"name": "d1", "expression": value}))
    assert today[0] is False and name in today[2] and not heavy, today

    past = make_session(BOUND)
    name, _length = outline_with_d1(past, fixed_ends=True)
    feature = feature_of(past, name)
    before, table = feature.params, dict(past.document.parameters)
    heavy.clear()
    given = GivenPieces()
    with pieces_given(past.document, given):
        look = past.execute("parameters.set", {"name": "d1", "expression": value})
    assert not look.ok and [w.feature for w in given.wanted] == [name], (said(look), given.wanted)
    assert len(given.wanted[0].entities) == 40
    assert not heavy, f"the look solved or diagnosed the piece on the calling thread: {heavy}"
    assert feature.params == before and dict(past.document.parameters) == table, "the look left the design changed"
    assert feature.given is None, "the given pieces outlived the run they were handed over for"

    answered(given)
    heavy.clear()  # the worker's own solves, made in this process by the test
    with pieces_given(past.document, given):
        refused = past.execute("parameters.set", {"name": "d1", "expression": value})
    assert not given.wanted, "the run asked for the piece again though its answer was given"
    assert not heavy, f"the run solved or diagnosed the piece on the calling thread though its answer was given: {heavy}"
    assert said(refused) == today, "the refusal is not the regeneration's own, word for word"
    assert feature.params == before and dict(past.document.parameters) == table, "the refused value left the design changed"
    assert first_length(past, name) == pytest.approx(length, abs=1e-9)


def test_a_value_the_piece_can_meet_is_built_as_the_worker_solved_it(make_session, heavy):
    from jjcad.core.sketch.solve import GivenPieces
    from jjcad.plugins.sketch.feature import pieces_given

    within = make_session(OUT_OF_REACH)
    name, length = outline_with_d1(within, fixed_ends=False)
    value = f"{round(length + 1.0, 3)} mm"
    assert within.execute("parameters.set", {"name": "d1", "expression": value}).ok
    today = first_length(within, name)
    assert today == pytest.approx(round(length + 1.0, 3), abs=1e-6)

    past = make_session(BOUND)
    name, _length = outline_with_d1(past, fixed_ends=False)
    heavy.clear()
    given = GivenPieces()
    with pieces_given(past.document, given):
        look = past.execute("parameters.set", {"name": "d1", "expression": value})
    assert not look.ok and len(given.wanted) == 1 and not heavy, (said(look), given.wanted, heavy)
    assert first_length(past, name) == pytest.approx(length, abs=1e-9), "the look left the sketch moved"
    answered(given)
    heavy.clear()
    with pieces_given(past.document, given):
        done = past.execute("parameters.set", {"name": "d1", "expression": value})
    assert done.ok, said(done)
    assert not heavy, f"the run solved the piece on the calling thread though its answer was given: {heavy}"
    assert first_length(past, name) == pytest.approx(today, abs=1e-7)
    report = past.document.sketches[name].report
    assert report.ok and report.uncounted == 40, (report.status, report.uncounted)
    assert next(m.value for m in past.document.model_parameters() if m.name == "d1") == pytest.approx(round(length + 1.0, 3))


def test_a_user_parameter_moving_two_sketches_asks_only_for_the_piece_past_the_bound(make_session, heavy):
    """``w`` drives a lone line's length in one sketch and the outline's first line in another: the lone line is solved
    at once as before, the outline's piece is the worker's."""
    from jjcad.core.sketch.solve import GivenPieces
    from jjcad.plugins.sketch.feature import pieces_given

    def two_sketches(session) -> tuple[str, str, float]:
        big, length = outline_with_d1(session, fixed_ends=False)
        assert session.execute("sketch.create", {"plane": "XY"}).ok
        editor = session.active_sketch
        line = editor.sketch.add_line((100.0, 0.0), (100.0 + length, 0.0))
        editor.sketch.add_constraint("fix", [f"{line.id}.start"])
        editor.sketch.add_constraint("horizontal", [line.id])
        editor.sketch.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], length, dimension_id=session.document.allocate_dimension_id())
        assert editor.commit("Edit sketch").ok
        assert session.execute("sketch.finish", {}).ok
        small = editor.name
        assert session.execute("parameters.set", {"name": "w", "expression": f"{length!r} mm"}).ok
        for dimension in ("d1", "d2"):
            done = session.execute("parameters.set", {"name": dimension, "expression": "w"})
            assert done.ok, said(done)
        return big, small, length

    within = make_session(OUT_OF_REACH)
    big, small, length = two_sketches(within)
    value = f"{round(length + 1.0, 3)} mm"
    assert within.execute("parameters.set", {"name": "w", "expression": value}).ok
    today = (first_length(within, big), first_length(within, small))

    past = make_session(BOUND)
    big, small, _length = two_sketches(past)
    heavy.clear()
    given = GivenPieces()
    with pieces_given(past.document, given):
        look = past.execute("parameters.set", {"name": "w", "expression": value})
    assert not look.ok and [w.feature for w in given.wanted] == [big] and not heavy, (said(look), given.wanted, heavy)
    assert past.document.parameters["w"]["expr"] == f"{length!r} mm", "the look left the parameter changed"
    answered(given)
    heavy.clear()
    with pieces_given(past.document, given):
        done = past.execute("parameters.set", {"name": "w", "expression": value})
    assert done.ok and not given.wanted and not heavy, (said(done), given.wanted, heavy)
    assert (first_length(past, big), first_length(past, small)) == pytest.approx(today, abs=1e-7)
    values = {m.name: m.value for m in past.document.model_parameters()}
    assert values["d1"] == values["d2"] == pytest.approx(round(length + 1.0, 3))


def test_a_regeneration_given_nothing_or_an_answer_made_for_other_values_solves_as_today(make_session, heavy):
    """An answer is read only under the content key of the piece it was made for: one made for another value of d1 is
    left alone and the piece solved here as before (with ``ask`` off; the window's run asks for it again instead)."""
    from jjcad.core.sketch.solve import GivenPieces
    from jjcad.plugins.sketch.feature import pieces_given

    past = make_session(BOUND)
    name, length = outline_with_d1(past, fixed_ends=False)
    one, two = f"{round(length + 1.0, 3)} mm", f"{round(length + 0.5, 3)} mm"
    given = GivenPieces()
    with pieces_given(past.document, given):
        assert not past.execute("parameters.set", {"name": "d1", "expression": one}).ok
    answered(given)  # the answer for the first value, never used by a run

    stale = GivenPieces(ask=False)
    stale.answers.update(given.answers)
    heavy.clear()
    with pieces_given(past.document, stale):
        done = past.execute("parameters.set", {"name": "d1", "expression": two})
    assert done.ok, said(done)
    assert first_length(past, name) == pytest.approx(round(length + 0.5, 3), abs=1e-6), "an answer made for another value was built"
    assert heavy, "the piece was not solved here though no answer was given for these values"

    heavy.clear()
    done = past.execute("parameters.set", {"name": "d1", "expression": one})  # nothing given: as before
    assert done.ok and heavy, (said(done), heavy)
    assert first_length(past, name) == pytest.approx(round(length + 1.0, 3), abs=1e-6)

    asking = GivenPieces()
    asking.answers.update(given.answers)
    heavy.clear()
    with pieces_given(past.document, asking):
        look = past.execute("parameters.set", {"name": "d1", "expression": two})
    assert not look.ok and len(asking.wanted) == 1 and not heavy, "the window's run read a stale answer or solved the piece itself"
    assert asking.wanted[0].key not in given.answers


# -- the branches the first tests did not reach (the mutation step's survivors, S261) ----------------------------------


def shifted_outline(sketch, dx: float) -> list[str]:
    """A second free 40-segment outline, ``dx`` to the right of the first."""
    ids = outline(sketch, 40, fixed=False)
    for entity_id in ids:
        entity = sketch.entities[entity_id]
        if entity.type == "line":
            entity.start, entity.end = (entity.start[0] + dx, entity.start[1]), (entity.end[0] + dx, entity.end[1])
        else:
            entity.center = (entity.center[0] + dx, entity.center[1])
    return ids


def asked(sketch_params: dict, given) -> list:
    """The pieces a solve of ``sketch_params`` with ``given`` stops for, as ``Wanted``; none when it does not stop."""
    from jjcad.core.sketch.model import Sketch
    from jjcad.core.sketch.solve import Wanted, solve_sketch

    try:
        solve_sketch(Sketch.from_params(sketch_params), keep_sides=True, given=given)
    except RuntimeError as stop:
        curves = sum(len(entities) for _key, entities in stop.pieces)
        assert str(stop) == f"a piece of {curves:,} curves waits for its check" and getattr(stop, "code", "") == "command.held", (str(stop), getattr(stop, "code", None))
        return [Wanted("", key, sketch_params, entities) for key, entities in stop.pieces]
    return []


def big_and_small(monkeypatch, small_changes: bool) -> tuple[dict, str, str, float, float]:
    """A sketch's params: a free 40-segment outline whose first line's length is d1, and after it a lone level line, its
    start fixed, whose length is d2; solved within the bound, then d1 set 0.01 longer (and, with ``small_changes``, d2
    1 mm longer), the geometry as the old values left it. The params, the outline's first line, the small line and the
    two values."""
    from jjcad.core.sketch.model import Sketch
    from jjcad.core.sketch.solve import solve_sketch

    monkeypatch.setattr(solve_module, "COUNT_LIMIT", OUT_OF_REACH)
    sketch = Sketch()
    ids = outline(sketch, 40, fixed=False)
    length = math.dist(sketch.point(f"{ids[0]}.start"), sketch.point(f"{ids[0]}.end"))
    sketch.add_dimension("distance", [f"{ids[0]}.start", f"{ids[0]}.end"], length, dimension_id="d1")
    line = sketch.add_line((100.0, 0.0), (110.0, 0.0))
    sketch.add_constraint("fix", [f"{line.id}.start"])
    sketch.add_constraint("horizontal", [line.id])
    sketch.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 10.0, dimension_id="d2")
    assert solve_sketch(sketch).ok
    sketch.dimensions["d1"].value = length + 0.01
    if small_changes:
        sketch.dimensions["d2"].value = 11.0
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", BOUND)
    return sketch.to_params(), ids[0], line.id, length + 0.01, 11.0 if small_changes else 10.0


def given_for(params: dict):
    """The given pieces with the worker's answer for each piece a solve of ``params`` asks for."""
    from jjcad.core.sketch import judgement
    from jjcad.core.sketch.solve import GivenPieces

    given = GivenPieces()
    wanted = asked(params, given)
    assert wanted, "the solve asked for no piece"
    for piece in wanted:
        given.answers[piece.key] = judgement.judge(judgement.wanted_trial(piece, "d1", "d1 was not changed").params)
    return given, wanted


def lengths(sketch, *lines: str) -> list[float]:
    return [math.dist(sketch.entities[line].start, sketch.entities[line].end) for line in lines]


@pytest.mark.parametrize("small_changes", [True, False], ids=["a small piece steps beside it", "the given piece alone changes"])
def test_a_stepped_solve_takes_no_step_of_a_given_piece_and_writes_it_again_as_given(monkeypatch, heavy, small_changes):
    """The direct solve read as turning the sketch over (forced here: ``turned`` answers that one measure changed), so
    the solve goes back and follows the values in steps (item E10). The given piece was solved in the worker with its
    sides kept: it takes no step here, and stands as its answer left it once the others have stepped."""
    from jjcad.core.sketch.model import Sketch
    from jjcad.core.sketch.solve import solve_sketch

    params, first, small, d1, d2 = big_and_small(monkeypatch, small_changes)
    given, wanted = given_for(params)
    answer = given.answers[wanted[0].key]
    assert answer["status"] == "ok" and len(wanted) == 1 and len(wanted[0].entities) == 40
    heavy.clear()
    monkeypatch.setattr(solve_module, "turned", lambda before, after: ["forced"])
    sketch = Sketch.from_params(params)
    report = solve_sketch(sketch, keep_sides=True, given=given)
    assert report.ok and not report.flipped, (report.status, report.message)
    assert not heavy, f"the given piece was solved here on the way: {heavy}"
    assert lengths(sketch, first, small) == pytest.approx([d1, d2], abs=1e-6)
    solved = {data["id"]: data for data in answer["entities"]}
    assert all(sketch.entities[entity_id].to_dict() == data for entity_id, data in solved.items()), "the given piece does not stand as its answer left it"
    assert [piece.entities[0] for piece, _answer in given.taken] == [first]


def test_two_pieces_past_the_bound_in_one_sketch_are_both_asked_for_and_both_read(monkeypatch, heavy):
    from jjcad.core.sketch.model import Sketch
    from jjcad.core.sketch.solve import solve_sketch

    monkeypatch.setattr(solve_module, "COUNT_LIMIT", OUT_OF_REACH)
    sketch = Sketch()
    one, two = outline(sketch, 40, fixed=False), shifted_outline(sketch, 200.0)
    wants = []
    for name, ids in (("d1", one), ("d2", two)):
        length = math.dist(sketch.point(f"{ids[0]}.start"), sketch.point(f"{ids[0]}.end"))
        sketch.add_dimension("distance", [f"{ids[0]}.start", f"{ids[0]}.end"], length, dimension_id=name)
        wants.append(length + 0.01)
    assert solve_sketch(sketch).ok
    for name, value in zip(("d1", "d2"), wants):
        sketch.dimensions[name].value = value
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", BOUND)
    params = sketch.to_params()
    given, wanted = given_for(params)
    assert [len(piece.entities) for piece in wanted] == [40, 40], "the solve stopped at its first piece past the bound"
    heavy.clear()
    solved = Sketch.from_params(params)
    report = solve_sketch(solved, keep_sides=True, given=given)
    assert report.ok and report.uncounted == 80 and report.uncounted_pieces == 2 and not heavy, (report.status, report.uncounted, heavy)
    assert lengths(solved, one[0], two[0]) == pytest.approx(wants, abs=1e-6)


def refused_with(make_session, heavy, answer: dict):
    """``parameters.set`` on d1 of the outline past the bound, run with ``answer`` given for its piece: the result, the
    given pieces and the sketch's name."""
    from jjcad.core.sketch.solve import GivenPieces
    from jjcad.plugins.sketch.feature import pieces_given

    session = make_session(BOUND)
    name, length = outline_with_d1(session, fixed_ends=False)
    value = f"{round(length + 1.0, 3)} mm"
    given = GivenPieces()
    with pieces_given(session.document, given):
        look = session.execute("parameters.set", {"name": "d1", "expression": value})
    assert not look.ok and "a piece of 40 curves waits for its check" in look.error.message, said(look)
    (wanted,) = given.wanted
    given.wanted, given.answers[wanted.key] = [], answer
    heavy.clear()
    with pieces_given(session.document, given):
        result = session.execute("parameters.set", {"name": "d1", "expression": value})
    assert not heavy and not given.wanted, (heavy, given.wanted)
    assert first_length(session, name) == pytest.approx(length, abs=1e-9), "a refused value moved the sketch"
    return result, given, name


FAILED = {"status": "failed", "dof": 0, "conflicting": [], "redundant": [], "partially_redundant": [], "degenerate": [], "closed": [], "entities": []}


def test_a_flip_the_worker_refused_is_refused_here_in_the_flips_own_words(make_session, heavy):
    result, given, name = refused_with(make_session, heavy, {**FAILED, "flipped": True, "reach": ""})
    assert not result.ok and result.error.code == "sketch.dimension.flips", said(result)
    assert result.error.message.endswith(f"the new value would flip {name} over"), result.error.message
    assert given.taken == []


def test_a_reach_the_worker_refused_is_refused_here_in_the_reachs_own_words(make_session, heavy):
    words = "L1's end would lie 12 km from the sketch's origin, past the sketch's reach"
    result, given, _name = refused_with(make_session, heavy, {**FAILED, "flipped": False, "reach": words, "reach_ids": ["L1"]})
    assert not result.ok and result.error.code == "sketch.reach" and words in result.error.message, said(result)
    assert given.taken == []


def test_a_collapse_the_worker_named_is_refused_here_and_nothing_is_taken(make_session, heavy):
    result, given, name = refused_with(make_session, heavy, {**FAILED, "status": "degenerate", "degenerate": ["L3"], "flipped": False, "reach": ""})
    assert not result.ok and name in result.error.message, said(result)
    assert given.taken == []


def test_given_results_are_read_field_by_field():
    from jjcad.core.sketch.solve import _given_result, _Piece

    piece = _Piece(["L1", "A1"], [], [])
    ok = {"status": "ok", "entities": [{"id": "L1"}, {"id": "A1"}], "holding": {"K7": ["L1.end", "A1.start"]}}
    read = _given_result(piece, ok)
    assert read is not None and (read.status, read.dof, read.holding) == ("ok", 0, {"K7": ("L1.end", "A1.start")})
    assert _given_result(piece, {**ok, "entities": [{"id": "L1"}]}) is None, "an answer that is not this piece's was read"
    failed = {"status": "failed", "dof": 3, "conflicting": ["K1"], "redundant": ["K2"], "partially_redundant": ["K3"], "degenerate": ["L1"], "closed": ["A1"]}
    read = _given_result(piece, failed)
    assert read is not None
    assert (read.status, read.dof, read.conflicting, read.redundant, read.partially_redundant, read.degenerate, read.closed) == ("failed", 3, ["K1"], ["K2"], ["K3"], ["L1"], ["A1"])
    assert _given_result(piece, {"status": "degenerate"}).status == "degenerate" and _given_result(piece, {"dof": 1}).status == "failed"


def test_a_given_offset_link_takes_its_answers_distance_and_nothing_else_does():
    from types import SimpleNamespace

    from jjcad.core.sketch.model import Sketch
    from jjcad.core.sketch.solve import GivenPieces, _Piece

    sketch = Sketch()
    line = sketch.add_line((0.0, 0.0), (10.0, 0.0))
    copy = sketch.add_line((0.0, 2.0), (10.0, 2.0))
    link = SimpleNamespace(id="K1", type="offset", params={"distance": 2.0})
    level = SimpleNamespace(id="K2", type="horizontal", params={})
    piece = _Piece([line.id, copy.id], [link, level], [])  # type: ignore[list-item]
    given = GivenPieces()
    given.write(sketch)  # nothing taken: nothing written
    assert sketch.entities[copy.id].start == (0.0, 2.0)
    moved = {**copy.to_dict(), "start": [0.0, 3.5], "end": [10.0, 3.5]}
    given.taken = [(piece, {"entities": [line.to_dict(), moved], "links": {"K1": 3.5, "K2": 9.0}})]
    given.write(sketch)
    assert link.params == {"distance": 3.5} and level.params == {}
    assert tuple(sketch.entities[copy.id].start) == (0.0, 3.5)


def test_a_reading_of_the_given_pieces_reads_the_answers_and_asks_for_nothing(monkeypatch, heavy):
    """What the open sketch's working copy is handed after the command's regeneration: the same answers, and a piece
    with none solved at once."""
    from jjcad.core.sketch.model import Sketch
    from jjcad.core.sketch.solve import GivenPieces, solve_sketch

    params, first, _small, d1, _d2 = big_and_small(monkeypatch, small_changes=False)
    given, _wanted = given_for(params)
    reading = given.reading()
    assert reading.ask is False and reading.answers is given.answers
    heavy.clear()
    sketch = Sketch.from_params(params)
    assert solve_sketch(sketch, keep_sides=True, given=reading).ok and not heavy
    assert lengths(sketch, first) == pytest.approx([d1], abs=1e-6)
    sketch = Sketch.from_params(params)
    assert solve_sketch(sketch, keep_sides=True, given=GivenPieces().reading()).ok and heavy, "a reading with no answer did not solve the piece at once"


# -- the mutation step's second pass (S261) ------------------------------------------------------------------------------


def test_a_wanted_pieces_trial_is_a_value_judged_by_its_solve_alone_with_its_sides_kept(make_session):
    from jjcad.core.sketch import judgement
    from jjcad.core.sketch.solve import GivenPieces
    from jjcad.plugins.sketch.feature import pieces_given

    session = make_session(BOUND)
    name, length = outline_with_d1(session, fixed_ends=False)
    given = GivenPieces()
    with pieces_given(session.document, given):
        assert not session.execute("parameters.set", {"name": "d1", "expression": f"{round(length + 1.0, 3)} mm"}).ok
    (wanted,) = given.wanted
    assert wanted.feature == name and len(wanted.entities) == 40
    trial = judgement.wanted_trial(wanted, "d1 = 5", "d1 was not changed")
    assert (trial.kind, trial.what, trial.undone, trial.curves) == ("value", "d1 = 5", "d1 was not changed", 40)
    params = trial.params
    assert params["keep_sides"] is True and params["counted"] is False and params["naming"] is False and params["without"] is None
    assert {e["id"] for e in params["with"]["entities"]} == set(wanted.entities)


def test_the_open_sketchs_own_read_after_the_run_reads_the_answer_and_solves_nothing(make_session, heavy):
    """The sketch left open: the command's regeneration reads the answer, and so does the working copy's read of the
    feature on the history event (``GivenPieces.reading``); before, that read solved the piece here (the UI test's
    stub, S260 (2))."""
    from jjcad.core.sketch.solve import GivenPieces
    from jjcad.plugins.sketch.feature import pieces_given

    session = make_session(BOUND)
    editor = session.active_sketch
    s = editor.sketch
    ids = outline(s, 40, fixed=False)
    length = math.dist(s.point(f"{ids[0]}.start"), s.point(f"{ids[0]}.end"))
    made = s.add_dimension("distance", [f"{ids[0]}.start", f"{ids[0]}.end"], length, dimension_id=session.document.allocate_dimension_id(), driven=True)
    assert editor.commit("Edit sketch").ok
    editor.sketch.dimensions[made.id].driven = False
    editor.commit("Edit sketch")
    value = round(length + 0.5, 3)
    given = GivenPieces()
    with pieces_given(session.document, given):
        assert not session.execute("parameters.set", {"name": made.id, "expression": f"{value} mm"}).ok
    answered(given)
    heavy.clear()
    with pieces_given(session.document, given):
        done = session.execute("parameters.set", {"name": made.id, "expression": f"{value} mm"})
    assert done.ok, said(done)
    assert session.active_sketch is editor
    assert not heavy, f"the open sketch's read solved the piece on the calling thread: {heavy}"
    assert lengths(editor.sketch, ids[0]) == pytest.approx([value], abs=1e-6), "the working copy does not read the worker's geometry"


def flipped_or_far(monkeypatch, answer: dict, previous):
    """A solve of the outline's params past the bound, d1 0.01 longer, given ``answer`` for its piece."""
    from jjcad.core.sketch.model import Sketch
    from jjcad.core.sketch.solve import GivenPieces, solve_sketch

    params, _first, _small, _d1, _d2 = big_and_small(monkeypatch, small_changes=False)
    (wanted,) = asked(params, GivenPieces())
    given = GivenPieces()
    given.answers[wanted.key] = answer
    sketch = Sketch.from_params(params)
    report = solve_sketch(sketch, previous=previous, keep_sides=True, given=given)
    return report, sketch, params


@pytest.mark.parametrize("with_previous", [True, False], ids=["with the last report", "with none"])
def test_a_flip_the_worker_refused_is_the_solves_failed_flipped_report_with_the_last_reports_freedoms(monkeypatch, heavy, with_previous):
    from jjcad.core.sketch.solve import SolveReport

    previous = SolveReport("ok", 7, constrained={"L1": True, "A1": False}) if with_previous else None
    report, sketch, params = flipped_or_far(monkeypatch, {**FAILED, "flipped": True, "reach": ""}, previous)
    assert (report.status, report.flipped, report.reach) == ("failed", True, ""), (report.status, report.flipped, report.reach)
    from jjcad.core.sketch.orientation import FLIP_WORDS

    assert report.message == FLIP_WORDS, report.message
    if with_previous:
        assert report.dof == 7 and report.constrained == {"L1": True, "A1": False}
    else:
        assert report.dof == 0 and report.constrained == {eid: False for eid in sketch.entities}
    assert not heavy, heavy
    assert sketch.to_params()["entities"] == params["entities"], "a refused value wrote geometry"


@pytest.mark.parametrize("with_previous", [True, False], ids=["with the last report", "with none"])
def test_a_reach_the_worker_refused_is_the_solves_failed_report_in_its_coded_words(monkeypatch, heavy, with_previous):
    from jjcad.core.errors import code_of
    from jjcad.core.sketch.solve import SolveReport

    words = "L1's end would lie 120 km from the sketch's origin, past the sketch's reach"
    previous = SolveReport("ok", 7, constrained={"L1": True}) if with_previous else None
    report, sketch, _params = flipped_or_far(monkeypatch, {**FAILED, "flipped": False, "reach": words, "reach_ids": ["L1"]}, previous)
    assert (report.status, report.message, report.reach, report.flipped) == ("failed", words, words, False)
    assert code_of(report.reach) == "sketch.reach" and tuple(report.reach.error_ids) == ("L1",)
    assert report.dof == (7 if with_previous else 0)
    assert report.constrained == ({"L1": True} if with_previous else {eid: False for eid in sketch.entities})
    assert not heavy, heavy


def test_the_workers_answer_carries_what_its_reach_names(monkeypatch):
    """``judge``'s answer for a value past the sketch's reach: its words and what they name, as the solve here has them,
    so a regeneration that reads the answer refuses in the same words with the same names."""
    from jjcad.core.sketch import judgement
    from jjcad.core.sketch.model import Sketch
    from jjcad.core.sketch.solve import solve_sketch

    sketch = Sketch()
    line = sketch.add_line((0.0, 0.0), (10.0, 0.0))
    sketch.add_constraint("fix", [f"{line.id}.start"])
    sketch.add_constraint("horizontal", [line.id])
    sketch.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 2e8, dimension_id="d1")
    here = solve_sketch(Sketch.from_params(sketch.to_params()), probe=False, keep_sides=True)
    assert here.reach and tuple(here.reach.error_ids), here
    answer = judgement.judge({"with": sketch.to_params(), "item": "", "counted": False, "naming": False, "keep_sides": True, "without": None})
    assert answer["status"] == "failed" and answer["reach"] == str(here.reach), answer
    assert answer["reach_ids"] == [str(i) for i in here.reach.error_ids]


def test_a_tangents_touching_points_held_in_a_given_piece_are_the_full_solves(monkeypatch, heavy):
    """A spline held Tangent at the outline's first line's end with no joint (it holds two touching points, U132): the
    worker's answer carries the hold, and the regeneration that reads it reports it as a full solve does."""
    from jjcad.core.sketch.curve_types import make_spline
    from jjcad.core.sketch.model import Sketch
    from jjcad.core.sketch.solve import solve_sketch

    monkeypatch.setattr(solve_module, "COUNT_LIMIT", OUT_OF_REACH)
    sketch = Sketch()
    ids = outline(sketch, 40, fixed=False)
    (x, y) = sketch.entities[ids[0]].end
    spline = make_spline(sketch, [(x, y), (x + 4.0, y + 6.0), (x + 2.0, y + 12.0)])
    sketch.add_constraint("tangent", [ids[0], spline.id])
    length = math.dist(sketch.point(f"{ids[0]}.start"), sketch.point(f"{ids[0]}.end"))
    sketch.add_dimension("distance", [f"{ids[0]}.start", f"{ids[0]}.end"], length, dimension_id="d1")
    assert solve_sketch(sketch).ok
    sketch.dimensions["d1"].value = length + 0.01
    params = sketch.to_params()
    full = solve_sketch(Sketch.from_params(params), keep_sides=True)
    assert full.ok and full.holding, (full.status, full.holding)
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", BOUND)
    given, _wanted = given_for(params)
    heavy.clear()
    read = solve_sketch(Sketch.from_params(params), keep_sides=True, given=given)
    assert read.ok and read.uncounted and not heavy, (read.status, read.uncounted, heavy)
    assert read.holding == full.holding, (read.holding, full.holding)


# -- item-check round 1 (S262) -------------------------------------------------------------------------------------------


def met_once(session) -> tuple[str, float]:
    """The outline's d1 set 1 mm longer through the window's way (the look, the worker's answer, the run): the feature's
    params then hold the new value with the old geometry (S260 (5) (a)). The sketch's name and the value set."""
    from jjcad.core.sketch.solve import GivenPieces
    from jjcad.plugins.sketch.feature import pieces_given

    name, length = outline_with_d1(session, fixed_ends=False)
    value = round(length + 1.0, 3)
    given = GivenPieces()
    with pieces_given(session.document, given):
        assert not session.execute("parameters.set", {"name": "d1", "expression": f"{value} mm"}).ok
    answered(given)
    with pieces_given(session.document, given):
        done = session.execute("parameters.set", {"name": "d1", "expression": f"{value} mm"})
    assert done.ok, said(done)
    assert first_length(session, name) == pytest.approx(value, abs=1e-6)
    return name, value


def test_after_a_met_value_the_next_checks_look_asks_only_for_its_own_value_and_the_design_stays_built(make_session, heavy):
    """Mr. Hamilton's FAIL (row 1) and the reviewer's blocker (row 3) of item-check round 1: after a met value the
    stored geometry is the old one, so the look's put-back, which regenerates the restored value inside the same run,
    asked for that value's piece too (two worker solves for one edit) and its swallowed stop left the sketch out of the
    built design for the whole check and after its Cancel. The put-back's params are the ones the sketch was last built
    from, so its last build is the design as it was."""
    from jjcad.core.sketch.solve import GivenPieces
    from jjcad.plugins.sketch.feature import pieces_given

    session = make_session(BOUND)
    name, value = met_once(session)
    heavy.clear()
    fresh = GivenPieces()
    with pieces_given(session.document, fresh):
        look = session.execute("parameters.set", {"name": "d1", "expression": f"{round(value + 0.5, 3)} mm"})
    assert not look.ok and len(fresh.wanted) == 1, [wanted.key.hex()[:8] for wanted in fresh.wanted]
    assert name in session.document.sketches, "the look's put-back left the sketch out of the built design"
    assert first_length(session, name) == pytest.approx(value, abs=1e-6), "the design is not as it was"
    assert not heavy, heavy


def test_after_a_met_value_another_parameters_set_in_the_window_asks_for_nothing(make_session, heavy):
    """A parameter no dimension of the sketch reads, set through the window's way while the sketch's stored geometry is
    the old one: the sketch's params are those it was last built from, so it is not asked for again (the review's row
    3: an unrelated edit asked for the same piece twice)."""
    from jjcad.core.sketch.solve import GivenPieces
    from jjcad.plugins.sketch.feature import pieces_given

    session = make_session(BOUND)
    name, value = met_once(session)
    heavy.clear()
    fresh = GivenPieces()
    with pieces_given(session.document, fresh):
        done = session.execute("parameters.set", {"name": "w", "expression": "5 mm"})
    assert done.ok and not fresh.wanted and not heavy, (said(done), fresh.wanted, heavy)
    assert first_length(session, name) == pytest.approx(value, abs=1e-6)


def test_a_conflict_in_another_piece_is_named_before_a_given_pieces_flip(monkeypatch, heavy):
    """The reviewer's note (row 12): a given piece's flip took the report before the other pieces' results were merged,
    so a conflict elsewhere in the same sketch went unnamed, where the direct solve names the conflict."""
    from jjcad.core.sketch.model import Sketch
    from jjcad.core.sketch.solve import GivenPieces, solve_sketch

    params, _first, small, _d1, _d2 = big_and_small(monkeypatch, small_changes=True)
    sketch = Sketch.from_params(params)
    sketch.add_constraint("fix", [f"{small}.end"])  # the small line's new length cannot be met
    params = sketch.to_params()
    (wanted,) = asked(params, GivenPieces())
    given = GivenPieces()
    given.answers[wanted.key] = {**FAILED, "flipped": True, "reach": ""}
    report = solve_sketch(Sketch.from_params(params), keep_sides=True, given=given)
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", OUT_OF_REACH)
    direct = solve_sketch(Sketch.from_params(params), keep_sides=True)
    assert direct.status == "failed" and direct.conflicting and not direct.flipped, (direct.status, direct.conflicting)
    assert (report.status, report.flipped, report.conflicting, report.message) == ("failed", False, direct.conflicting, direct.message)


def test_the_seat_after_a_refit_loads_none_of_the_given_pieces(monkeypatch):
    """The reviewer's note (row 13): a re-fitted offset copy in another piece seats every offset link's curves with one
    more solve, which loaded a given piece's link too and solved it on the calling thread. A given piece stands as its
    answer seated it."""
    from jjcad.core.sketch.model import Sketch

    sketch = Sketch()
    for y in (0.0, 50.0):
        sketch.add_line((0.0, y), (10.0, y))
        sketch.add_line((0.0, y + 5.0), (10.0, y + 5.0))
    sketch.add_constraint("offset", ["L1", "L2"], params={"sources": 1, "of": [0], "side": 1, "distance": 5.0})
    sketch.add_constraint("offset", ["L3", "L4"], params={"sources": 1, "of": [0], "side": 1, "distance": 5.0})
    loaded: list[list[str]] = []
    real = solve_module.build_backend

    def spied(target, *args, only=None, **kwargs):
        loaded.append(list(only) if only is not None else ["<all>"])
        return real(target, *args, only=only, **kwargs)

    monkeypatch.setattr(solve_module, "build_backend", spied)
    solve_module._seat_again(sketch, skip=frozenset({"L1", "L2"}))
    assert loaded and not {"L1", "L2"} & set(loaded[0]) and {"L3", "L4"} <= set(loaded[0]), loaded
    loaded.clear()
    solve_module._seat_again(sketch, skip=frozenset({"L1", "L2", "L3", "L4"}))
    assert not loaded, f"a seat with every link's curves given loaded a backend: {loaded}"


# -- item-check round 2 (S263): the build as it stood when the check began, through every run --------------------------


def check_loop(session, params: dict, answer_for=None, heavy=None) -> tuple:
    """A parameter command run the window's way to its end: the look, then each asked piece answered (by ``answer_for``,
    else as the worker answers it, its own solves taken off ``heavy``) and the command run again, until a run asks for
    nothing. The last result, how many pieces were asked for in all, and the sketches built after each run."""
    from jjcad.core.sketch import judgement
    from jjcad.core.sketch.solve import GivenPieces
    from jjcad.plugins.sketch.feature import pieces_given

    given = GivenPieces()
    asks = 0
    built: list[set[str]] = []
    for _run in range(8):
        given.wanted = []
        with pieces_given(session.document, given):
            result = session.execute("parameters.set", params)
        built.append(set(session.document.sketches))
        if not given.wanted:
            return result, asks, built
        for wanted in given.wanted:
            asks += 1
            if answer_for is not None:
                given.answers[wanted.key] = answer_for(wanted)
                continue
            before = len(heavy) if heavy is not None else 0
            given.answers[wanted.key] = judgement.judge(judgement.wanted_trial(wanted, "w", "w was not changed").params)
            if heavy is not None:
                del heavy[before:]
    raise AssertionError("the check never ended")


@pytest.mark.parametrize("answer", ["conflict", "flip"])
def test_after_a_met_value_a_value_refused_by_its_answer_keeps_the_design_built_through_every_run(make_session, heavy, answer):
    """Mr. Hamilton's FAIL and the reviewer's blocker of item-check round 2: the run that reads a refusing answer builds
    the sketch at the new value before it is refused, so a cure keyed on the last build missed the put-back, which
    asked for the old value's piece again and left the sketch out of the design. The build as it stood when the check
    began is read in every put-back of the check."""
    session = make_session(BOUND)
    name, value = met_once(session)
    heavy.clear()
    refusing = {**FAILED, "conflicting": ["d1"], "flipped": answer == "flip", "reach": ""}
    result, asks, built = check_loop(session, {"name": "d1", "expression": f"{round(value + 0.5, 3)} mm"}, lambda wanted: refusing)
    assert not result.ok and asks == 1, (said(result), asks)
    assert all(name in names for names in built), f"a run left the sketch out of the design: {built}"
    assert first_length(session, name) == pytest.approx(value, abs=1e-6) and not heavy, heavy


def two_stale_sketches(session) -> tuple[list[str], float]:
    """Two sketches, each a free 40-segment outline past the bound whose first line's length reads w, w then set 1 mm
    longer through the window's way: both stored geometries are the old ones (S260 (5) (a)). The names and w's value."""
    names = []
    for _ in range(2):
        if session.active_sketch is None:
            assert session.execute("sketch.create", {"plane": "XY"}).ok
        name, length = outline_with_d1(session, fixed_ends=False)
        names.append(name)
    dims = [m.name for m in session.document.model_parameters()]
    assert session.execute("parameters.set", {"name": "w", "expression": f"{length!r} mm"}).ok
    for dimension in dims:
        assert session.execute("parameters.set", {"name": dimension, "expression": "w"}).ok
    value = round(length + 1.0, 3)
    result, asks, _built = check_loop(session, {"name": "w", "expression": f"{value} mm"})
    assert result.ok and asks == 2, (said(result), asks)
    return names, value


def test_a_parameter_moving_two_stale_sketches_asks_once_for_each_and_keeps_both_built(make_session, heavy):
    session = make_session(BOUND)
    names, value = two_stale_sketches(session)
    heavy.clear()
    again = round(value + 0.5, 3)
    result, asks, built = check_loop(session, {"name": "w", "expression": f"{again} mm"}, heavy=heavy)
    assert result.ok and asks == 2, (said(result), asks)
    assert all(set(names) <= names_built for names_built in built), f"a run left a sketch out of the design: {built}"
    assert [first_length(session, name) for name in names] == pytest.approx([again, again], abs=1e-6)
    assert not heavy, heavy


def test_with_the_sketch_open_another_parameters_set_after_a_met_value_solves_nothing_here(make_session, heavy):
    """The reviewer's major and Mr. Hamilton's FLAG of item-check round 2: with the sketch open, a set that leaves the
    sketch alone read the last build in the regeneration, but the open sketch's own read of the stale params then
    solved the piece on the calling thread (17 s at 2,000 segments). It reads the design's build."""
    session = make_session(BOUND)
    editor = session.active_sketch
    s = editor.sketch
    ids = outline(s, 40, fixed=False)
    length = math.dist(s.point(f"{ids[0]}.start"), s.point(f"{ids[0]}.end"))
    made = s.add_dimension("distance", [f"{ids[0]}.start", f"{ids[0]}.end"], length, dimension_id=session.document.allocate_dimension_id(), driven=True)
    assert editor.commit("Edit sketch").ok
    editor.sketch.dimensions[made.id].driven = False
    editor.commit("Edit sketch")
    value = round(length + 0.5, 3)
    result, asks, _built = check_loop(session, {"name": made.id, "expression": f"{value} mm"}, heavy=heavy)
    assert result.ok and asks == 1, (said(result), asks)
    heavy.clear()
    result, asks, _built = check_loop(session, {"name": "v", "expression": "5 mm"})
    assert result.ok and asks == 0, (said(result), asks)
    assert session.active_sketch is editor and not heavy, f"the open sketch's read solved the piece on the calling thread: {heavy}"
    assert lengths(editor.sketch, ids[0]) == pytest.approx([value], abs=1e-6)
    # the working copy's report is the build's, worded as the editor words its own: solved, the piece not counted
    built = session.document.sketches[editor.name].report
    assert editor.report is not built and (editor.report.status, editor.report.uncounted) == ("ok", 40) == (built.status, built.uncounted)
    assert "not counted" in editor.report.message, editor.report.message


def test_a_second_check_after_a_refused_one_from_the_stale_state_asks_once_and_keeps_the_design_built(make_session, heavy):
    """Mr. Hamilton's FLAG on item-check round 3: the refused run builds the new value before its put-back reads the kept
    build, so the kept build must be put back as the feature's last build, or the next check records the refused value's
    build as the design and its own put-back asks for the old value's piece again."""
    session = make_session(BOUND)
    name, value = met_once(session)
    heavy.clear()
    refusing = {**FAILED, "conflicting": ["d1"], "flipped": False, "reach": ""}
    for step in (0.5, 0.7):
        result, asks, built = check_loop(session, {"name": "d1", "expression": f"{round(value + step, 3)} mm"}, lambda wanted: refusing)
        assert not result.ok and asks == 1, (step, said(result), asks)
        assert all(name in names for names in built), f"a run left the sketch out of the design: {built}"
    assert first_length(session, name) == pytest.approx(value, abs=1e-6) and not heavy, heavy
