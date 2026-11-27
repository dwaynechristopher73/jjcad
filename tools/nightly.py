"""The nightly runs (chunk 6 item B10, ``docs/specs/phase-2-chunk-6.md``): what is too slow for the suite, once a night.

    python tools/nightly.py [--seeds N] [--only STEP[,STEP...]] [--dry-run]
    python tools/nightly.py --only STEP[,STEP...] --since <commit>     (by event: a close-out, decision 333)
    python tools/nightly.py --only mutation --lines-since <commit> [--item <id>]     (by event: an item, item M-R9)

Since decision 333 the steps run by event, not by the clock: each when what it covers has changed or at a close-out,
by the build session (the item routine's step 2a, the close-out's MERGE block). ``--since`` makes the mutation step
take every ``jjcad/core`` module changed since that commit (the close-out's wider net) in place of the last 24 hours;
``--lines-since`` runs only the item's step, ``tools/mutate_lines.py`` (the changed lines, one mutant a line). A run
that names its steps (``--only``, ``--since``) is an event run, the build session's own, and keeps its mark (item M-L);
only the whole night, every step with no ``--only``, releases its mark at its end: the form of the scheduled task
decision 333 retired, still on this PC (S79), whose session is its own. CLAUDE.md's row names only the event forms.

Run by a Claude Desktop scheduled task on this PC (local, while the PC is awake and the app is open; its prompt is in
``docs/testing/nightly-task.md``), from the repo root inside ``.venv``. The steps, in order:

- ``property``: the sketch editor's Hypothesis state machine (``tests/unit/sketch/test_sketch_properties.py``) at its
  deep profile (``JJCAD_PROPERTY_PROFILE=deep``: random, many more and longer sequences; failing examples kept in the
  git-ignored ``.hypothesis/`` so the next night tries them first);
- ``random``: the modify tools' random-order test (``test_modify_random_order.py``) over ``--seeds`` seeds (200), a
  new block of seeds each night (the block follows the date), its time limit scaled with the seeds;
- ``mutation``: mutmut 2.5.1 (decision 154) on the ``jjcad/core`` modules changed in the 24 hours before the run, in
  a throwaway copy of the package, the headless tests and ``pyproject.toml`` under ``.gate/nightly/mutation/<night>``
  (mutmut mutates files in place, so the checkout is never touched; the copy's ``jjcad`` is the one imported, since
  the current folder comes before the editable install's finder), its test command the headless tests
  ``tools/gate_map.py`` finds reaching those modules; ``mutmut run`` gets the step's time budget, then
  ``mutmut results`` and ``mutmut junitxml`` are read whatever finished. A surviving mutant is a weak test, not a
  product defect: the step passes with its counts in the summary and the survivors listed in its output file, for the
  next build session to read in the progress log (S96); the step fails only when mutmut itself could not run (the
  tests failing before any mutation, an error);
- ``fuzz``: every importer fuzz test (``tests/**/test_*_fuzz.py``), which the DXF and SVG importers bring with them;
  until one exists the step says so.

The night waits up to two hours for a gate run that holds ``.gate/run.lock`` (the two would share the CPU and the
tree). A step whose tests are under ``tests/ui`` runs inside the desktop lock (``tools/desktop_lock.py``); every
step's pytest uses its own ``--basetemp`` (``.gate/nightly/tmp``) so a gate run's ``.pytest_tmp`` is never touched,
and has a time limit. A step that cannot run (the desktop held past the lock's timeout) is "not run", one that raises
or overruns is "failed"; the night is recorded whatever its steps did. Each step's output is kept in
``.gate/nightly/<night>-<step>.txt`` (git-ignored). The night ends as one entry of the git-ignored
``.gate/nightly/nights.jsonl``; ``tools/items.py`` folds it at its next event, as it does the gate runs: the summary
becomes one line of ``docs/progress/log.md`` and each failed step a row of ``docs/decisions/queue.md`` (a failure
already open in the queue is named again, not queued twice), so the night itself never leaves a tracked file changed
for the next session's setup to find.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from importlib import metadata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import items  # noqa: E402
import session_mark  # noqa: E402
from desktop_lock import DesktopLock, DesktopLockTimeout  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
OUT = Path(".gate") / "nightly"
PROPERTY_TEST = "tests/unit/sketch/test_sketch_properties.py"
PROPERTY_TESTS = (PROPERTY_TEST, "tests/unit/sketch/test_create_properties.py")  # the editor's machine, then the create operations' property (item E20)
RANDOM_TEST = "tests/unit/sketch/test_modify_random_order.py"
DEFAULT_SEEDS = 200
STEPS = ("property", "random", "mutation", "fuzz")
STEP_TIMEOUT_S = 2 * 3600  # a step's pytest, about ten times its usual length (the deep profile took 581 s)
LOCK_WAIT_S = 2 * 3600  # how long the night waits for a gate run's .gate/run.lock
MUTATION_OUT = OUT / "mutation"  # the throwaway copies mutmut mutates, one folder per night
MUTATION_RESULTS_S = 600  # mutmut results and junitxml read the cache, no tests
_RESULT_COUNT = re.compile(r"^(Survived|Timeout|Suspicious|Skipped|Untested)\b.*\((\d+)\)", re.MULTILINE)
_JUNIT_TESTS = re.compile(r'<testsuites\b[^>]*\btests="(\d+)"')
_MUTANT_IDS = re.compile(r"^[\d, -]+$", re.MULTILINE)

Runner = Callable[[list[str], dict, Path], tuple[int, str]]
Mutmut = Callable[[list[str], Path, float], tuple[int, str]]  # mutmut's arguments, the folder it runs in, its time limit


@dataclass
class Step:
    name: str
    status: str  # "passed", "failed", "not run"
    summary: str
    seconds: float = 0.0
    detail: list[str] = field(default_factory=list)  # the failure's lines, for the queue


def run_pytest(args: list[str], env: dict, repo: Path) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", *args],
        cwd=repo,
        env={**os.environ, **env},
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=STEP_TIMEOUT_S,
    )
    return proc.returncode, proc.stdout + proc.stderr


def needs_window(paths: list[str]) -> bool:
    """A test under tests/ui shows windows: its step takes the desktop lock."""
    return any(Path(p).as_posix().startswith("tests/ui") for p in paths)


def night_seeds(day: date, count: int) -> range:
    """A new block of ``count`` seeds each night, following the date, past the suite's seeds 1 to 12."""
    first = 13 + (day.toordinal() % 1000) * count
    return range(first, first + count)


