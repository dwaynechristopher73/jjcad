"""The offset golden files (Phase 2 chunk 5 item 5; the ROADMAP's Phase 2 golden test): the bracket and the
card holder at four distances, and three self-crossing results Clipper2's union cleans, each remade here and
compared with ``offset_*.json`` coordinate by coordinate to 1e-6 mm. The goldens are anchored to spike F's hand
answers, not only to themselves: the bracket's and the card holder's copies are checked against the formulas in
``offset_shapes.py``, the dumbbell's two 7 x 7 squares against their 56 mm, the card holder inward by 8 against
its 233.719693 mm. A golden changes only by running ``_make_offset_goldens.py`` in a commit that says so."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from jjcad.core.sketch.model import Sketch
from jjcad.core.sketch.offset import offset_entities
from jjcad.core.sketch.solve import solve_sketch
from tests.golden.sketch._make_offset_goldens import CASES, make_entry
from tests.golden.sketch.offset_shapes import bracket_expected, card_holder_expected, total_length, worst_error

HERE = Path(__file__).resolve().parent
TOLERANCE = 1e-6  # mm, the plan's golden tolerance


def _close(got, want, path: str) -> None:
    if isinstance(want, float) or isinstance(got, float):
        assert abs(float(got) - float(want)) <= TOLERANCE, f"{path}: {got} differs from the golden's {want}"
    elif isinstance(want, list):
        assert len(got) == len(want), f"{path}: {len(got)} items where the golden has {len(want)}"
        for i, (g, w) in enumerate(zip(got, want)):
            _close(g, w, f"{path}[{i}]")
    elif isinstance(want, dict):
        assert set(got) == set(want), f"{path}: keys {sorted(got)} differ from the golden's {sorted(want)}"
        for key in want:
            _close(got[key], want[key], f"{path}.{key}")
    else:
        assert got == want, f"{path}: {got!r} differs from the golden's {want!r}"


@pytest.mark.parametrize("filename", sorted(CASES))
def test_the_offsets_match_their_golden_file_to_a_millionth_of_a_millimetre(filename):
    golden = json.loads((HERE / filename).read_text(encoding="utf-8"))
    fresh = [make_entry(*case) for case in CASES[filename]]
    assert [e["name"] for e in golden] == [e["name"] for e in fresh]
    for got, want in zip(fresh, golden):
        _close(got, want, f"{filename}:{want['name']} {want['side'] * want['distance']:+g}")


@pytest.mark.parametrize("builder_name,distance", [("bracket", 3.0), ("bracket", -3.0), ("bracket", 0.5), ("bracket", 4.0), ("card_holder", 3.0), ("card_holder", -3.0), ("card_holder", 0.5), ("card_holder", 4.0)])
def test_the_bracket_and_the_card_holder_goldens_are_spike_fs_hand_answers(builder_name, distance):
    """Every golden copy lies within 1e-9 mm of the hand-computed piece: the lines moved out, the arcs concentric,
    the corners at the crossings (spike F measured 7.1e-15)."""
    from tests.golden.sketch import offset_shapes

    sketch = Sketch()
    ids = getattr(offset_shapes, builder_name)(sketch)
    result = offset_entities(sketch, ids[0], abs(distance), 1 if distance > 0 else -1)
    expected = (bracket_expected if builder_name == "bracket" else card_holder_expected)(distance)
    copies = [sketch.entities[c] for c in result.copies]
    assert len(copies) == len(expected)
    for want in expected:
        assert min(worst_error(copy, want) for copy in copies) <= 1e-9
    report = solve_sketch(sketch)
    assert report.status == "ok" and report.redundant == [] and report.conflicting == []


def test_the_self_crossing_goldens_are_the_cleaned_results_spike_f_measured():
    """The dumbbell inward by 1.5: two 7 x 7 squares, 56 mm of copies with the bridge gone; the card holder inward
    by 8: 233.719693 mm (the R5 corners reversed and dropped); the 20 x 10 rectangle inward by 4: a 12 x 2 box."""
    from tests.golden.sketch.offset_shapes import card_holder, dumbbell, rectangle

    sketch = Sketch()
    ids = dumbbell(sketch)
    result = offset_entities(sketch, ids[0], 1.5, -1)
    assert total_length(sketch, result.copies) == pytest.approx(56.0, abs=1e-9)
    xs = sorted({round(v, 6) for c in result.copies for v in (sketch.entities[c].start[0], sketch.entities[c].end[0])})
    assert xs == [1.5, 8.5, 21.5, 28.5]  # two squares, nothing between them
    assert solve_sketch(sketch).status == "ok"
    sketch = Sketch()
    ids = card_holder(sketch)
    result = offset_entities(sketch, ids[0], 8.0, -1)
    assert total_length(sketch, result.copies) == pytest.approx(233.719693, abs=1e-6)
    assert sorted(sketch.entities[c].radius for c in result.copies if sketch.entities[c].type == "arc") == pytest.approx([18.0])  # the R10 cut-out grown to R18, the R5 corners gone (spike F)
    sketch = Sketch()
    ids = rectangle(sketch)
    result = offset_entities(sketch, ids[0], 4.0, -1)
    xs = sorted({round(v, 6) for c in result.copies for v in (sketch.entities[c].start[0], sketch.entities[c].end[0])})
    ys = sorted({round(v, 6) for c in result.copies for v in (sketch.entities[c].start[1], sketch.entities[c].end[1])})
    assert (xs, ys) == ([4.0, 16.0], [4.0, 6.0])
    assert math.isclose(total_length(sketch, result.copies), 28.0, abs_tol=1e-9)
