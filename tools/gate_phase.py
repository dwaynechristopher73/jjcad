"""The changed and recently red tests first, and a red first phase stops the level (item M-R26; decisions 549 and 559 (c),
Mr. Hamilton's H3).

    python tools/gate_phase.py recent            the tests red in this PC's gate runs within the 3 days before now
    python tools/gate_phase.py share [--days N]  the detector: of the gate levels that failed in the last N days (default
                                                 30), how many stopped after phase one, how many failed only in phase
                                                 two and how many ran no phase one, beside M-R16 (b)'s baseline

A level of ``tools/gate.py`` (quick, full, screen) whose selection holds a changed or a recently red test runs in two
phases. Phase one runs those tests: every test of a test file that differs between the level's base, or the base of the
item in progress, and the working tree; and every test that failed in a line of ``.gate/runs.jsonl`` whose end is within
the 3 days before the level starts, by its node id (M-R16 (b)'s definition: the same test, not another test of its file;
a failure that names only its file, a collection error, brings the whole file). A red phase one stops the level: its log
line notes "phase one failed; the rest not run" (``STOPPED``), carries ``stopped`` and names every selected test file it
did not run whole (``not_run``), which ``tools/gate_tier.py``'s ``_passed`` reads; it writes no record, its count is phase
one's and never the whole count (``tools/items.py`` and ``tools/verify_report.py`` refuse it as a pass's). A green phase
one is followed by phase two, every other selected test, so the level's count is the selection's.

Which test runs in which phase is decided by this module as a pytest plugin (``-p tools.gate_phase``) in every process the
level starts, by one rule and the exact node id, before any other deselection (``-m``, the goldens a machine does not
run): phase one keeps the tests the rule names and writes down what it kept; phase two leaves out what the same rule names
and writes down what it left out. The gate compares the two lists: a test is run once, never twice and never not at all
(``compare``), and the level's two runs of each phase (item M-R25) still account for each other.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import NamedTuple

import pytest

REPO = Path(__file__).resolve().parents[1]
ENV_VAR = "JJCAD_GATE_PHASE"  # the phase's file for one of a level's pytest runs, which the plugin reads
PLUGIN = "tools.gate_phase"
RUNS_LOG = Path(".gate") / "runs.jsonl"
ITEMS = Path("docs") / "progress" / "items.json"
PHASES = Path(".gate") / "phases"  # each level's phase files and what its processes kept or left out, removed at its end
RECENT_DAYS = 3  # M-R16 (b): "red in this PC's earlier gate run within 3 days"
STOPPED = "phase one failed; the rest not run"
END_FORMAT = "%Y-%m-%d %H:%M"  # tools/gate.py's log_run writes a line's end so
_TEST_FILE = re.compile(r"^tests/(?:[^/]+/)*test_[^/]*\.py$")
# M-R16 (b), docs/testing/method-baselines.md: of PP37 to PP49's 12 red runs, 8 had no failure in a changed or recently
# red test (by node id; 5 of 30 failing tests, 17 percent, were in one).
BASELINE = "M-R16 (b): 8 of 12 red runs had no failure in a changed or recently red test (5 of 30 failing tests, 17 percent, were in one)"


def is_test_file(path: str) -> bool:
    return bool(_TEST_FILE.match(path.replace("\\", "/")))


def file_of(test: str) -> str:
    return test.replace("\\", "/").split("::", 1)[0]


# ---------------------------------------------------------------------------- what phase one holds
def entries(repo: Path) -> list[dict]:
    """The lines of ``.gate/runs.jsonl`` that can be read, oldest first. A torn line is skipped: a test it named is only
    not run first (phase two runs it), never lost."""
    path = repo / RUNS_LOG
    out: list[dict] = []
    if path.is_file():
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if isinstance(entry, dict):
                out.append(entry)
    return out


def ended(entry: dict) -> datetime | None:
    try:
        return datetime.strptime(str(entry.get("end")), END_FORMAT)
    except ValueError:
        return None


def recently_red(repo: Path, now: datetime | None = None, days: float = RECENT_DAYS) -> list[str]:
    """Each test a gate level of this PC failed in, the level ended within ``days`` before ``now``, by its node id (or
    its file alone, where the failure named no test), oldest first."""
    now = now or datetime.now()
    since = now - timedelta(days=days)
    out: list[str] = []
    for entry in entries(repo):
        end = ended(entry)
        if end is None or not since <= end <= now:
            continue
        out += [str(test).replace("\\", "/") for test in entry.get("failed", ()) if is_test_file(file_of(str(test)))]
    return list(dict.fromkeys(out))


def item_base(repo: Path) -> str | None:
    """The base commit of the item in progress (``tools/items.py start`` records it), or None."""
    try:
        items = json.loads((repo / ITEMS).read_text(encoding="utf-8"))["items"]
        return next((str(i["base"]) for i in items if i.get("status") == "in-progress" and i.get("base")), None)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def holder(target: str, test: str) -> str | None:
    """The target of a level's selection that holds ``test`` (a node id, or a test file for every test of it), as phase
    one names it: the test file for a folder's or a file's, the target itself for a node id's; None where it holds none."""
    target, test = target.replace("\\", "/").rstrip("/"), test.replace("\\", "/")
    whole = "::" not in test
    if "::" in target:
        return None if whole or not (test == target or test.startswith(target + "::") or test.startswith(target + "[")) else target
    if target.endswith(".py"):
        return target if file_of(test) == target else None
    return file_of(test) if file_of(test).startswith(target + "/") else None


