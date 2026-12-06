"""Item E14b (decisions 515, 516, 522 and 524): every structural edit through ``SketchEditor.commit`` beside a large
import costs no more than the pieces it touches, and the commit's safety net (decision 52) still proves the whole params
solve again.

The root-cause step (``tools/spikes/sketch_costs.py structural``, session PP44): beside an 8,000-segment fixed import the
add, a delete, Toggle Driving, a Fix and a drag's end each held the calling thread 8.3 to 15.7 s, every one of them
spent on the import: its piece loaded into a fresh backend in each of the five solves an edit makes (the edit's own,
the commit's, the commit's read-back, the regeneration's, the history event's) and its one profile face, 8,000 edges,
built and checked again at the regeneration (4.4 s). Here the import is a fixed, joined outline of ``IMPORT`` segments,
one piece and one profile, small enough to run in the suite; what is counted is what the edit does to it, not time."""

from __future__ import annotations

import math

import pytest

from jjcad.core.sketch import profiles as profiles_module
from jjcad.core.sketch import solve as solve_module
from tests.unit.sketch.test_pieces import outline

IMPORT = 400  # segments of the stand-in import (the spike's figures are beside 8,000)


@pytest.fixture
def make_session():
    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import Registry
    from jjcad.core.session import Session

    managers = []

    def make():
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


def beside_import(session, fixed: bool = True) -> dict:
    """The import (a joined outline, fixed unless ``fixed`` is False: one piece, one profile) and the touched piece's
    sketch beside it: a free line, a fixed level line with a driving dimension d1, a spare free line to delete;
    committed. A fixed import holds no unknown, so only a free one is past any bound."""
    editor = session.active_sketch
    s = editor.sketch
    ids = {"import": outline(s, IMPORT, fixed=fixed)}
    free = s.add_line((0.0, 0.0), (10.0, 3.0))
    held = s.add_line((20.0, 0.0), (30.0, 0.0))
    s.add_constraint("fix", [f"{held.id}.start"])
    s.add_constraint("horizontal", [held.id])
    s.add_dimension("distance", [f"{held.id}.start", f"{held.id}.end"], 10.0, dimension_id="d1")
    spare = s.add_line((40.0, 0.0), (50.0, 5.0))
    assert editor.commit("Edit sketch").ok
    ids.update(free=free.id, held=held.id, spare=spare.id)
    return ids


def _look_and_run(session, command: str, params: dict):
    """The window's way for a command it looks before (decision 481): the look, then the command; past the bound with
    the worker's answer to the look's trial (made here, as the worker makes it)."""
    from jjcad.core.execute import ExecuteContext, with_defaults
    from jjcad.core.schema import empty
    from jjcad.core.sketch.judgement import judge

    editor = session.active_sketch
    spec = session.registry.command(command)
    values = with_defaults(dict(params), spec.params if spec.params is not None else empty())
    trial = editor.probe(lambda: spec.execute(ExecuteContext(session, "user", False), values))
    if trial is None:
        return session.execute(command, params)
    editor.judged = (trial.params, judge(trial.params))
    try:
        return session.execute(command, params)
    finally:
        editor.judged = None


def _add(session, ids):
    result = _look_and_run(session, "sketch.constraint.horizontal_vertical", {"refs": [ids["free"]]})
    return result.ok and any(c.type == "horizontal" and c.refs == [ids["free"]] for c in session.active_sketch.sketch.constraints.values())


def _delete(session, ids):
    return session.execute("edit.delete", {"items": [ids["spare"]]}).ok and ids["spare"] not in session.active_sketch.sketch.entities


def _toggle(session, ids):
    return _look_and_run(session, "sketch.toggle_driven", {"dimension": "d1"}).ok and session.active_sketch.sketch.dimensions["d1"].driven


def _fix(session, ids):
    end = f"{ids['free']}.end"
    return _look_and_run(session, "sketch.constraint.fix", {"refs": [end]}).ok and any(
        c.type == "fix" and c.refs == [end] for c in session.active_sketch.sketch.constraints.values()
    )


def _drag_start(session, ids):
    editor = session.active_sketch
    editor.begin_drag(f"{ids['free']}.end", (10.0, 3.0))
    editor.drag_to((12.0, 5.0))


def _drag_end(session, ids):
    editor = session.active_sketch
    report = editor.end_drag()
    return report is not None and report.ok and editor.feature.params != {} and editor.sketch.point(f"{ids['free']}.end") == pytest.approx((12.0, 5.0))


