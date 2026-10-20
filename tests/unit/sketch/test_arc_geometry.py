"""Chunk 4 item 9 (headless): the 3-Point Arc through its bulge point on
either side, stored counter-clockwise; the Center Point Arc's sweep
following the cursor's travel past 180 degrees and stopping short of a
full turn (U15); the ``sweep`` dimension's drawing going round the side the
arc sweeps, also past 180 degrees."""

from __future__ import annotations

import math

import pytest

from jjcad.core.sketch import Sketch
from jjcad.core.sketch.dimension_display import builtin_spec, layout_dimension
from jjcad.plugins.sketch.arc_tools import FULL_TURN_MARGIN, CenterPointArcTool, arc_through


def test_three_point_arc_goes_through_its_bulge_on_either_side_and_is_stored_counter_clockwise():
    above = arc_through((-10, 0), (0, 4), (10, 0))
    below = arc_through((-10, 0), (0, -4), (10, 0))
    for (centre, r, a0, a1, _first), mid in ((above, (0, 4)), (below, (0, -4))):
        assert 0 < a1 - a0 < 2 * math.pi
        assert math.dist(centre, mid) == pytest.approx(r)
        middle = (centre[0] + r * math.cos((a0 + a1) / 2), centre[1] + r * math.sin((a0 + a1) / 2))
        assert middle == pytest.approx(mid)
    assert above[4] is False and below[4] is True  # over the top runs clockwise from the first click: its ends are swapped
    assert arc_through((0, 0), (1, 0), (2, 0)) is None


class _Probe(CenterPointArcTool):
    def __init__(self):  # the sweep logic alone, without a session
        self.center, self.first, self.sweep, self._last_angle = (0.0, 0.0), (10.0, 0.0), 0.0, 0.0
        self.boxes = None


def test_center_point_arc_sweep_follows_the_travel_past_180_and_stops_short_of_a_full_turn():
    tool = _Probe()
    for deg in range(10, 271, 10):
        tool.follow((10 * math.cos(math.radians(deg)), 10 * math.sin(math.radians(deg))))
    assert math.degrees(tool.sweep) == pytest.approx(270)
    for deg in range(280, 400, 10):
        tool.follow((10 * math.cos(math.radians(deg)), 10 * math.sin(math.radians(deg))))
    assert tool.sweep == pytest.approx(2 * math.pi - FULL_TURN_MARGIN)
    back = _Probe()
    for deg in range(-10, -100, -10):
        back.follow((10 * math.cos(math.radians(deg)), 10 * math.sin(math.radians(deg))))
    assert math.degrees(back.sweep) == pytest.approx(-90)


@pytest.mark.parametrize("sweep_deg", [90, 270])
def test_the_sweep_dimension_is_drawn_round_the_side_the_arc_sweeps(sweep_deg):
    sketch = Sketch()
    arc = sketch.add_arc((0, 0), 10, 0.0, math.radians(sweep_deg))
    dimension = sketch.add_dimension("sweep", [arc.id], float(sweep_deg))
    dimension.text_offset = (4.0 * math.cos(math.radians(sweep_deg / 2)), 4.0 * math.sin(math.radians(sweep_deg / 2)))
    layout = layout_dimension(sketch, dimension, lambda x, y: (10 * x, -10 * y), builtin_spec("sweep"))
    assert layout is not None and layout.arc is not None
    _c, radius, a1, a2 = layout.arc
    assert radius == pytest.approx(40) and abs(math.degrees(a2 - a1)) == pytest.approx(sweep_deg)  # y down on screen: the sign flips
    assert len(layout.lines) == 2 and len(layout.arrows) == 2
