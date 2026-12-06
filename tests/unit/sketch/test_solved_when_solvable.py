"""Phase 2.5 item E22 (decisions 351 and 353): a sketch that can be solved is solved.

(a) A solve that starts at a singular point is not refused for it: the conflict the diagnosis names at the start
is judged again at the solution, and a solve that fails is tried again with PlaneGCS's other algorithms from the
same start, a result taken only on ``Success`` with every equation met (S118 (a): a Tangent at ends that only
touch, a dimension pulling the touching end straight out along the radius).

(b) No edit the editor accepts leaves a sketch its own read-back refuses (S118 (b), Confirm row U132): a Tangent
or a Curvature at a spline's end that only touches a line or an arc holds the touch itself; an edit that rewrites one
of the two curves before the solver reads them (Move, Rotate, Scale, a constraint that moves its second pick) is
refused with its reason and its fix, and a read-back that raises is a refusal, never an exception."""

from __future__ import annotations

import math
import time
from pathlib import Path

import planegcs
import pytest

from jjcad.core.sketch import Sketch
from jjcad.core.sketch.curve_types import make_spline
from jjcad.core import errors
from jjcad.core.sketch.constraints import spec_by_type
from jjcad.core.sketch.drag import DragSession
from jjcad.core.sketch.move import MoveSpec
from jjcad.core.sketch.solve import solve_sketch
from jjcad.solver import planegcs_backend
from jjcad.solver.backend import SolverError, apart_of
from tests.unit.sketch.test_constraints import make

OUTPUT = Path(__file__).resolve().parents[3] / "test-output" / "sketch_solve.txt"


def touching_tangent(pull: float | None, axis: str = "distance_y") -> Sketch:
    """An arc fixed, a line whose start lies on the arc's start with no joint, tangent; ``pull`` moves the touching
    end out along the radius there (S118 (a))."""
    sketch = Sketch()
    sketch.add_arc((0.0, 0.0), 5.0, math.pi / 2, math.pi)  # A1, its start at (0, 5)
    sketch.add_line((0.0, 5.0), (10.0, 5.0))  # L1, its start on the arc's start: touching
    sketch.add_constraint("fix", ["A1"])
    sketch.add_constraint("tangent", ["L1", "A1"])
    if pull is not None:
        sketch.add_dimension(axis, ["A1.center", "L1.start"], pull)
    return sketch


def centre_to_line(sketch: Sketch) -> float:
    (x0, y0), (x1, y1) = sketch.entities["L1"].start, sketch.entities["L1"].end
    return abs((x1 - x0) * y0 - (y1 - y0) * x0) / math.hypot(x1 - x0, y1 - y0)


# -- (a) the singular start ---------------------------------------------------------------------------------------
@pytest.mark.parametrize("pull", [5.5, 7.0, 12.0])
def test_a_tangent_at_ends_that_only_touch_solves_when_a_dimension_pulls_the_end_straight_out_along_the_radius(pull):
    # at the start the Tangent and the dimension both move with the line's touching end alone, to first order, so
    # the diagnosis there reads a conflict; the solve itself meets every equation (S118 (a))
    sketch = touching_tangent(pull)
    report = solve_sketch(sketch)
    assert report.status == "ok", report.message
    assert not report.conflicting, f"a solved sketch names no conflict, this one names {report.conflicting}"
    assert sketch.entities["L1"].start[1] == pytest.approx(pull, abs=1e-6), "the dimension is met: the end stands at its height"
    assert centre_to_line(sketch) == pytest.approx(5.0, abs=1e-6), f"the line stands {centre_to_line(sketch)} mm from the arc's centre, not grazing its circle"
    again = solve_sketch(Sketch.from_params(sketch.to_params()), write=False)  # and its params solve again
    assert again.status == "ok", again.message


def test_the_same_edit_made_in_the_editor_is_kept_and_reads_back(sketch_registry):
    editor, _session = make(touching_tangent(None))
    editor.sketch.add_dimension("distance_y", ["A1.center", "L1.start"], 7.0)
    report = editor.commit("Dimension")
    assert report.status == "ok", report.message
    assert centre_to_line(editor.sketch) == pytest.approx(5.0, abs=1e-6)
    assert solve_sketch(Sketch.from_params(editor.feature.params), write=False).status == "ok"


def test_a_tangent_no_line_can_meet_is_still_refused_and_nothing_is_written():
    # the touching end held inside the circle: no line through it grazes the circle, so no answer is shown as solved
    sketch = touching_tangent(2.0)
    sketch.add_dimension("distance_x", ["A1.center", "L1.start"], 1.0)
    before = sketch.to_params()
    report = solve_sketch(sketch)
    assert report.status == "failed", f"an end 2.2 mm from the centre of a 5 mm circle was reported {report.status}"
    assert report.message, "a refused solve says why"
    assert sketch.to_params() == before, "a failed solve writes nothing"


