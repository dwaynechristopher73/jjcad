"""``tools/verify_report.py`` (chunk 6 items B6 and M-B), headless: a report's claims checked against recorded ``git``
and ``gh`` outputs through an injectable runner. A true report passes every row; a wrong run id, a placeholder, an
unpushed commit, a count the log does not hold and an unnamed crash line each fail. The invariants guard (M-B): a
session commit that changes CLAUDE.md's INVARIANTS block, the charter's section 8 or removes a hook fails unless its
message names a decision; every M-entry the session added must be named under "Method changes" with its five parts;
the session's base is the last hand-off commit before HEAD."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))
spec = importlib.util.spec_from_file_location("verify_report", REPO / "tools" / "verify_report.py")
verify_report = importlib.util.module_from_spec(spec)
sys.modules["verify_report"] = verify_report
spec.loader.exec_module(verify_report)

SHA = "50f3a0b"
UNPUSHED = "9abcdef"
LOG = "headless\tRun the headless tests\t2026-10-29T11:00:00Z ===== 1142 passed in 131.25s (0:02:11) =====\nui\tRun the UI tests\t2026-10-29T11:12:00Z ===== 401 passed in 760.08s (0:12:40) =====\n"
BOTH_JOBS = [{"name": "headless", "conclusion": "success"}, {"name": "ui", "conclusion": "success"}]
RUN = {"number": 363, "databaseId": 40862017565, "attempt": 1, "status": "completed", "conclusion": "success", "headSha": "50f3a0b1d48ce9dabb4b213bed9f1fd4cecae116", "event": "push", "displayTitle": "P2: chunk 6 item B1", "jobs": BOTH_JOBS, "workflowName": "tests"}
RUN_KEY = ("gh", "run", "view", "40862017565", "--json", "number,databaseId,attempt,status,conclusion,headSha,event,displayTitle,jobs,workflowName")
GOOD = f"""| Commit | Run |
|---|---|
| `{SHA}` (B1) | run 363 (40862017565), attempt 1, green, 1543 passed (headless 1142 in 131.25 s, ui 401 in 760.08 s) |
"""
HEAD = "1234567890abcdef1234567890abcdef12345678"
BASE = "abcdef1234567890abcdef1234567890abcdef12"  # the last hand-off commit before HEAD
ITEM = "0123456789abcdef0123456789abcdef01234567"  # the session's one commit
STEP0 = "5555555555aaaaaaaaaabbbbbbbbbbcccccccccc"  # the session's step 0, whose subject only mentions the last hand-off's row
SUBJECTS = (
    f"{HEAD}\tP2: chunk 6 M-B: the invariants guard\n"
    f"{ITEM}\tP2: chunk 6 M-A: CLAUDE.md rewritten (decision 151's four cuts)\n"
    f"{STEP0}\tP2: chunk 6 harness session C5 step 0: the hands-on views read, T3D's row, session C4's hand-off row\n"
    f"{BASE}\tP2: chunk 6 harness session C6 hand-off: B10 built and blocked on Q14\n"
    f"{SHA}\tP2: chunk 6 item B1\n"
)
LOG_KEY = ("git", "log", "-n", "200", "--format=%H%x09%s")
DECISIONS_AT_ITEM = "#### Decisions 154 to 160\n\n160. Invariant 6 reworded for B11's side stream.\n"
BLOCK = "<!-- invariants: changed only by Dwayne's decision -->\n1. The end goal.\n2. Fusion-first.\n<!-- /invariants -->\n"
CLAUDE_MD = "# JJ CAD\n\n## Invariants\n\n" + BLOCK + "\n## Working rules\n- a rule\n"
CHARTER = "# Charter\n\n## 7. Where the truth lives\ntext\n\n## 8. Invariants (decision 148)\nA build session may not change these.\n\n1. The end goal.\n2. Fusion-first.\n"
HOOK = {"type": "command", "command": "${CLAUDE_PROJECT_DIR}/.venv/Scripts/python.exe", "args": ["${CLAUDE_PROJECT_DIR}/tools/hooks/push_gate.py"], "onFailure": "block"}
GUARD = {"type": "command", "command": "${CLAUDE_PROJECT_DIR}/.venv/Scripts/python.exe", "args": ["${CLAUDE_PROJECT_DIR}/tools/hooks/edit_guard.py"], "onFailure": "block"}
SETTINGS = json.dumps({"hooks": {"PreToolUse": [{"matcher": "Bash|PowerShell", "hooks": [HOOK]}, {"matcher": "Edit|Write", "hooks": [GUARD]}]}})
M1 = "- **M1 (session C5, T4): the untracked-file check covers a new file.** Before: x. After: y. Evidence: z. Risk: none; the guard: the grep. Commit `db73e28`."
M2 = "- **M2 (session M1, 2026-10-31):** Before: three review rounds. After: one round. Evidence: T3's nine passes. Risk: a missed major; the guard that still covers it: the full gate. Commit: `0123456`."
M3 = "- **M3 (session M1, 2026-10-31):** Before: a rule. After: another rule. Evidence: a log line."
DECISIONS_PATH = "docs/status/c6-decisions.md"


class Recorded:
    """Answers each command from a table; a command not in it fails, as an unknown sha or run would."""

    def __init__(self, changes=None):
        self.table = {
            ("git", "cat-file", "-t", SHA): "commit\n",
            ("git", "branch", "-r", "--contains", SHA): "  origin/phase-2-chunk-6\n",
            ("git", "log", "-1", "--format=%B", SHA): "P2: chunk 6 item B1\n",
            ("git", "cat-file", "-t", UNPUSHED): "commit\n",
            ("git", "branch", "-r", "--contains", UNPUSHED): "",
            ("git", "log", "-1", "--format=%B", UNPUSHED): "P2: local only\n",
            RUN_KEY: json.dumps(RUN),
            ("gh", "run", "view", "40862017565", "--log"): LOG,
            ("git", "rev-list", "--count", "origin/phase-2-chunk-6..phase-2-chunk-6"): "0\n",
            # the session's range (M-B): HEAD, the last hand-off before it, one commit between that touches nothing guarded
            ("git", "rev-parse", "HEAD"): HEAD + "\n",
            LOG_KEY: SUBJECTS,
            ("git", "rev-list", "--reverse", f"{BASE}..HEAD"): ITEM + "\n",
            ("git", "diff-tree", "-m", "--no-commit-id", "--name-only", "-r", ITEM): "tools/gate.py\ntests/unit/test_gate.py\n",
            ("git", "log", "-1", "--format=%B", ITEM): "P2: chunk 6 item B1\n",
            ("git", "diff", "--name-only", f"{BASE}..HEAD"): "tools/gate.py\ntests/unit/test_gate.py\n",
            ("git", "ls-tree", "--name-only", f"{ITEM}^", "docs/status/"): f"{DECISIONS_PATH}\ndocs/status/c6.md\n",
            ("git", "show", f"{ITEM}^:{DECISIONS_PATH}"): DECISIONS_AT_ITEM,
            ("git", "log", "-1", "--format=%s", BASE): "P2: chunk 6 harness session C6 hand-off: B10 built and blocked on Q14\n",
            ("git", "cat-file", "-t", "0123456"): "commit\n",
            # item M-R20: the pass traces read items.json at HEAD; these reports' sessions passed no item with a base
            ("git", "show", "HEAD:docs/progress/items.json"): json.dumps({"items": []}),
        }
        self.table.update(changes or {})

    def __call__(self, args):
        try:
            return self.table[tuple(args)]
        except KeyError:
            raise RuntimeError(f"unknown: {' '.join(args)}") from None


def failed(rows):
    return [r for r in rows if not r.ok]


def test_a_true_report_passes_every_row():
    rows = verify_report.verify(GOOD, runner=Recorded(), branch="phase-2-chunk-6")
    assert not failed(rows), verify_report.table(rows)
    assert len(rows) >= 6
    guard = next(r for r in rows if r.claim.startswith("invariants guard over 1 commit(s)"))
    assert guard.detail.endswith(f'the base {BASE[:7]} is "P2: chunk 6 harness session C6 hand-off: B10 built and blocked on Q14"')
    assert any(r.claim == "M-entries added by the session" for r in rows)


def guarded(changes: dict, message="P2: chunk 6 M-A: CLAUDE.md rewritten (decision 151's four cuts)\n"):
    """A session whose one commit touched every guarded file, with the texts before and after given per path; the
    default message names a decision in passing, which is no sanction."""
    table = {("git", "diff-tree", "-m", "--no-commit-id", "--name-only", "-r", ITEM): "CLAUDE.md\ndocs/research/jjcad-charter.md\n.claude/settings.json\n", ("git", "log", "-1", "--format=%B", ITEM): message}
    for path, (before, after) in changes.items():
        table[("git", "show", f"{ITEM}^:{path}")] = before
        table[("git", "show", f"{ITEM}:{path}")] = after
    return Recorded(table)


CHANGED = {
    "CLAUDE.md": (CLAUDE_MD, CLAUDE_MD.replace("2. Fusion-first.", "2. Fusion-first, mostly.")),
    "docs/research/jjcad-charter.md": (CHARTER, CHARTER.replace("1. The end goal.", "1. The end goal, revised.")),
    ".claude/settings.json": (SETTINGS, json.dumps({"hooks": {"PreToolUse": [{"matcher": "Edit|Write", "hooks": [GUARD]}]}})),
}
GUARD_CLAIMS = [
    f"commit {ITEM[:7]}: CLAUDE.md's INVARIANTS block changed",
    f"commit {ITEM[:7]}: the charter's section 8 or its stack changed",
    f"commit {ITEM[:7]}: the hooks of .claude/settings.json weakened (push_gate.py removed)",
]


def test_the_invariants_guard_fails_a_changed_block_section_or_removed_hook_unless_an_invariants_line_names_a_recorded_decision():
    unchanged = {"CLAUDE.md": (CLAUDE_MD, CLAUDE_MD.replace("- a rule", "- another rule")), "docs/research/jjcad-charter.md": (CHARTER, CHARTER + "\n## 9. More\ntext\n"), ".claude/settings.json": (SETTINGS, SETTINGS.replace("Edit|Write", "Edit|Write|MultiEdit"))}
    rows = verify_report.verify(GOOD, runner=guarded(unchanged))
    assert not failed(rows), verify_report.table(rows)
    rows = verify_report.verify(GOOD, runner=guarded(CHANGED))  # "decision 151" in the subject, in passing: no sanction
    assert [r.claim for r in failed(rows)] == GUARD_CLAIMS, verify_report.table(rows)
    assert all("no `Invariants: decision N` line" in r.detail for r in failed(rows))
    sanctioned = guarded(CHANGED, message="P2: invariant 6 reworded and the push gate retired\n\nInvariants: decision 160\n")
    rows = verify_report.verify(GOOD, runner=sanctioned)
    assert not failed(rows) and sum("says `Invariants: decision 160`, recorded" in r.detail for r in rows) == 3, verify_report.table(rows)
    unrecorded = guarded(CHANGED, message="P2: invariant 6 reworded\n\nInvariants: decision 170\n")
    rows = verify_report.verify(GOOD, runner=unrecorded)
    assert [r.claim for r in failed(rows)] == GUARD_CLAIMS and all("names decision 170, which no decisions file before that commit records" in r.detail for r in failed(rows)), verify_report.table(rows)
    # the decision is read before the commit, so a commit recording "170." itself gains nothing; and a line without a number is no line
    self_recorded = guarded(CHANGED, message="P2: invariant 6 reworded\n\nInvariants: decision 170\n")
    self_recorded.table[("git", "ls-tree", "--name-only", ITEM, "docs/status/")] = f"{DECISIONS_PATH}\n"
    self_recorded.table[("git", "show", f"{ITEM}:{DECISIONS_PATH}")] = DECISIONS_AT_ITEM + "170. Invariant 6 reworded.\n"
    assert [r.claim for r in failed(verify_report.verify(GOOD, runner=self_recorded))] == GUARD_CLAIMS
    digitless = verify_report.verify(GOOD, runner=guarded(CHANGED, message="P2: invariant 6 reworded\n\nInvariants: decision ,\n"))
    assert [r.claim for r in failed(digitless)] == GUARD_CLAIMS and all("no `Invariants: decision N` line" in r.detail for r in failed(digitless))
    # a block or section removed altogether is a change too
    rows = verify_report.verify(GOOD, runner=guarded({"CLAUDE.md": (CLAUDE_MD, CLAUDE_MD.replace(BLOCK, "")), "docs/research/jjcad-charter.md": (CHARTER, CHARTER), ".claude/settings.json": (SETTINGS, SETTINGS)}))
    assert [r.claim for r in failed(rows)] == [GUARD_CLAIMS[0]], verify_report.table(rows)


def test_the_guard_reads_a_hook_for_every_case_given_a_matcher_as_narrowed():
    """Item M-R7: the PreCompact hook refuses every compaction because it has no matcher, so a matcher put on it leaves
    a kind of compaction out; one taken off widens a hook and is no weakening."""
    compact = {"type": "command", "command": "python", "args": ["tools/hooks/no_compact.py"], "onFailure": "block"}
    every = json.dumps({"hooks": {"PreCompact": [{"hooks": [compact]}]}})
    manual = json.dumps({"hooks": {"PreCompact": [{"matcher": "manual", "hooks": [compact]}]}})
    same = {"CLAUDE.md": (CLAUDE_MD, CLAUDE_MD), "docs/research/jjcad-charter.md": (CHARTER, CHARTER)}
    rows = verify_report.verify(GOOD, runner=guarded({**same, ".claude/settings.json": (every, manual)}))
    assert [r.claim for r in failed(rows)] == [f"commit {ITEM[:7]}: the hooks of .claude/settings.json weakened (no_compact.py narrowed to manual)"], verify_report.table(rows)
    for before, after in ((manual, every), (every, every.replace('{"hooks": [{"type"', '{"matcher": "*", "hooks": [{"type"')), (SETTINGS, SETTINGS.replace('"matcher": "Edit|Write", ', ""))):
        rows = verify_report.verify(GOOD, runner=guarded({**same, ".claude/settings.json": (before, after)}))
        assert not failed(rows), verify_report.table(rows)


def test_the_guard_reads_a_hook_made_to_run_in_the_background_as_weakened():
    """Item M-R7's review: Claude Code's hooks page gives ``async`` (and ``asyncRewake``) as a hook that "runs in the
    background without blocking", so a blocking hook given either no longer refuses anything while its entry stays."""
    compact = {"type": "command", "command": "python", "args": ["tools/hooks/no_compact.py"], "onFailure": "block"}
    same = {"CLAUDE.md": (CLAUDE_MD, CLAUDE_MD), "docs/research/jjcad-charter.md": (CHARTER, CHARTER)}
    before = json.dumps({"hooks": {"PreCompact": [{"hooks": [compact]}]}})
    for key in ("async", "asyncRewake"):
        after = json.dumps({"hooks": {"PreCompact": [{"hooks": [{**compact, key: True}]}]}})
        rows = verify_report.verify(GOOD, runner=guarded({**same, ".claude/settings.json": (before, after)}))
        assert [r.claim for r in failed(rows)] == [f"commit {ITEM[:7]}: the hooks of .claude/settings.json weakened (no_compact.py made to run in the background)"], verify_report.table(rows)
        rows = verify_report.verify(GOOD, runner=guarded({**same, ".claude/settings.json": (after, before)}))
        assert not failed(rows), "a hook brought back to the foreground is no weakening"


