"""The worker's side of a large insert and of an Insert dialog's read, run in this process (Phase 2.5 item E28;
``core.sketch.insert_job.run``, ``core.sketch.read_job.run``): the sketches planned, what each refusal says and on which
value, the words after an insert. That a real worker gives the typed command's own design is ``test_insert_job.py``'s.
"""

from __future__ import annotations

from pathlib import Path

import ezdxf
import pytest

from jjcad.core import jobs
from jjcad.core.errors import code_of
from jjcad.core.sketch import carry, insert_job, read_job
from jjcad.core.sketch.imported import ImportedDrawing, ImportFileError
from jjcad.core.sketch.model import Sketch, SketchError
from jjcad.core.sketch.profiles import origin_plane
from jjcad.kernel import shown

XY = {"kind": "origin", "name": "XY"}
FRAME = insert_job.frame_of(origin_plane("XY"))
NO_UNITS = "The selected DXF file does not contain units information. The design's units will be used."


def svg(folder: Path, body: str, name: str = "page.svg") -> str:
    path = folder / name
    path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="100mm" height="100mm" viewBox="0 0 100 100">{body}</svg>', encoding="utf-8")
    return str(path)


def planned(name: str, **also) -> dict:
    return {"name": name, "plane": dict(XY), "frame": FRAME, "options": {}, "layers": None, "per_layer": False, **also}


def run(folder: Path, reader: str, file: str, sketches: list[dict], told: list | None = None, **also) -> dict:
    out = folder / "job"
    out.mkdir(exist_ok=True)
    params = {
        "reader": reader,
        "file": file,
        "values": {},
        "unit": "mm",
        "label": "Insert SVG",
        "reach": ["scale", "x", "y"],
        "sketches": sketches,
        "out_dir": str(out),
    }
    return insert_job.run({**params, **also}, lambda part, words: told.append((part, words)) if told is not None else None)


def test_the_words_after_an_insert_count_the_entities_and_say_the_unit_it_was_read_in():
    drawing = ImportedDrawing("plan.dxf")
    assert insert_job.summary(drawing, 1) == f"Inserted 1 entity from plan.dxf. {NO_UNITS}"
    assert insert_job.summary(drawing, 2, "in") == "Inserted 2 entities from plan.dxf. plan.dxf names no units; it was read in inches."
    assert insert_job.summary(drawing, 0, units_note=False) == "Inserted 0 entities from plan.dxf."


def test_each_sketch_planned_gets_its_layer_and_its_options(tmp_path):
    """Two sketches planned, a layer each, with the options planned; the count is of both."""
    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = 4
    for n in range(2):
        doc.modelspace().add_line((0, n), (10, n), dxfattribs={"layer": "CUT"})
    doc.modelspace().add_circle((50, 50), 5, dxfattribs={"layer": "HOLES"})
    path = tmp_path / "plate.dxf"
    doc.saveas(path)
    told: list[tuple[float | None, str]] = []
    plan = [
        planned("CUT", layers=["CUT"], per_layer=True, options={"grid": False}),
        planned("HOLES", layers=["HOLES"], per_layer=True),
    ]
    answer = run(tmp_path, "dxf", str(path), plan, told, label="Insert DXF")
    assert [(made["name"], made["entities"]) for made in answer["sketches"]] == [("CUT", 2), ("HOLES", 1)]
    assert answer["entities"] == 3 and answer["message"] == "Inserted 3 entities from plate.dxf."
    kept = [carry.read_result(made["folder"])[1] for made in answer["sketches"]]
    assert [params["options"]["grid"] for params in kept] == [False, True]
    assert [[entity["type"] for entity in params["entities"]] for params in kept] == [["line", "line"], ["circle"]]
    assert [part for part, words in told if words == "placing plate.dxf"] == [0.0, 0.5]


@pytest.mark.parametrize("per_layer", [False, True], ids=["one sketch", "a sketch per layer"])
def test_a_layer_gone_from_the_file_since_it_was_ticked_is_refused_in_the_commands_words(tmp_path, per_layer):
    """The file saved over between the dialog's read and the insert's: what is left is never inserted as if it were all."""
    file = layered(tmp_path, 1, 2)
    asked = ["L0", "GONE"]
    plan = [planned(name, layers=[name], per_layer=True) for name in asked] if per_layer else [planned("Sketch1", layers=asked)]
    with pytest.raises(SketchError) as caught:
        run(tmp_path, "dxf", file, plan)
    assert str(caught.value) == "1x2.dxf has no layer GONE with geometry on it"
    assert code_of(caught.value) == "command.params.invalid" and caught.value.error_params == ("layers[1]",)


