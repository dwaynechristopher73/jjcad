"""Phase 2.5 item E5e: a drag let go, the palette's Linetype and check boxes, and a preference are typed operations
(``jjcad/plugins/sketch/edit_ops.py``, ``jjcad/plugins/shell/preference_ops.py``); and decision 337: a size the person
typed is never refused by the 2-pixel rule, only when it is degenerate."""

from __future__ import annotations

import math

import pytest

from jjcad.core.plugins import PluginManager
from jjcad.core.registry import Registry
from jjcad.core.session import Session


@pytest.fixture
def session():
    registry = Registry()
    manager = PluginManager(registry)
    for name in ("shell", "solid", "sketch", "design", "query"):
        manager.load(f"jjcad.plugins.{name}", "builtin")
    session = Session(registry)
    assert session.execute("sketch.create", {"plane": "XY"}).ok
    yield session
    manager.unload_all()


def _line(session, a, b) -> str:
    result = session.execute("sketch.line", {"points": [{"at": list(a)}, {"at": list(b)}]})
    assert result.ok, result.error
    return result.value["added"][0]


def _end(session, ref):
    return session.active_sketch.sketch.point(ref)


def test_a_drag_s_path_moves_the_point_in_one_undo_step_and_the_same_values_give_the_same_sketch(session):
    line = _line(session, (0, 0), (10, 0))
    depth = session.undo.depth
    params = {"item": f"{line}.end", "start": [10.0, 0.0], "path": [[12.0, 1.0], [14.0, 3.0], [15.0, 5.0]]}
    result = session.execute("sketch.drag", params)
    assert result.ok, result.error
    assert result.value["moved"] and result.value["joined"] == "" and session.undo.depth == depth + 1
    assert _end(session, f"{line}.end") == pytest.approx((15.0, 5.0))
    session.do_undo()
    assert _end(session, f"{line}.end") == pytest.approx((10.0, 0.0))
    # the record's line, run again on the sketch as it stood, gives the same sketch
    assert session.execute("sketch.drag", params).ok
    assert _end(session, f"{line}.end") == pytest.approx((15.0, 5.0))


def test_a_drag_in_progress_is_finished_as_its_path_run_with_no_window_makes_it(session):
    """The window's side with no window: the editor keeps the path its frames gave ``drag_to`` (``drag_path``), the
    zoom and Ctrl of the last one; ``sketch.drag`` handed them finishes the drag in progress, and the same values run
    on a fresh sketch give the same sketch (step 2a's survivor on ``drag_path``'s append)."""
    line = _line(session, (0, 0), (10, 0))
    editor = session.active_sketch
    places = [(11.0, 1.5), (12.5, 3.0), (14.0, 6.5)]
    editor.begin_drag(f"{line}.end", (10.0, 0.0))
    for place in places:
        editor.drag_to(place, 0.25, False)
    assert editor.drag_path == places and editor.drag_scale == 0.25 and editor.drag_ctrl is False
    solves: list = []
    real_drag_to = editor.drag_to
    editor.drag_to = lambda *args, **kwargs: (solves.append(args), real_drag_to(*args, **kwargs))[1]
    params = {
        "item": f"{line}.end",
        "start": [10.0, 0.0],
        "path": [list(p) for p in editor.drag_path],
        "scale": editor.drag_scale,
        "join": not editor.drag_ctrl,
    }
    assert session.execute("sketch.drag", params).ok and editor.drag is None
    assert solves == [], "the drag in progress was solved again (S93: its solves are made already)"
    del editor.drag_to
    fresh = Session(session.registry)
    assert fresh.execute("sketch.create", {"plane": "XY"}).ok
    _line(fresh, (0, 0), (10, 0))
    assert fresh.execute("sketch.drag", params).ok
    assert fresh.active_sketch.sketch.to_params() == editor.sketch.to_params()
    assert _end(session, f"{line}.end") == pytest.approx((14.0, 6.5))


def test_a_drag_whose_sketch_an_undo_replaced_is_replayed_on_the_sketch_as_it_stands(session):
    """The review's major 1: an undo while the button is held reads the working copy again under the drag; a drag in
    progress on the old copy is not the one the record gives, so ``sketch.drag`` replays the path on the sketch as it
    stands and the record run with no window gives the same sketch."""
    first, second = _line(session, (0, 0), (10, 0)), _line(session, (20, 0), (30, 0))
    editor = session.active_sketch
    editor.begin_drag(f"{first}.end", (10.0, 0.0))
    editor.drag_to((12.0, 2.0), 0.25, False)
    assert session.execute("edit.undo").ok and second not in editor.sketch.entities
    editor.drag_to((15.0, 5.0), 0.25, False)
    params = {"item": f"{first}.end", "start": [10.0, 0.0], "path": [list(p) for p in editor.drag_path], "scale": 0.25}
    assert session.execute("sketch.drag", params).ok
    fresh = Session(session.registry)  # the record: the two lines, the undo, the drag
    assert fresh.execute("sketch.create", {"plane": "XY"}).ok
    _line(fresh, (0, 0), (10, 0)), _line(fresh, (20, 0), (30, 0))
    assert fresh.execute("edit.undo").ok and fresh.execute("sketch.drag", params).ok
    assert fresh.active_sketch.sketch.to_params() == editor.sketch.to_params()
    assert _end(session, f"{first}.end") == pytest.approx((15.0, 5.0))


