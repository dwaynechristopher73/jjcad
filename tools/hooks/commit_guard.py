"""PreToolUse hook (``Bash|PowerShell``): a commit whose message holds a placeholder marker is blocked (chunk 6
item B6, ``docs/research/build-method.md`` section 5).

It finds ``git commit`` in the command (split as the push gate splits it, after any ``-C path`` or
``-c key=value``), reads the message from ``-F``/``--file`` (a path relative to the command's folder) and from every
``-m``/``--message`` text, and blocks (exit 2, one sentence on stderr) a message holding one of the markers
``tools/verify_report.py`` lists, or naming its ``-F`` file by a shell variable (``-F $m``: the hook reads the
command before the shell expands it, so it asks for the path itself), or holding the words that run the hosted ui
job ("hand-off", "fix run N", "fix for run N"; decision 153, ``.github/workflows/tests.yml`` reads the whole
message) anywhere but in its subject (M2: four of session M1's runs ran the ui job on a body word). A command with no
commit, or a commit whose message it cannot read (``-F -``, a file that is not there: git itself then refuses), exits
0. Exec form, ``.venv``'s python on this script.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from push_gate import split_commands, tokens  # noqa: E402
from verify_report import UI_JOB_WORDS, placeholders_in  # noqa: E402

VARIABLE = "a message file named by a shell variable"  # a sentinel: the file cannot be read before the shell runs


def commit_messages(command: str, cwd: Path) -> list[tuple[str, str]]:
    """``(where, text)`` for every message a ``git commit`` in the command gives: its ``-F`` file, its ``-m`` texts."""
    found = []
    for part in split_commands(command):
        words = tokens(part)
        while words and words[0] in ("&", "call", "exec", "command"):
            words = words[1:]
        if not words or Path(words[0].replace("\\", "/")).name.lower() not in ("git", "git.exe"):
            continue
        folder, i = cwd, 1
        while i < len(words) and words[i].startswith("-"):
            if words[i] in ("-C", "-c") and i + 1 < len(words):
                if words[i] == "-C":
                    folder = (cwd / words[i + 1]).resolve()
                i += 2
            else:
                i += 1
        if i >= len(words) or words[i] != "commit":
            continue
        args = words[i + 1 :]
        texts: list[str] = []  # every -m of one commit, joined as git joins them (the first is the subject)
        j = 0
        while j < len(args):
            word = args[j]
            value = None
            if word in ("-F", "--file", "-m", "--message") and j + 1 < len(args):
                value, j = args[j + 1], j + 1
            elif word.startswith(("--file=", "--message=")):
                value = word.split("=", 1)[1]
            elif word.startswith(("-F", "-m")) and len(word) > 2 and not word.startswith("--"):
                value = word[2:]
            if value is not None:
                if word.startswith(("-F", "--file")) and "$" in value:
                    found.append((value, VARIABLE))
                elif word.startswith(("-F", "--file")):
                    path = Path(value) if Path(value).is_absolute() else folder / value
                    if value != "-" and path.is_file():
                        found.append((str(path), path.read_text(encoding="utf-8", errors="replace")))
                else:
                    texts.append(value)
            j += 1
        if texts:
            found.append(("-m", "\n\n".join(texts)))
    return found


def decide(command: str, cwd: Path) -> str | None:
    """The sentence that blocks this commit, or None to let it run."""
    for where, text in commit_messages(command, cwd):
        if text is VARIABLE:
            return f"The message file is named by a shell variable ({where}), which the hook reads before the shell expands it: write the file's path itself, then commit."
        markers = placeholders_in(text)
        if markers:
            return f"The commit message ({where}) still holds a placeholder ({', '.join(markers)}): fill it in, then commit."
        lines = text.strip().splitlines()
        if lines and lines[0].strip() in ("@", "@'", '@"'):  # a PowerShell here-string: its opener and closer are not the message
            lines = [line for line in lines[1:] if line.strip() not in ("@", "'@", '"@')]
        subject, body = (lines[0] if lines else ""), "\n".join(lines[1:])
        words = sorted({"hand-off" if m.group(0).lower().startswith("hand") else "fix run" for m in UI_JOB_WORDS.finditer(body)})
        if words and not UI_JOB_WORDS.search(subject):
            return f"The commit message ({where}) names {', '.join(repr(w) for w in words)} in its body, which runs the hosted ui job (decision 153 reads the whole message): a closing commit or a run's fix says so in its subject, any other message rewords it."
    return None


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        command = (payload.get("tool_input") or {}).get("command") or ""
        cwd = Path(payload.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
        message = decide(command, cwd)
    except Exception as exc:  # the guard never blocks ordinary work on its own fault
        print(f"commit_guard: could not read the commit message ({exc}); the command goes ahead.", file=sys.stderr)
        return 0
    if message:
        print(f"commit_guard: {message}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
