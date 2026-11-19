"""The session brief (chunk 6 item M-E): the state a session otherwise reads from STATUS.md, as plain statements.

    python tools/session_brief.py            prints the brief
    python tools/session_brief.py --hook     the SessionStart hook form: the brief as the hook's JSON on stdout
                                             (``hookSpecificOutput.additionalContext``), the hook's payload read
                                             and ignored on stdin

The brief states: the branch and HEAD's subject; ahead or behind origin; ``tools/stream.py where``'s line; the latest
gate record for HEAD's tree (level, result, count); the items by status from ``docs/progress/items.json``; the open
rows of ``docs/decisions/queue.md``; whether ``.gate/run.lock`` is held and by whom; the nights of
``.gate/nightly/nights.jsonl`` not yet folded into ``docs/progress/log.md``; and the first lines of
``docs/progress/handoff.md``. It never blocks: every part that cannot be read is one line saying so, and the exit code
is 0 on any error. ``.claude/settings.json`` runs it in exec form with ``.venv``'s python at every session start.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from collections.abc import Callable, Mapping
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
TOOLS = Path(__file__).resolve().parent
ITEMS = Path("docs") / "progress" / "items.json"
LOG = Path("docs") / "progress" / "log.md"
QUEUE = Path("docs") / "decisions" / "queue.md"
HANDOFF = Path("docs") / "progress" / "handoff.md"
RECORDS = Path(".gate") / "records"
RUN_LOCK = Path(".gate") / "run.lock"
NIGHTS = Path(".gate") / "nightly" / "nights.jsonl"
HANDOFF_LINES = 12
QUESTION_CHARS = 160
_QUEUE_ROW = re.compile(r"^\| (?P<id>Q\d+) \|")
_NIGHT_LINE = re.compile(r"^- [\d-]+ [\d:]+ nightly [\d-]+ \(night (?P<night>[\w-]+)\):")


def git(repo: Path, *args: str) -> str:
    if not repo.is_dir():
        raise RuntimeError(f"no folder {repo}")
    proc = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode:
        raise RuntimeError(f"git {' '.join(args)} failed: {(proc.stderr or proc.stdout).strip()}")
    return proc.stdout.strip()


# ---------------------------------------------------------------------------- the parts
def head(repo: Path) -> list[str]:
    branch = git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    sha, subject = git(repo, "log", "-1", "--format=%h%x00%s").split("\0", 1)
    return [f"Branch {branch} at {sha}: {subject}"]


def upstream(repo: Path) -> list[str]:
    try:
        name = git(repo, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{upstream}")
    except RuntimeError as exc:
        if "no upstream" not in str(exc).lower():  # any other fault reaches the part's guard
            raise
        return ["HEAD has no upstream branch: nothing is pushed yet, or the branch is not tracking origin."]
    ahead, behind = (int(n) for n in git(repo, "rev-list", "--left-right", "--count", f"HEAD...{name}").split())
    if not ahead and not behind:
        return [f"HEAD is level with {name}."]
    return [f"HEAD is {ahead} commit(s) ahead of and {behind} behind {name}."]


def where(repo: Path) -> list[str]:
    sys.path.insert(0, str(TOOLS))
    import stream  # noqa: PLC0415

    ok, line = stream.where(repo)
    return [f"WHERE YOU RUN (tools/stream.py where): {line}" + ("" if ok else " (exit 1)")]


def data_folder(repo: Path, environ: Mapping[str, str] | None = None) -> list[str]:
    """Decision 361: the JJ CAD data folder this session's processes get. Claude Code starts the hook as it starts the
    session's shells, with ``.claude/settings.json``'s ``env``, so the hook's ``JJCAD_DATA_DIR`` is theirs."""
    value = (os.environ if environ is None else environ).get("JJCAD_DATA_DIR")
    if not value:
        return [
            "JJ CAD's data folder for this session's processes: not set, so `python -m jjcad` started here writes to "
            "Dwayne's own %LOCALAPPDATA%\\JJCAD (decision 361: `.claude/settings.json`'s env names the build's `.gate/appdata`)."
        ]
    folder = Path(value)
    if not folder.is_absolute() or folder.parts[-2:] != (".gate", "appdata"):
        return [f"JJ CAD's data folder for this session's processes: {value}, which is not a checkout's `.gate/appdata` (decision 361)."]
    return [f"JJ CAD's data folder for this session's processes: {value}, the build's (decision 361)."]


