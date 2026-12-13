"""Phase 2.5 item E15: a crafted SVG or DXF cannot stall or exhaust the app (S134 note 5, S135 note 5, S141 note 2).

- ``use`` and a block reference draw a piece again wherever they stand: a file whose references would draw past
  ``imported.EXPANDED_MOST`` is refused in one sentence with the count, within a second, nothing of it read; a
  thousand copies of one piece are an ordinary drawing and are read.
- An internal entity named many times grows a file under expat, whose own guard starts past 8 MiB: a file grown a
  hundredfold is refused well below that; Illustrator's entities, which each hold a namespace's address, are read.
- A short arc of a large radius written by Export SVG reads back with its centre within ``svg_export.CENTRE_MM``.
"""

from __future__ import annotations

import math
from pathlib import Path
import time

import ezdxf
import pytest

from jjcad.api import state_dump
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry as global_registry
from jjcad.core.session import Session
from jjcad.core.sketch import imported, svg
from jjcad.core.sketch.dxf import read_dxf
from jjcad.core.sketch.imported import EXPANDED_MOST, ImportFileError
from jjcad.core.sketch.model import Arc, Line, Sketch
from jjcad.core.sketch.svg import read_svg
from jjcad.core.sketch.svg_export import CENTRE_MM, svg_text

HEAD = '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="100mm" height="100mm" viewBox="0 0 100 100">'
WITHIN_S = 1.0  # the SPEC's second
STARTS = (0.2, 0.7, 1.1, 1.9, 2.3, 3.3, 4.0, 5.1)  # where a short arc starts, radians: the chain tests' ways round
DATA = Path(__file__).resolve().parents[2] / "data"


@pytest.fixture
def session():
    global_registry.clear()
    manager = PluginManager(global_registry)
    manager.discover_builtin()
    yield Session(global_registry)
    manager.unload_all()
    global_registry.clear()


def doubling_svg(levels: int, piece: str = '<path id="g0" d="M0 0 L1 1"/>') -> str:
    """A piece drawn twice by a group, that group twice by the next: ``2 ** levels`` copies from a few bytes a level."""
    groups = "".join(f'<g id="g{n}"><use xlink:href="#g{n - 1}"/><use xlink:href="#g{n - 1}" x="1"/></g>' for n in range(1, levels + 1))
    return f'{HEAD}<defs>{piece}{groups}</defs><use xlink:href="#g{levels}"/></svg>'


def doubling_dxf(path, levels: int) -> None:
    """A block of one line, a block of two references to it, and so on: ``2 ** levels`` lines from one reference."""
    doc = ezdxf.new("R2010")
    doc.blocks.new("B0").add_line((0, 0), (1, 1))
    for n in range(1, levels + 1):
        block = doc.blocks.new(f"B{n}")
        block.add_blockref(f"B{n - 1}", (0, 0))
        block.add_blockref(f"B{n - 1}", (1, 0))
    doc.modelspace().add_blockref(f"B{levels}", (0, 0))
    doc.saveas(path)


def refusal(read, path) -> tuple[str, float, float]:
    """The refusal's words for ``path`` and the time it took: the faster of two reads (decision 168), and the slower."""
    took, words = [], ""
    for _ in range(2):
        began = time.perf_counter()
        with pytest.raises(ImportFileError) as caught:
            read(path)
        took.append(time.perf_counter() - began)
        words = str(caught.value)
    return words, min(took), max(took)


def one_sentence(words: str) -> bool:
    return words.endswith(".") and ". " not in words.split(": ", 1)[-1]


@pytest.mark.timing
def test_an_svg_whose_nested_use_passes_the_most_is_refused_in_one_sentence_within_a_second(tmp_path):
    path = tmp_path / "doubling.svg"
    path.write_text(doubling_svg(16), encoding="utf-8")  # 65,536 copies from 1,297 bytes: read whole in 0.67 s before the item
    assert path.stat().st_size < 1500
    words, fastest, slowest = refusal(read_svg, path)
    print(f"\nSVG, 16 levels of two refused in {fastest * 1000:.1f} ms (the slower of two {slowest * 1000:.1f} ms); limit {WITHIN_S * 1000:.0f} ms")
    assert words == f"doubling.svg was not read: its use elements would draw more than {EXPANDED_MOST:,} pieces, the most JJ CAD reads that way from one file."
    assert one_sentence(words) and f"{EXPANDED_MOST:,}" in words
    assert fastest < WITHIN_S, f"the refusal took {fastest:.2f} s"


def test_a_use_fan_out_of_what_draws_nothing_is_refused_too(tmp_path):
    """Twenty-one levels of two of a text: nothing is drawn, and two million walks of it took 6 s (thirty levels,
    a thousand million, would never end)."""
    path = tmp_path / "nothing.svg"
    path.write_text(doubling_svg(21, '<text id="g0">a</text>'), encoding="utf-8")
    with pytest.raises(ImportFileError) as caught:
        read_svg(path)
    assert (
        str(caught.value)
        == "nothing.svg was not read: its use elements would read more than 1,000,000 characters of it again, drawn or not, the most JJ CAD follows in one file."
    )
    assert caught.value.code == "import.file.too_much" and one_sentence(str(caught.value))


def test_a_thousand_copies_of_one_path_are_still_read(tmp_path):
    path = tmp_path / "thousand.svg"
    copies = "".join(f'<use xlink:href="#a" x="{i}"/>' for i in range(1000))
    path.write_text(f'{HEAD}<defs><path id="a" d="M0 0 C1 1 2 1 3 0"/></defs>{copies}</svg>', encoding="utf-8")
    drawing = read_svg(path)
    assert len(drawing.entities) == 1000 and not drawing.skipped


def test_a_drawing_that_holds_more_than_the_most_outright_is_read(tmp_path):
    """The most is of what references draw: a file's own lines are bounded by its size."""
    path = tmp_path / "plain.svg"
    path.write_text(HEAD + '<path d="M0 0' + "".join(f" L{i % 100 + 1} {i // 100 + 1}" for i in range(EXPANDED_MOST + 500)) + '"/></svg>', encoding="utf-8")
    assert len(read_svg(path).entities) == EXPANDED_MOST + 500


@pytest.mark.timing
def test_a_dxf_whose_nested_blocks_pass_the_most_is_refused_with_its_count_within_a_second(tmp_path):
    path = tmp_path / "doubling.dxf"
    doubling_dxf(path, 16)  # 65,536 lines from one reference: read whole in 3.2 s before the item
    words, fastest, slowest = refusal(read_dxf, path)
    print(f"\nDXF, 16 levels of two refused in {fastest * 1000:.1f} ms (the slower of two {slowest * 1000:.1f} ms); limit {WITHIN_S * 1000:.0f} ms")
    assert (
        words
        == f"doubling.dxf was not read: its block references ask for 65,536 pieces, each entity counted by its points or its size in the file and each reference at least once, more than the {EXPANDED_MOST:,} JJ CAD reads that way from one file."
    )
    assert one_sentence(words)
    assert fastest < WITHIN_S, f"the refusal took {fastest:.2f} s"


