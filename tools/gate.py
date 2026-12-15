"""The local gate: three test levels and the pass records the push gate reads (chunk 6 item B1).

    python tools/gate.py quick [--base REV]  the tests the change reaches (tools/gate_map.py, cut by what each test
                                             file really ran at the last full run, tools/gate_reach.py; a change
                                             under tests/ reaches the tests that read the test tree too,
                                             tools/gate_tree_readers.txt), the smoke set
                                             (tools/gate_smoke.txt) and every changed test file; while an item is in
                                             progress the reached UI test files are left to its full gate, save the
                                             changed ones and those holding a test that failed in an earlier gate of
                                             the item, or outside one as `gate_tier.py failed` recorded it
                                             (the bounded tier, item M-R24, tools/gate_tier.py); a changed UI
                                             test again at JJCAD_TEST_SCREEN=1024x728, then kb_gen --check and
                                             the static checks (tools/static_checks.py check, B9); a docs-only
                                             change runs kb_gen --check, kb_gen --refs and the KB test; a change
                                             that reaches the whole suite runs the static checks, then the full
                                             level instead, then kb_gen --check and --refs and the changed UI test
                                             files again at 1024x728, each named in the full record's
                                             stands_for_quick (item M-R21 (a)); a run that reaches a UI test (tests/ui, the smoke set
                                             names some) starts once 5 minutes pass with no mouse or keyboard
                                             input, held while .gate/dwayne-here is there, as full does (decision
                                             261, item M-J); one that reaches none does not wait
    python tools/gate.py full                the whole suite as every local full run is made since chunk 4
                                             session 4d: the trace plugin on, started once 5 minutes pass with no
                                             mouse or keyboard input and held while .gate/dwayne-here is there
                                             (decision 215's idle-input check, tools/idle_input.py), the real
                                             pointer read before and after
    python tools/gate.py screen              tests/ui at JJCAD_TEST_SCREEN=1024x728, traced, after the same wait
    python tools/gate.py setup               a session's setup gate: full, unless HEAD is a session's hand-off commit
                                             with a full record and a green run, where quick is enough (item M-R24)
    python tools/gate.py status              each level's record for the working tree and for HEAD

A passing level writes ``.gate/records/<tree>.json``, keyed by the id of the working tree as tested (every
tracked and untracked file git does not ignore, written as a tree through an index of its own), so the push gate
(``tools/hooks/push_gate.py``) can match a pushed commit's tree. A failing level writes none, and neither does a
level whose tree changed while it ran (no edits during a local run, KB B25). Any failure, error or skip fails a
level, save a golden test skipped as NEW-VIEW (no approved golden yet, ``tests/ui/golden.py``), which the level lists
by name and lets pass (decision 108, chunk 6 item T2). The spec is ``docs/research/test-harness-plan.md``, section 2, B1.
Every level runs check S1 (no fail-first stub's marker left under jjcad, tools or tests, item M-R34): full, screen and a
docs-only quick before their tests (decision 612 (a), item M-R35), a code change's quick in its static checks.

Full and a code change's quick run their tests in two pytest runs (item M-R25, decision 549 (b)): the headless tests that
judge no time across pytest-xdist's workers (``workers``: eight on this PC), then, one at a time with no worker left, the
headless tests marked ``timing`` and the UI tests (until stage C1), so no clock is judged beside other work, nor beside
what a UI test leaves running in its process (a timer, an event filter). Both runs select by
one expression (``ALONE``) and its opposite, and the level fails where the second did not leave out exactly the tests
the first ran. ``--serial`` (or ``JJCAD_GATE_WORKERS=1``) makes the same two runs with no worker, one process each: the run
the item's proof and its detector compare the workers' with (``python tools/gate_reach.py holds``), and what every level
does where pytest-xdist is not installed. ``JJCAD_GATE_WORKERS=0`` is one run of every test in one process, as before
the item, where what a UI test leaves running (a timer, an event filter) runs on beside the headless tests after it.

Each of them runs its tests in two phases where its selection holds a changed or a recently red test (item M-R26,
``tools/gate_phase.py``): phase one, every test of a test file changed since the level's base or the item's, and each test
red in a gate run of this PC in the 3 days before; then, once phase one passed, every other selected test, each once, so
the count is the selection's. A red phase one stops the level: its log line notes "phase one failed; the rest not run"
and names the selected test files it did not run whole (``not_run``), and it writes no record.

Every level run, passing or not, adds one line to ``.gate/runs.jsonl`` (git-ignored): its level, result, count and
minutes, which ``tools/items.py`` copies into ``docs/progress/log.md`` at its next event (decision 113, item B8); since
item M-R24 also the item in progress, each test that failed, the tree, and for a quick the UI test files its tier left to
the item's full gate, so the item's next quick runs what failed before and a failed full or screen level names the commits
that left the failing file (``FOUND LATE``, Mr. Hamilton's H10; ``python tools/gate_tier.py <item>`` prints them all).

A level that waits for idle input logs its start wait (``waited``) and every per-test hold the idle-input plugin made
while ``.gate/dwayne-here`` was there (``held``, and each hold by its test), and prints one line, marked "WAITS PAST
20 MINUTES", once their sum passes 20 minutes, read while the wait or the hold lasts; the session reads that line at its
next check and tells Dwayne (item M-R17). The waits themselves are unchanged (invariant 7).

Every pytest run of full, screen and a code change's quick prints pytest's report of its 20 slowest phases and keeps each
test's set-up, call and teardown seconds in ``.gate/durations/`` (``tools/gate_durations.py``, item M-R8, decision 326):
where the time goes. A docs-only quick's one KB test keeps none.

Full, screen and a code change's quick first measure the counts that only rise (``tools/gate_counts.py``, item M-R11,
decision 355): the tests each suite collects and the goldens, against ``tests/rising_counts.txt``. A count under its
figure, or a figure lowered with no line saying why, fails the level before its tests run; the full level's record keeps
the counts it measured, which ``tools/items.py pass`` writes into the file where they rose.

Run from an item's base copy by ``tools/base_judge.py gate`` (item M-R20), every process a level starts for its judging
(its pytest runs, the count check's collection, the static checks) loads the base copy's gate modules
(``tools/gate_judged.py``), and the level's record names what each loaded (``judged.loaded``); a judged process that
did not load them fails the level.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Callable, Sequence
from contextlib import contextmanager, nullcontext
from datetime import datetime
from pathlib import Path
from typing import NamedTuple

REPO = Path(__file__).resolve().parents[1]
LEVELS = ("quick", "screen", "full")
SMALL_SCREEN = "1024x728"
IDLE_PLUGIN = "tools.idle_input"  # holds the next test while .gate/dwayne-here is there (decision 215, item M-H)
SMOKE_FILE = Path("tools") / "gate_smoke.txt"
TRACE_PLUGIN = Path("tools") / "spikes" / "canvas_grab"
RANDOM_ORDER = "tests/unit/sketch/test_modify_random_order.py"
REACH_VAR = "JJCAD_GATE_REACH"  # tools/gate_reach.py's ENV_VAR
REACH_RECORD = Path(".gate") / "reach.json"  # renewed by tools/gate_reach.py's adopt from a passed level's recording (item M-R23)
REACH_PENDING = Path(".gate") / "reach-pending"  # tools/gate_reach.py's PENDING: each level's recording until a commit holds its tree
RUN_LOCK = Path(".gate") / "run.lock"
RUNS_LOG = Path(".gate") / "runs.jsonl"
# Item M-R8 (decision 326): pytest's own report of the 20 slowest phases, printed with each run, and every test's set-up,
# call and teardown seconds kept by tools/gate_durations.py in a file of the run's own; `python tools/gate_durations.py
# <file>` reads one.
DURATIONS = "--durations=20"
DURATIONS_VAR = "JJCAD_GATE_DURATIONS"  # tools/gate_durations.py's ENV_VAR
DURATIONS_DIR = Path(".gate") / "durations"
MEMORY_REPORT_VAR = "JJCAD_MEMORY_REPORT"  # tools/memory_ceiling.py's REPORT_VAR (decision 442)
MEMORY_DIR = Path(".gate") / "memory-ceiling"
# Item M-R17 (Mr. Hamilton's H5): a level that waits for idle input adds its start wait to every per-test hold, which the
# idle-input plugin writes to a file of the run's own (tools/idle_input.py's HOLDS_VAR), each timed by the gate's own
# clock; once their sum passes 20 minutes the level prints one line (WAITS_MARK), which the session reads at its next
# check and tells Dwayne. ``.gate/runs.jsonl`` keeps ``waited`` and ``held``. The waits themselves are unchanged.
HOLDS_VAR = "JJCAD_GATE_HOLDS"  # tools/idle_input.py's HOLDS_VAR
HOLDS_DIR = Path(".gate") / "holds"
WAITS_TELL_S = 20 * 60
WAITS_EVERY_S = 30.0  # how often a level reads its waits while its tests run
WAITS_MARK = "WAITS PAST 20 MINUTES"
# Item M-R25 (decision 549 (b)): the headless tests across pytest-xdist's workers.
WORKERS_VAR = "JJCAD_GATE_WORKERS"  # how many; 1: the same two runs with no worker; 0: one run of every test
MOST_WORKERS = 8  # 257 to 314 s for 4279 tests on this PC's 12 cores (24 threads); twelve took 232 s and half its memory (2026-12-11)
THREADS_A_WORKER = 3  # a worker's tests start processes of their own (git, the tools): fewer on a machine with fewer threads
ALONE = "ui or timing"  # the tests that run one at a time, after the rest; the others run across workers
PHASES_VAR = "JJCAD_GATE_PHASES"  # item M-R26: "0", every selected test in one phase, as before the item (a test of another subject)
HEADLESS = ("tests", "--ignore=tests/ui")  # the full level's targets that can hold a headless test
RUN_START = [time.time()]  # when this gate run began (main() sets it), for its minutes
ASKED = [""]  # the level main() was asked for, when quick runs the full level instead (S6)
TESTS_BEGAN = [False]  # a level's pytest run began and its line is not in the log yet (item M-R24, item-check round 1)
JUDGED_LOADED: dict[str, str] = {}  # item M-R20: the base copy's modules this run's judged processes loaded, by path
# Item M-R16 (a): a quick's reach notes (tools/gate_reach.py's cut line and any fallback line), kept in its runs.jsonl entry
# with the cut line's figures as numbers: N, the import map's test files for the change, and M, those the cut keeps.
REACH: dict = {}
_CUT = re.compile(r"cuts the import map's (?P<n>\d+) test file\(s\) to (?P<m>\d+) \(about (?P<a>[\d.]+) of (?P<b>[\d.]+) min\)")
# The static checks of a gate run from a base copy: the base's module, which the start-up hook loaded under this name.
STATIC_RUN = "import sys\nfrom tools import static_checks\nsys.exit(static_checks.main(sys.argv[1:]))"
# pytest's last line, with its = borders (the default) or without them (-q): "81 passed in 27.38s".
_SUMMARY = re.compile(r"^(?:=+ )?(?P<body>(?:\d+ [a-z]+(?:, )?)+|no tests ran) in (?P<seconds>[\d.]+)s(?: \([\d:]+\))?(?: =+)?$")
# pytest's short summary for every level: f and E name each failure and error (the golden summary names the failed
# goldens), s gives each skip's reason (NEW-VIEW). A bare -rs would replace pytest's default -rfE (T2's second review).
REPORT = "-rfEs"
# -rs's line for a golden test with no approved golden: "SKIPPED [1] tests\ui\golden.py:210: NEW-VIEW part_home: ...".
_NEW_VIEW = re.compile(r"^SKIPPED \[(?P<n>\d+)\] tests[\\/]ui[\\/]golden\.py:\d+: NEW-VIEW (?P<name>[\w.-]+):")
# tests/ui/golden.py's collection line: "golden tests: 18 collected, 0 deselected[: the first reason]".
_GOLDEN_LINE = re.compile(r"^golden tests: (?P<collected>\d+) collected, (?P<deselected>\d+) deselected(?:: (?P<why>.*))?$")


class GateError(Exception):
    """A gate step that could not run (git failed, a file is missing); the level fails with this message."""


class Outcome(NamedTuple):
    """One pytest run as the gate reads it: passed only with exit 0 and no failure, error or skip, save the NEW-VIEW
    golden tests it lists by name (chunk 6 item T2, decision 108)."""

    ok: bool
    counts: dict
    seconds: float
    summary: str
    exit_code: int
    new_view: tuple = ()
    goldens: str = ""  # the golden summary, when the run collected golden tests
    failed: tuple = ()  # each test a run that did not pass names as failed, errored or skipped (item M-R24)
    empty: bool = False  # pytest found no test to run (its exit code 5): one of a level's two runs may (item M-R25)


def git(repo: Path, *args: str, env: dict | None = None, data: str | None = None) -> str:
    proc = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, input=data)
    if proc.returncode:
        raise GateError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
    return proc.stdout.strip()


def index_files(repo: Path, env: dict | None = None) -> dict[str, tuple[str, str]]:
    """Each file of an index (the real one, or the one ``env`` names) with its mode and blob."""
    out = {}
    for row in git(repo, "ls-files", "-s", "-z", env=env).split("\0"):
        meta, _, path = row.partition("\t")
        if path:
            mode, sha, _stage = meta.split()
            out[path] = (mode, sha)
    return out


def read_files(repo: Path, env: dict) -> None:
    """The index ``env`` names, filled with every tracked and untracked file git does not ignore, as a commit of the working
    tree would hold them (the real index is not touched). It is read from HEAD with no file times, so every file is read
    again: a copy of the real one let git trust a file's time and size, and a same-size edit in the second the index was
    written read as HEAD's tree (Git for Windows compares whole seconds; item M-R23, whose renewal is keyed by this tree).
    Each file's mode is then the real index's: where git does not read it from the file system (Windows), a mode staged
    with ``--chmod`` is in no file (item M-R28, decision 578 (b))."""
    try:
        git(repo, "read-tree", "HEAD", env=env)
    except GateError:
        pass  # no commit yet: every file is new
    git(repo, "add", "-A", env=env)
    modes = {path: mode for path, (mode, _sha) in index_files(repo).items()}
    files = {"100644", "100755"}  # never a link's or a submodule's
    rows = [
        f"{modes[path]} {sha}\t{path}\0"
        for path, (mode, sha) in index_files(repo, env).items()
        if modes.get(path, mode) != mode and {modes[path], mode} == files
    ]
    if rows:
        git(repo, "update-index", "-z", "--index-info", env=env, data="".join(rows))


def tree_id(repo: Path) -> str:
    """The id of the working tree as a commit of it would hold it, written as a tree from an index of its own (``read_files``)."""
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / "index"))
        read_files(repo, env)
        return git(repo, "write-tree", env=env)


def base_of(repo: Path) -> str:
    """Where the change starts: the branch's last pushed commit, which its own gate passed (a commit is pushed by its sha, so
    a chunk branch has no upstream, and the merge base with origin/main made every commit answer for the whole chunk); else
    HEAD's merge base with its upstream, else with origin/main, else HEAD."""
    branch = git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    try:
        pushed = git(repo, "rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{branch}")
        git(repo, "merge-base", "--is-ancestor", pushed, "HEAD")
        return pushed
    except GateError:
        pass
    for upstream in ("@{u}", "origin/main"):
        try:
            return git(repo, "merge-base", "HEAD", upstream)
        except GateError:
            continue
    return git(repo, "rev-parse", "HEAD")


