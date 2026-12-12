"""Writes the next session's prompt from the template and the repository's own records (chunk 6 item M-C, decision
137's "describe the outcome": the planner chat no longer drafts a prompt by hand).

    python tools/make_prompt.py [--session S] [--branch B] [--out PATH] [--max-items N]

The template is ``docs/prompt-template.md``; its fields are filled from:

- ``{{HEADER}}``: git and ``gh``: ``origin/main``'s tip, the branch's tip with its subject and its green Actions run
  (``gh run list --commit``, the run read, never counted), and the words "plus the closing commit on top of it": the
  prompt is a tracked file that the session's closing (hand-off) commit carries, so it is made right before that
  commit, on a pushed HEAD whose run is green, and the next session's setup checks that HEAD's parent is the header's
  sha and reads the closing commit's own run;
- ``{{DECISIONS}}``: the chunk's decisions file (``docs/status/<chunk>-decisions.md``): its last decision number, its
  last S-entry and its last M-entry; then the planner chat's new decisions (decision 218): those its file
  ``docs/research/planner-decisions.md`` (git-ignored, so a write while a session runs leaves its tree clean) numbers
  above that last number, named when the file holds them as the prompt is made, and in every prompt the sentence that
  has the first docs commit record any it holds above that number and make the edits it lists for them, nothing when
  it holds none, so decisions the planner chat writes after the prompt is made need no edit of it (numbers that do not
  run on from the last one are refused);
- ``{{LAST_DECISION}}``: the standing rules' range ends at the last decision, the planner chat's new ones included
  (decision 218);
- ``{{ITEMS}}``: ``docs/progress/items.json``'s items of one chunk (the branch's own when it has items, else the first
  open item's), those a session left ``in-progress`` first (M4), then those with status ``todo``, each in file order
  (the SPEC's order), five at most and as many as keep the prompt under ``tools/lint_prompt.py``'s word limit, each with
  its SPEC section's text (the first paragraph under its heading in ``docs/specs/<chunk>.md``); with every item of the
  chunk passed and the branch not yet on ``main``, one ``ITEM CLOSE-OUT`` line: the close-out session's own prompt (N3);
  the items of one route at one level only (item M-R1, decision 318, ``tools/routes.py``): the first item's, the prompt
  stopping at the first item of another route or level, and each item's route in ``items.json`` the same as its SPEC
  heading's, or the prompt is refused;
- ``{{ROUTE}}`` (in WHERE YOU RUN) and the header: the route, its model and the level (M-R1): the header gives Dwayne
  the ``/model`` and ``/effort`` commands, WHERE YOU RUN the model and effort the session reads at its start; the
  close-out's prompt is route B's;
- ``{{MERGE}}``: decision 182's merge block in the close-out's prompt, the session that runs the checklist merging
  (decisions 181, 182, 199), and, worded for the case, in a prompt that holds every open item of its chunk: the
  close-out run there once ``tools/items.py list`` shows every item of the chunk passed (the planner chat's edits may
  add some) and the context leaves room (decision 218); in any other prompt the line and the gap after it go (N3, S14);
- ``{{OPEN_POINTS}}``: the "Open points for Dwayne" section of ``docs/progress/handoff.md``, its lines for the planner
  chat left out (they ask nothing of the session; the planner chat's file answers them), the hand-off note a
  session writes with its five headings (State, Items left, Open points for Dwayne, Minors decided, Method changes;
  a note missing one is refused), five lines at most: past five, the first four and a line saying how many more the
  note holds, so the items keep their room (decision 218);
- ``{{SESSION}}``, ``{{SESSION_LOWER}}``, ``{{BRANCH}}``, ``{{SPEC}}``: the next session's name (``--session``, else
  the name after the latest session in ``items.json``: its last family's highest number), the branch and the SPEC path.

A hand-off note or a template holding a placeholder marker (``tools/verify_report.py``'s list) is refused. The header
carries the digest of the body below it (``body <12 hex>``), so ``tools/lint_prompt.py`` fails a prompt edited by hand
(decision 218). The generated prompt goes to ``docs/research/next-session-prompt.md`` and is linted by
``tools/lint_prompt.py`` with the same command runner and the repository; exit 1 on any FAIL. Standard library plus
``git`` and ``gh``; the runner is injectable.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import routes  # noqa: E402
from lint_prompt import MAX_ITEMS, MAX_OPEN_POINTS, MAX_WORDS, PLANNER_FILE, body_digest, lint, numbered, word_count  # noqa: E402
from verify_report import Row, placeholders_in, run_command, table  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
TEMPLATE = Path("docs") / "prompt-template.md"
ITEMS = Path("docs") / "progress" / "items.json"
HANDOFF = Path("docs") / "progress" / "handoff.md"
OUT = Path("docs") / "research" / "next-session-prompt.md"
OPEN_POINTS_HEADING = "Open points for Dwayne"
_HEADING = re.compile(r"^(#+)\s*(.*)")
_S_ENTRY = re.compile(r"^- \*\*S(\d+)\b")
_M_ENTRY = re.compile(r"^- \*\*M(\d+)\b")


HANDOFF_SECTIONS = ("State", "Items left", OPEN_POINTS_HEADING, "Minors decided", "Method changes")
CLOSE_OUT = "CLOSE-OUT"
CLOSE_OUT_TEXT = "this session builds nothing and starts no item; it runs the close-out the MERGE section says."
MERGE_LINE = "{{MERGE}}\n\n"
ROUTE_FIELD = "{{ROUTE}}"  # item M-R1: WHERE YOU RUN names the route's model and effort
# Decision 247 (M3): the session's report, as verify_report.py passed it, rides in the closing commit at this path
COMMITTED_REPORT = "docs/progress/reports/session-{{SESSION_LOWER}}-report.md"
# Item M-R31's amendment (j), decisions 576 and 577: every setup checks git's own hooks, a STOP for Dwayne when unset
HOOKS_CHECK = "`python tools/public_guard.py hooks check`"
# Decisions 181 and 182, and the push gate's rule for main; the commands are the ones session AP1's merge ran.
MERGE_BLOCK = (
    "MERGE (decision 182). Every item of {chunk} has passed. Run the chunk's whole hands-on script and "
    "`python tools/handson_check.py --all` by real input, every view read (decision 181), and the deep steps by event (decision 333): "
    "`python tools/nightly.py --only mutation,property,random,fuzz --since main`, each step's result in your report, a survivor or a "
    "failure a finding fixed test first; then the hand-off above, but this hand-off "
    "makes no prompt: the merge comes after it and the next prompt is the planner chat's. With every step PASS and the closing commit's "
    "run green: `git checkout main`, `git pull --ff-only`, `git merge --ff-only {branch}`, "
    "`git push origin <the closing commit's full sha>:refs/heads/main`, then `main`'s own run green, read with "
    "`python tools/run_count.py <its id>`, in your report; no merge commit, no rebase. Any FAIL: no merge, the defect becomes an item, "
    "and that hand-off makes the next prompt. Stop only after this."
)
# Decision 218: the prompt that holds a chunk's last open items carries the block too, worded for the case.
MERGE_BLOCK_LAST = (
    "MERGE (decision 182). This prompt holds every open item of {chunk} as it was made. Once `python tools/items.py list` shows every "
    "item of {chunk} passed (the planner chat's edits may add some) and your context leaves room (decision 155), run the close-out here: the chunk's whole hands-on script and `python tools/handson_check.py --all` by real input, "
    "every view read (decision 181), and the deep steps by event (decision 333): `python tools/nightly.py --only mutation,property,random,fuzz --since main`, "
    "each step's result in your report, a survivor or a failure a finding fixed test first; then the hand-off above, which makes no prompt. "
    "With every step PASS and the closing commit's run green: "
    "`git checkout main`, `git pull --ff-only`, `git merge --ff-only {branch}`, `git push origin <the closing commit's full sha>:refs/heads/main`, "
    "then `main`'s own run green, read with `python tools/run_count.py <its id>`, in your report; no merge commit, no rebase. "
    "Any FAIL: no merge, the defect becomes an item, and that hand-off makes the next prompt. No room, or an item still open: hand "
    "off as usual, and the next prompt is the close-out's or holds what is left."
)


class PromptError(Exception):
    """The prompt cannot be written; the message is the sentence printed."""


def read(repo: Path, rel: Path | str) -> str:
    path = repo / rel
    if not path.is_file():
        raise PromptError(f"{Path(rel).as_posix()} is missing")
    return path.read_text(encoding="utf-8")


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


def _session_parts(name: str) -> tuple[str, int]:
    """A session name's family and number ("PP15-step0" -> ("PP", 15)); a name without a number counts as 1."""
    m = re.match(r"^(.*?)(\d+)$", name.split("-")[0])
    return (m.group(1), int(m.group(2))) if m else (name.split("-")[0], 1)


