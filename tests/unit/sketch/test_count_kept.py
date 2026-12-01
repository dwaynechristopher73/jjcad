"""Item E14: a count kept, and a large piece never diagnosed in full at a change (session PP38's review round 1, blocker
1, and Mr. Hamilton's rows 1 and 3). A count the person asked for carries the marks of the sketch as it was counted and
its ``holding``, so an edit beside the counted piece keeps the count with no diagnosis of that piece, at once and by the
window's job alike; a counted piece past ``COUNT_LIMIT`` that an edit moves goes to the gated full path, solved without
a diagnosis and uncounted again (one diagnosis of a 2,000-segment piece is 31.9 s on the calling thread); and the
collapse check runs where a settled piece is left unsolved, as the full form's solve runs it (architecture rule 5)."""

from __future__ import annotations

import math

import pytest

from jjcad.core.sketch import Sketch
from jjcad.core.sketch import solve as solve_module
from jjcad.core.sketch.curve_types import make_spline
from jjcad.core.sketch.solve import solve_sketch
from jjcad.solver.planegcs_backend import PlaneGCSBackend
from tests.unit.sketch.test_pieces import outline

BOUND = 10_000  # between the dimensioned line's piece (diagnosis work 1,600) and the 40-segment outline's (416,000)


@pytest.fixture
def diagnoses(monkeypatch):
    """The curves each full diagnosis's backend held, every one made (a solve's, the probe's, the value-only path's)."""
    sizes: list[int] = []
    real = PlaneGCSBackend._diagnose

    def counted(self):
        sizes.append(len(self._order))
        return real(self)

    monkeypatch.setattr(PlaneGCSBackend, "_diagnose", counted)
    return sizes


@pytest.fixture
def session(monkeypatch):
    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import Registry
    from jjcad.core.session import Session

    monkeypatch.setattr(solve_module, "COUNT_LIMIT", BOUND)
    registry = Registry()
    manager = PluginManager(registry)
    manager.discover_builtin()
    try:
        out = Session(registry)
        assert out.execute("sketch.create", {"plane": "XY"}).ok
        yield out
    finally:
        manager.unload_all()


def two_pieces(sketch: Sketch, dimension_on_outline: bool = False) -> dict[str, str]:
    """A free 40-segment outline (past ``BOUND``) and apart from it a line from the origin, horizontal and dimensioned,
    with a spline's end touching its end held Tangent (a kind with no grazing form: the Tangent holds the touching
    points, the report's ``holding``). The dimensions' ids by name."""
    ids = outline(sketch, 40, fixed=False)
    out = {}
    if dimension_on_outline:
        first = sketch.entities[ids[0]]
        out["outline"] = sketch.add_dimension("distance", [f"{ids[0]}.start", f"{ids[0]}.end"], math.dist(first.start, first.end)).id
    line = sketch.add_line((0.0, 0.0), (10.0, 0.0))
    sketch.add_constraint("coincident", [f"{line.id}.start", "origin"])
    sketch.add_constraint("horizontal", [line.id])
    out["line"] = sketch.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 10.0).id
    spline = make_spline(sketch, [(10.0, 0.0), (15.0, 1.0), (20.0, 4.0)])
    sketch.add_constraint("tangent", [line.id, spline.id])
    return out


def count(session, route: str):
    editor = session.active_sketch
    if route == "a job":
        job = session.jobs.start("sketch.count", {"sketch": editor.sketch.to_params()})
        assert job.wait(60.0) and job.result is not None, job.snapshot()
        assert session.execute("sketch.count_freedoms", {"job": job.id}).ok
    else:
        assert session.execute("sketch.count_freedoms", {}).ok
    return editor.report


@pytest.mark.parametrize("route", ["at once", "a job"])
def test_an_edit_beside_a_counted_piece_keeps_the_count_and_diagnoses_only_its_own_piece(session, diagnoses, route):
    """Blocker 1: the count's report had no marks, so the next value edit found the counted outline settled but not
    where its count was read and diagnosed it (31.9 s at 2,000 segments, on the window's thread); the job's route lost
    the Tangent's ``holding`` too. Counted either way, an edit of the other piece's dimension keeps the count and makes
    no diagnosis of the outline."""
    editor = session.active_sketch
    names = two_pieces(editor.sketch)
    editor.commit("Edit sketch")
    assert editor.report.uncounted == 40 and editor.report.holding, editor.report
    holding = dict(editor.report.holding)
    counted = count(session, route)
    assert not counted.uncounted and counted.dof > 0 and counted.holding == holding, counted
    diagnoses.clear()
    assert session.execute("sketch.dimension.set", {"dimension": names["line"], "value": "12"}).ok
    assert 40 not in diagnoses, f"the counted outline was diagnosed again: {diagnoses}"
    report = editor.report
    assert (report.dof, report.uncounted, report.holding) == (counted.dof, 0, holding), report