def failure_lines(output: str, most: int = 12) -> list[str]:
    """The lines a reader needs: pytest's error lines and Hypothesis's falsifying example, at most ``most``."""
    keep = [line.strip() for line in output.splitlines() if line.lstrip().startswith(("E ", "FAILED", "Falsifying", "state"))]
    return keep[:most] or [line.rstrip() for line in output.splitlines()[-most:]]


def pytest_step(name: str, paths: list[str], env: dict, repo: Path, night: str, runner: Runner, lock: Callable[[str], object], summary: str) -> Step:
    """One pytest call; whatever it raises becomes the step's result, so the night is recorded anyway."""
    out = repo / OUT
    out.mkdir(parents=True, exist_ok=True)
    args = [*paths, "-q", "-p", "no:cacheprovider", f"--basetemp={(out / 'tmp').as_posix()}"]
    start = time.perf_counter()
    try:
        if needs_window(paths):
            with lock(f"the nightly {name} step"):
                code, text = runner(args, env, repo)
        else:
            code, text = runner(args, env, repo)
    except DesktopLockTimeout as exc:
        return Step(name, "not run", f"{summary}: not run, {exc}")
    except subprocess.TimeoutExpired:
        seconds = round(time.perf_counter() - start, 1)
        return Step(
            name, "failed", f"{summary}: stopped after {seconds} s, past its {STEP_TIMEOUT_S} s limit", seconds, [f"the step ran past {STEP_TIMEOUT_S} s"]
        )
    except Exception as exc:  # noqa: BLE001 - a step's fault is the night's finding, not its end
        return Step(name, "failed", f"{summary}: {type(exc).__name__}: {exc}", round(time.perf_counter() - start, 1), [f"{type(exc).__name__}: {exc}"])
    seconds = round(time.perf_counter() - start, 1)
    (out / f"{night}-{name}.txt").write_text(text, encoding="utf-8")
    last = next(
        (line.strip("= ") for line in reversed(text.splitlines()) if " in " in line and ("passed" in line or "failed" in line)), "no pytest summary line"
    )
    if code == 0:
        return Step(name, "passed", f"{summary}: {last}", seconds)
    return Step(name, "failed", f"{summary}: {last}", seconds, failure_lines(text))


