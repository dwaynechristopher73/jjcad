"""PreToolUse hook of the reviewer subagent (``.claude/agents/reviewer.md``, chunk 6 item B7): its shell runs git read
commands only.

The reviewer reads (Read, Grep, Glob) and may run one git command at a time through PowerShell that only reads the
repository: ``diff``, ``show``, ``log``, ``status``, ``grep``, ``ls-files``, ``ls-tree``, ``rev-parse``, ``cat-file``,
``blame``, ``merge-base``, ``describe``, ``shortlog``, after the global options ``--no-pager``, ``-P`` or
``--no-optional-locks`` alone (``status`` only with ``--no-optional-locks``, so it never locks the index the builder
may be using; ``diff``, ``log`` and ``show`` only with ``--no-textconv``, so no text converter runs: Git for Windows
maps ``*.pdf`` and ``*.docx`` to its ``astextplain`` script by default).

PowerShell only, not Bash: Git Bash rewrites words before git sees them (MSYS2's path conversion turns ``-n/o`` into
``-nO:/``, which makes ``git grep`` run a program; ``~`` becomes the home folder), and the four reviews of this guard
that tried to predict a shell's rewriting each found another (``docs/status/phase-2-chunk-6.md``). Its words are
plain: letters, digits, spaces and ``._/:=^~+%-`` only, with no quote, backslash or comma, because PowerShell 5.1
rewrites words holding them (``'HEAD'--output`` splits into two arguments, ``,--output`` passes as ``--output``), and
none of the characters that chain, pipe, redirect, substitute, glob or start a sub-expression. PowerShell then passes
the words split at spaces to git as they are, but for one split that cannot make an option: a single-dash word with a
dot is split at its first dot (``-a.b`` reaches git as ``-a`` and ``.b``), whose first piece is a prefix of the word
and whose second starts with a dot. Anything else is blocked with one sentence (exit 2, the sentence on stderr): the
Bash tool or any other; another program; a git command that writes (``commit``, ``checkout``, ``push`` ...) or another
global option; an option that writes a file or runs a program, that is a long option any of ``--output``,
``--open-files-in-pager``, ``--ext-diff``, ``--textconv``, ``--exec``, ``--filters`` or ``--show-signature`` starts
with (git takes a unique prefix; ``--text`` itself is an option of ``diff``, ``log``, ``show`` and ``grep``, while
``cat-file`` reads it as ``--textconv``), a short-option bundle holding ``O`` (``-nOcalc`` is ``-n -O calc``),
PowerShell's stop-parsing token ``--%`` and the signature placeholder ``%G`` with or without a modifier (it runs
gpg); and any fault of this script.

So a pathspec's exclusion is written ``:^docs/kb``, a phrase is searched with Grep, and a line range read with Read.
The hook runs in exec form, ``.venv``'s python on this script, from the subagent's frontmatter.
"""

from __future__ import annotations

import json
import re
import sys

READ_COMMANDS = {"diff", "show", "log", "status", "grep", "ls-files", "ls-tree", "rev-parse", "cat-file", "blame", "merge-base", "describe", "shortlog"}
TEXT_COMMANDS = {"diff", "log", "show", "grep"}  # the read commands with a --text option of their own
TEXTCONV_COMMANDS = {"diff", "log", "show"}  # the read commands that run text converters unless told not to
GLOBAL_OPTIONS = ("--no-pager", "-P", "--no-optional-locks")
WRITING_OPTIONS = ("output", "open-files-in-pager", "ext-diff", "textconv", "exec", "filters", "show-signature")
_PLAIN = re.compile(r"^[A-Za-z0-9 ._/:=^~+%-]+$")
_SIGNATURE = re.compile(r"%[-+]?G")


def writing_option(word: str, command: str) -> bool:
    """Whether a word of a ``git <command>`` line is an option that writes a file or runs a program."""
    if _SIGNATURE.search(word) or word.startswith("--%"):
        return True
    if word.startswith("--"):
        name = word[2:].split("=", 1)[0]
        if name == "text" and command in TEXT_COMMANDS:
            return False
        return bool(name) and any(blocked.startswith(name) for blocked in WRITING_OPTIONS)
    return word.startswith("-") and "O" in word[1:]


def decide(payload: dict) -> str | None:
    """The sentence that blocks this command, or None to let it through."""
    command = ((payload.get("tool_input") or {}).get("command") or "").strip()
    if not command:
        return None
    if payload.get("tool_name") != "PowerShell":
        return f"The reviewer runs git through PowerShell only: {payload.get('tool_name')!r} rewrites words before git sees them."
    if not _PLAIN.match(command):
        return ("The reviewer runs one git read command at a time, its words plain (letters, digits, spaces and ._/:=^~+%- only): "
                "no quote, backslash, comma, chaining, pipe, redirection, variable, substitution, sub-expression or glob.")
    words = command.split()
    if words[0].lower() not in ("git", "git.exe"):
        return f"The reviewer only reads: {words[0]!r} is not git, so use Read, Grep or Glob instead."
    rest = words[1:]
    seen = set()
    while rest and rest[0] in GLOBAL_OPTIONS:
        seen.add(rest[0])
        rest = rest[1:]
    if not rest or rest[0] not in READ_COMMANDS:
        return f"The reviewer only reads: git {rest[0] if rest else ''} is not one of the read commands ({', '.join(sorted(READ_COMMANDS))})."
    if rest[0] == "status" and "--no-optional-locks" not in seen:
        return "The reviewer runs git status as git --no-optional-locks status, so it never locks the index the builder may be using."
    for word in rest[1:]:
        if writing_option(word, rest[0]):
            return f"The reviewer only reads: {word} writes a file or runs a program."
    if rest[0] in TEXTCONV_COMMANDS and "--no-textconv" not in rest[1:]:
        return f"The reviewer runs git {rest[0]} with --no-textconv, so no text converter runs."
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
