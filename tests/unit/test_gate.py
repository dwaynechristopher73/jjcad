"""``tools/gate.py`` (chunk 6 item B1) on a throwaway git repository: which changes are docs only, which tests a
changed module reaches, and when a level writes its pass record (only on a pass, only for an unchanged tree).

The pytest runs are faked (``runner``): these tests check the gate's own decisions, not the suite."""

from __future__ import annotations

import importlib.util
import inspect
import json
import os
import subprocess
import sys
import time
from contextlib import contextmanager, nullcontext
from pathlib import Path
from types import SimpleNamespace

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


gate = load("gate")
gate_map = load("gate_map")


@pytest.fixture(autouse=True)
def _one_process(monkeypatch):
    """These levels' pytest runs are faked, one answer a run: their tests run in one process (item M-R25; the two runs of a
    level across workers are in ``test_gate_workers.py``) and in one phase (item M-R26; the phases are in
    ``test_gate_phase.py``)."""
    monkeypatch.setenv(gate.WORKERS_VAR, "0")
    monkeypatch.setenv(gate.PHASES_VAR, "0")


def NO_DESKTOP(purpose):
    """A stand-in for the desktop lock, so these tests never touch the real one."""
    return nullcontext()


def NO_WAIT(repo):
    """A stand-in for the idle-input wait (decision 215), so these tests never wait for the PC to be left alone."""
    return 0.0

FILES = {
    "jjcad/__init__.py": "",
    "jjcad/core/__init__.py": "",
    "jjcad/core/shapes.py": "def area():\n    return 1\n",
    "jjcad/core/names.py": "def name():\n    return 'x'\n",
    "tests/__init__.py": "",
    "tests/unit/__init__.py": "",
    "tests/unit/test_shapes.py": "from jjcad.core.shapes import area\n\n\ndef test_area():\n    assert area() == 1\n",
    "tests/unit/test_names.py": "from jjcad.core import names\n\n\ndef test_name():\n    assert names.name() == 'x'\n",
    "tools/gate_smoke.txt": "# the smoke set\ntests/unit/test_names.py::test_name\n",
    "tools/gate_tree_readers.txt": "# no test of this repository reads its test tree (item M-R24)\n",
    "tools/kb_gen.py": "import sys\nprint('1 file(s) checked, every generated block is fresh.')\nsys.exit(0)\n",
    "tools/static_checks.py": "import sys\nprint('static checks: passed')\nsys.exit(0)\n",
    "docs/notes.md": "# Notes\n",
    ".gitignore": ".gate/\n",
}


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=gate test", "-c", "user.email=gate@example.com", "-c", "core.autocrlf=false", *args], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    for rel, text in FILES.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    git(root, "init", "-q")
    git(root, "config", "core.autocrlf", "false")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "start")
    return root


class FakeRunner:
    """Stands in for ``run_pytest``: records each call and answers with the given result."""

    def __init__(self, ok=True, during=None):
        self.ok, self.during, self.calls = ok, during, []

    def __call__(self, repo, args, env=None):
        self.calls.append(args)
        if self.during:
            self.during()
        counts = {"passed": 3} if self.ok else {"passed": 2, "failed": 1}
        summary = "3 passed in 1.00s" if self.ok else "1 failed, 2 passed in 1.00s"
        return gate.Outcome(self.ok, counts, 1.0, summary, 0 if self.ok else 1)


def edit(repo: Path, rel: str, text: str) -> None:
    (repo / rel).write_text(text, encoding="utf-8", newline="\n")


def test_a_docs_only_change_is_classified_docs_only_and_a_py_change_is_not(repo):
    edit(repo, "docs/notes.md", "# Notes, changed\n")
    changed = gate.changed_files(repo, "HEAD")
    assert changed == ["docs/notes.md"]
    assert gate.is_docs_only(changed)
    edit(repo, "jjcad/core/shapes.py", "def area():\n    return 2\n")
    changed = gate.changed_files(repo, "HEAD")
    assert changed == ["docs/notes.md", "jjcad/core/shapes.py"]
    assert not gate.is_docs_only(changed), "a .py change was classified docs only"


def test_a_changed_module_selects_the_tests_that_import_it_and_the_smoke_set(repo):
    edit(repo, "jjcad/core/shapes.py", "def area():\n    return 1  # changed\n")
    runner = FakeRunner()
    assert gate.quick(repo, base="HEAD", wait=NO_WAIT, runner=runner) == 0
    args = runner.calls[0]
    assert "tests/unit/test_shapes.py" in args, f"the test importing the changed module was not run: {args}"
    assert "tests/unit/test_names.py::test_name" in args, f"the smoke set was not run: {args}"
    assert "tests/unit/test_names.py" not in args, f"a test that cannot reach the change was run: {args}"


def test_quick_fails_when_the_static_checks_fail_on_either_path(repo):
    """B9: ``quick`` runs ``tools/static_checks.py check`` after its tests, and before the full level when the change
    reaches the whole suite; a failure fails the level and writes no record."""
    edit(repo, "tools/static_checks.py", "import sys\nprint('ruff: a new finding: jjcad/core/shapes.py|F401 (+1)')\nsys.exit(1)\n")
    edit(repo, "jjcad/core/shapes.py", "def area():\n    return 1  # static\n")
    tree = gate.tree_id(repo)
    assert gate.quick(repo, base="HEAD", wait=NO_WAIT, runner=FakeRunner(), desktop=NO_DESKTOP) == 1
    whole = FakeRunner()
    assert gate.quick(repo, base="HEAD", wait=NO_WAIT, runner=whole, select=lambda repo, changed: None, desktop=NO_DESKTOP) == 1
    assert whole.calls == [], "the full level ran although the static checks failed"
    assert gate.read_record(repo, tree) == {}, "a level whose static checks failed wrote a record"


MARKER = "ST" + "UB"  # the fail-first stub's marker, in two parts so the rules' own git grep finds none in this file


