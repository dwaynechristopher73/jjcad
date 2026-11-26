"""Phase 2.5 item E27 (decision 401): a refused constraint leaves the sketch as it was.

(a) S193 (n2): when ``add_constraint`` raised the solver's error for a new Tangent between curves that share no end, the
working copy still held the new constraint, and ``sketch.constraints.apply`` then refused every later proposal of its
batch with that one's sentence. Every path by which ``add_constraint`` refuses now leaves the working copy equal to the
one before it, entity for entity and constraint for constraint, its id counters too; a fault raised on the way puts it
back the same way before it is raised.

(b) S193 (n3): that refusal said the solver's sentence with its id in it ('K2: a line and a spline can be made tangent
only where they meet; ...'); it reads in plain words, names the two curves as the user sees them and offers the fix
that joins their nearest ends (E6b's form: a code, a sentence, a fix).

(c) The sentences PP34 put to the planner chat, made exact: Delete Coincident's where a touching Tangent holds the ends
(S189 (5); one held at another joint is not named, S191 (n1)); the refusal of an edit that would part them (S191,
S192); an arc whose ends meet is closed into a full circle, not collapsed to nothing (S190 (2)).

The built-in Tangent tool takes lines, circles and arcs alone, which always have a tangent form, so a Tangent that
shares no end reaches ``add_constraint`` from an add-on's constraint (API 1.7) or a direct call: the batch's test
registers an add-on's Tangent that takes a spline too."""

from __future__ import annotations

import math
from dataclasses import replace

import pytest

from jjcad.api import PluginContext
from jjcad.core import errors
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import Registry
from jjcad.core.session import Session
from jjcad.core.sketch import Sketch
from jjcad.core.sketch.constraints import spec_by_type
from jjcad.core.sketch.curve_types import make_spline
from jjcad.core.sketch.model import SketchError
from jjcad.core.sketch.solve import SolveReport, solve_sketch
from jjcad.plugins.sketch.constraint_ops import _refused, constraint_operation
from jjcad.solver.backend import SolverError
from tests.unit.sketch.test_constraints import make
from tests.unit.sketch.test_solved_when_solvable import spline_and

KINDS = ("line", "circle", "arc", "spline")
ANY_TANGENT = replace(spec_by_type("tangent"), steps=(KINDS, KINDS))  # an add-on's Tangent that takes a spline too
NO_SHARED_END = (
    "Tangent cannot be added: this line and this spline can be tangent only where an end of one is joined to the other, "
    "and none is. Join their nearest ends with Coincident first."
)


@pytest.fixture(scope="module")
def registry():
    registry = Registry()
    manager = PluginManager(registry)
    manager.discover_builtin()
    context = PluginContext(registry, "smooth")
    context.register_command(
        "smooth.tangent", "Tangent (any curve)", lambda session: None, "Sketch", kind="ui", permission="edit", execute=constraint_operation("smooth_tangent")
    )
    context.register_sketch_constraint("smooth_tangent", ANY_TANGENT, "smooth.tangent")
    yield registry
    manager.unload_all()


def made(session, command: str, points: list) -> str:
    result = session.execute(command, {"points": [{"at": list(p)} for p in points]})
    assert result.ok, result.error
    return result.value["added"][0]


# -- (a) the batch: the SPEC's test --------------------------------------------------------------------------------
def test_a_batch_whose_second_proposal_the_solver_refuses_takes_the_first_and_the_third(registry):
    session = Session(registry)
    assert session.execute("sketch.create", {"plane": "XY"}).ok
    a, b = made(session, "sketch.line", [(0, 0), (40, 3)]), made(session, "sketch.line", [(0, 20), (40, 26)])
    spline = made(session, "sketch.spline", [(80, 0), (90, 10), (100, 0)])
    proposals = [
        {"type": "horizontal_vertical", "refs": [a]},
        {"type": "smooth_tangent", "refs": [b, spline]},  # the two share no end: the solver refuses it
        {"type": "parallel", "refs": [a, b]},
    ]
    editor = session.active_sketch
    result = session.execute("sketch.constraints.apply", {"constraints": proposals})
    assert result.ok, result.error
    taken, refused = result.value["taken"], result.value["refused"]
    assert [t["index"] for t in taken] == [0, 2], f"the third was refused with {[r['error']['message'] for r in refused]}"
    assert [r["index"] for r in refused] == [1]
    error = refused[0]["error"]
    assert error["code"] == "sketch.constraint.conflict" and error["message"] == NO_SHARED_END, error  # the line picked is "this line"
    kinds = sorted((c.type, tuple(c.refs)) for c in editor.sketch.constraints.values())
    assert kinds == [("horizontal", (a,)), ("parallel", (a, b))], f"the working copy holds a trace of the refused Tangent: {kinds}"
    assert editor.sketch.to_params() == editor.feature.params, "the working copy and the design differ after the batch"
    # its fix, run as the command it names (what an add-on is given), joins the ends, and the Tangent is then taken
    (fix,) = [errors.Fix.from_dict(f) for f in error["fixes"]]
    assert session.execute(fix.command, fix.params).ok
    again = session.execute("sketch.constraints.apply", {"constraints": [proposals[1]]})
    assert again.ok and [t["index"] for t in again.value["taken"]] == [0], again.value


