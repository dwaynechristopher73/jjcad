"""Item E14: the sketch's costs. The probe starts no diagnosis its budget cannot finish (PlaneGCS cannot be stopped
inside one); the value-only path (a dimension's or a parameter's edit, a commit's params read back) solves and
diagnoses only the pieces a change moved (decisions 350 and 372), reading as a fresh solve on every case, and a
dimension edit beside an 8,000-segment import no longer solves and diagnoses the import with it (15.4 s before)."""

from __future__ import annotations

import math
import os
import time
from collections import Counter
from pathlib import Path

import pytest

from jjcad.core.sketch import Sketch
from jjcad.core.sketch.solve import build_backend, solve_sketch
from jjcad.solver.backend import create_backend
from tests.unit.sketch.conftest import rectangle
from tests.unit.sketch.test_pieces import outline
from tests.unit.sketch.test_solver_cases import _chain

RUNNER = bool(os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI"))
OUTPUT = Path(__file__).resolve().parents[3] / "test-output" / "sketch_solve.txt"


def record(line: str) -> None:
    print(line)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")


# -- a large free piece's count, deferred ----------------------------------------------------------------------------


@pytest.mark.timing
def test_a_2000_segment_free_outline_is_solved_within_its_bound_and_says_its_freedoms_were_not_counted():
    """The SPEC's third test: a free outline of 2,000 segments, one piece, was diagnosed twice at each solve (47 s in
    S115, one diagnosis 31.9 s today). Past ``COUNT_LIMIT`` the piece is solved without a diagnosis and the report
    says so in one sentence, its freedoms left for the person's ask (``count_all``). The faster of two (decision 168)."""
    s = Sketch()
    outline(s, 2000, fixed=False)
    params = s.to_params()
    times, reports = [], []
    for _ in range(2):
        trial = Sketch.from_params(params)
        t0 = time.perf_counter()
        reports.append(solve_sketch(trial))
        times.append(time.perf_counter() - t0)
    report = reports[0]
    limit = 15.0 if RUNNER else 3.0
    record(f"2000-segment free outline, solve with its count deferred: {min(times) * 1000:.0f} ms, the faster of 2 "
           f"(the slower {max(times) * 1000:.0f} ms; limit {limit * 1000:.0f} ms, {'runner' if RUNNER else 'PC'} tier)")
    assert report.ok and report.uncounted == 2000 and not report.fully_constrained
    assert report.label("Sketch1") == "Sketch1: Degrees of freedom not counted"
    assert report.message == "Degrees of freedom not counted: a piece of 2,000 curves is too large to count at each change"
    assert not any(report.constrained.values())  # not known to be determined: drawn as free
    assert min(times) <= limit


def test_the_uncounted_sentence_names_the_pieces_as_they_are():
    """Item E14b (decision 524 (b), the ``hamilton`` subagent's FLAG row 3 of S228): one piece too large to count reads
    "a piece of N curves"; several read "K pieces of N curves in all", never one piece of all their curves. Two separate
    free 1,001-curve outlines (each past ``COUNT_LIMIT``) read "2 pieces of 2,002 curves in all". Fails first today ("a
    piece of 2,002 curves")."""
    from jjcad.core.sketch.solve import joined, short_words

    from jjcad.core.sketch.solve import uncounted_words

    assert uncounted_words(1001) == "Degrees of freedom not counted: a piece of 1,001 curves is too large to count at each change"
    one = Sketch()
    outline(one, 1001, fixed=False)
    report = solve_sketch(one)
    assert report.ok and report.uncounted == 1001
    assert report.message == "Degrees of freedom not counted: a piece of 1,001 curves is too large to count at each change"
    two = Sketch()
    outline(two, 1001, fixed=False)
    outline(two, 1001, fixed=False)  # the same places, joined to nothing of the first: a piece of its own
    report = solve_sketch(two)
    assert report.ok and report.uncounted == 2002
    sentence = "Degrees of freedom not counted: 2 pieces of 2,002 curves in all are too large to count at each change"
    assert report.message == sentence
    assert short_words(report) == (sentence, True)
    # the bar's sentence after a tool's words, once: an earlier report's one-piece sentence there goes
    stale = "Degrees of freedom not counted: a piece of 1,001 curves is too large to count at each change"
    assert joined(f"Horizontal was added. {stale}", sentence) == f"Horizontal was added. {sentence}"
    assert joined(f"Horizontal was added. {sentence}", sentence) == f"Horizontal was added. {sentence}"


def test_a_deferred_count_counted_on_demand_is_the_fresh_count(monkeypatch):
    """With the bound set low a 40-segment free outline beside a constrained line is deferred; counted on demand (the
    typed Count Freedoms, ``count_all``) it reads what an ordinary count reads with the bound back."""
    from jjcad.core.sketch import solve as solve_module

    s = Sketch()
    outline(s, 40, fixed=False)
    line = s.add_line((0.0, 0.0), (10.0, 0.0))
    s.add_constraint("fix", [line.id])
    params = s.to_params()
    truth = solve_sketch(Sketch.from_params(params))
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", 1000)
    deferred = solve_sketch(Sketch.from_params(params))
    assert deferred.uncounted == 40 and deferred.dof == 0 and truth.dof > 0 and not truth.uncounted
    assert deferred.constrained[line.id], "the piece after the deferred one was not solved and coloured (review major 9)"
    counted = solve_sketch(Sketch.from_params(params), count_all=True)
    assert (counted.status, counted.dof, counted.constrained, counted.uncounted) == (truth.status, truth.dof, truth.constrained, 0)


def test_a_deferred_piece_whose_solve_fails_names_its_conflict_as_the_full_form(monkeypatch):
    """Session PP38's review, major 9: a piece past the bound whose quick solve fails is diagnosed after all, so its
    conflict is named as the full form names it (two lengths on one segment of a free outline)."""
    from jjcad.core.sketch import solve as solve_module

    s = Sketch()
    ids = outline(s, 40, fixed=False)
    s.add_dimension("distance", [f"{ids[0]}.start", f"{ids[0]}.end"], 3.0)
    s.add_dimension("distance", [f"{ids[0]}.start", f"{ids[0]}.end"], 4.0)
    params = s.to_params()
    full = solve_sketch(Sketch.from_params(params))
    assert full.status == "failed" and full.conflicting, (full.status, full.conflicting)
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", 1000)
    deferred = solve_sketch(Sketch.from_params(params))
    assert (deferred.status, sorted(deferred.conflicting), deferred.message) == (full.status, sorted(full.conflicting), full.message)


def test_the_probes_share_one_budget_spent_by_their_own_time(monkeypatch):
    """Session PP38's review, major 10: one probe budget for the sketch, each piece's probe given what the probes
    before it left: with each probe taking 20 ms of a 50 ms budget (a stand-in's figure), the three pieces are given
    50, 30 and 10 ms."""
    from jjcad.core.sketch import solve as solve_module

    budgets: list[float] = []
    real = solve_module.create_backend

    def stand_in():
        backend = real()
        solve = backend.solve

        def timed(*args, **kwargs):
            budgets.append(kwargs["probe_budget_s"])
            result = solve(*args, **kwargs)
            result.probe_seconds = 0.02
            return result

        backend.solve = timed  # type: ignore[method-assign]
        return backend

    monkeypatch.setattr(solve_module, "create_backend", stand_in)
    monkeypatch.setattr(solve_module, "DEFAULT_PROBE_BUDGET_S", 0.05)
    s = Sketch()
    for y in (0.0, 20.0, 40.0):
        s.add_line((0.0, y), (10.0, y))
    assert solve_sketch(s).ok
    assert budgets == pytest.approx([0.05, 0.03, 0.01]), budgets


def test_a_value_only_edit_of_an_offset_links_distance_reads_as_a_fresh_solve():
    """Session PP38's review, major 12: an ellipse's offset copy is held as constants and re-fitted after the solve
    (A19), so the value-only path seats the joints on it with one more solve; its edit reads as a fresh solve."""
    from jjcad.core.sketch.offset import offset_entities

    s = pieces_sketch()
    ellipse = s.add_ellipse((200.0, 0.0), 8.0, 4.0, 0.3)
    made = offset_entities(s, ellipse.id, 2.0, 1)
    first = solve_sketch(s)
    assert first.ok, first.message
    s.dimensions[made.dimension_id].value = 3.5
    edited = solve_sketch(s, previous=first)
    fresh = Sketch.from_params(s.to_params())
    again = solve_sketch(fresh)
    assert state(edited) == state(again)
    mine, theirs = s.to_params()["entities"], fresh.to_params()["entities"]
    assert len(mine) == len(theirs) and all(_close(e, f) for e, f in zip(mine, theirs))


def test_a_value_only_edit_that_moves_an_offset_source_refits_and_seats_its_copy_as_the_full_path(monkeypatch):
    """Session PP38's review round 1, major 12, as round 2 left it open: the test above edits the link's own distance,
    which the seat before the solve meets, so the value-only path never re-fitted a copy nor seated the joints on it
    (``_seat_again``, reached by no test). A length edit moves a fit-point spline's first fit point, so the solve moves
    the source, its offset copy is re-fitted after it, and a free line joined to the copy is seated by one more solve:
    every entity where the full path, solving the same edit with no last report, puts it."""
    from jjcad.core.sketch import solve as solve_module
    from jjcad.core.sketch.curve_types import make_spline
    from jjcad.core.sketch.offset import offset_entities

    s = Sketch()
    line = s.add_line((0.0, 0.0), (10.0, 0.0))
    s.add_constraint("coincident", [f"{line.id}.start", "origin"])
    s.add_constraint("horizontal", [line.id])
    s.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 10.0, dimension_id="dline")
    spline = make_spline(s, [(10.0, 0.0), (15.0, 4.0), (22.0, 1.0)])
    s.add_constraint("coincident", [f"{line.id}.end", f"{spline.id}.p0"])
    made = offset_entities(s, spline.id, 2.0, 1)  # the chain: the line and the spline, each copied
    copy = next(c for c in made.copies if s.entities[c].type == "spline")
    free = s.add_line(s.point(f"{copy}.p2"), (30.0, 12.0))
    s.add_constraint("coincident", [f"{copy}.p2", f"{free.id}.start"])
    first = solve_sketch(s)
    assert first.ok and first.piece_dof, first.message
    before = s.to_params()
    seated: list[int] = []
    real = solve_module._seat_again
    monkeypatch.setattr(solve_module, "_seat_again", lambda sketch, *args, **kwargs: (seated.append(1), real(sketch, *args, **kwargs))[1])
    s.dimensions["dline"].value = 12.0
    edited = solve_sketch(s, previous=first)
    assert edited.ok and seated == [1], (edited.status, seated)  # the value-only path's own write and second seating
    full = Sketch.from_params(before)
    full.dimensions["dline"].value = 12.0
    assert state(solve_sketch(full)) == state(edited)
    mine, theirs = s.to_params()["entities"], full.to_params()["entities"]
    assert len(mine) == len(theirs) and all(_close(e, f) for e, f in zip(mine, theirs))


