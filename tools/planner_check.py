"""The planner's check on a schedule (Phase 2.5 item M-R6; decisions 267, 271, 295 and 311).

    python tools/planner_check.py status     one line: NONE (no hand-off to check), WAIT (its run not finished) or NEW
    python tools/planner_check.py verify     the hand-off at HEAD checked as the planner chat checks one (decision 267):
                                             a row per check, PASS or FAIL, then what the check reads for itself
    python tools/planner_check.py answer --question Q --answer A --reason R --not-taken N
                                             a question answered by decision 295's rule: a numbered decision in the
                                             planner's file and an unread A line for Dwayne (decision 311)
    python tools/planner_check.py keep --question Q --why <trade-off|money|scope|files|machines|view>
                                             a point decision 295 keeps for Dwayne: an unread K line, no decision
    python tools/planner_check.py ok         .gate/planner-ok names HEAD, only when every row passes and no K line is
                                             unread
    python tools/planner_check.py read <A1 K2 ...|--all>
                                             Dwayne's: lines marked read
    python tools/planner_check.py list       the lines, read and unread

The Desktop scheduled task ``jjcad-planner-check`` (``docs/testing/planner-task.md``) runs it: ``status`` first, and on
NONE or WAIT one line and an end. Its rows (decision 267's list): the session's report committed at
``docs/progress/reports/session-<name>-report.md``; ``tools/verify_report.py`` passing it on the branch; every run of
``tests.yml`` on the commits since the last checked hand-off (``.gate/planner-ok``) green at attempt 1; the hand-off's
run counted in every job (``tools/run_count.py``). What it reads for itself: the S- and M-entries the decisions file
gained, the kept hands-on goldens (``golden.py kept --handson``), the hand-off note's open points and the queue's open
rows. Its writes are git-ignored or outside the tracked tree: the planner's file (``docs/research/planner-decisions.md``),
``.gate/planner-answers.md`` and ``.gate/planner-ok``; it never commits, pushes or clears a golden.
``tools/session_start.py`` reads the answers (its thirteenth stop): the build stops three sessions past an A line Dwayne
has not marked read, and at once on an unread K line. Standard library, ``git`` and ``gh``; the runner is injectable.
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
ANSWERS = Path(".gate") / "planner-answers.md"
PLANNER_OK = Path(".gate") / "planner-ok"
PLANNER_FILE = Path("docs") / "research" / "planner-decisions.md"
HANDOFF = Path("docs") / "progress" / "handoff.md"
QUEUE = Path("docs") / "decisions" / "queue.md"
WORKFLOW = "tests.yml"
MAX_PAST = 3  # decision 311: the build runs at most three sessions past an answer Dwayne has not read
# A closing commit's subject, as tools/verify_report.py and tools/session_start.py read it (a test holds them equal).
HANDOFF_SUBJECT = re.compile(r"\bsession ([A-Za-z0-9]+) hand-off\b", re.IGNORECASE)
KEPT = {  # decision 311's list of what decision 295 keeps for Dwayne
    "trade-off": "a real trade-off",
    "money": "money",
    "scope": "scope",
    "files": "a risk to his files",
    "machines": "his machines and purchases",
    "view": "a doubtful view",
}
ENTRY = re.compile(r"^- \[(?P<read>[ xX])\] (?P<kind>[AK])(?P<number>\d+) (?P<at>\d{4}-\d\d-\d\d \d\d:\d\d) on (?P<sha>[0-9a-f]{7,40}): (?P<text>.*)$")
_NUMBERED = re.compile(r"^(\d+)\. ")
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


# ---------------------------------------------------------------------------- status and verify
def status(repo: Path, runner: Runner = run) -> tuple[str, str]:
    head, subject, session = head_and_session(runner)
    checked = last_checked(repo)
    if checked == head:
        return "NONE", f"NONE: no new hand-off: {PLANNER_OK.as_posix()} names HEAD {head[:7]}, already checked."
    if session is None:
        return (
            "NONE",
            f"NONE: HEAD's subject is not a session's hand-off (\"{subject[:120]}\"): a session is at work, or none has handed off since the last check.",
        )
    runs = runs_of(runner, head)
    if not runs:
        return "WAIT", f"WAIT: gh lists no run on the hand-off {head[:7]} yet; the next tick checks it."
    unfinished = [r for r in runs if r.get("status") != "completed"]
    if unfinished:
        return "WAIT", f"WAIT: run {unfinished[0].get('number')} on the hand-off {head[:7]} is not finished; the next tick checks it."
    return "NEW", f"NEW: session {session}'s hand-off {head[:7]} to check (the last checked: {checked[:7] if checked else 'none'})."


def section(text: str, title: str) -> list[str]:
    lines, out, inside = text.splitlines(), [], False
    for line in lines:
        if line.startswith("#"):
            inside = title.lower() in line.lower()
            continue
        if inside and line.strip():
            out.append(line.strip())
    return out


def verify(repo: Path, runner: Runner = run) -> tuple[list[Row], dict[str, list[str]]]:
    """Decision 267's check of the hand-off at HEAD: the rows, and what the check reads for itself."""
    head, _subject, session = head_and_session(runner)
    if session is None:
        raise CheckError("HEAD is not a session's hand-off, so there is nothing to verify")
    branch = ask(runner, ["git", "rev-parse", "--abbrev-ref", "HEAD"])
    checked = last_checked(repo)
    report = f"docs/progress/reports/session-{session.lower()}-report.md"
    rows: list[Row] = []
    committed = runner(["git", "cat-file", "-e", f"HEAD:{report}"])[0] == 0
    rows.append(Row(f"the report {report} is committed", committed, "in HEAD's tree" if committed else "not in HEAD's tree (decision 247)"))
    if committed:
        code, out = runner([sys.executable, "tools/verify_report.py", report, "--branch", branch])
        fails = [" ".join(line.split()) for line in out.splitlines() if "FAIL" in line]
        rows.append(Row(f"verify_report.py passes the report on {branch}", code == 0 and not fails, fails[0][:200] if fails else f"exit {code}"))
    else:
        rows.append(Row(f"verify_report.py passes the report on {branch}", False, "no report to read"))
    shas = ask(runner, ["git", "rev-list", "--first-parent", f"{checked}..HEAD" if checked else "HEAD", "--max-count", "200"]).split()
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
    reading: dict[str, list[str]] = {"entries": [], "open points": [], "queue": [], "kept views": []}
    decisions = f"docs/status/{branch}-decisions.md"
    if checked:
        diff = ask(runner, ["git", "diff", "--unified=0", f"{checked}..HEAD", "--", decisions])
        reading["entries"] = [line[1:] for line in diff.splitlines() if line.startswith(("+- **S", "+- **M"))]
    try:
        reading["open points"] = section((repo / HANDOFF).read_text(encoding="utf-8"), "Open points for Dwayne")
    except OSError:
        reading["open points"] = [f"{HANDOFF.as_posix()} is missing"]
    try:
        queue_lines = (repo / QUEUE).read_text(encoding="utf-8").splitlines()
    except OSError:
        queue_lines = []
    for line in queue_lines:  # a row with its Answered cell empty is open (tools/items.py writes the queue)
        cells = [p.strip() for p in line.strip().strip("|").split(" | ")]
        if re.match(r"^\| Q\d+ \|", line) and (len(cells) < 6 or not cells[5]):
            reading["queue"].append(line.strip())
    code, out = runner([sys.executable, "tools/golden.py", "kept", "--handson"])
    reading["kept views"] = (
        [line.strip() for line in out.splitlines() if line.startswith("  ")] if code == 0 else [f"golden.py kept --handson failed: {out.strip()[:160]}"]
    )
    return rows, reading