# -- (a) every refusing path of add_constraint -----------------------------------------------------------------------
def lines_and_a_spline() -> Sketch:
    sketch = Sketch()
    sketch.add_line((0.0, 0.0), (40.0, 3.0))  # L1
    sketch.add_line((0.0, 20.0), (40.0, 26.0))  # L2
    make_spline(sketch, [(80.0, 0.0), (90.0, 10.0), (100.0, 0.0)])  # S1, apart from both
    return sketch


def an_arc_joined_to_a_line() -> Sketch:
    """L1, then an arc of 350 degrees whose start is joined to L1's start: a Coincident of the arc's end and the joint
    (the joint second, so L1's start is the point moved) brings the arc's two ends together the short way round, and
    the solution closes it. With the joint picked first, Coincident moves the arc's end onto it, the sweep goes to
    nothing and the arc does collapse."""
    sketch = Sketch()
    sketch.add_line((5.0, 0.0), (20.0, 0.0))  # L1
    sketch.add_arc((0.0, 0.0), 5.0, 0.0, math.radians(350.0))  # A1, its start on L1's start
    sketch.add_constraint("coincident", ["L1.start", "A1.start"], badge=False)
    return sketch


def failing_solve(monkeypatch, call: int, error: Exception, read_back: bool = False) -> None:
    """The editor's solve raising ``error`` at its ``call``-th call (from 1), or at every read-back (``write=False``)."""
    from jjcad.core.sketch import editor as editor_module

    real, calls = editor_module.solve_sketch, []

    def solve(sketch, *args, **kwargs):
        calls.append(1)
        if (read_back and kwargs.get("write") is False) or (not read_back and len(calls) == call):
            if isinstance(error, SolveReport):  # a solve that fails, which the commit does not say itself
                return error
            raise error
        return real(sketch, *args, **kwargs)

    monkeypatch.setattr(editor_module, "solve_sketch", solve)


def _moves_then_fails(sketch: Sketch, refs: list[str]) -> None:
    sketch.set_point("L1.end", 30.0, 30.0)
    raise SketchError("the prepare gave up after moving L1's end")


def _moves(sketch: Sketch, refs: list[str]) -> None:
    sketch.set_point("L1.end", 30.0, 30.0)


PARALLEL = spec_by_type("parallel")
PATHS = {
    # name: (the sketch, the spec, the refs, what to break, the answer: False or the exception raised)
    "a conflict": (lambda: lines_and_a_spline(), spec_by_type("perpendicular"), ["L1", "L2"], "parallel first", False),
    "a closed arc": (an_arc_joined_to_a_line, spec_by_type("coincident"), ["A1.end", "L1.start"], None, False),
    "already satisfied": (lambda: lines_and_a_spline(), spec_by_type("horizontal_vertical"), ["L1"], "horizontal first", False),
    "a touching Tangent's ends parted": (None, spec_by_type("equal"), ["L2", "L1"], "touching", False),
    "curves that share no end": (lambda: lines_and_a_spline(), ANY_TANGENT, ["L2", "S1"], None, False),
    "a solver fault": (lambda: lines_and_a_spline(), PARALLEL, ["L1", "L2"], ("solve", 1, SolverError("Point L1.start was added twice")), SolverError),
    "another fault": (lambda: lines_and_a_spline(), PARALLEL, ["L1", "L2"], ("solve", 1, RuntimeError("a fault of its own")), RuntimeError),
    "a prepare that fails": (lambda: lines_and_a_spline(), replace(PARALLEL, prepare=_moves_then_fails), ["L1", "L2"], None, SketchError),
    "references the model refuses": (lambda: lines_and_a_spline(), replace(PARALLEL, prepare=_moves), ["L1", "L99"], None, SketchError),
    "the commit refuses": (lambda: lines_and_a_spline(), PARALLEL, ["L1", "L2"], ("read_back", 0, SolverError("K9: unreadable")), False),
    "the commit raises": (lambda: lines_and_a_spline(), PARALLEL, ["L1", "L2"], ("solve", 2, SolverError("Point L2.end was added twice")), SolverError),
    "Fix: a solver fault": (lambda: lines_and_a_spline(), spec_by_type("fix"), ["L1"], ("solve", 1, SolverError("Entity L1 was added twice")), SolverError),
    "Fix: the commit refuses": (lambda: lines_and_a_spline(), spec_by_type("fix"), ["L1"], ("read_back", 0, SolverError("K9: unreadable")), False),
    "UnFix: the commit refuses": (lambda: lines_and_a_spline(), spec_by_type("fix"), ["L1"], "fixed first", False),
    "UnFix: the commit's solve fails": (lambda: lines_and_a_spline(), spec_by_type("fix"), ["L1"], ("fixed first", 1, SolveReport("failed", 3, message="The sketch cannot be solved from its current position.")), False),
}  # fmt: skip


