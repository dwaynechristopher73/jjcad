"""Mutation on an item's changed core and solver lines (item M-R9, decisions 330, 333 and 399): the tests shown able to fail.

    python tools/mutate_lines.py --base <the commit before the item's first> [--item <id>] [--budget SECONDS] [--workers N] [--unreached-tests FILE ...] [--files FILE ...]
    python tools/nightly.py --only mutation --lines-since <commit> [--item <id>]      (the same step, by event)

Run by the item routine (``.claude/skills/item-done/SKILL.md``, step 2a) after the full gate and before the reviewer,
for an item that changed lines under ``jjcad/core`` or ``jjcad/solver`` (``SCOPE``; the solver since decision 399,
M29). It takes the lines ``git diff <base> HEAD`` adds or changes there,
and on each the first mutant mutmut 2.5.1 makes of it (one mutant a line; mutmut's own mutation rules, through its
``Context``, ``list_mutations`` and ``mutate``). The work is done in a throwaway copy of the package and the headless
tests (``nightly.mutation_copy``; the checkout is never touched): one pytest run maps each line to the tests that run
it (``tools/line_hits.py``, Python 3.12's ``sys.monitoring``), then each mutant is written into a copy and only the
tests that reach its line run, stopping at the first failure. A mutant no test reaches survives without a run,
unless ``--unreached-tests`` names test files for it: the mapping follows the test process alone, so a line that runs
only in a worker process the tests start (``python -m jjcad --job ...``, item E11) is reached by no test it can see,
and the named files, the tests that start that worker, judge its mutant instead (method change M24). A mutant whose
text does not compile is not run, never a survivor, and named in the output and the report (item M-R35, S342); the
summary counts it apart from the mutants a budget left, "left to run again", so the item routine's run again on the
mutants not run (decision 363) ends when that count is 0 (Mr. Hamilton's FLAG on M-R35).

Several workers run the mutants at once (item M-R12, decision 371; ``--workers``, 1 for one at a time), and a kill, a
timed-out mutant and an error are what they are one at a time:

- each worker writes its mutants into a copy of its own (``worker_copies``), so none sees another's mutant, and a file a
  mutant's run leaves there (an input a fuzz test keeps when it fails) is taken away before the next mutant;
- a test that depends on time can fail on a loaded machine with no mutant at all, so once the workers have ended, every
  verdict they gave but a survivor's is judged again with no other mutant running (``judge_alone``): a kill stands when
  the test that failed fails on the mutant by itself and passes by itself with no mutant; any other verdict, and a kill
  that did not stand, is what all of the mutant's tests give alone. A mutant judged differently alone is listed at the
  report's end. A survivor is not judged again: a test may pass only because of the load (one that expects a limit to be
  reached), which costs a reading and is never a false kill;
- the time budget holds back only mutants not yet started, never the judging alone.

Which tests judge a mutant, the time each run of it is given and the words of a verdict do not depend on the workers.
The step runs beside no gate and no real-input run.

Each survivor is a finding for the item's reviewer: a test that kills it, or one line saying why the mutant changes
nothing (an equivalent mutant). The survivors and every other mutant go to ``.gate/review/<item>-mutants.md``, the file
the reviewer's brief reads first; the summary line is printed for the report, with what the mutants' runs, those made
alone too, spent starting pytest and importing against what they spent in tests, and how many tests ran on a mutant
until one failed (decision 380), and the longest run made alone (decision 385). An item that changed no line of the scope runs nothing and says so. The step stops at its time
budget, the mutants left counted as not run. It fails (exit 1) only when it cannot judge: the tree differs from HEAD
under the scope, the tests fail before any mutation, the copy's own package was not the one the tests imported, or
a worker's copy cannot be made.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import suppress
from dataclasses import dataclass, field, replace
from pathlib import Path
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parent))

import line_hits  # noqa: E402
import nightly  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
TOOLS = Path(__file__).resolve().parent
SCOPE = ("jjcad/core", "jjcad/solver")  # decision 399: the solver as the core (E22's 132 solver lines got no mutant)
REVIEW = Path(".gate") / "review"
DEFAULT_BUDGET_S = 1200.0  # item M-R9's budget: over about 5 minutes an item is reported to the planner chat
MAP_TIMEOUT_S = 1800.0  # the mapping pass runs every reaching headless test once, under sys.monitoring
MUTANT_TIMEOUT_S = 600.0  # a mutant that loops forever is a timed-out mutant, not a hung step (decision 385: the honest runs reached 297 s)
UNBUILT = "not judged: the mutant does not compile"  # a "not run" mutant's why, never a survivor's (item M-R35, S342)
OUTPUT = ".pytest_output.txt"  # the last pytest run's output, in the copy
HITS = ".line_hits.json"  # the mapping run's result, in the copy
LISTING = ".mutant_tests.txt"  # the tests of the mutant being run, in the copy
JUNIT = ".mutant_junit.xml"  # what each test of the mutant's run took, in the copy
TREES = ("jjcad", "tests", ".gate", "test-output")  # the copy's folders a run may leave a file in, pytest's own apart
WORKERS = 8  # the workers a run starts with on the RTX PC, where they were measured (S179 of docs/status/phase-2-5-decisions.md)
_HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")

Runner = Callable[[list[str], Path, dict, float], int]  # pytest's arguments, the folder, the environment, the time limit


class MutateError(Exception):
    """The step cannot judge; the message is the sentence printed."""


@dataclass
class Mutant:
    file: str  # the repository's path, with forward slashes
    line: int  # counted from 1
    before: str
    after: str
    source: str  # the whole mutated file
    outcome: str = "not run"  # killed, survived, timed out, error, not run
    why: str = ""
    tests: int = 0
    seconds: float = 0.0
    ran: int = 0  # the tests that ran on it, up to the one that failed
    in_tests: float | None = None  # of ``seconds``, those spent in tests; None where the run ended before it could say
    runs: list[tuple[float, float | None]] = field(default_factory=list, repr=False)  # both, for every run made for it
    failed: tuple[str, ...] = field(default=(), repr=False)  # the tests the run that killed it names as failed
    alone: list[float] = field(default_factory=list, repr=False)  # what each run made with no other mutant running took
    loaded: str = ""  # the verdict it got beside other workers, when that did not stand alone


@dataclass
class Task:
    """A mutant to run and the tests that judge it; ``named``: the files named for a line the mapping saw no test run."""

    mutant: Mutant
    tests: list[str]
    named: bool = False


@dataclass
class Result:
    summary: str
    mutants: list[Mutant]
    report: Path | None
    seconds: float


def default_workers(threads: int | None = None) -> int:
    """The workers a run starts with: ``WORKERS`` or fewer, and never all of the machine's cores (``os.cpu_count`` counts
    a core's two threads, so the cores are half of it, and one of them is left free)."""
    threads = threads if threads is not None else (os.cpu_count() or 2)
    return max(1, min(WORKERS, threads // 2 - 1))


def run_pytest(args: list[str], cwd: Path, env: dict, timeout: float) -> int:
    """``python -m pytest <args>`` in the copy, its output kept in the copy's ``OUTPUT`` file (the last run's); raises
    ``subprocess.TimeoutExpired`` past ``timeout``."""
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-rfE", *args], cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout
    )
    (cwd / OUTPUT).write_text(proc.stdout + proc.stderr, encoding="utf-8")
    return proc.returncode


def scopes(scope: str | tuple[str, ...]) -> tuple[str, ...]:
    """The folders a scope names: one given alone, or each of several."""
    return (scope,) if isinstance(scope, str) else tuple(scope)


def changed_lines(repo: Path, base: str, head: str = "HEAD", scope: str | tuple[str, ...] = SCOPE) -> dict[str, list[int]]:
    """The lines ``git diff <base> <head>`` adds or changes in the ``.py`` files under ``scope`` that still exist."""
    command = ["git", "-c", "core.quotePath=false", "diff", "-U0", "--no-color", "--no-ext-diff", "--src-prefix=a/", "--dst-prefix=b/", base, head, "--", *scopes(scope)]
    proc = subprocess.run(command, cwd=repo, capture_output=True, text=True, encoding="utf-8", check=True)
    found: dict[str, set[int]] = {}
    current: str | None = None
    for row in proc.stdout.splitlines():
        if row.startswith("+++ "):
            path = row[4:].strip()
            current = path[2:] if path.startswith("b/") and path.endswith(".py") and (repo / path[2:]).is_file() else None
        elif current is not None and (m := _HUNK.match(row)):
            start, count = int(m.group(1)), int(m.group(2) if m.group(2) is not None else 1)
            found.setdefault(current, set()).update(range(start, start + count))
    return {path: sorted(lines) for path, lines in sorted(found.items()) if lines}


def one_mutant_a_line(path: Path, rel: str, lines: list[int]) -> list[Mutant]:
    """The first mutant mutmut makes on each of ``lines`` of the file (a line mutmut leaves alone gives none)."""
    from mutmut import ALL, Context, list_mutations, mutate

    source = path.read_text(encoding="utf-8")
    wanted, first = set(lines), {}
    for mid in list_mutations(Context(source=source, filename=str(path), mutation_id=ALL)):
        number = mid.line_number + 1
        if number in wanted and number not in first:
            first[number] = mid
    original = source.split("\n")
    mutants = []
    for number, mid in sorted(first.items()):
        mutated, _count = mutate(Context(source=source, filename=str(path), mutation_id=mid))
        mutants.append(Mutant(rel, number, original[number - 1].strip(), mutated_text(original, mutated.split("\n"), number), mutated))
    return mutants


def does_not_compile(mutant: Mutant) -> str:
    """Why the mutant is not one to judge, or "" when it compiles: mutmut can write text Python cannot compile (a dict's
    ``**a`` made ``*a``), which every test importing the module fails on, and which the mapping gives no test where the
    line has no bytecode (a statement's closing line), so it was scored a survivor (S342). It is scored not run."""
    try:
        compile(mutant.source, mutant.file, "exec", dont_inherit=True)
    except (SyntaxError, ValueError) as exc:  # ValueError: a null byte in the text
        where = f", line {exc.lineno}" if isinstance(exc, SyntaxError) and exc.lineno else ""
        return f"{UNBUILT} ({getattr(exc, 'msg', None) or exc}{where})"
    return ""


def mutated_text(original: list[str], mutated: list[str], number: int) -> str:
    """The mutant's line as shown: line ``number`` of the mutated file; where the mutation joined a statement's lines
    into one (a dict written over several lines, given at its last line: session PP42, M33), the mutated file is
    shorter, so the mutated line where the two files first differ."""
    if len(mutated) == len(original):
        return mutated[number - 1].strip()
    parted = next((i for i, (a, b) in enumerate(zip(original, mutated)) if a != b), min(len(original), len(mutated)) - 1)
    return mutated[parted].strip()


def map_lines(copy: Path, files: list[str], tests: list[str], runner: Runner, broken: list[str]) -> dict[tuple[str, int], list[str]]:
    """Each line of ``files`` (in the copy) mapped to the tests that run it, by one pytest run under ``line_hits``; the
    tests that fail there with no mutant go into ``broken`` and reach no line."""
    out = copy / HITS
    env = {**test_env(), line_hits.ENV_FILES: os.pathsep.join(str(copy / f) for f in files), line_hits.ENV_OUT: str(out)}
    code = runner(["-q", "-p", "no:cacheprovider", "--continue-on-collection-errors", "-p", "line_hits", *tests], copy, env, MAP_TIMEOUT_S)
    output = copy / OUTPUT
    if code not in (0, 1) or not out.is_file():
        raise MutateError(f"mutation: the mapping run in the copy ended with pytest exit {code}, so nothing can be judged (the output: {output.as_posix()})")
    # A test that fails in the copy with no mutant (it reads a file the copy does not hold, or a timing test slowed by
    # the mapping) can judge no mutant: it is left out, and named in the report.
    broken.extend(failed_tests(copy))
    if code == 1 and not broken:
        raise MutateError(f"mutation: the mapping run failed with no test named, so nothing can be judged (the output: {output.as_posix()})")
    data = json.loads(out.read_text(encoding="utf-8"))
    missing = [f for f in files if str(copy / f) not in data["imported"]]
    if missing:
        raise MutateError(
            f"mutation: the tests never ran the copy's {', '.join(missing)}: they imported another copy of the package, or none, so a mutant there could not be judged"
        )
    by_place: dict[tuple[str, int], list[str]] = {}
    left_out = set(broken)
    for test, places in data["tests"].items():
        if test in left_out or test.split("::", 1)[0] in left_out:
            continue
        for file, line in places:
            by_place.setdefault((Path(file).relative_to(copy).as_posix(), line), []).append(test)
    # A line run outside any test (a module's import, a constant, a catalogue's key, a set-up shared by a module's or a
    # session's tests) may be leaned on by any test: its mutant runs against the whole mapped set, never counted as
    # unreached. The tests that fail in the copy are left out of it: a file that cannot be collected is not named at
    # all (pytest collects a file named on its command line whatever --ignore says), a failing test is deselected.
    whole = [*(t for t in tests if t not in left_out), *(f"--deselect={b}" for b in broken if "::" in b)]
    for file, line in data.get("outside", []):
        by_place[(Path(file).relative_to(copy).as_posix(), line)] = whole
    return by_place


def test_env() -> dict[str, str]:
    """The mapping run's and every mutant run's environment, alike: ``tools/`` on the path (the plugin's folder, and
    what a test that imports a tool by name finds), no ``.pyc`` written (a mutant's could outlive it within a second)."""
    path = [str(TOOLS), *[p for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if p]]
    return {**os.environ, "PYTHONPATH": os.pathsep.join(path), "PYTHONDONTWRITEBYTECODE": "1"}


def failed_tests(copy: Path) -> tuple[str, ...]:
    """What the copy's last run names as failed or as an error (``-rfE``'s rows): a test, or a file not collected. A row
    that names no file of the copy is a line of a failed test's log (``ERROR    jjcad.core.plugins:plugins.py:274 ...``)."""
    output = copy / OUTPUT
    rows = output.read_text(encoding="utf-8").splitlines() if output.is_file() else []
    names = {row.split(" ", 1)[1].split(" - ", 1)[0] for row in rows if row.startswith(("FAILED ", "ERROR "))}
    return tuple(sorted(name for name in names if (copy / name.split("::", 1)[0]).is_file()))


def files_of(copy: Path) -> set[Path]:
    return {path for tree in TREES for path in (copy / tree).rglob("*") if path.is_file()}


def put_back(copy: Path, files: set[Path]) -> None:
    """What a run left in the copy's folders beside ``files`` taken away (a file still held by a process that has not
    ended yet is taken away after the next run)."""
    for left in files_of(copy) - files:
        with suppress(OSError):
            left.unlink()


def worker_copies(copy: Path, workers: int) -> list[Path]:
    """A copy of the tree for each worker: the mapping's, and copies of that one (never of the checkout, which may have
    been edited since)."""
    copies = [copy]
    for number in range(1, workers):
        copies.append(copy.with_name(f"{copy.name}-w{number}"))
        shutil.rmtree(copies[-1], ignore_errors=True)
        if copies[-1].exists():
            raise MutateError(f"mutation: an earlier run's copy {copies[-1].as_posix()} could not be cleared (a process still holds a file there), so nothing can be judged")
        shutil.copytree(copy, copies[-1], ignore=shutil.ignore_patterns(".pytest_tmp", "test-output", OUTPUT, HITS, LISTING))
    return copies


def run_mutant(copy: Path, mutant: Mutant, tests: list[str], runner: Runner, timeout: float) -> None:
    """The mutant written into the copy, the tests that reach its line run (``-x``), the file put back."""
    target = copy / mutant.file
    original = target.read_bytes()
    listing = copy / LISTING
    listing.write_text("\n".join(tests) + "\n", encoding="utf-8")
    for earlier in (OUTPUT, JUNIT):  # what this run says is never an earlier run's
        (copy / earlier).unlink(missing_ok=True)
    start = time.perf_counter()
    named = len([t for t in tests if not t.startswith("--")])
    try:
        target.write_text(mutant.source, encoding="utf-8", newline="")
        code = runner(["-x", "-q", "-p", "no:cacheprovider", f"--junitxml={copy / JUNIT}", f"@{listing}"], copy, test_env(), timeout)
        mutant.outcome, mutant.why = {
            0: ("survived", f"{named} test(s) or file(s) reach the line and pass"),
            1: ("killed", ""),
            2: ("killed", "the tests could not be collected"),
        }.get(code, ("error", f"pytest exit {code}"))
        mutant.failed = failed_tests(copy) if mutant.outcome == "killed" else ()
    except subprocess.TimeoutExpired:
        mutant.outcome, mutant.why = "timed out", f"past {timeout:g} s"
    finally:
        target.write_bytes(original)
        mutant.seconds = round(time.perf_counter() - start, 1)
        mutant.tests = named
    mutant.ran, mutant.in_tests = time_in_tests(copy)
    mutant.runs.append((mutant.seconds, mutant.in_tests))


def time_in_tests(copy: Path) -> tuple[int, float | None]:
    """How many tests the copy's last run ran and the seconds they took (their set-up and tear-down with them); None for
    the seconds where the run ended before pytest wrote them (it passed its time, or could not start)."""
    path = copy / JUNIT
    if not path.is_file():
        return 0, None
    try:
        cases = [case for case in ElementTree.parse(path).iter("testcase") if case.get("classname")]  # a file not collected has no class
    except ElementTree.ParseError:  # cut short as it was written
        return 0, None
    return len(cases), round(sum(float(case.get("time", "0")) for case in cases), 1)


def spent(mutants: list[Mutant]) -> str:
    """Decision 380's figure: what the mutants' runs, those made alone too, spent starting pytest and importing against
    what they spent in tests, and the tests that ran on a mutant until one failed."""
    runs = [run for mutant in mutants for run in mutant.runs]
    told = [(whole, in_tests) for whole, in_tests in runs if in_tests is not None]
    ran = [mutant.ran for mutant in mutants if mutant.runs and mutant.in_tests is not None]
    if not ran:
        return ""
    again = len(runs) - sum(1 for mutant in mutants if mutant.runs)
    in_tests = sum(seconds for _whole, seconds in told)
    starting = max(0.0, sum(whole for whole, _seconds in told) - in_tests)
    return (
        f"the mutants' {len(runs)} run(s), {again} of them judging again alone, spent {starting:.0f} s starting pytest and importing and "
        f"{in_tests:.0f} s in tests ({len(runs) - len(told)} not told apart); tests that ran on a mutant until one failed: "
        f"{min(ran)} the least, {statistics.median_low(ran)} the middle, {max(ran)} the most; "
    )


def longest_alone(mutants: list[Mutant]) -> str:
    """Decision 385's figure: the longest run made with no other mutant running, against the limit of one run; over 450 s
    it goes to the planner chat before the limit moves again."""
    alone = [seconds for mutant in mutants for seconds in mutant.alone]
    return f"the longest run alone {max(alone):g} s of its {MUTANT_TIMEOUT_S:g} s; " if alone else ""


def judge(tasks: list[Task], copies: list[Path], runner: Runner, timeout: float, not_run: Callable[[], str]) -> None:
    """Each task's mutant judged: a worker for each copy, taking the tasks in order; ``not_run`` is asked before each, and
    its answer, when it has one, is why that mutant is not run. Then, with more than one worker, what they judged is
    judged again alone (``judge_alone``)."""
    waiting, lock, stop = iter(tasks), threading.Lock(), threading.Event()
    files = {copy: files_of(copy) for copy in copies}

    def run_one(copy: Path, mutant: Mutant, tests: list[str], alone: bool) -> None:
        run_mutant(copy, mutant, tests, runner, timeout)
        if alone:
            mutant.alone.append(mutant.seconds)
        put_back(copy, files[copy])

    def settle(task: Task) -> None:
        if task.named and task.mutant.outcome == "survived":
            task.mutant.why = f"no test reaches the line in the test process, and the {len(task.tests)} file(s) named for such lines pass"

    def work(copy: Path) -> None:
        while not stop.is_set():
            with lock:
                task = next(waiting, None)
            if task is None:
                return
            if why := not_run():
                task.mutant.why = why
            else:
                run_one(copy, task.mutant, task.tests, len(copies) == 1)
                settle(task)

    with ThreadPoolExecutor(len(copies), thread_name_prefix="mutants") as pool:
        workers = [pool.submit(work, copy) for copy in copies]
        try:
            for worker in as_completed(workers):
                worker.result()  # a worker's own failure ends the step: it is never lost with its thread
        finally:
            stop.set()
    if len(copies) == 1:
        return
    clean: dict[tuple[str, ...], bool] = {}

    def passes_clean(mutant: Mutant) -> bool:
        if mutant.failed not in clean:
            unchanged = replace(mutant, source=(copies[0] / mutant.file).read_bytes().decode("utf-8"))
            run_one(copies[0], unchanged, list(mutant.failed), True)
            clean[mutant.failed] = unchanged.outcome == "survived"
        return clean[mutant.failed]

    for task in tasks:
        judge_alone(task, lambda mutant, tests: run_one(copies[0], mutant, tests, True), passes_clean)
        settle(task)


def judge_alone(task: Task, run_alone: Callable[[Mutant, list[str]], None], passes_clean: Callable[[Mutant], bool]) -> None:
    """A verdict given while other workers ran, judged again with no other mutant running: a kill stands when the test
    that failed fails on the mutant by itself and passes by itself on the copy with no mutant (``passes_clean``, asked
    once of each test); any other verdict but a survivor's, a file that could not be collected among them (it may hold a
    test left out as failing with no mutant), is what all the mutant's tests give alone."""
    mutant = task.mutant
    if mutant.outcome in ("survived", "not run"):
        return
    outcome, why, failed = mutant.outcome, mutant.why, mutant.failed
    if outcome == "killed" and failed and all("::" in name for name in failed):
        alone = replace(mutant)
        run_alone(alone, list(failed))
        if alone.outcome == "killed" and passes_clean(mutant):
            return
    run_alone(mutant, task.tests)
    if mutant.outcome != outcome:
        mutant.loaded = ", ".join(part for part in (outcome, why, *failed) if part)


def run(
    repo: Path,
    base: str,
    item: str = "item",
    tests: list[str] | None = None,
    budget: float = DEFAULT_BUDGET_S,
    runner: Runner = run_pytest,
    scope: str | tuple[str, ...] = SCOPE,
    unreached_tests: list[str] | None = None,
    workers: int | None = None,
    only: list[str] | None = None,
) -> Result:
    start = time.perf_counter()
    under = " and ".join(scopes(scope))
    try:
        lines = changed_lines(repo, base, scope=scope)
    except subprocess.CalledProcessError as exc:
        raise MutateError(f"mutation: git could not read the changes since {base} ({(exc.stderr or '').strip() or exc})") from exc
    if not lines:
        return Result(f"mutation: no line under {under} added or changed since {base}, so nothing ran", [], None, 0.0)
    dirty = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", *scopes(scope)], cwd=repo).returncode
    if dirty:
        raise MutateError(f"mutation: the tree differs from HEAD under {under}; commit the item first")
    if only:  # the step in parts (decision 363: every mutant is run; a run starts at the first file each time, M39)
        named = [Path(name).as_posix() for name in only]
        unknown = [name for name in named if name not in lines]
        if unknown:
            raise MutateError(f"mutation: {', '.join(unknown)} changed no line under {under} since {base}, so there is nothing to run for it; the changed files are {', '.join(lines)}")
        lines = {name: lines[name] for name in lines if name in named}
        under = f"{under} (only {', '.join(lines)} as asked)"
    files = list(lines)
    tests = nightly.mutation_tests(repo, files) if tests is None else tests
    copy = nightly.mutation_copy(repo, f"item-{item}")
    copied = files_of(copy)
    mutants = [m for f in files for m in one_mutant_a_line(copy / f, f, lines[f])]
    counted = sum(len(v) for v in lines.values())
    broken: list[str] = []
    try:
        reach = map_lines(copy, files, tests, runner, broken) if mutants and tests else {}
    except subprocess.TimeoutExpired as exc:
        raise MutateError(f"mutation: the mapping run passed its {MAP_TIMEOUT_S:g} s, so nothing can be judged") from exc
    put_back(copy, copied)
    tasks: list[Task] = []
    for mutant in mutants:
        unbuilt = does_not_compile(mutant)
        if unbuilt:  # never a survivor, never a kill: not run, and named (item M-R35, S342)
            mutant.outcome, mutant.why = "not run", unbuilt
            continue
        hitting = reach.get((mutant.file, mutant.line), [])
        named = not hitting and bool(unreached_tests)  # a line the mapping saw no test run: the files named for such lines
        if named:
            hitting = list(unreached_tests or [])
        if hitting:
            tasks.append(Task(mutant, hitting, named))
        else:
            mutant.outcome, mutant.why = "survived", "no test reaches the line"
    copies = worker_copies(copy, max(1, min(workers if workers is not None else default_workers(), len(tasks))))
    try:
        judge(tasks, copies, runner, MUTANT_TIMEOUT_S, lambda: f"the {budget:g} s budget was spent" if time.perf_counter() - start > budget else "")
    finally:
        for other in copies[1:]:
            shutil.rmtree(other, ignore_errors=True)
    seconds = round(time.perf_counter() - start, 1)
    tally = {k: sum(1 for m in mutants if m.outcome == k) for k in ("killed", "survived", "timed out", "error", "not run")}
    unbuilt = sum(1 for m in mutants if m.why.startswith(UNBUILT))
    report = repo / REVIEW / f"{item}-mutants.md"
    summary = (
        f"mutation on {counted} changed line(s) of {len(files)} file(s) under {under} since {base}: {len(mutants)} mutant(s), one a line "
        f"({counted - len(mutants)} line(s) give none): {tally['killed']} killed, {tally['survived']} survived, {tally['timed out']} timed out, "
        f"{tally['error']} error(s), {tally['not run']} not run ({tally['not run'] - unbuilt} left to run again, {unbuilt} that do not compile, "
        f"never run); {len(tests)} headless test file(s), {len(broken)} test(s) left out as failing "
        f"in the copy with no mutant; {len(copies)} worker(s), {sum(1 for m in mutants if m.loaded)} verdict(s) changed when judged again alone; {spent(mutants)}{longest_alone(mutants)}"
        f"{seconds} s ({seconds / 60:.1f} min); survivors: {(REVIEW / report.name).as_posix()}"
    )
    write_report(report, item, base, summary, mutants, broken)
    return Result(summary, mutants, report, seconds)


def cell(text: str) -> str:
    """A line of code for a table cell: a ``|`` would end the cell even inside a code span."""
    return text.replace("|", "\\|")


def write_report(path: Path, item: str, base: str, summary: str, mutants: list[Mutant], broken: list[str] = ()) -> None:
    order = {"survived": 0, "error": 1, "not run": 2, "timed out": 3, "killed": 4}
    rows = [
        f"| {m.outcome} | `{m.file}:{m.line}` | `{cell(m.before)}` | `{cell(m.after)}` | {m.tests} | {m.seconds} | {'-' if m.in_tests is None else m.in_tests} | {m.ran} | {m.why} |"
        for m in sorted(mutants, key=lambda m: (order[m.outcome], m.file, m.line))
    ]
    changed = [f"- `{m.file}:{m.line}`: {m.outcome} alone; beside other workers: {m.loaded}" for m in mutants if m.loaded]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"# Mutants of {item}'s changed lines (since {base})\n\n{summary}\n\n"
        "Each survivor is a finding (item M-R9, decision 330): a test that kills it, or one line saying why the mutant "
        "changes nothing (an equivalent mutant).\n\n"
        "| Outcome | Place | The line | The mutant | Tests chosen | Seconds | Of them in tests | Tests that ran | Why |\n|---|---|---|---|---|---|---|---|---|\n"
        + "\n".join(rows)
        + "\n"
        + (
            "\nLeft out, failing in the copy with no mutant (a file the copy does not hold, a timing test under the mapping):\n\n"
            + "\n".join(f"- `{t}`" for t in broken)
            + "\n"
            if broken
            else ""
        )
        + ("\nJudged differently with nothing else running (the load's doing, not the mutant's):\n\n" + "\n".join(changed) + "\n" if changed else ""),
        encoding="utf-8",
    )