@pytest.mark.parametrize("level", ["full", "screen", "docs quick"])
def test_every_level_fails_check_s1_on_a_stub_left_before_its_tests_run(repo, capsys, level):
    """Decision 612 (a), item M-R35: check S1 ran only in a code change's quick gate (its static checks), so a pass or
    hand-off commit's gate, a docs-only quick or the full level, let a stub's marker reach origin. Every level fails on
    one before its tests run: no record written, the run logged."""
    edit(repo, "tests/unit/test_shapes.py", FILES["tests/unit/test_shapes.py"] + f"# {MARKER}: area() made 0 for a fail-first run\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "a commit that kept the stub")
    edit(repo, "docs/notes.md", "# Notes, as a pass commit's progress files\n")
    tree = gate.tree_id(repo)
    runner = FakeRunner()
    if level == "docs quick":
        code = gate.quick(repo, base="HEAD", wait=NO_WAIT, runner=runner, desktop=NO_DESKTOP)
    else:
        code = getattr(gate, level)(repo, runner=runner, wait=NO_WAIT, pointer=lambda: None, desktop=NO_DESKTOP)
    out = capsys.readouterr().out
    assert code == 1 and runner.calls == [], f"the level passed or ran its tests with a stub left: {out}"
    assert f"{MARKER} left in `tests/unit/test_shapes.py:6`" in out and "FAILED (check S1" in out, out
    assert gate.read_record(repo, tree) == {}, "a level stopped by check S1 wrote a record"
    last = json.loads((repo / gate.RUNS_LOG).read_text(encoding="utf-8").splitlines()[-1])
    assert (last["ok"], last["note"]) == (False, "check S1: a stub's marker left"), last


def test_the_gates_check_s1_looks_for_the_static_checks_marker_in_their_folders():
    """Item M-R35: the gate makes check S1's search itself (a gate run from a base copy loads the judged static checks
    only in the processes it starts), so its marker and folders are held to ``tools/static_checks.py``'s."""
    spec = importlib.util.spec_from_file_location("static_checks_for_gate_s1", REPO / "tools" / "static_checks.py")
    checks = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = checks  # KB B14: a name of its own
    assert spec.loader is not None
    spec.loader.exec_module(checks)
    assert (gate.S1_MARKER, list(gate.S1_PATHS)) == (checks.MARKER, list(checks.LINT_PATHS))
    # and its flags (the reviewer's and Mr. Hamilton's notes on M-R35): --untracked dropped from one would go unseen
    assert "[" + ", ".join(f'"{arg}"' for arg in gate.S1_GREP) + ", MARKER, " in inspect.getsource(checks.stubs_left)


def run_level(repo: Path, level: str, runner) -> int:
    if level == "docs quick":
        return gate.quick(repo, base="HEAD", wait=NO_WAIT, runner=runner, desktop=NO_DESKTOP)
    return getattr(gate, level)(repo, runner=runner, wait=NO_WAIT, pointer=lambda: None, desktop=NO_DESKTOP)


@pytest.mark.parametrize("level", ["full", "screen", "docs quick"])
def test_a_level_that_passes_check_s1_says_so_in_its_output_and_its_log(repo, capsys, level):
    """Mr. Hamilton's FLAG on M-R35: a level that passed check S1 left no trace of it, so no record or log could show the
    check ran there (the item's own full gate, run by the base's gate.py, looked the same)."""
    edit(repo, "docs/notes.md", "# Notes, as a pass commit's progress files\n")
    assert run_level(repo, level, FakeRunner()) == 0
    assert f"check S1: {gate.S1_PASSED}" in capsys.readouterr().out
    last = json.loads((repo / gate.RUNS_LOG).read_text(encoding="utf-8").splitlines()[-1])
    assert (last["ok"], last.get("check_s1")) == (True, gate.S1_PASSED), last


def test_a_check_s1_search_that_cannot_run_fails_the_level_in_its_own_words(repo, capsys, monkeypatch):
    """The reviewer's and Mr. Hamilton's notes on M-R35: git grep ending in an error fails the level, never passes it, and
    says the search could not run, not that a marker was left."""
    monkeypatch.setattr(gate, "S1_GREP", ("git", "grep", "--no-such-option", "-e"))
    runner = FakeRunner()
    assert run_level(repo, "full", runner) == 1 and runner.calls == []
    out = capsys.readouterr().out
    assert f"full: FAILED ({gate.S1_UNREAD}): the tests were not run" in out, out
    last = json.loads((repo / gate.RUNS_LOG).read_text(encoding="utf-8").splitlines()[-1])
    assert (last["ok"], last["note"]) == (False, gate.S1_UNREAD), last


def test_a_passing_level_writes_a_record_keyed_by_the_tree_and_a_failing_one_writes_none(repo):
    edit(repo, "jjcad/core/shapes.py", "def area():\n    return 1  # passes\n")
    tree = gate.tree_id(repo)
    assert gate.full(repo, runner=FakeRunner(ok=True), wait=NO_WAIT, pointer=lambda: None, desktop=NO_DESKTOP) == 0
    record = gate.read_record(repo, tree)
    assert record["levels"]["full"]["count"] == 3 and record["levels"]["full"]["tree"] == tree
    edit(repo, "jjcad/core/shapes.py", "def area():\n    return 1  # fails\n")
    failing_tree = gate.tree_id(repo)
    assert gate.full(repo, runner=FakeRunner(ok=False), wait=NO_WAIT, pointer=lambda: None, desktop=NO_DESKTOP) == 1
    assert gate.read_record(repo, failing_tree) == {}, "a failing level wrote a record"


def test_the_record_s_tree_is_the_tree_a_commit_of_the_working_tree_holds(repo):
    edit(repo, "jjcad/core/shapes.py", "def area():\n    return 1  # committed\n")
    edit(repo, "jjcad/core/new.py", "VALUE = 1\n")
    tree = gate.tree_id(repo)
    assert git(repo, "status", "--porcelain"), "the change is not in the working tree"
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "the change")
    assert git(repo, "rev-parse", "HEAD^{tree}") == tree


def test_a_tree_changed_during_the_run_writes_none(repo):
    edit(repo, "jjcad/core/shapes.py", "def area():\n    return 1  # before\n")
    tree = gate.tree_id(repo)
    runner = FakeRunner(ok=True, during=lambda: edit(repo, "jjcad/core/names.py", "def name():\n    return 'edited during the run'\n"))
    assert gate.full(repo, runner=runner, wait=NO_WAIT, pointer=lambda: None, desktop=NO_DESKTOP) == 1
    assert gate.read_record(repo, tree) == {}, "a run whose tree changed wrote a record"
    assert gate.read_record(repo, gate.tree_id(repo)) == {}


def test_every_level_run_passing_or_not_is_logged_with_its_level_and_minutes(repo):
    edit(repo, "jjcad/core/shapes.py", "def area():\n    return 1  # logged\n")
    assert gate.full(repo, runner=FakeRunner(ok=True), wait=NO_WAIT, pointer=lambda: None, desktop=NO_DESKTOP) == 0
    assert gate.quick(repo, base="HEAD", wait=NO_WAIT, runner=FakeRunner(ok=False), desktop=NO_DESKTOP) == 1
    log = repo / gate.RUNS_LOG
    assert log.is_file(), "no gate run was logged"
    runs = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    assert [(r["level"], r["ok"], r["count"]) for r in runs] == [("full", True, 3), ("quick", False, 2)]
    assert runs[1]["note"] == "1 failed, 2 passed in 1.00s"
    assert all(isinstance(r["minutes"], float) and r["end"] for r in runs) and len({r["run"] for r in runs}) == 2
    assert git(repo, "status", "--porcelain") == "M jjcad/core/shapes.py", "the run log is not git-ignored"


