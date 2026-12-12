"""The bounded tier of a commit's quick gate, and what watches it (item M-R24; decision 549 (a), Mr. Hamilton's H1 and H10).

    python tools/gate_tier.py [ITEM]    the item's quick gates, each with the reached UI test files it left to the item's
                                        full gate, and every item-end failure in one of them with the commits that left
                                        it (the item in progress when none is named): the lines for the report
    python tools/gate_tier.py failed TEST [TEST ...]
                                        a test seen failing outside the gate while the item is in progress (a plain pytest
                                        run, a hosted run, a checker's): the item's later quicks run its file as if an
                                        earlier gate had failed in it

While an item is in progress, a commit's quick gate (``tools/gate.py quick``) is this tier:

- the static checks and ``kb_gen --check``;
- the headless tests the change reaches, and for a change of a file under ``tests/``, or of a file one of them reads as
  its table, every test file on the list ``tools/gate_tree_readers.txt`` (``TREE_READERS``, decision 562 (b), S298): a
  test that reads other test files' text has no reach the import map or the reach record sees. A test that reads only
  files it names stands on an ``only`` line and runs where one of them changes; the list's own test runs for any change
  of a module in ``tools/`` too, which may gain a walk of the tree;
- the smoke set;
- every changed test file, a changed UI test file again at 1024 x 728;
- every reached test file holding a test that failed earlier in the item, at any level (``failed_earlier``).

The other UI test files the change reaches are left to the item's full gate, which runs the whole suite: a fault in one is
found at the item's end, not at its commit (an exception to decision 328, X1's question). An item passes, and a session
hands off, only on a full record of its final tree (``tools/items.py pass``, ``tools/hooks/push_gate.py``). With no item
in progress there is no item's full gate to come, so nothing is left: every reached test file runs.

What an item's gates failed is read from ``.gate/runs.jsonl``, where each level's line names its item and the test files
that failed; what failed outside the gate is seen only once a session records it (``failed`` above, kept in
``.gate/item-failures.jsonl``). It fails closed: a run that failed with no test file named (a crash, a run stopped by the
memory ceiling), a level that ended in an error after its tests began, a gate stopped before its end (its lock left
behind), a failed line of a gate older than this item's log, or a line that cannot be read, leaves nothing to the full gate
for the rest of the item.

The detector (H10): each quick's line keeps the files it left (``tier.left``) with its tree, and a full or screen level
that fails in one of them names the commits whose quick left it since the file last passed, an earlier item's too
(``late``). A level that failed with no test named is not traced by it: ``report`` lists each, to be read by hand, and never
counts it as none. One such fault, once read as the commit's own, reverts the tier (decision 549's guard, whichever of a
later full gate, a hosted run, a review or a Hamilton check finds it), measured over two build items.

The setup rule: while the tier holds, a session's setup runs the full gate whenever HEAD is not a hand-off commit with a
full record and a green run (``setup_needs_full``, which ``tools/gate.py setup`` runs).
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import NamedTuple

REPO = Path(__file__).resolve().parents[1]
TREE_READERS = Path("tools") / "gate_tree_readers.txt"
ITEMS = Path("docs") / "progress" / "items.json"
RUNS_LOG = Path(".gate") / "runs.jsonl"
FAILURES = Path(".gate") / "item-failures.jsonl"  # what failed for an item and no level's line names
RECORDS = Path(".gate") / "records"
LIST_TEST = "tests/unit/test_gate_tree_readers.py"  # holds the list whole: it reads the tools a test imports too
_TOOL = re.compile(r"^tools/[^/]+\.py$")
# A line of pytest's short summary that names a failed or errored test file (a captured log's line reads "ERROR    name:
# ..."); and a skip's, whose file is where the skip was raised.
_FAILED = re.compile(r"^(?:FAILED|ERROR) (?P<file>tests[\\/]\S+?\.py)(?:::(?P<test>[^\[]*?(?:\[.*?\])?))?(?: - .*)?$")
_SKIPPED = re.compile(r"^SKIPPED \[\d+\] (?P<file>tests[\\/]\S+?\.py):\d+: (?!NEW-VIEW )")
_SUMMARY_HEAD = re.compile(r"^=+ short test summary info =+$")


class TierError(Exception):
    """A list or a record the tier rests on that cannot be read: the level fails with this sentence."""


def is_ui_test(path: str) -> bool:
    return path.replace("\\", "/").startswith("tests/ui/")


# ---------------------------------------------------------------------------- the tests that read the test tree
class Reader(NamedTuple):
    """One line of the list: a test file, the files it reads, why it is there, and its kind: ``reads`` (every change under
    ``tests/`` or of one of its tables runs it), ``only`` (a change of one of its files does) or ``not`` (it reads no file of
    the test tree, though the reading in ``LIST_TEST`` finds it)."""

    path: str
    tables: tuple[str, ...]
    reason: str
    kind: str = "reads"


def parse_list(text: str) -> list[Reader]:
    """The list's lines: ``[only|not] <test file> [its files]  # reason``."""
    out = []
    for line in text.splitlines():
        body, _, reason = line.partition("#")
        words = body.split()
        if not words:
            continue
        kind = words[0] if words[0] in ("only", "not") else "reads"
        words = words[1:] if kind != "reads" else words
        if not words or not reason.strip() or (kind == "only" and len(words) < 2):
            raise TierError(f"{TREE_READERS.as_posix()}: a line names no test file, no file it reads or no reason: {line.strip()}")
        out.append(Reader(words[0], tuple(words[1:]), reason.strip(), kind))
    return out


