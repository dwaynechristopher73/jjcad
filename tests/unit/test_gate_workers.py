"""The gate's headless tests across pytest-xdist's workers (Phase 2.5 item M-R25, decision 549 (b)): ``tools/gate.py``'s full
and quick levels on a throwaway git repository whose tests really run, two workers and then one process, with the gate's
own plugins of this working tree copied in (the durations, the reach recorder, the idle-input hold, the memory ceiling, the
trace): the timing and the UI tests after the rest with no other worker left, no test lost between the two runs, and each
plugin's file whole though several processes ran the tests.

The judged gate's workers are in ``test_gate_judged.py``, the ceiling of the run's total in ``test_memory_ceiling.py``, the
merge of the workers' recordings in ``test_gate_reach.py`` and the desktop lock in ``test_locks.py``."""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
import threading
import time
from contextlib import nullcontext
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
PLUGINS = ("tools/gate_durations.py", "tools/gate_reach.py", "tools/idle_input.py", "tools/memory_ceiling.py", "tools/spikes/canvas_grab/trace_diag.py")
# Each test notes, in a file of its own, the process it runs in and which other tests had started and ended by its start. A
# test that runs across workers waits at its start until both workers run one, so the two are seen side by side.
NOTES = """import json, os, time
from contextlib import contextmanager
from pathlib import Path

RAN = Path(__file__).resolve().parents[1] / ".gate" / "ran"


def names(kind):
    return sorted(path.stem for path in RAN.glob(f"*.{kind}"))


@contextmanager
def noted(name, beside=False):
    RAN.mkdir(parents=True, exist_ok=True)
    note = {"pid": os.getpid(), "started": names("start"), "ended": names("json")}
    (RAN / f"{name}.start").write_text(str(os.getpid()), encoding="utf-8")
    end = time.monotonic() + 60
    while beside and len({path.read_text(encoding="utf-8") for path in RAN.glob("*.start")}) < 2 and time.monotonic() < end:
        time.sleep(0.02)
    note["beside"] = sorted(set(names("start")) - set(names("json")) - {name})
    time.sleep(0.2)
    yield
    (RAN / f"{name}.json").write_text(json.dumps(note), encoding="utf-8")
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
# The timing test stands first, so a run that did not put it last would start with it.
MANY = """import pytest
from jjcad import x
from tests.notes import noted


@pytest.mark.timing
def test_clock():
    with noted("clock"):
        assert x.timed() == 0


@pytest.mark.parametrize("n", range(6))
def test_beside(n):
    with noted(f"beside{n}", beside=True):
        assert getattr(x, f"part{n}")() == n
"""
WINDOW = """import pytest
from tests.notes import noted


def test_window():
    with noted("window"):
        pass


@pytest.mark.timing
def test_window_clock():
    with noted("window_clock"):
        pass