def changed_core_modules(repo: Path, until: datetime) -> list[str]:
    """The ``jjcad/core`` modules committed in the 24 hours before ``until`` that still exist."""
    since = until - timedelta(hours=24)
    proc = subprocess.run(
        [
            "git",
            "log",
            f"--since={since.isoformat(timespec='seconds')}",
            f"--until={until.isoformat(timespec='seconds')}",
            "--name-only",
            "--format=",
            "--",
            "jjcad/core",
        ],
        cwd=repo,
        capture_output=True,
        text=True,
    )
    return sorted({line.strip() for line in proc.stdout.splitlines() if line.strip().endswith(".py") and (repo / line.strip()).is_file()})


def core_modules_since(repo: Path, ref: str) -> list[str]:
    """The ``jjcad/core`` modules changed between ``ref`` and HEAD that still exist (a close-out's wider net)."""
    proc = subprocess.run(["git", "diff", "--name-only", ref, "HEAD", "--", "jjcad/core"], cwd=repo, capture_output=True, text=True, check=True)
    return sorted({line.strip() for line in proc.stdout.splitlines() if line.strip().endswith(".py") and (repo / line.strip()).is_file()})


def run_mutmut(args: list[str], cwd: Path, timeout: float) -> tuple[int, str]:
    """``python -m mutmut <args>`` in the throwaway copy; UTF-8 so its legend's symbols print on Windows."""
    proc = subprocess.run(
        [sys.executable, "-m", "mutmut", *args],
        cwd=cwd,
        env={**os.environ, "PYTHONUTF8": "1"},
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    return proc.returncode, proc.stdout + proc.stderr


def mutation_tests(repo: Path, modules: list[str]) -> list[str]:
    """The headless test files the changed modules reach (``tools/gate_map.py``, the quick gate's map); a window test
    cannot run hundreds of times a night."""
    from gate_map import reachable

    return [t for t in reachable(repo, modules) or [] if not t.startswith("tests/ui/")]


def mutation_copy(repo: Path, night: str) -> Path:
    """A throwaway copy of the package, the tests (the headless tiers), ``pyproject.toml`` and the memory ceiling's
    module under ``.gate/nightly/mutation/<night>``: mutmut mutates files in place, so it never runs in the checkout.
    ``tests/conftest.py`` registers ``tools.memory_ceiling`` for every pytest run (decision 442), so the copy carries it
    from this tool's own folder: without it the copy's runs stopped at their configure."""
    copy = repo / MUTATION_OUT / night
    shutil.rmtree(copy, ignore_errors=True)
    skip = shutil.ignore_patterns("__pycache__", "*.pyc")
    shutil.copytree(repo / "jjcad", copy / "jjcad", ignore=skip)
    shutil.copytree(repo / "tests", copy / "tests", ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "ui"))
    shutil.copy2(repo / "pyproject.toml", copy / "pyproject.toml")
    (copy / "tools").mkdir(parents=True, exist_ok=True)
    shutil.copy2(Path(__file__).resolve().with_name("memory_ceiling.py"), copy / "tools" / "memory_ceiling.py")
    return copy


