"""The item list, the progress log and the decision queue (chunk 6 item B8, ``docs/research/build-method.md``, section 5).

    python tools/items.py list [--chunk C]                      one line per item: id, status, route (and a raised
                                                                level, item M-R1), session, commits, title
    python tools/items.py start ID --session S                  the item in progress, HEAD recorded as its base commit
                                                                (item M-R15); refuses a sixth item in session S
                                                                (decision 54) and a second item in progress at once
    python tools/items.py pass ID --commit SHA [--commit SHA ...] --reviewer TEXT [--explore TEXT] [--sequential REVIEWER HAMILTON]
                         [--allowance TEXT]
                                                                passed, with its commits, the `gate.py full` record of
                                                                HEAD's tree (and the `screen` record, if any) and the verdicts;
                                                                the full record's counts written into
                                                                tests/rising_counts.txt where they rose (item M-R11);
                                                                an item that changed a checker file passes only on
                                                                gates and checks run with it at the item's base
                                                                (item M-R15, tools/base_judge.py); then the item's usage
                                                                row in the log: its tokens as `usage_report.py --by-item
                                                                --item ID` reads them, and the weekly allowance at its
                                                                start and pass as --allowance gives it (item M-R27)
    python tools/items.py shown ID --session S TEXT              a start-only change's effect (the settings, a new hook)
                                                                as a fresh session after the item saw it (item M-R15)
    python tools/items.py block ID --question TEXT --option TEXT [--option TEXT ...]
                                                                blocked on a new queue entry, the first option the
                                                                recommendation; refuses a fourth blocked item
    python tools/items.py answer QID --decision N [--at "YYYY-MM-DD HH:MM"]
                                                                a queue entry answered by a numbered decision
    python tools/items.py finding CHUNK TEXT [--item ID]        an escaped defect: a finding at the chunk's end
    python tools/items.py method TEXT --session S [--commit SHA] [--chunk C]
                                                                an M-entry (decision 137) appended to the chunk's
                                                                decisions file with the date, the session and the
                                                                commit (HEAD when none is given); TEXT carries its
                                                                parts "Before:", "After:", "Evidence:" and "Risk:"
                                                                (with the guard that still covers it), or it is refused
    python tools/items.py sync                                  the gate runs and nights not yet in the progress log,
                                                                appended (a night's defects queued)
    python tools/items.py metrics [--chunk C] [--offline]       items per day, rework, red runs, escaped defects,
                                                                Dwayne-minutes per item, every gate run's level and minutes

``docs/progress/items.json`` holds the items (id, chunk, title, SPEC section, status ``todo``, ``in-progress``,
``passed`` or ``blocked``, the queue rows blocking it now and every row it ever raised, the sessions that started it,
its commits and the fix commits made after it first passed,
its gate record, the reviewer's and the explore pass's verdicts, its dates) and the escaped defects.
``docs/progress/log.md`` gets one line per event, appended here and never edited by hand; every event first appends
the gate runs ``tools/gate.py`` has listed in ``.gate/runs.jsonl`` (git-ignored) since the last one, so the
committed log holds every gate run's level and minutes (decision 113) without a gate run ever writing a tracked file;
the nights ``tools/nightly.py`` listed in ``.gate/nightly/nights.jsonl`` are folded the same way, each night's line
into the log and each of its defects into the queue (chunk 6 item B10).
``docs/decisions/queue.md`` is the decision queue: one row per question for Dwayne (id, asked, the item it blocks,
the question, the options with the recommendation first, answered, the decision). Nothing here writes while a gate run
holds ``.gate/run.lock``: the run's tree would change under it (decision 114).

Targets (build-method.md): rework under 20 %, red runs under 10 %, escaped defects under 5 a chunk, Dwayne under
10 minutes an item; ``quick`` averaging over 5 minutes reopens test selection (decision 113).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import base_judge  # noqa: E402  (item M-R15: a change never judges itself; the item's base and the refusal)
import item_check  # noqa: E402  (decision 535, item M-R13: the pass reads the item-check record)

REPO = Path(__file__).resolve().parents[1]
# Decision 535 for --sequential: a FAIL anywhere in Mr. Hamilton's verdict ("Overall: FAIL", "1 FAIL, 2 FLAG"), but
# "no FAIL", "0 FAIL" or "not FAIL", holds the pass unless the verdict says "fixed in <sha>" or "decided by decision N".
_HAMILTON_FAIL = re.compile(r"(?<!\bno )(?<!\b0 )(?<!\bnot )\bFAIL\w*", re.IGNORECASE)
# Decision 428's guardrail 4 on the sequential path: Mr. Hamilton's verdict names his overall word, or it is "not checked".
_OVERALL = re.compile(r"\b(PASS|FLAG|FAIL)\w*", re.IGNORECASE)
_SETTLED = re.compile(r"\bfixed in [0-9a-f]{7,40}\b|\bdecided by decision \d+\b", re.IGNORECASE)
# Item M-R15 (item-check rounds 1 and 2): the modules the pass runs from its own folder. Their versions are checked
# against the item's base here, in the pass's own code, and not through base_judge.py, which may be the item's change.
PASS_MODULES = ("tools/items.py", "tools/item_check.py", "tools/base_judge.py", "tools/gate_counts.py")
ITEMS = Path("docs") / "progress" / "items.json"
LOG = Path("docs") / "progress" / "log.md"
QUEUE = Path("docs") / "decisions" / "queue.md"
RUNS = Path(".gate") / "runs.jsonl"
NIGHTS = Path(".gate") / "nightly" / "nights.jsonl"
RUN_LOCK = Path(".gate") / "run.lock"
STATUSES = ("todo", "in-progress", "passed", "blocked")
M_PARTS = ("Before:", "After:", "Evidence:", "Risk:")
M_HEADING = "#### Method changes (M-entries, decision 137)"
M_PREAMBLE = (
    "A build session that changes a working rule, a method tool, a script, a hook's behaviour or the session prompt's shape (the invariants of "
    "`docs/research/build-method-autonomy.md` section 3 out of its reach) logs it here as M1, M2 and so on: the rule before and after, the evidence, "
    "the risk and the guard that still covers it, the commit."
)
_M_LINE = re.compile(r"^- \*\*M(\d+)\b")
ROUTE_DEFAULT = "B"  # an item whose entry names no route is route B (decision 318; tools/routes.py holds the routes)
MAX_ITEMS_A_SESSION = 5
MAX_BLOCKED = 3
QUICK_MINUTES_LIMIT = 5.0
_GATE_LINE = re.compile(
    r"^- (?P<at>[\d-]+ [\d:]+) gate (?P<level>\w+)(?: for (?P<asked>\w+))?: (?P<result>passed|failed)\b.*, (?P<minutes>[\d.]+) min"
    r"(?: \((?:(?P<waited>[\d.]+) min of it the idle-input wait)?(?:, )?(?:(?P<held>[\d.]+) min of it its tests' holds)?\))? \(run (?P<run>[\w-]+)\)$"
)
_QUEUE_ROW = re.compile(r"^\| (?P<id>Q\d+) \|")
_NIGHT_LINE = re.compile(r"^- [\d-]+ [\d:]+ nightly [\d-]+ \(night (?P<night>[\w-]+)\):")

LOG_HEAD = """# Progress log