def read_list(repo: Path) -> list[Reader]:
    try:
        return parse_list((repo / TREE_READERS).read_text(encoding="utf-8"))
    except OSError:
        raise TierError(f"{TREE_READERS.as_posix()} is missing: the tests that read the test tree cannot be named") from None


def reached_readers(repo: Path, changed: list[str]) -> list[str]:
    """The listed test files a change reaches: every ``reads`` one for a change that adds, changes or removes a file under
    ``tests/`` or one of their tables, an ``only`` one for a change of a file it names, and the list's own test for a
    change of a module in ``tools/`` (which a test may import). A listed file the change removes is not among them."""
    under = any(path.startswith("tests/") for path in changed)
    if not under and not (repo / TREE_READERS).is_file():
        return []  # a made repository with no list, whose change touches no test
    readers = read_list(repo)
    every = [r for r in readers if r.kind == "reads"]
    out = {r.path for r in every} if under or {table for r in every for table in r.tables} & set(changed) else set()
    out |= {r.path for r in readers if r.kind == "only" and set(r.tables) & set(changed)}
    if any(_TOOL.match(path) for path in changed):
        out |= {r.path for r in every if r.path == LIST_TEST}
    return sorted(path for path in out if (repo / path).is_file())


# ---------------------------------------------------------------------------- the item and its gates' failures
def item_in_progress(repo: Path) -> str | None:
    """The item in progress (``docs/progress/items.json``; one at a time), or None. A file that is there and cannot be read
    is an error, never "no item"."""
    path = repo / ITEMS
    if not path.is_file():
        return None
    try:
        items = json.loads(path.read_text(encoding="utf-8"))["items"]
        return next((str(i["id"]) for i in items if i.get("status") == "in-progress"), None)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise TierError(f"{ITEMS.as_posix()} cannot be read ({type(exc).__name__}: {exc}): the item in progress is not known") from None


def failures_in(text: str) -> tuple[str, ...]:
    """The tests a pytest run's short summary names as failed, errored or skipped (a NEW-VIEW golden apart), each as
    ``<test file>::<test>`` or the file alone (a collection error, a skip)."""
    lines = text.splitlines()
    heads = [n for n, line in enumerate(lines) if _SUMMARY_HEAD.match(line.strip())]
    out = []
    for line in lines[heads[-1] + 1 :] if heads else []:
        match = _FAILED.match(line.strip()) or _SKIPPED.match(line.strip())
        if match:
            test = match.groupdict().get("test")
            out.append(match["file"].replace("\\", "/") + (f"::{test}" if test else ""))
    return tuple(dict.fromkeys(out))


def file_of(test: str) -> str:
    return test.split("::", 1)[0]


def names_a_test(test: str) -> bool:
    return Path(file_of(test)).name.startswith("test_")


def failure_fields(outcomes) -> dict:
    """A level's ``runs.jsonl`` fields for what failed in its pytest runs: ``failed``, each test named, and
    ``failed_unknown`` where a run that did not pass named none (or only a helper's line), so a later quick of the item
    cannot tell which test it was."""
    failed: list[str] = []
    unknown = False
    for outcome in outcomes:
        if outcome.ok:
            continue
        named = [test for test in getattr(outcome, "failed", ()) if names_a_test(test)]
        failed += named
        unknown = unknown or not named or len(named) < len(getattr(outcome, "failed", ()))
    return {**({"failed": list(dict.fromkeys(failed))} if failed else {}), **({"failed_unknown": True} if unknown else {})}


