"""The bounded tier of a commit's quick gate (Phase 2.5 item M-R24; decision 549 (a), Mr. Hamilton's H1 and H10) on a
throwaway git repository: which reached tests a commit's quick runs and which it leaves to the item's full gate, the
detector that names the commits behind a fault found late, the list of tests that read the test tree, and the setup rule.

The pytest runs are faked (``runner``): these tests check the gate's own decisions, not the suite."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from contextlib import nullcontext
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]


def load(name: str):
    """A tool module loaded from its file, entered in ``sys.modules`` first (KB B14)."""
    spec = importlib.util.spec_from_file_location(name, REPO / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


gate_tier = load("gate_tier")
gate = load("gate")


@pytest.fixture(autouse=True)
def _one_process(monkeypatch):
    """These levels' pytest runs are faked, one answer a run: their tests run in one process (item M-R25; the two runs of a
    level across workers are in ``test_gate_workers.py``) and in one phase (item M-R26; the phases, and the tier's reading
    of a level they stopped, are in ``test_gate_phase.py``)."""
    monkeypatch.setenv(gate.WORKERS_VAR, "0")
    monkeypatch.setenv(gate.PHASES_VAR, "0")


UI = "tests/ui/test_window.py"
OTHER_UI = "tests/ui/test_panel.py"
HEADLESS = "tests/unit/test_shapes.py"
READER = "tests/unit/test_reads_the_tests.py"
TABLE = "docs/testing/clocks.md"
SHAPES = "jjcad/core/shapes.py"
FILES = {
    "jjcad/__init__.py": "",
    "jjcad/core/__init__.py": "",
    SHAPES: "def area():\n    return 1\n",
    "jjcad/core/names.py": "def name():\n    return 'x'\n",
    "tests/__init__.py": "",
    "tests/ui/__init__.py": "",
    "tests/unit/__init__.py": "",
    UI: "from jjcad.core.shapes import area\n\n\ndef test_window():\n    assert area() == 1\n",
    OTHER_UI: "from jjcad.core.shapes import area\n\n\ndef test_panel():\n    assert area()\n",
    HEADLESS: "from jjcad.core.shapes import area\n\n\ndef test_area():\n    assert area() == 1\n",
    "tests/unit/test_names.py": "from jjcad.core import names\n\n\ndef test_name():\n    assert names.name() == 'x'\n",
    READER: "def test_every_test_file_is_read():\n    assert True\n",
    "tools/gate_smoke.txt": "tests/unit/test_names.py::test_name\n",
    "tools/gate_tree_readers.txt": f"# the list\n{READER} {TABLE}  # reads every test file's text\nnot {HEADLESS}  # walks made folders only\n",
    "tools/kb_gen.py": "import sys\nprint('1 file(s) checked, every generated block is fresh.')\nsys.exit(0)\n",
    "tools/static_checks.py": "import sys\nprint('static checks: passed')\nsys.exit(0)\n",
    TABLE: "# Clocks\n",
    "docs/notes.md": "# Notes\n",
    "docs/progress/items.json": json.dumps({"items": [{"id": "M-X1", "status": "in-progress"}, {"id": "M-X2", "status": "todo"}]}),
    ".gitignore": ".gate/\n",
}


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.name=gate test", "-c", "user.email=gate@example.com", "-c", "core.autocrlf=false", *args],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def edit(repo: Path, rel: str, text: str) -> None:
    (repo / rel).parent.mkdir(parents=True, exist_ok=True)
    (repo / rel).write_text(text, encoding="utf-8", newline="\n")


def commit(repo: Path, message: str) -> str:
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)
    return git(repo, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    for rel, text in FILES.items():
        edit(root, rel, text)
    git(root, "init", "-q")
    git(root, "config", "core.autocrlf", "false")
    commit(root, "start")
    return root


class Runner:
    """Stands in for ``run_pytest``: records each call; a run fails with the tests named in ``fails``, as pytest's own
    output names them (read by ``gate.outcome_of``), or with none named (``crash``)."""

    def __init__(self, fails=(), crash=False):
        self.fails, self.crash, self.calls = list(fails), crash, []

    def __call__(self, repo, args, env=None):
        self.calls.append([a for a in args if a.startswith("tests/")])
        if self.crash:
            return gate.outcome_of("tests\\ui\\test_window.py Windows fatal exception: access violation\n", 3221225477, 2.0)
        if not self.fails:
            return gate.outcome_of("3 passed in 1.00s\n", 0, 1.0)
        rows = "".join(f"FAILED {test} - assert 1 == 2\n" for test in self.fails)
        return gate.outcome_of(
            f"ERROR    jjcad:file.py:3 a captured log's line\n=== short test summary info ===\n{rows}{len(self.fails)} failed, 2 passed in 1.00s\n", 1, 1.0
        )


def quick(repo: Path, runner: Runner) -> int:
    return gate.quick(repo, base="HEAD", runner=runner, wait=lambda at: 0.0, desktop=lambda purpose: nullcontext())


def full(repo: Path, runner: Runner) -> int:
    return gate.full(repo, runner=runner, wait=lambda at: 0.0, pointer=lambda: None, desktop=lambda purpose: nullcontext())


def logged(repo: Path) -> dict:
    return json.loads((repo / ".gate" / "runs.jsonl").read_text(encoding="utf-8").splitlines()[-1])


# ---------------------------------------------------------------------------- the tier
def test_a_commits_tier_runs_a_reached_ui_test_only_where_its_file_changed_or_failed_earlier_in_the_item(repo, capsys):
    """The SPEC's first test: a change that reaches two UI test files runs neither at its commit, every headless one it
    reaches and the smoke set; a changed UI test file runs, then again at 1024 x 728; and once the item's full gate fails
    in one of them, each later quick gate of the item that reaches it runs it."""
    edit(repo, SHAPES, "def area():\n    return 1  # one\n")
    first = Runner()
    assert quick(repo, first) == 0
    assert first.calls == [[HEADLESS, "tests/unit/test_names.py::test_name"]], "the tier's tests: the reached headless file and the smoke set"
    assert logged(repo)["tier"]["left"] == [OTHER_UI, UI] and logged(repo)["item"] == "M-X1"
    assert "2 reached UI test file(s) left to M-X1's full gate, 0 run as a test of theirs failed earlier in the item" in capsys.readouterr().out

    edit(repo, UI, FILES[UI] + "\n\ndef test_more():\n    assert area()\n")
    changed = Runner()
    assert quick(repo, changed) == 0
    assert UI in changed.calls[0] and OTHER_UI not in changed.calls[0]
    assert changed.calls[1] == [UI], "the changed UI test file was not run again at 1024 x 728"
    assert READER in changed.calls[0], "a changed test file reaches the tests that read the test tree"
    commit(repo, "one")

    assert full(repo, Runner(fails=[f"{OTHER_UI}::test_panel[a - b]"])) == 1
    assert logged(repo)["failed"] == [f"{OTHER_UI}::test_panel[a - b]"], "the failed test's file is what the next quick reads"
    edit(repo, SHAPES, "def area():\n    return 1  # two\n")
    fix = Runner()
    assert quick(repo, fix) == 0
    assert OTHER_UI in fix.calls[0], "a reached UI test that failed earlier in the item was left to the full gate again"
    assert UI not in fix.calls[0] and logged(repo)["tier"] == {"left": [UI], "earlier": [OTHER_UI], "ran": [OTHER_UI], "left_minutes": None}

    edit(repo, SHAPES, FILES[SHAPES].replace("1", "1  # one"))
    git(repo, "checkout", "-q", "--", SHAPES)
    edit(repo, "jjcad/core/names.py", "def name():\n    return 'x'  # reaches no UI test\n")
    unreached = Runner()
    assert quick(repo, unreached) == 0
    assert OTHER_UI not in unreached.calls[0], "a test that failed earlier runs where the change reaches it"


def test_with_no_item_in_progress_every_reached_test_runs_at_the_commit(repo, capsys):
    """No item in progress, no item's full gate to come: nothing is left."""
    edit(repo, "docs/progress/items.json", json.dumps({"items": [{"id": "M-X1", "status": "passed"}]}))
    commit(repo, "passed")
    edit(repo, SHAPES, "def area():\n    return 1  # a fix after the pass\n")
    runner = Runner()
    assert quick(repo, runner) == 0
    assert {UI, OTHER_UI, HEADLESS} <= set(runner.calls[0]) and logged(repo)["tier"]["left"] == []
    assert "no item in progress" in capsys.readouterr().out