# -- (a) the second tries -----------------------------------------------------------------------------------------
def stretched_line() -> Sketch:
    sketch = Sketch()
    sketch.add_line((0.0, 0.0), (10.0, 0.0))
    sketch.add_constraint("fix", ["L1.start"])
    sketch.add_constraint("horizontal", ["L1"])
    sketch.add_dimension("distance", ["L1.start", "L1.end"], 20.0)
    return sketch


def test_a_solve_that_fails_is_tried_again_with_the_other_algorithms_each_from_the_same_start(monkeypatch):
    real = planegcs_backend.PlaneGCSBackend._run
    seen: list[tuple[str, float]] = []

    def run(self, algorithm):
        seen.append((algorithm, self.point("L1.end")[0]))
        if algorithm in ("dogleg", "levenberg_marquardt"):
            self.set_point("L1.end", 13.0, 4.0)  # a failed solve leaves the parameters wherever it stopped
            return planegcs.SolveStatus.Failed
        return real(self, algorithm)

    monkeypatch.setattr(planegcs_backend.PlaneGCSBackend, "_run", run)
    sketch = stretched_line()
    report = solve_sketch(sketch)
    assert [name for name, _x in seen] == ["dogleg", "levenberg_marquardt", "bfgs"], f"the tries, in turn: {seen}"
    assert all(x == pytest.approx(10.0) for _name, x in seen), f"each try starts where the first did, not where a failed one stopped: {seen}"
    assert report.status == "ok", report.message
    assert sketch.entities["L1"].end == pytest.approx((20.0, 0.0), abs=1e-6)


@pytest.mark.parametrize("lie", ["Success", "Converged"])
def test_a_second_try_is_taken_only_on_success_with_every_equation_met(monkeypatch, lie):
    real = planegcs_backend.PlaneGCSBackend._run

    def run(self, algorithm):
        if algorithm == "dogleg":
            return planegcs.SolveStatus.Failed
        if lie == "Success":  # says solved, and solved nothing: the line is still 10 mm long
            return planegcs.SolveStatus.Success
        real(self, algorithm)  # solves, and says only that it stopped at a least error
        return planegcs.SolveStatus.Converged

    monkeypatch.setattr(planegcs_backend.PlaneGCSBackend, "_run", run)
    sketch = stretched_line()
    before = sketch.to_params()
    report = solve_sketch(sketch)
    assert report.status == "failed", f"a second try that said {lie} was shown as solved"
    assert sketch.to_params() == before, "a failed solve writes nothing"


def test_a_first_solve_that_says_solved_with_an_equation_unmet_is_not_shown_as_solved(monkeypatch):
    # PlaneGCS leaves out of a solve what its diagnosis at the start read as redundant, and says Success without it
    monkeypatch.setattr(planegcs_backend, "SECOND_TRIES", ())
    monkeypatch.setattr(planegcs_backend.PlaneGCSBackend, "_run", lambda self, algorithm: planegcs.SolveStatus.Success)
    sketch = stretched_line()
    before = sketch.to_params()
    report = solve_sketch(sketch)
    assert report.status == "failed", "a line 10 mm long with a 20 mm dimension was shown as solved"
    assert sketch.to_params() == before


def test_a_first_solve_that_succeeds_makes_no_second_try(monkeypatch):
    real = planegcs_backend.PlaneGCSBackend._run
    seen: list[str] = []

    def run(self, algorithm):
        seen.append(algorithm)
        return real(self, algorithm)

    monkeypatch.setattr(planegcs_backend.PlaneGCSBackend, "_run", run)
    assert solve_sketch(stretched_line(), probe=False).status == "ok"
    assert set(seen) == {"dogleg"}, f"a solved sketch was solved again with {seen}"


def test_the_pieces_probes_still_share_one_budget(monkeypatch):
    # the budget each piece's solve is given is what the pieces before it left (chunk 6 item X1): with none to give,
    # no piece's probe runs to its end
    from jjcad.core.sketch import solve as solve_module

    monkeypatch.setattr(solve_module, "DEFAULT_PROBE_BUDGET_S", 0.0)
    sketch = Sketch()
    for i in range(3):  # three pieces, each half held: a probe has something to find
        sketch.add_line((i * 20.0, 0.0), (i * 20.0 + 10.0, 5.0))
        sketch.add_constraint("fix", [f"L{i + 1}.start"])
    report = solve_sketch(sketch)
    assert report.status == "ok" and not report.probe_complete, "with no budget left a piece's probe was still run to its end"