@pytest.mark.parametrize("path", list(PATHS))
def test_each_refusing_path_of_add_constraint_leaves_the_working_copy_whole(sketch_registry, monkeypatch, path):
    build, spec, refs, broken, answer = PATHS[path]
    if broken == "touching":  # E22's case: Equal moves its second pick's end, which a Tangent holds touching a spline's
        sketch, end, _far = spline_and("line")
        sketch.add_line((0.0, 20.0), (4.0, 20.0))  # L2
        editor, _session = make(sketch)
        editor.delete_coincident(end)
    else:
        sketch = build()
        first = broken[0] if isinstance(broken, tuple) else broken
        if first in ("parallel first", "horizontal first", "fixed first"):
            sketch.add_constraint(
                {"parallel first": "parallel", "horizontal first": "horizontal", "fixed first": "fix"}[first],
                ["L1", "L2"][: 1 if first != "parallel first" else 2],
            )
        editor, _session = make(sketch)
    if broken == "fixed first":
        failing_solve(monkeypatch, 0, SolverError("K9: unreadable"), read_back=True)
    elif isinstance(broken, tuple):
        failing_solve(monkeypatch, broken[1], broken[2], read_back=broken[0] == "read_back")
    editor.message = "Words shown before"
    whole, kept, report = editor.sketch.to_params(), editor.feature.params, editor.report
    heard: list[str] = []
    editor.subscribe(heard.append)
    if answer is False:
        assert editor.add_constraint(spec, refs) is False, f"{path}: the refusal answered True"
        assert editor.message and "message" in heard, f"{path}: refused with no words said: {editor.message!r}, the listeners heard {heard}"
    else:
        with pytest.raises(answer):
            editor.add_constraint(spec, refs)
        assert "sketch" in heard, f"{path}: the working copy put back was not drawn again: the listeners heard {heard}"
        assert editor.message == "Words shown before", f"{path}: a fault took the sketch's words: {editor.message!r}"
    assert editor.feature.params is kept or editor.feature.params == kept, f"{path}: the design changed"
    assert editor.sketch.to_params() == whole, (
        f"{path}: the working copy is not as it was: {sorted(editor.sketch.constraints)} against {[c['id'] for c in whole['constraints']]}"
    )
    assert editor.report.status == report.status and editor.report.dof == report.dof, f"{path}: the report is not the sketch's as it was"


# -- (b) the refusal of curves that share no end, in plain words with its fix ----------------------------------------
def test_a_tangent_between_curves_that_share_no_end_is_refused_in_plain_words_with_the_fix_that_joins_them(sketch_registry):
    sketch = Sketch()
    sketch.add_line((0.0, 0.0), (10.0, 0.0))
    make_spline(sketch, [(30.0, 0.0), (35.0, 3.0), (40.0, 0.0)])
    editor, session = make(sketch)
    heard: list[str] = []
    editor.subscribe(heard.append)
    assert editor.add_constraint(ANY_TANGENT, ["L1", "S1"]) is False
    assert editor.message == NO_SHARED_END, editor.message
    assert "K1" not in editor.message and "sketch" in heard and "message" in heard, heard
    assert errors.code_of(editor.message) == "sketch.constraint.conflict" and editor.message.error_ids == ("L1", "S1")
    (fix,) = errors.fixes_of(editor.message)
    assert (fix.command, fix.params) == ("sketch.constraint.coincident", {"refs": ["L1.end", "S1.p0"]}), fix  # the nearest ends, 20 mm apart
    typed = _refused(editor, "Tangent")  # the typed operation's error keeps the code, the curves and the fix
    assert errors.code_of(typed) == "sketch.constraint.conflict" and typed.error_ids == ("L1", "S1") and typed.error_fixes == (fix,)
    # the fix does what the sentence says: with the ends joined the Tangent is taken
    assert editor.add_constraint(spec_by_type("coincident"), fix.params["refs"]) is True, editor.message
    assert editor.add_constraint(ANY_TANGENT, ["L1", "S1"]) is True, editor.message


