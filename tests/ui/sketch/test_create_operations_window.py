"""Phase 2.5 item E5b, the window's side: a create tool is the collector of its command's typed operation, so what
it draws by real input is what the same values give with no window (ROADMAP's E5 test: "the state dump of a headless
Line and Dimension equals the window's for the same inputs"; the Dimension tool is item E5c's, so the Line here has
a typed Length, its driving dimension one of the operation's values: S62)."""

from __future__ import annotations

import math

import pytest
from PySide6.QtCore import QPoint, Qt

from jjcad.api import state_dump
from jjcad.core.session import Session
from tests.ui.sketch.conftest import at, click, drag, key, move_to, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk3_value_box import focused_key, open_box, place_dimension, type_text

SKETCH_KEYS = ("name", "plane", "entities", "constraints", "dimensions", "solve", "profiles")


def sketch_state(session) -> dict:
    dump = state_dump(session)
    return {"sketch": {key: dump["sketch"][key] for key in SKETCH_KEYS}, "model_parameters": dump["document"]["model_parameters"]}


def test_a_line_with_a_typed_length_drawn_in_the_window_gives_the_state_its_values_give_with_no_window(window, canvas, session, qtbot):
    session.new_document()
    start_sketch_on_xy(qtbot, canvas, session)
    key(qtbot, window, Qt.Key.Key_L)
    click(qtbot, canvas, at(canvas, session, -40, -10))
    move_to(canvas, at(canvas, session, -20, 5))
    settle(qtbot, canvas)
    type_text(qtbot, "30")
    click(qtbot, canvas, at(canvas, session, -20, 5))
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    window_state = sketch_state(session)
    assert list(window_state["sketch"]["entities"]) == ["L1"] and list(window_state["sketch"]["dimensions"]) == ["d1"]
    # the window's record holds the Line as one typed command: its values are the same inputs, run with no window
    lines = [line for line in session.journal.lines() if line.get("command") == "sketch.line"]
    assert len(lines) == 1 and lines[0]["ok"] and not lines[0].get("untyped")
    params = lines[0]["params"]
    assert params["values"] == {"length": "30"} and len(params["points"]) == 2
    # the window hands over the zoom it drew at, where an operation keeps the 2-pixel rule (decision 327)
    a, b = at(canvas, session, 0, 0), at(canvas, session, 2000, 0)  # a long span: whole pixels cost under half a per cent
    assert params.get("scale") == pytest.approx(2000.0 / abs(b.x() - a.x()), rel=0.01), params.get("scale")
    headless = Session(session.registry)
    assert headless.view is None and headless.ui is None
    assert headless.execute("sketch.create", {"plane": "XY"}).ok
    assert headless.execute("sketch.line", params).ok
    assert sketch_state(headless) == window_state


def test_a_line_and_its_dimension_set_in_the_value_box_give_the_state_their_record_gives_with_no_window(window, canvas, session, qtbot):
    """ROADMAP's E5 test, its Dimension half (item E5c, S62): a Line drawn by two clicks, the Dimension tool's pick and
    placement click, then 30 typed in the value box and Enter. The record holds three typed commands, and the same
    values run with no window give the same sketch."""
    session.new_document()
    start_sketch_on_xy(qtbot, canvas, session)
    key(qtbot, window, Qt.Key.Key_L)
    click(qtbot, canvas, at(canvas, session, -300, -100))  # long enough at the launch view's zoom that the pick is the line
    click(qtbot, canvas, at(canvas, session, 300, -100))
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    place_dimension(qtbot, window, canvas, session, (100, -100), (0, 60))  # straight off the middle: the aligned zone
    settle(qtbot, canvas)
    open_box(window)
    type_text(qtbot, "30")
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas)
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    window_state = sketch_state(session)
    dimensions = window_state["sketch"]["dimensions"]
    assert list(dimensions) == ["d1"] and session.active_sketch.sketch.dimensions["d1"].expr == "30", dimensions
    typed = [line for line in session.journal.lines() if str(line.get("command", "")).startswith("sketch.") and line.get("command") != "sketch.create"]
    assert [line["command"] for line in typed] == ["sketch.line", "sketch.dimension", "sketch.dimension.set"], typed
    assert all(line["ok"] and not line.get("untyped") for line in typed)
    assert typed[1]["params"]["type"] == "distance" and typed[2]["params"]["value"] == "30"
    headless = Session(session.registry)
    assert headless.view is None and headless.ui is None
    assert headless.execute("sketch.create", {"plane": "XY"}).ok
    for line in typed:
        result = headless.execute(line["command"], line["params"])
        assert result.ok, result.error
    assert sketch_state(headless) == window_state