def next_session(items: list[dict]) -> str:
    """The name after the latest session that started an item (M1 -> M2, C6 -> C7; a name without a number gets 2):
    the family that appears last in the list (the families follow the chunks' order), and the highest number in it, never
    the list's last item's, since an item reopened or open again stands where its SPEC puts it (PP15's hand-off named
    the next session PP14 from M-R4's PP13)."""
    parts = [_session_parts(s) for item in items for s in item.get("sessions", [])]
    if not parts:
        return "A2"
    family = list(dict.fromkeys(f for f, _ in parts))[-1]
    return f"{family}{max(n for f, n in parts if f == family) + 1}"


def capped(points: list[str]) -> list[str]:
    """The open points, five lines at most: past five, the first four and a line saying how many more there are."""
    if len(points) <= MAX_OPEN_POINTS:
        return points
    more = len(points) - (MAX_OPEN_POINTS - 1)
    return points[: MAX_OPEN_POINTS - 1] + [f'- {more} more line(s) under "{OPEN_POINTS_HEADING}" in `{HANDOFF.as_posix()}`.']


def planner_decisions(repo: Path, last: int) -> list[int]:
    """The planner chat's new decisions: those its file numbers above the decisions file's last, running on from it."""
    path = repo / PLANNER_FILE
    if not path.is_file():
        return []
    new = sorted({n for n in numbered(path.read_text(encoding="utf-8")) if n > last})
    if new and new != list(range(last + 1, new[-1] + 1)):
        raise PromptError(
            f"{PLANNER_FILE} numbers decisions {', '.join(map(str, new))} after {last}: they run on from {last + 1} with no gap, so the planner chat fixes the file first"
        )
    return new