"""
FILES = {
    "jjcad/__init__.py": "",
    "jjcad/x.py": "def timed():\n    return 0\n" + "".join(f"\n\ndef part{n}():\n    return {n}\n" for n in range(6)),
    "pytest.ini": "[pytest]\ntestpaths = tests\naddopts = --basetemp=.pytest_tmp\n",
    "tests/__init__.py": "",
    "tests/conftest.py": CONFTEST,
    "tests/notes.py": NOTES,
    "tests/unit/__init__.py": "",
    "tests/unit/test_many.py": MANY,
    "tests/ui/__init__.py": "",
    "tests/ui/test_window.py": WINDOW,
    "tools/gate_smoke.txt": "# no smoke test\n",
    "tools/gate_tree_readers.txt": "",
    "tools/kb_gen.py": "import sys\nprint('1 file(s) checked, every generated block is fresh.')\nsys.exit(0)\n",
    "tools/static_checks.py": "import sys\nprint('static checks: passed')\nsys.exit(0)\n",
    ".gitignore": ".gate/\n.pytest_tmp/\n.pytest_cache/\n__pycache__/\n",
}
BESIDE = [f"beside{n}" for n in range(6)]
ALONE = ["clock", "window", "window_clock"]


def git(repo: Path, *args: str) -> str:
    identity = ["-c", "user.name=gate test", "-c", "user.email=gate@example.com", "-c", "core.autocrlf=false"]
    return subprocess.run(["git", *identity, *args], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """The made repository, its gate asked for two workers."""
    root = tmp_path / "repo"
    for rel, text in FILES.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8", newline="\n")
    for rel in PLUGINS:
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / rel, root / rel)
    git(root, "init", "-q")
    git(root, "config", "core.autocrlf", "false")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "start")
    monkeypatch.setenv(gate.WORKERS_VAR, "2")
    return root


def full(repo: Path, **kwargs) -> int:
    return gate.full(repo, **{"wait": lambda _repo: 0.0, "pointer": lambda: None, "desktop": lambda _purpose: nullcontext(), **kwargs})


def quick(repo: Path, **kwargs) -> int:
    reached = ["tests/ui/test_window.py", "tests/unit/test_many.py"]
    ours = {"base": "HEAD", "select": lambda _repo, _changed: reached, "wait": lambda _repo: 0.0, "desktop": lambda _purpose: nullcontext()}
    return gate.quick(repo, **{**ours, **kwargs})


def ran(repo: Path) -> dict[str, SimpleNamespace]:
    return {path.stem: SimpleNamespace(**json.loads(path.read_text(encoding="utf-8"))) for path in (repo / ".gate" / "ran").glob("*.json")}


def last_run(repo: Path) -> dict:
    return json.loads((repo / ".gate" / "runs.jsonl").read_text(encoding="utf-8").splitlines()[-1])


def files_in(repo: Path, folder: str) -> list[dict]:
    return [json.loads(path.read_text(encoding="utf-8")) for path in sorted((repo / ".gate" / folder).glob("*.json"))]


@pytest.mark.parametrize("level", [full, quick])
def test_a_level_runs_the_headless_tests_across_workers_and_then_the_ui_and_timing_tests_alone(repo, capsys, level):
    """The order the timing tests need (Mr. Hamilton's H2: "timing-marked tests serially after the rest"), and what a
    level keeps of its two runs: one count, every test's durations, one recording of what each test file ran."""
    (repo / "jjcad" / "x.py").write_text(FILES["jjcad/x.py"] + "\n\ndef more():\n    return 1\n", encoding="utf-8", newline="\n")
    assert level(repo) == 0, capsys.readouterr().out
    out, spans = capsys.readouterr().out, ran(repo)
    assert set(spans) == {*BESIDE, *ALONE}
    across = {spans[name].pid for name in BESIDE}
    assert len(across) == 2, spans
    assert any(spans[name].beside for name in BESIDE), f"no two tests ran side by side: {spans}"
    assert all(set(BESIDE) <= set(spans[name].ended) and spans[name].started == spans[name].ended for name in ALONE), (
        f"a timing or UI test ran beside another: {spans}"
    )
    assert "clock" in spans["window"].ended, f"a UI test ran before the headless timing test: {spans}"
    alone = {spans[name].pid for name in ALONE}
    assert len(alone) == 1 and not alone & across, spans
    # one count, and the two runs in the log and in the level's words
    record = json.loads(next((repo / ".gate" / "records").glob("*.json")).read_text(encoding="utf-8"))
    assert [entry["count"] for entry in record["levels"].values()] == [9], record
    assert [(run["workers"], run["count"]) for run in last_run(repo)["runs"]] == [(2, 6), (1, 3)], last_run(repo)
    assert "6 headless test(s) across 2 workers in " in out and "then 3 one at a time in " in out, out[-3000:]
    # the durations: each run's file written once, by its main process, every test in one of them
    kept = [record["tests"] for record in files_in(repo, "durations")]
    assert sorted(len(tests) for tests in kept) == [3, 6], kept
    # the reach: one recording, the test file that both runs and both workers ran holding what each saw
    recordings = files_in(repo, "reach-pending")
    assert len(recordings) == 1, recordings
    functions = recordings[0]["functions"]
    assert all("tests/unit/test_many.py" in functions[f"jjcad/x.py::{name}"] for name in ("timed", *(f"part{n}" for n in range(6)))), functions
    spent = sum(sum(phases.values()) for tests in kept for test, phases in tests.items() if test.startswith("tests/unit/test_many.py"))
    assert recordings[0]["seconds"]["tests/unit/test_many.py"] == pytest.approx(spent, abs=0.05), recordings[0]["seconds"]
    assert not [path for path in (repo / ".gate" / "reach-pending").iterdir() if path.is_dir()], "a worker's part was left behind"


def test_every_worker_holds_its_next_test_while_dwayne_is_there_and_the_time_counts_once(repo, capsys, monkeypatch):
    """Decision 215 and item M-R17 across workers: with ``.gate/dwayne-here`` there, no worker starts a test; the two
    holds are one wait of the level, and the level's output says it, since a worker's own lines go nowhere."""
    plugin = repo / "tools" / "idle_input.py"
    text = plugin.read_text(encoding="utf-8")
    assert text.count("QUIET_S = 300") == 1, "the quiet time's line moved"
    plugin.write_text(text.replace("QUIET_S = 300", "QUIET_S = 0"), encoding="utf-8")
    monkeypatch.setattr(gate, "WAITS_EVERY_S", 0.2)
    here, started = repo / ".gate" / "dwayne-here", []
    here.parent.mkdir(exist_ok=True)
    here.write_text("", encoding="utf-8")

    def leave() -> None:
        end = time.monotonic() + 60
        while len(list((repo / ".gate" / "holds").glob("full-*.gw*.jsonl"))) < 2 and time.monotonic() < end:
            time.sleep(0.05)
        time.sleep(1.5)
        started.extend((repo / ".gate" / "ran").glob("*"))
        here.unlink()

    thread = threading.Thread(target=leave)
    thread.start()
    try:
        code = full(repo)
    finally:
        thread.join()
    out = capsys.readouterr().out
    assert code == 0, out[-3000:]
    assert started == [] and len(ran(repo)) == 9, f"a worker started a test while .gate/dwayne-here was there: {started}"
    own = next(iter((repo / ".gate" / "holds").glob("full-*.gw0.jsonl")))
    holds = gate.read_holds(own.with_name(own.name.replace(".gw0", "")), 0.0)  # each hold has ended: its length is written
    each = [hold for path in (repo / ".gate" / "holds").glob("full-*.gw*.jsonl") for hold in gate.holds_in(path, 0.0)]
    assert len(each) == 2 and len(holds) == 1 and "(and 1 more beside it)" in holds[0][0], (each, holds)
    longest, both = max(seconds for _test, _start, seconds in each), sum(seconds for _test, _start, seconds in each)
    assert longest <= holds[0][1] < both, (each, holds)
    assert out.count("held while .gate/dwayne-here is there") == 1, out[-3000:]


def test_a_test_that_fails_in_a_worker_fails_the_level_by_its_name_and_leaves_its_trace(repo, capsys):
    """A failed headless test is named in the log as in a run of one process, and its trace is in its worker's own log. The
    file is committed, so it is no changed test that a phase one would run first and stop on (item M-R26)."""
    (repo / "tests" / "unit" / "test_broken.py").write_text("def test_broken():\n    assert 1 == 2\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "a broken test")
    assert full(repo) == 1
    out = capsys.readouterr().out
    assert last_run(repo)["failed"] == ["tests/unit/test_broken.py::test_broken"], last_run(repo)
    assert not list((repo / ".gate" / "records").glob("*.json")) and len(ran(repo)) == 9, "the level stopped before its other tests"
    logs = list((repo / ".gate" / "trace").glob("*-gw*.log"))
    assert len(logs) == 1 and "===== tests/unit/test_broken.py::test_broken" in logs[0].read_text(encoding="utf-8"), logs
    assert f"full: trace written: {logs[0]}" in out, out[-3000:]
    assert not files_in(repo, "reach-pending"), "a failed level kept a recording"


ACROSS, SIX_LEFT = ("6 passed in 1.00s", 0), ("3 passed, 6 deselected in 2.00s", 0)


@pytest.mark.parametrize(
    ("runs", "code", "words"),
    [
        ((ACROSS, SIX_LEFT), 0, "9 passed in 3.0 s; record written"),
        ((ACROSS, ("3 passed, 5 deselected in 2.00s", 0)), 1, "the run one at a time left out 5 test(s) and the one across workers ran 6"),
        ((ACROSS, ("3 passed, 7 deselected in 2.00s", 0)), 1, "the run one at a time left out 7 test(s) and the one across workers ran 6"),
        ((ACROSS, ("6 deselected in 2.00s", 5)), 0, "6 passed in 3.0 s; record written"),  # no UI and no timing test
        ((("no tests ran in 1.00s", 5), ("3 passed in 2.00s", 0)), 0, "3 passed in 3.0 s; record written"),
        ((("no tests ran in 1.00s", 5), ("no tests ran in 2.00s", 5)), 1, "FAILED (no tests ran in 1.00s; no tests ran in 2.00s)"),
        ((("1 failed, 5 passed in 1.00s", 1), SIX_LEFT), 1, "FAILED (1 failed, 5 passed in 1.00s)"),
    ],
)
def test_a_level_whose_two_runs_left_a_test_out_fails(repo, capsys, runs, code, words):
    """Nothing falls between the two runs: the second leaves out exactly the tests the first ran, or the level fails."""
    texts = iter(runs)

    def runner(_repo, _args, _env=None):
        text, exit_code = next(texts)
        return gate.outcome_of(text, exit_code, 1.0)

    assert full(repo, runner=runner) == code
    out = capsys.readouterr().out
    assert words in out, out
    assert bool(list((repo / ".gate" / "records").glob("*.json"))) == (code == 0)


def test_the_goldens_a_machine_leaves_out_are_no_lost_test():
    """A golden whose profile is another machine's is deselected in the second run beside the first run's tests."""
    text = "golden tests: 4 collected, 2 deselected: another renderer\n3 passed, 8 deselected in 2.00s"
    outcomes = gate.joined_outcomes([gate.outcome_of("6 passed in 1.00s", 0, 1.0), gate.outcome_of(text, 0, 2.0)])
    assert [outcome.ok for outcome in outcomes] == [True, True], outcomes


@pytest.mark.parametrize(
    ("asked", "threads", "installed", "expected"),
    [("", 24, True, 8), ("", 64, True, 8), ("", 12, True, 4), ("", 4, True, 1), ("", 24, False, 1), ("0", 24, True, 0), ("1", 24, True, 1), ("3", 4, True, 3)],
)
def test_how_many_workers_a_level_takes(monkeypatch, asked, threads, installed, expected):
    """A third of the machine's threads, at most eight; none, the headless tests in one process of their own, where two are
    not to be had, where it is asked for and where pytest-xdist is not installed (the pin's rollback)."""
    monkeypatch.setenv(gate.WORKERS_VAR, asked)
    monkeypatch.setattr(gate.os, "cpu_count", lambda: threads)
    monkeypatch.setattr(gate.importlib.util, "find_spec", lambda name: object() if installed else None)
    assert gate.workers() == expected


def test_serial_makes_the_same_two_runs_with_no_worker_and_none_is_one_run(repo, monkeypatch):
    """``gate.py full --serial``: the runs the item's proof and its detector compare the workers' with, each test in the run
    it has across workers, so only the workers differ. ``JJCAD_GATE_WORKERS=0``: every test in one run, as before the item."""
    calls = []
    monkeypatch.setattr(gate, "REPO", repo)
    with monkeypatch.context() as patched:
        patched.setattr(gate, "full", lambda root, **_kwargs: calls.append((root, gate.workers())) or 0)
        assert gate.main(["full", "--serial"]) == 0 and calls == [(repo, 1)]
    texts = iter((ACROSS, SIX_LEFT))
    calls.clear()
    runs = gate.run_tests(repo, "full", [], list(gate.HEADLESS), [], {}, lambda _repo, args, _env: calls.append(args) or gate.outcome_of(*next(texts), 1.0), [])
    alone = ["tests/unit", "tests/ui", "-m", "ui or timing"]
    assert [args[: args.index("-p")] for args in calls] == [[*gate.HEADLESS, "-m", "not (ui or timing)"], alone], calls
    assert [(run["workers"], run["count"]) for run in runs.entry] == [(1, 6), (1, 3)]
    (repo / "tests" / "test_root.py").write_text("", encoding="utf-8")
    assert gate.ui_last(repo, []) == ["tests/test_root.py", "tests/unit", "tests/ui"]  # a test file beside the folders is no lost one
    monkeypatch.setenv(gate.WORKERS_VAR, "0")
    calls.clear()
    runs = gate.run_tests(
        repo, "full", [], list(gate.HEADLESS), [], {}, lambda _repo, args, _env: calls.append(args) or gate.outcome_of("9 passed in 1.00s", 0, 1.0), []
    )
    assert len(calls) == 1 and "-n" not in calls[0] and "-m" not in calls[0] and runs.entry == [{"workers": 1, "count": 9, "seconds": 1.0}]
