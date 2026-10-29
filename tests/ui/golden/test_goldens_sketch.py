"""Golden images of the sketcher (Phase 2 chunk 6 item T2, goldens 4 to 11; chunks 1 to 4): entering a sketch, the
feedback colours, badges, profiles, dimensions, a driven dimension, the curves and text. Each view built by QTest
input on the real window where a tool draws it (never the real pointer) or on the sketch model where only its look
is the point; each setup checked through the state dump (API 1.11) before its picture is compared."""

from __future__ import annotations

import pytest
from PySide6.QtCore import Qt

from jjcad.api import state_dump
from jjcad.solver.backend import ORIGIN
from tests.ui.sketch.conftest import LEFT, at, click, key, move_to, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk4_shapes import create_button
from tests.ui.sketch.test_sketch_chunk4_spline import draw_spline
from tests.unit.sketch.conftest import rectangle

AWAY = (-58.0, 44.0)  # the pointer's rest, clear of every view's geometry


def finish(ed, canvas, session, qtbot, label: str = "Golden geometry") -> dict:
    """Commit the model's geometry, rest the pointer away from it, let it paint; the state dump's sketch."""
    ed.commit(label)
    move_to(canvas, at(canvas, session, *AWAY))
    settle(qtbot, canvas, 3)
    return state_dump(session)["sketch"]


def counts(sketch: dict) -> dict:
    out: dict = {}
    for entity in sketch["entities"].values():
        out[entity["type"]] = out.get(entity["type"], 0) + 1
    return out


@pytest.mark.golden("sketch_entered_xy")
def test_sketch_entered_xy(golden, golden_canvas, session, qtbot):
    start_sketch_on_xy(qtbot, golden_canvas, session)
    move_to(golden_canvas, at(golden_canvas, session, *AWAY))
    sketch = state_dump(session)["sketch"]
    assert state_dump(session)["mode"] == "sketch" and sketch["plane"] and sketch["entities"] == {}
    golden("sketch_entered_xy")


@pytest.mark.golden("sketch_feedback_colours")
def test_sketch_feedback_colours(golden, golden_canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, golden_canvas, session)
    s = ed.sketch
    free = s.add_line((-45.0, 20.0), (-15.0, 32.0))
    rectangle(s, -40.0, -25.0, 25.0, 15.0)  # partly constrained: horizontal, vertical, joined
    circle = s.add_circle((0.0, 0.0), 6.0)  # fully constrained: its centre on the origin, a diameter
    s.add_constraint("coincident", [f"{circle.id}.center", ORIGIN])
    s.add_dimension("diameter", [circle.id], 12.0, dimension_id=session.document.allocate_dimension_id())
    sketch = finish(ed, golden_canvas, session, qtbot)
    constrained = sketch["solve"]["constrained"]
    assert constrained[circle.id] is True and constrained[free.id] is False, constrained
    golden("sketch_feedback_colours")


@pytest.mark.golden("sketch_constraint_badges")
def test_sketch_constraint_badges(golden, golden_canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, golden_canvas, session)
    lines = rectangle(ed.sketch, -40.0, -20.0, 40.0, 25.0)
    ed.sketch.add_constraint("equal", [lines[1].id, lines[3].id])
    sketch = finish(ed, golden_canvas, session, qtbot)
    types = sorted(c["type"] for c in sketch["constraints"].values())
    assert types.count("horizontal") == 2 and types.count("vertical") == 2 and "equal" in types, types
    golden("sketch_constraint_badges")


@pytest.mark.golden("sketch_profiles")
def test_sketch_profiles(golden, golden_canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, golden_canvas, session)
    rectangle(ed.sketch, -45.0, -25.0, 40.0, 30.0)
    ed.sketch.add_circle((-30.0, -10.0), 7.0)  # a hole in the rectangle's profile
    ed.sketch.add_circle((5.0, -15.0), 10.0)  # touching the rectangle's right side at (-5, -15): a tangent contact
    sketch = finish(ed, golden_canvas, session, qtbot)
    assert sketch["profiles"] >= 3, sketch["profiles"]
    golden("sketch_profiles")


