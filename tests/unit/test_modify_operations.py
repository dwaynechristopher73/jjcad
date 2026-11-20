"""Phase 2.5 item E5d: Trim, Extend, Break, Fillet, Offset, Mirror, the two patterns, Scale, Move/Copy, Delete, the
construction toggle, Delete Coincident, Add Offset Dimension, the spline's edits and the text's edit and explode are
typed operations. Each test runs one the typed way (``Session.execute``) with keyword parameters on a session with no
window and the six built-in plugins, and asserts what it does as its tool did it, one undo step; the window's own tests
and the replay-parity check compare the two."""

from __future__ import annotations

import math

import pytest

from jjcad.core.plugins import PluginManager
from jjcad.core.registry import Registry
from jjcad.core.session import Session


@pytest.fixture(scope="module")
def registry():
    registry = Registry()
    manager = PluginManager(registry)
    assert len(manager.discover_builtin()) == 7  # the MCP add-on the seventh (item E8)
    yield registry
    manager.unload_all()


@pytest.fixture
def session(registry):
    session = Session(registry)
    assert session.execute("sketch.create", {"plane": "XY"}).ok
    return session


def run(session, command, params):
    """One operation: its result's value, the one undo step it made checked."""
    depth = session.undo.depth
    result = session.execute(command, params)
    assert result.ok, result.error
    assert session.undo.depth == depth + 1, f"{command} made {session.undo.depth - depth} undo steps"
    return result.value


def refused(session, command, params, code):
    """A refusal with ``code`` that leaves the sketch, the design's d-number, its working copy's words and the undo
    list as they were."""
    editor = session.active_sketch
    before, depth, words, counter = editor.feature.params, session.undo.depth, editor.message, session.document.dimension_counter
    result = session.execute(command, params)
    assert not result.ok and result.error.code == code, result.error
    assert editor.sketch.to_params() == before == editor.feature.params and session.undo.depth == depth
    assert editor.message == words, "a refused operation leaves the sketch's words as they were"
    assert session.document.dimension_counter == counter, "a refused operation leaves no d-number taken"
    return result.error


def line(session, a, b):
    (made,) = run(session, "sketch.line", {"points": [{"at": list(a)}, {"at": list(b)}]})["added"]
    return made


def circle(session, centre, radius):
    (made,) = run(session, "sketch.circle", {"points": [{"at": list(centre)}, {"at": [centre[0] + radius, centre[1]]}]})["added"]
    return made


def sketch_of(session):
    return session.active_sketch.sketch


def types(sketch, kind):
    return [c for c in sketch.constraints.values() if c.type == kind]


def test_every_modify_command_has_its_typed_operation(registry):
    commands = (
        "sketch.trim", "sketch.extend", "sketch.break", "sketch.fillet", "sketch.offset", "sketch.offset.add_dimension", "sketch.mirror",
        "sketch.pattern.rectangular", "sketch.pattern.circular", "sketch.scale", "sketch.move", "sketch.toggle_construction",
        "sketch.delete_coincident", "sketch.spline.open_close", "sketch.spline.insert_fit_point", "sketch.spline.curvature_handle",
        "sketch.text.edit", "sketch.text.explode", "edit.delete",
    )  # fmt: skip
    missing = [c for c in commands if registry.command(c).execute is None or registry.command(c).params is None]
    assert missing == [], f"no typed form: {missing}"


