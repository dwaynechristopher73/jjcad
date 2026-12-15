"""``tools/nightly.py`` (chunk 6 item B10), headless: a night's steps through an injected pytest runner, desktop
lock and mutmut, its entry in the git-ignored ``.gate/nightly/nights.jsonl``, and ``tools/items.py`` folding it into
the progress log and the decision queue at its next event; the seeds of each night, the window rule, the 24 hours of
core modules, a step that cannot run or overruns, a failure queued once, a night that waits for a gate run's lock, and
the mutation step (decision 154): the throwaway copy, mutmut's command, its counts, its budget, a baseline that fails,
and one real mutmut 2.5.1 run on a small package that leaves the checkout untouched."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import items  # noqa: E402
import nightly  # noqa: E402

DAY = date(2026, 11, 1)
NIGHT = "20261101-023000"
PASSING = "..\n1 passed in 12.30s\n"
FAILING = """F
E   AssertionError: undo did not restore the exact params the edit replaced
state = SketchEditorMachine()
state.draw_line(a=(0.0, 0.0), b=(5.0, 0.0))
state.undo()
FAILED tests/unit/sketch/test_sketch_properties.py::test_the_sketch_editor_keeps_its_invariants_through_random_edits - AssertionError
1 failed in 3.10s
"""


class Runner:
    """Answers each pytest call with the output given for its first path (or raises it), and keeps the calls."""

    def __init__(self, outputs: dict | None = None):
        self.outputs = outputs or {}
        self.calls: list[tuple[list[str], dict]] = []

    def __call__(self, args, env, repo):
        self.calls.append((args, env))
        answer = self.outputs.get(args[0], (0, PASSING))
        if isinstance(answer, BaseException):
            raise answer
        return answer


class Lock:
    """A desktop lock that records who took it, or raises ``fails`` when taken."""

    taken: list[str] = []
    fails: BaseException | None = None

    def __init__(self, purpose: str):
        self.purpose = purpose

    def __enter__(self):
        if Lock.fails is not None:
            raise Lock.fails
        Lock.taken.append(self.purpose)
        return self

    def __exit__(self, *exc):
        return False


MUTMUT_RUN = "- Mutation testing starting -\n\n1. Running tests without mutations\nDone\n\n2. Checking mutants\n"
MUTMUT_RESULTS = "To apply a mutant on disk:\n    mutmut apply <id>\n\n\nSurvived 🙁 (2)\n\n---- jjcad/core/sketch/solve.py (2) ----\n\n1-2\n\n\nTimeout ⏰ (1)\n\n---- jjcad/core/sketch/solve.py (1) ----\n\n5\n"
MUTMUT_JUNIT = '<?xml version="1.0" ?>\n<testsuites disabled="0" errors="0" failures="2" tests="7" time="0.0">\n</testsuites>\n'
MODULE = "jjcad/core/sketch/solve.py"
A_TEST = "tests/unit/sketch/test_solve.py"


class Mutmut:
    """Answers ``mutmut run``, ``results`` and ``junitxml`` with the texts given (or raises ``run``), and keeps the calls."""

    def __init__(self, run=(2, MUTMUT_RUN), results=MUTMUT_RESULTS, junit=MUTMUT_JUNIT):
        self.run, self.results, self.junit = run, results, junit
        self.calls: list[tuple[list[str], Path, float]] = []

    def __call__(self, args, cwd, timeout):
        self.calls.append((args, Path(cwd), timeout))
        if args[0] == "run":
            if isinstance(self.run, BaseException):
                raise self.run
            return self.run
        return (0, self.results) if args[0] == "results" else (0, self.junit)


def mini_repo(repo: Path) -> None:
    """A package, a headless test, a window test and a pyproject.toml: what the mutation step copies."""
    for path, text in {
        "jjcad/__init__.py": "",
        "jjcad/core/__init__.py": "",
        MODULE: "def clamp(x, lo, hi):\n    if x < lo:\n        return lo\n    if x > hi:\n        return hi\n    return x\n",
        "tests/__init__.py": "",
        "tests/unit/__init__.py": "",
        "tests/unit/sketch/__init__.py": "",
        A_TEST: "from jjcad.core.sketch.solve import clamp\n\n\ndef test_clamp():\n    assert clamp(5, 0, 3) == 3\n    assert clamp(-1, 0, 3) == 0\n    assert clamp(1, 0, 3) == 1\n",
        "tests/ui/test_window.py": "def test_window():\n    pass\n",
        "pyproject.toml": '[tool.pytest.ini_options]\ntestpaths = ["tests"]\naddopts = "--basetemp=.pytest_tmp"\n',
    }.items():
        if not (repo / path).exists():
            (repo / path).parent.mkdir(parents=True, exist_ok=True)
            (repo / path).write_text(text, encoding="utf-8")
    (repo / "jjcad" / "core" / "sketch" / "__init__.py").write_text("", encoding="utf-8")


def a_night(repo: Path, runner: Runner, only=nightly.STEPS, night=NIGHT, day=DAY, fails=None, mutmut: Mutmut | None = None) -> list:
    Lock.taken, Lock.fails = [], fails
    mini_repo(repo)
    return nightly.run_night(
        repo,
        night,
        day,
        200,
        only,
        runner=runner,
        lock=Lock,
        modules=[MODULE],
        system="Windows",
        mutmut_version="2.5.1",
        mutmut=mutmut or Mutmut(),
        mutation_tests=[A_TEST],
    )


def queue_rows(repo: Path) -> list[str]:
    return [x for x in (repo / items.QUEUE).read_text(encoding="utf-8").splitlines() if x.startswith("| Q")]


def nightly_lines(repo: Path) -> list[str]:
    return [x for x in (repo / items.LOG).read_text(encoding="utf-8").splitlines() if " nightly " in x]


def test_a_quiet_night_reaches_the_log_once_and_asks_nothing(tmp_path):
    runner = Runner()
    steps = a_night(tmp_path, runner)
    assert [(s.name, s.status) for s in steps] == [("property", "passed"), ("random", "passed"), ("mutation", "passed"), ("fuzz", "not run")]
    (property_args, property_env), (random_args, random_env) = runner.calls
    assert tuple(property_args[:2]) == nightly.PROPERTY_TESTS and property_env == {"JJCAD_PROPERTY_PROFILE": "deep"}
    assert nightly.PROPERTY_TESTS == (nightly.PROPERTY_TEST, "tests/unit/sketch/test_create_properties.py") and all((nightly.REPO / t).is_file() for t in nightly.PROPERTY_TESTS)
    block = nightly.night_seeds(DAY, 200)
    assert random_args[0] == nightly.RANDOM_TEST and random_env == {"JJCAD_RANDOM_ORDER_SEEDS": "200", "JJCAD_RANDOM_ORDER_FIRST": str(block.start)}
    assert all(any("/.gate/nightly/tmp" in a for a in args if a.startswith("--basetemp=")) for args, _env in runner.calls)
    assert steps[2].summary.startswith(f"mutation: 7 mutant(s) of {MODULE} against 1 headless test file(s): 4 killed, 2 survived (ids 1-2), 1 timed out, 0 suspicious, 0 skipped; mutmut's output: .gate/nightly/{NIGHT}-mutation.txt")
    assert "no tests/**/test_*_fuzz.py yet" in steps[3].summary
    assert (tmp_path / ".gate" / "nightly" / f"{NIGHT}-property.txt").read_text(encoding="utf-8") == PASSING
    nightly.record_night(tmp_path, DAY, steps, NIGHT)
    assert not (tmp_path / items.LOG).exists()  # the night itself writes no tracked file
    assert items.cmd_sync(tmp_path) == ["0 gate run(s) appended to docs/progress/log.md, and 1 night(s)"]
    (line,) = nightly_lines(tmp_path)
    assert f"nightly 2026-11-01 (night {NIGHT}): property, the deep profile: 1 passed in 12.30s (passed" in line and line.endswith("; 0 defect(s)")
    assert not (tmp_path / items.QUEUE).exists()
    assert items.cmd_sync(tmp_path) == ["0 gate run(s) appended to docs/progress/log.md"]  # folded once


def test_a_failure_is_queued_once_with_its_failing_example_and_named_again_while_open(tmp_path):
    failing = Runner({nightly.PROPERTY_TEST: (1, FAILING)})
    steps = a_night(tmp_path, failing, only=("property",))
    assert steps[0].status == "failed" and steps[0].summary.endswith("1 failed in 3.10s")
    nightly.record_night(tmp_path, DAY, steps, NIGHT)
    nightly.record_night(tmp_path, date(2026, 11, 2), a_night(tmp_path, failing, only=("property",), night="20261102-023000"), "20261102-023000")
    nightly.record_night(tmp_path, date(2026, 11, 3), a_night(tmp_path, Runner(), only=("property",), night="20261103-023000"), "20261103-023000")
    items.cmd_sync(tmp_path)
    (row,) = queue_rows(tmp_path)
    assert row.startswith("| Q1 |") and "| nightly |" in row
    assert "undo did not restore the exact params the edit replaced" in row and "state.draw_line(a=(0.0, 0.0), b=(5.0, 0.0))" in row
    assert "(1) The next build session reproduces it from the failing example and fixes it, a failing test first (recommended)" in row
    first, second, third = nightly_lines(tmp_path)
    assert first.endswith("1 defect(s) (Q1 in the queue)") and second.endswith("1 defect(s) (Q1 again in the queue)") and third.endswith("0 defect(s)")


def test_a_window_step_takes_the_desktop_lock_a_headless_one_does_not_and_a_held_desktop_loses_no_result(tmp_path):
    for path in ("tests/ui/test_dxf_fuzz.py", "tests/unit/test_svg_fuzz.py"):
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text("", encoding="utf-8")
    runner = Runner()
    steps = a_night(tmp_path, runner, only=("property", "fuzz"))
    assert [s.status for s in steps] == ["passed", "passed"] and Lock.taken == ["the nightly fuzz step"]
    assert runner.calls[1][0][:2] == ["tests/ui/test_dxf_fuzz.py", "tests/unit/test_svg_fuzz.py"] and runner.calls[1][1] == {"JJCAD_FUZZ_PROFILE": "deep"}
    held = a_night(tmp_path, Runner(), only=("property", "fuzz"), fails=nightly.DesktopLockTimeout("The desktop is held by pid 7 (handson_check)"))
    assert [s.status for s in held] == ["passed", "not run"] and "The desktop is held by pid 7" in held[1].summary
    assert "1 passed in 12.30s" in nightly.record_night(tmp_path, DAY, held, NIGHT)["line"]


def test_a_step_that_overruns_or_raises_is_a_failed_step_and_the_night_goes_on(tmp_path):
    runner = Runner({nightly.PROPERTY_TEST: subprocess.TimeoutExpired("pytest", nightly.STEP_TIMEOUT_S), nightly.RANDOM_TEST: OSError("the disk is full")})
    steps = a_night(tmp_path, runner, only=("property", "random", "fuzz"))
    assert [s.status for s in steps] == ["failed", "failed", "not run"]
    assert f"past its {nightly.STEP_TIMEOUT_S} s limit" in steps[0].summary and steps[1].detail == ["OSError: the disk is full"]


def test_the_mutation_step_runs_mutmut_in_a_throwaway_copy_with_the_reaching_headless_tests_and_reads_its_counts(tmp_path):
    mutmut = Mutmut()
    (step,) = a_night(tmp_path, Runner(), only=("mutation",), mutmut=mutmut)
    copy = tmp_path / ".gate" / "nightly" / "mutation" / NIGHT
    assert (copy / MODULE).read_text(encoding="utf-8") == (tmp_path / MODULE).read_text(encoding="utf-8")
    assert (copy / A_TEST).is_file() and (copy / "pyproject.toml").is_file() and not (copy / "tests" / "ui").exists()
    (run_args, run_cwd, run_timeout), (results_args, _c, _t), (junit_args, _c2, _t2) = mutmut.calls
    assert run_cwd == copy and run_timeout == nightly.STEP_TIMEOUT_S and results_args == ["results"] and junit_args == ["junitxml"]
    assert run_args[:5] == ["run", "--paths-to-mutate", MODULE, "--tests-dir", "tests"]
    runner = run_args[run_args.index("--runner") + 1]
    assert runner.startswith(f'"{sys.executable}" -m pytest -x -q -p no:cacheprovider ') and runner.endswith(A_TEST)
    assert "--simple-output" in run_args and "--no-progress" in run_args
    assert step.status == "passed" and "4 killed, 2 survived (ids 1-2), 1 timed out" in step.summary
    kept = (tmp_path / ".gate" / "nightly" / f"{NIGHT}-mutation.txt").read_text(encoding="utf-8")
    assert "$ mutmut run --paths-to-mutate" in kept and "Survived 🙁 (2)" in kept and 'tests="7"' in kept
    # mutmut 3 on Windows still names why nothing ran, and no module means no step
    assert "mutmut 3.8.1 asks for WSL on Windows" in nightly.mutation_step([MODULE], "Windows", "3.8.1").summary
    assert nightly.mutation_step([MODULE], "Windows", "2.5.1", tmp_path, NIGHT, mutmut, tests=[]).summary.startswith("mutation: no headless test reaches")


def test_the_mutation_copy_carries_the_memory_ceiling_its_tests_conftest_registers(tmp_path):
    """Decision 442: ``tests/conftest.py`` registers ``tools.memory_ceiling`` for every pytest run, so a copy holding
    the tests and not the ceiling's module stopped the mapping run at its configure ("No module named 'tools'", session
    PP38's first mutation step on E14). The copy carries the module, so its runs keep the ceiling."""
    (tmp_path / "jjcad").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "pyproject.toml").write_text("", encoding="utf-8")
    copy = nightly.mutation_copy(tmp_path, NIGHT)
    carried = copy / "tools" / "memory_ceiling.py"
    assert carried.is_file() and carried.read_bytes() == (ROOT / "tools" / "memory_ceiling.py").read_bytes()