@pytest.mark.timing
def test_one_minsert_of_a_million_is_refused_within_a_second(tmp_path):
    doc = ezdxf.new("R2010")
    doc.blocks.new("M").add_line((0, 0), (1, 1))
    ref = doc.modelspace().add_blockref("M", (0, 0))
    ref.dxf.row_count, ref.dxf.column_count, ref.dxf.row_spacing, ref.dxf.column_spacing = 1000, 1000, 2, 2  # read whole in 20 s before the item
    path = tmp_path / "minsert.dxf"
    doc.saveas(path)
    words, fastest, _slowest = refusal(read_dxf, path)
    assert "its block references ask for 1,000,000 pieces" in words and one_sentence(words)
    assert fastest < WITHIN_S, f"the refusal took {fastest:.2f} s"


def test_a_block_that_holds_itself_is_refused(tmp_path):
    doc = ezdxf.new("R2010")
    block = doc.blocks.new("LOOP")
    block.add_line((0, 0), (1, 1))
    block.add_blockref("LOOP", (1, 0))
    block.add_blockref("LOOP", (0, 1))
    doc.modelspace().add_blockref("LOOP", (0, 0))
    path = tmp_path / "loop.dxf"
    doc.saveas(path)
    with pytest.raises(ImportFileError) as caught:
        read_dxf(path)
    assert str(caught.value) == "loop.dxf was not read: a block in it holds itself, so its drawing has no end."


def test_a_thousand_block_references_and_a_small_array_are_still_read(tmp_path):
    doc = ezdxf.new("R2010")
    block = doc.blocks.new("B")
    block.add_line((0, 0), (1, 1))
    block.add_lwpolyline([(0, 0), (1, 0), (1, 1)])
    space = doc.modelspace()
    for i in range(1000):
        space.add_blockref("B", (i, 0))
    ref = space.add_blockref("B", (0, 50))
    ref.dxf.row_count, ref.dxf.column_count, ref.dxf.row_spacing, ref.dxf.column_spacing = 10, 10, 2, 2
    path = tmp_path / "thousand.dxf"
    doc.saveas(path)
    assert len(read_dxf(path).entities) == 1100 * 3  # a line and the polyline's two sides, each time


def grown_svg(lines_in_one: int, times: int) -> str:
    """An entity of ``lines_in_one`` lines named ``times`` times: the file grows under expat by about their product
    over its own size."""
    line = "<line x1='0' y1='0' x2='1' y2='1'/>"
    return f'<!DOCTYPE svg [<!ENTITY a "{line * lines_in_one}">]>{HEAD}{"&a;" * times}</svg>'


def test_a_file_growing_a_hundredfold_under_expat_is_refused_far_below_eight_mebibytes(tmp_path):
    text = grown_svg(100, 400)  # 40,000 lines from some 5 KiB: 1.4 MiB built, far below where expat's own guard starts
    path = tmp_path / "grown.svg"
    path.write_text(text, encoding="utf-8")
    grown = 400 * 100 * len("<line x1='0' y1='0' x2='1' y2='1'/>")
    assert grown >= 100 * len(text) and grown < 8 * 1024 * 1024
    with pytest.raises(ImportFileError) as caught:
        read_svg(path)
    assert str(caught.value) == "grown.svg was not read: its entities grow it past 10 times its own size, which no drawing needs."


def test_entities_ten_deep_that_would_give_two_hundred_thousand_lines_are_refused(tmp_path):
    """S135 note 5's file: tens of tens of a line from 406 bytes, read whole in 1.3 s before the item."""
    line, names = "<line x1='0' y1='0' x2='1' y2='1'/>", "abcdef"
    decls = [f'<!ENTITY a "{line}">'] + [f'<!ENTITY {names[i]} "{("&" + names[i - 1] + ";") * 10}">' for i in range(1, 6)]
    path = tmp_path / "tens.svg"
    path.write_text(f"<!DOCTYPE svg [{''.join(decls)}]>{HEAD}&f;&f;</svg>", encoding="utf-8")
    assert path.stat().st_size < 450
    with pytest.raises(ImportFileError, match="its entities grow it past 10 times its own size"):
        read_svg(path)


def test_illustrator_s_namespace_entities_and_a_short_entity_of_text_are_read(tmp_path):
    path = tmp_path / "illustrator.svg"
    path.write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE svg [\n<!ENTITY ns_svg "http://www.w3.org/2000/svg">\n<!ENTITY ns_xlink "http://www.w3.org/1999/xlink">\n'
        "<!ENTITY ns_extend \"http://ns.adobe.com/Extensibility/1.0/\">\n<!ENTITY two \"<line x1='0' y1='0' x2='5' y2='5'/><line x1='5' y1='5' x2='9' y2='5'/>\">\n]>\n"
        '<svg xmlns="&ns_svg;" xmlns:xlink="&ns_xlink;" xmlns:x="&ns_extend;" width="10mm" height="10mm" viewBox="0 0 10 10"><path d="M0 0 L5 5"/>&two;&two;&two;</svg>',
        encoding="utf-8",
    )
    assert len(read_svg(path).entities) == 7


def test_the_constants_say_what_the_sentences_say():
    assert imported.EXPANDED_MOST == 20_000 and svg.GROWN_TIMES == 10


def test_each_refusal_carries_the_code_of_a_file_that_asks_too_much_through_the_typed_commands_too(tmp_path, session):
    """A damaged file is ``import.file.invalid``; these are whole files JJ CAD will not take, told apart by their code."""
    fan, grown, blocks = tmp_path / "fan.svg", tmp_path / "grown.svg", tmp_path / "blocks.dxf"
    fan.write_text(doubling_svg(16), encoding="utf-8")
    grown.write_text(grown_svg(100, 400), encoding="utf-8")
    doubling_dxf(blocks, 16)
    for read, path in ((read_svg, fan), (read_svg, grown), (read_dxf, blocks)):
        with pytest.raises(ImportFileError) as caught:
            read(path)
        assert caught.value.code == "import.file.too_much", path.name
    before = state_dump(session)
    for command, path in (("sketch.insert_svg", fan), ("sketch.insert_svg", grown), ("sketch.insert_dxf", blocks)):
        result = session.execute(command, {"file": str(path), "plane": "XY"})
        assert not result.ok and result.error.code == "import.file.too_much" and result.error.message.startswith(f"{path.name} was not read: "), result.error
    assert state_dump(session) == before  # nothing of a refused file is in the design