def test_trim_removes_the_piece_picked_and_a_stroke_trims_several_in_one_step(session):
    a = line(session, (0, 0), (40, 0))
    line(session, (20, -10), (20, 10))
    value = run(session, "sketch.trim", {"picks": [{"curve": a, "at": [30, 0.4]}]})  # the place is taken to the curve
    sketch = sketch_of(session)
    assert value["message"] == "Trimmed this line" and value["added"] and all(i in sketch.constraints for i in value["added"]), value
    kept = sketch.entities[a]  # shortened in place, its id kept, its new end joined to the crossing line
    assert max(kept.start[0], kept.end[0]) == pytest.approx(20.0) and len(sketch.entities) == 2
    refused(session, "sketch.trim", {"picks": [{"curve": "L99", "at": [0, 0]}]}, "handle.gone")
    refused(session, "sketch.trim", {"picks": []}, "command.params.invalid")
    c = line(session, (0, 20), (40, 20))
    d = line(session, (10, 15), (10, 25))
    run(session, "sketch.trim", {"picks": [{"curve": c, "at": [5, 20]}, {"curve": c, "at": [30, 20]}]})  # a stroke: one step
    assert d in sketch_of(session).entities


def test_trim_fillet_and_break_refuse_what_is_not_a_curve_with_its_words(session):
    """The review's major 1: a sketch point or a text named where a curve goes is refused with a code and plain words,
    never a fault; Fillet's are its tool's own (``fillet_pick_refusal``)."""
    a = line(session, (0, 0), (20, 0))
    (point,) = run(session, "sketch.point", {"points": [{"at": [5, 5]}]})["added"]
    refused(session, "sketch.trim", {"picks": [{"curve": point, "at": [5, 5]}]}, "command.params.invalid")
    error = refused(
        session, "sketch.fillet", {"first": {"curve": point, "at": [5, 5]}, "second": {"curve": a, "at": [1, 0]}, "radius": 1.0}, "command.params.invalid"
    )
    assert error.message == "A point cannot be filleted; pick two curves" and error.params == ("first",), error
    assert refused(session, "sketch.break", {"curves": [a, point]}, "command.params.invalid").params == ("curves",)


def test_extend_takes_the_end_to_the_next_curve(session):
    a, b = line(session, (0, 0), (10, 0)), line(session, (20, -10), (20, 10))
    value = run(session, "sketch.extend", {"curve": a, "end": "end"})
    assert sketch_of(session).entities[a].end == pytest.approx((20.0, 0.0)) and "Extended" in value["message"]
    refused(session, "sketch.extend", {"curve": b, "end": "end"}, "sketch.pick.invalid")  # nothing past its end to reach
    assert refused(session, "sketch.extend", {"curve": "L9", "end": "end"}, "handle.gone").ids == ("L9",)


def test_break_splits_each_curve_where_others_cross_it(session):
    a = line(session, (0, 0), (40, 0))
    line(session, (10, -10), (10, 10))
    line(session, (30, -10), (30, 10))
    value = run(session, "sketch.break", {"curves": [a]})
    sketch = sketch_of(session)
    assert len([i for i in value["added"] if i in sketch.entities]) == 2 and len(sketch.entities) == 5 and "3 pieces" in value["message"], value
    assert sketch.entities[a].end == pytest.approx((10.0, 0.0)), "the first piece keeps the curve's id"
    lone = line(session, (0, 40), (10, 40))
    refused(session, "sketch.break", {"curves": [lone]}, "sketch.refused")


def test_fillet_rounds_the_corner_with_a_radius_dimension_and_reads_a_typed_expression(session):
    a, b = line(session, (0, 0), (20, 0)), line(session, (20, 0), (20, 20))
    value = run(session, "sketch.fillet", {"first": {"curve": a, "at": [18, 0]}, "second": {"curve": b, "at": [20, 2]}, "radius": 4.0})
    sketch = sketch_of(session)
    arcs = [e for e in sketch.entities.values() if e.type == "arc"]
    assert len(arcs) == 1 and arcs[0].radius == pytest.approx(4.0) and value["message"].startswith("Filleted")
    (radius,) = [d for d in sketch.dimensions.values() if d.type == "radius"]
    assert radius.value == pytest.approx(4.0)
    c, d = line(session, (40, 0), (60, 0)), line(session, (60, 0), (60, 20))
    run(session, "sketch.fillet", {"first": {"curve": c, "at": [58, 0]}, "second": {"curve": d, "at": [60, 2]}, "radius": "2 + 1"})
    typed = [dim for dim in sketch_of(session).dimensions.values() if dim.type == "radius" and dim.expr.replace(" ", "") == "2+1"]
    assert len(typed) == 1 and typed[0].value == pytest.approx(3.0)
    e, f = line(session, (80, 0), (85, 0)), line(session, (85, 0), (85, 5))
    refused(session, "sketch.fillet", {"first": {"curve": e, "at": [84, 0]}, "second": {"curve": f, "at": [85, 1]}, "radius": 50.0}, "sketch.fillet.no_fit")
    refused(session, "sketch.fillet", {"first": {"curve": e, "at": [84, 0]}, "second": {"curve": f, "at": [85, 1]}, "radius": "nope +"}, "expression.invalid")


