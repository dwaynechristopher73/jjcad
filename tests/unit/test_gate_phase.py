"""The changed and recently red tests first (Phase 2.5 item M-R26; decisions 549 and 559 (c), Mr. Hamilton's H3):
``tools/gate.py``'s full and quick levels on a throwaway git repository whose tests really run, with the gate's own plugins
of this working tree copied in (``tools/gate_phase.py`` among them): a red phase one stops the level and says so in its log
line, a green one is followed by every other selected test once, and a stopped level's count is never a pass's.

The phase plan's reading of the log and of a level's selection, the tier's reading of a stopped level and the detector are
checked here too, with no pytest run."""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
from contextlib import nullcontext
from datetime import datetime, timedelta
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


gate = load("gate")
gate_phase = load("gate_phase")
gate_tier = load("gate_tier")
items = load("items")
verify_report = load("verify_report")

PLUGINS = (
    "tools/gate_phase.py",
    "tools/gate_durations.py",
    "tools/gate_reach.py",
    "tools/idle_input.py",
    "tools/memory_ceiling.py",
    "tools/spikes/canvas_grab/trace_diag.py",
)
# Each test notes its run in a file of its own: its name, when it began and its process, so a test run twice leaves two.
NOTES = """import os, time, uuid
from pathlib import Path

RAN = Path(__file__).resolve().parents[1] / ".gate" / "ran"


def note(name):
    RAN.mkdir(parents=True, exist_ok=True)
    (RAN / f"{name}.{uuid.uuid4().hex}").write_text(f"{time.time_ns()} {os.getpid()}", encoding="utf-8")
    time.sleep(0.02)
"""
CONFTEST = """import pytest


def pytest_configure(config):
    from tools import memory_ceiling

    if not config.pluginmanager.is_registered(memory_ceiling):
        config.pluginmanager.register(memory_ceiling, "memory_ceiling")
    for line in ("timing: judges a wall-clock time", "ui: shows a window"):
        config.addinivalue_line("markers", line)


def pytest_collection_modifyitems(items):
    for item in items:
        if item.path.parent.name == "ui":
            item.add_marker(pytest.mark.ui)
"""
MANY = """import pytest
from tests.notes import note


@pytest.mark.timing
def test_clock():
    note("clock")


@pytest.mark.parametrize("n", range(4))
def test_part(n):
    note(f"part{n}")
"""
OTHER = "from tests.notes import note\n\n\ndef test_other():\n    note('other')\n\n\ndef test_other_two():\n    note('other_two')\n"
WINDOW = "from tests.notes import note\n\n\ndef test_window():\n    note('window')\n\n\ndef test_window_two():\n    note('window_two')\n"
MANY_FILE, OTHER_FILE, WINDOW_FILE = "tests/unit/test_many.py", "tests/unit/test_other.py", "tests/ui/test_window.py"
FILES = {
    "jjcad/__init__.py": "",
    "pytest.ini": "[pytest]\ntestpaths = tests\naddopts = --basetemp=.pytest_tmp\n",
    "tests/__init__.py": "",
    "tests/conftest.py": CONFTEST,
    "tests/notes.py": NOTES,
    "tests/unit/__init__.py": "",
    MANY_FILE: MANY,
    OTHER_FILE: OTHER,
    "tests/ui/__init__.py": "",
    WINDOW_FILE: WINDOW,
    "tools/gate_smoke.txt": "# no smoke test\n",
    "tools/gate_tree_readers.txt": "",
    "tools/kb_gen.py": "import sys\nprint('1 file(s) checked, every generated block is fresh.')\nsys.exit(0)\n",
    "tools/static_checks.py": "import sys\nprint('static checks: passed')\nsys.exit(0)\n",
    ".gitignore": ".gate/\n.pytest_tmp/\n.pytest_cache/\n__pycache__/\n",
}
EVERY = ["clock", "part0", "part1", "part2", "part3", "other", "other_two", "window", "window_two"]


def git(repo: Path, *args: str) -> str:
    identity = ["-c", "user.name=gate test", "-c", "user.email=gate@example.com", "-c", "core.autocrlf=false"]
    return subprocess.run(["git", *identity, *args], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


def write(repo: Path, rel: str, text: str) -> None:
    (repo / rel).parent.mkdir(parents=True, exist_ok=True)
    (repo / rel).write_text(text, encoding="utf-8", newline="\n")


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """The made repository, its gate's headless tests in one process of their own (two workers in the test that says so)."""
    root = tmp_path / "repo"
    for rel, text in FILES.items():
        write(root, rel, text)
    for rel in PLUGINS:
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / rel, root / rel)
    git(root, "init", "-q")
    git(root, "config", "core.autocrlf", "false")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "start")
    monkeypatch.setenv(gate.WORKERS_VAR, "1")
    return root


