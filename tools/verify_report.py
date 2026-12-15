"""Checks a session's report against git and GitHub before it is handed on (chunk 6 item B6,
``docs/research/build-method.md`` section 5).

    python tools/verify_report.py <report.md> [--branch <branch>] [--base <rev>]

One row per claim it can check, PASS or FAIL, and exit 1 on any FAIL:

- every commit the report names (a 7- or 40-character sha in backticks or after ``@``) exists and is on ``origin``; the
  12-character id after the word ``record`` is a gate record's tree id, written on this PC and in no clone, so it is no
  claim (N3);
- every run pair, ``run N (id`` or ``N (id)`` with an id of nine digits or more, matches ``gh run view <id>``;
- a run called green on its line is completed and successful, at the attempt the line names; one called red is not;
- every ``N passed in X s`` after a run pair on its line is one of that run's log lines, and
  ``N passed (headless A in X s, ui B in Y s)`` matches both jobs' lines and their sum (``tools/run_count.py``);
- a run whose ui job is three shards (Phase 2.5 item M-Q) is counted as
  ``N passed (headless A in X s, ui B: shard 1 B1 in Y1 s, shard 2 B2 in Y2 s, shard 3 B3 in Y3 s)``: every shard
  the run has must be in the claim with its own log line's count and time, the ui figure their sum, and no shard
  red unless the line calls the run red; the two-job form is refused for such a run and still read for a run of
  before the shards, and so is one job's ``N passed in X s`` given without the sharded count (the headless line
  would pass as the run's count), unless the line calls the run red: a red run whose shard was cut off before its
  summary has no sum and is given job by job;
- a named run whose ui job was skipped (decision 153) is a push whose commit subject names neither a hand-off nor a
  red run's fix: such a run is accepted with its headless line as its count, a hand-off's or a fix's is a FAIL (the
  ui job's gate, ``ui-gate``, is skipped with it);
- with ``--branch``, the branch is not ahead of ``origin``;
- no placeholder marker in the report, in the messages of the commits it names or, with ``--base``, of every commit
  in ``base..HEAD``;
- every crash line (``fatal exception``, ``access violation``) in a named run's log is named in the report on a line
  with that run against a known issue;
- the invariants guard (chunk 6 item M-B, decision 137): no commit of the session (``base..HEAD``; the base is
  ``--base`` or the last commit before HEAD whose subject reads ``session <name> hand-off``) changed the INVARIANTS
  block of ``CLAUDE.md``, the charter's section 8 or its stack (``docs/research/jjcad-charter.md``), or removed,
  narrowed (a tool dropped from a matcher, a matcher put on a hook that had none, ``onFailure`` no longer ``block``,
  ``async`` or ``asyncRewake`` set) or disabled a hook of
  ``.claude/settings.json``, unless its message carries a line ``Invariants: decision N`` whose N is recorded in a
  ``docs/status/*-decisions.md`` at that commit (a decision named elsewhere in the message does not count, S101);
  an unreadable range or commit is a FAIL;
- the M-entries: every M-entry the session's commits added to a decisions file (``docs/status/*-decisions.md``) is
  named in the report's "Method changes" section and has its five parts (``Before:``, ``After:``, ``Evidence:``,
  ``Risk:`` with the guard, and a commit sha);
- the counts that only rise (Phase 2.5 item M-R11, decision 355): every lowering line the session's commits added to
  ``tests/rising_counts.txt`` is listed, with the commit that added it, for the planner chat; a figure lower at HEAD
  than at the session's base with no such line naming it, or a lowering line taken out, is a FAIL;
- the pass traces (Phase 2.5 item M-R20, decision 554 (b)): every item ``docs/progress/items.json`` at HEAD holds as
  passed with a base commit, so each the report says passed whatever its words: its pass trace (``judged.pass_by``, the
  blob of the ``items.py`` that ran the pass) is its base's ``tools/items.py``; an item with no trace whose diff from its
  base to its last commit or fix (``commits``, ``rework``) changes ``tools/items.py`` fails as well where its base's
  ``items.py`` writes the trace;
- a gate level stopped after phase one (Phase 2.5 item M-R26, ``tools/gate_phase.py``): where this PC's
  ``.gate/runs.jsonl`` is there (the session's own run; a clone has none), a report line that gives such a level's count
  (``N passed in X s``, before any run pair on the line) and does not say it is phase one's is a FAIL: that count is
  phase one's, never the whole count, so never a pass's;
- the usage line (Phase 2.5 item M-R5): among the report's first twelve lines that are not empty there is the
  line ``python tools/usage_report.py --session <name>`` prints, the session's requests, peak context, cached
  re-reads and output by model and effort with its source. The line's being there is checked, not its figures:
  they are read from this PC's transcripts, which no clone holds.

This tool's own table pasted into the report is left out before any of that: its rows are its output, never claims
(N3: "a red run's fix" in a ui-skipped row read as that run called red, sessions BC1's three false FAILs).

Standard library plus ``git`` and ``gh``, so it runs on this PC and in the planner chat. The command runner is
injectable (``verify(text, runner=...)``), so the tests feed it recorded outputs.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

from run_count import count_lines, shard_of  # noqa: E402

# The placeholder markers a finished report, prompt or commit message never holds (build-method.md, B6).
PLACEHOLDERS = ("HANDOFF_", "FULL_COUNT", "[MAIN_SHA]", "<sha>")
PLACEHOLDER_WORDS = ("TODO", "XXX")
_SHA = re.compile(r"`(?!(?<=\b[Rr]ecord `)[0-9a-f]{12}`)([0-9a-f]{7,40})`|@ ([0-9a-f]{7,40})\b")
_RUN = re.compile(r"\b(?:run )?(\d{1,5}) \((\d{9,12})\b")
_COUNT = re.compile(r"\b(\d+) passed in ([\d.]+) ?s\b")
_SPLIT_COUNT = re.compile(r"\b(\d+) passed \(headless (\d+) in ([\d.]+) ?s, ui (\d+) in ([\d.]+) ?s\)")
# A sharded run's count (item M-Q), as tools/run_count.py prints it, and one shard of it.
_SHARD_COUNT = re.compile(r"\b(\d+) passed \(headless (\d+) in ([\d.]+) ?s, ui (\d+): ((?:shard \d+ \d+ in [\d.]+ ?s(?:, )?)+)\)")
_SHARD_PART = re.compile(r"shard (\d+) (\d+) in ([\d.]+) ?s")
_SKIPPED_WITH_UI = re.compile(r"^ui(?: \(\d+\))?$|^ui-gate$")  # what decision 153's skip takes with it: the ui job and its gate
_CRASH = re.compile(r"fatal exception|access violation", re.IGNORECASE)
_KNOWN = re.compile(r"access violation|fatal exception|Redraw fault|known issue", re.IGNORECASE)
_RUNS_UI = re.compile(r"hand-off|fix (?:for )?run \d|item pass \S", re.IGNORECASE)  # decisions 153 and 572: the subjects whose run keeps its ui job
# The words .github/workflows/tests.yml reads anywhere in a commit message to run the ui job (decision 153); the commit
# guard keeps them in the subject (M2).
UI_JOB_WORDS = re.compile(r"hand-off|fix (?:for )?run |item pass ", re.IGNORECASE)  # decisions 153 and 572
_FIELDS = "number,databaseId,attempt,status,conclusion,headSha,event,displayTitle,jobs,workflowName"
TESTS_WORKFLOW = "tests"  # the one workflow whose run is a sha's run: an upstream-digest run never is (decision 235)
# The invariants guard and the M-entries (chunk 6 item M-B, decision 137).
INVARIANTS_START = "<!-- invariants: changed only by Dwayne's decision -->"
INVARIANTS_END = "<!-- /invariants -->"
CHARTER = "docs/research/jjcad-charter.md"
SETTINGS = ".claude/settings.json"
GUARDED = ("CLAUDE.md", CHARTER, SETTINGS)
M_PARTS = ("Before:", "After:", "Evidence:", "Risk:")
_INVARIANTS_LINE = re.compile(r"^Invariants: decisions? (\d+(?:, \d+)*(?:,? and \d+)?)\s*\.?\s*$", re.IGNORECASE | re.MULTILINE)
# A closing commit's subject: "... session C6 hand-off: ..."; a step 0's "session C4's hand-off row" is not one.
HANDOFF_SUBJECT = re.compile(r"\bsession [A-Za-z0-9]+ hand-off\b", re.IGNORECASE)
_M_ENTRY = re.compile(r"^- \*\*M(\d+)\b")
_DECISIONS_FILE = re.compile(r"^docs/status/.*-decisions\.md$")
_HEADING = re.compile(r"^(#+)\s")
# The table this tool prints, which a report may quote: its header, its rule, a numbered PASS or FAIL row, its count.
TABLE_HEADER = "| # | Claim | Result | Detail |"
TABLE_RULE = "|---|---|---|---|"
_TABLE_ROW = re.compile(r"^\| \d+ \| .* \| (?:PASS|FAIL) \| .* \|$")
_TABLE_COUNT = re.compile(r"^\d+ claims checked, \d+ FAIL\.$")


class Row(NamedTuple):
    claim: str
    ok: bool
    detail: str


Runner = Callable[[list[str]], str]


def run_command(args: list[str]) -> str:
    proc = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode:
        raise RuntimeError(proc.stderr.strip() or f"{args[0]} exited {proc.returncode}")
    return proc.stdout


def placeholders_in(text: str) -> list[str]:
    """The placeholder markers found in a text (case as written; the two words only as whole words)."""
    found = [p for p in PLACEHOLDERS if p in text]
    found += [w for w in PLACEHOLDER_WORDS if re.search(rf"\b{w}\b", text)]
    return found


def without_own_table(text: str) -> str:
    """The report without this tool's table: the header, then the rule and the rows of its shape, and the count line
    (the first row of another shape ends the table, so a hand-written row under the same header is still read)."""
    kept: list[str] = []
    inside = False
    for line in text.splitlines():
        bare = line.strip()
        if bare == TABLE_HEADER:
            inside = True
        elif not (inside and (bare == TABLE_RULE or _TABLE_ROW.match(bare))):
            inside = False
            if not _TABLE_COUNT.match(bare):
                kept.append(line)
    return "\n".join(kept)


def is_sha(token: str) -> bool:
    return len(token) in (7, 40) or bool(re.search(r"[a-f]", token))


def invariants_block(text: str | None) -> str | None:
    """CLAUDE.md's INVARIANTS block, markers included (None when the file or the block is missing)."""
    if text is None or INVARIANTS_START not in text or INVARIANTS_END not in text:
        return None
    return text.split(INVARIANTS_START, 1)[1].split(INVARIANTS_END, 1)[0].strip()


