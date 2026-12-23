"""The readers' most for what a file's references draw again (Phase 2.5 item E28; decision 615 (e), S345 (4)).

A file may draw again a hundred times what it draws once (its pieces reached the first time and its references that
draw), at least 20,000 pieces and never past 500,000 (``imported.most_again``): judged in pieces, never in bytes, so a
comment adds nothing, and on all the file draws once, wherever its elements stand in it. The tests of the floor itself
are ``test_import_hardening.py`` and ``test_import_work_counted.py``.
"""

from __future__ import annotations

from xml.etree import ElementTree

import ezdxf
import pytest

from jjcad.core.sketch import dxf, imported, svg
from jjcad.core.sketch.dxf import read_dxf
from jjcad.core.sketch.imported import EXPANDED_CEILING, EXPANDED_MOST, ImportFileError, most_again
from jjcad.core.sketch.svg import read_svg


HEAD = '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="100mm" height="100mm" viewBox="0 0 100 100">'


def uses(lines: int, times: int, padding: int = 0, tail: str = "") -> str:
    """A path of ``lines`` lines drawn by ``times`` use elements: it draws ``lines + times`` once (the path's first
    drawing and each use) and ``(times - 1) * lines`` again; a comment of ``padding`` characters; ``tail`` after it."""
    path = f'<path id="a" d="M0 0{"h1" * lines}"/>'
    return f"{HEAD}<!--{'x' * padding}--><defs>{path}</defs>{"<use xlink:href='#a'/>" * times}{tail}</svg>"


def test_the_rule_is_in_force():
    assert imported.EXPANDED_TIMES == imported.RULE_TIMES == 100


def test_the_most_is_a_hundred_times_what_a_file_draws_once_between_its_floor_and_its_ceiling():
    assert most_again(0) == EXPANDED_MOST == 20_000 and most_again(199) == 20_000 and most_again(201) == 20_100
    assert most_again(4_999) == 499_900 and most_again(5_000) == EXPANDED_CEILING == 500_000 and most_again(10**12) == 500_000


def test_an_svg_drawing_again_exactly_its_most_is_read_and_one_use_more_is_refused(tmp_path):
    """200 lines drawn by 202 uses draw 402 once and 40,200 again, exactly a hundred times: read. A 203rd use draws
    403 once and 40,400 again, past its 40,300: refused, the sentence naming what the file draws once."""
    path = tmp_path / "times.svg"
    path.write_text(uses(200, 202), encoding="utf-8")
    assert len(read_svg(path).entities) == 202 * 200
    path.write_text(uses(200, 203), encoding="utf-8")
    with pytest.raises(ImportFileError) as caught:
        read_svg(path)
    assert (
        str(caught.value)
        == "times.svg was not read: its use elements would draw more than 40,300 pieces, the most JJ CAD reads that way from a file that draws 403 pieces once."
    )
    assert caught.value.code == "import.file.too_much"


def test_a_file_padded_with_a_comment_gets_no_higher_most_than_the_same_file_without_it(tmp_path):
    """S345 (4): a file's size is padded at no cost. 1,000 lines drawn by 120 uses draw 1,120 once and 119,000 again,
    past their 112,000: refused, and refused in the same words with a comment of four million characters before them.
    Fails first with the most judged on the file's size in bytes."""
    plain, padded = tmp_path / "plain.svg", tmp_path / "padded.svg"
    plain.write_text(uses(1000, 120), encoding="utf-8")
    padded.write_text(uses(1000, 120, padding=4_000_000), encoding="utf-8")
    assert padded.stat().st_size > 100 * plain.stat().st_size
    words = []
    for path in (plain, padded):
        with pytest.raises(ImportFileError) as caught:
            read_svg(path)
        words.append(str(caught.value).replace(path.name, "the file"))
    assert (
        words[0]
        == words[1]
        == (
            "the file was not read: its use elements would draw more than 112,000 pieces, the most JJ CAD reads that way from a file that draws 1,120 pieces once."
        )
    )


def test_what_a_file_draws_once_counts_wherever_it_stands_in_the_file(tmp_path):
    """The rule is judged on all the file draws once, after the walk. 150 lines drawn by 310 uses draw 460 once and
    46,350 again, past their 46,000: refused. A path of 300 lines of the file's own raises the most to 76,000, and the
    file is read whether the path stands after the uses or before them (judged as the walk went, the uses had drawn
    past a hundred times what the walk had met once at the 304th use, before it reached the path)."""
    alone = tmp_path / "alone.svg"
    alone.write_text(uses(150, 310), encoding="utf-8")
    with pytest.raises(ImportFileError, match="more than 46,000 pieces"):
        read_svg(alone)
    own = f'<path d="M0 0{"v1" * 300}"/>'
    after, before = tmp_path / "after.svg", tmp_path / "before.svg"
    after.write_text(uses(150, 310, tail=own), encoding="utf-8")
    before.write_text(uses(150, 310).replace("<defs>", own + "<defs>"), encoding="utf-8")
    assert len(read_svg(after).entities) == len(read_svg(before).entities) == 310 * 150 + 300


