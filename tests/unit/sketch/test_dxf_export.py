"""DXF writing (Phase 2 chunk 6 item X5; the SPEC's X5; [A8] [A9] [A11]): a sketch exported and read back by the X3
reader gives every curve again within 0.000001 mm (ROADMAP's criterion), R12's polylines within 0.1 mm; the unit,
the three boxes, the construction layer, the chains and the refusal of an empty export."""

from __future__ import annotations

import math
from pathlib import Path

import ezdxf
import pytest
from OCP.Geom2dAPI import Geom2dAPI_ProjectPointOnCurve

from jjcad.core.sketch.curve_types import make_spline, text_pieces
from jjcad.core.sketch.dxf import read_dxf
from jjcad.core.sketch.dxf_export import DxfExportOptions, chains, write_dxf
from jjcad.core.sketch.entity_types import spec_of
from jjcad.core.sketch.model import Sketch, SketchError

from tests.golden.sketch.offset_shapes import bracket, card_holder_pieces, draw  # the chunk 5 shapes, drawn joined end to end

EXACT = 1e-6  # ROADMAP's round trip, in millimetres
R12_POLYLINE = 0.1  # the SPEC's [A11]


def card_holder(sketch: Sketch, dx: float = 200.0) -> list[str]:
    """The chunk 5 card holder moved ``dx`` along X, clear of the bracket."""
    pieces = [
        ("line", (p[1][0] + dx, p[1][1]), (p[2][0] + dx, p[2][1])) if p[0] == "line" else ("arc", (p[1][0] + dx, p[1][1]), *p[2:]) for p in card_holder_pieces()
    ]
    return draw(sketch, pieces)


def slot(sketch: Sketch) -> list[str]:
    """A straight slot: two 30 mm sides and two R5 ends, centred on (100, 0)."""
    return draw(
        sketch,
        [
            ("line", (100, -5), (130, -5)),
            ("arc", (130, 0), 5, -math.pi / 2, math.pi / 2),
            ("line", (130, 5), (100, 5)),
            ("arc", (100, 0), 5, math.pi / 2, 3 * math.pi / 2),
        ],
    )


def polygon(sketch: Sketch) -> list[str]:
    """A hexagon of circumradius 10 about (-40, 20), with the Polygon tool's construction circle."""
    corners = [(-40 + 10 * math.cos(k * math.pi / 3), 20 + 10 * math.sin(k * math.pi / 3)) for k in range(6)]
    ids = draw(sketch, [("line", corners[k], corners[(k + 1) % 6]) for k in range(6)])
    sketch.add_circle((-40, 20), 10, "construction")
    return ids


def open_chain(sketch: Sketch) -> None:
    """An open line, arc and line joined end to end, the last line drawn from its far end towards the arc."""
    first = sketch.add_line((300, 0), (320, 0))
    arc = sketch.add_arc((320, 10), 10, -math.pi / 2, 0.0)
    last = sketch.add_line((330, 30), (330, 10))
    sketch.add_constraint("coincident", [f"{first.id}.end", f"{arc.id}.start"], badge=False)
    sketch.add_constraint("coincident", [f"{arc.id}.end", f"{last.id}.end"], badge=False)


def every_shape() -> Sketch:
    sketch = Sketch()
    bracket(sketch)
    card_holder(sketch)
    slot(sketch)
    polygon(sketch)
    open_chain(sketch)
    make_spline(sketch, [(0, 80), (15, 95), (30, 70), (45, 90)])
    make_spline(sketch, [(0, 120), (10, 125), (20, 117), (30, 124)])  # OCCT's deflection sampling alone left it 0.1024 mm off
    make_spline(sketch, [(60, 80), (75, 95), (90, 70), (70, 65)], closed=True)
    sketch.add_ellipse((150, 80), 12, 5, 0.4)
    sketch.add_ellipse_arc((190, 80), 10, 4, -0.2, 0.3, 2.5)
    sketch.add_point((5, 5))
    sketch.add_text((0, -30), (60, -18), "JJ CAD 42")
    return sketch


def curves(sketch: Sketch, *, text: bool = True) -> list:
    """Every curve of the sketch as OCCT's ``Geom2d`` curves, a text as its letters."""
    out = []
    for e in sketch.entities.values():
        if e.type == "text":
            out += text_pieces(e) if text else []
        elif spec_of(e).curve2d is not None:
            out.append(spec_of(e).curve2d(e))
    return out


def _box(curve, margin: float = 1.0) -> tuple[float, float, float, float]:
    t0, t1 = curve.FirstParameter(), curve.LastParameter()
    points = [curve.Value(t0 + (t1 - t0) * k / 64) for k in range(65)]
    xs, ys = [p.X() for p in points], [p.Y() for p in points]
    return min(xs) - margin, min(ys) - margin, max(xs) + margin, max(ys) + margin