def test_count_freedoms_typed_and_as_a_job_gives_the_full_count(monkeypatch):
    """Count Freedoms through ``Session.execute`` (at once) and the ``sketch.count`` job a worker runs give the full
    count of a sketch whose count was deferred, the editor's report taking it (item E14)."""
    from jjcad.core.jobs import KINDS
    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import Registry
    from jjcad.core.session import Session
    from jjcad.core.sketch import solve as solve_module

    assert KINDS["sketch.count"] == "jjcad.core.sketch.solve:count_job"
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", 1)
    registry = Registry()
    manager = PluginManager(registry)
    manager.discover_builtin()
    try:
        session = Session(registry)
        assert session.execute("sketch.create", {"plane": "XY"}).ok
        assert session.execute("sketch.line", {"points": [{"at": [0.0, 0.0]}, {"at": [10.0, 0.0]}]}).ok
        assert session.execute("sketch.line", {"points": [{"at": [10.0, 0.0], "joins": "L1.end"}, {"at": [10.0, 10.0]}]}).ok
        editor = session.active_sketch
        assert editor.report.uncounted == 2, editor.report
        job = session.jobs.start("sketch.count", {"sketch": editor.sketch.to_params()})
        assert job.wait(60.0) and job.result is not None, job.snapshot()
        result = session.execute("sketch.count_freedoms", {})
        assert result.ok and result.value == {"status": "ok", "dof": 6}, result
        assert job.result["dof"] == 6 and editor.report.dof == 6 and not editor.report.uncounted
        assert editor.label() == "Sketch1: 6 degrees of freedom"
    finally:
        manager.unload_all()


