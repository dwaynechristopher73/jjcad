"""Chunk 5 item 8: Scale through ``SketchEditor.scale`` and ``core.sketch.scale``, headless (reference 6.6; U21, U39;
P20; departure 41; spike I's method in ``core.sketch.relocate``). A scaled rectangle's lengths multiply by the
factor about the point with its H and V constraints kept, a plain dimension rescaled, an expression dimension
refused with its name, a link to the rest dropped and named only when the rest cannot follow (a joint to a fixed
outside line) and kept when it can (a free outside line follows) or when it still holds (a Parallel), the origin
accepted as the point, a factor of zero or less refused, an inch expression keeping its unit, a text's height
scaled, an offset group and a pattern scaled whole keeping their links, undo in one step. The dialog and the tool
on the real window are ``tests/ui/sketch/test_sketch_chunk5_scale.py``'s."""

from __future__ import annotations

import math

import pytest

from jjcad.core.sketch import Sketch
from jjcad.core.sketch import scale as sc
from jjcad.core.sketch.pattern import members
from jjcad.core.units import Unit
from tests.unit.sketch.conftest import rectangle
from tests.unit.sketch.test_constraints import make
from tests.unit.sketch.test_pattern import rect, the_pattern

IDS = ["L1", "L2", "L3", "L4"]


def square() -> Sketch:
    s = Sketch()
    rectangle(s, 10.0, 10.0, 20.0, 20.0)  # L1 bottom, L2 right, L3 top, L4 left; joints, two Horizontals, two Verticals
    return s


def test_a_scaled_rectangle_doubles_about_the_point_keeps_its_h_and_v_constraints_and_rescales_a_plain_dimension_in_one_undo_step():
    editor, session = make(square())
    width = editor.add_dimension("distance", ["L1.start", "L1.end"])
    assert width is not None and width.value == 20.0 and not width.driven
    before, pushed = editor.report.dof, len(session.pushed)
    assert editor.scale(IDS, "L1.start", 2.0), editor.message
    s = editor.sketch
    assert s.entities["L1"].start == (10.0, 10.0) and s.entities["L1"].end == (50.0, 10.0)  # about the corner: it stays
    assert s.entities["L3"].start == (50.0, 50.0) and s.entities["L3"].end == (10.0, 50.0)
    assert sorted(c.type for c in s.constraints.values()) == ["coincident"] * 4 + ["horizontal"] * 2 + ["vertical"] * 2  # every constraint among the selection kept
    assert s.dimensions[width.id].value == 40.0 and s.dimensions[width.id].expr == "40"  # a plain number rescaled (U39)
    assert editor.report.status == "ok" and editor.report.dof == before and editor.report.redundant == []
    assert editor.message == f"Scaled 4 objects by 2 about this line's start; rescaled {width.id} (40 mm)", editor.message
    assert len(session.pushed) == pushed + 1 and session.pushed[-1].label == "Scale (Sketch1)"  # one undo step
    session.pushed[-1].undo()
    params = editor.feature.params
    assert params["dimensions"][0]["value"] == 20.0 and next(e for e in params["entities"] if e["id"] == "L1")["end"] == [30.0, 10.0]


def test_an_expression_driven_dimension_among_the_selection_refuses_the_scale_naming_it_and_nothing_changes():
    editor, session = make(square())
    width = editor.add_dimension("distance", ["L1.start", "L1.end"])
    height = editor.add_dimension("distance", ["L2.start", "L2.end"])
    assert width is not None and height is not None
    assert editor.set_dimension_expression(height.id, f"{width.id} / 2"), editor.message
    before, pushed = editor.sketch.to_params(), len(session.pushed)
    assert not editor.scale(IDS, "L1.start", 2.0)
    assert editor.message == f"{height.id} is driven by the expression '{width.id} / 2'; make it a number or delete it before scaling"
    assert editor.sketch.to_params() == before and len(session.pushed) == pushed


