"""Checks a next session's prompt before it is handed on (chunk 6 item B6, ``docs/research/build-method.md``
section 5; it replaces the planner chat's per-prompt GO or HOLD, decision 110).

    python tools/lint_prompt.py <prompt.md>

One row per check, PASS or FAIL, and exit 1 on any FAIL:

- decision 537's opt-in line, word for word, is the first line (``OPT_IN``, item M-R13);
- the header: the second line starts ``[From:``; ``main @ <commit>`` is ``origin/main``'s tip; any other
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
- under 1,200 words (chunk 6 item M-C: a prompt describes the outcome; the rules live in CLAUDE.md);
- every ``gh run list`` it names reads ``--workflow tests.yml`` (decision 235: a digest run is never a sha's run);
- the idle-input check in the STANDING RULES (decision 218 carried the 30-second warning there; decision 215 and item
  M-H made it the idle-input check: a real-input run or full gate starts once 5 minutes pass with no input);
- the OPEN POINTS at most five lines, after the BUILD ITEMS (decision 218), and in a generated prompt the section there;
- a prompt ``tools/make_prompt.py`` wrote: its body matches the digest in its header, so a hand edit fails (decision
  218: after M-F no generated prompt is edited by hand).

With the repository (``lint(text, runner, repo)``, as ``main`` and ``tools/make_prompt.py`` call it) and a header that
names its chunk (``Step: <chunk>, session``), three more against the records (decision 218):

- the STANDING RULES reach the last decision: the chunk's decisions file's, or the planner chat's file's above it;
- the DECISIONS name the planner chat's file (``docs/research/planner-decisions.md``) and the number its new decisions
  run on from;
- decision 182's MERGE block exactly when the prompt holds every open item of the chunk (or is the close-out's).

With the repository and its ``docs/progress/items.json``, two more for the routes (item M-R1, decision 318,
``tools/routes.py``), whatever the header:

- the BUILD ITEMS of one route at one level, each item's route and level read from its entry (a hand-mixed prompt
  fails);
- in a generated prompt, or one whose header names a route (``| Route F: /model ..., /effort ... |``): the header's
  route, model and effort are the items' (route B's for the close-out), and WHERE YOU RUN names the same model and
  effort; the header lies outside the body's digest, so this row is what catches a header edited by hand.

These read the records as they are, so they hold when the prompt is made (``tools/make_prompt.py`` runs them then); once
the next session records decisions or passes items, a later run against the same prompt reads FAIL by design.

Standard library plus ``git`` and ``gh``; the command runner is injectable for the tests.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import routes  # noqa: E402
from verify_report import Row, placeholders_in, run_command, table  # noqa: E402

END_LINE = "END OF PROMPT. If this line did not reach you, STOP."
GUARD_COMMANDS = ("pwd", "platform.platform()", "git remote -v", "git worktree list", "tools/stream.py where")
MAX_ITEMS = 5
MAX_WORDS = 1200
MAX_OPEN_POINTS = 5
PLANNER_FILE = "docs/research/planner-decisions.md"
IDLE_CHECK = "5 minutes pass with no mouse or keyboard input"  # decision 215's line (item M-H), the 30-second warning's successor
_SECTION = re.compile(r"^(?!ITEM )([A-Z][A-Z0-9 -]{3,}?)(?:[.:(]|\s*$)")
_DIGEST = re.compile(r"\bbody ([0-9a-f]{12})\b")
_CHUNK = re.compile(r"\| Step: ([\w.-]+), session ")
_LIST = re.compile(r"\bdecisions? (\d+(?: to \d+)?(?:(?:,| and|, and) \d+(?: to \d+)?)*)", re.IGNORECASE)
_NUMBERED = re.compile(r"^(\d+)\. ")
GENERATED = "[From: tools/make_prompt.py"
# Decision 537: Dwayne's opt-in for the Workflow tool is each made prompt's first line, word for word, and the
# ``[From:`` header its second (decision 541 (g), item M-R13); the body's digest leaves out both.
OPT_IN = "Dwayne: I opt in to the Workflow tool in this session for item-check and fault-hunt."
HEADER_LINE = 1


def header_of(text: str) -> str:
    """The prompt's header: its second line, below decision 537's opt-in line (decision 541 (g))."""
    lines = text.splitlines()
    return lines[HEADER_LINE] if len(lines) > HEADER_LINE else ""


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
    """Every decision number a text names: "decision 100", "decisions 99 to 101", "decisions 100 and 101", and a list
    such as "decisions 99 to 101, 137 to 144, 155 and 179 to 229" (M-F)."""
    named: set[int] = set()
    for match in _LIST.finditer(text):
        for part in re.split(r",\s*(?:and\s+)?|\s+and\s+", match.group(1)):
            first, _, last = part.partition(" to ")
            named.update(range(int(first), int(last or first) + 1))
    return named


def numbered(text: str) -> list[int]:
    """The numbers of a file's numbered decisions (a line ``210. ...``)."""
    return [int(m.group(1)) for m in map(_NUMBERED.match, text.splitlines()) if m]


