"""The no-compaction hook (Phase 2.5 method item M-R7, decision 315), headless: ``tools/hooks/no_compact.py`` answers
exit 2 with one line for a manual and for an automatic compaction, ``.claude/settings.json`` runs it for every
``PreCompact``, and CLAUDE.md's hand-off rule names it."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
HOOK = REPO / "tools" / "hooks" / "no_compact.py"


def run_hook(text: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(HOOK)], input=text, capture_output=True, text=True, timeout=60)


def the_one_line(proc: subprocess.CompletedProcess) -> str:
    assert proc.returncode == 2, f"the hook answered exit {proc.returncode}, where only exit 2 refuses a compaction: {proc.stderr!r}"
    lines = proc.stderr.strip().splitlines()
    assert len(lines) == 1, f"the hook's reason is one line, not {len(lines)}: {proc.stderr!r}"
    assert proc.stdout == "", "the hook prints nothing but its reason"
    return lines[0]


@pytest.mark.parametrize("trigger, words", [("manual", "a manual compaction (/compact)"), ("auto", "an automatic compaction")])
def test_a_compaction_is_refused_with_one_line(trigger, words):
    payload = {"session_id": "s", "hook_event_name": "PreCompact", "trigger": trigger, "custom_instructions": "", "cwd": str(REPO)}
    line = the_one_line(run_hook(json.dumps(payload)))
    assert words in line and "decision 315" in line and "hand off" in line, f"the reason does not say what was refused, why and what to do: {line}"


DEEP = "[" * 100_000  # json's reader gives up on it with a RecursionError, which is no ValueError


@pytest.mark.parametrize(
    "text",
    ["", "not json", "[]", '{"hook_event_name": "PreCompact"}', '{"trigger": "something new"}', '{"trigger": ["a", "list"]}', DEEP],
    ids=lambda text: text[:30],
)
def test_an_input_the_hook_cannot_read_is_refused_too(text):
    assert "refuses a compaction" in the_one_line(run_hook(text)), "the hook runs for PreCompact alone, so whatever its input, a compaction is refused"


def test_the_settings_file_runs_the_hook_for_every_compaction():
    settings = json.loads((REPO / ".claude" / "settings.json").read_text(encoding="utf-8"))
    entries = settings["hooks"].get("PreCompact", [])
    found = [(entry, hook) for entry in entries for hook in entry["hooks"] if "no_compact.py" in json.dumps(hook)]
    assert len(found) == 1, f"one PreCompact hook runs tools/hooks/no_compact.py, not {len(found)}"
    entry, hook = found[0]
    assert entry.get("matcher", "") in ("", "*"), (
        f"the hook's matcher {entry.get('matcher')!r} leaves a kind of compaction out: it runs for manual and auto alike"
    )
    assert hook["type"] == "command" and hook["command"] == "${CLAUDE_PROJECT_DIR}/.venv/Scripts/python.exe", (
        "the hook runs in exec form on the project's own python"
    )
    assert hook["args"] == ["${CLAUDE_PROJECT_DIR}/tools/hooks/no_compact.py"]
    assert hook.get("onFailure") == "block", "a hook that cannot start refuses the compaction too"


def test_claude_mds_hand_off_rule_names_the_hook():
    rules = [line for line in (REPO / "CLAUDE.md").read_text(encoding="utf-8").splitlines() if line.startswith("- **The hand-off")]
    assert len(rules) == 1, "CLAUDE.md has one hand-off rule"
    assert "tools/hooks/no_compact.py" in rules[0] and "decision 315" in rules[0], "CLAUDE.md's hand-off rule does not name the hook that refuses a compaction"