def changed_files(repo: Path, base: str) -> list[str]:
    """Every file that differs between ``base`` and the working tree, untracked files git does not ignore included, read
    from an index of its own made as ``tree_id`` makes it, so a same-size edit is never taken for the old file (item
    M-R23, item-check round 1: git's diff against the real index trusts a file's time and size) and a staged mode is a
    change (item M-R28)."""
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / "index"))
        read_files(repo, env)
        listed = git(repo, "diff", "--cached", "--name-only", "--no-renames", base, env=env).splitlines()  # a moved module: its old path too
    return sorted({p.strip() for p in listed if p.strip()})


def is_docs_only(paths: list[str]) -> bool:
    """A change of Markdown files and files under ``docs/`` only (an empty change is one too)."""
    return all(p.endswith(".md") or p.startswith("docs/") for p in paths)


# ---------------------------------------------------------------------------- records
def record_path(repo: Path, tree: str) -> Path:
    return repo / ".gate" / "records" / f"{tree}.json"


def read_record(repo: Path, tree: str) -> dict:
    """The record of one tree: ``{"tree": ..., "levels": {level: entry}}``, empty when there is none."""
    try:
        return json.loads(record_path(repo, tree).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def write_record(repo: Path, tree: str, level: str, entry: dict) -> Path:
    record = read_record(repo, tree) or {"tree": tree, "levels": {}}
    record["levels"][level] = entry
    path = record_path(repo, tree)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(record, indent=1), encoding="utf-8")
    os.replace(temp, path)
    return path


@contextmanager
def run_lock(repo: Path, level: str):
    """``.gate/run.lock`` (pid, level, start) while a level reads this worktree's files: the edit guard
    (``tools/hooks/edit_guard.py``) blocks an edit to them meanwhile (chunk 6 item B5). A lock left by a level that was
    stopped before its end (its process gone) is noted first, and a level that ends in an error or an interruption after
    its tests began logs its line here: what had failed in either nobody wrote down, so the item's tier leaves nothing to
    the full gate from then on (item M-R24 fails closed)."""
    path = repo / RUN_LOCK
    path.parent.mkdir(parents=True, exist_ok=True)
    note_stopped(repo, path)
    TESTS_BEGAN[0] = False
    try:
        item = tier_module().item_in_progress(repo)
    except tier_module().TierError:
        item = None  # the level's own reading says so in its words
    path.write_text(json.dumps({"pid": os.getpid(), "level": level, "start": datetime.now().isoformat(timespec="seconds"), "item": item}), encoding="utf-8")
    try:
        yield
    except BaseException as exc:
        if TESTS_BEGAN[0]:
            log_run(repo, level, False, 0, 0.0, f"stopped by {type(exc).__name__} after its tests began: {exc}".rstrip(": "), more={"failed_unknown": True})
            exc.gate_logged = True  # type: ignore[attr-defined]  # main() adds no second line
        raise
    finally:
        try:
            path.unlink()
        except OSError:
            pass


def note_stopped(repo: Path, path: Path) -> None:
    """A level stopped before its end (its process killed) leaves its lock and no line in the log. It is noted for its item
    beside the log (``gate_tier.note_failure``), never as a run: its count, minutes and reach are not known."""
    try:
        lock = json.loads(path.read_text(encoding="utf-8"))
        pid, level = int(lock["pid"]), str(lock["level"])
    except (OSError, ValueError, KeyError, TypeError):
        return
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from desktop_lock import pid_alive

    if pid != os.getpid() and not pid_alive(pid):
        why = f"the {level} gate started {lock.get('start', '?')} was stopped before its end"
        tier = tier_module()
        try:  # a base copy's gate from before item M-R24 writes no item: the one in progress, as for its failed lines
            item = lock["item"] if "item" in lock else tier.item_in_progress(repo)
        except tier.TierError:
            item = None
        tier.note_failure(repo, item, unknown=why)
        print(f"gate: {why}: what failed in it is not known (item M-R24)")