def body_digest(text: str) -> str:
    """The digest of a prompt below its opt-in and header lines (decision 541 (g)), its lines' trailing space and the
    file's newlines left out."""
    body = "\n".join(line.rstrip() for line in text.splitlines()[HEADER_LINE + 1 :]).strip()
    return hashlib.sha256(body.encode("utf-8")).hexdigest()[:12]


def item_ids(text: str) -> list[str]:
    return re.findall(r"^ITEM ([\w.-]+):", text, re.MULTILINE)


def record_rows(text: str, parts: dict[str, str], repo: Path) -> list[Row]:
    """Decision 218's checks against the repository's records, for a prompt whose header names its chunk."""
    header = header_of(text)
    m = _CHUNK.search(header)
    if not m:
        return []
    chunk = m.group(1)
    rows: list[Row] = []
    decisions_path = repo / "docs" / "status" / f"{chunk}-decisions.md"
    numbers = numbered(decisions_path.read_text(encoding="utf-8")) if decisions_path.is_file() else []
    last = max(numbers, default=0)
    rules = decisions_named(parts.get("STANDING RULES", ""))
    planner = repo / PLANNER_FILE
    newest = max([last, *(n for n in (numbered(planner.read_text(encoding="utf-8")) if planner.is_file() else []) if n > last)])
    rows.append(
        Row(
            f"STANDING RULES reach decision {newest}",
            bool(numbers) and newest in rules,
            f"the last decision is {newest}" if numbers else f"no {decisions_path.name}",
        )
    )
    decisions = parts.get("DECISIONS", "")
    named = f"`{PLANNER_FILE}`" in decisions and f"above {last}" in decisions
    rows.append(Row(f"DECISIONS name the planner chat's file above {last}", named, "named" if named else f"no `{PLANNER_FILE}` with 'above {last}'"))
    items_path = repo / "docs" / "progress" / "items.json"
    if items_path.is_file():
        data = json.loads(items_path.read_text(encoding="utf-8"))
        open_ids = {i["id"] for i in data.get("items", []) if i.get("chunk") == chunk and i.get("status") != "passed"}
        ids = set(item_ids(parts.get("BUILD ITEMS", "")))
        wanted = "CLOSE-OUT" in ids or bool(open_ids and open_ids <= ids)
        has = "MERGE" in parts
        detail = f"{'the chunk' if wanted else 'not the chunk'}'s last open items; block {'there' if has else 'absent'}"
        rows.append(Row("MERGE block exactly with the chunk's last open items", wanted == has, detail))
    return rows


ROUTE_ROW = "BUILD ITEMS of one route"
HEADER_ROUTE_ROW = "the header's route, model and effort are the items' and WHERE YOU RUN's"


