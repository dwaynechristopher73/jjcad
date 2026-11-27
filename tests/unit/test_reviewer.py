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


PLAIN = "its words plain"
CHAIN = "chaining, pipe, redirection"
WRITES = "writes a file or runs a program"


@pytest.mark.parametrize("command", [
    "git diff --no-textconv 3a18e08..HEAD -- tools",
    "git show --no-textconv --stat fb87a44",
    "git log --no-textconv -5 --oneline",
    "git --no-pager log --no-textconv -3 -- jjcad/ui/theme.py",
    "git grep -n selector_pressed -- jjcad",
    "git blame tools/gate.py",
    "git cat-file -p HEAD:tools/gate.py",
    "git --no-optional-locks status --short",
    "git log --no-textconv --format=%h_%s -3 --no-ext-diff",
    "git diff --no-textconv HEAD~1 -- tools/hooks",
    "git diff --no-textconv --text HEAD~1 HEAD",
    "git --no-optional-locks diff --no-textconv 9d2ea7c 009bf39 -- . :^docs/kb",
])
def test_a_git_read_command_goes_through(command):
    assert decide(command) is None


@pytest.mark.parametrize("command, words", [
    ("git commit -m fix", "git commit is not one of the read commands"),
    ("git push origin HEAD", "git push is not one of the read commands"),
    ("git checkout -- tools/gate.py", "git checkout is not one of the read commands"),
    ("git -c core.pager=x log", "git -c is not one of the read commands"),
    ("git status --short", "git --no-optional-locks status"),
    ("Remove-Item tools/gate.py", "'Remove-Item' is not git"),
    ("python -m pytest", "'python' is not git"),
    ("git diff HEAD --output=x.diff", "--output=x.diff " + WRITES),
    ("git diff HEAD --output x.diff", "--output " + WRITES),
    ("git diff --ext-diff HEAD", "--ext-diff " + WRITES),
    ("git grep -Onotepad selector", "-Onotepad " + WRITES),
    ("git grep -nOcalc foo", "-nOcalc " + WRITES),
    ("git grep --op=calc foo", "--op=calc " + WRITES),
    ("git grep --open-files=calc foo", "--open-files=calc " + WRITES),
    ("git grep --open-files-in-pager=vim foo", "--open-files-in-pager=vim " + WRITES),
    ("git show --textconv HEAD", "--textconv " + WRITES),
    ("git cat-file --text HEAD:x", "--text " + WRITES),
    ("git cat-file --filters HEAD:x", "--filters " + WRITES),
    ("git log --exec=x", "--exec=x " + WRITES),
    ("git log --show-signature -1", "--show-signature " + WRITES),
    ("git log --no-textconv --format=%GS -3", "--format=%GS " + WRITES),
    ("git log --no-textconv --format=%+GS -3", "--format=%+GS " + WRITES),
    ("git log --no-textconv --format=%-GS -3", "--format=%-GS " + WRITES),
    # the fifth review: no text converter runs
    ("git diff 3a18e08..HEAD -- tools", "git diff with --no-textconv"),
    ("git log -5 --oneline", "git log with --no-textconv"),
    ("git show fb87a44", "git show with --no-textconv"),
    ("git diff HEAD --% --output=x.diff", "--% " + WRITES),
    # chaining, redirection, substitution, sub-expressions and globs
    ("git diff > out.diff", CHAIN),
    ("git log; git push", CHAIN),
    ("git log && git push", CHAIN),
    ("git show HEAD | Out-File x.txt", CHAIN),
    ("git log\ngit push", CHAIN),
    ("git log < x", CHAIN),
    ("git log $(Remove-Item x)", CHAIN),
    ("git log $env:TEMP", CHAIN),
    ("git log ${x}", CHAIN),
    ("git log `whoami`", CHAIN),
    ("git log (Remove-Item tools/gate.py)", CHAIN),
    ("git log @(Remove-Item x)", CHAIN),
    ("git grep foo -- *.py", CHAIN),
    # words a shell rewrites (the reviews of B7, rounds 1 to 4): quotes, backslashes and commas are not plain
    ("git diff HEAD --out''put=x.diff", PLAIN),
    ("git diff HEAD '--out'put=x.diff", PLAIN),
    ('git diff HEAD "--"output=x.diff', PLAIN),
    ('git grep "-"Onotepad selector', PLAIN),
    ("git diff HEAD \\--output=x.diff", PLAIN),
    ("git diff HEAD -\\-output=x.diff", PLAIN),
    ("git diff 'HEAD'--output=x.diff", PLAIN),
    ('git diff "HEAD"--output=x.diff', PLAIN),
    ("git grep -n 'x'-Onotepad", PLAIN),
    ('git diff HEAD --src-prefix="a\\" --output=x.diff --dst-prefix=\\"b"', PLAIN),
    ("git diff HEAD ,--output=x.diff", PLAIN),
    ("git grep -l reviewer_guard ,-Onotepad", PLAIN),
    ("git blame -L 1,20 tools/gate.py", PLAIN),
    ('git log "unclosed', PLAIN),
])
def test_anything_else_is_blocked_with_one_sentence(command, words):
    message = decide(command)
    assert message is not None and words in message, message


