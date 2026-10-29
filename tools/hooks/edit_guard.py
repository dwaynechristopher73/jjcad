"""PreToolUse hook (``Edit|Write|MultiEdit|NotebookEdit``): no edit to this worktree's files while a gate run reads
them (chunk 6 item B5; the rule "no tracked-file edits during a local full run" enforced by code).

``tools/gate.py`` writes ``.gate/run.lock`` (pid, level, start) while a level runs and removes it after. While that
pid is alive, an edit to any file of the worktree that git does not ignore (a tracked file, or a new file a commit
would take, since the gate's tree id covers both) is blocked with one sentence naming the run: exit 2, the sentence
on stderr. A lock whose pid is dead is ignored, and so is a path outside the worktree or one git ignores
(``.gate/``, ``test-output/``). The hook runs in exec form, ``.venv``'s python on this script (``.claude/settings.json``).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from desktop_lock import pid_alive  # noqa: E402

LOCK = Path(".gate") / "run.lock"


def read_lock(repo: Path) -> dict:
    try:
        return json.loads((repo / LOCK).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def ignored(repo: Path, rel: str) -> bool:
    proc = subprocess.run(["git", "check-ignore", "-q", rel], cwd=repo, capture_output=True)  # a tracked file is never ignored
    return proc.returncode == 0


def decide(payload: dict, repo: Path) -> str | None:
    """The sentence that blocks this edit, or None to let it through."""
    tool_input = payload.get("tool_input") or {}
    target = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not target:
        return None
    lock = read_lock(repo)
    pid = lock.get("pid")
    if not isinstance(pid, int) or not pid_alive(pid):
        return None
    path = Path(target)
    if not path.is_absolute():
        path = Path(payload.get("cwd") or repo) / path
    try:
        rel = path.resolve().relative_to(repo.resolve()).as_posix()
    except ValueError:
        return None
    if rel.startswith(".git/") or ignored(repo, rel):
        return None
    return (f"A gate run ({lock.get('level', '?')}, pid {pid}, started {lock.get('start', '?')}) is reading this worktree's files, "
            f"so {rel} cannot be edited until it ends: wait for the run, or make the edit outside the worktree.")


def worktree(payload: dict) -> Path:
    start = os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd()
    proc = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=start, capture_output=True, text=True)
    return Path(proc.stdout.strip()) if proc.returncode == 0 else Path(start)


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        message = decide(payload, worktree(payload))
    except Exception as exc:  # the guard never blocks ordinary work on its own fault
        print(f"edit_guard: could not check the run lock ({exc}); the edit goes ahead.", file=sys.stderr)
        return 0
    if message:
        print(message, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