def _conflicting_chain(n: int) -> Sketch:
    sketch = Sketch()
    previous = None
    for i in range(n):
        line = sketch.add_line((i * 2.0, (i % 2) * 10.0), ((i + 1) * 2.0, ((i + 1) % 2) * 10.0))
        if previous is not None:
            sketch.add_constraint("coincident", [f"{previous.id}.end", f"{line.id}.start"], badge=False)
        previous = line
    sketch.add_constraint("fix", ["L1.start"])
    assert solve_sketch(sketch, probe=False).status == "ok"
    sketch.add_constraint("fix", [f"L{n}.start"])
    sketch.add_constraint("fix", [f"L{n}.end"])
    sketch.add_dimension("distance", [f"L{n}.start", f"L{n}.end"], 3.0)  # the two fixed ends stand 10.2 mm apart
    return sketch


@pytest.mark.timing
@pytest.mark.parametrize("n", [50, 400])
def test_what_a_failed_solve_costs_with_its_second_tries(n, monkeypatch):
    # the same failed solve timed twice with the second tries and twice without (the cost before item E22), the
    # faster of each kept (decision 168); judged against the one-algorithm cost measured in this run
    def cost(tries: tuple[str, ...]) -> tuple[float, float]:
        monkeypatch.setattr(planegcs_backend, "SECOND_TRIES", tries)
        times = []
        for _attempt in range(2):
            sketch = _conflicting_chain(n)
            t0 = time.perf_counter()
            report = solve_sketch(sketch, write=False)
            times.append(time.perf_counter() - t0)
            assert report.status == "failed" and "d1" in report.conflicting, report.message
        return min(times), max(times)

    tries = planegcs_backend.SECOND_TRIES
    assert tries == ("levenberg_marquardt", "bfgs")
    (before, before_slowest), (after, after_slowest) = cost(()), cost(tries)
    line = (
        f"a failed solve at {n} lines: {before * 1000:.2f} ms with one algorithm, {after * 1000:.2f} ms with the second tries "
        f"({after / before:.2f} times), each the faster of 2 (the slowest single solve {max(before_slowest, after_slowest) * 1000:.2f} ms)"
    )
    print(line)
    OUTPUT.parent.mkdir(exist_ok=True)
    with OUTPUT.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")
    assert after <= 4.0 * before + 0.010, line


PARTED = (  # item E27 (c): an end of each curve, and "at once" for the ambiguous "together"
    "The Tangent constraint between the line and the spline needs an end of each curve to meet, and they would not after "
    "this edit, so nothing changed. Delete the constraint first, or move both curves at once."
)
HELD = "These ends stay together: the Tangent constraint between the line and the spline holds them. Delete it to part the ends."


# -- (b) a spline's end that only touches -------------------------------------------------------------------------
def spline_and(other: str, constraint: str = "tangent") -> tuple[Sketch, str, str]:
    """A line or an arc whose end is joined to a spline's first fit point, with a Tangent or a Curvature there.
    Returns the sketch, the other curve's joined end and its far end."""
    sketch = Sketch()
    if other == "line":
        sketch.add_line((0.0, 0.0), (10.0, 0.0))  # L1
        end, far = "L1.end", "L1.start"
    else:
        sketch.add_arc((10.0, 5.0), 5.0, math.pi, 1.5 * math.pi)  # A1, from (5, 5) round to (10, 0)
        end, far = "A1.end", "A1.start"
    make_spline(sketch, [(10.0, 0.0), (15.0, 3.0), (20.0, 0.0)])  # S1, leaving the joint at 50 degrees to the other curve
    sketch.add_constraint("coincident", [end, "S1.p0"], badge=False)
    sketch.add_constraint(constraint, [end.split(".")[0], "S1"])
    return sketch, end, far


def ends_apart(sketch: Sketch, end: str) -> float:
    return math.dist(sketch.point(end), sketch.point("S1.p0"))


def turn_at_the_touch(sketch: Sketch, end: str) -> float:
    """The sine of the angle between the spline's end direction and the other curve's direction at ``end``."""
    poles = sketch.entities["S1"].poles
    sx, sy = poles[1][0] - poles[0][0], poles[1][1] - poles[0][1]
    other = sketch.entities[end.split(".")[0]]
    if other.type == "line":
        ox, oy = other.end[0] - other.start[0], other.end[1] - other.start[1]
    else:  # an arc's direction at a point is square to its radius there
        px, py = sketch.point(end)
        ox, oy = -(py - other.center[1]), px - other.center[0]
    return abs(sx * oy - sy * ox) / (math.hypot(sx, sy) * math.hypot(ox, oy))


def assert_kept_and_reads_back(editor, end: str, what: str) -> None:
    read_back = Sketch.from_params(editor.feature.params)
    again = solve_sketch(read_back, write=False)  # raises today: "can be made tangent only where they meet"
    assert again.status == "ok", f"{what}: the kept sketch does not solve again: {again.message}"
    assert ends_apart(editor.sketch, end) <= 1e-6, f"{what}: the Tangent's ends stand {ends_apart(editor.sketch, end)} mm apart"
    assert turn_at_the_touch(editor.sketch, end) <= 1e-6, f"{what}: the curves meet at an angle, not tangent"


