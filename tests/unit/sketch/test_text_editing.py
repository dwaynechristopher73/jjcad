"""Phase 2 chunk 4 item 12, headless: text's height parameter, spacing and
Explode Text (reference 5.11; departures 9, 10 and 32).

The ``text_height`` dimension sets the text's height before every solve and
adds no equation (the dof stays that of the frame's two corners); a height
of zero is refused in plain English; Spacing is Fusion's percent, here of
the height, so 50 % widens "JJJ" by one height; Explode Text leaves a fixed
line for each straight piece and a fixed B-spline for each curved one, the
text and its height parameter gone, the sketch fully constrained.
"""

from __future__ import annotations

import pytest

from jjcad.core.sketch.curve_types import explode_text, text_pieces
from jjcad.core.sketch.dimensions import check_value, measure
from jjcad.core.sketch.model import Sketch, SketchError
from jjcad.core.sketch.solve import solve_sketch


def width_of(text) -> float:
    xs = [p.Value(p.FirstParameter() + (p.LastParameter() - p.FirstParameter()) * k / 8).X() for p in text_pieces(text) for k in range(9)]
    return max(xs) - min(xs)


def test_the_height_dimension_sets_the_text_height_and_adds_no_equation():
    sketch = Sketch()
    text = sketch.add_text((0.0, 0.0), (60.0, 15.0), "JJ", {"height": 10.0})
    before = solve_sketch(sketch).dof
    height = sketch.add_dimension("text_height", [text.id], 10.0, expr="10", dimension_id="d1")
    assert solve_sketch(sketch).dof == before == 4  # the frame's two corners
    height.value = 6.0
    assert solve_sketch(sketch).status == "ok" and text.settings["height"] == 6.0
    assert measure(sketch, height) == 6.0
    with pytest.raises(SketchError, match="The text height must be more than zero"):
        check_value("text_height", 0.0)


def test_spacing_is_a_percent_of_the_height():
    sketch = Sketch()
    plain = sketch.add_text((0.0, 0.0), (80.0, 15.0), "JJJ", {"height": 10.0})
    spaced = sketch.add_text((0.0, 0.0), (80.0, 15.0), "JJJ", {"height": 10.0, "spacing": 50.0})
    assert width_of(spaced) - width_of(plain) == pytest.approx(2 * 5.0, abs=1e-6)  # two gaps of half the height


def test_explode_text_leaves_fixed_lines_and_b_splines():
    sketch = Sketch()
    text = sketch.add_text((0.0, 0.0), (90.0, 15.0), "JJ CAD 42", {"height": 10.0})
    sketch.add_dimension("text_height", [text.id], 10.0, dimension_id="d1")
    sketch.add_constraint("fix", [f"{text.id}.corner"])
    pieces = len(text_pieces(text))
    made = explode_text(sketch, text.id)
    assert len(made) == pieces == 121 and text.id not in sketch.entities
    assert not sketch.dimensions and all(r.split(".", 1)[0] in made for c in sketch.constraints.values() for r in c.refs)  # the Fixes and the joints (session 4d Fix C)
    kinds = [sketch.entities[m].type for m in made]
    assert kinds.count("line") == 45 and kinds.count("bspline") == 76
    assert sum(c.type == "fix" for c in sketch.constraints.values()) == pieces
    report = solve_sketch(sketch)
    assert report.status == "ok" and report.dof == 0 and not report.redundant
    with pytest.raises(SketchError, match="Select a text to explode it"):
        explode_text(sketch, made[0])
