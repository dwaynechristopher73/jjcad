"""Decision 539: every timing or benchmark run runs under a hard limit of at most 40 minutes, a "before" figure of a
slow path stops at 10 minutes as a lower bound with the profile of the part that ran, and no turn ends on a
background run without such a limit (``tools/time_limit.py``, ``tools/hooks/time_limit_guard.py``)."""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO / "tools" / "hooks"))

import time_limit  # noqa: E402
import time_limit_guard  # noqa: E402

SLOW = """
import time

def slow_part():
    time.sleep(120)

slow_part()
"""


def test_a_run_past_its_limit_is_stopped_with_a_lower_bound_and_the_profile_of_the_part_that_ran(tmp_path):
    script = tmp_path / "slow.py"
    script.write_text(SLOW, encoding="utf-8")
    lines: list[str] = []
    start = time.perf_counter()
    code = time_limit.run([sys.executable, str(script)], limit=3, sample_s=0.5, echo=lines.append)
    took = time.perf_counter() - start
    text = "\n".join(lines)
    print(f"stopped after {took:.1f} s (limit 3 s)\n{text}")
    assert code == time_limit.STOPPED, text
    assert took < 30, f"the run was not stopped at its limit: {took:.1f} s"
    assert "more than 3 s" in text, text
    assert "slow_part (slow.py" in text, text


def test_a_run_within_its_limit_gives_its_own_exit_code(tmp_path):
    lines: list[str] = []
    code = time_limit.run([sys.executable, "-c", "import sys; sys.exit(3)"], limit=60, sample_s=5, echo=lines.append)
    assert code == 3, lines
    assert lines[0].startswith("time_limit: finished in"), lines


def test_a_limit_past_40_minutes_is_refused():
    with pytest.raises(time_limit.Refused, match="decision 539"):
        time_limit.run([sys.executable, "-c", "pass"], limit=2401, sample_s=5, echo=lambda line: None)
    proc = subprocess.run(
        [sys.executable, str(REPO / "tools" / "time_limit.py"), "--limit", "3600", "--", sys.executable, "-c", "pass"], capture_output=True, text=True
    )
    assert proc.returncode == 2 and "decision 539" in proc.stderr, proc.stderr


def background(command: str, shell: str = "PowerShell") -> dict:
    return {"tool_name": shell, "tool_input": {"command": command, "run_in_background": True}}


@pytest.mark.parametrize(
    "command",
    [
        r".venv\Scripts\python.exe C:\Users\x\scratchpad\time_relocate.py *> .gate\pp45-relocate.log",
        r".venv\Scripts\python.exe -m pytest tests/unit/test_sketch_judgement.py -q",
        "python tools/spikes/sketch_import_pieces.py",
        r"git status; .venv\Scripts\python.exe -c 'import time; time.sleep(9)'",
        # the runner is an own tool for its gate alone: a tool it runs from the base copy keeps that tool's limit (M-R15)
        r".venv\Scripts\python.exe tools/base_judge.py run M-R16 mutate_lines --files tools/gate.py",
    ],
)
def test_a_background_python_run_without_a_limit_is_refused(command):
    message = time_limit_guard.decide(background(command))
    assert message and "tools/time_limit.py" in message and "decision 539" in message, message


@pytest.mark.parametrize(
    "payload",
    [
        background(r".venv\Scripts\python.exe tools/time_limit.py --limit 600 -- .venv\Scripts\python.exe x.py"),
        background(r".venv\Scripts\python.exe tools/gate.py full *> .gate\full.log; 'exit' | Out-File -Append a.log"),
        background(r".venv\Scripts\python.exe tools/nightly.py --only mutation --since main"),
        background(r".venv\Scripts\python.exe tools/base_judge.py gate full M-R16 *> .gate\full.log"),  # the gate at an item's base (M-R15)
        background(r'.venv\Scripts\python.exe "tools/base_judge.py" gate full M-R16'),  # its path quoted (M-R15, item-check round 2)
        background("gh run watch 123 --exit-status", shell="Bash"),
        {"tool_name": "PowerShell", "tool_input": {"command": r".venv\Scripts\python.exe x.py"}},
    ],
)
def test_a_limited_own_tool_or_foreground_run_goes_through(payload):
    assert time_limit_guard.decide(payload) is None


def test_the_guard_runs_on_every_shell_command_and_blocks_when_it_cannot_start():
    settings = json.loads((REPO / ".claude" / "settings.json").read_text(encoding="utf-8"))
    found = [
        hook
        for group in settings["hooks"]["PreToolUse"]
        if group["matcher"] == "Bash|PowerShell"
        for hook in group["hooks"]
        if any(str(a).endswith("tools/hooks/time_limit_guard.py") for a in hook["args"])
    ]
    assert len(found) == 1, found
    assert found[0].get("onFailure") == "block", found
    proc = subprocess.run(
        [sys.executable, str(REPO / "tools" / "hooks" / "time_limit_guard.py")], input=json.dumps(background("python slow.py")), capture_output=True, text=True
    )
    assert proc.returncode == 2 and "decision 539" in proc.stderr, proc.stderr


def test_claude_md_carries_the_limit_beside_the_wait_line():
    text = (REPO / "CLAUDE.md").read_text(encoding="utf-8")
    assert "decision 539" in text and "tools/time_limit.py" in text