def full(repo: Path, **kwargs) -> int:
    return gate.full(repo, **{"wait": lambda _repo: 0.0, "pointer": lambda: None, "desktop": lambda _purpose: nullcontext(), **kwargs})


def quick(repo: Path, **kwargs) -> int:
    reached = [MANY_FILE, OTHER_FILE, WINDOW_FILE]
    ours = {"base": "HEAD", "select": lambda _repo, _changed: reached, "wait": lambda _repo: 0.0, "desktop": lambda _purpose: nullcontext()}
    return gate.quick(repo, **{**ours, **kwargs})


def ran(repo: Path) -> dict[str, list[int]]:
    """Each test that ran, with when each of its runs began."""
    out: dict[str, list[int]] = {}
    for path in (repo / ".gate" / "ran").glob("*"):
        out.setdefault(path.name.split(".", 1)[0], []).append(int(path.read_text(encoding="utf-8").split()[0]))
    return out


def last_run(repo: Path) -> dict:
    return json.loads((repo / ".gate" / "runs.jsonl").read_text(encoding="utf-8").splitlines()[-1])


def log_red(repo: Path, *tests: str, hours: float = 1.0) -> None:
    """A failed gate level of this PC that ended ``hours`` ago, naming ``tests``."""
    end = datetime.now() - timedelta(hours=hours)
    path = repo / ".gate" / "runs.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    entry = {"run": f"red-{hours}", "level": "quick", "ok": False, "count": 0, "seconds": 0.0, "end": f"{end:%Y-%m-%d %H:%M}", "failed": list(tests)}
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(entry) + "\n")


# ---------------------------------------------------------------------------- a red phase one stops the level
@pytest.mark.parametrize("level", [full, quick])
def test_a_failing_changed_test_stops_the_level_after_phase_one_and_logs_it(repo, capsys, level):
    """Mr. Hamilton's H3, the part that binds: "A run stopped after phase one logs 'phase one failed; the rest not run' in
    `runs.jsonl`." Nothing else selected runs; the files it did not run whole are named for the tier's detector."""
    write(repo, "tests/unit/test_new.py", "def test_new():\n    assert 1 == 2\n")
    assert level(repo) == 1
    out = capsys.readouterr().out
    assert ran(repo) == {}, f"a selected test ran after a red phase one: {sorted(ran(repo))}"
    line = last_run(repo)
    assert gate_phase.STOPPED in line["note"] and line["stopped"] == "phase one", line
    assert line["failed"] == ["tests/unit/test_new.py::test_new"] and line["phase"]["failed_in"] == "one", line
    assert line["not_run"] == sorted([MANY_FILE, OTHER_FILE, WINDOW_FILE]), line["not_run"]
    assert f"FAILED ({gate_phase.STOPPED}: " in out and "selected test file(s) not run whole" in out, out[-3000:]
    assert not list((repo / ".gate" / "records").glob("*.json")), "a stopped level wrote a record"
    assert not list((repo / ".gate" / "phases").glob("*")), "the level's phase files were left behind"


# ---------------------------------------------------------------------------- a green phase one, then every other test once
@pytest.mark.parametrize(("level", "workers"), [(full, "2"), (quick, "1")])
def test_a_green_phase_one_runs_every_other_selected_test_once_and_the_count_is_the_selections(repo, capsys, monkeypatch, level, workers):
    """Phase one: the changed file whole and the recently red tests alone of their files; then the rest, each test once,
    after them, and the level's count the count of the same selection run with no phase one."""
    monkeypatch.setenv(gate.WORKERS_VAR, workers)
    write(repo, "jjcad/__init__.py", "# a change no test file holds, so quick runs its tests\n")
    assert level(repo) == 0, capsys.readouterr().out[-3000:]
    whole = last_run(repo)
    assert whole["phase"] == {"one": None} and sorted(ran(repo)) == sorted(EVERY), whole
    shutil.rmtree(repo / ".gate" / "ran")

    write(repo, MANY_FILE, MANY + "\n# changed\n")
    log_red(repo, f"{OTHER_FILE}::test_other", f"{WINDOW_FILE}::test_window", "tests/unit/test_gone.py::test_gone")
    log_red(repo, f"{OTHER_FILE}::test_other_two", hours=24 * 3 + 1)  # red, but not within the 3 days before
    assert level(repo) == 0, capsys.readouterr().out[-3000:]
    line, spans = last_run(repo), ran(repo)
    assert {name: len(times) for name, times in spans.items()} == dict.fromkeys(EVERY, 1), f"a test ran twice or not at all: {spans}"
    first = ["clock", "part0", "part1", "part2", "part3", "other", "window"]
    assert max(spans[name][0] for name in first) < min(spans[name][0] for name in ("other_two", "window_two")), spans
    assert line["count"] == whole["count"] == len(EVERY), (line, whole)
    assert line["phase"]["one"]["files"] == [MANY_FILE] and line["phase"]["one"]["tests"] == [f"{OTHER_FILE}::test_other", f"{WINDOW_FILE}::test_window"]
    assert line["phase"]["one"]["count"] == len(first) and line["phase"]["failed_in"] is None, line["phase"]
    assert [run["phase"] for run in line["runs"]] == ["one", "one", "two", "two"], line["runs"]
    assert not list((repo / ".gate" / "phases").glob("*")), "the level's phase files were left behind"


