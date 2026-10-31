"""Writes the next session's prompt from the template and the repository's own records (chunk 6 item M-C, decision
137's "describe the outcome": the planner chat no longer drafts a prompt by hand).

    python tools/make_prompt.py [--session S] [--branch B] [--out PATH] [--max-items N]

The template is ``docs/prompt-template.md``; its fields are filled from:

- ``{{HEADER}}``: git and ``gh``: ``origin/main``'s tip, the branch's tip with its subject and its Actions run
  (``gh run list --commit``, the run read, never counted);
- ``{{DECISIONS}}``: the chunk's decisions file (``docs/status/<chunk>-decisions.md``): its last decision number, its
  last S-entry and its last M-entry;
- ``{{ITEMS}}``: ``docs/progress/items.json``'s items with status ``todo`` in file order (the SPEC's order), five at
  most and as many as keep the prompt under ``tools/lint_prompt.py``'s word limit, each with its SPEC section's text
  (the first paragraph under its heading in ``docs/specs/<chunk>.md``);
- ``{{OPEN_POINTS}}``: the "Open points for Dwayne" section of ``docs/progress/handoff.md``, the hand-off note a
  session writes (the state in ten lines or fewer, the items left, the open points, the minors decided, the
  M-entries);
- ``{{SESSION}}``, ``{{SESSION_LOWER}}``, ``{{BRANCH}}``, ``{{SPEC}}``: the next session's name (``--session``, else
  the letter after the last session in ``items.json``), the branch and the SPEC path.

A hand-off note or a template holding a placeholder marker (``tools/verify_report.py``'s list) is refused. The
generated prompt goes to ``docs/research/next-session-prompt.md`` and is linted by ``tools/lint_prompt.py`` with the
same command runner; exit 1 on any FAIL. Standard library plus ``git`` and ``gh``; the runner is injectable.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lint_prompt import MAX_ITEMS, MAX_WORDS, lint, word_count  # noqa: E402
from verify_report import Row, placeholders_in, run_command, table  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
TEMPLATE = Path("docs") / "prompt-template.md"
ITEMS = Path("docs") / "progress" / "items.json"
HANDOFF = Path("docs") / "progress" / "handoff.md"
OUT = Path("docs") / "research" / "next-session-prompt.md"
OPEN_POINTS_HEADING = "Open points for Dwayne"
_HEADING = re.compile(r"^(#+)\s*(.*)")
_DECISION = re.compile(r"^(\d+)\. ")
_S_ENTRY = re.compile(r"^- \*\*S(\d+)\b")
_M_ENTRY = re.compile(r"^- \*\*M(\d+)\b")


class PromptError(Exception):
    """The prompt cannot be written; the message is the sentence printed."""


def section(text: str, title: str) -> list[str]:
    """A markdown section's body lines by heading text (any level), to the next heading of the same or a higher level."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        m = _HEADING.match(line)
        if m and title.lower() in m.group(2).lower():
            level = len(m.group(1))
            end = next((j for j in range(i + 1, len(lines)) if (n := _HEADING.match(lines[j])) and len(n.group(1)) <= level), len(lines))
            return [x for x in lines[i + 1 : end] if x.strip()]
    return []


def spec_text(spec: str, item_id: str) -> str:
    """The item's SPEC paragraph: the first paragraph under its ``### <id>.`` heading, its ``**ITEM id:**`` lead dropped."""
    lines = spec.splitlines()
    start = next((i for i, line in enumerate(lines) if re.match(rf"^###\s+{re.escape(item_id)}\.", line)), None)
    if start is None:
        raise PromptError(f"the SPEC has no section for {item_id} (a heading `### {item_id}. ...`)")
    body = []
    for line in lines[start + 1 :]:
        if line.startswith("#"):
            break
        if line.strip():
            body.append(line.strip())
        elif body:
            break
    text = " ".join(body)
    text = re.sub(rf"^\*\*ITEM {re.escape(item_id)}:\*\*\s*", "", text)
    text = re.sub(rf"^\*\*{re.escape(item_id)}\.\s*[^*]*\*\*\s*", "", text)
    return text


def next_session(items: list[dict]) -> str:
    """The name after the last session that started an item (M1 -> M2, C6 -> C7; a name without a number gets 2)."""
    names = [s for item in items for s in item.get("sessions", [])]
    last = names[-1] if names else "A"
    m = re.match(r"^(.*?)(\d+)$", last.split("-")[0])
    return f"{m.group(1)}{int(m.group(2)) + 1}" if m else f"{last.split('-')[0]}2"


def decisions_line(text: str, path: str) -> str:
    numbers = [int(m.group(1)) for m in map(_DECISION.match, text.splitlines()) if m]
    s_entries = [int(m.group(1)) for m in map(_S_ENTRY.match, text.splitlines()) if m]
    m_entries = [int(m.group(1)) for m in map(_M_ENTRY.match, text.splitlines()) if m]
    if not numbers:
        raise PromptError(f"{path} holds no numbered decision")
    parts = [f"Decisions 1 to {max(numbers)} stand (`{path}`)"]
    if s_entries:
        parts.append(f"S1 to S{max(s_entries)}")
    if m_entries:
        parts.append(f"M1 to M{max(m_entries)}")
    return (
        "DECISIONS. " + ", with the session-settled entries ".join(parts[:2]) + (f" and the method changes {parts[2]}" if len(parts) > 2 else "") + " in force."
    )