def gate_record(repo: Path) -> list[str]:
    tree = git(repo, "rev-parse", "HEAD^{tree}")
    path = repo / RECORDS / f"{tree}.json"
    if not path.is_file():
        return [f"No gate record for HEAD's tree {tree[:12]}: the tree has not passed a gate level since its last change."]
    levels = json.loads(path.read_text(encoding="utf-8")).get("levels") or {}
    if not levels:
        return [f"The gate record for HEAD's tree {tree[:12]} holds no level."]
    latest = max(levels.values(), key=lambda e: e.get("date", ""))
    return [
        f"The latest gate record for HEAD's tree {tree[:12]}: {latest.get('level', '?')} passed, {latest.get('count', '?')} tests in {latest.get('seconds', '?')} s on {latest.get('date', '?')} (levels recorded: {', '.join(sorted(levels))})."
    ]


def item_list(repo: Path) -> list[str]:
    data = json.loads((repo / ITEMS).read_text(encoding="utf-8"))
    by_status: dict[str, list[str]] = {}
    for item in data.get("items", []):
        session = item.get("sessions") or []
        name = item["id"] + (f" (session {session[-1]})" if session and item.get("status") == "in-progress" else "")
        by_status.setdefault(item.get("status", "?"), []).append(name)
    parts = []
    for status in ("passed", "in-progress", "blocked", "todo"):
        ids = by_status.pop(status, [])
        if status == "passed":
            parts.append(f"{len(ids)} passed")
        else:
            parts.append(f"{status}: {', '.join(ids) if ids else 'none'}")
    for status, ids in by_status.items():
        parts.append(f"{status}: {', '.join(ids)}")
    return [f"Items ({ITEMS.as_posix()}): " + "; ".join(parts) + "."]


def open_queue(repo: Path) -> list[str]:
    path = repo / QUEUE
    if not path.is_file():
        return [f"No decision queue file ({QUEUE.as_posix()})."]
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if _QUEUE_ROW.match(line):
            parts = [p.strip() for p in line.strip().strip("|").split(" | ")] + [""] * 7
            qid, _asked, item, question, _options, answered = parts[:6]
            if not answered:
                short = question if len(question) <= QUESTION_CHARS else question[: QUESTION_CHARS - 3].rstrip() + "..."
                rows.append(f"  {qid} (item {item}): {short}")
    if not rows:
        return ["Open queue rows for Dwayne: none."]
    return [f"Open queue rows for Dwayne: {len(rows)}", *rows]


def run_lock(repo: Path) -> list[str]:
    path = repo / RUN_LOCK
    if not path.is_file():
        return [f"No gate run holds {RUN_LOCK.as_posix()}."]
    lock = json.loads(path.read_text(encoding="utf-8"))
    sys.path.insert(0, str(TOOLS))
    from desktop_lock import pid_alive  # noqa: PLC0415

    pid, level, start = lock.get("pid"), lock.get("level", "?"), lock.get("start", "?")
    if isinstance(pid, int) and pid_alive(pid):
        return [f"A gate run holds {RUN_LOCK.as_posix()}: level {level}, pid {pid}, started {start}; the edit guard blocks edits until it ends."]
    return [f"{RUN_LOCK.as_posix()} is left over from pid {pid} (level {level}, started {start}), which is not running: a stale lock."]


def unfolded_nights(repo: Path) -> list[str]:
    path = repo / NIGHTS
    if not path.is_file():
        return ["Nightly runs not yet folded into the progress log: none (no nights recorded)."]
    log = repo / LOG
    logged = {m.group("night") for m in map(_NIGHT_LINE.match, log.read_text(encoding="utf-8").splitlines()) if m} if log.is_file() else set()
    pending = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            night = json.loads(line)
        except ValueError:
            continue
        if night.get("night") and night.get("line") and night["night"] not in logged:  # the nights items.py folds
            pending.append(f"{night['night']} ({night.get('day', '?')}, {len(night.get('defects', []))} defect(s))")
    if not pending:
        return ["Nightly runs not yet folded into the progress log: none."]
    return [f"Nightly runs not yet folded into the progress log (tools/items.py folds them at its next event): {', '.join(pending)}."]


