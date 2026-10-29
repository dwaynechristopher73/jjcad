"""PreToolUse hook of the reviewer subagent (``.claude/agents/reviewer.md``, chunk 6 item B7): its shell runs git read
commands only.

The reviewer reads (Read, Grep, Glob) and may run one git command at a time that only reads the repository: ``diff``,
``show``, ``log``, ``status``, ``grep``, ``ls-files``, ``ls-tree``, ``rev-parse``, ``cat-file``, ``blame``,
``merge-base``, ``describe``, ``shortlog``. Anything else through Bash or PowerShell is blocked with one sentence (exit
2, the sentence on stderr): another program, a git command that writes (``commit``, ``checkout``, ``push`` ...), an
option that writes a file or runs one (``--output``, ``--ext-diff``, ``-O``), and any chaining, pipe, redirection or
substitution. The hook runs in exec form, ``.venv``'s python on this script, from the subagent's frontmatter.
"""

from __future__ import annotations

import json
import re
import shlex
import sys

READ_COMMANDS = {"diff", "show", "log", "status", "grep", "ls-files", "ls-tree", "rev-parse", "cat-file", "blame", "merge-base", "describe", "shortlog"}
_SHELL = re.compile(r"[;&|<>`\r\n]|\$\(|\$\{|\$[A-Za-z_]")
_WRITING_OPTION = re.compile(r"^(--output(=.*)?|--ext-diff|--textconv|-O.*|--open-files-in-pager(=.*)?|--exec(=.*)?)$")


def decide(payload: dict) -> str | None:
    """The sentence that blocks this command, or None to let it through."""
    command = ((payload.get("tool_input") or {}).get("command") or "").strip()
    if not command:
        return None
    if _SHELL.search(command):
        return "The reviewer runs one git read command at a time: no chaining, pipe, redirection, variable or substitution."
    try:
        words = shlex.split(command, posix=False)
    except ValueError:
        return "The reviewer's command could not be read as one git command."
    if not words or words[0].lower() not in ("git", "git.exe"):
        return f"The reviewer only reads: {words[0] if words else command!r} is not git, so use Read, Grep or Glob instead."
    rest = words[1:]
    while rest and rest[0] in ("--no-pager", "-P"):
        rest = rest[1:]
    if not rest or rest[0] not in READ_COMMANDS:
        return f"The reviewer only reads: git {rest[0] if rest else ''} is not one of the read commands ({', '.join(sorted(READ_COMMANDS))})."
    for word in rest[1:]:
        if _WRITING_OPTION.match(word.strip("'\"")):
            return f"The reviewer only reads: {word} writes a file or runs a program."
    return None


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        message = decide(payload)
    except Exception as exc:  # a fault here must not let a write through: the reviewer has Read, Grep and Glob anyway
        print(f"reviewer_guard: could not read the command ({exc}), so it is blocked.", file=sys.stderr)
        return 2
    if message:
        print(message, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