@pytest.mark.parametrize("how", ["a crash", "an unread line"])
def test_a_failure_the_tier_cannot_name_leaves_nothing_to_the_full_gate(repo, capsys, how):
    """Fails closed: a run of the item that died with no test named, or a line of the log that cannot be read, may hide the
    UI test that failed, so every reached one runs."""
    edit(repo, SHAPES, "def area():\n    return 1  # one\n")
    if how == "a crash":
        assert full(repo, Runner(crash=True)) == 1
        assert logged(repo)["failed_unknown"] is True and "failed" not in logged(repo)
    else:
        (repo / ".gate").mkdir(exist_ok=True)
        (repo / ".gate" / "runs.jsonl").write_text('{"run": "1", "level": "full", "it\n', encoding="utf-8")
    runner = Runner()
    assert quick(repo, runner) == 0
    assert {UI, OTHER_UI} <= set(runner.calls[0])
    assert "fails closed" in capsys.readouterr().out


def test_a_gate_stopped_before_its_end_leaves_nothing_to_the_full_gate_for_its_item(repo, capsys, monkeypatch):
    """A gate killed while it runs (a session that saw an F and stopped it) writes no line of what failed: the next level
    finds its lock, its process gone, and notes it for its item, so every reached UI test runs; a lock whose process
    lives is left alone. It is noted beside the log, never as a run with a made count or minutes (round 1, row 18)."""
    desktop_lock = load("desktop_lock")  # the module the gate asks, by its own name

    edit(repo, SHAPES, "def area():\n    return 1  # one\n")
    (repo / ".gate").mkdir(exist_ok=True)
    lock = {"pid": 424242, "level": "full", "start": "2026-12-10T05:00:00", "item": "M-X1"}
    for alive in (True, False):
        (repo / ".gate" / "run.lock").write_text(json.dumps(lock), encoding="utf-8")
        monkeypatch.setattr(desktop_lock, "pid_alive", lambda pid, alive=alive: alive)
        runner = Runner()
        assert quick(repo, runner) == 0
        assert ({UI, OTHER_UI} <= set(runner.calls[0])) is not alive, runner.calls
    why = "the full gate started 2026-12-10T05:00:00 was stopped before its end"
    assert f"quick: {why}, so nothing is left to M-X1's full gate" in capsys.readouterr().out
    assert [(n["item"], n["unknown"]) for n in gate_tier.lines_of(repo / gate_tier.FAILURES)] == [("M-X1", why)]
    assert [line["level"] for line in gate_tier.runs(repo)] == ["quick", "quick"]
    # round 2, rows 4 and 6: an older base's gate writes no item into its lock: it is the one in progress's
    (repo / gate_tier.FAILURES).unlink()
    (repo / ".gate" / "run.lock").write_text(json.dumps({k: v for k, v in lock.items() if k != "item"}), encoding="utf-8")
    runner = Runner()
    assert quick(repo, runner) == 0
    assert {UI, OTHER_UI} <= set(runner.calls[0]), "a killed gate of an older base was noted for no item"
    assert not (repo / ".gate" / "run.lock").exists()