def test_an_edit_made_while_a_drag_is_held_drops_the_drag_s_motion_so_its_record_replays(session):
    """The review's major 1, its other half: a key's edit (X, Delete) while the button is held edits the design as its
    record has it; the drag's motion, which no record holds, goes."""
    line, other = _line(session, (0, 0), (10, 0)), _line(session, (0, 20), (10, 20))
    editor = session.active_sketch
    for command, params in (("sketch.toggle_construction", {"items": [line]}), ("edit.delete", {"items": [other]})):
        editor.begin_drag(f"{line}.end", (10.0, 0.0))
        editor.drag_to((12.0, 2.0), 0.25, False)
        assert session.execute(command, params).ok
        assert editor.drag is None and _end(session, f"{line}.end") == pytest.approx((10.0, 0.0)), command
    fresh = Session(session.registry)
    assert fresh.execute("sketch.create", {"plane": "XY"}).ok
    _line(fresh, (0, 0), (10, 0)), _line(fresh, (0, 20), (10, 20))
    assert fresh.execute("sketch.toggle_construction", {"items": [line]}).ok and fresh.execute("edit.delete", {"items": [other]}).ok
    assert fresh.active_sketch.sketch.to_params() == editor.sketch.to_params()


def test_a_point_let_go_near_another_is_joined_at_the_zoom_given_and_not_with_join_false(session):
    first, second = _line(session, (0, 0), (10, 0)), _line(session, (20, 0), (30, 10))
    near = {"item": f"{second}.start", "start": [20.0, 0.0], "path": [[15.0, 0.5], [10.2, 0.1]]}
    loose = session.execute("sketch.drag", {**near, "scale": 0.5, "join": False})
    assert loose.ok and loose.value["joined"] == "" and _end(session, f"{second}.start") == pytest.approx((10.2, 0.1))
    session.do_undo()
    joined = session.execute("sketch.drag", {**near, "scale": 0.5})
    assert joined.ok and joined.value["joined"] == f"{first}.end", joined.value
    assert _end(session, f"{second}.start") == pytest.approx(_end(session, f"{first}.end"))


@pytest.mark.parametrize(
    ("params", "code"),
    [
        ({"item": "L9.end", "start": [0.0, 0.0], "path": [[1.0, 1.0]]}, "handle.gone"),
        ({"item": "origin", "start": [0.0, 0.0], "path": [[1.0, 1.0]]}, "sketch.refused"),
        ({"item": "L1.end", "start": [10.0, 0.0], "path": []}, "command.params.invalid"),
    ],
)
def test_a_drag_that_cannot_be_made_is_refused_with_its_code_and_leaves_the_sketch(session, params, code):
    _line(session, (0, 0), (10, 0))
    before = session.active_sketch.sketch.to_params()
    result = session.execute("sketch.drag", params)
    assert not result.ok and result.error.code == code, result.error
    assert session.active_sketch.sketch.to_params() == before


def test_a_handle_or_a_name_the_sketch_cannot_drag_is_refused_with_a_code_never_a_fault(session):
    """The review's major 2: a handle name the spline does not have, or on what is not a spline, is ``handle.gone``,
    and a dimension or a constraint is no geometry to drag; none ends as JJ CAD's own fault."""
    _line(session, (0, 0), (10, 0))
    spline = session.execute("sketch.spline", {"points": [{"at": [0.0, 20.0]}, {"at": [10.0, 26.0]}, {"at": [20.0, 21.0]}, {"at": [30.0, 28.0]}]})
    assert spline.ok, spline.error
    spline_id = next(e for e in spline.value["added"] if e.startswith("S"))
    start = list(session.active_sketch.sketch.point(f"{spline_id}.p0"))
    for item, code in (("L1#t0", "handle.gone"), (f"{spline_id}#k0", "handle.gone"), (f"{spline_id}#f9b", "handle.gone"), (f"{spline_id}#zz", "handle.gone")):
        result = session.execute("sketch.drag", {"item": item, "start": start, "path": [[start[0] + 1.0, start[1] + 1.0]]})
        assert not result.ok and result.error.code == code, (item, result.error)
    dimension = session.execute("sketch.dimension", {"type": "distance", "refs": ["L1.start", "L1.end"]})
    assert dimension.ok, dimension.error
    result = session.execute("sketch.drag", {"item": dimension.value["dimension"], "start": [5.0, 0.0], "path": [[5.0, 3.0]]})
    assert not result.ok and result.error.code == "command.params.invalid" and "cannot be dragged" in result.error.message, result.error
    moved = session.execute("sketch.drag", {"item": f"{spline_id}#t0", "start": start, "path": [[start[0] + 1.0, start[1] + 2.0]]})
    assert moved.ok, moved.error


