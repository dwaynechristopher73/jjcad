"""PreToolUse hook (``Bash|PowerShell``): a commit whose message holds a placeholder marker is blocked (chunk 6
item B6, ``docs/research/build-method.md`` section 5).

It finds ``git commit`` in the command (split as the push gate splits it, after any ``-C path`` or
``-c key=value``), reads the message from ``-F``/``--file`` (a path relative to the command's folder) and from every
``-m``/``--message`` text, and blocks (exit 2, one sentence on stderr) a message holding one of the markers
``tools/verify_report.py`` lists, or naming its ``-F`` file by a shell variable (``-F $m``: the hook reads the
command before the shell expands it, so it asks for the path itself), or holding the words that run the hosted ui
job ("hand-off", "fix run N", "fix for run N", and "item pass <ID>" since decision 572; decision 153,
``.github/workflows/tests.yml`` reads the whole message) anywhere but in its subject (M2: four of session M1's runs ran the ui job on a body word). A command with no
commit, or a commit whose message it cannot read (``-F -``, a file that is not there: git itself then refuses), exits
0. Exec form, ``.venv``'s python on this script.

Item M-R10 (decision 331): before a command that commits it notes HEAD; ``--after`` (a PostToolUse entry) reads each
commit made since and reports, never blocks, one that changes or removes an existing test's assertion while it changes
code under ``jjcad/`` with no "Test changed:" line giving the reason (``test_changes``); ``--range <base>`` reads every
commit since ``base`` the same way, the item routine's step 3, so a commit no hook read is read all the same.

Item M-R31 (decisions 566 and 575): before a commit, ``public_refusal`` runs ``tools/public_guard.py`` on the message,
the staged diff's added lines and new names (every change and untracked file when the command stages files itself),
the author's address and the baseline, and blocks a commit that adds a hit the baseline does not hold, is authored by
another address than the noreply one, or grows the baseline. Unlike the message checks, its own error refuses the
commit, naming the error, never a value.

The SPEC's amendment (k) (decisions 576 and 577): git's own ``pre-commit`` and ``commit-msg`` hooks
(``tools/githooks``) hold every commit git makes; this hook only refuses more. It refuses every part that names git and
commit (each a whole word, quotes, brackets and case ignored) but is not a plain git commit (``push_gate.unread``: prose
included, a fail-safe over-refusal), a plain commit that skips git's hooks (``-n`` in a cluster of short options; the
long form is one of the push gate's refused words), and, where HEAD holds ``tools/githooks/``, a plain commit while
``core.hooksPath`` does not read it or a shim differs from HEAD's.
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

from push_gate import _git_sub, _is_git, _words, split_commands, unread  # noqa: E402
from verify_report import UI_JOB_WORDS, placeholders_in  # noqa: E402

VARIABLE = "a message file named by a shell variable"  # a sentinel: the file cannot be read before the shell runs


def commit_messages(command: str, cwd: Path) -> list[tuple[str, str]]:
    """``(where, text)`` for every message a ``git commit`` in the command gives: its ``-F`` file, its ``-m`` texts."""
    found = []
    for part in split_commands(command):
        words = _words(part)
        if not words or not _is_git(words[0]):
            continue
        i, _configs = _git_sub(words)
        folder = next(((cwd / words[k + 1]).resolve() for k in range(1, i - 1) if words[k] == "-C"), cwd)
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
        named = {"hand": "hand-off", "fix ": "fix run", "item": "item pass"}  # decision 572 (item M-R31): the pass words too
        words = sorted({named[m.group(0).lower()[:4]] for m in UI_JOB_WORDS.finditer(body)})
        if words and not UI_JOB_WORDS.search(subject):
            return f"The commit message ({where}) names {', '.join(repr(w) for w in words)} in its body, which runs the hosted ui job (decision 153 reads the whole message): a closing commit, a run's fix or an item's pass commit (decision 572) says so in its subject, any other message rewords it."
    return None


# -- item M-R31 (decisions 566 and 575): the public-repo guard on the commit about to be made ----------------------------

# git commands that change the index or the tree before a commit in the same command, so the hook (which runs before
# the command) reads every change rather than the index alone
STAGING = frozenset({"add", "rm", "mv", "apply", "checkout", "restore", "reset", "stash", "cherry-pick", "revert", "merge", "pull", "am", "switch", "update-index", "read-tree", "rebase"})
# git commit's options that take the next word as their value
COMMIT_VALUES = frozenset({"-m", "--message", "-F", "--file", "-C", "--reuse-message", "-c", "--reedit-message", "--author", "--date", "-t", "--template", "--fixup", "--squash", "--cleanup", "--trailer"})


def _address(text: str) -> str:
    found = re.search(r"<([^>]*)>", text)
    return found.group(1) if found else text.strip()


def commit_parts(command: str, cwd: Path) -> list[tuple[Path, bool, str | None, bool]]:
    """``(folder, stages, author, skips)`` for every ``git commit`` in the command: its folder (``-C``), whether the
    command stages files for it (a staging git command before it, ``-a``, ``-i``, ``-o`` or a pathspec), the author's
    address the command line itself gives (``-c user.email=``, ``--author``), else None, and whether it skips git's own
    hooks (``-n`` in a cluster of short options, the SPEC's amendment (k))."""
    found: list[tuple[Path, bool, str | None, bool]] = []
    staged = False
    for part in split_commands(command):
        words = _words(part)
        if not words or not _is_git(words[0]):
            continue
        i, configs = _git_sub(words)
        folder = next(((cwd / words[k + 1]).resolve() for k in range(1, i - 1) if words[k] == "-C"), cwd)
        author = next((value.split("=", 1)[1] for kind, value in configs if kind == "-c" and value.lower().startswith("user.email=")), None)
        if i >= len(words):
            continue
        if words[i] in STAGING:
            staged = True
            continue
        if words[i] != "commit":
            continue
        args, stages, skips, j = words[i + 1 :], staged, False, 0
        while j < len(args):
            word = args[j]
            if word in COMMIT_VALUES:
                if word == "--author" and j + 1 < len(args):
                    author = _address(args[j + 1])
                j += 2
                continue
            if word.startswith("--author="):
                author = _address(word.split("=", 1)[1])
            elif word in ("-a", "--all", "-i", "--include", "-o", "--only") or word.startswith("--pathspec-from-file"):
                stages = True
            elif not word.startswith("-"):
                stages = True  # a pathspec
            elif not word.startswith("--"):
                for k, letter in enumerate(word[1:]):  # a cluster of short options (-am): the first that takes a value ends it
                    stages = stages or letter in "aio"
                    skips = skips or letter == "n"
                    if letter in "mFCct":
                        j += 1 if k == len(word) - 2 else 0
                        break
            j += 1
        found.append((folder, stages, author, skips))
    return found


def _top(folder: Path) -> Path | None:
    proc = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=folder, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return Path(proc.stdout.strip()) if proc.returncode == 0 and proc.stdout.strip() else None


def public_refusal(command: str, cwd: Path, known=None) -> str | None:
    """The public-repo guard (item M-R31): the sentence that refuses a commit whose message, added lines or new names
    hold what never goes into a public jjcad commit, whose author is not the noreply address, or whose diff grows the
    baseline; None to let it run. A commit outside a work tree is git's own refusal. An error here refuses, naming the
    error, never a value (decision 566 (b))."""
    try:
        def alias_of(word: str) -> str | None:  # the repository's alias named word (round 2, row 2)
            proc = subprocess.run(["git", "config", "--get", f"alias.{word}"], cwd=cwd if cwd.is_dir() else None, capture_output=True, text=True)
            return proc.stdout.strip() if proc.returncode == 0 else None

        if any(unread(part, "commit", alias_of) for part in split_commands(command)):
            return "The public-repo guard cannot read this git commit as a plain one (in another statement, after a prefix or a wrapper, inside another program's command text or in prose, through an alias): write it as a plain git commit in its own part, and keep the words out of any other (decisions 566 (b) and 576 (b))."
        parts = commit_parts(command, cwd)
        if not parts:
            return None
        import public_guard as pg  # here, not at the top: a fault in it refuses commits, never every command

        messages = [text for _where, text in commit_messages(command, cwd) if text is not VARIABLE]
        for folder, stages, author, skips in parts:
            if skips:
                return "This git commit skips git's own hooks (-n), which hold every commit (decision 576 (a)): commit without it."
            top = _top(folder) if folder.is_dir() else None
            if top is None:
                continue
            problem = pg.hooks_problem(top, need_head=False)
            if problem:
                return f"git's own hooks are not set as decisions 576 and 577 set them ({problem}): Dwayne runs `python tools/public_guard.py hooks install` (and puts a changed shim back from HEAD), then the commit goes."
            values = pg.known_values(deny=top / pg.DENY_FILE) if known is None else known
            added, names, before, after = pg.staged_content(top, stages)
            email = author if author is not None else pg.author_email(top)
            why = pg.refusal("\n\n".join(messages), added, names, [("author", email)], before, after, values)
            if why:
                return f"The public-repo guard refuses this commit: {why}."
    except Exception as exc:  # noqa: BLE001 - a commit the guard cannot check is refused (decision 566 (b))
        what = str(exc) if type(exc).__name__ == "GuardError" else type(exc).__name__  # the guard's own errors hold no value
        return f"The public-repo guard could not check this commit ({what}); decision 566 (b) refuses a commit it cannot check: fix the cause, then commit."
    return None


# -- item M-R10 (decision 331): an existing test bent with the code is reported, never blocked ------------------------

HEAD_NOTE = Path(".gate") / "commit_guard_head"  # HEAD as the guard found it before a commit command ran
REPORTS = Path(".gate") / "review" / "test-changes"  # one report a commit, which the item routine hands the reviewer first
REASON = "Test changed:"  # a message line starting so says why the commit changes an existing test's assertions
# an assertion: a bare assert, the repository's assert_...( and _assert...( helpers, pytest's raises, approx and fail,
# and qtbot's waitUntil (its condition is the check); a set-up line is none of these (the review's round 1, S81)
ASSERTION = re.compile(r"\bassert\b|\bassert\w*\(|\b_assert\w*\(|\bpytest\.(?:raises|approx|fail)\(|\bwaitUntil\(")
DEF = re.compile(r"^\s*(?:async\s+)?def\s+(\w+)\s*\(")
COMMIT = re.compile(r"\bgit(?:\.exe)?\b[^;|&\n]*\bcommit\b")


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True)
    return proc.stdout


