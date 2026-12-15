"""Item M-R9 (decisions 330 and 333): mutation on an item's changed core lines, one mutant a line; item M-R12 (decision
371): on several workers, each mutant with the verdict it gets one at a time.

The tool is run on a small git repository made in the test's folder: a module under ``jjcad/core`` and a headless test,
then a commit that changes two lines of the module, one that the test reaches and one that no test reaches.
"""

from __future__ import annotations

import subprocess
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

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


def test_a_changed_solver_line_gets_its_mutant_as_a_core_line_does(tmp_path):
    """Decision 399: the step reaches ``jjcad/solver`` as it reaches ``jjcad/core`` (E22's 132 changed solver lines got
    no mutant, S191 n7); one scope named alone takes that scope's lines only."""
    solver, its_test = "jjcad/solver/scale.py", "tests/unit/test_solver_scale.py"
    text = "from jjcad.solver.scale import scale\n\n\ndef test_solver_scale():\n    assert scale(2, 3) == 6\n"
    base = repo_with_a_change(tmp_path, {MODULE: AFTER, "jjcad/solver/__init__.py": "", solver: AFTER, its_test: text})
    assert mutate_lines.changed_lines(tmp_path, base) == {MODULE: [2, 3, 4, 5, 6], solver: [1, 2, 3, 4, 5, 6]}
    result = mutate_lines.run(tmp_path, base, item="X5", tests=[A_TEST, its_test], budget=600)
    assert {(m.file, m.line, m.outcome) for m in result.mutants} == {
        (MODULE, 2, "killed"), (MODULE, 6, "survived"), (solver, 2, "killed"), (solver, 6, "survived")
    }, result.mutants
    assert "of 2 file(s) under jjcad/core and jjcad/solver since" in result.summary
    alone = mutate_lines.run(tmp_path, base, item="X6", tests=[A_TEST, its_test], budget=600, scope="jjcad/solver")
    assert {(m.file, m.line, m.outcome) for m in alone.mutants} == {(solver, 2, "killed"), (solver, 6, "survived")}
    assert "of 1 file(s) under jjcad/solver since" in alone.summary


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


def test_a_mutant_that_joins_a_statements_lines_is_made_and_shown(tmp_path):
    """Session PP42 (M33): mutmut's mutant of a dict written over several lines puts the whole dict on one line, so the
    mutated file is shorter than the original and its line at the dict's last line is past its end; the step crashed
    there (IndexError) on E14's ``judgement.py``. The mutant is made, its text shown from where the files part."""
    path = tmp_path / "joined.py"
    path.write_text('def f(a):\n    out = {\n        "a": a,\n        "b": 2,\n    }\n    return out\n', encoding="utf-8")
    mutants = mutate_lines.one_mutant_a_line(path, "joined.py", [5])
    assert len(mutants) == 1 and mutants[0].line == 5, mutants
    (mutant,) = mutants
    assert len(mutant.source.split("\n")) < 7 and mutant.after and mutant.after != mutant.before, (mutant.before, mutant.after, mutant.source)


def test_a_mutant_that_does_not_compile_is_not_run_and_named_never_a_survivor(tmp_path, monkeypatch, capsys):
    """S342, item M-R35: mutmut makes a dict's ``**a`` into ``*a``, text Python cannot compile; on a line the mapping gives
    no test it was scored a survivor. It is scored not run, never run, and named in the output and the report."""
    merged = BEFORE + "\n\ndef merged(a):\n    return {\n        'a': a,\n        **a,\n    }\n"  # line 8: **a,
    base = repo_with_a_change(tmp_path, {MODULE: merged})
    monkeypatch.setattr(nightly, "mutation_tests", lambda repo, files: [A_TEST])  # the fixture repo has no import map
    assert mutate_lines.main(["--base", base, "--item", "X10", "--workers", "1"], repo=tmp_path) == 0
    out = capsys.readouterr().out
    report = (tmp_path / ".gate" / "review" / "X10-mutants.md").read_text(encoding="utf-8")
    assert f"| not run | `{MODULE}:8` | `**a,` | `*a,` |" in report and f"`{MODULE}:8` | `**a,` | `*a,` | 0 |" in report, report
    assert "not judged: the mutant does not compile" in report and f"survived | `{MODULE}:8`" not in report, report
    assert f"  not run: {MODULE}:8: **a,  ->  *a, (not judged: the mutant does not compile" in out, out
    # Mr. Hamilton's FLAG: the routine runs again on the mutants not run until none is left (decision 363), which a mutant
    # that does not compile, made again at every run, would never let end: it is counted apart, none left to run again
    assert "1 not run (0 left to run again, 1 that do not compile, never run)" in out, out