def test_a_joint_to_a_fixed_outside_line_is_dropped_and_named_while_a_parallel_to_the_rest_and_a_driven_dimension_stay():
    editor, _session = make(square())
    s = editor.sketch
    s.add_line((40.0, -10.0), (20.0, 30.0))  # L5, outside and fixed; it passes through the corner (30, 10)
    s.add_constraint("fix", ["L5"])
    s.add_constraint("coincident", ["L1.end", "L5"])  # the corner held on it: breaks when the corner moves and L5 cannot
    s.add_line((40.0, 30.0), (60.0, 30.0))  # L6, outside and free
    s.add_constraint("parallel", ["L1", "L6"])  # holds under a scale: kept
    editor.commit("Test geometry")
    gap = editor.add_dimension("distance", ["L3.start", "L6.end"], driven=True)
    angle = editor.add_dimension("angle", ["L1", "L2"])
    assert gap is not None and angle is not None and gap.driven
    assert editor.scale(IDS, "L4.start", 0.5), editor.message
    s = editor.sketch
    assert s.entities["L1"].end == (20.0, 20.0) and s.entities["L4"].start == (10.0, 30.0)
    assert not any(c.type == "coincident" and "L5" in c.refs for c in s.constraints.values())  # dropped (U39, as Rotate drops what forbids)
    assert any(c.type == "parallel" for c in s.constraints.values()) and any(c.type == "fix" for c in s.constraints.values())  # kept: it holds; the rest's own Fix is never dropped
    assert gap.id in s.dimensions and angle.id in s.dimensions and s.dimensions[angle.id].value == 90.0  # a driven dimension holds nothing; an angle is unchanged
    assert s.entities["L5"].start == (40.0, -10.0) and s.entities["L6"].start == (40.0, 30.0)  # the rest untouched
    assert editor.message.startswith("Scaled 4 objects by 0.5 about this line's start; removed the Coincident constraint"), editor.message
    assert gap.id not in editor.message


def test_a_joint_to_a_free_outside_line_is_kept_and_the_line_follows_the_scaled_corner():
    editor, _session = make(square())
    s = editor.sketch
    s.add_line((40.0, -10.0), (30.0, 10.0))  # L5, outside and free, its end on the corner
    s.add_constraint("coincident", ["L5.end", "L1.end"], badge=False)
    editor.commit("Test geometry")
    assert editor.scale(IDS, "L4.start", 0.5), editor.message
    s = editor.sketch
    assert s.entities["L1"].end == (20.0, 20.0)
    assert any(c.type == "coincident" and "L5.end" in c.refs for c in s.constraints.values())  # kept: the rest can follow (6.7)
    assert math.dist(s.entities["L5"].end, (20.0, 20.0)) < 1e-6 and math.dist(s.entities["L5"].start, (40.0, -10.0)) < 1e-6
    assert editor.report.status == "ok" and "removed" not in editor.message


def line_and_tangent_arc(turn: str) -> Sketch:
    """The explore pass's finding 4 (X15): L1 along y = 7.086 to A1's top, A1 (R12) turning right from there (as the
    tangent-arc tools keep it) round to -204.4 degrees, or its counter-clockwise twin ending there; L1 Horizontal,
    joined to A1 and tangent to it."""
    s = Sketch()
    s.add_line((-29.722, 7.086), (10.146, 7.086))  # L1
    a0, a1 = (90.0, -204.4) if turn == "right" else (-204.4, 90.0)
    s.add_arc((10.146, -4.914), 12.0, math.radians(a0), math.radians(a1))  # A1
    s.add_constraint("horizontal", ["L1"])
    s.add_constraint("coincident", ["L1.end", "A1.start" if turn == "right" else "A1.end"], badge=False)
    s.add_constraint("tangent", ["L1", "A1"])
    return s