# -- the probe's budget --------------------------------------------------------------------------------------------


@pytest.mark.timing
def test_the_probe_starts_no_diagnosis_its_budget_cannot_finish():
    """A chain of 400 free lines from a fixed point, its budget a quarter of one diagnosis of it measured in this run
    (about 40 ms on this PC; Mr. Hamilton's PP38 row 11: a fixed 5 ms held only while a diagnosis took longer): the probe
    gives up at once, coloured as it was when one diagnosis overran it (every line free), and says so; before, it
    started one and ran to that diagnosis's end. The faster of two probes judged (decision 168)."""
    diagnoses = []
    for _ in range(2):  # the faster of two diagnoses of the same chain (decision 168)
        timer = create_backend()
        _chain(timer, 400)
        t0 = time.perf_counter()
        timer.diagnose()
        diagnoses.append(time.perf_counter() - t0)
    budget = min(diagnoses) / 4
    seconds, results = [], []
    for _ in range(2):
        backend = create_backend()
        _chain(backend, 400)
        result = backend.solve(probe=True, probe_budget_s=budget)
        seconds.append(result.probe_seconds)
        results.append(result)
    result = results[0]
    record(f"probe of a 400-line free chain, budget {budget * 1000:.2f} ms (a quarter of one diagnosis, {min(diagnoses) * 1000:.2f} ms): "
           f"{min(seconds) * 1000:.2f} ms, the faster of 2 (the slower {max(seconds) * 1000:.2f} ms)")
    assert result.ok and result.probe_complete is False
    assert not any(result.constrained[f"L{i}"] for i in range(1, 401))
    assert min(seconds) < budget