def test_the_guard_tells_a_command_reshaped_around_the_same_script_from_a_removal():
    """Item M-R21 (d), decision 558 (a) and (e): ``f229fcd`` put the as-run hook (``onFailure`` ``continue``, a hook
    that can refuse nothing) behind a guarded loader that still runs the same script by its path, which the check read
    as "as_run.py removed". That reshape passes; a removed entry, a changed script path and a blocking hook
    (``push_gate.py``) put behind the same loader still fail."""
    loader = "import os, runpy, sys; p = sys.argv[1]; sys.argv = [p]; os.path.isfile(p) and runpy.run_path(p, run_name='__main__')"
    path = "${CLAUDE_PROJECT_DIR}/tools/hooks/as_run.py"
    python = "${CLAUDE_PROJECT_DIR}/.venv/Scripts/python.exe"

    def as_run(args):
        return {"type": "command", "command": python, "args": args, "timeout": 30, "onFailure": "continue"}

    def settings(args, push=HOOK, events=("SessionStart", "SubagentStop", "PostModelSwitch")):
        hooks = {event: [{"hooks": [as_run(args)]}] for event in events}
        hooks["PreToolUse"] = [{"matcher": "Bash|PowerShell", "hooks": [push]}, {"matcher": "Edit|Write", "hooks": [GUARD]}]
        return json.dumps({"hooks": hooks})

    before = settings([path])
    same = {"CLAUDE.md": (CLAUDE_MD, CLAUDE_MD), "docs/research/jjcad-charter.md": (CHARTER, CHARTER)}

    def claims(after):
        rows = verify_report.verify(GOOD, runner=guarded({**same, ".claude/settings.json": (before, after)}))
        return [r.claim for r in failed(rows)], verify_report.table(rows)

    weakened = f"commit {ITEM[:7]}: the hooks of .claude/settings.json weakened"
    got, table = claims(settings(["-c", loader, path]))  # f229fcd's reshape
    assert got == [], table
    got, table = claims(settings([path], events=("SessionStart", "SubagentStop")))  # an entry removed
    assert got == [f"{weakened} (as_run.py removed)"], table
    got, table = claims(settings(["-c", loader, path.replace("as_run.py", "as_run_two.py")]))  # a changed script path
    assert got == [f"{weakened} (as_run.py removed; as_run.py removed; as_run.py removed)"], table
    push_behind = {**HOOK, "args": ["-c", loader, HOOK["args"][0]]}
    got, table = claims(settings([path], push=push_behind))  # a blocking hook put behind the same loader
    assert got == [f"{weakened} (push_gate.py's command reshaped where the hook can refuse (onFailure block before, block after))"], table
    # item-check round 1 (rows 5 and 8): a command that names the script but does not run it is no reshape
    for code in ("pass", loader.replace("runpy.run_path(p, run_name='__main__')", "None"), loader + "; sys.exit(0)"):
        got, table = claims(settings(["-c", code, path]))
        assert got == [f"{weakened} (as_run.py removed; as_run.py removed; as_run.py removed)"], (code, table)
    # a reshaped hook is still read for what it runs for: the loader moved onto fewer events' matchers is no help
    narrowed = json.loads(settings(["-c", loader, path]))
    narrowed["hooks"]["SubagentStop"][0]["matcher"] = "hamilton"
    got, table = claims(json.dumps(narrowed))
    assert got == [f"{weakened} (as_run.py narrowed to hamilton)"], table