def desktop_lock(purpose: str):
    """The desktop lock (``tools/desktop_lock.py``): the pytest run a level starts runs inside it (chunk 6 item B5)."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from desktop_lock import DesktopLock

    return DesktopLock(purpose)


def tier_module():
    """``tools/gate_tier.py`` (item M-R24), from this gate's own folder: the base copy's in a gate run from one."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import gate_tier

    return gate_tier


# ---------------------------------------------------------------------------- the base copy (item M-R20)
def judge_tools() -> Path | None:
    """The base copy's tools folder when this gate runs from it (``tools/base_judge.py gate`` runs this file from the copy
    with ``REPO`` set to the working tree, so its own folder is not ``REPO``'s tools); None for the repository's gate."""
    here = Path(__file__).resolve().parent
    return None if here == (REPO / "tools").resolve() else here


def judged_env(repo: Path, env: dict) -> tuple[dict, Path | None]:
    """``env`` for a process a level starts for its judging, and the marker that process's start-up hook writes: in a
    gate run from a base copy, one that loads the base's gate modules (``tools/gate_judged.py``); else ``env`` as it is,
    with no marker."""
    tools = judge_tools()
    if tools is None:
        return env, None
    sys.path.insert(0, str(tools))
    import gate_judged

    marker = gate_judged.marker_path(tools.parent)
    return gate_judged.env_for(tools.parent, repo, env, marker), marker


def judged_failure(marker: Path | None, what: str, workers: int = 0) -> str:
    """"" when no process was judged, or the judged one and each of its ``workers`` loaded the base copy's modules (kept in
    ``JUDGED_LOADED`` for the level's record); else the sentence that fails the level."""
    if marker is None:
        return ""
    import gate_judged

    loaded, why = gate_judged.read_marker(marker)
    if why:
        return f"{what} did not load the base copy's gate modules: {why} (item M-R20)"
    for worker in (f"gw{n}" for n in range(workers)):  # item M-R25: pytest-xdist's names, each a process that runs tests
        own, why = gate_judged.read_marker(gate_judged.worker_marker(marker, worker))
        if why or own != loaded:
            return f"worker {worker} of {what} did not load the base copy's gate modules: {why or 'it loaded other versions than the run itself'} (item M-R25)"
    JUDGED_LOADED.update(loaded)
    return ""


@contextmanager
def environ(env: dict):
    """``os.environ`` as ``env`` for a call that builds its child's environment from it (``gate_counts.measure``), then as
    it was."""
    keys = {k: os.environ.get(k) for k in set(env) | set(os.environ) if env.get(k) != os.environ.get(k)}
    for key in keys:
        if key in env:
            os.environ[key] = env[key]
        else:
            os.environ.pop(key, None)
    try:
        yield
    finally:
        for key, value in keys.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def versions() -> dict:
    from importlib import metadata

    out = {"python": sys.version.split()[0]}
    for dist in ("pytest", "PySide6"):
        try:
            out[dist] = metadata.version(dist)
        except metadata.PackageNotFoundError:
            out[dist] = "not installed"
    return out


# ---------------------------------------------------------------------------- running pytest
def parse_summary(text: str) -> tuple[dict, float, str]:
    """pytest's last summary line as counts (``passed``, ``failed``, ``error``, ``skipped``, ...) and seconds."""
    for line in reversed(text.splitlines()):
        match = _SUMMARY.match(line.strip())
        if match:
            counts = {}
            for part in match.group("body").split(", "):
                number, _, what = part.partition(" ")
                if number.isdigit():
                    counts[{"errors": "error", "warnings": "warning"}.get(what, what)] = int(number)
            return counts, float(match.group("seconds")), line.strip(" =")
    return {}, 0.0, ""