def test_a_count_asked_for_finishes_the_probe_a_change_cut_short(monkeypatch):
    """Decision 444: with the probe's budget at nothing a change's colouring is cut short (no line shown fixed, the
    report saying the probe did not finish, its message left to the tool's own words: the window's status bar says the
    colours are not complete); the count the person asks for (Count Freedoms, ``count_all``) runs the probe to its end,
    so the fixed line reads fixed and the free one free."""
    from jjcad.core.sketch import solve as solve_module

    monkeypatch.setattr(solve_module, "DEFAULT_PROBE_BUDGET_S", 0.0)
    s = Sketch()
    fixed = s.add_line((0.0, 0.0), (20.0, 0.0))
    s.add_constraint("fix", [fixed.id])
    free = s.add_line((20.0, 0.0), (20.0, 15.0))
    s.add_constraint("coincident", [f"{fixed.id}.end", f"{free.id}.start"])
    cut = solve_sketch(Sketch.from_params(s.to_params()))
    assert cut.ok and not cut.probe_complete and not any(cut.constrained.values()) and not cut.message, cut
    counted = solve_sketch(Sketch.from_params(s.to_params()), write=False, count_all=True)
    assert counted.probe_complete and counted.constrained[fixed.id] and not counted.constrained[free.id] and not counted.message, counted


# -- the value-only path, piece by piece ---------------------------------------------------------------------------


def triangle(s: Sketch, x: float, a: float, b: float, c: float) -> None:
    """A free triangle with its three sides dimensioned (a, b, c; dof 3, a rigid move)."""
    import math

    angle = math.acos((a * a + c * c - b * b) / (2 * a * c))
    p, q, r = (x, 0.0), (x + a, 0.0), (x + c * math.cos(angle), c * math.sin(angle))
    l1, l2, l3 = s.add_line(p, q), s.add_line(q, r), s.add_line(r, p)
    for one, two in ((l1, l2), (l2, l3), (l3, l1)):
        s.add_constraint("coincident", [f"{one.id}.end", f"{two.id}.start"], badge=False)
    for line, value in ((l1, a), (l2, b), (l3, c)):
        s.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], value)


def pieces_sketch() -> Sketch:
    """Four pieces: a dimensioned rectangle on the origin, a free circle, a free triangle with its sides dimensioned, and
    a horizontal line with a length."""
    s = Sketch()
    a, b, _c, _d = rectangle(s, 0.0, 0.0, 20.0, 10.0)
    s.add_constraint("coincident", [f"{a.id}.start", "origin"])
    s.add_dimension("distance", [f"{a.id}.start", f"{a.id}.end"], 20.0, dimension_id="w")
    s.add_dimension("distance", [f"{b.id}.start", f"{b.id}.end"], 10.0, dimension_id="h")
    s.add_circle((60.0, 0.0), 5.0)
    triangle(s, 100.0, 30.0, 40.0, 50.0)
    line = s.add_line((0.0, -40.0), (25.0, -40.0))
    s.add_constraint("horizontal", [line.id])
    s.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 25.0, dimension_id="len")
    arc = s.add_arc((150.0, -40.0), 10.0, 0.0, 1.0)
    s.add_dimension("sweep", [arc.id], 1.0, dimension_id="sweep")
    return s


def nth(s: Sketch, index: int) -> str:
    """The id of the ``index``-th dimension (the triangle's three come after w and h)."""
    return list(s.dimensions)[index]


EDITS = {
    "the rectangle's width": lambda s: {"w": 32.5},
    "the rectangle's width and the line's length": lambda s: {"w": 12.0, "len": 7.5},
    "one side of the triangle": lambda s: {nth(s, 2): 35.0},
    "the triangle driven straight (its freedoms change)": lambda s: {nth(s, 4): 70.0},
    "an arc's sweep (its loader writes the new end before any solve)": lambda s: {"sweep": 2.0},
    "nothing changed (a commit's params read back)": lambda s: {},
}


def state(report) -> tuple:
    return report.status, report.dof, sorted(report.redundant), report.constrained