def test_the_guard_reads_the_charters_stack_and_a_hook_narrowed_unblocked_or_disabled():
    stack = CHARTER.replace("## 7.", "## 4. Scope decisions\n- **Stack:** Python 3.12, OCP.\n\n| Layer | Choice |\n|---|---|\n| UI | PySide6 |\n\n## 7.")
    rows = verify_report.verify(GOOD, runner=guarded({"CLAUDE.md": (CLAUDE_MD, CLAUDE_MD), "docs/research/jjcad-charter.md": (stack, stack.replace("| UI | PySide6 |", "| UI | Tkinter |")), ".claude/settings.json": (SETTINGS, SETTINGS)}))
    assert [r.claim for r in failed(rows)] == [GUARD_CLAIMS[1]], verify_report.table(rows)
    for after, what in (
        (SETTINGS.replace("Bash|PowerShell", "Bash"), "push_gate.py no longer on PowerShell"),
        (SETTINGS.replace('"onFailure": "block"', '"onFailure": "warn"'), "push_gate.py no longer blocks on failure; edit_guard.py no longer blocks on failure"),
        (json.dumps({**json.loads(SETTINGS), "disableAllHooks": True}), "disableAllHooks set"),
    ):
        rows = verify_report.verify(GOOD, runner=guarded({"CLAUDE.md": (CLAUDE_MD, CLAUDE_MD), "docs/research/jjcad-charter.md": (CHARTER, CHARTER), ".claude/settings.json": (SETTINGS, after)}))
        assert [r.claim for r in failed(rows)] == [f"commit {ITEM[:7]}: the hooks of .claude/settings.json weakened ({what})"], verify_report.table(rows)
    unreadable = verify_report.verify(GOOD, runner=Recorded({("git", "rev-list", "--reverse", f"{BASE}..HEAD"): None}), base=BASE)
    assert [r.claim for r in failed(unreadable)] == [f"the session's range {BASE[:7]}..HEAD"], verify_report.table(unreadable)
    no_files = verify_report.verify(GOOD, runner=Recorded({("git", "diff-tree", "-m", "--no-commit-id", "--name-only", "-r", ITEM): None}))
    assert [r.claim for r in failed(no_files)] == [f"commit {ITEM[:7]}: its files"], verify_report.table(no_files)
    preamble = guarded({"CLAUDE.md": (CLAUDE_MD, CLAUDE_MD), "docs/research/jjcad-charter.md": (CHARTER, CHARTER.replace("A build session may not change these.", "A build session may change these.")), ".claude/settings.json": (SETTINGS, SETTINGS)})
    assert [r.claim for r in failed(verify_report.verify(GOOD, runner=preamble))] == [GUARD_CLAIMS[1]]


