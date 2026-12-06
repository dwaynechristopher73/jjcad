"""Chunk 2: direct drag with the live solver (headless, reference 6.9).

The hybrid the spike settled on (pin the dragged point, fall back to a
plain solve when the constraints forbid the move), on the spike's sketches:
a rectangle corner deforms the rectangle, a point slides along a
horizontal line, fully constrained geometry stays, a circle's edge changes
the radius and its centre moves it, a line body translates. One commit per
drag through the editor, and the per-move cost on a 400-entity sketch.
"""

from __future__ import annotations

import math
import statistics
import time

import pytest

from jjcad.core.sketch import Sketch
from jjcad.core.sketch.drag import DragSession
from jjcad.core.sketch.model import SketchError
from jjcad.core.sketch.solve import solve_sketch
from tests.unit.sketch.conftest import rectangle
from tests.unit.sketch.test_selection import FakeSession

MAX_MOVE_S_400 = 0.015  # solver time per move on 400 entities: 10 times the spike's 1.0 ms solve (plus the write back)


def rect_sketch() -> Sketch:
    sketch = Sketch()
    rectangle(sketch, 0, 0, 40, 25)
    solve_sketch(sketch)
    return sketch


def test_dragging_a_rectangle_corner_deforms_the_rectangle_and_stays_under_the_cursor():
    sketch = rect_sketch()
    drag = DragSession(sketch, "L1.end", (40, 0))
    assert drag.kind == "point"
    for i in range(1, 11):
        assert drag.move_to((40 + 1.5 * i, 0.8 * i))
    assert sketch.point("L1.end") == pytest.approx((55, 8), abs=1e-9)
    assert sketch.point("L2.start") == pytest.approx((55, 8), abs=1e-9)  # still joined
    assert sketch.point("L1.start") == pytest.approx((0, 8), abs=1e-9)  # the bottom side came along (horizontal)
    assert sketch.point("L3.start") == pytest.approx((55, 25), abs=1e-9)  # the right side moved (vertical)
    assert sketch.point("L3.end") == pytest.approx((0, 25), abs=1e-9)
    assert drag.fallbacks == 0 and drag.moved


def test_a_point_slides_along_what_its_constraints_allow():
    sketch = Sketch()
    sketch.add_line((0, 0), (40, 0))
    sketch.add_constraint("fix", ["L1.start"])
    sketch.add_constraint("horizontal", ["L1"])
    solve_sketch(sketch)
    drag = DragSession(sketch, "L1.end", (40, 0))
    assert drag.move_to((30, 10))
    assert sketch.point("L1.end") == pytest.approx((30, 0), abs=1e-9)
    assert drag.fallbacks == 1 and drag.last_status == "ok"


def test_fully_constrained_geometry_does_not_move():
    sketch = Sketch()
    sketch.add_line((0, 0), (40, 0))
    sketch.add_constraint("fix", ["L1"])
    solve_sketch(sketch)
    drag = DragSession(sketch, "L1.end", (40, 0))
    assert drag.move_to((50, 10)) is False
    assert sketch.point("L1.end") == (40, 0) and not drag.moved


def test_circle_edge_changes_the_radius_and_centre_moves_it():
    sketch = Sketch()
    sketch.add_circle((10, 10), 5)
    solve_sketch(sketch)
    edge = DragSession(sketch, "C1", (15, 10))
    assert edge.kind == "radius"
    assert edge.move_to((18, 10))
    assert sketch.entities["C1"].radius == pytest.approx(8) and sketch.entities["C1"].center == pytest.approx((10, 10))
    centre = DragSession(sketch, "C1.center", (10, 10))
    assert centre.move_to((30, -5))
    assert sketch.entities["C1"].center == pytest.approx((30, -5)) and sketch.entities["C1"].radius == pytest.approx(8)
    sketch.add_dimension("diameter", ["C1"], 16.0)
    solve_sketch(sketch)
    held = DragSession(sketch, "C1", (38, -5))
    assert held.move_to((42, -5)) is False  # the radius is dimensioned
    assert sketch.entities["C1"].radius == pytest.approx(8)


