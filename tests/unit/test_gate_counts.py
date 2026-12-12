"""The counts that only rise (Phase 2.5 item M-R11, decision 355): ``tools/gate_counts.py`` through ``tools/gate.py``'s
levels on a throwaway git repository whose tests are really collected (the suites' runs are faked, as in
``test_gate.py``), and the file's own rules."""

from __future__ import annotations

import importlib.util
import json
import shutil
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


gate = load("gate")
gate_counts = load("gate_counts")


@pytest.fixture(autouse=True)
def _one_process(monkeypatch):
    """These levels' pytest runs are faked, one answer a run: their tests run in one process (item M-R25; the two runs of a
    level across workers are in ``test_gate_workers.py``) and in one phase (item M-R26; the phases are in
    ``test_gate_phase.py``)."""
    monkeypatch.setenv(gate.WORKERS_VAR, "0")
    monkeypatch.setenv(gate.PHASES_VAR, "0")


COUNTS = "tests/rising_counts.txt"
COUNTS_TEXT = "# the counts\nunit 3\ngolden 0\nregen 0\nui 2\ntest_goldens 1\nhandson_goldens 2\n\n# Lowerings\n"
THREE = "def test_one():\n    assert True\n\n\ndef test_two():\n    assert True\n\n\ndef test_three():\n    assert True\n"
TWO = "def test_one():\n    assert True\n\n\ndef test_two():\n    assert True\n"
# A conftest that deselects one UI test, as the golden tests are deselected where the renderer differs: the figure
# counts it all the same.
DESELECT = (
    "def pytest_collection_modifyitems(config, items):\n"
    "    gone = [item for item in items if item.name == 'test_canvas']\n"
    "    if gone:\n"
    "        config.hook.pytest_deselected(items=gone)\n"
    "        items[:] = [item for item in items if item not in gone]\n"
)
FILES = {
    "pytest.ini": "[pytest]\n",  # the made repository's own root, so the inner collection never reads the real pyproject
    "tests/unit/test_sizes.py": THREE,
    "tests/ui/test_window.py": "def test_window():\n    assert True\n\n\ndef test_canvas():\n    assert True\n",
    "tests/ui/conftest.py": DESELECT,
    "tests/golden/screen/part_home.png": "not an image: a golden is counted by its name\n",
    "tools/handson/goldens.json": json.dumps({"p.step_01": {}, "p.step_02": {}}),
    "tools/gate_smoke.txt": "# the smoke set\n",
    "tools/gate_tree_readers.txt": "",
    "tools/kb_gen.py": "import sys\nprint('1 file(s) checked, every generated block is fresh.')\nsys.exit(0)\n",
    "tools/static_checks.py": "import sys\nprint('static checks: passed')\nsys.exit(0)\n",
    ".gitignore": ".gate/\n__pycache__/\n",
    COUNTS: COUNTS_TEXT,
}
MEASURED = {"unit": 3, "golden": 0, "regen": 0, "ui": 2, "test_goldens": 1, "handson_goldens": 2}


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.name=gate test", "-c", "user.email=gate@example.com", "-c", "core.autocrlf=false", *args],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def edit(repo: Path, rel: str, text: str) -> None:
    (repo / rel).write_text(text, encoding="utf-8", newline="\n")


def commit(repo: Path, message: str) -> None:
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    for rel, text in FILES.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    shutil.copyfile(REPO / "tools" / "gate_counts.py", root / "tools" / "gate_counts.py")  # the repository counts with its own plugin
    git(root, "init", "-q")
    git(root, "config", "core.autocrlf", "false")
    commit(root, "start")
    return root


class FakeRunner:
    """Stands in for ``run_pytest``: records each call and passes."""

    def __init__(self):
        self.calls = []

    def __call__(self, repo, args, env=None):
        self.calls.append(args)
        return gate.Outcome(True, {"passed": 3}, 1.0, "3 passed in 1.00s", 0)


def quick(repo: Path, runner: FakeRunner) -> int:
    return gate.quick(repo, base="HEAD", runner=runner, select=lambda repo, changed: [], wait=lambda repo: 0.0, desktop=lambda purpose: nullcontext())


def traced(level, repo: Path, runner: FakeRunner) -> int:
    return level(repo, runner=runner, wait=lambda repo: 0.0, pointer=lambda: None, desktop=lambda purpose: nullcontext())


