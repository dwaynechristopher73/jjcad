"""Phase 2.5 item E6b: every refusal a user can meet carries its own code and, where a command mends its cause, that
command as its fix; the fix runs as one undo step. The window's offer of the fix is
``tests/ui/sketch/test_refusal_offer.py``."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from jjcad.core.errors import CATALOGUE, Fix, carry, code_of, error_of, fixes_of, said, worded_error
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry as global_registry
from jjcad.core.session import Session
from jjcad.core.sketch import Sketch, mirror, modify, move, scale
from jjcad.core.sketch.model import SketchError
from jjcad.core.state import state_dump
from jjcad.core.units import Unit
from jjcad.plugins.viewer.grid_settings import major_refusal

REPO = Path(__file__).resolve().parents[3]
# The refusal functions (the SPEC's a.2): each returns "" or the refusal's sentence.
REFUSAL_FUNCTIONS = {
    "jjcad/core/sketch/pattern.py": ["refusal", "drag_refusal"],
    "jjcad/core/sketch/move.py": ["refusal"],
    "jjcad/core/sketch/mirror.py": ["mirror_line_refusal"],
    "jjcad/core/sketch/modify.py": ["extend_refusal", "merge_refusal", "fillet_pick_refusal"],
    "jjcad/core/sketch/scale.py": ["refusal"],
    "jjcad/core/sketch/editor.py": ["pattern_refusal", "scale_refusal", "move_refusal", "drag_refusal"],
    "jjcad/plugins/sketch/mirror_tools.py": ["refusal"],
    "jjcad/plugins/sketch/move_tools.py": ["refusal"],
    "jjcad/plugins/sketch/offset_tools.py": ["refusal"],
    "jjcad/plugins/sketch/pattern_tools.py": ["refusal"],
    "jjcad/plugins/sketch/scale_tools.py": ["refusal"],
    "jjcad/plugins/viewer/grid_settings.py": ["major_refusal"],
}
CODED_BY = {"said", "worded"}  # a refusal made with its code
PASSED_ON = {"refusal", "drag_refusal", "move_refusal", "pattern_refusal", "scale_refusal"}  # another refusal function's answer


def uncoded_returns(value: ast.expr | None) -> list[ast.expr]:
    """The parts of a return's value that are a refusal sentence with no code: a plain string, an f-string, a name or
    any call but ``said``, ``worded`` or another refusal function."""
    if value is None or (isinstance(value, ast.Constant) and value.value in ("", None)):
        return []
    if isinstance(value, ast.IfExp):
        return uncoded_returns(value.body) + uncoded_returns(value.orelse)
    if isinstance(value, ast.Tuple):  # (value, refusal): the refusal is the last
        return uncoded_returns(value.elts[-1])
    if isinstance(value, ast.Call):
        name = value.func.attr if isinstance(value.func, ast.Attribute) else getattr(value.func, "id", "")
        return [] if name in CODED_BY | PASSED_ON else [value]
    return [value]


def test_every_refusal_function_answers_a_coded_refusal():
    found, missing = 0, []
    for rel, names in REFUSAL_FUNCTIONS.items():
        tree = ast.parse((REPO / rel).read_text(encoding="utf-8"))
        functions = [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name in names]
        assert {f.name for f in functions} == set(names), (rel, names)
        for function in functions:
            found += 1
            for node in ast.walk(function):
                if isinstance(node, ast.Return):
                    missing += [f"{rel}:{part.lineno} ({function.name})" for part in uncoded_returns(node.value)]
    assert found == 18, found
    assert not missing, f"these refusal functions answer a sentence with no code: {missing}"


@pytest.fixture
def session():
    global_registry.clear()
    manager = PluginManager(global_registry)
    for name in ("shell", "solid", "sketch", "query", "design"):  # the shell's Delete is a conflict's fix
        manager.load(f"jjcad.plugins.{name}", "builtin")
    yield Session(global_registry)
    manager.unload_all()
    global_registry.clear()


def run(session: Session, command: str, params: dict) -> dict:
    result = session.execute(command, params)
    assert result.ok, (command, result.error)
    return result.value


def line(session: Session, a, b) -> str:
    return run(session, "sketch.line", {"points": [{"at": list(a)}, {"at": list(b)}]})["added"][0]


def test_the_refusal_functions_give_their_own_codes():
    s = Sketch()
    s.add_line((0.0, 0.0), (20.0, 0.0))
    s.add_circle((40.0, 0.0), 5.0)
    s.add_constraint("fix", ["L1"])
    cases = {
        "sketch.pick.invalid": modify.fillet_pick_refusal(s, "L1.start"),
        "sketch.fixed": modify.extend_refusal(s, "L1", "end"),
        "sketch.mirror.invalid": mirror.mirror_line_refusal(s, "L1") or "",
    }
    assert code_of(mirror.mirror_line_refusal(s, "C1")) == "sketch.pick.invalid"
    assert code_of(scale.refusal(s, ["C1"], "C1.center", 0.0)) == "sketch.scale.invalid"
    assert code_of(move.refusal(s, [], move.MoveSpec())) == "sketch.pick.invalid"
    assert code_of(major_refusal("plenty", Unit.MM)[1]) == "viewer.grid.invalid"
    for code, words in cases.items():
        if words:
            assert code_of(words) == code and code in CATALOGUE, (code, words)


def test_a_fillet_on_two_lines_that_do_not_meet_names_its_fix_and_the_fix_is_one_undo_step(session):
    """The refused Fillet's error object names Extend to the corner; run, both lines go to where they cross, joined,
    as one undo step, and the fillet is then made."""
    run(session, "sketch.create", {"plane": "XY"})
    first, second = line(session, (0.0, -20.0), (20.0, -20.0)), line(session, (30.0, -15.0), (30.0, 10.0))
    picks = {"first": {"curve": first, "at": [15.0, -20.0]}, "second": {"curve": second, "at": [30.0, 0.0]}, "radius": 2}
    refused = session.execute("sketch.fillet", picks)
    assert not refused.ok and refused.error.code == "sketch.fillet.apart", refused.error
    assert refused.error.message.startswith("The lines do not meet: the fillet would touch"), refused.error.message
    (fix,) = refused.error.fixes
    assert fix.command == "sketch.extend" and fix.params["to"] in (first, second) and fix.label == "extend both lines to their corner", fix
    depth = session.undo.depth
    run(session, fix.command, dict(fix.params))
    sketch = session.active_sketch.sketch
    assert sketch.entities[first].end == pytest.approx((30.0, -20.0)) and sketch.entities[second].start == pytest.approx((30.0, -20.0))
    assert any(c.type == "coincident" and sorted(c.refs) == sorted([f"{first}.end", f"{second}.start"]) for c in sketch.constraints.values())
    assert session.undo.depth == depth + 1
    session.do_undo()
    sketch = session.active_sketch.sketch
    assert sketch.entities[first].end == pytest.approx((20.0, -20.0)) and sketch.entities[second].start == pytest.approx((30.0, -15.0))
    session.do_redo()
    assert session.execute("sketch.fillet", picks).ok


def test_extend_to_a_corner_refuses_parallel_lines_and_lines_that_meet(session):
    run(session, "sketch.create", {"plane": "XY"})
    a, b = line(session, (0.0, 0.0), (10.0, 0.0)), line(session, (0.0, 5.0), (10.0, 5.0))
    refused = session.execute("sketch.extend", {"curve": a, "end": "end", "to": b})
    assert refused.error.code == "sketch.pick.invalid" and refused.error.message == "The lines are parallel, so they have no corner to extend to", refused.error
    c, d = line(session, (40.0, 0.0), (50.0, 0.0)), line(session, (40.0, 0.0), (40.0, 10.0))  # they start at their corner
    refused = session.execute("sketch.extend", {"curve": c, "end": "start", "to": d})
    assert refused.error.code == "sketch.pick.invalid" and refused.error.message == "The lines already meet", refused.error


def test_extend_to_a_corner_takes_slanted_lines_there_says_what_it_did_and_removes_their_lengths(session):
    """The corner of a slanted line and a vertical one that both stop short of it: each goes on to it (the vertical
    one by its end), their length dimensions go, and the words name both lines and both dimensions; one undo step."""
    run(session, "sketch.create", {"plane": "XY"})
    a, b = line(session, (0.0, 0.0), (10.0, 5.0)), line(session, (30.0, -10.0), (30.0, -5.0))
    for ref in (a, b):
        run(session, "sketch.dimension", {"type": "distance", "refs": [f"{ref}.start", f"{ref}.end"]})
    done = run(session, "sketch.extend", {"curve": a, "end": "end", "to": b})
    assert done["message"] == "Extended the first line and the second line to the corner; removed d1 (11.18 mm) and d2 (5 mm)", done["message"]
    lines = session.active_sketch.sketch.entities
    assert lines[a].end == pytest.approx((30.0, 15.0)) and lines[b].end == pytest.approx((30.0, 15.0)) and lines[b].start == pytest.approx((30.0, -10.0))
    assert state_dump(session)["undo"]["labels"][-1] == "Extend (Sketch1)"


@pytest.mark.parametrize("order", ["the line that holds the corner first", "the other line first"])
def test_extend_to_a_corner_at_one_lines_own_end_moves_only_the_other_and_joins_the_two_ends(session, order):
    """The review's major 4: the corner at the end of the first line, which stays; the other line's start goes there and
    the two ends are joined end to end, whichever line is named first."""
    run(session, "sketch.create", {"plane": "XY"})
    a, b = line(session, (0.0, 0.0), (40.0, 0.0)), line(session, (40.0, 5.0), (40.0, 20.0))
    given = {"curve": a, "end": "end", "to": b} if order.startswith("the line") else {"curve": b, "end": "start", "to": a}
    run(session, "sketch.extend", given)
    sketch = session.active_sketch.sketch
    assert sketch.entities[a].end == pytest.approx((40.0, 0.0)) and sketch.entities[a].start == pytest.approx((0.0, 0.0))
    assert sketch.entities[b].start == pytest.approx((40.0, 0.0)) and sketch.entities[b].end == pytest.approx((40.0, 20.0))
    joins = [sorted(c.refs) for c in sketch.constraints.values() if c.type == "coincident"]
    assert joins == [sorted([f"{a}.end", f"{b}.start"])], joins


def test_extend_to_a_corner_refuses_one_line_twice_and_a_curve_that_is_not_a_line(session):
    run(session, "sketch.create", {"plane": "XY"})
    a = line(session, (0.0, 0.0), (10.0, 0.0))
    circle = run(session, "sketch.circle", {"points": [{"at": [30.0, 10.0]}, {"at": [35.0, 10.0]}]})["added"][0]
    same = session.execute("sketch.extend", {"curve": a, "end": "end", "to": a})
    assert (same.error.code, same.error.message) == ("sketch.pick.invalid", "Pick two different lines to extend to their corner"), same.error
    other = session.execute("sketch.extend", {"curve": a, "end": "end", "to": circle})
    assert (other.error.code, other.error.message) == ("sketch.pick.invalid", "Extend to a corner takes two lines"), other.error


def test_extend_to_a_corner_a_hundredth_beyond_a_long_line_takes_both_on_and_joins_them(session):
    """The review's major 5: a corner 0.005 mm past a 100 mm line's end is not on the line; both lines go on to it."""
    run(session, "sketch.create", {"plane": "XY"})
    a, b = line(session, (0.0, 0.0), (100.0, 0.0)), line(session, (100.005, 5.0), (100.005, 50.0))
    run(session, "sketch.extend", {"curve": a, "end": "end", "to": b})
    sketch = session.active_sketch.sketch
    assert sketch.entities[a].end == pytest.approx((100.005, 0.0), abs=1e-9) and sketch.entities[b].start == pytest.approx((100.005, 0.0), abs=1e-9)
    assert [sorted(c.refs) for c in sketch.constraints.values() if c.type == "coincident"] == [sorted([f"{a}.end", f"{b}.start"])]


def test_extend_to_a_corner_names_the_hold_it_takes_off_a_moved_end(session):
    """The review's major 3: an end held on a circle loses that hold when it goes on to the corner, and the words say
    so, as Extend's own do (decision 11)."""
    run(session, "sketch.create", {"plane": "XY"})
    a, b = line(session, (0.0, -20.0), (20.0, -20.0)), line(session, (30.0, -15.0), (30.0, 10.0))
    circle = run(session, "sketch.circle", {"points": [{"at": [20.0, -30.0]}, {"at": [30.0, -30.0]}]})["added"][0]
    hold = run(session, "sketch.constraint.coincident", {"refs": [f"{a}.end", circle]})["added"][0]
    done = run(session, "sketch.extend", {"curve": a, "end": "end", "to": b})
    assert hold not in session.active_sketch.sketch.constraints
    assert done["message"].startswith("Extended the first line and the second line to the corner; removed "), done["message"]


