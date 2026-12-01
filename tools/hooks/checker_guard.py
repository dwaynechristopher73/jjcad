"""PreToolUse hook of every tool call (``.claude/settings.json``, matcher ``*``): the checkers read only (decisions 425
(a), 433 (b) and 435 (a)).

A tool call made inside a subagent carries its ``agent_type`` in the hook's input (Anthropic's hooks page:
"Present when the session uses --agent or the hook fires inside a subagent"). For the checkers, ``hamilton``,
``reviewer``, ``verifier`` (``item-check``'s, decision 535, item M-R13) and ``investigator`` (``fault-hunt``'s, item M-R14),
this guard holds the read-only rule whatever tools a caller gave them (their own files' ``tools`` lines,
or a workflow's ``agent()`` that may not bind them, decision 432):

- a tool that writes, starts an agent or reaches outside the repository (Write, Edit, MultiEdit, NotebookEdit, Agent,
  Task, Workflow and every MCP tool, the screen's and the browser's among them) is refused;
- a shell command (Bash or PowerShell) is refused if it holds anything but plain words (letters, digits, spaces and
  ``._/:=^~+%-\\``: no ``;``, ``&&``, ``||``, ``|``, ``&``, ``>``, ``<``, backtick, ``$``, quote, bracket, brace, comma or
  newline), checked before anything is matched; then the whole command must be one of two forms, word for word:
  a read-only git command (``tools/hooks/reviewer_guard.py``'s rules: its read subcommands by name, its three global
  options, no option that writes or runs a program, ``--no-textconv`` on diff, log and show, ``--no-optional-locks``
  before status; through Bash, no ``grep`` and no single-dash word with a ``/``, which Git Bash's path conversion can
  rewrite into ``-O``), or the venv's Python running ``-m pytest`` on paths under ``tests/unit``, ``tests/golden`` or
  ``tests/regen`` alone, with only the options listed in ``PYTEST_FLAGS`` (no ``-p`` but ``-p no:cacheprovider``, no
  ``-c``, ``-o`` or ``--basetemp``), so never ``tools/gate.py``, a window test or a real-input run, which hold the
  desktop lock and the screen and belong to the builder; a ``verifier``'s run, and only its, names its own temp folder
  once, ``--basetemp=.pytest_tmp/verify-<n>`` with n from 1 to 3, and is refused without it (decision 542 (a):
  item-check's verifiers run at once and pytest empties its base temp folder at its start, S243 row 1);
- every other tool (Read, Grep, Glob, the hand-back) goes through.

A call with no ``agent_type``, or another agent's, goes through untouched: the main session's own guards are the other
hooks. A refusal is one sentence on stderr with exit 2; a fault of this script refuses the call (exit 2), and the hook
carries ``onFailure: "block"`` (decision 434), so a guard that cannot start blocks rather than lets through.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from reviewer_guard import GLOBAL_OPTIONS, READ_COMMANDS, TEXTCONV_COMMANDS, writing_option  # noqa: E402

# the verifier: item-check's (decision 535, item M-R13); the investigator: fault-hunt's (decisions 535 and 540, item M-R14)
CHECKERS = frozenset({"hamilton", "reviewer", "verifier", "investigator"})
WHO = {"hamilton": "Mr. Hamilton", "reviewer": "The reviewer", "verifier": "The verifier", "investigator": "The investigator"}
REFUSED_TOOLS = frozenset({"Write", "Edit", "MultiEdit", "NotebookEdit", "Agent", "Task", "Workflow"})
SHELLS = frozenset({"Bash", "PowerShell"})
TEST_FOLDERS = ("tests/unit", "tests/golden", "tests/regen")
PYTHONS = (".venv/scripts/python.exe", "./.venv/scripts/python.exe")  # compared lower-cased, with / for \
PYTEST_FLAGS = frozenset(
    {
        "-q",
        "-qq",
        "-v",
        "-vv",
        "-x",
        "-s",
        "-l",
        "-ra",
        "-rfe",
        "-rfes",
        "--no-header",
        "--co",
        "--collect-only",
        "--tb=short",
        "--tb=long",
        "--tb=line",
        "--tb=no",
        "--tb=native",
        "--tb=auto",
    }
)
_PLAIN = re.compile(r"\A[A-Za-z0-9 ._/:=^~+%\\-]+\Z")
_MAXFAIL = re.compile(r"^--maxfail=\d+$")
_KEYWORD = re.compile(r"^[A-Za-z0-9_]+$")
# decision 542 (a): a verifier's own temp folder, n its number in item-check's run (at most three verifiers, decision 535)
_OWN_TEMP = re.compile(r"^--basetemp=\.pytest_tmp[/\\]verify-[1-3]$")
OWN_TEMP_FORM = "--basetemp=.pytest_tmp/verify-<n>"


def repo_python() -> str:
    return (Path(__file__).resolve().parents[2] / ".venv" / "Scripts" / "python.exe").as_posix().lower()


def checker_of(payload: dict) -> str | None:
    kind = str(payload.get("agent_type") or "").strip().lower()
    return kind if kind in CHECKERS else None


def test_path(word: str) -> bool:
    """A test file, folder or node id under one of the three headless folders, never outside them."""
    path = word.replace("\\", "/").split("::", 1)[0]
    while path.startswith("./"):
        path = path[2:]
    parts = path.split("/")
    if ".." in parts or not path or path.startswith("/") or ":" in path:
        return False
    return any(path == folder or path.startswith(folder + "/") for folder in TEST_FOLDERS)


def pytest_command(words: list[str], own_temp: bool = False) -> str | None:
    """Why a ``python -m pytest`` command is refused, or None when it is the allowed form.

    ``own_temp`` (a verifier's run, decision 542 (a)): the run names its own temp folder, once."""
    python = words[0].replace("\\", "/").lower()
    if python not in PYTHONS and python != repo_python():
        return f"{words[0]} is not the venv's Python (.venv\\Scripts\\python.exe)"
    if words[1:3] != ["-m", "pytest"]:
        return "the venv's Python runs -m pytest alone"
    paths = 0
    temps = 0
    rest = words[3:]
    i = 0
    while i < len(rest):
        word = rest[i]
        if own_temp and _OWN_TEMP.match(word):
            temps += 1
            i += 1
            continue
        if word.lower() in PYTEST_FLAGS or _MAXFAIL.match(word):
            i += 1
            continue
        if word == "-p" and i + 1 < len(rest) and rest[i + 1] == "no:cacheprovider":
            i += 2
            continue
        if word == "-k" and i + 1 < len(rest) and _KEYWORD.match(rest[i + 1]):
            i += 2
            continue
        if word.startswith("-"):
            return f"{word} is not one of the pytest options a checker may use"
        if not test_path(word):
            return f"{word} is not under tests/unit, tests/golden or tests/regen (the window tests and the gate are the builder's)"
        paths += 1
        i += 1
    if own_temp and temps != 1:
        return (
            f"a verifier's pytest run names its own temp folder once, {OWN_TEMP_FORM} with n its number from 1 to 3 "
            "(decision 542 (a): the verifiers run at once and a run empties its base temp folder at its start)"
        )
    return None if paths else "a checker's pytest run names its test paths under tests/unit, tests/golden or tests/regen"


def git_command(words: list[str], tool: str) -> str | None:
    """Why a git command is refused, or None when it only reads."""
    rest = words[1:]
    seen = set()
    while rest and rest[0] in GLOBAL_OPTIONS:
        seen.add(rest[0])
        rest = rest[1:]
    if not rest or rest[0] not in READ_COMMANDS:
        return f"git {rest[0] if rest else ''} is not one of the read commands ({', '.join(sorted(READ_COMMANDS))})"
    if rest[0] == "status" and "--no-optional-locks" not in seen:
        return "git status runs as git --no-optional-locks status, so it never locks the index the builder may be using"
    if tool == "Bash" and rest[0] == "grep":
        return "git grep through Bash can be rewritten by Git Bash's path conversion into a program run: use the Grep tool"
    for word in rest[1:]:
        if writing_option(word, rest[0]):
            return f"{word} writes a file or runs a program"
        if tool == "Bash" and word.startswith("-") and not word.startswith("--") and "/" in word:
            return f"{word}: Git Bash's path conversion rewrites such a word before git sees it"
    if rest[0] in TEXTCONV_COMMANDS and "--no-textconv" not in rest[1:]:
        return f"git {rest[0]} runs with --no-textconv, so no text converter runs"
    return None


def decide(payload: dict) -> str | None:
    """The sentence that refuses this tool call, or None to let it through."""
    checker = checker_of(payload)
    if checker is None:
        return None
    tool = str(payload.get("tool_name") or "")
    who = WHO[checker]
    if tool in REFUSED_TOOLS or tool.startswith("mcp__"):
        return f"{who} reads only (decisions 425 and 433): {tool} is refused; the builder edits, runs the gate and drives the window."
    if tool not in SHELLS:
        return None
    command = str((payload.get("tool_input") or {}).get("command") or "").strip()
    if not command:
        return f"{who} runs one plain command at a time: an empty {tool} command is refused."
    if not _PLAIN.match(command):
        return (
            f"{who} runs one command at a time, its words plain (letters, digits, spaces and ._/:=^~+%-\\ only): no ;, &&, ||, |, &, "
            "redirection, backtick, $, quote, bracket, brace, comma or newline (decision 435)."
        )
    words = command.split()
    if any(word.startswith("~") for word in words):
        return f"{who} names paths inside the repository: a word starting with ~ is the home folder."
    head = words[0].lower()
    if head in ("git", "git.exe"):
        why = git_command(words, tool)
    elif len(words) >= 3 and words[1:3] == ["-m", "pytest"] and checker == "investigator":
        # three investigators run at once: their pytest runs would share .pytest_tmp, which a run clears at its start,
        # and contend for the timings a fault turns on (Mr. Hamilton's row 1 on M-R14, S243); the builder runs them
        why = "an investigator runs no tests (three run at once and would share .pytest_tmp and the machine's timings): it reads code and logs, and the builder runs what it asks for"
    elif len(words) >= 3 and words[1:3] == ["-m", "pytest"]:
        why = pytest_command(words, own_temp=checker == "verifier")
    else:
        why = f"{words[0]} is neither a read-only git command nor the venv's pytest on the headless tests"
    return f"{who} reads only (decision 435): {why}." if why else None


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        message = decide(payload)
    except Exception as exc:  # a fault here refuses the call: a checker's write must never go through on it
        print(f"checker_guard: could not read the tool call ({exc}), so it is refused.", file=sys.stderr)
        return 2
    if message:
        print(message, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
