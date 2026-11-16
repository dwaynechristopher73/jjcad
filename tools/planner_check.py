"""The planner's check on a schedule (Phase 2.5 item M-R6; decisions 267, 271, 295 and 311).

    python tools/planner_check.py status     one line, its first word the task's next step: NONE (nothing to check),
                                             WAIT (a run unfinished, or another session at work), CHECKED (checked,
                                             and a row failed or a K line is unread), READY (checked, nothing waits:
                                             run ok) or NEW
    python tools/planner_check.py verify     every hand-off since the last checked one, checked as the planner chat
                                             checks one (decision 267): a row per check, then what the check reads
                                             for itself; the outcome is recorded for HEAD in .gate/planner-checked.json
    python tools/planner_check.py answer --question Q --answer A --reason R --not-taken N [--queue Q9]
                                             a question answered by decision 295's rule: a numbered decision in the
                                             planner's file (with the queue row's edit) and an unread A line
    python tools/planner_check.py keep --question Q --why <kind>
                                             a point decision 295 keeps for Dwayne: an unread K line, no decision
    python tools/planner_check.py ok         .gate/planner-ok names the hand-off verified, only when every row passes,
                                             no K line is unread and no earlier failed check stands
    python tools/planner_check.py clear <sha>
                                             the planner chat's: an earlier hand-off's failed check taken away
    python tools/planner_check.py read <A1 K2 ...|--all>
                                             Dwayne's: lines marked read
    python tools/planner_check.py list       the lines, read and unread

The Desktop scheduled task ``jjcad-planner-check`` (``docs/testing/planner-task.md``) runs it: ``status`` first, and
on any word but NEW or READY one line and an end. A hand-off is checked once: ``verify`` records its outcome, so a later
tick reads CHECKED and asks nothing again (M-R6's review, the blocker); a failed check holds every later hand-off until
the planner chat clears it. Its rows (decision 267's list), for each session's closing commit since the last checked
one: the report committed at ``docs/progress/reports/session-<name>-report.md`` and ``tools/verify_report.py`` passing
it with that session's own base; then every run of ``tests.yml`` on those commits green at attempt 1 and the last
closing run counted in every job (``tools/run_count.py``). What it reads for itself: the S- and M-entries the decisions
file gained, every golden added or changed (``tests/golden``, ``tools/handson/goldens.json``) and the kept ones
(``golden.py kept --handson``), the hand-off note's open points and the queue's open rows an answer has not taken. Its
writes are git-ignored or outside the tracked tree: the planner's file (``docs/research/planner-decisions.md``) and
``.gate/``; it never commits, pushes or clears a golden. ``tools/session_start.py`` reads the answers (its thirteenth
stop). Standard library, ``git`` and ``gh``; the runner is injectable.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import NamedTuple

REPO = Path(__file__).resolve().parents[1]
TOOLS = Path(__file__).resolve().parent
ANSWERS = Path(".gate") / "planner-answers.md"
CHECKED = Path(".gate") / "planner-checked.json"
PLANNER_OK = Path(".gate") / "planner-ok"
PLANNER_FILE = Path("docs") / "research" / "planner-decisions.md"
HANDOFF = Path("docs") / "progress" / "handoff.md"
QUEUE = Path("docs") / "decisions" / "queue.md"
HANDSON_GOLDENS = "tools/handson/goldens.json"
TEST_GOLDENS = "tests/golden"
WORKFLOW = "tests.yml"
MAX_PAST = 3  # decision 311: the build runs at most three sessions past an answer Dwayne has not read
# A closing commit's subject, as tools/verify_report.py and tools/session_start.py read it (a test holds them equal).
HANDOFF_SUBJECT = re.compile(r"\bsession ([A-Za-z0-9]+) hand-off\b", re.IGNORECASE)
KEPT = {  # decision 311's list of what decision 295 keeps for Dwayne, with the planner chat's reading of it (M-R6's review)
    "trade-off": "a real trade-off",
    "money": "money",
    "scope": "scope",
    "files": "a risk to his files",
    "machines": "his machines and purchases",
    "view": "a doubtful view",
    "invariant": "a change to scope, the charter, an invariant, the stack or a pinned dependency",
    "fusion": "a better-than-Fusion claim on thin evidence",
}
ENTRY = re.compile(r"^\s*[-*+] \[(?P<read>[ xX])\] (?P<kind>[AK])(?P<number>\d+) (?P<at>\d{4}-\d\d-\d\d \d\d:\d\d) on (?P<sha>[0-9a-f]{7,40}): (?P<text>.*)$")
_LISTED = re.compile(r"^\s*[-*+] \[")
_NUMBERED = re.compile(r"^(\d+)\. ")
_QUEUED = re.compile(r"\(queue (Q\d+)\)")
ANSWERS_HEAD = """# The planner's answers for Dwayne (decision 311)