def _test_lines(repo: Path, sha: str) -> tuple[list[tuple[str, str]], list[str]]:
    """The lines a commit removes from its existing test files (each with its file) and the lines it adds to any test
    file, stripped: one diff of ``tests/`` with rename detection, so a file deleted is read whole, a file moved
    (``git mv``) is read for what changed in it, and a line moved to another test file comes back among the added."""
    removed: list[tuple[str, str]] = []
    added: list[str] = []
    path = ""
    diff = _git(repo, "-c", "core.quotePath=false", "show", "--format=", "-U0", "-M", "--no-color", "--no-ext-diff", "--src-prefix=a/", "--dst-prefix=b/", sha, "--", "tests")
    for row in diff.splitlines():
        if row.startswith("--- "):
            path = row[6:].rstrip("\t") if row.startswith("--- a/") else ""  # git ends a name holding a space with a tab
        elif row.startswith("+++ "):
            continue
        elif row.startswith("-") and path.endswith(".py"):
            removed.append((path, row[1:].strip()))
        elif row.startswith("+"):
            added.append(row[1:].strip())
    return removed, added


def test_changes(repo: Path, sha: str) -> str | None:
    """The report for one commit, or None: an assertion of an existing test (a test file the commit modifies, moves or
    deletes) removed or changed while the commit also changes a file under ``jjcad/``, and no message line starting
    ``Test changed:`` with its reason. A line that comes back in any test file of the commit (moved, split into a new
    file), or comes back with a name the commit drops read as one it adds (a renamed fixture), is not a change; a new
    file's lines only count as kept."""
    message = _git(repo, "log", "-1", "--format=%B", sha)
    if any(line.strip().startswith(REASON) and line.strip()[len(REASON) :].strip() for line in message.splitlines()):
        return None  # a reason given (a bare "Test changed:" with nothing after it gives none)
    status = [row.split("\t") for row in _git(repo, "-c", "core.quotePath=false", "diff-tree", "--no-commit-id", "-r", "--name-status", "--root", sha).splitlines() if row]
    if not any(name.startswith("jjcad/") for parts in status for name in parts[1:]):
        return None
    removed, added = _test_lines(repo, sha)
    old = [m.group(1) for _path, line in removed if (m := DEF.match(line))]
    new = [m.group(1) for line in added if (m := DEF.match(line))]
    gone, came = [n for n in old if n not in new], [n for n in new if n not in old]
    kept = set(added)
    found: list[tuple[str, str]] = []
    for path, line in removed:
        if not ASSERTION.search(line):
            continue
        # kept as it was, or under any one name the commit dropped read as any one name it added (a renamed fixture,
        # in its file or a conftest), never paired by order: a new test beside a rename is no rename (S82)
        reads = [line, *(re.sub(rf"\b{re.escape(before)}\b", after, line) for before in gone for after in came)]
        if not any(read in kept for read in reads):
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
    top = Path(_git(cwd, "rev-parse", "--show-toplevel").strip())  # a commit from a subfolder notes where it is read
    head = _git(top, "rev-parse", "HEAD").strip()
    (top / HEAD_NOTE).parent.mkdir(parents=True, exist_ok=True)
    (top / HEAD_NOTE).write_text(head, encoding="utf-8")


