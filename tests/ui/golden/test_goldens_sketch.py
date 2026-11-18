"""Golden images of the sketcher (Phase 2 chunk 6 item T2, goldens 4 to 11; chunks 1 to 4): entering a sketch, the
feedback colours, badges, profiles, dimensions, a driven dimension, the curves and text. Each view built by QTest
input on the real window where a tool draws it (never the real pointer) or on the sketch model where only its look
is the point; each setup checked through the state dump (API 1.11) before its picture is compared."""

from __future__ import annotations

import math

import pytest
from PySide6.QtCore import Qt

from jjcad.api import state_dump
from jjcad.solver.backend import ORIGIN
from tests.ui.sketch.conftest import at, click, key, move_to, settle, start_sketch_on_xy, toolbar_run, typed, typed_arc, typed_circle, typed_dimension, typed_line, typed_rectangle
from tests.ui.sketch.test_sketch_chunk4_spline import draw_spline
from tests.unit.sketch.conftest import rectangle

AWAY = (-58.0, 44.0)  # the pointer's rest, clear of every view's geometry


def finish(canvas, session, qtbot) -> dict:
    """Rest the pointer away from the geometry (each piece made by a typed step, item E5f), let it paint; the state
    dump's sketch."""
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
    start_sketch_on_xy(qtbot, golden_canvas, session)
    free = typed_line(session, (-45.0, 20.0), (-15.0, 32.0))
    typed_rectangle(session, -40.0, -25.0, 25.0, 15.0)  # partly constrained: horizontal, vertical, joined
    circle = typed_circle(session, (0.0, 0.0), 6.0)  # fully constrained: its centre on the origin, a diameter
    typed(session, "sketch.constraint.coincident", {"refs": [f"{circle}.center", ORIGIN]})
    typed_dimension(session, "diameter", [circle])
    sketch = finish(golden_canvas, session, qtbot)
    constrained = sketch["solve"]["constrained"]
    assert constrained[circle] is True and constrained[free] is False, constrained
    golden("sketch_feedback_colours")


@pytest.mark.golden("sketch_constraint_badges")
def test_sketch_constraint_badges(golden, golden_canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, golden_canvas, session)
    lines = rectangle(ed.sketch, -40.0, -20.0, 40.0, 25.0)
    ed.sketch.add_constraint("equal", [lines[1].id, lines[3].id])  # an Equal the command refuses as already holding: on the model
    ed.commit("Golden geometry")
    sketch = finish(golden_canvas, session, qtbot)
    types = sorted(c["type"] for c in sketch["constraints"].values())
    assert types.count("horizontal") == 2 and types.count("vertical") == 2 and "equal" in types, types
    golden("sketch_constraint_badges")


@pytest.mark.golden("sketch_profiles")
def test_sketch_profiles(golden, golden_canvas, session, qtbot):
    start_sketch_on_xy(qtbot, golden_canvas, session)
    typed_rectangle(session, -45.0, -25.0, 40.0, 30.0)
    typed_circle(session, (-30.0, -10.0), 7.0)  # a hole in the rectangle's profile
    typed_circle(session, (5.0, -15.0), 10.0)  # touching the rectangle's right side at (-5, -15): a tangent contact
    sketch = finish(golden_canvas, session, qtbot)
    assert sketch["profiles"] >= 3, sketch["profiles"]
    golden("sketch_profiles")


@pytest.mark.golden("sketch_dimensions")
def test_sketch_dimensions(golden, golden_canvas, session, qtbot):
    start_sketch_on_xy(qtbot, golden_canvas, session)
    base = typed_line(session, (-45.0, -25.0), (-15.0, -25.0))
    typed_dimension(session, "distance_x", [f"{base}.start", f"{base}.end"])  # linear, 30
    slant = typed_line(session, (-45.0, 0.0), (-25.0, 15.0))
    typed_dimension(session, "distance", [f"{slant}.start", f"{slant}.end"])  # aligned, 25
    leg = typed_line(session, (-10.0, -25.0), (5.0, -25.0))
    arm = typed_line(session, (-10.0, -25.0), (0.0, -15.0))
    typed_dimension(session, "angle", [leg, arm])  # angular, 45
    circle = typed_circle(session, (-30.0, 30.0), 6.0)
    typed_dimension(session, "diameter", [circle])  # Ø 12
    arc = typed_arc(session, (10.0, 30.0), 8.0, 0.0, 2.0)
    typed_dimension(session, "radius", [arc])  # R 8
    sketch = finish(golden_canvas, session, qtbot)
    assert sorted(d["type"] for d in sketch["dimensions"].values()) == ["angle", "diameter", "distance", "distance_x", "radius"]
    golden("sketch_dimensions")