def test_a_dragged_pattern_copy_is_refused_with_its_own_code(session):
    """The review's major 2: ``pattern.drag_refusal``'s code reaches the command's error."""
    run(session, "sketch.create", {"plane": "XY"})
    run(session, "sketch.circle", {"points": [{"at": [0.0, 0.0]}, {"at": [5.0, 0.0]}]})
    made = run(session, "sketch.pattern.rectangular", {"items": ["C1"], "direction1": {"quantity": 2, "distance": 20}})
    copy = next(i for i in made["added"] if i in session.active_sketch.sketch.entities and i != "C1")
    refused = session.execute("sketch.drag", {"item": copy, "start": [20.0, 0.0], "path": [[25.0, 5.0]]})
    assert refused.error.code == "sketch.pattern.copy", refused.error


@pytest.mark.parametrize(
    ("command", "points", "extra"),
    [
        ("sketch.rectangle.3point", [(0.0, 0.0), (5e-7, 0.0), (0.0, 3.0)], {}),
        ("sketch.polygon.inscribed", [(0.0, 0.0), (5e-7, 0.0)], {"sides": 6}),
        ("sketch.polygon.edge", [(0.0, 0.0), (5e-7, 0.0), (0.0, 1.0)], {"sides": 6}),
        ("sketch.ellipse", [(0.0, 0.0), (10.0, 0.0), (0.0, 5e-7)], {}),  # the review's round 2: its half-axes are lines too
        ("sketch.ellipse", [(0.0, 0.0), (5e-7, 0.0), (0.0, 10.0)], {}),
    ],
)
def test_the_other_create_operations_refuse_a_side_shorter_than_the_join_as_their_places(session, command, points, extra):
    """The review's blocker, decision 342's "the other create operations": a side under the profile graph's join is
    refused as the places given, never as an edit the sketch could not solve."""
    run(session, "sketch.create", {"plane": "XY"})
    refused = session.execute(command, {"points": [{"at": list(p)} for p in points], **extra})
    assert not refused.ok and refused.error.code == "command.params.invalid", refused.error