def test_a_line_s_end_let_go_on_its_own_start_is_refused_as_a_solve_that_will_not_take_it(session):
    line = _line(session, (0, 0), (10, 0))
    before = session.active_sketch.sketch.to_params()
    result = session.execute("sketch.drag", {"item": f"{line}.end", "start": [10.0, 0.0], "path": [[5.0, 0.0], [0.1, 0.0]], "scale": 0.5})
    assert not result.ok and result.error.code == "sketch.edit.unsolved" and "joined" in result.error.message, result.error
    assert session.active_sketch.sketch.to_params() == before


def test_the_palette_keys_the_option_command_takes_are_the_palette_s_own():
    from jjcad.plugins.sketch import PALETTE_OPTIONS
    from jjcad.plugins.sketch.edit_ops import PALETTE_KEYS

    assert PALETTE_KEYS == [key for key, _label, _tip in PALETTE_OPTIONS]


def test_the_linetype_converts_the_entities_given_in_one_step_and_sets_new_geometry_s(session):
    line = _line(session, (0, 0), (10, 0))
    session.dirty = False
    assert session.execute("sketch.linetype", {"linetype": "centerline"}).ok
    assert not session.dirty, "new geometry's linetype is the open sketch's, not the design's: nothing is marked changed"
    result = session.execute("sketch.linetype", {"linetype": "construction", "entities": [line]})
    assert result.ok and result.value["changed"] == [line], result.error
    assert session.undo.labels()[0][-1] == "Linetype (Sketch1)", session.undo.labels()
    editor = session.active_sketch
    assert editor.sketch.entities[line].linetype == "construction" and editor.linetype == "construction"
    assert session.execute("sketch.option", {"option": "grid", "value": False}).ok and editor.option("grid") is False


def test_an_option_set_inside_a_transaction_that_fails_is_put_back(session):
    """The SPEC's second test: the palette's Linetype for new geometry, a check box and a preference, each set inside a
    transaction a refused command then takes back, stand as they were."""
    editor = session.active_sketch
    session.preferences.set("auto_look_at_sketch", True)
    assert editor.linetype == "normal" and editor.option("grid") is True
    with session.transaction("Palette") as step:
        assert session.execute("sketch.linetype", {"linetype": "centerline"}).ok
        assert session.execute("sketch.option", {"option": "grid", "value": False}).ok
        assert session.execute("app.preferences.set", {"auto_look_at_sketch": False, "grid_major_mm": 5}).ok
        assert not session.execute("sketch.drag", {"item": "L9", "start": [0.0, 0.0], "path": [[1.0, 0.0]]}).ok
    assert not step.ok
    assert editor.linetype == "normal", "the linetype for new geometry was not put back"
    assert editor.option("grid") is True
    assert session.preferences.get("auto_look_at_sketch") is True and session.preferences.get("grid_major_mm") == 10.0


def test_the_palette_hears_the_linetype_put_back(session):
    """The palette's Linetype box reads the editor again on "options": a linetype put back by a transaction taken
    back says so, or the box would show the one that went (step 2a's survivor)."""
    editor = session.active_sketch
    heard: list[str] = []
    editor.subscribe(heard.append)
    with session.transaction("Linetype") as step:
        assert session.execute("sketch.linetype", {"linetype": "construction"}).ok
        assert not session.execute("sketch.drag", {"item": "L9", "start": [0.0, 0.0], "path": [[1.0, 0.0]]}).ok
        set_at = len(heard)
    assert not step.ok and editor.linetype == "normal"
    assert "options" in heard[set_at:], heard


def test_a_preference_of_the_wrong_kind_or_out_of_range_is_refused(session):
    for params in ({"grid_subdivisions": 0}, {"grid_mode": "loose"}, {}, {"no_such": True}):
        result = session.execute("app.preferences.set", params)
        assert not result.ok and result.error.code == "command.params.invalid", (params, result.error)


SCALE = 5.0  # millimetres a pixel: 2 pixels are 10 mm, and every size typed below is under that


