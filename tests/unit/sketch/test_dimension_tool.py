"""Chunk 3 item 7, headless: the Dimension tool's rules (reference 10.1).
The cursor zone for one line (aligned off the line, the horizontal or
vertical extent along an axis, a tiny aligned zone for a nearly axis-aligned
line), the type chosen from the picks (angle, parallel distance, point to
line, circle diameter and arc radius, centre by default and tangent on
request), the overrides and their reset after placing, and a diametral
dimension to a centreline reading double."""

from __future__ import annotations

import math

import pytest

from jjcad.core.sketch import Sketch
from jjcad.core.sketch.dimensions import measure, solver_value
from jjcad.core.sketch.editor import SketchEditor
from jjcad.core.sketch.model import Dimension
from jjcad.core.sketch.solve import solve_sketch
from jjcad.plugins.sketch.dimension_tool import PROMPT_FIRST, PROMPT_SECOND, DimensionTool, aligned_zone, linear_type_for
from tests.unit.sketch.test_selection import FakeSession


def make(sketch: Sketch, registry=None):
    """A sketch editor on ``sketch`` with no view. With ``registry`` (the sketch plugin loaded) the session is a real
    one and the sketch is opened by ``sketch.edit``, so a create tool's entity goes through its command's operation
    (item E5b); otherwise a stand-in session for the tools that edit the working copy themselves."""
    from jjcad.plugins.sketch.feature import SketchFeature

    solve_sketch(sketch)
    if registry is not None:
        from jjcad.core.session import Session

        real = Session(registry)
        real.document.add_feature(SketchFeature("Sketch1", sketch.to_params()))
        real.document.regenerate()
        assert real.execute("sketch.edit", {"sketch": "Sketch1"}).ok
        return real.active_sketch, real
    session = FakeSession()
    feature = SketchFeature("Sketch1", sketch.to_params())
    session.document.features.append(feature)
    editor = SketchEditor(session, feature)
    session.active_sketch = editor
    session.mode = "sketch"
    session.view = None  # headless: the tool projects sketch coordinates as pixels one to one
    return editor, session


def test_cursor_zones_for_one_line():
    a, b = (0.0, 0.0), (40.0, 30.0)  # 36.9 degrees: the aligned zone is 35 degrees either side of the perpendicular
    assert linear_type_for(a, b, (20 - 15 * 0.6, 15 + 15 * 0.8)) == "distance"  # straight off the line
    assert linear_type_for(a, b, (20, 60)) == "distance_x"  # straight above: 36.9 degrees off the perpendicular, past the zone
    assert linear_type_for(a, b, (70, 15)) == "distance_y"  # off to the right
    assert aligned_zone(36.87) == pytest.approx(35.0) and aligned_zone(2.0) == 6.0 and aligned_zone(45.0) == 35.0
    # a nearly horizontal line: only the cursor almost exactly above the midpoint gives the aligned length
    a, b = (0.0, 0.0), (40.0, 1.0)
    assert linear_type_for(a, b, (20.5, 30)) == "distance"
    assert linear_type_for(a, b, (26, 30)) == "distance_x"  # 11 degrees off the perpendicular: the extent
    assert linear_type_for(a, b, (60, 2)) == "distance_y"
    # an exactly horizontal line (Dwayne's finding 2): its vertical extent is zero, so it is never offered;
    # above is the aligned length or the horizontal extent (the same measure), beside it the horizontal extent too
    a, b = (0.0, 0.0), (40.0, 0.0)
    assert linear_type_for(a, b, (20, 30)) == "distance"  # exactly perpendicular: aligned (the same measure)
    assert linear_type_for(a, b, (26, 30)) == "distance_x"
    assert linear_type_for(a, b, (60, 3)) == "distance_x"
    assert linear_type_for(a, b, (60, 0)) == "distance_x"
    # a vertical line: never its horizontal extent
    a, b = (0.0, 0.0), (0.0, 40.0)
    assert linear_type_for(a, b, (30, 20)) == "distance"
    assert linear_type_for(a, b, (30, 26)) == "distance_y"
    assert linear_type_for(a, b, (3, 60)) == "distance_y"
    # within the axis tolerance (0.05 degrees) the same rule; a line 1.4 degrees off keeps both extents
    a, b = (0.0, 0.0), (40.0, 0.0001)
    assert linear_type_for(a, b, (60, 3)) == "distance_x"


