"""Phase 2.5 item E9: a redundant constraint and a conflicting one each leave the degrees of freedom as they were and
name the constraints involved, and the Perpendicular that collapsed a free rectangle's two horizontal sides is refused
in its own words (headless; the over-constraining dimension's question, Fusion's words on the real box, is in
tests/ui/sketch/test_sketch_chunk3_dimension_tool.py)."""

from __future__ import annotations

from jjcad.core.sketch import Sketch
from jjcad.core.sketch.constraints import spec_by_type
from jjcad.core.sketch.editor import SketchEditor
from tests.unit.sketch.conftest import rectangle
from tests.unit.sketch.test_constraints import make, two_slanted_lines, zigzag_and_circle


FAR = (
    "Already satisfied by the existing constraints (the Coincident constraints joining the second line's end to the fourth line's start and joining "
    "the fourth line's end to the first line's start and the Vertical constraint on the fourth line), so nothing was added"
)
BY_DIMENSIONS = "Already satisfied by the existing constraints (d1 (40 mm) and d2 (40 mm)), so nothing was added"
BY_SOLVER = "Already satisfied by the existing constraints (the Horizontal constraint on the second line), so nothing was added"  # one of the pair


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
    assert editor.message.startswith("Perpendicular cannot be added: "), editor.message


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
    monkeypatch.setattr(SketchEditor, "NAMING_BUDGET_S", -1.0)  # spent before the first neighbour
    sketch, (bottom, _right, top, _left) = free_rectangle()
    editor, session = make(sketch)
    refused_as_it_was(attempt(editor, session, "parallel", [bottom.id, top.id]), editor.message)
    assert editor.message == BY_SOLVER, editor.message