def lines_of(path: Path) -> list[dict | None]:
    """A JSON-lines file's entries in order, None for a line that cannot be read."""
    if not path.is_file():
        return []
    out: list[dict | None] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.strip():
            try:
                entry = json.loads(line)
            except ValueError:
                entry = None
            out.append(entry if isinstance(entry, dict) else None)
    return out


def runs(repo: Path) -> list[dict]:
    """The lines of ``.gate/runs.jsonl`` that can be read, oldest first."""
    return [entry for entry in lines_of(repo / RUNS_LOG) if entry is not None]


def started(repo: Path, item: str) -> str:
    """The day the item started ("YYYY-MM-DD"), or "" when its entry holds none (then every old line counts)."""
    try:
        items = json.loads((repo / ITEMS).read_text(encoding="utf-8"))["items"]
        return next((str(i.get("started") or "") for i in items if i.get("id") == item), "")
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return ""


def note_failure(repo: Path, item: str | None, tests=(), unknown: str = "") -> None:
    """What failed for an item and no level's line names: tests by their files, or ``unknown``, why none can be named."""
    path = repo / FAILURES
    path.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "item": item,
        "at": f"{datetime.now():%Y-%m-%d %H:%M}",
        **({"failed": list(tests)} if tests else {}),
        **({"unknown": unknown} if unknown else {}),
    }
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(entry) + "\n")


def unnamed(repo: Path, item: str) -> list[str]:
    """Each failure of the item's that names no test, in words: the tier leaves nothing while there is one. A failed line
    with no ``item`` key is an older gate's (a base copy's from before item M-R24): since the item started, it counts as
    one of its own."""
    day, out, unread = started(repo, item), [], 0
    for entry in lines_of(repo / RUNS_LOG):
        if entry is None:
            unread += 1
            continue
        old, end = "item" not in entry, str(entry.get("end") or "9")
        if entry.get("item") not in (None, item) or end[:10] < day:
            unread = 0  # the lines before this one are older than the item
        if (entry.get("item") == item and entry.get("failed_unknown")) or (old and not entry.get("ok") and end[:10] >= day):
            out.append(f"the {entry.get('level')} gate of {entry.get('end')} failed with no test file named")
    if unread:
        out.append(f"{unread} line(s) of {RUNS_LOG.as_posix()} cannot be read (mend or delete them)")
    for entry in lines_of(repo / FAILURES):
        if entry is None:
            out.append(f"a line of {FAILURES.as_posix()} cannot be read (mend or delete it)")
        elif entry.get("item") == item and entry.get("unknown"):
            out.append(str(entry["unknown"]))
    return out


def failed_earlier(repo: Path, item: str) -> tuple[set[str], str]:
    """The test files holding a test that failed earlier in the item, in a gate at any level or as ``failed`` recorded it,
    and "" or why they cannot all be named."""
    entries = [*runs(repo), *(entry for entry in lines_of(repo / FAILURES) if entry is not None)]
    files = {file_of(str(test)) for entry in entries if entry.get("item") == item for test in entry.get("failed", ())}
    why = unnamed(repo, item)
    return files, why[-1] if why else ""


class Tier(NamedTuple):
    """How a quick gate reads a change's reached test files: those it runs, the UI ones it leaves to the item's full gate,
    those it runs as they failed earlier in the item, and the line that says so."""

    run: list[str]
    left: list[str]
    earlier: list[str]
    item: str | None
    note: str


def tier(repo: Path, reached: list[str], changed_tests: list[str]) -> Tier:
    """The tier's cut of the reached test files: every headless one, every changed one and every one that failed earlier in
    the item run; the other UI ones are left to the item's full gate."""
    ui = [path for path in reached if is_ui_test(path) and path not in changed_tests]
    item = item_in_progress(repo)
    if item is None:
        note = f"quick: no item in progress, so no item's full gate to come: {len(ui)} reached UI test file(s) beside the changed ones run here (item M-R24)"
        return Tier(sorted(reached), [], [], None, note)
    failed, why = failed_earlier(repo, item)
    earlier = sorted(path for path in ui if path in failed)
    if why:
        note = f"quick: {why}, so nothing is left to {item}'s full gate: {len(ui)} reached UI test file(s) run here (item M-R24 fails closed)"
        return Tier(sorted(reached), [], earlier, item, note)
    left = sorted(set(ui) - set(earlier))
    note = (
        f"quick: the tier (item M-R24): {len(left)} reached UI test file(s) left to {item}'s full gate, "
        f"{len(earlier)} run as a test of theirs failed earlier in the item" + (f" ({', '.join(earlier)})" if earlier else "")
    )
    return Tier(sorted(set(reached) - set(left)), left, earlier, item, note)


