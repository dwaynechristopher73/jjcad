"""Phase 2.5 item E15, the work counted as it is done (decision 615 (c) and (e); S343's rows 3 to 11).

Two rounds of counting, kind by kind, each left a cost the readers added outside the count. Here each reader counts
its work as it does it and marks what it reaches, so there is no such cost:

- The DXF reader explodes a block reference by its own walk and copies an entity only when it is of a kind it draws,
  bare of all but its geometry: a dimension's geometry block, an extension dictionary, a proxy's graphic, a reference's
  own XDATA and a mesh's vertices are never copied, so a file built on any of them is read within a second or refused.
- The SVG walk marks every element it reaches, once, at any depth: a ``switch``'s tested children, a ``use`` deep
  under groups, nested ids each used once and bare elements are each read within a second or refused.
- The mosts are fixed, whatever the file's size (decision 616 (b)): a drawing that repeats more than 20,000 pieces is
  refused in one sentence however large its file, and waits for item E28.
"""

from __future__ import annotations

import math
import os
import random
import struct
import time

import ezdxf
import pytest

from jjcad.core.sketch import dxf, imported, splines, svg
from jjcad.core.sketch.dxf import read_dxf
from jjcad.core.sketch.imported import ImportFileError
from jjcad.core.sketch.svg import read_svg

HEAD = '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="100mm" height="100mm" viewBox="0 0 100 100">'
WITHIN_S = 1.0  # the SPEC's second
# The most is set from what the slower reader draws within a second on Dwayne's PC; the hosted runner has run these
# files up to four times slower (run 1342), so a read at exactly the most has the headless tier's three seconds there.
AT_THE_MOST_S = 3.0 if os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI") else WITHIN_S


# Decision 615 (e) (item E28): a file may draw again a hundred times what it draws once (``imported.most_again``), at least
# ``EXPANDED_MOST``. The tests of this file were written for the fixed most, the floor, and hold it: the rule's factor is
# set to nothing for them, so their files are judged against ``EXPANDED_MOST`` as they were. The rule itself has its own
# tests (``test_import_ceiling.py``), and the glyph-by-glyph text below runs under it.
UNDER_THE_RULE = {"test_a_text_drawn_glyph_by_glyph_is_read_whole_under_the_rule_and_refused_past_its_ceiling"}


@pytest.fixture(autouse=True)
def the_floor(monkeypatch, request):
    monkeypatch.setattr(imported, "EXPANDED_TIMES", imported.RULE_TIMES if request.node.originalname in UNDER_THE_RULE else 0)


def doubling_svg(levels: int, piece: str = '<path id="g0" d="M0 0 L1 1"/>', before: str = "", after: str = "") -> str:
    """A piece drawn twice by a group, that group twice by the next: ``2 ** levels`` copies from a few bytes a level;
    ``before`` and ``after`` wrap the groups inside ``defs``."""
    groups = "".join(f'<g id="g{n}"><use xlink:href="#g{n - 1}"/><use xlink:href="#g{n - 1}" x="1"/></g>' for n in range(1, levels + 1))
    return f'{HEAD}<defs>{piece}{before}{groups}{after}</defs><use xlink:href="#g{levels}"/></svg>'


def twice(read, path):
    """What ``read(path)`` gives or refuses with, and the faster of two reads' time (decision 168) and the slower:
    (drawing or None, the refusal's words or "", fastest, slowest). Both reads are made as the product makes one, by
    a plain call: the reader runs each on a thread of its own and follows a file's nesting from a list, so a read's
    time is the file's and does not turn on how deep this test's stack stands (S344 (8), S345 (6))."""
    took, outcome = [], []
    for _ in range(2):
        began = time.perf_counter()
        try:
            outcome.append((read(path), ""))
        except ImportFileError as refused:
            outcome.append((None, str(refused)))
        took.append(time.perf_counter() - began)
    assert outcome[0][1] == outcome[1][1], "one read was refused and the other not, or in other words"
    drawing, words = outcome[1]
    return drawing, words, min(took), max(took)


def one_sentence(words: str) -> bool:
    return words.endswith(".") and ". " not in words.split(": ", 1)[-1]


def array(doc, block: str, rows: int = 100, columns: int = 100):
    """A MINSERT of ``block`` in model space, ``rows`` by ``columns`` places a unit apart."""
    ref = doc.modelspace().add_blockref(block, (0, 0))
    ref.dxf.row_count, ref.dxf.column_count, ref.dxf.row_spacing, ref.dxf.column_spacing = rows, columns, 1, 1
    return ref


def saved(doc, path):
    doc.saveas(path)
    return path


def test_a_reference_is_found_placed_and_measured_once_however_often_its_block_is_drawn(tmp_path, monkeypatch):
    """Run 1342: the hosted runner took 1.21 s over the 32,767 reference visits of a block doubled fourteen times, each
    visit finding the reference's block and working out its transform again. A reference's block, transform and grid
    are the reference's own, whatever draws it: worked out the first time it is reached (here twelve levels of a line:
    4,096 lines from 25 references)."""
    from ezdxf.entities.insert import Insert

    placed, plain = [], Insert.matrix44
    monkeypatch.setattr(Insert, "matrix44", lambda self: placed.append(self) or plain(self))
    drawing = read_dxf(doubled(lambda block: block.add_line((0, 0), (1, 1)), 12)(tmp_path / "doubled.dxf"))
    assert len(drawing.entities) == 2**12
    assert len(placed) == len({id(ref) for ref in placed}) == 2 * 12 + 1


# -- the DXF reader: no copy it throws away, no kind it skips copied (S343 rows 3, 6, 7, 8, 12 and 16) --------------------


def dimension(block, geometry: str):
    attribs = {"geometry": geometry, "dimtype": 0, "defpoint": (0, 0, 0), "defpoint2": (0, 0, 0), "defpoint3": (1, 0, 0), "text_midpoint": (0.5, 1, 0)}
    return block.new_entity("DIMENSION", dxfattribs=attribs)


def dimension_chain(path, levels: int = 30):
    """A block placed once, holding a dimension whose geometry block holds two dimensions naming the next, ``levels``
    deep: ezdxf's copy of a dimension copies its geometry block whole, so one copy of the first made ``2 ** levels``."""
    doc = ezdxf.new("R2010")
    doc.blocks.new(f"G{levels}").add_line((0, 0), (1, 1))
    for n in range(levels - 1, 0, -1):
        block = doc.blocks.new(f"G{n}")
        dimension(block, f"G{n + 1}")
        dimension(block, f"G{n + 1}")
    dimension(doc.blocks.new("HOLDER"), "G1")
    doc.modelspace().add_blockref("HOLDER", (0, 0))
    return saved(doc, path)


def dimension_array(path):
    """A 60 by 100 MINSERT of a dimension whose geometry block holds 5,000 lines: 30 million line copies before."""
    doc = ezdxf.new("R2010")
    geometry = doc.blocks.new("G")
    for i in range(5000):
        geometry.add_line((i, 0), (i, 1))
    dimension(doc.blocks.new("D"), "G")
    array(doc, "D", 60, 100)
    return saved(doc, path)


def extension_dictionary(path, levels: int = 22):
    """A block placed three times, holding a line whose extension dictionary holds the next dictionary under two
    names, ``levels`` deep. The line writes its dictionary as one handle, and ezdxf's copy of the line copies the
    dictionary entry by entry, so one copy of the line made ``2 ** levels`` dictionaries (fourteen levels took 84 ms
    a copy, and each level doubles it)."""
    doc = ezdxf.new("R2010")
    line = doc.blocks.new("X").add_line((0, 0), (1, 1))
    dictionary = line.new_extension_dict().dictionary
    for _ in range(levels):
        deeper = dictionary.get_required_dict("A", hard_owned=True)
        dictionary["B"] = deeper
        dictionary = deeper
    for at in range(3):
        doc.modelspace().add_blockref("X", (at, 0))
    return saved(doc, path)


def proxy_graphic(sides: int) -> bytes:
    """A proxy graphic of one polyline of ``sides`` sides, as ezdxf's ``ProxyGraphic`` reads it: a header of the
    whole size and a count of one chunk, then the chunk: its size, type 6 (a polyline), the count, the vertices."""
    vertices = b"".join(struct.pack("<3d", i, i % 2, 0.0) for i in range(sides + 1))
    chunk = struct.pack("<2L", 8 + 4 + len(vertices), 6) + struct.pack("<L", sides + 1) + vertices
    return struct.pack("<2L", 8 + len(chunk), 1) + chunk


def made_up_entity(path, graphic: bytes, tag_bytes: int):
    """A 100 by 100 MINSERT of a block holding one entity of a type ezdxf does not know, whose proxy graphic is
    ``graphic`` in 310 tags of ``tag_bytes`` bytes: ezdxf cannot copy it, so it parsed the graphic again at every copy
    and the reader drew what came out. Written by replacing a marked line in the file ezdxf saves."""
    doc = ezdxf.new("R2010")
    doc.blocks.new("P").add_line((0, 0), (1, 1), dxfattribs={"layer": "MARKED"})
    array(doc, "P")
    doc.saveas(path)
    text = path.read_text(encoding="utf-8")
    at = text.index("  8\nMARKED\n")
    start = text.rindex("  0\nLINE\n", 0, at)
    end = text.index("  0\n", at)
    head = text[start:at].replace("  0\nLINE\n", "  0\nJJ_MADE_UP\n", 1)
    data = "".join(f"310\n{graphic[i : i + tag_bytes].hex().upper()}\n" for i in range(0, len(graphic), tag_bytes))
    path.write_text(text[:start] + head + f"  8\n0\n 92\n{len(graphic)}\n{data}100\nAcDbMadeUp\n" + text[end:], encoding="utf-8")
    return path


def reference_xdata(path):
    """A 100 by 100 MINSERT of an empty block, the reference carrying 10,000 XDATA tags: ezdxf copies the reference
    for every place, its XDATA with it, a hundred million tag copies held at once before."""
    doc = ezdxf.new("R2010")
    doc.appids.add("JJCAD")
    doc.blocks.new("EMPTY")
    array(doc, "EMPTY").set_xdata("JJCAD", [(1000, "x")] * 10_000)
    return saved(doc, path)


def faceless_mesh(path):
    """A 100 by 100 MINSERT of a mesh of 60,000 vertices and no face: ezdxf refuses to write it, so the tags it writes
    counted nothing, and copies every vertex of it. Written with one face, which is then taken out of the file."""
    doc = ezdxf.new("R2010")
    mesh = doc.blocks.new("M").add_mesh()
    with mesh.edit_data() as data:
        data.vertices = [(i, i % 2, 0) for i in range(60_000)]
        data.faces = [(0, 1, 2)]
    array(doc, "M")
    doc.saveas(path)
    text = path.read_text(encoding="utf-8")
    face = " 93\n4\n 90\n3\n 90\n0\n 90\n1\n 90\n2\n"
    assert text.count(face) == 1
    path.write_text(text.replace(face, " 93\n0\n"), encoding="utf-8")
    block = ezdxf.readfile(path).blocks.get("M")
    assert [(part.dxftype(), len(part.vertices), len(part.faces)) for part in block] == [("MESH", 60_000, 0)]
    return path


def line_with_xdata(path):
    """A 100 by 100 MINSERT of a line carrying 10,000 XDATA tags: an ordinary drawing whose entities carry another
    program's data. A copy of the line is its two ends; the data is never copied."""
    doc = ezdxf.new("R2010")
    doc.appids.add("JJCAD")
    doc.blocks.new("L").add_line((0, 0), (1, 1)).set_xdata("JJCAD", [(1000, "x")] * 10_000)
    array(doc, "L")
    return saved(doc, path)


def doubled(fill, levels: int = 14):
    """A maker of a file whose block B0 is filled by ``fill(block)`` and drawn ``2 ** levels`` times by levels of two
    (16,384 times by fourteen)."""

    def make(path):
        doc = ezdxf.new("R2010")
        fill(doc.blocks.new("B0"))
        for n in range(1, levels + 1):
            block = doc.blocks.new(f"B{n}")
            block.add_blockref(f"B{n - 1}", (0, 0))
            block.add_blockref(f"B{n - 1}", (1, 0))
        doc.modelspace().add_blockref(f"B{levels}", (0, 0))
        return saved(doc, path)

    return make


