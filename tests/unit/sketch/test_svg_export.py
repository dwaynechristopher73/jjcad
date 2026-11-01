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
from jjcad.core.sketch.model import Arc, BSpline, Line, Sketch, SketchError
from jjcad.core.sketch.svg import read_svg
from jjcad.core.sketch.svg_export import MARGIN_MM, SvgExportOptions, svg_text, write_svg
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
    # the shapes keep their kinds where SVG has them: circles and ellipses one for one (none written twice, note 1);
    # lines, arcs and elliptical arcs at least as many (an arc comes back in quarter turns)
    for kind in ("line", "arc", "circle", "ellipse", "ellipse_arc"):
        written = sum(e.type == kind and e.linetype != "construction" for e in sketch.entities.values())
        read = sum(e.type == kind for e in back.entities.values())
        assert read == written if kind in ("circle", "ellipse") else read >= written, kind


def test_half_turns_off_whole_millimetres_come_back_within_a_thousandth(tmp_path):
    """X8's review, the blocker: an arc near a half turn written as one ``A`` command has its centre found from its
    rounded ends, which moves it by the square root of the rounding (0.00215 mm on an R5 slot end turned 5 degrees);
    written in quarter turns it comes back within the round trip, an elliptical arc near a half turn too."""
    from tests.unit.sketch.test_dxf_export import draw

    sketch = Sketch()
    a = math.radians(5.0)
    c, s = math.cos(a), math.sin(a)

    def turned(x: float, y: float) -> tuple[float, float]:
        return (x * c - y * s, x * s + y * c)

    draw(  # a slot of R5 ends and 30 mm sides, turned 5 degrees about the origin: its ends are exact half circles
        sketch,
        [
            ("line", turned(0, -5), turned(30, -5)),
            ("arc", turned(30, 0), 5, a - math.pi / 2, a + math.pi / 2),
            ("line", turned(30, 5), turned(0, 5)),
            ("arc", turned(0, 0), 5, a + math.pi / 2, a + 3 * math.pi / 2),
        ],
    )
    sketch.add_arc((80.0, 3.0), 50.0, 0.1, 0.1 + math.pi - 1e-3)  # R50, just short of a half turn
    sketch.add_ellipse_arc((150.0, 0.0), 12.0, 5.0, 0.3, 0.05, 0.05 + math.pi)  # an elliptical half turn
    back, _drawing, _count, _path = reread(tmp_path, sketch)
    there, back_again = worst_gap(curves(sketch), curves(back), samples=200), worst_gap(curves(back), curves(sketch), samples=200)
    print(f"half turns: there and back {there:.2e} mm, back and there {back_again:.2e} mm")
    assert there <= ROUND_TRIP and back_again <= ROUND_TRIP


def test_a_clockwise_arc_alone_and_in_a_chain_runs_the_way_it_was_drawn(tmp_path):
    """X8's review, finding 2: an arc of negative sweep (the Line tool's tangent arc turning right) is written with
    the sweep flag of its own way round, alone and when a chain runs into it from its end, as X5's DXF test does."""
    lone = Sketch()
    lone._add(Arc("A1", center=(10.0, 0.0), radius=10.0, start_angle=math.pi / 2, end_angle=0.0))  # from (10, 10) to (20, 0), clockwise
    text, _count = svg_text(lone)
    assert 'd="M 10,-10 A 10,10 0 0 1 20,0"' in text  # clockwise on the page too: sweep-flag 1, a quarter turn in one command
    back, _drawing, _count, _path = reread(tmp_path, lone)
    assert worst_gap(curves(lone), curves(back)) <= ROUND_TRIP and worst_gap(curves(back), curves(lone)) <= ROUND_TRIP
    chain = Sketch()
    chain._add(Line("L1", start=(40.0, 0.0), end=(20.0, 0.0)))
    chain._add(Arc("A1", center=(10.0, 0.0), radius=10.0, start_angle=math.pi, end_angle=0.0))  # clockwise over the top, from (0, 0) to (20, 0)
    chain._add(Line("L2", start=(0.0, 0.0), end=(0.0, -20.0)))
    back, _drawing, _count, path = reread(tmp_path, chain)
    assert worst_gap(curves(chain), curves(back), samples=100) <= ROUND_TRIP and worst_gap(curves(back), curves(chain), samples=100) <= ROUND_TRIP
    assert "A 10,10 0 0 0" in path.read_text(encoding="utf-8")  # entered at its end, run backward: counter-clockwise, flag 0


