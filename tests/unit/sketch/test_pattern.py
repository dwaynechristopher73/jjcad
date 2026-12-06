"""Chunk 5 item 7: Rectangular Pattern and Circular Pattern through ``SketchEditor.pattern`` and
``core.sketch.pattern``, headless (reference 7, 14.13; U36, U38, U55 to U57, U60 to U63; decisions 2, 3, 18 to 21
and 26 to 31; departure 43). The copies at their places with the seed's dof alone, a dragged seed moving every copy
and a dragged copy refused (decision 93), a dimension on the seed changing every copy and one on a copy created driven always, a constraint
on a copy judged as any other, Symmetric with an odd and an even Quantity, Extent and Spacing, an edit through the
badge keeping the IDs that stay, the badge or a member deleted freeing the rest, suppression, Full / Angle /
Symmetric over the Total Angle, a perpendicular Direction 2, a negative Distance, a seed point on the centre, the
opening values, the origin as the centre, the cap, undo in one step, the badges' places and the 10 x 10 timing. The
solver's forms are solver cases 167 to 176 (``cases/_make_chunk5_pattern_cases.py``); the dialogs and the tools on
the real window are ``tests/ui/sketch/test_sketch_chunk5_pattern.py``'s."""

from __future__ import annotations

import dataclasses
import math
import os
import time
from pathlib import Path

import pytest

from jjcad.core.sketch import Sketch
from jjcad.core.sketch.badges import badge_anchors
from jjcad.core.sketch.constraints import spec_by_type
from jjcad.core.sketch.editor import SketchEditor
from jjcad.core.sketch.model import SketchError
from jjcad.core.sketch.pattern import MAX_COPIED_POINTS, default_params, members, pattern_copies, pattern_entities
from jjcad.core.sketch.solve import build_backend
from tests.unit.sketch.conftest import rectangle
from tests.unit.sketch.test_constraints import make