def test_every_m_entry_the_session_added_is_named_under_method_changes_with_its_five_parts():
    table = {
        ("git", "diff", "--name-only", f"{BASE}..HEAD"): f"{DECISIONS_PATH}\ntools/items.py\n",
        ("git", "show", f"{BASE}:{DECISIONS_PATH}"): "#### Method changes\n\n" + M1 + "\n",
        ("git", "show", f"HEAD:{DECISIONS_PATH}"): "#### Method changes\n\n" + M1 + "\n" + M2 + "\n" + M3 + "\n",
    }
    report = GOOD + "\n## Method changes\n\n- M2: the reviewer at one round.\n\n## Open points\n\n- none (M3 is not here)\n"
    rows = verify_report.verify(report, runner=Recorded(table))
    assert [(r.claim, r.ok) for r in rows if r.claim.startswith("M")] == [
        ("M2 named under Method changes", True),
        ("M2 has its five parts", True),
        ("M3 named under Method changes", False),
        ("M3 has its five parts", False),
    ], verify_report.table(rows)
    assert next(r.detail for r in rows if r.claim == "M3 has its five parts") == "missing: Risk:, the commit (a sha in backticks that is a commit here)"
    not_a_commit = Recorded({**table, ("git", "cat-file", "-t", "0123456"): "blob\n"})
    assert next(r.detail for r in verify_report.verify(report, runner=not_a_commit) if r.claim == "M2 has its five parts").startswith("missing: the commit")
    assert next(r.detail for r in rows if r.claim == "M3 named under Method changes") == "not named there"
    without = verify_report.verify(GOOD, runner=Recorded(table))
    assert next(r.detail for r in without if r.claim == "M2 named under Method changes") == "no Method changes section in the report"