# ---------------------------------------------------------------------------- the detector (H10)
def git(repo: Path, *args: str) -> str:
    proc = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode:
        raise TierError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
    return proc.stdout.strip()


def _passed(entry: dict, path: str) -> bool:
    """Whether the UI test file passed in a level of the log: a full or screen level runs every one, so it passed where the
    level did, or where its failed tests are all named and none is the file's, save a file a level stopped after phase one
    did not run whole (``not_run``, item M-R26); a quick ran those its tier names."""
    if entry.get("stopped") and (path in entry.get("not_run", ()) or "not_run" not in entry):
        return False  # item M-R26: a red phase one stopped the level before it ran this file whole
    if entry.get("level") in ("full", "screen"):
        named = {file_of(str(test)) for test in entry.get("failed", ())}
        return bool(entry.get("ok")) or (bool(named) and not entry.get("failed_unknown") and path not in named)
    return bool(entry.get("ok")) and path in (entry.get("tier") or {}).get("ran", ())


def left_by(repo: Path, path: str | None, entries: list[dict]) -> list[str]:
    """The commits whose quick gate left the UI test file (any one, for None) since it last passed, oldest first."""
    commits = [line.split(" ", 2) for line in git(repo, "log", "-n", "200", "--format=%H %T %s", "HEAD").splitlines()]
    by_tree = {tree: sha for sha, tree, *_subject in commits}
    subjects = {sha: " ".join(rest) for sha, _tree, *rest in commits}

    def passed(entry: dict) -> bool:
        return _passed(entry, path) if path else bool(entry.get("ok")) and entry.get("level") == "full"

    since = max((n for n, entry in enumerate(entries) if passed(entry)), default=-1)
    named: list[str] = []
    for entry in entries[since + 1 :]:
        left = (entry.get("tier") or {}).get("left", ())
        if not entry.get("ok") or not (path in left if path else left):
            continue
        # a gate at an item's base reads a held tree no commit holds, on the commit itself
        sha = by_tree.get(str(entry.get("tree"))) or (str(entry.get("head")) if entry.get("judged") else None)
        named.append(f"{sha[:8]} {subjects.get(sha, '')}".strip() if sha else f"no commit: the tree {str(entry.get('tree'))[:12]} of {entry.get('end')}")
    return list(dict.fromkeys(named))


def late(repo: Path, failed) -> list[dict]:
    """The failed tests whose UI test file a quick gate's tier left to the full gate, each with the commits that left it
    since the file last passed, whichever item they are: the fault is one of theirs, found late."""
    entries = runs(repo)
    rows = [{"test": test, "commits": left_by(repo, file_of(test), entries)} for test in failed if is_ui_test(test)]
    return [row for row in rows if row["commits"]]


def late_lines(level: str, found: list[dict]) -> list[str]:
    return [
        f"{level}: FOUND LATE (item M-R24's detector, H10): {row['test']} failed, and the quick gate left its file to the full gate at: "
        + "; ".join(commit[:120] for commit in row["commits"])
        for row in found
    ]


def untraced_lines(level: str, repo: Path) -> list[str]:
    """For a full or screen level a failure of which names no test file: the commits whose quick left UI test files since the last
    passed full gate, as the detector cannot tell whether one of those files is what failed."""
    commits = left_by(repo, None, runs(repo))
    if not commits:
        return []
    what = "a failure names no test file; read by hand whether it is a UI test file the quick gate left at: "
    return [f"{level}: NOT TRACED (item M-R24's detector, H10): {what}" + "; ".join(commit[:120] for commit in commits)]


def quick_line(entry: dict) -> str:
    """One quick gate of the tier in the report: a level a red phase one stopped gives its count as phase one's (item
    M-R26, item-check round 1, note 5)."""
    cut = entry.get("tier") or {}
    minutes = f", about {cut['left_minutes']} min of them" if cut.get("left_minutes") is not None else ""
    count = f"{entry.get('count')} tests in {entry.get('seconds')} s"
    count = f"phase one alone, {count} (the rest not run)" if entry.get("stopped") else count
    return (
        f"  {entry.get('end')} {'passed' if entry.get('ok') else 'failed'}: {count}; "
        f"{len(cut.get('left', ()))} reached UI test file(s) left{minutes}, {len(cut.get('earlier', ()))} run as failed earlier"
    )