RUNNER = bool(os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI"))
MAX_PATTERN_S = 1.0 if RUNNER else 0.250  # a 10 x 10 pattern of a circle, solve plus both diagnoses: 53 ms on this PC (spike J's raw form 11 to 17 ms)
OUTPUT = Path(__file__).resolve().parents[3] / "test-output" / "sketch_pattern.txt"


def rect(q1=3, q2=2, d1=20.0, d2=15.0, distance_type="spacing", line1=None, line2=None, sym1=False, sym2=False, suppressed=()):
    p = default_params("rectangular")
    p["distance_type"] = distance_type
    p["direction1"].update(quantity=q1, distance=d1, line=line1, symmetric=sym1)
    p["direction2"].update(quantity=q2, distance=d2, line=line2, symmetric=sym2)
    p["suppressed"] = [list(i) for i in suppressed]
    return p


def circ(q=6, spacing="full", angle=math.radians(90.0), center="origin"):
    p = default_params("circular")
    p.update(quantity=q, spacing=spacing, angle=angle, center=center)
    return p


def circle_sketch() -> Sketch:
    s = Sketch()
    s.add_circle((10.0, 5.0), 4.0)  # C1
    return s


def the_pattern(sketch: Sketch):
    return next(c for c in sketch.constraints.values() if c.type == "pattern")


def centres(sketch: Sketch, constraint) -> dict:
    return {tuple(index) if isinstance(index, list) else index: sketch.entities[ids[0]].center for index, ids in members(constraint)[1]}


def test_a_3_x_2_pattern_of_a_circle_solves_with_the_seeds_dof_and_a_dragged_seed_moves_every_copy():
    editor, session = make(circle_sketch())
    before = editor.report.dof
    assert editor.pattern("rectangular", ["C1"], rect()), editor.message
    s = editor.sketch
    link = the_pattern(s)
    assert centres(s, link) == {(1, 0): (30.0, 5.0), (2, 0): (50.0, 5.0), (0, 1): (10.0, 20.0), (1, 1): (30.0, 20.0), (2, 1): (50.0, 20.0)}
    assert editor.report.status == "ok" and editor.report.dof == before == 3 and editor.report.redundant == []  # a pattern adds no freedom (decision 19)
    assert all(s.entities[c].radius == 4.0 for _i, (c,) in members(link)[1])
    assert len(session.pushed) == 1 and session.pushed[0].label == "Rectangular Pattern (Sketch1)"  # one undo step
    assert editor.message == "Made 5 copies of this circle in a rectangular pattern", editor.message
    copy = members(link)[1][3][1][0]  # (1, 1)
    editor.begin_drag("C1.center", (10.0, 5.0))
    editor.drag_to((17.0, 9.0))
    editor.end_drag()
    s = editor.sketch
    assert math.dist(s.entities["C1"].center, (17.0, 9.0)) < 1e-6
    assert math.dist(s.entities[copy].center, (37.0, 24.0)) < 1e-6  # the copy followed its seed (U56)
    assert math.dist(s.entities[members(the_pattern(s))[1][4][1][0]].center, (57.0, 24.0)) < 1e-6  # and the whole pattern


def test_a_quantity_of_a_billion_is_refused_by_the_cap_with_no_list_of_its_instances():
    """F4's review: 1e9 in a Quantity listed a billion instances on the keystroke that typed it, and the window froze."""
    editor, _session = make(circle_sketch())
    why = editor.pattern_refusal("rectangular", ["C1"], rect(q1=10**9, q2=1))
    assert "999999999 copies" in why and "JJ CAD allows about" in why, why
    params = default_params("circular", "mm")
    why = editor.pattern_refusal("circular", ["C1"], dict(params, center="origin", quantity=10**9))
    assert "999999999 copies" in why, why


def test_a_drag_on_a_pattern_copy_by_its_body_or_a_point_is_refused_with_words_pointing_to_the_seed_and_the_seed_goes():
    """Decision 93 (U77): the copy changes only through its seed, as Scale and Move/Copy refuse it."""
    editor, _session = make(circle_sketch())
    assert editor.pattern("rectangular", ["C1"], rect()), editor.message
    copy = members(the_pattern(editor.sketch))[1][3][1][0]
    words = "is a pattern copy, driven by its seed: drag the seed to change every copy"
    for item in (copy, f"{copy}.center", f"{copy}#t0"):
        assert editor.drag_refusal(item).endswith(words), item
        with pytest.raises(SketchError, match="drag the seed"):
            editor.begin_drag(item, (30.0, 20.0))
    assert editor.drag_refusal("C1") == "" and editor.drag_refusal("C1.center") == ""


def test_a_dimension_on_the_seed_changes_every_copy_and_one_on_a_copy_is_driven_always_while_a_constraint_on_a_copy_is_judged_as_any_other():
    editor, _session = make(circle_sketch())
    assert editor.pattern("rectangular", ["C1"], rect()), editor.message
    copies = [c for _i, (c,) in members(the_pattern(editor.sketch))[1]]
    seed_radius = editor.add_dimension("radius", ["C1"])
    assert seed_radius is not None and not seed_radius.driven
    assert editor.set_dimension_expression(seed_radius.id, "6")
    assert all(abs(editor.sketch.entities[c].radius - 6.0) < 1e-9 for c in copies)  # decision 2: the copies follow the seed
    on_copy = editor.add_dimension("radius", [copies[0]])
    assert on_copy is not None and on_copy.driven and editor.message == SketchEditor.PATTERN_DRIVEN_MESSAGE.format(id=on_copy.id)  # decision 18 (U55)
    assert on_copy.value == pytest.approx(6.0)
    asked: list[bool] = []
    distance = editor.add_dimension("distance", [f"{copies[0]}.center", f"{copies[1]}.center"], confirm_driven=lambda: asked.append(True) or True)
    assert distance is not None and distance.driven and asked == [True]  # through the warning, the UI's way
    assert pattern_copies(editor.sketch) == {c: the_pattern(editor.sketch).id for c in copies}
    before = editor.report.dof
    assert editor.add_constraint(spec_by_type("fix"), [f"{copies[0]}.center"])  # a constraint on a copy is allowed
    assert editor.report.dof == before - 2 and editor.report.redundant == []
    assert not editor.add_constraint(spec_by_type("concentric"), [copies[1], copies[2]])  # two copies 20 mm apart: refused as any conflict is
    assert "cannot be added" in editor.message, editor.message


def test_symmetric_with_an_odd_and_an_even_quantity_extent_and_spacing():
    editor, _session = make(circle_sketch())
    assert editor.pattern("rectangular", ["C1"], rect(3, 4, 30.0, 30.0, "extent", sym1=True, sym2=True)), editor.message
    link = the_pattern(editor.sketch)
    indices = sorted(tuple(i) for i, _ids in members(link)[1])
    assert indices == sorted((i, j) for i in (-1, 0, 1) for j in (-1, 0, 1, 2) if (i, j) != (0, 0))  # odd: centred; even: the extra copy on the positive side (U57)
    at = centres(editor.sketch, link)
    assert at[(-1, 0)] == pytest.approx((-5.0, 5.0)) and at[(1, 0)] == pytest.approx((25.0, 5.0))  # Extent 30 over 3: a 15 step
    assert at[(0, -1)] == pytest.approx((10.0, -5.0)) and at[(0, 2)] == pytest.approx((10.0, 25.0))  # Extent 30 over 4: a 10 step
    editor2, _s2 = make(circle_sketch())
    assert editor2.pattern("rectangular", ["C1"], rect(3, 1, 30.0, 0.0, "spacing", sym1=True)), editor2.message
    assert centres(editor2.sketch, the_pattern(editor2.sketch)) == {(-1, 0): (-20.0, 5.0), (1, 0): (40.0, 5.0)}  # Spacing: the gap between neighbours


def test_an_edit_through_the_badge_keeps_the_ids_of_the_copies_that_stay_and_names_what_a_removed_copy_took():
    editor, session = make(circle_sketch())
    assert editor.pattern("rectangular", ["C1"], rect()), editor.message
    link = the_pattern(editor.sketch)
    old = {tuple(i): ids[0] for i, ids in members(link)[1]}
    gone = editor.add_dimension("radius", [old[(2, 0)]])  # a driven dimension on the copy that will go
    assert gone is not None
    assert editor.edit_pattern(link.id, rect(2, 3, 25.0, 15.0)), editor.message
    s = editor.sketch
    link = the_pattern(s)
    new = {tuple(i): ids[0] for i, ids in members(link)[1]}
    assert new[(1, 0)] == old[(1, 0)] and new[(0, 1)] == old[(0, 1)] and new[(1, 1)] == old[(1, 1)]  # kept their IDs (decision 21)
    assert old[(2, 0)] not in s.entities and old[(2, 1)] not in s.entities and gone.id not in s.dimensions
    assert new[(0, 2)] not in old.values() and new[(1, 2)] not in old.values()  # new copies, new IDs
    assert s.entities[new[(1, 0)]].center == (35.0, 5.0) and s.entities[new[(1, 2)]].center == (35.0, 35.0)
    assert editor.report.status == "ok" and editor.report.dof == 3 and editor.report.redundant == []
    assert editor.message.startswith("Changed the rectangular pattern: 3 copies kept, 2 added, 2 removed; removed") and gone.id in editor.message
    assert session.pushed[-1].label == "Edit Pattern (Sketch1)"


def test_deleting_the_badge_a_copy_or_the_seed_removes_the_pattern_and_leaves_the_other_copies_free():
    for victim in ("badge", "copy", "seed"):
        editor, _session = make(circle_sketch())
        assert editor.pattern("rectangular", ["C1"], rect()), editor.message
        link = the_pattern(editor.sketch)
        copies = [c for _i, (c,) in members(link)[1]]
        editor.set_selection([link.id if victim == "badge" else copies[0] if victim == "copy" else "C1"])
        editor.delete_selection()
        s = editor.sketch
        assert not [c for c in s.constraints.values() if c.type == "pattern"]  # the pattern goes (U36)
        left = [c for c in copies if c in s.entities]
        assert len(left) == (5 if victim != "copy" else 4) and ("C1" in s.entities) == (victim != "seed")
        assert editor.report.status == "ok" and editor.report.dof == 3 * (len(left) + (1 if victim != "seed" else 0))  # free geometry


def test_suppression_removes_one_copy_and_unticking_brings_it_back():
    editor, _session = make(circle_sketch())
    assert editor.pattern("rectangular", ["C1"], rect(suppressed=[(2, 1)])), editor.message
    link = the_pattern(editor.sketch)
    assert sorted(tuple(i) for i, _ids in members(link)[1]) == [(0, 1), (1, 0), (1, 1), (2, 0)] and link.params["suppressed"] == [[2, 1]]
    assert editor.edit_pattern(link.id, {**link.params, "suppressed": [[1, 0]]}), editor.message
    s = editor.sketch
    link = the_pattern(s)
    at = centres(s, link)
    assert (1, 0) not in at and at[(2, 1)] == (50.0, 20.0)  # (2, 1) back, (1, 0) gone
    assert editor.report.dof == 3 and editor.report.redundant == []


def test_full_angle_and_symmetric_place_the_copies_over_the_total_angle_and_a_negative_angle_turns_the_other_way():
    def angles(q, spacing, angle):
        editor, _session = make(Sketch())
        editor.sketch.add_circle((30.0, 0.0), 5.0)
        assert editor.pattern("circular", ["C1"], circ(q, spacing, angle)), editor.message
        link = the_pattern(editor.sketch)
        assert editor.report.dof == 3 and editor.report.redundant == []
        return {index: round(math.degrees(math.atan2(c[1], c[0])), 6) for index, c in centres(editor.sketch, link).items()}

    assert angles(6, "full", 0.0) == {1: 60.0, 2: 120.0, 3: 180.0, 4: -120.0, 5: -60.0}
    assert angles(3, "angle", math.radians(90.0)) == {1: 45.0, 2: 90.0}  # the Total Angle is the whole span (decision 27)
    assert angles(3, "symmetric", math.radians(90.0)) == {-1: -45.0, 1: 45.0}
    assert angles(4, "symmetric", math.radians(90.0)) == {-1: -30.0, 1: 30.0, 2: 60.0}  # an even Quantity: the extra copy on the positive side
    assert angles(3, "angle", math.radians(-90.0)) == {1: -45.0, 2: -90.0}  # a negative angle reverses the direction


def test_an_arcs_copies_turn_with_their_angles_and_stay_put_on_the_solve():
    """An arc's absolute angles are tied one turn on (wrapped as the copy carries them): a free solve moves nothing."""
    editor, _session = make(Sketch())
    editor.sketch.add_arc((30.0, 0.0), 5.0, 0.3, 2.0)  # A1
    assert editor.pattern("circular", ["A1"], circ(3)), editor.message
    s = editor.sketch
    link = the_pattern(s)
    placed = {c: (s.entities[c].start, s.entities[c].end) for _i, (c,) in members(link)[1]}
    seed_start = (30.0 + 5.0 * math.cos(0.3), 5.0 * math.sin(0.3))
    turn = 4 * math.pi / 3  # the second copy, two steps of a third of a turn on
    turned = (seed_start[0] * math.cos(turn) - seed_start[1] * math.sin(turn), seed_start[0] * math.sin(turn) + seed_start[1] * math.cos(turn))
    assert placed[members(link)[1][1][1][0]][0] == pytest.approx(turned, abs=1e-9)
    report = editor.solve()
    assert report.status == "ok" and report.dof == 5 and report.redundant == []
    for copy, (start, end) in placed.items():
        assert math.dist(s.entities[copy].start, start) < 1e-9 and math.dist(s.entities[copy].end, end) < 1e-9, copy
    assert math.dist(s.entities["A1"].start, (30.0 + 5.0 * math.cos(0.3), 5.0 * math.sin(0.3))) < 1e-9


def test_direction_2_is_perpendicular_to_a_picked_direction_1_line_and_a_negative_distance_goes_the_other_way():
    editor, _session = make(circle_sketch())
    editor.sketch.add_line((0.0, -10.0), (30.0, 5.0))  # L1, a free line
    before = editor.solve().dof
    assert editor.pattern("rectangular", ["C1"], rect(2, 2, 20.0, 15.0, line1="L1")), editor.message
    at = centres(editor.sketch, the_pattern(editor.sketch))
    u = (30.0 / math.hypot(30.0, 15.0), 15.0 / math.hypot(30.0, 15.0))
    assert at[(1, 0)] == pytest.approx((10.0 + 20.0 * u[0], 5.0 + 20.0 * u[1]))
    assert at[(0, 1)] == pytest.approx((10.0 - 15.0 * u[1], 5.0 + 15.0 * u[0]))  # perpendicular (decision 26)
    assert editor.report.dof == before == 7 and editor.report.redundant == []  # the line's four freedoms, the circle's three
    editor.begin_drag("L1.end", (30.0, 5.0))
    editor.drag_to((30.0, 20.0))  # turn the direction line: the pattern turns with it
    editor.end_drag()
    at = centres(editor.sketch, the_pattern(editor.sketch))
    line = editor.sketch.entities["L1"]
    v = (line.end[0] - line.start[0], line.end[1] - line.start[1])
    n = math.hypot(*v)
    assert at[(1, 0)] == pytest.approx((editor.sketch.entities["C1"].center[0] + 20.0 * v[0] / n, editor.sketch.entities["C1"].center[1] + 20.0 * v[1] / n), abs=1e-6)
    editor2, _s2 = make(circle_sketch())
    assert editor2.pattern("rectangular", ["C1"], rect(3, 1, -20.0, 0.0)), editor2.message
    assert centres(editor2.sketch, the_pattern(editor2.sketch)) == {(1, 0): (-10.0, 5.0), (2, 0): (-30.0, 5.0)}  # decision 31 (U62)


@pytest.mark.parametrize("hair", [-5e-13, 5e-13])
def test_a_rectangular_patterns_leg_angles_start_where_their_turn_puts_them_on_a_line_pointing_the_minus_x_way(hair):
    # the random-order run's seed 187655 (session PP19, item E5f's deep step): a Direction 1 line along minus x reads
    # pi; a copy a hair below it gives its leg -pi. The leg's angle started at its own atan2 while its fixed turn from
    # the line was wrapped to (-pi, pi], so the two stood 2 pi apart at the load: a solved sketch read back from its
    # params did not solve again and the commit safety net refused the next edit (an Offset). Every Direction 2 leg of
    # a pattern on a minus-x line stood a whole turn out the same way (its leg -pi/2, its turn wrapped to pi/2), so both
    # hairs fail without the fix (the review's note)
    editor, _session = make(circle_sketch())
    editor.sketch.add_line((10.0, 0.0), (-10.0, 0.0))  # L1, along minus x: its angle is pi
    assert editor.pattern("rectangular", ["C1"], rect(3, 2, 20.0, 8.0, line1="L1", sym1=True)), editor.message
    sketch = Sketch.from_params(editor.sketch.to_params())
    for _index, ids in members(the_pattern(sketch))[1]:
        copy = sketch.entities[ids[0]]
        sketch.entities[ids[0]] = dataclasses.replace(copy, center=(copy.center[0], copy.center[1] + hair))
    backend = build_backend(sketch)
    worst = backend.worst_residual()
    assert worst < 1e-9, f"the pattern's equations at its load: the worst error is {worst} (2 pi is a leg's angle a whole turn from its line's)"


def test_a_seed_point_on_the_centre_is_joined_to_its_copies_points_there_and_the_origin_is_accepted_as_the_centre():
    editor, _session = make(Sketch())
    editor.sketch.add_line((0.0, 0.0), (20.0, 0.0))  # L1, a spoke
    editor.sketch.add_constraint("coincident", ["L1.start", "origin"], badge=False)
    assert editor.pattern("circular", ["L1"], circ(4, center="origin")), editor.message
    s = editor.sketch
    link = the_pattern(s)
    copies = [ids[0] for _i, ids in members(link)[1]]
    joints = [c for c in s.constraints.values() if c.type == "coincident" and c.refs[0] == "L1.start" and c.refs[1] in {f"{c2}.start" for c2 in copies}]
    assert len(joints) == 3 and not any(j.badge for j in joints)  # the copy's start joined to the seed's at the centre (decision 29, U61)
    assert s.entities[copies[0]].end == pytest.approx((0.0, 20.0)) and s.entities[copies[1]].end == pytest.approx((-20.0, 0.0))
    assert editor.report.status == "ok" and editor.report.dof == 2 and editor.report.redundant == []


def test_the_dialogs_open_with_the_decided_values():
    r = default_params("rectangular")
    assert r["distance_type"] == "extent" and r["direction1"] == {"line": None, "quantity": 3, "distance": 10.0, "symmetric": False} == r["direction2"]
    assert default_params("rectangular", "in")["direction1"]["distance"] == 12.7  # 0.5 in
    c = default_params("circular")
    assert c["spacing"] == "full" and c["quantity"] == 3 and c["angle"] == pytest.approx(math.radians(90.0)) and c["center"] is None  # U60; the centre is picked


def test_a_pattern_over_the_point_cap_is_refused_naming_the_picked_geometry_and_the_copies_asked_for_and_allowed():
    """Departure 43's cap; decision 77(d) (the explore pass's row 8): the refusal names the picked geometry ("this
    circle", "these 4 objects"), not the points it counts ("1 point" read as if a point had been picked)."""
    editor, session = make(circle_sketch())
    assert not editor.pattern("rectangular", ["C1"], rect(29, 28))
    assert editor.message == f"A pattern of 811 copies of this circle would add 811 copied points; JJ CAD allows about {MAX_COPIED_POINTS}, so at most 800 copies of this circle"
    assert not session.pushed and not [c for c in editor.sketch.constraints.values() if c.type == "pattern"]
    editor2, _s2 = make(Sketch())
    rectangle(editor2.sketch, 0.0, 0.0, 8.0, 6.0)
    editor2.commit("Test geometry")  # a refused pattern reverts the working copy to the committed sketch
    assert not editor2.pattern("rectangular", ["L1", "L2", "L3", "L4"], rect(11, 10))
    assert editor2.message.startswith("A pattern of 109 copies of these 4 objects would add 872 copied points") and editor2.message.endswith("at most 100 copies of these 4 objects")
    assert not editor2.pattern("circular", ["L1"], circ(1)) and editor2.message == "A circular pattern needs a Quantity of 2 or more"


def test_undo_and_redo_take_the_whole_pattern_in_one_step():
    editor, session = make(circle_sketch())
    assert editor.pattern("circular", ["C1"], circ()), editor.message
    (command,) = session.pushed
    feature = editor.feature
    assert len(feature.params["entities"]) == 6 and any(c["type"] == "pattern" for c in feature.params["constraints"])
    command.undo()
    assert len(feature.params["entities"]) == 1 and not any(c["type"] == "pattern" for c in feature.params["constraints"])
    command.do()
    assert len(feature.params["entities"]) == 6 and any(c["type"] == "pattern" for c in feature.params["constraints"])


@pytest.mark.usefixtures("sketch_registry")
def test_editing_a_patterns_settings_and_cancelling_leaves_the_sketch_and_its_history_as_they_were():
    """Session 7, item B's second fault (the random-order test, seed 7, step 36): a pattern's direction settings are
    nested dicts, and the model, ``pattern_params`` and the badge's dialog copied the params one level deep, so the
    dialog's Quantity wrote into the working copy, the committed feature and the undo history; after Cancel the
    sketch held Quantity 1 with two copies listed and no longer solved."""
    import copy

    from jjcad.plugins.sketch.pattern_tools import RectangularPatternTool
    from tests.unit.sketch.test_modify_tool_fields import open_sketch

    session, editor = open_sketch(circle_sketch())
    assert editor.pattern("rectangular", ["C1"], rect(q1=3, q2=1)), editor.message
    cid = the_pattern(editor.sketch).id
    committed = copy.deepcopy(editor.feature.params)
    working = Sketch.from_params(editor.feature.params)  # the model: a working copy shares nothing with its params
    working.constraints[cid].params["direction1"]["quantity"] = 9
    assert editor.feature.params == committed
    written = working.to_params()
    working.constraints[cid].params["direction1"]["quantity"] = 7
    assert next(c for c in written["constraints"] if c["id"] == cid)["params"]["direction1"]["quantity"] == 9
    params = editor.pattern_params(cid)  # the editor hands out a copy
    params["direction1"]["quantity"] = 2
    assert editor.sketch.constraints[cid].params["direction1"]["quantity"] == 3
    editor.set_selection([cid])  # the badge's dialog: Quantity 2, then Cancel
    tool = RectangularPatternTool(session, editor)
    editor.set_tool(tool, "sketch.pattern.rectangular")
    assert tool.editing == cid
    tool.set_direction(1, quantity=2)
    editor.escape()
    assert editor.sketch.constraints[cid].params["direction1"]["quantity"] == 3
    assert editor.feature.params == committed
    session.do_undo()
    session.do_redo()
    assert editor.report.status == "ok" and len(editor.sketch.entities) == 3


def test_the_badge_sits_beside_the_seed_or_at_the_centre_point():
    editor, _session = make(circle_sketch())
    assert editor.pattern("rectangular", ["C1"], rect()), editor.message
    (anchor,) = [a for a in badge_anchors(editor.sketch) if a.constraint_id == the_pattern(editor.sketch).id]
    assert anchor.badge == "pattern" and anchor.at == (14.0, 5.0)  # beside the seed circle (decision 31, U63)
    editor2, _s2 = make(circle_sketch())
    assert editor2.pattern("circular", ["C1"], circ(center="origin")), editor2.message
    (anchor,) = [a for a in badge_anchors(editor2.sketch) if a.constraint_id == the_pattern(editor2.sketch).id]
    assert anchor.badge == "pattern_circular" and anchor.at == (0.0, 0.0)  # at the centre point


@pytest.mark.timing
def test_a_10_x_10_pattern_of_a_circle_solves_and_diagnoses_within_the_spike_limits(capsys):
    """Timing with the two tiers (a headless test keys its tier on the runner): the pattern's own equations, solve
    plus both diagnoses, the better of two passes, printed and appended to ``test-output/sketch_pattern.txt``."""
    times = []
    for _ in range(2):
        s = circle_sketch()
        pattern_entities(s, "rectangular", ["C1"], rect(10, 10))
        backend = build_backend(s)
        t0 = time.perf_counter()
        result = backend.solve(probe=False)
        times.append(time.perf_counter() - t0)
    best = min(times)
    assert result.status == "ok" and result.dof == 3 and result.redundant == []
    line = f"10 x 10 pattern of a circle, solve plus diagnose: {best * 1000:.2f} ms, the better of 2 (the slower {max(times) * 1000:.2f} ms; limit {MAX_PATTERN_S * 1000:.0f} ms)"
    print(line)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    assert best <= MAX_PATTERN_S, line