class Plan(NamedTuple):
    """A level's phase one: the test files it runs whole, the tests it runs alone of their files, its pytest targets."""

    files: list[str]
    tests: list[str]
    targets: list[str]

    def __bool__(self) -> bool:
        return bool(self.files or self.tests)


def plan(repo: Path, selection: list[str], changed: list[str], recent: list[str]) -> Plan:
    """Phase one of a level whose selection is ``selection`` (its pytest targets; folders, test files and node ids): each
    changed test file the selection holds whole, and each recently red test it holds (a file named alone counts as
    changed). A file that is gone is not in it."""
    held = {}  # the selection's holder of each whole test file
    for path in [*changed, *(test for test in recent if "::" not in test)]:
        if is_test_file(path) and (repo / path).is_file():
            found = next((h for h in (holder(t, path) for t in selection) if h), None)
            if found:
                held[path] = found
    files = list(dict.fromkeys(held))
    tests, targets = [], list(files)
    for test in recent:
        if "::" not in test or file_of(test) in files or not (repo / file_of(test)).is_file():
            continue
        found = next((h for h in (holder(t, test) for t in selection) if h), None)
        if found:
            tests.append(test)
            targets.append(found)
    return Plan(files, tests, list(dict.fromkeys(targets)))


def selected_files(repo: Path, selection: list[str]) -> list[str]:
    """The test files a level's selection holds, each once: a folder's every ``test_*.py`` below it."""
    out: list[str] = []
    for target in selection:
        path = target.replace("\\", "/").split("::", 1)[0].rstrip("/")
        if path.endswith(".py"):
            out.append(path)
        elif (repo / path).is_dir():
            out += sorted(p.relative_to(repo).as_posix() for p in (repo / path).rglob("test_*.py") if "__pycache__" not in p.parts)
    return list(dict.fromkeys(p for p in out if is_test_file(p)))


def not_run(repo: Path, selection: list[str], phase_one: Plan) -> list[str]:
    """The selected test files a level stopped after phase one did not run whole: every one but phase one's whole files."""
    return [path for path in selected_files(repo, selection) if path not in phase_one.files]


# ---------------------------------------------------------------------------- the phase files and what each process did
def write_spec(folder: Path, name: str, phase: str, phase_one: Plan) -> Path:
    """The file one of a level's pytest runs reads (``ENV_VAR``): its phase and phase one's rule."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}.json"
    path.write_text(json.dumps({"phase": phase, "files": phase_one.files, "tests": phase_one.tests}), encoding="utf-8")
    return path


def done_by(spec: Path) -> Path:
    """The folder where each process of the run ``spec`` was written for notes what it kept or left out."""
    return spec.parent / spec.stem


def what_was_done(specs: list[Path], key: str) -> set[str] | None:
    """The tests the processes of the runs ``specs`` kept (``kept``) or left out (``left``), together; None where no
    process wrote a note (a run by a stand-in for pytest, which loads no plugin)."""
    notes = [path for spec in specs for path in sorted(done_by(spec).glob("*.json"))]
    if not notes:
        return None
    out: set[str] = set()
    for path in notes:
        out |= set(json.loads(path.read_text(encoding="utf-8")).get(key, ()))
    return out


def compare(one: list[Path], two: list[Path]) -> str:
    """ "" where phase two left out exactly the tests phase one kept; else the sentence that fails the level. Where neither
    phase's processes noted anything the runs were made by a stand-in for pytest and nothing is compared."""
    kept, left = what_was_done(one, "kept"), what_was_done(two, "left")
    if kept is None and left is None:
        return ""
    if kept is None or left is None:
        which = "phase one" if kept is None else "phase two"
        return f"{which}'s runs left no note of the tests they took ({PLUGIN} was not loaded): a test may have run twice or not at all (item M-R26)"
    if kept != left:
        return f"phase two left out {len(left)} test(s) and phase one ran {len(kept)}: a test was run twice or not at all (item M-R26): " + ", ".join(
            sorted(kept ^ left)[:5]
        )
    return ""


