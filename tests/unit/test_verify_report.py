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
RUN = {"number": 363, "databaseId": 40862017565, "attempt": 1, "status": "completed", "conclusion": "success", "headSha": "50f3a0b1d48ce9dabb4b213bed9f1fd4cecae116", "event": "push", "displayTitle": "P2: chunk 6 item B1", "jobs": BOTH_JOBS}
RUN_KEY = ("gh", "run", "view", "40862017565", "--json", "number,databaseId,attempt,status,conclusion,headSha,event,displayTitle,jobs")
GOOD = f"""| Commit | Run |
|---|---|
| `{SHA}` (B1) | run 363 (40862017565), attempt 1, green, 1543 passed (headless 1142 in 131.25 s, ui 401 in 760.08 s) |
"""
HEAD = "1234567890abcdef1234567890abcdef12345678"
BASE = "abcdef1234567890abcdef1234567890abcdef12"  # the last hand-off commit before HEAD
ITEM = "0123456789abcdef0123456789abcdef01234567"  # the session's one commit
BLOCK = "<!-- invariants: changed only by Dwayne's decision -->\n1. The end goal.\n2. Fusion-first.\n<!-- /invariants -->\n"
CLAUDE_MD = "# JJ CAD\n\n## Invariants\n\n" + BLOCK + "\n## Working rules\n- a rule\n"
CHARTER = "# Charter\n\n## 7. Where the truth lives\ntext\n\n## 8. Invariants (decision 148)\nA build session may not change these.\n\n1. The end goal.\n2. Fusion-first.\n"
HOOK = {"type": "command", "command": "${CLAUDE_PROJECT_DIR}/.venv/Scripts/python.exe", "args": ["${CLAUDE_PROJECT_DIR}/tools/hooks/push_gate.py"]}
GUARD = {"type": "command", "command": "${CLAUDE_PROJECT_DIR}/.venv/Scripts/python.exe", "args": ["${CLAUDE_PROJECT_DIR}/tools/hooks/edit_guard.py"]}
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
            ("git", "log", "-n", "3", "--format=%H", "--grep=hand-off", "-i"): HEAD + "\n" + BASE + "\n",
            ("git", "rev-list", "--reverse", f"{BASE}..HEAD"): ITEM + "\n",
            ("git", "diff-tree", "--no-commit-id", "--name-only", "-r", ITEM): "tools/gate.py\ntests/unit/test_gate.py\n",
            ("git", "log", "-1", "--format=%B", ITEM): "P2: chunk 6 item B1\n",
            ("git", "diff", "--name-only", f"{BASE}..HEAD"): "tools/gate.py\ntests/unit/test_gate.py\n",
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
    assert any(r.claim.startswith("invariants guard over 1 commit(s)") for r in rows) and any(r.claim == "M-entries added by the session" for r in rows)


def guarded(changes: dict, message="P2: chunk 6 M-A: CLAUDE.md rewritten\n"):
    """A session whose one commit touched every guarded file, with the texts before and after given per path."""
    table = {("git", "diff-tree", "--no-commit-id", "--name-only", "-r", ITEM): "CLAUDE.md\ndocs/research/jjcad-charter.md\n.claude/settings.json\n", ("git", "log", "-1", "--format=%B", ITEM): message}
    for path, (before, after) in changes.items():
        table[("git", "show", f"{ITEM}^:{path}")] = before
        table[("git", "show", f"{ITEM}:{path}")] = after
    return Recorded(table)


def test_the_invariants_guard_fails_a_changed_block_section_or_removed_hook_unless_the_message_names_a_decision():
    unchanged = {"CLAUDE.md": (CLAUDE_MD, CLAUDE_MD.replace("- a rule", "- another rule")), "docs/research/jjcad-charter.md": (CHARTER, CHARTER + "\n## 9. More\ntext\n"), ".claude/settings.json": (SETTINGS, SETTINGS.replace("Edit|Write", "Edit|Write|MultiEdit"))}
    rows = verify_report.verify(GOOD, runner=guarded(unchanged))
    assert not failed(rows), verify_report.table(rows)
    changed = {
        "CLAUDE.md": (CLAUDE_MD, CLAUDE_MD.replace("2. Fusion-first.", "2. Fusion-first, mostly.")),
        "docs/research/jjcad-charter.md": (CHARTER, CHARTER.replace("1. The end goal.", "1. The end goal, revised.")),
        ".claude/settings.json": (SETTINGS, json.dumps({"hooks": {"PreToolUse": [{"matcher": "Edit|Write", "hooks": [GUARD]}]}})),
    }
    rows = verify_report.verify(GOOD, runner=guarded(changed))
    assert [r.claim for r in failed(rows)] == [
        f"commit {ITEM[:7]}: CLAUDE.md's INVARIANTS block changed",
        f"commit {ITEM[:7]}: the charter's section 8 changed",
        f"commit {ITEM[:7]}: a hook of .claude/settings.json (python.exe push_gate.py) changed",
    ], verify_report.table(rows)
    rows = verify_report.verify(GOOD, runner=guarded(changed, message="P2: invariant 6 reworded and the push gate retired (decision 160)\n"))
    assert not failed(rows) and sum("its message names decision 160" in r.detail for r in rows) == 3, verify_report.table(rows)
    # a block or section removed altogether is a change too
    rows = verify_report.verify(GOOD, runner=guarded({"CLAUDE.md": (CLAUDE_MD, CLAUDE_MD.replace(BLOCK, "")), "docs/research/jjcad-charter.md": (CHARTER, CHARTER), ".claude/settings.json": (SETTINGS, SETTINGS)}))
    assert [r.claim for r in failed(rows)] == [f"commit {ITEM[:7]}: CLAUDE.md's INVARIANTS block changed"], verify_report.table(rows)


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
    assert next(r.detail for r in rows if r.claim == "M3 has its five parts") == "missing: Risk:, the commit"
    assert next(r.detail for r in rows if r.claim == "M3 named under Method changes") == "not named there"
    without = verify_report.verify(GOOD, runner=Recorded(table))
    assert next(r.detail for r in without if r.claim == "M2 named under Method changes") == "no Method changes section in the report"


def test_the_sessions_base_is_the_last_hand_off_before_head_and_no_base_is_a_failed_row():
    def ask(args):
        return {("git", "rev-parse", "HEAD"): HEAD, ("git", "log", "-n", "3", "--format=%H", "--grep=hand-off", "-i"): HEAD + "\n" + BASE + "\n" + SHA}.get(tuple(args))

    assert verify_report.session_base(ask) == BASE  # HEAD is itself a hand-off commit: the one before it
    assert verify_report.session_base(lambda args: None) is None
    rows = verify_report.verify(GOOD, runner=Recorded({("git", "log", "-n", "3", "--format=%H", "--grep=hand-off", "-i"): ""}))
    assert [r.claim for r in failed(rows)] == ["the session's commits"], verify_report.table(rows)
    base_given = verify_report.verify(GOOD, runner=Recorded({("git", "log", "-n", "3", "--format=%H", "--grep=hand-off", "-i"): ""}), base=BASE)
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
    for title in ("P2: chunk 6 harness session C6 hand-off: B10 and B11", "P2: fix run 431: the gate's count"):
        kept = Recorded({RUN_KEY: json.dumps(RUN | {"jobs": skipped, "displayTitle": title}), ("gh", "run", "view", "40862017565", "--log"): headless_only})
        rows = verify_report.verify(report, runner=kept)
        assert [r.claim for r in failed(rows)] == ["run 363 (40862017565): ui skipped"], verify_report.table(rows)