@pytest.mark.parametrize("error", [KeyboardInterrupt(), RuntimeError("git went away")])
def test_a_level_that_ends_in_an_error_after_its_tests_began_leaves_nothing_to_the_full_gate(repo, error):
    """Item-check round 1, rows 6 and 11: the lock goes with the level, so no later level finds it; the level logs its own
    line, with no test named. An error before any test ran says nothing of a test."""

    class Cut(Runner):
        def __call__(self, repo_, args, env=None):
            raise error

    edit(repo, SHAPES, "def area():\n    return 1  # one\n")
    with pytest.raises(type(error)):
        full(repo, Cut())
    assert logged(repo)["failed_unknown"] is True and type(error).__name__ in logged(repo)["note"]
    runner = Runner()
    assert quick(repo, runner) == 0
    assert {UI, OTHER_UI} <= set(runner.calls[0])


def test_the_gates_own_command_logs_an_error_once_and_a_setup_that_cannot_run_under_a_level(repo, monkeypatch, capsys):
    """Round 2, rows 12 and 15, through ``main``: an error after the tests began has its one line, with ``failed_unknown``,
    and an error in a setup is logged under a level there is, never ``setup``."""
    monkeypatch.setattr(gate, "REPO", repo)
    monkeypatch.setattr(gate, "judge_tools", lambda: None)

    def ends(repo_, *args, **kwargs):
        with gate.run_lock(repo_, "full"):
            gate.TESTS_BEGAN[0] = True
            raise gate.GateError("git went away")

    def ends_outside(repo_, *args, **kwargs):  # after the lock is given back, as stand_for_quick reads the tree
        gate.TESTS_BEGAN[0] = True
        raise gate.GateError("git went away")

    def cannot(repo_, *args, **kwargs):
        raise gate.GateError("no HEAD here")

    for name, how, asked in (("full", ends, "full"), ("full", ends_outside, "full"), ("setup", cannot, "setup")):
        monkeypatch.setattr(gate, name, how)
        (repo / gate.RUNS_LOG).unlink(missing_ok=True)
        assert gate.main([asked]) == 1
        lines = gate_tier.runs(repo)
        assert [line["level"] for line in lines] == ["full"], how.__name__
        assert lines[0].get("failed_unknown", False) is (how is not cannot), how.__name__
    assert "gate.py setup: no HEAD here: no record written." in capsys.readouterr().out


