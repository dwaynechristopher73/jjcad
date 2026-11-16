"""``tools/planner_check.py`` (Phase 2.5 item M-R6, decisions 267, 271, 295 and 311), headless, on a temporary git
repository with recorded ``gh`` and tool output: one line and an end with no new hand-off; a finished hand-off verified
as the planner chat verifies one; an answer by decision 295's rule recorded as a numbered decision in the planner's file
and listed for Dwayne; a point decision 295 keeps for him listed and no decision made; ``.gate/planner-ok`` written only
on a clean check; answers marked read."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
TOOLS = REPO / "tools"
sys.path.insert(0, str(TOOLS))
spec = importlib.util.spec_from_file_location("planner_check", TOOLS / "planner_check.py")
planner = importlib.util.module_from_spec(spec)
sys.modules["planner_check"] = planner
spec.loader.exec_module(planner)

BRANCH = "phase-9-chunk-1"
GREEN = {"number": 12, "databaseId": 4100, "status": "completed", "conclusion": "success", "attempt": 1}


def git(cwd: Path, *args: str) -> str:
    proc = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=cwd, capture_output=True, text=True, check=True)
    return proc.stdout.strip()


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def commit(repo: Path, subject: str) -> str:
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "--allow-empty", "-m", subject)
    return git(repo, "rev-parse", "HEAD")


HANDOFF = """# Hand-off note: session A2

## State

- K1 passed.

## Items left

- K2.

## Open points for Dwayne

- For Dwayne: leave the mouse still during a full gate.
- For the planner chat: whether the shard limit stays at 30 minutes.

## Minors decided

- none

## Method changes