def test_offset_copies_the_chain_and_a_refused_two_sided_offset_leaves_no_d_number_held(session):
    a = line(session, (0, 0), (30, 0))
    value = run(session, "sketch.offset", {"curve": a, "distance": 5.0, "side": 1})
    sketch = sketch_of(session)
    assert len(types(sketch, "offset")) == 1 and len([i for i in value["added"] if i in sketch.entities]) == 1
    copy = sketch.entities[next(i for i in value["added"] if i in sketch.entities)]
    assert abs(copy.start[1]) == pytest.approx(5.0)
    refused(session, "sketch.offset", {"curve": a, "distance": 0.0}, "command.params.invalid")
    # S66: Two Sides on a circle of radius 5 at 6: the outer copy takes a d-number, the inner one cannot be made; the
    # refusal takes the number back, so the next dimension gets it
    ring = circle(session, (60, 0), 5)
    counter = session.document.dimension_counter
    for side in (1, -1):
        refused(session, "sketch.offset", {"curve": ring, "distance": 6.0, "side": side, "mode": "two"}, "sketch.refused")
    assert session.document.dimension_counter == counter


def test_add_offset_dimension_puts_the_link_s_dimension_back(session):
    a = line(session, (0, 0), (30, 0))
    run(session, "sketch.offset", {"curve": a, "distance": 5.0})
    sketch = sketch_of(session)
    (link,) = types(sketch, "offset")
    (dimension,) = [d.id for d in sketch.dimensions.values() if link.id in d.refs or d.type == "offset"] or list(sketch.dimensions)
    run(session, "edit.delete", {"items": [dimension]})
    value = run(session, "sketch.offset.add_dimension", {"constraint": link.id})
    assert value["message"].startswith("Added") and len(sketch_of(session).dimensions) == 1
    refused(session, "sketch.offset.add_dimension", {"constraint": "c999"}, "handle.gone")


def test_mirror_copies_about_the_line_tied_by_a_symmetry(session):
    a, axis = line(session, (2, 0), (8, 6)), line(session, (10, -10), (10, 10))
    value = run(session, "sketch.mirror", {"items": [a], "line": axis})
    sketch = sketch_of(session)
    (copy,) = [i for i in value["added"] if i in sketch.entities]
    ends = sorted([*sketch.entities[copy].start, *sketch.entities[copy].end])
    assert ends == pytest.approx(sorted([18.0, 0.0, 12.0, 6.0]))
    assert types(sketch, "symmetric")
    refused(session, "sketch.mirror", {"items": [], "line": axis}, "command.params.invalid")


def test_a_rectangular_pattern_is_made_and_then_changed_through_its_badge(session):
    seed = circle(session, (0, 0), 2)
    value = run(
        session,
        "sketch.pattern.rectangular",
        {"items": [seed], "direction1": {"quantity": 3, "distance": 20.0}, "direction2": {"quantity": 1, "distance": 10.0}},
    )
    sketch = sketch_of(session)
    (pattern,) = types(sketch, "pattern")
    assert len([i for i in value["added"] if i in sketch.entities]) == 2 and "Made 2 copies" in value["message"]
    run(session, "sketch.pattern.rectangular", {"pattern": pattern.id, "direction1": {"quantity": 4, "distance": 30.0}})
    assert len([e for e in sketch_of(session).entities.values() if e.type == "circle"]) == 4
    refused(session, "sketch.pattern.rectangular", {"items": [seed], "direction1": {"quantity": 1}, "direction2": {"quantity": 1}}, "sketch.pattern.invalid")