WITH_ELLIPSE = replace(ANY_TANGENT, steps=((*KINDS, "ellipse"), (*KINDS, "ellipse")))


def test_a_tangent_to_a_circle_says_to_put_an_end_on_it_and_its_fix_does(sketch_registry):
    # the solver takes a Tangent where an end of one curve is put on the other (the review's blocker: the refusal said
    # the circle "has no end" and offered nothing)
    sketch = Sketch()
    sketch.add_circle((0.0, 0.0), 5.0)
    make_spline(sketch, [(30.0, 0.0), (35.0, 3.0), (40.0, 0.0)])
    editor, _session = make(sketch)
    assert editor.add_constraint(ANY_TANGENT, ["C1", "S1"]) is False
    assert editor.message == (
        "Tangent cannot be added: this circle and this spline can be tangent only where an end of one is joined to the other, and none is. "
        "Put an end of this spline on this circle first."
    ), editor.message
    (fix,) = errors.fixes_of(editor.message)
    assert (fix.command, fix.params) == ("sketch.constraint.coincident", {"refs": ["S1.p0", "C1"]}), fix  # the end nearer the circle
    coincident = spec_by_type("coincident")
    assert editor.add_constraint(coincident, coincident.refs_for(editor.sketch, fix.params["refs"])) is True, editor.message
    assert editor.add_constraint(ANY_TANGENT, ["C1", "S1"]) is True, editor.message
    inside = Sketch()
    inside.add_circle((0.0, 0.0), 10.0)
    make_spline(inside, [(1.0, 0.0), (6.0, 3.0), (11.0, 0.0)])  # its start beside the centre, its end 1 mm outside the circle
    editor, _session = make(inside)
    assert editor.add_constraint(ANY_TANGENT, ["C1", "S1"]) is False
    assert [fix.params["refs"] for fix in errors.fixes_of(editor.message)] == [["S1.p2", "C1"]], "the end nearer the circle, not its centre"


def test_an_ellipse_a_closed_spline_and_two_curves_with_no_end_are_said_as_they_are(sketch_registry):
    sketch = Sketch()
    sketch.add_circle((0.0, 0.0), 5.0)  # C1
    make_spline(sketch, [(30.0, 0.0), (35.0, 3.0), (40.0, 0.0)])  # S1
    sketch.add_ellipse((60.0, 0.0), 8.0, 4.0, 0.0)  # E1
    make_spline(sketch, [(0.0, 40.0), (10.0, 50.0), (20.0, 40.0), (10.0, 30.0)], closed=True)  # S2, closed
    editor, _session = make(sketch)
    assert editor.add_constraint(WITH_ELLIPSE, ["E1", "S1"]) is False  # the Coincident tool puts no point on an ellipse: no fix
    assert editor.message == (
        "Tangent cannot be added: this ellipse and this spline can be tangent only where an end of one is joined to the other, and none is. "
        "Put an end of this spline on this ellipse first."
    ), editor.message
    assert errors.fixes_of(editor.message) == ()
    assert editor.add_constraint(WITH_ELLIPSE, ["C1", "E1"]) is False
    assert editor.message == "Tangent cannot be added: this circle and this ellipse can be tangent only where an end of one is joined to the other, and neither has an end."
    assert editor.add_constraint(ANY_TANGENT, ["C1", "S2"]) is False  # a closed spline's fit point gives no direction (P94)
    assert editor.message == "Tangent cannot be added: this spline is closed, so it has no end where Tangent can hold it.", editor.message
    assert errors.fixes_of(editor.message) == () and editor.message.error_ids == ("C1", "S2")
    make_spline(editor.sketch, [(50.0, 40.0), (60.0, 50.0), (70.0, 40.0), (60.0, 30.0)], closed=True)  # S3, closed too
    assert editor.add_constraint(ANY_TANGENT, ["S2", "S3"]) is False
    assert editor.message == "Tangent cannot be added: the first spline and the second spline are closed, so neither has an end where Tangent can hold it."