def handoff(repo: Path) -> list[str]:
    path = repo / HANDOFF
    if not path.is_file():
        return [f"No hand-off note ({HANDOFF.as_posix()})."]
    lines = [line.rstrip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    kept = lines[:HANDOFF_LINES]
    more = f" ({len(lines) - len(kept)} more line(s) in the file)" if len(lines) > len(kept) else ""
    return [f"The first lines of {HANDOFF.as_posix()}{more}:", *(f"  {line}" for line in kept)]


PARTS: tuple[tuple[str, Callable[[Path], list[str]]], ...] = (
    ("the branch and HEAD", head),
    ("the upstream", upstream),
    ("tools/stream.py where", where),
    ("the data folder", data_folder),
    ("the gate record", gate_record),
    ("the items", item_list),
    ("the decision queue", open_queue),
    ("the run lock", run_lock),
    ("the nights", unfolded_nights),
    ("the hand-off note", handoff),
)


def brief(repo: Path, now: datetime | None = None) -> str:
    """The brief as text: a heading, then each part's statements; a part that fails is one line saying what could not
    be read."""
    stamp = (now or datetime.now()).isoformat(timespec="seconds")
    lines = [f"JJ CAD session brief ({stamp}, tools/session_brief.py): the state a session otherwise reads from STATUS.md."]
    for name, part in PARTS:
        try:
            lines.extend(part(repo))
        except Exception as exc:  # noqa: BLE001 - the brief never blocks a session on its own fault
            lines.append(f"Could not read {name}: {exc!s}".rstrip())
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------- the Read first list (item M-R4)
STATUS = Path("STATUS.md")
ROADMAP = Path("ROADMAP.md")
KB_INDEX = Path("docs") / "kb" / "INDEX.md"
TRICKY = Path("docs") / "kb" / "07-tricky-code-solutions.md"
READ_FIRST_OUT = Path(".gate") / "read-first.md"
READ_FIRST_END = "END OF THE READ FIRST LIST"  # the list's last line: a Read that stops short of it was cut
_HANDOFF_HEADING = re.compile(r"^## .* hand-off \(\d{4}-\d{2}-\d{2}\)\s*$")


def _sections(text: str, level: str) -> list[tuple[str, str]]:
    """The text's sections at a heading level ("## ", "### "): each heading line with the section's text, the heading first."""
    out: list[tuple[str, str]] = []
    for line in text.splitlines():
        if line.startswith(level):
            out.append((line, line + "\n"))
        elif out and not (line.startswith("#") and len(line) - len(line.lstrip("#")) < len(level.strip())):
            out[-1] = (out[-1][0], out[-1][1] + line + "\n")
        elif out and line.startswith("#"):
            out.append(("", ""))  # a higher heading ends the section
    return [(heading, body.rstrip() + "\n") for heading, body in out if heading]


def _phase_of(chunk: str) -> str:
    """ROADMAP's phase heading for a chunk ("phase-2-5" -> "Phase 2.5", "phase-3-chunk-1" -> "Phase 3")."""
    m = re.match(r"phase-(\d+)(?:-(\d+)(?!\d)(?!-chunk))?", chunk)
    if not m:
        return ""
    return f"Phase {m.group(1)}" + (f".{m.group(2)}" if m.group(2) and not chunk.startswith(f"phase-{m.group(1)}-chunk") else "")


def read_first(repo: Path, item_ids: list[str] | None = None) -> str:
    """CLAUDE.md's Read first list as a session reads it at setup, its content unchanged and only as much of it as the
    session needs (item M-R4, decisions 325 and 340): STATUS.md's Next step and last hand-off section; the hand-off
    note past the lines the brief already carries; the SPEC section of each item; the decision queue's open rows;
    ROADMAP.md's current phase, its tests and pass criteria (decision 151); the KB's index and the tricky-code index,
    both whole (a known trap is never missed). The items default to the one in progress and the next to do."""
    return "\n".join(read_first_parts(repo, item_ids))


def read_first_parts(repo: Path, item_ids: list[str] | None = None) -> list[str]:
    """``read_first``'s parts, its heading line first, then one part for each file or section it reads."""
    data = json.loads((repo / ITEMS).read_text(encoding="utf-8"))
    by_id = {item["id"]: item for item in data.get("items", [])}
    if not item_ids:
        doing = [i["id"] for i in data.get("items", []) if i.get("status") == "in-progress"]
        todo = [i["id"] for i in data.get("items", []) if i.get("status") == "todo"]
        item_ids = doing + todo[:1]
    parts = [f"# The Read first list (tools/session_brief.py --read-first {' '.join(item_ids)}; CLAUDE.md, decision 140; item M-R4)\n"]
    status = (repo / STATUS).read_text(encoding="utf-8")
    sections = _sections(status, "## ")
    nexts = [body for heading, body in sections if heading.strip() == "## Next step"]
    handoffs = [body for heading, body in sections if _HANDOFF_HEADING.match(heading)]  # a session's own, never a "moved at ... hand-off" note
    parts.append("## STATUS.md, Next step\n\n" + (nexts[-1] if nexts else "(no Next step section)\n"))
    parts.append("## STATUS.md, the last hand-off section\n\n" + (handoffs[-1] if handoffs else "(no hand-off section)\n"))
    note = [line.rstrip() for line in (repo / HANDOFF).read_text(encoding="utf-8").splitlines() if line.strip()] if (repo / HANDOFF).is_file() else []
    rest = note[HANDOFF_LINES:]
    parts.append(f"## {HANDOFF.as_posix()}, past its first {HANDOFF_LINES} lines (the session brief carries those)\n\n" + "\n".join(rest) + "\n")
    for item_id in item_ids:
        item = by_id.get(item_id)
        if item is None:
            parts.append(f"## The SPEC of {item_id}\n\n(no such item in {ITEMS.as_posix()})\n")
            continue
        spec = repo / str(item.get("spec", "")).split("#")[0]
        found = [body for heading, body in _sections(spec.read_text(encoding="utf-8"), "### ") if heading.startswith(f"### {item_id}.")] if spec.is_file() else []
        parts.append(f"## {spec.relative_to(repo).as_posix() if spec.is_file() else spec}, item {item_id}\n\n" + (found[0] if found else "(no section)\n"))
    queue = (repo / QUEUE).read_text(encoding="utf-8").splitlines() if (repo / QUEUE).is_file() else []
    open_rows = []
    for line in queue:
        if _QUEUE_ROW.match(line):
            cells = [p.strip() for p in line.strip().strip("|").split(" | ")] + [""] * 7
            if not cells[5]:
                open_rows.append(line)
    parts.append(f"## {QUEUE.as_posix()}, its open rows\n\n" + ("\n".join(open_rows) if open_rows else "None: every row is answered.") + "\n")
    phase = _phase_of(str((by_id.get(item_ids[0]) or {}).get("chunk", ""))) if item_ids else ""
    roadmap = (repo / ROADMAP).read_text(encoding="utf-8")
    body = next((b for heading, b in _sections(roadmap, "### ") if phase and heading.startswith(f"### {phase}:")), "")
    kept, keep = [], False
    for line in body.splitlines():
        if line.startswith("**"):
            keep = line.startswith(("**Tests", "**Pass criteria"))  # "**Tests**" on its own line, or "**Tests:** ..." inline
        if keep:
            kept.append(line)
    parts.append(f"## ROADMAP.md, {phase or 'the current phase'}: its tests and pass criteria (decision 151)\n\n" + ("\n".join(kept) or "(not found)") + "\n")
    # the two KB files are named, not copied: each is read whole with a Read of its own, so neither this list nor they
    # pass the Read tool's cap of 25,000 tokens (M-R4's round 2: the list with them was 56,516 characters, near the cap)
    parts.append(
        "## The KB, read beside this list\n\n"
        f"Read `{KB_INDEX.as_posix()}` and `{TRICKY.as_posix()}` (the tricky-code index: read before writing code), each whole, one Read each.\n"
    )
    parts.append(READ_FIRST_END + "\n")
    return parts


def hook_output(text: str) -> str:
    return json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}})