def test_the_gate_fails_on_a_made_tree_with_a_test_removed_and_passes_with_the_lowering_line(repo, capsys):
    edit(repo, "tests/unit/test_sizes.py", TWO)
    runner = FakeRunner()
    assert quick(repo, runner) == 1
    out = capsys.readouterr().out
    assert "counts: unit fell to 2 under its figure 3" in out, out
    assert runner.calls == [], "the tests ran though a count had fallen"
    edit(repo, COUNTS, COUNTS_TEXT.replace("unit 3", "unit 2"))
    assert quick(repo, runner) == 1
    assert "the figure for unit was lowered from 3 to 2 with no line saying why" in capsys.readouterr().out
    edit(repo, COUNTS, COUNTS_TEXT.replace("unit 3", "unit 2") + "lowered unit from 3 to 2: test_three is one of test_two's cases now\n")
    tree = gate.tree_id(repo)
    assert quick(repo, runner) == 0, capsys.readouterr().out
    assert gate.read_record(repo, tree)["levels"]["quick"]["count"] == 3


def test_the_full_level_keeps_the_counts_it_measured_before_any_deselection_and_screen_stops_before_its_tests_on_a_fall(repo, capsys):
    tree = gate.tree_id(repo)
    assert traced(gate.full, repo, FakeRunner()) == 0, capsys.readouterr().out
    assert gate.read_record(repo, tree)["levels"]["full"]["counts"] == MEASURED, "the record does not keep the counts the level measured"
    edit(repo, "tools/handson/goldens.json", json.dumps({"p.step_01": {}}))
    runner = FakeRunner()
    assert traced(gate.screen, repo, runner) == 1
    assert "counts: handson_goldens fell to 1 under its figure 2" in capsys.readouterr().out
    assert runner.calls == [], "the screen level ran its tests though a count had fallen"


def test_a_figure_raised_by_hand_a_lowering_line_taken_out_and_the_file_removed_each_fail_the_level(repo, capsys):
    runner = FakeRunner()
    edit(repo, COUNTS, COUNTS_TEXT.replace("ui 2", "ui 5"))
    assert quick(repo, runner) == 1
    assert "the figure for ui was raised from 2 to 5 by hand, past the 2 measured" in capsys.readouterr().out
    edit(repo, COUNTS, COUNTS_TEXT.replace("ui 2", "ui two"))
    assert quick(repo, runner) == 1
    assert "cannot be read at line 5 (not a figure or a lowering line): ui two" in capsys.readouterr().out
    lowered = COUNTS_TEXT.replace("unit 3", "unit 2") + "lowered unit from 3 to 2: test_three is one of test_two's cases now\n"
    edit(repo, "tests/unit/test_sizes.py", TWO)
    edit(repo, COUNTS, lowered)
    commit(repo, "a lowering")
    edit(repo, COUNTS, COUNTS_TEXT.replace("unit 3", "unit 2"))
    assert quick(repo, runner) == 1
    assert "a lowering line was taken out of tests/rising_counts.txt: lowered unit from 3 to 2" in capsys.readouterr().out
    (repo / COUNTS).unlink()
    assert quick(repo, runner) == 1
    assert "tests/rising_counts.txt is gone though the base holds it" in capsys.readouterr().out
    assert runner.calls == [], "a level ran its tests though its count check failed"


def test_a_lowering_line_must_say_why_and_name_the_fall_it_explains(repo):
    ok, lines = gate_counts.check(repo, "HEAD", {**MEASURED, "unit": 2})
    assert not ok and "unit fell to 2 under its figure 3" in lines[0]
    edit(repo, COUNTS, COUNTS_TEXT.replace("unit 3", "unit 2") + "lowered unit from 3 to 2: removed\n")
    ok, lines = gate_counts.check(repo, "HEAD", {**MEASURED, "unit": 2})
    assert not ok and any("no line saying why" in line for line in lines), lines  # one word is not a reason
    edit(repo, COUNTS, COUNTS_TEXT + "lowered ui from 2 to 1: a line naming a fall that did not happen\n")
    ok, lines = gate_counts.check(repo, "HEAD", MEASURED)
    assert not ok and any("names no fall of its figure in this change" in line for line in lines), lines
    edit(repo, COUNTS, COUNTS_TEXT)
    ok, lines = gate_counts.check(repo, "HEAD", {**MEASURED, "unit": 4})
    assert ok, lines
    assert any("risen, written at the item's pass: unit" in line for line in lines), lines