def test_a_counted_piece_past_the_bound_that_an_edit_moves_is_never_diagnosed_in_full(session, diagnoses):
    """Mr. Hamilton's row 1: the value-only path never read ``COUNT_LIMIT``, so after a count an edit of the outline's
    own dimension solved it and diagnosed it in full (about 15.6 s and 31.9 s at 2,000 segments). Past the bound the
    piece goes to the full path's gate: solved without a diagnosis, its freedoms not counted again until asked."""
    editor = session.active_sketch
    names = two_pieces(editor.sketch, dimension_on_outline=True)
    editor.commit("Edit sketch")
    assert not count(session, "at once").uncounted
    diagnoses.clear()
    assert session.execute("sketch.dimension.set", {"dimension": names["outline"], "value": "3"}).ok
    assert 40 not in diagnoses, f"the moved outline was diagnosed in full: {diagnoses}"
    assert editor.report.ok and editor.report.uncounted == 40, editor.report


def test_the_windows_job_count_is_every_field_of_a_count_made_at_once(session, monkeypatch):
    """Session PP38's review, major 11, and Mr. Hamilton's row 13: Count Freedoms given the window's finished job takes
    that job's count, every field the one an at-once count of the same sketch gives (a redundant second length, the
    Tangent's holding), the job's own progress words said; the at-once count refused meanwhile, so a fallback to it
    shows."""
    from jjcad.core.sketch.solve import COUNTED_FIELDS

    editor = session.active_sketch
    names = two_pieces(editor.sketch)
    editor.sketch.add_dimension("distance", list(editor.sketch.dimensions[names["line"]].refs), 10.0)
    editor.commit("Edit sketch")

    def fields(report) -> dict:
        return {**{name: getattr(report, name) for name in COUNTED_FIELDS}, "holding": report.holding}

    expected = fields(editor.count_freedoms())
    assert expected["redundant"] and expected["holding"] and expected["probe_complete"], expected
    job = session.jobs.start("sketch.count", {"sketch": editor.sketch.to_params()})
    assert job.wait(60.0) and job.result is not None, job.snapshot()
    assert job.snapshot()["message"] == "Counting the degrees of freedom", job.snapshot()
    monkeypatch.setattr(editor, "count_freedoms", lambda: pytest.fail("Count Freedoms counted at once, not the job's count"))
    assert session.execute("sketch.count_freedoms", {"job": job.id}).ok
    assert fields(editor.report) == expected


def test_the_status_bars_sentence_offers_the_count_until_the_persons_own_count_has_run(session, monkeypatch):
    """Decision 444 and Mr. Hamilton's row 4 of session PP38 (``short_words``): a piece not counted says so and offers
    the count; a probe a change cut short says so and offers it; a count the person asked for whose own probe did not
    finish says so in its own words and offers nothing again, and an edit beside it keeps that reading."""
    from jjcad.core.sketch.solve import COUNT_PARTIAL_WORDS, PARTIAL_WORDS, short_words

    monkeypatch.setattr(solve_module, "COUNT_PROBE_BUDGET_S", 0.0)
    editor = session.active_sketch
    names = two_pieces(editor.sketch)
    fixed = editor.sketch.add_line((0.0, -20.0), (10.0, -20.0))
    editor.sketch.add_constraint("fix", [fixed.id])
    free = editor.sketch.add_line((10.0, -20.0), (15.0, -10.0))
    editor.sketch.add_constraint("coincident", [f"{fixed.id}.end", f"{free.id}.start"])
    editor.commit("Edit sketch")
    words = "Degrees of freedom not counted: a piece of 40 curves is too large to count at each change"
    assert short_words(editor.report) == (words, True), short_words(editor.report)
    assert session.execute("sketch.count_freedoms", {}).ok
    assert editor.report.counted and not editor.report.probe_complete and not editor.report.uncounted, editor.report
    assert short_words(editor.report) == (COUNT_PARTIAL_WORDS, False)
    # word for word, as the bar shows them (session PP43's ledger, ``solve.py:116`` and ``:120``)
    assert COUNT_PARTIAL_WORDS == "Constraint colours not complete: the count's check of which curves are fixed did not finish in its 10 minutes"
    assert PARTIAL_WORDS == "Constraint colours not complete: the check of which curves are fixed ran out of time at this change"
    assert session.execute("sketch.dimension.set", {"dimension": names["line"], "value": "12"}).ok
    assert short_words(editor.report) == (COUNT_PARTIAL_WORDS, False), "an edit beside the count brought the offer back"
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", 10**15)
    monkeypatch.setattr(solve_module, "DEFAULT_PROBE_BUDGET_S", 0.0)
    cut = solve_sketch(Sketch.from_params(editor.sketch.to_params()))
    assert not cut.counted and not cut.probe_complete and short_words(cut) == (PARTIAL_WORDS, True)
    monkeypatch.setattr(solve_module, "DEFAULT_PROBE_BUDGET_S", 60.0)
    assert short_words(solve_sketch(Sketch.from_params(editor.sketch.to_params()))) is None