class DesktopRecorder:
    """A stand-in for the desktop lock that records who took it and whether it is held."""

    def __init__(self):
        self.purposes, self.held = [], False

    def __call__(self, purpose):
        @contextmanager
        def lock():
            self.purposes.append(purpose)
            self.held = True
            try:
                yield
            finally:
                self.held = False

        return lock()


def test_a_level_holds_the_run_lock_and_full_the_desktop_lock_while_the_suite_runs(repo):
    desktop, seen = DesktopRecorder(), []

    def during():
        lock = json.loads((repo / ".gate" / "run.lock").read_text(encoding="utf-8"))
        seen.append((lock["level"], lock["pid"], desktop.held))

    assert gate.full(repo, runner=FakeRunner(during=during), wait=NO_WAIT, pointer=lambda: None, desktop=desktop) == 0
    edit(repo, "jjcad/core/shapes.py", "def area():\n    return 1  # quick\n")
    assert gate.quick(repo, base="HEAD", wait=NO_WAIT, runner=FakeRunner(during=during), desktop=desktop) == 0
    assert seen == [("full", os.getpid(), True), ("quick", os.getpid(), False)], seen
    assert desktop.purposes == ["gate.py full"]
    assert not (repo / ".gate" / "run.lock").exists(), "the run lock was left behind"


@pytest.mark.parametrize("level", ["full", "screen"])
def test_a_level_that_shows_windows_starts_after_the_idle_input_wait_and_holds_its_tests_on_dwayne_here(repo, capsys, level):
    """Decision 215 (item M-H): the 30-second countdown became the idle-input wait, inside both locks and before the
    suite and the pointer's first reading; the suite runs with the plugin that holds each test while
    ``.gate/dwayne-here`` is there; the level says how long it waited."""
    desktop, order = DesktopRecorder(), []

    def wait(at):
        order.append(("wait", at, desktop.held, (repo / ".gate" / "run.lock").exists()))
        return 150.0

    runner = FakeRunner(during=lambda: order.append(("suite",)))
    pointer = lambda: order.append(("pointer",))  # noqa: E731
    assert getattr(gate, level)(repo, runner=runner, wait=wait, pointer=pointer, desktop=desktop) == 0
    assert order == [("wait", repo, True, True), ("pointer",), ("suite",), ("pointer",)], order
    args = runner.calls[0]
    assert any(args[i : i + 2] == ["-p", "tools.idle_input"] for i in range(len(args))), args
    assert f"{level}: started once 5 minutes passed with no mouse or keyboard input (decision 215; waited 2.5 min)" in capsys.readouterr().out
    with pytest.raises(SystemExit):  # no option skips or shortens the wait
        gate.main([level, "--countdown", "0"])


