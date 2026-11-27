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
    assert session.execute("sketch.dimension.set", {"dimension": names["line"], "value": "12"}).ok
    assert short_words(editor.report) == (COUNT_PARTIAL_WORDS, False), "an edit beside the count brought the offer back"
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", 10**15)
    monkeypatch.setattr(solve_module, "DEFAULT_PROBE_BUDGET_S", 0.0)
    cut = solve_sketch(Sketch.from_params(editor.sketch.to_params()))
    assert not cut.counted and not cut.probe_complete and short_words(cut) == (PARTIAL_WORDS, True)
    monkeypatch.setattr(solve_module, "DEFAULT_PROBE_BUDGET_S", 60.0)
    assert short_words(solve_sketch(Sketch.from_params(editor.sketch.to_params()))) is None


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


def test_a_settled_piece_past_the_bound_with_a_collapsed_line_reads_degenerate_as_its_full_form(monkeypatch):
    """Mr. Hamilton's row 3, the deferred branch: a piece past the bound that stands where its equations are met was
    taken "ok" with no solve, so the collapse check the solve makes was never made; the full form reads it degenerate."""
    params = polygon(40, collapsed=5).to_params()
    full = solve_sketch(Sketch.from_params(params))
    assert full.status == "degenerate" and full.degenerate == ["L6"], collapse(full)
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", BOUND)
    assert collapse(solve_sketch(Sketch.from_params(params))) == collapse(full)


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