- none
"""


class Made:
    """A repository as a session left it: an earlier hand-off the planner chat checked, an item, then the session's
    hand-off commit with its report; tools answered by a recorded runner."""

    def __init__(self, tmp_path: Path):
        self.repo = tmp_path / "jjcad"
        write(self.repo / ".gitignore", ".gate/\n")
        git(self.repo, "init", "-q", "-b", BRANCH)
        commit(self.repo, "P9: the first commit")
        write(self.repo / "docs" / "status" / "phase-9-chunk-1-decisions.md", "# decisions\n\n318. the last.\n\n- **S1 (A1):** a point.\n")
        self.earlier = commit(self.repo, "P9: chunk 1 session A1 hand-off: K0 passed")
        write(
            self.repo / "docs" / "status" / "phase-9-chunk-1-decisions.md",
            "# decisions\n\n318. the last.\n\n- **S1 (A1):** a point.\n- **S2 (K1):** another.\n",
        )
        self.item = commit(self.repo, "P9: chunk 1 A2 the item")
        write(self.repo / "docs" / "progress" / "handoff.md", HANDOFF)
        write(self.repo / "docs" / "progress" / "reports" / "session-a2-report.md", "# Session A2's report\n")
        write(
            self.repo / "docs" / "decisions" / "queue.md", "| ID | Asked | Item | Question | Options | Answered | Decision |\n|---|---|---|---|---|---|---|\n"
        )
        self.head = commit(self.repo, "P9: chunk 1 session A2 hand-off: K1 passed")
        write(self.repo / ".gate" / "planner-ok", self.earlier + "\n")
        self.runs = {self.head: [dict(GREEN)], self.item: [dict(GREEN, number=11, databaseId=4099)]}
        self.verify_out, self.verify_code = "| PASS | every claim |\n", 0
        self.kept = "0 kept golden(s) of 0 view(s) in handson_golden/.replaced, for the planner chat's check:\n"
        self.asked: list[list[str]] = []

    def run(self, args: list[str]) -> tuple[int, str]:
        self.asked.append(args)
        if args[:3] == ["gh", "run", "list"]:
            sha = args[args.index("--commit") + 1]
            return 0, json.dumps(self.runs.get(sha, []))
        if "verify_report.py" in " ".join(args):
            return self.verify_code, self.verify_out
        if "run_count.py" in " ".join(args):
            return 0, "3009 passed (headless 2268 in 534.38 s, ui 741: shard 1 246 in 460.32 s, shard 2 251 in 441.2 s, shard 3 244 in 612.6 s)\n"
        if "golden.py" in " ".join(args):
            return 0, self.kept
        if args[0] == "git":
            proc = subprocess.run(args, cwd=self.repo, capture_output=True, text=True)
            return proc.returncode, proc.stdout + proc.stderr
        raise AssertionError(args)


@pytest.fixture
def made(tmp_path) -> Made:
    return Made(tmp_path)


def test_with_no_new_hand_off_the_check_prints_one_line_and_ends(made):
    write(made.repo / ".gate" / "planner-ok", made.head + "\n")
    assert planner.status(made.repo, made.run) == ("NONE", f"NONE: no new hand-off: .gate/planner-ok names HEAD {made.head[:7]}, already checked.")
    commit(made.repo, "P9: chunk 1 A3 a session at work")
    assert planner.status(made.repo, made.run)[1].startswith("NONE: HEAD's subject is not a session's hand-off")
    assert not [a for a in made.asked if a[0] == "gh"], "no hand-off to check: gh is not asked"


def test_a_new_hand_off_whose_run_is_unfinished_waits_and_a_green_one_is_checked(made):
    made.runs[made.head] = [dict(GREEN, status="in_progress", conclusion="")]
    assert planner.status(made.repo, made.run) == ("WAIT", f"WAIT: run 12 on the hand-off {made.head[:7]} is not finished; the next tick checks it.")
    made.runs[made.head] = [dict(GREEN)]
    assert planner.status(made.repo, made.run) == ("NEW", f"NEW: session A2's hand-off {made.head[:7]} to check (the last checked: {made.earlier[:7]}).")


def test_the_check_verifies_the_hand_off_as_the_planner_chat_does(made):
    """Decision 267's list: the report through verify_report.py, every run since the last checked hand-off green at
    attempt 1 with the closing run's count, the S- and M-entries added, the kept goldens, the open points and queue."""
    rows, reading = planner.verify(made.repo, made.run)
    assert [(r.claim, r.ok) for r in rows] == [
        ("the report docs/progress/reports/session-a2-report.md is committed", True),
        ("verify_report.py passes the report on phase-9-chunk-1", True),
        ("every run since the last checked hand-off is green at attempt 1", True),
        ("the hand-off's run counts its tests in every job", True),
    ]
    assert [a[1:] for a in made.asked if "verify_report.py" in " ".join(a)] == [
        ["tools/verify_report.py", "docs/progress/reports/session-a2-report.md", "--branch", BRANCH]
    ]
    assert reading["entries"] == ["- **S2 (K1):** another."]
    assert reading["open points"] == [
        "- For Dwayne: leave the mouse still during a full gate.",
        "- For the planner chat: whether the shard limit stays at 30 minutes.",
    ]
    assert reading["kept views"] == [] and reading["queue"] == []
    queue = made.repo / "docs" / "decisions" / "queue.md"
    open_row = "| Q9 | 2026-11-15 10:00 | K2 | Which unit? | (1) mm (recommended); (2) in |  |  |"
    write(queue, queue.read_text(encoding="utf-8") + open_row + "\n| Q8 | 2026-11-14 | K1 | Old? | (1) yes | 2026-11-14 12:00 | 300 |\n")
    assert planner.verify(made.repo, made.run)[1]["queue"] == [open_row]
    made.verify_code, made.verify_out = 1, "| FAIL | run 12 green | gh: run 12 failure |\n"
    made.runs[made.item] = [dict(GREEN, number=11, conclusion="failure")]
    made.kept = (
        "1 kept golden(s) of 1 view(s) in handson_golden/.replaced, for the planner chat's check:\n"
        "  p25c1.step_01_bracket: handson_golden/.replaced/p25c1/step_01_bracket-1.png (replaced 2026-11-15)\n"
    )
    rows, reading = planner.verify(made.repo, made.run)
    failed = {r.claim: r.detail for r in rows if not r.ok}
    assert set(failed) == {"verify_report.py passes the report on phase-9-chunk-1", "every run since the last checked hand-off is green at attempt 1"}
    assert (
        "run 12 failure" in failed["verify_report.py passes the report on phase-9-chunk-1"]
        and f"run 11 on {made.item[:7]}: failure" in failed["every run since the last checked hand-off is green at attempt 1"]
    )
    assert reading["kept views"] == ["p25c1.step_01_bracket: handson_golden/.replaced/p25c1/step_01_bracket-1.png (replaced 2026-11-15)"]


