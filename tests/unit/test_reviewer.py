"""The reviewer subagent and the item routine (chunk 6 item B7): the reviewer's git-only guard
(``tools/hooks/reviewer_guard.py``) and the two files' wiring."""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
AGENT = ROOT / ".claude" / "agents" / "reviewer.md"
SKILL = ROOT / ".claude" / "skills" / "item-done" / "SKILL.md"


def _load():
    spec = importlib.util.spec_from_file_location("reviewer_guard", ROOT / "tools" / "hooks" / "reviewer_guard.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["reviewer_guard"] = module
    spec.loader.exec_module(module)
    return module


guard = _load()


def decide(command: str):
    return guard.decide({"tool_name": "PowerShell", "tool_input": {"command": command}})


@pytest.mark.parametrize("command", [
    "git diff 3a18e08..HEAD -- tools",
    "git show --stat fb87a44",
    "git log -5 --oneline",
    "git --no-pager log -3 -- jjcad/ui/theme.py",
    "git grep -n selector_pressed -- jjcad",
    "git blame -L 1,20 tools/gate.py",
    "git cat-file -p HEAD:tools/gate.py",
    "git status --short",
])
def test_a_git_read_command_goes_through(command):
    assert decide(command) is None


@pytest.mark.parametrize("command, words", [
    ("git commit -m fix", "git commit is not one of the read commands"),
    ("git push origin HEAD", "git push is not one of the read commands"),
    ("git checkout -- tools/gate.py", "git checkout is not one of the read commands"),
    ("Remove-Item tools/gate.py", "'Remove-Item' is not git"),
    ("python -c 1", "'python' is not git"),
    ("git diff > out.diff", "no chaining, pipe, redirection"),
    ("git log; git push", "no chaining, pipe, redirection"),
    ("git show HEAD | Out-File x.txt", "no chaining, pipe, redirection"),
    ("git log $(Remove-Item x)", "no chaining, pipe, redirection"),
    ("git log $env:TEMP", "no chaining, pipe, redirection"),
    ("git diff HEAD --output=x.diff", "--output=x.diff writes a file or runs a program"),
    ("git diff --ext-diff HEAD", "--ext-diff writes a file or runs a program"),
    ("git grep -Onotepad selector", "-Onotepad writes a file or runs a program"),
])
def test_anything_else_is_blocked_with_one_sentence(command, words):
    message = decide(command)
    assert message is not None and words in message, message


def test_the_hook_blocks_with_exit_2_and_its_sentence_on_stderr():
    def run(command):
        payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})
        return subprocess.run([sys.executable, str(ROOT / "tools" / "hooks" / "reviewer_guard.py")], input=payload, capture_output=True, text=True)

    blocked = run("git push origin HEAD")
    assert blocked.returncode == 2 and "git push is not one of the read commands" in blocked.stderr
    allowed = run("git log -1")
    assert allowed.returncode == 0 and allowed.stderr == ""


def frontmatter(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n") or text.startswith("---\r\n"), f"{path.name} has no frontmatter on its first line"
    return text.split("---", 2)[1]


def test_the_reviewer_reads_only_and_its_shell_goes_through_the_guard():
    head = frontmatter(AGENT)
    assert re.search(r"^name: reviewer$", head, re.M) and re.search(r"^model: opus$", head, re.M)
    tools = {t.strip() for t in re.search(r"^tools: (.*)$", head, re.M).group(1).split(",")}
    assert tools == {"Read", "Grep", "Glob", "Bash", "PowerShell"}, tools
    hook = re.search(r'matcher: "Bash\|PowerShell".*?command: "\$\{CLAUDE_PROJECT_DIR\}/\.venv/Scripts/python\.exe"\s+args: \["\$\{CLAUDE_PROJECT_DIR\}/tools/hooks/reviewer_guard\.py"\].*?onFailure: block', head, re.S)
    assert hook, "the reviewer's Bash and PowerShell are not routed through reviewer_guard.py in exec form"
    body = AGENT.read_text(encoding="utf-8")
    for words in ("SPEC", "Fusion-first", "toothless", "Skip style", "VERDICT: PASS"):
        assert words in body, words


def test_the_item_routine_runs_the_gates_in_the_method_s_order():
    head = frontmatter(SKILL)
    assert re.search(r"^name: item-done$", head, re.M) and re.search(r"^description: .+", head, re.M)
    body = SKILL.read_text(encoding="utf-8")
    steps = ["python tools/gate.py full", 'subagent_type: "reviewer"', "python tools/gate.py screen", "explore pass", "python tools/items.py pass"]
    places = [body.find(step) for step in steps]
    assert all(p >= 0 for p in places) and places == sorted(places), list(zip(steps, places))
