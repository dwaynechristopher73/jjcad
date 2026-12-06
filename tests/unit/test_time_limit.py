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


@pytest.mark.timing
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


CHURN = """
import subprocess, sys, threading, time

def deep(n):
    return deep(n - 1) if n else sum(range(20))

def work():
    deep(300)

end = time.perf_counter() + 3.0
rounds = 0
while time.perf_counter() < end:
    threads = [threading.Thread(target=work) for _ in range(8)]
    for t in threads:
        t.start()
    deep(400)
    for t in threads:
        t.join()
    if rounds % 20 == 0:
        subprocess.run([sys.executable, "-c", "pass"], capture_output=True, text=True)
    rounds += 1
print("rounds", rounds)
"""


def test_the_sampler_never_crashes_a_child_whose_threads_and_frames_come_and_go(tmp_path):
    """Item M-R21 (c), S245 (7), S272 (3): the replay (``gate_reach.py 30``, whose ``subprocess.run`` calls start and
    end reader threads) crashed under the sampler with 0xC0000005 in 5 of 10 tries, the faults inside
    ``_Py_DumpTracebackThreads`` and ``PyCode_Addr2Line``: faulthandler's watchdog thread walked the threads' frames
    without the GIL while they were freed. A child that starts and ends threads and deep frames, sampled every 2 ms,
    runs to its end and is profiled."""
    script = tmp_path / "churn.py"
    script.write_text(CHURN, encoding="utf-8")
    lines: list[str] = []
    code = time_limit.run([sys.executable, str(script)], limit=60, sample_s=0.002, echo=lines.append)
    text = "\n".join(lines)
    print(text)
    assert code == 0, f"the sampled child ended with exit code {code} ({code:#x}): {text}"
    assert "<module> (churn.py)" in text and "sampled stack(s)" in text, text


def test_a_sample_the_gil_held_back_counts_for_the_time_it_stood_for():
    """A sample taken late, because C code held the GIL, carries its weight (the intervals it stood for), so the
    profile's shares stay shares of the time."""
    text = (
        'Thread 0x0000000000000001 (most recent call first; weight 3):\n  File "a.py", line 2 in long_c_call\n  File "a.py", line 9 in <module>\n\n'
        'Thread 0x0000000000000001 (most recent call first; weight 1):\n  File "a.py", line 5 in short\n  File "a.py", line 9 in <module>\n\n'
    )
    out = "\n".join(time_limit.profile(text))
    assert "profile: 4 sampled stack(s)" in out, out
    assert "75.0 %  long_c_call (a.py:2)" in out and "25.0 %  short (a.py:5)" in out, out


HELD = """
import time
start = time.perf_counter()
total = sum(range(80_000_000))  # one C call that keeps the GIL from start to end
print("held", round(time.perf_counter() - start, 2))
"""


@pytest.mark.timing
def test_the_sampler_weighs_a_sample_a_c_call_held_back(tmp_path):
    """Item M-R21 (c), item-check round 1 (rows 6 and 9 (3)): the bootstrap itself gives a sample the GIL held back the
    intervals it stood for; a weight of 1 for every sample would count a long C call as one sample."""
    script, samples = tmp_path / "held.py", tmp_path / "samples.txt"
    script.write_text(HELD, encoding="utf-8")
    code = time_limit.run([sys.executable, str(script)], limit=60, sample_s=0.05, samples=samples, echo=lambda line: None)
    text = samples.read_text(encoding="utf-8")
    weights = [int(w) for w in time_limit._WEIGHT.findall(text)]
    print("weights", weights)
    assert code == 0 and weights, text[:500]
    assert max(weights) >= 4, f"no sample carries the time the C call held it back: {weights}"


def test_the_sampler_stops_and_closes_its_file_before_the_child_finalizes(tmp_path):
    """Item M-R21 (c), item-check round 1 (rows 9 (1) and 12): a daemon sampler writing through a buffered file can hold
    the file's lock when the interpreter finalizes, and CPython then aborts the child ("could not acquire lock ... at
    interpreter shutdown, possibly due to daemon threads"); not brought on in 40 tries, so this holds the mechanism: the
    sampler is stopped and its file closed at exit, before finalization, its last line saying so."""
    script, samples = tmp_path / "short.py", tmp_path / "samples.txt"
    script.write_text("import time\ntime.sleep(0.3)\n", encoding="utf-8")
    code = time_limit.run([sys.executable, str(script)], limit=60, sample_s=0.01, samples=samples, echo=lambda line: None)
    text = samples.read_text(encoding="utf-8")
    assert code == 0, text[-300:]
    assert text.endswith(time_limit.STOPPED_LINE), f"the sampler was not stopped before the child finalized: {text[-200:]!r}"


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
