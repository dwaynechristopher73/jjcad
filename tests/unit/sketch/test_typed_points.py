"""Session 4 step 0(a), headless: typed points (the command line, API 1.9
``SketchTool.typed_point``) join an existing point only when they land on it
exactly, within 1e-6 mm (plan departure 33 as changed by Dwayne on
2026-10-21). Such a point is taken as a click on that point's snap would
take it: a Line chain typed back to its own start closes and ends with Line
still running (reference 5.1), a point-to-point coincident has no badge,
and a circle's centre on another circle's centre is Concentric. A point
0.01 mm off joins nothing, nothing but an exactly hit point is snapped to
(no on-curve, midpoint, Horizontal or Vertical), and nothing typed makes a
dimension or a Fix. The view is absent here, so the tools project sketch
millimetres as pixels one to one."""

from __future__ import annotations

import math

import pytest

from jjcad.core.plugins import PluginManager
from jjcad.core.registry import Registry
from jjcad.core.sketch import Sketch
from jjcad.plugins.sketch.tools import EXACT_MM, CircleTool, LineTool
from tests.unit.sketch.test_dimension_tool import make

REGISTRY: list[Registry] = []  # the registry the module's fixture loaded (the tools' commands run on a real session, item E5b)


@pytest.fixture(scope="module", autouse=True)
def registry():
    registry = Registry()
    manager = PluginManager(registry)
    manager.load("jjcad.plugins.sketch", "builtin")
    REGISTRY.append(registry)
    yield registry
    REGISTRY.clear()
    manager.unload_all()


def running(tool_class, sketch: Sketch | None = None):
    editor, session = make(sketch if sketch is not None else Sketch(), REGISTRY[0])
    tool = tool_class(session, editor)
    editor.set_tool(tool, tool.tool_id)
    return editor, tool


def lines(editor) -> list:
    return sorted((e for e in editor.sketch.entities.values() if e.type == "line"), key=lambda e: int(e.id[1:]))


def joint(editor, a: str, b: str):
    """The coincident between two point references, if there is one."""
    return next((c for c in editor.sketch.constraints.values() if c.type == "coincident" and set(c.refs) == {a, b}), None)


def nothing_but_coincidents(editor) -> bool:
    return {c.type for c in editor.sketch.constraints.values()} <= {"coincident"} and not editor.sketch.dimensions


def test_the_exact_hit_tolerance_is_a_millionth_of_a_millimetre():
    assert EXACT_MM == 1e-6


def test_a_line_chain_typed_back_to_its_start_closes_ends_and_keeps_line():
    editor, tool = running(LineTool)
    for p in [(0.0, 0.0), (40.0, 0.0), (40.0, 25.0), (0.0, 25.0), (0.0, 0.0)]:
        tool.typed_point(p)
    l1, l2, l3, l4 = lines(editor)
    assert math.dist(l4.start, (0.0, 25.0)) < 1e-9 and math.dist(l4.end, (0.0, 0.0)) < 1e-9
    closing = joint(editor, "L1.start", "L4.end")
    assert closing is not None and not closing.badge  # point to point: no badge (14.9)
    assert editor.tool is tool and editor.tool_id == "line"  # Line still runs
    assert tool.start is None and not tool.chain_active()  # the chain ended (5.1)
    assert joint(editor, "origin", "L1.start") is not None  # the first 0,0 joined the sketch origin (session 4g fix 6)
    assert nothing_but_coincidents(editor) and len(editor.sketch.constraints) == 5  # the origin's, three chain joints and the closing one
    assert len(editor.regions) == 1  # a closed profile
    tool.typed_point((60.0, 0.0))  # the next point starts a new chain
    assert tool.start == (60.0, 0.0) and not tool.chain_active()


def test_a_point_a_hundredth_of_a_millimetre_off_joins_nothing_and_the_chain_goes_on():
    editor, tool = running(LineTool)
    for p in [(0.0, 0.0), (40.0, 0.0), (40.0, 25.0), (0.0, 25.0), (0.01, 0.0)]:
        tool.typed_point(p)
    assert len(lines(editor)) == 4 and joint(editor, "L1.start", "L4.end") is None
    assert [c.refs for c in editor.sketch.constraints.values() if "L1.start" in c.refs] == [["origin", "L1.start"]]  # only its joint to the sketch origin
    assert tool.chain_active() and math.dist(tool.start, (0.01, 0.0)) < 1e-12  # the chain goes on from the typed point (0.01 mm off the origin too)
    assert nothing_but_coincidents(editor) and len(editor.sketch.constraints) == 4


def test_typed_points_on_points_of_other_geometry_write_the_coincidents_a_click_writes():
    sketch = Sketch()
    sketch.add_line((100.0, 0.0), (100.0, 30.0))  # L1
    sketch.add_circle((60.0, 0.0), 10.0)  # C1
    editor, tool = running(LineTool, sketch)
    tool.typed_point((100.0, 30.0))  # the start on L1's end
    tool.typed_point((60.0, 0.0))  # the end on C1's centre: joins it and ends the chain
    (new,) = [e for e in lines(editor) if e.id != "L1"]
    start, end = joint(editor, "L1.end", f"{new.id}.start"), joint(editor, "C1.center", f"{new.id}.end")
    assert start is not None and end is not None and not start.badge and not end.badge
    assert tool.start is None and not tool.chain_active() and editor.tool is tool
    assert nothing_but_coincidents(editor)


def test_nothing_but_an_exactly_hit_point_is_snapped_to():
    sketch = Sketch()
    sketch.add_line((0.0, 0.0), (40.0, 0.0))  # L1, horizontal, its midpoint at (20, 0)
    sketch.add_circle((0.0, 60.0), 10.0)  # C1
    editor, tool = running(LineTool, sketch)
    tool.typed_point((20.0, 0.0))  # exactly on L1's midpoint: no Midpoint, no coincident on the line
    tool.typed_point((20.0, 20.0))  # straight up: no Vertical
    tool.typed_point((60.0, 20.0))  # level with the last point: no Horizontal
    tool.typed_point((10.0, 60.0))  # exactly on C1's edge: no coincident on the circle, and the chain goes on
    assert len(lines(editor)) == 4 and tool.chain_active()
    assert nothing_but_coincidents(editor)
    assert all(c.refs[0] != "L1" and "L1" not in c.refs and "C1" not in c.refs for c in editor.sketch.constraints.values())


def test_a_typed_centre_on_a_circles_centre_is_concentric_as_a_click_there():
    sketch = Sketch()
    sketch.add_circle((30.0, 30.0), 10.0)  # C1
    editor, tool = running(CircleTool, sketch)
    tool.typed_point((30.0, 30.0))
    tool.typed_point((30.0, 50.0))  # the edge: a circle of radius 20
    (c2,) = [e for e in editor.sketch.entities.values() if e.type == "circle" and e.id != "C1"]
    assert abs(c2.radius - 20.0) < 1e-9
    kinds = sorted((c.type, tuple(c.refs)) for c in editor.sketch.constraints.values())
    assert kinds == [("concentric", ("C1", c2.id))] and not editor.sketch.dimensions