def test_a_tangent_at_a_splines_end_joined_to_an_arcs_end_is_met_and_not_read_as_redundant():
    # an arc's end is computed from its angle and stands a last bit off the spline's end it is joined to
    # (9.999999999999998 for 10): PlaneGCS, which tells a spline's end by its two values exactly, gave the Tangent
    # no direction there, read it redundant and the solve was shown as solved with the curves meeting at 50 degrees
    sketch, end, _far = spline_and("arc")
    assert sketch.point(end) != sketch.point("S1.p0"), "the case: the arc's end a last bit off the spline's"
    report = solve_sketch(sketch)
    assert report.status == "ok", report.message
    assert not report.redundant, f"the Tangent is read as already met by the other constraints: {report.message}"
    assert turn_at_the_touch(sketch, end) <= 1e-6, (
        f"shown as solved with the curves meeting at {math.degrees(math.asin(turn_at_the_touch(sketch, end))):.1f} degrees"
    )


@pytest.mark.parametrize("other", ["line", "arc"])
def test_a_tangent_at_a_splines_touching_end_holds_through_an_edit_that_would_part_the_ends(sketch_registry, other):
    sketch, end, far = spline_and(other)
    editor, _session = make(sketch)
    editor.delete_coincident(end)
    assert [c.type for c in editor.sketch.constraints.values()] == ["tangent"], "the Tangent is kept after Delete Coincident (U132)"
    assert_kept_and_reads_back(editor, end, "after Delete Coincident")
    # an edit that moved the other curve's end alone before: a length the line can take, a radius the arc can
    editor.sketch.add_constraint("fix", [far])
    assert editor.commit("Fix").status == "ok"
    if other == "line":
        editor.sketch.add_dimension("distance", ["L1.start", "L1.end"], 8.0)
    else:
        editor.sketch.add_dimension("radius", ["A1"], 4.0)
    report = editor.commit("Dimension")
    assert report.status == "ok", report.message
    assert_kept_and_reads_back(editor, end, "after the dimension")
    assert math.dist(editor.sketch.point(end), (10.0, 0.0)) > 0.5, "the end moved, and the spline's end went with it"


def test_an_edit_the_touching_tangent_cannot_follow_is_refused_in_words_and_nothing_changes(sketch_registry):
    sketch, end, far = spline_and("line")
    editor, _session = make(sketch)
    editor.delete_coincident(end)
    editor.sketch.add_constraint("fix", [far])
    editor.sketch.add_constraint("fix", ["S1"])
    assert editor.commit("Fix").status == "ok"
    kept = dict(editor.feature.params)
    editor.sketch.add_dimension("distance", ["L1.start", "L1.end"], 8.0)  # the spline is fixed: its end cannot follow
    report = editor.commit("Dimension")
    assert report.status == "failed", "a dimension that would part a Tangent's touching ends was accepted"
    assert "Tangent" in report.message, f"the refusal names the Tangent: {report.message!r}"
    assert editor.feature.params == kept and editor.sketch.to_params() == kept, "nothing changed"
    assert_kept_and_reads_back(editor, end, "after the refusal")


def test_a_drag_of_the_touching_end_takes_the_splines_end_with_it(sketch_registry):
    sketch, end, _far = spline_and("line")
    editor, _session = make(sketch)
    editor.delete_coincident(end)
    drag = DragSession(editor.sketch, end, editor.sketch.point(end))
    drag.move_to((8.0, 1.5))
    assert drag.moved and drag.last_status == "ok"
    assert editor.commit("Drag").status == "ok"
    assert_kept_and_reads_back(editor, end, "after the drag")


def test_a_curvature_at_a_splines_touching_end_holds_through_an_edit_that_would_part_the_ends(sketch_registry):
    sketch, end, far = spline_and("line", "curvature")
    editor, _session = make(sketch)
    editor.delete_coincident(end)
    editor.sketch.add_constraint("fix", [far])
    assert editor.commit("Fix").status == "ok"
    editor.sketch.add_dimension("distance", ["L1.start", "L1.end"], 8.0)
    report = editor.commit("Dimension")
    assert report.status == "ok", report.message
    assert_kept_and_reads_back(editor, end, "after the dimension")


