"""Picking, selection and box selection at 100, 125 and 150 percent display scale.

``QT_SCALE_FACTOR`` must be set before Qt starts, so each scale runs the
real host window in a subprocess (``_pick_at_scale.py``) and reports the
picked element IDs as JSON. This exercises Qt's own scaling, the physical
size of the native window and the widget's ratio conversion.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests.conftest import platform_noise

SCRIPT = Path(__file__).with_name("_pick_at_scale.py")
EXPECTED = {
    "top-centre": "F:Box1:top",
    "top-corner": None,
    "front-centre": "F:Box1:left",
    "iso-top": "F:Box1:top",
    "iso-front": "F:Box1:front",
    "iso-left": "F:Box1:left",
}
EXPECTED_SELECTED = {
    "face": ["F:Box1:top"],
    "face+edge": ["E:Box1:front|Box1:top", "F:Box1:top"],
    "cleared": [],
}


@pytest.mark.parametrize("scale", ["1", "1.25", "1.5"], ids=["100pct", "125pct", "150pct"])
def test_picking_at_display_scale(scale):
    env = dict(os.environ, QT_SCALE_FACTOR=scale)
    env.pop("QT_ENABLE_HIGHDPI_SCALING", None)
    proc = subprocess.run(
        [sys.executable, str(SCRIPT)], env=env, capture_output=True, text=True, timeout=180, cwd=SCRIPT.parents[2],
    )
    assert proc.returncode == 0, proc.stderr
    result = json.loads(proc.stdout.strip().splitlines()[-1])
    if "skip" in result:
        pytest.skip(f"No OpenGL view in the subprocess: {result['skip']}")
    noise = tuple(platform_noise())
    warnings = [w for w in result["warnings"] if not w.startswith(noise)]
    assert warnings == [], warnings
    assert result["ratio"] == pytest.approx(float(scale))
    # the native window is the logical size times the scale, to within a pixel of rounding
    for physical, logical in zip(result["canvas_physical"], result["canvas_logical"], strict=True):
        assert abs(physical - logical * float(scale)) <= 1, result
    assert result["picks"] == EXPECTED
    box = result["selected"].pop("box")
    assert result["selected"] == EXPECTED_SELECTED
    # the box around the whole part takes its 6 faces, 12 edges and 8 vertices
    assert len(box) == 26 and [b[0] for b in box].count("F") == 6 and [b[0] for b in box].count("E") == 12