def test_an_item_that_changes_no_core_line_runs_nothing(tmp_path):
    base = repo_with_a_change(tmp_path, {"docs/notes.md": "a note\n", "jjcad/plugins/tool.py": "x = 1\n"})
    calls = []
    result = mutate_lines.run(tmp_path, base, item="X2", tests=[A_TEST], runner=lambda *a: calls.append(a) or 0)
    assert result.summary == f"mutation: no line under jjcad/core and jjcad/solver added or changed since {base}, so nothing ran"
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


TABLE_TEST = "tests/unit/test_table.py"
TABLE_AFTER = BEFORE + (
    "\n\ndef quiet(x):\n    return x + 100\n\n\ndef add(a, b):\n    return a + b\n\n\ndef loud(x):\n    return x - 1\n\n\n"
    "def twice(x):\n    return x * 2\n\n\ndef faint(x):\n    return x + 7\n\n\ndef low(x):\n    return x - 1\n"
)
TABLE_TEST_TEXT = (
    "from jjcad.core.scale import add, faint, loud, low, quiet, scale, twice\n\n\n"
    "def test_quiet():\n    assert quiet(1) is not None\n\n\n"
    "def test_add():\n    assert add(2, 3) == 5\n\n\n"
    "def test_loud():\n    assert loud(5) is not None\n\n\n"
    "def test_twice():\n    assert twice(4) == 8\n\n\n"
    "def test_faint():\n    assert faint(1) is not None\n\n\n"
    "def test_low():\n    assert low(5) == 4\n\n\n"
    "def test_scale():\n    assert scale(2, 3) == 6\n"
)


def test_several_workers_give_the_verdict_table_one_worker_gives(tmp_path):
    """Item M-R12 (decision 371): the mutants of a made tree judged by one worker and by three, each in a copy of its
    own, give one table, mutant for mutant (with the copies shared a worker's tests import the mutant another wrote)."""
    base = repo_with_a_change(tmp_path, {MODULE: TABLE_AFTER, TABLE_TEST: TABLE_TEST_TEXT})
    alone = mutate_lines.run(tmp_path, base, item="X11", tests=[TABLE_TEST], budget=600, workers=1)
    several = mutate_lines.run(tmp_path, base, item="X12", tests=[TABLE_TEST], budget=600, workers=3)
    table = [(m.file, m.line, m.before, m.after, m.outcome, m.why, m.tests) for m in alone.mutants]
    assert [(m.file, m.line, m.before, m.after, m.outcome, m.why, m.tests) for m in several.mutants] == table
    assert [m.outcome for m in alone.mutants] == ["survived", "killed", "survived", "killed", "survived", "killed"]
    assert "; 1 worker(s), 0 verdict(s) changed" in alone.summary and "; 3 worker(s), 0 verdict(s) changed" in several.summary
    assert (tmp_path / MODULE).read_text(encoding="utf-8") == TABLE_AFTER  # the checkout is never touched
    assert [p.name for p in (tmp_path / ".gate" / "nightly" / "mutation").glob("item-X12*")] == ["item-X12"]  # the workers' copies go


BOTH_TEST = "tests/unit/test_both.py"
BOTH_TEXT = (
    "from jjcad.core.scale import scale, unused\n\n\n"
    "def test_both():\n    assert scale(2, 3) == 6 and unused(3) == 2\n\n\ndef test_again():\n    assert scale(2, 3) == 6 and unused(3) == 2\n"
)