def reread_arcs(tmp_path, sketch: Sketch) -> list[Arc]:
    """The arcs Export SVG's file of ``sketch`` reads back as (an arc past a quarter turn comes back in pieces, S140),
    their centres in the sketch's own frame: the reader's origin is the page's top left corner."""
    text, _count = svg_text(sketch)
    path = tmp_path / "arc.svg"
    path.write_text(text, encoding="utf-8")
    box = text.split('viewBox="')[1].split('"')[0].split()
    arcs = [e for e in read_svg(path).entities if isinstance(e, Arc)]
    assert arcs, [e.type for e in read_svg(path).entities]
    return [
        Arc("", center=(a.center[0] + float(box[0]), a.center[1] - float(box[1])), radius=a.radius, start_angle=a.start_angle, end_angle=a.end_angle)
        for a in arcs
    ]


@pytest.mark.parametrize(
    ("radius", "degrees"),
    [(500.0, 0.01), (500.0, 0.1), (500.0, 1.0), (500.0, 5.0), (2000.0, 0.01), (50.0, 0.5), (10.0, 11.0), (10.0, 45.0), (3.0, 200.0)],
)
def test_a_short_arc_of_a_large_radius_reads_back_with_its_centre_inside_the_bound(tmp_path, radius, degrees):
    """S141 note 2: at 6 decimals an R500 arc of 0.01 degrees came back as the same curve with its centre 0.0022 mm
    off (the rounding times the radius over the half chord)."""
    centre, start = (12.345678, -7.654321), 0.3
    sketch = Sketch()
    sketch._add(Arc("A1", center=centre, radius=radius, start_angle=start, end_angle=start + math.radians(degrees)))
    back = reread_arcs(tmp_path, sketch)
    off = max(math.dist(arc.center, centre) for arc in back)
    print(f"\nR{radius:g}, {degrees:g} degrees: the centre read back {off:.2e} mm off; bound {CENTRE_MM:g} mm")
    assert off <= CENTRE_MM, f"the centre read back {off:.6f} mm from the arc's own"
    assert all(abs(arc.radius - radius) <= 1e-6 for arc in back)


def test_a_short_arc_in_a_chain_keeps_its_centre_and_its_neighbours_their_ends(tmp_path):
    """The joint between a line and a short arc is an end of both: written to the arc's decimals."""
    radius, sweep = 500.0, math.radians(0.01)
    for start in STARTS:  # an end's rounding moves the centre most where it falls across the chord: several ways round
        arc = Arc("A1", center=(0.0, 0.0), radius=radius, start_angle=start, end_angle=start + sweep)
        sketch = Sketch()
        sketch._add(Line("L1", start=(0.0, 700.0), end=arc.start))
        sketch._add(arc)
        sketch._add(Line("L2", start=arc.end, end=(700.0, 0.0)))
        text, _count = svg_text(sketch)
        assert text.count("<path") == 1  # one chain
        (back,) = reread_arcs(tmp_path, sketch)
        assert math.dist(back.center, (0.0, 0.0)) <= CENTRE_MM, start


def test_two_short_arcs_joined_keep_their_centres_the_joint_at_the_finer_one_s_decimals(tmp_path):
    """An R50 arc of half a degree (8 decimals) runs into an R500 arc of 0.01 degrees (10): the joint is an end of
    both and takes the finer one's."""
    for start in STARTS:
        second = Arc("A2", center=(0.0, 0.0), radius=500.0, start_angle=start, end_angle=start + math.radians(0.01))
        joint, way = second.start, (math.cos(start), math.sin(start))
        centre = (joint[0] - 50.0 * way[0], joint[1] - 50.0 * way[1])  # tangent at the joint, inside the large arc
        first = Arc("A1", center=centre, radius=50.0, start_angle=start - math.radians(0.5), end_angle=start)
        sketch = Sketch()
        sketch._add(first)
        sketch._add(second)
        assert svg_text(sketch)[0].count("<path") == 1
        back = reread_arcs(tmp_path, sketch)
        assert len(back) == 2
        for arc in back:
            own = centre if abs(arc.radius - 50.0) < 1.0 else (0.0, 0.0)
            assert math.dist(arc.center, own) <= CENTRE_MM, (start, arc.radius)


def test_an_arc_of_twelve_degrees_or_more_is_written_to_six_decimals_as_before():
    sketch = Sketch()
    sketch._add(Arc("A1", center=(1.0, 2.0), radius=10.0, start_angle=0.0, end_angle=math.radians(12.0)))
    text, _count = svg_text(sketch)
    data = text.split(' d="')[1].split('"')[0]
    assert all(len(n.partition(".")[2]) <= 6 for n in data.replace(",", " ").split() if n[-1].isdigit()), data


# -- the edges, each held after the item's mutation step (a survivor each) ---------------------------------------------


def test_exactly_the_most_through_use_is_read_and_one_copy_more_is_refused(tmp_path):
    """The count is of the pieces a ``use`` repeats: a path's first drawing through a ``use`` is the file's own, so
    the most is passed at 20,002 copies of one line, where 20,001 pieces are drawn a second time or more, and the
    sentence's "more than 20,000 pieces" is true of what was drawn."""

    def copies(n: int):
        path = tmp_path / f"copies{n}.svg"
        path.write_text(
            f'{HEAD}<defs><path id="a" d="M0 0 L1 1"/></defs>{"".join(f"<use xlink:href='#a' x='{i}'/>" for i in range(n))}</svg>', encoding="utf-8"
        )
        return path

    assert len(read_svg(copies(EXPANDED_MOST + 1)).entities) == EXPANDED_MOST + 1
    with pytest.raises(ImportFileError, match="its use elements would draw more than 20,000 pieces"):
        read_svg(copies(EXPANDED_MOST + 2))


def test_a_large_group_or_block_placed_once_is_read_and_placed_twice_is_not(tmp_path):
    """Item-check's finding: geometry kept in one group or block and placed once multiplies nothing (an Inkscape
    clone of a traced group, a traced outline kept as a block); it is the file's own, bounded by its size."""
    many = EXPANDED_MOST + 5000
    paths = "".join(f'<path d="M{i} 0 L{i} 1"/>' for i in range(many))
    once = tmp_path / "clone.svg"
    once.write_text(f'{HEAD}<defs><g id="traced">{paths}</g></defs><use xlink:href="#traced"/></svg>', encoding="utf-8")
    assert len(read_svg(once).entities) == many
    twice = tmp_path / "clones.svg"
    twice.write_text(f'{HEAD}<defs><g id="traced">{paths}</g></defs><use xlink:href="#traced"/><use xlink:href="#traced" y="5"/></svg>', encoding="utf-8")
    with pytest.raises(ImportFileError, match="its use elements would draw more than 20,000 pieces"):
        read_svg(twice)
    doc = ezdxf.new("R2010")
    block = doc.blocks.new("TRACED")
    block.add_lwpolyline([(i, i % 7) for i in range(many)])
    doc.modelspace().add_blockref("TRACED", (0, 0))
    path = tmp_path / "traced.dxf"
    doc.saveas(path)
    assert len(read_dxf(path).entities) == many - 1  # the polyline's sides
    doc.modelspace().add_blockref("TRACED", (0, 50))
    doc.saveas(path)
    with pytest.raises(ImportFileError, match="its block references ask for 50,000 pieces"):
        read_dxf(path)