def test_a_circular_pattern_copies_round_its_centre(session):
    seed = circle(session, (20, 0), 2)
    value = run(session, "sketch.pattern.circular", {"items": [seed], "center": "origin", "quantity": 4})
    sketch = sketch_of(session)
    centres = sorted((round(e.center[0], 6), round(e.center[1], 6)) for e in sketch.entities.values() if e.type == "circle")
    assert centres == [(-20.0, 0.0), (0.0, -20.0), (0.0, 20.0), (20.0, 0.0)] and "Made 3 copies" in value["message"]
    refused(session, "sketch.pattern.circular", {"items": [seed], "quantity": 4}, "sketch.pick.invalid")  # no centre picked


def test_scale_rewrites_the_entities_about_the_point(session):
    a = line(session, (0, 0), (10, 0))
    value = run(session, "sketch.scale", {"items": [a], "point": f"{a}.start", "factor": 2.5})
    assert sketch_of(session).entities[a].end == pytest.approx((25.0, 0.0)) and value["message"].startswith("Scaled")
    refused(session, "sketch.scale", {"items": [a], "point": "L7.end", "factor": 2.0}, "handle.gone")


def test_move_translates_and_a_copy_rotates(session):
    a = line(session, (0, 0), (10, 0))
    run(session, "sketch.move", {"items": [a], "type": "translate", "dx": 5.0, "dy": 3.0})
    assert sketch_of(session).entities[a].start == pytest.approx((5.0, 3.0))
    value = run(session, "sketch.move", {"items": [a], "type": "rotate", "angle": math.pi / 2, "pivot": f"{a}.start", "copy": True})
    sketch = sketch_of(session)
    (copy,) = [i for i in value["added"] if i in sketch.entities]
    assert sketch.entities[copy].end == pytest.approx((5.0, 13.0)) and sketch.entities[a].end == pytest.approx((15.0, 3.0))
    refused(session, "sketch.move", {"items": [a], "type": "point_to_point", "from": f"{a}.start"}, "sketch.pick.invalid")  # no target point


def test_the_construction_toggle_flips_the_items_or_with_none_the_new_linetype(session):
    a = line(session, (0, 0), (10, 0))
    run(session, "sketch.toggle_construction", {"items": [a]})
    assert sketch_of(session).entities[a].linetype == "construction"
    editor, depth = session.active_sketch, session.undo.depth
    result = session.execute("sketch.toggle_construction", {"items": []})
    assert result.ok and session.undo.depth == depth and editor.linetype == "construction", "no undo step: the linetype for new geometry"
    with session.transaction("taken back", preview=True):
        assert session.execute("sketch.toggle_construction", {"items": []}).ok and editor.linetype == "normal"
    assert editor.linetype == "construction", "a transaction taken back puts the linetype back"