@pytest.mark.parametrize(
    ("beside", "alone", "outcome", "runs_alone"),
    [
        (1, {"one": 0, "all": 0}, "survived", ["one", "all", "one", "all"]),
        (1, {"one": 1, "clean": 0}, "killed", ["one", "clean", "one"]),
        (1, {"one": 1, "clean": 1, "all": 0}, "survived", ["one", "clean", "all", "one", "all"]),
        ("file", {"all": 0}, "survived", ["all", "all"]),
        ("time", {"all": 0}, "survived", ["all", "all"]),
        (3, {"all": 1}, "killed", ["all", "all"]),
    ],
    ids=[
        "a kill that does not stand alone",
        "a kill that stands alone",
        "a kill by a test that fails alone with no mutant either",
        "a file that could not be collected under the load",
        "past its time under the load",
        "an error under the load",
    ],
)
def test_what_the_workers_load_does_to_a_mutant_is_judged_again_alone(tmp_path, beside, alone, outcome, runs_alone):
    """Item M-R12: two mutants run at once, and what a timing test does beside another run (it fails, its file cannot be
    collected, the run passes its time, pytest itself fails) is not the mutant's doing: the verdict that counts is the one
    given with nothing else running. A kill is first asked of the test that failed, alone, and that test once of the copy
    with no mutant; where either says it is not the mutant's doing, of every test of the mutant."""
    base = repo_with_a_change(tmp_path, {MODULE: AFTER, BOTH_TEST: BOTH_TEXT})
    lock, together, runs = threading.Lock(), threading.Barrier(2), []
    every = [f"{BOTH_TEST}::test_again", f"{BOTH_TEST}::test_both"]

    def runner(args, cwd, env, timeout):
        if "line_hits" in args:
            return mutate_lines.run_pytest(args, cwd, env, timeout)
        tests = sorted((cwd / mutate_lines.LISTING).read_text(encoding="utf-8").split())
        mutated = (cwd / MODULE).read_text(encoding="utf-8") != AFTER
        with lock:
            runs.append("all" if tests == every else "one" if mutated else "clean")
            loaded = len(runs) <= 2
        if loaded:
            together.wait(60)
        code = beside if loaded else alone[runs[-1]]
        if code == "time":
            raise subprocess.TimeoutExpired("pytest", timeout)
        if code in (1, "file"):
            row = f"FAILED {BOTH_TEST}::test_both - assert 12 < 10" if code == 1 else f"ERROR {BOTH_TEST} - ImportError"
            (cwd / mutate_lines.OUTPUT).write_text(row + "\n", encoding="utf-8")
        return 1 if code == "file" else code

    result = mutate_lines.run(tmp_path, base, item="X13", tests=[BOTH_TEST], budget=600, workers=2, runner=runner)
    assert [m.outcome for m in result.mutants] == [outcome, outcome], result.mutants
    assert runs == ["all", "all", *runs_alone]
    changed = {1: "killed", "file": "killed", "time": "timed out", 3: "error"}[beside] != outcome
    assert f"2 worker(s), {2 if changed else 0} verdict(s) changed when judged again alone" in result.summary
    report = (tmp_path / ".gate" / "review" / "X13-mutants.md").read_text(encoding="utf-8")
    assert ("Judged differently with nothing else running" in report) == changed and (f"- `{MODULE}:2`: {outcome} alone; beside other workers: " in report) == changed


