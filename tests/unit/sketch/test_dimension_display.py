"""Chunk 3 item 6, headless: how a dimension is drawn (``core.sketch.dimension_display``).
The anchor and text position of every type, the pixel layout (dimension
line through the text, extension lines, arrow heads, the angle arc opening
towards the text, the radius leader), the label text (value only, ``fx:``
for an expression, parentheses when driven, the document unit), the text
box pick, and API 1.8 ``register_sketch_dimension``: the six built-in
types are registered by the sketch plugin and an add-on type is found."""

from __future__ import annotations

import math

import pytest

from jjcad.core.sketch import Sketch
from jjcad.core.sketch.dimension_display import (
    BUILTIN_DIMENSION_SPECS,
    DimensionLayout,
    DimensionSpec,
    anchor_for,
    is_expression,
    label_text,
    builtin_spec,
    layout_dimension,
    measured_points,
    offset_for_text,
    pick_dimension,
    text_position,
)
from jjcad.core.sketch.model import Dimension
from jjcad.core.units import Unit

SCALE = 4.0


def project(x: float, y: float) -> tuple[float, float]:
    """Sketch millimetres to pixels: 4 px/mm, y down, origin at (500, 400)."""
    return (500 + x * SCALE, 400 - y * SCALE)


def shapes() -> Sketch:
    s = Sketch()
    s.add_line((0, 0), (40, 0))  # L1 horizontal
    s.add_line((0, 0), (30, 40))  # L2 slanted
    s.add_line((10, 20), (50, 20))  # L3 parallel to L1
    s.add_circle((80, 10), 5)  # C1
    s.add_point((20, 12))  # P1
    s.add_arc((120, 10), 6, 0.0, math.pi)  # A1
    return s


def test_anchors_and_text_positions_per_type():
    s = shapes()
    linear = Dimension("d1", "distance", ["L1.start", "L1.end"], 40.0, text_offset=(0.0, -6.0))
    assert anchor_for("distance")(s, linear) == (20.0, 0.0)
    assert text_position(s, linear) == (20.0, -6.0)
    assert offset_for_text(s, linear, (25.0, 8.0)) == (5.0, 8.0)
    point_line = Dimension("d2", "distance", ["P1", "L1"], 12.0, text_offset=(3.0, 0.0))
    assert measured_points(s, point_line) == ((20.0, 12.0), (20.0, 0.0))  # the point and its foot
    assert anchor_for("distance")(s, point_line) == (20.0, 6.0)
    parallel = Dimension("d3", "distance", ["L3", "L1"], 20.0)
    assert measured_points(s, parallel) == ((0.0, 20.0), (0.0, 0.0))  # the second line's start (L1) and its foot on the first (L3), as ``measure`` reads it
    to_edge = Dimension("d4", "distance", ["P1", "C1"], 0.0)
    a, b = measured_points(s, to_edge)
    assert a == (20.0, 12.0) and math.dist(b, (80, 10)) == pytest.approx(5.0) and b[0] < 80  # the edge point towards the point
    extent = Dimension("d5", "distance_x", ["L2.start", "L2.end"], 30.0)
    assert anchor_for("distance_x")(s, extent) == (15.0, 20.0)
    angle = Dimension("d6", "angle", ["L1", "L2"], 53.13, text_offset=(10.0, 5.0))
    assert anchor_for("angle")(s, angle) == pytest.approx((0.0, 0.0))  # the vertex
    assert text_position(s, angle) == (10.0, 5.0)
    radius = Dimension("d7", "radius", ["C1"], 5.0, text_offset=(8.0, 8.0))
    assert anchor_for("radius")(s, radius) == (80.0, 10.0) and text_position(s, radius) == (88.0, 18.0)
    diameter = Dimension("d8", "diameter", ["A1"], 12.0)
    assert anchor_for("diameter")(s, diameter) == (120.0, 10.0)