def _keep(top: Path, sha: str) -> str | None:
    report = test_changes(top, sha)
    if report:
        (top / REPORTS).mkdir(parents=True, exist_ok=True)
        (top / REPORTS / f"{sha}.md").write_text(report, encoding="utf-8")
    return report


def range_reports(top: Path, base: str) -> list[str]:
    """Every commit since ``base`` read as the hook reads one, each report kept: the item routine's step 3 runs it before
    the reviewer, so a commit no hook read (a failed or background command, a revert, a cherry-pick, a session started
    before this hook) is read all the same."""
    return [r for sha in _git(top, "rev-list", "--reverse", f"{base}..HEAD").split() if (r := _keep(top, sha))]


def after(command: str, cwd: Path) -> str | None:
    """After a command that commits: each commit made since the note read by ``test_changes``; each report kept in
    ``.gate/review/test-changes/<sha>.md`` and returned for the session to read. Nothing is blocked."""
    if not COMMIT.search(command):
        return None
    top = cwd if (cwd / HEAD_NOTE).is_file() else Path(_git(cwd, "rev-parse", "--show-toplevel").strip())
    note = top / HEAD_NOTE
    if not note.is_file():
        return None
    before = note.read_text(encoding="utf-8").strip()
    note.unlink()
    head = _git(top, "rev-parse", "HEAD").strip()
    if head == before:
        return None
    # the commits made since the note; HEAD moved back to an ancestor (a reset within the command) reads HEAD alone
    shas = _git(top, "rev-list", "--reverse", f"{before}..{head}").split() or [head]
    reports = [r for sha in shas if (r := _keep(top, sha))]
    return "commit_guard: " + "\n".join(reports) if reports else None


