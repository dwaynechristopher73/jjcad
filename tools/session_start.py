"""The scheduled task's start check (chunk 6b item M-K, decision 266): may a build session start itself here, now?

    python tools/session_start.py          prints one line, "GO: ..." or "STOP: ..." with its reason, and exits 0 or 1
    python tools/session_start.py --task   the scheduled task's form: the same, and on STOP the asking run's own
                                           session mark (item M-L) is taken away, since that run ends
    python tools/session_start.py --task --route B --model <id> --effort <level>
                                           a route's task (item M-R2, decision 318): the twelfth stop below, with the
                                           session's own model and effort as it read them

The Desktop scheduled task ``jjcad-build`` (``docs/testing/build-task.md``) runs this before anything else: on STOP it
prints the sentence and ends; on GO it carries out ``docs/research/next-session-prompt.md``. A session Dwayne starts by
pasting a prompt is not held by it: that prompt's own SETUP stands. The check reads and changes nothing (no fetch, no
file written) but, with ``--task`` on a STOP, the asking run's own git-ignored mark in ``.gate/sessions/``; it uses the
standard library, ``git`` and ``gh`` only. It stops, in this order, when:

1. the working tree is not clean, or a stash is held;
2. the branch is not the chunk's (the one the prompt's header names);
3. HEAD is not level with origin's branch (``git ls-remote``);
4. HEAD's subject is not a session's hand-off;
5. the prompt's header sha is not HEAD's parent;
6. HEAD's run of ``tests.yml`` is not green at attempt 1 (a rerun is not evidence);
7. ``.gate/run.lock`` is held by a live process;
8. three items are blocked;
9. ``docs/progress/handoff.md`` says STOP: a line of it starts with the word STOP in capitals;
10. the one-ahead cap fails: ``.gate/planner-ok`` (git-ignored, written by the planner chat on the PC: the full sha of
    the last hand-off commit it has checked) names neither HEAD nor the hand-off commit before HEAD on the branch;
11. another session is at work in the folder (decision 269, item M-L): a mark in ``.gate/sessions/`` that
    ``tools/session_mark.py`` wrote at another session's start, with no hand-off commit after it at HEAD and younger
    than ``session_mark.MARK_HOURS``; the asking run's own mark (``CLAUDE_CODE_SESSION_ID``) never stops it;
12. the route (item M-R2, decision 318): the prompt's header names its route, model and level (item M-R1,
    ``tools/routes.py``), and the marks ``tools/model_out.py`` keeps say whose weekly usage is out: while
    ``.gate/fable-out`` stands a route F prompt runs on Opus 5.5 at xhigh if the reset is a day or more away and
    otherwise waits, and while ``.gate/opus-out`` stands a route B prompt runs on Fable 5.2 at medium. Whatever the
    arguments, it stops on a header that names two routes or a route with another model, a mark that cannot be read,
    Fable's wait and both models out; with ``--route`` also on a header with no route and a prompt that runs on another
    route's model (that route's task starts it; route C has no task); with ``--model`` and ``--effort`` (the session's
    own readings, from ``get_session``, which ``--task --route`` must pass) on a model or level that is not the one the
    prompt runs on. The GO line names the route of a header that has one;
13. the planner's answers (item M-R6, decision 311): ``.gate/planner-answers.md``, written by the scheduled planner
    check (``tools/planner_check.py``), holds a K line not marked read (a point decision 295 keeps for Dwayne: it stops
    at once), or an A line not marked read with three sessions' hand-offs since the hand-off it was made on;
14. git's own hooks are not set (item M-R31's amendment (j), decisions 576 and 577; checked after the eleventh):
    ``core.hooksPath`` does not read ``tools/githooks``, a shim differs from HEAD's, or HEAD holds none
    (``public_guard.hooks_problem``, the check ``python tools/public_guard.py hooks check`` runs), with the command
    Dwayne runs.

It fails closed: a part that cannot be read (no ``gh``, no prompt, a broken JSON file, a mark) is a STOP saying so.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import model_out  # noqa: E402 - standard library only, like this file (item M-R2)
import public_guard  # noqa: E402 - standard library only, like this file (item M-R31's amendment (j))
import routes  # noqa: E402 - standard library only, like this file (item M-R1)

OUT_MODEL = {"B": "opus", "F": "fable"}  # the mark that says a route's own model is out (decision 318; route C keeps none)
OUT_LABEL = {"opus": "Opus 5.5", "fable": "Fable 5.2"}
ARGS_LINE = "tools/session_start.py takes --task, --route <B, C or F>, and --model <id> with --effort <level>, each once, and nothing else"
PROMPT = Path("docs") / "research" / "next-session-prompt.md"
HANDOFF = Path("docs") / "progress" / "handoff.md"
ITEMS = Path("docs") / "progress" / "items.json"
RUN_LOCK = Path(".gate") / "run.lock"
PLANNER_OK = Path(".gate") / "planner-ok"
WORKFLOW = "tests.yml"
MAX_BLOCKED = 3
QUOTE_CHARS = 160
# A closing commit's subject, as tools/verify_report.py reads it (a test holds the two equal).
HANDOFF_SUBJECT = re.compile(r"\bsession [A-Za-z0-9]+ hand-off\b", re.IGNORECASE)
# The header tools/make_prompt.py writes on a prompt's second line, below decision 537's opt-in line (decision 541 (g)):
# "... | Step: <chunk>, session <S>: <items> | main @ <sha>, <branch> @ <sha> (".
HEADER_LINE = 1
HEADER = re.compile(
    r"^\[From: tools/make_prompt\.py, .*? \| Step: (?P<chunk>[^,\s]+), session (?P<session>[A-Za-z0-9]+): .*? \| "
    r"main @ [0-9a-f]+, (?P<branch>\S+) @ (?P<sha>[0-9a-f]{7,40}) \("
)
# The hand-off note says STOP with a line that starts with the word, after any list (-, *, +, 1., 2)), heading, quote or
# emphasis mark.
STOP_LINE = re.compile(r"^[\s>#*_+-]*(?:\d+[.)]\s+)?[\s*_]*STOP(?![A-Za-z0-9])")

Runner = Callable[[list[str]], str]


class Stop(Exception):
    """The reason no session starts: one plain sentence."""


def run_command(args: list[str], cwd: Path) -> str:
    try:
        proc = subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")  # noqa: S603
    except OSError as exc:
        raise Stop(f"`{args[0]}` could not be started ({exc}), so the start check cannot finish.") from None
    if proc.returncode:
        detail = " ".join((proc.stderr or proc.stdout).split())[:QUOTE_CHARS]
        raise Stop(f"`{' '.join(args)}` failed ({detail or 'exit ' + str(proc.returncode)}), so the start check cannot finish.")
    return proc.stdout.strip()


def pid_alive(pid: int) -> bool:
    sys.path.insert(0, str(TOOLS))
    from desktop_lock import pid_alive as alive  # noqa: PLC0415 - standard library only, like this file

    return alive(pid)


def short(text: str) -> str:
    text = " ".join(text.split())
    return text if len(text) <= QUOTE_CHARS else text[: QUOTE_CHARS - 3].rstrip() + "..."


def read(repo: Path, path: Path, what: str) -> str:
    try:
        return (repo / path).read_text(encoding="utf-8")
    except OSError:
        raise Stop(f"{path.as_posix()} ({what}) is missing or cannot be read.") from None


def header_line(text: str) -> str:
    """The prompt's header line: its second, below decision 537's opt-in line (decision 541 (g), item M-R13)."""
    lines = text.splitlines()
    return lines[HEADER_LINE] if len(lines) > HEADER_LINE else ""


def header(repo: Path) -> re.Match[str]:
    found = HEADER.match(header_line(read(repo, PROMPT, "the next session's prompt")))
    if not found:
        raise Stop(
            f"{PROMPT.as_posix()} does not carry the header tools/make_prompt.py writes on its second line, below the opt-in line,"
            " so its chunk and commit cannot be read."
        )
    return found


# ---------------------------------------------------------------------------- the eleven stops, in decisions 266 and 269's order
def tree_is_clean(repo: Path, git: Runner, gh: Runner) -> None:
    changed = [line for line in git(["status", "--porcelain"]).splitlines() if line.strip()]
    if changed:
        raise Stop(
            f"the working tree is not clean: {len(changed)} changed or untracked file(s), the first `{changed[0].split(maxsplit=1)[-1]}`;"
            " a session is working in the folder or left work behind."
        )
    stashes = [line for line in git(["stash", "list"]).splitlines() if line.strip()]
    if stashes:
        raise Stop(f"the repository holds {len(stashes)} stash(es) (`git stash list`): work is set aside that no commit carries.")


def branch_is_the_chunks(repo: Path, git: Runner, gh: Runner) -> None:
    branch, chunk = git(["rev-parse", "--abbrev-ref", "HEAD"]), header(repo)["chunk"]
    if branch != chunk:
        raise Stop(f"the branch is `{branch}`, not the chunk's branch `{chunk}` that {PROMPT.as_posix()} names.")


def head_is_level_with_origin(repo: Path, git: Runner, gh: Runner) -> None:
    branch, head = git(["rev-parse", "--abbrev-ref", "HEAD"]), git(["rev-parse", "HEAD"])
    listed = git(["ls-remote", "origin", f"refs/heads/{branch}"]).split()
    if not listed:
        raise Stop(f"origin has no branch `{branch}`: HEAD {head[:7]} is not pushed.")
    if listed[0] != head:
        raise Stop(f"HEAD {head[:7]} is not level with origin's `{branch}`, which is at {listed[0][:7]}.")


def head_is_a_hand_off(repo: Path, git: Runner, gh: Runner) -> None:
    subject = git(["log", "-1", "--format=%s", "HEAD"])
    if not HANDOFF_SUBJECT.search(subject):
        raise Stop(f"HEAD's subject is not a session's hand-off (\"{short(subject)}\"): the last session has not handed off.")


def prompt_is_for_this_commit(repo: Path, git: Runner, gh: Runner) -> None:
    named = header(repo)["sha"]
    try:
        parent = git(["rev-parse", "HEAD^"])
    except Stop:
        raise Stop("HEAD has no parent commit, so the prompt's header sha cannot be its parent.") from None
    if not parent.startswith(named):
        raise Stop(f"{PROMPT.as_posix()}'s header names {named}, not HEAD's parent {parent[:7]}: the prompt was not made for this hand-off.")


def heads_run_is_green(repo: Path, git: Runner, gh: Runner) -> None:
    head = git(["rev-parse", "HEAD"])
    out = gh(["run", "list", "--workflow", WORKFLOW, "--commit", head, "--json", "number,databaseId,status,conclusion,attempt"])
    try:
        runs = json.loads(out or "[]")
    except ValueError:
        raise Stop(f"gh's list of HEAD's runs is not JSON ({short(out)}), so HEAD's run cannot be read.") from None
    if not runs:
        raise Stop(f"gh lists no run of {WORKFLOW} on HEAD {head[:7]}: the hand-off commit's run has not started.")
    for run in runs:
        number, state = run.get("number"), run.get("conclusion") or run.get("status") or "unknown"
        if run.get("status") != "completed":
            raise Stop(f"run {number} on HEAD {head[:7]} is not finished ({state}): the hand-off waits for its green run.")
        if run.get("conclusion") != "success":
            raise Stop(f"run {number} on HEAD {head[:7]} is not green ({state}): a red run stops new work until its fix.")
        if run.get("attempt") != 1:
            raise Stop(f"run {number} on HEAD {head[:7]} is green at attempt {run.get('attempt')}, not attempt 1: a rerun is not evidence.")


def no_gate_run_is_going(repo: Path, git: Runner, gh: Runner, alive: Callable[[int], bool] = pid_alive) -> None:
    path = repo / RUN_LOCK
    if not path.is_file():
        return
    try:
        lock = json.loads(path.read_text(encoding="utf-8"))
        pid = lock.get("pid")
        if not isinstance(pid, int) or isinstance(pid, bool):
            raise TypeError(pid)
    except (OSError, ValueError, AttributeError, TypeError):
        raise Stop(f"{RUN_LOCK.as_posix()} is there and cannot be read, so a gate run may be going.") from None
    if alive(pid):
        raise Stop(f"a gate run holds {RUN_LOCK.as_posix()} (level {lock.get('level', '?')}, pid {pid}, started {lock.get('start', '?')}).")


def fewer_than_three_blocked(repo: Path, git: Runner, gh: Runner) -> None:
    try:
        items = json.loads(read(repo, ITEMS, "the items"))["items"]
        blocked = [item["id"] for item in items if item.get("status") == "blocked"]
    except (ValueError, KeyError, TypeError, AttributeError):
        raise Stop(f"{ITEMS.as_posix()} cannot be read as the items' list.") from None
    if len(blocked) >= MAX_BLOCKED:
        raise Stop(f"{len(blocked)} items are blocked ({', '.join(blocked)}): Dwayne answers the decision queue before another session starts.")


def hand_off_note_does_not_say_stop(repo: Path, git: Runner, gh: Runner) -> None:
    for line in read(repo, HANDOFF, "the last session's hand-off note").splitlines():
        if STOP_LINE.match(line):
            raise Stop(f'{HANDOFF.as_posix()} says STOP: "{short(line.strip())}"')


def planner_has_checked_all_but_the_last(repo: Path, git: Runner, gh: Runner) -> None:
    head = git(["rev-parse", "HEAD"])
    before = None
    for line in git(["log", "--first-parent", "--format=%H%x00%s", "HEAD"]).splitlines()[1:]:
        sha, _, subject = line.partition("\0")
        if HANDOFF_SUBJECT.search(subject):
            before = sha
            break
    try:
        checked = (repo / PLANNER_OK).read_text(encoding="utf-8-sig").strip()
    except OSError:
        raise Stop(f"{PLANNER_OK.as_posix()} is missing: the planner chat has not recorded the last hand-off it checked (the one-ahead cap).") from None
    if checked not in {head, before}:
        allowed = f"neither HEAD {head[:7]} nor the hand-off before it, {before[:7]}" if before else f"not HEAD {head[:7]}, the only hand-off on the branch"
        raise Stop(
            f'the one-ahead cap: {PLANNER_OK.as_posix()} names "{short(checked) or "nothing"}", {allowed}; '
            "the planner chat checks the earlier hand-off before another session starts."
        )


def session_mark_module():
    sys.path.insert(0, str(TOOLS))
    import session_mark  # noqa: PLC0415 - standard library only, like this file

    return session_mark


def no_other_session_is_at_work(repo: Path, git: Runner, gh: Runner) -> None:
    marks = session_mark_module()
    own, now = marks.own_id(), time.time()
    handed_off = None
    for path in marks.marks(repo):
        try:
            mark = marks.read_mark(path)
        except marks.MarkError as exc:
            raise Stop(
                f"a session's mark {marks.MARKS.as_posix()}/{path.name} cannot be read ({short(str(exc))}), so another session may be at work in the folder;"
                " Dwayne deletes that file once no other session works there."
            ) from None
        if own is not None and mark["session"] == own:
            continue  # the asking run's own mark
        if handed_off is None:
            handed_off = int(git(["log", "-1", "--format=%ct", "HEAD"]))
        if mark["epoch"] <= handed_off or mark["epoch"] < now - marks.MARK_HOURS * 3600:
            continue  # a hand-off commit followed it, or it is too old to count
        ends = marks.stamp(mark["epoch"] + marks.MARK_HOURS * 3600)
        raise Stop(
            f"another session is at work in the folder: session {short(mark['session'])} started {marks.stamp(mark['epoch'])} (its mark"
            f" {marks.MARKS.as_posix()}/{path.name}) and no hand-off commit has followed it; the mark stops counting at {ends}, or once"
            " Dwayne deletes that file when that session is done."
        )


def git_hooks_are_set(repo: Path, git: Runner, gh: Runner) -> None:
    """The fourteenth stop (item M-R31's amendment (j)): git's own hooks as decision 576 sets them, the set reading
    ``python tools/public_guard.py hooks check`` makes. The check's proof that git's commit-msg hook refuses a made
    message (item M-R33 (e)) is not run here: every session's setup runs ``hooks check`` itself, proof and all, before
    any commit or push (S321)."""
    why = public_guard.hooks_problem(repo)
    if why:
        raise Stop(public_guard.stop_line(why).removeprefix("STOP: "))


def the_route_holds(repo: Path, route: str | None = None, model: str | None = None, effort: str | None = None, now: datetime | None = None) -> str:
    """The twelfth stop (item M-R2, decision 318): the route the prompt runs on, the out marks considered. Returns the GO
    line's words on it ("route F: run on claude-fable-5-2 at medium"), or "" for a header with no route checked by hand."""
    first = header_line(read(repo, PROMPT, "the next session's prompt"))
    parts = routes.HEADER_ROUTE.findall(first)
    if len(parts) > 1:
        raise Stop(f"{PROMPT.as_posix()}'s header names {len(parts)} routes; a prompt names one (item M-R1).")
    found = routes.HEADER_ROUTE.search(first)
    if not found:
        if route or model or effort:
            raise Stop(f"{PROMPT.as_posix()} names no route in its header (a prompt made before item M-R1), so the task cannot tell which model starts it.")
        return ""
    named, asked_model, asked_effort = found["route"], found["model"], found["effort"]
    if named not in routes.ROUTES or asked_model != routes.ROUTES[named].model:
        raise Stop(f"{PROMPT.as_posix()}'s header names route {named} on {asked_model}, not a route of decision 318 with its model (B, C or F).")
    now = now or datetime.now(timezone.utc)
    try:
        out = model_out.standing(repo, now)
    except model_out.MarkError as exc:
        raise Stop(f"{exc}, so whose usage is out cannot be read.") from None

    def until(name: str) -> str:
        return f"{OUT_LABEL[name]}'s usage is out until {out[name].isoformat(timespec='minutes')}"

    runs_on, run_model, run_effort, note = named, asked_model, asked_effort, ""
    if named in OUT_MODEL and OUT_MODEL[named] in out:
        own = OUT_MODEL[named]
        if own == "fable" and out[own] - now < model_out.WAIT_UNDER:
            raise Stop(f"the prompt is route F and {until(own)}, under a day away: route F waits for the reset (decision 318).")
        runs_on = "B" if own == "fable" else "F"  # Fable's items on Opus 5.5 at xhigh; Opus's on Fable 5.2 at medium
        run_model, run_effort, note = routes.ROUTES[runs_on].model, routes.ROUTES[runs_on].effort, f" while {until(own)}"
        if OUT_MODEL[runs_on] in out:
            raise Stop(
                f"both models' usage is out: Opus 5.5's until {out['opus'].isoformat(timespec='minutes')}, Fable 5.2's until"
                f" {out['fable'].isoformat(timespec='minutes')}; the build waits for a reset (decision 318)."
            )
    if route is not None and runs_on != route:
        if runs_on != named:  # the prompt runs on the other model while its own model's usage is out
            raise Stop(
                f"the prompt is route {named}, which runs on {run_model} at {run_effort}{note}; this task is route {route}'s, and the route"
                f" {runs_on} task starts it (decision 318)."
            )
        starts = f"the route {runs_on} task starts it" if runs_on in OUT_MODEL else f"no task runs route {runs_on}, so Dwayne starts it by hand"
        raise Stop(f"the prompt is route {named} ({run_model} at {run_effort}), not this task's route {route}: {starts} (decision 318).")
    if (model or effort) and (model, effort) != (run_model, run_effort):
        typed = (
            f"; a raised level is typed, so Dwayne starts this prompt by hand with /effort {run_effort}"
            if model == run_model and run_effort != routes.ROUTES[runs_on].effort
            else ""
        )
        raise Stop(
            f"this session runs {model} at {effort}, where the prompt (route {named}) asks {run_model} at {run_effort}{note}: the task's model or"
            f" the settings' level is not the prompt's, so it ends here{typed}."
        )
    return f"route {named}: run on {run_model} at {run_effort}{note}"


def planner_check_module():
    sys.path.insert(0, str(TOOLS))
    import planner_check  # noqa: PLC0415 - standard library only, like this file

    return planner_check


def answers_are_read(repo: Path, git: Runner, gh: Runner) -> None:
    """The thirteenth stop (item M-R6, decision 311): an unread K line in the planner's answers stops at once; an unread A
    line stops once three sessions have handed off since the hand-off it was made on."""
    checker = planner_check_module()
    try:
        lines = checker.entries(repo)
    except checker.CheckError as exc:
        raise Stop(f"{exc}, so the planner's answers cannot be read.") from None
    unread = [e for e in lines if not e.read]
    for entry in unread:
        if entry.kind == "K":
            raise Stop(
                f"{checker.ANSWERS.as_posix()} holds K{entry.number}, not marked read: {short(entry.text)} A point decision 295 keeps for Dwayne"
                " stops the build until he has read it (decision 311)."
            )
    for entry in unread:
        subjects = git(["log", "--first-parent", "--format=%s", f"{entry.sha}..HEAD"]).splitlines()
        past = sum(1 for subject in subjects if HANDOFF_SUBJECT.search(subject))
        if past >= checker.MAX_PAST:
            raise Stop(
                f"{past} sessions have handed off since answer A{entry.number} ({entry.at}, on {entry.sha}), which Dwayne has not marked read in"
                f" {checker.ANSWERS.as_posix()}: the build waits until he has (decision 311)."
            )


CHECKS: tuple[Callable[[Path, Runner, Runner], None], ...] = (
    tree_is_clean,
    branch_is_the_chunks,
    head_is_level_with_origin,
    head_is_a_hand_off,
    prompt_is_for_this_commit,
    heads_run_is_green,
    no_gate_run_is_going,
    fewer_than_three_blocked,
    hand_off_note_does_not_say_stop,
    planner_has_checked_all_but_the_last,
    no_other_session_is_at_work,
    git_hooks_are_set,
)


def check(
    repo: Path,
    gh: Runner | None = None,
    route: str | None = None,
    model: str | None = None,
    effort: str | None = None,
    now: datetime | None = None,
) -> tuple[bool, str]:
    """(True, the GO line) or (False, the STOP line): the first of decision 266's stops that holds, or a part that
    cannot be read; the twelfth with the route and the session's readings (item M-R2)."""

    def git(args: list[str]) -> str:
        return run_command(["git", "--no-optional-locks", *args], repo)  # `git status` never refreshes .git/index

    def real_gh(args: list[str]) -> str:
        return run_command(["gh", *args], repo)

    try:
        if not repo.is_dir():
            raise Stop(f"there is no folder {repo}.")
        for stop in CHECKS:
            stop(repo, git, gh or real_gh)
        on = the_route_holds(repo, route, model, effort, now)
        answers_are_read(repo, git, gh or real_gh)
        found = header(repo)
        return True, f"GO: session {found['session']}'s prompt ({PROMPT.as_posix()}) on `{found['chunk']}` at HEAD {git(['rev-parse', 'HEAD'])[:7]}{'; ' + on if on else ''}."
    except Stop as exc:
        return False, f"STOP: {exc}"
    except Exception as exc:  # noqa: BLE001 - the check fails closed on its own fault
        return False, f"STOP: the start check failed on its own fault ({type(exc).__name__}: {short(str(exc))})."


def main(argv: list[str] | None = None, repo: Path | None = None, gh: Runner | None = None) -> int:
    try:
        sys.stdout.reconfigure(errors="replace")  # a cp1252 pipe never raises on a non-ASCII subject
    except Exception:  # noqa: BLE001, S110 - a stream without reconfigure prints as it is
        pass
    args = sys.argv[1:] if argv is None else argv
    opts = parse(args)
    if opts is None:
        print(f"STOP: {ARGS_LINE} (got {' '.join(args)}).")
        return 1
    go, line = check(repo or REPO, gh, opts["route"], opts["model"], opts["effort"])
    if not go and opts["task"]:
        release_own_mark(repo or REPO)
    print(line)
    return 0 if go else 1


def parse(args: list[str]) -> dict | None:
    """The options, or None for anything else: ``--task``, ``--route`` with B, C or F, and ``--model`` with ``--effort``,
    each once (the task never retries with different arguments)."""
    opts: dict = {"task": False, "route": None, "model": None, "effort": None}
    rest = list(args)
    while rest:
        flag = rest.pop(0)
        if flag == "--task" and not opts["task"]:
            opts["task"] = True
        elif flag in ("--route", "--model", "--effort") and opts[flag[2:]] is None and rest and not rest[0].startswith("--"):
            opts[flag[2:]] = rest.pop(0)
        else:
            return None
    if opts["route"] is not None and opts["route"] not in routes.ROUTES:
        return None
    if opts["task"] and opts["route"] is not None and opts["model"] is None:  # a route's task passes the session's readings (M-R2's review)
        return None
    return opts if (opts["model"] is None) == (opts["effort"] is None) else None


def release_own_mark(repo: Path) -> None:
    """The task's run ends on a STOP, so it is not at work: its own mark (item M-L) goes, or it would hold the next
    tick, another session, at the eleventh stop (M-L's review, blocker 1). A fault here never turns the STOP into a GO
    and never hides the sentence."""
    try:
        session_mark_module().release(repo)
    except Exception:  # noqa: BLE001, S110 - the STOP stands whatever happens to the mark
        pass


if __name__ == "__main__":
    sys.exit(main())