@pytest.mark.timing
def test_a_spline_s_copies_are_counted_by_its_points_and_refused_within_a_second(tmp_path):
    """Mr. Hamilton's finding: a block of one fit spline of 2,000 points, fourteen levels of two: 16,384 copies, under
    the most by the piece, each interpolated again; counted by its points it is 32 million."""
    doc = ezdxf.new("R2010")
    doc.blocks.new("B0").add_spline([(i * 0.5, (i % 9) * 0.3) for i in range(2000)])
    for n in range(1, 15):
        block = doc.blocks.new(f"B{n}")
        block.add_blockref(f"B{n - 1}", (0, 0))
        block.add_blockref(f"B{n - 1}", (0, 5))
    doc.modelspace().add_blockref("B14", (0, 0))
    path = tmp_path / "splines.dxf"
    doc.saveas(path)
    words, fastest, _slowest = refusal(read_dxf, path)
    assert (
        words
        == f"splines.dxf was not read: its block references ask for 32,768,000 pieces, each entity counted by its points or its size in the file and each reference at least once, more than the {EXPANDED_MOST:,} JJ CAD reads that way from one file."
    )
    assert fastest < WITHIN_S, f"the refusal took {fastest:.2f} s"


def test_every_piece_read_from_an_svg_has_a_placeholder_id(tmp_path):
    path = tmp_path / "kinds.svg"
    path.write_text(
        f'{HEAD}<line x1="0" y1="0" x2="5" y2="5"/><path d="M0 0 C1 2 3 2 4 0"/><circle cx="5" cy="5" r="2"/><path d="M10 10 A5 5 0 0 1 15 15"/>'
        '<ellipse cx="20" cy="20" rx="4" ry="2"/><path d="M30 30 A6 3 20 0 1 36 33"/></svg>',
        encoding="utf-8",
    )
    drawing = read_svg(path)
    assert sorted(e.type for e in drawing.entities) == ["arc", "bspline", "circle", "ellipse", "ellipse_arc", "line"]
    assert {e.id for e in drawing.entities} == {""}, "the sketch gives each its id when it is placed"


def test_the_builder_refuses_past_what_it_is_allowed_and_not_at_it():
    refusal = ImportFileError("grown")
    builder = svg._Counted(10, refusal)
    builder.start("a", {})  # 4
    builder.data("123456")  # 10: what is allowed, to the byte
    with pytest.raises(ImportFileError):
        builder.data("x")
    builder = svg._Counted(8, refusal)
    builder.start("a", {"k": "123"})  # 4, the name's 1 and the value's 3
    with pytest.raises(ImportFileError):
        builder.start("b", {})
    assert svg.GROWN_SPARE == 4096


class _Part:
    def __init__(self, kind: str, name: str = "", rows: object = 1, columns: object = 1, vertices: object = ()):
        self.kind, self.vertices = kind, vertices
        self.dxf = {"name": name, "row_count": rows, "column_count": columns}

    def dxftype(self) -> str:
        return self.kind

    def __len__(self) -> int:
        if self.vertices is None:
            raise ValueError("damaged")
        return len(self.vertices)


class _Blocks:
    def __init__(self, blocks: dict):
        self.blocks, self.asked = blocks, []

    def get(self, name: str):
        self.asked.append(name)
        return self.blocks.get(name)


class _Doc:
    def __init__(self, blocks: dict, space: list):
        self.blocks, self.space = _Blocks(blocks), space

    def modelspace(self) -> list:
        return self.space


def test_a_block_s_count_is_its_pieces_each_polyline_its_vertices_and_is_made_once():
    import types

    from jjcad.core.sketch.dxf import _repeats, _size, drawn_by, refuse_past_the_most

    spline = _Part("SPLINE")
    spline.control_points, spline.fit_points = range(30), range(12)
    hatch = _Part("HATCH")
    hatch.paths = [types.SimpleNamespace(vertices=range(8)), types.SimpleNamespace(edges=range(5)), types.SimpleNamespace()]
    assert _size(spline) == 42 and _size(hatch) == 8 + 5 + 1 and _size(_Part("CIRCLE")) == 1 and _size(_Part("SPLINE")) == 1
    block = [_Part("LINE"), _Part("LWPOLYLINE", vertices=range(50)), _Part("LINE"), _Part("LWPOLYLINE", vertices=None), _Part("CIRCLE")]
    doc = _Doc({"B": block, "OUTER": [_Part("INSERT", "B"), _Part("LINE"), _Part("INSERT", "B")]}, [_Part("INSERT", "B") for _ in range(300)])
    assert drawn_by(doc, _Part("INSERT", "B")) == 1 + 50 + 1 + 1 + 1  # a damaged polyline is one piece
    assert drawn_by(doc, _Part("INSERT", "B", rows=3, columns=4)) == 12 * 54
    held: dict = {}
    assert drawn_by(doc, _Part("INSERT", "OUTER"), None, (), held) == 109 and held == {"B": 54, "OUTER": 1}
    assert _repeats(_Part("INSERT", "B", rows="x")) == 1 and drawn_by(doc, _Part("INSERT", "missing")) == 1
    doc.blocks.asked.clear()
    refuse_past_the_most(doc, "many.dxf")  # 300 references of 54 pieces: 16,200
    assert doc.blocks.asked == ["B"], "the block named 300 times is counted once"
    doc.space.append(_Part("INSERT", "B", rows=72))  # 3,888 more: 20,088, the block's first 54 its own: 20,034 repeated
    with pytest.raises(ImportFileError, match="its block references ask for 20,088 pieces"):
        refuse_past_the_most(doc, "many.dxf")
    doc.space[-1] = _Part("INSERT", "B", rows=71)  # 20,034 drawn, 19,980 of them repeated: read
    refuse_past_the_most(doc, "many.dxf")


def test_exactly_the_most_through_blocks_is_not_refused():
    from jjcad.core.sketch.dxf import refuse_past_the_most

    refuse_past_the_most(_Doc({"B": [_Part("LINE")]}, [_Part("INSERT", "B", rows=3, columns=6667)]), "at.dxf")  # 20,001 lines, 20,000 repeated
    with pytest.raises(ImportFileError, match="20,002 pieces"):
        refuse_past_the_most(_Doc({"B": [_Part("LINE")]}, [_Part("INSERT", "B", rows=2, columns=10001)]), "past.dxf")