def test_a_mutation_run_past_its_budget_counts_what_finished_and_a_failing_baseline_is_a_failed_step(tmp_path):
    late = Mutmut(run=subprocess.TimeoutExpired("mutmut", 7200, output=b"1. Running tests without mutations\nDone\n\n2. Checking mutants\n"))
    (step,) = a_night(tmp_path, Runner(), only=("mutation",), mutmut=late)
    assert step.status == "passed" and "stopped at the 7200 s budget, the mutants tried so far counted" in step.summary and "2 survived" in step.summary
    broken = Mutmut(run=(1, "1. Running tests without mutations\nFAILED tests/unit/sketch/test_solve.py::test_clamp - assert 3 == 4\nTests don't run cleanly without mutations. Test command was: pytest\n"), results="", junit='<testsuites tests="0">')
    (step,) = a_night(tmp_path, Runner(), only=("mutation",), mutmut=broken)
    assert step.status == "failed" and step.summary.startswith(f"mutation: mutmut ran no mutant on {MODULE} (exit 1): ")
    assert step.detail == ["FAILED tests/unit/sketch/test_solve.py::test_clamp - assert 3 == 4"]
    assert nightly.record_night(tmp_path, DAY, [step], NIGHT)["defects"][0]["step"] == "mutation"


def test_mutmut_2_5_1_runs_here_on_the_throwaway_copy_and_leaves_the_checkout_untouched(tmp_path):
    mini_repo(tmp_path)
    before = hashlib.sha256((tmp_path / MODULE).read_bytes()).hexdigest()
    step = nightly.mutation_step([MODULE], "Windows", "2.5.1", tmp_path, NIGHT, tests=[A_TEST], budget=600)
    assert step.status == "passed", step.summary
    assert f"mutant(s) of {MODULE} against 1 headless test file(s)" in step.summary and " survived (ids " in step.summary  # `x <= lo` survives clamp's tests
    assert hashlib.sha256((tmp_path / MODULE).read_bytes()).hexdigest() == before
    assert (tmp_path / ".gate" / "nightly" / "mutation" / NIGHT / ".mutmut-cache").is_file()