def mutation_counts(results: str, junit: str) -> dict:
    """The mutants by outcome from ``mutmut results`` (which lists every outcome but the killed) and the total from
    ``mutmut junitxml``; ``ids`` are the surviving mutants' id lines (``mutmut show <id>`` prints each diff)."""
    counts = {kind.lower(): int(n) for kind, n in _RESULT_COUNT.findall(results)}
    total = int(m.group(1)) if (m := _JUNIT_TESTS.search(junit)) else 0
    survived = results.split("Survived", 1)[1].split("\n\n\n", 1)[0] if "Survived" in results else ""
    ids = [line.strip() for line in _MUTANT_IDS.findall(survived) if line.strip()]
    others = sum(counts.get(k, 0) for k in ("survived", "timeout", "suspicious", "skipped", "untested"))
    return {
        "total": total,
        "killed": max(total - others, 0),
        **{k: counts.get(k, 0) for k in ("survived", "timeout", "suspicious", "skipped", "untested")},
        "ids": ids,
    }


def mutation_step(
    modules: list[str],
    system: str,
    mutmut_version: str | None,
    repo: Path | None = None,
    night: str = "",
    mutmut: Mutmut = run_mutmut,
    tests: list[str] | None = None,
    budget: float = STEP_TIMEOUT_S,
    since: str | None = None,
) -> Step:
    if not modules:
        when = f"since {since}" if since else "in the 24 hours before the run"
        return Step("mutation", "not run", f"mutation: no jjcad/core module changed {when}")
    listed = ", ".join(modules)
    if mutmut_version is None:
        return Step("mutation", "not run", f"mutation: mutmut is not installed; waiting: {listed}")
    if system == "Windows" and int(mutmut_version.split(".")[0]) >= 3:
        return Step("mutation", "not run", f"mutation: mutmut {mutmut_version} asks for WSL on Windows (upstream issue 397), so nothing ran; waiting: {listed}")
    if repo is None:
        return Step("mutation", "not run", f"mutation: no repository to copy; waiting: {listed}")
    tests = mutation_tests(repo, modules) if tests is None else tests
    if not tests:
        return Step("mutation", "not run", f"mutation: no headless test reaches {listed}, so there is nothing to kill a mutant with")
    start = time.perf_counter()
    try:
        copy = mutation_copy(repo, night)
        runner = " ".join([f'"{sys.executable}"', "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", *tests])
        args = ["run", "--paths-to-mutate", ",".join(modules), "--tests-dir", "tests", "--runner", runner, "--simple-output", "--no-progress"]
        stopped = ""
        try:
            code, text = mutmut(args, copy, budget)
        except subprocess.TimeoutExpired as exc:
            code, text = -1, (exc.stdout.decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else exc.stdout) or ""
            stopped = f"stopped at the {budget:g} s budget, the mutants tried so far counted; "
        _code, results = mutmut(["results"], copy, MUTATION_RESULTS_S)
        _code, junit = mutmut(["junitxml"], copy, MUTATION_RESULTS_S)
    except Exception as exc:  # noqa: BLE001 - the step's fault is the night's finding, not its end
        return Step("mutation", "failed", f"mutation: {type(exc).__name__}: {exc}", round(time.perf_counter() - start, 1), [f"{type(exc).__name__}: {exc}"])
    seconds = round(time.perf_counter() - start, 1)
    out = repo / OUT
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{night}-mutation.txt").write_text(f"$ mutmut {' '.join(args)}\n{text}\n$ mutmut results\n{results}\n$ mutmut junitxml\n{junit}", encoding="utf-8")
    counts = mutation_counts(results, junit)
    if counts["total"] == 0 and not stopped:
        detail = failure_lines(text)
        return Step("mutation", "failed", f"mutation: mutmut ran no mutant on {listed} (exit {code}): {detail[-1] if detail else 'no output'}", seconds, detail)
    survivors = f" (ids {', '.join(counts['ids'])})" if counts["ids"] else ""
    summary = (
        f"mutation: {counts['total']} mutant(s) of {listed} against {len(tests)} headless test file(s): {counts['killed']} killed, "
        f"{counts['survived']} survived{survivors}, {counts['timeout']} timed out, {counts['suspicious']} suspicious, {counts['skipped']} skipped; "
        f"{stopped}mutmut's output: {(OUT / f'{night}-mutation.txt').as_posix()}"
    )
    return Step("mutation", "passed", summary, seconds)


