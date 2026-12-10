"""The bounded tier of a commit's quick gate, and what watches it (item M-R24; decision 549 (a), Mr. Hamilton's H1 and H10).

    python tools/gate_tier.py [ITEM]    the item's quick gates, each with the reached UI test files it left to the item's
                                        full gate, and every item-end failure in one of them with the commits that left
                                        it (the item in progress when none is named): the lines for the report

While an item is in progress, a commit's quick gate (``tools/gate.py quick``) is this tier:

- the static checks and ``kb_gen --check``;
- the headless tests the change reaches, and for a change of a file under ``tests/``, or of a file one of them reads as
  its table, every test file on the list ``tools/gate_tree_readers.txt`` (``TREE_READERS``, decision 562 (b), S298): a
  test that reads other test files' text has no reach the import map or the reach record sees;
- the smoke set;
- every changed test file, a changed UI test file again at 1024 x 728;
- every reached test file holding a test that failed earlier in the item, at any level (``failed_earlier``).

The other UI test files the change reaches are left to the item's full gate, which runs the whole suite: a fault in one is
found at the item's end, not at its commit (an exception to decision 328, X1's question). An item passes, and a session
hands off, only on a full record of its final tree (``tools/items.py pass``, ``tools/hooks/push_gate.py``). With no item
in progress there is no item's full gate to come, so nothing is left: every reached test file runs.

What an item's gates failed is read from ``.gate/runs.jsonl``, where each level's line names its item and the test files
that failed. It fails closed: a run that failed with no test file named (a crash, a run stopped by the memory ceiling), or a
line that cannot be read, leaves nothing to the full gate for the rest of the item.

The detector (H10): each quick's line keeps the files it left (``tier.left``) with its tree, and a full or screen level
that fails in one of them names the item's commits whose quick left it (``late``). One such fault, once read as the
commit's own, reverts the tier (decision 549's guard), measured over two build items.

The setup rule: while the tier holds, a session's setup runs the full gate whenever HEAD is not a hand-off commit with a
full record and a green run (``setup_needs_full``, which ``tools/gate.py setup`` runs).
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple

REPO = Path(__file__).resolve().parents[1]
TREE_READERS = Path("tools") / "gate_tree_readers.txt"
ITEMS = Path("docs") / "progress" / "items.json"
RUNS_LOG = Path(".gate") / "runs.jsonl"
RECORDS = Path(".gate") / "records"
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
    """One line of the list: a test file, the files it reads as its tables, and why it is on the list (or, for a line
    that starts with ``not``, why the test that reads the list lets its walk pass)."""

    path: str
    tables: tuple[str, ...]
    reason: str
    listed: bool


def read_list(repo: Path) -> list[Reader]:
    """``tools/gate_tree_readers.txt``: ``<test file> [table ...]  # reason`` a line, or ``not <test file>  # reason``."""
    try:
        text = (repo / TREE_READERS).read_text(encoding="utf-8")
    except OSError:
        raise TierError(f"{TREE_READERS.as_posix()} is missing: the tests that read the test tree cannot be named") from None
    out = []
    for line in text.splitlines():
        body, _, reason = line.partition("#")
        words = body.split()
        if not words:
            continue
        listed = words[0] != "not"
        words = words if listed else words[1:]
        if not words or not reason.strip():
            raise TierError(f"{TREE_READERS.as_posix()}: a line names no test file or gives no reason: {line.strip()}")
        out.append(Reader(words[0], tuple(words[1:]), reason.strip(), listed))
    return out


def reached_readers(repo: Path, changed: list[str]) -> list[str]:
    """Every test file on the list, for a change that adds, changes or removes a file under ``tests/`` or a file one of
    them reads as its table; none for any other change."""
    under = any(path.startswith("tests/") for path in changed)
    if not under and not (repo / TREE_READERS).is_file():
        return []  # a made repository with no list, whose change touches no test
    readers = [r for r in read_list(repo) if r.listed]
    if not under and not {table for r in readers for table in r.tables} & set(changed):
        return []
    return sorted({r.path for r in readers})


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


def runs(repo: Path) -> tuple[list[dict], int]:
    """The lines of ``.gate/runs.jsonl``, oldest first, and how many of them cannot be read."""
    path = repo / RUNS_LOG
    if not path.is_file():
        return [], 0
    out, unread = [], 0
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
        except ValueError:
            unread += 1
            continue
        if isinstance(entry, dict):
            out.append(entry)
        else:
            unread += 1
    return out, unread


