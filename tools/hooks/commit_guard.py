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
import re
import subprocess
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


# -- item M-R10 (decision 331): an existing test bent with the code is reported, never blocked ------------------------

HEAD_NOTE = Path(".gate") / "commit_guard_head"  # HEAD as the guard found it before a commit command ran
REPORTS = Path(".gate") / "review" / "test-changes"  # one report a commit, which the item routine hands the reviewer first
REASON = "Test changed:"  # a message line starting so says why the commit changes an existing test's assertions
ASSERTION = re.compile(r"\bassert\b|\bpytest\.raises\(|\bpytest\.approx\(")
DEF = re.compile(r"^\s*(?:async\s+)?def\s+(\w+)\s*\(")
COMMIT = re.compile(r"\bgit(?:\.exe)?\b[^;|&\n]*\bcommit\b")


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True)
    return proc.stdout


def _changed_lines(repo: Path, sha: str, path: str) -> tuple[list[str], list[str]]:
    """The lines a commit removes from and adds to one file, each stripped."""
    removed, added = [], []
    for row in _git(repo, "show", "--format=", "-U0", "--no-color", "--no-ext-diff", sha, "--", path).splitlines():
        if row.startswith("-") and not row.startswith("---"):
            removed.append(row[1:].strip())
        elif row.startswith("+") and not row.startswith("+++"):
            added.append(row[1:].strip())
    return removed, added


def test_changes(repo: Path, sha: str) -> str | None:
    """The report for one commit, or None: an assertion of an existing test (a file under ``tests/`` the commit modifies)
    removed or changed while the commit also changes a file under ``jjcad/``, and no message line starting
    ``Test changed:``. A line that comes back elsewhere in the same file (moved), or comes back once a function the
    commit renames is read under its new name (a renamed fixture), is not a change; a new test file is never read."""
    message = _git(repo, "log", "-1", "--format=%B", sha)
    if any(line.strip().startswith(REASON) for line in message.splitlines()):
        return None
    status = [row.split("\t") for row in _git(repo, "diff-tree", "--no-commit-id", "-r", "--name-status", "--root", sha).splitlines() if row]
    if not any(parts[-1].startswith("jjcad/") for parts in status):
        return None
    found: list[tuple[str, str]] = []
    for parts in status:
        path = parts[-1]
        if not (parts[0].startswith("M") and path.startswith("tests/") and path.endswith(".py")):
            continue
        removed, added = _changed_lines(repo, sha, path)
        old = [m.group(1) for line in removed if (m := DEF.match(line))]
        new = [m.group(1) for line in added if (m := DEF.match(line))]
        renames = list(zip([n for n in old if n not in new], [n for n in new if n not in old]))
        kept = set(added)
        for line in removed:
            if not ASSERTION.search(line):
                continue
            read = line
            for before, after in renames:
                read = re.sub(rf"\b{re.escape(before)}\b", after, read)
            if read not in kept:
                found.append((path, line))
    if not found:
        return None
    subject = message.strip().splitlines()[0] if message.strip() else ""
    lines = "\n".join(f"- `{path}`: `{line}`" for path, line in found)
    return (
        f"Commit {sha[:7]} ({subject}) changes or removes {len(found)} assertion(s) of existing tests while it changes code under jjcad/, "
        f"and its message has no line starting '{REASON}' saying why (decision 331): the reviewer reads this first.\n{lines}\n"
    )


def note_head(command: str, cwd: Path) -> None:
    """Before a command that commits: HEAD as it stands, so the run after it reads only the commits it made."""
    if not COMMIT.search(command):
        return
    head = _git(cwd, "rev-parse", "HEAD").strip()
    (cwd / HEAD_NOTE).parent.mkdir(parents=True, exist_ok=True)
    (cwd / HEAD_NOTE).write_text(head, encoding="utf-8")


def after(command: str, cwd: Path) -> str | None:
    """After a command that commits: each commit made since the note read by ``test_changes``; each report kept in
    ``.gate/review/test-changes/<sha>.md`` and returned for the session to read. Nothing is blocked."""
    note = cwd / HEAD_NOTE
    if not COMMIT.search(command) or not note.is_file():
        return None
    before = note.read_text(encoding="utf-8").strip()
    note.unlink()
    head = _git(cwd, "rev-parse", "HEAD").strip()
    if head == before:
        return None
    shas = _git(cwd, "rev-list", "--reverse", f"{before}..{head}").split() or [head]  # an amend makes no range
    reports = []
    for sha in shas:
        report = test_changes(cwd, sha)
        if report:
            (cwd / REPORTS).mkdir(parents=True, exist_ok=True)
            (cwd / REPORTS / f"{sha}.md").write_text(report, encoding="utf-8")
            reports.append(report)
    return "commit_guard: " + "\n".join(reports) if reports else None


def main() -> int:
    if "--after" in sys.argv[1:]:  # PostToolUse: report, never block (item M-R10)
        try:
            payload = json.loads(sys.stdin.read() or "{}")
            command = (payload.get("tool_input") or {}).get("command") or ""
            cwd = Path(payload.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
            context = after(command, cwd)
        except Exception as exc:  # noqa: BLE001 - a report that cannot be made is said, the work goes on
            context = f"commit_guard: could not read the commit's test changes ({exc})."
        if context:
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": context}}))
        return 0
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
    try:
        note_head(command, cwd)
    except Exception:  # noqa: BLE001 - no note, no report: the commit goes ahead as before
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
