"""The sketch grid's spacing and its snap step (reference 2.2; chunk 6b item N20, backlog P14; no Qt).

Grid Settings (Autodesk's "How to edit your grid spacing in Fusion": the navigation toolbar's Grids and Snaps menu, Grid
Settings, "Change from Adaptive or Fixed"; for Fixed, "set major grid spacing length, and the amount of subdivisions that
are needed"): **Adaptive**, the default, picks the spacing from the zoom, the smallest step of a 1-2-5 series at least
``GRID_MIN_PIXELS`` apart on screen (chunk 2; X21 ran the series on past 1000 mm); **Fixed** draws major lines a set length
apart and minor lines that length over the subdivisions between them, whatever the zoom. Snap to grid takes the minor
step in Fixed (a forum answer: 5 mm major lines and 20 subdivisions snap every 0.25 mm), the adaptive step otherwise.
What no Autodesk page says is built to the least mechanism (Confirm row U101): the settings are an app-wide preference;
the defaults 10 mm and 5 subdivisions; the minor lines are left out where they would stand under ``MINOR_MIN_PIXELS``
apart, which would grey the canvas over (the snap still takes their step).
"""

from __future__ import annotations

from typing import Any

GRID_STEPS = (0.1, 0.2, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 50.0, 100.0, 200.0, 500.0, 1000.0)  # mm
GRID_MIN_PIXELS = 24.0  # the adaptive grid picks the smallest step at least this far apart on screen
GRID_SPACING = 10.0  # the step when the scale cannot be read
MINOR_MIN_PIXELS = 4.0  # a Fixed grid's minor lines are drawn only this far apart or more
ADAPTIVE, FIXED = "adaptive", "fixed"
MAJOR_RANGE_MM = (0.01, 100000.0)
SUBDIVISIONS_RANGE = (1, 100)


def adaptive_step(ppm: float) -> float:
    """The smallest step of GRID_STEPS, and of its 1-2-5 series on past them, at least GRID_MIN_PIXELS apart at ``ppm``
    screen pixels a millimetre (X21: the series stopped at 1000 mm, so far enough out the lines bunched again)."""
    if ppm <= 0:
        return GRID_SPACING
    for step in GRID_STEPS:
        if step * ppm >= GRID_MIN_PIXELS:
            return step
    step, k = GRID_STEPS[-1], 0
    while step * ppm < GRID_MIN_PIXELS:
        step *= (2.0, 2.5, 2.0)[k % 3]  # 2000, 5000, 10000, ...
        k += 1
    return step


def settings(preferences: Any) -> tuple[str, float, int]:
    """Grid Settings as the preferences hold them: (mode, the major spacing in mm, the subdivisions), each kept in range."""
    mode = preferences.get("grid_mode")
    major = float(preferences.get("grid_major_mm"))
    subdivisions = int(preferences.get("grid_subdivisions"))
    if mode not in (ADAPTIVE, FIXED):
        mode = ADAPTIVE
    major = min(max(major, MAJOR_RANGE_MM[0]), MAJOR_RANGE_MM[1])
    subdivisions = min(max(subdivisions, SUBDIVISIONS_RANGE[0]), SUBDIVISIONS_RANGE[1])
    return mode, major, subdivisions


def grid_lines(mode: str, major_mm: float, subdivisions: int, ppm: float) -> tuple[float, float]:
    """(the major lines' spacing, the minor lines' spacing or 0 for none) in mm at ``ppm`` pixels a millimetre."""
    if mode != FIXED:
        return adaptive_step(ppm), 0.0
    minor = major_mm / subdivisions if subdivisions > 1 else 0.0
    if minor and minor * ppm < MINOR_MIN_PIXELS:
        minor = 0.0
    return major_mm, minor


def snap_step(mode: str, major_mm: float, subdivisions: int, ppm: float) -> float:
    """The step Snap to grid rounds a pick to: a Fixed grid's minor spacing, else the adaptive step."""
    if mode != FIXED:
        return adaptive_step(ppm)
    return major_mm / max(subdivisions, 1)