def test_an_edit_keeps_the_holding_of_the_pieces_it_leaves_alone():
    """The value-only path's ``holding``: a piece the edit moved has its Tangents' touching points read again; every other
    piece's stand as the last report read them (two pieces, each a dimensioned line with a spline's end held Tangent)."""
    s = Sketch()
    lengths = []
    for y in (0.0, 30.0):
        line = s.add_line((0.0, y), (10.0, y))
        s.add_constraint("horizontal", [line.id])
        lengths.append(s.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 10.0).id)
        spline = make_spline(s, [(10.0, y), (15.0, y + 1.0), (20.0, y + 4.0)])
        s.add_constraint("tangent", [line.id, spline.id])
    first = solve_sketch(s)
    assert first.ok and len(first.holding) == 2, first.holding
    s.dimensions[lengths[0]].value = 12.0
    edited = solve_sketch(s, previous=first)
    assert edited.holding == solve_sketch(Sketch.from_params(s.to_params())).holding and len(edited.holding) == 2, edited.holding


def test_a_pieces_diagnosis_work_counts_its_curves_own_equations():
    """``diagnosis_work`` (the bound's measure): unknowns times equations times the fewer, the equations a curve makes of
    its own (a spline's fit points on it) among them, as the diagnosis's QR sees them."""
    from jjcad.solver.backend import create_backend

    s = Sketch()
    line = s.add_line((-10.0, 0.0), (0.0, 0.0))
    spline = make_spline(s, [(0.0, 0.0), (5.0, 4.0), (10.0, 1.0), (16.0, 5.0)])
    s.add_constraint("horizontal", [line.id])
    s.add_constraint("coincident", [f"{line.id}.end", f"{spline.id}.p0"])
    backend = solve_module._load(create_backend(), s, list(s.entities), list(s.constraints.values()), [])
    work = backend.diagnosis_work()
    named = sum(len(tags) for tags in backend._tags.values())  # type: ignore[attr-defined]
    own = len(backend._internal_tags)  # type: ignore[attr-defined]
    equations = named + own
    assert named > 0 and own > 0, (named, own)
    assert any(u * equations * min(u, equations) == work for u in range(1, 2000)), (work, named, own)


def polygon(sides: int, collapsed: int | None = None) -> Sketch:
    """A closed polygon of free lines joined end to end; with ``collapsed``, that line's two ends on one place (every
    joint still met: the piece stands settled)."""
    s = Sketch()
    vertices = [(30.0 * math.cos(2 * math.pi * i / sides), 30.0 * math.sin(2 * math.pi * i / sides)) for i in range(sides)]
    if collapsed is not None:
        vertices[(collapsed + 1) % sides] = vertices[collapsed]
    lines = [s.add_line(vertices[i], vertices[(i + 1) % sides]).id for i in range(sides)]
    for i in range(sides):
        s.add_constraint("coincident", [f"{lines[i]}.end", f"{lines[(i + 1) % sides]}.start"], badge=False)
    return s


def collapse(report) -> tuple:
    return report.status, report.degenerate, report.closed


def test_a_settled_piece_past_the_bound_with_a_collapsed_line_reads_degenerate_as_its_full_form(monkeypatch, diagnoses):
    """Mr. Hamilton's row 3, the deferred branch: a piece past the bound that stands where its equations are met was
    taken "ok" with no solve, so the collapse check the solve makes was never made; the full form reads it degenerate.
    The collapse read where the piece stands is the piece's result (Mr. Hamilton's PP39 row 3): it was loaded again and
    solved in full, two diagnoses past the bound on the calling thread to name a collapse already named."""
    params = polygon(40, collapsed=5).to_params()
    full = solve_sketch(Sketch.from_params(params))
    assert full.status == "degenerate" and full.degenerate == ["L6"], collapse(full)
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", BOUND)
    diagnoses.clear()
    assert collapse(solve_sketch(Sketch.from_params(params))) == collapse(full)
    assert 40 not in diagnoses, f"the collapsed piece was diagnosed past the bound: {diagnoses}"


def test_a_settled_piece_moved_into_a_collapse_reads_degenerate_on_the_value_only_path():
    """Mr. Hamilton's row 3, the value-only path: a piece left where its equations are met but not where its last report
    read it (a Move or a Scale since) was diagnosed there and carried "ok" with no collapse check."""
    s = Sketch()
    free = s.add_line((0.0, 20.0), (10.0, 20.0))
    held = s.add_line((0.0, 0.0), (10.0, 0.0))
    s.add_constraint("coincident", [f"{held.id}.start", "origin"])
    s.add_constraint("horizontal", [held.id])
    s.add_dimension("distance", [f"{held.id}.start", f"{held.id}.end"], 10.0)
    report = solve_sketch(s)
    assert report.ok and report.piece_dof, report
    s.entities[free.id].end = s.entities[free.id].start
    fresh = solve_sketch(Sketch.from_params(s.to_params()))
    assert fresh.status == "degenerate" and fresh.degenerate == [free.id], collapse(fresh)
    assert collapse(solve_sketch(s, previous=report)) == collapse(fresh)