@pytest.mark.golden("sketch_driven_dimension")
def test_sketch_driven_dimension(golden, golden_canvas, session, qtbot):
    start_sketch_on_xy(qtbot, golden_canvas, session)
    lines = typed_rectangle(session, -40.0, -20.0, 40.0, 25.0)
    typed_dimension(session, "distance", [f"{lines[0]}.start", f"{lines[0]}.end"])  # 40
    typed_dimension(session, "distance", [f"{lines[2]}.start", f"{lines[2]}.end"], driven=True)  # the answer's driven one
    sketch = finish(golden_canvas, session, qtbot)
    assert sorted(d["driven"] for d in sketch["dimensions"].values()) == [False, True]
    golden("sketch_driven_dimension")


@pytest.mark.golden("sketch_curves")
def test_sketch_curves(golden, golden_canvas, golden_window, session, qtbot):
    ed = start_sketch_on_xy(qtbot, golden_canvas, session)
    for i, (start, end) in enumerate(((0.0, 1.6), (0.5, 2.6), (3.2, 5.6))):  # three arcs
        typed_arc(session, (-45.0 + 15.0 * i, 34.0), 5.0, start, end)
    # the ellipse add_ellipse((25, -30), 12, 5, 0.3) makes: its centre, its major axis's end, its minor axis's end
    axis, minor = (math.cos(0.3), math.sin(0.3)), (-math.sin(0.3), math.cos(0.3))
    ends = [[25.0 + 12.0 * axis[0], -30.0 + 12.0 * axis[1]], [25.0 + 5.0 * minor[0], -30.0 + 5.0 * minor[1]]]
    made = typed(session, "sketch.ellipse", {"points": [{"at": [25.0, -30.0]}, {"at": ends[0]}, {"at": ends[1]}]})["added"]
    axes = [eid for eid in made if ed.sketch.entities[eid].type != "ellipse"]
    if axes:  # its axes and their points, which the golden of the bare ellipse does not hold
        typed(session, "edit.delete", {"items": axes})
    settle(qtbot, golden_canvas)
    canvas, window = golden_canvas, golden_window
    toolbar_run(qtbot, window, "sketch.polygon")  # a hexagon by the Polygon tool
    settle(qtbot, canvas)
    click(qtbot, canvas, at(canvas, session, -35.0, 5.0))
    click(qtbot, canvas, at(canvas, session, -27.5, 5.0))
    key(qtbot, window, Qt.Key.Key_Escape)
    toolbar_run(qtbot, window, "sketch.slot")  # a slot by the Slot tool
    settle(qtbot, canvas)
    click(qtbot, canvas, at(canvas, session, -45.0, -25.0))
    click(qtbot, canvas, at(canvas, session, -20.0, -25.0))
    click(qtbot, canvas, at(canvas, session, -30.0, -20.0))
    key(qtbot, window, Qt.Key.Key_Escape)
    draw_spline(window, canvas, session, qtbot, [(0.0, 5.0), (12.5, 20.0), (25.0, 7.5), (40.0, 22.5)])
    spline = next(e for e in ed.sketch.entities.values() if e.type == "spline")
    ed.toggle_comb(spline.id)  # Toggle Curvature Display
    sketch = finish(canvas, session, qtbot)
    found = counts(sketch)
    assert found.get("arc", 0) >= 5 and found.get("ellipse") == 1 and found.get("spline") == 1 and found.get("line", 0) >= 8, found
    golden("sketch_curves")


@pytest.mark.golden("sketch_text")
def test_sketch_text(golden, golden_canvas, session, qtbot):
    start_sketch_on_xy(qtbot, golden_canvas, session)
    typed(session, "sketch.text", {"points": [{"at": [-45.0, -10.0]}, {"at": [5.0, 2.0]}], "text": "JJ CAD", "height": "5"})
    sketch = finish(golden_canvas, session, qtbot)
    assert counts(sketch) == {"text": 1}
    golden("sketch_text")