def route_rows(text: str, parts: dict[str, str], repo: Path) -> list[Row]:
    """Item M-R1's checks: the items of one route at one level, and the header and WHERE YOU RUN naming that route's
    model and effort (decision 318)."""
    items_path = repo / "docs" / "progress" / "items.json"
    if not items_path.is_file():
        return []
    by_id = {item["id"]: item for item in json.loads(items_path.read_text(encoding="utf-8")).get("items", [])}
    ids = [i for i in item_ids(parts.get("BUILD ITEMS", "")) if i in by_id]
    levels: dict[str, tuple[str, str]] = {}
    problems: list[str] = []
    for item_id in ids:
        try:
            levels[item_id] = (routes.item_route(by_id[item_id]), routes.item_effort(by_id[item_id]))
        except routes.RouteError as exc:
            problems.append(str(exc))
    kinds = sorted(set(levels.values()))
    rows: list[Row] = []
    if ids:
        listed = "; ".join(f"route {r} at {e}: {', '.join(i for i in ids if levels.get(i) == (r, e))}" for r, e in kinds)
        rows.append(Row(ROUTE_ROW, len(kinds) == 1 and not problems, problems[0] if problems else listed))
    header = header_of(text)
    found = routes.HEADER_ROUTE.search(header)
    if header.startswith(GENERATED) or found:
        want = kinds[0] if len(kinds) == 1 else (None if ids else (routes.DEFAULT, routes.ROUTES[routes.DEFAULT].effort))
        guard = parts.get("WHERE YOU RUN", "")
        if problems:
            rows.append(Row(HEADER_ROUTE_ROW, False, f"an item's route or level is refused: {problems[0]}"))
        elif want is None:
            rows.append(Row(HEADER_ROUTE_ROW, False, "the items are of more than one route or level"))
        elif len(routes.HEADER_ROUTE.findall(header)) > 1:  # the first is the one read: a second, added by hand, would pass unread
            rows.append(Row(HEADER_ROUTE_ROW, False, f"the header names {len(routes.HEADER_ROUTE.findall(header))} routes; it names one"))
        else:
            route, effort = want
            model = routes.ROUTES[route].model
            said = f"`{model}`) at effort {effort}" in guard
            same = bool(found) and (found["route"], found["model"], found["effort"]) == (route, model, effort)
            named = f"header: {found.group(0).strip('| ')}" if found else "no route in the header"
            rows.append(Row(HEADER_ROUTE_ROW, same and said, f"the items: route {route}, {model} at {effort}; {named}; WHERE YOU RUN {'names' if said else 'does not name'} them"))
    return rows