def worst_gap(from_curves: list, onto_curves: list, samples: int = 40) -> float:
    """The largest distance from a point of ``from_curves`` (``samples`` along each) to the nearest of ``onto_curves``
    (projected onto those whose box, 1 mm wider than 65 of their points, holds the point)."""
    boxes = [(_box(onto), onto) for onto in onto_curves]
    worst = 0.0
    for curve in from_curves:
        t0, t1 = curve.FirstParameter(), curve.LastParameter()
        for k in range(samples + 1):
            point = curve.Value(t0 + (t1 - t0) * k / samples)
            best = math.inf
            for (x0, y0, x1, y1), onto in boxes:
                if not (x0 <= point.X() <= x1 and y0 <= point.Y() <= y1):
                    continue
                projection = Geom2dAPI_ProjectPointOnCurve(point, onto)
                if projection.NbPoints():
                    best = min(best, projection.LowerDistance())
            worst = max(worst, best)
    return worst


def reread(tmp_path: Path, sketch: Sketch, **options) -> tuple[Sketch, object, int, Path]:
    """The sketch written with ``options`` and read back by the X3 reader, in millimetres, as a sketch."""
    opts = DxfExportOptions(**options)
    path = tmp_path / f"out_{opts.version}_{opts.unit}.dxf"
    count = write_dxf(sketch, path, opts)
    drawing = read_dxf(path)
    from jjcad.core.sketch.imported import UNIT_MM, place
    from jjcad.core.sketch.transform import Similarity

    back = Sketch()
    place(back, drawing, Similarity(UNIT_MM[drawing.unit or opts.unit]))
    return back, drawing, count, path


def test_r2010_gives_back_every_curve_of_the_bracket_card_holder_slot_spline_polygon_ellipse_and_text_within_a_millionth(tmp_path):
    sketch = every_shape()
    back, drawing, count, path = reread(tmp_path, sketch)
    assert drawing.unit == "mm" and not drawing.skipped
    splines = list(ezdxf.readfile(path).modelspace().query("SPLINE"))
    ends = [(s.knots[: s.dxf.degree + 1], s.knots[-s.dxf.degree - 1 :]) for s in splines]
    assert splines and all(len(set(first)) == 1 and len(set(last)) == 1 for first, last in ends)  # clamped, the closed spline too
    print(
        f"R2010: {count} DXF entities; there and back {worst_gap(curves(sketch), curves(back)):.2e} mm, back and there {worst_gap(curves(back), curves(sketch)):.2e} mm"
    )
    assert worst_gap(curves(sketch), curves(back)) <= EXACT  # nothing lost
    assert worst_gap(curves(back), curves(sketch)) <= EXACT  # nothing added
    assert sorted(e.at for e in back.entities.values() if e.type == "point") == [pytest.approx((5.0, 5.0), abs=EXACT)]


def test_r12_keeps_lines_arcs_and_circles_within_a_millionth_and_its_polylines_within_a_tenth(tmp_path):
    sketch = every_shape()
    back, drawing, _count, _path = reread(tmp_path, sketch, version="R12")
    assert drawing.unit is None  # R12 cannot hold $INSUNITS
    exact = Sketch()
    for e in sketch.entities.values():
        if e.type in ("line", "arc", "circle"):
            exact._add(e)
    assert worst_gap(curves(exact), curves(back)) <= EXACT  # the lines, arcs and circles, the chains' bulges among them
    approximated = [c for e in sketch.entities.values() if e.type not in ("line", "arc", "circle", "point") for c in curves(_alone(e))]
    gap = worst_gap(approximated, curves(back), samples=200)
    print(f"R12: ellipses, splines and letters {gap:.4f} mm from their polylines")
    assert 0.0 < gap <= R12_POLYLINE
    assert worst_gap(curves(back), curves(sketch), samples=10) <= R12_POLYLINE  # nothing added
    assert not {e.type for e in back.entities.values()} - {"line", "arc", "circle", "point"}  # no ELLIPSE, SPLINE or LWPOLYLINE in R12


def _alone(e) -> Sketch:
    one = Sketch()
    one._add(e)
    return one


def test_the_unit_divides_every_length_and_names_itself_in_insunits(tmp_path):
    sketch = Sketch()
    card_holder(sketch)
    path = tmp_path / "inch.dxf"
    write_dxf(sketch, path, DxfExportOptions(unit="in"))
    doc = ezdxf.readfile(path)
    assert doc.header["$INSUNITS"] == 1
    (outline,) = doc.modelspace().query("LWPOLYLINE")
    assert max(x for x, *_rest in outline.get_points("xy")) == pytest.approx(290 / 25.4, abs=1e-12)
    back, drawing, _count, _path = reread(tmp_path, sketch, unit="in")
    assert drawing.unit == "in" and worst_gap(curves(sketch), curves(back)) <= EXACT