@pytest.mark.golden("sketch_dimensions")
def test_sketch_dimensions(golden, golden_canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, golden_canvas, session)
    s = ed.sketch
    new_id = session.document.allocate_dimension_id
    base = s.add_line((-45.0, -25.0), (-15.0, -25.0))
    s.add_dimension("distance_x", [f"{base.id}.start", f"{base.id}.end"], 30.0, dimension_id=new_id())  # linear
    slant = s.add_line((-45.0, 0.0), (-25.0, 15.0))
    s.add_dimension("distance", [f"{slant.id}.start", f"{slant.id}.end"], 25.0, dimension_id=new_id())  # aligned
    leg = s.add_line((-10.0, -25.0), (5.0, -25.0))
    arm = s.add_line((-10.0, -25.0), (0.0, -15.0))
    s.add_dimension("angle", [leg.id, arm.id], 45.0, dimension_id=new_id())  # angular
    circle = s.add_circle((-30.0, 30.0), 6.0)
    s.add_dimension("diameter", [circle.id], 12.0, dimension_id=new_id())  # Ø
    arc = s.add_arc((10.0, 30.0), 8.0, 0.0, 2.0)
    s.add_dimension("radius", [arc.id], 8.0, dimension_id=new_id())  # R
    sketch = finish(ed, golden_canvas, session, qtbot)
    assert sorted(d["type"] for d in sketch["dimensions"].values()) == ["angle", "diameter", "distance", "distance_x", "radius"]
    golden("sketch_dimensions")


@pytest.mark.golden("sketch_driven_dimension")
def test_sketch_driven_dimension(golden, golden_canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, golden_canvas, session)
    lines = rectangle(ed.sketch, -40.0, -20.0, 40.0, 25.0)
    new_id = session.document.allocate_dimension_id
    ed.sketch.add_dimension("distance", [f"{lines[0].id}.start", f"{lines[0].id}.end"], 40.0, dimension_id=new_id())
    ed.sketch.add_dimension("distance", [f"{lines[2].id}.start", f"{lines[2].id}.end"], 40.0, driven=True, dimension_id=new_id())  # the answer's driven one
    sketch = finish(ed, golden_canvas, session, qtbot)
    assert sorted(d["driven"] for d in sketch["dimensions"].values()) == [False, True]
    golden("sketch_driven_dimension")


@pytest.mark.golden("sketch_curves")
def test_sketch_curves(golden, golden_canvas, golden_window, session, qtbot):
    ed = start_sketch_on_xy(qtbot, golden_canvas, session)
    s = ed.sketch
    for i, (start, end) in enumerate(((0.0, 1.6), (0.5, 2.6), (3.2, 5.6))):  # three arcs
        s.add_arc((-45.0 + 15.0 * i, 34.0), 5.0, start, end)
    s.add_ellipse((25.0, -30.0), 12.0, 5.0, 0.3)
    ed.commit("Golden geometry")
    settle(qtbot, golden_canvas)
    canvas, window = golden_canvas, golden_window
    qtbot.mouseClick(create_button(window, "sketch.polygon"), LEFT)  # a hexagon by the Polygon tool
    settle(qtbot, canvas)
    click(qtbot, canvas, at(canvas, session, -35.0, 5.0))
    click(qtbot, canvas, at(canvas, session, -27.5, 5.0))
    key(qtbot, window, Qt.Key.Key_Escape)
    qtbot.mouseClick(create_button(window, "sketch.slot"), LEFT)  # a slot by the Slot tool
    settle(qtbot, canvas)
    click(qtbot, canvas, at(canvas, session, -45.0, -25.0))
    click(qtbot, canvas, at(canvas, session, -20.0, -25.0))
    click(qtbot, canvas, at(canvas, session, -30.0, -20.0))
    key(qtbot, window, Qt.Key.Key_Escape)
    draw_spline(window, canvas, session, qtbot, [(0.0, 5.0), (12.5, 20.0), (25.0, 7.5), (40.0, 22.5)])
    spline = next(e for e in ed.sketch.entities.values() if e.type == "spline")
    ed.toggle_comb(spline.id)  # Toggle Curvature Display
    sketch = finish(ed, canvas, session, qtbot)
    found = counts(sketch)
    assert found.get("arc", 0) >= 5 and found.get("ellipse") == 1 and found.get("spline") == 1 and found.get("line", 0) >= 8, found
    golden("sketch_curves")


@pytest.mark.golden("sketch_text")
def test_sketch_text(golden, golden_canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, golden_canvas, session)
    ed.sketch.add_text((-45.0, -10.0), (5.0, 2.0), "JJ CAD")
    sketch = finish(ed, golden_canvas, session, qtbot)
    assert counts(sketch) == {"text": 1}
    golden("sketch_text")