def test_linear_layout_runs_through_the_text_with_extension_lines_and_arrows():
    s = shapes()
    d = Dimension("d1", "distance", ["L1.start", "L1.end"], 40.0, text_offset=(0.0, -6.0))
    layout = layout_dimension(s, d, project)
    assert isinstance(layout, DimensionLayout)
    assert layout.text == project(20.0, -6.0)
    (e1, e2) = layout.lines[-1]  # the dimension line, last: through the text, parallel to the measured pair
    assert e1[1] == pytest.approx(layout.text[1]) and e2[1] == pytest.approx(layout.text[1])
    assert e1[0] == pytest.approx(project(0, 0)[0]) and e2[0] == pytest.approx(project(40, 0)[0])
    assert len(layout.lines) == 3  # two extension lines and the dimension line
    for (p, q), measured in zip(layout.lines[:2], (project(0, 0), project(40, 0))):
        assert p[0] == pytest.approx(measured[0]) and q[0] == pytest.approx(measured[0])  # vertical, under each end
        assert abs(p[1] - measured[1]) == pytest.approx(2.0)  # the gap from the geometry
    tips = sorted(tip for tip, _direction in layout.arrows)
    assert tips == sorted([e1, e2])
    heads = {round(dx) for _tip, (dx, _dy) in layout.arrows}
    assert heads == {-1, 1}  # one head points each way along the line
    # the text dragged past an end: the dimension line reaches the text
    d.text_offset = (35.0, -6.0)
    layout = layout_dimension(s, d, project)
    assert layout.lines[-1][1] == project(55.0, -6.0)
    # a vertical extent on the slanted line: a vertical dimension line beside it
    v = Dimension("d2", "distance_y", ["L2.start", "L2.end"], 40.0, text_offset=(-8.0, 0.0))
    layout = layout_dimension(s, v, project)
    (e1, e2) = [line for line in layout.lines if abs(line[0][0] - line[1][0]) < 1e-6 and abs(line[0][1] - line[1][1]) > 100][0]
    assert e1[0] == pytest.approx(project(7.0, 0)[0]) and {round(e1[1]), round(e2[1])} == {round(project(0, 0)[1]), round(project(0, 40)[1])}
    # the tangent mark for a distance to a circle's edge
    edge = Dimension("d3", "distance", ["P1", "C1"], 0.0, text_offset=(0.0, 5.0))
    layout = layout_dimension(s, edge, project)
    assert len(layout.marks) == 1


def test_angle_layout_opens_towards_the_text_and_the_round_layouts_lead_to_the_edge():
    s = shapes()
    angle = Dimension("d1", "angle", ["L1", "L2"], 53.13, text_offset=(10.0, 5.0))
    layout = layout_dimension(s, angle, project)
    assert layout.arc is not None
    centre, radius, a0, a1 = layout.arc
    assert centre == project(0, 0) and radius == pytest.approx(math.hypot(10, 5) * SCALE)
    assert abs(math.degrees(a1 - a0)) == pytest.approx(53.13, abs=0.01)  # the short arc between the rays
    mid = (a0 + a1) / 2
    assert math.cos(mid) > 0 and math.sin(mid) < 0  # the bisector points right and up (y down on screen): towards the text
    assert len(layout.arrows) == 2 and len(layout.lines) == 2
    # the opposite quadrant: the text on the other side gives the supplementary angle's arc
    angle2 = Dimension("d2", "angle", ["L1", "L2"], 126.87, text_offset=(-10.0, 5.0), quadrant=2)
    layout2 = layout_dimension(s, angle2, project)
    _c, _r, b0, b1 = layout2.arc
    assert abs(math.degrees(b1 - b0)) == pytest.approx(126.87, abs=0.01)
    # radius: a leader from the centre to the edge in the text's direction, then on to the text
    radius = Dimension("d3", "radius", ["C1"], 5.0, text_offset=(8.0, 8.0))
    layout = layout_dimension(s, radius, project)
    c, e = layout.lines[0]
    assert c == project(80, 10) and math.dist(e, c) == pytest.approx(5 * SCALE)
    assert layout.lines[1] == (e, layout.text) and len(layout.arrows) == 1
    # diameter: through the centre, arrows at both edges
    diameter = Dimension("d4", "diameter", ["A1"], 12.0, text_offset=(0.0, 10.0))
    layout = layout_dimension(s, diameter, project)
    e2, e1 = layout.lines[0]
    assert math.dist(e1, e2) == pytest.approx(12 * SCALE) and len(layout.arrows) == 2
    # degenerate geometry draws nothing instead of failing
    s.add_line((60, 60), (60, 60))
    zero = Dimension("d5", "distance", ["L4.start", "L4.end"], 0.0)
    assert layout_dimension(s, zero, project) is None


def test_label_text_is_the_value_only_with_fx_and_parentheses():
    d = Dimension("d1", "distance", ["L1.start", "L1.end"], 40.0, expr="40.0")
    assert label_text(d) == "40"
    d.value, d.expr = 25.4, "width / 2"
    assert label_text(d) == "fx: 25.4"
    assert label_text(d, Unit.INCH) == "fx: 1"
    d.expr = "2 in"
    assert label_text(d) == "25.4" and not is_expression("2 in") and not is_expression(" 40 ") and not is_expression('1.5"')
    assert is_expression("d1 * 2") and is_expression("40 + 2") and is_expression("sqrt(2)")
    d.driven = True
    assert label_text(d) == "(25.4)"  # driven wins: an expression is flattened on toggling (reference 10.3)
    angle = Dimension("d2", "angle", ["L1", "L2"], 90.0, expr="90")
    assert label_text(angle) == "90°"
    angle.value = 53.1301
    assert label_text(angle) == "53.13°"
    small = Dimension("d3", "distance", ["L1.start", "L1.end"], 12.345678, expr="12.345678")
    assert label_text(small) == "12.346" and label_text(small, Unit.INCH) == "0.4861"  # 3 decimals in mm, 4 in inches (units.format_length)
    # Dwayne's finding 3: a diameter carries the diameter symbol and a radius an R, as Fusion writes them
    diameter = Dimension("d4", "diameter", ["C1"], 8.0, expr="8")
    assert label_text(diameter) == "Ø8" and label_text(diameter, Unit.INCH) == "Ø0.315"
    radius = Dimension("d5", "radius", ["C1"], 4.0, expr="4")
    assert label_text(radius) == "R4"
    radius.driven = True
    assert label_text(radius) == "(R4)"
    diameter.expr = "width / 4"
    assert label_text(diameter) == "fx: Ø8"


