"""Chunk 2: the sketch selection model and the pixel-space pick and box
(headless): points before curves, enclosing and crossing boxes, Ctrl and
Shift semantics, the status text, deletion of entities and badges."""

from __future__ import annotations

import math

import pytest

from jjcad.core.sketch import Sketch
from jjcad.core.sketch.display import point_groups, style_groups
from jjcad.core.sketch.editor import SketchEditor
from jjcad.core.sketch.hittest import box_select, pick, segment_crosses_rect
from jjcad.core.sketch.model import SketchError
from jjcad.core.sketch.solve import solve_sketch
from tests.unit.sketch.conftest import rectangle

SCALE = 4.0


def project(x: float, y: float) -> tuple[float, float]:
    """Sketch millimetres to screen pixels: 4 px/mm, y down, origin at (500, 400)."""
    return (500 + x * SCALE, 400 - y * SCALE)


def zigzag() -> Sketch:
    sketch = Sketch()
    pts = [(-50, -10), (-30, 8), (-10, -12), (10, 6)]
    previous = None
    for a, b in zip(pts, pts[1:]):
        line = sketch.add_line(a, b)
        if previous is not None:
            sketch.add_constraint("coincident", [f"{previous.id}.end", f"{line.id}.start"], badge=False)
        previous = line
    sketch.add_circle((40, 0), 6)
    return sketch


def test_pick_takes_a_point_before_the_curve_it_belongs_to():
    sketch = zigzag()
    assert pick(sketch, project(-50, -10), project) == "L1.start"
    assert pick(sketch, (project(-50, -10)[0] + 4, project(-50, -10)[1]), project) == "L1.start"  # within 6 px
    mid = ((-50 - 30) / 2, (-10 + 8) / 2)
    assert pick(sketch, project(*mid), project) == "L1"
    assert pick(sketch, project(40, 0), project) == "C1.center"
    assert pick(sketch, project(46, 0), project) == "C1"
    assert pick(sketch, project(80, 80), project) is None
    # a joint belongs to two lines: the first point reference found within the tolerance wins, and it is a point
    assert pick(sketch, project(-30, 8), project) in ("L1.end", "L2.start")


def test_segment_crosses_rect_handles_both_ends_outside():
    rect = (0, 0, 100, 100)
    assert segment_crosses_rect((-50, 50), (150, 50), rect)  # straight through
    assert segment_crosses_rect((50, 50), (300, 300), rect)  # one end inside
    assert not segment_crosses_rect((-50, -10), (150, -10), rect)  # passes above
    assert not segment_crosses_rect((200, 0), (200, 100), rect)  # beside
    assert segment_crosses_rect((0, -10), (0, 110), rect)  # along an edge


def test_box_select_enclosing_and_crossing_follow_phase_1():
    sketch = zigzag()
    # a box around the left half: encloses L1 only, touches L1 and L2
    x0, y0 = project(-55, 12)
    x1, y1 = project(-20, -15)
    assert box_select(sketch, (x0, y0, x1, y1), project, crossing=False) == ["L1"]
    assert box_select(sketch, (x1, y1, x0, y0), project, crossing=True) == ["L1", "L2"]
    # a thin box across the middle of L3 touches it with both ends outside
    a, b = project(-2, 20), project(2, -20)
    assert box_select(sketch, (*a, *b), project, crossing=True) == ["L3"]
    assert box_select(sketch, (*a, *b), project, crossing=False) == []
    # a box around the circle encloses it; a box over its left half crosses it
    assert box_select(sketch, (*project(32, 8), *project(48, -8)), project, crossing=False) == ["C1"]
    assert box_select(sketch, (*project(32, 8), *project(38, -8)), project, crossing=True) == ["C1"]
    assert box_select(sketch, (*project(32, 8), *project(38, -8)), project, crossing=False) == []


class FakeSession:
    def __init__(self):
        self.pushed = []
        self.events = []
        from jjcad.core.document import Document

        self.document = Document()
        self.active_sketch = None

    def subscribe(self, cb):
        pass

    def unsubscribe(self, cb):
        pass

    def push(self, command):
        command.do()
        self.pushed.append(command)

    def notify(self, event):
        self.events.append(event)