Written by the scheduled planner check (`tools/planner_check.py`, Phase 2.5 item M-R6). An A line is a question it
answered by decision 295's rule, recorded as the numbered decision it names in `docs/research/planner-decisions.md`;
a K line is a point decision 295 keeps for you, with no decision made. Mark a line read by changing its `[ ]` to `[x]`,
or with `python tools/planner_check.py read A1` (`--all` for every line). The build stops three sessions past an A line
not read, and at once on a K line not read (`tools/session_start.py`'s thirteenth stop).

"""

Runner = Callable[[list[str]], tuple[int, str]]


class CheckError(Exception):
    """A request refused or a record that cannot be read; the message is the plain sentence printed."""


class Row(NamedTuple):
    claim: str
    ok: bool
    detail: str


class Entry(NamedTuple):
    kind: str
    number: int
    read: bool
    at: str
    sha: str
    text: str


def run(args: list[str]) -> tuple[int, str]:
    proc = subprocess.run(args, cwd=REPO, capture_output=True, text=True, encoding="utf-8", errors="replace")  # noqa: S603
    return proc.returncode, proc.stdout + proc.stderr


def ask(runner: Runner, args: list[str]) -> str:
    code, out = runner(args)
    if code:
        raise CheckError(f"`{' '.join(args)}` failed: {' '.join(out.split())[:160]}")
    return out.strip()


def head_and_session(runner: Runner) -> tuple[str, str, str | None]:
    head = ask(runner, ["git", "rev-parse", "HEAD"])
    subject = ask(runner, ["git", "log", "-1", "--format=%s", "HEAD"])
    found = HANDOFF_SUBJECT.search(subject)
    return head, subject, found.group(1) if found else None


def last_checked(repo: Path) -> str | None:
    try:
        return (repo / PLANNER_OK).read_text(encoding="utf-8-sig").strip() or None
    except OSError:
        return None


def runs_of(runner: Runner, sha: str) -> list[dict]:
    out = ask(runner, ["gh", "run", "list", "--workflow", WORKFLOW, "--commit", sha, "--json", "number,databaseId,status,conclusion,attempt"])
    try:
        return json.loads(out or "[]")
    except ValueError:
        raise CheckError(f"gh's list of {sha[:7]}'s runs is not JSON") from None


def records(repo: Path) -> dict[str, dict]:
    """The checks made, by the full sha of the hand-off verified: its session, when, and the rows that failed."""
    path = repo / CHECKED
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError(data)
        return data
    except (OSError, ValueError) as exc:
        raise CheckError(
            f"{CHECKED.as_posix()} cannot be read ({exc}); the planner chat repairs it, or removes it, which sends every hand-off it holds back to NEW"
        ) from None


def first_parent_line(runner: Runner) -> list[str]:
    """HEAD and the commits before it on the branch, newest first."""
    return ask(runner, ["git", "log", "--first-parent", "--format=%H", "HEAD", "--max-count", "400"]).split()


def base_of(repo: Path, runner: Runner) -> str | None:
    """Where the next check starts (M-R6's second round, blocker 1): the newest commit before HEAD that
    ``.gate/planner-ok`` names or whose check closed and passed or was accepted."""
    done = records(repo)
    marks = {sha for sha, r in done.items() if r.get("closed") and (not r.get("failed") or r.get("accepted"))}
    ok = last_checked(repo)
    if ok:
        marks.add(ok)
    return next((sha for sha in first_parent_line(runner)[1:] if sha in marks), ok)


def holds(repo: Path, runner: Runner, head: str) -> str | None:
    """Why ``.gate/planner-ok`` may not name HEAD yet, or None: no closed check of it, a row failed, an earlier check
    that failed or never closed, a K line unread."""
    done = records(repo)
    record = done.get(head)
    if record is None:
        return "no check of it is recorded"
    if not record.get("closed"):
        return "its reading has not closed"
    if record.get("failed") and not record.get("accepted"):
        return f"a row failed: {record['failed'][0]}"
    line = first_parent_line(runner)
    stop = line.index(last_checked(repo)) if last_checked(repo) in line else len(line)
    for sha in line[1:stop]:
        earlier = done.get(sha)
        if earlier and not earlier.get("accepted") and (earlier.get("failed") or not earlier.get("closed")):
            return f"the check of {sha[:7]} stands open or failed until the planner chat accepts or clears it"
    held = [e for e in entries(repo) if e.kind == "K" and not e.read]
    if held:
        return f"K{held[0].number} is kept for Dwayne, unread"
    return None


def write_records(repo: Path, data: dict[str, dict]) -> None:
    path = repo / CHECKED
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")


def session_start_module():
    sys.path.insert(0, str(TOOLS))
    import session_start  # noqa: PLC0415 - standard library only, like this file

    return session_start


# ---------------------------------------------------------------------------- status and verify
def status(repo: Path, runner: Runner = run) -> tuple[str, str]:
    head, subject, session = head_and_session(runner)
    if last_checked(repo) == head:
        return "NONE", f"NONE: no new hand-off: {PLANNER_OK.as_posix()} names HEAD {head[:7]}, already checked."
    if session is None:
        return (
            "NONE",
            f"NONE: HEAD's subject is not a session's hand-off (\"{subject[:120]}\"): a session is at work, or none has handed off since the last check.",
        )
    start = session_start_module()  # decision 267: nothing is written in the folder while a session works there (M-R6's review)
    try:
        start.no_other_session_is_at_work(repo, lambda args: ask(runner, ["git", *args]), lambda args: "")
    except start.Stop as exc:
        return "WAIT", f"WAIT: {exc}"
    done = records(repo)

    def looks(sha: str) -> str:
        return (
            f"the planner chat looks, and accepts it (`python tools/planner_check.py accept {sha[:7]}`) or has it checked again"
            f" (`python tools/planner_check.py clear {sha[:7]}`)."
        )

    line = first_parent_line(runner)
    stop = line.index(last_checked(repo)) if last_checked(repo) in line else len(line)
    for sha in line[1:stop]:  # an earlier check on the branch, after the last ok, that failed or never closed holds this one
        record = done.get(sha)
        if record and not record.get("accepted") and (record.get("failed") or not record.get("closed")):
            why = f"failed ({record['failed'][0]})" if record.get("failed") else "stopped before its reading closed"
            return "CHECKED", f"CHECKED: the check of session {record.get('session')}'s hand-off {sha[:7]} {why}; {looks(sha)}"
    if head in done:
        if not done[head].get("closed"):
            return "CHECKED", f"CHECKED: the check of session {session}'s hand-off {head[:7]} stopped before its reading closed; {looks(head)}"
        if done[head].get("failed") and not done[head].get("accepted"):
            return "CHECKED", f"CHECKED: session {session}'s hand-off {head[:7]} was checked and a row failed: {done[head]['failed'][0]}; {looks(head)}"
        held = [e for e in entries(repo) if e.kind == "K" and not e.read]
        if held:
            return "CHECKED", (
                f"CHECKED: session {session}'s hand-off {head[:7]} was checked; K{held[0].number} is kept for Dwayne and unread, so"
                f" {PLANNER_OK.as_posix()} waits for his reading."
            )
        return "READY", f"READY: session {session}'s hand-off {head[:7]} was checked and nothing waits: run `ok`."
    found = runs_of(runner, head)
    if not found:
        return "WAIT", f"WAIT: gh lists no run on the hand-off {head[:7]} yet; the next tick checks it."
    unfinished = [r for r in found if r.get("status") != "completed"]
    if unfinished:
        return "WAIT", f"WAIT: run {unfinished[0].get('number')} on the hand-off {head[:7]} is not finished; the next tick checks it."
    return "NEW", f"NEW: session {session}'s hand-off {head[:7]} to check (the last checked: {(last_checked(repo) or 'none')[:7]})."


def section(text: str, title: str) -> list[str]:
    out, inside = [], False
    for line in text.splitlines():
        if line.startswith("#"):
            inside = title.lower() in line.lower()
            continue
        if inside and line.strip():
            out.append(line.strip())
    return out


def handoffs_since(runner: Runner, checked: str | None) -> list[tuple[str, str, str | None]]:
    """Each closing commit since the last checked one, oldest first: its sha, its session, and the closing commit before it."""
    log = ask(runner, ["git", "log", "--first-parent", "--format=%H%x00%s", "HEAD", "--max-count", "400"]).splitlines()
    found, out = [], []
    for line in log:
        sha, _, subject = line.partition("\0")
        if sha == checked:
            break
        match = HANDOFF_SUBJECT.search(subject)
        if match:
            found.append((sha, match.group(1)))
    previous = checked
    for sha, session in reversed(found):
        out.append((sha, session, previous))
        previous = sha
    return out


def changed_goldens(runner: Runner, checked: str | None) -> list[str]:
    """Every golden added or changed since the last check (M-R6's review): the test goldens' files and the hands-on
    views whose record in tools/handson/goldens.json was added or changed."""
    if not checked:
        return []
    out = [
        " ".join(line.split()) for line in ask(runner, ["git", "diff", "--name-status", f"{checked}..HEAD", "--", TEST_GOLDENS]).splitlines() if line.strip()
    ]

    def views(rev: str) -> dict:
        code, text = runner(["git", "show", f"{rev}:{HANDSON_GOLDENS}"])
        try:
            return json.loads(text) if code == 0 else {}
        except ValueError:
            return {}

    before, after = views(checked), views("HEAD")
    out += [f"changed {HANDSON_GOLDENS}: {name}" for name in sorted(after) if name in before and after[name] != before[name]]
    out += [f"added {HANDSON_GOLDENS}: {name}" for name in sorted(after) if name not in before]
    return out


def checked_once(repo: Path, runner: Runner) -> tuple[list[Row], dict[str, list[str]], str, str | None]:
    """Decision 267's check of every hand-off since the last checked one: the rows, the lists, HEAD and its session."""
    head, _subject, session = head_and_session(runner)
    if session is None:
        raise CheckError("HEAD is not a session's hand-off, so there is nothing to verify")
    branch = ask(runner, ["git", "rev-parse", "--abbrev-ref", "HEAD"])
    checked = base_of(repo, runner)  # the last closed check or ok, not planner-ok alone (M-R6's second round, blocker 1)
    rows: list[Row] = []
    for sha, name, base in handoffs_since(runner, checked):
        report = f"docs/progress/reports/session-{name.lower()}-report.md"
        committed = runner(["git", "cat-file", "-e", f"{sha}:{report}"])[0] == 0
        rows.append(Row(f"the report {report} is committed", committed, f"in {sha[:7]}'s tree" if committed else f"not in {sha[:7]}'s tree (decision 247)"))
        claim = f"verify_report.py passes {report} on {branch}"
        if not committed:
            rows.append(Row(claim, False, "no report to read"))
            continue
        code, out = runner([sys.executable, "tools/verify_report.py", report, "--branch", branch, *(["--base", base] if base else [])])
        fails = [" ".join(line.split()) for line in out.splitlines() if "FAIL" in line]
        rows.append(Row(claim, code == 0 and not fails, fails[0][:200] if fails else f"exit {code}"))
    shas = ask(runner, ["git", "rev-list", "--first-parent", f"{checked}..HEAD" if checked else "HEAD", "--max-count", "400"]).split()
    bad, head_run = [], None
    for sha in shas:
        found = runs_of(runner, sha)
        if not found:
            bad.append(f"no run on {sha[:7]}")
        for one in found:
            if sha == head:
                head_run = one
            if one.get("status") != "completed" or one.get("conclusion") != "success" or one.get("attempt", 1) != 1:
                state = one.get("conclusion") or one.get("status")
                bad.append(f"run {one.get('number')} on {sha[:7]}: {state}" + (f", attempt {one.get('attempt')}" if one.get("attempt", 1) != 1 else ""))
    rows.append(Row("every run since the last checked hand-off is green at attempt 1", not bad, "; ".join(bad) or f"{len(shas)} commit(s), each green"))
    if head_run is None:
        rows.append(Row("the hand-off's run counts its tests in every job", False, "no run on the hand-off"))
    else:
        code, out = runner([sys.executable, "tools/run_count.py", str(head_run.get("databaseId"))])
        last = [line for line in out.splitlines() if line.strip()]
        rows.append(Row("the hand-off's run counts its tests in every job", code == 0, last[-1][:200] if last else f"exit {code}"))
    reading: dict[str, list[str]] = {"entries": [], "open points": [], "queue": [], "goldens": changed_goldens(runner, checked), "kept views": []}
    if checked:
        diff = ask(runner, ["git", "diff", "--unified=0", f"{checked}..HEAD", "--", f"docs/status/{branch}-decisions.md"])
        reading["entries"] = [line[1:] for line in diff.splitlines() if line.startswith(("+- **S", "+- **M"))]
    try:
        reading["open points"] = section((repo / HANDOFF).read_text(encoding="utf-8"), "Open points for Dwayne")
    except OSError:
        reading["open points"] = [f"{HANDOFF.as_posix()} is missing"]
    reading["queue"] = [row for row in open_queue_rows(repo) if row_id(row) not in answered_rows(repo)]
    code, out = runner([sys.executable, "tools/golden.py", "kept", "--handson"])
    listed = {view for sha, record in records(repo).items() if sha != head for view in record.get("views", [])}  # a kept view is read once
    reading["kept views"] = (
        [line.strip() for line in out.splitlines() if line.startswith("  ") and line.strip() not in listed]
        if code == 0
        else [f"golden.py kept --handson failed: {out.strip()[:160]}"]
    )
    return rows, reading, head, session


def verify(repo: Path, runner: Runner = run, record: bool = True) -> tuple[list[Row], dict[str, list[str]]]:
    """The rows and the lists; the check recorded for HEAD, open until ``done`` closes its reading, so the hand-off is
    checked once and never passed on a reading a tick left part way (M-R6's review rounds)."""
    rows, reading, head, session = checked_once(repo, runner)
    if record:
        done = records(repo)
        done[head] = {
            "session": session,
            "at": f"{datetime.now():%Y-%m-%d %H:%M}",
            "failed": [f"{r.claim} ({r.detail})" for r in rows if not r.ok],
            "closed": False,
            "accepted": False,
            "views": reading["kept views"],
        }
        write_records(repo, done)
    return rows, reading


def done(repo: Path, runner: Runner = run) -> str:
    """The reading closed (the instruction's step 5, every NEW tick): the ok written when nothing holds it."""
    head, _subject, session = head_and_session(runner)
    checks = records(repo)
    if head not in checks:
        raise CheckError(f"no check of HEAD {head[:7]} is recorded: run `verify` first")
    checks[head]["closed"] = True
    write_records(repo, checks)
    reason = holds(repo, runner, head)
    if reason:
        return f"closed the check of session {session}'s hand-off {head[:7]}; {PLANNER_OK.as_posix()} waits: {reason}."
    return f"closed the check of session {session}'s hand-off {head[:7]}; {write_ok(repo, head)}"


def one_record(done: dict[str, dict], sha: str) -> str:
    found = [full for full in done if full.startswith(sha)]
    if len(found) != 1:
        raise CheckError(f"{CHECKED.as_posix()} holds {len(found)} check(s) of {sha}: name one by its sha")
    return found[0]


def accept(repo: Path, sha: str) -> str:
    """The planner chat's: a check that failed or never closed accepted as checked (a red run whose fix followed), so
    it holds nothing and the next check starts after it (M-R6's second round, major 3)."""
    checks = records(repo)
    full = one_record(checks, sha)
    checks[full].update(closed=True, accepted=True)
    write_records(repo, checks)
    return f"accepted the check of session {checks[full].get('session')}'s hand-off {full[:7]}: the next check starts after it"


def clear(repo: Path, sha: str) -> str:
    """The planner chat's: a check taken away, so the next tick checks that hand-off again."""
    checks = records(repo)
    full = one_record(checks, sha)
    del checks[full]
    write_records(repo, checks)
    return f"cleared the check of {full[:7]}: the next tick checks it again"


# ---------------------------------------------------------------------------- the queue and the answers
def open_queue_rows(repo: Path) -> list[str]:
    try:
        lines = (repo / QUEUE).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    out = []
    for line in lines:  # a row with its Answered cell empty is open (tools/items.py writes the queue)
        cells = [p.strip() for p in line.strip().strip("|").split(" | ")]
        if re.match(r"^\| Q\d+ \|", line) and (len(cells) < 6 or not cells[5]):
            out.append(line.strip())
    return out


def row_id(row: str) -> str:
    return row.strip().strip("|").split(" | ")[0].strip()


def answered_rows(repo: Path) -> set[str]:
    return {m.group(1) for e in entries(repo) if e.kind == "A" for m in _QUEUED.finditer(e.text)}


def entries(repo: Path) -> list[Entry]:
    path = repo / ANSWERS
    if not path.is_file():
        return []
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, ValueError) as exc:
        raise CheckError(f"{ANSWERS.as_posix()} cannot be read ({exc})") from None
    out = []
    for line in lines:
        if _LISTED.match(line):
            found = ENTRY.match(line)
            if not found:
                raise CheckError(f"{ANSWERS.as_posix()} holds a line it cannot read: {line.strip()[:120]}")
            out.append(Entry(found["kind"], int(found["number"]), found["read"] != " ", found["at"], found["sha"], found["text"]))
    return out


def add_entry(repo: Path, kind: str, sha: str, text: str) -> int:
    number = max((e.number for e in entries(repo)), default=0) + 1
    path = repo / ANSWERS
    path.parent.mkdir(parents=True, exist_ok=True)
    body = path.read_text(encoding="utf-8") if path.is_file() else ANSWERS_HEAD
    if not body.endswith("\n"):
        body += "\n"
    path.write_text(body + f"- [ ] {kind}{number} {datetime.now():%Y-%m-%d %H:%M} on {sha[:7]}: {' '.join(text.split())}\n", encoding="utf-8")
    return number


def next_decision(repo: Path, branch: str) -> int:
    numbers = []
    for path in (repo / PLANNER_FILE, repo / "docs" / "status" / f"{branch}-decisions.md"):
        if path.is_file():
            numbers += [int(m.group(1)) for m in map(_NUMBERED.match, path.read_text(encoding="utf-8").splitlines()) if m]
    return max(numbers, default=0) + 1


def words(text: str, stop: bool = True) -> str:
    """One line of text (a line break would split a decision), its last full stop taken off where one is added."""
    text = " ".join(text.split())
    text = text.rstrip(".") if stop else text
    if not text:
        raise CheckError("an answer carries its question, the answer, its reason and the option not taken (decision 295)")
    return text


def answer(repo: Path, runner: Runner = run, *, question: str, answer: str, reason: str, not_taken: str, queue: str | None = None) -> str:
    head, _subject, session = head_and_session(runner)
    branch = ask(runner, ["git", "rev-parse", "--abbrev-ref", "HEAD"])
    if queue is not None and queue not in {row_id(row) for row in open_queue_rows(repo)}:
        raise CheckError(f"{QUEUE.as_posix()} has no open row {queue}")
    asked, said, why, other = words(question, stop=False), words(answer), words(reason), words(not_taken)
    number = next_decision(repo, branch)
    on = f"session {session}'s hand-off {head[:7]}" if session else f"HEAD {head[:7]}"
    edit = f" Edit: `python tools/items.py answer {queue} --decision {number}`." if queue else ""
    line = (
        f"{number}. (the scheduled planner check under decision 295, {datetime.now():%Y-%m-%d}; on {on}, decision 311) "
        f"{asked} {said}. Reason: {why}. The option not taken: {other}.{edit}"
    )
    path = repo / PLANNER_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    body = path.read_text(encoding="utf-8") if path.is_file() else "# The planner's file\n\n## Decisions\n"
    path.write_text(body.rstrip("\n") + f"\n\n{line}\n", encoding="utf-8")
    listed = f"decision {number}: {asked} {said}." + (f" (queue {queue})" if queue else "") + f" (reason: {why}; not taken: {other})"
    k = add_entry(repo, "A", head, listed)
    return f"A{k}: decision {number} recorded in {PLANNER_FILE.as_posix()} and listed in {ANSWERS.as_posix()}, unread."


def keep(repo: Path, runner: Runner = run, *, question: str, why: str) -> str:
    if why not in KEPT:
        raise CheckError(f"{why!r} is not a point decision 295 keeps for Dwayne: {', '.join(KEPT.values())} (decision 311)")
    head, _subject, _session = head_and_session(runner)
    k = add_entry(repo, "K", head, f"kept for Dwayne ({KEPT[why]}): {words(question, stop=False)}")
    return f"K{k}: kept for Dwayne ({why}), listed in {ANSWERS.as_posix()}, unread; no decision recorded."


def write_ok(repo: Path, head: str) -> str:
    path = repo / PLANNER_OK
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(head + "\n", encoding="utf-8")  # the sha whose check is recorded, not HEAD read again (M-R6's review)
    return f"{PLANNER_OK.as_posix()}: {head}"


def mark_ok(repo: Path, runner: Runner = run) -> str:
    """``.gate/planner-ok`` names HEAD once its recorded check closed and passed (or was accepted), no earlier check
    stands open or failed, and no K line is unread."""
    head = ask(runner, ["git", "rev-parse", "HEAD"])
    reason = holds(repo, runner, head)
    if reason:
        raise CheckError(f"{PLANNER_OK.as_posix()} not written: {reason}")
    return write_ok(repo, head)


def mark_read(repo: Path, names: list[str]) -> list[str]:
    path = repo / ANSWERS
    if not path.is_file():
        raise CheckError(f"there is no {ANSWERS.as_posix()}, so there is no line to mark read")
    known = entries(repo)
    wanted = {f"{e.kind}{e.number}" for e in known} if names == ["--all"] else set(names)
    missing = sorted(wanted - {f"{e.kind}{e.number}" for e in known})
    if missing:
        raise CheckError(f"no answer {missing[0]} in {ANSWERS.as_posix()}")
    lines, done = path.read_text(encoding="utf-8").splitlines(), []
    for i, line in enumerate(lines):
        found = ENTRY.match(line)
        if found and f"{found['kind']}{found['number']}" in wanted and found["read"] == " ":
            lines[i] = line.replace("[ ]", "[x]", 1)
            done.append(f"{found['kind']}{found['number']} marked read")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return done


# ---------------------------------------------------------------------------- the command line
def main(argv: list[str] | None = None, repo: Path = REPO, runner: Runner = run) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status")
    sub.add_parser("verify")
    a = sub.add_parser("answer")
    for name in ("--question", "--answer", "--reason", "--not-taken"):
        a.add_argument(name, required=True)
    a.add_argument("--queue")
    k = sub.add_parser("keep")
    k.add_argument("--question", required=True)
    k.add_argument("--why", required=True)
    sub.add_parser("ok")
    sub.add_parser("done")
    c = sub.add_parser("clear")
    c.add_argument("sha")
    p = sub.add_parser("accept")
    p.add_argument("sha")
    r = sub.add_parser("read")
    r.add_argument("names", nargs="*")
    r.add_argument("--all", action="store_true")
    sub.add_parser("list")
    args = parser.parse_args(argv)
    try:
        if args.command == "status":
            print(status(repo, runner)[1])
            return 0
        if args.command == "verify":
            rows, reading = verify(repo, runner)
            for row in rows:
                print(f"{'PASS' if row.ok else 'FAIL'}: {row.claim} ({row.detail})")
            for name, lines in reading.items():
                print(f"{name} ({len(lines)}):" + "".join(f"\n  {line}" for line in lines))
            return 0 if all(r.ok for r in rows) else 1
        if args.command == "answer":
            print(answer(repo, runner, question=args.question, answer=args.answer, reason=args.reason, not_taken=args.not_taken, queue=args.queue))
        elif args.command == "keep":
            print(keep(repo, runner, question=args.question, why=args.why))
        elif args.command == "ok":
            print(mark_ok(repo, runner))
        elif args.command == "done":
            print(done(repo, runner))
        elif args.command == "clear":
            print(clear(repo, args.sha))
        elif args.command == "accept":
            print(accept(repo, args.sha))
        elif args.command == "read":
            if not args.names and not args.all:
                raise CheckError("name the lines to mark read (A1 K2 ...) or give --all")
            print("\n".join(mark_read(repo, ["--all"] if args.all else args.names)) or "nothing to mark: every line named was read")
        else:
            for e in entries(repo):
                print(f"{e.kind}{e.number} {'read' if e.read else 'UNREAD'} {e.at} on {e.sha}: {e.text}")
        return 0
    except CheckError as exc:
        print(f"planner_check: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