def test_an_error_before_any_test_ran_keeps_the_tier(repo):
    edit(repo, SHAPES, "def area():\n    return 1  # one\n")

    def wait(at):
        raise gate.GateError("the desktop is not there")

    with pytest.raises(gate.GateError):
        gate.full(repo, runner=Runner(), wait=wait, pointer=lambda: None, desktop=lambda purpose: nullcontext())
    runner = Runner()
    assert quick(repo, runner) == 0
    assert UI not in runner.calls[0]


def test_a_failed_line_of_an_older_gate_and_a_torn_line_count_only_since_the_item_started(repo):
    """Round 1, rows 6 and 14: a base copy's gate from before this log names no item: failed since the item started, it
    may hide the test, and an older one does not; so does a line that cannot be read, only where no line after it is
    older than the item or another's."""
    items = {"items": [{"id": "M-X1", "status": "in-progress", "started": "2026-12-10"}]}
    edit(repo, "docs/progress/items.json", json.dumps(items))
    commit(repo, "started")
    edit(repo, SHAPES, "def area():\n    return 1  # one\n")
    log = repo / ".gate" / "runs.jsonl"
    log.parent.mkdir(exist_ok=True)

    def line(**entry) -> str:
        return json.dumps({"run": "1", "level": "full", "ok": False, **entry})

    torn = '{"run": "2", "le'
    cases = {
        (line(end="2026-12-09 10:00"),): False,
        (line(end="2026-12-10 10:00"),): True,
        (line(end="2026-12-10 10:00", ok=True),): False,
        (torn, line(end="2026-12-09 10:00")): False,
        (torn, line(end="2026-12-10 10:00", item="M-X0", failed=["tests/unit/test_names.py::test_name"])): False,
        (line(end="2026-12-10 10:00", item="M-X1", ok=True), torn): True,
    }
    for lines, hidden in cases.items():
        log.write_text("\n".join(lines) + "\n", encoding="utf-8")
        runner = Runner()
        assert quick(repo, runner) == 0
        assert (UI in runner.calls[0]) is hidden, lines