def plan(folder, references: int, lines: int = 200, beside=None):
    """A DXF of one block of ``lines`` lines placed by ``references`` block references; ``beside`` adds what stands outside it."""
    doc = ezdxf.new("R2010")
    block = doc.blocks.new("B")
    for n in range(lines):
        block.add_line((n, 0), (n + 1, 0))
    for n in range(references):
        doc.modelspace().add_blockref("B", (0, n * 2))
    if beside is not None:
        beside(doc)
    path = folder / f"plan{references}.dxf"
    doc.saveas(path)
    return path


def test_a_dxf_drawing_again_exactly_its_most_is_read_and_one_reference_more_is_refused(tmp_path):
    """A block of 200 lines placed by 202 references: each place's first and the block's lines are the file's own
    (402), the rest drawn again (40,200), exactly a hundred times: read. A 203rd reference: refused before the read."""
    assert len(read_dxf(plan(tmp_path, 202)).entities) == 202 * 200
    with pytest.raises(ImportFileError) as caught:
        read_dxf(plan(tmp_path, 203))
    assert str(caught.value) == (
        "plan203.dxf was not read: its block references repeat 40,400 pieces, a curve counted by its points and each copy of a block once, "
        "more than the 40,300 JJ CAD reads that way from a file that draws 403 pieces once."
    )


def lines_beside(doc) -> None:
    for n in range(300):
        doc.modelspace().add_line((n, -5), (n + 1, -5))


def words_beside(doc) -> None:
    for n in range(300):
        doc.modelspace().add_text("a", dxfattribs={"insert": (n, -5)})


def a_block_nothing_draws(doc) -> None:
    spare = doc.blocks.new("SPARE")
    for n in range(300):
        spare.add_line((n, 0), (n + 1, 0))


@pytest.mark.parametrize("judge", ["the blocks' count", "the walk's"])
def test_one_drawing_has_one_most_as_an_svg_and_as_a_dxf(tmp_path, monkeypatch, judge):
    """What stands outside every reference is drawn once too, and both readers count it. 150 lines placed 310 times draw 460
    pieces once and 46,350 again, past their 46,000: refused, by the same figures. With 300 lines beside them the file draws
    760 once and is read. What draws nothing raises nothing: 300 texts, or 300 lines in a block or a definition no
    reference reaches. (Before, a DXF's own lines were left out: the same drawing was read as an SVG and refused as a DXF,
    in a sentence that miscounted what it draws once.)"""
    if judge == "the walk's":
        monkeypatch.setattr(dxf, "refuse_past_the_most", lambda *_a: None)
    once = "46,000.* from a file that draws 460 pieces once"
    own, texts, spare = f'<path d="M0 0{"v1" * 300}"/>', "<text>a</text>" * 300, f'<defs><path id="spare" d="M0 0{"v1" * 300}"/></defs>'
    page = tmp_path / "page.svg"
    for tail, beside in (("", None), (texts, words_beside), (spare, a_block_nothing_draws)):
        page.write_text(uses(150, 310, tail=tail), encoding="utf-8")
        for read, path in ((read_svg, page), (read_dxf, plan(tmp_path, 310, 150, beside))):
            with pytest.raises(ImportFileError, match=once):
                read(path)
    page.write_text(uses(150, 310, tail=own), encoding="utf-8")
    assert len(read_svg(page).entities) == len(read_dxf(plan(tmp_path, 310, 150, lines_beside)).entities) == 310 * 150 + 300


def test_the_dxf_walk_holds_the_rule_by_its_own_count_where_the_blocks_count_let_the_file_by(tmp_path, monkeypatch):
    """The blocks are counted before any is drawn; the walk counts what it draws and judges the rule once more at its end,
    so a place the first count missed is no way past it. With that count left out: the same file read, the same refused."""
    monkeypatch.setattr(dxf, "refuse_past_the_most", lambda *_a: None)
    assert len(read_dxf(plan(tmp_path, 202)).entities) == 202 * 200
    with pytest.raises(ImportFileError) as caught:
        read_dxf(plan(tmp_path, 203))
    assert str(caught.value) == (
        "plan203.dxf was not read: its block references would draw more than 40,300 pieces, the most JJ CAD reads that way from a file that draws 403 pieces once."
    )