def test_a_drawing_placed_past_the_reach_is_refused_by_name_and_on_its_values(tmp_path):
    with pytest.raises(SketchError) as caught:
        run(tmp_path, "svg", svg(tmp_path, '<path d="M0 0 L10 0"/>'), [planned("Sketch1")], values={"x": 2e8})
    assert str(caught.value).startswith("Insert SVG was not done, so nothing changed: L1's start lies 199,999,995 mm from the sketch's origin, past the 100 km")
    assert code_of(caught.value) == "sketch.reach" and caught.value.error_params == ("scale", "x", "y")


def test_a_drawing_with_no_geometry_and_one_the_sketch_refuses_are_refused_on_the_file(tmp_path, monkeypatch):
    with pytest.raises(SketchError) as caught:
        run(tmp_path, "svg", svg(tmp_path, "<text>no</text>", "words.svg"), [planned("Sketch1")])
    assert str(caught.value) == "words.svg has no geometry a sketch can hold. Skipped 1 text in words.svg: only sketch geometry is inserted."
    assert code_of(caught.value) == "import.file.invalid" and caught.value.error_params == ("file",)

    def refused(*_a):
        raise SketchError("a curve no sketch holds")

    monkeypatch.setattr(insert_job, "place", refused)
    with pytest.raises(SketchError, match="a curve no sketch holds") as caught:
        run(tmp_path, "svg", svg(tmp_path, '<path d="M0 0 L10 0"/>'), [planned("Sketch1")])
    assert code_of(caught.value) == "sketch.refused" and caught.value.error_params == ("file",)


def test_the_job_solves_as_a_new_features_first_regeneration_and_builds_the_stored_places_of_one_solved_past_the_reach(monkeypatch):
    """``SketchFeature.execute`` with nothing kept: the sides kept, nothing carried in. A solve that went past the
    sketch's reach (item E25) is told in its report, and the geometry built is the stored one."""
    sketch = Sketch()
    sketch.add_line((0.0, 0.0), (10.0, 0.0))
    real, asked = insert_job.solve_sketch, []

    def far(work, **given):
        asked.append(given)
        report = real(work, **given)
        work.entities["L1"].start = (5e8, 0.0)
        report.reach = "L1's start would lie past the reach"
        return report

    monkeypatch.setattr(insert_job, "solve_sketch", far)
    result = insert_job.build("Sketch1", sketch.to_params(), origin_plane("XY"))
    assert result.sketch.entities["L1"].start == (0.0, 0.0) and result.report.reach
    (given,) = asked
    assert given["keep_sides"] is True and given["previous"] is None and given["given"] is None


def test_an_edited_sketch_that_will_not_solve_and_gives_no_words_is_refused_in_the_jobs_own(monkeypatch):
    real = insert_job.solve_sketch

    def failed(work, **given):
        report = real(work, **given)
        report.status, report.message = "failed", ""
        return report

    monkeypatch.setattr(insert_job, "solve_sketch", failed)
    with pytest.raises(SketchError) as caught:
        insert_job.settled(Sketch().to_params())
    assert str(caught.value) == "The sketch does not solve with the drawing in it" and code_of(caught.value) == "sketch.refused"


def test_a_drawing_of_many_small_layers_is_read_into_few_files(tmp_path):
    """Each layer's curves are a block of their own, two hundred blocks to a file: 450 layers of one line each make three
    files, read back layer by layer."""
    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = 4
    for n in range(450):
        doc.modelspace().add_line((0, n), (10, n), dxfattribs={"layer": f"LAYER{n}"})
    path, out = tmp_path / "layers.dxf", tmp_path / "read"
    doc.saveas(path)
    out.mkdir()
    answer = read_job.run({"reader": "dxf", "file": str(path), "out_dir": str(out)}, lambda *_a: None)
    assert [len(block["layers"]) for block in answer["blocks"]] == [200, 200, 50]
    parts: list[float] = []
    drawing = read_job.take(answer, out, parts.append)
    assert list(drawing.lines) == [f"LAYER{n}" for n in range(450)] and all(len(made) == 1 for made in drawing.lines.values())
    assert parts == pytest.approx([1 / 3, 2 / 3, 1.0])


def layered(folder: Path, layers: int, lines: int) -> str:
    """A DXF of ``layers`` layers of ``lines`` lines each, L0 first."""
    doc = ezdxf.new("R2010")
    for n in range(layers):
        for k in range(lines):
            doc.modelspace().add_line((10 * k, n), (10 * k + 5, n), dxfattribs={"layer": f"L{n}"})
    path = folder / f"{layers}x{lines}.dxf"
    doc.saveas(path)
    return str(path)


