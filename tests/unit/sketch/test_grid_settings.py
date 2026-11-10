"""Grid Settings' arithmetic (chunk 6b item N20, backlog P14; reference 2.2; Confirm row U101), headless: Fixed's major and
minor lines and its snap step, Adaptive's step as before, the preferences' defaults and ranges, and the grid's scale read
along the plane's foreshortened axis in an orbited view (S189 note 2)."""

from __future__ import annotations

import math

import pytest

from jjcad.core.preferences import Preferences
from jjcad.core.sketch import grid
from jjcad.core.sketch.hittest import grid_pixels_per_mm, pixels_per_mm


def test_fixed_draws_major_and_minor_lines_and_snaps_to_the_minor_whatever_the_zoom():
    assert grid.grid_lines(grid.FIXED, 20.0, 4, 3.0) == (20.0, 5.0)
    assert grid.grid_lines(grid.FIXED, 20.0, 4, 0.5) == (20.0, 0.0)  # minor lines 2.5 px apart: left out, the major kept
    assert grid.grid_lines(grid.FIXED, 20.0, 1, 3.0) == (20.0, 0.0)  # one subdivision: no minor lines
    assert grid.snap_step(grid.FIXED, 20.0, 4, 0.5) == 5.0  # the snap takes the minor step at any zoom
    for ppm in (0.01, 0.3, 3.0, 40.0):  # Adaptive as before N20
        assert grid.grid_lines(grid.ADAPTIVE, 20.0, 4, ppm) == (grid.adaptive_step(ppm), 0.0)
        assert grid.snap_step(grid.ADAPTIVE, 20.0, 4, ppm) == grid.adaptive_step(ppm)
    assert grid.adaptive_step(3.0) == 10.0 and grid.adaptive_step(0.0) == grid.GRID_SPACING


def test_grid_settings_default_to_adaptive_and_are_kept_in_range():
    prefs = Preferences()
    assert grid.settings(prefs) == (grid.ADAPTIVE, 10.0, 5)
    prefs.values.update(grid_mode="fixed", grid_major_mm=0.0, grid_subdivisions=500)
    assert grid.settings(prefs) == (grid.FIXED, grid.MAJOR_RANGE_MM[0], grid.SUBDIVISIONS_RANGE[1])
    prefs.values.update(grid_mode="sideways")
    assert grid.settings(prefs)[0] == grid.ADAPTIVE


def test_the_grid_scale_is_read_along_the_foreshortened_axis_of_an_orbited_view():
    """S189 note 2: read along x only, a view that foreshortens the plane's y axis drew the lines across it bunched."""

    def orbited(x: float, y: float) -> tuple[float, float]:  # 3 px a millimetre across, 1.5 up the screen
        return (round(500 + 3.0 * x), round(400 - 1.5 * y))

    def square_on(x: float, y: float) -> tuple[float, float]:  # whole pixels: the two reads differ by rounding alone
        return (round(500 + 2.9937 * x), round(400 - 2.9937 * y))

    def turned_and_orbited(x: float, y: float) -> tuple[float, float]:  # turned 45 degrees in its plane, then 3 px across and 0.75 up
        return (500 + 3.0 * (x - y) / math.sqrt(2), 400 - 0.75 * (x + y) / math.sqrt(2))

    assert pixels_per_mm(orbited) == pytest.approx(3.0) and grid_pixels_per_mm(orbited) == pytest.approx(1.5)
    assert grid_pixels_per_mm(square_on) == pixels_per_mm(square_on)
    # both axes read 2.19 px a millimetre there, but neighbouring lines stand 1.03 px apart: the lines' gap is the scale
    assert pixels_per_mm(turned_and_orbited) == pytest.approx(2.1866, abs=1e-3)
    assert grid_pixels_per_mm(turned_and_orbited) == pytest.approx(2.25 / 2.1866, abs=1e-3)

def test_a_major_spacing_that_is_not_a_number_takes_the_default():
    """N20's review: a hand-edited preferences file's nan passed the range's min and max and reached the grid's line count."""
    prefs = Preferences()
    prefs.values.update(grid_mode="fixed", grid_major_mm=float("nan"))
    assert grid.settings(prefs) == (grid.FIXED, 10.0, 5)


def test_minor_lines_are_built_only_round_what_the_view_shows():
    """N20's review, major 1: over the major lines' whole extent, 60 each side, 100 subdivisions made 24 000 edges."""
    visible = (-10.0, -5.0, 30.0, 15.0)  # 40 x 20 mm of the plane on screen
    window = grid.minor_window(visible, 0.1, 600.0)
    assert window == pytest.approx((-30.0, -15.0, 50.0, 25.0))  # half the view's width and height more on each side
    assert grid.window_covers(window, visible, 600.0) and grid.window_covers(window, (20.0, 0.0, 50.0, 25.0), 600.0)
    assert not grid.window_covers(window, (20.0, 0.0, 60.0, 20.0), 600.0)  # panned past the window: its lines are built again
    assert not grid.window_covers(None, visible, 600.0)
    at_the_edge = (580.0, -5.0, 640.0, 15.0)  # the view past the last major line: the window ends where they do
    assert grid.minor_window(at_the_edge, 0.1, 600.0) == pytest.approx((550.0, -15.0, 600.0, 25.0))
    assert grid.window_covers((550.0, -15.0, 600.0, 25.0), at_the_edge, 600.0)
    assert grid.minor_window((-400.0, -5.0, 400.0, 15.0), 0.1, 600.0) is None  # 12 000 lines across: none drawn
    off_the_grid = (700.0, 0.0, 800.0, 10.0)
    assert grid.minor_window(off_the_grid, 0.1, 600.0) is None and grid.window_covers(window, off_the_grid, 600.0)