def failed_earlier(repo: Path, item: str) -> tuple[set[str], str]:
    """The test files holding a test that failed in an earlier gate of the item, at any level, and "" or why they cannot
    all be named."""
    entries, unread = runs(repo)
    own = [entry for entry in entries if entry.get("item") == item]
    files = {file_of(str(test)) for entry in own for test in entry.get("failed", ())}
    if unread:
        return files, f"{unread} line(s) of {RUNS_LOG.as_posix()} cannot be read"
    nameless = [entry for entry in own if entry.get("failed_unknown")]
    if nameless:
        return files, f"the {nameless[-1].get('level')} gate of {nameless[-1].get('end')} failed with no test file named"
    return files, ""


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


def _ran(entry: dict, path: str) -> bool:
    """Whether a passed level of the log ran the UI test file whole: full and screen run every one, a quick those its tier
    names."""
    return bool(entry.get("ok")) and (entry.get("level") in ("full", "screen") or path in (entry.get("tier") or {}).get("ran", ()))


def late(repo: Path, item: str | None, failed) -> list[dict]:
    """The failed tests whose UI test file the item's quick gates left to its full gate, each with the commits that left it
    since the file last passed a gate of the item, oldest first: the fault is one of theirs, found late."""
    if item is None:
        return []
    own = [entry for entry in runs(repo)[0] if entry.get("item") == item]
    commits = [line.split(" ", 2) for line in git(repo, "log", "-n", "200", "--format=%H %T %s", "HEAD").splitlines()]
    by_tree = {tree: sha for sha, tree, *_subject in commits}
    subjects = {sha: " ".join(rest) for sha, _tree, *rest in commits}
    out = []
    for test in failed:
        path = file_of(test)
        since = max((n for n, entry in enumerate(own) if _ran(entry, path)), default=-1)
        named: list[str] = []
        for entry in own[since + 1 :]:
            if not entry.get("ok") or path not in (entry.get("tier") or {}).get("left", ()):
                continue
            # a gate at an item's base reads a held tree no commit holds, on the commit itself
            sha = by_tree.get(str(entry.get("tree"))) or (entry.get("head") if entry.get("judged") else None)
            named.append(f"{sha[:8]} {subjects.get(sha, '')}".strip() if sha else f"no commit: the tree {str(entry.get('tree'))[:12]} of {entry.get('end')}")
        if named:
            out.append({"test": test, "commits": list(dict.fromkeys(named))})
    return out


def late_lines(level: str, item: str | None, found: list[dict]) -> list[str]:
    return [
        f"{level}: FOUND LATE (item M-R24's detector, H10): {row['test']} failed, and {item}'s quick gate left its file to the full gate at: "
        + "; ".join(commit[:120] for commit in row["commits"])
        for row in found
    ]


def report(repo: Path, item: str) -> list[str]:
    """The item's quick gates as the tier ran them, and its item-end failures found late: the report's lines."""
    entries, unread = runs(repo)
    own = [entry for entry in entries if entry.get("item") == item]
    quicks = [entry for entry in own if entry.get("level") == "quick" and "tier" in entry]
    lines = [f"{item}: {len(quicks)} quick gate(s) of the tier, {sum(1 for e in own if e.get('level') in ('full', 'screen'))} full or screen gate(s)"]
    if unread:
        lines.append(f"  {unread} line(s) of {RUNS_LOG.as_posix()} cannot be read")
    for entry in quicks:
        cut = entry["tier"]
        minutes = f", about {cut['left_minutes']} min of them" if cut.get("left_minutes") is not None else ""
        lines.append(
            f"  {entry.get('end')} {'passed' if entry.get('ok') else 'failed'}: {entry.get('count')} tests in {entry.get('seconds')} s; "
            f"{len(cut.get('left', ()))} reached UI test file(s) left{minutes}, {len(cut.get('earlier', ()))} run as failed earlier"
        )
    found = [(entry, row) for entry in own for row in entry.get("late", ())]
    lines += [
        f"  found late at the {entry.get('level')} gate of {entry.get('end')}: {row['test']}; left at: {'; '.join(row['commits'])}" for entry, row in found
    ]
    lines.append(f"  item-end failures in a reached UI test the tier left: {len(found)}")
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


def main(argv: list[str] | None = None, repo: Path | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    repo = repo or REPO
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
