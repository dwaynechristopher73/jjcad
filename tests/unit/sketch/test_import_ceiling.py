"""The readers' most for what a file's references draw again (Phase 2.5 item E28; decision 615 (e), S345 (4)).

A file may draw again a hundred times what it draws once (its pieces reached the first time and its references that
draw), at least 20,000 pieces and never past 500,000 (``imported.most_again``): judged in pieces, never in bytes, so a
comment adds nothing, and on all the file draws once, wherever its elements stand in it. The tests of the floor itself
are ``test_import_hardening.py`` and ``test_import_work_counted.py``.
"""

from __future__ import annotations

import ezdxf
import pytest

from jjcad.core.sketch import imported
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


def test_a_dxf_drawing_again_exactly_its_most_is_read_and_one_reference_more_is_refused(tmp_path):
    """A block of 200 lines placed by 202 references: each place's first and the block's lines are the file's own
    (402), the rest drawn again (40,200), exactly a hundred times: read. A 203rd reference: refused before the read."""

    def plan(references: int):
        doc = ezdxf.new("R2010")
        block = doc.blocks.new("B")
        for n in range(200):
            block.add_line((n, 0), (n + 1, 0))
        for n in range(references):
            doc.modelspace().add_blockref("B", (0, n * 2))
        path = tmp_path / f"plan{references}.dxf"
        doc.saveas(path)
        return path

    assert len(read_dxf(plan(202)).entities) == 202 * 200
    with pytest.raises(ImportFileError) as caught:
        read_dxf(plan(203))
    assert str(caught.value) == (
        "plan203.dxf was not read: its block references repeat 40,400 pieces, a curve counted by its points and each copy of a block once, "
        "more than the 40,300 JJ CAD reads that way from a file that draws 403 pieces once."
    )


def test_a_small_file_that_could_never_earn_more_than_the_floor_is_refused_at_the_floor(tmp_path):
    """Twenty levels of two of one line ask for a million copies from 1,700 bytes. Nothing in so small a file could
    raise its most past the floor, so the walk stops there: the sentence names 20,000 and one file, not the 500,000 any
    file has, which the walk would else have drawn first (some three seconds). Fails first with the walk's most the
    ceiling for every file."""
    groups = "".join(f'<g id="g{n}"><use xlink:href="#g{n - 1}"/><use xlink:href="#g{n - 1}" x="1"/></g>' for n in range(1, 21))
    path = tmp_path / "fan_out.svg"
    path.write_text(f'{HEAD}<defs><path id="g0" d="M0 0 L1 1"/>{groups}</defs><use xlink:href="#g20"/></svg>', encoding="utf-8")
    with pytest.raises(ImportFileError) as caught:
        read_svg(path)
    assert str(caught.value) == "fan_out.svg was not read: its use elements would draw more than 20,000 pieces, the most JJ CAD reads that way from one file."
