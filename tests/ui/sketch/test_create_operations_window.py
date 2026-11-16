"""Phase 2.5 item E5b, the window's side: a create tool is the collector of its command's typed operation, so what
it draws by real input is what the same values give with no window (ROADMAP's E5 test: "the state dump of a headless
Line and Dimension equals the window's for the same inputs"; the Dimension tool is item E5c's, so the Line here has
a typed Length, its driving dimension one of the operation's values: S62)."""

from __future__ import annotations

from PySide6.QtCore import Qt

from jjcad.api import state_dump
from jjcad.core.session import Session
from tests.ui.sketch.conftest import at, click, key, move_to, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk3_value_box import type_text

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
    headless = Session(session.registry)
    assert headless.view is None and headless.ui is None
    assert headless.execute("sketch.create", {"plane": "XY"}).ok
    assert headless.execute("sketch.line", params).ok
    assert sketch_state(headless) == window_state
