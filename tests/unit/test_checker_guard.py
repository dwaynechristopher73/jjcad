"""The checkers read only (decisions 425 (a), 433 (b), 434 and 435 (a); ``tools/hooks/checker_guard.py``): inside the
``hamilton`` and ``reviewer`` subagents a tool that writes is refused, and a shell command goes through only as a
read-only git command or the venv's pytest on the headless tests, matched whole after any shell operator is refused;
the main session's calls go through untouched; the hook runs on every tool call and blocks when it cannot start."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
HOOK = ROOT / "tools" / "hooks" / "checker_guard.py"


def _load():
    spec = importlib.util.spec_from_file_location("checker_guard", HOOK)
    module = importlib.util.module_from_spec(spec)
    sys.modules["checker_guard"] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


guard = _load()


def call(tool: str, command: str = "", agent: str | None = "hamilton", **tool_input) -> dict:
    payload = {"tool_name": tool, "tool_input": dict(tool_input, **({"command": command} if command else {}))}
    if agent is not None:
        payload["agent_type"] = agent
    return payload


# Decision 435 (a)'s walk-arounds, each to be refused, and a few more of the same kind.
WALK_AROUNDS = [
    "git log; rm -rf x",
    "git status && python tools/gate.py quick",
    "git diff > file",
    "pytest tests/unit $(python tools/gate.py quick)",
    ".venv/Scripts/python.exe -m pytest tests/unit $(whoami)",
    "git --no-optional-locks status\npython tools/gate.py quick",
    "git log --no-textconv | Out-File x",
    "git log --no-textconv || del x",
    "git log --no-textconv & del x",
    "git log --no-textconv `whoami`",
    "git log --no-textconv < x",
]


@pytest.mark.parametrize("command", WALK_AROUNDS)
@pytest.mark.parametrize("tool", ["Bash", "PowerShell"])
def test_a_shell_operator_is_refused_before_anything_is_matched(tool, command):
    assert guard.decide(call(tool, command)), f"{tool} {command!r} went through"


@pytest.mark.parametrize(
    "command",
    [
        "python tools/gate.py quick",
        ".venv/Scripts/python.exe tools/gate.py full",
        ".venv/Scripts/python.exe -m pytest tests/ui/test_viewer.py",
        ".venv/Scripts/python.exe -m pytest tests",
        ".venv/Scripts/python.exe -m pytest tests/unit/../ui/test_viewer.py",
        ".venv/Scripts/python.exe -m pytest tests/unit -p tools.handson",
        ".venv/Scripts/python.exe -m pytest tests/unit -c other.ini",
        ".venv/Scripts/python.exe -m pytest tests/unit --basetemp=C:/x",
        "python -m pytest tests/unit",
        "git commit -m x",
        "git push origin HEAD",
        "git status",
        "git diff HEAD~1",
        "git log --no-textconv --output=x",
        "git -c core.pager=x log --no-textconv",
        "rm -rf tests",
        "del x",
    ],
)
def test_anything_but_a_read_or_a_headless_test_run_is_refused(command):
    assert guard.decide(call("PowerShell", command)), f"{command!r} went through"


@pytest.mark.parametrize(
    "command",
    [
        "git --no-optional-locks status",
        "git log --no-textconv -5",
        "git diff --no-textconv HEAD~1..HEAD -- jjcad",
        "git show --no-textconv HEAD:tools/gate.py",
        "git rev-parse HEAD",
        ".venv/Scripts/python.exe -m pytest tests/unit/test_gate.py -q",
        ".venv\\Scripts\\python.exe -m pytest tests\\unit\\sketch\\test_solve.py::test_x -q -p no:cacheprovider",
        ".venv/Scripts/python.exe -m pytest tests/golden tests/regen -x -k pattern",
    ],
)
@pytest.mark.parametrize("agent", ["hamilton", "reviewer"])
def test_a_read_only_git_command_or_the_headless_tests_go_through(agent, command):
    assert guard.decide(call("PowerShell", command, agent)) is None


def test_git_grep_through_bash_is_refused_for_git_bashs_path_conversion():
    assert guard.decide(call("Bash", "git grep -n x"))
    assert guard.decide(call("Bash", "git log --no-textconv -n/o"))


@pytest.mark.parametrize("tool", ["Write", "Edit", "MultiEdit", "NotebookEdit", "Agent", "Workflow", "mcp__computer-use__left_click"])
@pytest.mark.parametrize("agent", ["hamilton", "reviewer"])
def test_a_tool_that_writes_or_reaches_the_screen_is_refused_for_a_checker(agent, tool):
    assert guard.decide(call(tool, agent=agent, file_path=str(ROOT / ".pytest_tmp" / "x.txt"), content="x"))


def test_the_verifier_is_a_checker_its_write_and_its_gate_refused():
    """Decision 535 (item M-R13): item-check's verifier joins CHECKERS, so its Write and its quick gate are refused
    whatever an agent() call gives it, as S229 (3) showed for hamilton (decisions 433 and 435)."""
    write = guard.decide(call("Write", agent="verifier", file_path=str(ROOT / ".pytest_tmp" / "x.txt"), content="x"))
    gate = guard.decide(call("Bash", ".venv/Scripts/python.exe tools/gate.py quick", "verifier"))
    assert write and write.startswith("The verifier reads only"), write
    assert gate and "neither a read-only git command nor the venv's pytest" in gate, gate
    assert guard.decide(call("Bash", "git --no-optional-locks status --short", "verifier")) is None


def test_the_investigator_is_a_checker_its_write_refused():
    """Item M-R14 (decisions 535 and 540): fault-hunt's investigator joins CHECKERS, so its Write and its gate are refused."""
    write = guard.decide(call("Write", agent="investigator", file_path=str(ROOT / ".pytest_tmp" / "x.txt"), content="x"))
    gate = guard.decide(call("Bash", ".venv/Scripts/python.exe tools/gate.py quick", "investigator"))
    assert write and write.startswith("The investigator reads only"), write
    assert gate and "neither a read-only git command nor the venv's pytest" in gate, gate
    assert guard.decide(call("Bash", "git show --no-textconv ac9d6bb:tools/gate.py", "investigator")) is None


