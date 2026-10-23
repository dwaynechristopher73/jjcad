"""``tools/kb_gen.py``: the generated blocks of ``docs/kb`` stay fresh and
read the same on every machine.

A stale committed block fails ``test_every_committed_block_is_fresh``; the
fix is ``python tools/kb_gen.py`` and a commit. The other tests exercise the
mechanism on temporary files and the renderers on the app loaded headless,
so they mean something before any KB file exists. The generator never
touches the global registry: it loads the built-in plugins into its own.
"""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
LABELS = ("BUILT", "FUSION-REFERENCE", "UNCONFIRMED", "PLANNED:", "NOT PLANNED")


@pytest.fixture(scope="module")
def kb_gen():
    spec = importlib.util.spec_from_file_location("kb_gen", REPO / "tools" / "kb_gen.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def ctx(kb_gen):
    return kb_gen.Context()


def _block(name: str, body: str) -> str:
    return f"{kb_start(name)}\n{body}\n{kb_end(name)}"


def kb_start(name: str) -> str:
    return f"<!-- kb:generated start:{name} -->"


def kb_end(name: str) -> str:
    return f"<!-- kb:generated end:{name} -->"


def test_every_committed_block_is_fresh(kb_gen, ctx):
    """Every ``docs/kb/*.md`` block reads as the generator writes it now.
    Vacuous until the first KB file is committed; the fix for a failure is
    ``python tools/kb_gen.py``, then a commit."""
    files = kb_gen.kb_files()
    for path in files:
        kb_gen.blocks_in(path.read_text(encoding="utf-8"))  # mismatched markers raise here
    stale = kb_gen.check(files, ctx)
    assert not stale, "Stale generated blocks (run `python tools/kb_gen.py` and commit): " + "; ".join(
        f"{path.relative_to(REPO).as_posix()}: {', '.join(names)}" for path, names in stale.items()
    )


def test_rendering_twice_gives_the_same_text(kb_gen):
    """Two fresh loads of the app render every block identically (no run-to-run noise)."""
    names = list(kb_gen.BLOCKS) + ["commands/sketch", "commands/shell"]
    first = {name: kb_gen.render(name, kb_gen.Context()) for name in names}
    second = {name: kb_gen.render(name, kb_gen.Context()) for name in names}
    assert first == second
    assert all(first[name].strip() for name in names), "an empty block renders nothing"


def test_stale_block_is_reported_then_fixed(kb_gen, ctx, tmp_path):
    """A block whose content differs is reported by ``check``; ``rewrite``
    replaces only that content, leaves the hand-written text alone, and a
    second run changes nothing."""
    hand_before = "# A page\n\nHand-written words stay.\n\n"
    hand_after = "\n\nMore hand-written words, with a `<!-- kb:generated` mention outside any block.\n"
    path = tmp_path / "page.md"
    path.write_text(hand_before + _block("api-version", "old text") + hand_after, encoding="utf-8")

    assert kb_gen.check([path], ctx) == {path: ["api-version"]}
    assert kb_gen.rewrite([path], ctx) == {path: ["api-version"]}
    text = path.read_text(encoding="utf-8")
    assert text.startswith(hand_before) and text.endswith(hand_after)
    assert "old text" not in text and "API_VERSION" in text
    assert kb_gen.check([path], ctx) == {}
    assert kb_gen.rewrite([path], ctx) == {}
    assert path.read_text(encoding="utf-8") == text


def test_empty_block_keeps_the_text_after_it(kb_gen, ctx, tmp_path):
    """A block written empty (its start marker straight above its end marker,
    the way a new page is drafted) is filled and the hand-written text after
    it stays. Found in pass 1: the first rewrite of 08-fusion-parity.md lost
    the section after its empty block."""
    tail = "\n\n## After the block\n\nThis section must survive.\n"
    path = tmp_path / "page.md"
    path.write_text("# Page\n\n" + kb_start("aliases") + "\n" + kb_end("aliases") + tail, encoding="utf-8")
    assert kb_gen.rewrite([path], ctx) == {path: ["aliases"]}
    text = path.read_text(encoding="utf-8")
    assert text.endswith(kb_end("aliases") + tail)
    assert text.startswith("# Page\n\n" + kb_start("aliases") + "\n| Alias")
    assert kb_gen.check([path], ctx) == {}


def test_unknown_block_and_bad_markers_are_refused(kb_gen, ctx):
    with pytest.raises(kb_gen.KbGenError, match="No renderer for the block 'no-such-block'"):
        kb_gen.rewrite_text(_block("no-such-block", "x"), ctx)
    with pytest.raises(kb_gen.KbGenError, match="never closed"):
        kb_gen.blocks_in(kb_start("api-version") + "\nx\n")
    with pytest.raises(kb_gen.KbGenError, match="ends without starting"):
        kb_gen.blocks_in("x\n" + kb_end("api-version") + "\n")
    with pytest.raises(kb_gen.KbGenError, match="not closed before"):
        kb_gen.blocks_in(kb_start("api-version") + "\n" + kb_start("schema") + "\n" + kb_end("schema") + "\n")


def test_fusion_table_matches_the_registered_commands(kb_gen, ctx):
    """One Fusion row per registered command, no row for a command that is
    gone, and every label one of the KB's five."""
    registered = {spec.id for spec in ctx.registry.commands()}
    rows = set(kb_gen.FUSION_EQUIVALENTS)
    assert registered - rows == set(), "commands with no Fusion row in tools/kb_gen.py FUSION_EQUIVALENTS"
    assert rows - registered == set(), "Fusion rows for commands that no longer exist"
    for command_id, (equivalent, label) in kb_gen.FUSION_EQUIVALENTS.items():
        assert equivalent.strip(), command_id
        assert label.startswith(LABELS), f"{command_id}: label {label!r} is not one of {LABELS}"


def test_blocks_carry_nothing_machine_specific(kb_gen, ctx):
    """No absolute path, drive letter, home folder or installed version in any block."""
    forbidden = [str(REPO), str(REPO).replace("\\", "/"), str(Path.home()), "site-packages"]
    drive = re.compile(r"\b[A-Za-z]:[\\/]")
    for name in kb_gen.BLOCKS:
        text = kb_gen.render(name, ctx)
        for needle in forbidden:
            assert needle not in text, f"{name} contains {needle!r}"
        assert not drive.search(text), f"{name} contains a drive-letter path"


def test_cli_check_then_rewrite(kb_gen, tmp_path, capsys):
    """``--check`` exits 1 naming the stale block, a plain run rewrites it, ``--check`` then exits 0."""
    path = tmp_path / "page.md"
    path.write_text(_block("aliases", "stale") + "\n", encoding="utf-8")
    assert kb_gen.main(["--check", str(path)]) == 1
    out = capsys.readouterr().out
    assert "stale:" in out and "aliases" in out and "python tools/kb_gen.py" in out
    assert kb_gen.main([str(path)]) == 0
    assert "rewrote:" in capsys.readouterr().out
    assert kb_gen.main(["--check", str(path)]) == 0
    assert "every generated block is fresh" in capsys.readouterr().out
    assert "`L`" in path.read_text(encoding="utf-8")


def _refs_fixture(tmp_path: Path) -> tuple[Path, Path]:
    """A changed source file and a KB page citing it four ways: a repo path,
    a bare file name, a line past the end, and a citation inside a generated
    block (which regenerates, so it is never listed)."""
    source = tmp_path / "src" / "thing.py"
    source.parent.mkdir()
    source.write_text("one\ntwo\nthree = 3\nfour\nfive\n", encoding="utf-8")
    page = tmp_path / "page.md"
    page.write_text(
        "# Page\n\n"
        "Cites `src/thing.py:3` and `src/other.py:2`.\n"
        "A bare name `thing.py:4-5`; past the end `src/thing.py:9`.\n"
        + _block("api-version", "a block citing `src/thing.py:1`")
        + "\n",
        encoding="utf-8",
    )
    return source, page


def test_refs_lists_the_hand_written_references_into_changed_files(kb_gen, tmp_path):
    """``--refs`` (UPDATE.md step 5): every ``path:line`` or ``path:a-b``
    reference in the hand-written text that points into a changed file is
    listed with the KB line it sits on and what the referenced source line
    reads now; a bare file name matches a changed file of that name; a
    reference into an unchanged file or inside a generated block is left
    out; a line past the end of the file is flagged."""
    _source, page = _refs_fixture(tmp_path)
    refs = kb_gen.line_references(page.read_text(encoding="utf-8"), "page.md")
    assert [(r.path, r.first, r.last, r.kb_line) for r in refs] == [
        ("src/thing.py", 3, 3, 3),
        ("src/other.py", 2, 2, 3),
        ("thing.py", 4, 5, 4),
        ("src/thing.py", 9, 9, 4),
    ]
    found = kb_gen.references_into(["src/thing.py"], [page], root=tmp_path)
    assert [(r.path, r.first, r.kb_file) for r in found] == [
        ("src/thing.py", 3, "page.md"),
        ("thing.py", 4, "page.md"),
        ("src/thing.py", 9, "page.md"),
    ]
    report = kb_gen.refs_report(["src/thing.py"], [page], root=tmp_path)
    assert report.startswith("1 changed file(s); 3 reference(s) into them in the hand-written text")
    assert "page.md:3  `src/thing.py:3`  ->  three = 3" in report
    assert "page.md:4  `thing.py:4-5`  ->  four" in report
    assert "page.md:4  `src/thing.py:9`  ->  (past the end: the file has 5 lines)" in report
    assert "other.py" not in report and "thing.py:1" not in report


def test_cli_refs_prints_the_report_for_the_files_git_names(kb_gen, tmp_path, monkeypatch, capsys):
    """``--refs REV`` asks git for the files changed since REV (replaced here)
    and prints the report for the KB files; it exits 0 whatever it finds."""
    _source, page = _refs_fixture(tmp_path)
    asked: list[str] = []
    monkeypatch.setattr(kb_gen, "changed_files", lambda revision: asked.append(revision) or ["src/thing.py"])
    monkeypatch.setattr(kb_gen, "kb_files", lambda: [page])
    monkeypatch.setattr(kb_gen, "REPO", tmp_path)
    assert kb_gen.main(["--refs", "abc123"]) == 0
    assert asked == ["abc123"]
    out = capsys.readouterr().out
    assert "3 reference(s)" in out and "three = 3" in out
