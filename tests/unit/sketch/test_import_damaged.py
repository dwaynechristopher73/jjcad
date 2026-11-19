"""Phase 2.5 item E20 (a): what the DXF and SVG importers do with the damage the fuzz found (``tests/fuzzing.py``):
a number that is no drawing's is its entity skipped and counted, an entity ezdxf cannot make sense of is skipped whole,
and an XML encoding Python does not know is the importer's own refusal."""

from __future__ import annotations

import pytest

from jjcad.core.sketch import dxf
from jjcad.core.sketch.dxf import read_dxf
from jjcad.core.errors import error_of
from jjcad.core.sketch import svg
from jjcad.core.sketch.imported import LARGEST, ImportedDrawing, ImportFileError, drawable
from jjcad.core.sketch.model import Line
from jjcad.core.sketch.svg import read_svg


def a_dxf(tmp_path, *entities: str):
    path = tmp_path / "plate.dxf"
    path.write_text("0\nSECTION\n2\nENTITIES\n" + "".join(entities) + "0\nENDSEC\n0\nEOF\n", encoding="ascii")
    return path


def a_line(x0, y0, x1, y1) -> str:
    return f"0\nLINE\n8\n0\n10\n{x0}\n20\n{y0}\n11\n{x1}\n21\n{y1}\n"


@pytest.mark.parametrize("number", ["1e999", "-1e999", "nan", "1e300"])
def test_a_dxf_line_with_a_number_no_drawing_has_is_skipped_and_counted(tmp_path, number):
    drawing = read_dxf(a_dxf(tmp_path, a_line(0, 0, 10, 0), a_line(0, 5, number, 5), a_line(0, 9, 10, 9)))
    assert [(e.start, e.end) for e in drawing.entities] == [((0.0, 0.0), (10.0, 0.0)), ((0.0, 9.0), (10.0, 9.0))]
    assert drawing.skipped_message() == "Skipped 1 damaged entity in plate.dxf: only sketch geometry is inserted."


def test_an_svg_shape_with_a_number_no_drawing_has_is_skipped_and_counted(tmp_path):
    path = tmp_path / "flag.svg"
    path.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="100mm" height="100mm" viewBox="0 0 100 100">'
        '<line x1="0" y1="0" x2="10" y2="0"/><line x1="0" y1="5" x2="1e999" y2="5"/><circle cx="1e999" cy="5" r="2"/></svg>',
        encoding="utf-8",
    )
    drawing = read_svg(path)
    assert len(drawing.entities) == 1 and drawing.entities[0].end == pytest.approx((10.0, 0.0))
    assert drawing.skipped_message() == "Skipped 2 damaged elements in flag.svg: only sketch geometry is inserted."


def test_an_entity_ezdxf_cannot_make_sense_of_is_skipped_whole(monkeypatch):
    """A polyline whose third vertex is damaged is never left as its first two sides."""
    reader = dxf._Reader("plate.dxf")
    reader.drawing.add(Line("", start=(0.0, 0.0), end=(1.0, 0.0)), "0")
    reader.skip("text")
    reader.approximated.append(1e-7)

    def walk(self, entity, block_layer=None):
        self.drawing.add(Line("", start=(0.0, 0.0), end=(5.0, 0.0)), "0")
        self.skip("small")
        self.approximated.append(2e-7)  # a rational spline inside the damaged entity (a block's)
        self.drawing.add(Line("", start=(5.0, 0.0), end=(5.0, 5.0)), "0")
        raise AttributeError("'NoneType' object has no attribute 'x'")  # ezdxf's own, on the kept file 0f4546167a8f5bc1.dxf

    monkeypatch.setattr(dxf._Reader, "walk", walk)
    reader.whole(object())
    drawing: ImportedDrawing = reader.drawing
    assert len(drawing.entities) == 1 and len(drawing.layers) == 1, "the damaged entity's first sides were kept"
    assert dict(drawing.skipped) == {"text": 1, "damaged": 1}
    assert reader.approximated == [1e-7], "a spline of the dropped entity is still counted as approximated"
    reader.whole(object())  # and a second one is counted too
    assert len(drawing.entities) == 1 and dict(drawing.skipped) == {"text": 1, "damaged": 2}


def test_an_svg_in_an_encoding_python_does_not_know_is_refused_in_the_importers_words(tmp_path):
    path = tmp_path / "odd.svg"
    path.write_bytes(b'<?xml version="1.0" encoding="UTF-99"?><svg xmlns="http://www.w3.org/2000/svg"/>')
    with pytest.raises(ImportFileError) as refused:
        read_svg(path)
    assert str(refused.value) == "odd.svg could not be read: it is not an SVG file, or it is damaged."


def test_a_number_is_a_drawings_up_to_the_limit_and_not_past_it():
    assert LARGEST == 1e15
    assert drawable(Line("", start=(0.0, 0.0), end=(LARGEST, -LARGEST))), "a coordinate at the limit itself is a drawing's"
    assert not drawable(Line("", start=(0.0, 0.0), end=(LARGEST * 1.5, 0.0)))
    assert not drawable(Line("", start=(0.0, float("nan")), end=(1.0, 0.0))) and not drawable(Line("", start=(float("-inf"), 0.0), end=(1.0, 0.0)))


def test_whatever_else_a_damaged_dxf_makes_of_the_reader_is_the_importers_refusal(tmp_path, monkeypatch):
    def whole(self, entity):
        raise RecursionError("maximum recursion depth exceeded")

    monkeypatch.setattr(dxf._Reader, "whole", whole)
    with pytest.raises(ImportFileError) as refused:
        read_dxf(a_dxf(tmp_path, a_line(0, 0, 10, 0)))
    assert str(refused.value) == "plate.dxf could not be read: it is not a DXF file, or it is damaged."
    error = error_of(refused.value)
    assert error.code == "import.file.invalid" and error.detail == "RecursionError: maximum recursion depth exceeded"


def test_whatever_else_a_damaged_svg_makes_of_the_reader_is_the_importers_refusal(tmp_path, monkeypatch):
    def walk(self, el, m, layer, depth=0):
        raise RecursionError("maximum recursion depth exceeded")

    monkeypatch.setattr(svg._Reader, "walk", walk)
    path = tmp_path / "flag.svg"
    path.write_text('<svg xmlns="http://www.w3.org/2000/svg"><line x1="0" y1="0" x2="10" y2="0"/></svg>', encoding="utf-8")
    with pytest.raises(ImportFileError) as refused:
        read_svg(path)
    assert str(refused.value) == "flag.svg could not be read: it is not an SVG file, or it is damaged."
    error = error_of(refused.value)
    assert error.code == "import.file.invalid" and error.detail == "RecursionError: maximum recursion depth exceeded"
