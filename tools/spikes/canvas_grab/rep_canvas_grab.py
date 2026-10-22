"""Throwaway (session 4c diagnosis, not committed): the three canvas-grab tests, repeated."""

import pytest

from tests.ui.sketch import test_sketch_chunk3_dimension_tool as dim
from tests.ui.sketch import test_sketch_chunk4_arcs as arcs

TESTS = {
    "zone": dim.test_one_line_by_cursor_zone_with_the_preview_and_the_tool_repeats_until_escape_or_enter,
    "sweep": arcs.test_center_point_arc_sweep_follows_the_cursor_both_ways,
    "table": arcs.test_the_parameters_table_takes_a_sweep_as_an_angle,
}


@pytest.mark.parametrize("i", range(int(__import__("os").environ.get("REP", "12"))))
@pytest.mark.parametrize("name", list(TESTS))
def test_rep(window, canvas, session, qtbot, name, i):
    TESTS[name](window, canvas, session, qtbot)