def test_closed_outlines_are_one_polyline_each_and_a_lone_line_is_a_line(tmp_path):
    sketch = Sketch()
    bracket(sketch)
    card_holder(sketch)
    lone = sketch.add_line((0, -20), (40, -20))
    open_chain(sketch)
    found = chains(sketch, [e.id for e in sketch.entities.values() if e.type in ("line", "arc")])
    assert sorted((len(chain), closed) for chain, closed in found) == [(1, False), (3, False), (7, True), (10, True)]
    write_dxf(sketch, tmp_path / "chains.dxf")
    msp = ezdxf.readfile(tmp_path / "chains.dxf").modelspace()
    assert sorted(e.dxftype() for e in msp) == ["LINE", "LWPOLYLINE", "LWPOLYLINE", "LWPOLYLINE"]
    assert sorted(e.closed for e in msp.query("LWPOLYLINE")) == [False, True, True]
    (open_one,) = [e for e in msp.query("LWPOLYLINE") if not e.closed]
    assert [tuple(round(c, 9) for c in p) for p in open_one.get_points("xyb")] == [
        (300, 0, 0),
        (320, 0, round(math.tan(math.pi / 8), 9)),
        (330, 10, 0),
        (330, 30, 0),
    ]
    assert msp.query("LINE")[0].dxf.start.isclose((*sketch.entities[lone.id].start, 0.0))
    write_dxf(sketch, tmp_path / "chains12.dxf", DxfExportOptions(version="R12"))
    assert sorted(e.dxftype() for e in ezdxf.readfile(tmp_path / "chains12.dxf").modelspace()) == ["LINE", "POLYLINE", "POLYLINE", "POLYLINE"]


def test_a_lone_arc_drawn_clockwise_is_a_dxf_arc_and_a_chain_through_one_bulges_the_way_it_runs(tmp_path):
    sketch = Sketch()
    sketch.add_arc((0, 0), 10, math.pi / 2, 0.0)  # stored clockwise: a negative sweep
    first = sketch.add_line((20, 0), (30, 0))
    turn = sketch.add_arc((30, 10), 10, 0.0, -math.pi / 2)  # clockwise from (40, 10) to (30, 0): entered at its end
    last = sketch.add_line((40, 10), (40, 30))
    sketch.add_constraint("coincident", [f"{first.id}.end", f"{turn.id}.end"], badge=False)
    sketch.add_constraint("coincident", [f"{turn.id}.start", f"{last.id}.start"], badge=False)
    write_dxf(sketch, tmp_path / "arcs.dxf")
    msp = ezdxf.readfile(tmp_path / "arcs.dxf").modelspace()
    (arc,) = msp.query("ARC")
    assert (arc.dxf.start_angle, arc.dxf.end_angle) == pytest.approx((0.0, 90.0))  # counter-clockwise, the quarter drawn
    (chain,) = msp.query("LWPOLYLINE")
    assert [round(b, 12) for *_xy, b in chain.get_points("xyb")] == [0.0, round(math.tan(math.pi / 8), 12), 0.0, 0.0]  # a left turn
    back, _drawing, _count, _path = reread(tmp_path, sketch)
    assert worst_gap(curves(sketch), curves(back)) <= EXACT and worst_gap(curves(back), curves(sketch)) <= EXACT


def test_points_and_construction_follow_their_boxes_construction_on_its_own_layer_and_nothing_to_write_is_refused(tmp_path):
    sketch = Sketch()
    polygon(sketch)  # six lines and a construction circle
    sketch.add_point((1.0, 2.0))
    write_dxf(sketch, tmp_path / "all.dxf")
    msp = ezdxf.readfile(tmp_path / "all.dxf").modelspace()
    assert sorted((e.dxftype(), e.dxf.layer) for e in msp) == [("CIRCLE", "Construction"), ("LWPOLYLINE", "0"), ("POINT", "0")]
    write_dxf(sketch, tmp_path / "bare.dxf", DxfExportOptions(points=False, construction=False))
    assert sorted(e.dxftype() for e in ezdxf.readfile(tmp_path / "bare.dxf").modelspace()) == ["LWPOLYLINE"]
    only_construction = Sketch()
    only_construction.add_line((0, 0), (10, 0), "construction")
    with pytest.raises(SketchError, match="Sketch1 has nothing to export with these settings"):
        write_dxf(only_construction, tmp_path / "none.dxf", DxfExportOptions(construction=False), name="Sketch1")
    assert not (tmp_path / "none.dxf").exists()