def test_an_answer_is_a_numbered_decision_in_the_planners_file_and_an_unread_line_for_dwayne(made):
    planner_file = made.repo / "docs" / "research" / "planner-decisions.md"
    write(planner_file, "# The planner chat's file\n\n## Decisions\n\n319. (Dwayne) an earlier one.\n")
    line = planner.answer(
        made.repo,
        made.run,
        question="Does the shard limit stay at 30 minutes?",
        answer="It stays at 30 minutes.",
        reason="the slowest shard took 10 minutes",
        not_taken="50 minutes",
    )
    assert line == "A1: decision 320 recorded in docs/research/planner-decisions.md and listed in .gate/planner-answers.md, unread."
    text = planner_file.read_text(encoding="utf-8")
    assert "\n320. (the scheduled planner check under decision 295, " in text and "on session A2's hand-off " + made.head[:7] in text
    assert (
        "Does the shard limit stay at 30 minutes? It stays at 30 minutes. Reason: the slowest shard took 10 minutes. The option not taken: 50 minutes." in text
    )
    entries = planner.entries(made.repo)
    assert [(e.kind, e.number, e.read, e.sha) for e in entries] == [("A", 1, False, made.head[:7])]
    planner.answer(made.repo, made.run, question="q2?", answer="a2.", reason="r2", not_taken="n2")
    assert [e.number for e in planner.entries(made.repo)] == [1, 2] and "\n321. (the scheduled" in planner_file.read_text(encoding="utf-8")
    write(planner_file, "# The planner chat's file\n\nNo decision this time.\n")  # a new planner file: the number runs on from the decisions file's last
    planner.answer(made.repo, made.run, question="q3?", answer="a3.", reason="r3", not_taken="n3")
    assert "\n319. (the scheduled" in planner_file.read_text(encoding="utf-8")


def test_a_point_decision_295_keeps_for_dwayne_is_listed_with_no_decision(made):
    planner_file = made.repo / "docs" / "research" / "planner-decisions.md"
    line = planner.keep(made.repo, made.run, question="Buy a second monitor for the gate?", why="money")
    assert line == "K1: kept for Dwayne (money), listed in .gate/planner-answers.md, unread; no decision recorded."
    assert not planner_file.exists()
    with pytest.raises(
        planner.CheckError,
        match="decision 295 keeps for Dwayne: a real trade-off, money, scope, a risk to his files, his machines and purchases, a doubtful view",
    ):
        planner.keep(made.repo, made.run, question="q?", why="taste")


def test_planner_ok_is_written_only_on_a_clean_check_and_answers_are_marked_read(made):
    with pytest.raises(planner.CheckError, match="verify_report.py passes the report"):
        made.verify_code, made.verify_out = 1, "| FAIL | a claim | x |\n"
        planner.mark_ok(made.repo, made.run)
    assert (made.repo / ".gate" / "planner-ok").read_text(encoding="utf-8").strip() == made.earlier
    made.verify_code, made.verify_out = 0, "| PASS | every claim |\n"
    planner.keep(made.repo, made.run, question="A doubtful view?", why="view")
    with pytest.raises(planner.CheckError, match="K1 is kept for Dwayne, unread"):
        planner.mark_ok(made.repo, made.run)
    assert planner.mark_read(made.repo, ["K1"]) == ["K1 marked read"]
    assert planner.mark_ok(made.repo, made.run) == f".gate/planner-ok: {made.head}"
    assert (made.repo / ".gate" / "planner-ok").read_text(encoding="utf-8").strip() == made.head
    planner.answer(made.repo, made.run, question="q?", answer="a.", reason="r", not_taken="n")
    assert planner.mark_read(made.repo, ["--all"]) == ["A2 marked read"] and all(e.read for e in planner.entries(made.repo))
    with pytest.raises(planner.CheckError, match="no answer A7"):
        planner.mark_read(made.repo, ["A7"])


def test_the_tasks_page_holds_its_one_instruction_and_the_hand_off_subject_is_read_alike():
    page = (REPO / "docs" / "testing" / "planner-task.md").read_text(encoding="utf-8")
    for words in (
        "`jjcad-planner-check`",
        ".venv\\Scripts\\python.exe tools/planner_check.py status",
        "If it prints NONE or WAIT: print its line",
        ".venv\\Scripts\\python.exe tools/planner_check.py verify",
        "tools/planner_check.py keep --question",
        "tools/planner_check.py answer --question",
        ".venv\\Scripts\\python.exe tools/planner_check.py ok",
        ".venv\\Scripts\\python.exe tools/session_mark.py release",
        "decision 295's rule",
    ):
        assert words in page, f"docs/testing/planner-task.md lacks: {words}"
    spec_ = importlib.util.spec_from_file_location("verify_report_for_planner", TOOLS / "verify_report.py")
    verify = importlib.util.module_from_spec(spec_)
    spec_.loader.exec_module(verify)
    assert planner.HANDOFF_SUBJECT.pattern.replace("(", "").replace(")", "") == verify.HANDOFF_SUBJECT.pattern, (
        "the check reads a hand-off subject as the report check does"
    )