@pytest.mark.parametrize("kind", ["circle", "ellipse", "ellipse_arc", "spline", "text"])
def test_the_page_holds_each_kind_of_curve_a_millimetre_inside_its_edges(tmp_path, kind):
    """X8's review, finding 3: the viewBox is the exact box of each kind alone, so the drawing read back lies exactly
    the margin inside the page, none cut off and no more."""
    from jjcad.core.sketch.curve_types import make_spline

    sketch = Sketch()
    if kind == "circle":
        sketch.add_circle((3.0, 4.0), 7.5)
    elif kind == "ellipse":
        sketch.add_ellipse((10.0, -2.0), 12.0, 5.0, 0.4)
    elif kind == "ellipse_arc":
        sketch.add_ellipse_arc((10.0, -2.0), 12.0, 5.0, 0.4, 0.5, 2.9)
    elif kind == "spline":
        make_spline(sketch, [(0, 80), (15, 95), (30, 70), (45, 90)])
    else:
        sketch.add_text((0, 0), (60, 12), "JJ CAD")
    path = tmp_path / f"{kind}.svg"
    write_svg(sketch, path)
    _x, _y, w, h = (float(v) for v in ET.parse(path).getroot().get("viewBox").split())
    back = Sketch()
    place(back, read_svg(path), Similarity())  # in the page's own frame: its top left corner the origin, Y up
    points = []  # the curves read back, 4,001 points along each, measured apart from the writer's own box
    for curve in curves(back):
        t0, t1 = curve.FirstParameter(), curve.LastParameter()
        points += [curve.Value(t0 + (t1 - t0) * k / 4000) for k in range(4001)]
    box = (min(p.X() for p in points), min(p.Y() for p in points), max(p.X() for p in points), max(p.Y() for p in points))
    assert box == pytest.approx((MARGIN_MM, -(h - MARGIN_MM), w - MARGIN_MM, -MARGIN_MM), abs=1e-4), (box, w, h)


def test_a_curve_of_degree_five_is_written_as_cubic_beziers_within_the_round_trip(tmp_path):
    """X8's review, finding 4: Insert DXF keeps a spline's own degree (up to 9 from a rational one), which no Bezier
    command holds: it is approximated by cubics within 0.0001 mm; a tolerance OCCT cannot meet is refused in words."""
    from jjcad.core.sketch.entity_types import spec_of
    from jjcad.kernel.bspline2d import bezier_spans

    sketch = Sketch()
    poles = [(0.0, 0.0), (10.0, 20.0), (20.0, -15.0), (30.0, 25.0), (40.0, -5.0), (50.0, 10.0)]
    sketch._add(BSpline("B1", poles=poles, knots=[0.0, 1.0], mults=[6, 6], degree=5))
    text, _count = svg_text(sketch)
    assert " C " in text and " Q " not in text  # cubics
    back, _drawing, _count, _path = reread(tmp_path, sketch)
    there, back_again = worst_gap(curves(sketch), curves(back), samples=200), worst_gap(curves(back), curves(sketch), samples=200)
    print(f"degree 5: there and back {there:.2e} mm, back and there {back_again:.2e} mm")
    assert there <= ROUND_TRIP and back_again <= ROUND_TRIP
    with pytest.raises(ValueError, match="could not be written as Bezier curves"):
        bezier_spans(spec_of(sketch.entities["B1"]).curve2d(sketch.entities["B1"]), 1e-15)


def test_a_sketch_name_with_two_hyphens_keeps_the_file_readable(tmp_path):
    """X8's review, finding 7: a sketch named after a DXF layer "Cut--Outer" goes into the file's comment, where XML
    allows no "--"."""
    sketch = Sketch()
    sketch.add_line((0.0, 0.0), (20.0, 0.0))
    path = tmp_path / "named.svg"
    write_svg(sketch, path, name="Cut--Outer")
    ET.parse(path)  # well-formed
    assert not read_svg(path).skipped and "Cut- -Outer" in path.read_text(encoding="utf-8")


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
    # one path, Y flipped, the arc counter-clockwise on the page in two quarter turns
    assert d.startswith("M 10,-5 L 50,-5 A 10,10 0 0 0 60,-15 A 10,10 0 0 0 50,-25 L 10,-25.333333"), d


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