def main(argv: list[str] | None = None, repo: Path = REPO) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--base", required=True, help="the commit before the item's first")
    parser.add_argument("--item", default="item", help="the item id; the survivors go to .gate/review/<item>-mutants.md")
    parser.add_argument("--budget", type=float, default=DEFAULT_BUDGET_S)
    parser.add_argument(
        "--unreached-tests", nargs="*", default=None, metavar="FILE",
        help="test files run against a mutant whose line the mapping saw no test reach (a line run only in a worker process the tests start)",
    )
    parser.add_argument(
        "--files", nargs="+", default=None, metavar="FILE",
        help="run the mutants of these changed files alone (a long item in parts, each under its own bound; every part named in the report)",
    )
    parser.add_argument(
        "--workers", type=int, default=default_workers(), metavar="N",
        help="how many mutants run at once, each worker in a copy of its own (default here: %(default)s; 1: one at a time)",
    )
    args = parser.parse_args(argv)
    if args.workers < 1:
        parser.error("--workers is 1 or more")
    try:
        result = run(repo, args.base, args.item, budget=args.budget, unreached_tests=args.unreached_tests, workers=args.workers, only=args.files)
    except MutateError as exc:
        print(exc)
        return 1
    print(result.summary)
    for m in result.mutants:
        if m.outcome == "survived":
            print(f"  survived: {m.file}:{m.line}: {m.before}  ->  {m.after} ({m.why})")
        elif m.why.startswith(UNBUILT):
            print(f"  not run: {m.file}:{m.line}: {m.before}  ->  {m.after} ({m.why})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