def test_a_length_typed_under_two_pixels_at_the_window_s_zoom_makes_the_line(window, canvas, session, qtbot):
    """Decision 337 (answering S69 (d)): the 2-pixel rule guards against a stray click and reads only places the pointer
    gave, so a Length typed into Line's box is made at any zoom: here a tenth of a pixel. (PP12's test held the opposite
    until the decision; it is replaced by this one.)"""
    session.new_document()
    start_sketch_on_xy(qtbot, canvas, session)
    a, b = at(canvas, session, 0, 0), at(canvas, session, 2000, 0)
    tiny = 2000.0 / abs(b.x() - a.x()) / 10.0  # a tenth of a pixel at this zoom
    key(qtbot, window, Qt.Key.Key_L)
    click(qtbot, canvas, at(canvas, session, -40, -10))
    move_to(canvas, at(canvas, session, -20, 5))
    settle(qtbot, canvas)
    type_text(qtbot, f"{tiny:.6f}")
    click(qtbot, canvas, at(canvas, session, -20, 5))
    settle(qtbot, canvas)
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    entities = session.active_sketch.sketch.entities
    assert list(entities) == ["L1"], "a Length typed under 2 pixels at this zoom made nothing"
    assert math.dist(entities["L1"].start, entities["L1"].end) == pytest.approx(float(f"{tiny:.6f}"))


def test_a_diameter_typed_with_a_click_a_pixel_from_the_centre_makes_the_circle(window, canvas, session, qtbot):
    """Decision 337, S70's case traced: at the fixture's zoom (5.1 mm a pixel) a typed Diameter of 20 is a radius of
    1.95 pixels, and the tool's 2-pixel rule read it as a stray click, so the circle was refused; a typed size is made."""
    session.new_document()
    start_sketch_on_xy(qtbot, canvas, session)
    centre = at(canvas, session, -40, -10)
    near = QPoint(centre.x() + 1, centre.y())
    key(qtbot, window, Qt.Key.Key_C)
    click(qtbot, canvas, centre)
    move_to(canvas, near)
    settle(qtbot, canvas)
    type_text(qtbot, "20")
    click(qtbot, canvas, near)
    settle(qtbot, canvas)
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    circles = [e for e in session.active_sketch.sketch.entities.values() if e.type == "circle"]
    assert len(circles) == 1 and circles[0].radius == pytest.approx(10.0), "a typed Diameter of 20 made no circle"


def test_a_drag_let_go_in_the_window_gives_the_state_its_record_gives_with_no_window(window, canvas, session, qtbot):
    """Item E5e, the SPEC's first test: a line's end dragged by real input is one typed ``sketch.drag`` in the record,
    the path the drag went along its values, and the same values run with no window give the same sketch."""
    session.new_document()
    start_sketch_on_xy(qtbot, canvas, session)
    key(qtbot, window, Qt.Key.Key_L)
    click(qtbot, canvas, at(canvas, session, -300, -100))
    click(qtbot, canvas, at(canvas, session, 300, -100))
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    drag(qtbot, canvas, at(canvas, session, 300, -100), at(canvas, session, 200, 150), steps=6)
    settle(qtbot, canvas)
    window_state = sketch_state(session)
    typed = [line for line in session.journal.lines() if str(line.get("command", "")).startswith("sketch.") and line.get("command") != "sketch.create"]
    assert [line["command"] for line in typed] == ["sketch.line", "sketch.drag"], typed
    assert all(line["ok"] and not line.get("untyped") for line in typed)
    params = typed[1]["params"]
    assert params["item"] == "L1.end" and len(params["path"]) >= 6, params
    assert session.active_sketch.sketch.entities["L1"].end == pytest.approx(tuple(params["path"][-1]))
    headless = Session(session.registry)
    assert headless.view is None and headless.ui is None
    assert headless.execute("sketch.create", {"plane": "XY"}).ok
    for line in typed:
        result = headless.execute(line["command"], line["params"])
        assert result.ok, result.error
    assert sketch_state(headless) == window_state


def test_a_drag_whose_sketch_an_undo_replaced_writes_nothing_at_its_release_and_records_nothing(window, canvas, session, qtbot):
    """The E5e review's major 1, the window's side: Ctrl+Z with the button down reads the working copy again under the
    drag; the release writes nothing (F24) and records no drag, so the record replays to what the window shows."""
    session.new_document()
    start_sketch_on_xy(qtbot, canvas, session)
    for y in (-100, 100):
        key(qtbot, window, Qt.Key.Key_L)
        click(qtbot, canvas, at(canvas, session, -300, y))
        click(qtbot, canvas, at(canvas, session, 300, y))
        key(qtbot, window, Qt.Key.Key_Escape)
        settle(qtbot, canvas)
    end = session.active_sketch.sketch.entities["L1"].end
    undone: list[bool] = []

    def undo_once(_point) -> None:
        if not undone:
            undone.append(True)
            key(qtbot, window, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)

    drag(qtbot, canvas, at(canvas, session, 300, -100), at(canvas, session, 200, 150), steps=6, mid=undo_once)
    settle(qtbot, canvas)
    sketch = session.active_sketch.sketch
    assert list(sketch.entities) == ["L1"] and sketch.entities["L1"].end == pytest.approx(end), sketch.entities
    lines = [line for line in session.journal.lines() if str(line.get("command", "")).startswith(("sketch.", "edit.")) and line.get("command") != "sketch.create"]
    assert [line["command"] for line in lines] == ["sketch.line", "sketch.line", "edit.undo"], lines
    headless = Session(session.registry)
    assert headless.execute("sketch.create", {"plane": "XY"}).ok
    for line in lines:
        result = headless.execute(line["command"], line.get("params") or {})
        assert result.ok, result.error
    assert sketch_state(headless) == sketch_state(session)
