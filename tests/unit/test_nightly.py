"""``tools/nightly.py`` (chunk 6 item B10), headless: a night's steps through an injected pytest runner and desktop
lock, its entry in the git-ignored ``.gate/nightly/nights.jsonl``, and ``tools/items.py`` folding it into the progress
log and the decision queue at its next event; the seeds of each night, the window rule and the day's core modules."""

from __future__ import annotations

import os
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import items  # noqa: E402
import nightly  # noqa: E402

DAY = date(2026, 11, 1)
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
    """Answers each pytest call with the output given for its first path, and keeps the calls."""

    def __init__(self, outputs: dict[str, tuple[int, str]] | None = None):
        self.outputs = outputs or {}
        self.calls: list[tuple[list[str], dict]] = []

    def __call__(self, args, env, repo):
        self.calls.append((args, env))
        return self.outputs.get(args[0], (0, PASSING))


class Lock:
    """A desktop lock that records who took it."""

    taken: list[str] = []

    def __init__(self, purpose: str):
        self.purpose = purpose

    def __enter__(self):
        Lock.taken.append(self.purpose)
        return self

    def __exit__(self, *exc):
        return False


def a_night(repo: Path, runner: Runner, only=nightly.STEPS) -> list:
    Lock.taken = []
    return nightly.run_night(repo, DAY, 200, only, runner=runner, lock=Lock, modules=["jjcad/core/sketch/solve.py"], system="Windows", mutmut_version="3.8.1")


def test_a_quiet_night_reaches_the_log_once_and_asks_nothing(tmp_path):
    runner = Runner()
    steps = a_night(tmp_path, runner)
    assert [(s.name, s.status) for s in steps] == [("property", "passed"), ("random", "passed"), ("mutation", "not run"), ("fuzz", "not run")]
    (property_args, property_env), (random_args, random_env) = runner.calls
    assert property_args[0] == nightly.PROPERTY_TEST and property_env == {"JJCAD_PROPERTY_PROFILE": "deep"}
    block = nightly.night_seeds(DAY, 200)
    assert random_args[0] == nightly.RANDOM_TEST and random_env == {"JJCAD_RANDOM_ORDER_SEEDS": "200", "JJCAD_RANDOM_ORDER_FIRST": str(block.start)}
    assert all(any(a.startswith("--basetemp=.gate/nightly/") or "/.gate/nightly/tmp" in a for a in args) for args, _env in runner.calls)
    assert "mutmut 3.8.1 asks for WSL on Windows" in steps[2].summary and "jjcad/core/sketch/solve.py" in steps[2].summary
    assert "no tests/**/test_*_fuzz.py yet" in steps[3].summary
    assert (tmp_path / ".gate" / "nightly" / "2026-11-01-property.txt").read_text(encoding="utf-8") == PASSING
    nightly.record_night(tmp_path, DAY, steps, "20261101-020000")
    assert not (tmp_path / items.LOG).exists()  # the night itself writes no tracked file
    assert items.cmd_sync(tmp_path) == ["0 gate run(s) appended to docs/progress/log.md, and 1 night(s)"]
    log = (tmp_path / items.LOG).read_text(encoding="utf-8").splitlines()
    (line,) = [x for x in log if " nightly " in x]
    assert "nightly 2026-11-01 (night 20261101-020000): property, the deep profile: 1 passed in 12.30s (passed" in line and line.endswith("; 0 defect(s)")
    assert not (tmp_path / items.QUEUE).exists()
    assert items.cmd_sync(tmp_path) == ["0 gate run(s) appended to docs/progress/log.md"]  # folded once


def test_a_failing_step_becomes_a_question_in_the_queue_with_its_failing_example(tmp_path):
    steps = a_night(tmp_path, Runner({nightly.PROPERTY_TEST: (1, FAILING)}), only=("property",))
    assert steps[0].status == "failed" and steps[0].summary.endswith("1 failed in 3.10s")
    nightly.record_night(tmp_path, DAY, steps, "20261101-020000")
    nightly.record_night(tmp_path, date(2026, 11, 2), a_night(tmp_path, Runner(), only=("property",)), "20261102-020000")
    items.cmd_sync(tmp_path)
    queue = (tmp_path / items.QUEUE).read_text(encoding="utf-8")
    (row,) = [x for x in queue.splitlines() if x.startswith("| Q")]
    assert row.startswith("| Q1 |") and "| nightly |" in row
    assert "undo did not restore the exact params the edit replaced" in row and "state.draw_line(a=(0.0, 0.0), b=(5.0, 0.0))" in row
    assert "(1) The next build session reproduces it from the failing example and fixes it, a failing test first (recommended)" in row
    log = [x for x in (tmp_path / items.LOG).read_text(encoding="utf-8").splitlines() if " nightly " in x]
    assert len(log) == 2 and log[0].endswith("1 defect(s) (Q1 in the queue)") and log[1].endswith("0 defect(s)")


def test_a_window_step_takes_the_desktop_lock_and_a_headless_step_does_not(tmp_path):
    for path in ("tests/ui/test_dxf_fuzz.py", "tests/unit/test_svg_fuzz.py"):
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text("", encoding="utf-8")
    runner = Runner()
    steps = a_night(tmp_path, runner, only=("property", "fuzz"))
    assert [s.status for s in steps] == ["passed", "passed"]
    assert Lock.taken == ["the nightly fuzz step"]
    assert runner.calls[1][0][:2] == ["tests/ui/test_dxf_fuzz.py", "tests/unit/test_svg_fuzz.py"] and runner.calls[1][1] == {"JJCAD_FUZZ_PROFILE": "deep"}


def test_each_night_takes_a_new_block_of_seeds_past_the_suites_twelve():
    first, second = nightly.night_seeds(DAY, 200), nightly.night_seeds(date(2026, 11, 2), 200)
    assert len(first) == len(second) == 200 and min(first.start, second.start) > 12
    assert not set(first) & set(second)
    assert nightly.mutation_step([], "Windows", "3.8.1").summary == "mutation: no jjcad/core module changed today"


def test_the_core_modules_changed_that_day_come_from_git(tmp_path):
    def git(*args, when=None):
        env = {**os.environ, "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when} if when else None
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=tmp_path, check=True, capture_output=True, env=env)

    git("init", "-q")
    for path, when in (("jjcad/core/old.py", "2026-10-31T23:00:00"), ("jjcad/core/new.py", "2026-11-01T09:00:00"), ("docs/notes.md", "2026-11-01T10:00:00")):
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text("x = 1\n", encoding="utf-8")
        git("add", path)
        git("commit", "-q", "-m", path, when=when)
    assert nightly.changed_core_modules(tmp_path, DAY) == ["jjcad/core/new.py"]