@pytest.mark.parametrize("depth", [1, 2], ids=["offset", "offset-of-the-offset"])
@pytest.mark.parametrize("turn", ["right", "left"])
def test_a_free_outside_lines_joint_is_kept_when_the_line_is_also_an_offset_source(turn, depth):
    """X15 (finding 4; KB 7.16: a joint to a free outside line "is kept and that line's end follows"): with the chain
    offset 2 mm, Scale of A1 alone by 0.5 about the origin removed the joint, the Offset link and its dimension, L1
    left 5 mm past A1's joint: the link's form is read from positions and the held solve met A1 moved, its copy A2
    left behind. Now the joint, the link and its dimension stay, L1 follows A1 and the copies follow their sources,
    the dof unchanged; with the copy chain offset again (the review's major), A2's own copy A3 follows too."""
    editor, _session = make(line_and_tangent_arc(turn))
    assert editor.offset("L1", 2.0, -1, "one", "2"), editor.message  # L2 and A2, 2 mm out, the link and d1
    if depth == 2:
        assert editor.offset("L2", 2.0, -1, "one", "2"), editor.message  # L3 and A3, 2 mm further out, a second link
    dof = editor.report.dof
    assert editor.scale(["A1"], "origin", 0.5), editor.message
    assert editor.message == "Scaled this arc by 0.5 about the sketch origin", editor.message
    s = editor.sketch
    joint = "A1.start" if turn == "right" else "A1.end"
    assert any(c.type == "coincident" and sorted(c.refs) == sorted(["L1.end", joint]) for c in s.constraints.values())
    assert sum(c.type == "offset" for c in s.constraints.values()) == depth and [d.value for d in s.dimensions.values()] == [2.0] * depth
    assert math.dist(s.entities["L1"].end, s.point(joint)) < 1e-6 and abs(s.entities["L1"].end[1] - 3.543) < 1e-6
    a1, a2 = s.entities["A1"], s.entities["A2"]
    assert math.dist(a2.center, a1.center) < 1e-6 and abs(a2.radius - (a1.radius + 2.0)) < 1e-6  # the copy follows its source
    assert abs(s.entities["L2"].start[1] - (s.entities["L1"].start[1] + 2.0)) < 1e-6
    assert editor.report.status == "ok" and editor.report.dof == dof and editor.report.redundant == []


def test_the_origin_is_accepted_as_the_point_and_a_join_to_it_is_kept_while_a_bad_factor_is_refused():
    editor, _session = make(Sketch())
    editor.sketch.add_line((0.0, 0.0), (10.0, 5.0))  # L1
    editor.sketch.add_constraint("coincident", ["L1.start", "origin"], badge=False)
    editor.sketch.add_circle((20.0, 0.0), 3.0)  # C1
    editor.commit("Test geometry")
    assert editor.scale(["L1", "C1"], "origin", 3.0), editor.message
    s = editor.sketch
    assert s.entities["L1"].end == (30.0, 15.0) and s.entities["C1"].center == (60.0, 0.0) and s.entities["C1"].radius == 9.0
    assert any(c.type == "coincident" and "origin" in c.refs for c in s.constraints.values())  # the origin is the fixed point of the map
    assert editor.message == "Scaled 2 objects by 3 about the sketch origin", editor.message
    for factor in (0.0, -2.0):
        assert not editor.scale(["L1"], "origin", factor) and editor.message == "The scale factor must be more than zero"
    assert sc.refusal(s, ["L1"], None, 2.0) == "Pick the point to scale about"
    assert sc.refusal(s, [], "origin", 2.0) == "Select the entities to scale"


def test_a_dimension_typed_in_inches_keeps_its_unit_and_a_text_scales_its_height():
    editor, _session = make(Sketch())
    editor.session.document.display_unit = Unit.INCH
    editor.sketch.add_line((0.0, 0.0), (25.4, 0.0))  # L1, 1 in
    editor.sketch.add_text((0.0, 10.0), (20.0, 15.0), "JJ")  # T1
    editor.commit("Test geometry")
    d = editor.add_dimension("distance", ["L1.start", "L1.end"])
    assert d is not None and editor.set_dimension_expression(d.id, "1 in"), editor.message
    assert editor.scale(["L1", "T1"], "L1.start", 2.0), editor.message
    s = editor.sketch
    assert s.dimensions[d.id].expr == "2 in" and s.dimensions[d.id].value == pytest.approx(50.8)
    assert s.entities["T1"].settings["height"] == pytest.approx(10.0) and math.dist(s.entities["T1"].opposite, (40.0, 30.0)) < 1e-9


def test_an_offset_group_and_a_pattern_scaled_whole_keep_their_links_with_the_distances_scaled():
    editor, _session = make(square())
    assert editor.offset("L1", 5.0, 1, "one", "5"), editor.message
    s = editor.sketch
    link = next(c for c in s.constraints.values() if c.type == "offset")
    copies = [i for i in s.entities if i not in IDS]
    distance = next(d for d in s.dimensions.values() if link.id in d.refs)
    dof = editor.report.dof
    assert editor.scale([*IDS, *copies], "L1.start", 2.0), editor.message
    s = editor.sketch
    assert link.id in s.constraints and s.constraints[link.id].params["distance"] == pytest.approx(10.0)
    assert s.dimensions[distance.id].value == pytest.approx(10.0) and s.dimensions[distance.id].expr == "10"
    assert editor.report.status == "ok" and editor.report.dof == dof and "removed" not in editor.message
    editor, _session = make(Sketch())
    editor.sketch.add_circle((10.0, 5.0), 4.0)  # C1
    editor.commit("Test geometry")
    assert editor.pattern("rectangular", ["C1"], rect(q1=3, q2=1, d1=20.0, d2=15.0)), editor.message
    s = editor.sketch
    pattern = the_pattern(s)
    copies = [c for _index, ids in members(pattern)[1] for c in ids]
    dof = editor.report.dof
    assert editor.scale(["C1", *copies], "C1.center", 2.0), editor.message
    s = editor.sketch
    assert s.constraints[pattern.id].params["direction1"]["distance"] == pytest.approx(40.0)
    assert sorted(round(s.entities[c].center[0], 6) for c in copies) == [50.0, 90.0] and all(s.entities[c].radius == pytest.approx(8.0) for c in copies)
    assert editor.report.status == "ok" and editor.report.dof == dof and "removed" not in editor.message


