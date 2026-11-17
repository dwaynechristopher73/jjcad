"""``tools/planner_check.py`` (Phase 2.5 item M-R6, decisions 267, 271, 295 and 311), headless, on a temporary git
repository with recorded ``gh`` and tool output: one line and an end with no new hand-off; a finished hand-off verified
as the planner chat verifies one; an answer by decision 295's rule recorded as a numbered decision in the planner's file
and listed for Dwayne; a point decision 295 keeps for him listed and no decision made; ``.gate/planner-ok`` written only
on a clean check; answers marked read."""

from __future__ import annotations

import copy
import importlib.util
import json
import shutil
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
        write(self.repo / "tools" / "handson" / "goldens.json", json.dumps({"p9.kept": {"approved": "1"}, "p9.moved": {"approved": "1"}}))
        self.earlier = commit(self.repo, "P9: chunk 1 session A1 hand-off: K0 passed")
        write(
            self.repo / "docs" / "status" / "phase-9-chunk-1-decisions.md",
            "# decisions\n\n318. the last.\n\n- **S1 (A1):** a point.\n- **S2 (K1):** another.\n",
        )
        write(
            self.repo / "tools" / "handson" / "goldens.json",
            json.dumps({"p9.kept": {"approved": "1"}, "p9.moved": {"approved": "2"}, "p9.new": {"approved": "2"}}),
        )
        write(self.repo / "tests" / "golden" / "screen" / "a_new_view.json", "{}")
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
        self.reports: dict[str, tuple[int, str]] = {}  # a report's own verify_report.py answer, by its path
        self.kept = "0 kept golden(s) of 0 view(s) in handson_golden/.replaced, for the planner chat's check:\n"
        self.asked: list[list[str]] = []

    def copy(self, tmp_path: Path) -> Made:
        """The same repository copied into ``tmp_path``, every commit, sha and file as built, the copy and the recorded
        answers the test's own (item M-R8: building one took about 0.7 s, 15 times a run)."""
        shutil.copytree(self.repo, tmp_path / "jjcad")
        other = copy.deepcopy(self)
        other.repo = tmp_path / "jjcad"
        return other

    def run(self, args: list[str]) -> tuple[int, str]:
        self.asked.append(args)
        if args[:3] == ["gh", "run", "list"]:
            sha = args[args.index("--commit") + 1]
            return 0, json.dumps(self.runs.get(sha, []))
        if "verify_report.py" in " ".join(args):
            report = args[args.index("tools/verify_report.py") + 1]
            return self.reports.get(report, (self.verify_code, self.verify_out))
        if "run_count.py" in " ".join(args):
            return 0, "3009 passed (headless 2268 in 534.38 s, ui 741: shard 1 246 in 460.32 s, shard 2 251 in 441.2 s, shard 3 244 in 612.6 s)\n"
        if "golden.py" in " ".join(args):
            return 0, self.kept
        if args[0] == "git":
            proc = subprocess.run(args, cwd=self.repo, capture_output=True, text=True)
            return proc.returncode, proc.stdout + proc.stderr
        raise AssertionError(args)


@pytest.fixture(scope="module")
def built(tmp_path_factory) -> Made:
    """The repository built once a module (item M-R8); each test gets its own copy."""
    return Made(tmp_path_factory.mktemp("made"))