def test_a_spent_budget_holds_back_the_mutants_not_started_and_never_the_judging_alone(tmp_path, monkeypatch):
    """The budget is spent once two workers have started two of three mutants: both kills of the load are still judged
    alone (they do not stand), and the third mutant is not run, with the budget's sentence."""
    third = AFTER + "\n\ndef third(x):\n    return x + 5\n"
    text = "from jjcad.core.scale import scale, third, unused\n\n\ndef test_all():\n    assert scale(2, 3) == 6 and unused(3) == 2 and third(1) == 6\n"
    base = repo_with_a_change(tmp_path, {MODULE: third, BOTH_TEST: text})
    now, together, lock, runs = [0.0], threading.Barrier(2, action=lambda: now.__setitem__(0, 601.0)), threading.Lock(), []
    monkeypatch.setattr(mutate_lines, "time", SimpleNamespace(perf_counter=lambda: now[0]))

    def runner(args, cwd, env, timeout):
        if "line_hits" in args:
            return mutate_lines.run_pytest(args, cwd, env, timeout)
        with lock:
            runs.append(cwd.name)
            loaded = len(runs) <= 2
        if loaded:
            together.wait(60)
            (cwd / mutate_lines.OUTPUT).write_text(f"FAILED {BOTH_TEST}::test_all - assert 12 < 10\n", encoding="utf-8")
        return 1 if loaded else 0

    result = mutate_lines.run(tmp_path, base, item="X18", tests=[BOTH_TEST], budget=600, workers=2, runner=runner)
    passes = "1 test(s) or file(s) reach the line and pass"
    assert [(m.line, m.outcome, m.why) for m in result.mutants] == [(2, "survived", passes), (6, "survived", passes), (10, "not run", "the 600 s budget was spent")]
    assert len(runs) == 6 and "0 killed, 2 survived, 0 timed out, 0 error(s), 1 not run" in result.summary


def test_a_run_of_a_mutant_has_600_s_beside_workers_and_alone_and_the_longest_alone_is_named(tmp_path, monkeypatch):
    """Decision 385: the honest runs reached 240 s alone and 297 s beside seven workers, so 600 s is the limit of both. The
    step names the longest run it made alone: the clock is the test's own, 700 s beside the other worker, 90 s and 450 s
    alone."""
    base = repo_with_a_change(tmp_path, {MODULE: AFTER, BOTH_TEST: BOTH_TEXT})
    now, together, lock, limits = [0.0], threading.Barrier(2, action=lambda: now.__setitem__(0, 700.0)), threading.Lock(), []
    monkeypatch.setattr(mutate_lines, "time", SimpleNamespace(perf_counter=lambda: now[0]))

    def runner(args, cwd, env, timeout):
        if "line_hits" in args:
            return mutate_lines.run_pytest(args, cwd, env, timeout)
        with lock:
            limits.append(timeout)
            loaded = len(limits) <= 2
        if loaded:
            together.wait(60)
            raise subprocess.TimeoutExpired("pytest", timeout)
        now[0] += 90.0 if len(limits) == 3 else 450.0
        return 0

    result = mutate_lines.run(tmp_path, base, item="X20", tests=[BOTH_TEST], budget=1200, workers=2, runner=runner)
    assert limits == [600.0, 600.0, 600.0, 600.0]  # two beside each other, two alone
    assert [m.loaded for m in result.mutants] == ["timed out, past 600 s"] * 2
    assert "the longest run alone 450 s of its 600 s; " in result.summary


def test_a_mutant_no_test_reaches_keeps_the_named_files_words_when_it_survives_alone(tmp_path):
    base = repo_with_a_change(tmp_path, {MODULE: AFTER + "\n\ndef third(x):\n    return x + 5\n"})
    lock, together, runs = threading.Lock(), threading.Barrier(3), []

    def runner(args, cwd, env, timeout):
        if "line_hits" in args:
            return mutate_lines.run_pytest(args, cwd, env, timeout)
        with lock:
            runs.append(cwd.name)
            loaded = len(runs) <= 3
        if loaded:
            together.wait(60)
            raise subprocess.TimeoutExpired("pytest", timeout)
        return 0

    result = mutate_lines.run(tmp_path, base, item="X19", tests=[A_TEST], budget=600, workers=3, runner=runner, unreached_tests=[A_TEST])
    why = "no test reaches the line in the test process, and the 1 file(s) named for such lines pass"
    assert [(m.line, m.outcome, m.why) for m in result.mutants] == [(2, "survived", "1 test(s) or file(s) reach the line and pass"), (6, "survived", why), (10, "survived", why)]