def test_lower_writes_the_measured_figure_and_its_line_and_rise_only_raises(repo):
    line = gate_counts.lower(repo, "unit", "test_three is one of test_two's cases now", {**MEASURED, "unit": 2})
    assert line == "lowered unit from 3 to 2: test_three is one of test_two's cases now"
    text = (repo / COUNTS).read_text(encoding="utf-8")
    assert "\nunit 2\n" in text and text.endswith(line + "\n")
    with pytest.raises(gate_counts.CountError, match="at least 3 words"):
        gate_counts.lower(repo, "ui", "removed", {**MEASURED, "ui": 1})
    assert gate_counts.rise(repo, {**MEASURED, "unit": 5, "ui": 1}) == ["unit 2 to 5"]
    text = (repo / COUNTS).read_text(encoding="utf-8")
    assert "\nunit 5\n" in text and "\nui 2\n" in text, "rise lowered a figure"


FOUR = THREE + "\n\ndef test_four():\n    assert True\n"
ONE = "def test_one():\n    assert True\n"


def test_a_fall_inside_the_rise_a_pass_wrote_needs_its_line_and_lower_writes_one_the_gate_takes(repo, capsys):
    # the review's blocker (round 1): items.py pass writes the full gate's risen counts into the working tree, and the next
    # change's check starts from them and from that full gate's count, not from the pushed base's file alone
    edit(repo, "tests/unit/test_sizes.py", FOUR)
    commit(repo, "a fourth test")
    assert traced(gate.full, repo, FakeRunner()) == 0, capsys.readouterr().out
    counts = gate.read_record(repo, gate.tree_id(repo))["levels"]["full"]["counts"]
    edit(repo, "tests/unit/test_sizes.py", THREE)  # before the pass: the file still says 3, the full gate counted 4
    runner = FakeRunner()
    assert quick(repo, runner) == 1
    assert "counts: unit fell to 3 under 4, the count a full gate measured on the base's tree or since" in capsys.readouterr().out
    edit(repo, "tests/unit/test_sizes.py", FOUR)
    items = load("items")
    assert items.raise_counts(repo, counts) == ["the counts that only rise, written in tests/rising_counts.txt: unit 3 to 4"]
    risen = (repo / COUNTS).read_text(encoding="utf-8")
    edit(repo, "tests/unit/test_sizes.py", TWO)  # two of the four taken out after the pass
    assert quick(repo, runner) == 1
    out = capsys.readouterr().out
    assert "counts: unit fell to 2 under its figure 4" in out and "by hand" not in out, out
    edit(repo, COUNTS, risen.replace("unit 4", "unit 2"))  # lowered by hand with no line
    assert quick(repo, runner) == 1
    assert "the figure for unit was lowered from 4 to 2 with no line saying why" in capsys.readouterr().out
    edit(repo, COUNTS, risen)
    line = gate_counts.lower(repo, "unit", "test_three and test_four were cases of test_two", gate_counts.measure(repo), "HEAD")
    assert line == "lowered unit from 4 to 2: test_three and test_four were cases of test_two"
    assert quick(repo, runner) == 0, capsys.readouterr().out
    assert runner.calls, "the level that passed ran no tests"


def test_two_lowerings_before_a_push_chain_from_the_base_and_lower_writes_the_second_from_the_first(repo, capsys):
    start = git(repo, "rev-parse", "HEAD")
    edit(repo, "tests/unit/test_sizes.py", TWO)
    assert gate_counts.lower(repo, "unit", "test_three is one of test_two's cases", gate_counts.measure(repo), start) == (
        "lowered unit from 3 to 2: test_three is one of test_two's cases"
    )
    commit(repo, "the first lowering, not pushed")
    edit(repo, "tests/unit/test_sizes.py", ONE)
    second = gate_counts.lower(repo, "unit", "test_two is one of test_one's cases", gate_counts.measure(repo), start)
    assert second == "lowered unit from 2 to 1: test_two is one of test_one's cases"
    runner = FakeRunner()
    assert gate.quick(repo, base=start, runner=runner, select=lambda repo, changed: [], wait=lambda repo: 0.0, desktop=lambda purpose: nullcontext()) == 0, (
        capsys.readouterr().out
    )


def quick_from(repo: Path, base: str, runner: FakeRunner) -> int:
    return gate.quick(repo, base=base, runner=runner, select=lambda repo, changed: [], wait=lambda repo: 0.0, desktop=lambda purpose: nullcontext())