def make_editor():
    from jjcad.plugins.sketch.feature import SketchFeature

    sketch = zigzag()
    sketch.add_constraint("horizontal", ["L1"])
    session = FakeSession()
    feature = SketchFeature("Sketch1", sketch.to_params())
    session.document.features.append(feature)
    editor = SketchEditor(session, feature)
    session.active_sketch = editor
    return editor, session


def test_selection_accepts_entities_points_and_constraints_and_rejects_the_rest():
    editor, _session = make_editor()
    events = []
    editor.subscribe(events.append)
    editor.set_selection(["L1", "L2.end", "K2", "C1.center", "L9", "L1.middle", "L1"])
    assert editor.selection == ["L1", "L2.end", "K2", "C1.center"]
    assert events == ["selection"]
    assert editor.describe_selection() == "1 line, 2 points, 1 constraint selected"
    editor.toggle_selected("L1")
    editor.toggle_selected("C1")
    assert editor.selection == ["L2.end", "K2", "C1.center", "C1"]
    editor.add_selected(["L3", "C1"])
    assert editor.selection == ["L2.end", "K2", "C1.center", "C1", "L3"]
    editor.toggle_each(["L3", "L1"])
    assert editor.selection == ["L2.end", "K2", "C1.center", "C1", "L1"]
    editor.set_selection([])
    assert editor.describe_selection() == ""
    assert editor.escape() is False  # nothing to clear, no tool: Esc does nothing and never leaves


def test_hover_is_an_event_of_its_own_and_only_for_real_items():
    editor, _session = make_editor()
    events = []
    editor.subscribe(events.append)
    editor.set_hover("L2")
    editor.set_hover("L2")
    editor.set_hover("bogus")
    assert events == ["hover", "hover"] and editor.hover is None
    editor.set_hover("L3.end")
    assert editor.hover == "L3.end"
    editor.set_selection(["L1", "L3.end"])
    groups = style_groups(editor.sketch, editor.report, editor.selection, editor.hover)
    assert groups["selected"] == ["L1"] and "hover" not in groups  # a hovered point colours no curve
    assert point_groups(editor.sketch, editor.selection, editor.hover) == {"selected": ["L3.end"]}
    editor.set_hover("L2")
    assert style_groups(editor.sketch, editor.report, editor.selection, editor.hover)["hover"] == ["L2"]
    assert point_groups(editor.sketch, [], "C1.center") == {"hover": ["C1.center"]}


def test_delete_removes_entities_and_badges_but_never_a_bare_point():
    editor, session = make_editor()
    editor.set_selection(["L3.end"])
    with pytest.raises(SketchError, match="cannot be deleted on its own"):
        editor.delete_selection()
    editor.set_selection([])
    with pytest.raises(SketchError, match="Select a sketch line"):
        editor.delete_selection()
    editor.set_selection(["K3", "C1"])  # K3: the horizontal on L1
    removed = editor.delete_selection()
    assert "K3" in removed and "C1" in removed
    assert "K3" not in editor.sketch.constraints and "C1" not in editor.sketch.entities
    assert editor.selection == [] and editor.hover is None
    assert len(session.pushed) == 1 and session.pushed[0].label == "Delete (Sketch1)"
    assert editor.report.ok and editor.report.dof == 8


def test_leave_clears_the_selection_and_hover():
    editor, _session = make_editor()
    editor.set_selection(["L1"])
    editor.set_hover("L2")
    events = []
    editor.subscribe(events.append)
    editor.leave()
    assert editor.selection == [] and editor.hover is None and events == ["selection", "leave"]


def test_selection_survives_a_history_event_only_for_items_that_still_exist():
    editor, session = make_editor()
    editor.set_selection(["L1", "L2.end", "K3"])
    editor.sketch.remove_entity("L1")
    editor.feature.params = editor.sketch.to_params()
    editor._on_session_event("history")
    assert editor.selection == ["L2.end"]  # K3 (horizontal on L1) went with L1
