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
    assert result.summary == f"mutation: no line under jjcad/core added or changed since {base}, so nothing ran"
    assert not calls and not result.mutants and result.report is None
    assert not (tmp_path / ".gate").exists()  # no copy made, no file written


def test_an_event_run_keeps_the_sessions_mark_and_a_close_out_takes_the_modules_changed_since_its_commit(tmp_path, monkeypatch):
    base = repo_with_a_change(tmp_path, {MODULE: AFTER, "jjcad/plugins/tool.py": "x = 1\n"})
    assert nightly.core_modules_since(tmp_path, base) == [MODULE]
    released, seen = [], []
    monkeypatch.setattr(nightly, "release_session_mark", lambda repo: released.append(repo))
    monkeypatch.setattr(nightly, "run_and_record", lambda repo, *a, since=None: seen.append(since) or 0)
    assert nightly.main(["--only", "mutation", "--since", base], repo=tmp_path) == 0 and nightly.main(["--since", base], repo=tmp_path) == 0
    assert seen == [base, base] and not released  # the close-out's own session keeps its mark (item M-L)
    assert nightly.main(["--only", "property"], repo=tmp_path) == 0 and nightly.main(["--only", "random"], repo=tmp_path) == 0
    assert not released  # step 2a's deep property and random-order runs, a build session's own (the review's blocker)
    assert nightly.main([], repo=tmp_path) == 0
    assert len(released) == 1  # the whole night, a scheduled task's session, still releases its own
    assert nightly.main(["--only", "mutation,property", "--lines-since", base], repo=tmp_path) == 2


def test_the_item_routines_command_runs_the_changed_lines_step_and_names_its_survivors_file(tmp_path, monkeypatch):
    """Step 2a's own command, through nightly.py's entry point by step: the item's survivors' file is written under its
    id, the summary printed, the session's mark kept."""
    base = repo_with_a_change(tmp_path, {MODULE: AFTER})
    released = []
    monkeypatch.setattr(nightly, "release_session_mark", lambda repo: released.append(repo))
    monkeypatch.setattr(nightly, "mutation_tests", lambda repo, files: [A_TEST])  # the fixture repo has no import map
    assert nightly.main(["--only", "mutation", "--lines-since", base, "--item", "X6"], repo=tmp_path) == 0
    report = (tmp_path / ".gate" / "review" / "X6-mutants.md").read_text(encoding="utf-8")
    assert f"| survived | `{MODULE}:6` |" in report and f"| killed | `{MODULE}:2` |" in report and not released


def test_a_test_file_that_cannot_be_collected_in_the_copy_is_never_a_kill(tmp_path):
    """A test file that fails at its import in the copy is left out of every run, the whole set's too: pytest collects a
    file named on its command line whatever ``--ignore`` says, and its error would end the run as if the mutant killed."""
    broken = "tests/unit/test_docs.py"
    text = "from pathlib import Path\n\nassert Path('docs/notes.md').is_file()\n\n\ndef test_docs():\n    pass\n"
    base = repo_with_a_change(tmp_path, {MODULE: 'NAME = "scale"\n' + BEFORE, "docs/notes.md": "a note\n", broken: text})
    result = mutate_lines.run(tmp_path, base, item="X7", tests=[A_TEST, broken], budget=600)
    assert [(m.line, m.outcome) for m in result.mutants] == [(1, "survived")], result.mutants  # no test reads NAME
    assert f"- `{broken}`" in (tmp_path / ".gate" / "review" / "X7-mutants.md").read_text(encoding="utf-8")


def test_a_test_file_that_imports_a_tool_by_name_judges_in_the_mutant_runs_as_in_the_mapping(tmp_path):
    """The mapping run and every mutant run share one environment (`tools/` on the path): a test file that imports a tool
    by name collects in both, so a line it cannot judge survives rather than reading as killed by a collection error."""
    tool_test = "tests/unit/test_a_tool.py"
    base = repo_with_a_change(tmp_path, {MODULE: 'NAME = "scale"\n' + BEFORE, tool_test: "import routes\n\n\ndef test_routes():\n    assert routes\n"})
    result = mutate_lines.run(tmp_path, base, item="X9", tests=[A_TEST, tool_test], budget=600)
    assert [(m.line, m.outcome) for m in result.mutants] == [(1, "survived")], result.mutants  # no test reads NAME


