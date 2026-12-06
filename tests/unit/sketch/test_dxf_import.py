"""DXF reading (Phase 2 chunk 6 item X3; the SPEC's X3, decisions 159 and 160; Confirm rows DX2 to DX4).

The committed files in ``tests/data`` are written by ``tests/data/make_dxf_fixtures.py`` group code by group code, not
through ezdxf; the spline cases below write theirs with ezdxf into a temporary folder, since only the knot vector or
the weights matter there.
"""

from __future__ import annotations

import math
import os
import time
from collections import Counter
from pathlib import Path

import pytest

from jjcad.core.sketch.dxf import read_dxf
from jjcad.core.sketch.imported import ImportFileError, place
from jjcad.core.sketch.model import Sketch
from jjcad.core.sketch.solve import solve_sketch
from jjcad.core.sketch.transform import Similarity

DATA = Path(__file__).resolve().parents[2] / "data"
RUNNER = bool(os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI"))
OUTPUT = Path(__file__).resolve().parents[3] / "test-output" / "sketch_solve.txt"


@pytest.mark.parametrize(
    ("name", "unit", "types", "layers", "skipped"),
    [
        ("r12_bracket", None, {"line": 6, "arc": 2, "circle": 2, "point": 1}, ["OUTLINE", "HOLES", "DETAIL"], {"text": 1}),
        ("inch_plate", "in", {"line": 4, "circle": 1, "ellipse": 1, "bspline": 1}, ["PLATE", "HOLES"], {"text": 1, "hatch": 1, "SOLID": 1}),
        ("no_units", None, {"arc": 2, "line": 2, "ellipse_arc": 1, "spline": 1}, ["PROFILE", "CURVES"], {"3d": 2}),
        ("block", None, {"circle": 2, "line": 7, "ellipse": 1}, ["PARTS", "CENTRE"], {"text": 1}),
    ],
)
def test_each_committed_dxf_reads_with_its_entity_counts_layers_unit_and_skipped_items(name, unit, types, layers, skipped):
    drawing = read_dxf(DATA / f"{name}.dxf")
    assert dict(Counter(e.type for e in drawing.entities)) == types
    assert drawing.layer_names() == layers and drawing.unit == unit
    assert dict(drawing.skipped) == skipped and drawing.notes == []
    assert all(e.linetype == ("construction" if e.type == "point" else "normal") for e in drawing.entities)  # a point as the Point tool makes it


def test_a_file_only_recover_mode_reads_is_read_and_noted_and_one_it_reads_as_empty_is_refused(tmp_path):
    """X3's review, finding 4: the bracket with its EOF lost reads whole in ezdxf's recover mode, with a note; a copy
    cut short inside its ENTITIES section reads as nothing there, which is a damaged file, not an empty one."""
    drawing = read_dxf(DATA / "damaged.dxf")
    assert dict(Counter(e.type for e in drawing.entities)) == {"line": 6, "arc": 2, "circle": 2, "point": 1}
    assert drawing.notes == ["damaged.dxf is damaged; it was read in recover mode, which repairs what it can."]
    text = (DATA / "r12_bracket.dxf").read_text(encoding="ascii")
    (tmp_path / "cut.dxf").write_text(text[: text.index("CIRCLE")], encoding="ascii")
    with pytest.raises(ImportFileError, match=r"^cut\.dxf could not be read: it is not a DXF file, or it is damaged\.$"):
        read_dxf(tmp_path / "cut.dxf")


def test_a_spline_fit_polyline_brings_its_fitted_vertices_and_never_its_hidden_frame(tmp_path):
    """X3's review, finding 1: PEDIT Spline keeps the frame's control points (vertex flag 16), which AutoCAD hides
    (SPLFRAME 0), beside the fitted vertices (flag 8); only the fitted ones are drawn."""
    import ezdxf

    doc = ezdxf.new("R12")
    polyline = doc.modelspace().add_polyline2d([(0, 0), (10, 10), (20, 0), (30, 10)])
    polyline.dxf.flags = polyline.dxf.flags | 4  # spline-fit vertices added
    for vertex in polyline.vertices:
        vertex.dxf.flags = 16
    fitted = [(0.0, 0.0), (7.0, 5.0), (15.0, 5.0), (23.0, 5.0), (30.0, 10.0)]
    for point in fitted:
        polyline.append_vertex(point, dxfattribs={"flags": 8})
    doc.saveas(tmp_path / "splinefit.dxf")
    drawing = read_dxf(tmp_path / "splinefit.dxf")
    assert [(e.type, e.start, e.end) for e in drawing.entities] == [("line", a, b) for a, b in zip(fitted, fitted[1:])]


def test_a_block_without_attributes_adds_no_text_count_and_a_dropped_entity_inside_a_block_is_counted(tmp_path):
    """X3's review, findings 2 and 3: an INSERT with no attributes counts no text, and a count of nothing is never
    named; an entity ezdxf cannot carry through a block's transform (a multileader under a non-uniform scale) is
    counted by its name, as it is in model space."""
    import ezdxf
    from ezdxf.math import Vec2
    from ezdxf.render.mleader import ConnectionSide

    doc = ezdxf.new("R2010")
    block = doc.blocks.new("TAG")
    block.add_line((0, 0), (10, 0))
    leader = block.add_multileader_mtext("Standard")
    leader.set_content("M6")
    leader.add_leader_line(ConnectionSide.left, [Vec2(-5, -5)])
    leader.build(insert=Vec2(0, 0))
    msp = doc.modelspace()
    msp.add_blockref("TAG", (0, 0))
    msp.add_blockref("TAG", (0, 50), dxfattribs={"xscale": 2, "yscale": 1})
    hatch = msp.add_hatch()
    hatch.paths.add_polyline_path([(0, 0), (1, 0), (1, 1)])
    doc.saveas(tmp_path / "tag.dxf")
    drawing = read_dxf(tmp_path / "tag.dxf")
    assert [e.type for e in drawing.entities] == ["line", "line"]
    assert dict(drawing.skipped) == {"MULTILEADER": 2, "hatch": 1}  # the plain insert copies its multileader out; the stretched one cannot
    assert drawing.skipped_message() == "Skipped 2 MULTILEADER entities and 1 hatch in tag.dxf: only sketch geometry is inserted."


def test_an_array_insert_explodes_every_copy(tmp_path):
    import ezdxf

    doc = ezdxf.new("R2010")
    doc.blocks.new("DOT").add_circle((0, 0), 1)
    ref = doc.modelspace().add_blockref("DOT", (10, 20))
    ref.dxf.column_count, ref.dxf.row_count, ref.dxf.column_spacing, ref.dxf.row_spacing = 3, 2, 5.0, 7.0
    doc.saveas(tmp_path / "array.dxf")
    centres = sorted(e.center for e in read_dxf(tmp_path / "array.dxf").entities)
    assert centres == sorted((10.0 + 5 * i, 20.0 + 7 * j) for i in range(3) for j in range(2))


def test_a_polyline_drawn_with_the_extrusion_down_at_an_elevation_lands_mirrored_and_one_in_a_tilted_plane_is_skipped_whole(tmp_path):
    import ezdxf

    doc = ezdxf.new("R2010")
    msp = doc.modelspace()
    msp.add_lwpolyline([(0, 0, 1.0), (10, 0, 0.0)], format="xyb", dxfattribs={"extrusion": (0, 0, -1), "elevation": 5.0})
    msp.add_lwpolyline([(0, 0), (10, 0), (10, 10), (0, 10)], close=True, dxfattribs={"extrusion": (0, -1, 0), "layer": "TILTED"})
    doc.saveas(tmp_path / "mirrored.dxf")
    drawing = read_dxf(tmp_path / "mirrored.dxf")
    (arc,) = drawing.entities  # the tilted rectangle's two level sides are not imported on their own
    # OCS (0, 0) to (10, 0), a bulge of 1 (the half turn below the chord), seen from below: through (-5, -5) in XY
    assert arc.type == "arc" and arc.center == pytest.approx((-5.0, 0.0)) and arc.radius == pytest.approx(5.0)
    mid = (arc.start_angle + arc.end_angle) / 2
    assert (arc.center[0] + 5 * math.cos(mid), arc.center[1] + 5 * math.sin(mid)) == pytest.approx((-5.0, -5.0))
    assert dict(drawing.skipped) == {"3d": 1}


def test_an_ellipse_whose_ratio_is_above_1_turns_its_axes_and_keeps_its_ends(tmp_path):
    """The file's major axis (2, 0) with a ratio of 2: the real major axis is (0, 4); the arc from 0 to 90 degrees of
    the file's parameter still runs from (2, 0) to (0, 4)."""
    from tests.data.make_dxf_fixtures import entities, entity, header

    text = header("AC1015", 4) + entities(
        entity("ELLIPSE", "0", "AcDbEllipse", (10, 0.0), (20, 0.0), (30, 0.0), (11, 2.0), (21, 0.0), (31, 0.0), (40, 2.0), (41, 0.0), (42, math.pi / 2))
    )
    (tmp_path / "tall.dxf").write_text(text, encoding="ascii")
    (oval,) = read_dxf(tmp_path / "tall.dxf").entities
    assert oval.type == "ellipse_arc" and (oval.major, oval.minor) == pytest.approx((4.0, 2.0)) and oval.angle == pytest.approx(math.pi / 2)
    assert oval.start == pytest.approx((2.0, 0.0), abs=1e-12) and oval.end == pytest.approx((0.0, 4.0), abs=1e-12)


def test_a_fit_spline_leaves_its_ends_along_the_file_s_tangents(tmp_path):
    import ezdxf

    doc = ezdxf.new("R2010")
    spline = doc.modelspace().add_spline([(0, 0), (10, 10), (20, 0), (30, 10)])
    spline.dxf.start_tangent, spline.dxf.end_tangent = (0, 1, 0), (1, 0, 0)
    doc.saveas(tmp_path / "tangents.dxf")
    (made,) = read_dxf(tmp_path / "tangents.dxf").entities
    assert made.type == "spline"
    (x0, y0), (x1, y1) = made.poles[0], made.poles[1]
    (xa, ya), (xb, yb) = made.poles[-2], made.poles[-1]
    assert abs(x1 - x0) < 1e-9 and y1 > y0  # leaving straight up
    assert abs(yb - ya) < 1e-9 and xb > xa  # arriving heading along +X


def test_the_skipped_items_are_named_in_one_plain_sentence():
    assert read_dxf(DATA / "inch_plate.dxf").skipped_message() == (
        "Skipped 1 hatch, 1 text and 1 SOLID entity in inch_plate.dxf: only sketch geometry is inserted."
    )
    assert read_dxf(DATA / "no_units.dxf").skipped_message() == "Skipped 2 3D objects in no_units.dxf: only sketch geometry is inserted."


def test_a_polyline_bulge_becomes_the_arc_it_stands_for():
    """The bracket's inner corner: a bulge of -tan(22.5 degrees) from (15, 10) to (10, 15) is a clockwise quarter
    turn about (15, 15), so the sketch's counter-clockwise arc runs from 180 to 270 degrees."""
    drawing = read_dxf(DATA / "r12_bracket.dxf")
    fillet = next(e for e, layer in zip(drawing.entities, drawing.layers) if e.type == "arc" and layer == "OUTLINE")
    assert fillet.center == pytest.approx((15.0, 15.0), abs=1e-12) and fillet.radius == pytest.approx(5.0, abs=1e-12)
    assert (fillet.start_angle, fillet.end_angle) == pytest.approx((math.pi, 1.5 * math.pi), abs=1e-12)


def test_an_arc_and_an_ellipse_drawn_with_the_extrusion_down_land_where_autocad_draws_them():
    drawing = read_dxf(DATA / "no_units.dxf")
    bulge, _line, arc = drawing.entities[:3]
    assert bulge.center == pytest.approx((10.0, 0.0)) and bulge.radius == pytest.approx(10.0)
    assert (bulge.start_angle, bulge.end_angle) == pytest.approx((math.pi, 2 * math.pi))  # a bulge of 1: the half turn below its chord
    # OCS centre (10, 30), 0 to 90 degrees, seen from below: centred at (-10, 30), from 90 to 180 degrees counter-clockwise in XY
    assert arc.center == pytest.approx((-10.0, 30.0)) and (arc.start_angle, arc.end_angle) == pytest.approx((math.pi / 2, math.pi))
    half = drawing.entities[3]
    assert half.type == "ellipse_arc" and half.center == pytest.approx((40.0, 0.0)) and (half.major, half.minor) == pytest.approx((8.0, 4.0))
    assert half.at((half.start_param + half.end_param) / 2) == pytest.approx((40.0, -4.0), abs=1e-12)  # the lower half


def test_blocks_are_exploded_with_their_insertion_point_scale_and_rotation_and_layer_0_takes_the_reference_s_layer():
    drawing = read_dxf(DATA / "block.dxf")
    by = list(zip(drawing.entities, drawing.layers))
    circles = [(e, layer) for e, layer in by if e.type == "circle"]
    assert [(e.center, e.radius, layer) for e, layer in circles][0] == ((10.0, 10.0), 3.0, "PARTS")
    nested, layer = circles[1]  # HOLE inside TAB: (0, 5) scaled 1.5 and turned 45 degrees, then moved to (0, 50)
    assert nested.center == pytest.approx((-7.5 * math.sin(math.pi / 4), 50 + 7.5 * math.cos(math.pi / 4))) and nested.radius == pytest.approx(4.5)
    assert layer == "PARTS"  # layer 0 in HOLE, inserted on layer 0 in TAB, inserted on PARTS
    ((oval, oval_layer),) = [(e, layer) for e, layer in by if e.type == "ellipse"]  # scaled 2 by 1 and turned 90 degrees
    assert oval.center == pytest.approx((30.0, 10.0)) and (oval.major, oval.minor) == pytest.approx((6.0, 3.0)) and oval_layer == "PARTS"
    assert oval.angle == pytest.approx(math.pi / 2)
    assert {layer for e, layer in by if e.type == "line" and layer != "PARTS"} == {"CENTRE"}  # the centre lines keep their own layer


def test_a_malformed_file_is_refused_in_one_plain_sentence_naming_it():
    with pytest.raises(ImportFileError) as caught:
        read_dxf(DATA / "malformed.dxf")
    assert str(caught.value) == "malformed.dxf could not be read: it is not a DXF file, or it is damaged."
    with pytest.raises(ImportFileError, match="does not exist"):
        read_dxf(DATA / "no such file.dxf")


def test_an_unclamped_spline_is_clamped_onto_the_same_curve(tmp_path):
    import ezdxf

    doc = ezdxf.new("R2010")
    poles = [(0, 0), (10, 20), (20, 0), (30, 20), (40, 0), (50, 20)]
    knots = [float(k) for k in range(len(poles) + 4)]  # uniform and unclamped: the curve does not start on a pole
    doc.modelspace().add_open_spline(poles, degree=3, knots=knots)
    doc.saveas(tmp_path / "unclamped.dxf")
    (spline,) = read_dxf(tmp_path / "unclamped.dxf").entities
    tool = ezdxf.math.BSpline(poles, order=4, knots=knots)
    assert spline.type == "bspline" and spline.mults[0] == spline.mults[-1] == 4  # clamped: its first and last poles are its ends
    assert spline.poles[0] == pytest.approx(tuple(tool.point(3.0))[:2], abs=1e-9) and spline.poles[-1] == pytest.approx(tuple(tool.point(6.0))[:2], abs=1e-9)
    curve = _curve(spline)
    for i in range(31):  # the same curve: its points at the same parameters
        u = 3.0 + 3.0 * i / 30
        assert curve.Value(u).Coord() == pytest.approx(tuple(tool.point(u))[:2], abs=1e-9)


def test_a_rational_spline_is_approximated_within_a_millionth_of_a_millimetre(tmp_path):
    import ezdxf

    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = 4
    doc.modelspace().add_rational_spline([(0, 0), (10, 10), (20, 0)], weights=[1.0, math.sqrt(0.5), 1.0], degree=2)  # a quarter circle
    doc.saveas(tmp_path / "rational.dxf")
    drawing = read_dxf(tmp_path / "rational.dxf")
    (spline,) = drawing.entities
    assert spline.type == "bspline" and drawing.notes == ["1 rational spline approximated within 0.000001 mm."]
    curve = _curve(spline)
    centre, radius = (10.0, -10.0), math.hypot(10, 10)  # the weight cos(45 degrees) makes the quarter circle about (10, -10) tangent to both legs
    gaps = [
        abs(math.dist(curve.Value(curve.FirstParameter() + (curve.LastParameter() - curve.FirstParameter()) * i / 400).Coord(), centre) - radius)
        for i in range(401)
    ]
    assert max(gaps) <= 1e-6, max(gaps)


def _curve(spline):
    from jjcad.core.sketch.splines import curve2d

    return curve2d(spline.poles, spline.knots, spline.mults, spline.degree, False)


def test_placed_geometry_is_fixed_its_ends_joined_without_badges_and_the_sketch_fully_constrained():
    """Confirm rows DX2 and DX3: each entity gets a Fix; the bracket outline's 14 ends meet in 7 points, each joined by
    one badge-less coincident; nothing is free and the sketch solves with no degree of freedom."""
    drawing = read_dxf(DATA / "r12_bracket.dxf")
    sketch = Sketch()
    made = place(sketch, drawing, Similarity())
    assert len(made) == 11 and len(sketch.entities) == 11
    fixes = [c for c in sketch.constraints.values() if c.type == "fix"]
    joints = [c for c in sketch.constraints.values() if c.type == "coincident"]
    assert sorted(c.refs[0] for c in fixes) == sorted(made)
    assert len(joints) == 7 and not any(c.badge for c in joints)
    outline = made[:7]
    assert not [ref for ref in sketch.free_endpoints() if ref.split(".")[0] in outline]
    report = solve_sketch(sketch)
    assert report.status == "ok" and report.dof == 0 and report.fully_constrained


def test_the_unit_and_the_distances_place_the_drawing_in_millimetres_from_the_sketch_origin():
    """The inch plate at 25.4 mm to the inch, moved 10 mm along X and -5 along Y: the DXF origin lands at (10, -5)."""
    drawing = read_dxf(DATA / "inch_plate.dxf")
    sketch = Sketch()
    place(sketch, drawing, Similarity(25.4, 0.0, False, (10.0, -5.0)), layers=["PLATE"])
    lines = [e for e in sketch.entities.values() if e.type == "line"]
    assert len(sketch.entities) == 5 and not any(e.type == "circle" for e in sketch.entities.values())  # HOLES left out
    assert lines[0].start == pytest.approx((10.0, -5.0)) and lines[1].end == pytest.approx((10.0 + 50.8, -5.0 + 25.4))


@pytest.mark.timing
def test_a_large_import_joins_its_ends_inside_the_limit(tmp_path):
    """8,000 segments end to end, the largest of X1's spike (S115): with the join searching a list of every first end
    the read and placement took 2,972 ms here; with the grid about 200 ms. Timed together, the better of two passes."""
    import ezdxf

    doc = ezdxf.new("R2010")
    n = 8000
    points = [(100 * math.cos(2 * math.pi * i / n), 100 * math.sin(2 * math.pi * i / n)) for i in range(n)]
    doc.modelspace().add_lwpolyline(points, close=True)
    doc.saveas(tmp_path / "large.dxf")
    limit = 6.0 if RUNNER else 1.5
    times = []
    for _ in range(2):
        t0 = time.perf_counter()
        sketch = Sketch()
        place(sketch, read_dxf(tmp_path / "large.dxf"), Similarity())
        times.append(time.perf_counter() - t0)
    joints = sum(1 for c in sketch.constraints.values() if c.type == "coincident")
    line = f"DXF import of {n} segments end to end: read and placed in {min(times) * 1000:.0f} ms, the better of 2 (the slower {max(times) * 1000:.0f} ms; {'runner' if RUNNER else 'PC'} tier, limit {limit:.1f} s)"
    print(line)
    OUTPUT.parent.mkdir(exist_ok=True)
    with OUTPUT.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")
    assert joints == n and not sketch.free_endpoints()
    assert min(times) <= limit, line
