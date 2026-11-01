"""Export SVG, headless (Phase 2 chunk 6 item X8; a JJ CAD addition; PHASE2-PLAN's answer 8).

A sketch written as SVG has millimetre user units (``width`` and ``height`` in mm, equal to the ``viewBox``'s size), a
``viewBox`` round its exact box, 6 decimals and its Y flipped back; its lines and arcs are paths with arc commands, its
splines and letters Bezier commands. Read back by X6's reader, every curve of the bracket, the card holder, the slot,
the splines, the polygon, the ellipses and a text comes back within 0.001 mm, nothing lost and nothing added (the
reader puts the page's top left corner on the origin, so the drawing is moved back by that corner first).
"""

from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from OCP.Geom2dAPI import Geom2dAPI_ProjectPointOnCurve

from jjcad.core.sketch.imported import place
from jjcad.core.sketch.model import Sketch, SketchError
from jjcad.core.sketch.svg import read_svg
from jjcad.core.sketch.svg_export import SvgExportOptions, svg_text, write_svg
from jjcad.core.sketch.transform import Similarity
from jjcad.kernel.bspline2d import ends
from tests.unit.sketch.test_dxf_export import _box, curves, every_shape

ROUND_TRIP = 1e-3  # PHASE2-PLAN's answer 8, in millimetres
NS = {"svg": "http://www.w3.org/2000/svg"}


def worst_gap(from_curves: list, onto_curves: list, samples: int = 40) -> float:
    """X5's ``worst_gap`` (the largest distance from a point of ``from_curves`` to the nearest of ``onto_curves``) with
    each curve's ends counted too: a point rounded to 6 decimals can lie a ten-millionth beyond a curve's end, where no
    perpendicular from it meets the curve, so X5's measure alone would fall to the next curve."""
    boxes = [(_box(onto), onto, ends(onto)) for onto in onto_curves]
    worst = 0.0
    for curve in from_curves:
        t0, t1 = curve.FirstParameter(), curve.LastParameter()
        for k in range(samples + 1):
            point = curve.Value(t0 + (t1 - t0) * k / samples)
            best = math.inf
            for (x0, y0, x1, y1), onto, onto_ends in boxes:
                if not (x0 <= point.X() <= x1 and y0 <= point.Y() <= y1):
                    continue
                best = min(best, *(math.dist((point.X(), point.Y()), e) for e in onto_ends))
                projection = Geom2dAPI_ProjectPointOnCurve(point, onto)
                if projection.NbPoints():
                    best = min(best, projection.LowerDistance())
            worst = max(worst, best)
    return worst


def corner(path: Path) -> tuple[float, float]:
    """The page's top left corner in sketch millimetres: the viewBox's corner with its Y flipped back."""
    x, y, _w, _h = (float(v) for v in ET.parse(path).getroot().get("viewBox").split())
    return (x, -y)


def reread(tmp_path: Path, sketch: Sketch, **options) -> tuple[Sketch, object, int, Path]:
    """The sketch written as SVG and read back by X6's reader, moved back by the page's corner."""
    path = tmp_path / "out.svg"
    count = write_svg(sketch, path, SvgExportOptions(**options))
    drawing = read_svg(path)
    back = Sketch()
    place(back, drawing, Similarity(1.0, 0.0, False, corner(path)))
    return back, drawing, count, path


def drawn(sketch: Sketch) -> Sketch:
    """What the file holds by default: the sketch without its construction geometry and its points."""
    out = Sketch()
    for e in sketch.entities.values():
        if e.type != "point" and e.linetype != "construction":
            out._add(e)
    return out


