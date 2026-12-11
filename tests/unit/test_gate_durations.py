"""``tools/gate_durations.py`` (item M-R8, decision 326): every test's set-up, call and teardown seconds kept by the gate,
and the report of the slowest tests and files read from that record or from pytest's own ``--durations`` lines in a log."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

REPO = Path(__file__).resolve().parents[2]


def load():
    """A fresh copy of the plugin module, entered in ``sys.modules`` first (KB B14)."""
    spec = importlib.util.spec_from_file_location("gate_durations_under_test", REPO / "tools" / "gate_durations.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["gate_durations_under_test"] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


PHASES = [
    ("tests/ui/test_a.py::test_one", "setup", 2.0),
    ("tests/ui/test_a.py::test_one", "call", 0.5),
    ("tests/ui/test_a.py::test_one", "teardown", 0.25),
    ("tests/ui/test_a.py::test_two", "setup", 0.1),
    ("tests/ui/test_a.py::test_two", "call", 1.0),
    ("tests/ui/test_a.py::test_two", "teardown", 0.05),
    ("tests/unit/test_b.py::test_three", "setup", 0.0),
    ("tests/unit/test_b.py::test_three", "call", 3.0),
    ("tests/unit/test_b.py::test_three", "teardown", 0.0),
]


def test_the_plugin_keeps_each_tests_three_phases_where_the_gate_names(tmp_path, monkeypatch):
    plugin = load()
    path = tmp_path / ".gate" / "durations" / "full-20261116-200000.json"
    monkeypatch.setenv(plugin.ENV_VAR, str(path))
    for nodeid, when, seconds in PHASES:
        plugin.pytest_runtest_logreport(SimpleNamespace(nodeid=nodeid, when=when, duration=seconds))
    plugin.pytest_sessionfinish(SimpleNamespace(), 0)
    record = json.loads(path.read_text(encoding="utf-8"))
    assert record["tests"]["tests/ui/test_a.py::test_one"] == {"setup": 2.0, "call": 0.5, "teardown": 0.25}
    assert record["tests"]["tests/unit/test_b.py::test_three"] == {"setup": 0.0, "call": 3.0, "teardown": 0.0}
    assert record["seconds"] == 6.9 and record["count"] == 3


def test_with_no_path_given_the_plugin_writes_nothing(tmp_path, monkeypatch):
    plugin = load()
    monkeypatch.delenv(plugin.ENV_VAR, raising=False)
    monkeypatch.chdir(tmp_path)
    plugin.pytest_runtest_logreport(SimpleNamespace(nodeid="t.py::t", when="call", duration=1.0))
    plugin.pytest_sessionfinish(SimpleNamespace(), 0)
    assert list(tmp_path.rglob("*")) == []


def test_a_worker_of_a_run_across_workers_leaves_the_file_to_the_main_process(tmp_path, monkeypatch):
    """Item M-R25: the main process hears every worker's reports; a worker writing its own share to the same file would
    leave the last one's."""
    plugin = load()
    path = tmp_path / "full-workers-1.json"
    monkeypatch.setenv(plugin.ENV_VAR, str(path))
    plugin.pytest_runtest_logreport(SimpleNamespace(nodeid="t.py::t", when="call", duration=1.0))
    plugin.pytest_sessionfinish(SimpleNamespace(config=SimpleNamespace(workerinput={"workerid": "gw0"})), 0)
    assert not path.exists()
    plugin.pytest_sessionfinish(SimpleNamespace(config=SimpleNamespace()), 0)
    assert json.loads(path.read_text(encoding="utf-8"))["count"] == 1


def test_the_report_lists_the_slowest_tests_by_their_three_phases_and_the_files_by_their_sum():
    plugin = load()
    record = {"tests": {}}
    for nodeid, when, seconds in PHASES:
        record["tests"].setdefault(nodeid, {})[when] = seconds
    rows = plugin.slowest(record, 2)
    assert [(r.test, r.total, r.setup, r.call, r.teardown) for r in rows] == [
        ("tests/unit/test_b.py::test_three", 3.0, 0.0, 3.0, 0.0),
        ("tests/ui/test_a.py::test_one", 2.75, 2.0, 0.5, 0.25),
    ]
    files = plugin.by_file(record)
    assert [(f.file, f.count, f.total, f.setup) for f in files] == [
        ("tests/ui/test_a.py", 2, 3.9, 2.1),
        ("tests/unit/test_b.py", 1, 3.0, 0.0),
    ]
    text = plugin.report(record, 2)
    assert "tests/unit/test_b.py::test_three" in text and "tests/ui/test_a.py::test_two" not in text.split("by file")[0]


def test_pytests_own_durations_lines_are_read_from_a_log_with_or_without_the_runners_time_stamps():
    """The hosted jobs print pytest's ``--durations`` report in their logs, each line behind the runner's time stamp
    (``gh run view --log`` adds the job and step too); the same record is read from them."""
    plugin = load()
    log = "\n".join(
        [
            "ui (1)\tRun the UI tests\t2026-11-16T21:00:00.1234567Z ============================= slowest 20 durations =============================",
            "ui (1)\tRun the UI tests\t2026-11-16T21:00:00.1234567Z 29.20s call     tests/ui/test_benchmark.py::test_benchmark_navigation_frame_rate",
            "ui (1)\tRun the UI tests\t2026-11-16T21:00:00.1234567Z 2.01s setup    tests/ui/test_benchmark.py::test_benchmark_navigation_frame_rate",
            "12.70s teardown tests/ui/test_redraw_fault.py::test_the_scenarios[a b]",
            "(3 durations < 0.005s hidden.  Use -vv to show these durations.)",
            "3122 passed in 600.00s",
        ]
    )
    record = plugin.from_log(log)
    assert record["tests"] == {
        "tests/ui/test_benchmark.py::test_benchmark_navigation_frame_rate": {"call": 29.2, "setup": 2.01},
        "tests/ui/test_redraw_fault.py::test_the_scenarios[a b]": {"teardown": 12.7},
    }