def planner_sentence(last: int, new: list[int], path: str) -> str:
    """The DECISIONS line's second half: the planner chat's file read at setup, whatever it holds when the prompt is made;
    only its decisions above the last recorded one are new, so a file already recorded asks for nothing again."""
    held = (
        ("holds " + (f"decision {new[0]}" if len(new) == 1 else f"decisions {new[0]} to {new[-1]}") + " as this prompt is made") if new else "when it is there"
    )
    return (
        f"New decisions: the planner chat's `{PLANNER_FILE}` (git-ignored), {held}. Your first docs commit records each it numbers above "
        f'{last} verbatim in `{path}` ("Decisions 1 to <the last> stand.") and makes the edits it lists for them; nothing above {last}, '
        f"nothing to do. Then take the items in `{ITEMS.as_posix()}`'s order, an item left in progress first."
    )


def decisions_line(text: str, path: str, new: list[int] | None = None) -> str:
    numbers = numbered(text)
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
        "DECISIONS. "
        + ", with the session-settled entries ".join(parts[:2])
        + (f" and the method changes {parts[2]}" if len(parts) > 2 else "")
        + " in force. "
        + planner_sentence(max(numbers), new or [], path)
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
    if MERGE_LINE not in template:
        raise PromptError(f"{TEMPLATE.as_posix()} has no {{{{MERGE}}}} line with a gap after it: the close-out's prompt would lose decision 182's merge block")
    if COMMITTED_REPORT not in template:
        raise PromptError(f"{TEMPLATE.as_posix()} names no `{COMMITTED_REPORT}`: the closing commit would not carry the session's report (decision 247)")
    if "SETUP" not in template or HOOKS_CHECK not in template.split("SETUP", 1)[1].split("\n", 1)[0]:
        raise PromptError(f"{TEMPLATE.as_posix()}'s SETUP does not name {HOOKS_CHECK}: the session would start without checking git's own hooks (decision 577)")
    if ROUTE_FIELD not in template:
        raise PromptError(f"{TEMPLATE.as_posix()} has no {ROUTE_FIELD} in WHERE YOU RUN: the session would not know its model and effort (item M-R1, decision 318)")
    data = json.loads(read(repo, ITEMS))
    branch = branch or ask(["git", "rev-parse", "--abbrev-ref", "HEAD"])
    # an item a session left in progress comes first, then the todo items in file order (M4: session M4 stopped inside X4)
    todo = [i for i in data["items"] if i.get("status") == "in-progress"] + [i for i in data["items"] if i.get("status") == "todo"]
    # One branch a chunk: its own items first, so a chunk closes before the next one starts and a prompt never crosses a merge
    chunk = branch if any(i["chunk"] == branch for i in data["items"]) or not todo else todo[0]["chunk"]
    todo = [i for i in todo if i["chunk"] == chunk]
    mine = [i for i in data["items"] if i["chunk"] == chunk]
    closing = not todo  # every item of the chunk passed: the close-out's own prompt
    if closing and (not mine or any(i.get("status") != "passed" for i in mine) or ask(["git", "rev-list", "--count", "origin/main..HEAD"]) == "0"):
        raise PromptError(f"no item with status todo in {ITEMS.as_posix()}: the planner chat adds the next items first")
    specs = {i["id"]: i.get("spec", f"docs/specs/{chunk}.md").split("#")[0] for i in todo}
    spec_texts = {path: read(repo, Path(path)) for path in set(specs.values())}
    levels: dict[str, tuple[str, str]] = {}  # item M-R1: each item's route and level, its SPEC heading naming the same route
    for item in todo:
        try:
            levels[item["id"]] = (routes.item_route(item), routes.item_effort(item))
        except routes.RouteError as exc:
            raise PromptError(str(exc)) from None
        named = routes.spec_route(spec_texts[specs[item["id"]]], item["id"])
        if named is not None and named != levels[item["id"]][0]:
            raise PromptError(
                f"{item['id']} is route {levels[item['id']][0]} in {ITEMS.as_posix()} and route {named} in its SPEC heading: the planner chat makes them one (decision 318)"
            )
    route, effort = levels[todo[0]["id"]] if todo else (routes.DEFAULT, routes.ROUTES[routes.DEFAULT].effort)
    reason = todo[0].get("effort_reason") if todo else None
    spec_path = specs[todo[0]["id"]] if todo else mine[-1].get("spec", f"docs/specs/{chunk}.md").split("#")[0]
    decisions_path = f"docs/status/{chunk}-decisions.md"
    decisions = read(repo, Path(decisions_path))
    handoff_path = repo / HANDOFF
    if not handoff_path.is_file():
        raise PromptError(f"{HANDOFF.as_posix()} is missing: the last session's hand-off note is the prompt's open points")
    handoff = handoff_path.read_text(encoding="utf-8")
    found = placeholders_in(handoff)
    if found:
        raise PromptError(f"{HANDOFF.as_posix()} holds a placeholder marker ({', '.join(found)}): a hand-off note is finished before the prompt is made")
    missing = [h for h in HANDOFF_SECTIONS if not re.search(rf"^#+\s*{re.escape(h)}\s*$", handoff, re.MULTILINE | re.IGNORECASE)]
    if missing:
        raise PromptError(
            f"{HANDOFF.as_posix()} lacks the section(s) {', '.join(missing)}: the note has five sections, one per heading, so the prompt carries the open points as written"
        )
    points = [line for line in section(handoff, OPEN_POINTS_HEADING) if not line.startswith("- For the planner chat")]
    open_points = capped(points or ["- none"])
    last = max(numbered(decisions), default=0)
    new = planner_decisions(repo, last)

    session = session or next_session(data["items"])
    main_sha = ask(["git", "rev-parse", "origin/main"])[:7]
    head = ask(["git", "rev-parse", "HEAD"])
    subject = ask(["git", "log", "-1", "--format=%s", "HEAD"])
    runs = json.loads(ask(["gh", "run", "list", "--commit", head, "--workflow", "tests.yml", "--json", "number,databaseId,status,conclusion"]) or "[]")  # never a digest run (decision 235)
    if not runs:
        raise PromptError(
            f"gh lists no run on {head[:7]}: the prompt is made on a pushed commit whose run is green, right before the closing commit that carries it"
        )
    run = runs[0]
    if run.get("conclusion") != "success":
        raise PromptError(
            f"run {run.get('number')} on {head[:7]} is {run.get('conclusion') or run.get('status')}, not green: wait for it, or fix it, before making the prompt"
        )

    fields = {
        "{{SESSION}}": session,
        "{{SESSION_LOWER}}": session.lower(),
        "{{BRANCH}}": branch,
        "{{SPEC}}": spec_path,
        "{{DECISIONS}}": decisions_line(decisions, decisions_path, new),
        "{{LAST_DECISION}}": str(max([last, *new])),
        "{{OPEN_POINTS}}": "\n".join(open_points),
        ROUTE_FIELD: routes.where_words(route, effort, reason),
    }

    open_ids = {i["id"] for i in mine if i.get("status") != "passed"}

    def filled_with(items: list[dict]) -> str:
        lines = [f"ITEM {i['id']}: {spec_text(spec_texts[specs[i['id']]], i['id'])}" for i in items] or [f"ITEM {CLOSE_OUT}: {CLOSE_OUT_TEXT}"]
        if closing:
            merge = MERGE_BLOCK.format(chunk=chunk, branch=branch) + "\n\n"
        elif open_ids <= {i["id"] for i in items}:  # every open item of the chunk is here (decision 218)
            merge = MERGE_BLOCK_LAST.format(chunk=chunk, branch=branch) + "\n\n"
        else:
            merge = ""
        filled = template.replace(MERGE_LINE, merge)
        for key, value in {**fields, "{{ITEMS}}": "\n".join(lines)}.items():
            filled = filled.replace(key, value)
        # The prompt is a tracked file the closing commit carries, so the header describes the state the next session
        # sees: that commit on top of HEAD as it is now, with HEAD's run; the closing commit's own run is read at setup.
        # The body's digest goes in it, so a hand edit fails the linter (decision 218).
        header = (
            f"[From: tools/make_prompt.py, {date.today().isoformat()}, body {body_digest(filled)} | Step: {chunk}, session {session}: "
            f"{', '.join(i['id'] for i in items) or CLOSE_OUT} | {routes.header_part(route, effort)} | "
            f'main @ {main_sha}, {branch} @ {head[:7]} ("{subject}", run {run["number"]} ({run["databaseId"]}) on {head[:7]} green) '
            f"plus the closing commit on top of it, which carries this prompt and whose own run the setup reads]"
        )
        return filled.replace("{{HEADER}}", header)

    taken: list[dict] = []
    text = filled_with([]) if closing else ""
    stopped = ""
    for item in todo[:max_items]:
        if levels[item["id"]] != (route, effort):  # a prompt holds one route at one level (item M-R1, decision 318)
            stopped = f" ({item['id']} is route {levels[item['id']][0]} at {levels[item['id']][1]}: a prompt holds one route at one level)"
            break
        candidate = taken + [item]
        filled = filled_with(candidate)
        if taken and word_count(filled) >= MAX_WORDS:
            break
        taken, text = candidate, filled
    left = [i["id"] for i in todo if i not in taken]
    if closing:
        return text, [f"no build item is left in {chunk}: the close-out's prompt, with decision 182's merge block"]
    notes = [f"items taken: {', '.join(i['id'] for i in taken)} ({len(taken)} of {len(todo)} todo; {max_items} at most, under {MAX_WORDS} words)"]
    if left:
        notes.append(f"items left for a later prompt: {', '.join(left)}{stopped}")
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
    out = Path(args.out) if Path(args.out).is_absolute() else repo / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8", newline="\n")
    for note in notes:
        print(f"make_prompt: {note}")
    rows: list[Row] = lint(text, runner, repo)
    print(table(rows))
    print(f"make_prompt: written to {out.as_posix()} ({word_count(text)} words)")
    return 1 if any(not r.ok for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
