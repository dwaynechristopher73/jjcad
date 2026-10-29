"""PreToolUse hook of the reviewer subagent (``.claude/agents/reviewer.md``, chunk 6 item B7): its shell runs git read
commands only.

The reviewer reads (Read, Grep, Glob) and may run one git command at a time that only reads the repository: ``diff``,
``show``, ``log``, ``status``, ``grep``, ``ls-files``, ``ls-tree``, ``rev-parse``, ``cat-file``, ``blame``,
``merge-base``, ``describe``, ``shortlog``, after the global options ``--no-pager``, ``-P`` or ``--no-optional-locks``
alone. Anything else through Bash or PowerShell is blocked with one sentence (exit 2, the sentence on stderr):

- a character outside letters, digits, spaces, plain quotes and ``._/\\:=,^~+%-``: so no chaining, pipe, redirection,
  variable, substitution, PowerShell sub-expression or glob (``;``, ``&``, ``|``, ``<``, ``>``, ``$``, a backtick,
  ``(``, ``)``, ``@``, ``{``, ``}``, ``*``, ``?``, ``[``, ``]``, a newline);
- another program, or a git command that writes (``commit``, ``checkout``, ``push`` ...) or another global option;
- an option that writes a file or runs a program. The shells form words differently (bash joins ``"--"output`` and
  reads ``\\--output`` as ``--output``; PowerShell 5.1 splits ``'HEAD'--output`` into ``HEAD`` and ``--output`` and
  keeps a backslash), so rather than model either, the guard reads the command two coarse ways and checks every word
  of both: with every quote and backslash taken out, split at spaces (whatever a shell joins), and split at every
  space, quote and backslash (whatever a shell splits). A word is refused when it is a long option that any of
  ``--output``, ``--open-files-in-pager``, ``--ext-diff``, ``--textconv``, ``--exec``, ``--filters`` or
  ``--show-signature`` starts with (git takes a unique prefix; ``--text`` itself is an option of ``diff``, ``log``,
  ``show`` and ``grep``, but ``cat-file`` reads it as ``--textconv``), a short-option bundle holding ``O``
  (``-nOcalc`` is ``-n -O calc``), PowerShell's stop-parsing token ``--%``, or holds the signature placeholder ``%G``
  (which runs gpg);
- a command that cannot be read as words (an unclosed quote), and any fault of this script.

A pathspec's exclusion is written ``":^docs/kb"``: the long form ``:(exclude)`` holds brackets, which are refused.
The hook runs in exec form, ``.venv``'s python on this script, from the subagent's frontmatter.
"""

from __future__ import annotations

import json
import re
import shlex
import sys

READ_COMMANDS = {"diff", "show", "log", "status", "grep", "ls-files", "ls-tree", "rev-parse", "cat-file", "blame", "merge-base", "describe", "shortlog"}
TEXT_COMMANDS = {"diff", "log", "show", "grep"}  # the read commands with a --text option of their own
GLOBAL_OPTIONS = ("--no-pager", "-P", "--no-optional-locks")
WRITING_OPTIONS = ("output", "open-files-in-pager", "ext-diff", "textconv", "exec", "filters", "show-signature")
_ALLOWED = re.compile(r"^[A-Za-z0-9 ._/\\:=,^~+%'\"-]+$")
_PIECES = re.compile(r"[\s'\"\\]+")


def writing_option(word: str, command: str) -> bool:
    """Whether a word of a ``git <command>`` line is an option that writes a file or runs a program."""
    if "%G" in word:
        return True
    if word.startswith("--%"):
        return True
    if word.startswith("--"):
        name = word[2:].split("=", 1)[0]
        if name == "text" and command in TEXT_COMMANDS:
            return False
        return bool(name) and any(blocked.startswith(name) for blocked in WRITING_OPTIONS)
    return word.startswith("-") and "O" in word[1:]


def readings(command: str) -> list[str]:
    """Every word of the two coarse readings: quotes and backslashes taken out, then split at spaces; and split at
    every space, quote and backslash."""
    joined = command.replace("'", "").replace('"', "").replace("\\", "").split()
    pieces = [piece for piece in _PIECES.split(command) if piece]
    return joined + pieces


def decide(payload: dict) -> str | None:
    """The sentence that blocks this command, or None to let it through."""
    command = ((payload.get("tool_input") or {}).get("command") or "").strip()
    if not command:
        return None
    if not _ALLOWED.match(command):
        return "The reviewer runs one git read command at a time: no chaining, pipe, redirection, variable, substitution, sub-expression or glob."
    try:
        words = shlex.split(command, posix=True)
    except ValueError:
        return "The reviewer's command could not be read as one git command."
    if not words or words[0].lower() not in ("git", "git.exe"):
        return f"The reviewer only reads: {words[0] if words else command!r} is not git, so use Read, Grep or Glob instead."
    rest = words[1:]
    while rest and rest[0] in GLOBAL_OPTIONS:
        rest = rest[1:]
    if not rest or rest[0] not in READ_COMMANDS:
        return f"The reviewer only reads: git {rest[0] if rest else ''} is not one of the read commands ({', '.join(sorted(READ_COMMANDS))})."
    for word in readings(command):
        if writing_option(word, rest[0]):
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