def test_phase_two_that_did_not_leave_out_what_phase_one_ran_fails_the_level(repo, capsys, monkeypatch):
    """The two lists are compared: phase two's processes left out exactly what phase one's kept, or the level fails."""
    write(repo, MANY_FILE, MANY + "\n# changed\n")
    real = gate_phase.write_spec

    def wrong(folder, name, phase, plan):  # phase two's rule names one test fewer than phase one ran
        return real(folder, name, phase, plan._replace(files=[], tests=[f"{MANY_FILE}::test_clock"]) if phase == "two" else plan)

    monkeypatch.setattr(gate_phase, "write_spec", wrong)
    assert full(repo) == 1
    out = capsys.readouterr().out
    assert "phase two left out 1 test(s) and phase one ran 5: a test was run twice or not at all (item M-R26)" in out, out[-3000:]
    assert last_run(repo)["phase"]["failed_in"] == "two"


# ---------------------------------------------------------------------------- a stopped level is no pass record
def test_a_stopped_level_is_refused_as_a_pass_record(repo, capsys):
    """Its count is phase one's alone: the level writes no record, a record that says it stopped is refused by the pass,
    the progress log calls the count phase one's, and a report that gives it as a level's count fails its check."""
    write(repo, "tests/unit/test_new.py", "def test_new():\n    assert 1 == 2\n\n\ndef test_fine():\n    pass\n")
    assert full(repo) == 1
    capsys.readouterr()
    line = last_run(repo)
    assert line["count"] == 1 and line["stopped"] == "phase one", line
    runner = lambda command: (0, gate.tree_id(repo) + "\n")  # noqa: E731
    with pytest.raises(items.ItemsError, match="has no `gate.py full` record"):
        items.gate_entry(repo, runner)
    tree = "f" * 40
    record = {"tree": tree, "levels": {"full": {"count": 1, "seconds": 2.0, "head": "a" * 40, "date": "2026-12-12", "stopped": "phase one"}}}
    write(repo, f".gate/records/{tree}.json", json.dumps(record))
    with pytest.raises(items.ItemsError, match="stopped after phase one: its count is phase one's, never the whole count"):
        items.gate_entry(repo, lambda command: (0, tree + "\n"))
    logged = items.gate_line(line)
    assert f"phase one alone: 1 passed in {line['seconds']} s" in logged and gate_phase.STOPPED in logged, logged

    claim = f"| M-R26 | `abc1234` | full: {line['count']} passed in {line['seconds']} s | run 1 (123456789) |"
    rows = verify_report.stopped_rows(claim, repo / ".gate" / "runs.jsonl")
    assert [row.ok for row in rows] == [False] and "which stopped after phase one" in rows[0].detail, rows
    said = f"| M-R26 | full stopped, phase one alone: {line['count']} passed in {line['seconds']} s |"
    assert [row.ok for row in verify_report.stopped_rows(said, repo / ".gate" / "runs.jsonl")] == [True]
    assert verify_report.stopped_rows(claim, repo / ".gate" / "none.jsonl") == [], "a clone has no log: no row"


def test_the_tier_reads_a_file_a_stopped_level_did_not_run_as_not_passed():
    """``gate_tier._passed`` (item M-R24's detector) reads the stopped level's mark: a UI test file it did not run whole has
    not passed there; one phase one ran whole and that did not fail has."""
    entry = {"level": "full", "ok": False, "stopped": "phase one", "failed": ["tests/ui/test_a.py::test_x"], "not_run": ["tests/ui/test_b.py"]}
    assert gate_tier._passed(entry, "tests/ui/test_b.py") is False
    assert gate_tier._passed(entry, "tests/ui/test_c.py") is True
    assert gate_tier._passed(entry, "tests/ui/test_a.py") is False
    assert gate_tier._passed({**{k: v for k, v in entry.items() if k != "not_run"}}, "tests/ui/test_c.py") is False, "a stopped level with no mark"