def beside_the_outline(sketch: Sketch, closing: bool = False) -> str:
    """The free 40-segment outline (past ``BOUND``) and apart from it a chain: a fixed line F, two links B and C from F's
    end, each dimensioned 10 long (A's start reaches no farther than 20 from F's end), and the free line A from C's end,
    the one moved; with ``closing``, a line E from A's end back to F's start, dimensioned to its length, so A's end
    cannot turn about A's start without parting from E. A's id."""
    outline(sketch, 40, fixed=False)
    f = sketch.add_line((40.0, 0.0), (50.0, 0.0))
    sketch.add_constraint("fix", [f.id])
    start = f"{f.id}.end"
    for a_, b_ in (((50.0, 0.0), (50.0, 10.0)), ((50.0, 10.0), (60.0, 10.0))):
        link = sketch.add_line(a_, b_)
        sketch.add_constraint("coincident", [start, f"{link.id}.start"])
        sketch.add_dimension("distance", [f"{link.id}.start", f"{link.id}.end"], 10.0)
        start = f"{link.id}.end"
    a = sketch.add_line((60.0, 10.0), (70.0, 10.0))
    sketch.add_constraint("coincident", [start, f"{a.id}.start"])
    if closing:
        e = sketch.add_line((70.0, 10.0), (40.0, 0.0))
        sketch.add_constraint("coincident", [f"{a.id}.end", f"{e.id}.start"])
        sketch.add_constraint("coincident", [f"{e.id}.end", f"{f.id}.start"])
        sketch.add_dimension("distance", [f"{e.id}.start", f"{e.id}.end"], math.dist((70.0, 10.0), (40.0, 0.0)))
    return a.id


def numbers(sketch: Sketch) -> list[float]:
    """Every coordinate the sketch's entities are saved with, in order (``pytest.approx`` over flat data, B27)."""
    out: list[float] = []

    def walk(value) -> None:
        if isinstance(value, bool):
            return
        if isinstance(value, (int, float)):
            out.append(float(value))
        elif isinstance(value, dict):
            for key in sorted(value):
                walk(value[key])
        elif isinstance(value, (list, tuple)):
            for item in value:
                walk(item)

    walk([sketch.entities[e].to_dict() for e in sorted(sketch.entities)])
    return out


@pytest.mark.parametrize("how", ["translate", "rotate", "rotate, a link dropped", "scale"])
def test_a_move_rotate_or_scale_beside_a_piece_past_the_bound_never_diagnoses_it(monkeypatch, diagnoses, how):
    """Decision 469 (a), Mr. Hamilton's FAIL of session PP39 (his row 1): ``relocate.settle`` solved the whole working
    copy with two full diagnoses, so a Move, a Rotate or a Scale of a small line beside a large free outline diagnosed
    the outline on the window's thread (at least 2 x 31.9 s at 2,000 segments). Past the bound the held solve makes no
    diagnosis; a failed one that must name what to drop has the pieces it failed in diagnosed, as the gated full path
    names a failed piece, so the same links go and the outline is never diagnosed. The translate Move goes past where B can follow: it slides and is held short (both of
    ``landed``'s settles and the trials). Each ends where it ends with the bound out of reach, the same links dropped."""
    from jjcad.core.sketch.move import MoveSpec, move_entities
    from jjcad.core.sketch.scale import scale_entities

    def run(limit: int):
        monkeypatch.setattr(solve_module, "COUNT_LIMIT", limit)
        s = Sketch()
        a = beside_the_outline(s, closing=how == "rotate, a link dropped")
        assert solve_sketch(s).ok
        diagnoses.clear()
        if how == "scale":
            result = scale_entities(s, [a], f"{a}.start", 2.0)
        elif how == "translate":
            result = move_entities(s, [a], MoveSpec("translate", dx=30.0))
            assert result.slid, "the move was not held short"
        else:
            result = move_entities(s, [a], MoveSpec("rotate", angle=math.radians(30.0), pivot_ref=f"{a}.start"))
        return numbers(s), list(result.removed), [size for size in diagnoses if size >= 40]

    full, full_removed, full_large = run(10**15)
    # item E14d (decision 534): only the pieces holding the selection are solved, within the bound too
    assert not full_large, f"with the bound out of reach the outline was diagnosed: {full_large}"
    assert bool(full_removed) == (how == "rotate, a link dropped"), full_removed
    gated, removed, large = run(BOUND)
    # a failed round that must name its links diagnoses only the piece it failed in, never the outline beside it
    # (session PP40's review round 5, blocker 1: the whole copy was diagnosed again, the FAIL's own cost)
    assert not large, f"the outline was diagnosed: {large}"
    assert removed == full_removed and gated == pytest.approx(full, abs=1e-6)