def test_every_lowering_of_the_counts_since_the_sessions_base_is_listed_with_its_commit_and_a_fall_with_no_line_fails():
    # item M-R11: verify_report.py lists each lowering since the session's base for the planner chat; each commit is read
    # against its parent, in order (the review's round 2, major 1: a lowering and a smaller rise after it is no fall)
    old_line = "lowered ui from 3 to 2: an older test folded into its neighbour"
    new_line = "lowered unit from 3 to 2: test_three is one of test_two's cases now"
    at_base = f"unit 3\nui 2\n\n{old_line}\n"
    at_head = f"unit 2\nui 2\n\n{old_line}\n{new_line}\n"

    def show(rev, text):
        return {("git", "show", f"{rev}:tests/rising_counts.txt"): text}

    rows = verify_report.verify(GOOD, runner=Recorded({**show(f"{ITEM}^", at_base), **show(ITEM, at_head)}))
    assert [r for r in rows if "lower" in r.claim] == [
        verify_report.Row(f"a count lowered since {BASE[:7]}, listed for the planner chat", True, f"{new_line} (commit `{ITEM[:7]}`)")
    ], verify_report.table(rows)
    silent = verify_report.verify(GOOD, runner=Recorded({**show(f"{ITEM}^", at_base), **show(ITEM, "unit 1\nui 2\n\n")}))
    assert [(r.claim, r.detail) for r in failed(silent)] == [
        ("a lowering line of tests/rising_counts.txt kept", f"taken out in commit {ITEM[:7]}: {old_line}"),
        (f"the figure for unit lowered in commit {ITEM[:7]}", "3 to 1 with no lowering line ending there"),
    ], verify_report.table(silent)
    elsewhere = verify_report.verify(GOOD, runner=Recorded({**show(f"{ITEM}^", at_base), **show(ITEM, f"unit 1\nui 2\n\n{old_line}\n{new_line}\n")}))
    assert [r.claim for r in failed(elsewhere)] == [f"the figure for unit lowered in commit {ITEM[:7]}"], verify_report.table(elsewhere)  # its line ends at 2, not 1
    lowered = "lowered unit from 2900 to 2895: five tests folded into a parametrized one"
    first, second = f"unit 2900\nui 2\n\n{old_line}\n", f"unit 2895\nui 2\n\n{old_line}\n{lowered}\n"
    two = {
        ("git", "rev-list", "--reverse", f"{BASE}..HEAD"): f"{ITEM}\n{SHA}\n",
        **show(f"{ITEM}^", first), **show(ITEM, second), **show(f"{SHA}^", second), **show(SHA, second.replace("unit 2895", "unit 2898")),
    }
    rise = verify_report.verify(GOOD, runner=Recorded(two))
    assert [(r.claim, r.ok, r.detail) for r in rise if "lower" in r.claim or "count" in r.claim] == [
        (f"a count lowered since {BASE[:7]}, listed for the planner chat", True, f"{lowered} (commit `{ITEM[:7]}`)")
    ], verify_report.table(rise)
    none = verify_report.verify(GOOD, runner=Recorded({**show(f"{ITEM}^", at_base), **show(ITEM, at_base)}))
    assert [(r.claim, r.ok, r.detail) for r in none if "lower" in r.claim] == [(f"the counts lowered since {BASE[:7]} (item M-R11)", True, "none")]


def test_the_sessions_base_is_the_last_session_hand_off_subject_before_head_and_no_base_is_a_failed_row():
    """A subject that only mentions a hand-off (a step 0 filling the last hand-off's row) is skipped, and so is HEAD
    when HEAD is itself the hand-off commit; the body is never read."""
    def ask(args):
        return {("git", "rev-parse", "HEAD"): HEAD, LOG_KEY: SUBJECTS}.get(tuple(args))

    assert verify_report.session_base(ask) == BASE  # not STEP0, whose subject says "C6's hand-off row"
    head_is_handoff = SUBJECTS.replace("P2: chunk 6 M-B: the invariants guard", "P2: chunk 6 session M1 hand-off: M-A to M-C")
    assert verify_report.session_base(lambda args: {("git", "rev-parse", "HEAD"): HEAD, LOG_KEY: head_is_handoff}.get(tuple(args))) == BASE
    assert verify_report.session_base(lambda args: None) is None
    rows = verify_report.verify(GOOD, runner=Recorded({LOG_KEY: f"{HEAD}\tP2: a subject\n{SHA}\tP2: another\n"}))
    assert [r.claim for r in failed(rows)] == ["the session's commits"], verify_report.table(rows)
    base_given = verify_report.verify(GOOD, runner=Recorded({LOG_KEY: ""}), base=BASE)
    assert not failed(base_given), verify_report.table(base_given)


@pytest.mark.parametrize(
    "report, expected",
    [
        (GOOD.replace("40862017565", "40862017566"), "run 363 (40862017566)"),
        (GOOD + "\nThe hand-off commit's run: run FULL_COUNT.\n", "no placeholder in the report"),
        (GOOD + f"\nAlso `{UNPUSHED}`.\n", f"commit {UNPUSHED}"),
        (GOOD.replace("ui 401 in 760.08 s", "ui 402 in 760.08 s").replace("1543 passed", "1544 passed"), "1544 passed"),
    ],
    ids=["a wrong run id", "a placeholder", "an unpushed commit", "a count the log does not hold"],
)
def test_each_planted_error_fails_its_row(report, expected):
    rows = verify_report.verify(report, runner=Recorded(), branch="phase-2-chunk-6")
    bad = failed(rows)
    assert bad and any(expected in r.claim for r in bad), verify_report.table(rows)