# (name, what runs before the count starts, the edit counted): the drag's moves come before its end, which is the commit
EDITS = [
    ("the add", None, _add),
    ("a delete", None, _delete),
    ("Toggle Driving", None, _toggle),
    ("a Fix", None, _fix),
    ("a drag's end", _drag_start, _drag_end),
]


# below the bound each edit beside a fixed import; past it (every piece too large to count) beside a free one, but for the
# drag, whose moves solve a backend of the whole sketch and write the free import's every point (S230 (5) (b))
CASES = [(*edit, None) for edit in EDITS] + [(*edit, 1) for edit in EDITS if edit[1] is None]


@pytest.mark.parametrize(("name", "before", "edit", "bound"), CASES, ids=[f"{c[0]}, {'past' if c[3] else 'below'} the bound" for c in CASES])
def test_a_structural_edit_beside_an_import_loads_only_the_pieces_it_touches(make_session, monkeypatch, name, before, edit, bound):
    """The import's piece is never loaded into a backend and its profile face is never built again: each of the
    edit's solves carries the import's last proven solve, and the regeneration keeps its face. Fails first today:
    the import's piece is loaded in each solve and its face built again. Past the bound (every piece too large to count
    at each change, the import left standing uncounted) the same."""
    if bound is not None:
        monkeypatch.setattr(solve_module, "COUNT_LIMIT", bound)
    session = make_session()
    ids = beside_import(session, fixed=bound is None)  # past the bound a free import, left standing uncounted
    if bound is not None:
        assert session.active_sketch.report.uncounted >= IMPORT, session.active_sketch.report.uncounted
    if before is not None:
        before(session, ids)
    imported = set(ids["import"])
    loaded: list[int] = []  # the import's entities in each load that held any
    real_load = solve_module._load

    def load(backend, sketch, entities, constraints, dimensions):
        entities = list(entities)
        mine = imported.intersection(entities)
        if mine:
            loaded.append(len(mine))
        return real_load(backend, sketch, entities, constraints, dimensions)

    faces: list[int] = []
    real_face = profiles_module.BRepBuilderAPI_MakeFace

    def make_face(*args):
        faces.append(1)
        return real_face(*args)

    built: list[str] = []
    real_build = profiles_module._PieceEdges._build

    def build(self, sub_edge):
        if sub_edge.entity_id in imported:
            built.append(sub_edge.entity_id)
        return real_build(self, sub_edge)

    monkeypatch.setattr(solve_module, "_load", load)
    monkeypatch.setattr(profiles_module, "BRepBuilderAPI_MakeFace", make_face)
    monkeypatch.setattr(profiles_module._PieceEdges, "_build", build)
    assert edit(session, ids), f"{name} was not done"
    assert not loaded, f"{name} loaded the import's piece {len(loaded)} times ({loaded[0]} of its {IMPORT} curves the first)"
    assert not faces and not built, f"{name} built the import's profile face again ({len(faces)} faces, {len(built)} of its edges)"
    # the regenerated sketch still holds the import's one profile
    result = session.document.sketches[session.active_sketch.name]
    assert len(result.profiles) == 1 and set(result.regions[0].entity_ids) == imported


def test_a_change_that_breaks_an_untouched_piece_is_still_refused_by_the_commit(make_session):
    """Decision 52's safety net, kept by decision 516: a piece is carried without a solve only while its params are the
    ones its last proven solve left. One of the import's fixed lines moved off its neighbour's joint in the working
    copy (a fault of any tool that wrote there), with a new constraint on the touched piece beside it: the commit
    refuses the whole edit, the design as it was. Seen failing with the carry made for every piece whatever its params."""
    session = make_session()
    ids = beside_import(session)
    editor = session.active_sketch
    kept = editor.feature.params
    line = editor.sketch.entities[ids["import"][0]]
    line.end = (line.end[0] + 3.0, line.end[1] + 3.0)
    editor.sketch.add_constraint("horizontal", [ids["free"]])
    report = editor.commit("Add Horizontal")
    assert report.status == "failed", report
    assert editor.feature.params == kept
    assert editor.sketch.entities[ids["import"][0]].to_dict() == next(e for e in kept["entities"] if e["id"] == ids["import"][0])