def test_an_investigator_runs_no_tests_while_a_verifier_still_does():
    """Mr. Hamilton's row 1 on M-R14 (S243): three investigators run at once, so their pytest runs would share
    .pytest_tmp and contend for the timings a fault turns on; an investigator reads code and logs, the builder runs the
    tests it asks for."""
    command = ".venv/Scripts/python.exe -m pytest tests/unit/sketch/test_sketch_costs.py -q"
    refused = guard.decide(call("Bash", command, "investigator"))
    assert refused and "runs no tests" in refused, refused
    assert guard.decide(call("Bash", command + " --basetemp=.pytest_tmp/verify-1", "verifier")) is None


VERIFIERS_RUN = ".venv/Scripts/python.exe -m pytest tests/unit/sketch/test_sketch_costs.py -q"


def test_a_verifiers_test_run_names_its_own_temp_folder():
    """Decision 542 (a): item-check's verifiers run their tests at the same time, and a pytest run clears its base temp
    folder at its start (S243 row 1), so each verifier's run names its own, .pytest_tmp/verify-<n>, n its number in the
    run (1 to 3): a run without one, which would clear another's .pytest_tmp, is refused in words that say the form."""
    refused = guard.decide(call("Bash", VERIFIERS_RUN, "verifier"))
    assert refused and "--basetemp=.pytest_tmp/verify-<n>" in refused and "decision 542" in refused, refused
    for n in (1, 2, 3):
        assert guard.decide(call("Bash", f"{VERIFIERS_RUN} --basetemp=.pytest_tmp/verify-{n}", "verifier")) is None
        assert guard.decide(call("PowerShell", f"{VERIFIERS_RUN} --basetemp=.pytest_tmp\\verify-{n}", "verifier")) is None