def test_the_arc_writer_s_decimals_at_their_edges():
    from jjcad.core.sketch import svg_export

    assert svg_export.CENTRE_MM == 1e-5 and svg_export.MOST_DECIMALS == 15
    assert svg_export.arc_decimals(10.0, math.radians(90.0)) == 6 and svg_export.arc_decimals(10.0, math.radians(11.0)) == 7
    assert svg_export.arc_decimals(1e6, 1e-12) == 15, "no more decimals than a double holds"
    sketch = Sketch()
    sketch._add(Arc("A1", center=(0.0, 0.0), radius=10.0, start_angle=0.1, end_angle=0.1 + math.radians(358.0)))  # four pieces of 89.5 degrees
    data = svg_text(sketch)[0].split(' d="')[1].split('"')[0]
    assert all(len(n.partition(".")[2]) <= 6 for n in data.replace(",", " ").split() if n[-1].isdigit()), data


@pytest.mark.parametrize("first", [0, 1, 2])
def test_a_short_arc_in_a_closed_chain_keeps_its_centre_whichever_piece_the_chain_starts_at(tmp_path, first):
    for start in STARTS:
        arc = Arc("A1", center=(0.0, 0.0), radius=500.0, start_angle=start, end_angle=start + math.radians(0.01))
        pieces = [arc, Line("L1", start=arc.end, end=(900.0, 900.0)), Line("L2", start=(900.0, 900.0), end=arc.start)]
        sketch = Sketch()
        for piece in pieces[first:] + pieces[:first]:
            sketch._add(piece)
        assert svg_text(sketch)[0].count("<path") == 1
        (back,) = reread_arcs(tmp_path, sketch)
        assert math.dist(back.center, (0.0, 0.0)) <= CENTRE_MM, start


def test_a_damaged_design_is_refused_in_one_sentence_with_its_code_and_what_was_raised(tmp_path, session):
    from jjcad.core import fileformat

    import zipfile

    path = tmp_path / "broken.jjcad"
    with zipfile.ZipFile(DATA / "box_v1.jjcad") as whole, zipfile.ZipFile(path, "w") as broken:
        for name in whole.namelist():  # the archive whole, its history cut off in the middle
            broken.writestr(name, whole.read(name)[:60] if name == "history.json" else whole.read(name))
    with pytest.raises(fileformat.FileFormatError) as caught:
        fileformat.load(path)
    assert str(caught.value) == "broken.jjcad was not opened: it is not a JJ CAD design file, or it is damaged."
    assert caught.value.code == "file.damaged" and caught.value.detail.startswith("JSONDecodeError: ")
    result = session.execute("file.open", {"path": str(path)})
    assert not result.ok and result.error.code == "file.damaged" and result.error.message == str(caught.value)
    with pytest.raises(FileNotFoundError):
        fileformat.load(tmp_path / "nowhere.jjcad")


def test_a_seek_the_archive_s_damaged_figures_ask_for_is_damage_and_a_disk_s_own_error_is_not(tmp_path, monkeypatch):
    """The mutation step's survivor (session PP70): an archive whose end record puts its central directory 1,000 bytes
    further on than it is sends every member 1,000 bytes before the file's start, and the seek there fails with
    "Invalid argument": the file's damage, in its sentence. Any other system error on the read (here one planted as
    the disk's) is the system's, raised as it came."""
    import errno
    import struct
    import zipfile

    from jjcad.core import fileformat

    data = bytearray((DATA / "box_v1.jjcad").read_bytes())
    end = data.rfind(b"PK\x05\x06")
    struct.pack_into("<I", data, end + 16, struct.unpack_from("<I", data, end + 16)[0] + 1000)
    path = tmp_path / "seek.jjcad"
    path.write_bytes(bytes(data))
    with pytest.raises(fileformat.FileFormatError) as caught:
        fileformat.load(path)
    assert str(caught.value) == "seek.jjcad was not opened: it is not a JJ CAD design file, or it is damaged."
    assert caught.value.code == "file.damaged" and caught.value.detail == "OSError: [Errno 22] Invalid argument"

    def disk(self, name, pwd=None):
        raise OSError(errno.EIO, "the disk could not be read")

    monkeypatch.setattr(zipfile.ZipFile, "read", disk)
    with pytest.raises(OSError) as raised:
        fileformat.load(DATA / "box_v1.jjcad")
    assert raised.type is OSError and raised.value.errno == errno.EIO


def test_a_fault_of_jj_cad_s_own_on_a_good_design_is_not_told_as_the_file_s_damage(monkeypatch):
    """Mr. Hamilton's finding: only what damaged bytes raise where they are unpacked and parsed is damage."""

    from jjcad.core import fileformat

    good = DATA / "box_v1.jjcad"

    def fault(manifest, history):
        raise TypeError("a fault planted in the migration")

    monkeypatch.setattr(fileformat, "migrate", fault)  # where a wrong value and a fault of JJ CAD's own look alike
    with pytest.raises(fileformat.FileFormatError) as told:
        fileformat.load(good)
    assert str(told.value) == (
        "box_v1.jjcad was not opened: what it holds does not read as a JJ CAD design, so it is damaged or JJ CAD has a fault in reading it, and the log says where."
    )
    assert told.value.code == "file.damaged" and told.value.detail == "TypeError: a fault planted in the migration"
    monkeypatch.undo()
    from jjcad.core.document import Document

    def rebuild(self, *args, **kwargs):
        raise TypeError("a fault planted in the rebuild")

    monkeypatch.setattr(Document, "regenerate", rebuild)  # past the reading: JJ CAD's own, never the file's
    with pytest.raises(TypeError, match="planted in the rebuild"):
        fileformat.load(good)
    monkeypatch.undo()

    monkeypatch.undo()
    assert len(fileformat.load(good).features) == 2


# -- the fix's own edges (the mutation step on 574af1a..1e812fc) --------------------------------------------------------


def test_an_empty_polyline_spline_or_hatch_is_one_piece_and_a_polyline_its_vertices():
    import types

    from jjcad.core.sketch.dxf import _size

    spline = _Part("SPLINE")
    spline.control_points, spline.fit_points = (), ()
    hatch = _Part("HATCH")
    hatch.paths = []
    old = _Part("POLYLINE", vertices=types.SimpleNamespace())  # a 2D polyline's vertices: a list of its own
    assert _size(_Part("LWPOLYLINE", vertices=())) == 1 and _size(spline) == 1 and _size(hatch) == 1 and _size(old) == 1
    assert _size(_Part("POLYLINE", vertices=range(7))) == 7 and _size(_Part("POLYLINE", vertices=())) == 1