def test_the_names_search_budget_is_defined_once():
    """Decision 524 (d): ``NAMING_BUDGET_S`` is defined in ``judgement.py`` and the editor names that copy (it was
    defined twice, the judgement's never read: two numbers to keep equal by hand). Fails first today on the editor's own
    number."""
    import inspect
    import re as re_module

    from jjcad.core.sketch import editor as editor_module
    from jjcad.core.sketch import judgement

    numbers = re_module.findall(r"^\s*NAMING_BUDGET_S\s*=\s*[\d.]+", inspect.getsource(editor_module), re_module.MULTILINE)
    assert not numbers, f"the editor defines its own budget: {numbers}"
    assert editor_module.SketchEditor.NAMING_BUDGET_S == judgement.NAMING_BUDGET_S


@pytest.mark.timing
def test_the_carried_report_is_the_one_a_whole_solve_makes(make_session):
    """The report after an edit that carried the import is, field by field, the one a solve of the same params from
    nothing makes: its freedoms, redundancy, colours and Tangent points."""
    session = make_session()
    ids = beside_import(session)
    assert _add(session, ids)
    editor = session.active_sketch
    fresh = solve_module.solve_sketch(type(editor.sketch).from_params(editor.feature.params), write=False)
    report = editor.report
    for field in ("status", "dof", "redundant", "partially_redundant", "conflicting", "degenerate", "constrained", "probe_complete", "holding", "uncounted"):
        assert getattr(report, field) == getattr(fresh, field), field


# -- the mutation step's survivors on E14b's lines, killed (S231) ------------------------------------------------------


def test_proven_pieces_keep_the_latest_and_drop_the_oldest_unread():
    """The proofs a sketch keeps are capped (``ProvenPieces.LIMIT``): past it the oldest unread goes, never the one just
    proven (the next solve of an unchanged import needs it), and a proof read is kept as the latest."""
    from jjcad.core.sketch.solve import ProvenPieces, _Proof

    proof = _Proof(0, (), (), {}, True, {}, False)
    kept = ProvenPieces()
    for i in range(ProvenPieces.LIMIT + 1):
        kept.put(i.to_bytes(2, "big"), proof)
        if i == 1:
            assert kept.get((0).to_bytes(2, "big")) is proof  # the first read again: kept as the latest
    kept.trim()  # a solve trims once it has read and proven its pieces
    assert len(kept) == ProvenPieces.LIMIT
    assert kept.get((0).to_bytes(2, "big")) is proof
    assert kept.get((1).to_bytes(2, "big")) is None  # the oldest unread, dropped
    assert kept.get(ProvenPieces.LIMIT.to_bytes(2, "big")) is proof  # the one just proven
    for i in range(1000, 1010):  # a solve of more pieces than the cap keeps every one it read or proved
        kept.put(i.to_bytes(2, "big"), proof)
    kept.trim(ProvenPieces.LIMIT + 10)
    assert len(kept) == ProvenPieces.LIMIT + 10


@pytest.mark.timing
def test_a_piece_found_standing_by_a_value_edit_is_carried_without_its_colours_then_coloured_afresh():
    """The value-only path proves a piece it finds standing where it was moved (a Move since), without its colours: a
    later solve that asks no colours carries it unloaded, one that asks them loads it and colours it as a whole solve
    does (a fixed line, fully determined)."""
    from jjcad.core.sketch import Sketch
    from jjcad.core.sketch.solve import ProvenPieces, solve_sketch

    s = Sketch()
    held = s.add_line((0.0, 0.0), (10.0, 0.0))
    s.add_constraint("fix", [held.id])
    other = s.add_line((20.0, 0.0), (30.0, 5.0))
    s.add_dimension("distance", [f"{other.id}.start", f"{other.id}.end"], math.dist((20.0, 0.0), (30.0, 5.0)), dimension_id="d1")
    proven = ProvenPieces()
    first = solve_sketch(s, proven=proven)
    line = s.entities[held.id]
    line.start, line.end = (0.0, 5.0), (10.0, 5.0)  # moved where it still stands
    s.dimensions["d1"].value += 2.0
    assert solve_sketch(s, previous=first, proven=proven).ok
    loads: list[int] = []
    real = solve_module._load

    def load(backend, sketch, entities, constraints, dimensions):
        entities = list(entities)
        loads.extend(1 for e in entities if e == held.id)
        return real(backend, sketch, entities, constraints, dimensions)

    solve_module._load = load
    try:
        assert solve_sketch(Sketch.from_params(s.to_params()), write=False, probe=False, proven=proven).ok
        assert not loads, "the piece the value edit found standing was loaded again"
        carried = solve_sketch(s, proven=proven)
    finally:
        solve_module._load = real
    fresh = solve_sketch(Sketch.from_params(s.to_params()))
    assert carried.constrained == fresh.constrained and carried.constrained[held.id], (carried.constrained, fresh.constrained)


