"""PreToolUse hook (``Edit|Write|MultiEdit|NotebookEdit``): a side stream edits only its owned paths (chunk 6 item
B11, ``docs/streams.md``; exec form beside the edit guard in ``.claude/settings.json``).

In a worktree the main checkout's ``docs/streams.md`` registers, an edit is blocked (exit 2, one sentence on stderr)
when its file is in that worktree outside the stream's owned paths and its run folders (``RUN_FOLDERS``; never
``.claude/`` or ``.venv/``, which hold what runs the hooks), or when it is inside any
other worktree of this repository, the main checkout included. A file outside the repository's worktrees (Claude's
scratchpad) is let through. In the main checkout, or in a worktree the registry does not hold (which the WHERE YOU RUN
guard stops: ``tools/stream.py where``), nothing is blocked. Like the edit guard, the hook never blocks ordinary work on
its own fault: an error lets the edit through with a note.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import stream  # noqa: E402

# the run folders a stream's own runs write (git-ignored); never .claude/ or .venv/, whose files would let a session
# switch its own hooks off (B11's review, finding 4)
RUN_FOLDERS = (".gate/", ".pytest_tmp/", ".tmp/", "test-output/", "handson_out/", "golden_pending/")


def worktrees(start: Path) -> list[Path]:
    out = stream.checked(["worktree", "list", "--porcelain"], start)
    return [Path(line.split(" ", 1)[1]).resolve() for line in out.splitlines() if line.startswith("worktree ")]


def inside(path: Path, folder: Path) -> bool:
    try:
        path.relative_to(folder)
        return True
    except ValueError:
        return False


def decide(payload: dict, start: Path) -> str | None:
    """The sentence that blocks this edit, or None to let it through."""
    tool_input = payload.get("tool_input") or {}
    target = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not target:
        return None
    top, _main, side = stream.where_stream(start)
    if side is None:
        return None
    path = Path(target)
    if not path.is_absolute():
        path = Path(payload.get("cwd") or top) / path
    path = path.resolve()
    if inside(path, top):
        rel = path.relative_to(top).as_posix()
        if stream.owns(side, rel) or rel.startswith(RUN_FOLDERS):
            return None
        return f"stream {side.name} edits only its owned paths ({', '.join(side.owned)}, docs/streams.md): {rel} is outside them, so the main builder makes that change in the main checkout."
    other = next((w for w in worktrees(top) if w != top and inside(path, w)), None)
    if other is not None:
        return f"stream {side.name}'s session edits only its own worktree ({top}): {path} is in {other}, another worktree of this repository."
    return None


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        start = Path(os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd())
        message = decide(payload, start)
    except Exception as exc:  # the guard never blocks ordinary work on its own fault
        print(f"stream_guard: could not check the stream's owned paths ({exc}); the edit goes ahead.", file=sys.stderr)
        return 0
    if message:
        print(message, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