def fuzz_tests(repo: Path) -> list[str]:
    return sorted(p.relative_to(repo).as_posix() for p in (repo / "tests").rglob("test_*_fuzz.py"))


def installed(package: str) -> str | None:
    try:
        return metadata.version(package)
    except metadata.PackageNotFoundError:
        return None


def run_night(
    repo: Path,
    night: str,
    day: date,
    seeds: int,
    only: tuple[str, ...] = STEPS,
    runner: Runner = run_pytest,
    lock: Callable[[str], object] = DesktopLock,
    modules: list[str] | None = None,
    system: str | None = None,
    mutmut_version: str | None = "?",
    until: datetime | None = None,
    mutmut: Mutmut = run_mutmut,
    mutation_tests: list[str] | None = None,
    since: str | None = None,
) -> list[Step]:
    steps = []
    if "property" in only:
        steps.append(pytest_step("property", list(PROPERTY_TESTS), {"JJCAD_PROPERTY_PROFILE": "deep"}, repo, night, runner, lock, "property, the deep profile"))
    if "random" in only:
        block = night_seeds(day, seeds)
        env = {"JJCAD_RANDOM_ORDER_SEEDS": str(seeds), "JJCAD_RANDOM_ORDER_FIRST": str(block.start)}
        steps.append(pytest_step("random", [RANDOM_TEST], env, repo, night, runner, lock, f"random order, seeds {block.start} to {block.stop - 1}"))
    if "mutation" in only:
        if modules is not None:
            found = modules
        elif since:
            found = core_modules_since(repo, since)
        else:
            found = changed_core_modules(repo, until or datetime.now())
        version = installed("mutmut") if mutmut_version == "?" else mutmut_version
        steps.append(mutation_step(found, system or platform.system(), version, repo, night, mutmut, mutation_tests, since=since))
    if "fuzz" in only:
        tests = fuzz_tests(repo)
        if tests:
            steps.append(pytest_step("fuzz", tests, {"JJCAD_FUZZ_PROFILE": "deep"}, repo, night, runner, lock, f"importer fuzz, {len(tests)} test file(s)"))
        else:
            steps.append(Step("fuzz", "not run", "importer fuzz: no tests/**/test_*_fuzz.py yet (the DXF and SVG importers bring them)"))
    return steps


def summary_line(day: date, steps: list[Step], night: str) -> str:
    """The progress log's line for the night; ``tools/items.py`` adds the queue ids of its defects when it folds it."""
    failed = [s for s in steps if s.status == "failed"]
    parts = "; ".join(f"{items.cell(s.summary)} ({s.status}{f', {s.seconds} s' if s.seconds else ''})" for s in steps)
    return f"- {items.now()} nightly {day.isoformat()} (night {night}): {parts}; {len(failed)} defect(s)"


def record_night(repo: Path, day: date, steps: list[Step], night: str) -> dict:
    """The night as one entry of the git-ignored ``.gate/nightly/nights.jsonl``: its summary line and a question per
    failed step, with the key ``tools/items.py`` matches against the open queue rows. ``tools/items.py`` folds it into
    the progress log and the queue at its next event, as it does the gate runs, so a night never leaves a tracked file
    changed for the next session's setup to find."""
    defects = [
        {
            "step": s.name,
            "key": f"nightly {s.name}: {' / '.join(s.detail)}",
            "question": f"The nightly {s.name} step of {day.isoformat()} found a defect. nightly {s.name}: {' / '.join(s.detail)} (its output: .gate/nightly/{night}-{s.name}.txt). What now?",
            "options": [
                "The next build session reproduces it from the failing example and fixes it, a failing test first",
                "Log it as an open known issue for chunk 6b",
            ],
        }
        for s in steps
        if s.status == "failed"
    ]
    entry = {"night": night, "day": day.isoformat(), "line": summary_line(day, steps, night), "defects": defects}
    path = repo / items.NIGHTS
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry) + "\n")
    return entry


