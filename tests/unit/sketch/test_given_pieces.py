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