def test_every_curve_comes_back_within_a_thousandth_nothing_lost_and_nothing_added(tmp_path):
    sketch = every_shape()
    back, drawing, count, _path = reread(tmp_path, sketch)
    assert not drawing.skipped and not drawing.notes
    there, back_again = worst_gap(curves(drawn(sketch)), curves(back)), worst_gap(curves(back), curves(drawn(sketch)))
    print(f"SVG: {count} shapes; there and back {there:.2e} mm, back and there {back_again:.2e} mm")
    assert there <= ROUND_TRIP  # nothing lost
    assert back_again <= ROUND_TRIP  # nothing added
    # the shapes keep their kinds where SVG has them: lines, arcs, circles, ellipses, elliptical arcs
    for kind in ("line", "arc", "circle", "ellipse", "ellipse_arc"):
        assert sum(e.type == kind for e in back.entities.values()) >= sum(e.type == kind and e.linetype != "construction" for e in sketch.entities.values()), (
            kind
        )


def test_the_file_is_in_millimetre_user_units_round_the_exact_box_with_six_decimals_and_y_flipped(tmp_path):
    sketch = Sketch()
    sketch.add_line((10.0, 5.0), (50.0, 5.0))
    sketch.add_arc((50.0, 15.0), 10.0, -math.pi / 2, math.pi / 2)  # its right extreme at x = 60
    sketch.add_line((50.0, 25.0), (10.0, 25.0 + 1 / 3))  # a third: more decimals than 6
    path = tmp_path / "frame.svg"
    write_svg(sketch, path)
    root = ET.parse(path).getroot()
    x, y, w, h = (float(v) for v in root.get("viewBox").split())
    assert (x, y, w, h) == pytest.approx((9.0, -(25.0 + 1 / 3) - 1.0, 52.0, 20.0 + 1 / 3 + 2.0), abs=1e-6)  # the exact box and a 1 mm margin
    assert (
        root.get("width") == f"{root.get('viewBox').split()[2]}mm" and root.get("height") == f"{root.get('viewBox').split()[3]}mm"
    )  # a user unit is a millimetre
    numbers = re.findall(r"-?\d+\.\d+", path.read_text(encoding="utf-8"))
    assert numbers and max(len(n.split(".")[1]) for n in numbers) == 6  # 6 decimals at most, and used
    (d,) = [p.get("d") for p in root.iter(f"{{{NS['svg']}}}path")]
    assert d.startswith("M 10,-5 L 50,-5 A 10,10 0 0 0 50,-25 L 10,-25.333333")  # one path, Y flipped, the arc counter-clockwise on the page


def test_construction_is_left_out_unless_asked_points_are_never_written_and_nothing_to_write_is_refused(tmp_path):
    sketch = Sketch()
    sketch.add_line((0.0, 0.0), (20.0, 0.0))
    sketch.add_circle((10.0, 10.0), 4.0, "construction")
    sketch.add_point((30.0, 30.0))
    text, count = svg_text(sketch)
    assert count == 1 and "<circle" not in text and "Construction" not in text
    back, drawing, count, _path = reread(tmp_path, sketch, construction=True)
    assert count == 2 and drawing.layer_names() == ["0", "Construction"]  # in its own layer, as the DXF writer's
    assert [e.type for e in back.entities.values()] == ["line", "circle"]
    only = Sketch()
    only.add_point((1.0, 1.0))
    only.add_line((0.0, 0.0), (5.0, 0.0), "construction")
    with pytest.raises(SketchError, match="Sketch9 has nothing to export"):
        svg_text(only, name="Sketch9")


def test_a_text_is_written_as_its_letters_and_a_file_that_cannot_be_written_is_named(tmp_path):
    sketch = Sketch()
    sketch.add_text((0, 0), (60, 12), "JJ CAD")
    text, _count = svg_text(sketch)
    assert "<text" not in text and re.search(r" [CQ] ", text)  # the letters' outlines, Bezier commands
    back, _drawing, _count, _path = reread(tmp_path, sketch)
    assert worst_gap(curves(sketch), curves(back)) <= ROUND_TRIP
    folder = tmp_path / "a folder"
    folder.mkdir()
    with pytest.raises(SketchError, match="a folder could not be written"):
        write_svg(sketch, folder)  # a folder where the file should be
