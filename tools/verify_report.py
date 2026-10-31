"""Checks a session's report against git and GitHub before it is handed on (chunk 6 item B6,
``docs/research/build-method.md`` section 5).

    python tools/verify_report.py <report.md> [--branch <branch>] [--base <rev>]

One row per claim it can check, PASS or FAIL, and exit 1 on any FAIL:

- every commit the report names (a 7- or 40-character sha in backticks or after ``@``) exists and is on ``origin``;
- every run pair, ``run N (id`` or ``N (id)`` with an id of nine digits or more, matches ``gh run view <id>``;
- a run called green on its line is completed and successful, at the attempt the line names; one called red is not;
- every ``N passed in X s`` after a run pair on its line is one of that run's log lines, and
  ``N passed (headless A in X s, ui B in Y s)`` matches both jobs' lines and their sum (``tools/run_count.py``);
- a named run whose ui job was skipped (decision 153) is a push whose commit subject names neither a hand-off nor a
  red run's fix: such a run is accepted with its headless line as its count, a hand-off's or a fix's is a FAIL;
- with ``--branch``, the branch is not ahead of ``origin``;
- no placeholder marker in the report, in the messages of the commits it names or, with ``--base``, of every commit
  in ``base..HEAD``;
- every crash line (``fatal exception``, ``access violation``) in a named run's log is named in the report on a line
  with that run against a known issue;
- the invariants guard (chunk 6 item M-B, decision 137): no commit of the session (``base..HEAD``; the base is
  ``--base`` or the last commit before HEAD whose subject names a hand-off) changed the INVARIANTS block of
  ``CLAUDE.md`` or the charter's section 8 (``docs/research/jjcad-charter.md``), or removed a hook from
  ``.claude/settings.json``, unless its message names a decision number;
- the M-entries: every M-entry the session's commits added to a decisions file (``docs/status/*-decisions.md``) is
  named in the report's "Method changes" section and has its five parts (``Before:``, ``After:``, ``Evidence:``,
  ``Risk:`` with the guard, and a commit sha).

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

from run_count import count_lines  # noqa: E402

# The placeholder markers a finished report, prompt or commit message never holds (build-method.md, B6).
PLACEHOLDERS = ("HANDOFF_", "FULL_COUNT", "[MAIN_SHA]", "<sha>")
PLACEHOLDER_WORDS = ("TODO", "XXX")
_SHA = re.compile(r"`([0-9a-f]{7,40})`|@ ([0-9a-f]{7,40})\b")
_RUN = re.compile(r"\b(?:run )?(\d{1,5}) \((\d{9,12})\b")
_COUNT = re.compile(r"\b(\d+) passed in ([\d.]+) ?s\b")
_SPLIT_COUNT = re.compile(r"\b(\d+) passed \(headless (\d+) in ([\d.]+) ?s, ui (\d+) in ([\d.]+) ?s\)")
_CRASH = re.compile(r"fatal exception|access violation", re.IGNORECASE)
_KNOWN = re.compile(r"access violation|fatal exception|Redraw fault|known issue", re.IGNORECASE)
_RUNS_UI = re.compile(r"hand-off|fix (?:for )?run \d", re.IGNORECASE)  # decision 153: the subjects whose run keeps its ui job
_FIELDS = "number,databaseId,attempt,status,conclusion,headSha,event,displayTitle,jobs"
# The invariants guard and the M-entries (chunk 6 item M-B, decision 137).
INVARIANTS_START = "<!-- invariants: changed only by Dwayne's decision -->"
INVARIANTS_END = "<!-- /invariants -->"
CHARTER = "docs/research/jjcad-charter.md"
SETTINGS = ".claude/settings.json"
GUARDED = ("CLAUDE.md", CHARTER, SETTINGS)
M_PARTS = ("Before:", "After:", "Evidence:", "Risk:")
_DECISION_NAMED = re.compile(r"\bdecisions? \d+\b")
_M_ENTRY = re.compile(r"^- \*\*M(\d+)\b")
_DECISIONS_FILE = re.compile(r"^docs/status/.*-decisions\.md$")
_HEADING = re.compile(r"^(#+)\s")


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


def is_sha(token: str) -> bool:
    return len(token) in (7, 40) or bool(re.search(r"[a-f]", token))


def invariants_block(text: str | None) -> str | None:
    """CLAUDE.md's INVARIANTS block, markers included (None when the file or the block is missing)."""
    if text is None or INVARIANTS_START not in text or INVARIANTS_END not in text:
        return None
    return text.split(INVARIANTS_START, 1)[1].split(INVARIANTS_END, 1)[0].strip()


def charter_invariants(text: str | None) -> str | None:
    """The charter's section 8 (``## 8. Invariants`` to the next ``## ``), its numbered lines."""
    if text is None:
        return None
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if line.startswith("## 8. Invariants")), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return "\n".join(line.rstrip() for line in lines[start:end] if re.match(r"^\d+\. ", line))


def hooks_in(text: str | None) -> set[tuple]:
    """Every hook of a settings file as (event, command, args), so a removed one is a difference (a matcher's wording
    is not a hook's identity)."""
    try:
        data = json.loads(text or "{}")
    except ValueError:
        return set()
    found = set()
    for event, groups in (data.get("hooks") or {}).items():
        for group in groups or []:
            for hook in group.get("hooks") or []:
                found.add((event, hook.get("command", ""), tuple(hook.get("args") or [])))
    return found