@pytest.fixture
def made(built, tmp_path) -> Made:
    return built.copy(tmp_path)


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
        ("verify_report.py passes docs/progress/reports/session-a2-report.md on phase-9-chunk-1", True),
        ("every run since the last checked hand-off is green at attempt 1", True),
        ("the hand-off's run counts its tests in every job", True),
    ]
    assert [a[1:] for a in made.asked if "verify_report.py" in " ".join(a)] == [
        ["tools/verify_report.py", "docs/progress/reports/session-a2-report.md", "--branch", BRANCH, "--base", made.earlier]
    ]
    assert reading["entries"] == ["- **S2 (K1):** another."]
    # M-R6's review, major 4: every golden added or changed since the last check, not only the replaced ones kept
    assert reading["goldens"] == [
        "A tests/golden/screen/a_new_view.json",
        "changed tools/handson/goldens.json: p9.moved",
        "added tools/handson/goldens.json: p9.new",
    ]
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
    claim = "verify_report.py passes docs/progress/reports/session-a2-report.md on phase-9-chunk-1"
    assert set(failed) == {claim, "every run since the last checked hand-off is green at attempt 1"}
    assert (
        "run 12 failure" in failed[claim] and f"run 11 on {made.item[:7]}: failure" in failed["every run since the last checked hand-off is green at attempt 1"]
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


def test_planner_ok_waits_for_a_closed_reading_a_clean_check_and_dwaynes_reading(made):
    """The ok is written only by a check whose reading closed (``done``, M-R6's second round, blocker 2), whose rows
    passed and whose K lines Dwayne has read; answers are marked read."""
    made.verify_code, made.verify_out = 1, "| FAIL | a claim | x |\n"
    planner.verify(made.repo, made.run)
    with pytest.raises(planner.CheckError, match="its reading has not closed"):
        planner.mark_ok(made.repo, made.run)
    assert planner.done(made.repo, made.run).startswith(f"closed the check of session A2's hand-off {made.head[:7]}; .gate/planner-ok waits: a row failed: verify_report.py passes")
    with pytest.raises(planner.CheckError, match="a row failed"):
        planner.mark_ok(made.repo, made.run)
    assert (made.repo / ".gate" / "planner-ok").read_text(encoding="utf-8").strip() == made.earlier
    planner.answer(made.repo, made.run, question="q?", answer="a.", reason="r", not_taken="n")
    assert planner.mark_read(made.repo, ["--all"]) == ["A1 marked read"] and all(e.read for e in planner.entries(made.repo))
    with pytest.raises(planner.CheckError, match="no answer A7"):
        planner.mark_read(made.repo, ["A7"])


def test_a_hand_off_is_checked_once_and_its_ok_follows_the_closed_reading_and_dwaynes(made):
    """M-R6's review: a check is recorded, so a later tick prints one line and asks or keeps nothing twice; a reading a
    tick left open is the planner chat's, never READY (the second round's blocker 2); once Dwayne has read the K line,
    the tick writes the ok."""
    planner.verify(made.repo, made.run)
    word, line = planner.status(made.repo, made.run)
    assert word == "CHECKED" and line.startswith(f"CHECKED: the check of session A2's hand-off {made.head[:7]} stopped before its reading closed"), line
    planner.keep(made.repo, made.run, question="A doubtful view?", why="view")
    assert planner.done(made.repo, made.run) == f"closed the check of session A2's hand-off {made.head[:7]}; .gate/planner-ok waits: K1 is kept for Dwayne, unread."
    assert planner.status(made.repo, made.run) == (
        "CHECKED",
        f"CHECKED: session A2's hand-off {made.head[:7]} was checked; K1 is kept for Dwayne and unread, so .gate/planner-ok waits for his reading.",
    )
    planner.mark_read(made.repo, ["K1"])
    assert planner.status(made.repo, made.run) == ("READY", f"READY: session A2's hand-off {made.head[:7]} was checked and nothing waits: run `ok`.")
    assert planner.main(["ok"], repo=made.repo, runner=made.run) == 0
    assert planner.status(made.repo, made.run)[0] == "NONE"
    assert [f"{e.kind}{e.number}" for e in planner.entries(made.repo)] == ["K1"], "nothing was asked or kept twice"
    clean = Made(made.repo.parent / "clean")  # a clean check closes with the ok itself
    planner.verify(clean.repo, clean.run)
    assert planner.done(clean.repo, clean.run) == f"closed the check of session A2's hand-off {clean.head[:7]}; .gate/planner-ok: {clean.head}"


def next_hand_off(made: Made) -> str:
    write(made.repo / "docs" / "progress" / "reports" / "session-a3-report.md", "# Session A3's report\n")
    after = commit(made.repo, "P9: chunk 1 session A3 hand-off: K2 passed")
    made.runs[after] = [dict(GREEN, number=13, databaseId=4101)]
    return after


def test_the_next_check_starts_after_the_last_closed_one_and_lists_nothing_twice(made):
    """M-R6's second round, blocker 1 and major 5: a hand-off checked and closed but never ok'd (a build tick came first)
    is not read again at the next hand-off, its entries, goldens and kept views not listed, nothing asked again."""
    made.kept = "1 kept golden(s) of 1 view(s) in handson_golden/.replaced, for the planner chat's check:\n  p9.kept: handson_golden/.replaced/p9/kept-1.png (replaced 2026-11-15)\n"
    rows, reading = planner.verify(made.repo, made.run)
    assert reading["kept views"] == ["p9.kept: handson_golden/.replaced/p9/kept-1.png (replaced 2026-11-15)"]
    planner.keep(made.repo, made.run, question="The kept view p9.kept?", why="view")
    planner.done(made.repo, made.run)
    planner.mark_read(made.repo, ["K1"])
    next_hand_off(made)
    made.asked.clear()
    assert planner.status(made.repo, made.run)[0] == "NEW"
    rows, reading = planner.verify(made.repo, made.run)
    assert all(r.ok for r in rows), rows
    assert [a[2] for a in made.asked if "verify_report.py" in " ".join(a)] == ["docs/progress/reports/session-a3-report.md"]
    assert reading["entries"] == [] and reading["goldens"] == [] and reading["kept views"] == []
    assert [f"{e.kind}{e.number}" for e in planner.entries(made.repo)] == ["K1"]


def test_every_hand_off_since_the_last_check_is_verified_and_a_failed_check_holds_until_accepted(made):
    """M-R6's review, major 2, and the second round's major 3: two hand-offs with none checked between are both
    verified; a failed check holds every later one until the planner chat accepts it (a red run already fixed) or has it
    checked again; a record of a commit no longer on the branch holds nothing."""
    made.reports["docs/progress/reports/session-a2-report.md"] = (1, "| FAIL | a2's claim | x |\n")
    next_hand_off(made)
    rows, _reading = planner.verify(made.repo, made.run)
    assert [r.claim for r in rows if not r.ok] == ["verify_report.py passes docs/progress/reports/session-a2-report.md on phase-9-chunk-1"]
    assert [a[1:] for a in made.asked if "verify_report.py" in " ".join(a)][-1][-2:] == ["--base", made.head]
    fresh = Made(made.repo.parent / "fresh")
    fresh.runs[fresh.item] = [dict(GREEN, number=11, conclusion="failure")]  # a red run its fix followed
    planner.verify(fresh.repo, fresh.run)
    planner.done(fresh.repo, fresh.run)
    after = next_hand_off(fresh)
    word, line = planner.status(fresh.repo, fresh.run)
    assert word == "CHECKED" and f"the check of session A2's hand-off {fresh.head[:7]} failed" in line, line
    assert f"`python tools/planner_check.py accept {fresh.head[:7]}`" in line and f"`python tools/planner_check.py clear {fresh.head[:7]}`" in line
    assert planner.accept(fresh.repo, fresh.head[:7]) == f"accepted the check of session A2's hand-off {fresh.head[:7]}: the next check starts after it"
    gone = planner.records(fresh.repo)  # a failed check of a commit no longer on the branch holds nothing
    gone["f" * 40] = {"session": "Z9", "at": "2026-11-01 00:00", "failed": ["a row"], "closed": True}
    planner.write_records(fresh.repo, gone)
    assert planner.status(fresh.repo, fresh.run)[0] == "NEW"
    rows, _reading = planner.verify(fresh.repo, fresh.run)
    assert all(r.ok for r in rows), [r for r in rows if not r.ok]
    assert planner.done(fresh.repo, fresh.run) == f"closed the check of session A3's hand-off {after[:7]}; .gate/planner-ok: {after}"


def test_the_check_waits_while_another_session_works_in_the_folder(made, monkeypatch):
    """M-R6's review, major 5: decision 267 forbids writing in the folder while a session works there."""
    import session_mark  # noqa: PLC0415 - tools/ is on the path

    other, own = "0f0e0d0c-aaaa-4bbb-8ccc-111111111111", "9a9b9c9d-eeee-4fff-8000-222222222222"
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", own)
    epoch = int(git(made.repo, "log", "-1", "--format=%ct", "HEAD")) + 60
    write(session_mark.mark_path(made.repo, other), json.dumps({"session": other, "epoch": epoch, "start": "2026-11-15T20:00:00", "source": "startup"}))
    word, line = planner.status(made.repo, made.run)
    assert word == "WAIT" and line.startswith("WAIT: another session is at work in the folder"), line


def test_the_keep_list_holds_an_invariant_the_stack_and_a_thin_better_than_fusion_claim(made):
    """M-R6's review, major 3: what the planner chat's reading of decision 295 also keeps for Dwayne."""
    assert planner.keep(made.repo, made.run, question="Move PySide6 to 6.9?", why="invariant").startswith("K1: kept for Dwayne (invariant)")
    assert planner.keep(made.repo, made.run, question="Is ours better than Fusion's?", why="fusion").startswith("K2: kept for Dwayne (fusion)")
    texts = [e.text for e in planner.entries(made.repo)]
    assert texts[0].startswith("kept for Dwayne (a change to scope, the charter, an invariant, the stack or a pinned dependency)")
    assert texts[1].startswith("kept for Dwayne (a better-than-Fusion claim on thin evidence)")


def test_an_answered_queue_row_carries_its_edit_and_is_not_asked_again(made):
    """M-R6's review, major 7: the decision names the queue row it answers, so the next session closes it with
    items.py answer, and the next check lists the row no more; a question's line break stays out of the decision."""
    queue = made.repo / "docs" / "decisions" / "queue.md"
    row = "| Q9 | 2026-11-15 10:00 | K2 | Which unit? | (1) mm (recommended); (2) in |  |  |"
    write(queue, queue.read_text(encoding="utf-8") + row + "\n")
    planner.answer(made.repo, made.run, question="Which\nunit?", answer="Millimetres.", reason="the document's unit", not_taken="inches", queue="Q9")
    text = (made.repo / "docs" / "research" / "planner-decisions.md").read_text(encoding="utf-8")
    assert "Which unit? Millimetres. Reason: the document's unit. The option not taken: inches. Edit: `python tools/items.py answer Q9 --decision 319`." in text
    assert planner.verify(made.repo, made.run)[1]["queue"] == []
    with pytest.raises(planner.CheckError, match="no open row Q7"):
        planner.answer(made.repo, made.run, question="q?", answer="a.", reason="r", not_taken="n", queue="Q7")


def test_the_command_line_says_its_word_first_and_refuses_in_a_sentence(made, capsys):
    write(made.repo / ".gate" / "planner-ok", made.head + "\n")
    assert planner.main(["status"], repo=made.repo, runner=made.run) == 0 and capsys.readouterr().out.startswith("NONE: ")
    assert planner.main(["read", "--all"], repo=made.repo, runner=made.run) == 1
    assert capsys.readouterr().out == "planner_check: there is no .gate/planner-answers.md, so there is no line to mark read\n"


def test_a_line_dwayne_reindents_is_still_read(made):
    write(made.repo / ".gate" / "planner-answers.md", "# answers\n\n  * [ ] K1 2026-11-15 20:00 on abcdef1: kept for Dwayne (money): q?\n")
    assert [(e.kind, e.number, e.read) for e in planner.entries(made.repo)] == [("K", 1, False)]


def test_the_tasks_page_holds_its_one_instruction_and_the_hand_off_subject_is_read_alike():
    page = (REPO / "docs" / "testing" / "planner-task.md").read_text(encoding="utf-8")
    for words in (
        "`jjcad-planner-check`",
        ".venv\\Scripts\\python.exe tools/planner_check.py status",
        "If it prints NONE, WAIT or CHECKED: print its line",
        "If it prints READY: run .venv\\Scripts\\python.exe tools/planner_check.py ok",  # the review's blocker
        "If it prints anything but NONE, WAIT, CHECKED, READY or NEW: print its line, run .venv\\Scripts\\python.exe tools/session_mark.py release",  # major 6, the second round's major 4
        "5. Run .venv\\Scripts\\python.exe tools/planner_check.py done",  # the second round's blocker 2: the reading closes
        "--why <trade-off, money, scope, files, machines, view, invariant or fusion>",  # major 3
        "--queue <its id>",  # major 7
        "at minute 15 of each hour",  # the review's note: apart from the build tasks' minutes 0 and 30
        "in single quotes",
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