def test_exactly_the_most_read_again_is_read_and_one_character_more_is_refused(tmp_path):
    """A group of texts drawn twice: the second drawing reads the group and each text again, and draws nothing. Each
    element counts one and each character of its attributes' values and its text one more (``_Reader.markup``): each
    text here 10 (its nine letters), the group one more than its id."""

    def twice(group: str):
        path = tmp_path / f"{group}.svg"
        texts = "<text>abcdefghi</text>" * 99_999
        path.write_text(f'{HEAD}<defs><g id="{group}">{texts}</g></defs><use xlink:href="#{group}"/><use xlink:href="#{group}"/></svg>', encoding="utf-8")
        return path

    most = imported.FOLLOWED_MOST
    assert most == 1_000_000 and 1 + len("abcdefghi") + 10 * 99_999 == most
    assert read_svg(twice("abcdefghi")).skipped["text"] == 2 * 99_999
    with pytest.raises(ImportFileError, match="would read more than 1,000,000 characters of it again"):
        read_svg(twice("abcdefghij"))


def test_what_follows_a_use_inside_a_repeated_one_is_still_counted_and_what_follows_a_repeated_one_is_not(tmp_path):
    many = EXPANDED_MOST + 5000
    paths = "".join(f'<path d="M{i} 0 L{i} 1"/>' for i in range(many))
    inside = tmp_path / "inside.svg"  # A holds a use of B and then the paths; A's second drawing repeats them all
    inside.write_text(
        f'{HEAD}<defs><path id="b" d="M0 5 L1 5"/><g id="a"><use xlink:href="#b"/>{paths}</g></defs><use xlink:href="#a"/><use xlink:href="#a" y="9"/></svg>',
        encoding="utf-8",
    )
    with pytest.raises(ImportFileError, match="its use elements would draw more than 20,000 pieces"):
        read_svg(inside)
    after = tmp_path / "after.svg"  # a small piece drawn twice, then a large group drawn once: the group is the file's own
    after.write_text(
        f'{HEAD}<defs><path id="b" d="M0 5 L1 5"/><g id="a">{paths}</g></defs><use xlink:href="#b"/><use xlink:href="#b" y="1"/><use xlink:href="#a"/></svg>',
        encoding="utf-8",
    )
    assert len(read_svg(after).entities) == many + 2


# -- the sequential trial's reviewer round (two blockers, three majors) --------------------------------------------------


@pytest.mark.timing
def test_references_to_an_empty_block_are_counted_one_each_and_refused_within_a_second(tmp_path):
    """The reviewer's blocker: a reference to a block that holds nothing drew nothing by the count, and the read
    still made every copy (a million-cell MINSERT took 20 s before the item)."""
    from jjcad.core.sketch.dxf import drawn_by

    # first by the count alone: without it the files below would be read, a hundred million copies
    assert drawn_by(_Doc({"E": []}, []), _Part("INSERT", "E", rows=3)) == 3 and drawn_by(_Doc({}, []), _Part("INSERT", "missing")) == 1
    doc = ezdxf.new("R2010")
    doc.blocks.new("EMPTY")
    ref = doc.modelspace().add_blockref("EMPTY", (0, 0))
    ref.dxf.row_count, ref.dxf.column_count, ref.dxf.row_spacing, ref.dxf.column_spacing = 10_000, 10_000, 1, 1
    cells = tmp_path / "cells.dxf"
    doc.saveas(cells)
    words, fastest, _slowest = refusal(read_dxf, cells)
    assert "its block references ask for 100,000,000 pieces" in words and one_sentence(words) and fastest < WITHIN_S
    doc = ezdxf.new("R2010")
    doc.blocks.new("B0")
    for n in range(1, 31):
        block = doc.blocks.new(f"B{n}")
        block.add_blockref(f"B{n - 1}", (0, 0))
        block.add_blockref(f"B{n - 1}", (1, 0))
    doc.modelspace().add_blockref("B30", (0, 0))
    deep = tmp_path / "empty30.dxf"
    doc.saveas(deep)
    words, fastest, _slowest = refusal(read_dxf, deep)
    assert f"its block references ask for {2**30:,} pieces" in words and fastest < WITHIN_S


@pytest.mark.timing
def test_path_segments_too_small_to_draw_are_counted_under_a_repeated_use_and_refused_within_a_second(tmp_path):
    """The reviewer's blocker: a path of 10,000 segments of no length under fourteen levels of two draws nothing and
    is one element a copy, so neither count saw its 160 million segments parsed and skipped."""
    path = tmp_path / "nothing_long.svg"
    path.write_text(doubling_svg(14, f'<path id="g0" d="M0 0{" h0" * 10_000}"/>'), encoding="utf-8")
    words, fastest, slowest = refusal(read_svg, path)
    print(f"\nSVG, 14 levels of two of a path of 10,000 empty segments refused in {fastest * 1000:.1f} ms (the slower of two {slowest * 1000:.1f} ms)")
    assert (
        words
        == "nothing_long.svg was not read: its use elements would read more than 1,000,000 characters of it again, drawn or not, the most JJ CAD follows in one file."
    )
    assert fastest < WITHIN_S, f"the refusal took {fastest:.2f} s"


@pytest.mark.timing
def test_blocks_nested_past_the_depth_the_count_follows_are_refused_in_one_sentence_within_a_second(tmp_path):
    """The reviewer's major: a deep nest was left to the read on a claim nothing tested."""
    doc = ezdxf.new("R2010")
    doc.blocks.new("B0").add_line((0, 0), (1, 1))
    for n in range(1, 301):
        block = doc.blocks.new(f"B{n}")
        block.add_blockref(f"B{n - 1}", (0, 0))
        block.add_blockref(f"B{n - 1}", (1, 0))
    doc.modelspace().add_blockref("B300", (0, 0))
    path = tmp_path / "deep.dxf"
    doc.saveas(path)
    words, fastest, _slowest = refusal(read_dxf, path)
    assert words == "deep.dxf was not read: its blocks are nested more than 200 deep, the most JJ CAD follows." and fastest < WITHIN_S
    assert imported.NESTED_MOST == 200


def test_blocks_nested_exactly_the_depth_the_count_follows_are_read_and_one_deeper_refused(tmp_path):
    """The mutation step's survivor at the depth's edge (session PP70): a chain of 200 blocks, each holding the next,
    is read whole; a chain of 201 is refused in the depth's sentence."""

    def chain(blocks: int):
        doc = ezdxf.new("R2010")
        doc.blocks.new("B0").add_line((0, 0), (1, 1))
        for n in range(1, blocks):
            doc.blocks.new(f"B{n}").add_blockref(f"B{n - 1}", (0, 0))
        doc.modelspace().add_blockref(f"B{blocks - 1}", (0, 0))
        path = tmp_path / f"chain{blocks}.dxf"
        doc.saveas(path)
        return path

    assert [entity.type for entity in read_dxf(str(chain(imported.NESTED_MOST))).entities] == ["line"]
    with pytest.raises(ImportFileError) as deeper:
        read_dxf(str(chain(imported.NESTED_MOST + 1)))
    assert str(deeper.value) == "chain201.dxf was not read: its blocks are nested more than 200 deep, the most JJ CAD follows."