One line per event, appended by `tools/items.py` (never edited by hand): an item started, passed or blocked, a queue
entry answered, an escaped defect, and every `tools/gate.py` run with its level and minutes (decision 113), copied
from `.gate/runs.jsonl` at the next event. `python tools/items.py metrics` reads it.

"""
QUEUE_HEAD = """# Decision queue

Open questions for Dwayne (build-method.md, section 5, item B8; decision 139's threshold): only decision 101's stop
list and a product-facing question (what the user sees or does) reach him. One row per question, added by
`tools/items.py block`, the first option the recommendation. A reviewer leftover, a test's shape or any other
engineering call is the builder's, settled and logged as an S-entry in the chunk's decisions file, never a row here.
The builder moves on to the next unblocked item, with at most three items blocked at once; the planner chat clears the
queue with Dwayne in his three daily windows, each answer becomes a numbered decision, and the session that records it
runs `tools/items.py answer`. Decision 101's stop list still stops a session.

| ID | Asked | Item | Question | Options (recommended first) | Answered | Decision |
|---|---|---|---|---|---|---|
"""


class ItemsError(Exception):
    """A request refused; the message is the plain sentence printed."""


Runner = Callable[[list[str]], tuple[int, str]]


def run(command: list[str]) -> tuple[int, str]:
    proc = subprocess.run(command, cwd=REPO, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return proc.returncode, proc.stdout + proc.stderr


def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def cell(text: str) -> str:
    """Text for one table cell or log line: one line, no column bar."""
    return " ".join(str(text).split()).replace("|", "/")


# ---------------------------------------------------------------------------- files
def load(repo: Path) -> dict:
    path = repo / ITEMS
    if not path.is_file():
        raise ItemsError(f"{ITEMS.as_posix()} is missing")
    return json.loads(path.read_text(encoding="utf-8"))


def save(repo: Path, data: dict) -> None:
    path = repo / ITEMS
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    temp.replace(path)


def find(data: dict, item_id: str) -> dict:
    for item in data["items"]:
        if item["id"] == item_id:
            return item
    raise ItemsError(f"there is no item {item_id} in {ITEMS.as_posix()}")


def check_unlocked(repo: Path) -> None:
    """Refuse to write while a gate run reads the worktree (its tree would change under it)."""
    try:
        lock = json.loads((repo / RUN_LOCK).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from desktop_lock import pid_alive

    if isinstance(lock.get("pid"), int) and pid_alive(lock["pid"]):
        raise ItemsError(f"a gate run ({lock.get('level', '?')}, pid {lock['pid']}) is reading the worktree: run this again when it ends")


def append_log(repo: Path, lines: list[str]) -> None:
    path = repo / LOG
    text = path.read_text(encoding="utf-8") if path.is_file() else LOG_HEAD
    if not text.endswith("\n"):
        text += "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text + "".join(f"{line}\n" for line in lines), encoding="utf-8")


def gate_runs(repo: Path) -> list[dict]:
    """The runs ``tools/gate.py`` listed in ``.gate/runs.jsonl``, oldest first (a line it cannot read is skipped)."""
    path = repo / RUNS
    out = []
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out


def logged_runs(repo: Path) -> list[dict]:
    """The gate runs already in the progress log, read back from their lines."""
    path = repo / LOG
    if not path.is_file():
        return []
    return [m.groupdict() for m in map(_GATE_LINE.match, path.read_text(encoding="utf-8").splitlines()) if m]


def gate_line(entry: dict) -> str:
    asked = f" for {entry['asked']}" if entry.get("asked") and entry["asked"] != entry["level"] else ""
    result = "passed" if entry.get("ok") else "failed"
    detail = f", {entry['count']} passed in {entry['seconds']} s" if entry.get("count") else ""
    if entry.get("stopped"):  # item M-R26: a level a red phase one stopped; its count is phase one's, never the whole count
        detail = f", phase one alone: {entry.get('count') or 0} passed in {entry.get('seconds')} s"
    note = f", {cell(entry['note'])}" if entry.get("note") else ""
    apart = [f"{entry['waited']} min of it the idle-input wait"] if entry.get("waited") else []  # decision 261; M-J's review, major 3
    apart += [f"{entry['held']} min of it its tests' holds"] if entry.get("held") else []  # item M-R27 (c)
    waited = f" ({', '.join(apart)})" if apart else ""
    return f"- {entry['end']} gate {entry['level']}{asked}: {result}{detail}{note}, {entry['minutes']} min{waited} (run {entry['run']})"


def sync(repo: Path) -> list[str]:
    """The gate runs not yet in the progress log, as log lines."""
    seen = {r["run"] for r in logged_runs(repo)}
    return [gate_line(e) for e in gate_runs(repo) if e.get("run") and e["run"] not in seen]


def nights(repo: Path) -> list[dict]:
    """The nights ``tools/nightly.py`` listed in ``.gate/nightly/nights.jsonl``, oldest first (a line it cannot read is
    skipped)."""
    path = repo / NIGHTS
    out = []
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out


def fold_nights(repo: Path) -> list[str]:
    """The nights not yet in the progress log, as log lines; each night's defects become queue rows here, their ids
    added to the night's line, and a defect whose key is in an open nightly row's question is named again instead of
    queued twice. Called after ``check_unlocked``."""
    path = repo / LOG
    logged = {m.group("night") for m in map(_NIGHT_LINE.match, path.read_text(encoding="utf-8").splitlines()) if m} if path.is_file() else set()
    lines: list[str] = []
    rows: list[dict] | None = None
    for night in nights(repo):
        if not night.get("night") or night["night"] in logged or not night.get("line"):
            continue
        logged.add(night["night"])
        added = []
        for defect in night.get("defects", []):
            rows = queue_rows(repo) if rows is None else rows
            key = cell(defect.get("key", ""))
            same = next((r for r in rows if key and r["item"] == "nightly" and not r["answered"] and key in r["question"]), None)
            if same is not None:  # the same failure, still open (Hypothesis replays a kept example first): named, not queued twice
                added.append(f"{same['id']} again")
                continue
            qid = f"Q{max([int(r['id'][1:]) for r in rows] + [0]) + 1}"
            listed = "; ".join(f"({n}) {cell(o)}{' (recommended)' if n == 1 else ''}" for n, o in enumerate(defect.get("options", []), 1))
            rows.append({"id": qid, "asked": now(), "item": "nightly", "question": cell(defect.get("question", "")), "options": listed, "answered": "", "decision": ""})
            added.append(qid)
        lines.append(night["line"] + (f" ({', '.join(added)} in the queue)" if added else ""))
    if rows is not None:
        write_queue(repo, rows)
    return lines


def record(repo: Path, event: list[str]) -> None:
    """Append the pending gate runs and nights, then this event's lines."""
    append_log(repo, sync(repo) + fold_nights(repo) + event)


# ---------------------------------------------------------------------------- the queue
def queue_rows(repo: Path) -> list[dict]:
    path = repo / QUEUE
    rows = []
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            if _QUEUE_ROW.match(line):
                parts = [p.strip() for p in line.strip().strip("|").split(" | ")]
                parts += [""] * (7 - len(parts))
                rows.append(dict(zip(("id", "asked", "item", "question", "options", "answered", "decision"), parts)))
    return rows


def write_queue(repo: Path, rows: list[dict]) -> None:
    path = repo / QUEUE
    head = QUEUE_HEAD
    if path.is_file():
        text = path.read_text(encoding="utf-8")
        cut = text.find("| ID |")
        if cut >= 0:
            head = text[:cut] + QUEUE_HEAD[QUEUE_HEAD.index("| ID |"):]
    body = "".join(f"| {r['id']} | {r['asked']} | {r['item']} | {r['question']} | {r['options']} | {r['answered']} | {r['decision']} |\n" for r in rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(head + body, encoding="utf-8")


# ---------------------------------------------------------------------------- commands
def cmd_list(repo: Path, chunk: str | None = None) -> list[str]:
    data = load(repo)
    lines = []
    for item in data["items"]:
        if chunk and item["chunk"] != chunk:
            continue
        commits = ", ".join(item.get("commits", []) + [f"{c} (fix)" for c in item.get("rework", [])]) or "-"
        sessions = ",".join(item.get("sessions", [])) or "-"
        route = f"route {item.get('route') or ROUTE_DEFAULT}" + (f" at {item['effort']}" if item.get("effort") else "")  # item M-R1, decision 318
        lines.append(f"{item['id']:<4} {item['status']:<11} {route} session {sessions:<4} {commits:<24} {item['title']}")
    return lines


def cmd_start(repo: Path, item_id: str, session: str) -> list[str]:
    data = load(repo)
    item = find(data, item_id)
    busy = [i["id"] for i in data["items"] if i["status"] == "in-progress" and i["id"] != item_id]
    if busy:
        raise ItemsError(f"{busy[0]} is in progress: one item at a time, so pass or block it before starting {item_id}")
    started = [i["id"] for i in data["items"] if session in i.get("sessions", [])]
    if item_id not in started and len(started) >= MAX_ITEMS_A_SESSION:
        raise ItemsError(f"session {session} has started {len(started)} items ({', '.join(started)}): a sixth waits for the next session (decision 54)")
    reopened = item["status"] == "passed"
    if item["status"] == "in-progress":
        # a session that continues an item an earlier one started: its name is recorded, so tools/make_prompt.py names
        # the session after it (M16: PP18 continued E5f with nothing written, and its prompt named the next one PP18)
        item.setdefault("sessions", [])
        if session in item["sessions"]:
            return [f"{item_id} is in progress in session {session} already"]
        item["sessions"].append(session)
        check_unlocked(repo)
        save(repo, data)
        record(repo, [f"- {now()} start {item_id}: continued in session {session}"])
        return [f"{item_id} continued in session {session} ({len(set(started) | {item_id})} of {MAX_ITEMS_A_SESSION} items this session)"]
    item["status"] = "in-progress"
    item.setdefault("sessions", [])
    if session not in item["sessions"]:
        item["sessions"].append(session)
    item.setdefault("started", now()[:10])
    head = base_judge.head_of(repo)
    if head and not item.get("base"):
        # item M-R15: the checks judge the item's checker files as they stood here. A fix after a pass and an item taken up
        # again after a block keep it, so the item's own earlier checker change never judges its fix (item-check round 4,
        # row 1); the cost, other items' later changes judged at this base too, fails closed (S269 (1), for the planner chat)
        item["base"] = head
    item["blocked_by"] = None
    check_unlocked(repo)
    save(repo, data)
    what = "reopened for a fix" if reopened else "started"
    record(repo, [f"- {now()} start {item_id}: {what} in session {session}"])
    return [f"{item_id} {what} in session {session} ({len(set(started) | {item_id})} of {MAX_ITEMS_A_SESSION} items this session)"]


def gate_entry(repo: Path, runner: Runner, judged: str | None = None) -> dict:
    """The ``full`` record (and the ``screen`` one, if any) of HEAD's tree, from ``.gate/records``; of the judged tree
    when the item changed a gate file the gate holds at its base (item M-R15, ``base_judge.judged_tree``)."""
    if judged:
        tree = judged
    else:
        code, tree = runner(["git", "rev-parse", "HEAD^{tree}"])
        if code:
            raise ItemsError(f"git rev-parse failed: {tree.strip()}")
        tree = tree.strip()
    try:
        levels = json.loads((repo / ".gate" / "records" / f"{tree}.json").read_text(encoding="utf-8"))["levels"]
    except (OSError, ValueError, KeyError):
        levels = {}
    if "full" not in levels:
        if judged:
            raise ItemsError(f"the judged tree {tree[:12]} has no `gate.py full` record: run `python tools/base_judge.py gate full <item>` (item M-R15)")
        raise ItemsError(f"HEAD's tree {tree[:12]} has no `gate.py full` record: an item passes only on a green full gate of its final tree")
    stopped = [level for level in ("full", "screen") if isinstance(levels.get(level), dict) and levels[level].get("stopped")]
    if stopped:  # item M-R26: gate.py writes no record for such a level; one that says it stopped is never a pass record
        raise ItemsError(
            f"the {stopped[0]} record of the tree {tree[:12]} is of a level that stopped after phase one: its count is phase one's, never the whole "
            "count, so it is no pass record (item M-R26)"
        )
    out = {"tree": tree}
    for level in ("full", "screen"):
        if level in levels:
            entry = levels[level]
            out[level] = {"count": entry["count"], "seconds": entry["seconds"], "head": entry["head"][:7], "date": entry["date"]}
    if isinstance(levels["full"].get("counts"), dict):
        out["counts"] = levels["full"]["counts"]  # what the full level measured (tools/gate_counts.py, item M-R11)
    return out


def raise_counts(repo: Path, measured: dict | None) -> list[str]:
    """Item M-R11: each figure of ``tests/rising_counts.txt`` the full gate's measured counts rose past, written up to
    them (never down; the file rides with the next commit)."""
    if not measured:
        return []
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import gate_counts

    rose = gate_counts.rise(repo, measured)
    return [f"the counts that only rise, written in {gate_counts.COUNTS_FILE}: " + ", ".join(rose)] if rose else []


def checked(repo: Path, item_id: str, sequential: tuple[str, str] | None) -> str:
    """The item's check as decision 535 has it: its item-check record, or the sequential trial's two verdicts named;
    the sentence that refuses the pass otherwise (item M-R13)."""
    if sequential is None:
        why = item_check.check(repo, item_id)
        if why:
            raise ItemsError(why)
        return f"item-check {(item_check.load(repo, item_id) or {}).get('run', '?')}"
    reviewer, hamilton = (" ".join(v.split()) for v in sequential)
    if not reviewer or not hamilton:
        raise ItemsError(f"{item_id}'s --sequential names the reviewer's verdict and then Mr. Hamilton's, both")
    try:
        held = item_check.hold_sentence(item_id, item_check.load(repo, item_id))  # an earlier item-check's open FAIL still holds
    except item_check.CheckError as exc:
        raise ItemsError(str(exc)) from None
    if held:
        raise ItemsError(held)
    if hamilton.lower().startswith("not checked") or not _OVERALL.search(hamilton):
        raise ItemsError(
            f"{item_id}'s Mr. Hamilton verdict names no overall PASS, FLAG or FAIL ({hamilton[:80]}): a lens that returned nothing is not checked, "
            "and the item does not pass on it (decision 428's guardrail 4)"
        )
    if _HAMILTON_FAIL.search(hamilton) and not _SETTLED.search(hamilton):
        raise ItemsError(
            f"{item_id} holds Mr. Hamilton's FAIL neither fixed nor decided ({hamilton[:120]}): fix it and name 'fixed in <sha>', or name "
            "'decided by decision <N>' for the planner chat's decision, or stop the item for it (invariant 11)"
        )
    return f"sequential: the reviewer {reviewer}; hamilton {hamilton}"


def _blob(data: bytes) -> str:
    data = data.replace(b"\r\n", b"\n")  # as the repository stores a text file
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def _listed(repo: Path, rev: str) -> dict[str, str]:
    proc = subprocess.run(["git", "ls-tree", rev, "--", *PASS_MODULES], cwd=repo, capture_output=True, text=True)
    if proc.returncode:
        raise ItemsError(f"git ls-tree {rev[:7]} failed: {proc.stderr.strip()}")
    return {line.split("\t", 1)[1]: line.split()[2] for line in proc.stdout.splitlines() if "\t" in line}


def _top(repo: Path) -> bool:
    """Whether ``repo`` is the top of a git work tree (a test's scratch folder inside one is not), by this file's own git."""
    proc = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=repo, capture_output=True, text=True)
    return proc.returncode == 0 and Path(proc.stdout.strip()).resolve() == repo.resolve()


def pass_modules_refusal(repo: Path, item_id: str, base: str, folder: Path) -> str | None:
    """Item M-R15: the pass is judged by the modules it runs from ``folder`` (the running items.py's) as they stood at
    the item's base; a module the repository holds at its base or at HEAD that ``folder`` holds in another version
    refuses the pass, whatever the item's own base_judge.py says it changed (item-check round 2, row 2)."""
    at_base, at_head = _listed(repo, base), _listed(repo, "HEAD")
    for path in PASS_MODULES:
        if path not in at_base and path not in at_head:
            continue  # a repository without the pass's tools (a test's scratch repository)
        loaded = folder / Path(path).name
        if (_blob(loaded.read_bytes()) if loaded.is_file() else None) != at_base.get(path):
            return (
                f"{item_id}'s pass runs {path} in a version that is not its base's {base[:7]}: its pass is judged by {path} as it stood at the base, "
                f"with the pass's other modules: run `python tools/base_judge.py run {item_id} items pass {item_id} ...` (item M-R15: a change never judges itself)"
            )
    return None


def cmd_pass(
    repo: Path, item_id: str, commits: list[str], reviewer: str, explore: str | None, runner: Runner = run, sequential: tuple[str, str] | None = None
) -> list[str]:
    data = load(repo)
    item = find(data, item_id)
    if item["status"] != "in-progress":
        raise ItemsError(f"{item_id} is {item['status']}, not in progress: start it first")
    if not commits:
        raise ItemsError(f"{item_id} needs its commits (--commit SHA)")
    if not reviewer.strip():
        raise ItemsError(f"{item_id} needs the reviewer's verdict (--reviewer)")
    # item M-R15: a change never judges itself. The modules this pass runs are checked first, by this file's own code against
    # the base it reads itself, before base_judge.py (which may be the item's change) is asked anything (item-check round 3, row 1)
    if item.get("base"):
        if not _top(repo):  # refused here, not left to base_judge.py (item-check round 4, notes 13 and 19)
            raise ItemsError(f"{repo} is not the top of a git work tree, so the pass cannot check the modules it runs against {item_id}'s base (item M-R15)")
        why = pass_modules_refusal(repo, item_id, item["base"], Path(__file__).resolve().parent)
        if why:
            raise ItemsError(why)
    try:
        judged = base_judge.judgement(repo, item_id, item)
        why = base_judge.commits_refusal(repo, item_id, judged, commits) if judged else None
    except base_judge.JudgeError as exc:
        raise ItemsError(str(exc)) from None
    if why:
        raise ItemsError(why)
    check = checked(repo, item_id, sequential)
    short = []
    for sha in commits:
        code, out = runner(["git", "rev-parse", "--verify", "--quiet", f"{sha}^{{commit}}"])
        if code:
            raise ItemsError(f"{sha} is not a commit here")
        short.append(out.strip()[:7])
    try:
        if judged and judged.changed:
            why = base_judge.refusal(repo, item_id, judged, item_check.load(repo, item_id), sequential is not None)
            if why:
                raise ItemsError(why)
    except (base_judge.JudgeError, item_check.CheckError) as exc:
        raise ItemsError(str(exc)) from None
    gate = gate_entry(repo, runner, judged.gate_tree if judged and judged.changed else None)
    start_only = base_judge.start_only_paths(repo, judged) if judged and judged.changed else []
    fix = bool(item.get("passed"))
    key = "rework" if fix else "commits"
    item.setdefault(key, [])
    item[key] += [c for c in short if c not in item[key]]
    item["status"] = "passed"
    item["gate"] = gate
    item["reviewer"] = cell(reviewer)
    item["check"] = cell(check)
    if explore is not None:
        item["explore"] = cell(explore)
    if judged and judged.changed:
        # pass_by: the items.py that ran this pass, a trace of a pass run outside the base copy (item-check round 3, rows 5 and 7)
        item["judged"] = {
            "base": judged.base[:7],
            "changed": list(judged.changed),
            "tree": judged.gate_tree[:12],
            "pass_by": _blob(Path(__file__).read_bytes()),
        }
    elif "judged" in item:
        del item["judged"]  # a fix that changed no checker file keeps no earlier pass's block (item-check round 4, note 17)
    if start_only:
        item["start_only"] = start_only
    item.setdefault("passed", now()[:10])
    if fix:
        item["fixed"] = now()[:10]
    check_unlocked(repo)
    counts = gate.pop("counts", None)
    try:  # before the pass is saved: a counts file that cannot be written leaves the item in progress (the M-R11 review's note)
        rose = raise_counts(repo, counts)
    except OSError as exc:
        raise ItemsError(f"tests/rising_counts.txt could not be written ({exc}): {item_id} is still in progress") from exc
    save(repo, data)
    full = gate["full"]
    record(repo, [f"- {now()} pass {item_id}: {'fix ' if fix else ''}{', '.join(short)}; full {full['count']} passed in {full['seconds']} s at {full['head']}; reviewer: {cell(reviewer)}"])
    shown = (
        [f"{', '.join(start_only)} act from a session's start: show the effect in the next fresh session (`items.py shown {item_id} --session <S> TEXT`)"]
        if start_only
        else []
    )
    return [f"{item_id} passed{' again after its fix' if fix else ''}: {', '.join(short)}; full {full['count']} passed in {full['seconds']} s", pass_words(item_id), *rose, *shown]


def usage_row(repo: Path, item_id: str, runner: Runner = run) -> str:
    """Item M-R27 (b): the item's tokens in this session, as ``usage_report.py --by-item --item`` prints them, or why they
    were not read. The report runs as a process of its own, so nothing in it reaches the pass; Claude Code names the
    session by ``CLAUDE_CODE_SESSION_ID`` (its title need not hold the session's name in the log)."""
    session = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    if not session:
        return "not read (no CLAUDE_CODE_SESSION_ID: not run in a Claude Code session)"
    try:
        name = (find(load(repo), item_id).get("sessions") or ["?"])[-1]
        tool = Path(__file__).resolve().with_name("usage_report.py")
        code, out = runner([sys.executable, str(tool), "--session", session, "--by-item", "--name", name, "--item", item_id, "--log", str(repo / LOG)])
    except (ItemsError, OSError, ValueError) as exc:
        return f"not read ({cell(str(exc))[:160]})"
    rows = [line.split(":", 1)[1] for line in out.splitlines() if line.startswith(f"{item_id}:")]
    return f"session {name} {cell(rows[0])}" if code == 0 and rows else f"not read ({cell(out)[-160:]})"


def log_usage(repo: Path, item_id: str, usage: str, allowance: str | None) -> list[str]:
    """The item's usage row in the progress log, beside its pass."""
    given = cell(allowance or "") or "not given (get_usage's weekly percentages at the item's start and pass: --allowance)"
    append_log(repo, [f"- {now()} usage {item_id}: {usage}; weekly allowance {given}"])
    return [f"usage {item_id}: {usage}; weekly allowance {given}"]


def pass_words(item_id: str) -> str:
    """Decision 572 (item M-R31): the words that run the hosted ui job on the commit carrying this pass."""
    return f"the commit that carries this pass names 'item pass {item_id}' in its subject, which runs the hosted ui job (decision 572); no other commit's message holds those words"


def cmd_shown(repo: Path, item_id: str, session: str, text: str) -> list[str]:
    """Item M-R15: a start-only change's effect as a fresh session after the item saw it; not the item's pass."""
    data = load(repo)
    item = find(data, item_id)
    if not item.get("start_only"):
        raise ItemsError(f"{item_id} changed no file a session reads at its start: there is nothing to show")
    if session in item.get("sessions", []):
        raise ItemsError(
            f"{item_id}'s start-only change ({', '.join(item['start_only'])}) is shown by a fresh session started after it, not by session {session}, which worked on it"
        )
    if not text.strip():
        raise ItemsError("say what the fresh session saw")
    item["shown"] = {"session": session, "date": now(), "text": cell(text)}
    check_unlocked(repo)
    save(repo, data)
    record(repo, [f"- {now()} shown {item_id}: in session {session}: {cell(text)}"])
    return [f"{item_id}: the start-only change's effect recorded as shown in session {session}"]


def cmd_block(repo: Path, item_id: str, question: str, options: list[str]) -> list[str]:
    data = load(repo)
    item = find(data, item_id)
    blocked = [i["id"] for i in data["items"] if i["status"] == "blocked"]
    if item_id not in blocked and len(blocked) >= MAX_BLOCKED:
        raise ItemsError(f"three items are blocked already ({', '.join(blocked)}): stop and ask Dwayne rather than queue a fourth")
    if not options:
        raise ItemsError("a queue entry needs its options, the recommendation first (--option)")
    rows = queue_rows(repo)
    qid = f"Q{max([int(r['id'][1:]) for r in rows] + [0]) + 1}"
    listed = "; ".join(f"({n}) {cell(o)}{' (recommended)' if n == 1 else ''}" for n, o in enumerate(options, 1))
    rows.append({"id": qid, "asked": now(), "item": item_id, "question": cell(question), "options": listed, "answered": "", "decision": ""})
    open_rows = (item.get("blocked_by") or []) if item["status"] == "blocked" else []
    item["status"] = "blocked"
    item["blocked_by"] = [*([open_rows] if isinstance(open_rows, str) else open_rows), qid]  # a second question keeps the first
    item["questions"] = [*item.get("questions", []), qid]  # every row raised for the item, kept once it is answered
    check_unlocked(repo)
    save(repo, data)
    write_queue(repo, rows)
    record(repo, [f"- {now()} block {item_id}: {qid}, {cell(question)}"])
    return [f"{item_id} blocked on {qid}; the builder moves to the next unblocked item"]


def cmd_answer(repo: Path, qid: str, decision: str, at: str | None) -> list[str]:
    rows = queue_rows(repo)
    for row in rows:
        if row["id"] == qid:
            break
    else:
        raise ItemsError(f"there is no {qid} in {QUEUE.as_posix()}")
    if row["answered"]:
        raise ItemsError(f"{qid} was answered at {row['answered']} (decision {row['decision']})")
    row["answered"] = at or now()
    row["decision"] = str(decision)
    check_unlocked(repo)
    write_queue(repo, rows)
    record(repo, [f"- {now()} answer {qid}: decision {decision}, answered {row['answered']}"])
    return [f"{qid} answered by decision {decision}"]


def cmd_finding(repo: Path, chunk: str, text: str, item_id: str | None) -> list[str]:
    data = load(repo)
    if item_id:
        find(data, item_id)
    data.setdefault("findings", []).append({"chunk": chunk, "date": now()[:10], "item": item_id, "text": cell(text)})
    check_unlocked(repo)
    save(repo, data)
    record(repo, [f"- {now()} finding {chunk}{' ' + item_id if item_id else ''}: {cell(text)}"])
    return [f"escaped defect recorded for {chunk}"]


def decisions_file(repo: Path, chunk: str | None) -> Path:
    """The chunk's decisions file: ``--chunk``, else the in-progress item's chunk, else the last item's."""
    if not chunk:
        data = load(repo)
        current = [i for i in data["items"] if i["status"] == "in-progress"] or data["items"][-1:]
        if not current:
            raise ItemsError("no item to take the chunk from: pass --chunk")
        chunk = current[0]["chunk"]
    return repo / "docs" / "status" / f"{chunk}-decisions.md"


def cmd_method(repo: Path, text: str, session: str, commit: str | None, chunk: str | None, runner: Runner = run) -> list[str]:
    missing = [p for p in M_PARTS if p not in text]
    if missing:
        raise ItemsError(f"an M-entry carries the rule before and after, the evidence, and the risk with the guard that still covers it: missing {', '.join(missing)}")
    code, out = runner(["git", "rev-parse", "--verify", "--quiet", f"{commit or 'HEAD'}^{{commit}}"])
    if code:
        raise ItemsError(f"{commit or 'HEAD'} is not a commit here")
    sha = out.strip()[:7]
    path = decisions_file(repo, chunk)
    if not path.is_file():
        raise ItemsError(f"{path.relative_to(repo).as_posix()} is missing: the chunk's decisions file holds the M-entries")
    lines = path.read_text(encoding="utf-8").rstrip("\n").split("\n")
    numbers = [int(m.group(1)) for m in map(_M_LINE.match, lines) if m]
    name = f"M{max(numbers, default=0) + 1}"
    entry = f"- **{name} (session {session}, {now()[:10]}):** {' '.join(text.split())} Commit: `{sha}`."
    heading = next((i for i, line in enumerate(lines) if line.startswith(M_HEADING.split(" (")[0])), None)
    if heading is None:
        lines += ["", M_HEADING, "", M_PREAMBLE]
        heading = len(lines) - 3
    end = next((i for i in range(heading + 1, len(lines)) if lines[i].startswith("#")), len(lines))  # the section's end, before a later heading
    while end > heading + 1 and not lines[end - 1].strip():
        end -= 1
    lines[end:end] = [entry] if lines[end - 1].strip() else ["", entry]
    if end + 1 < len(lines) and lines[end + 1].strip():
        lines.insert(end + 1, "")
    check_unlocked(repo)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    record(repo, [f"- {now()} method {name} (session {session}, {sha}): {cell(text)[:160]}"])
    return [f"{name} appended to {path.relative_to(repo).as_posix()} (session {session}, commit {sha})"]


def cmd_sync(repo: Path) -> list[str]:
    lines = sync(repo)
    check_unlocked(repo)
    folded = fold_nights(repo)
    append_log(repo, lines + folded)
    return [f"{len(lines)} gate run(s) appended to {LOG.as_posix()}" + (f", and {len(folded)} night(s)" if folded else "")]


def minutes_between(start: str, end: str) -> float:
    fmt = "%Y-%m-%d %H:%M"
    return (datetime.strptime(end, fmt) - datetime.strptime(start, fmt)).total_seconds() / 60


def run_results(shas: list[str], runner: Runner) -> list[dict] | str:
    """Every Actions run of these commits (``gh run list --commit``), or why they could not be read."""
    out = []
    for sha in shas:
        code, full = runner(["git", "rev-parse", f"{sha}^{{commit}}"])
        if code:
            return f"{sha} is not a commit here"
        code, text = runner(["gh", "run", "list", "--commit", full.strip(), "--workflow", "tests.yml", "--json", "number,databaseId,status,conclusion,attempt"])  # decision 235
        if code:
            return f"gh run list failed: {cell(text)[:120]}"
        out += json.loads(text or "[]")
    return out


def cmd_metrics(repo: Path, chunk: str | None = None, offline: bool = False, runner: Runner = run) -> list[str]:
    data = load(repo)
    items = [i for i in data["items"] if not chunk or i["chunk"] == chunk]
    passed = [i for i in items if i.get("passed")]
    lines = [f"items: {len(passed)} passed of {len(items)}" + (f" in {chunk}" if chunk else "")]
    per_day = Counter(i["passed"] for i in passed)
    if per_day:
        lines.append("items per day: " + ", ".join(f"{day} {n}" for day, n in sorted(per_day.items())))
    commits = sum(len(i.get("commits", [])) for i in items)
    fixes = sum(len(i.get("rework", [])) for i in items)
    total = commits + fixes
    rate = 100 * fixes / total if total else 0.0
    lines.append(f"rework: {fixes} fix commit(s) for an item already passed of {total} item commits ({rate:.0f} %; target under 20 %)")
    if offline:
        lines.append("red runs: not read (--offline)")
    else:
        runs = run_results([c for i in items for c in i.get("commits", []) + i.get("rework", [])], runner)
        if isinstance(runs, str):
            lines.append(f"red runs: not read ({runs})")
        else:
            done = [r for r in runs if r.get("status") == "completed"]
            red = [r for r in done if r.get("conclusion") != "success"]
            share = 100 * len(red) / len(done) if done else 0.0
            named = ", ".join(f"run {r['number']} ({r['databaseId']})" for r in red)
            lines.append(f"red runs: {len(red)} of {len(done)} completed runs on the items' commits ({share:.0f} %; target under 10 %)" + (f": {named}" if named else ""))
    findings = [f for f in data.get("findings", []) if not chunk or f["chunk"] == chunk]
    by_chunk = Counter(f["chunk"] for f in findings)
    lines.append("escaped defects: " + (", ".join(f"{c} {n}" for c, n in sorted(by_chunk.items())) or "none recorded") + " (target under 5 a chunk)")
    ids = {i["id"] for i in items}
    answered = [r for r in queue_rows(repo) if r["answered"] and r["item"] in ids]
    if answered:
        spent = sum(minutes_between(r["asked"], r["answered"]) for r in answered)
        lines.append(f"Dwayne-minutes per item: {spent / max(len(passed), 1):.1f} ({len(answered)} answered question(s), {spent:.0f} min from asked to answered; target under 10)")
    else:
        lines.append("Dwayne-minutes per item: 0 (no answered question in the queue; target under 10)")
    runs_seen = {r["run"]: r for r in logged_runs(repo)}
    for entry in gate_runs(repo):
        seen = runs_seen.setdefault(entry["run"], {"level": entry["level"], "minutes": str(entry["minutes"]), "waited": str(entry.get("waited") or 0),
                                                   "result": "passed" if entry.get("ok") else "failed"})
        if not seen.get("held"):  # a run logged before item M-R27 has its holds in runs.jsonl alone
            seen["held"] = str(entry.get("held") or 0)
    by_level: dict[str, list[float]] = {}
    waits: dict[str, set[str]] = {}  # by level, what was left out of its runs' minutes
    for r in runs_seen.values():
        # decision 261: the idle-input wait is not the gate's own time (M-J's review, major 3), nor is a hold of its tests while
        # Dwayne is at the PC (item M-R27 (c), decision 559 (d))
        apart = {"the idle-input wait": float(r.get("waited") or 0), "the tests' holds": float(r.get("held") or 0)}
        waits.setdefault(r["level"], set()).update(name for name, minutes in apart.items() if minutes)
        by_level.setdefault(r["level"], []).append(max(float(r["minutes"]) - sum(apart.values()), 0.0))
    if not by_level:
        lines.append("gate runs: none logged yet")
    for level in sorted(by_level):
        values = by_level[level]
        mean = sum(values) / len(values)
        flag = f" ({' and '.join(sorted(waits[level]))} left out)" if waits[level] else ""
        if level == "quick" and mean > QUICK_MINUTES_LIMIT:
            flag += f": over decision 113's {QUICK_MINUTES_LIMIT:g} minutes on average, so the planner chat reopens test selection"
        lines.append(f"gate {level}: {len(values)} run(s), mean {mean:.1f} min, longest {max(values):.1f} min{flag}")
    return lines


# ---------------------------------------------------------------------------- main
def main(argv: list[str] | None = None, repo: Path = REPO) -> int:
    parser = argparse.ArgumentParser(prog="items.py", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("list")
    p.add_argument("--chunk")
    p = sub.add_parser("start")
    p.add_argument("id")
    p.add_argument("--session", required=True, help="the session's name, such as B (decision 54 counts five items a session)")
    p = sub.add_parser("pass")
    p.add_argument("id")
    p.add_argument("--commit", action="append", default=[])
    p.add_argument("--reviewer", required=True, help="the reviewer's verdict, with its findings fixed or answered")
    p.add_argument(
        "--sequential",
        nargs=2,
        metavar=("REVIEWER", "HAMILTON"),
        help="the sequential trial's two verdicts (the reviewer's, then Mr. Hamilton's), in place of the item-check record (decision 535)",
    )
    p.add_argument("--explore", help="the explore pass's verdict (UI items, once T4 exists)")
    p.add_argument("--allowance", help="get_usage's weekly percentages at the item's start and pass, for its usage row (item M-R27)")
    p = sub.add_parser("shown")
    p.add_argument("id")
    p.add_argument("--session", required=True, help="the fresh session that saw the start-only change act")
    p.add_argument("text", help="what it saw")
    p = sub.add_parser("block")
    p.add_argument("id")
    p.add_argument("--question", required=True)
    p.add_argument("--option", action="append", default=[], help="an option; the first is the recommendation")
    p = sub.add_parser("answer")
    p.add_argument("qid")
    p.add_argument("--decision", required=True)
    p.add_argument("--at", help="when Dwayne answered, YYYY-MM-DD HH:MM (default now)")
    p = sub.add_parser("finding")
    p.add_argument("chunk")
    p.add_argument("text")
    p.add_argument("--item")
    p = sub.add_parser("method")
    p.add_argument("text", help="the M-entry: Before: ... After: ... Evidence: ... Risk: ... (with the guard that still covers it)")
    p.add_argument("--session", required=True)
    p.add_argument("--commit", help="the commit that made the change (default HEAD)")
    p.add_argument("--chunk", help="the chunk whose decisions file takes it (default: the in-progress item's)")
    sub.add_parser("sync")
    p = sub.add_parser("metrics")
    p.add_argument("--chunk")
    p.add_argument("--offline", action="store_true", help="skip the red-run count (no gh)")
    args = parser.parse_args(argv)
    try:
        if args.command == "list":
            lines = cmd_list(repo, args.chunk)
        elif args.command == "start":
            lines = cmd_start(repo, args.id, args.session)
        elif args.command == "pass":
            usage = usage_row(repo, args.id)  # read before the pass line ends the item's window; it decides nothing
            lines = cmd_pass(repo, args.id, args.commit, args.reviewer, args.explore, sequential=tuple(args.sequential) if args.sequential else None)
            lines += log_usage(repo, args.id, usage, args.allowance)
        elif args.command == "shown":
            lines = cmd_shown(repo, args.id, args.session, args.text)
        elif args.command == "block":
            lines = cmd_block(repo, args.id, args.question, args.option)
        elif args.command == "answer":
            lines = cmd_answer(repo, args.qid, args.decision, args.at)
        elif args.command == "finding":
            lines = cmd_finding(repo, args.chunk, args.text, args.item)
        elif args.command == "method":
            lines = cmd_method(repo, args.text, args.session, args.commit, args.chunk)
        elif args.command == "sync":
            lines = cmd_sync(repo)
        else:
            lines = cmd_metrics(repo, args.chunk, args.offline)
    except ItemsError as exc:
        print(f"items.py {args.command}: {exc}")
        return 1
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