def test_delete_coincident_says_that_a_tangent_still_holds_the_ends(sketch_registry):
    sketch, end, _far = spline_and("line")
    editor, _session = make(sketch)
    heard: list[str] = []
    editor.subscribe(heard.append)
    editor.delete_coincident(end)
    assert editor.message == HELD
    assert "message" in heard, f"the message is said, not only kept: the editor's listeners heard {heard}"
    twice, twice_end, _ = spline_and("line")  # a report with words of its own: they stay, the Tangent's follow
    twice.add_constraint("horizontal", ["L1"])
    twice.add_constraint("horizontal", ["L1"])
    editor, _session = make(twice)
    own = editor.report.message
    assert own, "the case: a redundant Horizontal the report speaks of"
    editor.delete_coincident(twice_end)
    assert editor.message == f"{own} {HELD}"
    plain, plain_end, _ = spline_and("line")
    plain.remove_constraint("K2")  # no Tangent: the joint alone
    editor, _session = make(plain)
    editor.delete_coincident(plain_end)
    assert "stay together" not in editor.message


def test_delete_coincident_names_only_a_tangent_held_at_these_ends_and_two_in_the_plural(sketch_registry):
    # item E27 (c), S191 (n1): a line and a spline joined at both ends are tangent at the joint that stays, so the
    # ends parted here are held by nothing; two splines from one end of a line, each tangent to it, are two holds
    loop = Sketch()
    loop.add_line((0.0, 0.0), (10.0, 0.0))  # L1
    make_spline(loop, [(10.0, 0.0), (5.0, 6.0), (0.0, 0.0)])  # S1, from the line's end round to its start
    loop.add_constraint("coincident", ["L1.end", "S1.p0"], badge=False)
    loop.add_constraint("coincident", ["L1.start", "S1.p2"], badge=False)
    loop.add_constraint("tangent", ["L1", "S1"])
    editor, _session = make(loop)
    assert editor.report.ok, editor.report.message
    editor.delete_coincident("L1.end")
    assert "stay together" not in editor.message, f"the Tangent held at the other joint was named: {editor.message!r}"
    third, end, _far = spline_and("line")  # the spline's other end joined to a third curve: no joint of these two
    third.add_line((20.0, 0.0), (30.0, 5.0))  # L2, from the spline's last fit point
    third.add_constraint("coincident", ["S1.p2", "L2.start"], badge=False)
    editor, _session = make(third)
    editor.delete_coincident(end)
    assert editor.message == HELD.replace("the line", "the first line"), editor.message
    two, end, _far = spline_and("line")
    make_spline(two, [(10.0, 0.0), (15.0, -3.0), (20.0, -1.0)])  # S2, from the same end
    two.add_constraint("coincident", [end, "S2.p0"], badge=False)
    two.add_constraint("tangent", ["L1", "S2"])
    editor, _session = make(two)
    editor.delete_coincident(end)
    assert editor.message == (
        "These ends stay together: the Tangent constraints between the line and the first spline and between the line and the second "
        "spline hold them. Delete them to part the ends."
    ), editor.message


def test_delete_coincident_names_no_tangent_held_where_the_splines_end_lies_on_the_line(sketch_registry):
    # the review's round 1, major 2: the solver holds a Tangent at a curve's end put on the other curve too, so the
    # ends parted here are held by nothing
    on_line = Sketch()
    on_line.add_line((0.0, 0.0), (10.0, 0.0))  # L1
    make_spline(on_line, [(10.0, 0.0), (7.0, 4.0), (4.0, 0.0)])  # S1, from the line's end back down onto the line
    on_line.add_constraint("coincident", ["L1.end", "S1.p0"], badge=False)
    on_line.add_constraint("coincident", ["S1.p2", "L1"])  # its other end on the line
    on_line.add_constraint("tangent", ["L1", "S1"])
    editor, _session = make(on_line)
    assert editor.report.ok, editor.report.message
    editor.delete_coincident("L1.end")
    assert "stay together" not in editor.message, f"a Tangent held where the spline's end lies on the line was named: {editor.message!r}"


def test_delete_coincident_names_a_curvature_held_at_the_splines_end_though_its_inner_point_is_joined(sketch_registry):
    # the review's round 1, major 2: a Curvature is held at a spline's end alone, so it holds the touching ends though
    # the spline's inner fit point is joined to the line
    inner = Sketch()
    inner.add_line((0.0, 0.0), (10.0, 0.0))  # L1
    make_spline(inner, [(10.0, 0.0), (0.0, 0.0), (-5.0, 5.0)])  # S1, its middle fit point on the line's start
    inner.add_constraint("coincident", ["L1.end", "S1.p0"], badge=False)
    inner.add_constraint("coincident", ["L1.start", "S1.p1"], badge=False)
    inner.add_constraint("curvature", ["S1", "L1"])
    editor, _session = make(inner)
    assert editor.report.ok, editor.report.message
    editor.delete_coincident("L1.end")
    held = HELD.replace("Tangent", "Curvature").replace("the line and the spline", "the spline and the line")
    assert editor.message.endswith(held), editor.message  # after the report's own words, if any