@pytest.mark.parametrize("edit", list(EDITS))
def test_the_value_only_path_reads_as_a_fresh_solve_of_the_same_params(edit):
    """Decision 350's soundness: after a value change the value-only path's report (status, freedoms, redundancy,
    colours) and geometry are a fresh full solve's of the same params, whether one piece moved, two, none, or a value
    took a piece where its freedoms change (it then falls back to the full solve)."""
    s = pieces_sketch()
    first = solve_sketch(s)
    assert first.ok and len(first.piece_dof) == 5, first.piece_dof
    for dimension_id, value in EDITS[edit](s).items():
        s.dimensions[dimension_id].value = value
    edited = solve_sketch(s, previous=first)
    fresh = Sketch.from_params(s.to_params())
    again = solve_sketch(fresh)
    assert state(edited) == state(again), edit
    mine, theirs = s.to_params()["entities"], fresh.to_params()["entities"]
    assert len(mine) == len(theirs) and all(_close(e, f) for e, f in zip(mine, theirs)), edit


@pytest.mark.timing
@pytest.mark.parametrize("what", ["freedoms", "redundancy"])
def test_a_moved_piece_that_reads_otherwise_than_the_last_report_falls_back_to_the_full_solve(what):
    """The value-only path carries the last report over only while each piece a change moved reads, at its solution,
    the freedoms and redundancy the last report gave that piece; a last report that gave the moved rectangle one freedom
    more, or a redundancy it does not have, is not carried: the full solve's report stands."""
    s = pieces_sketch()
    first = solve_sketch(s)
    if what == "freedoms":
        first.piece_dof["L1"] += 1
        first.dof += 1
    else:
        first.redundant.append("w")
    s.dimensions["w"].value = 32.5
    edited = solve_sketch(s, previous=first)
    again = solve_sketch(Sketch.from_params(s.to_params()))
    assert state(edited) == state(again) and edited.probe_seconds > 0.0, what


def _close(a: dict, b: dict) -> bool:
    for key, value in a.items():
        other = b[key]
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            if abs(value - other) > 1e-7:
                return False
        elif isinstance(value, list):
            flat_a, flat_b = str(value), str(other)
            if flat_a != flat_b and not all(abs(x - y) <= 1e-7 for x, y in zip(_numbers(value), _numbers(other))):
                return False
        elif value != other:
            return False
    return True


def _numbers(value):
    if isinstance(value, (int, float)):
        yield float(value)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _numbers(item)


class _Counting:
    """A PlaneGCS sketch seen through a count of the calls made on it (decision 445 (a)'s test)."""

    def __init__(self, inner, calls) -> None:
        object.__setattr__(self, "_inner", inner)
        object.__setattr__(self, "_calls", calls)

    def __getattr__(self, name):
        attr = getattr(self._inner, name)
        if not callable(attr):
            return attr

        def counted(*args, **kwargs):
            self._calls[name] += 1
            return attr(*args, **kwargs)

        return counted


def constants_sketch() -> Sketch:
    """An imported outline (fixed segments joined end to end: only their Fix and the joints between fixed segments name
    them), a fixed line a dimension names (the dimension redundant: the Fix holds the length) and a free line."""
    s = Sketch()
    outline(s, 200)
    named = s.add_line((0.0, 300.0), (10.0, 300.0))
    s.add_constraint("fix", [named.id])
    s.add_dimension("distance", [f"{named.id}.start", f"{named.id}.end"], 10.0, dimension_id="d1")
    s.add_line((0.0, 320.0), (10.0, 320.0))
    return s


def test_fixed_geometry_nothing_else_names_makes_no_equations(monkeypatch):
    """Decision 445 (a): an import's fixed segments were loaded with their Fix equations and the joints between them,
    each cleared again before the first solve, one PlaneGCS pass over its whole list a clear (1.2 s at 8,000 segments).
    Now none of them is made: no clear and no joint equation; the fixed line the dimension names keeps its Fix, so the
    redundancy is still named; and the report is the one the full form's equations give (``PLAN_CONSTANTS`` off)."""
    from jjcad.core.sketch import solve as solve_module

    calls: Counter = Counter()
    backend = create_backend()
    backend._sketch = _Counting(backend._sketch, calls)  # type: ignore[attr-defined]
    build_backend(constants_sketch(), backend)
    result = backend.solve(probe=True)
    assert result.ok and calls["clear_by_tag"] == 0 and calls["coincident"] == 0, dict(calls)
    params = constants_sketch().to_params()
    planned = solve_sketch(Sketch.from_params(params))
    monkeypatch.setattr(solve_module, "PLAN_CONSTANTS", False)
    full = solve_sketch(Sketch.from_params(params))
    assert state(planned) == state(full) and planned.redundant == ["d1"] and planned.dof == 4, (state(planned), state(full))
    # the full form is the equations made and cleared (session PP38's review, major 8: with the switch read wrongly the
    # comparison above held the planned form to itself)
    full_calls: Counter = Counter()
    unplanned = create_backend()
    unplanned._sketch = _Counting(unplanned._sketch, full_calls)  # type: ignore[attr-defined]
    build_backend(constants_sketch(), unplanned)
    assert unplanned.solve(probe=True).ok and full_calls["clear_by_tag"] > 0 and full_calls["coincident"] > 0, dict(full_calls)


