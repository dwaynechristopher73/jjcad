"""The region split with general curves (Phase 2 chunk 4 item 4): ellipses,
fit-point splines and text letters cut and are cut like lines and arcs, and
their regions become valid faces.

Measured on Dwayne's PC before these checks were written: an ellipse
(20 x 10) centred on a rectangle's side gives the two half-ellipse regions
of 100 pi / 2 and the plate (exact after the Gauss areas; 24 samples per
piece had read 313.26 for 314.16); "JJ CAD 42" (Arial, 10 mm) inside a
120 x 30 rectangle gives 11 regions (7 letters, the counters of A, D and 4,
the plate with 7 letter holes; spike A's OCCT cut agrees), the split
9.9 ms and ``build_result`` 28.5 ms, every face valid; random mixed sketches
as spike D's (lines, arcs, circles, ellipses, splines over 400 x 300 mm)
split in 3.6 ms at 50 entities and 209 ms at 400 (887 regions; one
26-curve region's face fails ``BRepCheck_Analyzer`` and is left out with a
log line, as chunk 2 decided). Limits, two tiers (PC, runner): 50 mixed
25 ms and 100 ms, 400 mixed 1.0 s and 4.0 s, the text plate's
``build_result`` 150 ms and 600 ms.
"""

from __future__ import annotations

import math
import os
import random
import time

import pytest

from jjcad.core.sketch import Sketch
from jjcad.core.sketch.curve_types import make_spline, text_problem
from jjcad.core.sketch.model import Ellipse, Text
from jjcad.core.sketch.profiles import build_result, edge_count, origin_plane
from jjcad.core.sketch.regions import pick_region, regions
from jjcad.core.sketch.solve import solve_sketch
from tests.unit.sketch.conftest import rectangle