def test_a_module_first_imported_inside_a_test_is_judged_by_the_whole_set(tmp_path):
    """A module imported lazily, first inside a test's body (as `jjcad/core`'s function-level imports do), runs its own
    lines there: every later test leans on them, so a module-level line's mutant runs against the whole set."""
    lazy = "tests/unit/test_lazy.py"
    text = "def test_first():\n    import jjcad.core.scale  # noqa: F401\n\n\ndef test_second():\n    from jjcad.core.scale import NAME\n\n    assert NAME == 'scale'\n"
    base = repo_with_a_change(tmp_path, {MODULE: 'NAME = "scale"\n' + BEFORE, lazy: text})
    result = mutate_lines.run(tmp_path, base, item="X10", tests=[lazy], budget=600)
    assert [(m.line, m.outcome) for m in result.mutants] == [(1, "killed")], result.mutants


def test_a_line_run_in_a_module_fixtures_set_up_is_judged_by_the_whole_set(tmp_path):
    """A module-scoped fixture's set-up runs inside its first test: a line it runs is leaned on by every test of the
    module, so its mutant runs against the whole set, here killed by the second test alone."""
    built = "tests/unit/test_built.py"
    text = (
        "import pytest\n\nfrom jjcad.core.scale import scale\n\n\n@pytest.fixture(scope='module')\ndef made():\n    return scale(2, 3)\n\n\n"
        "def test_first(made):\n    assert made is not None\n\n\ndef test_second(made):\n    assert made == 6\n"
    )
    base = repo_with_a_change(tmp_path, {MODULE: AFTER, built: text})
    result = mutate_lines.run(tmp_path, base, item="X8", tests=[built], budget=600)
    assert {(m.line, m.outcome) for m in result.mutants} == {(2, "killed"), (6, "survived")}, result.mutants


WORKER_TEST = "tests/unit/test_worker.py"
WORKER_TEST_TEXT = (
    "import subprocess\nimport sys\nfrom pathlib import Path\n\n\n"
    "def test_unused_in_a_process_of_its_own():\n"
    "    code = 'from jjcad.core.scale import unused; assert unused(3) == 2'\n"
    "    subprocess.run([sys.executable, '-c', code], check=True, cwd=Path(__file__).resolve().parents[2])\n"
)


def test_a_line_run_only_in_a_worker_process_is_judged_by_the_files_named_for_such_lines(tmp_path):
    """Method change M24 (item E11's run: `jobs.py`'s worker, started by the tests as a process of its own): the mapping
    follows the test process alone, so line 6, run only in a child process, is one no test reaches; with the test file
    that starts the child named for such lines its mutant is run and killed, and a file that does not reach it leaves it
    a survivor that says so."""
    base = repo_with_a_change(tmp_path, {MODULE: AFTER, WORKER_TEST: WORKER_TEST_TEXT})
    unseen = mutate_lines.run(tmp_path, base, item="X1", tests=[A_TEST, WORKER_TEST], budget=600)
    assert {(m.line, m.outcome, m.why) for m in unseen.mutants} == {(2, "killed", ""), (6, "survived", "no test reaches the line")}
    judged = mutate_lines.run(tmp_path, base, item="X1", tests=[A_TEST, WORKER_TEST], budget=600, unreached_tests=[WORKER_TEST])
    assert {(m.line, m.outcome, m.why) for m in judged.mutants} == {(2, "killed", ""), (6, "killed", "")}
    passed = mutate_lines.run(tmp_path, base, item="X1", tests=[A_TEST, WORKER_TEST], budget=600, unreached_tests=[A_TEST])
    why = "no test reaches the line in the test process, and the 1 file(s) named for such lines pass"
    assert {(m.line, m.outcome, m.why) for m in passed.mutants} == {(2, "killed", ""), (6, "survived", why)}
    assert mutate_lines.main(["--base", base, "--item", "X1", "--unreached-tests", WORKER_TEST], tmp_path) == 0
    assert "2 killed, 0 survived" in (tmp_path / ".gate" / "review" / "X1-mutants.md").read_text(encoding="utf-8")
