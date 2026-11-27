"""Decision 428's guardrails 1 and 3 in a JJ CAD session: Claude Code's agent teams pinned off in the project's settings
(a reviewer or ``hamilton`` called by name stays a subagent), and no ultracode (a prompt holding the keyword is refused
by ``tools/hooks/no_ultracode.py``, a UserPromptSubmit hook that blocks when it cannot start)."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
HOOK = ROOT / "tools" / "hooks" / "no_ultracode.py"
SETTINGS = ROOT / ".claude" / "settings.json"


def _load():
    spec = importlib.util.spec_from_file_location("no_ultracode", HOOK)
    module = importlib.util.module_from_spec(spec)
    sys.modules["no_ultracode"] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


guard = _load()


def test_agent_teams_are_pinned_off_in_the_projects_settings():
    env = json.loads(SETTINGS.read_text(encoding="utf-8")).get("env", {})
    assert env.get("CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS") == "0", "agent teams are not pinned off (decision 428, guardrail 1)"


# Decision 449 (a): Claude Code's own path form (code.claude.com/docs/en/permissions, "How path patterns match": "On
# Windows, paths are normalized to POSIX form before matching. `C:\Users\alice` becomes `/c/Users/alice`"; "`//path`
# | Absolute path from filesystem root"); a Bash or PowerShell rule matches the command's text ("`*` standing in for any
# text"), so it narrows the shells' reach and is not a boundary (the key's passphrase in ssh-agent is, decision 449).
SSH_DENY = (
    "Read(//c/Users/dwayn/.ssh/**)",
    "Edit(//c/Users/dwayn/.ssh/**)",
    "Read(~/.ssh/**)",
    "Edit(~/.ssh/**)",
    "Bash(*.ssh*)",
    "PowerShell(*.ssh*)",
)


def test_the_ssh_folder_is_denied_to_the_file_tools_and_the_shells():
    permissions = json.loads(SETTINGS.read_text(encoding="utf-8")).get("permissions", {})
    deny = permissions.get("deny", [])
    missing = [rule for rule in SSH_DENY if rule not in deny]
    assert not missing, f"the .ssh folder is not denied by {missing} (decision 449 (a))"
    allowing = [rule for kind in ("allow", "ask") for rule in permissions.get(kind, []) if ".ssh" in rule.lower()]
    assert not allowing, f"a rule names the .ssh folder outside deny: {allowing}"


@pytest.mark.parametrize("prompt", ["ultracode: build E14", "please run this in ULTRACODE mode", "Use UltraCode for the review"])
def test_a_prompt_holding_the_keyword_is_refused(prompt):
    assert guard.decide({"prompt": prompt})


@pytest.mark.parametrize("prompt", ["Build E14 through the item routine.", "ultra code is two words", ""])
def test_any_other_prompt_goes_through(prompt):
    assert guard.decide({"prompt": prompt}) is None


def test_the_hook_refuses_with_exit_2_and_blocks_when_it_cannot_start():
    refused = subprocess.run([sys.executable, str(HOOK)], input=json.dumps({"prompt": "ultracode now"}), capture_output=True, text=True, encoding="utf-8")
    assert refused.returncode == 2 and "decision 428" in refused.stderr, refused
    passed = subprocess.run([sys.executable, str(HOOK)], input=json.dumps({"prompt": "go on"}), capture_output=True, text=True, encoding="utf-8")
    assert passed.returncode == 0 and not passed.stderr, passed
    hooks = [
        hook
        for group in json.loads(SETTINGS.read_text(encoding="utf-8"))["hooks"].get("UserPromptSubmit", [])
        for hook in group["hooks"]
        if any(str(arg).endswith("tools/hooks/no_ultracode.py") for arg in hook.get("args", []))
    ]
    assert len(hooks) == 1 and hooks[0].get("onFailure") == "block", hooks