def main(argv: list[str] | None = None, repo: Path | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if "--read-first" in args:
        repo = repo or Path(os.environ.get("CLAUDE_PROJECT_DIR") or REPO)
        out = repo / READ_FIRST_OUT
        out.unlink(missing_ok=True)  # an earlier run's list goes first: a failure here leaves none to be read as today's
        parts = read_first_parts(repo, [a for a in args if not a.startswith("--")])
        text = "\n".join(parts)
        out.parent.mkdir(exist_ok=True)
        out.write_text(text, encoding="utf-8")
        # the list is kept, not printed: a command's output reaches a session cut at 30,000 characters, which would
        # cut the tricky-code index, printed last (M-R4's review, blocker 1); the session reads the file whole
        sizes = [f"  {len(part):>6} {part.splitlines()[0].removeprefix('## ')}" for part in parts[1:-2]]
        print(
            f"The Read first list, {len(text)} characters, is in {READ_FIRST_OUT.as_posix()}: read it whole, to its last line "
            f'"{READ_FIRST_END}"; then read {KB_INDEX.as_posix()} and {TRICKY.as_posix()}, each whole, one Read each. The list\'s parts:',
            *sizes,
            sep="\n",
        )
        return 0
    as_hook = "--hook" in args
    try:
        sys.stdout.reconfigure(errors="replace")  # a cp1252 pipe never raises on a non-ASCII subject or note
    except Exception:  # noqa: BLE001, S110 - a stream without reconfigure prints as it is
        pass
    try:
        repo = repo or Path(os.environ.get("CLAUDE_PROJECT_DIR") or REPO)
        if as_hook and not sys.stdin.isatty():
            sys.stdin.read()  # the hook's payload, not needed
        text = brief(repo)
    except Exception as exc:  # noqa: BLE001 - never blocks, exit 0 on any error
        text = f"The session brief could not run: {exc!s}\n"
    print(hook_output(text) if as_hook else text, end="" if not as_hook else "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