def test_a_quick_gate_that_reaches_a_ui_test_waits_for_idle_input_first_and_one_that_reaches_none_does_not(repo, capsys, monkeypatch):
    """Decision 261 (item M-J): ``quick`` waits for decision 215's idle-input check before its pytest run collects a UI
    test (a ``tests/ui`` file in its targets: reached, changed or in the smoke set), inside its run lock, and every run
    of that gate holds its tests on ``.gate/dwayne-here`` (the plugin); a quick gate that reaches no UI test does not
    wait; the change that reaches the whole suite runs the full level with the same wait; no option skips it.
    M-J's review: the wait sits inside the desktop lock, as full's and screen's do, with the pytest run's environment
    built inside it, so the child runs in the gate's lock and never waits on a busy one after the check (major 1);
    the smoke set's UI node ids, the path of every code change's quick gate, wait too (major 2); the run's minutes
    spent waiting are logged apart (major 3)."""
    holder = "JJCAD_DESKTOP_LOCK_HOLDER"
    monkeypatch.delenv(holder, raising=False)  # run inside a real gate, this pytest process names that gate's lock
    order, purposes = [], []

    @contextmanager
    def desktop(purpose):  # stands in for the desktop lock: the holder's name in the environment while held
        purposes.append(purpose)
        before = os.environ.get(holder)
        os.environ[holder] = "gate|test"
        try:
            yield
        finally:
            os.environ.pop(holder, None) if before is None else os.environ.__setitem__(holder, before)

    def wait(at):
        order.append(("wait", at, (repo / ".gate" / "run.lock").exists(), os.environ.get(holder)))
        return 150.0

    class Runner(FakeRunner):
        def __call__(self, repo_, args, env=None):
            order.append(("suite", (env or {}).get(holder)))
            return super().__call__(repo_, args, env)

    def plugin(args):
        return any(args[i : i + 2] == ["-p", "tools.idle_input"] for i in range(len(args)))

    def last_logged():
        return json.loads((repo / ".gate" / "runs.jsonl").read_text(encoding="utf-8").splitlines()[-1])

    edit(repo, "jjcad/core/shapes.py", "def area():\n    return 1  # no ui\n")
    headless = Runner()
    assert gate.quick(repo, base="HEAD", runner=headless, wait=wait, desktop=desktop) == 0
    assert order == [("suite", None)] and purposes == [], f"a quick gate that reaches no UI test waited or took the desktop: {order}, {purposes}"
    assert not plugin(headless.calls[0]), headless.calls[0]
    assert "quick: no UI test reached: no idle-input wait" in capsys.readouterr().out
    assert last_logged().get("waited", 0) == 0

    order.clear()
    (repo / "tests" / "ui").mkdir(parents=True, exist_ok=True)
    edit(repo, "tests/ui/test_window.py", "def test_window():\n    assert True\n")
    edit(repo, "tools/gate_smoke.txt", "# the smoke set\ntests/unit/test_names.py::test_name\ntests/ui/test_window.py::test_window\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "a UI test in the smoke set")
    edit(repo, "jjcad/core/shapes.py", "def area():\n    return 1  # the smoke set's UI test\n")
    smoke = Runner()
    assert gate.quick(repo, base="HEAD", runner=smoke, wait=wait, desktop=desktop) == 0
    assert order == [("wait", repo, True, "gate|test"), ("suite", "gate|test")], order  # inside both locks, the child in the gate's
    assert purposes == ["gate.py quick"] and plugin(smoke.calls[0]), (purposes, smoke.calls)
    assert "quick: started once 5 minutes passed with no mouse or keyboard input (decision 215; waited 2.5 min)" in capsys.readouterr().out
    assert last_logged()["waited"] == 2.5

    order.clear()
    edit(repo, "tests/ui/test_window.py", "def test_window():\n    assert 1\n")
    shown = Runner()
    assert gate.quick(repo, base="HEAD", runner=shown, wait=wait, desktop=desktop) == 0
    assert order == [("wait", repo, True, "gate|test"), ("suite", "gate|test"), ("suite", "gate|test")], order  # then the small screen's
    assert len(shown.calls) == 2 and all(plugin(args) for args in shown.calls), shown.calls

    order.clear()
    whole = Runner()
    assert gate.quick(repo, base="HEAD", runner=whole, select=lambda repo, changed: None, wait=wait, desktop=desktop) == 0
    # the full level, then (item M-R21 (a)) the changed UI test file again at 1024x728, each after the wait in both locks
    assert order[0][:3] == ("wait", repo, True) and order[2][:3] == ("wait", repo, True) and len(order) == 4, order
    assert last_logged()["waited"] == 2.5
    assert [gate.is_ui_target(t) for t in ("tests/ui/a/test_b.py::test_c", "tests\\ui", "tests", "tests/unit/test_x.py", "tests/uix/test_y.py")] == [True, True, True, False, False]
    with pytest.raises(SystemExit):  # no option skips the wait
        gate.main(["quick", "--no-wait"])


@pytest.mark.parametrize(("start", "holds", "told"), [(0.0, (700.0, 700.0), True), (0.0, (500.0, 500.0), False), (300.0, (500.0, 500.0), True)])
def test_a_level_logs_its_start_wait_and_every_per_test_hold_and_says_so_once_their_sum_passes_20_minutes(repo, capsys, monkeypatch, start, holds, told):
    """Item M-R17 (Mr. Hamilton's H5): the idle-input plugin writes each per-test hold to the level's holds file; the
    level logs ``waited`` and ``held`` (each hold by its test) and prints one line once the start wait and the holds sum
    past 20 minutes, a hold ``waited`` never counted being counted; under 20 minutes it prints none. Each hold's length
    comes from the wait's clock, injected here."""
    monkeypatch.delenv(gate.HOLDS_VAR, raising=False)  # run inside a real gate, this process names that gate's holds file
    idle = load("idle_input")
    monkeypatch.setattr(idle, "HERE", repo / ".gate" / "dwayne-here")
    lengths = iter(holds)
    monkeypatch.setattr(idle, "wait_for_quiet", lambda **kwargs: next(lengths))
    tests = ("tests/ui/test_a.py::test_one", "tests/ui/test_b.py::test_two")

    class Held(FakeRunner):
        def __call__(self, repo_, args, env=None):
            monkeypatch.setenv(idle.HOLDS_VAR, (env or {})[gate.HOLDS_VAR])  # the pytest child's environment, as the gate gives it
            idle.HERE.write_text("", encoding="utf-8")
            for name in tests:
                idle.pytest_runtest_setup(SimpleNamespace(nodeid=name))
            return super().__call__(repo_, args, env)

    assert gate.full(repo, runner=Held(), wait=lambda at: start, pointer=lambda: None, desktop=NO_DESKTOP) == 0
    out = capsys.readouterr().out
    entry = json.loads((repo / gate.RUNS_LOG).read_text(encoding="utf-8").splitlines()[-1])
    assert (entry["waited"], entry["held"]) == (round(start / 60, 1), round(sum(holds) / 60, 1)), entry
    assert entry["holds"] == [{"test": name, "minutes": round(seconds / 60, 1)} for name, seconds in zip(tests, holds)], entry
    lines = [line for line in out.splitlines() if gate.WAITS_MARK in line]
    assert len(lines) == (1 if told else 0), lines
    assert entry.get("told", False) is told, entry
    if told:
        whole = (start + sum(holds)) / 60
        assert lines[0].startswith("full: WAITS PAST 20 MINUTES") and f"{whole:.1f} min in all" in lines[0] and "tells Dwayne" in lines[0], lines


def test_the_waits_line_comes_while_the_wait_or_a_hold_still_lasts_once_and_never_again(tmp_path, capsys):
    """Item M-R17: read while the waits last (the gate's clock injected), a start wait not yet ended counts from the
    level's start and a hold not yet ended from its own; the line comes once the sum passes 20 minutes, and never twice."""
    now = [0.0]
    waiting = gate.Waits("quick", None, clock=lambda: now[0])
    now[0] = 1199.0
    assert not waiting.check() and gate.WAITS_MARK not in capsys.readouterr().out
    now[0] = 1201.0
    assert waiting.check() and "the start wait 20.0 min and 0 per-test hold(s)" in capsys.readouterr().out

    holds = tmp_path / "holds.jsonl"
    holds.write_text(json.dumps({"test": "tests/ui/test_a.py::test_one", "start": 1000.0}) + "\n", encoding="utf-8")
    now[0] = 1000.0
    held = gate.Waits("full", holds, clock=lambda: now[0])
    held.started(60.0)
    now[0] = 1000.0 + 1139.0  # 60 s waited and 1,139 s held so far: 1,199 s
    assert not held.check() and gate.WAITS_MARK not in capsys.readouterr().out
    now[0] = 1000.0 + 1141.0
    assert held.check()
    out = capsys.readouterr().out
    assert "1 per-test hold(s) 19.0 min so far, 20.0 min in all" in out, out
    now[0] += 600.0
    assert held.check() and capsys.readouterr().out == "", "the line came twice"


def last_run(repo: Path) -> dict:
    return json.loads((repo / gate.RUNS_LOG).read_text(encoding="utf-8").splitlines()[-1])


def test_the_level_s_watch_prints_the_line_while_a_hold_still_lasts_before_its_tests_end(repo, capsys, monkeypatch):
    """Item M-R17, item-check round 1 (the reviewer's major 1, Mr. Hamilton's row 5): the line comes from the level's
    own watch, read every ``WAITS_EVERY_S`` (shortened here), while a hold still lasts: a hold open 25 minutes is told
    "so far" before the level's tests end, not after, and once."""
    monkeypatch.delenv(gate.HOLDS_VAR, raising=False)  # run inside a real gate, this process names that gate's holds file
    monkeypatch.setattr(gate, "WAITS_EVERY_S", 0.02)
    seen: list[str] = []

    class Holding(FakeRunner):
        def __call__(self, repo_, args, env=None):
            hold = {"test": "tests/ui/test_a.py::test_one", "start": time.time() - 1500.0}  # the plugin's line as a hold starts
            Path((env or {})[gate.HOLDS_VAR]).write_text(json.dumps(hold) + "\n", encoding="utf-8")
            out, deadline = "", time.monotonic() + 10.0
            while gate.WAITS_MARK not in out and time.monotonic() < deadline:
                time.sleep(0.02)
                out += capsys.readouterr().out
            seen.append(out)
            return super().__call__(repo_, args, env)

    assert gate.full(repo, runner=Holding(), wait=NO_WAIT, pointer=lambda: None, desktop=NO_DESKTOP) == 0
    lines = [line for line in seen[0].splitlines() if gate.WAITS_MARK in line]
    assert len(lines) == 1 and "1 per-test hold(s) 25.0 min so far" in lines[0], f"no line while the tests ran: {seen}"
    assert gate.WAITS_MARK not in capsys.readouterr().out, "the line came twice"
    assert last_run(repo)["told"] is True and last_run(repo)["holds"][0]["minutes"] >= 25.0, last_run(repo)


def test_a_quick_gate_that_reaches_a_ui_test_logs_the_holds_of_both_its_runs(repo, capsys, monkeypatch):
    """Item M-R17, item-check round 1 (the reviewer's major 2): a quick gate whose change reaches a UI test names its
    holds file for both its pytest runs, the small screen's too, so both runs' holds are logged, summed and told."""
    monkeypatch.delenv(gate.HOLDS_VAR, raising=False)  # run inside a real gate, this process names that gate's holds file
    idle = load("idle_input")
    monkeypatch.setattr(idle, "HERE", repo / ".gate" / "dwayne-here")
    lengths = iter((400.0, 900.0))
    monkeypatch.setattr(idle, "wait_for_quiet", lambda **kwargs: next(lengths))
    (repo / "tests" / "ui").mkdir(parents=True, exist_ok=True)
    edit(repo, "tests/ui/test_window.py", "def test_window():\n    assert True\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "a UI test")
    edit(repo, "tests/ui/test_window.py", "def test_window():\n    assert 1\n")
    names = ("tests/ui/test_window.py::the_first_run", "tests/ui/test_window.py::the_small_screen_run")
    order = iter(names)

    class Held(FakeRunner):
        def __call__(self, repo_, args, env=None):
            idle.HERE.parent.mkdir(parents=True, exist_ok=True)
            idle.HERE.write_text("", encoding="utf-8")
            with monkeypatch.context() as child:  # the pytest child's environment as the gate gives it, for this call alone:
                if gate.HOLDS_VAR in (env or {}):  # the gate's own process never holds the variable
                    child.setenv(idle.HOLDS_VAR, env[gate.HOLDS_VAR])
                else:
                    child.delenv(idle.HOLDS_VAR, raising=False)
                idle.pytest_runtest_setup(SimpleNamespace(nodeid=next(order)))
            return super().__call__(repo_, args, env)

    runner = Held()
    assert gate.quick(repo, base="HEAD", runner=runner, wait=NO_WAIT, desktop=NO_DESKTOP) == 0
    assert len(runner.calls) == 2, runner.calls
    entry = last_run(repo)
    assert [h["test"] for h in entry.get("holds", [])] == list(names), entry
    assert (entry["held"], entry.get("told")) == (21.7, True), entry
    lines = [line for line in capsys.readouterr().out.splitlines() if gate.WAITS_MARK in line]
    assert len(lines) == 1 and lines[0].startswith("quick: WAITS PAST 20 MINUTES"), lines


def test_the_item_routine_watches_every_gate_for_the_waits_line_and_tells_dwayne():
    """Item M-R17, item-check round 1 (Mr. Hamilton's rows 3 and 4): PP47's 7.3 h hold was in a quick gate, and a session
    learns of a hold only when something wakes it while the gate runs. The item routine's step 1 puts a watch on every
    gate a session runs (setup's, its quick gates, the item's full gate, the hand-off's) for the gate's own mark."""
    text = (REPO / ".claude" / "skills" / "item-done" / "SKILL.md").read_text(encoding="utf-8")
    step_1 = text.split("1. **Ready.**", 1)[1].split("2. **The full gate.**", 1)[0]
    assert f'"{gate.WAITS_MARK}"' in step_1 and "Monitor" in step_1 and "tell Dwayne" in step_1, step_1
    assert all(word in step_1 for word in ("setup's", "quick gates", "full gate", "hand-off's")), step_1


def test_a_holds_file_that_cannot_be_written_or_read_never_stops_a_test_or_a_level(tmp_path, monkeypatch):
    """Item M-R17, item-check round 1's notes (the reviewer's 8, Mr. Hamilton's 10): the log never fails what it logs. The
    plugin's write to a file it cannot open is passed over (the hold itself stands); a line the gate cannot parse is
    skipped; a file another program holds reads as no hold this time."""
    idle = load("idle_input")
    monkeypatch.setenv(idle.HOLDS_VAR, str(tmp_path))  # a folder: no line can be appended to it
    idle.note_hold("tests/ui/test_a.py::test_one", 1000.0)
    holds = tmp_path / "holds.jsonl"
    holds.write_text('{"test": "a", "start": 1000.0, "seconds": "not a number"}\n{"test": "b", "start": 1000.0, "seconds": 60.0}\n', encoding="utf-8")
    assert gate.read_holds(holds, 2000.0) == [("b", 60.0)]

    def held_elsewhere(self, *args, **kwargs):
        raise PermissionError("the file is in use by another program")

    monkeypatch.setattr(gate.Path, "read_text", held_elsewhere)
    assert gate.read_holds(holds, 2000.0) == []


def test_the_change_starts_at_the_branch_s_last_pushed_commit_so_a_commit_answers_for_itself(repo, tmp_path):
    """N2: a commit is pushed by its sha, so a chunk branch has no upstream and the base was the merge base with origin/main:
    every quick gate answered for all the chunk's changes. A pushed branch starts from its last push."""
    git(repo, "config", "user.email", "t@example.com")
    git(repo, "config", "user.name", "T")
    git(repo, "branch", "-M", "work")
    start = git(repo, "rev-parse", "HEAD").strip()
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
    git(repo, "remote", "add", "origin", str(remote))
    git(repo, "push", "-q", "origin", f"{start}:refs/heads/main")  # the chunk's start, on main
    edit(repo, "jjcad/core/names.py", "def name():\n    return 'y'\n")
    git(repo, "commit", "-q", "-am", "first")
    first = git(repo, "rev-parse", "HEAD").strip()
    assert gate.base_of(repo) == start  # never pushed: the merge base with origin/main, as before
    git(repo, "push", "-q", "origin", f"{first}:refs/heads/work")
    edit(repo, "jjcad/core/shapes.py", "def area():\n    return 2\n")
    git(repo, "commit", "-q", "-am", "second")
    assert gate.base_of(repo) == first and gate.changed_files(repo, gate.base_of(repo)) == ["jjcad/core/shapes.py"]


def test_a_moved_file_counts_at_its_old_path_too(repo):
    """N2's review: git follows a rename and lists the new path alone, so a moved module read as a new file with no tests."""
    git(repo, "config", "user.email", "t@example.com")
    git(repo, "config", "user.name", "T")
    git(repo, "mv", "jjcad/core/names.py", "jjcad/core/titles.py")
    assert gate.changed_files(repo, git(repo, "rev-parse", "HEAD").strip()) == ["jjcad/core/names.py", "jjcad/core/titles.py"]


def test_the_full_and_quick_levels_record_what_each_test_file_ran_and_screen_does_not(repo, monkeypatch):
    """Item M-R23: full and a code change's quick record into a file of their own under ``.gate/reach-pending``, never
    into the record (``tools/gate_reach.py`` adopts it once a commit holds the tree); quick's 1024 x 728 rerun and the
    screen level record nothing."""
    monkeypatch.delenv(gate.REACH_VAR, raising=False)  # a real full run sets it for the suite running this test
    seen = []

    def run(root, args, env=None):
        seen.append((list(args), dict(env or {})))
        return FakeRunner()(root, args, env)

    def recorded(level: str) -> bool:
        args, env = seen.pop(0)
        path = Path(env[gate.REACH_VAR]) if gate.REACH_VAR in env else None
        return "tools.gate_reach" in args and path is not None and path.parent == repo / ".gate" / "reach-pending" and path.name.startswith(f"{level}-")

    assert gate.full(repo, runner=run, wait=NO_WAIT, pointer=lambda: None, desktop=lambda _purpose: nullcontext()) == 0
    assert recorded("full")
    assert gate.screen(repo, runner=run, wait=NO_WAIT, pointer=lambda: None, desktop=lambda _purpose: nullcontext()) == 0
    args, env = seen.pop(0)
    assert "tools.gate_reach" not in args and gate.REACH_VAR not in env
    (repo / "tests" / "ui").mkdir()
    edit(repo, "tests/ui/test_view.py", "def test_view():\n    assert True\n")
    assert gate.quick(repo, base="HEAD", wait=NO_WAIT, runner=run, select=lambda repo, changed: [], desktop=NO_DESKTOP) == 0
    assert recorded("quick") and len(seen) == 1  # the rerun at 1024 x 728 is left
    args, env = seen.pop(0)
    assert "tools.gate_reach" not in args and gate.REACH_VAR not in env


def test_a_same_size_edit_with_the_file_s_old_time_is_still_a_new_tree(repo):
    """Item M-R23: the tree id reads every file again. Built from a copy of the index, git trusted a file whose size and
    time matched its entry (Git for Windows compares whole seconds), so an edit of the same size in the second the
    index was written read as HEAD's tree, and a renewal of the edit would have been adopted at HEAD."""
    path = repo / "jjcad" / "core" / "shapes.py"
    git(repo, "config", "core.trustctime", "false")  # the change time, which no call can set back, out of git's comparison
    old = path.stat().st_mtime_ns - 10 * 10**9  # an entry older than the index is trusted by its time (a newer one is "racily clean")
    os.utime(path, ns=(old, old))
    git(repo, "add", "jjcad/core/shapes.py")  # the index's entry takes that time
    size, head = path.stat().st_size, git(repo, "rev-parse", "HEAD^{tree}")
    edit(repo, "jjcad/core/shapes.py", "def area():\n    return 2\n")  # "return 1" before: the same size
    os.utime(path, ns=(old, old))
    assert path.stat().st_size == size and git(repo, "show", "HEAD:jjcad/core/shapes.py") != path.read_text(encoding="utf-8").strip()
    assert gate.tree_id(repo) != head
    assert gate.changed_files(repo, "HEAD") == ["jjcad/core/shapes.py"]  # item-check round 1, the reviewer's note 17: the change list too


def test_a_passed_level_keeps_its_recording_as_a_renewal_of_its_tree_and_a_failed_one_drops_it(repo, monkeypatch, capsys):
    """Item M-R23 (Mr. Hamilton's H4): a passed quick's recording is kept with the tree it tested and the files it ran
    whole (its reached and changed test files; a smoke node or the one-seed random-order run is a part); it waits for a
    commit of that tree. A failed level's is removed."""
    monkeypatch.delenv(gate.REACH_VAR, raising=False)

    def recording(ok: bool):
        def run(root, args, env=None):
            if env and gate.REACH_VAR in env:
                path = Path(env[gate.REACH_VAR])
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps({"head": "", "files": ["tests/unit/test_shapes.py"], "seconds": {}, "spawned": [], "functions": {}}), encoding="utf-8")
            return FakeRunner(ok)(root, args, env)

        return run

    pending = repo / ".gate" / "reach-pending"
    edit(repo, "jjcad/core/shapes.py", "def area():\n    return 30\n")
    tree = gate.tree_id(repo)
    assert gate.quick(repo, base="HEAD", wait=NO_WAIT, runner=recording(True), select=lambda repo, changed: ["tests/unit/test_shapes.py"], desktop=NO_DESKTOP) == 0
    kept = list(pending.glob("quick-*.json"))
    data = json.loads(kept[0].read_text(encoding="utf-8")) if len(kept) == 1 else {}
    assert data.get("tree") == tree and data.get("level") == "quick" and data.get("whole") == ["tests/unit/test_shapes.py"], kept
    assert "waits for a commit of that tree" in capsys.readouterr().out
    assert gate.quick(repo, base="HEAD", wait=NO_WAIT, runner=recording(False), select=lambda repo, changed: ["tests/unit/test_shapes.py"], desktop=NO_DESKTOP) == 1
    assert list(pending.glob("quick-*.json")) == kept


def test_every_level_that_runs_tests_keeps_each_tests_durations_and_prints_the_20_slowest(repo, monkeypatch):
    """Item M-R8 (decision 326): full, screen and both of a code change's quick runs pass pytest's ``--durations=20``
    (its report printed with the run) and the durations plugin, which keeps every test's set-up, call and teardown
    seconds in its own file under ``.gate/durations``; a docs-only quick runs only the KB test, with neither."""
    monkeypatch.delenv(gate.DURATIONS_VAR, raising=False)  # a real gate run sets it for the suite running this test
    seen = []

    def run(root, args, env=None):
        seen.append((list(args), dict(env or {})))
        return FakeRunner()(root, args, env)

    assert gate.full(repo, runner=run, wait=NO_WAIT, pointer=lambda: None, desktop=NO_DESKTOP) == 0
    assert gate.screen(repo, runner=run, wait=NO_WAIT, pointer=lambda: None, desktop=NO_DESKTOP) == 0
    (repo / "tests" / "ui").mkdir()
    edit(repo, "tests/ui/test_view.py", "def test_view():\n    assert True\n")
    assert gate.quick(repo, base="HEAD", wait=NO_WAIT, runner=run, select=lambda repo, changed: [], desktop=NO_DESKTOP) == 0
    assert len(seen) == 4, seen
    paths = []
    for args, env in seen:
        assert "--durations=20" in args and "tools.gate_durations" in args, args
        paths.append(Path(env[gate.DURATIONS_VAR]))
    assert all(p.parent == repo / ".gate" / "durations" and p.suffix == ".json" for p in paths), paths
    assert [p.name.split("-")[0] for p in paths] == ["full", "screen", "quick", "quick"], paths
    assert len(set(paths)) == 4, "two runs would write one file"
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "the ui test")
    edit(repo, "docs/notes.md", "# Notes\n\nmore\n")
    seen.clear()
    assert gate.quick(repo, base="HEAD", wait=NO_WAIT, runner=run, desktop=NO_DESKTOP) == 0
    assert seen and all("--durations=20" not in args and gate.DURATIONS_VAR not in env for args, env in seen), seen