def lint(text: str, runner=run_command, repo: Path | None = None) -> list[Row]:
    rows: list[Row] = []

    def ask(args: list[str]) -> str | None:
        try:
            return runner(args).strip()
        except Exception:
            return None

    lines = [line for line in text.splitlines() if line.strip()]
    first = text.splitlines()[0] if text else ""
    rows.append(Row("first line is decision 537's opt-in", first == OPT_IN, first[:80]))
    header = header_of(text)
    rows.append(Row("header on line 2 starts with [From:", header.startswith("[From:"), header[:80]))
    for branch, sha in re.findall(r"([\w./-]+) @ ([0-9a-f]{7,40})\b", header):
        if branch == "main":
            tip = ask(["git", "rev-parse", "origin/main"]) or ""
            rows.append(Row(f"main @ {sha}", tip.startswith(sha), f"origin/main is {tip[:7] or '?'}"))
        else:
            on = ask(["git", "merge-base", "--is-ancestor", sha, f"origin/{branch}"]) is not None
            rows.append(Row(f"{branch} @ {sha}", on, f"on origin/{branch}" if on else f"not on origin/{branch}"))
    for number, run_id, sha in re.findall(r"\brun (\d+) \((\d+)\)(?: on ([0-9a-f]{7,40}))?", header):
        raw = ask(["gh", "run", "view", run_id, "--json", "number,headSha,workflowName"])
        info = json.loads(raw) if raw else {}
        tests = info.get("workflowName") == "tests"  # a digest run never counts as a sha's run (decision 235)
        good = tests and str(info.get("number")) == number and (not sha or str(info.get("headSha", "")).startswith(sha))
        rows.append(
            Row(
                f"run {number} ({run_id})" + (f" on {sha}" if sha else ""),
                good,
                f"gh: run {info.get('number', '?')} on {str(info.get('headSha', '?'))[:7]}"
                + ("" if tests else f", a run of the {info.get('workflowName', '?')} workflow, not tests"),
            )
        )
    parts = sections(text)
    guard = parts.get("WHERE YOU RUN", "")
    missing = [c for c in GUARD_COMMANDS if c not in guard]
    rows.append(
        Row(
            "WHERE YOU RUN guard with its five commands",
            bool(guard) and not missing,
            "missing: " + ", ".join(missing) if guard and missing else ("no WHERE YOU RUN section" if not guard else "all five"),
        )
    )
    rows.append(Row("END line exact and last", bool(lines) and lines[-1].strip() == END_LINE, lines[-1][:80] if lines else "empty"))
    items = re.findall(r"^ITEM [\w.-]+:", parts.get("BUILD ITEMS", ""), re.MULTILINE)
    if not items:
        items = re.findall(r"^ITEM [\w.-]+:", text, re.MULTILINE) if "BUILD ITEMS" in parts else []
    rows.append(
        Row(
            f"BUILD ITEMS with 1 to {MAX_ITEMS} ITEM lines",
            "BUILD ITEMS" in parts and 1 <= len(items) <= MAX_ITEMS,
            f"{len(items)} ITEM line(s)" if "BUILD ITEMS" in parts else "no BUILD ITEMS section",
        )
    )
    # decision 215's idle-input check (the 30-second warning's successor) is not an idle session
    # read below the header: the header quotes commit subjects word for word, provenance and no instruction (M5)
    body = "\n".join(lines[HEADER_LINE + 1 :])
    idle = re.findall(r"[^.\n]*\bidle\b(?![- ]input)[^.\n]*", body, re.IGNORECASE)
    rows.append(Row("no idle session", not idle, idle[0].strip()[:80] if idle else "the word never appears"))
    rules = parts.get("STANDING RULES", "")
    named = sorted(decisions_named(rules) & {100, 101})
    rows.append(
        Row(
            "decisions 100 and 101 in the STANDING RULES",
            named == [100, 101],
            f"named: {', '.join(map(str, named)) or 'neither'}" if rules else "no STANDING RULES section",
        )
    )
    found = placeholders_in(text)
    rows.append(Row("no placeholder", not found, ", ".join(found) or "none"))
    words = word_count(text)
    rows.append(Row(f"under {MAX_WORDS} words", words < MAX_WORDS, f"{words} words"))
    rows.append(Row("the idle-input check in the STANDING RULES", IDLE_CHECK in rules, "there" if IDLE_CHECK in rules else f"no '{IDLE_CHECK}'"))
    lists = re.findall(r"gh run list[^`\n]*", text)  # decision 235: a digest run is never a sha's run (M-I's review)
    bare = [found for found in lists if "--workflow tests.yml" not in found]
    rows.append(Row("every gh run list reads the tests workflow", not bare, bare[0][:80] if bare else f"{len(lists)} named, each with --workflow tests.yml"))
    points = parts.get("OPEN POINTS")
    if points is None:  # a hand-written prompt may have none; a generated one always has it
        rows.append(Row(f"OPEN POINTS: at most {MAX_OPEN_POINTS} lines, after BUILD ITEMS", not header.startswith(GENERATED), "no OPEN POINTS section"))
    else:
        count = len([line for line in points.splitlines()[1:] if line.strip()])
        after = "BUILD ITEMS" in parts and text.index(parts["BUILD ITEMS"]) < text.index(points)
        rows.append(
            Row(
                f"OPEN POINTS: at most {MAX_OPEN_POINTS} lines, after BUILD ITEMS",
                count <= MAX_OPEN_POINTS and after,
                f"{count} line(s), {'after' if after else 'not after'} the items",
            )
        )
    if header.startswith(GENERATED):
        digest = _DIGEST.search(header)
        same = bool(digest) and digest.group(1) == body_digest(text)
        rows.append(
            Row("no hand edit: the body matches the header's digest", same, f"header {digest.group(1) if digest else 'none'}, body {body_digest(text)}")
        )
    if repo is not None:
        rows.extend(record_rows(text, parts, repo))
        rows.extend(route_rows(text, parts, repo))
    return rows


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__)
        return 2
    rows = lint(Path(argv[0]).read_text(encoding="utf-8"), repo=Path(__file__).resolve().parents[1])
    print(table(rows))
    return 1 if any(not r.ok for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