def main() -> int:
    if sys.argv[1:2] == ["--range"]:  # the item routine's step 3 (item M-R10)
        if len(sys.argv) != 3:
            print("commit_guard: --range takes one commit: the commit before the item's first", file=sys.stderr)
            return 2
        sys.stdout.reconfigure(errors="replace")  # a reported line may hold a character the console cannot show
        try:
            top = Path(_git(Path.cwd(), "rev-parse", "--show-toplevel").strip())
            reports = range_reports(top, sys.argv[2])
        except subprocess.CalledProcessError as exc:
            print(f"commit_guard: git could not read the commits since {sys.argv[2]}: {(exc.stderr or '').strip() or exc}", file=sys.stderr)
            return 1
        print("\n".join(reports) if reports else f"commit_guard: no commit since {sys.argv[2]} changes an existing test's assertions with product code unsaid")
        return 0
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
    except Exception:  # no command to read: nothing to check
        return 0
    try:
        message = decide(command, cwd)
    except Exception as exc:  # the message checks never block ordinary work on their own fault
        print(f"commit_guard: could not read the commit message ({exc}); its checks are skipped, the public-repo guard still runs.", file=sys.stderr)
        message = None
    message = message or public_refusal(command, cwd)  # item M-R31: its own errors refuse a commit, never other work (round 1, note 18)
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