def test_a_character_the_output_s_code_page_lacks_never_stops_a_level():
    """N2's fifth planted fault: a failed ``approx`` prints a character the code page lacks, and a level writing to a file in the Windows code page died
    there, with no summary, no result and no line in the log."""
    import io

    stream = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
    with pytest.raises(UnicodeEncodeError):
        stream.write("a \u2248 b")
        stream.flush()
    stream = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
    gate.keep_printing(stream)
    stream.write("a \u2248 b")
    stream.flush()
    assert stream.buffer.getvalue() == b"a ? b"


def test_pytests_summary_is_read_with_or_without_its_borders_and_a_skip_fails_the_level():
    bordered = gate.outcome_of("tests/unit/test_a.py ..\n==================== 1543 passed in 414.02s (0:06:54) ====================\n", 0, 9.0)
    assert bordered.ok and bordered.counts == {"passed": 1543} and bordered.seconds == 414.02
    quiet = gate.outcome_of("..........\n81 passed in 27.38s\n", 0, 28.7)
    assert quiet.ok and quiet.counts == {"passed": 81} and quiet.seconds == 27.38, quiet
    skipped = gate.outcome_of("..s.\n3 passed, 1 skipped in 2.10s\n", 0, 2.5)
    assert not skipped.ok and skipped.counts == {"passed": 3, "skipped": 1}, skipped
    assert not gate.outcome_of("no summary here\n", 0, 1.0).ok, "a run with no summary line passed"