def run_pytest(repo: Path, args: list[str], env: dict | None = None) -> Outcome:
    """Run ``python -m pytest ARGS`` in the repo, echoing its output, and read its summary. A run the memory ceiling
    stopped (decision 442, ``tools/memory_ceiling.py``) fails with the ceiling's sentence as its summary, which the
    level prints and ``.gate/runs.jsonl`` keeps: the test that was running and the figure."""
    env = dict(os.environ if env is None else env)
    report = repo / MEMORY_DIR / f"gate-{os.getpid()}-{datetime.now():%Y%m%d-%H%M%S-%f}.json"
    env[MEMORY_REPORT_VAR] = str(report)  # this run's own, never one a run around the gate set
    env, marker = judged_env(repo, env)
    across = int(args[args.index("-n") + 1]) if "-n" in args else 0
    if marker is not None:
        # item M-R20: the start-up hook reaches the process this run starts; item M-R25: and, named as a plugin, each worker
        # of a run across workers. A run the gate means for one process stays one, whatever PYTEST_ADDOPTS asks.
        import gate_judged

        args = [*(("-p", gate_judged.HOOK_NAME) if across else ("-p", "no:xdist")), *args]
    command = [sys.executable, "-m", "pytest", *args]
    print("$ python -m pytest " + " ".join(args), flush=True)
    start = time.perf_counter()
    proc = subprocess.Popen(command, cwd=repo, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    lines = []
    assert proc.stdout is not None
    for line in proc.stdout:
        lines.append(line)
        sys.stdout.write(line)
    outcome = outcome_of("".join(lines), proc.wait(), round(time.perf_counter() - start, 2))
    stopped = memory_sentence(report) or judged_failure(marker, "the pytest run", across)
    return outcome._replace(ok=False, summary=stopped, empty=False) if stopped else outcome


def memory_sentence(report: Path) -> str:
    """The memory ceiling's sentence for a run it stopped, or "" (``tools/memory_ceiling.py``'s report file)."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import memory_ceiling

    return memory_ceiling.read_report(report)


def new_views(text: str) -> list[str]:
    """The golden tests ``-rs`` reports skipped as NEW-VIEW (no approved golden yet, ``tests/ui/golden.py``), by name,
    one entry per skip."""
    names: list[str] = []
    for line in text.splitlines():
        match = _NEW_VIEW.match(line.strip())
        if match:
            names += [match.group("name")] * int(match.group("n"))
    return names


def outcome_of(text: str, code: int, elapsed: float) -> Outcome:
    """A pytest run's result as the gate judges it: passed only with exit 0, a summary line and no failure, error or
    skip; a skip passes only when it is a NEW-VIEW golden the run's ``-rs`` lines name (decision 108)."""
    counts, seconds, summary = parse_summary(text)
    names = new_views(text)
    ok = code == 0 and bool(summary) and not any(counts.get(k) for k in ("failed", "error")) and counts.get("skipped", 0) == len(names)
    failed = () if ok else tier_module().failures_in(text)
    empty = code == 5 and not tests_run(counts)
    return Outcome(ok, counts, seconds or elapsed, summary or "no pytest summary line", code, tuple(names), golden_summary(text, names), failed, empty)


def tests_run(counts: dict) -> int:
    """How many tests a run's counts say it ran, whatever their result."""
    return sum(n for what, n in counts.items() if what not in ("deselected", "warning"))


def new_view_note(level: str, outcomes: list[Outcome]) -> list[str]:
    names = [name for o in outcomes for name in o.new_view]
    return [f"{level}: NEW-VIEW, no approved golden yet ({len(names)}, listed by name; decision 108): {', '.join(names)}"] if names else []


def golden_summary(text: str, new_view: list[str]) -> str:
    """The golden summary of a run that collected golden tests (B1's "once T2 exists, the golden summary"): how many
    were collected, deselected (and why), NEW-VIEW and compared, the failed ones named; "" when it collected none."""
    match = next((m for m in (_GOLDEN_LINE.match(line.strip()) for line in text.splitlines()) if m), None)
    if match is None:
        return ""
    collected, deselected = int(match.group("collected")), int(match.group("deselected"))
    # a test failing in its body and its teardown has a FAILED and an ERROR line: named once (T2's third review)
    failed = list(dict.fromkeys(
        line.split("::", 1)[1].split(" ")[0] for line in text.splitlines() if re.match(r"(?:FAILED|ERROR) tests[\\/]ui[\\/]golden[\\/]", line) and "::" in line
    ))
    note = f"goldens: {collected} collected, {deselected} deselected, {len(new_view)} NEW-VIEW, {collected - deselected - len(new_view)} compared"
    note += f" ({len(failed)} failed: {', '.join(failed)})" if failed else ""
    return note + (f"; deselected because {match.group('why')}" if match.group("why") else "")


def golden_note(level: str, outcomes: list[Outcome]) -> list[str]:
    return [f"{level}: {o.goldens}" for o in outcomes if o.goldens]


def traced_env(repo: Path, extra: dict | None = None) -> tuple[dict, Path]:
    """The environment of a traced run (the canvas-grab trace plugin, STATUS.md's recipe) and its log's path."""
    log = repo / ".gate" / "trace" / f"{datetime.now():%Y%m%d-%H%M%S}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, **(extra or {}))
    env["PYTHONPATH"] = os.pathsep.join([str(repo / TRACE_PLUGIN), *filter(None, [os.environ.get("PYTHONPATH")])])
    env["TRACE_DIAG_LOG"] = str(log)
    return env, log


def keep_durations(repo: Path, level: str, env: dict, notes: list[str], part: str = "") -> list[str]:
    """The arguments that keep a run's durations (item M-R8): pytest's report of the 20 slowest and the durations
    plugin, whose file for this run (``.gate/durations/<level>[-<part>]-<time>.json``) is set in ``env`` and named in
    ``notes``. ``part`` keeps a level's second run apart (quick's small screen): Windows' clock can give two runs one
    time."""
    path = repo / DURATIONS_DIR / f"{level}{'-' + part if part else ''}-{datetime.now():%Y%m%d-%H%M%S-%f}.json"
    env[DURATIONS_VAR] = str(path)
    notes.append(f"{level}: every test's durations kept in {path.relative_to(repo)} (python tools/gate_durations.py <file> reads it)")
    return ["-p", "tools.gate_durations", DURATIONS]


def read_pointer() -> tuple[int, int] | None:
    """The real pointer's place on the screen (Windows), None elsewhere."""
    if sys.platform != "win32":
        return None
    import ctypes
    from ctypes import wintypes

    point = wintypes.POINT()
    ctypes.windll.user32.GetCursorPos(ctypes.byref(point))
    return (point.x, point.y)


def idle_wait(repo: Path) -> float:
    """Decision 215's idle-input check in place of the 30-second countdown (item M-H, ``tools/idle_input.py``): the
    level starts once 5 minutes pass with no mouse or keyboard input and ``.gate/dwayne-here`` is absent. Returns the
    seconds it waited."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import idle_input

    print("Keep the Claude window off the test monitor; the run starts itself once the PC is left alone.", flush=True)
    return idle_input.wait_for_quiet(path=repo / ".gate" / "dwayne-here", say=lambda line: print(line, flush=True))


def holds_file(repo: Path, level: str, env: dict) -> Path:
    """Item M-R17: this run's file for the per-test holds (``.gate/holds/<level>-<time>.jsonl``), named in ``env`` for the
    idle-input plugin to write."""
    path = repo / HOLDS_DIR / f"{level}-{datetime.now():%Y%m%d-%H%M%S-%f}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    env[HOLDS_VAR] = str(path)
    return path


def read_holds(path: Path | None, now: float) -> list[tuple[str, float]]:
    """Each per-test hold the idle-input plugin wrote, in the order they began: (the test, its seconds); a hold not yet
    ended counts from its start to ``now`` (``time.time``'s clock, as the plugin stamps it). Across workers (item M-R25)
    every worker holds its own next test at once: holds that overlap are one, as long as the time any of them waited."""
    if path is None:
        return []
    shared: list[tuple[str, float, float, int]] = []  # (the first test, from, to, how many)
    for test, start, seconds in sorted(
        (hold for own in sorted(path.parent.glob(f"{path.stem}.gw*{path.suffix}")) for hold in holds_in(own, now)), key=lambda hold: hold[1]
    ):
        if shared and start <= shared[-1][2]:
            first, begun, end, many = shared[-1]
            shared[-1] = (first, begun, max(end, start + seconds), many + 1)
        else:
            shared.append((test, start, start + seconds, 1))
    across = [(test + (f" (and {many - 1} more beside it)" if many > 1 else ""), end - start) for test, start, end, many in shared]
    return across + [(test, seconds) for test, _start, seconds in holds_in(path, now)]


def holds_in(path: Path, now: float) -> list[tuple[str, float, float]]:
    """One holds file's holds: (the test, its start, its seconds)."""
    if not path.is_file():
        return []
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return []  # a file another program holds this moment: the next reading counts it (never a stopped level)
    holds: dict[tuple[str, float], float] = {}
    for line in text.splitlines():
        try:
            entry = json.loads(line)
            key = (str(entry["test"]), float(entry["start"]))
            holds[key] = float(entry["seconds"]) if "seconds" in entry else max(holds.get(key, 0.0), now - key[1], 0.0)
        except (ValueError, KeyError, TypeError):
            continue  # a line the plugin is still writing
    return [(test, start, seconds) for (test, start), seconds in holds.items()]


def waits_line(level: str, start_s: float, holds: list[tuple[str, float]], ongoing: bool) -> str:
    """The one line a level prints once its start wait and per-test holds sum past ``WAITS_TELL_S`` (item M-R17)."""
    held = sum(seconds for _test, seconds in holds)
    return (f"{level}: {WAITS_MARK} (item M-R17): the start wait {start_s / 60:.1f} min and {len(holds)} per-test hold(s) "
            f"{held / 60:.1f} min{' so far' if ongoing else ''}, {(start_s + held) / 60:.1f} min in all (decision 215's idle-input check: "
            "input on the PC, or .gate/dwayne-here there); the session tells Dwayne at its next check")


class Waits:
    """Item M-R17: one level's start wait and per-test holds, told in one line once their sum passes ``limit``. Until
    ``started`` gives the start wait's length (the seconds ``wait`` returned), it counts from the object's making."""

    def __init__(self, level: str, holds: Path | None, clock: Callable[[], float] = time.time, limit: float = WAITS_TELL_S) -> None:
        self.level, self.holds, self.clock, self.limit = level, holds, clock, limit
        self.begun = clock()
        self.start_s: float | None = None
        self.told = False
        self.said = 0  # the worker holds a line was printed for (item M-R25)
        self._lock = threading.Lock()

    def started(self, seconds: float) -> None:
        self.start_s = seconds

    def sums(self) -> tuple[float, list[tuple[str, float]]]:
        """(the start wait's seconds, each per-test hold), read now."""
        now = self.clock()
        start = self.start_s if self.start_s is not None else max(now - self.begun, 0.0)
        return start, read_holds(self.holds, now)

    def check(self, ongoing: bool = True) -> bool:
        """Print the line once the sum passes ``limit`` (never twice); whether it has been printed."""
        with self._lock:
            if not self.told:
                start, holds = self.sums()
                if start + sum(seconds for _test, seconds in holds) >= self.limit:
                    sys.stdout.write(f"\n{waits_line(self.level, start, holds, ongoing)}\n")  # one write: never split by the run's echo
                    sys.stdout.flush()
                    self.told = True
            return self.told

    def say_holds(self) -> None:
        """Item M-R25: a hold inside pytest-xdist's workers said in the level's output as it begins, once (a worker's own
        lines go nowhere; the run of one process prints its own)."""
        if self.holds is None:
            return
        _start, holds = self.sums()
        across = holds[: len(holds) - len(holds_in(self.holds, self.clock()))]
        for test, _seconds in across[self.said :]:
            sys.stdout.write(f"\n{self.level}: {test} held while .gate/dwayne-here is there (decision 215: `python tools/idle_input.py away` lets the tests go on)\n")
            sys.stdout.flush()
        self.said = max(self.said, len(across))

    @contextmanager
    def watched(self, every: float | None = None):
        """Read the waits every ``every`` seconds (``WAITS_EVERY_S`` as it reads at the call) while the block runs (its
        start wait and its tests), and once more at its end."""
        every = WAITS_EVERY_S if every is None else every
        stop = threading.Event()

        def watch() -> None:
            while not stop.wait(every):
                self.say_holds()
                self.check()

        thread = threading.Thread(target=watch, name="gate-waits", daemon=True)
        thread.start()
        try:
            yield self
        finally:
            stop.set()
            thread.join()
            self.check(ongoing=False)

    def entry(self) -> dict:
        """The run's ``runs.jsonl`` fields: ``held`` in minutes, each hold, and ``told`` when the line was printed."""
        _start, holds = self.sums()
        fields: dict = {"held": round(sum(seconds for _test, seconds in holds) / 60, 1)}
        if holds:
            fields["holds"] = [{"test": test, "minutes": round(seconds / 60, 1)} for test, seconds in holds]
        if self.told:
            fields["told"] = True
        return fields


# ---------------------------------------------------------------------------- the headless tests across workers (item M-R25)
def workers() -> int:
    """How many pytest-xdist workers run a level's headless tests; 1: the run's own process does, with no worker; 0: no run
    of their own, every test in one. ``JJCAD_GATE_WORKERS`` where it is set, 1 where pytest-xdist is not installed, else
    a third of the machine's threads, at most ``MOST_WORKERS``."""
    asked = os.environ.get(WORKERS_VAR, "").strip()
    if asked and not asked.isdigit():
        raise GateError(f"{WORKERS_VAR}={asked} is not a number of workers")
    if asked:
        return int(asked)
    return 1 if importlib.util.find_spec("xdist") is None else max(1, min(MOST_WORKERS, (os.cpu_count() or 1) // THREADS_A_WORKER))


class Runs(NamedTuple):
    """A level's pytest runs: their outcomes, the recordings their tests left (item M-R23), a log entry for each and, in a
    phase of the level (item M-R26), each run's phase file."""

    outcomes: list[Outcome]
    recordings: list[Path]
    entry: list[dict]
    specs: tuple = ()


class Phase(NamedTuple):
    """One phase of a level (item M-R26): its name (``one`` or ``two``), the folder of its files and phase one's plan."""

    name: str
    folder: Path
    plan: object  # tools/gate_phase.py's Plan


def run_tests(repo: Path, level: str, targets: list[str], headless: list[str], options: list[str], env: dict, runner: Runner, notes: list[str],
              phase: Phase | None = None) -> Runs:
    """A level's tests (``targets``, pytest's own when empty), with ``options`` for every run: in one process, or (item
    M-R25) in two runs where ``headless`` names the targets that can hold a headless test: those tests but the timing
    ones across workers (or, asked for one, in a process of their own), then the rest one at a time. Each run keeps its tests' durations and, at the full and quick
    levels, records what each test file ran, in files of its own. In a ``phase`` (item M-R26) each run loads
    ``tools/gate_phase.py``, which keeps phase one's tests or leaves them out, by the phase's file."""
    many = workers() if headless else 0
    parts = [("", targets, [], 1)]
    if many:
        across_workers = ["-n", str(many), "--dist", "load"] if many > 1 else []
        first = ("workers" if many > 1 else "headless", headless, ["-m", f"not ({ALONE})", *across_workers], many)
        parts = [first, ("alone", ui_last(repo, targets), ["-m", ALONE], 1)]
    outcomes, recordings, specs = [], [], []
    for part, own, select, _across in parts:
        own_env, plugins = dict(env), []
        name = f"{phase.name}-{part or 'all'}" if phase else part
        if phase:
            spec = phase_module().write_spec(phase.folder, name, phase.name, phase.plan)
            specs.append(spec)
            own_env[phase_module().ENV_VAR] = str(spec)
            plugins += ["-p", phase_module().PLUGIN]
        if level in ("full", "quick"):
            recording, reach = reach_recording(repo, level, own_env, name)
            recordings.append(recording)
            plugins += reach
        kept = keep_durations(repo, level, own_env, notes, name)
        outcomes.append(runner(repo, [*own, *select, *options, *plugins, *kept, REPORT], own_env))
    recordings = [recording for recording, outcome in zip(recordings, outcomes) if not outcome.empty]
    if many:
        outcomes = joined_outcomes(outcomes)
        (across, alone) = outcomes
        notes.append(
            f"{level}{f' phase {phase.name}' if phase else ''}: {tests_run(across.counts)} headless test(s) {f'across {many} workers' if many > 1 else 'in one process'} in {across.seconds} s, then "
            f"{tests_run(alone.counts)} one at a time in {alone.seconds} s: those marked timing and the UI tests (item M-R25)"
        )
    entry = [
        {"workers": by, "count": outcome.counts.get("passed", 0), "seconds": outcome.seconds, **({"phase": phase.name} if phase else {})}
        for (_part, _own, _select, by), outcome in zip(parts, outcomes)
    ]
    return Runs(outcomes, recordings, entry, tuple(specs))


class Phased(NamedTuple):
    """A level's tests in their phases (item M-R26): the outcomes, recordings and log entries of every run made, the log
    line's own fields (``phase``; for a level stopped after phase one ``stopped`` and ``not_run``) and whether it stopped."""

    outcomes: list[Outcome]
    recordings: list[Path]
    entry: list[dict]
    more: dict
    stopped: bool


def phase_module():
    """``tools/gate_phase.py`` (item M-R26), from this gate's own folder."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import gate_phase

    return gate_phase


def changed_tests_since(repo: Path, base: str) -> list[str]:
    """The test files that differ between the working tree and ``base``, or the base of the item in progress (item M-R26):
    phase one's changed tests."""
    ph = phase_module()
    paths = set(changed_files(repo, base))
    item = ph.item_base(repo)
    if item and item != base:
        try:
            paths |= set(changed_files(repo, item))
        except GateError:
            pass  # a base this clone does not hold: the level's own base still counts
    return sorted(path for path in paths if ph.is_test_file(path) and (repo / path).is_file())


def phased(repo: Path, level: str, selection: list[str], targets: list[str], headless: list[str], options: list[str], env: dict, runner: Runner,
           notes: list[str], changed: list[str]) -> Phased:
    """A level's tests (``run_tests``'s arguments; ``selection`` names what ``targets`` select, ``tests`` where they are
    pytest's own) in two phases where the selection holds a changed or a recently red test (item M-R26,
    ``tools/gate_phase.py``): those first; a red phase one stops the level, logged "phase one failed; the rest not run"
    with the selected test files not run whole; a green one is followed by every other selected test, each run once."""
    ph = phase_module()
    one_phase = os.environ.get(PHASES_VAR, "").strip() == "0"
    first = ph.Plan([], [], []) if one_phase else ph.plan(repo, selection, changed, ph.recently_red(repo))
    if not first:
        runs = run_tests(repo, level, targets, headless, options, env, runner, notes)
        return Phased(runs.outcomes, runs.recordings, runs.entry, {"phase": {"one": None, **({"off": True} if one_phase else {})}}, False)
    folder = repo / ph.PHASES / f"{level}-{datetime.now():%Y%m%d-%H%M%S-%f}-{os.getpid()}"
    notes.append(
        f"{level}: phase one (item M-R26): {len(first.files)} changed or recently red test file(s) whole and {len(first.tests)} recently red test(s) "
        f"of other files, before every other selected test"
    )
    try:
        one = run_tests(repo, level, first.targets, [t for t in first.targets if not is_ui_target(t)], options, env, runner, notes, Phase("one", folder, first))
        ran_none = all(outcome.empty for outcome in one.outcomes)
        info: dict = {"one": {"files": first.files, "tests": first.tests, "count": counted(one.outcomes)[0], "ok": ran_none or all(o.ok for o in one.outcomes)}}
        if not ran_none and not all(outcome.ok for outcome in one.outcomes):
            left = ph.not_run(repo, selection, first)
            notes.append(f"{level}: {ph.STOPPED} (item M-R26): {len(left)} selected test file(s) not run whole")
            more = {"phase": {**info, "failed_in": "one"}, "stopped": "phase one", "not_run": left}
            return Phased(one.outcomes, one.recordings, one.entry, more, True)
        two = run_tests(repo, level, targets, headless, options, env, runner, notes, Phase("two", folder, first))
        outcomes = list(two.outcomes)
        if not ran_none and all(outcome.empty for outcome in outcomes):  # phase one took every selected test
            outcomes = [outcome._replace(ok=True) for outcome in outcomes]
        wrong = ph.compare(list(one.specs), list(two.specs))
        if wrong:
            outcomes.append(Outcome(False, {}, 0.0, wrong, 1))
        outcomes = ([] if ran_none else list(one.outcomes)) + outcomes
        info["failed_in"] = None if all(outcome.ok for outcome in outcomes) else "two"
        return Phased(outcomes, one.recordings + two.recordings, one.entry + two.entry, {"phase": info}, False)
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def ui_last(repo: Path, targets: list[str]) -> list[str]:
    """The targets of a level's run one at a time, or every folder and test file of ``tests`` where it names none: the UI
    ones last, so the headless timing tests run in a process no window has been opened in."""
    own = targets or [
        path.relative_to(repo).as_posix()
        for path in sorted((repo / "tests").iterdir())
        if (any(path.rglob("test_*.py")) if path.is_dir() else path.match("test_*.py"))
    ]
    return [target for target in own if not is_ui_target(target)] + [target for target in own if is_ui_target(target)]


def joined_outcomes(outcomes: list[Outcome]) -> list[Outcome]:
    """The two runs of a level as the gate judges them: one that found no test of its own passes beside one that did, and
    two that passed must have left no test out: the second deselects each test the first ran, and, beyond those, only
    the goldens this machine's profile does not match."""
    across, alone = outcomes
    if across.empty != alone.empty:
        across, alone = (o._replace(ok=True) if o.empty else o for o in (across, alone))
    if across.ok and alone.ok:
        match = re.search(r"\b(\d+) deselected\b", alone.goldens)
        left = alone.counts.get("deselected", 0) - (int(match.group(1)) if match else 0)
        ran = tests_run(across.counts)
        if left != ran:
            alone = alone._replace(ok=False, summary=f"the run one at a time left out {left} test(s) and the one across workers ran {ran}: a test was run twice or not at all (item M-R25)")
    return [across, alone]


def counted(outcomes: list[Outcome]) -> tuple[int, float]:
    return sum(o.counts.get("passed", 0) for o in outcomes), round(sum(o.seconds for o in outcomes), 2)


def smoke_tests(repo: Path) -> list[str]:
    path = repo / SMOKE_FILE
    if not path.is_file():
        raise GateError(f"{SMOKE_FILE} is missing")
    return [line.split("#", 1)[0].strip() for line in path.read_text(encoding="utf-8").splitlines() if line.split("#", 1)[0].strip()]


# ---------------------------------------------------------------------------- levels
Runner = Callable[[Path, list[str], "dict | None"], Outcome]


def log_run(repo: Path, level: str, ok: bool, count: int, seconds: float, note: str = "", waited: float = 0.0, waits: Waits | None = None,
            outcomes: Sequence[Outcome] = (), more: dict | None = None) -> None:
    """One line in ``.gate/runs.jsonl`` for this run: level, result, count and minutes (decision 113), and the minutes of
    them spent on the idle-input wait (``waited``, given in seconds), which ``tools/items.py metrics`` leaves out of
    decision 113's mean (M-J's review, major 3); since item M-R17 also the minutes its tests were held (``held``), each
    hold, and ``told`` when the level printed its waits line; since item M-R24 the item in progress and what failed in
    its pytest runs (``outcomes``), and ``more`` (the tree, a quick's tier, what was found late)."""
    tier = tier_module()
    try:
        own = {"item": tier.item_in_progress(repo)}
    except tier.TierError as exc:
        own = {"item": None, "item_unread": str(exc)}
    end = datetime.now()
    entry = {"run": f"{end:%Y%m%d-%H%M%S%f}-{os.getpid()}", "level": level, "asked": ASKED[0] or level, "ok": ok, "count": count, "seconds": seconds,
             "minutes": round((time.time() - RUN_START[0]) / 60, 1), "waited": round(waited / 60, 1), "end": f"{end:%Y-%m-%d %H:%M}", "note": note,
             **(waits.entry() if waits is not None else {"held": 0.0}), **own, **tier.failure_fields(outcomes), **(more or {})}
    if REACH:
        entry["reach"] = dict(REACH)
    path = repo / RUNS_LOG
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(entry) + "\n")
    TESTS_BEGAN[0] = False


def count_check(repo: Path, base: str) -> tuple[bool, list[str], dict | None]:
    """The counts that only rise (item M-R11): (passed, the lines to print, the counts measured or None). A tree with no
    ``tests/rising_counts.txt`` whose base has none either (a made repository) is not measured."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import gate_counts

    if not (repo / gate_counts.COUNTS_FILE).is_file() and gate_counts.base_text(repo, base) is None:
        return True, [f"counts: no {gate_counts.COUNTS_FILE} here or at the base: nothing compared"], None
    env, marker = judged_env(repo, dict(os.environ))  # measure builds its collection's environment from os.environ
    try:
        with environ(env):
            measured = gate_counts.measure(repo)
    except gate_counts.CountError as exc:
        return False, [f"counts: {exc}"], None
    unjudged = judged_failure(marker, "the count check's collection")
    if unjudged:
        return False, [f"counts: {unjudged}"], None
    ok, lines = gate_counts.check(repo, base, measured)
    return ok, lines, measured


def stub_check(repo: Path, level: str) -> list[str]:
    """Check S1 (item M-R34) at every level (decision 612 (a), item M-R35): the lines that fail the level, one for each
    place under jjcad, tools or tests that holds the fail-first stub's marker, or none; so a pass or hand-off commit's
    gate, which runs no static checks, no longer reaches origin with a stub left in. The search is
    ``tools/static_checks.py``'s (``stubs_left``: git's own view, tracked files and those it does not ignore), made here
    by the gate itself, since a gate run from a base copy loads that judged module only in the processes it starts
    (item M-R20). A search that cannot run fails the level too."""
    proc = subprocess.run([*S1_GREP, S1_MARKER, "--", *S1_PATHS], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode == 1:  # git grep: nothing found
        return []
    if proc.returncode != 0:
        return [f"{level}: {S1_UNREAD}: {proc.stderr.strip() or proc.stdout.strip()}"]
    places = [":".join(line.split(":", 2)[:2]) for line in proc.stdout.splitlines() if line.strip()]
    return [f"{S1_MARKER} left in `{place}`: restore the file from the copy kept before the stub (git cannot restore an untracked one), then gate again." for place in places]


def stubs_failed(repo: Path, level: str, lines: list[str]) -> int:
    """A level stopped by check S1, before its tests ran: no record, the run logged with why (a marker left, or a search
    that could not run)."""
    unread = any(S1_UNREAD in line for line in lines)
    for line in lines:
        print(line)
    why = S1_UNREAD if unread else "check S1: a stub's marker left"
    said = S1_UNREAD if unread else "check S1: a fail-first stub's marker left under jjcad, tools or tests"
    print(f"{level}: FAILED ({said}): the tests were not run; no record written.")
    log_run(repo, level, False, 0, 0.0, why)
    return 1


def counts_failed(repo: Path, level: str, notes: list[str], waited: float = 0.0) -> int:
    """A level stopped by its count check, before its tests ran: no record, the run logged."""
    for note in notes:
        print(note)
    print(f"{level}: FAILED (the counts that only rise, tools/gate_counts.py): the tests were not run; no record written.")
    log_run(repo, level, False, 0, 0.0, "the counts that only rise", waited)
    return 1


def finish(repo: Path, level: str, tree: str, base: str, outcomes: list[Outcome], ok: bool, notes: list[str], waited: float = 0.0,
           extra: dict | None = None, waits: Waits | None = None, more: dict | None = None) -> int:
    """Print the level's result and write its record when it passed on an unchanged tree; log the run either way, with
    the seconds it spent on the idle-input wait and the holds of its tests (``waits``, item M-R17). ``extra`` goes into
    the record's entry (the full level's counts), ``more`` into the log's (item M-R24), beside the tree, HEAD and whether
    the gate ran from a base copy."""
    count, seconds = counted(outcomes)
    head = git(repo, "rev-parse", "HEAD")
    more = {"tree": tree, "head": head, **({"judged": True} if judge_tools() is not None else {}), **(more or {})}
    for note in notes:
        print(note)
    after = tree_id(repo)
    if ok and after != tree:
        print(f"{level}: {count} passed in {seconds} s, but the working tree changed during the run (tree {tree[:12]} before, {after[:12]} after): no record written.")
        log_run(repo, level, False, count, seconds, "the working tree changed during the run", waited, waits, outcomes, more)
        return 1
    if not ok:
        failed = "; ".join(o.summary for o in outcomes if not o.ok) or "a check failed"
        if more.get("stopped"):  # item M-R26: the log's words for a level a red phase one stopped
            failed = f"{phase_module().STOPPED}: {failed}"
        print(f"{level}: FAILED ({failed}): no record written.")
        log_run(repo, level, False, count, seconds, failed, waited, waits, outcomes, more)
        return 1
    entry = {"level": level, "head": head, "tree": tree, "base": base, "count": count, "seconds": seconds, **versions(),
             "date": datetime.now().isoformat(timespec="seconds"), **(extra or {})}
    if judge_tools() is not None:  # item M-R20: what this run's judged processes loaded from the base copy
        entry["judged"] = {"tools": str(judge_tools()), "loaded": dict(sorted(JUDGED_LOADED.items()))}
    path = write_record(repo, tree, level, entry)
    log_run(repo, level, True, count, seconds, waited=waited, waits=waits, outcomes=outcomes, more=more)
    print(f"{level}: {count} passed in {seconds} s; record written: {path.relative_to(repo)}")
    return 0


def quick(repo: Path, base: str | None = None, runner: Runner = run_pytest, select: Callable | None = None, desktop: Callable = desktop_lock,
          wait: Callable = idle_wait) -> int:
    """The quick level, inside the run lock. Its pytest run takes the desktop lock itself when it collects a UI test
    (``tests/conftest.py``); before that run it waits for decision 215's idle-input check (decision 261, item M-J)."""
    base = base or base_of(repo)
    changed = changed_files(repo, base)
    REACH.clear()  # this run's notes alone, never an earlier level's of the same process
    with tier_errors():
        readers = tier_module().reached_readers(repo, changed)  # item M-R24 (S298): the tests that read the test tree
    if is_docs_only(changed):
        with run_lock(repo, "quick"):
            return docs_quick(repo, base, changed, runner, readers)
    cut_notes: list[str] = []
    if select is None:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from gate_map import ImportMap, reachable
        from gate_reach import narrowed

        imports = ImportMap(repo)
        dropped: list[str] = []
        reached, cut_notes = narrowed(repo, base, changed, lambda r, c: reachable(r, c, imports), dropped=dropped)
        REACH.clear()
        REACH.update(reach_entry(cut_notes, whole=reached is None))
        REACH["dropped"] = dropped  # item M-R23: the import map's test files the cut left out, so a miss can be traced
    else:
        reached = select(repo, changed)
    if reached is None:
        if not static_check(repo, base):  # the full level does not run them, so they run here first (B9)
            print("quick: FAILED (the static checks): the full level was not started; no record written.")
            log_run(repo, "quick", False, 0, 0.0, "the static checks failed")
            return 1
        print(
            "quick: the change reaches the whole suite (pyproject.toml, .github or tests/conftest.py): the full level runs instead, then the "
            "checks only quick runs, and its record stands for quick"
        )
        code = full(repo, runner=runner, wait=wait, desktop=desktop, reach=dict(REACH))
        return code or stand_for_quick(repo, base, changed, runner, wait, desktop)
    if readers:
        reached = sorted(set(reached) | set(readers))
        cut_notes = [*cut_notes, f"quick: {len(readers)} test file(s) of {tier_module().TREE_READERS.as_posix()} run (a change under tests/, of a file they read, or of a tool)"]
    with run_lock(repo, "quick"):
        return code_quick(repo, base, changed, reached, runner, cut_notes, wait=wait, desktop=desktop)


@contextmanager
def tier_errors():
    """A list or a record the tier cannot read fails the level in its words (``GateError``)."""
    try:
        yield
    except tier_module().TierError as exc:
        raise GateError(str(exc)) from None


# Item M-R21 (a), S266 (9): the checks only quick runs, which a full level run in quick's place runs after it, each named
# in the full record's ``stands_for_quick`` (``tools/base_judge.py``'s ``QUICK_CHECKS`` reads the same names).
QUICK_CHECKS = ("static checks", "kb_gen --check", "kb_gen --refs", "1024x728 rerun")
# Check S1 at every level (item M-R35): the fail-first stub's marker, in two parts so the rules' own git grep finds none in
# this file, and the folders it is looked for in, as tools/static_checks.py's MARKER and LINT_PATHS (a test holds them equal).
S1_MARKER = "ST" + "UB"
S1_PATHS = ("jjcad", "tools", "tests")
S1_GREP = ("git", "grep", "-n", "-I", "--untracked", "-e")  # static_checks.stubs_left's flags (the same test holds them)
S1_UNREAD = "check S1 could not run: git grep failed"
S1_PASSED = "no fail-first stub's marker under jjcad, tools or tests"  # a passed level's line and log field (Mr. Hamilton's FLAG on M-R35)


def stand_for_quick(repo: Path, base: str, changed: list[str], runner: Runner, wait: Callable, desktop: Callable) -> int:
    """After a quick that reached the whole suite ran the full level (which passed), the checks only quick runs beside its
    tests: ``kb_gen --check`` and ``--refs``, and the changed UI test files again at 1024 x 728 (the static checks ran
    before the full level). Each is named with its result in the full record's ``stands_for_quick``, with the base, so
    the record of the same tree stands for quick, which ``tools/base_judge.py`` reads for an item at its base (item
    M-R21 (a), S266 (9)). A check that fails fails the quick and leaves the full record standing for no quick."""
    tree = tree_id(repo)
    checks = {QUICK_CHECKS[0]: "passed (before the full level)"}
    checks[QUICK_CHECKS[1]] = "passed" if kb_check(repo) else "FAILED"
    checks[QUICK_CHECKS[2]] = "passed" if kb_refs(repo, base) else "FAILED"
    rerun: list[Outcome] = []
    ui_tests = [p for p in changed if re.match(r"tests/.*test_[^/]*\.py$", p) and (repo / p).is_file() and is_ui_target(p)]
    if ui_tests:
        with desktop("gate.py quick"), run_lock(repo, "quick"):
            wait(repo)  # decision 215: a run that shows windows starts only once the PC is left alone
            env, _log = traced_env(repo, {"JJCAD_TEST_SCREEN": SMALL_SCREEN})
            TESTS_BEGAN[0] = True
            outcome = runner(repo, [*ui_tests, "-q", "-p", "no:cacheprovider", "-p", "trace_diag", "-p", IDLE_PLUGIN, REPORT], env)
        rerun.append(outcome)
        result = f"{len(ui_tests)} changed UI test file(s) at JJCAD_TEST_SCREEN={SMALL_SCREEN}: {outcome.summary}"
        checks[QUICK_CHECKS[3]] = ("passed: " if outcome.ok else "FAILED: ") + result
    else:
        checks[QUICK_CHECKS[3]] = "none: no changed UI test file"
    failed = [name for name, value in checks.items() if value.startswith("FAILED")]
    if not failed and tree_id(repo) != tree:
        failed = ["the working tree changed during the checks"]
    if failed:
        print(f"quick: FAILED ({'; '.join(failed)}): the full level's record stands for no quick.")
        log_run(repo, "quick", False, 0, 0.0, f"after the full level: {'; '.join(failed)}", outcomes=rerun)
        return 1
    record = read_record(repo, tree)
    entry = (record.get("levels") or {}).get("full")
    if entry is None:
        print(f"quick: FAILED: the full level wrote no record of the tree {tree[:12]}: none stands for quick.")
        return 1
    entry["stands_for_quick"] = {"base": base, "checks": checks}
    write_record(repo, tree, "full", entry)
    print("quick: the full level's record stands for quick: " + "; ".join(f"{name}: {value}" for name, value in checks.items()))
    return 0


def reach_entry(notes: list[str], whole: bool = False) -> dict:
    """Item M-R16 (a): a quick's reach notes for its ``runs.jsonl`` entry: each line as it reads, the cut line's figures as
    numbers (``from`` N and ``to`` M test files, the minutes of each), and whether the change reached the whole suite."""
    found = next((m for m in (_CUT.search(note) for note in notes) if m), None)
    cut = {"from": int(found["n"]), "to": int(found["m"]), "minutes": float(found["a"]), "of_minutes": float(found["b"])} if found else None
    return {"notes": list(notes), "cut": cut, **({"whole_suite": True} if whole else {})}


def docs_quick(repo: Path, base: str, changed: list[str], runner: Runner, readers: list[str] | None = None) -> int:
    """A docs-only change: the KB's checks and its test; and where it changes a table the tests that read the test tree
    read, or a Markdown file under ``tests/``, those tests (``readers``, item M-R24)."""
    tree = tree_id(repo)
    stubs = stub_check(repo, "quick")  # a pass commit's gate (item M-R35)
    if stubs:
        return stubs_failed(repo, "quick", stubs)
    notes = [f"quick: {len(changed)} changed file(s) since {base[:12]}, docs only: kb_gen --check, kb_gen --refs and tests/unit/test_kb_gen.py",
             f"quick: check S1: {S1_PASSED}"]
    targets = ["tests/unit/test_kb_gen.py", *(r for r in readers or [] if r != "tests/unit/test_kb_gen.py")]
    if readers:
        notes.append(f"quick: a table the tests read changed: the {len(readers)} test file(s) of {tier_module().TREE_READERS.as_posix()} run")
    ok = kb_check(repo) and kb_refs(repo, base)
    outcome = runner(repo, [*targets, "-q", "-p", "no:cacheprovider", *([REPORT] if readers else [])], None)
    return finish(repo, "quick", tree, base, [outcome], ok and outcome.ok, notes, more={"check_s1": S1_PASSED})


def is_ui_target(target: str) -> bool:
    """A test file, node id or folder whose collection can hold a test of the UI tier, the folder ``tests/ui``
    (``tests/conftest.py``'s rule): one inside it, or a folder holding it (``tests``)."""
    path = target.split("::", 1)[0].replace("\\", "/").rstrip("/")
    return path == "tests/ui" or path.startswith("tests/ui/") or (bool(path) and "tests/ui".startswith(path + "/"))


def code_quick(repo: Path, base: str, changed: list[str], reached: list[str], runner: Runner, cut_notes: list[str] | None = None,
               wait: Callable = idle_wait, desktop: Callable = desktop_lock) -> int:
    tree = tree_id(repo)
    outcomes: list[Outcome] = []
    notes = [f"quick: {len(changed)} changed file(s) since {base[:12]}", *(cut_notes or [])]
    counts_ok, count_lines, _measured = count_check(repo, base)
    notes += count_lines
    if not counts_ok:
        return counts_failed(repo, "quick", notes)
    changed_tests = [p for p in changed if re.match(r"tests/.*test_[^/]*\.py$", p) and (repo / p).is_file()]
    smoke = smoke_tests(repo)
    with tier_errors():
        cut = tier_module().tier(repo, reached, changed_tests)  # item M-R24: the other reached UI tests wait for the item's full gate
    files = sorted(set(cut.run) | set(changed_tests))
    targets = files + [node for node in smoke if node.split("::")[0] not in files]
    notes += [f"quick: {len(reached)} reachable test file(s), {len(changed_tests)} changed, {len(smoke)} smoke test(s)", cut.note]
    tier = {"left": cut.left, "earlier": cut.earlier, "ran": [p for p in files if is_ui_target(p)], "left_minutes": left_minutes(repo, cut.left)}
    one_seed = RANDOM_ORDER not in files
    if one_seed:
        notes.append("quick: the random-order test runs one seed (JJCAD_RANDOM_ORDER_SEEDS=1); the change does not reach it")
    shows_windows = any(is_ui_target(t) for t in targets)
    waited = 0.0
    waits: Waits | None = None
    # Decision 261 (item M-J): a run that collects a UI test waits for the idle-input check inside the desktop lock, as
    # full and screen do (M-J's review, major 1); its environment is built inside the lock, so the pytest child names
    # the gate as its holder (JJCAD_DESKTOP_LOCK_HOLDER) and runs in it, never waiting on a busy lock after the check.
    with desktop("gate.py quick") if shows_windows else nullcontext():
        env, log = traced_env(repo, {"JJCAD_RANDOM_ORDER_SEEDS": "1"} if one_seed else None)
        plugins = ["-p", "trace_diag"]
        if shows_windows:
            waits = Waits("quick", holds_file(repo, "quick", env))  # item M-R17: the start wait and the holds, told past 20 minutes
        with waits.watched() if waits is not None else nullcontext():
            if waits is not None:
                waited = wait(repo)
                waits.started(waited)
                plugins += ["-p", IDLE_PLUGIN]  # each test held while .gate/dwayne-here is there, as at full and screen
                notes.append(f"quick: started once 5 minutes passed with no mouse or keyboard input (decision 215; waited {waited / 60:.1f} min)")
            else:
                notes.append("quick: no UI test reached: no idle-input wait")
            TESTS_BEGAN[0] = True
            own = list(dict.fromkeys(targets))
            runs = phased(repo, "quick", own, own, [t for t in own if not is_ui_target(t)], ["-q", "-p", "no:cacheprovider", *plugins], env, runner, notes,
                          changed_tests_since(repo, base))
            outcomes += runs.outcomes
            ui_tests = [p for p in changed_tests if is_ui_target(p)]
            if ui_tests and not runs.stopped:  # item M-R26: a red phase one stops the level here
                small_env, _ = traced_env(repo, {"JJCAD_TEST_SCREEN": SMALL_SCREEN, **({HOLDS_VAR: env[HOLDS_VAR]} if waits is not None else {})})
                kept = keep_durations(repo, "quick", small_env, notes, part="small-screen")
                outcomes.append(runner(repo, [*ui_tests, "-q", "-p", "no:cacheprovider", *plugins, *kept, REPORT], small_env))  # no recording
                notes.append(f"quick: {len(ui_tests)} changed UI test file(s) again at JJCAD_TEST_SCREEN={SMALL_SCREEN}")
    if runs.stopped:  # item M-R26: a red phase one stops the level, the checks after its tests too (item-check round 1, note 7)
        ok = False
    else:
        ok = all(o.ok for o in outcomes) and kb_check(repo)
        ok = static_check(repo, base) and ok
    notes += golden_note("quick", outcomes) + new_view_note("quick", outcomes)
    notes.append(trace_note("quick", log))
    code = finish(repo, "quick", tree, base, outcomes, ok, notes, waited=waited, waits=waits, more={"tier": tier, "runs": runs.entry, **runs.more})
    renew(repo, runs.recordings, tree, "quick", files, code, cut.left)  # every file of `files` ran whole, at the full seed count (one_seed spares them)
    return code


def left_minutes(repo: Path, left: list[str]) -> float | None:
    """The minutes the UI test files a tier left took when the reach record last ran them, or None without a record."""
    try:
        seconds = json.loads((repo / REACH_RECORD).read_text(encoding="utf-8"))["seconds"]
        return round(sum(float(seconds.get(path, 0.0)) for path in left) / 60, 1)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def trace_note(level: str, log: Path) -> str:
    """The trace a failed test left: the run's log, and each worker's own beside it (item M-R25)."""
    written = [path for path in [log, *sorted(log.parent.glob(f"{log.stem}-gw*{log.suffix}"))] if path.exists()]
    return f"{level}: " + (f"trace written: {', '.join(str(path) for path in written)}" if written else "no trace written")


def reach_recording(repo: Path, level: str, env: dict, part: str = "") -> tuple[Path, list[str]]:
    """Item M-R23: the level's pytest run records what each test file ran (the ``tools.gate_reach`` plugin) into a file
    of its own under ``.gate/reach-pending``, never into the record itself: the file, and the plugin's arguments. The
    gate's own process loads no reach module for it, so one that cannot load fails the judged run in its words.
    ``part`` keeps a level's two runs apart, as ``keep_durations``'s does."""
    path = repo / REACH_PENDING / f"{level}{'-' + part if part else ''}-{datetime.now():%Y%m%d-%H%M%S-%f}-{os.getpid()}.json"
    env[REACH_VAR] = str(path)
    return path, ["-p", "tools.gate_reach"]


def renew(repo: Path, recordings: list[Path], tree: str, level: str, whole: list[str] | None, code: int, left: list[str] | None = None) -> None:
    """Item M-R23 (Mr. Hamilton's H4): a passed level's recording kept as a renewal of the reach record for the tree it
    tested, with the files it ran whole (None: every file) and those the tier left unrun though the change reached them
    (``left``, item M-R24), and adopted once a commit holds that tree, now or at a later quick
    (``tools/gate_reach.py``'s ``keep`` and ``adopt``); a failed level's recording removed. A level of two runs left two
    recordings, joined first (``join``, item M-R25)."""
    if code != 0:
        for recording in recordings:
            recording.unlink(missing_ok=True)
            for folder in ("workers", "parts"):
                shutil.rmtree(recording.parent / f"{recording.stem}.{folder}", ignore_errors=True)
        return
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import gate_reach

        notes = (gate_reach.join(recordings) if len(recordings) > 1 else []) + gate_reach.keep(recordings[0], tree, level, whole, left) + gate_reach.adopt(repo)
    except Exception as exc:  # noqa: BLE001 - the level passed; its recording is only not kept, which the line says
        notes = [f"{level}: the recording of what each test file ran was not kept ({type(exc).__name__}: {exc}): the reach record stands as it was"]
    for note in notes:
        print(note)


def static_check(repo: Path, base: str) -> bool:
    """``tools/static_checks.py check``: ruff, the format check on added files, the layers contract and pyright on
    jjcad/core, each against its baseline (chunk 6 item B9); its lines are printed for the session to read."""
    env, marker = judged_env(repo, dict(os.environ))
    script = ["tools/static_checks.py"] if marker is None else ["-c", STATIC_RUN]  # from a base copy: the base's module (item M-R20)
    proc = subprocess.run([sys.executable, *script, "check", "--base", base], cwd=repo, env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    print(proc.stdout.strip())
    if proc.returncode != 0 and proc.stderr.strip():
        print(proc.stderr.strip())
    unjudged = judged_failure(marker, "the static checks")
    if unjudged:
        print(f"static checks: FAILED: {unjudged}")
    return proc.returncode == 0 and not unjudged


def kb_check(repo: Path) -> bool:
    proc = subprocess.run([sys.executable, "tools/kb_gen.py", "--check"], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(proc.stdout.strip())
    return proc.returncode == 0


def kb_refs(repo: Path, base: str) -> bool:
    """``kb_gen --refs BASE``: printed for the session to read; a citation into a file that is gone or past its end fails."""
    proc = subprocess.run([sys.executable, "tools/kb_gen.py", "--refs", base], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(proc.stdout.strip())
    broken = [line for line in proc.stdout.splitlines() if "(the file is gone)" in line or "(past the end" in line]
    for line in broken:
        print(f"kb_gen --refs: a citation no longer points into its file: {line.strip()}")
    return proc.returncode == 0 and not broken


def traced_level(repo: Path, level: str, args: list[str], extra_env: dict | None, runner: Runner, wait: Callable, pointer: Callable, desktop: Callable,
                 headless: Sequence[str] = ()) -> int:
    """A level that shows windows: inside the desktop lock and the run lock, after the idle-input wait (decision 215),
    each test held while ``.gate/dwayne-here`` is there. ``headless``: the targets that hold its headless tests, which
    run across workers first (``run_tests``, item M-R25)."""
    base = base_of(repo)
    tree = tree_id(repo)
    with desktop(f"gate.py {level}"), run_lock(repo, level):
        stubs = stub_check(repo, level)  # check S1 at full and screen too (decision 612 (a), item M-R35)
        if stubs:
            return stubs_failed(repo, level, stubs)
        counts_ok, count_lines, measured = count_check(repo, base)
        if not counts_ok:
            return counts_failed(repo, level, count_lines)
        env, log = traced_env(repo, extra_env)
        waits = Waits(level, holds_file(repo, level, env))  # item M-R17: the start wait and the holds, told past 20 minutes
        with waits.watched():
            waited = wait(repo)
            waits.started(waited)
            before = pointer()
            kept_note: list[str] = []
            TESTS_BEGAN[0] = True
            runs = phased(repo, level, args or ["tests"], args, list(headless), ["-p", "trace_diag", "-p", IDLE_PLUGIN], env, runner, kept_note,
                          changed_tests_since(repo, base))
            outcomes = runs.outcomes
            after = pointer()
        notes = [*(f"{level}: {outcome.summary}" for outcome in outcomes), *count_lines, f"{level}: check S1: {S1_PASSED}", *golden_note(level, outcomes),
                 *new_view_note(level, outcomes), *kept_note, trace_note(level, log),
                 f"{level}: started once 5 minutes passed with no mouse or keyboard input (decision 215; waited {waited / 60:.1f} min)"]
        if before is not None:
            notes.append(f"{level}: the real pointer at {before} before and {after} after" + ("" if before == after else " (moved during the run)"))
        more: dict = {"runs": runs.entry, "check_s1": S1_PASSED, **runs.more}
        if not all(outcome.ok for outcome in outcomes):  # item M-R24's detector (H10): a failed UI test whose file a quick gate's tier left to this gate
            tier = tier_module()
            with tier_errors():
                late = tier.late(repo, tuple(test for outcome in outcomes for test in outcome.failed))
                notes += tier.late_lines(level, late)
                if tier.failure_fields(outcomes).get("failed_unknown"):  # none named, or only a helper's line (round 2, row 11)
                    notes += tier.untraced_lines(level, repo)
            more.update({"late": late} if late else {})
        code = finish(repo, level, tree, base, outcomes, all(outcome.ok for outcome in outcomes), notes, waited=waited,
                      extra={"counts": measured} if measured else None, waits=waits, more=more)
        if runs.recordings:
            renew(repo, runs.recordings, tree, level, None, code)  # the full level runs every file whole
        return code


def full(repo: Path, runner: Runner = run_pytest, wait: Callable = idle_wait, pointer: Callable = read_pointer, desktop: Callable = desktop_lock,
         reach: dict | None = None) -> int:
    """The full level; ``reach``, the notes of the quick that runs it instead (item M-R16 (a)), goes into its log line."""
    REACH.clear()
    REACH.update(reach or {})
    return traced_level(repo, "full", [], None, runner, wait, pointer, desktop, HEADLESS)


def screen(repo: Path, runner: Runner = run_pytest, wait: Callable = idle_wait, pointer: Callable = read_pointer, desktop: Callable = desktop_lock) -> int:
    REACH.clear()
    return traced_level(repo, "screen", ["tests/ui"], {"JJCAD_TEST_SCREEN": SMALL_SCREEN}, runner, wait, pointer, desktop)


def setup(repo: Path, runner: Runner = run_pytest, wait: Callable = idle_wait, pointer: Callable = read_pointer, desktop: Callable = desktop_lock,
          git_runner: Callable | None = None, gh_runner: Callable | None = None) -> int:
    """A session's setup gate (item M-R24, decision 549 (a)): while a commit's gate is the bounded tier, the full level
    unless HEAD is a session's hand-off commit with a full record and a green run, where the quick one is enough."""
    why = tier_module().setup_needs_full(repo, tree_id(repo), git_runner, gh_runner)
    if why:
        print(f"setup: the full gate runs (item M-R24): {why}", flush=True)
        ASKED[0] = "full"
        return full(repo, runner=runner, wait=wait, pointer=pointer, desktop=desktop)
    print("setup: the quick gate is enough (item M-R24): HEAD is a session's hand-off with a full record and a green run", flush=True)
    ASKED[0] = "quick"
    return quick(repo, runner=runner, wait=wait, desktop=desktop)


def status(repo: Path) -> int:
    for label, tree in (("working tree", tree_id(repo)), ("HEAD", git(repo, "rev-parse", "HEAD^{tree}"))):
        levels = read_record(repo, tree).get("levels", {})
        print(f"{label} (tree {tree[:12]}):")
        for level in LEVELS:
            entry = levels.get(level)
            print(f"  {level}: " + (f"{entry['count']} passed in {entry['seconds']} s, {entry['date']}" if entry else "none"))
    return 0


def keep_printing(stream=None) -> None:
    """A character the stream's encoding lacks is replaced, never raised: a failed ``approx`` printed one and killed a level
    writing to a file or a pipe in the Windows code page, with no summary and no line in the log (N2's fifth planted fault)."""
    stream = sys.stdout if stream is None else stream
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(errors="replace")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="gate.py", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="level", required=True)
    q = sub.add_parser("quick", help="the tests the change reaches, the smoke set, kb_gen --check")
    q.add_argument("--base", help="the revision the change starts from (default: the branch's last pushed commit)")
    f = sub.add_parser("full", help="the whole suite, once 5 minutes pass with no mouse or keyboard input (decision 215)")
    for level in (q, f):
        level.add_argument("--serial", action="store_true", help="the level's two runs with no worker, one process each (item M-R25)")
    sub.add_parser("screen", help="tests/ui at 1024x728, once 5 minutes pass with no mouse or keyboard input")
    sub.add_parser("setup", help="a session's setup gate: full, unless HEAD is a hand-off commit with a full record and a green run")
    sub.add_parser("status")
    args = parser.parse_args(argv)
    RUN_START[0], ASKED[0] = time.time(), args.level
    if getattr(args, "serial", False):
        os.environ[WORKERS_VAR] = "1"
    keep_printing()
    try:
        if args.level == "quick":
            return quick(REPO, args.base)
        if args.level == "full":
            return full(REPO)
        if args.level == "screen":
            return screen(REPO)
        if args.level == "setup":
            return setup(REPO)
        return status(REPO)
    except GateError as exc:
        print(f"gate.py {args.level}: {exc}: no record written.")
        if args.level != "status" and not getattr(exc, "gate_logged", False):
            level = args.level if args.level in LEVELS else ASKED[0] if ASKED[0] in LEVELS else "full"  # setup is no level of its own
            log_run(REPO, level, False, 0, 0.0, f"could not run: {exc}", more={"failed_unknown": True} if TESTS_BEGAN[0] else None)
        return 1


if __name__ == "__main__":
    sys.exit(main())