@pytest.mark.parametrize("broken", ["a solver fault", "the commit refuses"])
def test_fix_on_several_items_faulted_or_refused_leaves_the_working_copy_whole(sketch_registry, monkeypatch, broken):
    # the typed batch reaches Fix on several items as well as add_constraint (the review's major 3)
    editor, _session = make(lines_and_a_spline())
    if broken == "a solver fault":
        failing_solve(monkeypatch, 1, SolverError("Entity L1 was added twice"))
    else:
        failing_solve(monkeypatch, 0, SolverError("K9: unreadable"), read_back=True)
    whole, kept = editor.sketch.to_params(), editor.feature.params
    heard: list[str] = []
    editor.subscribe(heard.append)
    if broken == "a solver fault":
        with pytest.raises(SolverError):
            editor.fix_items(["L1", "L2"])
        assert "sketch" in heard, heard
    else:
        assert editor.fix_items(["L1", "L2"]) is False, "a refused commit answered True"
        assert errors.code_of(editor.message) == "sketch.edit.unsolved" and "message" in heard, (editor.message, heard)
    assert editor.feature.params == kept and editor.sketch.to_params() == whole, sorted(editor.sketch.constraints)


def test_fix_and_unfix_on_several_items_keep_their_own_labels(sketch_registry):
    editor, session = make(lines_and_a_spline())
    assert editor.fix_items(["L1", "L2"]) and session.pushed[-1].label == "Fix (Sketch1)"
    assert editor.fix_items(["L1", "L2"]) and session.pushed[-1].label == "UnFix (Sketch1)"


# -- (c) the three sentences -----------------------------------------------------------------------------------------
def test_a_coincident_that_would_close_an_arc_says_it_would_close_it_into_a_full_circle(sketch_registry):
    editor, _session = make(an_arc_joined_to_a_line())
    assert editor.add_constraint(spec_by_type("coincident"), ["A1.end", "L1.start"]) is False
    assert editor.message == "Coincident cannot be added: with the existing constraints it would close this arc into a full circle", editor.message
    assert editor.add_constraint(spec_by_type("coincident"), ["L1.start", "A1.end"]) is False  # the arc's end moved onto the joint
    assert editor.message == "Coincident cannot be added: with the existing constraints it would collapse this arc to nothing", editor.message
    sketch = an_arc_joined_to_a_line()
    sketch.add_constraint("coincident", ["L1.start", "A1.end"], badge=False)
    report = solve_sketch(sketch, write=False)
    assert (report.status, report.degenerate, report.closed) == ("degenerate", ["A1"], ["A1"]), report
    assert report.message == "The solution would close the arc into a full circle; the change was not applied."


def test_a_collapse_and_a_closed_arc_in_one_solution_are_both_said():
    from jjcad.core.sketch.describe import collapse_words

    sketch = an_arc_joined_to_a_line()
    assert collapse_words(sketch, ["L1", "A1"], ["A1"], ["L1"]) == "collapse this line to nothing and close the arc into a full circle"
    sketch.add_arc((50.0, 0.0), 5.0, 0.0, 1.0)  # A2
    assert collapse_words(sketch, ["A1", "A2"], ["A1", "A2"]) == "close the first arc and the second arc into full circles"
    assert collapse_words(sketch, ["L1"]) == "collapse the line to nothing"


def test_a_drop_whose_join_would_close_an_arc_says_so(monkeypatch):
    # the snap takes the arc's own start at a joint, which no drop joins, so the join's solve is given the closed arc
    from jjcad.core.sketch import editor as editor_module
    from tests.unit.sketch.test_drop_join import drag_onto
    from tests.unit.sketch.test_spline_joined_ends import open_editor

    sketch = Sketch()
    sketch.add_arc((0.0, 0.0), 5.0, 0.0, math.radians(350.0))  # A1
    sketch.add_line((5.0, 3.0), (20.0, 3.0))  # L1, its start 3 mm above the arc's start
    _session, editor = open_editor(sketch)
    drag_onto(editor, "A1.start", (5.0, 2.6))
    assert editor.drop is not None and editor.drop.ref == "L1.start", editor.drop
    real = editor_module.solve_sketch

    def solve(sketch, *args, **kwargs):
        if any(c.type == "coincident" for c in sketch.constraints.values()):  # the join's own solve
            return SolveReport("degenerate", 0, degenerate=["A1"], closed=["A1"])
        return real(sketch, *args, **kwargs)

    monkeypatch.setattr(editor_module, "solve_sketch", solve)
    report = editor.end_drag()
    assert (
        report.status == "degenerate" and report.message == "This arc's start was not joined and went back: the join would close this arc into a full circle"
    ), report.message