NEW_VIEW = "SKIPPED [1] tests\\ui\\golden.py:210: NEW-VIEW {name}: no approved golden; candidate written to golden_pending/{name}\n"


def test_a_new_view_golden_skip_the_gate_names_passes_and_any_other_skip_still_fails():
    """Chunk 6 item T2 (decision 108): a golden test with no approved golden is skipped as NEW-VIEW; the level passes
    and lists it by name. Every other skip still fails the level."""
    text = "..ss\n" + NEW_VIEW.format(name="part_home") + NEW_VIEW.format(name="sketch_text") + "2 passed, 2 skipped in 3.10s\n"
    outcome = gate.outcome_of(text, 0, 3.5)
    assert outcome.ok and outcome.new_view == ("part_home", "sketch_text"), outcome
    assert gate.new_view_note("full", [outcome]) == ["full: NEW-VIEW, no approved golden yet (2, listed by name; decision 108): part_home, sketch_text"]
    other = "..ss\n" + NEW_VIEW.format(name="part_home") + "SKIPPED [1] tests\\ui\\test_x.py:9: no display\n2 passed, 2 skipped in 3.10s\n"
    assert not gate.outcome_of(other, 0, 3.5).ok, "a skip that is not NEW-VIEW passed the level"
    unnamed = "..s\nSKIPPED [1] tests\\ui\\test_x.py:9: something NEW-VIEW-like\n2 passed, 1 skipped in 3.10s\n"
    assert not gate.outcome_of(unnamed, 0, 3.5).ok, "a skip whose reason only mentions NEW-VIEW passed the level"
    elsewhere = "..s\nSKIPPED [1] tests\\ui\\test_x.py:9: NEW-VIEW part_home: no approved golden\n2 passed, 1 skipped in 3.10s\n"
    assert not gate.outcome_of(elsewhere, 0, 3.5).ok, "a NEW-VIEW reason from outside tests/ui/golden.py passed the level"