@pytest.mark.parametrize(
    "option",
    [
        "--basetemp=.pytest_tmp",
        "--basetemp=.pytest_tmp/verify-0",
        "--basetemp=.pytest_tmp/verify-4",
        "--basetemp=.pytest_tmp/verify-1/../../jjcad",
        "--basetemp=.pytest_tmp/verify-1/x",
        "--basetemp=C:/x",
        "--basetemp=tests",
        "--basetemp=.pytest_tmp/verify-1 --basetemp=.pytest_tmp/verify-2",
        "--basetemp .pytest_tmp/verify-1",
    ],
)
def test_a_verifiers_temp_folder_is_one_of_its_three_and_named_once(option):
    """pytest empties the folder --basetemp names, so no other folder is ever named (decision 542 (a))."""
    assert guard.decide(call("Bash", f"{VERIFIERS_RUN} {option}", "verifier")), f"{option!r} went through"


@pytest.mark.parametrize("agent", ["hamilton", "reviewer"])
def test_a_lens_runs_alone_and_names_no_temp_folder(agent):
    """The two lenses' runs stay as they were: no --basetemp, their runs not three at once (decision 542 (a) names the verifiers)."""
    assert guard.decide(call("Bash", VERIFIERS_RUN, agent)) is None
    assert guard.decide(call("Bash", f"{VERIFIERS_RUN} --basetemp=.pytest_tmp/verify-1", agent))


@pytest.mark.parametrize("path", ["tests/ui/test_viewer.py", "tests/ui/sketch", "tests", "tools/handson"])
def test_a_verifier_runs_no_window_or_real_input_test_whatever_its_temp_folder(path):
    """Decision 542 (a): "and runs no real-input window test": its own temp folder opens no path outside the headless tests."""
    command = f".venv/Scripts/python.exe -m pytest {path} -q --basetemp=.pytest_tmp/verify-1"
    refused = guard.decide(call("Bash", command, "verifier"))
    assert refused and "tests/unit, tests/golden or tests/regen" in refused, refused


@pytest.mark.parametrize("tool", ["Read", "Grep", "Glob"])
def test_a_checker_reads(tool):
    assert guard.decide(call(tool, file_path=str(ROOT / "CLAUDE.md"))) is None


@pytest.mark.parametrize("agent", [None, "reader", "Explore"])
def test_the_main_session_and_other_agents_go_through_untouched(agent):
    assert guard.decide(call("Write", agent=agent, file_path="x.txt", content="x")) is None
    assert guard.decide(call("PowerShell", "python tools/gate.py quick; git push", agent=agent)) is None


def run(payload: dict) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(HOOK)], input=json.dumps(payload), capture_output=True, text=True, encoding="utf-8")


def test_the_hook_refuses_with_exit_2_and_one_sentence_and_lets_a_read_through():
    refused = run(call("PowerShell", "python tools/gate.py quick"))
    assert refused.returncode == 2 and "reads only" in refused.stderr, refused
    allowed = run(call("PowerShell", "git --no-optional-locks status"))
    assert allowed.returncode == 0 and not allowed.stderr, allowed
    broken = subprocess.run([sys.executable, str(HOOK)], input="{not json", capture_output=True, text=True, encoding="utf-8")
    assert broken.returncode == 2, "a fault of the guard lets the call through"


def test_the_hook_runs_on_every_tool_call_and_blocks_when_it_cannot_start():
    settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    found = [
        (group.get("matcher", ""), hook)
        for group in settings["hooks"]["PreToolUse"]
        for hook in group["hooks"]
        if any(str(arg).endswith("tools/hooks/checker_guard.py") for arg in hook.get("args", []))
    ]
    assert len(found) == 1, f"checker_guard.py is registered {len(found)} time(s) on PreToolUse"
    matcher, hook = found[0]
    assert matcher in ("", "*"), f"the guard runs on {matcher!r} alone: a checker given another tool would pass it"
    assert hook.get("onFailure") == "block" and hook.get("type") == "command", hook