def test_delete_coincident_names_no_tangent_held_at_another_touching_pair_of_the_same_curves(sketch_registry):
    # the review's round 2: the solver holds the first touching pair it finds, here the line's start and the spline's
    # last fit point, both fixed on one place with no joint; the ends parted at the line's end are held by nothing
    other = Sketch()
    other.add_line((0.0, 0.0), (10.0, 0.0))  # L1
    make_spline(other, [(10.0, 0.0), (5.0, 6.0), (0.0, 0.0)])  # S1, its last fit point on the line's start
    other.add_constraint("coincident", ["L1.end", "S1.p0"], badge=False)
    other.add_constraint("fix", ["L1.start"])
    other.add_constraint("fix", ["S1.p2"])
    other.add_constraint("tangent", ["L1", "S1"])
    editor, _session = make(other)
    assert editor.report.ok, editor.report.message
    editor.delete_coincident("L1.end")
    assert editor.report.ok and "K4" in editor.report.holding, (editor.report.message, editor.report.holding)  # held, but there
    assert "stay together" not in editor.message, f"a Tangent held at another pair of the same curves was named: {editor.message!r}"
    # a spline looping back to the joint: after the delete the Tangent holds the line's end to the spline's start, which
    # lies there unjoined, so the line's end and the spline's last fit point, the two parted, can part
    loop = Sketch()
    loop.add_line((0.0, 0.0), (10.0, 0.0))  # L1
    make_spline(loop, [(10.0, 0.0), (15.0, 5.0), (5.0, 5.0), (10.0, 0.0)])  # S1, its start and its end on the line's end
    loop.add_constraint("coincident", ["L1.end", "S1.p3"], badge=False)
    loop.add_constraint("fix", ["L1"])
    loop.add_constraint("fix", ["S1.p0"])  # so the spline's start stays on the joint
    loop.add_constraint("tangent", ["S1", "L1"])
    editor, _session = make(loop)
    assert editor.report.ok, editor.report.message
    editor.delete_coincident("L1.end")
    assert editor.report.ok and editor.report.holding.get("K4") == ("S1.p0", "L1.end"), (editor.report.message, editor.report.holding)
    assert "stay together" not in editor.message, f"a Tangent held at the spline's start was named for its end: {editor.message!r}"


def test_a_read_back_that_raises_is_a_refusal_and_never_an_exception(sketch_registry, monkeypatch, caplog):
    from jjcad.core.sketch import editor as editor_module

    editor, _session = make(stretched_line())
    kept = dict(editor.feature.params)
    real = editor_module.solve_sketch

    def solve(sketch, *args, **kwargs):
        if kwargs.get("write") is False:  # the commit's read-back
            raise SolverError("K9: a line and a spline can be made tangent only where they meet; join them at a point first")
        return real(sketch, *args, **kwargs)

    monkeypatch.setattr(editor_module, "solve_sketch", solve)
    editor.sketch.dimensions["d1"].value = 25.0
    editor.sketch.dimensions["d1"].expr = ""
    report = editor.commit("Dimension")
    assert report.status == "failed"
    assert "nothing changed" in report.message and "K9" not in report.message, f"the refusal in plain words: {report.message!r}"
    logged = [record.getMessage() for record in caplog.records]
    assert "The commit safety net refused Dimension: its params could not be read back" in logged, f"the log keeps what the user is spared: {logged}"
    monkeypatch.setattr(editor_module, "solve_sketch", real)
    assert editor.feature.params == kept and editor.sketch.to_params() == kept


@pytest.mark.parametrize("moved", ["S1", "L1"])
@pytest.mark.parametrize("how", ["translate", "rotate", "scale"])
def test_moving_one_curve_of_a_touching_tangent_alone_is_refused_with_its_reason_and_its_fix(sketch_registry, moved, how):
    # Move/Copy, Rotate and Scale rewrite the picked curve before their solve, so the ends a Tangent holds touching
    # are apart by the time the solver reads them: an internal error before (E22's review, round 1), a refusal now
    # (Confirm row U132's second arm: "the edit that parts the ends is refused with a coded reason and its fix")
    sketch, end, _far = spline_and("line")
    editor, _session = make(sketch)
    editor.delete_coincident(end)
    kept = dict(editor.feature.params)
    if how == "scale":
        done = editor.scale([moved], "origin", 1.5)
    else:
        done = editor.move([moved], MoveSpec("translate", dx=5.0, dy=3.0) if how == "translate" else MoveSpec("rotate", angle=0.3))
    assert done is False, f"{how} of {moved} alone was accepted"
    assert editor.message == (PARTED)
    assert errors.code_of(editor.message) == "sketch.edit.unsolved"
    assert [(fix.command, fix.params) for fix in errors.fixes_of(editor.message)] == [("edit.delete", {"items": ["K2"]})]
    assert editor.feature.params == kept and editor.sketch.to_params() == kept, "nothing changed"
    assert_kept_and_reads_back(editor, end, f"after the refused {how}")


