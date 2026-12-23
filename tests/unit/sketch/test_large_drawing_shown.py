"""Phase 2.5 item E28: a large sketch made ready to draw as arrays (``core.sketch.shown``, ``kernel.shown``) and a large
file read for its Insert dialog by a worker (``core.sketch.read_job``). With no window: what the arrays hold is what
the sketch shows, style by style; a drawing read and carried back is the drawing the reader gives here; a reader
given a most of its own refuses past it."""

from __future__ import annotations

import pytest
from OCP.Precision import Precision

from jjcad.core.sketch import imported, read_job, shown
from jjcad.core.sketch.display import point_groups
from jjcad.core.sketch.dxf import read_dxf
from jjcad.core.sketch.imported import ImportFileError, drawing_box
from jjcad.core.sketch.model import Circle, Line, Point, Sketch
from jjcad.core.sketch.profiles import build_result, make_edge, origin_plane
from jjcad.core.sketch.solve import solve_sketch
from jjcad.core.sketch.svg import read_svg
from jjcad.kernel import shown as kernel
from tests.unit.sketch.test_import_work_counted import glyph_text

XY = {"kind": "origin", "name": "XY"}


def segments(arrays) -> int:
    return sum(array.EdgeNumber() // 2 for array in arrays)


def mixed(show_points: bool = True, show_profile: bool = True) -> Sketch:
    """A rectangle (a profile), a fixed circle, a construction line, a sketch point and a fixed line's end."""
    sketch = Sketch(dict(XY))
    corners = [(0.0, 0.0), (40.0, 0.0), (40.0, 20.0), (0.0, 20.0)]
    for a, b in zip(corners, corners[1:] + corners[:1], strict=True):
        sketch._add(Line(id=sketch.new_id("line"), start=a, end=b))
    sketch._add(Circle(id=sketch.new_id("circle"), center=(60.0, 10.0), radius=5.0))
    sketch.add_constraint("fix", ["C1"])
    sketch._add(Line(id=sketch.new_id("line"), start=(0.0, 30.0), end=(40.0, 30.0), linetype="construction"))
    sketch._add(Point(id=sketch.new_id("point"), at=(50.0, 30.0)))
    sketch.add_constraint("fix", ["L5.start"])
    sketch.options.update(show_points=show_points, show_profile=show_profile)
    return sketch


def built(sketch: Sketch):
    return build_result("Sketch1", sketch, origin_plane("XY"), solve_sketch(sketch, keep_sides=True))


def test_the_arrays_hold_each_styles_curves_the_points_and_the_profiles_fill():
    arrays = shown.arrays_of(built(mixed()))
    drawn = {style: segments(made) for style, made in arrays.lines.items()}
    assert drawn.pop("fixed") >= 36, "the circle's sides"
    assert drawn == {"under": 4, "under_dashed": 1}
    assert {style: made.VertexNumber() for style, made in arrays.dots.items()} == {"under": 1}
    assert arrays.fixed.VertexNumber() == 1
    assert arrays.free.VertexNumber() == len(mixed().free_endpoints())
    assert sum(made.EdgeNumber() // 3 for made in arrays.fill) >= 2 + 34  # the rectangle's triangles and the circle's


def test_a_sketchs_own_show_options_are_kept():
    arrays = shown.arrays_of(built(mixed(show_points=False, show_profile=False)))
    assert arrays.free is None and arrays.fixed is None and arrays.fill == []
    assert segments(arrays.lines["under"]) == 4


def test_the_dot_of_a_point_fixed_on_construction_geometry_goes_and_comes_with_it():
    result = built(mixed())
    whole = shown.of_result(result)
    for show in (False, True):
        result.sketch.options["show_construction"] = show
        arrays = shown.of_result(result)
        assert (arrays.fixed is not None) is show and arrays.free is not None and arrays.fill is whole.fill


def test_a_worker_meshes_the_profiles_of_every_sketch_shown_or_not():
    """The triangles made in the worker are the ones the app's thread then reads off the faces, when Show Profile is ticked
    later too."""
    for show in (True, False):
        result = built(mixed(show_profile=show))
        assert len(result.profiles) == 2 and not kernel.fill_arrays(result.profiles)
        shown.mesh(result)
        assert kernel.fill_arrays(result.profiles)


def test_a_sketchs_size_is_its_larger_side_wherever_it_stands():
    assert shown.size_of(mixed()) == pytest.approx(65.0, rel=0.01)
    upright = Sketch(dict(XY))
    upright.add_line((1000.0, 2000.0), (1003.0, 2040.0))
    assert shown.size_of(upright) == 40.0 and shown.size_of(Sketch(dict(XY))) == 0.0


def test_the_dots_drawn_over_a_large_sketch_leave_out_the_fixed_ones_its_arrays_hold():
    sketch = mixed()
    assert point_groups(sketch) == {"fixed": ["L5.start"]}
    assert point_groups(sketch, fixed=False) == {}
    assert point_groups(sketch, ["L5.start"]) == {"selected": ["L5.start"]} == point_groups(sketch, ["L5.start"], fixed=False)
    assert point_groups(sketch, ["L1.end"], "L5.start") == {"selected": ["L1.end"], "hover": ["L5.start"]}


def test_a_small_circle_beside_a_long_line_is_as_round_as_one_alone():
    """Decision 77 (b)'s fault, for the arrays: a 0.5 mm circle beside a 6 m line drew as a diamond."""
    plane = origin_plane("XY")
    small = make_edge(Circle(id="C1", center=(0.0, 0.0), radius=0.25), plane)
    long = make_edge(Line(id="L1", start=(0.0, 0.0), end=(6000.0, 0.0)), plane)
    assert segments(kernel.line_arrays([small], 0.5)) >= 36
    assert segments(kernel.line_arrays([small, long], 6000.0)) == 36 + 1


def test_a_sketch_of_circles_on_one_centre_is_meshed_and_drawn_by_their_own_size():
    """A layer that holds one circle has one point, its centre: its size read off the points alone was nothing, the
    kernel refuses to mesh or draw that finely, and the whole of an Insert DXF by layers was refused with it."""
    for radii in ([5.0], [5.0, 8.0]):
        sketch = Sketch(dict(XY))
        for radius in radii:
            sketch.add_circle((50.0, 50.0), radius)
        assert shown.size_of(sketch) == pytest.approx(2 * radii[-1], rel=0.01)
        arrays = shown.arrays_of(built(sketch))
        assert 36 * len(radii) <= segments(arrays.lines["under"]) < 400 * len(radii)
        assert sum(made.EdgeNumber() // 3 for made in arrays.fill) >= 34 * len(radii)


def test_a_drawing_of_next_to_no_size_is_meshed_and_drawn():
    """As finely as the kernel takes, and no finer: a triangle and a circle a hundred thousandth of a millimetre wide."""
    assert kernel.deviation(0.0) == Precision.Confusion_s() and kernel.deviation(1.0) == 1e-4
    sketch, side = Sketch(dict(XY)), 1e-5
    corners = [(0.0, 0.0), (side, 0.0), (0.0, side)]
    for a, b in zip(corners, corners[1:] + corners[:1], strict=True):
        sketch._add(Line(id=sketch.new_id("line"), start=a, end=b))
    arrays = shown.arrays_of(built(sketch))
    assert segments(arrays.lines["under"]) == 3
    assert segments(kernel.line_arrays([make_edge(Circle(id="C1", center=(0.0, 0.0), radius=side), origin_plane("XY"))], 0.0)) >= 4


def test_a_block_at_a_time_and_stopped_at_the_block_that_says_so(monkeypatch):
    monkeypatch.setattr(kernel, "BLOCK_CURVES", 2)
    result, steps = built(mixed()), []
    shown.arrays_of(result, lambda: steps.append(1))
    assert len(steps) >= 4, "the rectangle's four lines alone are two blocks"

    class Stopped(Exception):
        pass

    def stop() -> None:
        raise Stopped

    with pytest.raises(Stopped):
        shown.arrays_of(result, stop)


def carried(tmp_path, reader: str, path) -> read_job.LargeDrawing:
    folder = tmp_path / "job"
    folder.mkdir()
    said: list[tuple[float | None, str]] = []
    answer = read_job.run({"reader": reader, "file": str(path), "out_dir": str(folder)}, lambda p, words: said.append((p, words)))
    assert said[0] == (None, f"reading {path.name}")
    return read_job.take(answer, folder)


def test_a_text_read_by_its_worker_is_the_text_read_here(tmp_path):
    text, pieces = glyph_text(100)
    path = tmp_path / "page.svg"
    path.write_text(text, encoding="utf-8")
    here, there = read_svg(path), carried(tmp_path, "svg", path)
    assert (there.name, there.unit, there.stated_unit, there.size, there.rows) == (here.name, here.unit, here.stated_unit, pieces, here.layer_rows())
    assert there.box() == pytest.approx(drawing_box(here))
    assert there.skipped_message() == here.skipped_message() == ""
    edges = [make_edge(entity, origin_plane("XY")) for entity in here.entities]
    box = drawing_box(here)
    assert segments(there.lines["0"]) == segments(kernel.line_arrays(edges, max(box[2] - box[0], box[3] - box[1]))) > pieces


def test_a_dxfs_layers_come_back_apart(tmp_path):
    import ezdxf

    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = 4
    model = doc.modelspace()
    for n in range(3):
        model.add_line((0, n), (10, n), dxfattribs={"layer": "CUT"})
    model.add_circle((50, 50), 5, dxfattribs={"layer": "HOLES"})
    model.add_point((70, 5), dxfattribs={"layer": "MARKS"})
    model.add_text("no", dxfattribs={"layer": "NOTES"})
    path = tmp_path / "plate.dxf"
    doc.saveas(path)
    here, there = read_dxf(path), carried(tmp_path, "dxf", path)
    assert there.rows == here.layer_rows() == [("CUT", 3), ("HOLES", 1), ("MARKS", 1)]
    assert list(there.lines) == ["CUT", "HOLES"] and segments(there.lines["CUT"]) == 3 and segments(there.lines["HOLES"]) >= 36
    assert there.points == {"MARKS": [(70.0, 5.0)]}
    assert there.box(["CUT"]) == (0.0, 0.0, 10.0, 2.0) and there.box(["HOLES", "MARKS"]) == pytest.approx((45.0, 5.0, 70.0, 55.0))
    assert there.box([]) is None
    assert there.skipped_message() == here.skipped_message() == "Skipped 1 text in plate.dxf: only sketch geometry is inserted."


def test_a_reader_given_a_most_refuses_past_it_and_reads_up_to_it(tmp_path):
    text, pieces = glyph_text(100)
    path = tmp_path / "page.svg"
    path.write_text(text, encoding="utf-8")
    assert read_svg(path, most=imported.EXPANDED_MOST).size == pieces
    with pytest.raises(ImportFileError) as caught:
        read_svg(path, most=500)
    assert caught.value.code == "import.file.too_much"