def test_a_dxf_is_refused_past_the_most_its_caller_gives_and_read_up_to_it(tmp_path, monkeypatch):
    """The window's thread reads a file that draws little and leaves any other to a worker (``insert_read.read_here``):
    eleven references draw 2,000 lines again; given 2,000 the file is read, given 1,999 it is not, by the blocks' count
    and by the walk's alike. The blocks' count refuses before anything is drawn, the walk as it passes the most: given
    500, at the fourth reference."""
    path, drawn, real = plan(tmp_path, 11), [], dxf._Reader.whole
    monkeypatch.setattr(dxf._Reader, "whole", lambda self, entity: drawn.append(1) or real(self, entity))
    for counted, references in (("the blocks'", 0), ("the walk's", 4)):
        assert len(read_dxf(path, most=2_000).entities) == 2_200
        with pytest.raises(ImportFileError) as caught:
            read_dxf(path, most=1_999)
        assert caught.value.code == "import.file.too_much"
        drawn.clear()
        with pytest.raises(ImportFileError):
            read_dxf(path, most=500)
        assert len(drawn) == references, f"by {counted} count {len(drawn)} references were drawn before the refusal"
        monkeypatch.setattr(dxf, "refuse_past_the_most", lambda *_a: None)


def test_a_drawing_of_rectangles_earns_what_each_draws_and_not_one_for_each(tmp_path):
    """45 rounded rectangles of eight pieces drawn by 100 uses draw 460 once and 35,640 again, inside their 46,000: read. By
    140 uses they draw 500 once and 50,040 again, past their 50,000: refused by the rule and not at the floor."""
    path = tmp_path / "cards.svg"
    rects = "".join(f'<rect x="{n}" width="9" height="6" rx="2"/>' for n in range(45))
    for uses_, words in ((100, None), (140, "more than 50,000 pieces, the most JJ CAD reads that way from a file that draws 500 pieces once")):
        path.write_text(f'{HEAD}<defs><g id="a">{rects}</g></defs>{"<use xlink:href='#a'/>" * uses_}</svg>', encoding="utf-8")
        if words is None:
            assert len(read_svg(path).entities) == uses_ * 45 * 8
        else:
            with pytest.raises(ImportFileError, match=words):
                read_svg(path)


def test_no_kind_of_shape_draws_more_than_the_reader_allows_it_beforehand(tmp_path):
    """The shortcut of the next test stands on a bound made before the walk: for each kind, its worst case."""
    worst = {
        "path": '<path d="M0 0h1zh1zh1zv1zl1 1zz"/>', "rect": '<rect width="9" height="6" rx="2"/>', "circle": '<circle r="1"/>', "ellipse": '<ellipse rx="2" ry="1"/>',
        "line": '<line x2="1"/>', "polyline": '<polyline points="0 0 1 1 2 0 3 1"/>', "polygon": '<polygon points="0 0 1 1 2 0 3 1"/>',
    }  # fmt: skip
    assert worst.keys() == svg.SHAPES.keys() and svg.own_at_most([]) == 0
    for kind, element in worst.items():
        root = ElementTree.fromstring(f"{HEAD}{element * 3}</svg>")
        reader = svg._Reader("a.svg", root, (100.0, 100.0))
        for child in root:
            reader.walk(child, (1.0, 0.0, 0.0, 1.0, 0.0, 0.0), "0")
        assert 0 < reader.own <= svg.own_at_most(list(root.iter())), f"{kind}: {reader.own} drawn"


def test_a_small_file_that_could_never_earn_more_than_the_floor_is_refused_at_the_floor(tmp_path, monkeypatch):
    """Twenty levels of two of one line ask for a million copies from 1,700 bytes. Nothing in so small a file could
    raise its most past the floor, so the walk stops there: the sentence names 20,000 and one file, not the 500,000 any
    file has, which the walk would else have drawn first (some three seconds). Fails first with the walk's most the
    ceiling for every file."""
    groups = "".join(f'<g id="g{n}"><use xlink:href="#g{n - 1}"/><use xlink:href="#g{n - 1}" x="1"/></g>' for n in range(1, 21))
    path = tmp_path / "fan_out.svg"
    # with sixty empty elements more it holds 125, each counted once for what it could earn: 130 pieces at the most
    path.write_text(f'{HEAD}<defs><path id="g0" d="M0 0 L1 1"/>{groups}</defs>{"<g/>" * 60}<use xlink:href="#g20"/></svg>', encoding="utf-8")
    steps, real = [], svg._Reader.step
    monkeypatch.setattr(svg._Reader, "step", lambda self: steps.append(1) or real(self))
    with pytest.raises(ImportFileError) as caught:
        read_svg(path)
    assert len(steps) <= EXPANDED_MOST + 2, f"{len(steps):,} pieces drawn before the refusal"
    assert str(caught.value) == "fan_out.svg was not read: its use elements would draw more than 20,000 pieces, the most JJ CAD reads that way from one file."