def test_a_planned_joint_still_joins_its_points_for_a_tangent_as_the_full_form(monkeypatch):
    """S211 (8)'s open survivor at ``planegcs_backend.py:406`` (now :407): a joint planned away between fixed geometry
    makes no equation but still joins its two points for what reads the joints (the coincidence groups), so a Tangent
    between a fixed line and a fixed spline whose end the joint holds on the line's reads them joined, not touching:
    its report, its ``holding`` among it, as the full form's."""
    from jjcad.core.sketch import solve as solve_module
    from jjcad.core.sketch.curve_types import make_spline

    def sketch() -> Sketch:
        s = Sketch()
        line = s.add_line((-10.0, 0.0), (0.0, 0.0))
        spline = make_spline(s, [(0.0, 0.0), (6.0, 0.5), (12.0, 3.0)])
        s.add_constraint("coincident", [f"{line.id}.end", f"{spline.id}.p0"], badge=False)
        s.add_constraint("fix", [line.id])
        s.add_constraint("fix", [spline.id])
        s.add_constraint("tangent", [line.id, spline.id])
        return s

    def outcome() -> tuple:
        report = solve_sketch(sketch())
        return state(report), sorted(report.holding.items()), report.status, sorted(report.redundant)

    planned = outcome()
    monkeypatch.setattr(solve_module, "PLAN_CONSTANTS", False)
    assert planned == outcome(), planned


def curves_sketch() -> Sketch:
    """Fixed curves nothing else names that carry equations of their own: four B-splines joined end to end (an SVG
    import's Beziers arrive so, ``svg.py``), a fit-point spline (its fit points on the curve) and an elliptical arc (its
    carrier's tie), each fixed; and a free line."""
    from jjcad.core.sketch.curve_types import make_spline

    s = Sketch()
    corners = [(0.0, 0.0), (30.0, 0.0), (30.0, 20.0), (0.0, 20.0)]
    ids = []
    for i in range(4):
        a, b = corners[i], corners[(i + 1) % 4]
        ids.append(s.add_bspline([a, ((a[0] + b[0]) / 2 + 3.0, (a[1] + b[1]) / 2 + 3.0), b], [0.0, 1.0], [3, 3], 2).id)
    for i in range(4):
        s.add_constraint("coincident", [f"{ids[i]}.end", f"{ids[(i + 1) % 4]}.start"], badge=False)
    ids.append(make_spline(s, [(50.0, 0.0), (55.0, 4.0), (60.0, 1.0)]).id)
    ids.append(s.add_ellipse_arc((80.0, 10.0), 6.0, 3.0, 0.2, 0.1, 2.0).id)
    for eid in ids:
        s.add_constraint("fix", [eid])
    s.add_line((0.0, 40.0), (10.0, 40.0))
    return s


def test_a_fixed_curves_own_equations_are_not_made_either(monkeypatch):
    """Mr. Hamilton's row 5 of session PP38: decision 445 (a) made no Fix or joint equation for fixed geometry nothing
    else names, but a fixed B-spline's ends on its poles, a spline's fit points on its curve and an elliptical arc's tie
    to its carrier were still made and cleared, one PlaneGCS pass a clear (an SVG import makes every Bezier a fixed
    B-spline). None is made now; the report is the full form's."""
    from jjcad.core.sketch import solve as solve_module

    calls: Counter = Counter()
    backend = create_backend()
    backend._sketch = _Counting(backend._sketch, calls)  # type: ignore[attr-defined]
    build_backend(curves_sketch(), backend)
    result = backend.solve(probe=True)
    made = {name: calls[name] for name in ("clear_by_tag", "coincident", "point_on_bspline", "difference")}
    assert result.ok and not any(made.values()), made
    params = curves_sketch().to_params()
    planned = solve_sketch(Sketch.from_params(params))
    monkeypatch.setattr(solve_module, "PLAN_CONSTANTS", False)
    full = solve_sketch(Sketch.from_params(params))
    assert state(planned) == state(full) and planned.dof == 4, (state(planned), state(full))
    # the full form makes the curves' own equations (session PP43's ledger, ``solve.py:461``: with the switch off read
    # as on, the comparison above held the planned form to itself)
    full_calls: Counter = Counter()
    unplanned = create_backend()
    unplanned._sketch = _Counting(unplanned._sketch, full_calls)  # type: ignore[attr-defined]
    build_backend(curves_sketch(), unplanned)
    assert unplanned.solve(probe=True).ok and full_calls["point_on_bspline"] > 0, dict(full_calls)