def test_a_piece_past_the_bound_that_a_loader_turned_is_solved_and_written_as_its_full_form(monkeypatch):
    """S211 (8)'s open survivor at ``planegcs_backend.py:1354`` (now :1360): two arcs held Symmetric about a line, the
    second drawn with its end a whole turn off the first's sweep, so the loader puts its end angle a turn round before any
    solve (``_symmetric_arcs``). Its points meet every equation there, yet what the backend holds is not what the sketch
    holds, so the piece is not settled; past the bound the second arc is saved as the full form saves it, its end a turn
    round. (A piece left standing is written from its backend too, which holds the turned angle, so the survivor's
    mutant, the turn not marked, saves the same here: it is argued equivalent in S213, this test holds the save.)"""
    def sketch() -> Sketch:
        s = Sketch()
        axis = s.add_line((0.0, -20.0), (0.0, 20.0))
        s.add_constraint("fix", [axis.id])
        first = s.add_arc((10.0, 0.0), 5.0, 0.3, 2.0)
        start, end = math.pi - 2.0, math.pi - 0.3 - 2 * math.pi  # the mirror image's angles, its end a turn round
        other = s.add_arc((-10.0, 0.0), 5.0, start, end)
        s.add_constraint("symmetric", [first.id, other.id, axis.id])
        return s

    full = sketch()
    assert solve_sketch(full).ok
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", 1)
    past = sketch()
    report = solve_sketch(past)
    assert report.ok and report.uncounted, (report.status, report.uncounted)
    assert numbers(past) == pytest.approx(numbers(full), abs=1e-9), (past.entities["A2"].to_dict(), full.entities["A2"].to_dict())


def test_a_rotate_that_takes_a_segment_of_the_outline_with_it_never_diagnoses_the_outline(monkeypatch, diagnoses):
    """Session PP40's review round 6, blocker 1: a failed round past the bound diagnosed every piece holding a selected
    entity, at any size, so a Rotate of the chain's line A and one segment of the 40-segment outline, whose closing
    link must drop, diagnosed the outline piece though its equations were met once its free neighbours followed. A
    piece past the bound is diagnosed only when its own solve fails; the same links drop as with the bound out of reach."""
    from jjcad.core.sketch.move import MoveSpec, move_entities

    def run(limit: int):
        monkeypatch.setattr(solve_module, "COUNT_LIMIT", limit)
        s = Sketch()
        a = beside_the_outline(s, closing=True)
        assert solve_sketch(s).ok
        diagnoses.clear()
        result = move_entities(s, [a, "L1"], MoveSpec("rotate", angle=math.radians(30.0), pivot_ref=f"{a}.start"))
        return numbers(s), list(result.removed), [size for size in diagnoses if size >= 40]

    full, full_removed, full_large = run(10**15)
    assert full_large and full_removed, (full_large, full_removed)
    gated, removed, large = run(BOUND)
    assert not large, f"the outline was diagnosed: {large}"
    assert removed == full_removed and gated == pytest.approx(full, abs=1e-6)


def test_a_failed_piece_past_the_bound_is_named_as_the_gated_full_path_names_it(monkeypatch, diagnoses):
    """Decision 469 (a)'s "as the gated full path does": the chain joined to the outline is one piece past the bound;
    a Rotate whose closing link must drop fails in it, so that piece alone is diagnosed after its quick solve fails, as
    the full path diagnoses a failed piece, its round only, and the same link drops as with the bound out of reach."""
    from jjcad.core.sketch.move import MoveSpec, move_entities

    def run(limit: int):
        monkeypatch.setattr(solve_module, "COUNT_LIMIT", limit)
        s = Sketch()
        a = beside_the_outline(s, closing=True)
        s.add_constraint("coincident", ["L1.start", "L21.start"])  # the outline's first vertex on F's start: one piece
        assert solve_sketch(s).ok
        diagnoses.clear()
        result = move_entities(s, [a], MoveSpec("rotate", angle=math.radians(30.0), pivot_ref=f"{a}.start"))
        return numbers(s), list(result.removed), [size for size in diagnoses if size >= 40]

    full, full_removed, full_large = run(10**15)
    gated, removed, large = run(BOUND)
    assert full_removed and removed == full_removed, (removed, full_removed)
    assert 0 < len(large) < len(full_large), (large, full_large)  # the failed round's piece, not every round's
    assert gated == pytest.approx(full, abs=1e-6)