def test_a_direct_edit_that_parts_a_touching_tangents_ends_is_refused_at_the_commit(sketch_registry):
    sketch, end, _far = spline_and("line")
    editor, _session = make(sketch)
    editor.delete_coincident(end)
    kept = dict(editor.feature.params)
    editor.sketch.entities["L1"].set_point("end", 8.0, 2.0)  # as a tool that writes a point and commits does
    report = editor.commit("Edit")
    assert report.status == "failed" and report.message == PARTED, report.message
    assert errors.code_of(editor.message) == "sketch.edit.unsolved"
    assert editor.feature.params == kept and editor.sketch.to_params() == kept


def test_a_sketch_with_an_offset_link_is_judged_as_any_other(sketch_registry, monkeypatch):
    # item E26 lifts E22's exception: an offset link's equations are read from the model and from each copy beside its
    # own source (S195, S196), so a start's conflict is judged at the solution and a failed solve is tried again, with
    # an offset link in the piece as without one (S118 (a)'s case, the touching line offset)
    from jjcad.core.sketch.offset import offset_entities

    sketch = touching_tangent(7.0)
    offset_entities(sketch, "L1", 2.0, 1)
    assert any(c.type == "offset" for c in sketch.constraints.values()), "the case: an offset link in the piece"
    params = sketch.to_params()
    report = solve_sketch(sketch)
    assert report.status == "ok" and not report.conflicting, report.message
    assert centre_to_line(sketch) == pytest.approx(5.0, abs=1e-6)  # the line grazes the arc
    again = solve_sketch(Sketch.from_params(sketch.to_params()))
    assert (again.status, again.dof) == (report.status, report.dof), "the solved params read back differently"
    seen: list[str] = []

    def run(self, algorithm):
        seen.append(algorithm)
        return planegcs.SolveStatus.Failed

    monkeypatch.setattr(planegcs_backend.PlaneGCSBackend, "_run", run)
    assert solve_sketch(Sketch.from_params(params), write=False).status == "failed"
    assert seen == ["dogleg", "levenberg_marquardt", "bfgs"], f"a failed solve with an offset link was tried with {seen}"


@pytest.mark.parametrize("kind", ["equal", "coincident"])
def test_a_constraint_whose_own_move_parts_a_touching_tangents_ends_is_refused_with_its_reason_and_its_fix(sketch_registry, kind):
    # Equal sets its second pick's length and Coincident moves its second pick onto the first before the solve, so the
    # ends a Tangent holds touching were apart when the solver read them: the solver's own sentence, its id in it and
    # no fix, reached the user (E22's review, round 2)
    sketch, end, _far = spline_and("line")
    sketch.add_line((0.0, 20.0), (4.0, 20.0))  # L2, shorter than L1 and away from it
    editor, _session = make(sketch)
    editor.delete_coincident(end)
    kept = dict(editor.feature.params)
    refs = ["L2", "L1"] if kind == "equal" else ["L2.end", end]
    heard: list[str] = []
    editor.subscribe(heard.append)
    assert editor.add_constraint(spec_by_type(kind), refs) is False, f"{kind} was added"
    assert editor.message == PARTED.replace("the line", "the first line")  # two lines in this sketch
    assert editor.report is not None and editor.report.status == "ok", "the sketch put back is solved again, its report with it"
    assert "sketch" in heard and "message" in heard, f"the sketch put back is drawn and the refusal said: the listeners heard {heard}"
    assert errors.code_of(editor.message) == "sketch.edit.unsolved"
    assert [(fix.command, fix.params) for fix in errors.fixes_of(editor.message)] == [("edit.delete", {"items": ["K2"]})]
    assert editor.feature.params == kept and editor.sketch.to_params() == kept, "nothing changed"
    from jjcad.plugins.sketch.constraint_ops import _refused

    typed = _refused(editor, "Equal")  # the typed operation's error keeps the constraint at fault and the fix
    assert errors.code_of(typed) == "sketch.edit.unsolved" and typed.error_ids == ("K2",)
    assert [fix.command for fix in typed.error_fixes] == ["edit.delete"]


def test_a_tangent_between_curves_that_never_met_is_not_said_as_a_parting(sketch_registry):
    # not this case: nothing was parted, the two were never joined; item E27 (b) words it as two curves that share no
    # end (``test_refused_constraint_leaves_no_trace.py``), where the solver's own sentence was raised before
    sketch = Sketch()
    sketch.add_line((0.0, 0.0), (10.0, 0.0))
    make_spline(sketch, [(30.0, 0.0), (35.0, 3.0), (40.0, 0.0)])
    editor, _session = make(sketch)
    assert editor.add_constraint(spec_by_type("tangent"), ["L1", "S1"]) is False
    assert editor.message != PARTED and "and none is" in editor.message, editor.message