# ---------------------------------------------------------------------------- the plugin
def named(nodeid: str, files: set[str], tests: set[str]) -> bool:
    return nodeid in tests or file_of(nodeid) in files


@pytest.hookimpl(tryfirst=True)
def pytest_collection_modifyitems(config, items) -> None:
    """Phase one keeps the tests its rule names, phase two leaves them out, each noted in a file of the process's own; both
    before any other hook deselects (``tryfirst``), so the counts of a level's two runs still match (item M-R25)."""
    raw = os.environ.get(ENV_VAR)
    if not raw:
        return
    spec_path = Path(raw)
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    files, tests = set(spec["files"]), set(spec["tests"])
    one = spec["phase"] == "one"
    took = [item for item in items if named(item.nodeid, files, tests)]
    items[:] = took if one else [item for item in items if not named(item.nodeid, files, tests)]
    folder = done_by(spec_path)
    folder.mkdir(parents=True, exist_ok=True)
    worker = os.environ.get("PYTEST_XDIST_WORKER", "main")
    note = {"kept" if one else "left": sorted(item.nodeid for item in took)}
    (folder / f"{worker}-{os.getpid()}.json").write_text(json.dumps(note), encoding="utf-8")


# ---------------------------------------------------------------------------- the detector
def share(repo: Path, now: datetime | None = None, days: float = 30) -> list[str]:
    """The detector's lines: of the levels that failed within ``days`` before ``now``, how many stopped after phase one,
    how many failed only in phase two, and how many ran no phase one; the failing tests' share by phase; the baseline."""
    now = now or datetime.now()
    since = now - timedelta(days=days)
    red = [e for e in entries(repo) if not e.get("ok") and (ended(e) or datetime.min) >= since and "phase" in e]
    stopped = [e for e in red if e.get("stopped")]
    second = [e for e in red if e["phase"].get("failed_in") == "two"]
    none = [e for e in red if not e["phase"].get("one")]
    tests_one = sum(len(e.get("failed", ())) for e in stopped)
    tests_two = sum(len(e.get("failed", ())) for e in second)
    lines = [
        f"gate levels that failed since {since:%Y-%m-%d %H:%M} with the phases logged: {len(red)}",
        f"  stopped after phase one (a changed or recently red test failed): {len(stopped)}, {tests_one} failing test(s)",
        f"  failed only in phase two (phase one passed): {len(second)}, {tests_two} failing test(s)",
        f"  no phase one (no changed or recently red test selected): {len(none)}",
    ]
    if red:
        lines.append(f"  the share that failed only in phase two: {len(second)} of {len(red)} ({100 * len(second) / len(red):.0f} percent)")
    lines.append(f"  against {BASELINE}")
    return lines


def main(argv: list[str] | None = None, repo: Path | None = None) -> int:
    parser = argparse.ArgumentParser(prog="gate_phase.py", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="what", required=True)
    sub.add_parser("recent", help="the tests red in this PC's gate runs within the 3 days before now")
    s = sub.add_parser("share", help="the detector: the red levels that stopped after phase one and those that failed in phase two")
    s.add_argument("--days", type=float, default=30)
    args = parser.parse_args(argv)
    repo = repo or REPO
    if args.what == "recent":
        tests = recently_red(repo)
        print("\n".join(tests) if tests else f"no test was red in a gate run of the last {RECENT_DAYS} days")
        return 0
    print("\n".join(share(repo, days=args.days)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