def test_a_file_a_mutants_run_leaves_in_the_copy_is_gone_before_the_next_mutant(tmp_path):
    """Item M-R12: a fuzz test keeps the input that showed a fault under ``tests/data/fuzz`` (items E20 and E23), where
    it would judge every later mutant run in that copy: which mutants those are would depend on the workers. So is
    what the mapping run left."""
    keeps = "tests/unit/test_keeps.py"
    text = (
        "from pathlib import Path\n\nfrom jjcad.core.scale import scale\n\nKEPT = Path(__file__).parent / 'kept.txt'\nLEFT = Path(__file__).parent / 'left.txt'\n\n\n"
        "def test_nothing_is_left():\n    assert not LEFT.exists()\n    LEFT.write_text('by this very run')\n\n\n"
        "def test_a_fault_is_kept():\n    if scale(2, 3) != 6:\n        KEPT.write_text('2 3')\n        raise AssertionError\n\n\n"
        "def test_nothing_kept_faults():\n    assert not KEPT.exists()\n"
    )
    base = repo_with_a_change(tmp_path, {MODULE: "def scale(x, k):\n    return k * x\n\n\nNAME = 'scale'\n", keeps: text})
    result = mutate_lines.run(tmp_path, base, item="X14", tests=[keeps], budget=600, workers=1)
    assert [(m.line, m.outcome) for m in result.mutants] == [(2, "killed"), (5, "survived")], result.mutants  # no test reads NAME


def test_a_worker_that_cannot_run_a_mutant_ends_the_step_and_no_verdicts_are_written(tmp_path):
    base = repo_with_a_change(tmp_path, {MODULE: AFTER, BOTH_TEST: BOTH_TEXT})

    def runner(args, cwd, env, timeout):
        if "line_hits" in args:
            return mutate_lines.run_pytest(args, cwd, env, timeout)
        raise OSError("no process could be started")

    with pytest.raises(OSError, match="no process could be started"):
        mutate_lines.run(tmp_path, base, item="X15", tests=[BOTH_TEST], budget=600, workers=2, runner=runner)
    assert not (tmp_path / ".gate" / "review").exists()