def test_a_test_recorded_as_failed_outside_the_gate_runs_in_the_items_later_quicks(repo, capsys):
    """Round 1, rows 7 and 12: decision 549 (a) says "every reached test that failed earlier in the item"; one seen failing in
    a plain pytest run, a hosted run or a checker's counts once ``gate_tier.py failed`` records it."""
    edit(repo, SHAPES, "def area():\n    return 1  # one\n")
    assert gate_tier.main(["failed", f"{UI}::test_window"], repo) == 0
    assert gate_tier.main(["failed", "tests/ui/test_gone.py::test_x"], repo) == 2 and "no test file here" in capsys.readouterr().out
    runner = Runner()
    assert quick(repo, runner) == 0
    assert UI in runner.calls[0] and OTHER_UI not in runner.calls[0]
    # round 2, row 7: a path typed another way is the same file, and one outside tests/ is none
    for typed in (f"./{OTHER_UI}::test_panel", str(repo / OTHER_UI)):
        (repo / gate_tier.FAILURES).unlink()
        assert gate_tier.main(["failed", typed], repo) == 0
        assert gate_tier.failed_earlier(repo, "M-X1")[0] == {OTHER_UI}, typed
    edit(repo, "tools/test_tool.py", "")
    assert gate_tier.main(["failed", "tests/../tools/test_tool.py"], repo) == 2


def test_a_quicks_renewal_of_the_reach_record_names_the_files_its_tier_left(repo):
    """What a left file runs may have changed with the code it was left for, so the renewal the quick keeps names it
    (``tools/gate_reach.py`` keeps it at every cut until a level runs it whole)."""
    edit(repo, SHAPES, "def area():\n    return 1  # one\n")

    class Recording(Runner):
        def __call__(self, repo_, args, env=None):
            Path((env or {})[gate.REACH_VAR]).parent.mkdir(parents=True, exist_ok=True)
            Path((env or {})[gate.REACH_VAR]).write_text(json.dumps({"files": [HEADLESS], "functions": {}}), encoding="utf-8")
            return super().__call__(repo_, args, env)

    assert quick(repo, Recording()) == 0
    kept = [json.loads(path.read_text(encoding="utf-8")) for path in (repo / ".gate" / "reach-pending").glob("quick-*.json")]
    assert [(k["left"], k["whole"]) for k in kept] == [([OTHER_UI, UI], [HEADLESS])]


def test_another_items_failures_do_not_widen_this_items_tier(repo):
    edit(repo, SHAPES, "def area():\n    return 1  # one\n")
    (repo / ".gate").mkdir(exist_ok=True)
    (repo / ".gate" / "runs.jsonl").write_text(
        json.dumps({"run": "1", "level": "full", "ok": False, "item": "M-X0", "failed": [f"{UI}::test_window"], "failed_unknown": True}) + "\n",
        encoding="utf-8",
    )
    runner = Runner()
    assert quick(repo, runner) == 0
    assert UI not in runner.calls[0]