def test_a_level_that_collected_goldens_prints_their_summary():
    """B1's "once T2 exists, the golden summary": collected, deselected and why, NEW-VIEW, compared, failed by name."""
    text = ("golden tests: 18 collected, 0 deselected\n..F\n" + NEW_VIEW.format(name="part_home")
            + "FAILED tests/ui/golden/test_goldens_sketch.py::test_sketch_text - Failed: golden sketch_text differs\n1 failed, 2 passed, 1 skipped in 3.10s\n")
    outcome = gate.outcome_of(text, 1, 3.5)
    assert gate.golden_note("full", [outcome]) == ["full: goldens: 18 collected, 0 deselected, 1 NEW-VIEW, 17 compared (1 failed: test_sketch_text)"]
    runner = gate.outcome_of("golden tests: 18 collected, 18 deselected: this machine's renderer 'llvmpipe' is a software renderer\n3 passed in 1.00s\n", 0, 1.0)
    assert gate.golden_note("full", [runner]) == ["full: goldens: 18 collected, 18 deselected, 0 NEW-VIEW, 0 compared; deselected because this machine's renderer 'llvmpipe' is a software renderer"]
    assert gate.golden_note("full", [gate.outcome_of("3 passed in 1.00s\n", 0, 1.0)]) == []
    erred = gate.outcome_of("golden tests: 2 collected, 0 deselected\nERROR tests/ui/golden/test_goldens_part.py::test_part_home - boom\n1 passed, 1 error in 1.00s\n", 1, 1.0)
    assert gate.golden_note("full", [erred]) == ["full: goldens: 2 collected, 0 deselected, 0 NEW-VIEW, 2 compared (1 failed: test_part_home)"]
    twice = gate.outcome_of(  # failed in its body and in its teardown: named once (T2's third review, decision 125)
        "golden tests: 2 collected, 0 deselected\nFAILED tests/ui/golden/test_goldens_part.py::test_part_home - differs\n"
        "ERROR tests/ui/golden/test_goldens_part.py::test_part_home - teardown\n1 failed, 1 passed, 1 error in 1.00s\n", 1, 1.0)
    assert gate.golden_note("full", [twice]) == ["full: goldens: 2 collected, 0 deselected, 0 NEW-VIEW, 2 compared (1 failed: test_part_home)"]


def test_every_level_asks_pytest_for_the_failed_errored_and_skipped_lines_the_gate_reads(repo):
    """T2's second review: the golden summary names failures from pytest's FAILED and ERROR lines and NEW-VIEW from its
    skip lines, so each level's pytest command asks for all three (-rfEs; a bare -rs drops pytest's default -rfE):
    full, screen and both of quick's calls, the reachable tests and a changed UI test again at 1024 x 728 (T2's third
    review, decision 125)."""
    assert set("fEs") <= set(gate.REPORT[2:]) and gate.REPORT.startswith("-r")
    runner = FakeRunner()
    gate.full(repo, runner=runner, wait=NO_WAIT, pointer=lambda: None, desktop=NO_DESKTOP)
    gate.screen(repo, runner=runner, wait=NO_WAIT, pointer=lambda: None, desktop=NO_DESKTOP)
    (repo / "tests" / "ui").mkdir()
    edit(repo, "tests/ui/test_view.py", "def test_view():\n    assert True\n")
    assert gate.quick(repo, base="HEAD", wait=NO_WAIT, runner=runner, select=lambda repo, changed: [], desktop=NO_DESKTOP) == 0
    assert len(runner.calls) == 4 and "tests/ui/test_view.py" in runner.calls[3], runner.calls
    assert all(gate.REPORT in call and "-rs" not in call for call in runner.calls), runner.calls


