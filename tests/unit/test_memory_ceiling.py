"""The memory ceiling on every test process (decision 442, ``tools/memory_ceiling.py``): a test process that asks for
more committed memory than its ceiling stops the run, which ends with one plain sentence naming the test that was
running and the figure, and the gate's outcome says so (``tools/gate.py``'s ``run_pytest``); and the run's processes
together have a ceiling too, so a run across workers is bounded as one process is (item M-R25)."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import sys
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
memory_ceiling = load("memory_ceiling")

# A run of two tests: the first grows to 640 MB, past the test's 300 MB ceiling (bounded, so a run with no ceiling, the
# test's fail-first run, cannot take the machine's memory); the second, if the run went on, leaves a file after 3 s.
GROWS = """
import time
from pathlib import Path


def test_grows_past_the_ceiling():
    kept = []
    for _ in range(20):
        kept.append(bytearray(32 * 2**20))


def test_after_it():
    time.sleep(3)
    Path({marker!r}).write_text("the run went on", encoding="utf-8")
"""


@pytest.mark.skipif(sys.platform != "win32", reason="the ceiling is Windows' until stage C1 (decision 442 (c))")
def test_a_test_process_past_a_small_ceiling_is_stopped_and_named(tmp_path, capsys):
    marker = tmp_path / "after.txt"
    (tmp_path / "test_grows.py").write_text(GROWS.format(marker=str(marker)), encoding="utf-8")
    (tmp_path / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
    env = dict(os.environ, JJCAD_MEMORY_CEILING_MB="300", PYTHONPATH=str(REPO))
    args = ["test_grows.py", "-c", "pytest.ini", "-q", "-p", "no:cacheprovider", "-p", "tools.memory_ceiling", f"--basetemp={tmp_path / 'bt'}"]

    outcome = gate.run_pytest(tmp_path, args, env)

    out = capsys.readouterr().out
    assert "memory ceiling (decision 442): 300 MB of committed memory per test process" in out, out[-2000:]
    assert not outcome.ok and outcome.exit_code == memory_ceiling.EXIT_CODE, (outcome, out[-2000:])
    assert "while test_grows.py::test_grows_past_the_ceiling was running" in outcome.summary, outcome.summary
    assert "the ceiling of 300 MB" in outcome.summary, outcome.summary
    assert outcome.summary in out  # said in the run's own output too
    assert not marker.exists(), "the run went on past the test that passed the ceiling"
    reports = list((tmp_path / ".gate" / "memory-ceiling").glob("gate-*.json"))
    assert len(reports) == 1 and json.loads(reports[0].read_text(encoding="utf-8"))["ceiling_mb"] == 300


# Two tests that two workers run side by side: each waits for the other, then takes 320 MB in steps (bounded, as above), so
# neither passes the ceiling of a process and both together pass the run's.
SHARES = """
import time
from pathlib import Path

HERE = Path({folder!r})


def grow(own, other):
    (HERE / own).write_text("", encoding="utf-8")
    end = time.monotonic() + 30
    while not (HERE / other).exists() and time.monotonic() < end:
        time.sleep(0.02)
    kept = []
    for _ in range(10):
        kept.append(bytearray(32 * 2**20))
        time.sleep(0.05)
    time.sleep(1)


def test_one():
    grow("one", "two")


def test_first_after():
    (HERE / "after").write_text("the run went on", encoding="utf-8")


def test_two():
    grow("two", "one")


def test_second_after():
    (HERE / "after").write_text("the run went on", encoding="utf-8")
"""


@pytest.mark.skipif(sys.platform != "win32", reason="the ceiling is Windows' until stage C1 (decision 442 (c))")
def test_the_workers_of_a_run_past_its_total_are_stopped_and_the_asker_s_test_named(tmp_path, capsys):
    """Item M-R25 (Mr. Hamilton's H2: "the memory ceiling bounds the run's total"): two workers, each far under the ceiling
    of one process, pass the run's together: the run ends in one sentence that says so and names the asking worker's test."""
    (tmp_path / "test_shares.py").write_text(SHARES.format(folder=str(tmp_path)), encoding="utf-8")
    (tmp_path / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
    env = dict(os.environ, JJCAD_MEMORY_TOTAL_MB="600", PYTHONPATH=str(REPO))
    args = ["test_shares.py", "-n", "2", "--dist", "load", "-c", "pytest.ini", "-q", "-p", "no:cacheprovider", "-p", "tools.memory_ceiling", f"--basetemp={tmp_path / 'bt'}"]

    outcome = gate.run_pytest(tmp_path, args, env)

    out = capsys.readouterr().out
    assert "600 MB for the run's processes together (JJCAD_MEMORY_TOTAL_MB=600)" in out, out[-2000:]
    assert not outcome.ok and outcome.exit_code == memory_ceiling.EXIT_CODE, (outcome, out[-2000:])
    assert "the run's processes together asked for more than the ceiling of 600 MB" in outcome.summary, outcome.summary
    assert re.search(r"while test_shares\.py::test_(one|two) was running", outcome.summary), outcome.summary
    assert not (tmp_path / "after").exists(), "the run went on past the tests that passed the ceiling"


def test_the_total_is_twice_the_measured_one_and_never_above_half_the_machine():
    """Decision 442 (a)'s cap, and the headroom over what eight workers took (10,651 MB, 2026-12-11)."""
    assert memory_ceiling.total_ceiling({}, physical=128 * 2**30) == (2 * 10651 * 2**20, "2 x the measured 10,651 MB")
    assert memory_ceiling.total_ceiling({}, physical=32 * 2**30)[0] == 16 * 2**30
    assert memory_ceiling.total_ceiling({memory_ceiling.LOWER_TOTAL_VAR: "600"}, physical=32 * 2**30)[0] == 600 * 2**20


def test_the_sentence_names_the_asking_worker_s_test_or_every_test_running(tmp_path, monkeypatch):
    """A process a worker's test started asks under an id of its own: every worker's test is named then. A worker writes
    its test to a file of its own, beside its run's, and takes it out at its end."""
    run = tmp_path / "5-current.txt"
    monkeypatch.setattr(memory_ceiling, "_owned", {})
    monkeypatch.setenv(memory_ceiling.CURRENT_VAR, str(run))
    memory_ceiling.pytest_configure(SimpleNamespace(workerinput={"workerid": "gw0"}))
    memory_ceiling.pytest_runtest_logstart("t.py::mine", None)
    assert memory_ceiling.running(run, os.getpid()) == ["t.py::mine"] and [path.name for path in tmp_path.iterdir()] == [f"5-current-{os.getpid()}.txt"]
    memory_ceiling.pytest_unconfigure(None)
    assert list(tmp_path.iterdir()) == []
    current = tmp_path / "10-current.txt"
    current.write_text("t.py::last_started", encoding="utf-8")
    assert memory_ceiling.running(current, 10) == ["t.py::last_started"]  # one process
    for pid, test in ((21, "t.py::a"), (22, "t.py::b"), (23, "")):  # the third worker has started no test yet
        memory_ceiling.worker_current(current, pid).write_text(test, encoding="utf-8")
    assert memory_ceiling.running(current, 22) == ["t.py::b"] and memory_ceiling.running(current, 99) == ["t.py::a", "t.py::b"]
    said = memory_ceiling.sentence(["t.py::a", "t.py::b"], 99, "git.exe", 600 * 2**20, whole=True)
    assert "while t.py::a and t.py::b were running" in said and "(git.exe, pid 99, asked last)" in said, said
    memory_ceiling.clear(current)
    assert list(tmp_path.iterdir()) == []