def _first_solve_fails(monkeypatch):
    """The editor's next solve fails with nothing named (PlaneGCS not converging); every one after it is the real one."""
    import jjcad.core.sketch.editor as editor_module
    from jjcad.core.sketch.solve import SolveReport

    real, calls = editor_module.solve_sketch, []

    def first_fails(sketch, *args, **kwargs):
        calls.append(1)
        return SolveReport("failed", 0) if len(calls) == 1 else real(sketch, *args, **kwargs)

    monkeypatch.setattr(editor_module, "solve_sketch", first_fails)


# the editor's own calls: a command's refusal is also taken back by its transaction, whose history event reads the report
# again, so only the editor's call shows the report the refusal itself left
REFUSED = [
    ("a Fix", lambda s, ed: ed.fix_items(["L1.end"]), True),
    ("a Fix on several", lambda s, ed: ed.fix_items(["L1.end", "L2.start"]), True),
    ("a dimension", lambda s, ed: ed.add_dimension("distance", ["L1.start", "L1.end"]), True),
    ("a dimension made driven, Cancel", lambda s, ed: ed.add_dimension("distance", ["L3.start", "L3.end"], confirm_driven=lambda: False), False),
    ("Toggle Driving", lambda s, ed: ed.toggle_driven("d1"), True),
]


@pytest.mark.parametrize(("name", "refuse", "failing"), REFUSED, ids=[r[0] for r in REFUSED])
def test_a_refused_edit_leaves_the_editors_report_the_sketchs_as_it_was(make_session, monkeypatch, name, refuse, failing):
    """Each refusal puts the working copy back and solves it for the editor's report, which the status bar's label
    reads: a report of the sketch as it was, never none."""
    session = make_session()
    editor = session.active_sketch
    s = editor.sketch
    s.add_line((0.0, 0.0), (10.0, 3.0))  # L1, free
    s.add_line((20.0, 0.0), (30.0, 4.0))  # L2, free, with a driven dimension d1
    s.add_dimension("distance", ["L2.start", "L2.end"], math.dist((20.0, 0.0), (30.0, 4.0)), driven=True, dimension_id="d1")
    s.add_line((40.0, 0.0), (50.0, 0.0))  # L3, fixed: its length already set
    s.add_constraint("fix", ["L3"])
    assert editor.commit("Edit sketch").ok
    kept = editor.sketch.to_params()
    expected = solve_module.solve_sketch(type(editor.sketch).from_params(kept), write=False)
    if failing:
        _first_solve_fails(monkeypatch)
    refuse(session, editor)
    assert editor.sketch.to_params() == kept, f"{name} changed the sketch"
    assert editor.report is not None and (editor.report.status, editor.report.dof) == (expected.status, expected.dof), editor.report
    assert editor.label().startswith(editor.name)


def test_an_edit_beside_an_import_and_a_hundred_other_pieces_loads_none_of_them(make_session, monkeypatch):
    """The review's major 2 (S232): a DXF plate or a leather pattern arrives with every entity fixed and only meeting
    ends joined, so each hole is a piece of its own; beside 100 of them an edit still loads none of the pieces it does not
    touch. Fails first today: the cap of 64 proofs dropped, at the end of each solve, the first pieces it had read, so
    every other solve of an edit loaded the import again."""
    session = make_session()
    ids = beside_import(session)
    editor = session.active_sketch
    s = editor.sketch
    others = []
    for i in range(100):
        line = s.add_line((100.0 + 3.0 * i, 50.0), (101.0 + 3.0 * i, 50.0))
        s.add_constraint("fix", [line.id])
        others.append(line.id)
    assert editor.commit("Edit sketch").ok
    untouched = set(ids["import"]) | set(others)
    loaded: list[int] = []
    real_load = solve_module._load

    def load(backend, sketch, entities, constraints, dimensions):
        entities = list(entities)
        mine = untouched.intersection(entities)
        if mine:
            loaded.append(len(mine))
        return real_load(backend, sketch, entities, constraints, dimensions)

    monkeypatch.setattr(solve_module, "_load", load)
    assert _add(session, ids)
    assert not loaded, f"the add loaded {len(loaded)} untouched pieces ({sum(loaded)} curves)"
