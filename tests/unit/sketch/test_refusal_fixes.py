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


def test_a_straight_slot_whose_sides_would_be_shorter_than_the_join_is_refused_as_its_places(session):
    """Decision 342, the other create operations: a straight slot's two sides are as long as its centres are apart, so
    centres 5e-7 mm apart are refused as the places given, never as an edit the sketch could not solve."""
    run(session, "sketch.create", {"plane": "XY"})
    refused = session.execute("sketch.slot", {"points": [{"at": [0.0, 0.0]}, {"at": [5e-7, 0.0]}, {"at": [5e-7, 3.0]}]})
    assert not refused.ok and refused.error.code == "command.params.invalid", refused.error