def test_the_workers_a_run_starts_with_are_never_all_of_the_machines_cores(capsys):
    assert [mutate_lines.default_workers(threads) for threads in (1, 2, 4, 8, 16, 24, 64)] == [1, 1, 1, 3, 7, mutate_lines.WORKERS, mutate_lines.WORKERS]
    assert all(mutate_lines.default_workers(threads) < threads // 2 for threads in range(4, 64, 2))  # a core has two threads
    with pytest.raises(SystemExit):
        mutate_lines.main(["--base", "HEAD", "--workers", "0"])
    assert "--workers is 1 or more" in capsys.readouterr().err


def test_the_report_says_what_the_runs_spent_starting_and_in_tests_and_how_many_tests_ran_on_a_mutant(tmp_path):
    """Decision 380: for each mutant's run and for the step, the seconds in tests against the rest (starting pytest and
    importing), and the tests that ran on a mutant until one failed, the least, the middle and the most."""
    slow = "tests/unit/test_slow.py"
    text = "import time\n\nfrom jjcad.core.scale import scale\n\n\ndef test_first():\n    time.sleep(0.6)\n\n\ndef test_second():\n    assert scale(2, 3) is not None\n"
    base = repo_with_a_change(tmp_path, {MODULE: "def scale(x, k):\n    return k * x\n\n\nNAME = 'scale'\n", slow: text})
    result = mutate_lines.run(tmp_path, base, item="X16", tests=[A_TEST, slow], budget=600, workers=1)
    product, name = result.mutants
    assert [(m.line, m.outcome, m.tests, m.ran) for m in (product, name)] == [(2, "killed", 2, 1), (5, "survived", 2, 3)], result.mutants
    assert product.in_tests is not None and product.in_tests < 0.5 and name.in_tests is not None and 0.6 <= name.in_tests < name.seconds
    starting, in_tests = product.seconds + name.seconds - product.in_tests - name.in_tests, product.in_tests + name.in_tests
    words = f"the mutants' 2 run(s), 0 of them judging again alone, spent {starting:.0f} s starting pytest and importing and {in_tests:.0f} s in tests (0 not told apart)"
    assert f"{words}; tests that ran on a mutant until one failed: 1 the least, 1 the middle, 3 the most; " in result.summary
    report = (tmp_path / ".gate" / "review" / "X16-mutants.md").read_text(encoding="utf-8")
    assert f"| 2 | {name.seconds} | {name.in_tests} | 3 | 2 test(s) or file(s) reach the line and pass |" in report


def test_a_kill_is_asked_again_of_the_test_that_failed_and_not_of_a_line_of_its_log(tmp_path):
    """A failed test's captured log has rows that start with ERROR too (``ERROR    jjcad.core.plugins:plugins.py:274 ...``
    in E12's run): read as a test's name, the kill was asked of a test that is not there and fell back on every test of
    the mutant, 136 s in place of 2."""
    noisy = "tests/unit/test_noisy.py"
    text = (
        "import logging\n\nfrom jjcad.core.scale import scale, unused\n\n\n"
        "def test_noisy():\n    logging.getLogger('jjcad').error('could not load it')\n    assert scale(2, 3) == 6 and unused(3) == 2\n\n\n"
        "def test_quiet():\n    assert scale(2, 3) and unused(3)\n"
    )
    base = repo_with_a_change(tmp_path, {MODULE: AFTER, noisy: text})
    runs = []

    def runner(args, cwd, env, timeout):
        if "line_hits" not in args:
            runs.append((cwd / mutate_lines.LISTING).read_text(encoding="utf-8").split())
        return mutate_lines.run_pytest(args, cwd, env, timeout)

    result = mutate_lines.run(tmp_path, base, item="X17", tests=[noisy], budget=600, workers=2, runner=runner)
    assert [m.outcome for m in result.mutants] == ["killed", "killed"], result.mutants
    assert [len(tests) for tests in runs] == [2, 2, 1, 1, 1] and runs[2:] == [[f"{noisy}::test_noisy"]] * 3  # the third: the copy with no mutant
    seconds = [whole for m in result.mutants for whole, _in_tests in m.runs]  # every run is counted, those made alone too (decision 380)
    assert len(seconds) == 5 and "the mutants' 5 run(s), 3 of them judging again alone, spent " in result.summary


def test_the_step_runs_on_the_files_named_alone_so_a_long_item_is_judged_in_parts(tmp_path):
    """Decision 363 runs every mutant, the step again "on the mutants not run"; a run starts at the first file each
    time, so the budget that ends it never reaches the last ones (E14c: 68 of 149 not run, twice). ``--files`` names
    the changed files a run takes; a file that changed nothing is refused by name."""
    solver, its_test = "jjcad/solver/scale.py", "tests/unit/test_solver_scale.py"
    text = "from jjcad.solver.scale import scale\n\n\ndef test_solver_scale():\n    assert scale(2, 3) == 6\n"
    base = repo_with_a_change(tmp_path, {MODULE: AFTER, "jjcad/solver/__init__.py": "", solver: AFTER, its_test: text})
    part = mutate_lines.run(tmp_path, base, item="X7", tests=[A_TEST, its_test], budget=600, only=[solver])
    assert {(m.file, m.line, m.outcome) for m in part.mutants} == {(solver, 2, "killed"), (solver, 6, "survived")}, part.mutants
    assert f"of 1 file(s) under jjcad/core and jjcad/solver (only {solver} as asked) since" in part.summary
    with pytest.raises(mutate_lines.MutateError, match="jjcad/core/other.py"):
        mutate_lines.run(tmp_path, base, item="X8", tests=[A_TEST], budget=600, only=["jjcad/core/other.py"])
    assert mutate_lines.main(["--base", base, "--item", "X9", "--files", solver.replace("/", "\\")], tmp_path) == 0
    assert f"`{MODULE}" not in (tmp_path / ".gate" / "review" / "X9-mutants.md").read_text(encoding="utf-8")
