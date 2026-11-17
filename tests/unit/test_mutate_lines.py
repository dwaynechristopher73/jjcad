"""Item M-R9 (decisions 330 and 333): mutation on an item's changed core lines, one mutant a line.

The tool is run on a small git repository made in the test's folder: a module under ``jjcad/core`` and a headless test,
then a commit that changes two lines of the module, one that the test reaches and one that no test reaches.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import mutate_lines  # noqa: E402
import nightly  # noqa: E402

MODULE = "jjcad/core/scale.py"
A_TEST = "tests/unit/test_scale.py"
BEFORE = "def scale(x, k):\n    return x * k\n"
AFTER = "def scale(x, k):\n    return k * x\n\n\ndef unused(x):\n    return x - 1\n"  # line 2 changed, lines 3 to 6 added


def git(repo: Path, *args: str) -> str:
    # the hosted runner has no git identity (KB: the runner has no git identity)
    proc = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=repo, check=True, capture_output=True, text=True)
    return proc.stdout.strip()


def repo_with_a_change(repo: Path, after: dict[str, str]) -> str:
    """The module and its test committed, then ``after`` committed on top; returns the first commit's sha."""
    files = {
        "jjcad/__init__.py": "",
        "jjcad/core/__init__.py": "",
        MODULE: BEFORE,
        "tests/__init__.py": "",
        "tests/unit/__init__.py": "",
        A_TEST: "from jjcad.core.scale import scale\n\n\ndef test_scale():\n    assert scale(2, 3) == 6\n",
        "pyproject.toml": '[tool.pytest.ini_options]\ntestpaths = ["tests"]\n',
    }
    for path, text in files.items():
        (repo / path).parent.mkdir(parents=True, exist_ok=True)
        (repo / path).write_text(text, encoding="utf-8")
    git(repo, "init", "-q")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    base = git(repo, "rev-parse", "HEAD")
    for path, text in after.items():
        (repo / path).parent.mkdir(parents=True, exist_ok=True)
        (repo / path).write_text(text, encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "the item")
    return base


def test_a_changed_line_no_test_reaches_is_a_survivor_and_a_reached_ones_mutant_is_killed(tmp_path):
    base = repo_with_a_change(tmp_path, {MODULE: AFTER})
    assert mutate_lines.changed_lines(tmp_path, base) == {MODULE: [2, 3, 4, 5, 6]}
    result = mutate_lines.run(tmp_path, base, item="X1", tests=[A_TEST], budget=600)
    outcomes = {(m.line, m.outcome) for m in result.mutants}
    assert outcomes == {(2, "killed"), (6, "survived")}, result.mutants  # one mutant a line; lines 3 to 5 give none
    survivor = next(m for m in result.mutants if m.outcome == "survived")
    assert (survivor.before, survivor.why) == ("return x - 1", "no test reaches the line") and survivor.after != survivor.before
    report = (tmp_path / ".gate" / "review" / "X1-mutants.md").read_text(encoding="utf-8")
    assert f"| survived | `{MODULE}:6` | `return x - 1` |" in report and f"| killed | `{MODULE}:2` |" in report
    assert "1 killed, 1 survived" in result.summary
    assert (tmp_path / MODULE).read_text(encoding="utf-8") == AFTER  # the checkout is never touched


def test_a_test_failing_in_the_copy_with_no_mutant_is_left_out_and_named_never_a_kill(tmp_path):
    """A test that fails in the throwaway copy before any mutant (it reads a file the copy does not hold) judges nothing:
    it is left out, so a line only it reaches survives as one no test reaches, never a mutant it 'kills'."""
    broken = "tests/unit/test_unused.py"
    text = "from pathlib import Path\n\nfrom jjcad.core.scale import unused\n\n\ndef test_unused_reads_the_docs():\n    assert unused(3) == 2 and Path('docs/notes.md').is_file()\n"
    base = repo_with_a_change(tmp_path, {MODULE: AFTER, "docs/notes.md": "a note\n", broken: text})
    result = mutate_lines.run(tmp_path, base, item="X3", tests=[A_TEST, broken], budget=600)
    assert {(m.line, m.outcome, m.why) for m in result.mutants} == {(2, "killed", ""), (6, "survived", "no test reaches the line")}
    assert "1 test(s) left out as failing in the copy with no mutant" in result.summary
    assert f"- `{broken}::test_unused_reads_the_docs`" in (tmp_path / ".gate" / "review" / "X3-mutants.md").read_text(encoding="utf-8")


def test_a_line_run_only_at_import_is_judged_by_the_whole_set_never_called_unreached(tmp_path):
    """A module-level line (a constant, a catalogue's key) runs when the module is imported, outside any test: its mutant
    is run against every mapped test, not passed as a line no test reaches (E5b's run: `errors.py:79`, a code's key). The
    module is imported first by a conftest, before any plugin's ``pytest_configure``, as the repository's conftests do."""
    name_test = "tests/unit/test_name.py"
    base = repo_with_a_change(
        tmp_path,
        {
            MODULE: 'NAME = "scale"\n' + BEFORE,
            name_test: 'from jjcad.core.scale import NAME\n\n\ndef test_name():\n    assert NAME == "scale"\n',
            "tests/conftest.py": "import jjcad.core.scale  # noqa: F401\n",
        },
    )
    result = mutate_lines.run(tmp_path, base, item="X4", tests=[A_TEST, name_test], budget=600)
    assert [(m.line, m.outcome) for m in result.mutants] == [(1, "killed")], result.mutants


def test_an_item_that_changes_no_core_line_runs_nothing(tmp_path):
    base = repo_with_a_change(tmp_path, {"docs/notes.md": "a note\n", "jjcad/plugins/tool.py": "x = 1\n"})
    calls = []
    result = mutate_lines.run(tmp_path, base, item="X2", tests=[A_TEST], runner=lambda *a: calls.append(a) or 0)
    assert result.summary == f"mutation: no line under jjcad/core changed since {base}, so nothing ran"
    assert not calls and not result.mutants and result.report is None
    assert not (tmp_path / ".gate").exists()  # no copy made, no file written


def test_an_event_run_keeps_the_sessions_mark_and_a_close_out_takes_the_modules_changed_since_its_commit(tmp_path, monkeypatch):
    base = repo_with_a_change(tmp_path, {MODULE: AFTER, "jjcad/plugins/tool.py": "x = 1\n"})
    assert nightly.core_modules_since(tmp_path, base) == [MODULE]
    released, seen = [], []
    monkeypatch.setattr(nightly, "release_session_mark", lambda repo: released.append(repo))
    monkeypatch.setattr(nightly, "run_and_record", lambda repo, *a, since=None: seen.append(since) or 0)
    assert nightly.main(["--only", "mutation", "--since", base], repo=tmp_path) == 0
    assert seen == [base] and not released  # the close-out's own session keeps its mark (item M-L)
    assert nightly.main(["--only", "mutation"], repo=tmp_path) == 0
    assert len(released) == 1  # a night's run still releases its own
    assert nightly.main(["--only", "mutation,property", "--lines-since", base], repo=tmp_path) == 2
