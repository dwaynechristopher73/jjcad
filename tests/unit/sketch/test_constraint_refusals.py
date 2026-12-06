"""Phase 2.5 item E9: a redundant constraint and a conflicting one each leave the degrees of freedom as they were and
name the constraints involved, and the Perpendicular that collapsed a free rectangle's two horizontal sides is refused
in its own words (headless; the over-constraining dimension's question, Fusion's words on the real box, is in
tests/ui/sketch/test_sketch_chunk3_dimension_tool.py)."""

from __future__ import annotations

import os
import time

import pytest

from jjcad.core.sketch import Sketch
from jjcad.core.sketch.constraints import spec_by_type
from jjcad.core.sketch.editor import SketchEditor
from jjcad.core.sketch.solve import SolveReport
from tests.unit.sketch.conftest import rectangle
from tests.unit.sketch.test_constraints import make, two_slanted_lines, zigzag_and_circle


FAR = (
    "Already satisfied by the existing constraints (the Coincident constraints joining the second line's end to the fourth line's start and joining "
    "the fourth line's end to the first line's start and the Vertical constraint on the fourth line), so nothing was added"
)
BY_DIMENSIONS = "Already satisfied by the existing constraints (d1 (40 mm) and d2 (40 mm)), so nothing was added"
OFFSET = {  # the source, then the copy, set through the Offset link
    True: "Already satisfied by the existing constraints (the Horizontal constraint on this line), so nothing was added",
    False: "Already satisfied by the existing constraints (the Horizontal constraint on the other line and the Offset constraint between the other line "
    "and its offset copy), so nothing was added",
}
ON_CI = bool(os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI"))
DRIVEN_BY_FIX = (
    "{id} would over-constrain the sketch: that measure is already set by the Fix constraints on this line's two ends, so it was created driven "
    "(shown in parentheses). Delete or change one of them, then Toggle Driving."
)


def attempt(editor, session, type_name: str, refs: list[str]) -> tuple[bool, int, int, int, bool]:
    """One constraint tried: its answer, the degrees of freedom before and after, the steps pushed, and whether the
    sketch is as it was."""
    dof, before, pushed = editor.report.dof, editor.sketch.to_params(), len(session.pushed)
    answer = editor.add_constraint(spec_by_type(type_name), refs)
    return answer, dof, editor.report.dof, len(session.pushed) - pushed, editor.sketch.to_params() == before


def refused_as_it_was(result: tuple[bool, int, int, int, bool], message: str) -> None:
    answer, dof, after, pushed, same = result
    print(f"\nrefused: {answer is False}, dof {dof} then {after}, {pushed} step(s) pushed, sketch unchanged: {same}; {message!r}")
    assert answer is False and after == dof and pushed == 0 and same, (result, message)


def free_rectangle() -> tuple[Sketch, list]:
    """The 2-Point Rectangle undimensioned: four lines, joined, the long sides Horizontal, the short ones Vertical."""
    sketch = Sketch()
    return sketch, rectangle(sketch, 0, 0, 40, 20)


def test_a_redundant_or_conflicting_constraint_leaves_the_degrees_of_freedom_as_they_were_and_names_the_constraints_involved():
    editor, session = make(zigzag_and_circle())  # chunk 2's case: Horizontal twice on one line
    assert editor.add_constraint(spec_by_type("horizontal_vertical"), ["L1"]), editor.message
    refused_as_it_was(attempt(editor, session, "horizontal_vertical", ["L1"]), editor.message)
    assert editor.message == "Already satisfied by the existing constraints (the Horizontal constraint on this line), so nothing was added", editor.message
    editor, session = make(two_slanted_lines())  # chunk 2's case: redundant only at the solution
    assert editor.add_constraint(spec_by_type("collinear"), ["L1", "L2"]), editor.message
    refused_as_it_was(attempt(editor, session, "parallel", ["L1", "L2"]), editor.message)
    assert (
        editor.message
        == "Already satisfied by the existing constraints (the Collinear constraint between the first line and the second line), so nothing was added"
    ), editor.message
    sketch, (bottom, _right, top, _left) = free_rectangle()  # set by two: each long side's Horizontal
    editor, session = make(sketch)
    refused_as_it_was(attempt(editor, session, "parallel", [bottom.id, top.id]), editor.message)
    assert (
        editor.message
        == "Already satisfied by the existing constraints (the Horizontal constraints on the first line and on the second line), so nothing was added"
    ), editor.message
    editor, session = make(zigzag_and_circle())  # chunk 2's conflict: Horizontal between two fixed ends
    editor.add_constraint(spec_by_type("fix"), ["L1.start"])
    editor.add_constraint(spec_by_type("fix"), ["L1.end"])
    refused_as_it_was(attempt(editor, session, "horizontal_vertical", ["L1.start", "L1.end"]), editor.message)
    assert editor.message == "Horizontal cannot be added: it conflicts with the Fix constraints on this line's two ends", editor.message


def test_perpendicular_on_a_free_rectangle_s_two_horizontal_sides_is_refused_in_its_own_words():
    """The defect of the audit's a.4: the solve collapsed the two sides, the commit refused it, and add_constraint
    answered True with the commit's collapse sentence."""
    sketch, (bottom, _right, top, _left) = free_rectangle()
    editor, session = make(sketch)
    told: list[str] = []
    editor.subscribe(told.append)
    refused_as_it_was(attempt(editor, session, "perpendicular", [bottom.id, top.id]), editor.message)
    assert "message" in told, f"the refusal's words were not told to the editor's listeners ({told})"
    assert editor.message == "Perpendicular cannot be added: with the existing constraints it would collapse the first line and the second line to nothing", (
        editor.message
    )


def test_the_names_reach_past_the_neighbours_name_dimensions_and_fall_back_to_the_solver_past_the_budget(monkeypatch):
    """The mutation step's survivors on E9's lines: the left side's Vertical, which shares no entity with a Vertical
    through two corners, sets it through the corners' Coincidents and is named with them; two length dimensions that
    set an Equal are named; past the time budget the solver's own set names them."""
    sketch, (bottom, _right, top, _left) = free_rectangle()
    editor, session = make(sketch)
    refused_as_it_was(attempt(editor, session, "horizontal_vertical", [f"{bottom.id}.start", f"{top.id}.end"]), editor.message)
    assert editor.message == FAR, editor.message
    sketch = Sketch()
    sketch.add_line((0, 0), (40, 0))
    sketch.add_line((0, 10), (40, 10))
    sketch.add_dimension("distance", ["L1.start", "L1.end"], 40.0)
    sketch.add_dimension("distance", ["L2.start", "L2.end"], 40.0)
    editor, session = make(sketch)
    refused_as_it_was(attempt(editor, session, "equal", ["L1", "L2"]), editor.message)
    assert editor.message == BY_DIMENSIONS, editor.message
    monkeypatch.setattr(SketchEditor, "NAMING_BUDGET_S", -1.0)  # spent before the first candidate
    sketch, (bottom, _right, top, _left) = free_rectangle()
    editor, session = make(sketch)
    refused_as_it_was(attempt(editor, session, "parallel", [bottom.id, top.id]), editor.message)
    assert editor.message == SketchEditor.REDUNDANT_MESSAGE, editor.message  # past the budget, the approved words alone


def test_an_over_constraining_dimension_leaves_the_degrees_of_freedom_and_names_what_sets_its_measure():
    """The item's third case (its item line): a dimension whose measure the sketch already sets is made driven on the
    headless path, the degrees of freedom as they were, and its words name what sets the measure."""
    editor, session = make(zigzag_and_circle())
    editor.add_constraint(spec_by_type("fix"), ["L1.start"])
    editor.add_constraint(spec_by_type("fix"), ["L1.end"])
    dof = editor.report.dof
    dimension = editor.add_dimension("distance", ["L1.start", "L1.end"])
    print(
        f"\nthe dimension: {dimension.id if dimension else None}, driven {dimension.driven if dimension else None}, dof {dof} then {editor.report.dof}; {editor.message!r}"
    )
    assert dimension is not None and dimension.driven and editor.report.dof == dof
    assert editor.message == DRIVEN_BY_FIX.format(id=dimension.id), editor.message
    assert list(editor.over_constrained_by) == [c.id for c in editor.sketch.constraints.values() if c.type == "fix"], editor.over_constrained_by


def test_an_over_constraining_dimension_with_none_named_says_the_other_constraints_and_dimensions(monkeypatch):
    """The mutation step's survivor on SET_BY_OTHERS: past the budget the dimension's words fall back to the old ones."""
    monkeypatch.setattr(SketchEditor, "NAMING_BUDGET_S", -1.0)
    editor, session = make(zigzag_and_circle())
    editor.add_constraint(spec_by_type("fix"), ["L1.start"])
    editor.add_constraint(spec_by_type("fix"), ["L1.end"])
    dimension = editor.add_dimension("distance", ["L1.start", "L1.end"])
    assert dimension is not None and dimension.driven and editor.over_constrained_by == ()
    assert editor.message == SketchEditor.DRIVEN_MESSAGE.format(id=dimension.id, by="the other constraints and dimensions"), editor.message


def test_a_constraint_whose_commit_cannot_rebuild_the_model_is_refused_with_the_commit_s_words_and_code(monkeypatch):
    """The mutation step's survivor on sketch.edit.unsolved: the commit's safety net refused (the regeneration raised),
    so the constraint answers False with the commit's own sentence and its code."""
    editor, session = make(zigzag_and_circle())

    def raises(*_args, **_kwargs):
        raise RuntimeError("the regeneration raised")

    monkeypatch.setattr(session, "push", raises)
    refused_as_it_was(attempt(editor, session, "horizontal_vertical", ["L1"]), editor.message)
    assert editor.message == "Add Horizontal was not done, so nothing changed: the model could not be rebuilt with the result.", editor.message
    assert getattr(editor.message, "code", "") == "sketch.edit.unsolved"


def test_the_set_named_alone_sets_the_new_constraint_when_a_dropped_one_completed_it():
    """Round 2's blocker: the early return tried the kept set with the dropped candidates still in, so with a line's
    start, its end and the line itself each fixed, Horizontal named the end's Fix alone, which does not make a line
    horizontal."""
    sketch = Sketch()
    sketch.add_line((0, 0), (40, 0))
    editor, session = make(sketch)
    for ref in ("L1.start", "L1.end", "L1"):
        assert editor.add_constraint(spec_by_type("fix"), [ref]), editor.message
    refused_as_it_was(attempt(editor, session, "horizontal_vertical", ["L1"]), editor.message)
    assert editor.message == "Already satisfied by the existing constraints (the Fix constraints on this line's two ends), so nothing was added", editor.message


def test_a_redundant_constraint_on_an_offset_line_is_refused_in_words_naming_what_sets_it():
    """Round 1's blocker: an offset link's dimension names the link, so a filter that dropped the link alone built a
    sketch that does not load ("d1 refers to K2, which is not in the sketch") and the refusal showed that."""
    sketch = Sketch()
    sketch.add_line((0, 0), (40, 0))
    editor, session = make(sketch)
    assert editor.add_constraint(spec_by_type("horizontal_vertical"), ["L1"]), editor.message
    assert editor.offset("L1", 10.0, 1), editor.message
    copy = next(eid for eid in editor.sketch.entities if eid != "L1")
    for line in ("L1", copy):
        refused_as_it_was(attempt(editor, session, "horizontal_vertical", [line]), editor.message)
        assert getattr(editor.message, "code", "") == "sketch.constraint.redundant", (editor.message, getattr(editor.message, "code", ""))
        assert editor.message == OFFSET[line == "L1"], editor.message


def timed(make_sketch, type_name: str, refs: list[str]) -> tuple[float, str]:
    """The refusal's time, the faster of two on fresh editors (decision 168), and its words."""
    seconds = []
    for _ in range(2):
        editor, session = make(make_sketch())
        start = time.perf_counter()
        refused_as_it_was(attempt(editor, session, type_name, refs), editor.message)
        seconds.append(time.perf_counter() - start)
    print(f"\nthe refusal took {min(seconds):.3f} s (the slower {max(seconds):.3f} s)")
    return min(seconds), editor.message


@pytest.mark.timing
def test_the_names_come_from_the_new_constraint_s_piece_on_a_sketch_of_many_pieces():
    """Round 1's major 2: every constraint of the sketch was a candidate at two whole-sketch solves each, so on a
    rectangle beside 120 dimensioned holes the budget ran out and one Horizontal of the pair was named."""

    def holes() -> Sketch:
        sketch, _sides = free_rectangle()
        for i in range(120):
            circle = sketch.add_circle((60 + 12 * (i % 12), 12 * (i // 12)), 4)
            sketch.add_dimension("diameter", [circle.id], 8.0)
        for i in range(20):  # pieces with constraints of their own, which the new one's piece leaves out
            line = sketch.add_line((60 + 12 * (i % 12), -20 - 6 * (i // 12)), (66 + 12 * (i % 12), -20 - 6 * (i // 12)))
            sketch.add_constraint("horizontal", [line.id])
        return sketch

    seconds, words = timed(holes, "parallel", ["L1", "L3"])
    assert (
        words == "Already satisfied by the existing constraints (the Horizontal constraints on the first line and on the second line), so nothing was added"
    ), words
    assert seconds < (2.0 if ON_CI else 0.5), f"the refusal took {seconds:.3f} s"
    # the far case beside the holes: the left side's Vertical lies past every neighbour, and past the holes' 120
    # diameters too, which only the new constraint's piece leaves out
    seconds, words = timed(holes, "horizontal_vertical", ["L1.start", "L3.end"])
    assert words == FAR, words
    assert seconds < (2.0 if ON_CI else 0.5), f"the refusal took {seconds:.3f} s"


@pytest.mark.timing
def test_a_redundant_refusal_on_a_long_chain_is_bounded_by_its_budget():
    """Round 1's major 3: Equal from the first of 150 lines to the last, set by the 149 Equals of the chain between
    them; the filter cannot try every one within its budget, so the refusal says the approved words alone, in about
    the budget's time. Judged against the same edit accepted, measured in this run (run 1061: a hosted runner slow for
    its whole job took 3.711 s for the fixed 3.0): the refusal is that edit's work, the budget and at most one pair of
    solves past it. With no budget it took 30.3 s beside 0.37 s for the edit (2026-11-24)."""

    def chain() -> Sketch:
        sketch = Sketch()
        for i in range(150):
            sketch.add_line((0, 3 * i), (20 + (i % 7), 3 * i))
        for i in range(1, 150):
            sketch.add_constraint("equal", [f"L{i}", f"L{i + 1}"])
        return sketch

    seconds, words = timed(chain, "equal", ["L1", "L150"])
    assert words == SketchEditor.REDUNDANT_MESSAGE, words
    accepted = []
    for _ in range(2):
        editor, _session = make(chain())
        start = time.perf_counter()
        assert editor.add_constraint(spec_by_type("parallel"), ["L1", "L150"]), editor.message
        accepted.append(time.perf_counter() - start)
    limit = max(3.0 if ON_CI else 1.0, SketchEditor.NAMING_BUDGET_S + 4 * min(accepted))
    print(f"the same edit accepted took {min(accepted):.3f} s (the slower {max(accepted):.3f} s); the refusal's limit {limit:.3f} s")
    assert seconds < limit, f"the refusal took {seconds:.3f} s, past its budget"


def test_a_constraint_the_sketch_cannot_be_solved_with_is_refused_in_words(monkeypatch):
    """Round 1's major 4: a solve that fails with neither a conflict nor a collapse named (PlaneGCS not converging)."""
    import jjcad.core.sketch.editor as editor_module

    real, calls = editor_module.solve_sketch, []

    def first_fails(sketch, *args, **kwargs):
        calls.append(1)
        return SolveReport("failed", 0) if len(calls) == 1 else real(sketch, *args, **kwargs)

    editor, session = make(zigzag_and_circle())
    monkeypatch.setattr(editor_module, "solve_sketch", first_fails)
    refused_as_it_was(attempt(editor, session, "horizontal_vertical", ["L1"]), editor.message)
    assert editor.message == "Horizontal cannot be added: the sketch cannot be solved with it", editor.message
    assert getattr(editor.message, "code", "") == "sketch.constraint.conflict"