def test_types_from_the_picks_and_the_overrides(sketch_registry):
    sketch = Sketch()
    sketch.add_line((0, 0), (40, 0))  # L1
    sketch.add_line((0, 0), (30, 40))  # L2
    sketch.add_line((0, 20), (40, 20))  # L3 parallel to L1
    sketch.add_circle((80, 10), 5)  # C1
    sketch.add_arc((120, 10), 6, 0.0, math.pi)  # A1
    sketch.add_point((20, 12))  # P1
    sketch.add_line((0, -30), (40, -30), linetype="centerline")  # L4
    sketch.add_constraint("fix", ["L4"])  # held, so a typed diameter moves the point
    editor, session = make(sketch, sketch_registry)  # a real session: the placement goes through sketch.dimension (item E5c)
    tool = DimensionTool(session, editor)
    assert tool.picks == [] and not tool.placing and tool.candidate is None
    tool.picks = ["L1"]
    assert tool._resolve((20.0, 10.0)) == ("distance", ["L1.start", "L1.end"], 0)
    assert tool._resolve((26.0, 30.0)) == ("distance_x", ["L1.start", "L1.end"], 0)
    tool.set_lock("distance_y")
    assert tool._resolve((26.0, 30.0))[0] == "distance_y"
    tool.set_lock(None)
    tool.picks = ["L1", "L2"]
    kind, refs, quadrant = tool._resolve((10.0, 4.0))
    assert (kind, refs) == ("angle", ["L1", "L2"])
    kind2, _refs, quadrant2 = tool._resolve((-10.0, 4.0))
    assert kind2 == "angle" and quadrant2 != quadrant  # the text on the other side of L2: another quadrant
    tool.picks = ["L1", "L3"]
    assert tool._resolve((20.0, 10.0)) == ("distance", ["L1", "L3"], 0)  # parallel lines
    tool.picks = ["P1", "L1"]
    assert tool._resolve((30.0, 6.0)) == ("distance", ["P1", "L1"], 0)
    tool.picks = ["L1", "P1"]
    assert tool._resolve((30.0, 6.0)) == ("distance", ["P1", "L1"], 0)  # the point first whichever was picked first
    tool.picks = ["C1"]
    assert tool._resolve((90.0, 20.0))[0] == "diameter" and tool.offers_radius_diameter()
    tool.set_radius(True)
    assert tool._resolve((90.0, 20.0))[0] == "radius"
    tool.picks = ["A1"]
    tool.set_radius(None)
    assert tool._resolve((130.0, 20.0))[0] == "radius"
    tool.picks = ["L1", "C1"]
    assert tool._resolve((60.0, 5.0)) == ("distance", ["C1.center", "L1"], 0) and tool.offers_center_tangent()
    tool.set_tangent(True)
    assert tool._resolve((60.0, 5.0)) == ("distance", ["L1", "C1"], 0)
    tool.set_tangent(False)
    tool.picks = ["P1", "C1"]
    assert tool._resolve((50.0, 11.0))[1] == ["P1", "C1.center"]  # two points: the zones apply
    tool.picks = ["C1", "A1"]
    assert tool._resolve((100.0, 10.0))[1] == ["C1.center", "A1.center"]
    tool.set_tangent(True)
    assert tool._resolve((100.0, 10.0)) == ("distance", ["C1", "A1"], 0)
    tool.set_tangent(False)
    # a point alone cannot be dimensioned; a second pick is needed
    tool.picks = ["P1"]
    assert tool._resolve((20.0, 12.0)) is None and not tool.placing
    # Diameter mode to a centreline: offered for a point or line with a centerline, the value doubles
    tool.picks = ["P1", "L4"]
    assert tool.offers_diametral() and not tool.offers_lock()
    tool.cursor = (30.0, -10.0)
    tool.set_diametral(True)
    assert tool.candidate is not None and tool.candidate.diametral and tool.candidate.value == pytest.approx(84.0)  # 2 x 42
    tool._place()
    d1 = editor.sketch.dimensions["d1"]
    assert d1.diametral and d1.value == pytest.approx(84.0) and d1.refs == ["P1", "L4"]
    assert measure(editor.sketch, d1) == pytest.approx(84.0) and solver_value(d1) == pytest.approx(42.0)
    assert Dimension.from_dict(d1.to_dict()).diametral is True and "diametral" not in Dimension("x", "distance", ["P1", "L4"], 1.0).to_dict()
    assert tool.picks == [] and tool.diametral is False and tool.lock is None and tool.driven is False  # every override resets after placing
    assert editor.set_dimension_expression("d1", "100")  # the typed figure is the diameter
    assert editor.sketch.point("P1") == pytest.approx((20.0, 20.0), abs=1e-6)  # 50 from the centreline at y -30


def test_a_dimension_chosen_driven_is_created_driven_without_the_warning():
    sketch = Sketch()
    sketch.add_line((0, 0), (40, 0))
    editor, session = make(sketch)
    dimension = editor.add_dimension("distance", ["L1.start", "L1.end"], driven=True)
    assert dimension.driven is True and editor.message == "" and editor.report.dof == 4
    second = editor.add_dimension("distance", ["L1.start", "L1.end"])
    assert second.driven is False and editor.report.dof == 3  # the driven one took nothing, so the driving one is free to


def test_a_placed_dimension_says_the_first_prompt_but_never_over_the_editors_warning(sketch_registry):
    """F6 (decision 207): the tool says its first prompt once a dimension is placed; a dimension made driven with no dialog to
    ask has the editor's warning to say, and that stays (S28)."""
    sketch = Sketch()
    sketch.add_line((0, 0), (40, 0))
    editor, session = make(sketch, sketch_registry)  # a real session: the placement goes through sketch.dimension (item E5c)
    tool = DimensionTool(session, editor)
    for expected in (PROMPT_FIRST, None):
        tool.picks = ["L1"]
        tool.cursor = (20.0, 10.0)
        editor.tool_words = PROMPT_SECOND  # as the pick left it
        tool._place()
        assert tool.picks == []
        if expected is not None:
            assert editor.message == expected and editor.tool_words == expected
    assert editor.message == SketchEditor.DRIVEN_MESSAGE.format(id="d2", by="d1 (40 mm)"), editor.message  # item E9 names what sets it
    assert editor.tool_words == PROMPT_SECOND  # what the editor said is not the tool's

