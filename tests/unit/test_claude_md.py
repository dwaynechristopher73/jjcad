"""``CLAUDE.md`` and the rules folder (chunk 6 item M-A, decision 151), headless: CLAUDE.md under 200 lines, its INVARIANTS
block (one, holding nothing but its numbered lines) equal to the charter's section 8 (decision 148), and each rules file
scoped to its paths."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
START = "<!-- invariants: changed only by Dwayne's decision -->"
END = "<!-- /invariants -->"
_NUMBERED = re.compile(r"^\d+\. ")


def numbered(lines: list[str]) -> list[str]:
    return [line.rstrip() for line in lines if _NUMBERED.match(line)]


def claude_md_invariants(text: str) -> list[str]:
    assert text.count(START) == 1 and text.count(END) == 1, "CLAUDE.md has no INVARIANTS block, or more than one"
    block = [line for line in text.split(START, 1)[1].split(END, 1)[0].splitlines() if line.strip()]
    assert all(_NUMBERED.match(line) for line in block), f"the INVARIANTS block holds more than its numbered invariants: {block}"
    return numbered(block)


def charter_invariants(text: str) -> list[str]:
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("## 8. Invariants"))
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return numbered(lines[start:end])


def paths_of(rule: Path) -> list[str]:
    text = rule.read_text(encoding="utf-8")
    assert text.startswith("---\n"), f"{rule.name} has no frontmatter"
    front = text.split("---\n", 2)[1]
    assert front.startswith("paths:"), f"{rule.name}'s frontmatter has no paths"
    return re.findall(r'^\s*-\s*"([^"]+)"', front, re.MULTILINE)


def test_claude_md_is_under_200_lines():
    lines = (ROOT / "CLAUDE.md").read_text(encoding="utf-8").splitlines()
    assert len(lines) < 200, f"CLAUDE.md has {len(lines)} lines"


def test_the_deep_steps_row_names_only_the_runs_that_keep_the_sessions_mark():
    """Item M-R9's round 2 (S79): `tools/nightly.py` with no `--only` is the whole night, which releases the mark of the
    session that runs it; a build session reads its commands here, so this row names only the event forms."""
    row = next(line for line in (ROOT / "CLAUDE.md").read_text(encoding="utf-8").splitlines() if line.startswith("| The deep test steps"))
    commands = re.findall(r"`python tools/nightly\.py([^`]*)`", row)
    assert commands and all("--only" in c for c in commands), row


def test_the_invariants_block_is_the_charters_section_8_word_for_word():
    ours = claude_md_invariants((ROOT / "CLAUDE.md").read_text(encoding="utf-8"))
    charter = charter_invariants((ROOT / "docs" / "research" / "jjcad-charter.md").read_text(encoding="utf-8"))
    assert len(charter) == 11 and ours == charter  # invariant 11 (decision 424)


def test_the_ui_job_words_are_kept_out_of_any_other_commits_subject_where_no_hook_refuses_them():
    """Item M-R34, item-check round 1 row 4: the hosted ui job reads the whole message for its words ("hand-off", "fix
    run N", "item pass <ID>"), and the commit guard refuses them only in a body whose subject lacks them; so CLAUDE.md's
    Runs line and the routine's step 6 keep them out of any other commit's subject, the half no hook holds."""
    workflow = (ROOT / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8")
    assert "contains(github.event.head_commit.message, 'hand-off')" in workflow
    runs = next(line for line in (ROOT / "CLAUDE.md").read_text(encoding="utf-8").splitlines() if line.startswith("- **Runs"))
    assert "keep those words out of any other commit's subject" in runs, runs
    routine = (ROOT / ".claude" / "skills" / "item-done" / "SKILL.md").read_text(encoding="utf-8")
    assert "no other commit's subject holds those words" in routine


def test_each_rules_file_is_scoped_to_its_paths():
    rules = ROOT / ".claude" / "rules"
    assert paths_of(rules / "ui-and-tests.md") == ["tests/ui/**", "jjcad/ui/**", "jjcad/plugins/**"]
    assert paths_of(rules / "sketch.md") == ["jjcad/core/sketch/**", "jjcad/plugins/sketch/**", "tests/ui/sketch/**"]