def test_pick_dimension_takes_the_smallest_box_under_the_point():
    boxes = {"d1": (100.0, 100.0, 140.0, 116.0), "d2": (110.0, 104.0, 130.0, 112.0)}
    assert pick_dimension(boxes, (120.0, 108.0)) == "d2"
    assert pick_dimension(boxes, (102.0, 102.0)) == "d1"
    assert pick_dimension(boxes, (200.0, 200.0)) is None


def test_the_built_in_types_are_registered_through_api_1_8_and_an_add_on_type_is_found(sketch_registry):
    types = {spec.type for spec in sketch_registry.sketch_dimensions()}
    assert types == {"distance", "distance_x", "distance_y", "angle", "radius", "diameter", "sweep", "text_height"}  # sweep since chunk 4 item 9, text_height item 12
    assert sketch_registry.sketch_dimension("angle").spec.unit == "deg" and sketch_registry.sketch_dimension("angle").owner == "sketch"
    assert {s.type for s in BUILTIN_DIMENSION_SPECS} == types
    from jjcad.api import API_VERSION, Plugin, PluginContext
    from jjcad.core.registry import RegistryError

    assert API_VERSION == "1.32.0"  # 1.8 added dimension types; 1.32 (Phase 2.5 item E5f's review) is current

    def layout(sketch, dimension, project):
        return DimensionLayout(text=project(0.0, 0.0))

    spec = DimensionSpec("chamfer", "Chamfer", "mm", layout, lambda sketch, dimension: (0.0, 0.0))
    ctx = PluginContext(sketch_registry, "addon")
    ctx.register_sketch_dimension("chamfer", spec)
    assert sketch_registry.has_sketch_dimension("chamfer") and sketch_registry.sketch_dimension("chamfer").spec.label == "Chamfer"
    with pytest.raises((RegistryError, ValueError)):
        PluginContext(sketch_registry, "other").register_sketch_dimension("chamfer", spec)  # another owner cannot take the type
    sketch_registry.unregister_owner("addon")
    assert not sketch_registry.has_sketch_dimension("chamfer")
    assert Plugin is not None


def whole_pixels(x: float, y: float) -> tuple[int, int]:
    """Under a pixel a millimetre and in whole pixels, as ``V3d_View.Convert`` gives them."""
    return (round(500 + x * 0.3), round(400 - y * 0.3))


def test_a_linear_dimension_is_drawn_and_true_below_a_pixel_a_millimetre():
    """Found reading p2c6b's step 12: one millimetre projected to one pixel, so the dimension had no direction and was not
    drawn at all, on a 430 mm line at 0.45 px a millimetre (hittest.pixels_per_mm's fault, X21)."""
    s = shapes()
    for ref, end in (("L1", (40, 0)), ("L2", (30, 40))):
        d = Dimension("d1", "distance", [f"{ref}.start", f"{ref}.end"], math.hypot(*end), text_offset=(-120.0, 200.0))
        layout = layout_dimension(s, d, whole_pixels)
        assert layout is not None
        drawn = [p for p in layout.lines if p[0] != p[1]]
        (ax, ay), (bx, by) = drawn[-1]  # the dimension line
        assert math.degrees(math.atan2(-(by - ay), bx - ax)) % 180 == pytest.approx(math.degrees(math.atan2(end[1], end[0])), abs=1.0)


def test_an_angle_and_a_sweep_keep_their_rays_below_a_pixel_a_millimetre():
    s = shapes()
    layout = layout_dimension(s, Dimension("d1", "angle", ["L1", "L2"], 53.13, text_offset=(300.0, 150.0)), whole_pixels)
    assert layout is not None and layout.arc is not None
    assert abs(math.degrees(layout.arc[3] - layout.arc[2])) == pytest.approx(53.13, abs=1.0)
    arc = s.add_arc((0, 0), 300, 0.0, math.radians(100))
    dimension = s.add_dimension("sweep", [arc.id], 100.0)
    dimension.text_offset = (150.0, 150.0)
    layout = layout_dimension(s, dimension, whole_pixels, builtin_spec("sweep"))
    assert layout is not None and layout.arc is not None
    assert abs(math.degrees(layout.arc[3] - layout.arc[2])) == pytest.approx(100.0, abs=1.0)