@pytest.mark.parametrize("how", ["rotate", "translate"])
def test_a_piece_past_the_bound_whose_quick_solve_stalls_takes_its_diagnosed_solve(monkeypatch, how):
    """Session PP40's review round 7, majors 1 and 2: the chain joined to the outline is one piece past the bound, and a
    stand-in makes every undiagnosed solve holding the moved line stall where it starts. As the gated full path takes a
    failed quick solve's diagnosed one, the piece takes its diagnosed solve's answer whatever the round (a Rotate's drop
    round, a translate Move's ``landed`` with nothing to drop): the Rotate drops nothing and the translate lands, not
    slid, each where it lands with the bound out of reach."""
    from jjcad.core.sketch.move import MoveSpec, move_entities
    from jjcad.solver.backend import SolveResult

    real = PlaneGCSBackend.solve

    def stalled(self, probe=True, diagnose=True, **kwargs):
        if not diagnose and moved in self._order:  # the stop point a stalled solve leaves: nothing moved, failed
            return SolveResult("failed", 0)
        return real(self, probe=probe, diagnose=diagnose, **kwargs)

    def run(limit: int):
        monkeypatch.setattr(solve_module, "COUNT_LIMIT", limit)
        s = Sketch()
        a = beside_the_outline(s)
        s.add_constraint("coincident", ["L1.start", "L21.start"])  # the outline's first vertex on F's start: one piece
        assert solve_sketch(s).ok
        spec = MoveSpec("rotate", angle=math.radians(30.0), pivot_ref=f"{a}.start") if how == "rotate" else MoveSpec("translate", dx=2.0)
        return a, s, spec

    moved, s, spec = run(10**15)
    full = move_entities(s, [moved], spec)
    full_numbers = numbers(s)
    _a, s, spec = run(BOUND)
    monkeypatch.setattr(PlaneGCSBackend, "solve", stalled)
    gated = move_entities(s, [moved], spec)
    assert (gated.removed, gated.slid) == (full.removed, full.slid) == ([], False), (gated.removed, gated.slid, full.slid)
    assert numbers(s) == pytest.approx(full_numbers, abs=1e-6)


def test_a_moved_piece_under_the_bound_is_solved_with_its_diagnosis_past_it_too(monkeypatch):
    """Session PP40's review round 6, major 2: past the bound the copy was solved undiagnosed and only the conflicts
    taken from each failed piece's diagnosed solve, so where the undiagnosed solve stopped short but the diagnosed one
    solves (it leaves out what it reads redundant at the start), links the full form keeps were dropped by the residuals
    of the stop point. A stand-in makes every undiagnosed solve holding the moved line fail where it starts: the Rotate
    beside the outline drops nothing, as with the bound out of reach, since that small piece is solved as below it."""
    from jjcad.core.sketch.move import MoveSpec, move_entities
    from jjcad.solver.backend import SolveResult

    real = PlaneGCSBackend.solve

    def stalled(self, probe=True, diagnose=True, **kwargs):
        if not diagnose and moved in self._order:  # the stop point a stalled solve leaves: nothing moved, failed
            return SolveResult("failed", 0)
        return real(self, probe=probe, diagnose=diagnose, **kwargs)

    s = Sketch()
    moved = beside_the_outline(s)
    assert solve_sketch(s).ok
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", BOUND)
    monkeypatch.setattr(PlaneGCSBackend, "solve", stalled)
    result = move_entities(s, [moved], MoveSpec("rotate", angle=math.radians(30.0), pivot_ref=f"{moved}.start"))
    assert result.removed == [], result.removed


def test_a_commit_taken_back_with_its_transaction_leaves_no_push_in_flight(session):
    """S212 (4)'s note: a commit inside a transaction that is then taken back never sees its history event, which is held
    back and dropped with the transaction, so the params it pushed stayed as this editor's own (``_pushing``) and a later
    history event landing on the same params would be read as its own commit, the last report carried over. Taken back,
    the working copy reverts and nothing is in flight."""
    editor = session.active_sketch
    result = session.batch("Two steps", [("sketch.line", {"points": [{"at": [0.0, 0.0]}, {"at": [10.0, 0.0]}]}),
                                         ("sketch.constraint.fix", {"refs": ["no such line"]})])
    assert not result.ok and not editor.sketch.entities, (result.error, list(editor.sketch.entities))
    assert editor._pushing is None, "a taken-back commit's params are still read as this editor's own push"


def test_a_settled_piece_past_the_bound_keeps_its_tangents_holding_as_its_full_form(monkeypatch):
    """Mr. Hamilton's check of session PP40, note 3: a piece past the bound left standing (``_standing``) dropped the
    backend's ``holding``, so a Tangent holding two touching points read as holding none and the editor's words on it
    went unsaid. Solved once in full, then its params read again past the bound: the same holding."""
    s = polygon(40)
    (x, y) = s.entities["L1"].end
    spline = make_spline(s, [(x, y), (x + 4.0, y + 6.0), (x + 2.0, y + 12.0)])
    s.add_constraint("tangent", ["L1", spline.id])
    full = solve_sketch(s)
    assert full.ok and full.holding, (full.status, full.holding)
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", BOUND)
    past = solve_sketch(Sketch.from_params(s.to_params()))
    assert past.ok and past.uncounted and past.holding == full.holding, (past.uncounted, past.holding, full.holding)