def mesh_of_5000_faces(block) -> None:
    mesh = block.add_mesh()
    with mesh.edit_data() as data:
        data.vertices = [(i // 2, i % 2, 0) for i in range(5002)]
        data.faces = [(i, i + 1, i + 2) for i in range(5000)]


def hatch_edged_by_a_spline(block) -> None:
    edges = block.add_hatch().paths.add_edge_path()
    edges.add_spline(control_points=[(i, i % 2) for i in range(5000)], knot_values=list(range(5004)), degree=3)


def attributes_on_an_array(path):
    """A 100 by 100 MINSERT of an empty block, the reference carrying 20 attributes: ezdxf copies the reference for
    every place, its attributes with it, 200,000 copies of an attribute before."""
    doc = ezdxf.new("R2010")
    doc.blocks.new("EMPTY")
    ref = array(doc, "EMPTY")
    for n in range(20):
        ref.add_attrib(f"T{n}", "v", (0, 0))
    return saved(doc, path)


def attributes_inside_an_array(path):
    """A 100 by 100 MINSERT of a block holding a reference that carries 20 attributes: the same copies, one level in."""
    doc = ezdxf.new("R2010")
    doc.blocks.new("EMPTY")
    inner = doc.blocks.new("OUTER").add_blockref("EMPTY", (0, 0))
    for n in range(20):
        inner.add_attrib(f"T{n}", "v", (0, 0))
    array(doc, "OUTER")
    return saved(doc, path)


DXF_ROWS = [
    pytest.param(doubled(mesh_of_5000_faces, 12), 0, {"3d": 2**12}, id="row 1: a mesh of 5,000 faces in a block doubled twelve times"),
    pytest.param(
        doubled(hatch_edged_by_a_spline, 12), 0, {"hatch": 2**12}, id="row 1: a hatch edged by a spline of 5,000 points in a block doubled twelve times"
    ),
    pytest.param(attributes_on_an_array, 0, {"text": 20}, id="S342 (1): 10,000 places of a reference carrying 20 attributes"),
    pytest.param(attributes_inside_an_array, 0, {"text": 200_000}, id="S342 (1): 10,000 places of a block whose reference carries 20 attributes"),
    pytest.param(dimension_chain, 0, {"dimension": 1}, id="row 3: a dimension whose geometry blocks double thirty times, placed once"),
    pytest.param(dimension_array, 0, {"dimension": 6000}, id="row 3: 6,000 places of a dimension whose geometry block holds 5,000 lines"),
    pytest.param(extension_dictionary, 3, {}, id="rows 3 and 8: a line whose extension dictionary doubles 22 times, placed three times"),
    pytest.param(
        lambda path: made_up_entity(path, proxy_graphic(84), 127), 0, {"JJ_MADE_UP": 10_000}, id="rows 3 and 6: 10,000 places of a proxy graphic of 2 KB"
    ),
    pytest.param(
        lambda path: made_up_entity(path, proxy_graphic(100_000), 10**9),
        0,
        {"JJ_MADE_UP": 10_000},
        id="row 6: 10,000 places of a proxy graphic in one long tag",
    ),
    pytest.param(reference_xdata, 0, {}, id="row 7: 10,000 places of a reference carrying 10,000 XDATA tags"),
    pytest.param(faceless_mesh, 0, {"3d": 10_000}, id="rows 8 and 16: 10,000 places of a mesh ezdxf cannot write"),
    pytest.param(line_with_xdata, 10_000, {}, id="row 12: 10,000 places of a line carrying 10,000 XDATA tags"),
]


@pytest.mark.timing
@pytest.mark.parametrize(("make", "entities", "skipped"), DXF_ROWS)
def test_a_dxf_built_on_what_the_read_never_copies_is_read_within_a_second(tmp_path, make, entities, skipped):
    """Each file here asked ezdxf's own explode for copies the reader threw away, which no count saw: none was refused
    and none was read in any time worth the name. The reader's own walk makes none of those copies, so each is an
    ordinary small drawing: read whole, what it skips counted where it stands."""
    path = make(tmp_path / "crafted.dxf")
    drawing, words, fastest, slowest = twice(read_dxf, path)
    print(f"\nDXF, {path.stat().st_size:,} bytes read in {fastest * 1000:.1f} ms (the slower of two {slowest * 1000:.1f} ms); limit {WITHIN_S * 1000:.0f} ms")
    assert drawing is not None, words
    assert len(drawing.entities) == entities and dict(drawing.skipped) == skipped
    assert fastest < WITHIN_S, f"the read took {fastest:.2f} s"


def test_the_read_copies_only_the_kinds_it_draws_and_nothing_but_their_geometry(tmp_path, monkeypatch):
    """Decision 615 (c): the DXF read makes no copy it throws away and copies no kind it skips. Every copy ezdxf makes
    during a read is seen here: of a block holding one of each kind, placed three times, only the line, the circle,
    the polyline and the spline are copied, with no XDATA, and neither the reference, its attribute, the text, the
    hatch, the dimension nor the mesh."""
    from ezdxf.entities.copy import CopyStrategy

    doc = ezdxf.new("R2010")
    doc.appids.add("JJCAD")
    block = doc.blocks.new("KINDS")
    line = block.add_line((0, 0), (1, 1))
    line.set_xdata("JJCAD", [(1000, "x")] * 50)
    line.set_app_data("JJCAD", [(1, "x")] * 5)
    line.new_extension_dict().add_xrecord("DATA").reset([(1, "x")] * 5)
    block.add_circle((0, 0), 1)
    block.add_lwpolyline([(0, 0), (1, 0), (1, 1)])
    block.add_spline([(0, 0), (1, 2), (2, 0), (3, 2)])
    block.add_text("words")
    block.add_hatch().paths.add_polyline_path([(0, 0), (1, 0), (1, 1)])
    mesh = block.add_mesh()
    with mesh.edit_data() as data:
        data.vertices, data.faces = [(0, 0, 0), (1, 0, 0), (1, 1, 0)], [(0, 1, 2)]
    doc.blocks.new("G").add_line((0, 0), (1, 0))
    dimension(block, "G")
    inner = doc.blocks.new("OUTER").add_blockref("KINDS", (0, 0))
    inner.add_attrib("TAG", "value", (0, 0))
    for at in range(3):
        doc.modelspace().add_blockref("OUTER", (at * 5, 0)).add_attrib("TAG", "value", (0, 0))
    path = saved(doc, tmp_path / "kinds.dxf")
    copied: list[tuple[str, bool]] = []
    plain = CopyStrategy.copy

    def seen(self, entity):
        made = plain(self, entity)
        copied.append((entity.dxftype(), bool(made.xdata) or bool(made.appdata) or made.has_extension_dict))
        return made

    kept = next(part for part in ezdxf.readfile(path).blocks.get("KINDS") if part.dxftype() == "LINE")
    assert kept.xdata and kept.appdata and kept.has_extension_dict, "the file's line holds all three"
    monkeypatch.setattr(CopyStrategy, "copy", seen)
    drawing = read_dxf(path)
    assert sorted(copied) == sorted([("LINE", False), ("CIRCLE", False), ("LWPOLYLINE", False), ("SPLINE", False)] * 3)
    assert len(drawing.entities) == 3 * (1 + 1 + 2 + 1)
    assert dict(drawing.skipped) == {"text": 3 + 3 + 3, "hatch": 3, "3d": 3, "dimension": 3}  # each reference's attribute, each block's, and the text


def test_under_a_scale_that_differs_a_polyline_s_arcs_and_a_circle_are_carried_as_ezdxf_carries_them(tmp_path):
    """The walk's own transform keeps ezdxf's rules: with X scaled by two, a polyline with a bulge becomes its pieces,
    the arc an elliptical one; a circle of no radius cannot be an ellipse and is counted by its name; a polyface mesh
    is told before any copy and counted as 3D."""
    doc = ezdxf.new("R2010")
    block = doc.blocks.new("B")
    block.add_lwpolyline([(0, 0, 0.5), (2, 0, 0), (2, 2, 0)], format="xyb")
    block.add_circle((0, 0), dxf.SMALL)
    block.add_polyface().append_face([(0, 0, 0), (1, 0, 0), (1, 1, 0)])
    doc.modelspace().add_blockref("B", (0, 0)).dxf.xscale = 2
    drawing = read_dxf(saved(doc, tmp_path / "uneven.dxf"))
    assert [entity.type for entity in drawing.entities] == ["ellipse_arc", "line"]
    assert dict(drawing.skipped) == {"CIRCLE": 1, "3d": 1}


def test_what_cannot_be_placed_is_skipped_and_counted_and_said_once_for_its_reference(tmp_path, monkeypatch, caplog):
    """A reference to a block the file does not define is skipped at each of its places and counted an INSERT each,
    and said once however often it is reached; a place whose block cannot be copied is skipped alone and the places
    after it drawn; a reference that cannot be placed at all is skipped at every place."""
    from ezdxf.entities.insert import Insert

    doc = ezdxf.new("R2010")
    holder = doc.blocks.new("HOLDER")
    ref = holder.add_blockref("MISSING", (0, 0))
    ref.dxf.row_count, ref.dxf.column_count, ref.dxf.row_spacing, ref.dxf.column_spacing = 2, 5, 1, 1
    for at in range(3):
        doc.modelspace().add_blockref("HOLDER", (at, 0))
    with caplog.at_level("WARNING", logger="jjcad.core.sketch.dxf"):
        drawing = read_dxf(saved(doc, tmp_path / "missing.dxf"))
    assert not drawing.entities and dict(drawing.skipped) == {"INSERT": 3 * 10}
    assert [record.getMessage() for record in caplog.records] == ["block MISSING not exploded: the file defines no block of that name"]

    doc = ezdxf.new("R2010")
    block = doc.blocks.new("B")
    block.add_line((0, 0), (1, 1))
    block.add_line((1, 1), (2, 0))
    array(doc, "B", 1, 3)
    path = saved(doc, tmp_path / "places.dxf")
    plain, calls = dxf._Reader._copied, []

    def first_fails(self, part):
        calls.append(part)
        if len(calls) == 1:
            raise ArithmeticError("damaged past copying")
        return plain(self, part)

    monkeypatch.setattr(dxf._Reader, "_copied", first_fails)
    drawing = read_dxf(path)
    assert len(drawing.entities) == 4 and dict(drawing.skipped) == {"INSERT": 1}, "the first place skipped whole, the two after it drawn"
    monkeypatch.setattr(dxf._Reader, "_copied", plain)

    def no_place(self):
        raise ArithmeticError("damaged past placing")

    monkeypatch.setattr(Insert, "matrix44", no_place)
    drawing = read_dxf(path)
    assert not drawing.entities and dict(drawing.skipped) == {"INSERT": 3}


def test_the_walk_keeps_its_own_edges_were_the_count_before_it_ever_short(tmp_path, monkeypatch):
    """Each refusal the count makes before the read, the walk makes itself: a block that holds itself, blocks nested
    one deeper than the most, and the piece past the most; and the count makes each without the walk."""

    def chain(blocks: int, first: str | None = None):
        doc = ezdxf.new("R2010")
        doc.blocks.new("B0").add_line((0, 0), (1, 1))
        for n in range(1, blocks):
            doc.blocks.new(f"B{n}").add_blockref(f"B{n - 1}", (0, 0))
        if first:
            doc.modelspace().add_blockref(first, (0, 0))
        doc.modelspace().add_blockref(f"B{blocks - 1}", (0, 0))
        return saved(doc, tmp_path / f"chain{blocks}{first or ''}.dxf")

    loop = ezdxf.new("R2010")
    loop.blocks.new("LOOP").add_blockref("LOOP", (1, 0))
    loop.modelspace().add_blockref("LOOP", (0, 0))
    looped = saved(loop, tmp_path / "loop.dxf")
    with pytest.raises(ImportFileError, match="nested more than 200 deep"):  # the count alone, the block summed shallower first
        dxf.repeated_by(ezdxf.readfile(chain(imported.NESTED_MOST + 101, "B150")))
    assert dxf.repeated_by(ezdxf.readfile(chain(imported.NESTED_MOST, "B100"))) == 100 + 1, "B100's chain a second time: its 100 places below it and its line"
    assert dxf.repeated_by(ezdxf.readfile(looped)) == float("inf")

    monkeypatch.setattr(dxf, "refuse_past_the_most", lambda doc, name, sums=None: None)  # the walk alone from here
    with pytest.raises(ImportFileError) as caught:
        read_dxf(looped)
    assert str(caught.value) == "loop.dxf was not read: a block in it holds itself, so its drawing has no end."
    assert [entity.type for entity in read_dxf(chain(imported.NESTED_MOST)).entities] == ["line"]
    with pytest.raises(ImportFileError, match="chain201.dxf was not read: its blocks are nested more than 200 deep"):
        read_dxf(chain(imported.NESTED_MOST + 1))

    reader = dxf._Reader("edge.dxf", None)
    one, other = object(), object()
    reader.spend(one, 7)  # an entity's first reach: all its own
    reader.spend(one, 7)
    reader.spend(other, 5, 1)  # five places of a reference first reached: one its own
    assert reader.again == 7 + 4
    reader.spend(other, imported.EXPANDED_MOST - 11, 0)
    assert reader.again == imported.EXPANDED_MOST  # exactly the most: spent, not refused
    with pytest.raises(ImportFileError, match="edge.dxf was not read: its block references would draw more than 20,000 pieces"):
        reader.spend(other, 1, 0)

    monkeypatch.setattr(dxf, "_grid", lambda entity: (0, 0))  # a grid of no places: reached, nothing of its block drawn
    doc = ezdxf.readfile(chain(3))
    reader = dxf._Reader("none.dxf", doc)
    for entity in doc.modelspace():
        reader.whole(entity)
    assert not reader.drawing.entities and not reader.drawing.skipped and reader.again == 0


def plan(blocks: int, each: int):
    """A plan as a drawing office draws one: ``blocks`` references to a block of ``each`` lines."""
    doc = ezdxf.new("R2010")
    block = doc.blocks.new("CHAIR")
    for i in range(each):
        block.add_line((i, 0), (i + 1, 1))
    for at in range(blocks):
        doc.modelspace().add_blockref("CHAIR", (at * 30, 0))
    return doc


def test_what_the_count_sums_before_the_read_is_what_the_read_spends(tmp_path):
    """The refusal before anything is read is the walk's own costs summed from the blocks (``drawn_by``), not a second
    rule: for files of every shape the walk meets, a spline of each kind among them (fit points, closed, control
    points, and a rational one costed by the curve a place copies), the sum equals what the read then spends, to the
    piece. (The two are apart only where a place cannot be built, which the count takes as built, and where a place
    lays a tilted rational spline flat, which the walk spends as it meets it: each has its own test.)"""
    nested = ezdxf.new("R2010")
    b0 = nested.blocks.new("B0")
    b0.add_line((0, 0), (1, 1))
    b0.add_lwpolyline([(0, 0), (1, 0), (1, 1), (0, 1)])
    b0.add_spline([(0, 0), (1, 2), (2, 0), (3, 2)])
    closed_spline(b0, 12)
    b0.add_open_spline([(0, 0), (1, 3), (2, -1), (3, 2), (4, 0)])
    quarter(b0, 10.0)
    b0.add_text("words")
    b0.add_mesh()
    for n in range(1, 6):
        block = nested.blocks.new(f"B{n}")
        block.add_blockref(f"B{n - 1}", (0, 0))
        block.add_blockref(f"B{n - 1}", (1, 0)).add_attrib("TAG", "value", (0, 0))
        block.add_circle((0, 0), n)
    nested.modelspace().add_blockref("B5", (0, 0))
    nested.modelspace().add_blockref("B3", (9, 0))
    nested.modelspace().add_blockref("MISSING", (0, 0))
    array(nested, "B2", 3, 4)
    array(nested, "MISSING", 2, 5)
    nested.blocks.new("EMPTY")
    array(nested, "EMPTY", 7, 1).dxf.row_spacing = 0  # a count with no spacing is one place
    spelled = plan(0, 6)  # one block named in 32 spellings, each twice: ezdxf finds a block whatever the case of its name
    for n in range(64):
        spelled.modelspace().add_blockref("".join(c.upper() if n >> i & 1 else c.lower() for i, c in enumerate("CHAIR")), (n, 0))
    sums = dxf._Sums(spelled)
    assert [dxf.drawn_by(spelled, entity, sums) for entity in spelled.modelspace()] == [1.0 + 6] * 64
    assert len(sums.found) == 32 and len(sums.counted) == 1, "32 spellings of one name are one block, summed once"
    for name, doc in (("nested", nested), ("plan", plan(40, 6)), ("spelled", spelled), ("no references", ezdxf.new("R2010"))):
        doc = ezdxf.readfile(saved(doc, tmp_path / f"{name}.dxf"))
        counted = dxf.repeated_by(doc)
        reader = dxf._Reader(name, doc)
        for entity in doc.modelspace():
            reader.whole(entity)
        assert reader.again == counted, name
    assert counted == 0


def test_the_read_itself_refuses_past_the_most_were_the_count_before_it_ever_short(tmp_path, monkeypatch):
    """The limit is the work counted as it is done: with the count before the read taken away, sixteen levels of two
    are refused by the walk itself once it has spent what the file may ask for, never read to the end."""
    doc = ezdxf.new("R2010")
    doc.blocks.new("B0").add_line((0, 0), (1, 1))
    for n in range(1, 17):
        block = doc.blocks.new(f"B{n}")
        block.add_blockref(f"B{n - 1}", (0, 0))
        block.add_blockref(f"B{n - 1}", (1, 0))
    doc.modelspace().add_blockref("B16", (0, 0))
    path = saved(doc, tmp_path / "doubling.dxf")
    with pytest.raises(ImportFileError, match=r"its block references repeat 196,573 pieces, .* more than the 20,000 JJ CAD reads"):
        read_dxf(path)
    monkeypatch.setattr(dxf, "refuse_past_the_most", lambda doc, name, sums=None: None)
    with pytest.raises(ImportFileError) as caught:
        read_dxf(path)
    assert (
        str(caught.value)
        == "doubling.dxf was not read: its block references would draw more than 20,000 pieces, the most JJ CAD reads that way from one file."
    )
    assert caught.value.code == "import.file.too_much"


def test_a_plan_s_size_does_not_raise_what_its_block_references_may_repeat(tmp_path):
    """Decision 616 (b) for a DXF: the most is a fixed 20,000 pieces again, as before the item. 800 references to a
    block of 24 lines repeat 19,176 (each reference's first place and the block's own lines are the file's) and are
    read; 1,000 repeat 23,976 and are refused, though the file holds 140,000 bytes and more, five and more for each
    piece (its size once let it through); the same 24,000 lines asked for by one MINSERT in a file of 20,000 bytes
    are refused in the same sentence, with its own count."""
    assert len(read_dxf(saved(plan(800, 24), tmp_path / "smaller.dxf")).entities) == 19_200
    path = saved(plan(1000, 24), tmp_path / "plan.dxf")
    assert path.stat().st_size > 140_000
    doc = plan(0, 24)
    array(doc, "CHAIR", 1000, 1)
    for refused, count in ((path, "23,976"), (saved(doc, tmp_path / "array.dxf"), "24,975")):
        with pytest.raises(ImportFileError) as caught:
            read_dxf(refused)
        assert str(caught.value) == (
            f"{refused.name} was not read: its block references repeat {count} pieces, a curve counted by its points and each copy of a block once, "
            "more than the 20,000 JJ CAD reads that way from one file."
        )


# -- the SVG walk: every element marked, once, at any depth (S343 rows 4, 5, 9, 10, 11 and 13) -----------------------------


@pytest.mark.timing
@pytest.mark.parametrize(
    "children",
    [
        pytest.param("<desc/>" * 1000, id="row 4: a switch of 1,000 children none of which is chosen"),
        pytest.param('<g requiredExtensions=""/>' * 10_000 + '<path d="M0 0"/>', id="row 9: a switch passing over 10,000 children to the one it draws"),
    ],
)
def test_a_switch_s_tested_children_are_counted_at_every_copy_and_refused_within_a_second(tmp_path, children):
    """Mr. Hamilton's FAIL and the reviewer's blocker: a ``switch`` under a repeated ``use`` tests every child it
    passes over at every copy, and only the switch and the child it chose were counted: 16 million tests for nothing."""
    path = tmp_path / "switch.svg"
    path.write_text(doubling_svg(14, f'<switch id="g0">{children}</switch>'), encoding="utf-8")
    _drawing, words, fastest, slowest = twice(read_svg, path)
    print(f"\nSVG, 14 levels of two of a switch refused in {fastest * 1000:.1f} ms (the slower of two {slowest * 1000:.1f} ms)")
    assert (
        words
        == "switch.svg was not read: its use elements would reach more than 100,000 elements of it again, drawn or not, the most JJ CAD follows in one file."
    )
    assert one_sentence(words) and fastest < WITHIN_S, f"the refusal took {fastest:.2f} s"


@pytest.mark.timing
def test_a_use_under_fifty_thousand_groups_costs_no_more_than_one_at_the_top(tmp_path):
    """Mr. Hamilton's FAIL and the reviewer's blocker: each ``use`` climbed from itself to the root to see whether its
    target holds it, at every copy, so fourteen levels of two inside 50,000 groups took 1,600 million steps nothing
    counted. Whether one element holds another is now two comparisons: the file is 16,384 lines, read as one is."""
    path = tmp_path / "deep.svg"
    path.write_text(doubling_svg(14, before="<g>" * 50_000, after="</g>" * 50_000), encoding="utf-8")
    drawing, words, fastest, slowest = twice(read_svg, path)
    print(f"\nSVG, 14 levels of two inside 50,000 groups read in {fastest * 1000:.1f} ms (the slower of two {slowest * 1000:.1f} ms)")
    assert drawing is not None, words
    assert len(drawing.entities) == 2**14 and not drawing.skipped
    assert fastest < WITHIN_S, f"the read took {fastest:.2f} s"


@pytest.mark.timing
def test_twenty_thousand_uses_under_fifty_thousand_groups_are_read_within_a_second(tmp_path):
    """The reviewer's flat variant: uses of one id, none repeated, each under a deep chain of groups, cost the chain's
    depth each (here a thousand million steps of the climb, with nothing counted); they are 20,000 lines, 19,999 of
    them drawn again."""
    uses = '<use xlink:href="#p"/>' * 20_000
    path = tmp_path / "flat.svg"
    path.write_text(
        f'{HEAD}<defs><path id="p" d="M0 0 L1 1"/>{"<g>" * 50_000}<g id="all">{uses}</g>{"</g>" * 50_000}</defs><use xlink:href="#all"/></svg>',
        encoding="utf-8",
    )
    drawing, words, fastest, slowest = twice(read_svg, path)
    print(f"\nSVG, 20,000 uses under 50,000 groups read in {fastest * 1000:.1f} ms (the slower of two {slowest * 1000:.1f} ms)")
    assert drawing is not None, words
    assert len(drawing.entities) == 20_000
    assert fastest < WITHIN_S, f"the read took {fastest:.2f} s"


@pytest.mark.timing
def test_nested_ids_each_used_once_draw_their_shared_path_again_and_are_refused_within_a_second(tmp_path):
    """Mr. Hamilton's FAIL: a target's first use was free for each target, and nested targets share what they hold, so
    300 nested groups each used once drew the innermost path 300 times with nothing counted (his file's path has
    30,000 sides: nine million lines; this one's 10,000, so that the refusal's time has room on a slower machine).
    Every element reached is marked, so the path's first drawing is the file's own and its second is counted,
    whichever id the ``use`` named."""
    nested = "".join(f'<g id="n{i}">' for i in range(300)) + f'<path d="M0 0{"h1" * 10_000}"/>' + "</g>" * 300
    path = tmp_path / "nested.svg"
    path.write_text(f"{HEAD}<defs>{nested}</defs>{''.join(f"<use xlink:href='#n{i}'/>" for i in range(300))}</svg>", encoding="utf-8")
    drawing, words, fastest, slowest = twice(read_svg, path)
    print(f"\nSVG, 300 nested ids each used once {'refused' if words else 'read'} in {fastest * 1000:.1f} ms (the slower of two {slowest * 1000:.1f} ms)")
    assert drawing is None, f"read: {len(drawing.entities):,} pieces drawn, none counted"
    assert words == "nested.svg was not read: its use elements would draw more than 20,000 pieces, the most JJ CAD reads that way from one file."
    assert fastest < WITHIN_S, f"the refusal took {fastest:.2f} s"


def test_an_element_s_first_reach_is_the_file_s_own_wherever_it_stands_and_every_reach_after_is_counted(tmp_path):
    """The mark is each element's, not each ``use``'s target's: a group drawn where it stands and then used is drawn
    again by that one use; an inner id used first and its outer group after draws the inner twice."""

    def reader(body: str) -> svg._Reader:
        path = tmp_path / "marks.svg"
        path.write_text(f"{HEAD}{body}</svg>", encoding="utf-8")
        root = svg.ET.fromstring(path.read_bytes())
        made = svg._Reader("marks.svg", root, (100.0, 100.0))
        for child in root:
            made.walk(child, svg.IDENTITY, "0")
        return made

    lines = '<path d="M0 0 L1 1 L2 0"/>'
    stood = reader(f'<g id="a">{lines}</g><use xlink:href="#a"/>')
    assert (stood.expanded, stood.elements, len(stood.drawing.entities)) == (2, 2, 4)  # the group and its path again
    inner = reader(f'<defs><g id="outer"><g id="inner">{lines}</g></g></defs><use xlink:href="#inner"/><use xlink:href="#outer"/>')
    assert (inner.expanded, inner.elements) == (2, 2)  # ``outer`` itself is reached once; ``inner`` and its path twice
    once = reader(f'<defs><g id="a">{lines}</g></defs><use xlink:href="#a"/>')
    assert (once.expanded, once.elements, once.followed) == (0, 0, 0)
    itself = reader('<use id="u" xlink:href="#u"/>')  # a use of itself holds itself: refused where it stands, nothing walked again
    assert (itself.elements, dict(itself.drawing.skipped)) == (0, {"unreadable": 1})
    two = reader(f"{lines}{lines}")
    first, second = list(two.names)[-2:]
    assert two.names[first] is two.names[second] and two.names[first] == (svg.SVG_NS, "path"), "one pair of strings for every element of one tag"


def test_an_element_s_markup_is_worked_out_once_however_often_it_is_reached(tmp_path, monkeypatch):
    """What a reach reads again of an element is summed from its attributes the first time and kept: an element of
    many attributes that hold nothing reads no character, and must not cost their count at every reach."""
    summed = []
    plain = svg._values
    monkeypatch.setattr(svg, "_values", lambda el: summed.append(el.get("id")) or plain(el))
    path = tmp_path / "markup.svg"
    path.write_text(
        f'{HEAD}<defs><g id="a" data-a="" data-b="12345"><path id="p" d="M0 0 L1 1"/></g></defs>{"<use xlink:href='#a'/>" * 40}</svg>', encoding="utf-8"
    )
    assert len(read_svg(path).entities) == 40
    assert sorted(summed) == ["a", "p"], "each element reached again, once"
    assert plain(svg.ET.fromstring('<g id="abc" d="M0 0" points="1,2" transform="scale(2)" x="12"/>')) == 3 + 2, "the three parsed once are not read again"


def test_a_straight_bezier_a_polygon_s_closing_side_and_a_path_with_no_data_read_as_before(tmp_path):
    """The mutation step's survivors on lines the rebuild moved: what they draw is unchanged."""
    path = tmp_path / "shapes.svg"
    path.write_text(
        f'{HEAD}<path d="M0 0 C1 0 2 0 3 0"/><polygon points="10,0 14,0 14,3 10,3"/><polygon points="20,0 25,0"/><polyline points="30,0 31,0 31,1"/><path/></svg>',
        encoding="utf-8",
    )
    drawing = read_svg(path)
    ends = [(entity.start, entity.end) for entity in drawing.entities]
    assert ends == [
        ((0.0, 0.0), (3.0, 0.0)),  # the straight Bezier: its chord, from its first point
        ((10.0, 0.0), (14.0, 0.0)),
        ((14.0, 0.0), (14.0, -3.0)),
        ((14.0, -3.0), (10.0, -3.0)),
        ((10.0, -3.0), (10.0, 0.0)),  # the polygon's closing side, from its last point to its first
        ((20.0, 0.0), (25.0, 0.0)),  # two points are one side, never closed onto itself
        ((30.0, 0.0), (31.0, 0.0)),
        ((31.0, 0.0), (31.0, -1.0)),
    ]
    assert not drawing.notes and not drawing.skipped, "a path with no data draws nothing and is no damage"


@pytest.mark.timing
def test_a_thousand_uses_of_a_thousand_bare_elements_are_refused_within_a_second(tmp_path):
    """Mr. Hamilton's FLAG and the reviewer's note: an element with nothing in it reads no character and still costs
    a walk, so a cap on characters alone let a million walks through. Elements reached again have their own cap."""
    path = tmp_path / "bare.svg"
    path.write_text(f'{HEAD}<defs><g id="b">{"<g/>" * 1000}</g></defs>{"<use xlink:href='#b'/>" * 1000}</svg>', encoding="utf-8")
    assert path.stat().st_size < 30_000
    _drawing, words, fastest, slowest = twice(read_svg, path)
    print(f"\nSVG, 1,000 uses of 1,000 bare elements refused in {fastest * 1000:.1f} ms (the slower of two {slowest * 1000:.1f} ms)")
    assert (
        words
        == "bare.svg was not read: its use elements would reach more than 100,000 elements of it again, drawn or not, the most JJ CAD follows in one file."
    )
    assert fastest < WITHIN_S, f"the refusal took {fastest:.2f} s"


def test_exactly_the_most_elements_reached_again_are_read_and_one_more_is_refused(tmp_path):
    def uses(n: int):
        path = tmp_path / f"bare{n}.svg"
        path.write_text(f'{HEAD}<defs><g id="b">{"<g/>" * 999}</g></defs>{"<use xlink:href='#b'/>" * n}</svg>', encoding="utf-8")
        return path

    assert imported.REACHED_MOST == 100_000  # each use after the first reaches the group and its 999 again: 1,000 elements
    assert not read_svg(uses(101)).entities
    with pytest.raises(ImportFileError, match="would reach more than 100,000 elements of it again"):
        read_svg(uses(102))


def test_a_path_s_data_a_polyline_s_points_and_a_transform_are_parsed_once_however_often_they_are_used(tmp_path, monkeypatch):
    """A copy costs the pieces it draws, not the reading of its text again: the three long attributes are parsed the
    first time their element is reached and never after, a transform that does not read as much as one that does."""
    parsed = {"paths": 0, "numbers": 0, "transforms": 0}
    plain = (svg.path_segments, svg.numbers, svg.parse_transform)
    monkeypatch.setattr(svg, "path_segments", lambda d: parsed.__setitem__("paths", parsed["paths"] + 1) or plain[0](d))
    monkeypatch.setattr(svg, "numbers", lambda text: parsed.__setitem__("numbers", parsed["numbers"] + 1) or plain[1](text))
    monkeypatch.setattr(svg, "parse_transform", lambda text: parsed.__setitem__("transforms", parsed["transforms"] + 1) or plain[2](text))
    shapes = '<path d="M0 0 L1 1" transform="scale(2)"/><polyline points="0,0 1,0 1,1"/><g transform="nonsense(1)"><path d="M0 0 L5 5"/></g>'
    path = tmp_path / "once.svg"
    path.write_text(f'{HEAD}<defs><g id="a">{shapes}</g></defs>{"<use xlink:href='#a'/>" * 50}</svg>', encoding="utf-8")
    drawing = read_svg(path)
    assert len(drawing.entities) == 50 * 3 and drawing.skipped["unreadable"] == 50  # the group of the transform nobody knows, each time
    assert parsed["paths"] == 1, "the second path is inside the group that is skipped"
    assert parsed["transforms"] == 1 + 50 + 4, "the root's, each use's own, and once for each of the four elements used"
    assert parsed["numbers"] == 2 + 1, "the root's viewBox, read twice for its size, and the polyline's points"


def test_a_message_never_quotes_more_than_a_few_characters_of_the_file(tmp_path, caplog):
    """A transform that does not read is kept with its refusal and told at every reach: its words quote the first 60
    characters of it, so neither the message nor the log grows with the file."""
    long = "nonsense(" + "9" * 5000 + ")"
    with pytest.raises(ValueError) as unknown:
        svg.parse_transform(long)
    with pytest.raises(ValueError) as wrong:
        svg.parse_transform("matrix(" + "1 " * 5000 + ")")
    assert len(str(unknown.value)) < 120 and len(str(wrong.value)) < 120 and str(unknown.value).startswith("the transform 'nonsense(999")
    assert svg.QUOTED_MOST == 60 and svg._clipped("x" * 60) == "x" * 60 and svg._clipped("x" * 61) == "x" * 60 + "..."
    assert svg.parse_transform("translate(3)") == (1.0, 0.0, 0.0, 1.0, 3.0, 0.0)
    path = tmp_path / "long.svg"
    path.write_text(f'{HEAD}<defs><g id="a" transform="{long}"/></defs>{"<use xlink:href='#a'/>" * 30}</svg>', encoding="utf-8")
    with caplog.at_level("INFO", logger="jjcad.core.sketch.svg"):
        assert read_svg(path).skipped["unreadable"] == 30
    assert sum(len(record.getMessage()) for record in caplog.records) < 30 * 200


@pytest.mark.timing
@pytest.mark.parametrize(
    "element",
    [
        pytest.param('<rect width="' + "1" * 100_000 + '!" height="5"/>', id="a length of 100,000 digits and a stray character"),
        pytest.param('<g transform="' + "matrix(" * 100_000 + '"><path d="M0 0 L1 1"/></g>', id="a transform of 100,000 opened brackets"),
    ],
)
def test_an_attribute_that_does_not_read_is_found_wrong_in_one_pass_whatever_its_length(tmp_path, element):
    """Found in the session's own reading of the walk: with no ``use`` at all, a long attribute that does not read
    cost the square of its length, every split of a number's digits tried in turn and every bracket's close looked
    for to the end of the text (20,000 digits took 7.5 s, 20,000 brackets 5.3 s). Each is found wrong in one pass, its
    element counted as one that could not be read and the rest of the file read."""
    path = tmp_path / "long.svg"
    path.write_text(f'{HEAD}{element}<path d="M0 0 L9 9"/></svg>', encoding="utf-8")
    drawing, words, fastest, slowest = twice(read_svg, path)
    print(f"\nSVG, {len(element):,} characters that do not read: read in {fastest * 1000:.1f} ms (the slower of two {slowest * 1000:.1f} ms)")
    assert drawing is not None, words
    assert len(drawing.entities) == 1 and dict(drawing.skipped) == {"unreadable": 1}
    assert fastest < WITHIN_S, f"the read took {fastest:.2f} s"


def test_lengths_and_transforms_read_as_before():
    assert [svg.length_mm(text) for text in ("10mm", " 2.5in ", "1e2", ".5cm", "+3.", "50%", "2em", None)] == [
        10.0,
        63.5,
        100 * svg.PX_MM,
        5.0,
        3 * svg.PX_MM,
        None,
        None,
        None,
    ]
    for text in ("ten", "1 2", "1.2.3", "--1", "1e+", ""):
        with pytest.raises(ValueError):
            svg.length_mm(text)
    assert svg.parse_transform("translate(3, 4) scale(2)") == (2.0, 0.0, 0.0, 2.0, 3.0, 4.0)
    assert svg.parse_transform(" rotate (90) ")[:4] == pytest.approx((0.0, 1.0, -1.0, 0.0))
    for text in ("translate((1)", "matrix(1 2 3", "scale(1) nonsense", "translate(1,2,3)"):
        with pytest.raises(ValueError):
            svg.parse_transform(text)


# -- the fixed most on a real drawing (decision 616 (b)) --------------------------------------------------------------------


def ring(cx: float, cy: float, rx: float, ry: float, sides: int, turn: int) -> str:
    """A closed outline of ``sides`` pieces round an ellipse, two cubics then a line, as a glyph's outline runs."""
    at = [(cx + rx * math.cos(turn * math.tau * k / sides), cy + ry * math.sin(turn * math.tau * k / sides)) for k in range(sides)]
    d = [f"M {at[0][0]:.6f} {at[0][1]:.6f}"]
    for k in range(1, sides + 1):
        (x0, y0), (x1, y1) = at[k - 1], at[k % sides]
        if k % 3:
            bx, by = cx + ((x0 + x1) / 2 - cx) * 1.04, cy + ((y0 + y1) / 2 - cy) * 1.04
            d.append(f"C {(x0 + bx) / 2:.6f} {(y0 + by) / 2:.6f} {(x1 + bx) / 2:.6f} {(y1 + by) / 2:.6f} {x1:.6f} {y1:.6f}")
        else:
            d.append(f"L {x1:.6f} {y1:.6f}")
    return " ".join(d) + " Z"


def glyph_text(characters: int) -> tuple[str, int]:
    """A text as Cairo's SVG surface writes one, which pdf2svg and the PDF converters built on it give for a page of
    a PDF: each of 80 glyphs a ``symbol`` holding one path, an outer and an inner outline of 12 to 44 pieces together
    (28 on average), and each character a ``use`` of its glyph at its place. Returns the file's text and the pieces
    the characters draw."""
    sizes = [12 + (n * 7) % 33 for n in range(80)]
    glyphs = "".join(
        f'<symbol overflow="visible" id="glyph0-{n}"><path style="stroke:none;" d="{ring(2.5, -3.5, 2.0, 3.3, max(6, size * 2 // 3), 1)} '
        f'{ring(2.5, -3.5, 1.2, 2.2, size - max(6, size * 2 // 3), -1)}"/></symbol>'
        for n, size in enumerate(sizes)
    )
    which = [(i * 37 + i // 7) % 80 for i in range(characters)]
    uses = "".join(f'<use xlink:href="#glyph0-{n}" x="{56.8 + (i % 90) * 5.3:.6f}" y="{70 + (i // 90) * 12.0:.6f}"/>' for i, n in enumerate(which))
    head = '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="210mm" height="1400mm" viewBox="0 0 595 3968">'
    return f'{head}<defs><g>{glyphs}</g></defs><g id="surface1"><g style="fill:rgb(0%,0%,0%);fill-opacity:1;">{uses}</g></g></svg>', sum(
        sizes[n] for n in which
    )


def test_a_text_drawn_glyph_by_glyph_is_read_whole_under_the_rule_and_refused_past_its_ceiling(tmp_path):
    """Decision 615 (e) (item E28): a file may draw again a hundred times what it draws once, at least 20,000 pieces
    and never past 500,000. A text of 10,000 characters as a PDF converter writes one draws 12,224 pieces once (80
    glyphs of 2,224 pieces and 10,000 references) and 269,649 again, which decision 616 (b)'s fixed 20,000 refused (S344
    (7)): it is read whole. One of 20,000 characters would draw some 540,000 again, past the ceiling any file has: refused
    in one sentence naming it. Fails first with the fixed most: the text is refused."""
    text, pieces = glyph_text(10_000)
    path = tmp_path / "page.svg"
    path.write_text(text, encoding="utf-8")
    drawing = read_svg(path)
    assert len(drawing.entities) == pieces == 279_649 and not drawing.skipped and not drawing.notes
    text, _pieces = glyph_text(20_000)
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ImportFileError) as caught:
        read_svg(path)
    words = str(caught.value)
    assert words == "page.svg was not read: its use elements would draw more than 500,000 pieces, the most JJ CAD reads that way from any file."
    assert caught.value.code == "import.file.too_much" and one_sentence(words)


# -- costs with no reference at all, in code older than the item (S345 (1) to (3); session PP72) ----------------------------


def wavy(points: int, radius: float = 100.0) -> list[tuple[float, float]]:
    """The fit points of a closed curve, a circle with seven waves in it, no two of them together."""
    turns = [math.tau * k / points for k in range(points)]
    return [((radius + 5 * math.sin(7 * t)) * math.cos(t), (radius + 5 * math.sin(7 * t)) * math.sin(t)) for t in turns]


def closed_spline(space, points: int):
    spline = space.add_spline(wavy(points))
    spline.closed = True
    return spline


def test_the_seam_s_tangent_is_the_closed_cubic_s_own_whatever_the_count_of_points():
    """The closed cubic's equations written out whole and solved directly, as the code stood before the item: the
    solve whose time grows with the count of points gives the same tangent at the seam, from three points up."""
    import numpy as np

    rng = random.Random(7)
    for n in (3, 4, 5, 6, 9, 50, 400):
        points = [(rng.uniform(-100, 100), rng.uniform(-100, 100)) for _ in range(n)]
        steps = [math.dist(points[i], points[(i + 1) % n]) for i in range(n)]
        slopes = np.array([[(points[(i + 1) % n][axis] - points[i][axis]) / steps[i] for axis in (0, 1)] for i in range(n)])
        system, rhs = np.zeros((n, n)), np.zeros((n, 2))
        for i in range(n):  # second derivatives equal at every fit point, the seam among them
            system[i, i - 1] += steps[i - 1]
            system[i, i] += 2.0 * (steps[i - 1] + steps[i])
            system[i, (i + 1) % n] += steps[i]
            rhs[i] = 6.0 * (slopes[i] - slopes[i - 1])
        second = np.linalg.solve(system, rhs)
        whole = slopes[0] - steps[0] * (2.0 * second[0] + second[1]) / 6.0
        assert splines.periodic_tangent(points) == pytest.approx((whole[0], whole[1]), abs=1e-9), f"{n} points"
    assert splines.periodic_tangent([(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)]) == pytest.approx((0.75, -0.75), abs=1e-12)  # N12's square


@pytest.mark.timing
def test_a_closed_fit_spline_of_twenty_thousand_points_is_read_within_a_second(tmp_path):
    """Mr. Hamilton's FAIL (S345 (1)), no reference needed: the seam's tangent of a closed fit spline was solved from
    a system written out whole, the square of the points in memory and their cube in time (20,000 points: 3.2 GB, and
    minutes). Its three terms a row are solved in a time that grows with the points."""
    doc = ezdxf.new("R2010")
    closed_spline(doc.modelspace(), 20_000)
    path = saved(doc, tmp_path / "closed.dxf")
    drawing, words, fastest, slowest = twice(read_dxf, path)
    print(f"\nDXF, a closed fit spline of 20,000 points ({path.stat().st_size:,} bytes) read in {fastest * 1000:.1f} ms (the slower of two {slowest * 1000:.1f} ms)")
    assert drawing is not None, words
    (spline,) = drawing.entities
    assert spline.type == "spline" and spline.closed and len(spline.fit) == 20_000 and not drawing.skipped
    assert fastest < WITHIN_S, f"the read took {fastest:.2f} s"


@pytest.mark.timing
def test_a_closed_fit_spline_s_copies_cost_what_the_count_says_and_are_read_or_refused_within_a_second(tmp_path):
    """The same cost at every copy of a block, where the count charges a fit spline its points (``_cost``): three
    places of a closed spline of 9,000 points repeat 18,002 pieces, under the most, and took the square of 9,000 three
    times over; they are read within a second, and what the count sums before the read is what the read spends.
    Fourteen levels of two of the 20,000-point spline are refused by that count, nothing read."""
    doc = ezdxf.new("R2010")
    closed_spline(doc.blocks.new("WAVE"), 9000)
    for at in range(3):
        doc.modelspace().add_blockref("WAVE", (at * 300, 0))
    path = saved(doc, tmp_path / "copies.dxf")
    drawing, words, fastest, slowest = twice(read_dxf, path)
    print(f"\nDXF, three places of a closed fit spline of 9,000 points read in {fastest * 1000:.1f} ms (the slower of two {slowest * 1000:.1f} ms)")
    assert drawing is not None, words
    assert [(entity.type, len(entity.fit)) for entity in drawing.entities] == [("spline", 9000)] * 3
    assert fastest < WITHIN_S, f"the read took {fastest:.2f} s"
    doc = ezdxf.readfile(path)
    reader = dxf._Reader("copies.dxf", doc)
    for entity in doc.modelspace():
        reader.whole(entity)
    assert reader.again == dxf.repeated_by(doc) == 2 * (1 + 9000), "two more copies of the spline and its points; each reference's one place is the file's own"
    words, fastest, _slowest = refusal_of(read_dxf, doubled(lambda block: closed_spline(block, 20_000))(tmp_path / "doubled.dxf"))
    again = 2**14 * 20_001 + (2**15 - 1) - 20_001 - 2 * 14 - 1  # every copy and every place, less what the file holds itself
    assert f"its block references repeat {again:,} pieces" in words and one_sentence(words) and fastest < WITHIN_S


def refusal_of(read, path) -> tuple[str, float, float]:
    drawing, words, fastest, slowest = twice(read, path)
    assert drawing is None and words, f"{path.name} was read, not refused"
    return words, fastest, slowest


ROOT_HALF = math.sqrt(0.5)
ASKED = 1e-6 / 25.4  # 0.000001 mm in a file with no unit, taken at an inch


def quarter(space, radius: float, lift=lambda x, y: (x, y, 0.0), weights=(1.0, ROOT_HALF, 1.0)):
    """A quarter circle of ``radius`` about the origin as CAD programs write one: a rational spline of degree two on
    three control points, the middle one's weight the root of a half; ``lift`` puts its plane where a test wants it."""
    points = [lift(radius, 0.0), lift(radius, radius), lift(0.0, radius)]
    return space.add_rational_spline(points, list(weights), degree=2, knots=[0.0, 0.0, 0.0, 1.0, 1.0, 1.0])


def flat_quarter(radius: float, tolerance: float):
    """What the kernel makes of that quarter circle, lying flat, asked for ``tolerance``."""
    from jjcad.kernel import bspline2d

    return bspline2d.clamped([(radius, 0.0), (radius, radius), (0.0, radius)], [0.0, 0.0, 0.0, 1.0, 1.0, 1.0], 2, [1.0, ROOT_HALF, 1.0], tolerance)


def off_the_circle(entity, radius: float, centre=(0.0, 0.0)) -> float:
    """How far a drawn B-spline strays from the circle of ``radius`` about ``centre``, at 480 points along it."""
    curve = splines.curve2d(entity.poles, entity.knots, entity.mults, entity.degree)
    return max(abs(math.dist(point, centre) - radius) for point in splines.sample(curve, 40))


def approximations(monkeypatch) -> list:
    """Every rational curve the kernel is asked to approximate from here on, whichever reader's code asks."""
    from jjcad.kernel import bspline2d

    asked, plain = [], bspline2d.clamped

    def seen(poles, flat_knots, degree, weights, tolerance):
        if bspline2d.weighted(weights, len(poles)) if hasattr(bspline2d, "weighted") else len(set(weights or ())) > 1:
            asked.append(tolerance)
        return plain(poles, flat_knots, degree, weights, tolerance)

    monkeypatch.setattr(bspline2d, "clamped", seen)
    monkeypatch.setattr(dxf, "clamped", seen, raising=False)
    return asked


def test_a_rational_curve_is_approximated_to_what_a_double_can_tell_at_its_size():
    """Mr. Hamilton's FAIL (S345 (2)), the root: the tolerance was an absolute 0.000001 mm, below what a double holds
    for a large curve (one unit in the last place of 1e9 is 1.2e-7, three times the 3.9e-8 asked of a file with no
    unit), so OCCT ran to its limit of 200 spans and gave back a curve 2.65 off, 1,405 poles. The tolerance asked is
    never finer than 16 units in the last place of the curve's largest coordinate, which it reaches."""
    from jjcad.kernel import bspline2d

    for radius in (10.0, 1e6, 1e9, 1e12):
        made = flat_quarter(radius, ASKED)
        reach = max(ASKED, 16 * math.ulp(radius))
        assert made.approximated and 0.0 < made.error <= reach and len(made.poles) < 200, f"radius {radius:g}: {len(made.poles)} poles, {made.error:g} off"
        spline = type("Drawn", (), {"poles": made.poles, "knots": made.knots, "mults": made.mults, "degree": made.degree})
        assert off_the_circle(spline, radius) <= 2 * reach, f"radius {radius:g}"
    assert bspline2d.REACH_ULPS == 16
    assert max(ASKED, 16 * math.ulp(1e6)) == ASKED < 16 * math.ulp(1e9), "an ordinary curve is asked for what it always was"
    assert bspline2d.weighted([1.0, 0.5, 1.0], 3) and not bspline2d.weighted([1.0, 0.5], 3) and not bspline2d.weighted([2.0, 2.0, 2.0], 3)
    assert not bspline2d.weighted(None, 3) and not bspline2d.weighted([], 0)


@pytest.mark.timing
def test_four_hundred_rational_splines_larger_than_the_tolerance_can_reach_are_read_within_a_second(tmp_path):
    """The same root with no reference at all (the reviewer's figure: about 4 ms a spline in model space): 400 quarter
    circles of radius 1e9 in a file with no unit took a second and a half and came back 67 mm off. Each is drawn within
    what a double tells at that size, which the note says in full."""
    doc = ezdxf.new("R2010", units=0)
    for _ in range(400):
        quarter(doc.modelspace(), 1e9)
    path = saved(doc, tmp_path / "large.dxf")
    drawing, words, fastest, slowest = twice(read_dxf, path)
    print(f"\nDXF, 400 rational quarter circles of radius 1e9 read in {fastest * 1000:.1f} ms (the slower of two {slowest * 1000:.1f} ms)")
    assert drawing is not None, words
    assert len(drawing.entities) == 400 and {entity.type for entity in drawing.entities} == {"bspline"} and not drawing.skipped
    assert max(off_the_circle(entity, 1e9) for entity in drawing.entities[:3]) <= 32 * math.ulp(1e9)
    assert drawing.notes == ["400 rational splines approximated within 0.000025 mm."]
    assert fastest < WITHIN_S, f"the read took {fastest:.2f} s"


@pytest.mark.timing
def test_a_block_s_rational_spline_at_a_thousand_places_is_counted_by_the_curve_each_place_copies_and_finishes_within_a_second(tmp_path):
    """Mr. Hamilton's FAIL and the reviewer's blocker (S345 (2)): a rational spline was approximated again at every
    copy, about 4 ms each for one the tolerance could not reach, and counted by its own 13 numbers, so a thousand
    places of one quarter circle were under the most and took 3.6 s. It is approximated once for its block, and a
    place costs the points of the curve it copies: a thousand of them are refused by the count, nothing read."""
    doc = ezdxf.new("R2010", units=0)
    part = quarter(doc.blocks.new("Q"), 1e9)
    array(doc, "Q", 1000, 1)
    path = saved(doc, tmp_path / "places.dxf")
    drawing, words, fastest, slowest = twice(read_dxf, path)
    print(f"\nDXF, 1,000 places of a rational quarter circle of radius 1e9 {'refused' if words else 'read'} in {fastest * 1000:.1f} ms (the slower of two {slowest * 1000:.1f} ms)")
    assert drawing is None, f"read: {len(drawing.entities):,} copies, each approximated again"
    made = flat_quarter(1e9, ASKED)
    each = 1 + len(made.poles) + len(splines.flat_knots(made.knots, made.mults))  # the curve a place copies: its reach, its poles and its knots
    assert each > 100 > 1 + 3 + 6 + 3 and dxf._Sums(doc, ASKED).cost(part) == each
    assert words == (
        f"places.dxf was not read: its block references repeat {999 * (1 + each) + each - 8 * 13:,} pieces, a curve counted by its points and each copy of a block once, "
        "more than the 20,000 JJ CAD reads that way from one file."
    )
    assert fastest < WITHIN_S, f"it took {fastest:.2f} s"


def test_a_block_s_rational_spline_is_approximated_once_and_every_place_draws_that_curve(tmp_path, monkeypatch):
    """Sixty places of the quarter circle of radius 1e9, two of them scaled: one approximation, made for the block,
    and each place's curve is the circle at that place, as near as the place's scale stretches the error; the note
    gives the largest. What the count sums before the read is what the read spends."""
    doc = ezdxf.new("R2010", units=0)
    quarter(doc.blocks.new("Q"), 1e9)
    array(doc, "Q", 58, 1).dxf.row_spacing = 5.0
    doc.modelspace().add_blockref("Q", (0, 0), dxfattribs={"xscale": 3.0, "yscale": 3.0})
    doc.modelspace().add_blockref("Q", (7.0, 0), dxfattribs={"xscale": -1.0, "rotation": 30.0})
    path = saved(doc, tmp_path / "sixty.dxf")
    asked = approximations(monkeypatch)
    drawing = read_dxf(path)
    assert len(asked) == 1, f"{len(asked)} approximations of one block's one spline"
    made = flat_quarter(1e9, ASKED)
    assert len(drawing.entities) == 60 and all(len(entity.poles) == len(made.poles) for entity in drawing.entities)
    reach = 16 * math.ulp(1e9)
    assert [off_the_circle(entity, 1e9, (0.0, 5.0 * row)) <= 2 * reach for row, entity in enumerate(drawing.entities[:58])] == [True] * 58
    assert off_the_circle(drawing.entities[58], 3e9) <= 3 * 2 * reach, "the place scaled by three: the circle of three times the radius"
    assert off_the_circle(drawing.entities[59], 1e9, (7.0, 0.0)) <= 2 * reach, "the place mirrored and turned"
    assert drawing.notes == [f"60 rational splines approximated within {dxf._plain(made.error * 3 * 25.4)} mm."]
    assert dxf._plain(2.47e-05) == "0.000025" and dxf._plain(67.3) == "67" and dxf._plain(2.5e-08) == "0.000000025"
    doc = ezdxf.readfile(path)
    reader = dxf._Reader("sixty.dxf", doc)
    for entity in doc.modelspace():
        reader.whole(entity)
    each = 1 + len(made.poles) + len(splines.flat_knots(made.knots, made.mults))
    assert reader.again == dxf.repeated_by(doc) == 57 * (1 + each) + 2 * each + (each - 8 * 13), (
        "the array's places after its first, the curve again at every place but one, and at its first reach what it holds past eight times its spline's own"
    )


def test_a_rational_spline_no_place_draws_is_not_noted_and_one_occt_refuses_is_skipped_at_each_place_and_said_once(tmp_path, caplog):
    """A place that tilts the block out of the sketch's plane skips its copy as 3D, and the note counts only what was
    drawn. A rational spline OCCT refuses (a weight of nothing) cannot be approximated: each place skips it, counted
    as a spline that could not be read, costing its reach alone, and the log says so once, not at every place."""
    doc = ezdxf.new("R2010", units=4)
    quarter(doc.blocks.new("Q"), 10.0)
    doc.modelspace().add_blockref("Q", (0, 0))
    doc.modelspace().add_blockref("Q", (0, 0), dxfattribs={"extrusion": (0.0, 1.0, 1.0)})
    drawing = read_dxf(saved(doc, tmp_path / "tilted.dxf"))
    assert [entity.type for entity in drawing.entities] == ["bspline"] and dict(drawing.skipped) == {"3d": 1}
    assert drawing.notes == ["1 rational spline approximated within 0.000001 mm."]
    doc = ezdxf.new("R2010", units=4)
    quarter(doc.blocks.new("Q"), 10.0, weights=(1.0, 0.0, 2.0))
    array(doc, "Q", 10, 1)
    path = saved(doc, tmp_path / "refused.dxf")
    with caplog.at_level("WARNING", logger="jjcad.core.sketch.dxf"):
        drawing = read_dxf(path)
    assert not drawing.entities and dict(drawing.skipped) == {"spline": 10} and not drawing.notes
    assert len(caplog.records) == 1 and caplog.records[0].getMessage().startswith("SPLINE ") and "of a block skipped at each place" in caplog.records[0].getMessage()
    assert dxf.repeated_by(ezdxf.readfile(path)) == 9 * (1 + 1), "each place after the first, and the spline's reach there"


def test_a_rational_spline_a_place_lays_flat_is_approximated_there_and_that_work_is_spent_there(tmp_path, monkeypatch):
    """A rational spline that does not lie flat in its block is flat or not place by place, so it is approximated
    where a place lays it flat, and the points that come of it are spent there as they are made: the count before
    the read cannot see them, and the walk refuses by itself once they pass the most (700 places: 9,786 by the
    count, 14,000 more by the walk)."""
    from ezdxf.math import OCS

    tilt = (0.0, 1.0, 1.0)
    ocs = OCS(tilt)

    def tilted(places: int):
        doc = ezdxf.new("R2010", units=4)
        quarter(doc.blocks.new("Q"), 10.0, lift=lambda x, y: tuple(ocs.from_wcs((x, y, 0.0))))  # a reference of this extrusion lays it flat
        ref = array(doc, "Q", places, 1)
        ref.dxf.extrusion = tilt
        return saved(doc, tmp_path / f"laid{places}.dxf")

    asked = approximations(monkeypatch)
    drawing = read_dxf(tilted(3))
    assert len(asked) == 3 and [entity.type for entity in drawing.entities] == ["bspline"] * 3 and not drawing.skipped
    for row, entity in enumerate(drawing.entities):  # the grid steps along the reference's own Y, which leans out of the sketch's plane
        assert off_the_circle(entity, 10.0, (row * ocs.uy.x, row * ocs.uy.y)) <= 2e-6, f"place {row}"
    with pytest.raises(ImportFileError) as caught:
        read_dxf(tilted(700))
    assert str(caught.value) == "laid700.dxf was not read: its block references would draw more than 20,000 pieces, the most JJ CAD reads that way from one file."
    made = flat_quarter(10.0, 1e-6)
    extra = len(made.poles) + len(made.knots)
    doc = ezdxf.readfile(tilted(3))
    reader = dxf._Reader("laid3.dxf", doc, "mm")
    for entity in doc.modelspace():
        reader.whole(entity)
    assert dxf.repeated_by(doc) == 2 * (1 + 13) and reader.again == 2 * (1 + 13) + 3 * extra, "the count's, and each place's approximation past it"


# -- what is skipped, counted and said (S345 (3); session PP72) ------------------------------------------------------------


def unknown_kinds(path, count: int):
    """A file whose model space holds ``count`` entities, each of a type of its own that ezdxf does not know, as
    small as a file can write one (its type and a handle): written by replacing a marked line in a file ezdxf saves."""
    doc = ezdxf.new("R2010")
    doc.modelspace().add_line((0, 0), (1, 1), dxfattribs={"layer": "MARKED"})
    doc.saveas(path)
    text = path.read_text(encoding="utf-8")
    at = text.index("  8\nMARKED\n")
    start, end = text.rindex("  0\nLINE\n", 0, at), text.index("  0\n", at)
    made = "".join(f"  0\nJJ_KIND_{i}\n  5\n{0x100000 + i:X}\n" for i in range(count))
    path.write_text(text[:start] + made + text[end:], encoding="utf-8")
    return path


@pytest.mark.timing
def test_entities_of_many_unknown_kinds_are_each_counted_by_name_within_a_second_and_told_in_a_bounded_sentence(tmp_path):
    """Mr. Hamilton's FAIL (S345 (3)), and what the session found beside it. An entity of a type ezdxf does not know
    has no layer to ask for, so in model space it was counted as damaged, with a warning and its traceback in the log
    for each (20,000 of them: 3.0 s and 12 MB of log), where the module says it is counted by its name. Counted by
    name, each of n kinds then had the whole counter copied for the next entity, the square of n; an entity's skips
    are now its own, added when it is read whole. ezdxf's own read takes 13 microseconds an entity whatever its kind
    (0.7 s of 50,000), so the file read whole within the second holds 10,000, which leaves a slower machine room; the
    reader's own walk is timed at 50,000."""
    path = unknown_kinds(tmp_path / "kinds.dxf", 10_000)
    drawing, words, fastest, slowest = twice(read_dxf, path)
    print(f"\nDXF, 10,000 entities of unknown kinds ({path.stat().st_size:,} bytes) read in {fastest * 1000:.1f} ms (the slower of two {slowest * 1000:.1f} ms)")
    assert drawing is not None, words
    assert not drawing.entities and len(drawing.skipped) == 10_000 and set(drawing.skipped.values()) == {1} and "damaged" not in drawing.skipped
    assert fastest < WITHIN_S, f"the read took {fastest:.2f} s"
    said = drawing.skipped_message()
    kinds = ", ".join(f"1 JJ_KIND_{n} entity" for n in sorted(map(str, (0, 1, 10, 100, 1000, 1001, 1002, 1003))))
    assert said == f"Skipped {kinds} and 9992 entities of 9992 other kinds in kinds.dxf: only sketch geometry is inserted."
    doc = ezdxf.readfile(unknown_kinds(tmp_path / "more.dxf", 50_000))
    took = []
    for _ in range(2):
        reader = dxf._Reader("more.dxf", doc)
        began = time.perf_counter()
        for entity in doc.modelspace():
            reader.whole(entity)
        took.append(time.perf_counter() - began)
    print(f"DXF, the reader's own walk of 50,000 entities of unknown kinds: {min(took) * 1000:.1f} ms (the slower of two {max(took) * 1000:.1f} ms)")
    assert len(reader.drawing.skipped) == 50_000 and min(took) < WITHIN_S, f"the walk took {min(took):.2f} s"


def test_the_skipped_sentence_names_the_kinds_it_knows_and_eight_of_a_file_s_own_and_tells_the_rest_together():
    """The sentence went into the window naming every kind a file made up, however many and however long (S345 (3)).
    It names every kind JJ CAD has words for, the eight largest of the file's own, each clipped to 60 characters,
    and tells the rest in one count."""
    from collections import Counter

    drawing = imported.ImportedDrawing("many.dxf")
    drawing.skipped = Counter({"text": 3, "damaged": 2, "hatch": 1, "small": 0, "LEADER": 9, "X" * 200: 4, **{f"KIND{n}": 1 for n in range(7)}})
    assert drawing.skipped_message() == (
        f"Skipped 9 LEADER entities, 4 {'X' * 60}... entities, 3 texts, 2 damaged entities, 1 hatch, 1 KIND0 entity, 1 KIND1 entity, 1 KIND2 entity, "
        "1 KIND3 entity, 1 KIND4 entity, 1 KIND5 entity and 1 entity of 1 other kind in many.dxf: only sketch geometry is inserted."
    )
    drawing.skipped = Counter({"LEADER": 9, **{f"KIND{n}": 1 for n in range(7)}})
    assert drawing.skipped_message().count("KIND") == 7 and "other kind" not in drawing.skipped_message(), "eight of a file's own are all named"
    drawing.skipped = Counter({"image": 2, **{f"kind{n:02d}": 20 - n for n in range(12)}})
    drawing.noun = ("element", "elements")
    assert drawing.skipped_message() == (
        "Skipped 20 kind00 elements, 19 kind01 elements, 18 kind02 elements, 17 kind03 elements, 16 kind04 elements, 15 kind05 elements, "
        "14 kind06 elements, 13 kind07 elements, 2 images and 42 elements of 4 other kinds in many.dxf: only sketch geometry is inserted."
    )
    assert imported.NAMED_MOST == 8 and imported.QUOTED_MOST == 60 and imported.clipped("x" * 61) == "x" * 60 + "..."
    drawing.skipped = Counter({"small": 0})
    assert drawing.skipped_message() == ""


def test_an_svg_of_fifty_thousand_made_up_elements_is_told_in_a_bounded_sentence_and_a_root_size_that_does_not_read_is_quoted_short(tmp_path):
    """The SVG reader's side of the same (S345 (3)): an element JJ CAD does not draw is counted by its name, and the
    sentence named all of them; a root width that does not read was quoted whole in the refusal (S344 (6): a message
    quotes at most 60 characters of the file)."""
    path = tmp_path / "made_up.svg"
    path.write_text(HEAD + "".join(f"<kind{n}/>" for n in range(50_000)) + '<path d="M0 0 L1 1"/></svg>', encoding="utf-8")
    drawing = read_svg(path)
    assert len(drawing.entities) == 1 and len(drawing.skipped) == 50_000
    said = drawing.skipped_message()
    assert len(said) < 400 and said.endswith(" and 49992 elements of 49992 other kinds in made_up.svg: only sketch geometry is inserted."), said[:400]
    wide = tmp_path / "wide.svg"
    wide.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{"9" * 100_000}!" height="5mm"><path d="M0 0 L1 1"/></svg>', encoding="utf-8")
    with pytest.raises(ImportFileError) as caught:
        read_svg(wide)
    assert str(caught.value) == f"wide.svg could not be read: the size '{'9' * 60}...' is not a length."
    for long in ("1" * 5000 + "!", "5" * 5000 + "em"):
        with pytest.raises(ValueError) as short:
            svg._user(long)
        assert len(str(short.value)) < 150


def test_a_read_writes_a_few_lines_to_the_log_about_single_entities_and_counts_the_rest(tmp_path, monkeypatch, caplog):
    """Found in the session's own reading (S345 (3)'s ground): every damaged entity wrote a warning with its
    traceback, every spline that could not be read a warning, every element that could not be read a line, so the
    log and the time spent writing it grew with the file (100 microseconds an entity). A read writes twenty such
    lines and one more saying how many it kept back."""

    def damaged(self, entity, layer):
        raise AttributeError("damaged past reading")

    doc = ezdxf.new("R2010")
    for i in range(500):
        doc.modelspace().add_line((i, 0), (i, 1))
    path = saved(doc, tmp_path / "damaged.dxf")
    monkeypatch.setitem(dxf.HANDLERS, "LINE", damaged)
    with caplog.at_level("INFO", logger="jjcad.core.sketch"):
        drawing = read_dxf(path)
    assert dict(drawing.skipped) == {"damaged": 500}
    lines = [record.getMessage() for record in caplog.records if record.name == "jjcad.core.sketch.dxf"]
    assert len(lines) == 22, f"{len(lines)} lines: {lines[-3:]}"
    assert imported.TOLD_MOST == 20
    assert lines[0] == "a damaged entity skipped: AttributeError: damaged past reading" and caplog.records[0].exc_info is not None
    assert lines[-2] == "damaged.dxf: 480 more lines about single entities were not written" and lines[-1].startswith("damaged.dxf: 0 entities read, 500 skipped of 1 kind")
    caplog.clear()
    svg_path = tmp_path / "unreadable.svg"
    svg_path.write_text(HEAD + '<rect width="x" height="1"/>' * 300 + "</svg>", encoding="utf-8")
    with caplog.at_level("INFO", logger="jjcad.core.sketch"):
        drawing = read_svg(svg_path)
    assert dict(drawing.skipped) == {"unreadable": 300}
    lines = [record.getMessage() for record in caplog.records if record.name == "jjcad.core.sketch.svg"]
    assert len(lines) == 22 and lines[-2] == "unreadable.svg: 280 more lines about single elements were not written", lines[-3:]


def test_a_damaged_entity_leaves_none_of_its_skips_and_the_entities_before_and_after_keep_theirs(tmp_path, monkeypatch):
    """An entity's skips are its own until it is read whole: a block reference that skips two texts and a hatch and
    then fails leaves one damaged entity and none of the three, and the text before it and the hatch after it stay."""
    doc = ezdxf.new("R2010")
    block = doc.blocks.new("B")
    block.add_text("one")
    block.add_text("two")
    block.add_hatch()
    block.add_line((0, 0), (1, 1))
    space = doc.modelspace()
    space.add_text("before")
    space.add_blockref("B", (0, 0))
    space.add_hatch()
    path = saved(doc, tmp_path / "skips.dxf")
    assert dict(read_dxf(path).skipped) == {"text": 3, "hatch": 2}

    def damaged(self, entity, layer):
        raise AttributeError("damaged past reading")

    monkeypatch.setitem(dxf.HANDLERS, "LINE", damaged)  # the block's line, reached after its texts and its hatch
    drawing = read_dxf(path)
    assert dict(drawing.skipped) == {"text": 1, "damaged": 1, "hatch": 1} and not drawing.entities


# -- a read's time is the file's, never its caller's (S344 (8), S345 (4) and (6); session PP72) ----------------------------


SLOWEST: list[float] = []  # each ``fastest_of``'s slowest sample, in turn


def from_a_depth(depth: int, call):
    """``call()`` made from ``depth`` frames further down the stack."""
    return call() if depth == 0 else from_a_depth(depth - 1, call)


def fastest_of(reads: int, call) -> float:
    """The fastest of ``reads`` timings of ``call()`` (decision 168), the slowest kept in ``SLOWEST`` for the print."""
    took = []
    for _ in range(reads):
        began = time.perf_counter()
        call()
        took.append(time.perf_counter() - began)
    SLOWEST.append(max(took))
    return min(took)


def wrapped_dxf(path, wraps: int):
    """Twelve levels of two of a line (4,096 lines), reached through ``wraps`` more blocks of one reference each."""
    doc = ezdxf.new("R2010")
    doc.blocks.new("B0").add_line((0, 0), (1, 1))
    for n in range(1, 13):
        block = doc.blocks.new(f"B{n}")
        block.add_blockref(f"B{n - 1}", (0, 0))
        block.add_blockref(f"B{n - 1}", (1, 0))
    top = "B12"
    for n in range(wraps):
        doc.blocks.new(f"W{n}").add_blockref(top, (0, 0))
        top = f"W{n}"
    doc.modelspace().add_blockref(top, (0, 0))
    return saved(doc, path)


def wrapped_svg(path, wraps: int):
    """Twelve levels of two of a line, the last ``use`` inside ``wraps`` plain groups."""
    text = doubling_svg(12)
    last = '<use xlink:href="#g12"/></svg>'
    assert text.endswith(last)
    path.write_text(text[: -len(last)] + "<g>" * wraps + '<use xlink:href="#g12"/>' + "</g>" * wraps + "</svg>", encoding="utf-8")
    return path


@pytest.mark.timing
def test_a_read_takes_the_same_time_however_deep_its_caller_stands_and_however_deep_the_file_nests(tmp_path):
    """The reviewer's major and Mr. Hamilton's FLAG (S345 (6)), and what the session measured under it. CPython keeps
    a thread's frames in chunks, and a call across a chunk's end takes a chunk that its return gives back: a walk
    that follows a file's nesting by calls within calls pays for one at every such call when its often-made calls
    stand across an end. Where they stand turned on the caller's depth (the same 4,096 lines: 48 ms from most depths,
    224 ms from one) and on the file's own nesting (the same lines in an SVG: 115 ms, or 392 ms with six more groups
    round them), so a timing test measured whichever its stack gave it. Each reader now reads on a thread of its own
    and follows nesting from a list: the time is the same from every depth and at every nesting."""
    one_dxf, one_svg = wrapped_dxf(tmp_path / "wrapped0.dxf", 0), wrapped_svg(tmp_path / "wrapped0.svg", 0)
    read_dxf(one_dxf), read_svg(one_svg)  # once before any is timed: what a first read alone pays for is no part of the sweep
    sweeps = {
        "a DXF read by its caller's depth": [fastest_of(3, lambda: from_a_depth(depth, lambda: read_dxf(one_dxf))) for depth in range(0, 96, 6)],
        "a DXF read by its file's nesting": [fastest_of(3, lambda p=wrapped_dxf(tmp_path / f"wrapped{n}.dxf", n): read_dxf(p)) for n in range(4, 36, 4)],
        "an SVG read by its caller's depth": [fastest_of(3, lambda: from_a_depth(depth, lambda: read_svg(one_svg))) for depth in range(0, 96, 12)],
        "an SVG read by its file's nesting": [fastest_of(3, lambda p=wrapped_svg(tmp_path / f"wrapped{n}.svg", n): read_svg(p)) for n in range(2, 34, 2)],
    }
    print()
    for name, times in sweeps.items():
        print(f"{name}: {', '.join(f'{t * 1000:.0f}' for t in times)} ms; the slowest {max(times) / min(times):.2f} times the fastest")
    print(f"the slowest single read of them all: {max(SLOWEST[-48:]) * 1000:.0f} ms")
    for name, times in sweeps.items():
        assert max(times) < 1.6 * min(times), f"{name}: {min(times) * 1000:.0f} ms to {max(times) * 1000:.0f} ms"


@pytest.mark.timing
def test_each_reader_at_exactly_its_most_is_read_within_a_second_whatever_kind_of_piece_it_draws(tmp_path):
    """The reviewer's point (S345 (4)): neither reader was timed at its most. Each is, with the kind of piece it
    takes longest over (measured across the kinds, session PP72: for the DXF reader an arc under a reference scaled
    unevenly, which each place turns into an elliptical arc; for the SVG reader a cubic), and the SVG walk at its two
    other mosts, elements reached again and characters read again."""
    doc = ezdxf.new("R2010")
    doc.blocks.new("ARC").add_arc((0, 0), 1, 10, 200)
    array(doc, "ARC", 73, 137).dxf.xscale = 2.0  # 10,001 places: 10,000 of them and 10,000 arcs again, exactly the most
    bulged = ezdxf.new("R2010")  # the reviewer's note: each bulged side becomes an arc and, scaled unevenly, an elliptical one, for a piece a vertex
    bulged.blocks.new("BULGED").add_lwpolyline([(i, i % 2, 0.4) for i in range(10)], format="xyb")
    array(bulged, "BULGED", 1667, 1).dxf.xscale = 2.0  # 1,667 places: 1,666 of them and 1,666 polylines of 11 pieces again, 19,992
    uses = "<use xlink:href='#a'/>"
    files = {
        "10,001 places of an arc scaled unevenly": (read_dxf, saved(doc, tmp_path / "most.dxf"), 10_001),
        "1,667 places of a polyline of nine bulged sides scaled unevenly": (read_dxf, saved(bulged, tmp_path / "bulged.dxf"), 1667 * 9),
        "20,000 cubics drawn again": (read_svg, tmp_path / "cubics.svg", 201 * 100),
        "100,000 elements reached again": (read_svg, tmp_path / "bare.svg", 0),
        "500,000 characters read again": (read_svg, tmp_path / "characters.svg", 0),
    }
    (tmp_path / "cubics.svg").write_text(f'{HEAD}<defs><path id="a" d="M0 0{"c1 1 2 1 3 0" * 100}"/></defs>{uses * 201}</svg>', encoding="utf-8")
    (tmp_path / "bare.svg").write_text(f'{HEAD}<defs><g id="a">{"<g/>" * 999}</g></defs>{uses * 101}</svg>', encoding="utf-8")
    (tmp_path / "characters.svg").write_text(f'{HEAD}<defs><g id="a"><text data-words="{"w" * 4999}"/></g></defs>{uses * 101}</svg>', encoding="utf-8")
    print()
    for name, (read, path, entities) in files.items():
        drawing, words, fastest, slowest = twice(read, path)
        print(f"{name}: read in {fastest * 1000:.1f} ms (the slower of two {slowest * 1000:.1f} ms)")
        assert drawing is not None, f"{name}: {words}"
        assert len(drawing.entities) == entities, name
        assert fastest < AT_THE_MOST_S, f"{name}: the read took {fastest:.2f} s"
    assert {entity.type for entity in read_dxf(tmp_path / "most.dxf").entities} == {"ellipse_arc"}


def test_a_reference_that_opens_no_block_is_not_refused_for_how_deep_it_stands(tmp_path):
    """S345's note: the walk refused the depth before it looked whether a reference has a block to open, the count
    before the read after, so a reference to no block (or with a grid of no places) inside the two hundredth block
    was refused by the one and not by the other. Both now look first: such a reference nests nothing deeper."""
    doc = ezdxf.new("R2010")
    innermost = doc.blocks.new("B0")
    innermost.add_line((0, 0), (1, 1))
    innermost.add_blockref("MISSING", (0, 0))
    for n in range(1, imported.NESTED_MOST):
        doc.blocks.new(f"B{n}").add_blockref(f"B{n - 1}", (0, 0))
    doc.modelspace().add_blockref(f"B{imported.NESTED_MOST - 1}", (0, 0))
    drawing = read_dxf(saved(doc, tmp_path / "deepest.dxf"))
    assert [entity.type for entity in drawing.entities] == ["line"] and dict(drawing.skipped) == {"INSERT": 1}


def test_a_path_under_five_thousand_groups_is_read_and_one_walk_s_failure_closes_those_that_wait_on_it(tmp_path):
    """Nesting is followed from a list, so groups nested deeper than Python lets calls nest are read like any other
    (5,000 of them once ended in a refusal of the whole file as damaged). When a walk raises, those waiting on it
    are closed, innermost first, each tidying after itself."""
    path = tmp_path / "deep.svg"
    path.write_text(f'{HEAD}{"<g>" * 5000}<path d="M0 0 L3 4"/>{"</g>" * 5000}</svg>', encoding="utf-8")
    drawing = read_svg(path)
    assert [(entity.start, entity.end) for entity in drawing.entities] == [((0.0, 0.0), (3.0, -4.0))] and not drawing.skipped
    closed = []

    def waits(name: str, nested):
        try:
            yield nested
        finally:
            closed.append(name)

    def raises():
        raise ArithmeticError("the innermost walk's own")
        yield  # pragma: no cover - a generator by this line alone

    with pytest.raises(ArithmeticError, match="the innermost walk's own"):
        imported.run_nested(waits("outer", waits("inner", raises())))
    assert closed == ["inner", "outer"]
    ran = []
    imported.run_nested(step for step in (ran.append(1), ran.append(2)) if step is not None)  # one that yields nothing runs to its end
    assert ran == [1, 2]
    with pytest.raises(ImportFileError, match="nowhere.svg does not exist"):
        read_svg(tmp_path / "nowhere.svg")  # what a read raises on its own thread is raised to its caller


# -- the mutation step on this session's lines (E15-h, E15-i and E15-j): its survivors' tests ------------------------------


def test_the_lines_a_read_writes_say_what_they_said_and_none_too_many(tmp_path, monkeypatch, caplog):
    """The survivors on the lines to the log: each line's own words, no traceback on a line that names no fault of
    the reader's, and no closing line at exactly the most."""

    def damaged(self, entity, layer):
        raise AttributeError("damaged past reading")

    doc = ezdxf.new("R2010")
    for i in range(imported.TOLD_MOST):
        doc.modelspace().add_line((i, 0), (i, 1))
    path = saved(doc, tmp_path / "twenty.dxf")
    with monkeypatch.context() as patched:
        patched.setitem(dxf.HANDLERS, "LINE", damaged)
        with caplog.at_level("INFO", logger="jjcad.core.sketch"):
            read_dxf(path)
    lines = [record.getMessage() for record in caplog.records]
    assert len(lines) == imported.TOLD_MOST + 1 and lines[-1] == "twenty.dxf: 0 entities read, 20 skipped of 1 kind, unit m", lines[-2:]
    caplog.clear()

    doc = ezdxf.new("R2010")
    spline = doc.modelspace().add_open_spline([(0, 0), (1, 3), (2, -1), (3, 2), (4, 0)])
    spline.knots = [0.0, 1.0]
    block = doc.blocks.new("B")
    block.add_circle((0, 0), dxf.SMALL)
    quarter(block, 10.0, weights=(1.0, 0.0, 2.0))
    doc.modelspace().add_blockref("B", (0, 0)).dxf.xscale = 2
    path = saved(doc, tmp_path / "said.dxf")
    handle = next(entity.dxf.handle for entity in ezdxf.readfile(path).modelspace() if entity.dxftype() == "SPLINE")
    with caplog.at_level("INFO", logger="jjcad.core.sketch"):
        drawing = read_dxf(path)
    assert dict(drawing.skipped) == {"spline": 2, "CIRCLE": 1}
    lines = [record.getMessage() for record in caplog.records]
    assert lines[0].startswith("SPLINE ") and lines[0].endswith(" of a block skipped at each place: one of its weights is more than a million times another, past what JJ CAD draws"), lines[0]
    assert lines[1] == f"SPLINE {handle} skipped: 2 knots for 5 control points of degree 3"
    assert lines[2] == "CIRCLE in a block not exploded: a radius of nothing"
    assert lines[3] == "said.dxf: 0 entities read, 3 skipped of 2 kinds, unit m" and len(lines) == 4
    assert not any(record.exc_info for record in caplog.records), "a traceback only where the reader may be at fault"
    assert dxf._Sums(doc).told.noun == "entities"
    caplog.clear()

    path = tmp_path / "said.svg"
    path.write_text(f'{HEAD}<rect id="r" width="x" height="1"/><use xlink:href="#gone"/><path d="M0 0 L1 1 L"/></svg>', encoding="utf-8")
    with caplog.at_level("DEBUG", logger="jjcad.core.sketch"):
        drawing = read_svg(path)
    assert dict(drawing.skipped) == {"unreadable": 2} and len(drawing.entities) == 1
    assert [record.getMessage() for record in caplog.records] == [
        "rect r skipped: 'x' is not a length",
        "use  skipped: use refers to '#gone', which is not in the file",
        "path data broke off: a number is missing at character 12",
        "said.svg: 1 entities read, 2 skipped of 1 kind",
    ]
    assert not any(record.exc_info for record in caplog.records)
    with pytest.raises(ValueError, match=r"^'7em' is not a length JJ CAD reads \(percent and font units are not\)$"):
        svg._user("7em")
    with pytest.raises(ValueError, match="^'x' is not a length$"):
        svg._user("x")


def test_the_most_a_transform_lengthens_is_its_larger_stretch_whichever_way_it_turns():
    from ezdxf.math import Matrix44

    assert dxf._stretch(Matrix44.scale(2.0, 0.5, 1.0)) == pytest.approx(2.0)
    assert dxf._stretch(Matrix44.scale(0.5, 3.0, 1.0) * Matrix44.z_rotate(0.7)) == pytest.approx(3.0)
    assert dxf._stretch(Matrix44.z_rotate(1.1)) == pytest.approx(1.0)
    assert dxf._stretch(Matrix44.scale(-4.0, 4.0, 1.0)) == pytest.approx(4.0)


def test_a_chain_of_uses_is_followed_thirty_one_deep_and_taken_as_a_loop_one_deeper(tmp_path):
    """``MAX_USE_DEPTH``: a ``use`` of a ``use`` of a ``use``... is followed while fewer than 32 stand open; the one
    that would be the thirty-third is an error of its own (the W3C's circular reference) and draws nothing."""

    def chain(uses: int):
        links = "".join(f'<use id="u{n}" xlink:href="#u{n - 1}"/>' for n in range(1, uses))
        path = tmp_path / f"chain{uses}.svg"
        path.write_text(f'{HEAD}<defs><path id="u0" d="M0 0 L1 1"/>{links}</defs><use xlink:href="#u{uses - 1}"/></svg>', encoding="utf-8")
        return path

    assert svg.MAX_USE_DEPTH == 32
    drawing = read_svg(chain(32))
    assert len(drawing.entities) == 1 and not drawing.skipped
    drawing = read_svg(chain(33))
    assert not drawing.entities and dict(drawing.skipped) == {"unreadable": 1}
    symbols = "".join(f'<symbol id="s{n}"><use xlink:href="#s{n - 1}"/></symbol>' for n in range(1, 33))
    path = tmp_path / "symbols.svg"
    path.write_text(f'{HEAD}<defs><symbol id="s0"><path d="M0 0 L1 1"/></symbol>{symbols}</defs><use xlink:href="#s31"/><use xlink:href="#s32"/></svg>', encoding="utf-8")
    drawing = read_svg(path)
    assert len(drawing.entities) == 1 and dict(drawing.skipped) == {"unreadable": 1}, "through symbols the same: 32 uses open draw, the thirty-third does not"


# -- item-check's round on session PP72's fix (run wf_77b21ab3-c44): Mr. Hamilton's FAIL and FLAG -----------------------------


def layered(count: int):
    """A drawing as the DXF reader gives one, ``count`` lines each on a layer of its own."""
    from jjcad.core.sketch.model import Line

    drawing = imported.ImportedDrawing("layers.dxf")
    for i in range(count):
        drawing.add(Line("", start=(float(i), 0.0), end=(float(i), 1.0)), f"L{i}")
    return drawing


@pytest.mark.timing
def test_a_drawing_of_twenty_thousand_layers_is_counted_filtered_and_checked_within_a_second():
    """Mr. Hamilton's FAIL (item-check, run wf_77b21ab3-c44), one step past the reader: Insert DXF asked the drawing
    for each layer's count in turn, each a walk of every entity; ``place`` and the box looked each entity's layer up
    in a list of the ticked ones; the command checked each layer asked for against a list; One Sketch per Layer
    walked every entity once a layer. Each is the layers times the entities: 20,000 lines each on a layer of its own
    took 10 s and more when the file was chosen. Each layer is now counted once, the ticked layers are a set, and
    the entities are put by layer in one pass."""
    from jjcad.core.sketch.model import Sketch
    from jjcad.core.sketch.transform import Similarity
    from jjcad.plugins.sketch import file_ops

    drawing = layered(20_000)
    names, others = drawing.layer_names(), [f"X{i}" for i in range(20_000)]
    timed = {
        "place's filter, none of 20,000 ticked layers the drawing's": fastest_of(2, lambda: imported.place(Sketch(), drawing, Similarity(), others)),
        "the box's filter": fastest_of(2, lambda: imported.drawing_box(drawing, others)),
        "the count of 20,000 ticked layers": fastest_of(2, lambda: drawing.count(names)),
    }
    for name, took in timed.items():  # what stood before the fix, judged before anything the fix adds is asked for
        assert took < WITHIN_S, f"{name}: {took:.2f} s"
    assert imported.place(Sketch(), drawing, Similarity(), others) == [] and imported.drawing_box(drawing, others) is None
    assert drawing.count(names) == 20_000 and drawing.count(others) == 0 and drawing.count() == 20_000 and drawing.count(names[:7]) == 7
    counts = drawing.layer_counts()
    timed["each layer's count, as the dialog lists them"] = fastest_of(2, lambda: [f"{name} ({n})" for name, n in drawing.layer_rows()])
    assert len(counts) == 20_000 and set(counts.values()) == {1}
    timed["the command's check of 20,000 layers asked for"] = fastest_of(2, lambda: file_ops.checked_layers(drawing, names))
    assert file_ops.checked_layers(drawing, names) == names and file_ops.checked_layers(drawing, None) == names
    with pytest.raises(imported.SketchError, match="layers.dxf has no layer NOT THERE with geometry on it") as refused:
        file_ops.checked_layers(drawing, [*names, "NOT THERE"])
    assert refused.value.error_params == ("layers[20000]",) and refused.value.code == "command.params.invalid"
    with pytest.raises(imported.SketchError, match="Tick at least one layer"):
        file_ops.checked_layers(drawing, [])
    timed["the entities put by layer"] = fastest_of(2, drawing.by_layer)
    parts = drawing.by_layer()
    assert list(parts) == names and all(len(part.entities) == 1 and part.layers == [name] and part.name == "layers.dxf" for name, part in parts.items())
    print()
    for (name, took), slowest in zip(timed.items(), SLOWEST[-len(timed) :]):
        print(f"{name}: {took * 1000:.1f} ms (the slower of two {slowest * 1000:.1f} ms)")
        assert took < WITHIN_S, f"{name}: {took:.2f} s"


def test_the_entities_put_by_layer_are_each_layer_s_own_in_the_file_s_order(tmp_path):
    """``by_layer`` and ``layer_counts`` themselves (One Sketch per Layer's use of them is tested below, at
    ``sketch_features``)."""
    from jjcad.core.sketch.model import Line

    drawing = imported.ImportedDrawing("three.dxf")
    for layer, x in (("A", 0.0), ("B", 5.0), ("A", 10.0), ("C", 15.0)):
        drawing.add(Line("", start=(x, 0.0), end=(x, 1.0)), layer)
    parts = drawing.by_layer()
    assert [(name, [entity.start[0] for entity in part.entities]) for name, part in parts.items()] == [("A", [0.0, 10.0]), ("B", [5.0]), ("C", [15.0])]
    assert dict(drawing.layer_counts()) == {"A": 2, "B": 1, "C": 1}
    assert parts["A"].unit == drawing.unit and parts["A"].noun == drawing.noun


def weighty(doc, weight: float, count: int, space=None):
    for _ in range(count):
        quarter(doc.modelspace() if space is None else space, 10.0, weights=(1.0, weight, 1.0))
    return doc


@pytest.mark.timing
def test_rational_splines_made_hard_by_their_weights_are_refused_or_counted_and_finish_within_a_second(tmp_path):
    """Mr. Hamilton's FLAG (item-check, run wf_77b21ab3-c44) and the reviewer's note: in model space an approximation
    was the file's own work however much it made. Measured on a quarter circle's middle weight: a million times its
    neighbours' gives 271 poles from three; 1e12 gives a curve 23,700,000 off, and 1e30 a straight line, neither the
    file's curve. A weight more than a million times another is refused for its spline alone, at no cost; and the
    points an approximation makes past eight for each of its curve's own are counted against the most, so 2,000 such
    splines at a million times are refused in one sentence where they made 542,000 poles in a second and a half."""
    for name, weight in (("far.dxf", 1e100), ("apart.dxf", 2e6), ("small.dxf", 1e-7)):
        drawing, words, fastest, _slowest = twice(read_dxf, saved(weighty(ezdxf.new("R2010", units=4), weight, 2000), tmp_path / name))
        assert drawing is not None and not drawing.entities and dict(drawing.skipped) == {"spline": 2000} and not drawing.notes, f"{name}: {words}"
        assert fastest < WITHIN_S, f"{name}: {fastest:.2f} s"
    drawing, words, fastest, slowest = twice(read_dxf, saved(weighty(ezdxf.new("R2010", units=4), 1e6, 2000), tmp_path / "hard.dxf"))
    print(f"\nDXF, 2,000 rational splines a million times apart in their weights {'refused' if words else 'read'} in {fastest * 1000:.1f} ms (the slower of two {slowest * 1000:.1f} ms)")
    assert drawing is None, f"read: {len(drawing.entities):,} splines of {sum(len(entity.poles) for entity in drawing.entities):,} poles"
    assert words == "hard.dxf was not read: its rational splines would draw more than 20,000 pieces, the most JJ CAD reads that way from one file."
    assert fastest < WITHIN_S, f"the refusal took {fastest:.2f} s"
    drawing = read_dxf(saved(weighty(ezdxf.new("R2010", units=4), ROOT_HALF, 3000), tmp_path / "arcs.dxf"))
    assert len(drawing.entities) == 3000 and drawing.notes == ["3000 rational splines approximated within 0.000001 mm."], "real arcs spend nothing"


def test_what_an_approximation_makes_past_eight_points_for_each_of_its_curve_s_own_is_counted_where_it_is_made(tmp_path):
    """The rule at its edges. In model space a spline's curve of eight times its own points and fewer spends nothing;
    one of more spends what is past that. In a block the curve copied in a rational spline's stead is the file's own
    up to the same eight times, the first time a reference reaches it, so a hundred blocks of one hard spline each,
    each placed once, are refused by the count before the read."""
    from jjcad.kernel import bspline2d

    hard = bspline2d.clamped([(10.0, 0.0), (10.0, 10.0), (0.0, 10.0)], [0.0, 0.0, 0.0, 1.0, 1.0, 1.0], 2, [1.0, 1e6, 1.0], 1e-6)
    past = len(hard.poles) + len(hard.knots) - 8 * (3 + 6 + 3)
    assert past > 100
    doc = ezdxf.readfile(saved(weighty(ezdxf.new("R2010", units=4), 1e6, 5), tmp_path / "five.dxf"))
    reader = dxf._Reader("five.dxf", doc, "mm")
    for entity in doc.modelspace():
        reader.whole(entity)
    assert reader.again == 5 * past and len(reader.drawing.entities) == 5
    assert dxf.APPROXIMATED_TIMES == 8 and bspline2d.WEIGHTS_APART_MOST == 1e6
    with pytest.raises(ValueError, match="^one of its weights is more than a million times another, past what JJ CAD draws$"):
        bspline2d.clamped([(10.0, 0.0), (10.0, 10.0), (0.0, 10.0)], [0.0, 0.0, 0.0, 1.0, 1.0, 1.0], 2, [1.0, 1.0000001e6, 1.0], 1e-6)
    assert bspline2d.weighted([1e-20, 2e-20, 1e-20], 3), "weights all scaled small are as rational as any"
    assert not bspline2d.weighted([1e-20, 1e-20, 1e-20], 3) and not bspline2d.weighted([5.0, 5.0 + 1e-13, 5.0], 3)
    blocks = ezdxf.new("R2010", units=4)
    for n in range(100):
        weighty(blocks, 1e6, 1, blocks.blocks.new(f"H{n}"))
        blocks.modelspace().add_blockref(f"H{n}", (n, 0))
    path = saved(blocks, tmp_path / "blocks.dxf")
    each = 1 + len(hard.poles) + len(splines.flat_knots(hard.knots, hard.mults))
    found = ezdxf.readfile(path)
    assert dxf.repeated_by(found, dxf._Sums(found, 1e-6)) == 100 * (each - 8 * 13) > imported.EXPANDED_MOST
    with pytest.raises(ImportFileError, match=f"blocks.dxf was not read: its block references repeat {100 * (each - 8 * 13):,} pieces"):
        read_dxf(path)


def test_a_refused_read_still_says_how_many_lines_it_kept_back(tmp_path, monkeypatch, caplog):
    """The reviewer's note: the line saying how many lines were not written came only from a read that ended well."""

    def damaged(self, entity, layer):
        raise AttributeError("damaged past reading")

    doc = ezdxf.new("R2010")
    for i in range(30):
        doc.modelspace().add_line((i, 0), (i, 1))
    doc.blocks.new("LOOP").add_blockref("LOOP", (1, 0))
    doc.modelspace().add_blockref("LOOP", (0, 0))
    path = saved(doc, tmp_path / "refused.dxf")
    monkeypatch.setitem(dxf.HANDLERS, "LINE", damaged)
    monkeypatch.setattr(dxf, "refuse_past_the_most", lambda doc, name, sums=None: None)  # the walk alone meets the block that holds itself
    with caplog.at_level("WARNING", logger="jjcad.core.sketch"), pytest.raises(ImportFileError, match="holds itself"):
        read_dxf(path)
    assert [record.getMessage() for record in caplog.records][-1] == "refused.dxf: 10 more lines about single entities were not written"
    caplog.clear()
    path = tmp_path / "refused.svg"
    path.write_text(HEAD + '<rect width="x" height="1"/>' * 25 + doubling_svg(16)[len(HEAD) :], encoding="utf-8")
    with caplog.at_level("INFO", logger="jjcad.core.sketch"), pytest.raises(ImportFileError, match="would draw more than 20,000 pieces"):
        read_svg(path)
    assert [record.getMessage() for record in caplog.records][-1] == "refused.svg: 5 more lines about single elements were not written"
    path.write_text(f'{HEAD}<svg width="{"x" * 5000}%"><path d="M0 0 L1 1"/></svg></svg>', encoding="utf-8")
    caplog.clear()
    with caplog.at_level("INFO", logger="jjcad.core.sketch"):
        read_svg(path)
    assert len(caplog.records[0].getMessage()) < 300, "a line quotes at most 200 characters of what was raised"


# -- item-check's round on that fix (run wf_0ed051cc-923): Mr. Hamilton's three FLAGs ---------------------------------------


def test_a_weight_that_is_no_number_is_refused_for_its_spline_in_model_space_and_in_a_block(tmp_path):
    """Mr. Hamilton's FLAG: judged by their size, weights of 1, infinity, 1 looked all alike (infinity is not more
    than a millionth of a millionth of itself), so a damaged file's 1e999 was drawn as the curve of its poles with
    no weights, no note and no skip. A weight that is no number makes its spline rational, and is refused for it."""
    from jjcad.kernel import bspline2d

    for weight in (float("inf"), float("-inf"), float("nan")):
        assert bspline2d.weighted([1.0, weight, 1.0], 3), weight
        with pytest.raises(ValueError, match="one of its weights is more than a million times another"):
            bspline2d.clamped([(10.0, 0.0), (10.0, 10.0), (0.0, 10.0)], [0.0, 0.0, 0.0, 1.0, 1.0, 1.0], 2, [1.0, weight, 1.0], 1e-6)
    for name, weight in (("high.dxf", "1e999"), ("low.dxf", "-1e999")):
        doc = ezdxf.new("R2010", units=4)
        quarter(doc.modelspace(), 10.0, weights=(1.0, 7.25, 1.0))
        quarter(doc.blocks.new("Q"), 10.0, weights=(1.0, 7.25, 1.0))
        array(doc, "Q", 3, 1)
        path = saved(doc, tmp_path / name)
        text = path.read_text(encoding="utf-8")
        assert text.count(" 41\n7.25\n") == 2
        path.write_text(text.replace(" 41\n7.25\n", f" 41\n{weight}\n"), encoding="utf-8")
        drawing = read_dxf(path)
        assert not drawing.entities and dict(drawing.skipped) == {"spline": 1 + 3} and not drawing.notes, name


@pytest.mark.timing
def test_insert_dxf_s_list_and_its_sketch_for_each_layer_each_take_one_pass_over_the_entities(sketch_registry, monkeypatch):
    """Mr. Hamilton's FLAG and the reviewer's note: two of the sites his FAIL named had no test that fails when the
    old way comes back. The dialog's list is what ``layer_rows`` gives, counted in one pass (timed here at 20,000
    layers), and the dialog asks the drawing for no count of its own; One Sketch per Layer gives ``place`` each
    layer's own entities and nothing more, in the order ticked, a ticked layer the drawing does not hold making no
    sketch."""
    import inspect

    from jjcad.core.document import Document
    from jjcad.core.sketch.model import Line
    from jjcad.core.sketch.transform import Similarity
    from jjcad.plugins.sketch import file_ops, insert_tools

    drawing = layered(20_000)
    took = fastest_of(2, drawing.layer_rows)
    assert drawing.layer_rows()[:2] == [("L0", 1), ("L1", 1)] and len(drawing.layer_rows()) == 20_000
    print(f"\nthe dialog's rows for 20,000 layers: {took * 1000:.1f} ms")
    assert took < WITHIN_S, f"the rows took {took:.2f} s"
    shown = inspect.getsource(insert_tools.InsertDxfDialog._show_layers)
    assert "layer_rows()" in shown and ".count(" not in shown and "layer_counts" not in shown, "the list is filled from the drawing's rows alone"

    three = imported.ImportedDrawing("three.dxf")
    for layer, x in (("A", 0.0), ("B", 5.0), ("A", 10.0), ("C", 15.0)):
        three.add(Line("", start=(x, 0.0), end=(x, 1.0)), layer)
    assert three.layer_rows() == [("A", 2), ("B", 1), ("C", 1)]
    given, plain = [], file_ops.place

    def seen(sketch, source, sim, layers=None):
        given.append((list(layers or ()), list(source.layers)))
        return plain(sketch, source, sim, layers)

    monkeypatch.setattr(file_ops, "place", seen)
    features = file_ops.sketch_features(Document(), three, Similarity(), ["C", "NOT THERE", "A"], dict(insert_tools.XY), per_layer=True)
    assert [(feature.name, len(feature.params["entities"])) for feature in features] == [("C", 1), ("A", 2)]
    assert given == [(["C"], ["C"]), (["A"], ["A", "A"])], "each layer's own entities, never the whole drawing once a layer"


# -- item E15b: the layer names (decision 617; Mr. Hamilton's J1 and J2 on E15's pass) -------------------------------------


LONG_LAYER = "É" * 200_000  # decision 617's name: about 400 KB of the file, written once


def placed_on(path, layer: str, places: int = 198, lines: int = 100, first: str | None = None):
    """A MINSERT on ``layer`` of ``places`` places of a block of ``lines`` lines on layer 0, each line taking the
    reference's layer (AutoCAD's display rule); with ``first``, a model-space line on that layer before it."""
    doc = ezdxf.new("R2010")
    block = doc.blocks.new("B")
    for i in range(lines):
        block.add_line((i, 0), (i, 1))
    if first is not None:
        doc.modelspace().add_line((-5, 0), (-5, 1), dxfattribs={"layer": first})
    array(doc, "B", rows=places, columns=1).dxf.layer = layer
    return saved(doc, path)


@pytest.mark.timing
def test_a_long_layer_name_on_a_minsert_costs_its_length_once_and_its_lines_are_read_within_a_second(tmp_path):
    """Mr. Hamilton's J1 (decision 617 (a)): the read folded every drawn entity's layer name to find decision 167's
    construction layer, and a block's lines on layer 0 take the reference's layer, so one long name on one MINSERT
    was folded at each of its copies, outside every count: 19,800 lines in about 13 s on this PC. Each distinct layer
    is folded once."""
    path = placed_on(tmp_path / "long.dxf", LONG_LAYER)
    assert 400_000 < path.stat().st_size < 450_000
    drawing, words, took, slowest = twice(read_dxf, path)
    print(f"\n19,800 lines on a layer of 200,000 characters: {took * 1000:.0f} ms (the slower of two {slowest * 1000:.0f} ms)")
    assert words == "" and len(drawing.entities) == 19_800
    assert all(layer == LONG_LAYER for layer in drawing.layers) and not any(e.linetype == "construction" for e in drawing.entities)
    assert took < AT_THE_MOST_S, f"{took:.2f} s"


def test_every_entity_on_a_layer_holds_the_drawing_s_one_string_for_its_name(tmp_path):
    """The read gives each layer's name as one string, however many strings the file spells it with (a line in model
    space and a reference each hold their own): a count, a set or a filter over the drawing's layers then meets the
    same string at every entity and never compares a long name again at each copy (item E15b)."""
    name = "Ā" * 50_000
    path = placed_on(tmp_path / "two.dxf", name, places=3, lines=4, first=name)
    drawing = read_dxf(path)
    assert len(drawing.entities) == 13 and all(layer == name for layer in drawing.layers)
    assert len({id(layer) for layer in drawing.layers}) == 1, "a layer's name is held as more than one string"
    other = imported.ImportedDrawing("made.dxf")  # and so for any drawing a reader makes, whatever strings it is given
    from jjcad.core.sketch.model import Line

    for i in range(4):
        other.add(Line("", start=(float(i), 0.0), end=(float(i), 1.0)), "".join(["L", "1"]))  # four strings of one name
    other.add(Line("", start=(9.0, 0.0), end=(9.0, 1.0)), "L2")
    assert len({id(layer) for layer in other.layers}) == 2 and other.layers[0] is other.layers[3]


@pytest.mark.parametrize("layer", ["CONSTRUCTION", "construction", "CONﬆRUCTION"])
def test_a_reference_on_the_construction_layer_in_any_case_gives_construction_lines(tmp_path, layer):
    """Decision 167 kept through E15b's fold: geometry on the layer "Construction", whatever its case, is construction
    geometry, a block's lines on layer 0 placed by a reference on it too. The case is folded, never lowered: U+FB06 (the
    "st" ligature) folds to "st", so a name one character shorter is still the construction layer."""
    doc = ezdxf.new("R2010")
    block = doc.blocks.new("B")
    block.add_line((0, 0), (0, 1))
    block.add_line((1, 0), (1, 1), dxfattribs={"layer": "CUT"})  # a block's line on a layer of its own keeps it
    doc.modelspace().add_blockref("B", (0, 0), dxfattribs={"layer": layer})
    doc.modelspace().add_line((5, 0), (5, 1), dxfattribs={"layer": layer})
    doc.modelspace().add_line((6, 0), (6, 1), dxfattribs={"layer": "CONSTRUCTIONS"})
    drawing = read_dxf(saved(doc, tmp_path / "c.dxf"))
    by = sorted((e.start[0], layer_of, e.linetype) for e, layer_of in zip(drawing.entities, drawing.layers))
    assert by == [(0.0, layer, "construction"), (1.0, "CUT", "normal"), (5.0, layer, "construction"), (6.0, "CONSTRUCTIONS", "normal")]


class Counted(str):
    """A layer's name as Insert DXF is given one from outside the drawing (the dialog's list hands back a new string
    from Qt, a feature's parameters one from its file), counting each time it is compared in full with another."""

    compared = 0
    __hash__ = str.__hash__

    def __eq__(self, other):
        Counted.compared += 1
        return str.__eq__(self, other)

    def __ne__(self, other):
        return not self.__eq__(other)


def test_insert_dxf_s_filters_compare_a_name_given_from_outside_the_drawing_once_never_at_each_entity(monkeypatch):
    """The same fault one step past the read (item E15b): each of Insert DXF's filters (the preview's, ``place``'s,
    the box's and the count's) looked each entity's layer up in a set of the names it was given, which are strings of
    their own, so a long name was compared in full at every copy of a block on it: 19,800 lines on a layer of a
    million two-byte characters took 0.65 s a pass. The names given are found among the drawing's own once, and each
    entity's layer is then the same string as the one found."""
    from jjcad.core.sketch.model import Line, Sketch
    from jjcad.core.sketch.transform import Similarity

    name = "Ā" * 1000
    drawing = imported.ImportedDrawing("long.dxf")
    for i in range(200):
        drawing.add(Line("", start=(float(i), 0.0), end=(float(i), 1.0)), name)
    drawing.add(Line("", start=(500.0, 0.0), end=(500.0, 1.0)), "OTHER")
    checks = {
        "the preview's filter": (lambda given: sum(1 for _entity, _layer in drawing.on_layers(given)), 200),
        "the count": (lambda given: drawing.count(given), 200),
        "the box": (lambda given: imported.drawing_box(drawing, given), (0.0, 0.0, 199.0, 1.0)),
        "place": (lambda given: len(imported.place(Sketch(), drawing, Similarity(), given)), 200),
    }
    for what, (check, expected) in checks.items():
        Counted.compared = 0
        given = [Counted("".join(["Ā"] * 1000))]
        assert check(given) == expected, what
        assert Counted.compared <= 1, f"{what}: the name given was compared {Counted.compared} times, once for each entity on it"
    assert drawing.count([Counted("NOT THERE")]) == 0 and drawing.count(None) == 201


def nested(path, depth: int = 40, loop: bool = False):
    """Blocks nested ``depth`` deep, each one MINSERT of 32,767 by 32,767 of the next, a line at the bottom, no cycle;
    with ``loop``, a block that holds itself referenced in model space too."""
    doc = ezdxf.new("R2010")
    doc.blocks.new("N0").add_line((0, 0), (1, 0))
    for level in range(1, depth + 1):
        inner = doc.blocks.new(f"N{level}").add_blockref(f"N{level - 1}", (0, 0))
        inner.dxf.row_count, inner.dxf.column_count, inner.dxf.row_spacing, inner.dxf.column_spacing = 32767, 32767, 1, 1
    doc.modelspace().add_blockref(f"N{depth}", (0, 0))
    if loop:
        doc.blocks.new("LOOP").add_blockref("LOOP", (0, 0))
        doc.modelspace().add_blockref("LOOP", (0, 0))
    return doc, saved(doc, path)


def test_nested_references_with_no_cycle_are_refused_as_too_many_pieces_never_as_holding_themselves(tmp_path):
    """Mr. Hamilton's J2 (decision 617 (b)): the count multiplied the places of forty nested MINSERTs past what a
    number holds, to infinity, and took infinity for a block that holds itself. The cycle is marked where it is
    found; any other total past the most, or past what a number holds, is too many pieces."""
    doc, path = nested(tmp_path / "nested.dxf")
    sums = dxf._Sums(doc)
    assert math.isinf(dxf.repeated_by(doc, sums)) and not sums.cycle
    with pytest.raises(ImportFileError) as refused:
        read_dxf(path)
    assert str(refused.value) == f"nested.dxf was not read: its block references would draw more than {imported.EXPANDED_MOST:,} pieces, the most JJ CAD reads that way from one file."
    assert refused.value.code == "import.file.too_much"
    doc, path = nested(tmp_path / "both.dxf", loop=True)  # a cycle is told as one, whatever else the file repeats
    sums = dxf._Sums(doc)
    dxf.repeated_by(doc, sums)
    assert sums.cycle
    with pytest.raises(ImportFileError, match="both.dxf was not read: a block in it holds itself, so its drawing has no end."):
        read_dxf(path)


def made_of_pieces(path, case: str):
    """A file whose pieces ezdxf makes from one entity, each piece taking its attributes, all on ``LONG_LAYER``: a
    model-space polyline of 20,000 bulged sides; 9,000 places, stretched, of a block's circle (each an ellipse); 2,000
    places of a block's polyline of five bulged sides on that layer of its own, placed by a reference on "REF"."""
    doc = ezdxf.new("R2010")
    if case == "a polyline in model space":
        doc.modelspace().add_lwpolyline([(i, i % 2, 0.4) for i in range(20_000)], format="xyb", dxfattribs={"layer": LONG_LAYER})
    elif case == "a block's circle stretched":
        doc.blocks.new("B").add_circle((0, 0), 1, dxfattribs={"layer": LONG_LAYER})
        array(doc, "B", rows=9_000, columns=1).dxf.xscale = 2.0
    else:
        doc.blocks.new("B").add_lwpolyline([(i, i % 2, 0.4) for i in range(6)], format="xyb", dxfattribs={"layer": LONG_LAYER})
        array(doc, "B", rows=2_000, columns=1).dxf.layer = "REF"
    return saved(doc, path)


@pytest.mark.timing
@pytest.mark.parametrize("case, pieces", [("a polyline in model space", 19_999), ("a block's circle stretched", 9_000), ("a block's polyline", 10_000)])
def test_a_long_layer_name_is_not_checked_again_at_each_piece_ezdxf_makes_of_an_entity(tmp_path, case, pieces):
    """E15b's search of the walk for any other per-piece work on a string the file holds once: ezdxf copies every
    attribute of an entity into each line, arc or ellipse it makes of it (a polyline's sides, a circle under a stretch)
    and checks each string as it sets it, so a long layer name cost its length at every piece made, outside every
    count: one model-space polyline of 20,000 sides on a layer of 200,000 characters took 12.1 s, with no reference
    at all. The walk gives ezdxf a copy bare of its strings and carries each piece's layer itself."""
    drawing, words, took, slowest = twice(read_dxf, made_of_pieces(tmp_path / "pieces.dxf", case))
    print(f"\n{case}, {pieces:,} pieces on a layer of 200,000 characters: {took * 1000:.0f} ms (the slower of two {slowest * 1000:.0f} ms)")
    assert words == "" and len(drawing.entities) == pieces
    assert all(layer == LONG_LAYER for layer in drawing.layers), "a piece lost its layer"
    if case == "a block's circle stretched":
        assert {e.type for e in drawing.entities} == {"ellipse"}
    assert took < AT_THE_MOST_S, f"{took:.2f} s"


def test_each_piece_of_a_block_keeps_its_own_layer_or_takes_its_reference_s(tmp_path):
    """The walk's copies carry no strings, so the walk gives each piece its layer: the block entity's own, or, on
    layer 0, its reference's (AutoCAD's display rule), through nested references and polylines' sides alike."""
    doc = ezdxf.new("R2010")
    inner = doc.blocks.new("IN")
    inner.add_lwpolyline([(0, 0, 0.5), (1, 0, 0), (1, 1, 0)], format="xyb")  # layer 0: takes the reference's
    inner.add_circle((5, 5), 1, dxfattribs={"layer": "HOLES"})
    outer = doc.blocks.new("OUT")
    outer.add_blockref("IN", (0, 0), dxfattribs={"layer": "MIDDLE", "xscale": 2.0, "yscale": 2.0})
    outer.add_line((9, 9), (9, 10))  # layer 0 at the top: the model-space reference's
    doc.modelspace().add_blockref("OUT", (0, 0), dxfattribs={"layer": "TOP"})
    drawing = read_dxf(saved(doc, tmp_path / "layers.dxf"))
    assert sorted((e.type, layer) for e, layer in zip(drawing.entities, drawing.layers)) == [
        ("arc", "MIDDLE"),
        ("circle", "HOLES"),
        ("line", "MIDDLE"),
        ("line", "TOP"),
    ]


def test_a_second_spelling_of_a_layer_s_name_given_again_as_one_string_is_compared_once():
    """The mutation step's survivor at ``ImportedDrawing._held``, now ``imported.Spellings`` (item E15b): the drawing's string for a name is found
    by the given string's identity, so a second spelling of a name the drawing already holds (a reference's layer,
    after a model-space line on the same layer held its own), given again at every copy of the block, is compared
    with the first spelling once, never at each copy."""
    from jjcad.core.sketch.model import Line

    name = "Ā" * 1000
    first, again = Counted("".join([name])), Counted("".join([name]))  # two strings of one name, as the file spells it twice
    drawing = imported.ImportedDrawing("twice.dxf")
    drawing.add(Line("", start=(-5.0, 0.0), end=(-5.0, 1.0)), first)
    Counted.compared = 0
    for i in range(200):
        drawing.add(Line("", start=(float(i), 0.0), end=(float(i), 1.0)), again)
    assert Counted.compared <= 1, f"the second spelling was compared {Counted.compared} times, once at each copy"
    assert len(drawing.layers) == 201 and all(layer is first for layer in drawing.layers)


# -- item-check's round on E15b (run wf_995a1ee2-82a): Mr. Hamilton's FAIL, the reviewer's majors, his FLAG -------------------


def unknown_kinds_in_a_block(path, kind: str, places: int):
    """A MINSERT of ``places`` places of a block holding a line and two entities of the unknown kind ``kind``, each
    entity spelling the kind's name for itself (R12, its text written by hand: ezdxf writes no kind it does not know)."""
    doc = ezdxf.new("R12")
    doc.blocks.new("B").add_line((0, 0), (0, 1))
    array(doc, "B", rows=places, columns=1)
    doc.saveas(path)
    text = path.read_text(encoding="cp1252")
    unknown = f"  0\n{kind}\n  8\n0\n 10\n0.0\n 20\n0.0\n 30\n0.0\n"
    at = text.index("  0\nENDBLK\n", text.index("\n  2\nB\n"))
    path.write_text(text[:at] + unknown + unknown + text[at:], encoding="cp1252")
    return path


def test_two_spellings_of_one_unknown_kind_in_a_block_are_counted_under_one_string_compared_once(tmp_path, monkeypatch):
    """Mr. Hamilton's FAIL and the reviewer's major (run wf_995a1ee2-82a): ezdxf gives each entity of a kind it does not
    know its own string for the kind's name, so in a block holding two such entities the skipped count compared the
    second spelling in full with the first at every place, twice (to read and to write), outside every count. The
    reader counts a kind through one string for each name (``imported.Spellings``), as the drawing holds its layers."""
    kind = "U" * 1000
    path = unknown_kinds_in_a_block(tmp_path / "kinds.dxf", kind, places=300)
    plain, made = dxf._kind_of, {}

    def counted(dxftype):
        named = plain(dxftype)
        if named is dxftype and dxftype.startswith("UUU"):  # the file's own name for a kind: one counting string for each string ezdxf gives
            return made.setdefault(id(dxftype), (dxftype, Counted(dxftype)))[1]
        return named

    monkeypatch.setattr(dxf, "_kind_of", counted)
    Counted.compared = 0
    drawing = read_dxf(path)
    compared = Counted.compared
    assert len(made) == 2, "ezdxf gives each entity of the kind its own string"
    assert compared <= 2, f"the second spelling was compared {compared} times, twice at each place"
    assert len(drawing.entities) == 300 and list(drawing.skipped.values()) == [600] and str(next(iter(drawing.skipped))) == kind


def test_insert_dxf_s_preview_compares_a_ticked_name_once_never_at_each_entity():
    """The reviewer's major and Mr. Hamilton's FLAG (run wf_995a1ee2-82a): the preview's own filter
    (``InsertDxfTool.refresh``) had no test that fails when it goes back to comparing each entity's layer with the
    ticked names; it is run here on a stand-in of the tool, with a ticked name the dialog hands back as a string of its
    own."""
    from types import SimpleNamespace

    from jjcad.core.sketch.model import Line
    from jjcad.core.sketch.transform import Similarity
    from jjcad.plugins.sketch import insert_tools

    name = "Ā" * 1000
    drawing = imported.ImportedDrawing("long.dxf")
    for i in range(200):
        drawing.add(Line("", start=(float(i), 0.0), end=(float(i), 1.0)), name)
    drawing.add(Line("", start=(500.0, 0.0), end=(500.0, 1.0)), "OTHER")
    shown: list = []
    dialog = SimpleNamespace(drawing=drawing, placement=Similarity, ticked_layers=lambda: [Counted("".join(["Ā"] * 1000))], view_fit=SimpleNamespace(shown=lambda plane, box: None))
    tool = SimpleNamespace(dialog=dialog, display=SimpleNamespace(set=shown.append, box=lambda: None), editor=SimpleNamespace(plane=None), changed=lambda: None)
    Counted.compared = 0
    insert_tools.InsertDxfTool.refresh(tool)
    assert len(shown) == 1 and len(shown[0]) == 200, "the preview shows the ticked layer's 200 lines"
    assert Counted.compared <= 1, f"the ticked name was compared {Counted.compared} times, once for each entity on it"


def test_pieces_ezdxf_makes_on_a_layer_name_autocad_would_not_allow_are_read_as_a_line_on_it_is(tmp_path):
    """Mr. Hamilton's FLAG (run wf_995a1ee2-82a), decided in S347 (7): a layer name holding a character AutoCAD does not
    allow in one ("CUT/OUTER") made ezdxf refuse each piece it made of a polyline or of a circle under a stretch, so
    those were counted as damaged, or a whole reference rolled back, while a line on the same layer was always read.
    The read's copies carry no strings now (``_nameless``), so every kind on such a layer is read on it, alike."""
    doc = ezdxf.new("R2010")
    block = doc.blocks.new("B")
    block.add_lwpolyline([(0, 0, 0.5), (1, 0, 0), (1, 1, 0)], format="xyb", dxfattribs={"layer": "CUTXOUTER"})
    block.add_circle((5, 5), 1, dxfattribs={"layer": "CUTXOUTER"})
    doc.modelspace().add_blockref("B", (0, 0), dxfattribs={"xscale": 2.0})
    doc.modelspace().add_lwpolyline([(20, 0, 0.5), (21, 0, 0)], format="xyb", dxfattribs={"layer": "CUTXOUTER"})
    doc.modelspace().add_line((30, 0), (30, 1), dxfattribs={"layer": "CUTXOUTER"})
    path = saved(doc, tmp_path / "named.dxf")
    path.write_text(path.read_text(encoding="utf-8").replace("CUTXOUTER", "CUT/OUTER"), encoding="utf-8")
    drawing = read_dxf(path)
    assert dict(drawing.skipped) == {}, "nothing on the layer counted as damaged"
    assert sorted((e.type, layer) for e, layer in zip(drawing.entities, drawing.layers)) == [
        ("arc", "CUT/OUTER"),  # the model-space polyline's bulged side
        ("ellipse", "CUT/OUTER"),  # the block's circle under the stretch
        ("ellipse_arc", "CUT/OUTER"),  # the block polyline's bulged side under the stretch
        ("line", "CUT/OUTER"),
        ("line", "CUT/OUTER"),
    ]