def test_an_ellipse_whose_half_axis_is_just_over_the_join_is_made(session):
    """The other side of decision 342's limit for the Ellipse (the review's round 3, note 3): a half-axis of 2e-6 mm,
    over the profile graph's 1e-6, is made."""
    run(session, "sketch.create", {"plane": "XY"})
    made = run(session, "sketch.ellipse", {"points": [{"at": [0.0, 0.0]}, {"at": [10.0, 0.0]}, {"at": [0.0, 2e-6]}]})
    assert any(i.startswith("E") for i in made["added"]), made


def test_a_refusal_kept_as_text_keeps_its_code_and_fix_and_an_unknown_code_is_refused():
    fix = Fix("sketch.extend", {"curve": "L1", "end": "end", "to": "L2"}, "extend both lines to their corner")
    words = said("The lines do not meet", "sketch.fillet.apart", ids=["L1"], fixes=[fix])
    error = error_of(carry(SketchError(words), words))
    assert (error.code, error.message, error.ids, error.fixes, error.detail) == ("sketch.fillet.apart", "The lines do not meet", ("L1",), (fix,), "")
    assert worded_error(error) == "The lines do not meet" and fixes_of(worded_error(error)) == (fix,)
    with pytest.raises(ValueError, match=r"^'sketch\.nothing' is not a code of the error catalogue$"):
        said("words", "sketch.nothing")


