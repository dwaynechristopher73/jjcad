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
    params = {
        "item": f"{line}.end",
        "start": [10.0, 0.0],
        "path": [list(p) for p in editor.drag_path],
        "scale": editor.drag_scale,
        "join": not editor.drag_ctrl,
    }
    assert session.execute("sketch.drag", params).ok and editor.drag is None
    fresh = Session(session.registry)
    assert fresh.execute("sketch.create", {"plane": "XY"}).ok
    _line(fresh, (0, 0), (10, 0))
    assert fresh.execute("sketch.drag", params).ok
    assert fresh.active_sketch.sketch.to_params() == editor.sketch.to_params()
    assert _end(session, f"{line}.end") == pytest.approx((14.0, 6.5))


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