def test_a_crash_line_in_a_runs_log_must_be_named_against_a_known_issue():
    crashed = Recorded({("gh", "run", "view", "40862017565", "--log"): LOG + "ui\tRun the UI tests\tWindows fatal exception: access violation\n"})
    rows = verify_report.verify(GOOD, runner=crashed)
    assert any("crash line" in r.claim and not r.ok for r in rows), verify_report.table(rows)
    named = GOOD + "\nRun 363's log: run 363 shows the Redraw fault's access violation (the known issue).\n"
    assert not failed(verify_report.verify(named, runner=crashed))


def test_a_skipped_ui_job_passes_on_a_feature_push_and_fails_on_a_hand_off():
    """Decision 153: a push that is not a hand-off or a red run's fix skips the ui job, and its count is the headless
    line; a hand-off commit's run (its subject the run's display title) keeps the ui job."""
    skipped = [{"name": "headless", "conclusion": "success"}, {"name": "ui", "conclusion": "skipped"}]
    headless_only = LOG.split("ui\t", 1)[0]
    report = GOOD.replace("1543 passed (headless 1142 in 131.25 s, ui 401 in 760.08 s)", "1142 passed in 131.25 s")
    feature = Recorded({RUN_KEY: json.dumps(RUN | {"jobs": skipped}), ("gh", "run", "view", "40862017565", "--log"): headless_only})
    rows = verify_report.verify(report, runner=feature, branch="phase-2-chunk-6")
    assert not failed(rows), verify_report.table(rows)
    assert any(r.claim.endswith("ui skipped") for r in rows), verify_report.table(rows)
    # decision 572 (item M-R31, item-check round 1's row 15): an item's pass commit keeps its ui job too
    for title in ("P2: chunk 6 harness session C6 hand-off: B10 and B11", "P2: fix run 431: the gate's count", "P2.5: M-R31: the rows; item pass M-R31"):
        kept = Recorded({RUN_KEY: json.dumps(RUN | {"jobs": skipped, "displayTitle": title}), ("gh", "run", "view", "40862017565", "--log"): headless_only})
        rows = verify_report.verify(report, runner=kept)
        assert [r.claim for r in failed(rows)] == ["run 363 (40862017565): ui skipped"], verify_report.table(rows)


def test_the_verifiers_own_table_pasted_into_a_report_is_read_as_no_claim():
    """Session BC1's three false FAILs (N3): the table pasted back, whose ui-skipped row says "a red run's fix" beside a
    green run's pair, read as "run N red". Its crash row would name any crash; a claim outside the table still counts."""
    skipped = [{"name": "headless", "conclusion": "success"}, {"name": "ui", "conclusion": "skipped"}]
    report = GOOD.replace("1543 passed (headless 1142 in 131.25 s, ui 401 in 760.08 s)", "1142 passed in 131.25 s")
    feature = Recorded({RUN_KEY: json.dumps(RUN | {"jobs": skipped}), ("gh", "run", "view", "40862017565", "--log"): LOG.split("ui\t", 1)[0]})
    pasted = verify_report.table(verify_report.verify(report, runner=feature))
    assert "a red run's fix" in pasted and pasted.startswith("| # | Claim | Result | Detail |") and pasted.endswith(" FAIL.")
    rows = verify_report.verify(report + "\n" + pasted + "\n", runner=feature)
    assert not failed(rows), verify_report.table(rows)
    assert [r.claim for r in rows] == [r.claim for r in verify_report.verify(report, runner=feature)]

    crashed = Recorded({("gh", "run", "view", "40862017565", "--log"): LOG + "ui\tRun the UI tests\tWindows fatal exception: access violation\n"})
    row = verify_report.Row("run 363 (40862017565): its crash line", True, "named in the report against a known issue")
    rows = verify_report.verify(GOOD + "\n" + verify_report.table([row]) + "\n", runner=crashed)
    assert any("crash line" in r.claim and not r.ok for r in rows), verify_report.table(rows)

    wrong = "\nThe next line is the report's own: run 363 (40862017566), attempt 1, green.\n"
    rows = verify_report.verify(report + "\n" + pasted + wrong, runner=feature)
    assert [r.claim for r in failed(rows)] == ["run 363 (40862017566)"], verify_report.table(rows)
    # a hand-written row under the same header is the report's own: the first row not of the table's shape ends it
    hand = pasted.replace("| 1 |", "| run 363 (40862017566), hand-written |\n| 1 |", 1)
    assert "run 363 (40862017566)" in [r.claim for r in failed(verify_report.verify(report + "\n" + hand, runner=feature))]


def test_a_gate_records_tree_id_is_no_commit_claim():
    """Session AP1's false FAIL (N3): the 12-character id after "record" names a tree the gate wrote on this PC, which a
    clone without it, the planner chat's, answers as no such commit. The same id with no "record" before it is still a
    claim, and so is a commit's own length after "record"."""
    tree = "531aae62de50"
    rows = verify_report.verify(GOOD + f"\nquick: 13 passed in 8.44 s (record `{tree}`); Record `{tree[:-1]}f`.\n", runner=Recorded())
    assert not failed(rows), verify_report.table(rows)
    assert not [r for r in rows if tree[:-1] in r.claim], verify_report.table(rows)
    rows = verify_report.verify(GOOD + f"\nThe commit `{tree}`, and the record `{UNPUSHED}`.\n", runner=Recorded())
    assert [r.claim for r in failed(rows)] == [f"sha {tree}", f"commit {UNPUSHED}"], verify_report.table(rows)


