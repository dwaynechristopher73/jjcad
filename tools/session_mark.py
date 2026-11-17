"""A build session's mark that it is at work in the folder (chunk 6b item M-L, decision 269).

    python tools/session_mark.py --hook     the SessionStart hook form: reads the hook's JSON on stdin and writes this
                                            session's mark; never blocks (exit 0 on any error)
    python tools/session_mark.py release    removes the mark of the session that runs it (CLAUDE_CODE_SESSION_ID)
    python tools/session_mark.py list       prints each mark in the folder, one line each

Every Claude Code session that starts in the folder, by the scheduled task ``jjcad-build`` or by Dwayne's paste, leaves
``.gate/sessions/<session id>.json`` (git-ignored) through the SessionStart hook in ``.claude/settings.json``, so the
session need not remember to. ``tools/session_start.py``'s eleventh stop reads the marks: another session's mark stops a
start while it counts; the asking run knows its own by ``CLAUDE_CODE_SESSION_ID``, which Claude Code sets in its
PowerShell and hook subprocesses to the hook input's ``session_id``. A mark stops counting once a hand-off commit made
after it is HEAD, or once it is ``MARK_HOURS`` old; Dwayne clears one sooner by deleting its file. The whole night's run
(``tools/nightly.py`` with no ``--only``) releases its own mark at its end, since it never hands off; a run of named
steps is a build session's (decision 333) and leaves the mark alone. The hook prunes marks older than
``PRUNE_DAYS``.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MARKS = Path(".gate") / "sessions"
MARK_HOURS = 12
PRUNE_DAYS = 7
ENV_ID = "CLAUDE_CODE_SESSION_ID"
_SAFE = re.compile(r"[^A-Za-z0-9_-]")


class MarkError(Exception):
    """A mark that cannot be read."""


def own_id(env: dict[str, str] | None = None) -> str | None:
    """The id of the session this process runs under, or None outside a Claude Code session."""
    value = (env if env is not None else os.environ).get(ENV_ID, "").strip()
    return value or None


def mark_path(repo: Path, session: str) -> Path:
    return repo / MARKS / f"{_SAFE.sub('_', session)}.json"


def stamp(epoch: float) -> str:
    return datetime.fromtimestamp(epoch).isoformat(timespec="minutes").replace("T", " ")


def write_mark(repo: Path, payload: dict, env: dict[str, str] | None = None, now: float | None = None) -> Path:
    """Write the starting session's mark from the SessionStart hook's input; a compaction keeps the start it had."""
    now = time.time() if now is None else now
    session = str(payload.get("session_id") or own_id(env) or "").strip() or f"unknown-{int(now)}"
    source = str(payload.get("source") or "startup")
    path = mark_path(repo, session)
    if source == "compact" and path.is_file():
        try:
            read_mark(path)
            return path  # the session goes on: its mark keeps the time it started
        except MarkError:
            pass  # a broken mark of its own is rewritten
    path.parent.mkdir(parents=True, exist_ok=True)
    mark: dict[str, object] = {"session": session, "epoch": now, "start": datetime.fromtimestamp(now).isoformat(timespec="seconds"), "source": source}
    claude_pid = (env if env is not None else os.environ).get("CLAUDE_PID", "")
    if claude_pid.isdigit():
        mark["claude_pid"] = int(claude_pid)  # for Dwayne's reading only: the check never trusts a pid
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(mark) + "\n", encoding="utf-8")
    os.replace(temp, path)
    prune(repo, now)
    return path


def read_mark(path: Path) -> dict:
    try:
        mark = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(mark, dict) or not isinstance(mark.get("session"), str) or not mark["session"]:
            raise TypeError("no session id")
        epoch = mark.get("epoch")
        if not isinstance(epoch, (int, float)) or isinstance(epoch, bool):
            raise TypeError("no start time")
    except (OSError, ValueError, TypeError) as exc:
        raise MarkError(f"{path.name}: {exc}") from None
    return mark


def marks(repo: Path) -> list[Path]:
    folder = repo / MARKS
    return sorted(folder.glob("*.json")) if folder.is_dir() else []


def prune(repo: Path, now: float) -> None:
    for path in marks(repo):
        try:
            if read_mark(path)["epoch"] < now - PRUNE_DAYS * 86400:
                path.unlink()
        except (MarkError, OSError):
            continue  # an unreadable mark stays for the start check to name


def release(repo: Path, env: dict[str, str] | None = None) -> bool:
    """Remove the running session's own mark; False when there is none (or no session id)."""
    session = own_id(env)
    if not session:
        return False
    path = mark_path(repo, session)
    try:
        path.unlink()
    except FileNotFoundError:
        return False
    return True


def hook(repo: Path, stdin_text: str, env: dict[str, str] | None = None) -> str:
    """The hook's stdout: nothing when the mark is written, else one SessionStart context line saying it was not."""
    try:
        payload = json.loads(stdin_text) if stdin_text.strip() else {}
        if not isinstance(payload, dict):
            payload = {}
        write_mark(repo, payload, env)
        return ""
    except Exception as exc:  # noqa: BLE001 - the hook never blocks a session on its own fault
        text = f"This session's mark (tools/session_mark.py, item M-L) could not be written ({type(exc).__name__}: {exc}); the start check cannot see this session at work."
        return json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}})


def main(argv: list[str] | None = None, repo: Path | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    try:
        repo = repo or Path(os.environ.get("CLAUDE_PROJECT_DIR") or REPO)
        if args == ["--hook"]:
            out = hook(repo, "" if sys.stdin is None or sys.stdin.isatty() else sys.stdin.read())
            if out:
                print(out)
            return 0
    except Exception:  # noqa: BLE001 - the hook form exits 0 on any error
        return 0
    if args == ["release"]:
        print("this session's mark released" if release(repo) else "no mark of this session to release")
        return 0
    if args == ["list"]:
        for path in marks(repo):
            try:
                mark = read_mark(path)
                print(f"{path.name}: session {mark['session']}, started {stamp(mark['epoch'])} ({mark.get('source', '?')})")
            except MarkError as exc:
                print(f"{path.name}: cannot be read ({exc})")
        return 0
    print("usage: tools/session_mark.py --hook | release | list")
    return 2


if __name__ == "__main__":
    sys.exit(main())