def session_base(ask: Callable[[list[str]], str | None]) -> str | None:
    """The session's first commit's parent: the last commit before HEAD whose subject names a hand-off."""
    head = (ask(["git", "rev-parse", "HEAD"]) or "").strip()
    listed = (ask(["git", "log", "-n", "3", "--format=%H", "--grep=hand-off", "-i"]) or "").split()
    return next((sha for sha in listed if sha != head), None)


def guard_rows(base: str, ask: Callable[[list[str]], str | None]) -> list[Row]:
    """The invariants guard: for each commit in base..HEAD that touched a guarded file, the block, the charter's
    section 8 or the hook set must be unchanged, or the commit's message must name a decision number."""
    rows: list[Row] = []
    shas = (ask(["git", "rev-list", "--reverse", f"{base}..HEAD"]) or "").split()
    for sha in shas:
        changed = set((ask(["git", "diff-tree", "--no-commit-id", "--name-only", "-r", sha]) or "").split())
        touched = [f for f in GUARDED if f in changed]
        if not touched:
            continue
        message = ask(["git", "log", "-1", "--format=%B", sha]) or ""
        named = _DECISION_NAMED.search(message)
        for path in touched:
            before, after = ask(["git", "show", f"{sha}^:{path}"]), ask(["git", "show", f"{sha}:{path}"])
            if path == "CLAUDE.md":
                differs, what = invariants_block(before) != invariants_block(after), "CLAUDE.md's INVARIANTS block"
            elif path == CHARTER:
                differs, what = charter_invariants(before) != charter_invariants(after), "the charter's section 8"
            else:
                removed = hooks_in(before) - hooks_in(after)
                differs, what = bool(removed), "a hook of .claude/settings.json" + (f" ({', '.join(sorted(h[1].rsplit('/', 1)[-1] + ' ' + ' '.join(h[2]).rsplit('/', 1)[-1] for h in removed))})" if removed else "")
            if differs:
                rows.append(Row(f"commit {sha[:7]}: {what} changed", bool(named), f"its message names {named.group(0)}" if named else "its message names no decision: an invariant changed, or a hook removed, without Dwayne's decision"))
    if not rows:
        rows.append(Row(f"invariants guard over {len(shas)} commit(s) since {base[:7]}", True, "no commit changed the INVARIANTS block, the charter's section 8 or the hook set"))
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
                entries[f"M{_M_ENTRY.match(line).group(1)}"] = line
    return entries


def method_rows(text: str, base: str, ask: Callable[[list[str]], str | None]) -> list[Row]:
    """Every M-entry the session added is named under "Method changes" and has its five parts."""
    entries = new_m_entries(base, ask)
    section = section_of(text, "Method changes")
    if not entries:
        return [Row("M-entries added by the session", True, "none" + ("; the report's Method changes section says so" if section else ""))]
    rows = []
    for name, line in entries.items():
        rows.append(Row(f"{name} named under Method changes", bool(section) and bool(re.search(rf"\b{name}\b", section)), "named" if section and re.search(rf"\b{name}\b", section) else ("no Method changes section in the report" if not section else "not named there")))
        missing = [p for p in M_PARTS if p not in line]
        if not re.search(r"\b[0-9a-f]{7,40}\b", line):
            missing.append("the commit")
        rows.append(Row(f"{name} has its five parts", not missing, "Before, After, Evidence, Risk and the guard, the commit" if not missing else "missing: " + ", ".join(missing)))
    return rows


def verify(text: str, runner: Runner = run_command, branch: str | None = None, base: str | None = None) -> list[Row]:
    rows: list[Row] = []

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
                allowed = skipped == ["ui"] and info.get("event") == "push" and not _RUNS_UI.search(title)
                why = "decision 153: a push that is not a hand-off or a red run's fix" if allowed else f"decision 153 keeps the ui job on this run ({info.get('event')}: {title})"
                rows.append(Row(f"run {number} ({run_id}): {', '.join(map(str, skipped))} skipped", allowed, why))
            claims = list(_SPLIT_COUNT.finditer(segment))
            plain = [m for m in _COUNT.finditer(segment) if not any(c.start() <= m.start() < c.end() for c in claims)]
            if claims or plain or run_id not in logs:
                if run_id not in logs:
                    logs[run_id] = ask(["gh", "run", "view", run_id, "--log"])
            log = logs.get(run_id) or ""
            lines = count_lines(log)
            for claim in claims:
                total, a, x, b, y = claim.groups()
                by_job = {c.job: c for c in lines}
                good = int(total) == int(a) + int(b) and "headless" in by_job and "ui" in by_job and (by_job["headless"].passed, by_job["headless"].seconds) == (int(a), float(x)) and (by_job["ui"].passed, by_job["ui"].seconds) == (int(b), float(y))
                rows.append(Row(f"run {number}: {claim.group(0)}", good, "; ".join(c.line for c in lines) or "no count line in its log"))
            for claim in plain:
                good = any((c.passed, round(c.seconds, 2)) == (int(claim.group(1)), round(float(claim.group(2)), 2)) for c in lines)
                rows.append(Row(f"run {number}: {claim.group(0)}", good, "; ".join(c.line for c in lines) or "no count line in its log"))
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

    session = base or session_base(ask)
    if session:
        rows += guard_rows(session, ask)
        rows += method_rows(text, session, ask)
    else:
        rows.append(Row("the session's commits", False, "no --base and no earlier hand-off commit found: the invariants guard and the M-entries were not checked"))
    return rows


def table(rows: list[Row]) -> str:
    lines = ["| # | Claim | Result | Detail |", "|---|---|---|---|"]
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
    rows = verify(Path(argv[0]).read_text(encoding="utf-8"), branch=branch, base=base)
    print(table(rows))
    return 1 if any(not r.ok for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