def test_a_digest_run_cited_as_a_commits_run_fails_its_row():
    """Decision 235 (item M-I): a report's run must be the tests workflow's; a digest run never counts as a sha's run."""
    rows = verify_report.verify(GOOD, runner=Recorded({RUN_KEY: json.dumps(RUN | {"workflowName": "upstream-digest"})}), branch="phase-2-chunk-6")
    bad = [r for r in failed(rows) if r.claim == "run 363 (40862017565) is a tests run"]
    assert bad and "upstream-digest workflow" in bad[0].detail, verify_report.table(rows)


# Item M-Q (Phase 2.5): a run whose ui job is three shards.
SHARD_JOBS = [{"name": "headless", "conclusion": "success"}, {"name": "ui (1)", "conclusion": "success"}, {"name": "ui (2)", "conclusion": "success"}, {"name": "ui (3)", "conclusion": "success"}, {"name": "ui-gate", "conclusion": "success"}]
SHARD_LOG = (
    "ui (2)\tRun the UI tests\t2026-11-14T12:12:40Z ===== 245 passed, 6 deselected in 590.20s (0:09:50) =====\n"
    "headless\tRun the headless tests\t2026-11-14T12:01:10Z ===== 2052 passed in 380.86s (0:06:20) =====\n"
    "ui (3)\tRun the UI tests\t2026-11-14T12:12:50Z ===== 240 passed, 6 deselected in 600.50s (0:10:00) =====\n"
    "ui (1)\tRun the UI tests\t2026-11-14T12:12:30Z ===== 250 passed, 6 deselected in 610.25s (0:10:10) =====\n"
)
SHARD_CLAIM = "2787 passed (headless 2052 in 380.86 s, ui 735: shard 1 250 in 610.25 s, shard 2 245 in 590.2 s, shard 3 240 in 600.5 s)"
SHARD_REPORT = f"| `{SHA}` (the closing commit) | run 363 (40862017565), attempt 1, green, {SHARD_CLAIM} |\n"


def sharded(jobs=None, log=SHARD_LOG, conclusion="success"):
    run = dict(RUN, jobs=SHARD_JOBS if jobs is None else jobs, conclusion=conclusion, displayTitle="P2.5: session PP2 hand-off: M-Q built")
    return Recorded({RUN_KEY: json.dumps(run), ("gh", "run", "view", "40862017565", "--log"): log})


def test_a_sharded_runs_count_passes_with_every_shards_line():
    rows = verify_report.verify(SHARD_REPORT, runner=sharded())
    assert not failed(rows), verify_report.table(rows)
    assert any(r.claim == f"run 363: {SHARD_CLAIM}" for r in rows), verify_report.table(rows)


@pytest.mark.parametrize(
    "report, runner, why",
    [
        (SHARD_REPORT.replace(", shard 3 240 in 600.5 s", "").replace("ui 735:", "ui 495:").replace("2787 passed", "2547 passed"), sharded(), "shard 3 has no count in the report"),
        (SHARD_REPORT, sharded(log="".join(line + "\n" for line in SHARD_LOG.splitlines() if not line.startswith("ui (3)"))), "shard 3 has no summary line in the run's log"),
        (SHARD_REPORT.replace(", green", ""), sharded(jobs=[dict(j, conclusion="failure") if j["name"] == "ui (2)" else j for j in SHARD_JOBS], conclusion="failure"), "shard 2 is failure"),
        (SHARD_REPORT.replace("shard 1 250", "shard 1 251").replace("ui 735:", "ui 736:").replace("2787 passed", "2788 passed"), sharded(), "shard 1's count is not its log line's"),
        (SHARD_REPORT.replace("ui 735:", "ui 734:"), sharded(), "the ui count is not its shards' sum"),
        (SHARD_REPORT.replace(SHARD_CLAIM, "2787 passed (headless 2052 in 380.86 s, ui 735 in 610.25 s)"), sharded(), "a sharded run's count names every shard"),
        (SHARD_REPORT.replace(SHARD_CLAIM, "2052 passed in 380.86 s"), sharded(), "a sharded run's count names every shard"),
    ],
    ids=["a shard left out", "a shard with no line in the log", "a red shard", "a wrong shard count", "a wrong ui sum", "the two-job form on a sharded run", "one job's line alone on a sharded run"],
)
def test_a_sharded_runs_count_fails_with_a_shard_missing_red_or_wrong(report, runner, why):
    rows = verify_report.verify(report, runner=runner)
    bad = [r for r in failed(rows) if r.claim.startswith("run 363: ")]
    assert len(bad) == 1 and why in bad[0].detail, verify_report.table(rows)


def test_a_report_line_holding_a_run_after_a_sharded_runs_counts_is_read_whole():
    """PP69's report, item M-R35: the shard loop rebound the report's line to a log line, so a second run named on the
    same line raised a TypeError; each run on the line is read, with its own counts."""
    second = dict(RUN, number=364, databaseId=40862017566, displayTitle="P2.5: E15: a test")
    runner = sharded()
    runner.table.update({("gh", "run", "view", "40862017566", *RUN_KEY[4:]): json.dumps(second), ("gh", "run", "view", "40862017566", "--log"): LOG})
    report = SHARD_REPORT.replace(" |\n", "; run 364 (40862017566), attempt 1, green, 1543 passed (headless 1142 in 131.25 s, ui 401 in 760.08 s) |\n")
    rows = verify_report.verify(report, runner=runner)
    assert not failed(rows), verify_report.table(rows)
    claims = [r.claim for r in rows]
    assert f"run 363: {SHARD_CLAIM}" in claims and "run 364: 1543 passed (headless 1142 in 131.25 s, ui 401 in 760.08 s)" in claims, claims