# ---------------------------------------------------------------------------- the answers
def entries(repo: Path) -> list[Entry]:
    path = repo / ANSWERS
    if not path.is_file():
        return []
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except OSError as exc:
        raise CheckError(f"{ANSWERS.as_posix()} cannot be read ({exc})") from None
    out = []
    for line in lines:
        if line.startswith("- ["):
            found = ENTRY.match(line)
            if not found:
                raise CheckError(f"{ANSWERS.as_posix()} holds a line it cannot read: {line[:120]}")
            out.append(Entry(found["kind"], int(found["number"]), found["read"] != " ", found["at"], found["sha"], found["text"]))
    return out


def add_entry(repo: Path, kind: str, sha: str, text: str) -> int:
    known = entries(repo)
    number = max((e.number for e in known), default=0) + 1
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


def sentence(text: str) -> str:
    text = " ".join(text.split()).rstrip(".")
    if not text:
        raise CheckError("an answer carries its question, the answer, its reason and the option not taken (decision 295)")
    return text


def answer(repo: Path, runner: Runner = run, *, question: str, answer: str, reason: str, not_taken: str) -> str:
    head, _subject, session = head_and_session(runner)
    branch = ask(runner, ["git", "rev-parse", "--abbrev-ref", "HEAD"])
    parts = [sentence(question), sentence(answer), sentence(reason), sentence(not_taken)]
    number = next_decision(repo, branch)
    on = f"session {session}'s hand-off {head[:7]}" if session else f"HEAD {head[:7]}"
    line = (
        f"{number}. (the scheduled planner check under decision 295, {datetime.now():%Y-%m-%d}; on {on}, decision 311) "
        f"{question.strip()} {parts[1]}. Reason: {parts[2]}. The option not taken: {parts[3]}."
    )
    path = repo / PLANNER_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    body = path.read_text(encoding="utf-8") if path.is_file() else "# The planner's file\n\n## Decisions\n"
    path.write_text(body.rstrip("\n") + f"\n\n{line}\n", encoding="utf-8")
    k = add_entry(repo, "A", head, f"decision {number}: {question.strip()} {parts[1]}. (reason: {parts[2]}; not taken: {parts[3]})")
    return f"A{k}: decision {number} recorded in {PLANNER_FILE.as_posix()} and listed in {ANSWERS.as_posix()}, unread."