def test_the_summary_names_each_failed_errored_and_skipped_test_and_no_log_line():
    text = (
        "FAILED tests/unit/test_early.py::test_x - printed by a test before the summary\n"
        "=========================== short test summary info ===========================\n"
        "SKIPPED [1] tests\\ui\\golden.py:210: NEW-VIEW part_home: no approved golden\n"
        "SKIPPED [2] tests\\ui\\test_skip.py:12: no display\n"
        "FAILED tests/ui/sketch/test_a.py::test_b[x::y - z] - AssertionError: no\n"
        "ERROR tests/unit/test_c.py - SyntaxError: bad\n"
        "ERROR tests/unit/test_d.py::test_e\n"
        "ERROR    jjcad.core:tests/unit/test_log.py:12 a log's line\n"
        "2 failed, 3 passed, 3 skipped, 2 errors in 1.00s\n"
    )
    assert [gate_tier.file_of(t) for t in gate_tier.failures_in(text)] == [
        "tests/ui/test_skip.py",
        "tests/ui/sketch/test_a.py",
        "tests/unit/test_c.py",
        "tests/unit/test_d.py",
    ]
    assert gate_tier.failures_in("tests/ui/test_a.py .\n1 passed in 0.10s\n") == ()


# ---------------------------------------------------------------------------- the detector (H10)
def test_a_full_gate_that_fails_in_a_ui_test_the_tier_left_names_the_commits_that_left_it(repo, capsys):
    """H10's detector: the failure, the item's commits whose quick gate left its file since the file last passed, in the
    level's output, its line in the log and the item's report; a failure the tier ran, or a headless one, is not late."""
    edit(repo, SHAPES, "def area():\n    return 1  # one\n")
    assert quick(repo, Runner()) == 0
    commit(repo, "M-X1: one")
    assert full(repo, Runner()) == 0, "the file passed here: an earlier commit is out of it"
    shas = []
    for word in ("two", "three"):
        edit(repo, SHAPES, f"def area():\n    return 1  # {word}\n")
        assert quick(repo, Runner()) == 0
        shas.append(commit(repo, f"M-X1: {word}"))
    edit(repo, SHAPES, "def area():\n    return 1  # tried, never committed\n")
    assert quick(repo, Runner()) == 0
    git(repo, "checkout", "-q", "--", SHAPES)
    capsys.readouterr()

    assert full(repo, Runner(fails=[f"{UI}::test_window", f"{HEADLESS}::test_area"])) == 1
    said = [line for line in capsys.readouterr().out.splitlines() if "FOUND LATE" in line]
    assert len(said) == 1 and f"{UI}::test_window failed" in said[0], said
    late = logged(repo)["late"]
    assert [row["test"] for row in late] == [f"{UI}::test_window"]
    assert late[0]["commits"][:2] == [f"{shas[0][:8]} M-X1: two", f"{shas[1][:8]} M-X1: three"] and late[0]["commits"][2].startswith("no commit: the tree ")
    assert gate_tier.main(["M-X1"], repo) == 0
    report = capsys.readouterr().out
    assert "item-end failures in a reached UI test the tier left: 1 traced" in report and f"{shas[0][:8]} M-X1: two" in report
    assert "4 quick gate(s) of the tier, 2 full or screen gate(s)" in report

    edit(repo, SHAPES, "def area():\n    return 1  # the fix\n")
    assert quick(repo, Runner()) == 0  # it runs the file now, so a later failure is not the tier's
    commit(repo, "M-X1: the fix")
    assert full(repo, Runner(fails=[f"{UI}::test_window"])) == 1
    assert "late" not in logged(repo), "a failure in a file the last quick ran was read as found late"


