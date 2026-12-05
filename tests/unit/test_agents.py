"""The subagents' definition files (Phase 2.5 method item M-R3; decisions 142, 310, 312 and 313): each file of
``.claude/agents`` names its model, its effort and its tools, none but the reviewer holds a tool that edits or runs, and
CLAUDE.md's Subagents rule names each one."""

from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
AGENTS = ROOT / ".claude" / "agents"

# name: (model, effort, tools), as decision 312's item M-R3 sets them out
EXPECTED = {
    "reader": ("haiku", "low", ("Read", "Grep", "Glob")),
    "view-reader": ("opus", "medium", ("Read", "Glob")),
    "researcher": ("opus", "high", ("Read", "Grep", "Glob", "WebSearch", "WebFetch")),
    "reviewer": ("opus", "xhigh", ("Read", "Grep", "Glob", "PowerShell")),
    # decision 425 (a): the file as the role doc's section 5 writes it; at xhigh since item M-R19 (Mr. Hamilton's H7,
    # decision 553 (e)), so a session at a lower effort no longer lowers the check
    "hamilton": ("opus", "xhigh", ("Read", "Grep", "Glob", "Bash")),
    # decision 535 (item M-R13): item-check's verifier, read-only as hamilton's file; at xhigh since item M-R19
    "verifier": ("opus", "xhigh", ("Read", "Grep", "Glob", "Bash")),
    # decision 540 (a) (item M-R14): fault-hunt's investigator on Fable 5.2, read-only as hamilton's file
    "investigator": ("claude-fable-5-2", None, ("Read", "Grep", "Glob", "Bash")),
}
READ_ONLY = {"Read", "Grep", "Glob", "WebSearch", "WebFetch"}
# The shells a checker holds, each held to read-only commands by a guard hook (decisions 425 (a), 433 (b), 435 (a)).
CHECKER_SHELLS = {
    "reviewer": ({"PowerShell"}, "reviewer_guard.py"),
    "hamilton": ({"Bash"}, None),
    "verifier": ({"Bash"}, None),
    "investigator": ({"Bash"}, None),
}


def frontmatter(path: Path) -> dict[str, str]:
    """The top-level ``key: value`` lines between a file's two ``---`` lines (an indented line belongs to the key above
    it and is left out)."""
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines and lines[0] == "---" and "---" in lines[1:], f"{path.name} does not start with its frontmatter"
    out = {}
    for line in lines[1 : lines.index("---", 1)]:
        if line[:1].strip() and ":" in line:
            key, value = line.split(":", 1)
            out[key.strip()] = value.strip()
    return out


def frontmatter_text(path: Path) -> str:
    lines = path.read_text(encoding="utf-8").splitlines()
    return "\n".join(lines[1 : lines.index("---", 1)])


def tools_of(head: dict[str, str]) -> tuple[str, ...]:
    return tuple(tool.strip() for tool in head.get("tools", "").split(",") if tool.strip())


MODEL_NAMES = {"haiku": "Haiku 5.5", "opus": "Opus 5.5", "claude-fable-5-2": "Fable 5.2"}  # what CLAUDE.md's rule calls each alias


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_an_agent_file_names_its_model_its_effort_and_its_tools(name):
    path = AGENTS / f"{name}.md"
    assert path.is_file(), f".claude/agents/{name}.md is missing (item M-R3)"
    head = frontmatter(path)
    model, effort, tools = EXPECTED[name]
    assert head.get("name") == name, f"{path.name} is named {head.get('name')!r}: the Agent tool calls it by its file's name"
    assert head.get("model") == model, f"{path.name} runs on {head.get('model')!r}, where item M-R3 gives it {model}"
    assert head.get("effort") == effort, f"{path.name} runs at effort {head.get('effort')!r}, where item M-R3 gives it {effort}"
    assert tools_of(head) == tools, f"{path.name} holds the tools {tools_of(head)}, where item M-R3 gives it {tools}"
    for key, value in head.items():
        assert ": " not in value or value[:1] in "\"'", (
            f"{path.name}'s {key} holds a colon and a space unquoted, which a strict YAML reader refuses: reword it or quote the value"
        )


def checker_guard_on_every_call() -> bool:
    """Whether the settings' checker guard runs on every tool call and blocks when it cannot start (decision 433 (b))."""
    import json

    settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    return any(
        group.get("matcher", "") in ("", "*") and hook.get("onFailure") == "block" and any(str(a).endswith("tools/hooks/checker_guard.py") for a in hook.get("args", []))
        for group in settings.get("hooks", {}).get("PreToolUse", [])
        for hook in group.get("hooks", [])
    )


def test_no_agent_but_the_checkers_holds_a_tool_that_edits_or_runs():
    found = sorted(path.stem for path in AGENTS.glob("*.md"))
    assert found == sorted(EXPECTED), f"the agents folder holds {found}: a new agent joins this test's table with its model, effort and tools"
    for path in sorted(AGENTS.glob("*.md")):
        head = frontmatter(path)
        assert tools_of(head), f"{path.name} has no tools line, so it would be given every tool, those that edit and run included"
        beyond = set(tools_of(head)) - READ_ONLY
        if path.stem in CHECKER_SHELLS:
            shells, own_guard = CHECKER_SHELLS[path.stem]
            assert beyond == shells, f"{path.name} holds {sorted(beyond)} beyond the reading tools, where its one shell is {sorted(shells)}"
            if own_guard:
                assert own_guard in frontmatter_text(path), f"{path.name}'s shell is held to git's read commands by the guard hook of its frontmatter"
            assert checker_guard_on_every_call(), f"{path.name}'s shell is held to reads by tools/hooks/checker_guard.py on every tool call (decision 433 (b))"
        else:
            assert not beyond, f"{path.name} holds {sorted(beyond)}: a subagent reads, and the session edits, commits and pushes (decision 142)"


def test_every_agent_with_a_shell_is_held_by_the_checker_guard():
    """M-R13's review note: an agent file with a shell is one of tools/hooks/checker_guard.py's CHECKERS, so its shell is
    held to reads whatever an agent() call gives it (decisions 433, 435 and 535)."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("checker_guard_for_agents", ROOT / "tools" / "hooks" / "checker_guard.py")
    guard = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(guard)
    assert set(CHECKER_SHELLS) <= guard.CHECKERS, f"{sorted(set(CHECKER_SHELLS) - guard.CHECKERS)} hold a shell the checker guard does not hold"


def test_claude_mds_subagents_rule_names_each_agent():
    rules = [line for line in (ROOT / "CLAUDE.md").read_text(encoding="utf-8").splitlines() if line.startswith("- **Subagents")]
    assert len(rules) == 1, "CLAUDE.md has one Subagents rule"
    for name in ("`reader`", "`view-reader`", "`researcher`", "reviewer", "`hamilton`", "`verifier`", "`investigator`"):
        assert name in rules[0], f"CLAUDE.md's Subagents rule does not name {name}, so a session cannot tell which work goes to it"
    for name, (model, effort, _) in EXPECTED.items():
        at = f"at {effort}" if effort else "at the session's effort"
        words = f"{'the reviewer' if name == 'reviewer' else f'`{name}`'} ({MODEL_NAMES[model]} {at})"
        assert words in rules[0], f"CLAUDE.md's Subagents rule does not say {words!r}, the model and effort of .claude/agents/{name}.md"