def test_a_conflicting_constraint_offers_to_delete_the_one_it_conflicts_with(session):
    run(session, "sketch.create", {"plane": "XY"})
    one = line(session, (0.0, 0.0), (20.0, 0.5))
    held = run(session, "sketch.constraint.fix", {"refs": [one]})["added"][0]  # one Fix holds the whole line
    refused = session.execute("sketch.constraint.horizontal_vertical", {"refs": [one]})
    assert refused.error.code == "sketch.constraint.conflict" and refused.error.ids == (held,), refused.error
    (fix,) = refused.error.fixes
    assert (fix.command, fix.params) == ("edit.delete", {"items": [held]}), fix
    run(session, fix.command, dict(fix.params))
    assert held not in session.active_sketch.sketch.constraints
    assert session.execute("sketch.constraint.horizontal_vertical", {"refs": [one]}).ok
    # a conflict with a dimension: the fix makes it driven
    editor = session.active_sketch
    dimension = run(session, "sketch.dimension", {"type": "distance", "refs": [f"{one}.start", f"{one}.end"]})["dimension"]
    (driven,) = editor._conflict_fixes([dimension])
    assert (driven.command, driven.params) == ("sketch.toggle_driven", {"dimension": dimension}), driven
    assert editor._conflict_fixes([dimension, held]) == ()