def report(repo: Path, item: str) -> list[str]:
    """The item's quick gates as the tier ran them, its item-end failures found late, and each failure that names no test,
    which the detector cannot trace: the report's lines."""
    own = [entry for entry in runs(repo) if entry.get("item") == item]
    quicks = [entry for entry in own if entry.get("level") == "quick" and "tier" in entry]
    lines = [f"{item}: {len(quicks)} quick gate(s) of the tier, {sum(1 for e in own if e.get('level') in ('full', 'screen'))} full or screen gate(s)"]
    lines += [quick_line(entry) for entry in quicks]
    found = [(entry, row) for entry in own for row in entry.get("late", ())]
    lines += [
        f"  found late at the {entry.get('level')} gate of {entry.get('end')}: {row['test']}; left at: {'; '.join(row['commits'])}" for entry, row in found
    ]
    blind = unnamed(repo, item)
    lines += [f"  not traced, read by hand: {why}" for why in blind]
    also = f", and {len(blind)} failure(s) that name no test" if blind else ""
    lines.append(f"  item-end failures in a reached UI test the tier left: {len(found)} traced{also}")
    return lines


# ---------------------------------------------------------------------------- the setup rule
def _command(program: str, repo: Path) -> Callable[[list[str]], str]:
    def run(args: list[str]) -> str:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import session_start

        return session_start.run_command([program, *args], repo)

    return run


def setup_needs_full(repo: Path, tree: str, git_runner=None, gh_runner=None) -> str:
    """Why a session's setup runs the full gate, or "" where the quick one is enough: HEAD is a session's hand-off commit,
    the working tree ``tree`` is its tree, that tree has a full record in ``.gate/records`` and HEAD's run is green. What
    cannot be read asks for the full gate."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import session_start

    git_runner = git_runner or _command("git", repo)
    gh_runner = gh_runner or _command("gh", repo)
    try:
        session_start.head_is_a_hand_off(repo, git_runner, gh_runner)
        head_tree = git_runner(["rev-parse", "HEAD^{tree}"])
        if tree != head_tree:
            return f"the working tree {tree[:12]} is not HEAD's {head_tree[:12]}"
        try:
            levels = json.loads((repo / RECORDS / f"{head_tree}.json").read_text(encoding="utf-8")).get("levels") or {}
        except (OSError, ValueError, AttributeError):
            levels = {}
        if "full" not in levels:
            return f"HEAD's tree {head_tree[:12]} has no `gate.py full` record"
        session_start.heads_run_is_green(repo, git_runner, gh_runner)
    except session_start.Stop as stop:
        return str(stop).rstrip(".")
    return ""


def record_failed(repo: Path, tests: list[str]) -> int:
    """``failed TEST ...``: kept for the item in progress, each by its path from the repository as the tier reads it (one
    typed as ``./tests/...`` or whole too); a name that is no test file under ``tests/`` is refused."""

    def from_here(test: str) -> str:
        file, _, rest = test.replace("\\", "/").partition("::")
        whole = (repo / file).resolve()
        rel = whole.relative_to(repo.resolve()).as_posix() if whole.is_relative_to(repo.resolve()) else file
        return f"{rel}::{rest}" if rest else rel

    tests = [from_here(test) for test in tests]
    wrong = [t for t in tests if not names_a_test(t) or not t.startswith("tests/") or not (repo / file_of(t)).is_file()]
    try:
        item = item_in_progress(repo)
    except TierError as exc:
        print(exc)
        return 1
    if not tests or wrong:
        print(f"no test file here: {', '.join(wrong)}" if wrong else "name each failed test, as tests/ui/test_x.py::test_y")
        return 2
    if item is None:
        print("no item is in progress: every reached test runs at a commit then, so there is nothing to keep")
        return 2
    note_failure(repo, item, tests)
    print(f"{item}: {len(tests)} test(s) failed outside the gate, kept: its quick gates run their files where the change reaches them")
    return 0


def main(argv: list[str] | None = None, repo: Path | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    repo = repo or REPO
    if args[:1] == ["failed"]:
        return record_failed(repo, args[1:])
    if len(args) > 1 or any(a.startswith("-") for a in args):
        print("tools/gate_tier.py takes one item's id, or nothing for the item in progress")
        return 2
    try:
        item = args[0] if args else item_in_progress(repo)
        if item is None:
            print("no item is in progress: name one")
            return 2
        print("\n".join(report(repo, item)))
    except TierError as exc:
        print(exc)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
