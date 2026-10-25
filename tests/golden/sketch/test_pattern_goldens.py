"""The pattern golden file (Phase 2 chunk 5 item 7): four patterns remade and compared with ``pattern_copies.json``
coordinate by coordinate to 1e-6 mm, and each anchored to its layout rule by hand: Spacing 20 and 15 along the
axes, six over a full turn, Symmetric Extent along a picked line with an even and an odd Quantity (decisions 20
and 26), Symmetric over a negative Total Angle (decision 27). A golden changes only by running
``_make_pattern_goldens.py`` in a commit that says so."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from tests.golden.sketch._make_pattern_goldens import CASES, make_entry
from tests.golden.sketch.test_offset_goldens import _close

HERE = Path(__file__).resolve().parent
GOLDEN = json.loads((HERE / "pattern_copies.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", sorted(CASES))
def test_each_pattern_matches_its_golden(name):
    assert name in GOLDEN, f"{name} has no golden entry: run _make_pattern_goldens.py in a commit that says so"
    _close(make_entry(name), GOLDEN[name], name)


def test_the_goldens_follow_the_layout_rules():
    rect = make_entry("circle_and_line_3x2_spacing")
    centres = {tuple(i["index"]): i["copies"][0]["center"] for i in rect["instances"]}
    assert centres[(2, 1)] == pytest.approx([50.0, 20.0]) and centres[(1, 0)] == pytest.approx([30.0, 5.0])
    assert rect["instances"][0]["copies"][1]["start"] == pytest.approx([20.0, 0.0])  # the line copied with the circle
    full = make_entry("arc_6_full_about_the_origin")
    assert [i["index"] for i in full["instances"]] == [1, 2, 3, 4, 5]
    third = full["instances"][2]["copies"][0]
    assert third["center"] == pytest.approx([-30.0, 0.0], abs=1e-9) and third["start_angle"] == pytest.approx(0.3 + math.pi - 2 * math.pi)
    along = make_entry("spline_4x3_symmetric_extent_along_a_picked_line")
    assert sorted(i["index"] for i in along["instances"]) == sorted([i, j] for i in (-1, 0, 1, 2) for j in (-1, 0, 1) if (i, j) != (0, 0))
    u = (30.0 / math.hypot(30.0, 15.0), 15.0 / math.hypot(30.0, 15.0))
    first = next(i for i in along["instances"] if i["index"] == [1, 0])["copies"][0]
    assert first["fit"][0] == pytest.approx([10.0 + 10.0 * u[0], 10.0 + 10.0 * u[1]])  # Extent 30 over 4 instances: a 10 mm step along the line
    up = next(i for i in along["instances"] if i["index"] == [0, 1])["copies"][0]
    assert up["fit"][0] == pytest.approx([10.0 - 10.0 * u[1], 10.0 + 10.0 * u[0]])  # Direction 2 perpendicular to the picked line (decision 26)
    circular = make_entry("ellipse_4_symmetric_over_minus_90")
    assert [i["index"] for i in circular["instances"]] == [-1, 1, 2]  # an even Quantity: the extra copy on the positive side (U57)
    centre = next(i for i in circular["instances"] if i["index"] == 1)["copies"][0]["center"]
    turned = -math.radians(30.0)  # -90 over three steps, one step on from the original, the other way (decision 27)
    assert centre == pytest.approx([30.0 * math.cos(turned) - 20.0 * math.sin(turned), 30.0 * math.sin(turned) + 20.0 * math.cos(turned)])