def read(folder: Path, reader: str, file: str, told: list | None = None) -> tuple[dict, read_job.LargeDrawing]:
    out = folder / f"read-{Path(file).stem}"
    out.mkdir()
    answer = read_job.run({"reader": reader, "file": file, "out_dir": str(out)}, lambda part, words: told.append((part, words)) if told is not None else None)
    return answer, read_job.take(answer, out)


@pytest.mark.parametrize("lines, held", [(5, [2, 2, 2, 2, 2, 2]), (3, [4, 4, 4])], ids=["ten curves exactly", "past ten curves"])
def test_a_file_of_blocks_is_closed_once_it_holds_a_blocks_worth_of_curves(tmp_path, monkeypatch, lines, held):
    """With blocks of ten curves, twelve layers: two layers of five to a file, or four of three, every file counted from
    nothing."""
    monkeypatch.setattr(shown, "BLOCK_CURVES", 10)
    answer, drawing = read(tmp_path, "dxf", layered(tmp_path, 12, lines))
    assert [len(block["layers"]) for block in answer["blocks"]] == held
    assert [name for name, _count in drawing.rows] == [f"L{n}" for n in range(12)] == list(drawing.lines)


def test_the_read_tells_how_far_it_is_and_goes_on_past_a_point_and_a_curve_it_cannot_draw(tmp_path, monkeypatch):
    """Blocks of four curves, one layer of a point and then twelve lines, the sixth of which makes no edge: every other
    line is drawn, and each block is told as it is made, by how many of the file's entities are behind it."""
    doc = ezdxf.new("R2010")
    doc.modelspace().add_point((0, -5))
    for n in range(12):
        doc.modelspace().add_line((0, n), (5, n))
    path = tmp_path / "plan.dxf"
    doc.saveas(path)
    real, seen = read_job.make_edge, []

    def refused(entity, plane):
        seen.append(entity)
        if len(seen) == 6:
            raise SketchError("a curve no sketch holds")
        return real(entity, plane)

    monkeypatch.setattr(read_job, "make_edge", refused)
    monkeypatch.setattr(shown, "BLOCK_CURVES", 4)
    told: list[tuple[float | None, str]] = []
    _answer, drawing = read(tmp_path, "dxf", str(path), told)
    assert len(seen) == 12 and sum(made.EdgeNumber() // 2 for made in drawing.lines["0"]) == 11
    assert drawing.points == {"0": [(0.0, -5.0)]} and drawing.size == 13
    assert told == [(None, "reading plan.dxf"), (5 / 13, "drawing plan.dxf"), (10 / 13, "drawing plan.dxf")]


def test_a_read_refused_says_why_and_keeps_the_readers_own_code(tmp_path, monkeypatch):
    path = svg(tmp_path, '<path d="M0 0 L10 0"/>')
    for error, words, code in (
        (OSError(13, "Permission denied"), "page.svg could not be read (Permission denied)", "import.file.invalid"),
        (OSError("the disk has gone"), "page.svg could not be read (the disk has gone)", "import.file.invalid"),
        (SketchError("no drawing"), "no drawing", "sketch.refused"),
    ):

        def refused(_path, error=error):
            raise error

        monkeypatch.setattr("jjcad.core.sketch.svg.read_svg", refused)
        with pytest.raises(SketchError) as caught:
            read_job.read("svg", path)
        assert str(caught.value) == words and code_of(caught.value) == code and caught.value.error_params == ("file",)
    monkeypatch.undo()
    groups = "".join(f'<g id="g{n}"><use href="#g{n - 1}"/><use href="#g{n - 1}" x="1"/></g>' for n in range(1, 17))
    with pytest.raises(ImportFileError) as refusal:
        read_job.read("svg", svg(tmp_path, f'<defs><path id="g0" d="M0 0 L1 1"/>{groups}</defs><use href="#g16"/>', "fan.svg"))
    assert code_of(refusal.value) == "import.file.too_much" and refusal.value.error_params == ("file",)


def test_a_dialogs_read_by_a_worker_of_its_own_kind_gives_the_drawing_read_here(tmp_path):
    file, out = layered(tmp_path, 2, 3), tmp_path / "out"
    out.mkdir()
    took: list[float] = []
    job = jobs.Jobs().start(
        read_job.KIND,
        {"reader": "dxf", "file": file, "out_dir": str(out)},
        timeout=120,
        cwd=str(out),
        after=lambda job, _report: read_job.take(job.result, out, took.append),
    )
    assert job.wait(120) and job.state == "done", job.snapshot()
    assert job.outcome.rows == [("L0", 3), ("L1", 3)] == read(tmp_path, "dxf", file)[1].rows and job.outcome.name == "2x3.dxf"
    assert took == [1.0] and read_job.LargeDrawing("a", None, None, [], {}, "").points == {}