def wait_unlocked(repo: Path, wait_s: float, poll: float = 60.0) -> bool:
    """True once no live gate run holds ``.gate/run.lock``; False after ``wait_s``."""
    deadline = time.monotonic() + wait_s
    while True:
        try:
            items.check_unlocked(repo)
            return True
        except items.ItemsError:
            if time.monotonic() >= deadline:
                return False
            time.sleep(poll)


def main(argv: list[str] | None = None, repo: Path = REPO) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--seeds", type=int, default=DEFAULT_SEEDS)
    parser.add_argument("--only", default=None, help="the steps to run, comma-separated (every step when left out): " + ", ".join(STEPS))
    parser.add_argument("--dry-run", action="store_true", help="print the steps and their inputs, run nothing")
    parser.add_argument("--since", help="by event (decision 333): mutation takes the jjcad/core modules changed since this commit; the session's mark is kept")
    parser.add_argument("--lines-since", help="by event (item M-R9, decision 399): mutation on the jjcad/core and jjcad/solver lines changed since this commit, one mutant a line, and nothing else")
    parser.add_argument("--item", default="item", help="with --lines-since: the item whose survivors' file (.gate/review/<item>-mutants.md) this writes")
    args = parser.parse_args(argv)
    only = STEPS if args.only is None else tuple(s for s in args.only.split(",") if s)
    # An event run (decision 333) names its steps: the item routine's step 2a, a close-out. It is the build session's
    # own, so its mark stays (item M-L); only the whole night, a scheduled task's own session, releases its mark.
    event = args.only is not None or bool(args.since)
    unknown = [s for s in only if s not in STEPS]
    if unknown:
        print(f"nightly: no step named {', '.join(unknown)}; the steps are {', '.join(STEPS)}")
        return 2
    if args.lines_since:
        if only != ("mutation",):
            print("nightly: --lines-since runs the mutation step alone; give --only mutation")
            return 2
        import mutate_lines

        return mutate_lines.main(["--base", args.lines_since, "--item", args.item], repo)
    started = datetime.now()
    day, night = started.date(), f"{started:%Y%m%d-%H%M%S}"
    if args.dry_run:
        block = night_seeds(day, args.seeds)
        print(
            f"nightly {day.isoformat()}: steps {', '.join(only)}; property at the deep profile; random seeds {block.start} to {block.stop - 1}; "
            f"core modules changed in the 24 hours before now: {', '.join(changed_core_modules(repo, started)) or 'none'}; fuzz tests: {', '.join(fuzz_tests(repo)) or 'none'}"
        )
        return 0
    print(f"nightly {day.isoformat()} started at {started:%H:%M}: {', '.join(only)}{f' (by event, since {args.since})' if args.since else ''}", flush=True)
    try:
        return run_and_record(repo, started, day, night, args.seeds, only, since=args.since)
    finally:
        if not event:
            release_session_mark(repo)


def release_session_mark(repo: Path) -> None:
    """The nightly's session never hands off, so its mark (item M-L, decision 269) is released when the night ends."""
    if session_mark.release(repo):
        print(f"this nightly session's mark in {session_mark.MARKS.as_posix()} released (item M-L)", flush=True)


def run_and_record(repo: Path, started: datetime, day: date, night: str, seeds: int, only: tuple[str, ...], since: str | None = None) -> int:
    if wait_unlocked(repo, LOCK_WAIT_S):
        steps = run_night(repo, night, day, seeds, only, until=started, since=since)
    else:
        held = f"not run: a gate run held .gate/run.lock for the {LOCK_WAIT_S} s the night waits"
        steps = [Step(name, "not run", f"{name}: {held}") for name in only]
    for step in steps:
        print(f"  {step.name}: {step.status}: {step.summary}", flush=True)
    entry = record_night(repo, day, steps, night)
    print(entry["line"])
    print(
        f"written to {items.NIGHTS.as_posix()}; tools/items.py adds it to {items.LOG.as_posix()} and its {len(entry['defects'])} defect(s) to {items.QUEUE.as_posix()} at its next event"
    )
    return 1 if entry["defects"] else 0


if __name__ == "__main__":
    sys.exit(main())