@pytest.mark.parametrize(
    ("command", "points", "values"),
    [
        ("sketch.line", [(0, 0), (1, 0)], {"length": "3"}),
        ("sketch.circle", [(0, 0), (0.5, 0)], {"diameter": "4"}),
        ("sketch.circle.2point", [(0, 0), (1, 0)], {"diameter": "4"}),
        ("sketch.rectangle", [(0, 0), (1, 1)], {"width": "3", "height": "2"}),
        ("sketch.rectangle.center", [(0, 0), (1, 1)], {"width": "3", "height": "2"}),
        ("sketch.rectangle.3point", [(0, 0), (1, 0), (1, 1)], {"distance1": "3", "distance2": "2"}),
        ("sketch.polygon", [(0, 0), (1, 0)], {"radius": "3"}),
        ("sketch.polygon.inscribed", [(0, 0), (1, 0)], {"radius": "3"}),
        ("sketch.polygon.edge", [(0, 0), (1, 0), (0.5, 1)], {"length": "3"}),
        ("sketch.ellipse", [(0, 0), (4, 0), (0, 2)], {"major": "4", "minor": "2"}),  # the places the typed axes give, as the window's
        ("sketch.slot", [(0, 0), (1, 0), (1, 0.5)], {"distance": "4", "width": "2"}),
        ("sketch.slot.overall", [(0, 0), (6, 0), (3, 1)], {"overall": "6", "width": "2"}),
        ("sketch.slot.center_point", [(0, 0), (1, 0), (1, 0.5)], {"half_length": "3", "width": "2"}),
        ("sketch.arc", [(0, 0), (1, 0), (0.5, 0.3)], {"chord": "4"}),
    ],
)
def test_a_size_typed_under_two_pixels_at_the_zoom_given_makes_its_entity(session, command, points, values):
    """Decision 337: the 2-pixel rule guards against a stray click and reads only places the pointer gave; a size the
    person typed is made whatever the zoom, refused only when degenerate."""
    result = session.execute(command, {"points": [{"at": [float(x), float(y)]} for x, y in points], "values": values, "scale": SCALE})
    assert result.ok and result.value["added"], (command, result.error)


def test_the_typed_sizes_are_what_is_made_and_a_clicked_size_under_two_pixels_is_still_refused(session):
    line = session.execute("sketch.line", {"points": [{"at": [0.0, 0.0]}, {"at": [1.0, 0.0]}], "values": {"length": "0.5"}, "scale": SCALE})
    assert line.ok, line.error
    entity = session.active_sketch.sketch.entities[line.value["added"][0]]
    assert math.dist(entity.start, entity.end) == pytest.approx(0.5)
    circle = session.execute("sketch.circle", {"points": [{"at": [20.0, 0.0]}, {"at": [20.1, 0.0]}], "values": {"diameter": "20"}, "scale": 5.128})
    assert circle.ok, circle.error  # S70's case: a radius of 10 mm is 1.95 pixels at 5.128 mm a pixel
    made = [e for e in session.active_sketch.sketch.entities.values() if e.type == "circle"]
    assert len(made) == 1 and made[0].radius == pytest.approx(10.0)
    clicked = session.execute("sketch.line", {"points": [{"at": [40.0, 0.0]}, {"at": [45.0, 0.0]}], "scale": SCALE})
    assert not clicked.ok and clicked.error.code == "command.params.invalid", "a clicked line of one pixel is a stray click"
    degenerate = session.execute("sketch.line", {"points": [{"at": [0.0, 9.0]}, {"at": [1.0, 9.0]}], "values": {"length": "0.00000001"}, "scale": SCALE})
    assert not degenerate.ok and degenerate.error.message, "a typed size under the model's limit is refused with words"


def test_a_drag_whose_move_no_number_holds_is_refused_in_its_own_words_and_changes_nothing(session):
    """Decision 635 (b)'s search (item E28: every sketch command asked two far numbers at once, 23,177 asks) found one
    maker left of a number that is not finite: a drag taken at one end of the numbers and let go at the other moves the
    point by more than any number, and the design held an infinity. It is refused before anything moves, whichever axis,
    way and place of its path; the kept ask is run again by ``test_commands_fuzz.py``."""
    line = _line(session, (0, 0), (20, 0))
    before = (session.active_sketch.sketch.to_params(), session.undo.depth)
    for start, path in (
        ([20.0, 1e308], [[25.0, -1e308]]),
        ([-1e308, 0.0], [[1e308, 5.0]]),
        ([1e308, 0.0], [[25.0, 5.0], [-1e308, 5.0], [30.0, 5.0]]),
    ):
        result = session.execute("sketch.drag", {"item": f"{line}.end", "start": start, "path": path})
        assert not result.ok and result.error.code == "command.params.invalid", (start, path)
        assert result.error.message == "Drag: those places are too far apart for a sketch to hold the move between them; give nearer places"
        assert (session.active_sketch.sketch.to_params(), session.undo.depth) == before and session.active_sketch.drag is None
