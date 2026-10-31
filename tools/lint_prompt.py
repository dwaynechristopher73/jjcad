"""Checks a next session's prompt before it is handed on (chunk 6 item B6, ``docs/research/build-method.md``
section 5; it replaces the planner chat's per-prompt GO or HOLD, decision 110).

    python tools/lint_prompt.py <prompt.md>

One row per check, PASS or FAIL, and exit 1 on any FAIL:

- the header: the first line starts ``[From:``; ``main @ <commit>`` is ``origin/main``'s tip; any other
  ``<branch> @ <commit>`` is on ``origin/<branch>``; every ``run N (id)`` it names matches ``gh``, and so does the
  commit after ``on``;
- the WHERE YOU RUN guard: its section is there with its five commands (``pwd``,
  ``platform.platform()``, ``git remote -v``, ``git worktree list``, and ``tools/stream.py where``, which accepts the
  main checkout and the worktrees ``docs/streams.md`` registers, chunk 6 item B11);
- the END line is exact and last;
- a ``BUILD ITEMS`` section with one ``ITEM <id>:`` line per build item, one to five of them;
- no "idle" session (the word never appears);
- decisions 100 and 101 named in the STANDING RULES section;
- no placeholder marker (``tools/verify_report.py``'s list);
- under 1,200 words (chunk 6 item M-C: a prompt describes the outcome; the rules live in CLAUDE.md).

Standard library plus ``git`` and ``gh``; the command runner is injectable for the tests.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from verify_report import Row, placeholders_in, run_command, table  # noqa: E402

END_LINE = "END OF PROMPT. If this line did not reach you, STOP."
GUARD_COMMANDS = ("pwd", "platform.platform()", "git remote -v", "git worktree list", "tools/stream.py where")
MAX_ITEMS = 5
MAX_WORDS = 1200
_SECTION = re.compile(r"^(?!ITEM )([A-Z][A-Z0-9 -]{3,}?)(?:[.:(]|\s*$)")


def word_count(text: str) -> int:
    return len(text.split())


def sections(text: str) -> dict[str, str]:
    """The prompt's sections by their capitalised heading (``WHERE YOU RUN``, ``STANDING RULES``, ...)."""
    found: dict[str, list[str]] = {}
    current = None
    for line in text.splitlines():
        match = _SECTION.match(line)
        if match:
            current = match.group(1).strip()
            found.setdefault(current, [])
        if current:
            found[current].append(line)
    return {name: "\n".join(lines) for name, lines in found.items()}


def decisions_named(text: str) -> set[int]:
    """Every decision number a text names: "decision 100", "decisions 99 to 101", "decisions 100 and 101"."""
    named = {int(n) for n in re.findall(r"\bdecision (\d+)\b", text)}
    for first, last in re.findall(r"\bdecisions (\d+) to (\d+)\b", text):
        named.update(range(int(first), int(last) + 1))
    for first, second in re.findall(r"\bdecisions (\d+) and (\d+)\b", text):
        named.update((int(first), int(second)))
    return named


def lint(text: str, runner=run_command) -> list[Row]:
    rows: list[Row] = []

    def ask(args: list[str]) -> str | None:
        try:
            return runner(args).strip()
        except Exception:
            return None

    lines = [line for line in text.splitlines() if line.strip()]
    header = lines[0] if lines else ""
    rows.append(Row("header starts with [From:", header.startswith("[From:"), header[:80]))
    for branch, sha in re.findall(r"([\w./-]+) @ ([0-9a-f]{7,40})\b", header):
        if branch == "main":
            tip = ask(["git", "rev-parse", "origin/main"]) or ""
            rows.append(Row(f"main @ {sha}", tip.startswith(sha), f"origin/main is {tip[:7] or '?'}"))
        else:
            on = ask(["git", "merge-base", "--is-ancestor", sha, f"origin/{branch}"]) is not None
            rows.append(Row(f"{branch} @ {sha}", on, f"on origin/{branch}" if on else f"not on origin/{branch}"))
    for number, run_id, sha in re.findall(r"\brun (\d+) \((\d+)\)(?: on ([0-9a-f]{7,40}))?", header):
        raw = ask(["gh", "run", "view", run_id, "--json", "number,headSha"])
        info = json.loads(raw) if raw else {}
        good = str(info.get("number")) == number and (not sha or str(info.get("headSha", "")).startswith(sha))
        rows.append(Row(f"run {number} ({run_id})" + (f" on {sha}" if sha else ""), good, f"gh: run {info.get('number', '?')} on {str(info.get('headSha', '?'))[:7]}"))
    parts = sections(text)
    guard = parts.get("WHERE YOU RUN", "")
    missing = [c for c in GUARD_COMMANDS if c not in guard]
    rows.append(Row("WHERE YOU RUN guard with its five commands", bool(guard) and not missing, "missing: " + ", ".join(missing) if guard and missing else ("no WHERE YOU RUN section" if not guard else "all five")))
    rows.append(Row("END line exact and last", bool(lines) and lines[-1].strip() == END_LINE, lines[-1][:80] if lines else "empty"))
    items = re.findall(r"^ITEM [\w.-]+:", parts.get("BUILD ITEMS", ""), re.MULTILINE)
    if not items:
        items = re.findall(r"^ITEM [\w.-]+:", text, re.MULTILINE) if "BUILD ITEMS" in parts else []
    rows.append(Row(f"BUILD ITEMS with 1 to {MAX_ITEMS} ITEM lines", "BUILD ITEMS" in parts and 1 <= len(items) <= MAX_ITEMS, f"{len(items)} ITEM line(s)" if "BUILD ITEMS" in parts else "no BUILD ITEMS section"))
    idle = re.findall(r"[^.\n]*\bidle\b[^.\n]*", text, re.IGNORECASE)
    rows.append(Row("no idle session", not idle, idle[0].strip()[:80] if idle else "the word never appears"))
    rules = parts.get("STANDING RULES", "")
    named = sorted(decisions_named(rules) & {100, 101})
    rows.append(Row("decisions 100 and 101 in the STANDING RULES", named == [100, 101], f"named: {', '.join(map(str, named)) or 'neither'}" if rules else "no STANDING RULES section"))
    found = placeholders_in(text)
    rows.append(Row("no placeholder", not found, ", ".join(found) or "none"))
    words = word_count(text)
    rows.append(Row(f"under {MAX_WORDS} words", words < MAX_WORDS, f"{words} words"))
    return rows


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__)
        return 2
    rows = lint(Path(argv[0]).read_text(encoding="utf-8"))
    print(table(rows))
    return 1 if any(not r.ok for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