def test_an_error_of_the_rebuild_s_own_is_never_told_as_the_file_s_damage(monkeypatch):
    """The reviewer's note: the damage kinds were caught round the rebuild too."""
    from jjcad.core import fileformat
    from jjcad.core.document import Document

    def rebuild(self, *args, **kwargs):
        raise RecursionError("the rebuild's own")

    monkeypatch.setattr(Document, "regenerate", rebuild)
    with pytest.raises(RecursionError, match="the rebuild's own"):
        fileformat.load(DATA / "box_v1.jjcad")


# -- item-check's round on the blockers' fix (run wf_073dfb24-0e5, session PP70): what a copy reads, not what it draws ---


def _doubled_block(path, fill, levels: int = 14) -> None:
    """Block B0 filled by ``fill(block)``, then fourteen levels of two references to it: 16,384 copies of B0."""
    doc = ezdxf.new("R2010")
    fill(doc.blocks.new("B0"))
    for n in range(1, levels + 1):
        block = doc.blocks.new(f"B{n}")
        block.add_blockref(f"B{n - 1}", (0, 0))
        block.add_blockref(f"B{n - 1}", (1, 0))
    doc.modelspace().add_blockref(f"B{levels}", (0, 0))
    doc.saveas(path)


def _mesh(block) -> None:
    mesh = block.add_mesh()
    with mesh.edit_data() as data:
        data.vertices = [(i // 2, i % 2, 0) for i in range(5002)]
        data.faces = [(i, i + 1, i + 2) for i in range(5000)]


def _spline_hatch(block) -> None:
    hatch = block.add_hatch()
    edges = hatch.paths.add_edge_path()
    edges.add_spline(control_points=[(i, i % 2) for i in range(5000)], knot_values=list(range(5004)), degree=3)


@pytest.mark.timing
@pytest.mark.parametrize("fill", [_mesh, _spline_hatch], ids=["a mesh of 5,000 faces", "a hatch edged by a spline of 5,000 points"])
def test_a_block_entity_is_counted_by_what_its_copy_holds_whatever_its_kind_and_refused_within_a_second(tmp_path, fill):
    """Mr. Hamilton's FAIL (kept from his first round) and the reviewer's blocker: the count took every kind it did not
    list as one piece, while ezdxf copies and transforms all an entity holds at each copy of its block, so a mesh or a
    hatch's spline edge in a block doubled fourteen times counted 16,383 and was read: 16,384 copies of 5,000 faces."""
    from jjcad.core.sketch.dxf import refuse_past_the_most

    path = tmp_path / "held.dxf"
    _doubled_block(path, fill)
    with pytest.raises(ImportFileError, match="its block references ask for"):  # the count alone first, without the read
        refuse_past_the_most(ezdxf.readfile(path), "held.dxf")
    words, fastest, slowest = refusal(read_dxf, path)
    print(f"\nDXF, {fill.__name__} under 14 levels of two refused in {fastest * 1000:.1f} ms (the slower of two {slowest * 1000:.1f} ms)")
    assert words.startswith("held.dxf was not read: its block references ask for ") and one_sentence(words)
    assert fastest < WITHIN_S, f"the refusal took {fastest:.2f} s"


def _attributed(doc, name: str, attributes: int):
    """A reference to block ``name`` carrying ``attributes`` attributes, in model space."""
    ref = doc.modelspace().add_blockref(name, (0, 0))
    for n in range(attributes):
        ref.add_attrib(f"T{n}", "v", (0, 0))
    return ref


@pytest.mark.timing
def test_a_reference_s_attributes_are_counted_at_every_copy_and_refused_within_a_second(tmp_path):
    """The reviewer's blocker: a MINSERT's every cell, and a nested reference at every copy of its block, copies the
    reference's attributes, which the count never counted: 10,000 cells of an empty block with 20 attributes counted
    10,000 and made 200,000 copies of an attribute."""
    from jjcad.core.sketch.dxf import refuse_past_the_most

    doc = ezdxf.new("R2010")
    doc.blocks.new("EMPTY")
    ref = _attributed(doc, "EMPTY", 20)
    ref.dxf.row_count, ref.dxf.column_count, ref.dxf.row_spacing, ref.dxf.column_spacing = 100, 100, 1, 1
    cells = tmp_path / "cells.dxf"
    doc.saveas(cells)
    nested = ezdxf.new("R2010")
    nested.blocks.new("EMPTY")
    outer = nested.blocks.new("OUTER")
    inner = outer.add_blockref("EMPTY", (0, 0))
    for n in range(20):
        inner.add_attrib(f"T{n}", "v", (0, 0))
    ref = nested.modelspace().add_blockref("OUTER", (0, 0))
    ref.dxf.row_count, ref.dxf.column_count, ref.dxf.row_spacing, ref.dxf.column_spacing = 100, 100, 1, 1
    inside = tmp_path / "inside.dxf"
    nested.saveas(inside)
    for path in (cells, inside):
        with pytest.raises(ImportFileError, match="its block references ask for 210,000 pieces"):  # the count alone first
            refuse_past_the_most(ezdxf.readfile(path), path.name)
        words, fastest, _slowest = refusal(read_dxf, path)
        assert "its block references ask for 210,000 pieces" in words and one_sentence(words) and fastest < WITHIN_S


def test_a_block_counted_once_shallow_still_counts_its_depth_where_it_is_reached_deeper(tmp_path):
    """The reviewer's major: the depth was checked only on a block's first count, so a model space naming B150 of a
    301-block chain before B300 was not refused, and the read followed all 300 levels."""
    doc = ezdxf.new("R2010")
    doc.blocks.new("B0").add_line((0, 0), (1, 1))
    for n in range(1, 301):
        doc.blocks.new(f"B{n}").add_blockref(f"B{n - 1}", (0, 0))
    doc.modelspace().add_blockref("B150", (0, 0))
    doc.modelspace().add_blockref("B300", (0, 0))
    path = tmp_path / "shallow_first.dxf"
    doc.saveas(path)
    with pytest.raises(ImportFileError) as caught:
        read_dxf(str(path))
    assert str(caught.value) == "shallow_first.dxf was not read: its blocks are nested more than 200 deep, the most JJ CAD follows."


SVG_READ_AGAIN = [
    pytest.param('<path id="g0" d="' + "M0 0 " * 10_000 + '"/>', id="a path of 10,000 moves"),
    pytest.param('<polyline id="g0" points="' + "0,0 " * 10_000 + '"/>', id="a polyline of 10,000 points on one place"),
    pytest.param('<polygon id="g0" points="' + "0,0 " * 10_000 + '"/>', id="a polygon of 10,000 points on one place"),
    pytest.param('<g id="g0" transform="' + "translate(0) " * 10_000 + '"><path d="M0 0"/></g>', id="a group of a 10,000-step transform"),
    pytest.param('<symbol id="g0" viewBox="' + "0 " * 20_000 + '"><path d="M0 0"/></symbol>', id="a symbol of a 20,000-number viewBox"),
]


@pytest.mark.timing
@pytest.mark.parametrize("piece", SVG_READ_AGAIN)
def test_what_a_repeated_use_reads_again_is_counted_by_its_text_whatever_it_draws_and_refused_within_a_second(tmp_path, piece):
    """Mr. Hamilton's FAIL and the reviewer's blocker: under a repeated ``use`` only a path's segments were counted, so
    moves, points too close to draw and an element's long attributes were read again at every copy uncounted: each
    piece here, under fourteen levels of two, draws nothing and reached 65,535 elements, under the most."""
    path = tmp_path / "read_again.svg"
    path.write_text(doubling_svg(14, piece), encoding="utf-8")
    words, fastest, slowest = refusal(read_svg, path)
    print(f"\nSVG, 14 levels of two of {len(piece):,} characters refused in {fastest * 1000:.1f} ms (the slower of two {slowest * 1000:.1f} ms)")
    assert words == "read_again.svg was not read: its use elements would read more than 1,000,000 characters of it again, drawn or not, the most JJ CAD follows in one file."
    assert fastest < WITHIN_S, f"the refusal took {fastest:.2f} s"


def test_an_archive_whose_directory_is_damaged_is_refused_as_the_file_s_damage(tmp_path):
    """The reviewer's major: ``zipfile.ZipFile`` reads the archive's directory itself and raises two of the damage
    kinds there (an entry's version needed past 63, a name flagged UTF-8 whose bytes are not), which escaped as raw
    errors once the kinds were caught only around the two member reads."""
    from jjcad.core import fileformat

    whole = (DATA / "box_v1.jjcad").read_bytes()
    first = whole.find(b"PK\x01\x02")  # the directory's first entry
    version = bytearray(whole)
    version[first + 6] = 64  # the version needed to extract it
    utf8 = bytearray(whole)
    utf8[first + 9] |= 0x08  # bit 11 of the flags, little-endian (the second byte's 0x08): its name is UTF-8
    utf8[first + 46] = 0xFF  # and the name's first byte is no UTF-8
    for name, data, kind in (("version.jjcad", version, "NotImplementedError"), ("name.jjcad", utf8, "UnicodeDecodeError")):
        path = tmp_path / name
        path.write_bytes(bytes(data))
        with pytest.raises(fileformat.FileFormatError) as caught:
            fileformat.load(path)
        assert str(caught.value) == f"{name} was not opened: it is not a JJ CAD design file, or it is damaged."
        assert caught.value.code == "file.damaged" and caught.value.detail.startswith(f"{kind}: ")


# -- the mutation step on the check's fix (session PP70, `E15-e`): its survivors' tests -----------------------------------


class _Writes:
    """An entity that writes ``count`` DXF tags, or cannot be written at all (``count`` None)."""

    def __init__(self, count: int | None):
        self.count = count

    def dxftype(self) -> str:
        return "MESH"

    def export_dxf(self, tagwriter) -> None:
        if self.count is None:
            raise ValueError("damaged")
        for _ in range(self.count):
            tagwriter.write_tag2(70, 0)


def test_an_entity_counts_one_piece_for_every_sixteen_tags_it_writes_and_nothing_for_one_it_cannot_write():
    from jjcad.core.sketch.dxf import TAGS_PER_PIECE, _size, _written

    assert TAGS_PER_PIECE == 16
    assert [_written(_Writes(n)) for n in (15, 16, 31, 32, 47, 48)] == [0, 1, 1, 2, 2, 3]
    assert _written(_Writes(None)) == 0 and _size(_Writes(None)) == 1 and _size(_Writes(48)) == 3


def test_a_chain_named_halfway_first_counts_its_depth_to_the_edge_where_its_top_is_named(tmp_path):
    """The kept height at its edge: a chain of 200 blocks whose model space names B100 and then the top is read, the
    top reaching B100, counted first, 99 deep with 100 below it; a chain of 201 named the same way is refused."""

    def chain(blocks: int):
        doc = ezdxf.new("R2010")
        doc.blocks.new("B0").add_line((0, 0), (1, 1))
        for n in range(1, blocks):
            doc.blocks.new(f"B{n}").add_blockref(f"B{n - 1}", (0, 0))
        doc.modelspace().add_blockref("B100", (0, 0))
        doc.modelspace().add_blockref(f"B{blocks - 1}", (0, 0))
        path = tmp_path / f"halfway{blocks}.dxf"
        doc.saveas(path)
        return path

    assert len(read_dxf(str(chain(imported.NESTED_MOST))).entities) == 2
    with pytest.raises(ImportFileError, match="nested more than 200 deep"):
        read_dxf(str(chain(imported.NESTED_MOST + 1)))


def test_the_attributes_a_block_holds_and_the_model_space_holds_are_each_held_once():
    """A block holding two references of three attributes each holds six; two model-space references of five each are
    the file's own ten, so the edge falls where the count says: 19,999 repeated read, 20,005 refused."""
    from jjcad.core.sketch.dxf import drawn_by, refuse_past_the_most

    def carrying(name: str, attributes: int, rows: int = 1):
        ref = _Part("INSERT", name, rows=rows)
        ref.attribs = [_Part("ATTRIB") for _ in range(attributes)]
        return ref

    doc = _Doc({"EMPTY": [], "OUTER": [carrying("EMPTY", 3), carrying("EMPTY", 3)]}, [])
    held: dict = {}
    assert drawn_by(doc, _Part("INSERT", "OUTER"), None, (), held) == 8 and held == {"EMPTY": 0, "OUTER": 6}
    line = {"B": [_Part("LINE")]}
    refuse_past_the_most(_Doc(line, [carrying("B", 5, rows=3334), carrying("B", 5)]), "at.dxf")  # 20,010 asked, 1 + 10 held
    with pytest.raises(ImportFileError, match="ask for 20,016 pieces"):
        refuse_past_the_most(_Doc(line, [carrying("B", 5, rows=3335), carrying("B", 5)]), "past.dxf")  # 20,005 repeated