def test_a_counted_piece_past_the_bound_holding_a_met_sweep_keeps_its_count_at_an_edit_beside_it(session):
    """Mr. Hamilton's check of session PP40, row 1: S211 (8)'s argued equivalent at ``planegcs_backend.py:1044`` (now
    :1050) does not hold. A driving sweep its arc already meets moves nothing at the load; read as moved, a counted piece
    past the bound holding one was not settled, so an edit beside it sent it to the full path, uncounted again. Counted,
    then the other piece's dimension edited: the count stands."""
    editor = session.active_sketch
    names = two_pieces(editor.sketch)
    arc = next(e for e in editor.sketch.entities.values() if e.type == "arc")  # one of the outline's semicircles
    editor.sketch.add_dimension("sweep", [arc.id], arc.end_angle - arc.start_angle)
    editor.commit("Edit sketch")
    counted = count(session, "at once")
    assert not counted.uncounted and counted.piece_dof, counted
    assert session.execute("sketch.dimension.set", {"dimension": names["line"], "value": "12"}).ok
    report = editor.report
    assert (report.uncounted, report.dof, report.piece_dof) == (0, counted.dof, counted.piece_dof), report


# -- session PP43's ledger of the mutation run on ``31079a8`` (decision 469 (b)) ---------------------------------------


def test_count_freedoms_at_once_says_its_count_and_tells_the_window(session):
    """``editor.py:486`` and ``:487``: Count Freedoms at once takes the count as the editor's own: the editor's words
    (the status bar's) are the count's and the window is told the sketch changed, so its colours and label follow."""
    editor = session.active_sketch
    two_pieces(editor.sketch)
    editor.commit("Edit sketch")
    assert editor.report.uncounted == 40, editor.report.uncounted
    told: list[str] = []
    editor.subscribe(told.append)
    editor.message = "an earlier tool's words"
    report = editor.count_freedoms()
    assert report.counted and not report.uncounted and isinstance(editor.message, str) and editor.message == report.message, (editor.message, report.message)
    assert "sketch" in told, told


def test_a_move_beside_a_settled_piece_past_the_bound_leaves_that_piece_unsolved(monkeypatch):
    """``relocate.py:233``: a held solve past the bound leaves a piece that holds nothing of the selection and stands
    where its equations meet as it stands, unsolved (PlaneGCS's solve of a 2,000-segment free outline with nothing to
    move took 15.6 s); the chain holding the moved line is solved, the move made."""
    from jjcad.core.sketch.move import MoveSpec, move_entities

    monkeypatch.setattr(solve_module, "COUNT_LIMIT", BOUND)
    s = Sketch()
    a = beside_the_outline(s)
    assert solve_sketch(s).ok
    solved: list[int] = []
    real = PlaneGCSBackend.solve
    monkeypatch.setattr(PlaneGCSBackend, "solve", lambda self, *args, **kw: solved.append(len(self._order)) or real(self, *args, **kw))
    result = move_entities(s, [a], MoveSpec("translate", dx=2.0))
    assert not result.removed and not result.slid, (result.removed, result.slid)
    assert solved and 40 not in solved, f"the curves of each solve's backend: {solved}"


@pytest.mark.parametrize("held, limit", [("a line of the chain", BOUND), ("a segment of the outline", BOUND), ("a line of the chain", 10**15)])
def test_a_held_solve_colours_nothing_on_any_path(monkeypatch, held, limit):
    """``relocate.py:235``, ``:240`` and ``:267`` (the ``hamilton`` subagent's reading of session PP43, row 49): a Move's,
    a Rotate's or a Scale's held solve reads only the solve's status, conflicts and residuals, never the colours, so it
    runs no constrained probe: past the bound neither on a piece under it (each probe up to 50 ms of diagnoses, a piece
    and a round each, on the window's thread) nor on one past it, nor on the whole copy under the bound."""
    from jjcad.core.sketch.relocate import settle

    monkeypatch.setattr(solve_module, "COUNT_LIMIT", limit)
    s = Sketch()
    a = beside_the_outline(s)
    assert solve_sketch(s).ok
    moved = a if held == "a line of the chain" else "L1"
    line = s.entities[moved]
    line.start, line.end = (line.start[0] + 0.5, line.start[1]), (line.end[0] + 0.5, line.end[1])  # rewritten, as a Move rewrites it
    probes: list[int] = []
    real = PlaneGCSBackend._probe_constrained
    monkeypatch.setattr(PlaneGCSBackend, "_probe_constrained", lambda self, *args, **kw: probes.append(len(self._order)) or real(self, *args, **kw))
    result = settle(s, [moved])
    assert result.status == "ok", result
    assert probes == [], f"probes of backends of these curves: {probes}"


def test_a_moved_piece_past_the_bound_is_solved_with_no_probe(monkeypatch):
    """``solve.py:708`` (the ``hamilton`` subagent's reading of session PP43, row 73): a piece past the bound that a change
    moved off its solution is solved without a diagnosis and its colours wait for the person's count, so no probe runs
    and the report's probe time is nought (``SketchFeature.execute`` reads it: a solve with no probe time is read as a
    value-only one)."""
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", BOUND)
    s = Sketch()
    ids = outline(s, 40, fixed=False)
    line = s.entities[ids[0]]
    line.end = (line.end[0] + 0.3, line.end[1] + 0.2)  # off its joint: the piece is not settled
    report = solve_sketch(s)
    assert report.ok and report.uncounted == 40, (report.status, report.uncounted)
    assert report.probe_seconds == 0.0, report.probe_seconds


