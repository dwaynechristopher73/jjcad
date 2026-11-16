"""A model's usage out: the mark a session leaves when it finds its model's weekly allowance used up (Phase 2.5 item
M-R2, decision 318).

    python tools/model_out.py mark <model> --reset <time>   writes .gate/fable-out or .gate/opus-out
    python tools/model_out.py list                          each mark, its reset and whether it still stands
    python tools/model_out.py clear <model>                 takes a mark away (Dwayne's, or a session's on a mistake)

``<model>`` is ``claude-fable-5-2`` or ``fable``, ``claude-opus-5-5`` or ``opus``; ``<time>`` is the reset as
``mcp__ccd_session_mgmt__get_usage`` gives it (``resetsAt``, an ISO 8601 time with its zone, as
``2026-11-20T06:00:00.236Z``). A mark stands until its reset time passes; then it is read as gone, and nothing deletes
it. While ``fable-out`` stands, a route F prompt runs on Opus 5.5 at xhigh if the reset is a day or more away and
otherwise waits; while ``opus-out`` stands, a route B prompt runs on Fable 5.2 at medium (decision 318).
``tools/session_start.py`` reads the marks (its twelfth stop). The marks are git-ignored, in ``.gate/``; standard
library only.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
GATE = Path(".gate")
NAMES = {"claude-fable-5-2": "fable", "fable": "fable", "claude-opus-5-5": "opus", "opus": "opus"}
MODELS = {"fable": "claude-fable-5-2", "opus": "claude-opus-5-5"}
WAIT_UNDER = timedelta(days=1)  # decision 318: Fable's items wait for a reset under a day away
LONGEST = timedelta(days=8)  # a weekly window resets within a week; a later reset is a misreading (M-R2's review)


class MarkError(ValueError):
    """A mark that cannot be written or read; the message is the plain sentence printed."""


def name_of(model: str) -> str:
    try:
        return NAMES[model.strip().lower()]
    except KeyError:
        raise MarkError(f"{model!r} is not a model a mark is kept for: claude-fable-5-2 (fable) or claude-opus-5-5 (opus)") from None


def path_of(repo: Path, name: str) -> Path:
    return repo / GATE / f"{name}-out"


def parse_time(text: str) -> datetime:
    """An ISO 8601 time with its zone; one with no zone is refused, since a reset read in the wrong zone is hours off."""
    try:
        when = datetime.fromisoformat(text.strip().replace("Z", "+00:00"))
    except ValueError:
        raise MarkError(f"{text!r} is not a time (ISO 8601, as get_usage's resetsAt gives it)") from None
    if when.tzinfo is None:
        raise MarkError(f"{text!r} names no time zone: give the reset as get_usage gives it, with its Z or offset")
    return when.astimezone(timezone.utc)


def mark(repo: Path, model: str, reset: str, now: datetime | None = None) -> Path:
    name, when = name_of(model), parse_time(reset)
    now = now or datetime.now(timezone.utc)
    if when <= now:
        raise MarkError(f"the reset {when.isoformat()} has passed: a mark stands only until its model's reset")
    if when - now > LONGEST:
        raise MarkError(f"the reset {when.isoformat()} is more than 8 days away: a weekly window resets within a week, so it is misread")
    path = path_of(repo, name)
    path.parent.mkdir(parents=True, exist_ok=True)
    body = {"model": MODELS[name], "reset": when.isoformat(), "marked": now.isoformat(), "session": os.environ.get("CLAUDE_CODE_SESSION_ID")}
    path.write_text(json.dumps(body) + "\n", encoding="utf-8")
    return path


def read(repo: Path, name: str) -> datetime | None:
    """The reset time of a mark, or None with no mark; an unreadable mark raises (the start check fails closed on it)."""
    path = path_of(repo, name)
    if not path.is_file():
        return None
    try:
        return parse_time(json.loads(path.read_text(encoding="utf-8-sig"))["reset"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise MarkError(f"{(GATE / path.name).as_posix()} cannot be read ({exc})") from None


def standing(repo: Path, now: datetime | None = None) -> dict[str, datetime]:
    """The marks that still stand: their model's short name and its reset time."""
    now = now or datetime.now(timezone.utc)
    out = {}
    for name in MODELS:
        when = read(repo, name)
        if when is not None and when > now:
            out[name] = when
    return out


def clear(repo: Path, model: str) -> bool:
    path = path_of(repo, name_of(model))
    if path.is_file():
        path.unlink()
        return True
    return False


def main(argv: list[str] | None = None, repo: Path = REPO) -> int:
    args = sys.argv[1:] if argv is None else argv
    try:
        if len(args) == 4 and args[0] == "mark" and args[2] == "--reset":
            path = mark(repo, args[1], args[3])
            print(f"marked: {(GATE / path.name).as_posix()}, {MODELS[name_of(args[1])]}'s usage out until {read(repo, name_of(args[1])).isoformat()}")
            return 0
        if args == ["list"]:
            now = datetime.now(timezone.utc)
            for name in MODELS:
                when = read(repo, name)
                print(
                    f"{name}-out: "
                    + ("none" if when is None else f"{MODELS[name]} out until {when.isoformat()} ({'stands' if when > now else 'passed, read as gone'})")
                )
            return 0
        if len(args) == 2 and args[0] == "clear":
            print(f"cleared {name_of(args[1])}-out" if clear(repo, args[1]) else f"no {name_of(args[1])}-out to clear")
            return 0
    except MarkError as exc:
        print(f"model_out: {exc}")
        return 1
    print(__doc__.split("\n\n")[1])
    return 2


if __name__ == "__main__":
    sys.exit(main())