# -- the mutation step's survivors on E22's solver lines (decision 399: the step reaches jjcad/solver) ------------
def test_a_start_s_conflict_is_judged_at_the_solution_by_the_first_solve_itself(monkeypatch):
    # S118 (a) solves with DogLeg alone: the first solve's own result is judged again at its solution, and the second
    # tries are for a solve that failed (a mutant that sent this case round by the second tries passed every test)
    seen: list[str] = []
    run = planegcs_backend.PlaneGCSBackend._run

    def counted(self, algorithm):
        seen.append(algorithm)
        return run(self, algorithm)

    monkeypatch.setattr(planegcs_backend.PlaneGCSBackend, "_run", counted)
    assert solve_sketch(touching_tangent(7.0)).status == "ok"
    assert seen == ["dogleg"], f"the touching Tangent was solved with {seen}"


def test_a_conflict_is_a_failed_solve_and_not_an_unmet_one():
    # 'unmet' is the solver saying solved with an equation it left out not met; a conflict it names is 'failed' alone
    # (``relocate.settle`` reads the difference), and a result nothing set it on is not unmet
    from jjcad.core.sketch.solve import build_backend
    from jjcad.solver.backend import SolveResult

    sketch = Sketch()
    sketch.add_line((0.0, 0.0), (10.0, 0.0))
    sketch.add_dimension("distance", ["L1.start", "L1.end"], 10.0)
    sketch.add_dimension("distance", ["L1.start", "L1.end"], 12.0)
    result = build_backend(sketch).solve()
    assert result.status == "failed" and result.conflicting and result.unmet is False
    assert SolveResult("failed", 0).unmet is False


def test_a_spline_s_end_on_an_arc_s_centre_is_no_touch_and_the_refusal_names_the_constraint():
    # a centre is not a point a curve passes through: a Tangent whose spline end lies on the arc's centre is not held
    # there; the solver's sentence names the constraint and the two kinds as they were given
    from jjcad.core.sketch.solve import build_backend

    sketch = Sketch()
    sketch.add_arc((0.0, 0.0), 5.0, 0.0, math.pi / 2)  # A1, its centre at the origin
    make_spline(sketch, [(0.0, 0.0), (-4.0, 3.0), (-8.0, 0.0)])  # S1, its first fit point on that centre
    tangent = sketch.add_constraint("tangent", ["A1", "S1"])
    with pytest.raises(SolverError) as caught:
        build_backend(sketch).solve()
    assert str(caught.value) == f"{tangent.id}: a arc and a spline can be made tangent only where they meet; join them at a point first"
    assert apart_of(caught.value) == tangent.id


def test_a_curvature_between_ends_that_never_met_is_refused_in_the_solver_s_words_with_its_constraint_named():
    from jjcad.core.sketch.solve import build_backend

    sketch = Sketch()
    sketch.add_line((0.0, 0.0), (10.0, 0.0))
    make_spline(sketch, [(30.0, 0.0), (35.0, 3.0), (40.0, 0.0)])
    curvature = sketch.add_constraint("curvature", ["S1", "L1"])
    with pytest.raises(SolverError) as caught:
        build_backend(sketch).solve()
    assert str(caught.value) == f"{curvature.id}: Curvature joins a spline's end to the end of a line or an arc; join them at a point first"
    assert apart_of(caught.value) == curvature.id


# -- item E26: S191 (n5), a held solve that starts at a conflict (the planner chat's note) -------------------------
def test_a_held_solve_keeps_the_constraints_a_singular_start_read_as_conflicting():
    # Scale's and Move's held solve (``relocate.settle``) used to drop the crossing constraints a start's diagnosis
    # named; since E22 a start's conflict is judged at the solution, so S118 (a)'s case, the arc held and the line
    # free, keeps its Tangent and its dimension, both crossing to the held arc, and solves. The evidence that keeping
    # is right: every equation is met at the solution, and the params read back to the same solve
    from jjcad.core.sketch import relocate

    sketch = touching_tangent(7.0)
    kept = (set(sketch.constraints), set(sketch.dimensions))
    result = relocate.settle(sketch, ["A1"])
    assert (result.status, result.dropped) == ("ok", []), result
    assert (set(sketch.constraints), set(sketch.dimensions)) == kept
    assert centre_to_line(sketch) == pytest.approx(5.0, abs=1e-6) and sketch.entities["L1"].start[1] == pytest.approx(7.0, abs=1e-6)
    again = solve_sketch(Sketch.from_params(sketch.to_params()))
    assert again.status == "ok" and not again.conflicting