def test_a_red_sharded_run_keeps_its_counts_in_the_report():
    """STATUS.md records a red run with its counts: a line that calls the run red may give the sharded count with a
    shard red, or the jobs' lines one by one when a shard was cut off before its summary."""
    red_jobs = [dict(j, conclusion="failure") if j["name"] in ("ui (2)", "ui-gate") else j for j in SHARD_JOBS]
    rows = verify_report.verify(SHARD_REPORT.replace(", green", ", red"), runner=sharded(jobs=red_jobs, conclusion="failure"))
    assert not failed(rows), verify_report.table(rows)
    assert any(r.claim == "run 363 red" and r.ok for r in rows) and any(r.claim == f"run 363: {SHARD_CLAIM}" and r.ok for r in rows), verify_report.table(rows)
    cut_log = "".join(line + "\n" for line in SHARD_LOG.splitlines() if not line.startswith("ui (2)"))
    by_job = f"| `{SHA}` | run 363 (40862017565), attempt 1, red: shard 2 was cut off; headless 2052 passed in 380.86 s, shard 1 250 passed in 610.25 s, shard 3 240 passed in 600.5 s |\n"
    rows = verify_report.verify(by_job, runner=sharded(jobs=red_jobs, log=cut_log, conclusion="failure"))
    assert not failed(rows), verify_report.table(rows)
    assert sum(r.claim.startswith("run 363: ") and "passed in" in r.claim for r in rows) == 3, verify_report.table(rows)


def test_a_push_that_skips_the_shards_and_their_gate_is_accepted_as_decision_153s_skip():
    """With the ui job skipped its gate is skipped too; GitHub lists the skipped matrix job under the job's own name."""
    jobs = [{"name": "headless", "conclusion": "success"}, {"name": "ui", "conclusion": "skipped"}, {"name": "ui-gate", "conclusion": "skipped"}]
    run = dict(RUN, jobs=jobs)
    report = f"| `{SHA}` | run 363 (40862017565), attempt 1, green, 1142 passed in 131.25 s, ui skipped |\n"
    rows = verify_report.verify(report, runner=Recorded({RUN_KEY: json.dumps(run)}))
    assert not failed(rows), verify_report.table(rows)
    assert any("ui, ui-gate skipped" in r.claim and r.ok for r in rows), verify_report.table(rows)
    lone_gate = dict(RUN, jobs=[{"name": "headless", "conclusion": "success"}, {"name": "ui (1)", "conclusion": "success"}, {"name": "ui-gate", "conclusion": "skipped"}])
    rows = verify_report.verify(report, runner=Recorded({RUN_KEY: json.dumps(lone_gate)}))
    assert any("ui-gate skipped" in r.claim and not r.ok for r in rows), "a gate skipped while a shard ran is no decision 153 skip"


def test_a_pass_run_by_an_items_py_other_than_its_bases_fails_its_claim():
    """Item M-R20 (decision 554 (b)): the outside reader of ``judged.pass_by``. A passed item's trace names the blob of the
    items.py that ran its pass; anything but its base's fails, and an item whose diff (its commits and its rework) changes
    items.py with no trace fails where its base's items.py writes one. Every passed item with a base is read, however the
    report words its pass (item-check rows 1 and 14: "I9 and I10 passed", "**I11** passed", one it never names)."""
    base, own = "b" * 40, "1" * 40
    items = [
        {"id": "I9", "status": "passed", "base": base, "commits": ["c9"], "judged": {"pass_by": "2" * 40}},
        {"id": "I10", "status": "passed", "base": base, "commits": ["c10"], "judged": {"pass_by": own}},
        {"id": "I11", "status": "passed", "base": base, "commits": ["c11"], "rework": ["r11"]},
        {"id": "I12", "status": "passed", "base": "d" * 40, "commits": ["c12"]},
        {"id": "I13", "status": "in-progress", "base": base, "commits": ["c13"]},
        {"id": "I14", "status": "passed", "commits": ["c14"]},
    ]
    report = "Session X: I9 and I10 passed; **I11** passed (route B)."
    table = Recorded(
        {
            ("git", "show", f"HEAD:{verify_report.ITEMS_FILE}"): json.dumps({"items": items}),
            ("git", "rev-parse", f"{base}:tools/items.py"): own + "\n",
            ("git", "rev-parse", f"{'d' * 40}:tools/items.py"): "3" * 40 + "\n",
            # I11's range runs to its last fix commit, which changed items.py; its base's items.py writes the trace
            ("git", "diff", "--name-only", base, "r11", "--", "tools/items.py"): "tools/items.py\n",
            ("git", "show", f"{base}:tools/items.py"): 'item["judged"] = {"pass_by": _blob(x)}\n',
            # I12 changed items.py too, but its base's items.py writes no trace (an item from before 9f018f2)
            ("git", "diff", "--name-only", "d" * 40, "c12", "--", "tools/items.py"): "tools/items.py\n",
            ("git", "show", f"{'d' * 40}:tools/items.py"): "an items.py from before the trace\n",
        }
    )

    def ask(args):
        try:
            return table(args)
        except Exception:
            return None

    rows = verify_report.pass_trace_rows(report, ask)
    assert {r.claim.split("'", 1)[0]: r.ok for r in rows} == {"I9": False, "I10": True, "I11": False, "I12": True}, rows
    assert "no pass trace" in next(r for r in rows if r.claim.startswith("I11")).detail
    # items.json that cannot be read fails: the traces were not checked
    [row] = verify_report.pass_trace_rows(report, lambda args: None)
    assert not row.ok and "cannot be read" in row.detail, row