def test_a_pattern_copy_selected_without_its_seed_is_refused_pointing_to_the_seed_and_nothing_changes():
    """Decision 79 (U77; the explore pass's row 5): the pattern drives its copies from the seed (decision 18), so
    Scale with a copy selected without its seed is refused with a plain message that points to the seed; before, the
    seed and every copy were resized and the message named one circle. With the seed among the selection the
    pattern scales whole (the test above)."""
    editor, session = make(Sketch())
    editor.sketch.add_circle((10.0, 5.0), 4.0)  # C1, the seed
    editor.commit("Test geometry")
    assert editor.pattern("rectangular", ["C1"], rect(q1=3, q2=1, d1=20.0, d2=15.0)), editor.message
    copies = [c for _index, ids in members(the_pattern(editor.sketch))[1] for c in ids]
    before, pushed = editor.sketch.to_params(), len(session.pushed)
    assert not editor.scale([copies[0]], f"{copies[0]}.center", 2.0)
    assert editor.message == "This circle is a pattern copy, driven by its seed: scale the seed to change every copy", editor.message
    assert editor.sketch.to_params() == before and len(session.pushed) == pushed
    assert editor.scale_refusal([copies[0], copies[1]], "C1.center", 2.0).startswith("The first circle is a pattern copy, driven by its seed")
    assert editor.scale_refusal(["C1", copies[0]], "C1.center", 2.0) == ""  # the seed with a copy: allowed


def held_source() -> tuple:
    """L2 offset from L1 by 3 mm (a copy, 40 mm long), L1's start joined to a fixed point and its length held at 40, free
    to turn: a scaled or turned L2 cannot keep its link."""
    s = Sketch()
    s.add_line((0.0, 0.0), (40.0, 0.0))
    s.add_point((0.0, 0.0))
    s.add_point((10.0, -50.0))  # P2, what it is scaled and turned about
    s.add_constraint("fix", ["P1"])
    s.add_constraint("coincident", ["L1.start", "P1"])
    editor, session = make(s)
    assert editor.add_dimension("distance", ["L1.start", "L1.end"]) is not None
    assert editor.offset("L1", 3.0, 1), editor.message
    return editor, session


@pytest.mark.parametrize("change", ["scale", "rotate"])
def test_what_a_dropped_offset_link_had_taken_along_goes_back_where_it_stood(change):
    """Item E29 (c) (Q30, the random-order run's seed 194772): the source of a scaled copy is moved along before the solve,
    so that the link can be met; where the solve cannot keep the link and drops it, the source was left where it had been
    taken, and the commit's own solve brought it back turned (or, in the seed, could not)."""
    from jjcad.core.sketch.move import MoveSpec

    editor, session = held_source()
    source, pushed = editor.sketch.entities["L1"].to_dict(), len(session.pushed)
    if change == "scale":
        assert editor.scale(["L2"], "P2", 2.0), editor.message
        assert math.dist(*editor.sketch.entities["L2"].points().values()) == pytest.approx(80.0)
    else:
        assert editor.move(["L2"], MoveSpec("rotate", angle=math.radians(70.0), pivot_ref="P2")), editor.message
    assert not [c for c in editor.sketch.constraints.values() if c.type == "offset"], editor.message
    now = editor.sketch.entities["L1"].to_dict()
    assert now["start"] == pytest.approx(source["start"], abs=1e-9) and now["end"] == pytest.approx(source["end"], abs=1e-9), (source, now)
    assert len(session.pushed) == pushed + 1
