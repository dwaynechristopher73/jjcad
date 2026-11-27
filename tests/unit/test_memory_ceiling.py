"""The memory ceiling on every test process (decision 442, ``tools/memory_ceiling.py``): a test process that asks for
more committed memory than its ceiling stops the run, which ends with one plain sentence naming the test that was
running and the figure, and the gate's outcome says so (``tools/gate.py``'s ``run_pytest``)."""

from __future__ import annotations

import importlib.util
import json
import os
import sys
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