def test_a_gate_that_dies_with_no_test_named_is_never_counted_as_nothing_late(repo, capsys):
    """Round 1, rows 4 and 16: a full gate that crashes may have crashed in a file the tier left: the level names the commits
    that left one, and the item's report says the failure is not traced, never that there was none."""
    edit(repo, SHAPES, "def area():\n    return 1  # one\n")
    assert quick(repo, Runner()) == 0
    sha = commit(repo, "M-X1: one")
    assert full(repo, Runner(crash=True)) == 1
    said = capsys.readouterr().out
    assert "full: NOT TRACED" in said and f"{sha[:8]} M-X1: one" in said and "a failure names no test file" in said  # S329 row 3
    helper = Runner()
    helper.fails = ["tests/ui/conftest.py::window"]  # only a helper is named: round 2, row 11
    assert full(repo, helper) == 1 and "full: NOT TRACED" in capsys.readouterr().out
    gate_tier.note_failure(repo, "M-X1", unknown="the screen gate started X was stopped before its end")
    assert gate_tier.main(["M-X1"], repo) == 0
    said = capsys.readouterr().out
    assert said.count("not traced, read by hand: ") == 3 and "0 traced, and 3 failure(s) that name no test" in said


def test_the_detector_reads_every_items_commits_a_judged_gates_and_a_failed_gate_the_file_passed_in(repo):
    """Round 1, rows 4, 16 and 19: the fault may be an earlier item's, blocked since, or come out at a gate with no item in
    progress; a gate at an item's base reads a tree no commit holds and stands for the commit it ran on; a full gate that
    failed elsewhere still passed this file."""
    items = {"items": [{"id": "M-X0", "status": "blocked"}, {"id": "M-X1", "status": "in-progress"}]}
    edit(repo, "docs/progress/items.json", json.dumps(items))
    first = commit(repo, "M-X0: an earlier item")
    log = repo / ".gate" / "runs.jsonl"
    log.parent.mkdir(exist_ok=True)

    def entry(**more) -> str:
        return json.dumps({"run": "1", "level": "quick", "ok": True, "item": "M-X0", "end": "2026-12-10 10:00", **more}) + "\n"

    left = {"tier": {"left": [UI], "ran": []}}
    judged = entry(**left, tree="a" * 40, head=first, judged=True)
    log.write_text(judged, encoding="utf-8")
    assert [row["commits"] for row in gate_tier.late(repo, [f"{UI}::test_window"])] == [[f"{first[:8]} M-X0: an earlier item"]]
    elsewhere = entry(level="full", ok=False, failed=[f"{OTHER_UI}::test_panel"])
    log.write_text(judged + elsewhere, encoding="utf-8")
    assert gate_tier.late(repo, [f"{UI}::test_window"]) == [], "the file passed in that gate: the commit before it is out of it"
    log.write_text(judged + entry(level="full", ok=False, failed=[f"{UI}::test_window"]), encoding="utf-8")
    assert gate_tier.late(repo, [f"{UI}::test_window"]) != []
    log.write_text(judged + entry(level="full", ok=False, failed_unknown=True), encoding="utf-8")
    assert gate_tier.late(repo, [f"{UI}::test_window"]) != []


# ---------------------------------------------------------------------------- the tests that read the test tree
def test_a_change_under_tests_or_of_a_readers_table_reaches_every_test_that_reads_the_test_tree(repo):
    """Run 1264's case (S298): a new test file reaches every test on ``tools/gate_tree_readers.txt``; so does a file
    removed, any other file under ``tests/``, and a change of a reader's table alone, a docs-only change; a ``not`` line's
    test and a change of ``jjcad`` alone reach none."""

    def ran() -> list[str]:
        runner = Runner()
        assert quick(repo, runner) == 0
        return runner.calls[0]

    edit(repo, "tests/unit/test_new.py", "def test_new():\n    assert True\n")
    assert READER in ran(), "a new test file did not reach the tests that read the test tree"
    git(repo, "clean", "-fdq", "tests")
    (repo / "tests/unit/test_names.py").unlink()
    assert READER in ran()
    git(repo, "checkout", "-q", "--", "tests")
    edit(repo, "tests/data/part.json", "{}\n")
    assert READER in ran() and HEADLESS not in ran()
    git(repo, "clean", "-fdq", "tests")
    edit(repo, TABLE, "# Clocks, changed\n")
    assert ran() == ["tests/unit/test_kb_gen.py", READER], "a reader's table changed: its readers run beside the docs-only checks"
    git(repo, "checkout", "-q", "--", TABLE)
    edit(repo, "docs/notes.md", "# Notes, changed\n")
    assert ran() == ["tests/unit/test_kb_gen.py"]
    git(repo, "checkout", "-q", "--", "docs/notes.md")
    edit(repo, SHAPES, "def area():\n    return 1  # no test changed\n")
    assert READER not in ran()