def test_a_line_body_translates_and_an_arc_body_moves():
    sketch = rect_sketch()
    drag = DragSession(sketch, "L1", (20, 0))
    assert drag.kind == "translate"
    assert drag.move_to((20, -10))
    assert sketch.point("L1.start") == pytest.approx((0, -10), abs=1e-9) and sketch.point("L1.end") == pytest.approx((40, -10), abs=1e-9)
    assert sketch.point("L3.start") == pytest.approx((40, 25), abs=1e-9)  # the top stayed, the sides stretched
    arcs = Sketch()
    arcs.add_arc((0, 0), 10, 0.0, math.pi / 2)
    solve_sketch(arcs)
    drag = DragSession(arcs, "A1", (7.07, 7.07))
    assert drag.move_to((17.07, 12.07))
    assert arcs.entities["A1"].center == pytest.approx((10, 5), abs=1e-6) and arcs.entities["A1"].radius == pytest.approx(10, abs=1e-6)


def test_editor_drag_is_one_undo_step_and_nothing_when_unmoved():
    from jjcad.plugins.sketch.feature import SketchFeature

    sketch = rect_sketch()
    session = FakeSession()
    feature = SketchFeature("Sketch1", sketch.to_params())
    session.document.features.append(feature)
    from jjcad.core.sketch.editor import SketchEditor

    editor = SketchEditor(session, feature)
    session.active_sketch = editor
    events = []
    editor.subscribe(events.append)
    editor.begin_drag("L1.end", (40, 0))
    assert editor.drag_to((45, 2)) and editor.drag_to((50, 4))
    assert events == ["sketch", "sketch"] and session.pushed == []  # the display followed, nothing committed yet
    report = editor.end_drag()
    assert report is not None and report.ok and editor.drag is None
    assert len(session.pushed) == 1 and session.pushed[0].label == "Drag (Sketch1)"
    assert Sketch.from_params(feature.params).point("L1.end") == pytest.approx((50, 4), abs=1e-9)
    editor.begin_drag("L3.end", (0, 25))
    assert editor.end_drag() is None and len(session.pushed) == 1  # no move, no step
    with pytest.raises(SketchError, match="can be dragged"):
        editor.begin_drag("K1", (0, 0))
    editor.begin_drag("L2", (50, 15))
    editor.cancel_drag()
    assert editor.drag is None and editor.sketch.point("L1.end") == pytest.approx((50, 4), abs=1e-9)


def _chain(n: int) -> Sketch:
    sketch = Sketch()
    previous = None
    for i in range(n):
        line = sketch.add_line((i * 2.0, (i % 2) * 10.0), ((i + 1) * 2.0, ((i + 1) % 2) * 10.0))
        if previous is not None:
            sketch.add_constraint("coincident", [f"{previous.id}.end", f"{line.id}.start"], badge=False)
        previous = line
    sketch.add_constraint("fix", ["L1.start"])
    solve_sketch(sketch, probe=False)
    return sketch


@pytest.mark.timing
@pytest.mark.parametrize("n", [50, 400])
def test_drag_move_cost_on_a_large_sketch(n: int):
    # the same 20 moves made twice, each in a fresh drag on a fresh chain, and each move's faster time kept (decision 168)
    passes = []
    for _attempt in range(2):
        sketch = _chain(n)
        t0 = time.perf_counter()
        drag = DragSession(sketch, f"L{n // 2}.end", sketch.point(f"L{n // 2}.end"))
        build = time.perf_counter() - t0
        times = []
        x0, y0 = drag.start
        for i in range(1, 21):
            t1 = time.perf_counter()
            drag.move_to((x0 + i * 0.5, y0 + i * 0.5))
            times.append(time.perf_counter() - t1)
        assert drag.moved
        passes.append((build, times))
    times = [min(a, b) for a, b in zip(passes[0][1], passes[1][1])]
    build = min(passes[0][0], passes[1][0])
    slowest = max(max(passes[0][1]), max(passes[1][1]))
    line = f"drag {n} lines: build {build * 1000:.2f} ms, move median {statistics.median(times) * 1000:.2f} ms, max {max(times) * 1000:.2f} ms, each move the faster of 2 (the slowest single move {slowest * 1000:.2f} ms)"
    print(line)
    assert statistics.median(times) <= MAX_MOVE_S_400, line