RUNNER = bool(os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI"))
LIMIT_50_S = 0.100 if RUNNER else 0.025
LIMIT_400_S = 4.0 if RUNNER else 1.0
LIMIT_TEXT_BUILD_S = 0.600 if RUNNER else 0.150


def add_ellipse(sketch: Sketch, center, major, minor, angle=0.0) -> Ellipse:
    return sketch._add(Ellipse(sketch.new_id("ellipse"), "normal", center=center, major=major, minor=minor, angle=angle))


def add_text(sketch: Sketch, string: str, corner=(0.0, 0.0), opposite=(100.0, 10.0), **settings) -> Text:
    base = {"font": "Arial", "height": 10.0}
    return sketch._add(Text(sketch.new_id("text"), "normal", corner=corner, opposite=opposite, string=string, settings={**Text("x", "normal").settings, **base, **settings}))


def face_area(face) -> float:
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    props = GProp_GProps()
    BRepGProp.SurfaceProperties_s(face, props, 1e-10)  # adaptive: the default integration read a closed spline's face 6e-6 high
    return props.Mass()


def net_area(region) -> float:
    from jjcad.core.sketch.regions import _cycle_area

    return region.area - sum(abs(_cycle_area(hole)) for hole in region.holes)


def mixed_sketch(count: int, seed: int = 4) -> Sketch:
    """Spike D's random mix over 400 x 300 mm: 40 % lines, 20 % arcs, 15 % circles, 15 % ellipses, 10 % splines."""
    rng = random.Random(seed)
    sketch = Sketch()
    for _ in range(count):
        x, y = rng.uniform(0, 400), rng.uniform(0, 300)
        roll = rng.random()
        if roll < 0.40:
            a, length = rng.uniform(0, 2 * math.pi), rng.uniform(10, 60)
            sketch.add_line((x, y), (x + length * math.cos(a), y + length * math.sin(a)))
        elif roll < 0.60:
            a0 = rng.uniform(0, 2 * math.pi)
            sketch.add_arc((x, y), rng.uniform(5, 30), a0, a0 + rng.uniform(0.5, 4.0))
        elif roll < 0.75:
            sketch.add_circle((x, y), rng.uniform(3, 25))
        elif roll < 0.90:
            a = rng.uniform(5, 30)
            add_ellipse(sketch, (x, y), a, a * rng.uniform(0.3, 0.9), rng.uniform(0, math.pi))
        else:
            make_spline(sketch, [(x + 12 * k, y + rng.uniform(-10, 10)) for k in range(5)])
    return sketch


def test_an_ellipse_across_a_rectangle_side_cuts_both():
    sketch = Sketch()
    rectangle(sketch, 0, 0, 60, 30)
    add_ellipse(sketch, (60, 15), 20, 10)
    found = regions(sketch)
    half = math.pi * 20 * 10 / 2  # half the ellipse on each side of x = 60
    assert [round(r.area, 4) for r in found] == [round(half, 4), round(half, 4), round(1800 - half, 4)]
    inner, outer = pick_region(found, (55, 15)), pick_region(found, (75, 15))
    assert inner is not None and outer is not None and inner != outer
    assert set(found[outer].entity_ids) == {"E1", "L2"}  # the outer half: the ellipse's piece and the side's piece
    pieces = {(e.entity_id, e.index) for r in found for e in r.boundary}
    assert ("E1", 0) in pieces and ("E1", 1) in pieces and ("L2", 2) in pieces


def test_a_closed_spline_inside_a_rectangle_is_an_island_and_a_hole():
    sketch = Sketch()
    rectangle(sketch, 0, 0, 60, 30)
    make_spline(sketch, [(20, 10), (40, 10), (40, 20), (20, 20)], closed=True)
    found = regions(sketch)
    assert len(found) == 2
    island, plate = found
    assert island.entity_ids == ["S1"] and island.holes == [] and island.boundary[0].is_loop
    assert len(plate.holes) == 1 and plate.contains((5, 5)) and not plate.contains((30, 15)) and island.contains((30, 15))
    result = build_result("Sketch1", sketch, origin_plane("XY"), solve_sketch(sketch))
    assert len(result.profiles) == 2
    assert face_area(result.profiles[0]) == pytest.approx(island.area, rel=1e-6)
    assert face_area(result.profiles[1]) == pytest.approx(1800 - island.area, rel=1e-6)


def test_a_line_through_an_open_spline_and_a_circle_names_the_pieces():
    sketch = Sketch()
    make_spline(sketch, [(-20, 0), (0, 15), (20, 0)])
    sketch.add_line((-20, 0), (20, 0))
    found = regions(sketch)
    assert len(found) == 1 and found[0].area > 0 and set(found[0].entity_ids) == {"S1", "L1"}
    result = build_result("Sketch1", sketch, origin_plane("XY"), solve_sketch(sketch))
    assert len(result.profiles) == 1
    names = {result.profile_names.id_of(e) for e in _edges(result.profiles[0])}
    assert names == {"E:Sketch1:S1", "E:Sketch1:L1"}  # whole in the split: the entity's own names
    assert face_area(result.profiles[0]) == pytest.approx(found[0].area, rel=1e-6)
    sketch.add_line((0, -5), (0, 30))  # a centre cut: both now come in pieces
    result = build_result("Sketch1", sketch, origin_plane("XY"), solve_sketch(sketch))
    assert len(result.profiles) == 2
    names = {result.profile_names.id_of(e) for face in result.profiles for e in _edges(face)}
    assert {"E:Sketch1:S1#1", "E:Sketch1:S1#2", "E:Sketch1:L1#1", "E:Sketch1:L1#2"} <= names


def _edges(face):
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopExp import TopExp_Explorer

    out = []
    explorer = TopExp_Explorer(face, TopAbs_EDGE)
    while explorer.More():
        out.append(explorer.Current())
        explorer.Next()
    return out


@pytest.mark.timing
def test_text_letters_bound_profiles_inside_a_rectangle_u18():
    sketch = Sketch()
    rectangle(sketch, -5, -10, 120, 30)
    add_text(sketch, "JJ CAD 42", corner=(0, 0), opposite=(100, 10))
    found = regions(sketch)
    assert len(found) == 11  # 7 letters, the counters of A, D and 4, the plate
    plate = found[-1]
    assert plate.area == pytest.approx(3600) and len(plate.holes) == 7
    assert sum(1 for r in found[:-1] if r.holes) == 3  # A, D and 4 each hold their counter as a hole
    assert pick_region(found, (-2, 15)) == len(found) - 1  # beside the letters: the plate
    timings = []
    for _attempt in range(2):  # the same build timed twice, the faster judged (decision 168)
        start = time.perf_counter()
        result = build_result("Sketch1", sketch, origin_plane("XY"), solve_sketch(sketch))
        timings.append(time.perf_counter() - start)
    elapsed = min(timings)
    line = f"text plate build_result: {elapsed * 1000:.1f} ms, the faster of 2 (the slower {max(timings) * 1000:.1f} ms; limit {LIMIT_TEXT_BUILD_S * 1000:.0f} ms, {'runner' if RUNNER else 'PC'} tier)"
    print(line)
    assert elapsed <= LIMIT_TEXT_BUILD_S, line
    from OCP.BRepCheck import BRepCheck_Analyzer

    assert len(result.profiles) == 11 and all(BRepCheck_Analyzer(f).IsValid() for f in result.profiles)
    for face, region in zip(result.profiles, result.regions):
        assert face_area(face) == pytest.approx(net_area(region), rel=1e-6, abs=1e-6)
    assert edge_count(result.edges["T1"]) == 121  # the text's own shape is its letters
    names = {result.profile_names.id_of(e) for face in result.profiles for e in _edges(face)}
    assert "E:Sketch1:T1#1" in names and "E:Sketch1:T1#121" in names


def test_a_text_whose_font_is_missing_draws_its_frame_and_bounds_nothing(caplog):
    sketch = Sketch()
    rectangle(sketch, -5, -10, 120, 30)
    text = add_text(sketch, "JJ", font="No Such Font 123")
    assert text_problem(text) == "The font 'No Such Font 123' is not installed on this PC; choose another font"
    found = regions(sketch)
    assert len(found) == 1 and found[0].holes == []
    result = build_result("Sketch1", sketch, origin_plane("XY"), solve_sketch(sketch))  # the sketch still regenerates
    assert edge_count(result.edges["T1"]) == 4  # the frame
    assert "No Such Font 123" in caplog.text
    text.settings["font"] = "Arial"
    assert text_problem(text) is None and len(regions(sketch)) == 3


def test_faces_of_a_mixed_sketch_have_the_regions_areas():
    sketch = mixed_sketch(50)
    result = build_result("Sketch1", sketch, origin_plane("XY"), solve_sketch(sketch))
    assert len(result.profiles) >= 10
    for face, region in zip(result.profiles, result.regions):
        assert face_area(face) == pytest.approx(net_area(region), rel=1e-5, abs=1e-6)


@pytest.mark.timing
@pytest.mark.parametrize("count, limit", [(50, LIMIT_50_S), (400, LIMIT_400_S)])
def test_mixed_region_split_timing(count, limit):
    sketch = mixed_sketch(count)
    regions(sketch)  # warm up
    timings = []
    for _ in range(3):
        start = time.perf_counter()
        found = regions(sketch)
        timings.append(time.perf_counter() - start)
    best = min(timings)
    line = f"{count} mixed entities: split {best * 1000:.1f} ms, the best of 3 (the slowest {max(timings) * 1000:.1f} ms), {len(found)} regions (limit {limit * 1000:.0f} ms, {'runner' if RUNNER else 'PC'} tier)"
    print(line)
    assert found and best <= limit, line