def test_a_missing_or_broken_list_fails_the_quick_gate_of_a_change_under_tests(repo, monkeypatch, capsys):
    edit(repo, "tests/data/part.json", "{}\n")
    monkeypatch.setattr(gate, "REPO", repo)
    monkeypatch.setattr(gate, "judge_tools", lambda: None)
    for text in (None, f"{READER}\n"):
        if text is None:
            (repo / "tools" / "gate_tree_readers.txt").unlink()
        else:
            edit(repo, "tools/gate_tree_readers.txt", text)
        assert gate.main(["quick", "--base", "HEAD"]) == 1
        said = capsys.readouterr().out
        assert "gate_tree_readers.txt" in said and "no record written" in said and logged(repo)["ok"] is False


# ---------------------------------------------------------------------------- the setup rule
class Commands:
    """git and gh as the setup rule asks them, on the made repository with a made run."""

    def __init__(self, repo: Path, run: dict | None):
        self.repo, self.run = repo, run

    def git(self, args):
        return git(self.repo, *args)

    def gh(self, args):
        return json.dumps([self.run] if self.run else [])


GREEN = {"number": 9, "databaseId": 1, "status": "completed", "conclusion": "success", "attempt": 1}


@pytest.mark.parametrize(
    ("subject", "record", "run", "dirty", "asks"),
    [
        ("P2.5: session PP1 hand-off: item pass M-X1", "full", GREEN, False, ""),
        ("P2.5: M-X1: a commit", "full", GREEN, False, "not a session's hand-off"),
        ("P2.5: session PP1 hand-off: item pass M-X1", "quick", GREEN, False, "no `gate.py full` record"),
        ("P2.5: session PP1 hand-off: item pass M-X1", None, GREEN, False, "no `gate.py full` record"),
        ("P2.5: session PP1 hand-off: item pass M-X1", "full", {**GREEN, "conclusion": "failure"}, False, "is not green"),
        ("P2.5: session PP1 hand-off: item pass M-X1", "full", {**GREEN, "status": "in_progress", "conclusion": ""}, False, "is not finished"),
        ("P2.5: session PP1 hand-off: item pass M-X1", "full", None, False, "no run of tests.yml"),
        ("P2.5: session PP1 hand-off: item pass M-X1", "full", GREEN, True, "is not HEAD's"),
    ],
)
def test_setup_runs_the_full_gate_unless_head_is_a_hand_off_with_a_full_record_and_a_green_run(repo, capsys, subject, record, run, dirty, asks):
    """The SPEC's second test (549 (a): "setup runs the full gate whenever HEAD is not a hand-off commit with a full-gate
    record and a green run"), each condition missing in turn."""
    edit(repo, SHAPES, "def area():\n    return 1  # handed off\n")
    commit(repo, subject)
    if record:
        tree = git(repo, "rev-parse", "HEAD^{tree}")
        gate.write_record(repo, tree, record, {"level": record})
    if dirty:
        edit(repo, SHAPES, "def area():\n    return 1  # left behind\n")
    runner, commands = Runner(), Commands(repo, run)
    code = gate.setup(
        repo, runner=runner, wait=lambda at: 0.0, pointer=lambda: None, desktop=lambda purpose: nullcontext(), git_runner=commands.git, gh_runner=commands.gh
    )
    said = capsys.readouterr().out
    assert code == 0 and logged(repo)["level"] == ("full" if asks else "quick"), said
    assert ("setup: the full gate runs" in said and asks in said) if asks else "setup: the quick gate is enough" in said