def build(repo: Path, runner=run_command, session: str | None = None, branch: str | None = None, max_items: int = MAX_ITEMS) -> tuple[str, list[str]]:
    """The prompt text and the notes (the items taken and left)."""

    def ask(args: list[str]) -> str:
        try:
            return runner(args).strip()
        except Exception as exc:  # noqa: BLE001 - the failure is the sentence
            raise PromptError(f"{' '.join(args)} failed: {exc}") from None

    template_path = repo / TEMPLATE
    if not template_path.is_file():
        raise PromptError(f"{TEMPLATE.as_posix()} is missing")
    template = template_path.read_text(encoding="utf-8")
    found = placeholders_in(template)
    if found:
        raise PromptError(f"{TEMPLATE.as_posix()} holds a placeholder marker ({', '.join(found)}): fix the template first")
    data = json.loads((repo / ITEMS).read_text(encoding="utf-8"))
    todo = [i for i in data["items"] if i.get("status") == "todo"]
    if not todo:
        raise PromptError(f"no item with status todo in {ITEMS.as_posix()}: the planner chat adds the next items first")
    chunk = todo[0]["chunk"]
    spec_path = todo[0].get("spec", f"docs/specs/{chunk}.md").split("#")[0]
    spec = (repo / spec_path).read_text(encoding="utf-8")
    decisions_path = f"docs/status/{chunk}-decisions.md"
    decisions = (repo / decisions_path).read_text(encoding="utf-8")
    handoff_path = repo / HANDOFF
    if not handoff_path.is_file():
        raise PromptError(f"{HANDOFF.as_posix()} is missing: the last session's hand-off note is the prompt's open points")
    handoff = handoff_path.read_text(encoding="utf-8")
    found = placeholders_in(handoff)
    if found:
        raise PromptError(f"{HANDOFF.as_posix()} holds a placeholder marker ({', '.join(found)}): a hand-off note is finished before the prompt is made")
    open_points = section(handoff, OPEN_POINTS_HEADING) or ["- none"]

    branch = branch or ask(["git", "rev-parse", "--abbrev-ref", "HEAD"])
    session = session or next_session(data["items"])
    main_sha = ask(["git", "rev-parse", "origin/main"])[:7]
    head = ask(["git", "rev-parse", "HEAD"])
    subject = ask(["git", "log", "-1", "--format=%s", "HEAD"])
    runs = json.loads(ask(["gh", "run", "list", "--commit", head, "--json", "number,databaseId,status,conclusion"]) or "[]")
    if not runs:
        raise PromptError(f"gh lists no run on {head[:7]}: push the hand-off commit and wait for its run before making the prompt")
    run = runs[0]
    state = "green" if run.get("conclusion") == "success" else (run.get("conclusion") or run.get("status") or "?")
    header = f'[From: tools/make_prompt.py, {date.today().isoformat()} | Step: {chunk}, session {session}: {", ".join(i["id"] for i in todo[:max_items])} | main @ {main_sha}, {branch} @ {head[:7]} ("{subject}"), run {run["number"]} ({run["databaseId"]}) on {head[:7]} {state}]'

    fields = {
        "{{HEADER}}": header,
        "{{SESSION}}": session,
        "{{SESSION_LOWER}}": session.lower(),
        "{{BRANCH}}": branch,
        "{{SPEC}}": spec_path,
        "{{DECISIONS}}": decisions_line(decisions, decisions_path),
        "{{OPEN_POINTS}}": "\n".join(open_points),
    }
    taken: list[dict] = []
    text = ""
    for item in todo[:max_items]:
        candidate = taken + [item]
        lines = [f"ITEM {i['id']}: {spec_text(spec, i['id'])}" for i in candidate]
        filled = template
        for key, value in {**fields, "{{ITEMS}}": "\n".join(lines)}.items():
            filled = filled.replace(key, value)
        if taken and word_count(filled) > MAX_WORDS:
            break
        taken, text = candidate, filled
    left = [i["id"] for i in todo if i not in taken]
    notes = [f"items taken: {', '.join(i['id'] for i in taken)} ({len(taken)} of {len(todo)} todo; {max_items} at most, under {MAX_WORDS} words)"]
    if left:
        notes.append(f"items left for a later prompt: {', '.join(left)}")
    return text, notes


def main(argv: list[str] | None = None, repo: Path = REPO, runner=run_command) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--session", help="the next session's name (default: the one after items.json's last)")
    parser.add_argument("--branch", help="the branch (default: the current one)")
    parser.add_argument("--out", default=str(OUT), help=f"where the prompt is written (default {OUT.as_posix()})")
    parser.add_argument("--max-items", type=int, default=MAX_ITEMS)
    args = parser.parse_args(argv)
    try:
        text, notes = build(repo, runner, args.session, args.branch, min(args.max_items, MAX_ITEMS))
    except PromptError as exc:
        print(f"make_prompt: {exc}")
        return 1
    out = repo / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8", newline="\n")
    for note in notes:
        print(f"make_prompt: {note}")
    rows: list[Row] = lint(text, runner)
    print(table(rows))
    print(f"make_prompt: written to {out.relative_to(repo).as_posix()} ({word_count(text)} words)")
    return 1 if any(not r.ok for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