def test_the_joints_of_fixed_geometry_make_no_equation_whatever_their_place_in_the_list():
    """Session PP43's ledger, ``planegcs_backend.py:1751``: decision 445 (a)'s plan reads the whole list for the joints
    between fixed geometry, so an outline whose Fixes come before its joints makes no joint equation and clears none
    either (``outline`` adds its joints first)."""
    s = Sketch()
    count = 40
    vertices = [(20.0 * math.cos(2 * math.pi * i / count), 20.0 * math.sin(2 * math.pi * i / count)) for i in range(count)]
    ids = [s.add_line(vertices[i], vertices[(i + 1) % count]).id for i in range(count)]
    for eid in ids:
        s.add_constraint("fix", [eid])
    for i in range(count):
        s.add_constraint("coincident", [f"{ids[i]}.end", f"{ids[(i + 1) % count]}.start"], badge=False)
    calls: Counter = Counter()
    backend = create_backend()
    backend._sketch = _Counting(backend._sketch, calls)  # type: ignore[attr-defined]
    build_backend(s, backend)
    assert backend.solve(probe=True).ok and calls["coincident"] == 0 and calls["clear_by_tag"] == 0, dict(calls)


def test_a_value_edit_of_a_circular_patterns_arc_places_its_copies_as_a_fresh_solve():
    """Session PP43's ledger, ``solve.py:847``: the value-only path places a moved piece's pattern copies as the full
    path does, a circular copy's arc turned with its place (``_turns``, read before the solve): the seed's radius set
    from 5 to 6, each copy's angles and place as a fresh solve of the same params gives them."""
    from jjcad.core.sketch.pattern import default_params, pattern_entities

    def flat(value) -> list[float]:
        if isinstance(value, dict):
            return [x for key in sorted(value) for x in flat(value[key])]
        if isinstance(value, (list, tuple)):
            return [x for item in value for x in flat(item)]
        return [float(value)] if isinstance(value, (int, float)) and not isinstance(value, bool) else []

    s = Sketch()
    arc = s.add_arc((30.0, 0.0), 5.0, 0.2, 1.4)
    radius = s.add_dimension("radius", [arc.id], 5.0)
    params = default_params("circular")
    params.update(quantity=3, spacing="full", angle=math.radians(90.0), center="origin")
    pattern_entities(s, "circular", [arc.id], params)
    report = solve_sketch(s)
    assert report.ok and report.piece_dof, report
    s.dimensions[radius.id].value = 6.0
    fresh = Sketch.from_params(s.to_params())
    assert solve_sketch(s, previous=report).ok
    assert solve_sketch(fresh).ok
    copies = sorted(e for e in s.entities if e != arc.id)
    assert copies, list(s.entities)
    got = [s.entities[e].to_dict() for e in sorted(s.entities)]
    want = [fresh.entities[e].to_dict() for e in sorted(fresh.entities)]
    assert flat(got) and flat(got) == pytest.approx(flat(want), abs=1e-9), (got, want)


LONE = ("a lone pinned fixed B-spline", "a lone pinned fixed line", "a pinned fixed line joined only to fixed geometry")