def test_a_quicks_runs_jsonl_entry_holds_its_reach_notes(repo):
    """Item M-R16 (a): each quick gate's reach notes go into its ``.gate/runs.jsonl`` entry, the cut line's N and M (and
    its minutes) as numbers where it gives them, a fallback line as it reads."""
    edit(repo, "jjcad/core/shapes.py", "def area():\n    return 1  # no record yet\n")
    assert gate.quick(repo, base="HEAD", wait=NO_WAIT, runner=FakeRunner(), desktop=NO_DESKTOP) == 0
    entry = json.loads((repo / gate.RUNS_LOG).read_text(encoding="utf-8").splitlines()[-1])
    assert entry["reach"]["cut"] is None and len(entry["reach"]["notes"]) == 1, entry
    assert entry["reach"]["notes"][0].startswith("quick: no reach record yet") and "the import map's list stands" in entry["reach"]["notes"][0]
    first = git(repo, "rev-parse", "HEAD")
    edit(repo, "docs/notes.md", "# Notes, a later commit\n")
    git(repo, "add", "docs/notes.md")  # the record's commit behind HEAD, the code change still in the working tree
    git(repo, "commit", "-q", "-m", "later")
    record = {
        "head": first,
        "files": ["tests/unit/test_shapes.py", "tests/unit/test_names.py"],
        "seconds": {"tests/unit/test_shapes.py": 90.0, "tests/unit/test_names.py": 30.0},
        "functions": {"jjcad/core/shapes.py::area": ["tests/unit/test_shapes.py"], "jjcad/core/names.py::name": ["tests/unit/test_names.py"]},
    }
    (repo / ".gate" / "reach.json").write_text(json.dumps(record), encoding="utf-8")
    # item-check rows 7 and 12: the import map reaches both test files (both modules changed); the record shows only
    # test_shapes running what changed (names.py's edit is a comment), so the cut drops one: N and M differ
    edit(repo, "jjcad/core/shapes.py", "def area():\n    return 2\n")
    edit(repo, "jjcad/core/names.py", "def name():\n    return 'x'  # a comment\n")
    assert gate.quick(repo, base="HEAD", wait=NO_WAIT, runner=FakeRunner(), desktop=NO_DESKTOP) == 0
    entry = json.loads((repo / gate.RUNS_LOG).read_text(encoding="utf-8").splitlines()[-1])
    cut, line = entry["reach"]["cut"], entry["reach"]["notes"][0]
    assert cut == {"from": 2, "to": 1, "minutes": 1.5, "of_minutes": 2.0}, entry
    assert line == (
        f"quick: the reach record of {first[:7]} cuts the import map's {cut['from']} test file(s) to {cut['to']} "
        f"(about {cut['minutes']:.1f} of {cut['of_minutes']:.1f} min)"
    ), entry
    assert entry["reach"]["dropped"] == ["tests/unit/test_names.py"], entry  # item M-R23: what the cut left out, kept to trace a miss


def test_a_quick_that_runs_the_full_level_runs_the_checks_only_quick_runs_and_names_them_in_the_full_record(repo, capsys):
    """Item M-R21 (a), S266 (9): a quick that reaches the whole suite runs the static checks, the full level, then the
    checks only quick runs beside its tests (kb_gen --check and --refs, the changed UI test files again at 1024x728),
    each named with its result in the full record's ``stands_for_quick`` with the base; a failed one fails the quick and
    leaves the full record standing for no quick."""
    (repo / "tests" / "ui").mkdir(parents=True, exist_ok=True)
    edit(repo, "tests/ui/test_window.py", "def test_window():\n    assert True\n")
    tree = gate.tree_id(repo)
    runner = FakeRunner()
    assert gate.quick(repo, base="HEAD", wait=NO_WAIT, runner=runner, select=lambda repo, changed: None, desktop=NO_DESKTOP) == 0
    assert len(runner.calls) == 2 and runner.calls[1][0] == "tests/ui/test_window.py", runner.calls
    stand = gate.read_record(repo, tree)["levels"]["full"]["stands_for_quick"]
    assert stand["base"] == "HEAD" and list(stand["checks"]) == list(gate.QUICK_CHECKS), stand
    assert stand["checks"]["1024x728 rerun"] == "passed: 1 changed UI test file(s) at JJCAD_TEST_SCREEN=1024x728: 3 passed in 1.00s", stand
    assert all(value.startswith("passed") for value in stand["checks"].values()), stand
    assert "quick: the full level's record stands for quick" in capsys.readouterr().out
    # with no changed UI test file the rerun is named as none
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "a UI test")
    edit(repo, "jjcad/core/shapes.py", "def area():\n    return 1  # the whole suite\n")
    tree = gate.tree_id(repo)
    assert gate.quick(repo, base="HEAD", wait=NO_WAIT, runner=FakeRunner(), select=lambda repo, changed: None, desktop=NO_DESKTOP) == 0
    assert gate.read_record(repo, tree)["levels"]["full"]["stands_for_quick"]["checks"]["1024x728 rerun"] == "none: no changed UI test file"
    # a stale KB block fails the quick after the full level: its record stands for no quick
    edit(repo, "tools/kb_gen.py", "import sys\nprint('stale: docs/kb/x.md: a block')\nsys.exit(1)\n")
    tree = gate.tree_id(repo)
    assert gate.quick(repo, base="HEAD", wait=NO_WAIT, runner=FakeRunner(), select=lambda repo, changed: None, desktop=NO_DESKTOP) == 1
    full = gate.read_record(repo, tree)["levels"]["full"]
    assert "stands_for_quick" not in full, full
    assert "quick: FAILED (kb_gen --check; kb_gen --refs): the full level's record stands for no quick." in capsys.readouterr().out


def test_a_quick_that_runs_the_full_level_keeps_its_reach_in_the_full_line_and_no_later_level_carries_it(repo, monkeypatch):
    """Item M-R16 (a), item-check rows 3 and 7: a change that reaches the whole suite through the real selection runs the
    full level, whose runs.jsonl line (asked quick) keeps the quick's reach with `whole_suite`; a level run after it in the
    same process keeps none."""
    edit(repo, "tests/conftest.py", "# reaches the whole suite\n")
    monkeypatch.setattr(gate, "ASKED", ["quick"])  # as main() sets it for `gate.py quick`
    assert gate.quick(repo, base="HEAD", wait=NO_WAIT, runner=FakeRunner(), desktop=NO_DESKTOP) == 0
    entry = json.loads((repo / gate.RUNS_LOG).read_text(encoding="utf-8").splitlines()[-1])
    assert (entry["level"], entry["asked"]) == ("full", "quick") and entry["reach"]["whole_suite"] is True, entry
    assert entry["reach"]["notes"] and entry["reach"]["notes"][0].startswith("quick: no reach record yet"), entry
    assert gate.screen(repo, runner=FakeRunner(), wait=NO_WAIT, pointer=lambda: None, desktop=NO_DESKTOP) == 0
    entry = json.loads((repo / gate.RUNS_LOG).read_text(encoding="utf-8").splitlines()[-1])
    assert entry["level"] == "screen" and "reach" not in entry, entry