def test_delete_takes_the_items_with_their_constraints_and_keeps_the_rest_selected(session):
    a, b = line(session, (0, 0), (10, 0)), line(session, (0, 10), (10, 10))
    run(session, "sketch.constraint.parallel", {"refs": [a, b]})
    editor = session.active_sketch
    editor.set_selection([b])
    value = run(session, "edit.delete", {"items": [a]})
    assert a in value["removed"] and not types(sketch_of(session), "parallel") and editor.selection == [b]
    refused(session, "edit.delete", {"items": ["L42"]}, "handle.gone")
    refused(session, "edit.delete", {"items": []}, "command.params.invalid")
    refused(session, "edit.delete", {"items": ["origin"]}, "sketch.refused")
    refused(session, "edit.delete", {"items": [f"{b}.end"]}, "sketch.refused")
    ring = circle(session, (40, 40), 5)  # a closed curve bounds a profile, which is not deleted on its own
    profile = next(i for i in editor.region_ids if ring in i)
    error = refused(session, "edit.delete", {"items": [f"profile:{profile}"]}, "sketch.refused")
    assert error.message.startswith("A profile is the space between curves"), error.message
    assert session.execute("sketch.finish", {}).ok
    outside = session.execute("edit.delete", {"items": [b]})
    assert not outside.ok and outside.error.code == "command.unavailable", outside.error


def test_delete_coincident_takes_a_joint_apart(session):
    a = line(session, (0, 0), (10, 0))
    run(session, "sketch.line", {"points": [{"joins": f"{a}.end"}, {"at": [10, 10]}]})
    assert types(sketch_of(session), "coincident")
    run(session, "sketch.delete_coincident", {"point": f"{a}.end"})
    assert not types(sketch_of(session), "coincident")
    refused(session, "sketch.delete_coincident", {"point": f"{a}.end"}, "sketch.refused")  # joined to nothing now


def spline(session):
    (made,) = run(session, "sketch.spline", {"points": [{"at": [0, 0]}, {"at": [10, 8]}, {"at": [20, 0]}, {"at": [30, 6]}]})["added"]
    return made


def test_a_spline_is_closed_and_opened_and_takes_a_fit_point(session):
    s = spline(session)
    run(session, "sketch.spline.open_close", {"entity": s, "closed": True})
    assert sketch_of(session).entities[s].closed
    run(session, "sketch.spline.open_close", {"entity": s, "closed": False})
    assert not sketch_of(session).entities[s].closed
    run(session, "sketch.spline.insert_fit_point", {"entity": s, "at": [15, 7]})  # taken to the spline's nearest point
    assert len(sketch_of(session).entities[s].fit) == 5
    refused(session, "sketch.spline.insert_fit_point", {"entity": s, "at": [20, 0]}, "sketch.refused")  # a fit point is already there
    line_id = line(session, (0, 40), (10, 40))
    refused(session, "sketch.spline.open_close", {"entity": line_id, "closed": True}, "command.params.invalid")


def test_a_spline_end_s_curvature_handle_is_activated_and_deactivated(session):
    from jjcad.core.sketch.curve_types import curvature_handles

    s = spline(session)
    run(session, "sketch.spline.curvature_handle", {"entity": s, "end": 0, "active": True})
    assert curvature_handles(sketch_of(session).entities[s])[0]
    run(session, "sketch.spline.curvature_handle", {"entity": s, "end": 0, "active": False})
    assert not curvature_handles(sketch_of(session).entities[s])[0]


def text(session):
    value = run(session, "sketch.text", {"points": [{"at": [0, 0]}, {"at": [40, 10]}], "text": "AB", "height": "5"})
    (made,) = [i for i in value["added"] if sketch_of(session).entities[i].type == "text"]
    return made


def test_a_text_is_edited_and_exploded(session):
    t = text(session)
    run(session, "sketch.text.edit", {"entity": t, "text": "ABC", "height": "6", "settings": {"bold": True}})
    entity = sketch_of(session).entities[t]
    assert entity.string == "ABC" and entity.settings["bold"] and entity.settings["height"] == pytest.approx(6.0)
    refused(session, "sketch.text.edit", {"entity": t, "text": "  ", "height": "6"}, "sketch.text.invalid")
    value = run(session, "sketch.text.explode", {"entity": t})
    sketch = sketch_of(session)
    assert t in value["removed"] and t not in sketch.entities and len([i for i in value["added"] if i in sketch.entities]) > 3
    refused(session, "sketch.text.explode", {"entity": "T9"}, "handle.gone")