@pytest.mark.parametrize("case", ["a pinned fixed B-spline", "a pinned fixed line", "a joint a sweep parts at the load", *LONE])
def test_planned_equations_whose_geometry_is_not_held_are_made_at_the_hold(case, monkeypatch):
    """Decision 445 (a)'s planned equations made after all at the hold, held to the full form (session PP38's review,
    major 13): a drag pins a point of a planned fixed curve before the first solve, so it is not held and its Fix and its
    own equations are made there; a sweep dimension writes a fixed arc's end at the load, so the joint planned between it
    and a fixed line no longer meets and is made there. The pin's solve, or the sketch's, reads as the full form's.
    The first two join the fixed curve to a free line, which leaves it nothing planned (Mr. Hamilton's PP39 row 2): the
    lone cases are a fixed curve whose Fix is its only use, and one joined only to fixed geometry, each pinned before the
    first solve, so the hold makes the deferred own equations and the planned Fix; each is judged on its status, dof,
    worst residual, its redundant and partially redundant lists and its diagnosis work, and the redundancy the drag's pin
    makes of the Fix (S212 (4)'s note) reads as the full form's."""
    from jjcad.core.sketch import solve as solve_module

    def sketch() -> Sketch:
        s = Sketch()
        if case == "a joint a sweep parts at the load":
            arc = s.add_arc((0.0, 0.0), 10.0, 0.0, 1.0)
            line = s.add_line(s.point(f"{arc.id}.end"), (-20.0, 20.0))
            s.add_constraint("coincident", [f"{arc.id}.end", f"{line.id}.start"], badge=False)
            s.add_constraint("fix", [arc.id])
            s.add_constraint("fix", [line.id])
            s.add_dimension("sweep", [arc.id], 1.5)
            return s
        if "B-spline" in case:
            curve = s.add_bspline([(0.0, 0.0), (5.0, 6.0), (12.0, 1.0)], [0.0, 1.0], [3, 3], 2)
        else:
            curve = s.add_line((0.0, 0.0), (12.0, 1.0))
        s.add_constraint("fix", [curve.id])
        if case in LONE:
            if case == "a pinned fixed line joined only to fixed geometry":
                other = s.add_line((12.0, 1.0), (20.0, 8.0))
                s.add_constraint("fix", [other.id])
                s.add_constraint("coincident", [f"{curve.id}.end", f"{other.id}.start"], badge=False)
            return s
        free = s.add_line((12.0, 1.0), (20.0, 8.0))
        s.add_constraint("coincident", [f"{curve.id}.end", f"{free.id}.start"], badge=False)
        return s

    def outcome():
        s = sketch()
        if case == "a joint a sweep parts at the load":
            report = solve_sketch(s)
            return report.status, sorted(report.conflicting), report.dof
        backend = build_backend(s)
        backend.pin("B1.start" if "B-spline" in case else "L1.start")
        result = backend.solve(probe=False)
        worst = max(backend.residuals().values(), default=0.0)
        if case in LONE:  # with the bound's own measure, which counts the curve's own equations made at the hold
            return result.status, result.dof, round(worst, 9), sorted(result.redundant), sorted(result.partially_redundant), backend.diagnosis_work()
        # what it names redundant too: PlaneGCS names a dependent group's member by the equations' order, which the
        # hold keeps as the load's (session PP43's ledger, ``planegcs_backend.py:1719``, the ``hamilton`` subagent's reading)
        return result.status, result.dof, round(worst, 9), sorted(result.redundant), sorted(result.partially_redundant)

    planned = outcome()
    monkeypatch.setattr(solve_module, "PLAN_CONSTANTS", False)
    assert planned == outcome(), planned


@pytest.mark.timing
def test_a_dimension_edit_beside_an_8000_segment_import_solves_its_own_piece():
    """Decision 372's cost: a dimensioned line beside an 8,000-segment import (fixed, joined, as an import arrives). The
    edit's value-only solve loaded the whole sketch on one backend and solved and diagnosed the import with the line,
    15.4 s on this PC against 1.7 s for the full solve; piece by piece the import is only read where it stands. Judged
    against the full solve of the same sketch measured in the same run (each the faster of two, decision 168)."""
    s = Sketch()
    outline(s, 8000)
    line = s.add_line((0.0, 0.0), (10.0, 0.0))
    s.add_constraint("fix", [f"{line.id}.start"])
    s.add_constraint("horizontal", [line.id])
    s.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 10.0, dimension_id="d1")
    params = s.to_params()
    full_times, edit_times = [], []
    # the full solve and the edit timed in turn, so a slow stretch of the runner falls on both sides of the ratio (run 1152:
    # both full solves first, then both edits, read 3808 ms against 2468 ms where the same code read 1531 against 1687)
    for _ in range(2):
        trial = Sketch.from_params(params)
        t0 = time.perf_counter()
        first = solve_sketch(trial)
        full_times.append(time.perf_counter() - t0)
        edited = Sketch.from_params(trial.to_params())
        edited.dimensions["d1"].value = 11.0
        t0 = time.perf_counter()
        report = solve_sketch(edited, previous=first)
        edit_times.append(time.perf_counter() - t0)
        assert report.ok and report.dof == 0 and edited.entities[line.id].end == pytest.approx((11.0, 0.0))
    full, edit = min(full_times), min(edit_times)
    limit = 1.5 * full
    record(
        f"dimension edit beside 8000 imported segments: {edit * 1000:.0f} ms, the faster of 2 (the slower {max(edit_times) * 1000:.0f} ms); "
        f"the full solve {full * 1000:.0f} ms; limit {limit * 1000:.0f} ms (one and a half times the full solve)"
    )
    assert edit <= limit