# ---------------------------------------------------------------------------- the plan, with no pytest run
def test_recently_red_is_a_tests_failure_in_this_pcs_gate_runs_within_the_three_days_before(tmp_path):
    """M-R16 (b)'s definition: by node id; a failure naming its file alone stands for the file; a line torn or too old,
    or a helper's name, is no test."""
    now = datetime(2026, 12, 12, 12, 0)
    lines = [
        {"end": "2026-12-09 11:59", "failed": ["tests/unit/test_old.py::test_old"]},
        {"end": "2026-12-09 12:00", "failed": ["tests\\unit\\test_a.py::test_a[1-2]", "tests/ui/conftest.py::window"]},
        {"end": "2026-12-12 11:00", "ok": False, "failed": ["tests/unit/test_b.py", "tests/unit/test_a.py::test_a[1-2]"]},
        {"end": "2026-12-12 12:01", "failed": ["tests/unit/test_later.py::test_later"]},
    ]
    path = tmp_path / ".gate" / "runs.jsonl"
    path.parent.mkdir()
    path.write_text("\n".join(json.dumps(line) for line in lines) + "\n{torn\n", encoding="utf-8")
    assert gate_phase.recently_red(tmp_path, now) == ["tests/unit/test_a.py::test_a[1-2]", "tests/unit/test_b.py"]


def test_phase_one_holds_only_what_the_levels_selection_holds(tmp_path):
    """A quick's selection is its files and smoke tests; a full's every test file; a screen's those under ``tests/ui``. A
    node id names only that test and its parameters, never a test whose name starts with it."""
    for rel in ("tests/unit/test_a.py", "tests/unit/test_b.py", "tests/ui/test_c.py", "tests/unit/test_d.py"):
        write(tmp_path, rel, "")
    recent = [
        "tests/unit/test_b.py::test_b",
        "tests/ui/test_c.py::test_c",
        "tests/unit/test_d.py::test_one[2]",
        "tests/unit/test_d.py::test_one_more",
        "tests/unit/test_gone.py::test_gone",
        "tests/unit/test_d.py",
    ]
    quick_plan = gate_phase.plan(
        tmp_path, ["tests/unit/test_a.py", "tests/ui/test_c.py", "tests/unit/test_d.py::test_one"], ["tests/unit/test_a.py", "jjcad/x.py"], recent
    )
    assert quick_plan.files == ["tests/unit/test_a.py"]
    assert quick_plan.tests == ["tests/ui/test_c.py::test_c", "tests/unit/test_d.py::test_one[2]"]
    assert quick_plan.targets == ["tests/unit/test_a.py", "tests/ui/test_c.py", "tests/unit/test_d.py::test_one"]
    full_plan = gate_phase.plan(tmp_path, ["tests"], ["tests/unit/test_a.py"], recent)
    assert full_plan.files == ["tests/unit/test_a.py", "tests/unit/test_d.py"] and full_plan.tests == [
        "tests/unit/test_b.py::test_b",
        "tests/ui/test_c.py::test_c",
    ]
    screen_plan = gate_phase.plan(tmp_path, ["tests/ui"], ["tests/unit/test_a.py"], recent)
    assert screen_plan == gate_phase.Plan([], ["tests/ui/test_c.py::test_c"], ["tests/ui/test_c.py"])
    assert not gate_phase.plan(tmp_path, ["tests/ui"], [], []), "no changed or recently red test: no phase one"
    assert gate_phase.not_run(tmp_path, ["tests"], full_plan) == ["tests/ui/test_c.py", "tests/unit/test_b.py"]


def test_the_detector_counts_the_red_levels_that_failed_only_in_phase_two(tmp_path):
    """The item's detector: of the failed levels with their phases logged, those a red phase one stopped, those that failed
    only in phase two and those with no phase one, beside M-R16 (b)'s twelve red runs."""
    now = datetime(2026, 12, 12, 12, 0)
    end = "2026-12-12 10:00"
    lines = [
        {"ok": False, "end": end, "stopped": "phase one", "phase": {"one": {"count": 3}, "failed_in": "one"}, "failed": ["tests/unit/test_a.py::test_a"]},
        {
            "ok": False,
            "end": end,
            "phase": {"one": {"count": 3}, "failed_in": "two"},
            "failed": ["tests/unit/test_b.py::test_b", "tests/unit/test_c.py::test_c"],
        },
        {"ok": False, "end": end, "phase": {"one": None}, "failed": ["tests/unit/test_d.py::test_d"]},
        {"ok": True, "end": end, "phase": {"one": None}},
        {"ok": False, "end": end, "failed": ["tests/unit/test_e.py::test_e"]},  # a level of before the item: no phases
    ]
    path = tmp_path / ".gate" / "runs.jsonl"
    path.parent.mkdir()
    path.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
    said = "\n".join(gate_phase.share(tmp_path, now))
    assert "with the phases logged: 3" in said and "stopped after phase one (a changed or recently red test failed): 1, 1 failing test(s)" in said
    assert "failed only in phase two (phase one passed): 1, 2 failing test(s)" in said and "no phase one" in said and ": 1" in said
    assert "the share that failed only in phase two: 1 of 3 (33 percent)" in said and "8 of 12 red runs" in said