def test_git_through_bash_is_blocked_whatever_its_words():
    """Git Bash rewrites words before git sees them (the fifth review: -n/o reaches git as -nO:/)."""
    message = guard.decide({"tool_name": "Bash", "tool_input": {"command": "git grep -n/o selector"}})
    assert message is not None and "through PowerShell only" in message, message
    assert guard.decide({"tool_name": "Bash", "tool_input": {"command": "git log --no-textconv -1"}}) is not None


def test_the_hook_blocks_with_exit_2_and_its_sentence_on_stderr():
    def run(text):
        return subprocess.run([sys.executable, str(ROOT / "tools" / "hooks" / "reviewer_guard.py")], input=text, capture_output=True, text=True)

    def payload(command):
        return json.dumps({"tool_name": "PowerShell", "tool_input": {"command": command}})

    blocked = run(payload("git push origin HEAD"))
    assert blocked.returncode == 2 and "git push is not one of the read commands" in blocked.stderr
    allowed = run(payload("git log --no-textconv -1"))
    assert allowed.returncode == 0 and allowed.stderr == ""
    unreadable = run("{not json")
    assert unreadable.returncode == 2 and "could not read the command" in unreadable.stderr


def frontmatter(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n") or text.startswith("---\r\n"), f"{path.name} has no frontmatter on its first line"
    return text.split("---", 2)[1]


def test_the_reviewer_reads_only_and_its_shell_goes_through_the_guard():
    head = frontmatter(AGENT)
    assert re.search(r"^name: reviewer$", head, re.M) and re.search(r"^model: opus$", head, re.M)
    tools = {t.strip() for t in re.search(r"^tools: (.*)$", head, re.M).group(1).split(",")}
    assert tools == {"Read", "Grep", "Glob", "PowerShell"}, tools
    hook = "\n".join([
        "hooks:",
        "  PreToolUse:",
        '    - matcher: "Bash|PowerShell"',
        "      hooks:",
        "        - type: command",
        '          command: "${CLAUDE_PROJECT_DIR}/.venv/Scripts/python.exe"',
        '          args: ["${CLAUDE_PROJECT_DIR}/tools/hooks/reviewer_guard.py"]',
        "          timeout: 30",
        "          onFailure: block",
    ])
    assert hook in head.replace("\r\n", "\n"), "the reviewer's Bash and PowerShell are not routed through reviewer_guard.py before they run, in exec form"
    body = AGENT.read_text(encoding="utf-8")
    for words in ("SPEC", "Fusion-first", "toothless", "Skip style", "VERDICT: PASS"):
        assert words in body, words


def test_the_item_routine_runs_the_gates_in_the_method_s_order():
    head = frontmatter(SKILL)
    assert re.search(r"^name: item-done$", head, re.M) and re.search(r"^description: .+", head, re.M)
    body = SKILL.read_text(encoding="utf-8")
    # decision 425 (b): the `hamilton` subagent checks each item after the reviewer, during its trial
    steps = ["python tools/gate.py full", 'subagent_type: "reviewer"', 'subagent_type: "hamilton"', "python tools/gate.py screen", "explore pass", "python tools/items.py pass"]
    places = [body.find(step) for step in steps]
    assert all(p >= 0 for p in places) and places == sorted(places), list(zip(steps, places))


def test_the_reviewer_reports_blockers_and_majors_and_lists_minors_as_notes():
    """Decision 138 (chunk 6 item M-D): the findings table holds blockers and majors; minors are a short Notes list
    the builder decides; a docs-only diff gets no finding and the one note "docs only"; the verdict counts no minors."""
    body = AGENT.read_text(encoding="utf-8")
    for words in ("decision 138", "once per item", "on the fix alone", "## Notes", "docs only", "VERDICT: FINDINGS (B blocker, M major)"):
        assert words in body, f"the reviewer's instructions lack {words!r}"
    assert "N minor" not in body, "the verdict line still counts minors as findings"
    severity = next((line for line in body.splitlines() if line.startswith("Severity is ")), "")
    assert severity, "the reviewer's instructions have no 'Severity is ...' line"
    assert "minor" not in severity, f"minor is still a finding severity: {severity}"


def test_the_item_routine_calls_the_reviewer_once_per_item():
    """Decision 138 (chunk 6 item M-D): one round per item after its full gate, a second only on a blocker's fix and on
    the fix alone, none for a docs-only or test-only change or a message's wording; the Notes are the builder's to
    decide, never a step 0 fix or a queue row; decision 117's three-round loop and its queue path are gone (decision
    139: only the stop list and a product-facing question reach Dwayne)."""
    body = SKILL.read_text(encoding="utf-8")
    for words in ("decision 138", "once per item", "on the fix alone", "docs-only", "test-only", "Notes", "decision 139", "product-facing", "S-entry"):
        assert words in body, f"the item routine lacks {words!r}"
    for words in ("decision 117", "three review rounds", "entered in the decision queue", "round count"):
        assert words not in body, f"the item routine still holds {words!r}"