def test_the_mutation_tests_are_the_headless_files_the_quick_gates_map_finds_reaching_the_module():
    tests = nightly.mutation_tests(ROOT, ["jjcad/core/sketch/solve.py"])
    assert "tests/unit/sketch/test_constraints.py" in tests and not [t for t in tests if t.startswith("tests/ui/")]


def test_each_night_takes_a_new_block_of_seeds_past_the_suites_twelve():
    first, second = nightly.night_seeds(DAY, 200), nightly.night_seeds(date(2026, 11, 2), 200)
    assert len(first) == len(second) == 200 and min(first.start, second.start) > 12
    assert not set(first) & set(second)
    assert nightly.mutation_step([], "Windows", "3.8.1").summary == "mutation: no jjcad/core module changed in the 24 hours before the run"


def test_the_core_modules_are_those_committed_in_the_24_hours_before_the_run(tmp_path):
    def git(*args, when=None):
        env = {**os.environ, "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when} if when else None
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=tmp_path, check=True, capture_output=True, env=env)

    git("init", "-q")
    commits = (
        ("jjcad/core/old.py", "2026-10-30T23:00:00"),  # two days before the run
        ("jjcad/core/yesterday.py", "2026-10-31T15:00:00"),  # the afternoon before a 02:30 run
        ("jjcad/core/tonight.py", "2026-11-01T01:00:00"),
        ("docs/notes.md", "2026-11-01T01:30:00"),
    )
    for path, when in commits:
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text("x = 1\n", encoding="utf-8")
        git("add", path)
        git("commit", "-q", "-m", path, when=when)
    assert nightly.changed_core_modules(tmp_path, datetime(2026, 11, 1, 2, 30)) == ["jjcad/core/tonight.py", "jjcad/core/yesterday.py"]