def charter_invariants(text: str | None) -> str | None:
    """The charter's guarded text: section 8 (``## 8. Invariants`` to the next ``## ``) whole, and section 4's stack
    (its ``- **Stack`` bullet and the table rows under it, the stack being invariant 3)."""
    if text is None:
        return None
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if line.startswith("## 8. Invariants")), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    kept = [line.rstrip() for line in lines[start:end] if line.strip()]
    four = next((i for i, line in enumerate(lines) if line.startswith("## 4.")), None)
    if four is not None:
        end4 = next((i for i in range(four + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
        kept += [line.rstrip() for line in lines[four:end4] if line.startswith(("- **Stack", "|"))]
    return "\n".join(kept)


EVERY = "*"  # a hook's matcher when it runs for every case of its event (no matcher, or "*")


def hooks_in(text: str | None) -> tuple[dict[tuple, tuple], bool]:
    """Every hook of a settings file, keyed by (event, command, args), with the tools its matcher names (``EVERY``
    for a hook with no matcher), its ``onFailure`` and whether it runs in the background (``async`` or
    ``asyncRewake``, where it can refuse nothing); and whether ``disableAllHooks`` is set."""
    try:
        data = json.loads(text or "{}")
    except ValueError:
        return {}, False
    found: dict[tuple, tuple] = {}
    for event, groups in (data.get("hooks") or {}).items():
        for group in groups or []:
            matcher = str(group.get("matcher", "")).strip()
            # no matcher, or "*", runs the hook for every case of its event: kept as "*" (Phase 2.5 item M-R7)
            tools = frozenset({EVERY}) if matcher in ("", EVERY) else frozenset(t.strip() for t in matcher.split("|") if t.strip())
            for hook in group.get("hooks") or []:
                key = (event, hook.get("command", ""), tuple(hook.get("args") or []))
                old_tools = found.get(key, (frozenset(), "", False))[0]
                found[key] = (old_tools | tools, hook.get("onFailure", ""), bool(hook.get("async") or hook.get("asyncRewake")))
    return found, bool(data.get("disableAllHooks"))


def script_of(key: tuple) -> tuple[str, tuple]:
    """A hook's script by its path as the settings write it (the last argument ending in ``.py``, else the last
    argument, else the command) and the arguments after it."""
    args = key[2]
    at = next((i for i in range(len(args) - 1, -1, -1) if args[i].endswith(".py")), len(args) - 1 if args else None)
    return (args[at], tuple(args[at + 1 :])) if at is not None else (key[1], ())


# The loaders a hook's command may run its script through and still run it (item M-R21 (d), item-check round 1, rows 5
# and 8): ``f229fcd``'s guarded loader, which runs the script by its path where the file is there and does nothing where
# it is missing. A command that names the script in any other way may not run it, and reads as the script removed.
LOADERS = frozenset({"import os, runpy, sys; p = sys.argv[1]; sys.argv = [p]; os.path.isfile(p) and runpy.run_path(p, run_name='__main__')"})


def runs_script(key: tuple) -> bool:
    """Whether a hook's arguments run its script: the script's path first, or a known loader (``-c`` and one of
    ``LOADERS``) with the path right after it."""
    args, (script, after) = key[2], script_of(key)
    return args == (script, *after) or (len(args) >= 3 and args[0] == "-c" and args[1] in LOADERS and args[2:] == (script, *after))


def reshaped(key: tuple, old: dict, new: dict) -> tuple | None:
    """Item M-R21 (d), decision 558 (e): the entry of ``new`` that runs the same script by its path, with the same
    arguments after it, for the same event through the same command, where ``key`` itself is gone; a command reshaped
    around the script (``f229fcd``'s guarded loader) rather than a removal. Both commands must run the script
    (``runs_script``). None where there is no such entry."""
    if not runs_script(key):
        return None
    for other in new:
        if other not in old and other[0] == key[0] and other[1] == key[1] and script_of(other) == script_of(key) and runs_script(other):
            return other
    return None


def hook_changes(before: str | None, after: str | None) -> list[str]:
    """What a settings change took away: a hook removed, a tool dropped from its matcher, a matcher put on a hook that
    ran for every case, ``onFailure`` no longer ``block``, a hook made to run in the background, or every hook
    disabled; each named by the hook's script. A command reshaped around the same script (item M-R21 (d)) is no
    removal only where the hook can refuse nothing in either version (``onFailure`` ``continue`` before and after);
    a hook that could refuse, put behind a loader (which may answer exit 0 where its script is missing), is weakened."""
    old, _ = hooks_in(before)
    new, disabled = hooks_in(after)
    out = []
    for key, (tools, failure, background) in old.items():
        script = script_of(key)[0].rsplit("/", 1)[-1]
        if key not in new:
            other = reshaped(key, old, new)
            if other is None:
                out.append(f"{script} removed")
                continue
            if not (failure == "continue" and new[other][1] == "continue"):
                out.append(f"{script}'s command reshaped where the hook can refuse (onFailure {failure or 'unset'} before, {new[other][1] or 'unset'} after)")
                continue
            key = other  # the same hook, its command reshaped: what it runs for and how it fails are read on as before
        new_tools, new_failure, new_background = new[key]
        if new_background and not background:
            out.append(f"{script} made to run in the background")
        if EVERY in new_tools:
            pass  # it runs for every case now: nothing was taken away
        elif EVERY in tools:
            out.append(f"{script} narrowed to {', '.join(sorted(new_tools))}")
        elif tools - new_tools:
            out.append(f"{script} no longer on {', '.join(sorted(tools - new_tools))}")
        if failure == "block" and new_failure != "block":
            out.append(f"{script} no longer blocks on failure")
    if disabled:
        out.append("disableAllHooks set")
    return out


def session_base(ask: Callable[[list[str]], str | None]) -> str | None:
    """The session's first commit's parent: the last commit before HEAD whose subject reads ``session <name> hand-off``
    (a body or a subject that only mentions a hand-off, such as a step 0 filling the last hand-off's row, is not one)."""
    head = (ask(["git", "rev-parse", "HEAD"]) or "").strip()
    for line in (ask(["git", "log", "-n", "200", "--format=%H%x09%s"]) or "").splitlines():
        sha, _tab, subject = line.partition("\t")
        if sha and sha != head and HANDOFF_SUBJECT.search(subject):
            return sha
    return None


def decisions_recorded(sha: str, numbers: list[int], ask: Callable[[list[str]], str | None]) -> list[int]:
    """The decision numbers among ``numbers`` that no ``docs/status/*-decisions.md`` at ``sha``'s parent records as
    ``N. `` (the parent, so a commit cannot record the decision it leans on)."""
    files = [p for p in (ask(["git", "ls-tree", "--name-only", f"{sha}^", "docs/status/"]) or "").split() if _DECISIONS_FILE.match(p)]
    recorded: set[int] = set()
    for path in files:
        for line in (ask(["git", "show", f"{sha}^:{path}"]) or "").splitlines():
            m = re.match(r"^(\d+)\. ", line)
            if m:
                recorded.add(int(m.group(1)))
    return [n for n in numbers if n not in recorded]


def sanction(sha: str, message: str, ask: Callable[[list[str]], str | None]) -> tuple[bool, str]:
    """Whether the commit's message carries ``Invariants: decision N`` with every N recorded before that commit."""
    m = _INVARIANTS_LINE.search(message)
    if not m:
        return False, "its message has no `Invariants: decision N` line: an invariant changed, or a hook weakened, without Dwayne's decision"
    numbers = [int(n) for n in re.findall(r"\d+", m.group(1))]
    missing = decisions_recorded(sha, numbers, ask)
    if missing:
        return False, f"its `Invariants:` line names decision {', '.join(map(str, missing))}, which no decisions file before that commit records"
    return True, f"its message says `{m.group(0).strip()}`, recorded"


def guard_rows(base: str, ask: Callable[[list[str]], str | None]) -> list[Row]:
    """The invariants guard: for each commit in base..HEAD that touched a guarded file, the block, the charter's
    guarded text and the hooks must be intact, or the commit's message must carry the sanctioning decision."""
    rows: list[Row] = []
    listed = ask(["git", "rev-list", "--reverse", f"{base}..HEAD"])
    if listed is None:
        return [Row(f"the session's range {base[:7]}..HEAD", False, "git cannot list it: the invariants guard did not run")]
    shas = listed.split()
    for sha in shas:
        names = ask(["git", "diff-tree", "-m", "--no-commit-id", "--name-only", "-r", sha])
        if names is None:
            rows.append(Row(f"commit {sha[:7]}: its files", False, "git cannot list them: the invariants guard did not read this commit"))
            continue
        touched = [f for f in GUARDED if f in set(names.split())]
        if not touched:
            continue
        message = ask(["git", "log", "-1", "--format=%B", sha]) or ""
        ok, why = sanction(sha, message, ask)
        for path in touched:
            before, after = ask(["git", "show", f"{sha}^:{path}"]), ask(["git", "show", f"{sha}:{path}"])
            if path == "CLAUDE.md":
                differs, what = invariants_block(before) != invariants_block(after), "CLAUDE.md's INVARIANTS block changed"
            elif path == CHARTER:
                differs, what = charter_invariants(before) != charter_invariants(after), "the charter's section 8 or its stack changed"
            else:
                taken = hook_changes(before, after)
                differs, what = bool(taken), "the hooks of .claude/settings.json weakened" + (f" ({'; '.join(taken)})" if taken else "")
            if differs:
                rows.append(Row(f"commit {sha[:7]}: {what}", ok, why))
    if not rows:
        subject = (ask(["git", "log", "-1", "--format=%s", base]) or "").strip()
        rows.append(Row(f"invariants guard over {len(shas)} commit(s) since {base[:7]}", True, f"no commit changed the INVARIANTS block, the charter's section 8 or stack, or the hooks; the base {base[:7]} is \"{subject}\""))
    return rows


def section_of(text: str, title: str) -> str:
    """A report's section by heading text (any level), to the next heading of the same or a higher level."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        m = _HEADING.match(line)
        if m and title.lower() in line.lower():
            level = len(m.group(1))
            end = next((j for j in range(i + 1, len(lines)) if (n := _HEADING.match(lines[j])) and len(n.group(1)) <= level), len(lines))
            return "\n".join(lines[i:end])
    return ""


def new_m_entries(base: str, ask: Callable[[list[str]], str | None]) -> dict[str, str]:
    """The M-entries the commits in base..HEAD added to any decisions file: id (``M2``) to its line."""
    changed = (ask(["git", "diff", "--name-only", f"{base}..HEAD"]) or "").split()
    entries: dict[str, str] = {}
    for path in changed:
        if not _DECISIONS_FILE.match(path):
            continue
        before = {line for line in (ask(["git", "show", f"{base}:{path}"]) or "").splitlines() if _M_ENTRY.match(line)}
        for line in (ask(["git", "show", f"HEAD:{path}"]) or "").splitlines():
            if _M_ENTRY.match(line) and line not in before:
                name = f"M{_M_ENTRY.match(line).group(1)}"
                entries[name if name not in entries else f"{name} ({path})"] = line
    return entries


def method_rows(text: str, base: str, ask: Callable[[list[str]], str | None]) -> list[Row]:
    """Every M-entry the session added is named under "Method changes" and has its five parts."""
    entries = new_m_entries(base, ask)
    section = section_of(text, "Method changes")
    if not entries:
        return [Row("M-entries added by the session", True, "none" + ("; the report's Method changes section says so" if section else ""))]
    rows = []
    for name, line in entries.items():
        short = name.split(" ")[0]
        rows.append(Row(f"{name} named under Method changes", bool(section) and bool(re.search(rf"\b{short}\b", section)), "named" if section and re.search(rf"\b{short}\b", section) else ("no Method changes section in the report" if not section else "not named there")))
        missing = [p for p in M_PARTS if p not in line]
        tokens = [t for t in re.findall(r"`([0-9a-f]{7,40})`", line) if is_sha(t)]
        if not any((ask(["git", "cat-file", "-t", t]) or "").strip() == "commit" for t in tokens):
            missing.append("the commit (a sha in backticks that is a commit here)")
        rows.append(Row(f"{name} has its five parts", not missing, "Before, After, Evidence, Risk and the guard, the commit" if not missing else "missing: " + ", ".join(missing)))
    return rows


# The counts that only rise (item M-R11): tools/gate_counts.py's file and its two kinds of line, read here without
# importing that tool, as the usage line's pattern below is (this module is the commit guard's).
COUNTS_FILE = "tests/rising_counts.txt"
_COUNT_FIGURE = re.compile(r"^(?P<name>[a-z_]+) (?P<value>\d+)$")
_COUNT_LOWERED = re.compile(r"^lowered (?P<name>[a-z_]+) from (?P<old>\d+) to (?P<new>\d+): (?P<why>\S.*)$")


def read_counts(text: str) -> tuple[dict[str, int], list[str]]:
    """The figures and the lowering lines of a ``tests/rising_counts.txt``."""
    figures: dict[str, int] = {}
    lowered: list[str] = []
    for raw in text.removeprefix("﻿").splitlines():
        line = raw.strip()
        if _COUNT_LOWERED.match(line):
            lowered.append(line)
        elif (m := _COUNT_FIGURE.match(line)) and m.group("name") not in figures:
            figures[m.group("name")] = int(m.group("value"))
    return figures, lowered


def lowering_rows(base: str, ask: Callable[[list[str]], str | None]) -> list[Row]:
    """Item M-R11: every lowering of the counts since the session's base, listed with its commit for the planner chat.
    Each commit is read against its parent, in order: a figure it lowers must be met by a lowering line it adds that
    ends at its new figure, and a lowering line it takes out, or the file, fails (a lowering and a smaller rise after it
    is no fall: the review's round 2)."""
    rows: list[Row] = []
    for sha in (ask(["git", "rev-list", "--reverse", f"{base}..HEAD"]) or "").split():
        before, after = ask(["git", "show", f"{sha}^:{COUNTS_FILE}"]), ask(["git", "show", f"{sha}:{COUNTS_FILE}"])
        if after is None:
            if before is not None:
                rows.append(Row(f"{COUNTS_FILE} kept", False, f"taken out in commit {sha[:7]}"))
            continue
        old_figures, old_lowered = read_counts(before or "")
        figures, lowered = read_counts(after)
        added = [line for line in lowered if line not in old_lowered]
        rows += [Row(f"a count lowered since {base[:7]}, listed for the planner chat", True, f"{line} (commit `{sha[:7]}`)") for line in added]
        rows += [Row(f"a lowering line of {COUNTS_FILE} kept", False, f"taken out in commit {sha[:7]}: {line}") for line in old_lowered if line not in lowered]
        for name, was in old_figures.items():
            now = figures.get(name)
            if now is not None and now < was and not any((m := _COUNT_LOWERED.match(line)) and m.group("name") == name and int(m.group("new")) == now for line in added):
                rows.append(Row(f"the figure for {name} lowered in commit {sha[:7]}", False, f"{was} to {now} with no lowering line ending there"))
    return rows or [Row(f"the counts lowered since {base[:7]} (item M-R11)", True, "none")]


# The pass traces (item M-R20, decision 554 (b)): items.json and items.py are read here through git, not imported.
ITEMS_FILE = "docs/progress/items.json"
ITEMS_TOOL = "tools/items.py"
TRACE_KEY = '"pass_by"'  # an items.py whose source writes this key writes the pass trace (9f018f2 on)


def pass_trace_rows(text: str, ask: Callable[[list[str]], str | None]) -> list[Row]:
    """Item M-R20: every item ``items.json`` at HEAD holds as passed with a base (so each the report says passed, however
    it words it: item-check rows 1 and 14) was passed by its base's ``items.py`` (its ``judged.pass_by``); one whose diff
    changes ``tools/items.py`` with no trace fails too where its base's ``items.py`` writes one. An item passed before
    item M-R15 has no base and is not read."""
    raw = ask(["git", "show", f"HEAD:{ITEMS_FILE}"])
    try:
        entries = [i for i in json.loads(raw or "").get("items", []) if isinstance(i, dict)]
    except (ValueError, AttributeError):
        return [Row("the pass traces (item M-R20)", False, f"{ITEMS_FILE} at HEAD cannot be read: the traces were not checked")]
    rows: list[Row] = []
    for entry in entries:
        if entry.get("status") != "passed" or not entry.get("base"):
            continue
        item_id, base = str(entry.get("id")), str(entry["base"])
        claim = f"{item_id}'s pass run by its base {base[:7]}'s items.py (item M-R20)"
        own = (ask(["git", "rev-parse", f"{base}:{ITEMS_TOOL}"]) or "").strip()
        trace = (entry.get("judged") or {}).get("pass_by")
        if trace:
            ok = bool(own) and trace == own
            rows.append(Row(claim, ok, f"pass_by {trace[:12]}" + (" is the base's" if ok else f", the base's is {own[:12] or 'not readable'}")))
            continue
        last = str(([*(entry.get("commits") or []), *(entry.get("rework") or [])] or ["HEAD"])[-1])  # a fix after the pass too
        diff = ask(["git", "diff", "--name-only", base, last, "--", ITEMS_TOOL])
        if diff is None:
            rows.append(Row(claim, False, f"git cannot read its diff {base[:7]}..{last[:7]}"))
            continue
        writes = TRACE_KEY in (ask(["git", "show", f"{base}:{ITEMS_TOOL}"]) or "")
        if diff.strip() and writes:
            rows.append(Row(claim, False, f"its diff {base[:7]}..{last[:7]} changes {ITEMS_TOOL} and its entry has no pass trace (judged.pass_by), which its base's items.py writes"))
        else:
            why = "its diff leaves tools/items.py as it was" if not diff.strip() else "its base's items.py writes no pass trace (before 9f018f2)"
            rows.append(Row(claim, True, f"no pass trace: {why}"))
    return rows


RUNS_LOG = Path(".gate") / "runs.jsonl"  # tools/gate.py's log of its levels, on the PC that ran them
_PHASE_ONE = re.compile(r"\bphase one\b", re.IGNORECASE)


def stopped_rows(text: str, runs_log: Path | None) -> list[Row]:
    """Item M-R26: a report line that gives the count of a gate level a red phase one stopped (its ``N passed in X s``
    before any run pair on the line) without saying it is phase one's reads a part as the whole: a FAIL. No row where the
    log is not there (a clone) or holds no such level."""
    if runs_log is None or not runs_log.is_file():
        return []
    stopped: dict[tuple[int, float], dict] = {}
    for raw in runs_log.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            entry = json.loads(raw)
        except ValueError:
            continue
        if isinstance(entry, dict) and entry.get("stopped"):
            # the level's count, and each of its phase-one runs' own (the figures it printed; item-check round 1, row 4)
            figures = [(entry.get("count"), entry.get("seconds"))] + [
                (run.get("count"), run.get("seconds")) for run in entry.get("runs") or () if isinstance(run, dict) and run.get("phase") == "one"
            ]
            for count, seconds in figures:
                if count:
                    stopped[(int(count), round(float(seconds or 0), 2))] = entry
    if not stopped:
        return []
    bad = []
    for line in text.splitlines():
        pair = _RUN.search(line)
        own = line[: pair.start()] if pair else line
        if _PHASE_ONE.search(own):
            continue
        for match in _COUNT.finditer(own):
            entry = stopped.get((int(match.group(1)), round(float(match.group(2)), 2)))
            if entry:
                bad.append(f"'{match.group(0)}' is the {entry.get('level')} gate of {entry.get('end')}, which stopped after phase one")
    claim = "no count of a gate level stopped after phase one given as a whole count (item M-R26)"
    return [Row(claim, not bad, "; ".join(bad) or f"{len(stopped)} such level(s) in {runs_log.as_posix()}, none given as a whole count")]


USAGE_WITHIN = 12  # the usage line is among this many of a report's first lines that are not empty
# The line tools/usage_report.py prints for one session (item M-R5). The pattern is kept here, so that this module,
# which the commit guard imports, does not run another tool's code to have it.
USAGE_LINE = re.compile(r"^Usage: session \S+ at [^:]+: \d+ requests?, .*\(python tools/usage_report\.py --session \S+; transcript .+\)$")


def usage_row(text: str) -> Row:
    """Whether the report's first lines carry the usage line ``tools/usage_report.py --session`` prints (item M-R5);
    a list mark before it is allowed. The figures are not checked: the transcripts are on the session's PC alone."""
    head = [line.strip() for line in text.splitlines() if line.strip()][:USAGE_WITHIN]
    found = next((line for line in (h.lstrip("-*> ").strip() for h in head) if USAGE_LINE.match(line)), None)
    claim = "the usage line in the report's first lines (item M-R5)"
    if found:
        return Row(claim, True, found.split(" (python tools/usage_report.py", 1)[0][:200])
    return Row(claim, False, f"none among the first {USAGE_WITHIN} lines: run `python tools/usage_report.py --session` with the session's name and put the line it prints there")


def verify(text: str, runner: Runner = run_command, branch: str | None = None, base: str | None = None, usage: bool = False,
           runs_log: Path | None = None) -> list[Row]:
    """The report's rows. ``usage`` adds the usage line's row, as the command line does (the tests of the other rows
    feed reports with no such line); ``runs_log``, the gate's log the stopped levels are read from (item M-R26)."""
    rows: list[Row] = []
    text = without_own_table(text)
    rows += stopped_rows(text, runs_log)

    def ask(args: list[str]) -> str | None:
        try:
            return runner(args)
        except Exception:
            return None

    shas = []
    for match in _SHA.finditer(text):
        token = match.group(1) or match.group(2)
        if is_sha(token) and token not in shas:
            shas.append(token)
    commits = []
    for sha in shas:
        kind = (ask(["git", "cat-file", "-t", sha]) or "").strip()
        if kind == "commit":
            on = [b.strip() for b in (ask(["git", "branch", "-r", "--contains", sha]) or "").splitlines() if b.strip().startswith("origin/")]
            rows.append(Row(f"commit {sha}", bool(on), f"on {', '.join(on)}" if on else "on no origin branch (not pushed)"))
            commits.append(sha)
        elif kind:
            rows.append(Row(f"object {sha}", True, f"exists ({kind})"))
        else:
            rows.append(Row(f"sha {sha}", False, "no such commit here"))

    runs: dict[str, dict | None] = {}
    logs: dict[str, str | None] = {}
    skips: set[str] = set()
    for line in text.splitlines():
        pairs = list(_RUN.finditer(line))
        for index, pair in enumerate(pairs):
            number, run_id = pair.group(1), pair.group(2)
            segment = line[pair.start() : pairs[index + 1].start() if index + 1 < len(pairs) else len(line)]
            if run_id not in runs:
                raw = ask(["gh", "run", "view", run_id, "--json", _FIELDS])
                runs[run_id] = json.loads(raw) if raw else None
            info = runs[run_id]
            if info is None:
                rows.append(Row(f"run {number} ({run_id})", False, "gh knows no run with that id"))
                continue
            rows.append(Row(f"run {number} ({run_id})", str(info.get("number")) == number, f"gh: run {info.get('number')}, attempt {info.get('attempt')}, {info.get('status')} {info.get('conclusion') or ''}".strip()))
            if info.get("workflowName") != TESTS_WORKFLOW:
                rows.append(Row(f"run {number} ({run_id}) is a {TESTS_WORKFLOW} run", False, f"gh: a run of the {info.get('workflowName')} workflow, which never counts as a sha's run (decision 235)"))
                continue
            attempt = re.search(r"attempt (\d+)", segment)
            if re.search(r"\bgreen\b", segment):
                good = info.get("status") == "completed" and info.get("conclusion") == "success" and (not attempt or str(info.get("attempt")) == attempt.group(1))
                rows.append(Row(f"run {number} green" + (f" at attempt {attempt.group(1)}" if attempt else ""), good, f"{info.get('status')} {info.get('conclusion')}, attempt {info.get('attempt')}"))
            elif re.search(r"\bred\b", segment):
                rows.append(Row(f"run {number} red", info.get("status") == "completed" and info.get("conclusion") != "success", f"{info.get('status')} {info.get('conclusion')}"))
            skipped = [j.get("name") for j in info.get("jobs") or [] if j.get("conclusion") == "skipped"]
            if skipped and run_id not in skips:
                skips.add(run_id)
                title = info.get("displayTitle") or ""
                ran = [j.get("name") for j in info.get("jobs") or [] if j.get("conclusion") != "skipped" and _SKIPPED_WITH_UI.match(str(j.get("name")))]
                allowed = "ui" in skipped and all(_SKIPPED_WITH_UI.match(str(name)) for name in skipped) and not ran and info.get("event") == "push" and not _RUNS_UI.search(title)
                why = "decision 153: a push that is not a hand-off, a red run's fix or an item's pass (decision 572)" if allowed else f"decision 153 keeps the ui job on this run ({info.get('event')}: {title})"
                rows.append(Row(f"run {number} ({run_id}): {', '.join(map(str, skipped))} skipped", allowed, why))
            claims = list(_SPLIT_COUNT.finditer(segment))
            shard_claims = list(_SHARD_COUNT.finditer(segment))
            plain = [m for m in _COUNT.finditer(segment) if not any(c.start() <= m.start() < c.end() for c in claims + shard_claims)]
            if claims or shard_claims or plain or run_id not in logs:
                if run_id not in logs:
                    logs[run_id] = ask(["gh", "run", "view", run_id, "--log"])
            log = logs.get(run_id) or ""
            lines = count_lines(log)
            by_job = {c.job: c for c in lines}
            shard_jobs = {shard_of(str(j.get("name"))): j for j in info.get("jobs") or [] if shard_of(str(j.get("name"))) is not None and j.get("conclusion") != "skipped"}
            called_red = bool(re.search(r"\bred\b", segment))
            every_shard = f"a sharded run's count names every shard (shard {', '.join(str(n) for n in sorted(shard_jobs))}), as tools/run_count.py prints it"
            for claim in claims:
                total, a, x, b, y = claim.groups()
                good = int(total) == int(a) + int(b) and "headless" in by_job and "ui" in by_job and (by_job["headless"].passed, by_job["headless"].seconds) == (int(a), float(x)) and (by_job["ui"].passed, by_job["ui"].seconds) == (int(b), float(y))
                detail = "; ".join(c.line for c in lines) or "no count line in its log"
                if shard_jobs:
                    good, detail = False, f"{every_shard}; the log: {detail}"
                rows.append(Row(f"run {number}: {claim.group(0)}", good, detail))
            for claim in shard_claims:
                total, a, x, b, parts = claim.groups()
                named = {int(n): (int(passed), float(seconds)) for n, passed, seconds in _SHARD_PART.findall(parts)}
                wrong = []
                if int(total) != int(a) + int(b):
                    wrong.append("the total is not the headless count plus the ui count")
                if int(b) != sum(passed for passed, _ in named.values()):
                    wrong.append("the ui count is not its shards' sum")
                if "headless" not in by_job or (by_job["headless"].passed, by_job["headless"].seconds) != (int(a), float(x)):
                    wrong.append("the headless count is not its log line's")
                if not shard_jobs:
                    wrong.append("the run has no ui shards")
                for n in sorted(set(shard_jobs) | set(named)):
                    shard_line = by_job.get(f"ui ({n})")  # never ``line``: the report's line, read again for the next run on it (item M-R35)
                    if n not in named:
                        wrong.append(f"shard {n} has no count in the report")
                    elif shard_line is None:
                        wrong.append(f"shard {n} has no summary line in the run's log")
                    elif (shard_line.passed, shard_line.seconds) != named[n]:
                        wrong.append(f"shard {n}'s count is not its log line's")
                    state = (shard_jobs.get(n) or {}).get("conclusion")
                    if n in shard_jobs and state != "success" and not called_red:
                        wrong.append(f"shard {n} is {state or 'not finished'}")
                rows.append(Row(f"run {number}: {claim.group(0)}", not wrong, "; ".join(wrong) or "; ".join(c.line for c in lines)))
            for claim in plain:
                good = any((c.passed, round(c.seconds, 2)) == (int(claim.group(1)), round(float(claim.group(2)), 2)) for c in lines)
                detail = "; ".join(c.line for c in lines) or "no count line in its log"
                if shard_jobs and not shard_claims and not called_red:  # one job's line would pass as the run's count
                    good, detail = False, f"{every_shard}; the log: {detail}"
                rows.append(Row(f"run {number}: {claim.group(0)}", good, detail))
    for run_id, log in logs.items():
        if log and _CRASH.search(log):
            number = str((runs.get(run_id) or {}).get("number", "?"))
            named = any((f"run {number}" in line or run_id in line) and _KNOWN.search(line) for line in text.splitlines())
            rows.append(Row(f"run {number}: its crash line", named, "named in the report against a known issue" if named else "the log has a crash line the report does not name"))

    if branch:
        ahead = ask(["git", "rev-list", "--count", f"origin/{branch}..{branch}"])
        rows.append(Row(f"{branch} not ahead of origin", (ahead or "").strip() == "0", f"{(ahead or '?').strip()} commit(s) ahead"))

    found = placeholders_in(text)
    rows.append(Row("no placeholder in the report", not found, ", ".join(found) or "none"))
    messages = {sha: ask(["git", "log", "-1", "--format=%B", sha]) or "" for sha in commits}
    if base:
        for sha in (ask(["git", "rev-list", f"{base}..HEAD"]) or "").split():
            messages.setdefault(sha, ask(["git", "log", "-1", "--format=%B", sha]) or "")
    bad = {sha[:7]: placeholders_in(m) for sha, m in messages.items() if placeholders_in(m)}
    rows.append(Row(f"no placeholder in {len(messages)} commit message(s)", not bad, ", ".join(f"{s}: {', '.join(p)}" for s, p in bad.items()) or "none"))

    if usage:
        rows.append(usage_row(text))
    rows += pass_trace_rows(text, ask)

    session = base or session_base(ask)
    if session:
        rows += guard_rows(session, ask)
        rows += method_rows(text, session, ask)
        rows += lowering_rows(session, ask)
    else:
        rows.append(Row("the session's commits", False, "no --base and no earlier hand-off commit found: the invariants guard and the M-entries were not checked"))
    return rows


def table(rows: list[Row]) -> str:
    lines = [TABLE_HEADER, TABLE_RULE]
    lines += [f"| {i} | {r.claim} | {'PASS' if r.ok else 'FAIL'} | {r.detail} |" for i, r in enumerate(rows, 1)]
    failed = sum(not r.ok for r in rows)
    lines.append("")
    lines.append(f"{len(rows)} claims checked, {failed} FAIL.")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 2
    branch = argv[argv.index("--branch") + 1] if "--branch" in argv else None
    base = argv[argv.index("--base") + 1] if "--base" in argv else None
    rows = verify(Path(argv[0]).read_text(encoding="utf-8"), branch=branch, base=base, usage=True, runs_log=RUNS_LOG)
    print(table(rows))
    return 1 if any(not r.ok for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