def test_a_lowering_in_an_unpushed_commit_then_a_pass_s_rise_passes_and_taking_its_line_out_fails(repo, capsys):
    # the review's round 2, major 2: the change is read in order (the base, each commit since, the working tree), so a
    # lowering made in a commit not yet pushed stays explained after a later rise
    start = git(repo, "rev-parse", "HEAD")
    edit(repo, "tests/unit/test_sizes.py", TWO)
    first = gate_counts.lower(repo, "unit", "test_three is one of test_two's cases", gate_counts.measure(repo), start)
    commit(repo, "the lowering, not pushed")
    edit(repo, "tests/unit/test_sizes.py", FOUR)
    commit(repo, "two tests added")
    assert traced(gate.full, repo, FakeRunner()) == 0, capsys.readouterr().out
    counts = gate.read_record(repo, gate.tree_id(repo))["levels"]["full"]["counts"]
    assert load("items").raise_counts(repo, counts) == ["the counts that only rise, written in tests/rising_counts.txt: unit 2 to 4"]
    runner = FakeRunner()
    assert quick_from(repo, start, runner) == 0, capsys.readouterr().out
    edit(repo, COUNTS, (repo / COUNTS).read_text(encoding="utf-8").replace(first + "\n", ""))
    assert quick_from(repo, start, runner) == 1
    assert f"a lowering line was taken out of tests/rising_counts.txt: {first}" in capsys.readouterr().out


def test_a_collection_that_runs_past_its_time_fails_the_level_with_a_sentence(repo, capsys, monkeypatch):
    # the review's round 2, major 3: the timeout taken in round 1, tested
    monkeypatch.setattr(gate_counts, "COLLECT_TIMEOUT", 0.01)
    edit(repo, "tests/unit/test_sizes.py", THREE + "# a comment\n")
    runner = FakeRunner()
    assert quick(repo, runner) == 1
    assert "the collection of tests/ ran past 0.01 s, so the counts could not be measured" in capsys.readouterr().out
    assert runner.calls == [], "the tests ran though the counts could not be measured"


def test_a_collection_that_fails_fails_the_level_before_its_tests(repo, capsys):
    edit(repo, "tests/unit/test_broken.py", "import a_module_that_is_not_there\n\n\ndef test_x():\n    assert True\n")
    runner = FakeRunner()
    assert quick(repo, runner) == 1
    assert "so the counts could not be measured" in capsys.readouterr().out
    assert runner.calls == [], "the tests ran though the counts could not be measured"


def test_a_byte_order_mark_and_mixed_line_ends_are_read_and_kept_as_written(repo):
    text = "﻿# the counts\r\nunit 3\r\ngolden 0\nregen 0\r\nui 2\ntest_goldens 1\r\nhandson_goldens 2\r\n"
    (repo / COUNTS).write_bytes(text.encode("utf-8"))
    ok, lines = gate_counts.check(repo, "HEAD", MEASURED)
    assert ok, lines
    assert gate_counts.rise(repo, {**MEASURED, "unit": 4, "ui": 5}) == ["unit 3 to 4", "ui 2 to 5"]
    assert (repo / COUNTS).read_bytes() == text.replace("unit 3", "unit 4").replace("ui 2", "ui 5").encode("utf-8")
    (repo / COUNTS).write_bytes(text.encode("utf-8"))
    line = gate_counts.lower(repo, "ui", "two ui tests folded into one", {**MEASURED, "ui": 1}, "HEAD")
    assert (repo / COUNTS).read_bytes() == (text.replace("ui 2", "ui 1") + line + "\r\n").encode("utf-8"), "lower lost the mark or the line end"
    commit(repo, "the lowering")
    gate.write_record(repo, git(repo, "rev-parse", "HEAD^{tree}"), "full", {"counts": {**MEASURED, "ui": 2}})  # a full gate counted 2 again
    assert gate_counts.rise(repo, {"ui": 2}) == ["ui 1 to 2"]
    with pytest.raises(gate_counts.CountError, match="in the file already"):  # the same words for the same numbers again
        gate_counts.lower(repo, "ui", "two ui tests folded into one", {**MEASURED, "ui": 1}, "HEAD")


def test_the_committed_file_holds_every_figure_and_reads_clean():
    figures = gate_counts.parse((REPO / COUNTS).read_text(encoding="utf-8"))
    assert not figures.problems, figures.problems
    assert set(figures.values) == set(gate_counts.FIGURES)
    print(f"\nthe counts that only rise: {figures.values}; {len(figures.lowered)} lowering line(s)")