def keep(repo: Path, runner: Runner = run, *, question: str, why: str) -> str:
    if why not in KEPT:
        raise CheckError(f"{why!r} is not a point decision 295 keeps for Dwayne: {', '.join(KEPT.values())} (decision 311)")
    head, _subject, _session = head_and_session(runner)
    k = add_entry(repo, "K", head, f"kept for Dwayne ({KEPT[why]}): {sentence(question)}")
    return f"K{k}: kept for Dwayne ({why}), listed in {ANSWERS.as_posix()}, unread; no decision recorded."


def mark_ok(repo: Path, runner: Runner = run) -> str:
    rows, _reading = verify(repo, runner)
    failed = [r for r in rows if not r.ok]
    if failed:
        raise CheckError(f"{PLANNER_OK.as_posix()} not written: {failed[0].claim} fails ({failed[0].detail})")
    held = [e for e in entries(repo) if e.kind == "K" and not e.read]
    if held:
        raise CheckError(f"{PLANNER_OK.as_posix()} not written: K{held[0].number} is kept for Dwayne, unread ({held[0].text[:120]})")
    head = ask(runner, ["git", "rev-parse", "HEAD"])
    path = repo / PLANNER_OK
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(head + "\n", encoding="utf-8")
    return f"{PLANNER_OK.as_posix()}: {head}"


def mark_read(repo: Path, names: list[str]) -> list[str]:
    known = entries(repo)
    wanted = {f"{e.kind}{e.number}" for e in known} if names == ["--all"] else set(names)
    missing = sorted(wanted - {f"{e.kind}{e.number}" for e in known})
    if missing:
        raise CheckError(f"no answer {missing[0]} in {ANSWERS.as_posix()}")
    path = repo / ANSWERS
    lines, done = path.read_text(encoding="utf-8").splitlines(), []
    for i, line in enumerate(lines):
        found = ENTRY.match(line)
        if found and f"{found['kind']}{found['number']}" in wanted and found["read"] == " ":
            lines[i] = line.replace("- [ ]", "- [x]", 1)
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
    k = sub.add_parser("keep")
    k.add_argument("--question", required=True)
    k.add_argument("--why", required=True)
    sub.add_parser("ok")
    r = sub.add_parser("read")
    r.add_argument("names", nargs="+")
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
            print(answer(repo, runner, question=args.question, answer=args.answer, reason=args.reason, not_taken=args.not_taken))
        elif args.command == "keep":
            print(keep(repo, runner, question=args.question, why=args.why))
        elif args.command == "ok":
            print(mark_ok(repo, runner))
        elif args.command == "read":
            print("\n".join(mark_read(repo, args.names)) or "nothing to mark: every line named was read")
        else:
            for e in entries(repo):
                print(f"{e.kind}{e.number} {'read' if e.read else 'UNREAD'} {e.at} on {e.sha}: {e.text}")
        return 0
    except CheckError as exc:
        print(f"planner_check: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