def test_a_held_solve_past_the_bound_that_fails_says_failed_as_below_it(monkeypatch):
    """``relocate.py:245``: a held solve that cannot keep a joint (a line moved off the end of a fixed line it is joined
    to) answers "failed", past the bound as below it, so its caller says the change cannot be made."""
    from jjcad.core.sketch.relocate import settle

    def run(limit: int) -> str:
        monkeypatch.setattr(solve_module, "COUNT_LIMIT", limit)
        s = Sketch()
        outline(s, 40, fixed=False)
        f = s.add_line((40.0, 0.0), (50.0, 0.0))
        s.add_constraint("fix", [f.id])
        a = s.add_line((50.0, 0.0), (60.0, 0.0))
        s.add_constraint("coincident", [f"{f.id}.end", f"{a.id}.start"])
        assert solve_sketch(s).ok
        moved = s.entities[a.id]
        moved.start, moved.end = (55.0, 5.0), (65.0, 5.0)  # rewritten off the joint, as a Move rewrites its selection
        return settle(s, [a.id], drop=False).status

    assert run(10**15) == "failed"
    assert run(BOUND) == "failed"


def test_a_rotate_past_the_bound_drops_the_level_constraint_it_breaks_though_a_piece_after_it_is_met(monkeypatch):
    """``relocate.py:243``: past the bound each piece's constraints are judged by their residuals too, every piece's
    unmet ones kept: a Rotate of a level line (its Horizontal unmet, the solve naming no conflict, since PlaneGCS skips an
    equation whose every parameter is held) drops that Horizontal as with the bound out of reach, though a free line after
    it, a piece of its own, is met."""
    from jjcad.core.sketch.move import MoveSpec, move_entities

    def run(limit: int):
        monkeypatch.setattr(solve_module, "COUNT_LIMIT", limit)
        s = Sketch()
        level = s.add_line((0.0, 100.0), (10.0, 100.0))
        horizontal = s.add_constraint("horizontal", [level.id])
        s.add_line((0.0, 120.0), (10.0, 125.0))  # a piece after it, free
        outline(s, 40, fixed=False)
        assert solve_sketch(s).ok
        result = move_entities(s, [level.id], MoveSpec("rotate", angle=math.radians(30.0), pivot_ref=f"{level.id}.start"))
        return numbers(s), list(result.removed), horizontal.id

    full, full_removed, horizontal = run(10**15)
    assert full_removed == [horizontal], full_removed
    gated, removed, _horizontal = run(BOUND)
    assert removed == full_removed and gated == pytest.approx(full, abs=1e-6), removed


def test_a_settled_collapsed_piece_past_the_bound_leaves_the_pieces_after_it_judged(monkeypatch):
    """``solve.py:720``: a piece past the bound left standing with a collapse is that piece's result, and the pieces
    after it are still solved and named as the full form names them: a line apart held to two lengths at once."""

    def sketch() -> Sketch:
        s = polygon(40, collapsed=5)
        line = s.add_line((100.0, 0.0), (110.0, 0.0))
        s.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 10.0)
        s.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 20.0)
        return s

    full = solve_sketch(sketch())
    assert full.status == "failed" and full.conflicting, (full.status, full.conflicting)
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", BOUND)
    gated = solve_sketch(sketch())
    assert (gated.status, gated.conflicting) == (full.status, full.conflicting), (gated.status, gated.conflicting)


def test_the_bars_sentence_comes_once_after_a_tools_words_and_takes_the_place_of_another():
    """``solve.py:141`` to ``:147`` (``joined``, session PP38's review, blocker 2): the status bar's one sentence after a
    tool's own words, a full stop between them; never twice; another short sentence an earlier report left in the words
    (a colouring cut short, a count's, a count deferred for another size) goes; alone, it is the whole message."""
    from jjcad.core.sketch.solve import COUNT_PARTIAL_WORDS, PARTIAL_WORDS, joined, uncounted_words

    assert joined("Line drawn", PARTIAL_WORDS) == f"Line drawn. {PARTIAL_WORDS}"
    assert joined("Line drawn.", PARTIAL_WORDS) == f"Line drawn. {PARTIAL_WORDS}"
    assert joined("", PARTIAL_WORDS) == PARTIAL_WORDS
    assert joined(f"Line drawn. {PARTIAL_WORDS}", PARTIAL_WORDS) == f"Line drawn. {PARTIAL_WORDS}"
    assert joined(f"Line drawn. {COUNT_PARTIAL_WORDS}", PARTIAL_WORDS) == f"Line drawn. {PARTIAL_WORDS}"
    assert joined(f"Line drawn. {uncounted_words(2000)}", uncounted_words(40)) == f"Line drawn. {uncounted_words(40)}"