def test_a_night_waits_for_a_gate_runs_lock_and_records_its_steps_as_not_run(tmp_path, monkeypatch, capsys):
    lock = tmp_path / items.RUN_LOCK
    lock.parent.mkdir(parents=True)
    lock.write_text(json.dumps({"pid": os.getpid(), "level": "full", "start": "2026-11-01T02:00:00"}), encoding="utf-8")
    monkeypatch.setattr(nightly, "LOCK_WAIT_S", 0)
    assert nightly.main(["--only", "property,random"], repo=tmp_path) == 0
    (entry,) = [json.loads(x) for x in (tmp_path / items.NIGHTS).read_text(encoding="utf-8").splitlines()]
    assert entry["line"].count("not run: a gate run held .gate/run.lock") == 2 and entry["defects"] == []
    assert not (tmp_path / ".gate" / "nightly" / "tmp").exists()  # no pytest ran


def test_the_deep_fuzz_step_reaches_every_readers_fuzz_test_the_design_and_step_readers_too():
    """S340 (8), item M-R35: ``--only fuzz`` runs ``tests/**/test_*_fuzz.py`` on the deep profile; the design file's and
    the STEP reader's fuzz tests sat in ``tests/unit/test_fuzzing.py``, which it never reached."""
    found = nightly.fuzz_tests(ROOT)
    for kind in ("dxf", "svg", "jjcad", "step"):
        assert f"tests/unit/test_{kind}_fuzz.py" in found, found