def test_an_over_constraining_dimension_offers_to_be_created_driven(session):
    run(session, "sketch.create", {"plane": "XY"})
    one = line(session, (0.0, 0.0), (20.0, 0.0))
    run(session, "sketch.constraint.horizontal_vertical", {"refs": [one]})
    run(session, "sketch.dimension", {"type": "distance", "refs": [f"{one}.start", f"{one}.end"]})
    asked = {"type": "distance_x", "refs": [f"{one}.start", f"{one}.end"], "over_constrained": "refuse"}
    refused = session.execute("sketch.dimension", asked)
    assert refused.error.code == "sketch.dimension.over_constrained", refused.error
    (fix,) = refused.error.fixes
    assert fix.command == "sketch.dimension" and fix.params["driven"] is True and fix.label == "create it driven", fix
    made = run(session, fix.command, dict(fix.params))
    assert made["driven"] is True


def test_a_line_shorter_than_the_profile_graphs_join_is_refused_in_its_own_words(session):
    """Decision 342: a Line of 5e-7 mm (over the solver's 1e-7 limit, under the profile graph's 1e-6) given no zoom is
    refused with the Line's words, as the places given (``command.params.invalid``), never as an edit the sketch could not solve."""
    run(session, "sketch.create", {"plane": "XY"})
    refused = session.execute("sketch.line", {"points": [{"at": [0.0, 0.0]}, {"at": [5e-7, 0.0]}]})
    assert refused.error.code == "command.params.invalid" and refused.error.message == "Line: its two ends are too close together", refused.error
    assert fixes_of(refused.error.message) == ()


@pytest.mark.parametrize(
    ("command", "points", "values"),
    [
        ("sketch.line", [(0.0, 0.0), (10.0, 0.0)], {"length": "0.0000005"}),
        ("sketch.ellipse", [(0.0, 0.0), (10.0, 0.0), (0.0, 5.0)], {"major": "0.0000005"}),
    ],
)
def test_a_typed_size_under_the_lines_least_length_is_refused_as_given_never_in_the_rebuild(session, command, points, values):
    """Decision 342 for a script's typed size (S139 note 1, S140 note 2; item E23): places 10 mm apart with a typed
    Length or Major of 5e-7 mm, which drives the line after its places, are refused as the values given
    (``command.params.invalid``), never as a rebuild the sketch could not make (``sketch.edit.unsolved``)."""
    run(session, "sketch.create", {"plane": "XY"})
    refused = session.execute(command, {"points": [{"at": list(p)} for p in points], "values": values})
    assert not refused.ok and refused.error.code == "command.params.invalid", refused.error


def test_a_straight_slot_whose_sides_would_be_shorter_than_the_join_is_refused_as_its_places(session):
    """Decision 342, the other create operations: a straight slot's two sides are as long as its centres are apart, so
    centres 5e-7 mm apart are refused as the places given, never as an edit the sketch could not solve."""
    run(session, "sketch.create", {"plane": "XY"})
    refused = session.execute("sketch.slot", {"points": [{"at": [0.0, 0.0]}, {"at": [5e-7, 0.0]}, {"at": [5e-7, 3.0]}]})
    assert not refused.ok and refused.error.code == "command.params.invalid", refused.error
